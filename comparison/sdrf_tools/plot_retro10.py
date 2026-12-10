#!/usr/bin/env python3
"""Experiment A-extended (protocol amendment 2026-12-09): descriptive 3-way
comparison on the retrospective 10-dataset breast-cancer set.
Coverage per locked six fields + structural validity (SDRF producers only).
Real artifacts only; NOT correctness-scored. Output: retro10_figure.png"""
import csv, glob, json, os, re, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
PXDS = ["PXD002619", "PXD018830", "PXD015790", "PXD005554", "PXD008012",
        "PXD003977", "PXD021394", "PXD001558", "PXD012640", "PXD021232"]
TAGS = {"PXD002619": "BC cells n=99", "PXD018830": "Patient DIA n=25",
        "PXD015790": "TNBC culture", "PXD005554": "Mixed ov/TNBC n=142",
        "PXD008012": "4 TNBC lines n=141", "PXD003977": "MCF-7 n=120",
        "PXD021394": "Patient tissue n=24", "PXD001558": "MDA-MB-231 LM2",
        "PXD012640": "Mixed leuk/breast", "PXD021232": "Mouse model"}
FIELDS = ["disease_context", "organism_context", "sample_type",
          "subtype", "er_status", "her2_status"]
MAP = {"disease_context": ["characteristics[disease"],
       "organism_context": ["characteristics[organism]"],
       "sample_type": ["characteristics[organism part", "characteristics[cell type",
                       "characteristics[cell line", "characteristics[material type"],
       "subtype": ["subtype"],
       "er_status": ["estrogen", "[er", "er status"],
       "her2_status": ["her2", "erbb2"]}
NA = {"not available", "not applicable", "na", ""}
# categories: 3=asserted  2=explicit NA/abstained  1=not produced  0=unavailable

def classify_sdrf(path):
    tab = list(csv.reader(open(path, errors="replace"), delimiter="\t"))
    hdr = [h.lower() for h in tab[0]]
    out = {}
    for f in FIELDS:
        cols = [i for i, h in enumerate(hdr) if any(k in h for k in MAP[f])]
        if not cols:
            out[f] = 1; continue
        vals = {r[i].strip().lower() for r in tab[1:] for i in cols if i < len(r)}
        out[f] = 2 if (vals and vals <= NA) else 3
    return out

def find_sdrf(px, src):
    hits = [f for f in glob.glob(f"{HERE}/retro10/{px}/{src}__*.sdrf.tsv")
            if "confidence" not in f]
    return hits[0] if hits else None

def engine_cov():
    from pxenrich.extraction import extract_assertions
    from pxenrich.models import DatasetRecord
    allowed = set(DatasetRecord.__dataclass_fields__)
    out = {}
    for px in PXDS:
        ji = f"{HERE}/engine_inputs/{px}.json"
        try:
            d = json.load(open(ji))
        except Exception:
            out[px] = {f: 0 for f in FIELDS}; continue
        rec = {"accession": px, "title": d.get("title", ""), "repository": "PRIDE",
               "species": ", ".join(s.get("name", "") for s in d.get("organisms", []))
                          if isinstance(d.get("organisms"), list) else str(d.get("organisms", "")),
               "description": d.get("projectDescription", ""),
               "keywords": ", ".join(d.get("keywords", []))
                           if isinstance(d.get("keywords"), list)
                           else str(d.get("keywords") or "")}
        rec = DatasetRecord(**{k: v for k, v in rec.items() if k in allowed})
        cov = {f: 1 for f in FIELDS}
        for a in extract_assertions(rec):
            if a.field in FIELDS:
                cov[a.field] = 3 if a.status.value in ("asserted", "mixed") else 2
        out[px] = cov
    return out

systems = {"bigbio\n(community SDRFs)": {}, "HAMLET\n(agentic SDRFs)": {}}
for px in PXDS:
    for name, src in [("bigbio\n(community SDRFs)", "bigbio"),
                      ("HAMLET\n(agentic SDRFs)", "HAMLET")]:
        f = find_sdrf(px, src)
        systems[name][px] = classify_sdrf(f) if f else {k: 0 for k in FIELDS}
systems["pxEnrich rule:v0.1\n(selective prediction)"] = engine_cov()

# validity from validation_results.txt (SDRF producers only)
validity = {"bigbio": {"pass": 0, "fail": 0, "unavail": 0},
            "HAMLET": {"pass": 0, "fail": 0, "unavail": 0}}
txt = open(f"{HERE}/retro10/validation_results.txt", errors="ignore").read()
for block in txt.split("== ")[1:]:
    head, *rest = block.splitlines()
    src = "bigbio" if "bigbio__" in head else "HAMLET"
    body = "\n".join(rest).lower()
    validity[src]["fail" if "validation errors" in body else "pass"] += 1
for src in validity:
    found = sum(validity[src].values())
    validity[src]["unavail"] = len(PXDS) - found

C = {0: "#CBD2D9", 1: "#EDEAE3", 2: "#C98F2C", 3: "#9D2235"}
cmap = mcolors.ListedColormap([C[i] for i in range(4)])
fig, axes = plt.subplots(1, 5, figsize=(25, 6.4),
                         gridspec_kw={"width_ratios": [1, 1, 1, 0.8, 0.5]})
for ax, name in zip(axes[:3], systems):
    M = np.array([[systems[name][px][f] for f in FIELDS] for px in PXDS])
    ax.imshow(M, cmap=cmap, vmin=0, vmax=3, aspect="auto")
    ax.set_xticks(range(len(FIELDS)))
    ax.set_xticklabels([f.replace("_", "\n") for f in FIELDS], fontsize=8)
    ax.set_yticks(range(len(PXDS)))
    ax.set_yticklabels([f"{p}\n{TAGS[p]}" for p in PXDS], fontsize=7.5)
    ax.set_title(name, fontsize=11)
    for i in range(len(PXDS) + 1): ax.axhline(i - .5, color="white", lw=1.2)
    for j in range(len(FIELDS) + 1): ax.axvline(j - .5, color="white", lw=1.2)
axf = axes[3]
names3 = list(systems)
syscol = {names3[0]: "#8A97A6", names3[1]: "#B07AA1", names3[2]: "#0F6E6B"}
y = np.arange(len(FIELDS))[::-1]
h = 0.26
for k, name in enumerate(names3):
    vals = [sum(1 for px in PXDS if systems[name][px][f] >= 2) for f in FIELDS]
    axf.barh(y + (1 - k) * h, vals, h, color=syscol[name],
             label=name.splitlines()[0])
pxvals = [sum(1 for px in PXDS if systems[names3[2]][px][f] >= 2) for f in FIELDS]
for yi, v in zip(y + (1 - 2) * h, pxvals):
    axf.text(v + 0.15, yi, str(v), va="center", fontsize=8,
             color="#0F6E6B", fontweight="bold")
axf.axhspan(-0.6, 2.6, color="#F5E9D0", alpha=0.7, zorder=0)
axf.text(10.4, 1.0, "clinically\ndecisive\nfields", fontsize=8.5,
         color="#7A5C1E", va="center", ha="left")
axf.set_yticks(y)
axf.set_yticklabels([f.replace("_", " ") for f in FIELDS], fontsize=8.5)
axf.set_xlim(0, 11.8)
axf.set_xlabel("datasets answered, of 10\n(value or explicit abstention)", fontsize=8.5)
axf.set_title("Field answerability", fontsize=11)
axf.legend(fontsize=7.5, loc="lower right", framealpha=0.95)
axv = axes[4]
srcs = ["bigbio", "HAMLET"]
p_ = [validity[s]["pass"] for s in srcs]; f_ = [validity[s]["fail"] for s in srcs]
u_ = [validity[s]["unavail"] for s in srcs]
axv.bar(srcs, p_, color="#2F8C72", label="passed")
axv.bar(srcs, f_, bottom=p_, color="#9D2235", label="failed")
axv.bar(srcs, u_, bottom=[a + b for a, b in zip(p_, f_)], color="#CBD2D9", label="unavailable")
for i, s in enumerate(srcs):
    axv.text(i, len(PXDS) + .15, f"{validity[s]['pass']}/{len(PXDS)}",
             ha="center", fontsize=10, fontweight="bold")
axv.set_ylim(0, len(PXDS) + 1); axv.set_title("Structural validity\n(parse_sdrf)", fontsize=11)
axv.set_ylabel("SDRFs (of 10)"); axv.legend(fontsize=8, loc="center right")
handles = [plt.Rectangle((0, 0), 1, 1, color=C[k]) for k in (3, 2, 1, 0)]
fig.legend(handles, ["value produced / asserted", "explicit NA / abstained",
                     "not produced", "artifact/source unavailable"],
           loc="lower center", ncol=4, fontsize=9)
fig.suptitle("Experiment A-extended — descriptive coverage + structural validity, "
             "retrospective 10-dataset breast-cancer set (availability-selected). "
             "NOT correctness-scored; pxEnrich emits native assertions, not SDRFs "
             "(no validity bar by design).", fontsize=10)
fig.tight_layout(rect=[0, 0.07, 1, 0.92])
fig.savefig(f"{HERE}/retro10_figure.png", dpi=200)
print("saved:", f"{HERE}/retro10_figure.png")
for name in systems:
    n = sum(1 for px in PXDS for f in ("er_status", "her2_status", "subtype")
            if systems[name][px][f] >= 2)
    print(f"{name.splitlines()[0]}: ER/HER2/subtype cells answered (incl. explicit NA): {n}/30")
