#!/usr/bin/env python3
"""Standard adjudication workflow CLI. Run from repo root:
    python analysis/run_adjudication.py
Reindexes to the exact 12 calibration items; withholds final statistics until
every duplicate judgment has an explicit, non-empty resolution; separates the
instructor DECISIONS file (never regenerated) from the AUTOGEN report."""
import json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pandas as pd
from agreement_metrics import (load_submissions, calibration_matrix, engine_labels,
                               percent_agreement, OUTPUT_DIR)
import adjudication_tools as adj

DUP_RESOLUTIONS = os.path.join(OUTPUT_DIR, "duplicate_resolutions_local.tsv")


def unresolved_duplicates(duplicates, resolutions_path=DUP_RESOLUTIONS):
    """Each duplicate (curator, accession, field) needs a matching line with a
    non-empty 4th column (the resolution) in the local resolutions file."""
    resolved = set()
    if os.path.exists(resolutions_path):
        with open(resolutions_path) as fh:
            for ln in fh:
                if ln.strip() and not ln.startswith("#"):
                    parts = ln.rstrip("\n").split("\t")
                    if len(parts) >= 4 and parts[3].strip():
                        resolved.add((parts[0], parts[1], parts[2]))
    return [d for d in duplicates
            if (d["curator"], d["accession"], d["field"]) not in resolved]


def main():
    sha = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True,
                         text=True).stdout.strip()
    df = load_submissions()
    idx = pd.MultiIndex.from_tuples(adj.EXPECTED_ITEMS, names=["accession", "field"])
    matrix = calibration_matrix(df).reindex(idx)
    val = adj.validate_calibration(df)

    pending = unresolved_duplicates(val["duplicates"])
    stats_withheld = bool(pending)
    if stats_withheld:
        print(f"DUPLICATE JUDGMENTS UNRESOLVED: {len(pending)} of "
              f"{len(val['duplicates'])}. Final statistics WITHHELD until each has "
              f"a non-empty resolution line in {DUP_RESOLUTIONS} "
              f"(curator<TAB>accession<TAB>field<TAB>resolution). "
              f"Adjudication table still generated.")

    eng = engine_labels(set(df["accession"].dropna()))
    table, auto_path = adj.full_adjudication_table(matrix, eng, df)

    report = {"input_commit": sha,
              "curators_with_data": len(val["curators"]),
              "curators_complete": sorted(c for c, v in val["curators"].items()
                                          if v["complete"]),
              "n_duplicates": len(val["duplicates"]),
              "n_duplicates_unresolved": len(pending),
              "table_rows": len(table),
              "row_types": table["row_type"].value_counts().to_dict(),
              "regenerable_report": auto_path}
    if not stats_withheld:
        report["percent_agreement_mean"] = percent_agreement(
            matrix.dropna(how="all"))["mean"]
        report["sensitivity"] = adj.sensitivity_analysis(matrix)
        report["leave_one_out"] = adj.leave_one_out(matrix)
        report["diagnostic_stratification_note"] = adj.diagnostic_stratification(
            df, eng)["interpretation"]
    else:
        report["statistics"] = "WITHHELD pending duplicate resolution"
    out = os.path.join(OUTPUT_DIR, "adjudication_run_report.json")
    with open(out, "w") as fh:
        json.dump(report, fh, indent=2, default=str)
    print(json.dumps(report, indent=2, default=str))
    print(f"full report: {out}")


if __name__ == "__main__":
    main()
