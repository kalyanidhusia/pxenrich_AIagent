#!/usr/bin/env python3
"""Generate a standalone, arc-length-tiled serpentine roadmap. Python 3.11+."""
from __future__ import annotations

import argparse
from functools import lru_cache
import json
import math
from pathlib import Path
import sys
import tempfile
import unicodedata

import matplotlib
matplotlib.use('Agg')
matplotlib.rcParams['text.parse_math'] = False
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgb
from matplotlib.font_manager import FontProperties, findfont
from matplotlib.ft2font import FT2Font
from matplotlib.path import Path as MplPath
from matplotlib.patches import PathPatch, Polygon, FancyBboxPatch
from matplotlib.textpath import TextPath
from matplotlib.transforms import Affine2D
import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator, splprep, splev
from jsonschema import Draft202012Validator

DPI = 300
INK = '#142034'
MUTED = '#526275'
EDGE = '#223047'
PAPER = '#FFFFFF'
PALETTE = ('#076B9F', '#D12B66', '#92BF37', '#F4A32B', '#7754B5',
           '#007E76', '#B94822', '#4868C7', '#EBC34A', '#9E478A')
FONT = {w: FontProperties(family='DejaVu Sans', weight=w) for w in ('normal','bold')}
MAX_PIXELS = 100_000_000
MIN_LABEL_PT = 10.0


def load_config(path: Path) -> dict:
    raw = path.read_text(encoding='utf-8')
    if path.suffix.lower() in ('.yaml', '.yml'):
        import yaml
        try:
            cfg = yaml.safe_load(raw)
        except yaml.YAMLError as exc:
            raise ValueError(f"Invalid YAML: {exc}") from exc
    else:
        cfg = json.loads(raw)
    schema = json.loads(Path(__file__).with_name('schema.json').read_text(encoding='utf-8'))
    errors = sorted(Draft202012Validator(schema).iter_errors(cfg), key=lambda e: list(map(str,e.absolute_path)))
    if errors:
        raise ValueError('\n'.join(f"{'.'.join(map(str,e.absolute_path)) or 'config'}: {e.message}" for e in errors))
    ids = [p['id'] for p in cfg['phases']]
    if len(set(ids)) != len(ids):
        raise ValueError('Phase IDs must be unique.')
    used = {s['phase'] for s in cfg['steps']}
    if used - set(ids):
        raise ValueError(f'Unknown phase IDs: {", ".join(sorted(used - set(ids)))}')
    for i,p in enumerate(cfg['phases']):
        p.setdefault('color', PALETTE[i % len(PALETTE)])
    for key in ('title','subtitle','start_label','end_label'):
        if key in cfg:
            cfg[key] = clean(cfg[key], key, allow_empty=key=='subtitle')
    for p in cfg['phases']:
        p['label'] = clean(p['label'], 'phase label')
    for s in cfg['steps']:
        s['label'] = '\n'.join(clean(line, 'step label line') for line in s['label'].splitlines())
        if not s['label']:
            raise ValueError('Step label may not be blank.')
    cfg.setdefault('start_label','START')
    cfg.setdefault('end_label','FINISH')
    cfg.setdefault('subtitle','')
    cfg.setdefault('max_tilt_deg', 20)
    cfg.setdefault('spline_smoothing', 0.04)
    # Only used phases appear in the legend, preserving declared order.
    cfg['phases'] = [p for p in cfg['phases'] if p['id'] in used]
    return cfg


def clean(s: str, field: str, allow_empty: bool=False) -> str:
    s = unicodedata.normalize('NFC', ' '.join(s.split()))
    if not s and not allow_empty:
        raise ValueError(f'{field} may not be blank.')
    cmap = glyphs()
    missing = sorted({c for c in s if ord(c) not in cmap})
    if missing:
        raise ValueError(f'{field} has unsupported glyphs in DejaVu Sans: {missing!r}. Use supported characters.')
    return s


@lru_cache(maxsize=1)
def glyphs():
    return set(FT2Font(findfont(FONT['normal'])).get_charmap()) & set(FT2Font(findfont(FONT['bold'])).get_charmap())


def luminance(color):
    rgb = np.array(to_rgb(color))
    rgb = np.where(rgb <= .04045, rgb/12.92, ((rgb+.055)/1.055)**2.4)
    return float(rgb @ np.array([.2126,.7152,.0722]))


def contrast_text(bg):
    lum = luminance(bg)
    # Black/white choice guarantees >=4.58:1 for any solid sRGB color.
    return '#FFFFFF' if 1.05/(lum+.05) >= (lum+.05)/.05 else '#000000'


@lru_cache(maxsize=8192)
def glyph_path(s, size, weight='normal'):
    p = TextPath((0,0), s, size=size/72, prop=FONT[weight], usetex=False)
    b = p.get_extents()
    # Center on the actual ink, not the font's advance or baseline box.
    return p.transformed(Affine2D().translate(-(b.x0+b.x1)/2,-(b.y0+b.y1)/2)), b.width, b.height


def width(s,size,weight='normal'):
    return glyph_path(s,size,weight)[1]


def ink(ax, s, x, y, size, color=INK, weight='normal', angle=0, z=5, left=False):
    if not s: return
    p,w,_ = glyph_path(s,size,weight)
    if left: x += w/2
    ax.add_patch(PathPatch(p, transform=Affine2D().rotate_deg(angle).translate(x,y)+ax.transData,
                           facecolor=color, edgecolor='none', zorder=z))


def wrap_greedy(s, max_width, size, weight='normal', split_long=True):
    words = s.split(); lines=[]; line=''
    for word in words:
        candidate = (line+' '+word).strip()
        if line and width(candidate,size,weight)>max_width:
            lines.append(line); line=word
        else: line=candidate
        if split_long and width(line,size,weight)>max_width:
            # For exceptionally long unbroken strings, split without losing characters.
            part=''
            for c in line:
                if part and width(part+c,size,weight)>max_width:
                    lines.append(part); part=c
                else: part+=c
            line=part
    if line: lines.append(line)
    return lines


def layout_centerline(n, scale, smoothing=0.04):
    """Construct asymmetric sweeping rows and alternating C2-continuous turns."""
    rows = 1 if n<=4 else max(2, round(math.sqrt(.65*n)))
    pitches = np.array([3.05 + (.18 if i%3==0 else -.12 if i%3==1 else .05) for i in range(rows-1)])
    run = max(2.75 if rows==1 else 3.8, (n*2.72 - np.sum(np.pi*pitches/2))/rows)
    # Pairwise shared endpoints ensure that the curved turns connect smoothly.
    xstart=0.; y=0.; pts=[]
    for r in range(rows):
        direction=1 if r%2==0 else -1
        shift = [.0,.33,.18,.48,.12][r%5]
        xend=run-shift if direction==1 else shift
        if rows==1: xend=run
        t=np.linspace(0,1,17)
        amp = [.55,-.38,.48,-.50,.40][r%5] if rows>1 else .20
        wave = (amp*np.sin(np.pi*t)**2 + .20*np.sin(2*np.pi*t)*np.sin(np.pi*t)**2)
        row=np.column_stack((xstart+(xend-xstart)*t,y+wave))
        pts.extend(row if r==0 else row[1:])
        if r<rows-1:
            radius=pitches[r]/2; theta=np.linspace(0,np.pi,19)
            turn=np.column_stack((xend+direction*radius*np.sin(theta),y-radius*(1-np.cos(theta))))
            pts.extend(turn[1:]); y-=pitches[r]; xstart=xend
    # Smooth unscaled coordinates so the smoothing budget does not vary with
    # the label-fit scale. Keep the original clamped spline as a safe fallback.
    anchors=np.asarray(pts)
    u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(anchors,axis=0),axis=1))]
    u/=u[-1]
    dense_u=np.linspace(0,1,max(3000,n*280))
    length=np.sum(np.linalg.norm(np.diff(anchors,axis=0),axis=1))
    clamped=CubicSpline(u,anchors,axis=0,bc_type=((1,[length,0.]),(1,[(1. if rows%2 else -1.)*length,0.])))
    def original(v, der=0): return clamped(v,der)*scale
    spline=original
    if smoothing>0:
        # A weighted fit keeps the terminal cap positions nearly fixed.
        weights=np.ones(len(anchors)); weights[[0,-1]]=30
        tck,_=splprep(anchors.T,u=u,w=weights,s=smoothing,k=3)
        def smooth(v,der=0): return np.stack(splev(v,tck,der=der),axis=-1)*scale
        d=smooth(dense_u,1); dd=smooth(dense_u,2)
        speed=np.linalg.norm(d,axis=1)
        curvature=np.abs(d[:,0]*dd[:,1]-d[:,1]*dd[:,0])/np.maximum(speed,1e-12)**3
        if np.min(speed)>1e-9 and np.max(curvature)*.84*scale<.98:
            spline=smooth
    dense_xy=spline(dense_u)
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(dense_xy,axis=0),axis=1))]
    inv=PchipInterpolator(s,dense_u)
    def sample(dist):
        v=inv(np.clip(dist,0,s[-1])); xy=spline(v); d=spline(v,1)
        tangent=d/np.linalg.norm(d,axis=-1,keepdims=True)
        normal=np.stack((-tangent[...,1],tangent[...,0]),axis=-1)
        return xy,tangent,normal
    half=0.84*scale
    # Reject a local offset cusp instead of rendering a malformed tile.
    d=spline(dense_u,1); dd=spline(dense_u,2)
    curvature=np.abs(d[:,0]*dd[:,1]-d[:,1]*dd[:,0]) / np.linalg.norm(d,axis=1)**3
    if np.max(curvature)*half >= .98:
        raise ValueError('Ribbon offset would form a cusp. Reduce complexity of the config.')
    bounds=np.linspace(0,s[-1],n+1)
    tiles=[]; upper=[]; lower=[]
    for a,b in zip(bounds[:-1],bounds[1:]):
        xy,tan,norm=sample(np.linspace(a,b,101)); hi=xy+half*norm; lo=xy-half*norm
        center,tangent,normal=sample((a+b)/2)
        polygon=np.vstack((hi,lo[::-1],hi[:1]))
        tiles.append((polygon,center,tangent,normal,hi,lo))
        upper.extend(hi if not upper else hi[1:]); lower.extend(lo if not lower else lo[1:])
    upper=np.asarray(upper); lower=np.asarray(lower)
    outline=np.vstack((upper,lower[::-1],upper[:1]))
    return tiles,outline,rows,s[-1]/n


def read_angle(tangent):
    a=math.degrees(math.atan2(tangent[1],tangent[0]))
    return (a+90)%180-90


def rotation(angle):
    a=np.deg2rad(angle); return np.array([[np.cos(a),-np.sin(a)],[np.sin(a),np.cos(a)]])


def fit_label(tile, number, label, milestone, scale, max_tilt_deg=20):
    poly,c,t,n,_,_=tile; region=MplPath(poly,closed=True)
    tangent_angle=read_angle(t)
    # Every candidate is limited to the configured tilt, including turns.
    angles=sorted(set(round(float(np.clip(a,-max_tilt_deg,max_tilt_deg)),2)
                      for a in (0,tangent_angle,tangent_angle*.65,tangent_angle*.35,
                                tangent_angle+15,tangent_angle-15)),key=abs)
    offsets=[(0,0),(.10,0),(-.10,0),(0,.10),(0,-.10),(.12,.12),(-.12,.12),(.12,-.12),(-.12,-.12)]
    margin=.085
    for size in np.arange(14.,MIN_LABEL_PT-.01,-.5):
        number_size=max(19.,size*1.65)
        num=str(number).zfill(2)
        _,nw,nh=glyph_path(num,number_size,'bold')
        diamond=.085 if milestone else 0
        number_w=nw+(.10+2*diamond if milestone else 0)
        # Try several widths to obtain different line partitions (not just one greedy wrap).
        candidates=[]
        paragraphs=label.splitlines()
        for w in np.linspace(2.40*scale,.65*scale,20):
            # Explicit newlines are mandatory. Never split a word or a status.
            lines=tuple(line for paragraph in paragraphs
                        for line in ( [paragraph] if paragraph.startswith('— ') else
                                      wrap_greedy(paragraph,w,size,'bold',split_long=False)))
            if len(lines)<=5 and lines not in candidates: candidates.append(lines)
        candidates.sort(key=lambda ll:(len(ll),max(width(l,size,'bold') for l in ll)))
        feasible=[]
        for lines in candidates:
            line_h=size/72*1.24
            label_h=(len(lines)-1)*line_h+max(glyph_path(l,size,'bold')[2] for l in lines)
            top_h=max(nh,2*diamond); gap=.13
            total_h=top_h+gap+label_h
            total_w=max(number_w,max(width(l,size,'bold') for l in lines))
            a=total_w/2+margin; b=total_h/2+margin
            # Sample the full rectangle boundary, not just corners (concave turns).
            xx=np.linspace(-a,a,19); yy=np.linspace(-b,b,19)
            perimeter=np.vstack((np.column_stack((xx,np.full_like(xx,b))),np.column_stack((xx,np.full_like(xx,-b))),
                                  np.column_stack((np.full_like(yy,a),yy)),np.column_stack((np.full_like(yy,-a),yy))))
            for angle in angles:
                rot=rotation(angle); boundary=perimeter@rot.T
                for dt,dn in offsets:
                    center=c+scale*(dt*t+dn*n)
                    if not region.contains_points(boundary+center).all(): continue
                    number_y=total_h/2-top_h/2
                    label_y=-total_h/2+label_h/2
                    fit=dict(center=center,angle=angle,number=num,number_size=number_size,
                             number_x=-number_w/2+nw/2,number_y=number_y,diamond=diamond,
                             diamond_x=number_w/2-diamond,lines=lines,size=size,
                             line_h=line_h,label_y=label_y)
                    # Prefer a shorter, upright block over a one-line vertical label.
                    score=abs(angle)*.065 + len(lines)*.8 + math.hypot(dt,dn)*2
                    feasible.append((score,fit))
                    break
                else:
                    continue
                break
        if feasible:
            return min(feasible,key=lambda f:f[0])[1]
    return None


def draw_label(ax, fit, color):
    rot=rotation(fit['angle']); c=fit['center']
    def xy(x,y): return c+rot@np.array([x,y])
    x,y=xy(fit['number_x'],fit['number_y'])
    ink(ax,fit['number'],x,y,fit['number_size'],color,'bold',fit['angle'])
    if fit['diamond']:
        d=fit['diamond']; ctr=xy(fit['diamond_x'],fit['number_y'])
        vertices=np.array([[0,d],[d,0],[0,-d],[-d,0]])@rot.T+ctr
        ax.add_patch(Polygon(vertices,closed=True,facecolor=color,edgecolor='none',zorder=5))
    for i,line in enumerate(fit['lines']):
        y=fit['label_y']+((len(fit['lines'])-1)/2-i)*fit['line_h']
        x,y=xy(0,y)
        ink(ax,line,x,y,fit['size'],color,'bold',fit['angle'])


def badge_geometry(cap, direction, label):
    w=max(.95,width(label,10,'bold')+.32); h=.40
    center=cap+direction*(.24+w/2)
    return center,w,h


def draw_badge(ax, geom, label, cap, direction, start):
    c,w,h=geom
    ax.add_patch(FancyBboxPatch((c[0]-w/2,c[1]-h/2),w,h,
                   boxstyle='round,pad=0,rounding_size=0.11',facecolor=INK if start else PAPER,
                   edgecolor=INK,linewidth=1.2,zorder=4))
    ink(ax,label,*c,10,PAPER if start else INK,'bold')
    # A small directional connector in the reserved gap, never on the ribbon.
    p=cap+direction*.12; forward=-direction if start else direction
    tail=p-forward*.055; tip=p+forward*.055
    ax.annotate('',xy=tip,xytext=tail,arrowprops={'arrowstyle':'-|>','color':INK,'lw':1.15,
                 'shrinkA':0,'shrinkB':0,'mutation_scale':10},zorder=4)


def legend_items(cfg, max_w):
    entries=[(p['label'],p['color']) for p in cfg['phases']]
    if any(s.get('milestone',False) for s in cfg['steps']): entries.append(('Milestone',None))
    rows=[]; row=[]; used=0
    for label,color in entries:
        lines=wrap_greedy(label,max_w-.50,11,'normal')
        w=max(width(l,11) for l in lines)+.37
        if row and used+.32+w>max_w:
            rows.append(row); row=[]; used=0
        row.append((label,color,lines,w)); used+=w+(.32 if len(row)>1 else 0)
    if row: rows.append(row)
    return rows


def render(cfg, out: Path, pdf=False):
    n=len(cfg['steps']); phase={p['id']:p for p in cfg['phases']}
    # If needed, enlarge geometry rather than reduce text below the readable minimum.
    for scale in (1.,1.12,1.25,1.4,1.6,1.85,2.15,2.5,3.):
        tiles,outline,rows,tile_length=layout_centerline(n,scale,cfg.get('spline_smoothing',0.04))
        fits=[fit_label(tile,i+1,s['label'],s.get('milestone',False),scale,cfg.get('max_tilt_deg',20)) for i,(tile,s) in enumerate(zip(tiles,cfg['steps']))]
        if all(f is not None for f in fits): break
    else:
        bad=[str(i+1) for i,f in enumerate(fits) if f is None]
        raise ValueError('Cannot fit readable labels for steps '+', '.join(bad)+'. Shorten these labels.')
    first=tiles[0]; last=tiles[-1]
    cap0=(first[4][0]+first[5][0])/2; cap1=(last[4][-1]+last[5][-1])/2
    # Keep the badges horizontal, as in the original design.
    dir0=np.array([-1.,0.]); dir1=np.array([1. if rows%2 else -1.,0.])
    start=badge_geometry(cap0,dir0,cfg['start_label']); end=badge_geometry(cap1,dir1,cfg['end_label'])
    xmin,ymin=outline.min(axis=0); xmax,ymax=outline.max(axis=0)
    for center,w,h in (start,end):
        xmin=min(xmin,center[0]-w/2); xmax=max(xmax,center[0]+w/2)
        ymin=min(ymin,center[1]-h/2); ymax=max(ymax,center[1]+h/2)
    padding=.42
    left=xmin-padding; right=xmax+padding
    if right-left<6.1:
        extra=(6.1-(right-left))/2; left-=extra; right+=extra
    inner_w=right-left-2*padding
    title_size=27
    title_lines=wrap_greedy(cfg['title'],inner_w,title_size,'bold')
    subtitle_lines=wrap_greedy(cfg['subtitle'],inner_w,13) if cfg['subtitle'] else []
    title_h=.40*len(title_lines); subtitle_h=.23*len(subtitle_lines)
    header_h=.42+title_h+(.14+subtitle_h if subtitle_lines else 0)+.42
    top=ymax+header_h
    legend=legend_items(cfg,inner_w)
    legend_heights=[max(.27,.19*max(len(e[2]) for e in row)+.08) for row in legend]
    footer_h=.57+.24+sum(legend_heights)+.30
    bottom=ymin-footer_h
    W,H=right-left,top-bottom
    pixels=math.ceil(W*DPI)*math.ceil(H*DPI)
    if pixels>MAX_PIXELS:
        raise ValueError(f'Figure would require {pixels:,} pixels at 300 DPI (limit {MAX_PIXELS:,}). Split this roadmap or shorten labels.')
    fig=plt.figure(figsize=(W,H),facecolor=PAPER)
    ax=fig.add_axes([0,0,1,1]); ax.set(xlim=(left,right),ylim=(bottom,top)); ax.set_aspect('equal'); ax.axis('off')
    # Header: dedicated vertical space, independent of the path.
    x=left+padding; y=top-.38
    for l in title_lines:
        ink(ax,l,x,y-.18,title_size,INK,'bold',left=True); y-=.40
    if subtitle_lines:
        y-=.10
        for l in subtitle_lines:
            ink(ax,l,x,y-.105,13,MUTED,left=True); y-=.23
    ax.plot([x,right-padding],[ymax+.23]*2,color='#D8E1E8',lw=1,zorder=1)
    # A subtle offset shadow plus continuous dark outline. Tiles share their exact end cuts.
    ax.add_patch(Polygon(outline+np.array([.045,-.065]),facecolor='#D9E1E8',edgecolor='none',zorder=1))
    for tile,step in zip(tiles,cfg['steps']):
        poly=tile[0]; color=phase[step['phase']]['color']
        ax.add_patch(Polygon(poly,closed=True,facecolor=color,edgecolor='none',zorder=2,antialiased=True))
    for tile in tiles[:-1]:
        a,b=tile[4][-1],tile[5][-1]
        ax.plot([a[0],b[0]],[a[1],b[1]],color='#FFFFFF',lw=1.5,solid_capstyle='butt',zorder=3)
    ax.add_patch(Polygon(outline,closed=True,facecolor='none',edgecolor=EDGE,linewidth=1.65,joinstyle='round',zorder=4))
    for fit,step in zip(fits,cfg['steps']): draw_label(ax,fit,contrast_text(phase[step['phase']]['color']))
    draw_badge(ax,start,cfg['start_label'],cap0,dir0,True)
    draw_badge(ax,end,cfg['end_label'],cap1,dir1,False)
    # Legend: dedicated bottom region with automatic reflow.
    rule_y=ymin-.30
    ax.plot([x,right-padding],[rule_y]*2,color='#D8E1E8',lw=1,zorder=1)
    ink(ax,'PHASES',x,rule_y-.23,10,MUTED,'bold',left=True)
    y=rule_y-.43
    for row,rh in zip(legend,legend_heights):
        xx=x; cy=y-rh/2
        for _,color,lines,w in row:
            if color:
                ax.add_patch(FancyBboxPatch((xx,cy-.075),.17,.15,boxstyle='round,pad=0,rounding_size=.03',
                             facecolor=color,edgecolor=EDGE,linewidth=.55,zorder=5))
            else:
                d=.075; cx=xx+.085
                ax.add_patch(Polygon([[cx,cy+d],[cx+d,cy],[cx,cy-d],[cx-d,cy]],facecolor=INK,edgecolor='none',zorder=5))
            for j,l in enumerate(lines): ink(ax,l,xx+.27,cy+((len(lines)-1)/2-j)*.19,11,INK,left=True)
            xx+=w+.32
        y-=rh
    out.parent.mkdir(parents=True,exist_ok=True)
    desc='; '.join(f"{i+1}. {s['label']} ({phase[s['phase']]['label']}{', milestone' if s.get('milestone') else ''})" for i,s in enumerate(cfg['steps']))
    targets=[('svg',{'Title':cfg['title'],'Description':desc,'Date':None}),('png',{'Title':cfg['title'],'Description':desc})]
    if pdf: targets.append(('pdf',{'Title':cfg['title'],'Subject':desc,'CreationDate':None,'ModDate':None}))
    written=[]
    try:
        # Stage all exports first; avoid leaving a half-rendered file on ordinary save errors.
        with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
            staged=[]
            for ext,metadata in targets:
                dest=Path(f'{out}_roadmap.{ext}'); temp=Path(tmp)/dest.name
                with matplotlib.rc_context({'svg.hashsalt':'roadmap-figure-v1','svg.fonttype':'path','pdf.fonttype':42}):
                    fig.savefig(temp,format=ext,dpi=DPI,facecolor=PAPER,metadata=metadata)
                staged.append((temp,dest))
            for temp,dest in staged: temp.replace(dest); written.append(dest)
    finally: plt.close(fig)
    print(f'{n} steps | {rows} sweeps | {W:.2f} × {H:.2f} in | 300 DPI PNG | min label {min(f["size"] for f in fits):g} pt | tile arc {tile_length:.2f} in')
    for p in written: print(p)
    return written


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config',type=Path,required=True,help='JSON or YAML project configuration')
    parser.add_argument('--out',type=Path,required=True,help='Output prefix, e.g. dist/project')
    parser.add_argument('--pdf',action='store_true',help='Also export a single-page vector figure PDF')
    args=parser.parse_args(argv)
    try:
        render(load_config(args.config),args.out,args.pdf)
    except (OSError,ValueError,TypeError,KeyError) as exc:
        parser.exit(2,f'roadmap_figure: {exc}\n')
    return 0


if __name__=='__main__':
    sys.exit(main())
