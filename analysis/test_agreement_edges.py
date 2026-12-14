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

def _empty_df():
    return pd.DataFrame([], columns=["curator_folder", "accession", "field",
                                     "status", "value", "is_valid", "is_placeholder"])

def test_decisions_created_once_autogen_refreshed(tmp_path):
    m = pd.DataFrame({"a": ["asserted"] * 12, "b": ["asserted"] * 12}, index=ITEMS)
    eng = pd.DataFrame(columns=["accession", "field", "engine_status", "engine_value"])
    _, a1 = adj.full_adjudication_table(m, eng, _empty_df(), out_dir=str(tmp_path))
    dec = os.path.join(str(tmp_path), "calibration_adjudication_DECISIONS.csv")
    open(dec, "a").write("INSTRUCTOR_EDIT\n")
    _, a2 = adj.full_adjudication_table(m, eng, _empty_df(), out_dir=str(tmp_path))
    assert a1 == a2 and a1.endswith(".AUTOGEN.csv")
    assert "INSTRUCTOR_EDIT" in open(dec).read()

def test_single_rater_items_flagged_insufficient(tmp_path):
    m = pd.DataFrame({"a": ["asserted"] * 12}, index=ITEMS)
    eng = pd.DataFrame(columns=["accession", "field", "engine_status", "engine_value"])
    table, _ = adj.full_adjudication_table(m, eng, _empty_df(), out_dir=str(tmp_path))
    assert set(table["row_type"]) == {"insufficient_ratings"}

def test_leave_one_out_is_anonymized():
    m = pd.DataFrame({"alpha": ["asserted"] * 6 + ["unknown"] * 6,
                      "beta": ["asserted"] * 6 + ["unknown"] * 5 + ["abstained"],
                      "gamma": ["asserted"] * 5 + ["unknown"] * 7}, index=ITEMS)
    out = adj.leave_one_out(m)
    assert set(out["excluded_label -> result"]) == {"R1", "R2", "R3"}
    assert not any(n in str(out) for n in ("alpha", "beta", "gamma"))

def test_duplicate_gate_requires_explicit_resolution(tmp_path):
    from run_adjudication import unresolved_duplicates
    dups = [{"curator": "x", "accession": "PXD1", "field": "subtype"}]
    rp = os.path.join(str(tmp_path), "res.tsv")
    assert len(unresolved_duplicates(dups, rp)) == 1          # no file
    open(rp, "w").write("x\tPXD1\tsubtype\t\n")
    assert len(unresolved_duplicates(dups, rp)) == 1          # empty resolution
    open(rp, "w").write("x\tPXD1\tsubtype\tkeep last judgment\n")
    assert len(unresolved_duplicates(dups, rp)) == 0          # explicit resolution

def test_source_step_that_is_not_a_number_is_kept_as_unstated(tmp_path):
    import json
    from agreement_metrics import load_submissions, parse_source_step
    assert [parse_source_step(v) for v in (3, "4", " 5 ", 2.0, "unknown", "", None, True, 2.5)] == \
        [3, 4, 5, 2, None, None, None, None, None]
    folder = tmp_path / "student-x"
    folder.mkdir()
    base = {"accession": "PXD1", "field": "subtype", "expected_status": "unknown", "expected_value": None}
    with open(folder / "benchmark.jsonl", "w", encoding="utf-8") as fh:
        fh.write(json.dumps(dict(base, source_step="unknown")) + "\n")
        fh.write(json.dumps(dict(base, field="er_status", source_step=3)) + "\n")
    df = load_submissions(str(tmp_path))
    assert len(df) == 2                                            # the record is kept, not dropped
    assert df["source_step"].isna().sum() == 1 and df["source_step"].max() == 3
