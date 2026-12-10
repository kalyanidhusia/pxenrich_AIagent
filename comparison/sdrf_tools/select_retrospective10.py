#!/usr/bin/env python3
"""Select 10 breast-cancer PXDs for the retrospective 3-way comparison.
Selection on artifact AVAILABILITY + biology only, never tool performance.
Single-pass directory indexing (the previous version was accidentally
quadratic). Output: retro10_candidates.tsv + suggested set."""
import glob, json, os, re, sys
from collections import defaultdict

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BENCH = os.path.join(os.path.dirname(REPO), "benchmarks")
ANCHORS = {"PXD002619", "PXD018830", "PXD015790"}
BC_TERMS = ("breast", "mammary", "tnbc", "her2", "triple-negative", "triple negative",
            "mcf-7", "mcf7", "mda-mb", "bt-474", "skbr3", "t47d", "4t1")
PXD = re.compile(r"PXD\d{6}")

# ---- 1. Our annotated corpus ----
ours = set()
for p in glob.glob(os.path.join(REPO, "submissions", "*", "*.jsonl")):
    for line in open(p, errors="ignore"):
        line = line.strip()
        if line:
            try: ours.add(json.loads(line)["accession"])
            except Exception: pass
doc = os.path.join(REPO, "docs", "accession_assignments.md")
if os.path.exists(doc):
    ours |= set(PXD.findall(open(doc, errors="ignore").read()))

seed_meta = {}
sd = json.load(open(os.path.join(REPO, "data", "seed", "seed_datasets.json")))
for r in (sd.get("datasets", sd) if isinstance(sd, dict) else sd):
    kw = r.get("keywords", [])
    kw = " ".join(kw) if isinstance(kw, list) else str(kw)
    seed_meta[r["accession"]] = (r.get("title", ""), kw)

def is_breast_meta(acc):
    t, k = seed_meta.get(acc, ("", ""))
    return any(x in (t + " " + k).lower() for x in BC_TERMS)

# ---- 2. ONE walk per store: accession -> sdrf path ----
def index_sdrfs(root):
    idx = defaultdict(list)
    for dirpath, _dirs, files in os.walk(root):
        for fn in files:
            if fn.endswith(".sdrf.tsv") and "confidence" not in fn:
                m = PXD.search(fn) or PXD.search(dirpath)
                if m:
                    idx[m.group(0)].append(os.path.join(dirpath, fn))
    return idx

print("indexing bigbio ...", flush=True)
big = index_sdrfs(os.path.join(BENCH, "sdrf-annotated-datasets"))
print(f"  {len(big)} accessions with SDRFs", flush=True)
print("indexing HAMLET ...", flush=True)
ham = index_sdrfs(os.path.join(BENCH, "HAMLET"))
print(f"  {len(ham)} accessions with SDRFs", flush=True)

# ---- 3. Intersect + breast screen ----
both = sorted(set(big) & set(ham))
print(f"accessions with BOTH artifacts: {len(both)}", flush=True)

rows = []
for acc in both:
    b = sorted(big[acc])[0]
    breast = ""
    if is_breast_meta(acc):
        breast = "seed_metadata"
    else:
        try:
            if "breast" in open(b, errors="ignore").read().lower():
                breast = "bigbio_sdrf_disease"
        except Exception:
            pass
    rows.append({"accession": acc, "anchor": acc in ANCHORS,
                 "in_our_benchmark": acc in ours, "breast_evidence": breast,
                 "title": seed_meta.get(acc, ("", ""))[0][:70],
                 "bigbio_path": b.replace(BENCH + "/", ""),
                 "hamlet_path": sorted(ham[acc])[0].replace(BENCH + "/", "")})

out_path = os.path.join(REPO, "comparison", "sdrf_tools", "retro10_candidates.tsv")
cols = ["accession", "anchor", "in_our_benchmark", "breast_evidence",
        "title", "bigbio_path", "hamlet_path"]
with open(out_path, "w") as out:
    out.write("\t".join(cols) + "\n")
    for r in rows:
        out.write("\t".join(str(r[c]) for c in cols) + "\n")

bb = [r for r in rows if r["breast_evidence"]]
print(f"  breast-cancer-evidenced pairs: {len(bb)}")
print(f"  of those, in our benchmark:    {sum(1 for r in bb if r['in_our_benchmark'])}")
sel = ([r for r in bb if r["anchor"]]
       + [r for r in bb if not r["anchor"] and r["in_our_benchmark"]]
       + [r for r in bb if not r["anchor"] and not r["in_our_benchmark"]])
print("\nSUGGESTED 10 (anchors -> our-benchmark -> other breast):")
for r in sel[:10]:
    tag = "ANCHOR" if r["anchor"] else ("OURS" if r["in_our_benchmark"] else "public")
    print(f"  {r['accession']}  [{tag}]  breast:{r['breast_evidence'] or '-'}  {r['title']}")
if len(sel) < 10:
    print(f"\nONLY {len(sel)} breast-evidenced pairs — do NOT pad with non-breast; "
          f"report the true count and we decide together.")
print(f"\nfull table: {out_path}")
