#!/usr/bin/env python3
"""
Build the biological-eligibility review packet for the independent validation set.

Two modes:

  --fetch-live
      Fetch current PRIDE project metadata for every candidate whose
      mechanical_status == needs_biological_review, then freeze those raw
      responses in a JSON snapshot.

  --from-snapshot
      Rebuild the review queue using only the frozen JSON snapshot.
      No network access is required.

This script does NOT score pxEnrich, HAMLET, sdrf-skills, or any other system.
It uses repository metadata only to determine cohort eligibility.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import sys
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from pxenrich.ingest import pride


VALIDATION_DIR = ROOT / "comparison" / "validation_set"

CANDIDATE_MANIFEST = (
    VALIDATION_DIR / "candidate_manifest.tsv"
)

SNAPSHOT_PATH = (
    VALIDATION_DIR / "pride_eligibility_snapshot.json"
)

QUEUE_PATH = (
    VALIDATION_DIR / "eligibility_review_queue.tsv"
)


def sha256(path: Path) -> str:
    h = hashlib.sha256()

    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)

    return h.hexdigest()


def load_candidates() -> list[dict]:
    with CANDIDATE_MANIFEST.open(
        newline="",
        encoding="utf-8",
    ) as handle:
        rows = list(
            csv.DictReader(handle, delimiter="\t")
        )

    required = {
        "accession",
        "repository",
        "species",
        "title",
        "mechanical_status",
    }

    observed = set(rows[0].keys()) if rows else set()
    missing = required - observed

    if missing:
        raise ValueError(
            f"candidate manifest missing columns: "
            f"{sorted(missing)}"
        )

    return [
        row
        for row in rows
        if row["mechanical_status"]
        == "needs_biological_review"
    ]


def fetch_live(candidates: list[dict]) -> dict:
    retrieved_at = dt.datetime.now(
        dt.timezone.utc
    ).isoformat()

    records = {}
    errors = {}

    total = len(candidates)

    for i, row in enumerate(candidates, start=1):
        accession = row["accession"]

        print(
            f"[{i}/{total}] fetching {accession}",
            flush=True,
        )

        try:
            raw = pride.get_project(accession)

            records[accession] = raw

        except Exception as exc:
            errors[accession] = {
                "error_type": type(exc).__name__,
                "message": str(exc),
            }

            print(
                f"  ERROR {accession}: {exc}",
                file=sys.stderr,
                flush=True,
            )

        time.sleep(0.15)

    snapshot = {
        "purpose":
            "Independent-validation biological eligibility review",
        "source":
            "PRIDE Archive REST API v3",
        "endpoint":
            "https://www.ebi.ac.uk/pride/ws/archive/v3/projects/{accession}",
        "retrieved_at": retrieved_at,
        "candidate_manifest":
            str(CANDIDATE_MANIFEST.relative_to(ROOT)),
        "candidate_manifest_sha256":
            sha256(CANDIDATE_MANIFEST),
        "n_requested": len(candidates),
        "n_success": len(records),
        "n_errors": len(errors),
        "records": records,
        "errors": errors,
    }

    SNAPSHOT_PATH.write_text(
        json.dumps(
            snapshot,
            indent=2,
            ensure_ascii=False,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )

    return snapshot


def to_text(value) -> str:
    if value is None:
        return ""

    if isinstance(value, str):
        return value.strip()

    if isinstance(value, (int, float, bool)):
        return str(value)

    if isinstance(value, list):
        values = []

        for item in value:
            if isinstance(item, dict):
                name = (
                    item.get("name")
                    or item.get("value")
                    or item.get("accession")
                )

                if name:
                    values.append(str(name))
                else:
                    values.append(
                        json.dumps(
                            item,
                            ensure_ascii=False,
                            sort_keys=True,
                        )
                    )
            else:
                values.append(str(item))

        return "; ".join(values)

    if isinstance(value, dict):
        return json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
        )

    return str(value)


def extract_related_project_text(raw: dict) -> str:
    """
    Preserve possible relationship/link fields without interpreting them.

    PRIDE schemas evolve, so this deliberately scans field names rather than
    assuming a single fixed relationship key.
    """
    hits = []

    for key, value in raw.items():
        low = key.lower()

        if any(
            token in low
            for token in (
                "related",
                "link",
                "omics",
                "associated",
                "similar",
            )
        ):
            text = to_text(value)

            if text:
                hits.append(f"{key}={text}")

    return " | ".join(hits)


def build_queue(
    candidates: list[dict],
    snapshot: dict,
) -> None:
    raw_records = snapshot.get("records", {})
    errors = snapshot.get("errors", {})

    rows = []

    for candidate in candidates:
        accession = candidate["accession"]

        raw = raw_records.get(accession)

        if raw is None:
            err = errors.get(accession, {})

            rows.append({
                "accession": accession,
                "repository":
                    candidate.get("repository", ""),
                "seed_species":
                    candidate.get("species", ""),
                "seed_title":
                    candidate.get("title", ""),
                "pride_title": "",
                "pride_description": "",
                "pride_species": "",
                "pride_keywords": "",
                "pubmed_ids": "",
                "dois": "",
                "possible_related_project_fields": "",
                "fetch_status": "error",
                "fetch_error":
                    err.get("message", "missing snapshot record"),
                "biological_review": "",
                "final_eligibility": "",
                "exclusion_reason": "",
                "eligibility_evidence": "",
                "reviewer": "",
                "review_date": "",
            })

            continue

        normalized = pride.normalize_project(
            raw,
            snapshot.get("retrieved_at", "")[:10],
        )

        rows.append({
            "accession": accession,
            "repository":
                candidate.get("repository", ""),
            "seed_species":
                candidate.get("species", ""),
            "seed_title":
                candidate.get("title", ""),
            "pride_title":
                normalized.title or "",
            "pride_description":
                normalized.description or "",
            "pride_species":
                normalized.species or "",
            "pride_keywords":
                normalized.keywords or "",
            "pubmed_ids":
                normalized.pubmed_ids or "",
            "dois":
                normalized.dois or "",
            "possible_related_project_fields":
                extract_related_project_text(raw),
            "fetch_status": "ok",
            "fetch_error": "",
            "biological_review": "",
            "final_eligibility": "",
            "exclusion_reason": "",
            "eligibility_evidence": "",
            "reviewer": "",
            "review_date": "",
        })

    fields = [
        "accession",
        "repository",
        "seed_species",
        "seed_title",
        "pride_title",
        "pride_description",
        "pride_species",
        "pride_keywords",
        "pubmed_ids",
        "dois",
        "possible_related_project_fields",
        "fetch_status",
        "fetch_error",
        "biological_review",
        "final_eligibility",
        "exclusion_reason",
        "eligibility_evidence",
        "reviewer",
        "review_date",
    ]

    with QUEUE_PATH.open(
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
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser()

    mode = parser.add_mutually_exclusive_group(
        required=True
    )

    mode.add_argument(
        "--fetch-live",
        action="store_true",
        help="fetch PRIDE metadata and freeze a new snapshot",
    )

    mode.add_argument(
        "--from-snapshot",
        action="store_true",
        help="rebuild review queue from frozen snapshot only",
    )

    args = parser.parse_args()

    candidates = load_candidates()

    print(
        "Candidates requiring biological review:",
        len(candidates),
    )

    if args.fetch_live:
        snapshot = fetch_live(candidates)

    else:
        if not SNAPSHOT_PATH.exists():
            raise SystemExit(
                f"Snapshot not found: {SNAPSHOT_PATH}"
            )

        snapshot = json.loads(
            SNAPSHOT_PATH.read_text(
                encoding="utf-8"
            )
        )

        current_sha = sha256(CANDIDATE_MANIFEST)

        frozen_sha = snapshot.get(
            "candidate_manifest_sha256"
        )

        if current_sha != frozen_sha:
            raise SystemExit(
                "candidate_manifest.tsv has changed since "
                "the PRIDE snapshot was created.\n"
                f"snapshot SHA256: {frozen_sha}\n"
                f"current  SHA256: {current_sha}"
            )

    build_queue(candidates, snapshot)

    print()
    print("===== REVIEW PACKET =====")
    print(
        "snapshot:",
        SNAPSHOT_PATH.relative_to(ROOT),
    )
    print(
        "queue:",
        QUEUE_PATH.relative_to(ROOT),
    )
    print(
        "snapshot SHA256:",
        sha256(SNAPSHOT_PATH),
    )
    print(
        "queue SHA256:",
        sha256(QUEUE_PATH),
    )

    print(
        "successful PRIDE records:",
        snapshot.get("n_success"),
    )

    print(
        "PRIDE fetch errors:",
        snapshot.get("n_errors"),
    )


if __name__ == "__main__":
    main()
