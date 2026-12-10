#!/usr/bin/env python3
"""Summarize biology of each breast-evidenced retro candidate from its bigbio
SDRF (local, read-only): organism, disease values, cell lines, tissue, rows."""
import csv, os
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BENCH = os.path.join(os.path.dirname(REPO), "benchmarks")
src = os.path.join(REPO, "comparison", "sdrf_tools", "retro10_candidates.tsv")
rows = [r for r in csv.DictReader(open(src), delimiter="\t") if r["breast_evidence"].strip()]

def col_vals(hdr, data, key):
    idx = [i for i, h in enumerate(hdr) if key in h.lower()]
    vals = set()
    for row in data:
        for i in idx:
            if i < len(row) and row[i].strip():
                vals.add(row[i].strip())
    return sorted(vals)[:4]

out = os.path.join(REPO, "comparison", "sdrf_tools", "retro37_biology.tsv")
with open(out, "w") as o:
    o.write("accession\tanchor\tn_samples\torganism\tdisease\tcell_line\ttissue\n")
    for r in rows:
        p = os.path.join(BENCH, r["bigbio_path"])
        try:
            tab = list(csv.reader(open(p, errors="ignore"), delimiter="\t"))
            hdr, data = [h.lower() for h in tab[0]], tab[1:]
            o.write("\t".join([r["accession"], r["anchor"], str(len(data)),
                "; ".join(col_vals(hdr, data, "characteristics[organism]")),
                "; ".join(col_vals(hdr, data, "characteristics[disease")),
                "; ".join(col_vals(hdr, data, "cell line")),
                "; ".join(col_vals(hdr, data, "organism part"))]) + "\n")
        except Exception as e:
            o.write(f"{r['accession']}\t{r['anchor']}\tREAD_ERROR\t{e}\t\t\t\n")
print("wrote", out)
