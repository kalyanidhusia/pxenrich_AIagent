"""Synthetic edge-case tests for the adjudication statistics. Run:
   python -m pytest analysis/test_agreement_edges.py -q   (from repo root)"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pandas as pd
from agreement_metrics import fleiss_kappa, CALIBRATION_ACCESSIONS, FIELDS
import adjudication_tools as adj

ITEMS = pd.MultiIndex.from_tuples(adj.EXPECTED_ITEMS, names=["accession", "field"])

def test_kappa_undefined_single_category():
    m = pd.DataFrame({"a": ["asserted"] * 12, "b": ["asserted"] * 12}, index=ITEMS)
    r = fleiss_kappa(m)
    assert r["kappa"] is None and "undefined" in r["reason"]

def test_kappa_insufficient_complete_raters():
    m = pd.DataFrame({"a": ["asserted"] * 12,
                      "b": ["asserted"] * 11 + [None]}, index=ITEMS)
    r = fleiss_kappa(m)
    assert r["kappa"] is None and ">=2" in r["reason"]

def test_kappa_defined_with_variation():
    m = pd.DataFrame({"a": ["asserted"] * 6 + ["unknown"] * 6,
                      "b": ["asserted"] * 6 + ["unknown"] * 5 + ["abstained"]},
                     index=ITEMS)
    r = fleiss_kappa(m)
    assert r["kappa"] is not None

def test_duplicates_reported():
    rows = []
    for a, f in adj.EXPECTED_ITEMS:
        rows.append({"curator_folder": "x", "accession": a, "field": f,
                     "status": "asserted", "is_valid": True, "is_placeholder": False})
    rows.append(dict(rows[0]))  # duplicate judgment for first item
    rep = adj.validate_calibration(pd.DataFrame(rows))
    assert len(rep["duplicates"]) == 1 and rep["duplicates"][0]["n_judgments"] == 2

def test_engine_missing_separated():
    df = pd.DataFrame([{"curator_folder": "x", "accession": "PXD1", "field": "subtype",
                        "status": "asserted", "source_step": 2,
                        "is_valid": True, "is_placeholder": False}])
    eng = pd.DataFrame(columns=["accession", "field", "engine_status", "engine_value"])
    out = adj.diagnostic_stratification(df, eng)
    assert out["engine_output_missing"]["n_records"] == 1

def test_adjudication_table_never_overwrites(tmp_path):
    m = pd.DataFrame({"a": ["asserted"] * 12}, index=ITEMS)
    eng = pd.DataFrame(columns=["accession", "field", "engine_status", "engine_value"])
    df = pd.DataFrame([], columns=["curator_folder", "accession", "field", "status",
                                   "value", "is_valid", "is_placeholder"])
    _, p1 = adj.full_adjudication_table(m, eng, df, out_dir=str(tmp_path))
    _, p2 = adj.full_adjudication_table(m, eng, df, out_dir=str(tmp_path))
    assert p1 != p2 and p2.endswith(".NEW.csv") and os.path.exists(p1)
