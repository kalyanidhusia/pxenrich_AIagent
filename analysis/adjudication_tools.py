"""Adjudication-support tools for the calibration round (Friday adjudication).

Additive module. Reads submissions/ and data/seed/ READ-ONLY; writes only to
analysis/output/. Deviation-sensitivity flags are loaded from an UNCOMMITTED
local file so no individual deviation details enter the repository or its
outputs beyond anonymous counts.
"""
from __future__ import annotations
import os
import pandas as pd

from agreement_metrics import (CALIBRATION_ACCESSIONS, FIELDS, OUTPUT_DIR,
                               fleiss_kappa, value_variants)

EXPECTED_ITEMS = [(a, f) for a in CALIBRATION_ACCESSIONS for f in FIELDS]  # 12
DEVIATIONS_LOCAL = os.path.join(OUTPUT_DIR, "deviations_local.tsv")  # gitignored


# ---- 2. Completeness vs the exact 12 items + explicit duplicate report ----
def validate_calibration(df: pd.DataFrame) -> dict:
    cal = df[df["is_valid"] & df["accession"].isin(CALIBRATION_ACCESSIONS)]
    report = {"expected_items": len(EXPECTED_ITEMS), "curators": {}, "duplicates": []}
    for cur, sub in cal.groupby("curator_folder"):
        have = set(zip(sub["accession"], sub["field"]))
        missing = sorted(set(EXPECTED_ITEMS) - have)
        dups = (sub.groupby(["accession", "field"]).size()
                   .loc[lambda s: s > 1])
        for (a, f), n in dups.items():
            report["duplicates"].append(
                {"curator": cur, "accession": a, "field": f, "n_judgments": int(n),
                 "handling": "last occurrence used in matrix (documented, not silent)"})
        report["curators"][cur] = {
            "items_present": len(have), "complete": not missing,
            "missing_items": [f"{a}/{f}" for a, f in missing]}
    return report


# ---- 4+7. Full 12-item adjudication table, overwrite-protected ----
def full_adjudication_table(matrix: pd.DataFrame, engine: pd.DataFrame,
                            df: pd.DataFrame,
                            out_dir: str = OUTPUT_DIR) -> tuple[pd.DataFrame, str]:
    eng = engine.set_index(["accession", "field"]) if not engine.empty else None
    vv = value_variants(df)
    vmap = {} if vv.empty else {(r.accession, r.field): r.distinct_values
                                for r in vv.itertuples()}
    rows = []
    for item in EXPECTED_ITEMS:
        acc, field = item
        labels = matrix.loc[item].dropna() if item in matrix.index else pd.Series(dtype=object)
        values = vmap.get(item, [])
        e = eng.loc[item] if eng is not None and item in eng.index else None
        status_disagree = labels.nunique() > 1
        value_disagree = len(values) > 1
        n_r = int(labels.notna().sum())
        row_type = ("insufficient_ratings" if n_r < 2
                    else "status_disagreement" if status_disagree
                    else "value_variants_only" if value_disagree
                    else "unanimous_confirm")
        rows.append({
            "accession": acc, "field": field, "row_type": row_type,
            **{c: labels.get(c, "") for c in matrix.columns},
            "n_raters": n_r,
            "n_distinct_status": int(labels.nunique()),
            "distinct_values": "; ".join(values),
            "engine_status": "ENGINE_OUTPUT_MISSING" if e is None else e["engine_status"],
            "engine_value": "" if e is None else (e["engine_value"] or ""),
            "adjudicated_status": "", "adjudicated_value": "",
            "error_tags": "", "form3_rationale": "", "adjudicator": "", "date": ""})
    out = pd.DataFrame(rows)
    os.makedirs(out_dir, exist_ok=True)
    auto = os.path.join(out_dir, "calibration_adjudication_table.AUTOGEN.csv")
    out.to_csv(auto, index=False)
    decisions = os.path.join(out_dir, "calibration_adjudication_DECISIONS.csv")
    if not os.path.exists(decisions):
        out.to_csv(decisions, index=False)
        print(f"instructor decisions file created (fill this one): {decisions}")
    else:
        print(f"instructor decisions file untouched: {decisions}")
    return out, auto


# ---- 5. Deviation-sensitivity analysis (flags stay local & uncommitted) ----
def sensitivity_analysis(matrix: pd.DataFrame) -> dict:
    flagged = []
    if os.path.exists(DEVIATIONS_LOCAL):
        with open(DEVIATIONS_LOCAL) as fh:
            flagged = [ln.split("\t")[0].strip() for ln in fh
                       if ln.strip() and not ln.startswith("#")]
    primary = fleiss_kappa(matrix)
    primary["role"] = "PRIMARY descriptive analysis (all complete raters)"
    result = {"primary": primary, "n_flagged": len(flagged)}
    kept = [c for c in matrix.columns if c not in flagged]
    if flagged and len(kept) >= 2:
        sens = fleiss_kappa(matrix[kept])
        sens["role"] = (f"sensitivity: excluding {len(flagged)} curator(s) with "
                        f"documented protocol deviations (identities in local file only)")
        result["sensitivity_excluding_flagged"] = sens
    elif flagged:
        result["sensitivity_excluding_flagged"] = {
            "kappa": None, "reason": "fewer than 2 unflagged complete raters"}
    else:
        result["note"] = (f"no deviation flags found at {DEVIATIONS_LOCAL}; "
                          "create it locally (curator_folder<TAB>reason per line, "
                          "never committed) to enable the sensitivity arm")
    return result


# ---- 6. Diagnostic stratification; engine-missing reported separately ----
def diagnostic_stratification(df: pd.DataFrame, engine: pd.DataFrame) -> dict:
    lab = df[df["is_valid"]].merge(engine, on=["accession", "field"], how="left")
    missing = lab[lab["engine_status"].isna()]
    present = lab[lab["engine_status"].notna()].copy()
    present["step_band"] = present["source_step"].map(
        lambda s: "unstated" if pd.isna(s)
        else ("step 5 (publication)" if s >= 5 else "steps 1-4 (metadata)"))
    present["status_match"] = present["status"] == present["engine_status"]
    g = (present.groupby("step_band")
         .agg(n_records=("status", "size"),
              pct_status_match_vs_engine=("status_match",
                                          lambda s: round(100 * s.mean(), 1)))
         .reset_index())
    return {"interpretation": ("DIAGNOSTIC signal only: step-band disagreement "
                               "suggests where to look (metadata-reachable vs "
                               "publication-escalation); it does NOT by itself "
                               "attribute engine bugs or evidence gaps - that "
                               "attribution happens at adjudication, per item"),
            "stratification": g,
            "engine_output_missing": {
                "n_records": int(len(missing)),
                "items": sorted({(r.accession, r.field)
                                 for r in missing.itertuples()})}}


def leave_one_out(matrix: pd.DataFrame) -> dict:
    """Kappa excluding each complete rater in turn. Exports use anonymous
    R# labels; the identity map is written only to the gitignored output dir."""
    complete = sorted(c for c in matrix.columns if matrix[c].notna().all())
    mapping = {c: f"R{i+1}" for i, c in enumerate(complete)}
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    with open(os.path.join(OUTPUT_DIR, "loo_identity_map_local.tsv"), "w") as fh:
        fh.write("# LOCAL ONLY - never commit.\n")
        for c, r in mapping.items():
            fh.write(f"{r}\t{c}\n")
    out = {}
    for c in complete:
        kept = [x for x in complete if x != c]
        res = (fleiss_kappa(matrix[kept]) if len(kept) >= 2
               else {"kappa": None, "reason": "fewer than 2 remaining raters"})
        out[mapping[c]] = {"kappa": res.get("kappa"), "n_raters": len(kept),
                           "reason": res.get("reason", "")}
    return {"excluded_label -> result": out,
            "note": "anonymous labels; mapping only in loo_identity_map_local.tsv"}
