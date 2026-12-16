#!/usr/bin/env python3
"""
Conservative eligibility prescreen.

Input:
    eligibility_review_queue.tsv

Output:
    eligibility_prescreen.tsv

This script does NOT assign final eligibility.

It assigns only:
    likely_include
    likely_exclude
    manual_review
    source_api_gap

Final eligibility remains a human-reviewed decision.
"""

from __future__ import annotations

import csv
import re
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]

SRC = ROOT / "comparison" / "validation_set" / "eligibility_review_queue.tsv"
DST = ROOT / "comparison" / "validation_set" / "eligibility_prescreen.tsv"


# High-specificity language indicating that the measured biological system
# itself is breast cancer / breast carcinoma / established breast-cancer model.
INCLUDE_PATTERNS = [
    r"\bbreast cancer\b",
    r"\bbreast carcinoma\b",
    r"\bbreast adenocarcinoma\b",
    r"\bmammary carcinoma\b",
    r"\bmammary tumor\b",
    r"\bmammary tumour\b",
    r"\btriple[- ]negative breast cancer\b",
    r"\bTNBC\b",
]

# Terms that can create false keyword-search hits.
# These do NOT automatically mean exclusion; they trigger manual review unless
# there is stronger evidence that the actual measured material is breast cancer.
AMBIGUOUS_PATTERNS = [
    r"\bbreast milk\b",
    r"\bBRCA1\b",
    r"\bBRCA2\b",
    r"\bbreast cancer risk\b",
    r"\bbreast cancer susceptibility\b",
    r"\bcancer gene\b",
]

# Common established breast-cancer cell/model names.
# These are used only as prescreen evidence, never as final biological truth.
BREAST_MODEL_PATTERNS = [
    r"\bMCF[- ]?7\b",
    r"\bMDA[- ]?MB[- ]?231\b",
    r"\bMDA[- ]?MB[- ]?468\b",
    r"\bT47D\b",
    r"\bBT[- ]?474\b",
    r"\bSK[- ]?BR[- ]?3\b",
    r"\bSUM[- ]?159\b",
    r"\b4T1\b",
]


def matches(patterns, text):
    return [
        p for p in patterns
        if re.search(p, text, flags=re.IGNORECASE)
    ]


with SRC.open(encoding="utf-8", newline="") as f:
    rows = list(csv.DictReader(f, delimiter="\t"))

out = []

for r in rows:
    accession = r["accession"]

    if r["fetch_status"] != "ok":
        out.append({
            "accession": accession,
            "prescreen": "source_api_gap",
            "prescreen_reason":
                "Current PRIDE v3 project endpoint did not return a usable record",
            "matched_evidence": "",
        })
        continue

    title = r["pride_title"] or ""
    description = r["pride_description"] or ""
    keywords = r["pride_keywords"] or ""

    # Stronger evidence comes from title + description.
    narrative = f"{title}\n{description}"

    narrative_hits = matches(INCLUDE_PATTERNS, narrative)
    model_hits = matches(BREAST_MODEL_PATTERNS, narrative)
    ambiguous_hits = matches(AMBIGUOUS_PATTERNS, narrative)

    # Keyword-only breast-cancer hits are deliberately NOT sufficient.
    keyword_hits = matches(INCLUDE_PATTERNS, keywords)

    if narrative_hits and not ambiguous_hits:
        status = "likely_include"
        reason = (
            "PRIDE title/description explicitly identifies breast cancer "
            "as part of the measured biological context"
        )

    elif model_hits and narrative_hits:
        status = "likely_include"
        reason = (
            "PRIDE narrative identifies breast-cancer context and an "
            "established breast-cancer experimental model"
        )

    elif keyword_hits and not narrative_hits:
        status = "manual_review"
        reason = (
            "Breast-cancer terminology occurs in keywords but not clearly "
            "in title/description; keyword-only evidence is insufficient"
        )

    elif ambiguous_hits:
        status = "manual_review"
        reason = (
            "Narrative contains potentially ambiguous breast/BRCA terminology"
        )

    else:
        status = "manual_review"
        reason = (
            "PRIDE metadata does not provide sufficiently specific evidence "
            "for automatic prescreen inclusion"
        )

    matched = sorted(
        set(narrative_hits + model_hits + ambiguous_hits + keyword_hits)
    )

    out.append({
        "accession": accession,
        "prescreen": status,
        "prescreen_reason": reason,
        "matched_evidence": "; ".join(matched),
    })


fields = [
    "accession",
    "prescreen",
    "prescreen_reason",
    "matched_evidence",
]

with DST.open("w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(
        f,
        delimiter="\t",
        fieldnames=fields,
        lineterminator="\n",
    )
    writer.writeheader()
    writer.writerows(out)


print("===== PRESCREEN =====")
print("rows:", len(out))

for k, v in sorted(Counter(r["prescreen"] for r in out).items()):
    print(f"{k:20s} {v}")

print()
print("Output:", DST.relative_to(ROOT))
