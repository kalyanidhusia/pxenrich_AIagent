#!/usr/bin/env python3
"""Generate the README tracker from an explicit public milestone manifest.
No network calls, no scientific execution and no automatic Git writes.
"""
from __future__ import annotations
import argparse
import csv
from datetime import date
import json
from pathlib import Path
import re
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CONFIG = HERE / 'project_status.json'
OUT = ROOT / 'docs/project_tracker'
START = '<!-- project-tracker:start -->'
END = '<!-- project-tracker:end -->'
STEP_STATUS = {'reported':'REPORTED','implemented':'BUILT','verified':'VERIFIED','active':'ACTIVE','pending':'PENDING','blocked':'BLOCKED'}
FIELDS = {
    'bigbio_artifact': {'unverified','reported','available','unavailable'},
    'hamlet_artifact': {'unverified','reported','available','unavailable'},
    'bigbio_validation': {'unverified','not_evaluated','pass','pass_warning','fail','execution_error','unavailable'},
    'hamlet_validation': {'unverified','not_evaluated','pass','pass_warning','fail','execution_error','unavailable'},
    'pxenrich': {'unverified','pending','completed','execution_error','unavailable'},
    'scoring': {'unverified','pending','completed','blocked'},
}
LABEL = {'unverified':'Unverified','reported':'Reported','available':'Available','unavailable':'Unavailable','not_evaluated':'Not evaluated','pass':'Pass','pass_warning':'Pass + warning','fail':'Fail','execution_error':'Execution error','pending':'Pending','completed':'Complete','blocked':'Blocked'}
PASS_FAIL = {'pass','pass_warning','fail'}

def atomic_text(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, delete=False) as f:
        f.write(content)
        tmp = Path(f.name)
    tmp.replace(path)

def check(cfg):
    date.fromisoformat(cfg['as_of'])
    ids = [s['id'] for s in cfg['steps']]
    if len(ids) != len(set(ids)) or not ids: raise ValueError('Duplicate or empty milestone IDs')
    phases = {p['id'] for p in cfg['phases']}
    if len(phases)!=len(cfg['phases']): raise ValueError('Duplicate phase IDs')
    for s in cfg['steps']:
        if s['status'] not in STEP_STATUS or s['phase'] not in phases: raise ValueError(f"Invalid milestone: {s['id']}")
        if not s['evidence'].strip() or not s['acceptance'].strip(): raise ValueError(f"Evidence/acceptance required: {s['id']}")
    pxds = [r['accession'] for r in cfg['datasets']]
    if len(pxds)!=10 or len(set(pxds))!=10 or not all(re.fullmatch(r'PXD\d{6}', p) for p in pxds): raise ValueError('Expected 10 unique PXD accessions')
    for row in cfg['datasets']:
        for k,allowed in FIELDS.items():
            item=row[k]
            if item['status'] not in allowed: raise ValueError(f"Invalid {row['accession']} {k} status")
            if item['status'] not in {'pending','unverified','not_evaluated'} and not item['evidence'].strip(): raise ValueError(f"Missing evidence: {row['accession']} {k}")
    q=cfg['student_queue']
    if not isinstance(q['current'],int) or not isinstance(q['target'],int) or not 0<=q['current']<=q['target'] or q['target']<=0: raise ValueError('Invalid student counts')
    return cfg

def load(): return check(json.loads(CONFIG.read_text(encoding='utf-8')))
def save(cfg):
    cfg['as_of']=date.today().isoformat()
    check(cfg)
    atomic_text(CONFIG,json.dumps(cfg,indent=2,ensure_ascii=False)+'\n')

def md(x): return str(x).replace('|',r'\|').replace('\r',' ').replace('\n',' ')
def bar(n,d):
    filled=round(16*n/d) if d else 0
    return '`'+'█'*filled+'░'*(16-filled)+'`'

def summarize(cfg):
    rows=cfg['datasets']; total=len(rows); steps=cfg['steps']; q=cfg['student_queue']
    n_impl=sum(s['status']=='implemented' for s in steps); n_ver=sum(s['status']=='verified' for s in steps)
    n_active=sum(s['status']=='active' for s in steps)
    a=sum(r[k]['status'] in {'available','reported'} for r in rows for k in ['bigbio_artifact','hamlet_artifact'])
    v=sum(r[k]['status'] in PASS_FAIL for r in rows for k in ['bigbio_validation','hamlet_validation'])
    x=sum(r['pxenrich']['status']=='completed' for r in rows)
    scored=sum(r['scoring']['status']=='completed' for r in rows)
    indicators=[('Curators in adjudication queue',q['current'],q['target']),('Example accessions selected',total,10),('External artifacts reported/available',a,2*total),('External validation outcomes (pass or fail)',v,2*total),('pxEnrich example runs complete',x,total),('Example accessions correctness-scored',scored,total)]
    return n_impl,n_ver,n_active,indicators

def markdown(cfg, prefix, include_comparison=True):
    n_impl,n_ver,n_active,indicators=summarize(cfg)
    steps=cfg['steps']; rows=cfg['datasets']
    lines=['## pxEnrich AIagent — Project tracker','',f"Evidence snapshot: **{cfg['as_of']}** · One product, one BioData Mining manuscript.", '',f'![Serpentine project roadmap: numbered milestones and status labels]({prefix}pxenrich_roadmap.svg)','',f'**{n_impl+n_ver}/{len(steps)}** milestones implemented or verified ({n_impl} code implemented, {n_ver} verified); **{n_active}** active. This is a milestone count, not an estimate of remaining effort.','', '| Progress indicator | Count | Progress |','|---|---:|---|']
    lines += [f'| {name} | {n}/{d} | {bar(n,d)} |' for name,n,d in indicators]
    if include_comparison:
        lines += ['', 'A failed SDRF validation is a completed evaluation outcome, not a passing result. Reported means local evidence has been supplied; unverified is not a failure. Student queue counts are not completed adjudications.', '', '### Fixed ten-PXD retrospective comparison','', '| Accession | BigBio artifact / validation | HAMLET artifact / validation | pxEnrich run | Correctness |','|---|---|---|---|---|']
        for r in rows:
            val=lambda k:LABEL[r[k]['status']]
            lines.append(f"| {r['accession']} | {val('bigbio_artifact')} / {val('bigbio_validation')} | {val('hamlet_artifact')} / {val('hamlet_validation')} | {val('pxenrich')} | {val('scoring')} |")
        lines += ['', 'BigBio and HAMLET are historical SDRF artifacts; sdrf-pipelines is the validator, not a metadata extraction arm. Native pxEnrich JSON is not scored for SDRF validity. Six biological fields; coverage is not correctness.', '', f'Full milestone acceptance criteria and evidence: [tracker details]({prefix}STATUS.md) · [milestone CSV]({prefix}milestones.csv) · [comparison CSV]({prefix}comparison_status.csv).', '']
    else:
        lines += ['', 'Student queue counts are not completed adjudications. Validation progress counts completed outcomes, not passing results.', '', f'[Detailed comparison and progress]({prefix}README.md) · [Milestone evidence]({prefix}STATUS.md).', '']
    return '\n'.join(lines)

def details(cfg):
    lines=['# pxEnrich AIagent — Evidence and acceptance criteria','',f"Snapshot: {cfg['as_of']}",'','Status: BUILT = implemented, not necessarily tested; VERIFIED = named acceptance gate met; REPORTED = local/prior evidence; ACTIVE = in progress; PENDING = not established; BLOCKED = known blocker.','', '| # | Milestone | Status | Evidence | Acceptance / next gate |','|---:|---|---|---|---|']
    for i,s in enumerate(cfg['steps'],1): lines.append('| '+' | '.join(map(md,[i,s['label'],STEP_STATUS[s['status']],s['evidence'],s['acceptance']]))+' |')
    lines += ['',f"Student tracker evidence: {md(cfg['student_queue']['evidence'])}",'','## Comparison evidence','', '| Accession | Context | Component | Status | Evidence |','|---|---|---|---|---|']
    for r in cfg['datasets']:
        for k in FIELDS:
            lines.append('| '+' | '.join(map(md,[r['accession'],r['context'],k,LABEL[r[k]['status']],r[k]['evidence'] or '—']))+' |')
    lines += ['','Preserve the existing independent-validation framework separately. This retrospective demonstration is not an independent holdout. Do not expose private curator judgments, credentials or embargoed data.','']
    return '\n'.join(lines)

def patch_readme(original, block):
    a,b=original.count(START),original.count(END)
    wrapped=START+'\n'+block.rstrip()+'\n'+END
    if a==b==0:
        # Insert before existing core principles, not above the project description.
        marker='## Core principles'
        at=original.find(marker)
        if at>=0 and (at==0 or original[at-1]=='\n'):
            return original[:at].rstrip()+'\n\n'+wrapped+'\n\n'+original[at:]
        return original.rstrip()+'\n\n'+wrapped+'\n'
    if a!=1 or b!=1 or original.index(START)>original.index(END): raise ValueError('README tracker markers malformed; no edit performed')
    start=original.index(START); end=original.index(END)+len(END)
    return original[:start]+wrapped+original[end:]

def write_csv(path, header, rows):
    import io
    stream=io.StringIO(newline=''); w=csv.writer(stream,lineterminator='\n'); w.writerow(header); w.writerows(rows)
    atomic_text(path,stream.getvalue())

DISPLAY_LABELS = {
    'Adjudicate student reference': 'Adjudicate\nstudent labels',
    'Evidence escalation and verification': 'Escalate &\nverify evidence',
}

def step_display_label(step):
    label = step.get('display_label', DISPLAY_LABELS.get(step['label'], step['label']))
    return label + '\n— ' + STEP_STATUS[step['status']]

def render(cfg, update_readme=False):
    from roadmap_figure import load_config, render as draw
    n_impl,n_ver,n_active,_=summarize(cfg)
    config={'title':cfg['title'],'subtitle':f"{cfg['as_of']} | {n_impl+n_ver}/{len(cfg['steps'])} built or verified; {n_active} active | Status printed on each step",'start_label':cfg['start_label'],'end_label':cfg['end_label'],'phases':cfg['phases'],'max_tilt_deg':cfg.get('visual',{}).get('max_tilt_deg',20),'spline_smoothing':cfg.get('visual',{}).get('spline_smoothing',0.04),'steps':[{'label':step_display_label(s),'phase':s['phase'],'milestone':s.get('milestone',False)} for s in cfg['steps']]}
    # Verify README markers before rendering any outputs.
    readme=ROOT/'README.md'
    updated=patch_readme(readme.read_text(encoding='utf-8'),markdown(cfg,'docs/project_tracker/',include_comparison=False)) if update_readme else None
    OUT.mkdir(parents=True,exist_ok=True)
    atomic_text(OUT/'roadmap_config.json',json.dumps(config,indent=2,ensure_ascii=False)+'\n')
    draw(load_config(OUT/'roadmap_config.json'), OUT/'pxenrich')
    atomic_text(OUT/'README.md',markdown(cfg,''))
    atomic_text(OUT/'STATUS.md',details(cfg))
    write_csv(OUT/'milestones.csv',['id','phase','label','status','evidence','acceptance'],([s[k] for k in ['id','phase','label','status','evidence','acceptance']] for s in cfg['steps']))
    header=['accession','context']+[col for k in FIELDS for col in [k,k+'_evidence']]
    write_csv(OUT/'comparison_status.csv',header,([r['accession'],r['context']]+[r[k][v] for k in FIELDS for v in ['status','evidence']] for r in cfg['datasets']))
    if updated is not None: atomic_text(readme,updated)
    print('Tracker generated:',OUT)
    if update_readme: print('README tracker block updated; no Git writes performed.')

def main():
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest='cmd',required=True)
    r=sub.add_parser('render'); r.add_argument('--update-readme',action='store_true')
    s=sub.add_parser('set-step'); s.add_argument('id'); s.add_argument('status',choices=STEP_STATUS); s.add_argument('--evidence',required=True)
    r=sub.add_parser('set-run'); r.add_argument('accession'); r.add_argument('field',choices=FIELDS); r.add_argument('status'); r.add_argument('--evidence',required=True)
    q=sub.add_parser('set-students'); q.add_argument('current',type=int); q.add_argument('target',type=int); q.add_argument('--evidence',required=True)
    sub.add_parser('status')
    args=p.parse_args(); cfg=load()
    if args.cmd=='render': render(cfg,args.update_readme); return
    if args.cmd=='status':
        print(markdown(cfg,'docs/project_tracker/')); return
    if not args.evidence.strip(): p.error('Evidence must not be blank')
    if args.cmd=='set-step':
        item=next((s for s in cfg['steps'] if s['id']==args.id),None)
        if item is None: p.error('Unknown milestone ID')
        item.update(status=args.status,evidence=args.evidence)
    elif args.cmd=='set-run':
        item=next((r for r in cfg['datasets'] if r['accession']==args.accession),None)
        if item is None: p.error('Accession not in fixed panel')
        if args.status not in FIELDS[args.field]: p.error('Allowed statuses: '+', '.join(sorted(FIELDS[args.field])))
        item[args.field]={'status':args.status,'evidence':args.evidence}
    elif args.cmd=='set-students': cfg['student_queue']={'current':args.current,'target':args.target,'evidence':args.evidence}
    save(cfg); print('Manifest saved. Run render --update-readme to refresh figures and README.')

if __name__=='__main__':
    try: main()
    except (OSError,ValueError,KeyError) as e: raise SystemExit(f'Tracker: {e}')
