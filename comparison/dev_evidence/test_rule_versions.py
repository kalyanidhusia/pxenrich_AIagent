"""Rule versions on the saved development records.

    cd comparison/dev_evidence
    python -m unittest test_rule_versions

The first test proves that rule:v0.1 still produces exactly the output recorded in
rule_v0.1_snapshot.jsonl. The second lists every row where rule:v0.2 may differ from
rule:v0.1. A later change to rule:v0.2 has to extend that list on purpose, so no
behavior changes unnoticed.
"""
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dev_evidence as de  # noqa: E402

# (accession, field): (state, value) under rule:v0.2. Everything else equals rule:v0.1.
EXPECTED_CHANGES = {
    # issue #49: ER was the endoplasmic reticulum, so the triple-negative inference now covers ER
    ("PXD046327", "er_status"): ("asserted", "negative"),
    ("PXD046353", "er_status"): ("asserted", "negative"),
    # issue #51: keywords alone, beside an abstained disease context
    ("PXD042941", "subtype"): ("abstained", ""),
    ("PXD042941", "er_status"): ("abstained", ""),
    ("PXD042941", "pr_status"): ("abstained", ""),
    ("PXD042941", "her2_status"): ("abstained", ""),
    # issue #52: plasma membrane, bovine serum albumin, blood-brain barrier, MMTV-PyMT
    ("PXD007721", "sample_type"): ("asserted", "cell line / in vitro (extracellular-vesicle fraction)"),
    ("PXD052819", "sample_type"): ("unknown", ""),
    ("PXD037256", "sample_type"): ("asserted", "cell line / in vitro"),
    ("PXD053436", "sample_type"): ("asserted", "cell line / in vitro (extracellular-vesicle fraction)"),
    ("PXD059164", "sample_type"): ("asserted", "tumor / clinical tissue"),
}


class RuleVersionsOnDevelopmentRecords(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v01 = de.output_rows("rule:v0.1", HERE)
        cls.v02 = de.output_rows("rule:v0.2", HERE)

    def test_rule_v01_output_is_unchanged(self):
        recorded = [json.loads(line) for line in
                    (HERE / "rule_v0.1_snapshot.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(recorded), 464)
        self.assertEqual(self.v01, recorded)

    def test_rule_v02_differs_only_where_intended(self):
        old = {(r["accession"], r["field"]): r for r in self.v01}
        found = {}
        for r in self.v02:
            o = old[r["accession"], r["field"]]
            if (o["state"], o["value"], o["scope"]) != (r["state"], r["value"], r["scope"]):
                found[r["accession"], r["field"]] = (r["state"], r["value"])
        self.assertEqual(found, EXPECTED_CHANGES)

    def test_no_subtype_or_receptor_assertion_without_a_disease_context(self):
        by = {(r["accession"], r["field"]): r for r in self.v02}
        for (acc, field), r in by.items():
            if field == "disease_context" and r["state"] != "asserted":
                for dependent in ("subtype", "er_status", "pr_status", "her2_status"):
                    self.assertNotIn(by[acc, dependent]["state"], ("asserted", "mixed"), (acc, dependent))

    def test_triple_negative_calibration_accession_is_consistent(self):
        by = {(r["accession"], r["field"]): r for r in self.v02}
        for field in ("er_status", "pr_status", "her2_status"):
            self.assertEqual((by["PXD046327", field]["state"], by["PXD046327", field]["value"]),
                             ("asserted", "negative"), field)

    def test_every_row_names_its_rule_version(self):
        self.assertEqual({r["extracted_by"] for r in self.v01}, {"rule:v0.1"})
        self.assertEqual({r["extracted_by"] for r in self.v02}, {"rule:v0.2"})


if __name__ == "__main__":
    unittest.main()
