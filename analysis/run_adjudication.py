#!/usr/bin/env python3
"""Standard adjudication workflow CLI.  Run from repo root:
    python analysis/run_adjudication.py
Reindexes the matrix to the exact 12 calibration items, gates final statistics
on explicit duplicate resolution, and writes all reports to analysis/output/.
Instructor decisions (calibration_adjudication_DECISIONS.csv) are never
regenerated; the AUTOGEN report refreshes freely."""
import json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pandas as pd
from agreement_metrics import (load_submissions, calibration_matrix, engine_labels,
                               percent_agreement, OUTPUT_DIR)
import adjudication_tools as adj

DUP_RESOLUTIONS = os.path.join(OUTPUT_DIR, "duplicate_resolutions_local.tsv")

def main():
    sha = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True,
                         text=True).stdout.strip()
    df = load_submissions()
    idx = pd.MultiIndex.from_tuples(adj.EXPECTED_ITEMS, names=["accession", "field"])
    matrix = calibration_matrix(df).reindex(idx)          # exactly 12 rows, always
    val = adj.validate_calibration(df)

    # Duplicate gate: final statistics require explicit, documented resolution.
    stats_withheld = False
    if val["duplicates"] and not os.path.exists(DUP_RESOLUTIONS):
        stats_withheld = True
        print(f"DUPLICATE JUDGMENTS PRESENT ({len(val['duplicates'])}). Final "
              f"statistics are WITHHELD until each is explicitly resolved in "
              f"{DUP_RESOLUTIONS} (curator<TAB>accession<TAB>field<TAB>resolution). "
              f"The adjudication table is still generated.")

    table, auto_path = adj.full_adjudication_table(matrix, engine_labels(
        set(df["accession"].dropna())), df)

    report = {"input_commit": sha,
              "curators_with_data": len(val["curators"]),
              "curators_complete": sorted(c for c, v in val["curators"].items()
                                          if v["complete"]),
              "duplicates": val["duplicates"],
              "table_rows": len(table),
              "row_types": table["row_type"].value_counts().to_dict(),
              "regenerable_report": auto_path}
    if not stats_withheld:
        report["percent_agreement"] = percent_agreement(matrix.dropna(how="all"))["mean"]
        report["sensitivity"] = adj.sensitivity_analysis(matrix)
        report["leave_one_out"] = adj.leave_one_out(matrix)
        report["diagnostic_stratification"] = adj.diagnostic_stratification(
            df, engine_labels(set(df["accession"].dropna())))["interpretation"]
    else:
        report["statistics"] = "WITHHELD pending duplicate resolution"
    out = os.path.join(OUTPUT_DIR, "adjudication_run_report.json")
    with open(out, "w") as fh:
        json.dump(report, fh, indent=2, default=str)
    print(json.dumps({k: v for k, v in report.items()
                      if k not in ("duplicates",)}, indent=2, default=str))
    print(f"full report: {out}")

if __name__ == "__main__":
    main()
