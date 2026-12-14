"""Inter-annotator agreement and source_step-stratified analysis for the
pxEnrich calibration benchmark.

Read-only over `submissions/` and `data/seed/` — this module never writes to,
or depends on mutating, any frozen artifact (PIPELINE_LOCK.md §B). All outputs
go to `analysis/output/`.

Blinding note: this analysis is for use at/after adjudication, once all
calibration sets are committed. It computes agreement on STATUS labels
(the six assertion states); value-level comparison is reported descriptively,
never as a score, because free-text values need human adjudication.

Scope honesty: Fleiss' kappa requires the same raters on every item, so kappa
is computed on the subset of curators with a COMPLETE calibration set, and the
result is always reported together with that scope string. Percent agreement
is additionally reported pairwise over whatever overlap exists.
"""
from __future__ import annotations

import glob
import itertools
import json
import os
import sys
from collections import Counter, defaultdict

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, REPO)

from pxenrich.extraction import extract_assertions  # noqa: E402
from pxenrich.models import DatasetRecord  # noqa: E402

SUBMISSIONS_DIR = os.path.join(REPO, "submissions")
SEED_PATH = os.path.join(REPO, "data", "seed", "seed_datasets.json")
OUTPUT_DIR = os.path.join(HERE, "output")

# The two shared calibration accessions (docs/accession_assignments.md v2.1).
CALIBRATION_ACCESSIONS = ("PXD046327", "PXD037256")

# The six benchmark fields (tests/benchmark/benchmark_schema.json).
FIELDS = (
    "disease_context", "organism_context", "sample_type",
    "subtype", "er_status", "her2_status",
)
VALID_STATUSES = {
    "asserted", "unknown", "mixed", "conflicting", "abstained", "not_evaluable",
}
# Form 3 / adjudication error taxonomy (tags applied by the adjudicator).
ERROR_TAXONOMY = (
    "keyword_only_evidence", "mixed_species_pdx", "missing_supplement",
    "wrong_granularity", "factor_vs_characteristic",
    "negation_or_hedging_miss", "step5_publication_required", "engine_bug",
    "abstention_depth", "none",
)


# ---------------------------------------------------------------------------
# Loading
# ---------------------------------------------------------------------------

def parse_source_step(value):
    """Return source_step as an int, or None when it is missing or is not a whole
    number. A student may write a word such as "unknown"; that record is kept and
    falls in the "unstated" band, and the student's file is never changed."""
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(str(value).strip())
    except ValueError:
        return None
    return int(number) if number.is_integer() else None


def load_submissions(sub_dir: str = SUBMISSIONS_DIR) -> pd.DataFrame:
    """Load every student JSONL under submissions/<folder>/ into one frame.

    Tolerant by design: missing folders, empty folders (e.g. a calibration not
    yet on main), blank lines, and placeholder records (empty/None status --
    scaffold rows for not-yet-labeled accessions) are all handled, never fatal.
    """
    rows = []
    for folder in sorted(os.listdir(sub_dir)):
        fdir = os.path.join(sub_dir, folder)
        if not os.path.isdir(fdir):
            continue
        for path in sorted(glob.glob(os.path.join(fdir, "*.jsonl"))):
            with open(path, encoding="utf-8") as fh:
                for lineno, line in enumerate(fh, 1):
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        r = json.loads(line)
                    except json.JSONDecodeError:
                        rows.append({"curator_folder": folder, "parse_error": True,
                                     "file": os.path.basename(path), "line": lineno})
                        continue
                    status = (r.get("expected_status") or "").strip().lower() or None
                    step = r.get("source_step")
                    rows.append({
                        "curator_folder": folder,
                        "file": os.path.basename(path),
                        "line": lineno,
                        "accession": r.get("accession"),
                        "field": r.get("field"),
                        "status": status,
                        "value": (r.get("expected_value") or None),
                        "source_step": parse_source_step(step),
                        "evidence_quote": r.get("evidence_quote"),
                        "rationale": r.get("rationale"),
                        "set": r.get("set"),
                        "parse_error": False,
                    })
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    df["is_placeholder"] = df["status"].isna()
    df["is_valid"] = (~df["is_placeholder"]) & df["status"].isin(VALID_STATUSES) \
        & df["field"].isin(FIELDS) & (~df["parse_error"])
    return df


def student_folders(sub_dir: str = SUBMISSIONS_DIR) -> list[str]:
    return sorted(
        d for d in os.listdir(sub_dir)
        if os.path.isdir(os.path.join(sub_dir, d))
    )


# ---------------------------------------------------------------------------
# 1. Completeness
# ---------------------------------------------------------------------------

def completeness_summary(df: pd.DataFrame, sub_dir: str = SUBMISSIONS_DIR) -> pd.DataFrame:
    """Per-curator: files present, labeled vs placeholder records, calibration
    coverage. Folders with no JSONL (pending students) appear with zeros."""
    out = []
    labeled = df[df["is_valid"]] if not df.empty else df
    for folder in student_folders(sub_dir):
        sub = labeled[labeled["curator_folder"] == folder] if not labeled.empty else labeled
        allrec = df[df["curator_folder"] == folder] if not df.empty else df
        cal = sub[sub["accession"].isin(CALIBRATION_ACCESSIONS)] if not sub.empty else sub
        out.append({
            "curator": folder,
            "jsonl_present": bool(glob.glob(os.path.join(sub_dir, folder, "*.jsonl"))),
            "records_total": 0 if allrec.empty else len(allrec),
            "records_labeled": 0 if sub.empty else len(sub),
            "records_placeholder": 0 if allrec.empty else int(allrec["is_placeholder"].sum()),
            "calibration_labeled": 0 if cal.empty else len(cal),
            "calibration_complete": (0 if cal.empty else len(cal)) == len(CALIBRATION_ACCESSIONS) * len(FIELDS),
            "accessions_labeled": 0 if sub.empty else sub["accession"].nunique(),
        })
    return pd.DataFrame(out)


def per_field_counts(df: pd.DataFrame) -> pd.DataFrame:
    """Labeled-record counts per curator x field (calibration scope)."""
    cal = df[df["is_valid"] & df["accession"].isin(CALIBRATION_ACCESSIONS)]
    if cal.empty:
        return pd.DataFrame()
    return cal.pivot_table(index="curator_folder", columns="field",
                           values="status", aggfunc="count").fillna(0).astype(int)


# ---------------------------------------------------------------------------
# 2. Agreement
# ---------------------------------------------------------------------------

def calibration_matrix(df: pd.DataFrame) -> pd.DataFrame:
    """Items (accession x field) as rows, curators as columns, STATUS as cells.
    Duplicate labels for one item by one curator keep the last occurrence."""
    cal = df[df["is_valid"] & df["accession"].isin(CALIBRATION_ACCESSIONS)]
    if cal.empty:
        return pd.DataFrame()
    cal = cal.drop_duplicates(subset=["curator_folder", "accession", "field"], keep="last")
    return cal.pivot(index=["accession", "field"], columns="curator_folder", values="status")


def percent_agreement(matrix: pd.DataFrame) -> dict:
    """Per-item pairwise percent agreement over available raters (>=2), plus
    the overall mean and the unanimous-item count. Missing raters simply drop
    out of that item's pairs — scope is reported, nothing is imputed."""
    per_item = {}
    for item, row in matrix.iterrows():
        labels = row.dropna().tolist()
        if len(labels) < 2:
            continue
        pairs = list(itertools.combinations(labels, 2))
        per_item[item] = sum(a == b for a, b in pairs) / len(pairs)
    if not per_item:
        return {"per_item": {}, "mean": None, "n_items": 0, "n_unanimous": 0}
    return {
        "per_item": per_item,
        "mean": float(np.mean(list(per_item.values()))),
        "n_items": len(per_item),
        "n_unanimous": sum(1 for v in per_item.values() if v == 1.0),
    }


def pairwise_agreement_table(matrix: pd.DataFrame) -> pd.DataFrame:
    """Curator x curator percent agreement on their overlapping items."""
    curators = list(matrix.columns)
    tbl = pd.DataFrame(index=curators, columns=curators, dtype=float)
    for a, b in itertools.combinations(curators, 2):
        both = matrix[[a, b]].dropna()
        if len(both):
            v = float((both[a] == both[b]).mean())
            tbl.loc[a, b] = tbl.loc[b, a] = round(v, 3)
    for c in curators:
        tbl.loc[c, c] = 1.0
    return tbl


def fleiss_kappa(matrix: pd.DataFrame) -> dict:
    """Fleiss' kappa (Fleiss 1971) on the status labels.

    Requires equal raters per item, so it is computed on the subset of
    curators with a label for EVERY calibration item; the returned dict states
    that scope explicitly. Returns kappa=None (with the reason) when fewer
    than 2 complete raters exist — a stated gap, never an invented score.
    """
    complete = [c for c in matrix.columns if matrix[c].notna().all()]
    scope = (f"{len(complete)} curators with complete calibration sets "
             f"({', '.join(complete)}) x {len(matrix)} items")
    if len(complete) < 2:
        return {"kappa": None, "scope": scope,
                "reason": "needs >=2 curators with complete calibration sets"}
    sub = matrix[complete]
    cats = sorted(VALID_STATUSES)
    counts = np.array([[int((row == c).sum()) for c in cats] for _, row in sub.iterrows()])
    n = len(complete)
    P_i = (np.square(counts).sum(axis=1) - n) / (n * (n - 1))
    P_bar = P_i.mean()
    p_j = counts.sum(axis=0) / counts.sum()
    P_e = float(np.square(p_j).sum())
    if P_e >= 1.0:
        return {"kappa": None, "P_bar": round(float(P_bar), 3), "P_e": 1.0,
                "n_raters": n, "scope": scope,
                "reason": "kappa undefined: all ratings fall in a single category "
                          "(no chance variation); report percent agreement instead"}
    kappa = (P_bar - P_e) / (1 - P_e)
    return {"kappa": round(float(kappa), 3), "P_bar": round(float(P_bar), 3),
            "P_e": round(P_e, 3), "n_raters": n, "scope": scope}


def value_variants(df: pd.DataFrame) -> pd.DataFrame:
    """Descriptive: for items where raters agree on an assertable status
    (asserted/mixed), list the distinct normalized values recorded. For human
    adjudication reading — not a score ('Breast Cancer' vs 'breast cancer'
    should not count as disagreement without a human looking)."""
    cal = df[df["is_valid"] & df["accession"].isin(CALIBRATION_ACCESSIONS)
             & df["status"].isin(["asserted", "mixed"])]
    if cal.empty:
        return pd.DataFrame()
    cal = cal.assign(norm_value=cal["value"].fillna("").str.strip().str.lower())
    g = (cal.groupby(["accession", "field"])["norm_value"]
         .agg(lambda s: sorted(set(v for v in s if v))).reset_index())
    g["n_variants"] = g["norm_value"].str.len()
    return g.rename(columns={"norm_value": "distinct_values"})


# ---------------------------------------------------------------------------
# 3. Engine comparison + source_step stratification
# ---------------------------------------------------------------------------

def engine_labels(accessions=None) -> pd.DataFrame:
    """Run the frozen rule:v0.1 engine over the committed seed snapshot.

    Honest caveat carried into every report: the seed snapshot holds the
    metadata committed to the repo (some records lack descriptions students
    saw on the live PRIDE pages), so engine-vs-student differences partly
    reflect snapshot sparsity as well as rule behavior.
    """
    with open(SEED_PATH, encoding="utf-8") as fh:
        seed = json.load(fh)
    seed = seed.get("datasets", seed) if isinstance(seed, dict) else seed
    allowed = set(DatasetRecord.__dataclass_fields__)
    rows = []
    for raw in seed:
        if accessions and raw.get("accession") not in accessions:
            continue
        rec = DatasetRecord(**{k: v for k, v in raw.items() if k in allowed})
        for a in extract_assertions(rec):
            if a.field in FIELDS:
                rows.append({"accession": a.dataset_accession, "field": a.field,
                             "engine_status": a.status.value,
                             "engine_value": a.value,
                             "engine_quote": a.evidence_text,
                             "engine_source": getattr(a.source_type, "value", a.source_type)})
    return pd.DataFrame(rows)


def stratify_by_source_step(df: pd.DataFrame, engine: pd.DataFrame) -> pd.DataFrame:
    """Annotator records joined to engine output, grouped by source_step band:
    steps 1-4 = repository-metadata reachable (engine disagreements here are
    candidate engine bugs); step 5 = publication escalation (engine
    disagreements here are evidence-coverage gaps, NOT engine errors)."""
    lab = df[df["is_valid"]].merge(engine, on=["accession", "field"], how="left")
    if lab.empty:
        return pd.DataFrame()
    lab["step_band"] = np.where(lab["source_step"].isna(), "unstated",
                        np.where(lab["source_step"] >= 5, "step 5 (publication)",
                                 "steps 1-4 (metadata)"))
    lab["status_match"] = lab["status"] == lab["engine_status"]
    g = lab.groupby("step_band").agg(
        n_records=("status", "size"),
        n_curators=("curator_folder", "nunique"),
        pct_status_match_vs_engine=("status_match", "mean"),
        statuses=("status", lambda s: dict(Counter(s))),
    ).reset_index()
    g["pct_status_match_vs_engine"] = (g["pct_status_match_vs_engine"] * 100).round(1)
    return g


# ---------------------------------------------------------------------------
# 4. Adjudication prep
# ---------------------------------------------------------------------------

def disagreement_report(matrix: pd.DataFrame, engine: pd.DataFrame,
                        out_dir: str = OUTPUT_DIR) -> pd.DataFrame:
    """CSV of every non-unanimous calibration item (plus engine column) and a
    ready-to-paste GitHub-issue stub per item. Student files untouched."""
    os.makedirs(out_dir, exist_ok=True)
    eng = engine.set_index(["accession", "field"]) if not engine.empty else None
    rows, stubs = [], []
    for item, row in matrix.iterrows():
        labels = row.dropna()
        if len(labels) < 2 or labels.nunique() == 1:
            continue
        acc, field = item
        e = eng.loc[item] if eng is not None and item in eng.index else None
        rows.append({"accession": acc, "field": field,
                     **{c: labels.get(c, "") for c in matrix.columns},
                     "engine_status": None if e is None else e["engine_status"],
                     "adjudicated_status": "", "adjudicated_value": "",
                     "error_tags": "", "form3_rationale": ""})
        curator_rows = "\n".join(
            f"| {c} | {labels[c]} |" for c in labels.index)
        stubs.append(
            f"### Adjudication: {acc} / {field}\n\n"
            f"| Curator | Status |\n|---|---|\n{curator_rows}\n\n"
            f"**Engine (rule:v0.1):** "
            f"{'n/a' if e is None else e['engine_status']}"
            f"{'' if e is None or not e['engine_value'] else ' / ' + str(e['engine_value'])}\n\n"
            f"Reply with your verbatim quote, its source step, and your reading. "
            f"Reversals argued from quotes earn the adjudication credit.\n\n"
            f"**Adjudicated answer:** _(status/value, one-sentence rationale, "
            f"error tags from: {', '.join(ERROR_TAXONOMY)})_\n")
    out = pd.DataFrame(rows)
    out.to_csv(os.path.join(out_dir, "calibration_disagreements.csv"), index=False)
    with open(os.path.join(out_dir, "adjudication_issue_stubs.md"), "w", encoding="utf-8") as fh:
        fh.write(f"# Calibration adjudication stubs ({len(stubs)} items)\n\n"
                 + "\n---\n\n".join(stubs))
    return out


def run_all(out_dir: str = OUTPUT_DIR) -> dict:
    """One-call pipeline used by the notebook and by CLI execution."""
    os.makedirs(out_dir, exist_ok=True)
    df = load_submissions()
    comp = completeness_summary(df)
    matrix = calibration_matrix(df)
    pa = percent_agreement(matrix) if not matrix.empty else None
    kap = fleiss_kappa(matrix) if not matrix.empty else None
    eng = engine_labels(set(df["accession"].dropna()) if not df.empty else None)
    strat = stratify_by_source_step(df, eng) if not df.empty else pd.DataFrame()
    dis = disagreement_report(matrix, eng, out_dir) if not matrix.empty else pd.DataFrame()
    comp.to_csv(os.path.join(out_dir, "completeness.csv"), index=False)
    if not matrix.empty:
        matrix.to_csv(os.path.join(out_dir, "calibration_matrix.csv"))
        pairwise_agreement_table(matrix).to_csv(os.path.join(out_dir, "pairwise_agreement.csv"))
    if not strat.empty:
        strat.to_csv(os.path.join(out_dir, "source_step_stratification.csv"), index=False)
    return {"frame": df, "completeness": comp, "matrix": matrix,
            "percent_agreement": pa, "fleiss": kap, "engine": eng,
            "stratification": strat, "disagreements": dis}


if __name__ == "__main__":
    res = run_all()
    print(res["completeness"].to_string(index=False))
    if res["percent_agreement"]:
        pa = res["percent_agreement"]
        print(f"\nPercent agreement (status-level): mean {pa['mean']:.3f} "
              f"over {pa['n_items']} items; unanimous {pa['n_unanimous']}/{pa['n_items']}")
    if res["fleiss"]:
        k = res["fleiss"]
        print(f"Fleiss' kappa: {k.get('kappa')}  [{k['scope']}]"
              + (f"  (reason: {k['reason']})" if "reason" in k else ""))
    if not res["stratification"].empty:
        print("\nsource_step stratification:")
        print(res["stratification"].to_string(index=False))
    print(f"\nOutputs written to {OUTPUT_DIR}/")
