#!/usr/bin/env python3

import csv
import sys

path = "comparison/validation_set/eligibility_review_queue.tsv"

with open(path, encoding="utf-8") as f:
    rows = list(csv.DictReader(f, delimiter="\t"))

if len(sys.argv) == 1:
    print(f"{len(rows)} candidates")
    print("Usage:")
    print("  python comparison/validation_set/show_review_candidate.py PXD######")
    sys.exit(0)

wanted = sys.argv[1]

for r in rows:
    if r["accession"] == wanted:
        print("=" * 80)
        print("ACCESSION:", r["accession"])
        print("REPOSITORY:", r["repository"])
        print("PRIDE TITLE:", r["pride_title"])
        print("PRIDE SPECIES:", r["pride_species"])
        print("PRIDE KEYWORDS:", r["pride_keywords"])
        print("PUBMED:", r["pubmed_ids"])
        print("DOI:", r["dois"])
        print()
        print("DESCRIPTION:")
        print(r["pride_description"] or "<none>")
        print()
        print("RELATED PROJECT FIELDS:")
        print(r["possible_related_project_fields"] or "<none>")
        print("=" * 80)
        break
else:
    print("Not found:", wanted)
