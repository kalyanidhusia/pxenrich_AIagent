#!/usr/bin/env python3
"""Deterministic independent-validation-set selection (COMPARISON_PROTOCOL §2C).

Eligible pool: breast-cancer accessions in the committed seed corpus.
Exclusions (per protocol): every accession assigned to students, used in docs/
examples/quiz, in the regression set, in the external artifact set, or named in
the comparison panel. Selection: fixed seed, sorted pool, random.sample.
Commit this script and its outputs BEFORE reviewing any selected accession.
"""
import json, random, re, glob, sys

SEED = 20270106
TARGET = 12
seedfile = json.load(open("data/seed/seed_datasets.json"))
recs = seedfile.get("datasets", seedfile) if isinstance(seedfile, dict) else seedfile
pool = {r["accession"] for r in recs}

excluded = set()
# every PXD mentioned anywhere in docs/, tests/, submissions/, comparison/ is tainted
for path in glob.glob("docs/*.md") + glob.glob("tests/benchmark/*") + \
            glob.glob("submissions/*/*") + glob.glob("comparison/**/*", recursive=True):
    try:
        excluded |= set(re.findall(r"PXD\d{6}", open(path, errors="ignore").read()))
    except (IsADirectoryError, UnicodeDecodeError):
        pass

eligible = sorted(pool - excluded)
print(f"pool={len(pool)} excluded_overlap={len(pool & excluded)} eligible={len(eligible)}")
if len(eligible) < TARGET:
    sys.exit(f"Only {len(eligible)} eligible accessions (<{TARGET}): widen the pool "
             f"via a prospective PRIDE query amendment, do NOT relax exclusions.")
rng = random.Random(SEED)
chosen = sorted(rng.sample(eligible, TARGET))
open("comparison/validation_set/eligible_manifest.txt", "w").write("\n".join(eligible) + "\n")
open("comparison/validation_set/selected_validation_set.txt", "w").write("\n".join(chosen) + "\n")
print("SELECTED:", *chosen, sep="\n  ")
