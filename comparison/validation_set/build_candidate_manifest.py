#!/usr/bin/env python3
"""
Build the prospective independent-validation candidate manifest.

This script DOES NOT select the final validation PXDs.

It:
1. snapshots the complete ProteomeCentral keyword-search result for "breast cancer";
2. restricts the primary validation cohort to PRIDE-hosted PXD records;
3. excludes accessions already mentioned in development/training material on origin/main;
4. excludes explicitly documented study-family companions;
5. leaves remaining candidates as needs_biological_review.

Biological eligibility must be reviewed before random sampling.
"""

from __future__ import annotations

import csv
import datetime as dt
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

# Allow this script to run directly from a source checkout without requiring
# pxEnrich to be installed into the active Python environment.
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from pxenrich.ingest import proteomecentral as pc


QUERY = "breast cancer"
PAGE_SIZE = 100
MAX_PAGES = 20

OUTDIR = ROOT / "comparison" / "validation_set"

RAW_SNAPSHOT = OUTDIR / "candidate_pool_snapshot.json"
MANIFEST = OUTDIR / "candidate_manifest.tsv"
STUDY_EXCLUSIONS = OUTDIR / "study_family_exclusions.tsv"

TAINT_REF = "origin/main"
TAINT_PATHS = ["docs", "tests", "submissions", "comparison"]

PXD_RE = re.compile(r"\bPXD\d{6}\b")


def git(*args: str) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=ROOT,
        text=True,
        capture_output=True,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"git {' '.join(args)} failed:\n{result.stderr.strip()}"
        )
    return result.stdout.strip()


def prior_use_map() -> dict[str, set[str]]:
    """
    Find every PXD mentioned on origin/main in development-facing paths.

    Important:
    We inspect origin/main, not the current PR branch, so generated validation
    outputs cannot taint themselves.
    """
    cmd = [
        "git", "grep", "-n", "-I", "-E", r"PXD[0-9]{6}",
        TAINT_REF, "--", *TAINT_PATHS
    ]
    result = subprocess.run(
        cmd,
        cwd=ROOT,
        text=True,
        capture_output=True,
    )

    # git grep returns 1 when there are simply no matches.
    if result.returncode not in (0, 1):
        raise RuntimeError(result.stderr.strip())

    seen: dict[str, set[str]] = defaultdict(set)

    for line in result.stdout.splitlines():
        # Typical format:
        # origin/main:path/to/file:123:text...
        m = re.match(r"^[^:]+:(.*?):(\d+):(.*)$", line)
        if not m:
            continue

        path, lineno, text = m.groups()

        for accession in PXD_RE.findall(text):
            seen[accession].add(f"{path}:{lineno}")

    return seen


def load_study_exclusions() -> dict[str, dict[str, str]]:
    out = {}

    if not STUDY_EXCLUSIONS.exists():
        return out

    with STUDY_EXCLUSIONS.open(
        newline="", encoding="utf-8"
    ) as handle:
        reader = csv.DictReader(handle, delimiter="\t")

        required = {"accession", "related_to", "reason", "evidence"}
        observed = set(reader.fieldnames or [])
        missing = required - observed

        if missing:
            raise ValueError(
                f"{STUDY_EXCLUSIONS} has invalid TSV header. "
                f"Observed={reader.fieldnames!r}; missing={sorted(missing)}"
            )

        for row in reader:
            accession = row["accession"].strip()
            if accession:
                out[accession] = row

    return out


def flatten_compact(row: dict) -> dict:
    """
    Preserve only metadata needed for eligibility screening.
    No pxEnrich/HAMLET/sdrf-skills output is inspected here.
    """
    return {
        "accession": str(
            row.get("accession")
            or row.get("dataset identifier")
            or row.get("identifier")
            or ""
        ).strip(),
        "title": str(row.get("title") or "").strip(),
        "repository": str(row.get("repository") or "").strip(),
        "species": str(row.get("species") or "").strip(),
        "instrument": str(row.get("instrument") or "").strip(),
        "announce_date": str(
            row.get("announce_date")
            or row.get("announceDate")
            or ""
        ).strip(),
        "keywords": str(row.get("keywords") or "").strip(),
    }


def main() -> None:
    OUTDIR.mkdir(parents=True, exist_ok=True)

    main_sha = git("rev-parse", TAINT_REF)

    prior = prior_use_map()
    family = load_study_exclusions()

    print(f"Fetching complete ProteomeCentral query: {QUERY!r}")

    rows = []
    for raw in pc.search_datasets(
        QUERY,
        page_size=PAGE_SIZE,
        max_pages=MAX_PAGES,
    ):
        rec = flatten_compact(raw)

        if not rec["accession"]:
            continue

        rows.append(rec)

    # De-duplicate accession rows deterministically.
    by_accession = {}
    for row in rows:
        by_accession.setdefault(row["accession"], row)

    rows = [
        by_accession[a]
        for a in sorted(by_accession)
    ]

    snapshot = {
        "query": QUERY,
        "retrieved_at": dt.datetime.now(
            dt.timezone.utc
        ).isoformat(),
        "proteomecentral_endpoint":
            "https://proteomecentral.proteomexchange.org/api/proxi/v0.1/datasets",
        "taint_reference": TAINT_REF,
        "taint_reference_sha": main_sha,
        "n_unique_accessions": len(rows),
        "records": rows,
    }

    RAW_SNAPSHOT.write_text(
        json.dumps(snapshot, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    manifest_rows = []

    for row in rows:
        acc = row["accession"]
        repo = row["repository"]

        prior_sources = sorted(prior.get(acc, set()))
        family_info = family.get(acc)

        mechanical_status = "needs_biological_review"
        exclusion_reason = ""

        if not PXD_RE.fullmatch(acc):
            mechanical_status = "exclude_non_pxd"
            exclusion_reason = "Not a PXD accession"

        elif repo.strip().upper() != "PRIDE":
            mechanical_status = "exclude_non_pride"
            exclusion_reason = (
                f"Primary validation cohort restricted to PRIDE; repository={repo}"
            )

        elif prior_sources:
            mechanical_status = "exclude_prior_use"
            exclusion_reason = (
                "Accession already mentioned in development/training/comparison "
                "material on origin/main"
            )

        elif family_info:
            mechanical_status = "exclude_study_family"
            exclusion_reason = family_info["reason"]

        title_lower = row["title"].lower()
        keywords_lower = row["keywords"].lower()

        manifest_rows.append({
            "accession": acc,
            "repository": repo,
            "species": row["species"],
            "title": row["title"],
            "keywords": row["keywords"],
            "announce_date": row["announce_date"],
            "title_mentions_breast":
                "yes" if "breast" in title_lower else "no",
            "keywords_mention_breast":
                "yes" if "breast" in keywords_lower else "no",
            "prior_use": "yes" if prior_sources else "no",
            "prior_use_sources": ";".join(prior_sources),
            "study_family_exclusion":
                "yes" if family_info else "no",
            "related_to":
                family_info["related_to"] if family_info else "",
            "mechanical_status": mechanical_status,
            "biological_review": "",
            "final_eligibility": "",
            "exclusion_reason": exclusion_reason,
            "eligibility_evidence": "",
        })

    fields = [
        "accession",
        "repository",
        "species",
        "title",
        "keywords",
        "announce_date",
        "title_mentions_breast",
        "keywords_mention_breast",
        "prior_use",
        "prior_use_sources",
        "study_family_exclusion",
        "related_to",
        "mechanical_status",
        "biological_review",
        "final_eligibility",
        "exclusion_reason",
        "eligibility_evidence",
    ]

    with MANIFEST.open(
        "w",
        newline="",
        encoding="utf-8",
    ) as handle:
        writer = csv.DictWriter(
            handle,
            delimiter="\t",
            fieldnames=fields,
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(manifest_rows)

    print()
    print("===== CANDIDATE POOL =====")
    print(f"ProteomeCentral unique accessions: {len(rows)}")

    repo_counts = Counter(r["repository"] for r in manifest_rows)
    print("\nRepositories:")
    for key, value in sorted(repo_counts.items()):
        print(f"  {key or '<missing>'}: {value}")

    status_counts = Counter(
        r["mechanical_status"]
        for r in manifest_rows
    )
    print("\nMechanical status:")
    for key, value in sorted(status_counts.items()):
        print(f"  {key}: {value}")

    review = [
        r
        for r in manifest_rows
        if r["mechanical_status"] == "needs_biological_review"
    ]

    print(
        f"\nPRIDE candidates requiring biological review: {len(review)}"
    )

    print("\nFirst 20 review candidates:")
    for row in review[:20]:
        print(
            f"  {row['accession']} | "
            f"{row['species']} | "
            f"{row['title'][:100]}"
        )

    print()
    print(f"Wrote: {RAW_SNAPSHOT.relative_to(ROOT)}")
    print(f"Wrote: {MANIFEST.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
