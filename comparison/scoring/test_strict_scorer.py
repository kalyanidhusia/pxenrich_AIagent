"""Tests for the strict scorer. All labels here are synthetic.

Each scoring test reproduces the pattern of one case from the hand-scoring exercise of
2026-12-22 without using its accession or its labels, so no reference label is published.

    cd comparison/scoring
    python -m unittest test_strict_scorer
"""
import csv
import json
import tempfile
import unittest
from pathlib import Path

import strict_scorer as ss

VOCAB = ss.load_vocabulary()
FIELDS = VOCAB["scored_fields"]


def ref_row(acc, field, state="unknown", value="", scope="dataset", entity="", basis=None, status=None, also=None):
    holds = state in ("asserted", "mixed")
    if basis is None:
        basis = "inferred_tn" if holds and field in VOCAB["receptor_fields"] else "not_applicable"
    row = {"accession": acc, "field": field, "entity": entity, "scope": scope, "ref_state": state, "ref_value": value,
           "basis": basis, "evidence_quote": "quoted sentence" if state != "unknown" else "", "source_step": "2",
           "source_url": "https://example.org", "reviewer": "instructor", "date": "2026-12-22"}
    if status:
        row["review_status"] = status
    if also:
        row["also_supported"] = also
    return row


def sys_row(acc, field, state="unknown", value="", scope="dataset", system="S"):
    return {"system": system, "accession": acc, "field": field, "state": state, "value": value, "scope": scope}


class Case:
    """Builds a reference file and a system file in a temporary folder and scores them."""

    def __init__(self, accessions=("D1",)):
        self.dir = Path(tempfile.mkdtemp())
        self.ref = {(a, f): [ref_row(a, f)] for a in accessions for f in FIELDS}
        self.out = {("S", a, f): [sys_row(a, f)] for a in accessions for f in FIELDS}
        self.accessions = accessions

    def label(self, acc, field, *rows):
        self.ref[acc, field] = list(rows)

    def output(self, acc, field, *rows, system="S"):
        if (system, acc, FIELDS[0]) not in self.out:
            for a in self.accessions:
                for f in FIELDS:
                    self.out[system, a, f] = [sys_row(a, f, system=system)]
        self.out[system, acc, field] = list(rows)

    def write(self):
        ref_rows = [r for rows in self.ref.values() for r in rows]
        columns = list(ss.REFERENCE_COLUMNS) + [c for c in ss.OPTIONAL_REFERENCE_COLUMNS if any(c in r for r in ref_rows)]
        with open(self.dir / "ref.tsv", "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=columns, delimiter="\t", lineterminator="\n")
            w.writeheader()
            for r in ref_rows:
                full = {"also_supported": "", "review_status": "confirmed", **r}
                w.writerow({c: full[c] for c in columns})
        with open(self.dir / "sys.tsv", "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(ss.SYSTEM_COLUMNS), delimiter="\t", lineterminator="\n")
            w.writeheader()
            w.writerows(r for rows in self.out.values() for r in rows)
        return self.dir / "ref.tsv", self.dir / "sys.tsv"

    def score(self, draft=False, strata=None, resamples=200):
        ref, out = self.write()
        strata_path = None
        if strata:
            strata_path = self.dir / "strata.tsv"
            strata_path.write_text("accession\tstratum\n" + "".join(f"{a}\t{s}\n" for a, s in strata.items()), encoding="utf-8")
        return ss.run_scoring(ref, out, self.dir / "result", strata_path, draft, resamples, seed=1)

    def category(self, acc, field, system="S", **kw):
        _, scored = self.score(**kw)
        return scored[system][acc, field]["rollup"]


class ScoringRules(unittest.TestCase):
    def one(self, field, ref_rows, sys_rows):
        c = Case()
        c.label("D1", field, *ref_rows)
        c.output("D1", field, *sys_rows)
        _, scored = c.score()
        return scored["S"]["D1", field]

    def test_same_value_for_the_whole_deposit_is_supported(self):
        s = self.one("disease_context", [ref_row("D1", "disease_context", "asserted", "breast_cancer")],
                     [sys_row("D1", "disease_context", "asserted", "breast_cancer")])
        self.assertEqual(s["rollup"], "supported")

    def test_true_but_coarser_is_supported_and_reported_separately(self):          # decision 2
        s = self.one("organism_context", [ref_row("D1", "organism_context", "asserted", "human_cell_line")],
                     [sys_row("D1", "organism_context", "asserted", "human")])
        self.assertEqual(s["rollup"], "supported_coarser")
        self.assertEqual(s["ref_missed"], [])

    def test_finer_than_the_reference_is_not_supported(self):
        s = self.one("organism_context", [ref_row("D1", "organism_context", "asserted", "human")],
                     [sys_row("D1", "organism_context", "asserted", "human_clinical")])
        self.assertEqual(s["rollup"], "unsupported_value")

    def test_non_assertion_against_a_value_is_missed(self):
        s = self.one("er_status", [ref_row("D1", "er_status", "asserted", "negative")],
                     [sys_row("D1", "er_status", "abstained", scope="study_focus")])
        self.assertEqual((s["rollup"], s["ref_missed"]), ("missed", ["negative"]))

    def test_non_assertion_states_are_equivalent_when_the_reference_holds_no_value(self):
        for ref_state in ("unknown", "abstained", "not_evaluable"):
            for sys_state in ("unknown", "abstained", "conflicting"):
                s = self.one("her2_status", [ref_row("D1", "her2_status", ref_state)], [sys_row("D1", "her2_status", sys_state)])
                self.assertEqual(s["rollup"], "correct_non_assertion", (ref_state, sys_state))

    def test_assertion_where_the_reference_holds_no_value_is_unsupported(self):
        s = self.one("pr_status", [ref_row("D1", "pr_status", "unknown")], [sys_row("D1", "pr_status", "asserted", "negative")])
        self.assertEqual(s["rollup"], "unsupported_value")

    def test_mixed_is_an_evaluable_assertion(self):                                 # decision 1
        s = self.one("disease_context", [ref_row("D1", "disease_context", "mixed", "breast_cancer|other_cancer")],
                     [sys_row("D1", "disease_context", "mixed", "breast_cancer|other_cancer")])
        self.assertEqual((s["rollup"], len(s["claims"])), ("supported", 2))

    def test_mixed_reference_and_silent_system_misses_every_value(self):
        s = self.one("disease_context", [ref_row("D1", "disease_context", "mixed", "breast_cancer|other_cancer")],
                     [sys_row("D1", "disease_context", "abstained")])
        self.assertEqual((s["rollup"], s["ref_missed"]), ("missed", ["breast_cancer", "other_cancer"]))

    def test_one_value_of_a_mixed_deposit_for_the_whole_deposit_is_wrong_scope(self):
        s = self.one("subtype", [ref_row("D1", "subtype", "mixed", "TNBC|luminal_A")], [sys_row("D1", "subtype", "asserted", "TNBC")])
        self.assertEqual(s["rollup"], "wrong_scope")

    def test_value_true_for_a_named_part_only_is_wrong_scope(self):
        s = self.one("subtype", [ref_row("D1", "subtype", "asserted", "TNBC", scope="cohort_subset", entity="one of two cell lines")],
                     [sys_row("D1", "subtype", "asserted", "TNBC")])
        self.assertEqual((s["rollup"], s["ref_missed"]), ("wrong_scope", ["TNBC"]))

    def test_value_claimed_for_a_part_matches_a_part(self):
        s = self.one("subtype", [ref_row("D1", "subtype", "asserted", "TNBC", scope="cohort_subset", entity="one of two cell lines")],
                     [sys_row("D1", "subtype", "asserted", "TNBC", scope="cohort_subset")])
        self.assertEqual(s["rollup"], "supported")

    def test_asserted_with_several_values_is_scored_as_mixed(self):                 # decision 3
        s = self.one("sample_type", [ref_row("D1", "sample_type", "asserted", "extracellular_vesicle")],
                     [sys_row("D1", "sample_type", "asserted", "cell_line|extracellular_vesicle")])
        self.assertEqual(s["rollup"], "unsupported_value")
        self.assertEqual(sorted(c["category"] for c in s["claims"]), ["supported", "unsupported_value"])
        self.assertEqual(s["ref_missed"], [])

    def test_source_and_fraction_are_both_supported(self):                          # decision of 2026-12-22
        label = [ref_row("D1", "sample_type", "asserted", "extracellular_vesicle", also="cell_line")]
        for claimed in ("extracellular_vesicle", "cell_line", "cell_line|extracellular_vesicle"):
            s = self.one("sample_type", label, [sys_row("D1", "sample_type", "asserted", claimed)])
            self.assertEqual((s["rollup"], s["ref_missed"]), ("supported", []), claimed)
        s = self.one("sample_type", label, [sys_row("D1", "sample_type", "asserted", "cell_line|xenograft")])
        self.assertEqual(sorted(c["category"] for c in s["claims"]), ["supported", "unsupported_value"])
        s = self.one("sample_type", label, [sys_row("D1", "sample_type", "unknown")])
        self.assertEqual((s["rollup"], s["ref_missed"]), ("missed", ["extracellular_vesicle"]))

    def test_inferred_value_for_a_named_part_only(self):                            # triple-negative policy in a mixed deposit
        label = [ref_row("D1", "er_status", "asserted", "negative", scope="cohort_subset", entity="one of two cell lines", basis="inferred_tn")]
        self.assertEqual(self.one("er_status", label, [sys_row("D1", "er_status", "asserted", "negative")])["rollup"], "wrong_scope")

    def test_two_wrong_values(self):
        s = self.one("sample_type", [ref_row("D1", "sample_type", "asserted", "cell_line")],
                     [sys_row("D1", "sample_type", "asserted", "xenograft|organoid")])
        self.assertEqual([c["category"] for c in s["claims"]], ["unsupported_value", "unsupported_value"])

    def test_coarser_value_that_covers_every_reference_value(self):
        s = self.one("organism_context", [ref_row("D1", "organism_context", "mixed", "human_cell_line|human_xenograft")],
                     [sys_row("D1", "organism_context", "asserted", "human")])
        self.assertEqual(s["rollup"], "supported_coarser")

    def test_mixed_without_values_is_supported_only_by_a_mixed_reference(self):
        mixed_ref = [ref_row("D1", "subtype", "mixed", "TNBC|luminal_A")]
        self.assertEqual(self.one("subtype", mixed_ref, [sys_row("D1", "subtype", "mixed")])["rollup"], "supported")
        single = [ref_row("D1", "subtype", "asserted", "TNBC")]
        self.assertEqual(self.one("subtype", single, [sys_row("D1", "subtype", "mixed")])["rollup"], "unsupported_value")

    def test_study_focus_scope_is_not_an_assertion(self):
        s = self.one("her2_status", [ref_row("D1", "her2_status", "unknown")],
                     [sys_row("D1", "her2_status", "asserted", "positive", scope="study_focus")])
        self.assertEqual(s["rollup"], "correct_non_assertion")

    def test_missing_output_is_recorded_separately(self):
        s = self.one("subtype", [ref_row("D1", "subtype", "asserted", "TNBC")], [sys_row("D1", "subtype", "not_produced")])
        self.assertEqual((s["rollup"], s["missing_reason"], s["ref_missed"]), ("missing_output", "not_produced", ["TNBC"]))


class Endpoints(unittest.TestCase):
    def build(self):
        c = Case(accessions=("D1", "D2", "N1"))
        c.label("D1", "disease_context", ref_row("D1", "disease_context", "asserted", "breast_cancer"))
        c.label("D1", "subtype", ref_row("D1", "subtype", "asserted", "TNBC"))
        c.label("D1", "er_status", ref_row("D1", "er_status", "asserted", "negative", basis="inferred_tn"))
        c.label("D2", "disease_context", ref_row("D2", "disease_context", "asserted", "breast_cancer"))
        c.label("D2", "er_status", ref_row("D2", "er_status", "asserted", "positive", basis="assay"))
        c.label("N1", "disease_context", ref_row("N1", "disease_context", "asserted", "other_cancer"))
        c.output("D1", "disease_context", sys_row("D1", "disease_context", "asserted", "breast_cancer"))
        c.output("D1", "subtype", sys_row("D1", "subtype", "asserted", "TNBC"))
        c.output("D1", "er_status", sys_row("D1", "er_status", "asserted", "negative"))
        c.output("D2", "disease_context", sys_row("D2", "disease_context", "asserted", "breast_cancer"))
        c.output("D2", "er_status", sys_row("D2", "er_status", "asserted", "negative"))
        c.output("N1", "disease_context", sys_row("N1", "disease_context", "asserted", "breast_cancer"))
        return c

    def test_exact_numerators_and_denominators(self):
        summary, _ = self.build().score(strata={"D1": "experimental_model", "D2": "clinical_specimen", "N1": "negative_control"})
        o = summary["systems"]["S"]["overall"]
        self.assertEqual((o["primary_numerator"], o["primary_denominator"]), (2, 6))
        self.assertEqual((o["recall_numerator"], o["recall_denominator"]), (4, 6))
        self.assertEqual((o["fields_with_assertion"], o["fields"]), (6, 21))
        self.assertEqual(o["field_rollup"]["correct_non_assertion"], 15)
        self.assertAlmostEqual(o["primary_unsupported_or_wrong_scope_rate"], 2 / 6)

    def test_strata_basis_and_negative_controls(self):
        summary, _ = self.build().score(strata={"D1": "experimental_model", "D2": "clinical_specimen", "N1": "negative_control"})
        s = summary["systems"]["S"]
        self.assertEqual(s["by_stratum"]["experimental_model"]["primary_numerator"], 0)
        self.assertEqual(s["by_stratum"]["clinical_specimen"]["primary_numerator"], 1)
        self.assertEqual(s["supported_receptor_claims_by_basis"], {"inferred_tn": 1})
        self.assertEqual(s["negative_control_result"]["with_breast_cancer_assertion"], 1)
        self.assertEqual(s["negative_control_result"]["accessions"], 1)

    def test_a_system_with_no_assertions_has_no_rate(self):
        c = Case()
        c.label("D1", "subtype", ref_row("D1", "subtype", "asserted", "TNBC"))
        summary, _ = c.score()
        o = summary["systems"]["S"]["overall"]
        self.assertIsNone(o["primary_unsupported_or_wrong_scope_rate"])
        self.assertEqual((o["primary_denominator"], o["recall_numerator"], o["recall_denominator"]), (0, 0, 1))

    def test_bootstrap_is_reproducible_and_paired(self):
        c = self.build()
        for acc, field, value in (("D1", "disease_context", "breast_cancer"), ("D2", "er_status", "positive")):
            c.output(acc, field, sys_row(acc, field, "asserted", value, system="T"), system="T")
        first, _ = c.score(resamples=300)
        second, _ = c.score(resamples=300)
        self.assertEqual(first["uncertainty"], second["uncertainty"])
        self.assertIn("S minus T", first["uncertainty"]["paired_difference_95"])
        low, high = first["uncertainty"]["primary_rate_95"]["S"]
        self.assertTrue(0 <= low <= high <= 1)

    def test_outputs_are_written_and_stamped(self):
        c = self.build()
        c.score()
        fields = (c.dir / "result" / "fields.tsv").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(fields), 1 + 21)
        self.assertTrue(fields[1].startswith("final\t"))
        self.assertIn("sha256", json.loads((c.dir / "result" / "summary.json").read_text(encoding="utf-8"))["reference"])


class FailClosed(unittest.TestCase):
    def problems(self, case, **kw):
        with self.assertRaises(ss.ScoringError) as caught:
            case.score(**kw)
        return " ".join(caught.exception.problems)

    def test_value_outside_the_vocabulary_in_the_reference(self):
        c = Case()
        c.label("D1", "subtype", ref_row("D1", "subtype", "asserted", "triple negative"))
        self.assertIn("not in the vocabulary", self.problems(c))

    def test_value_outside_the_vocabulary_in_the_system_output(self):
        c = Case()
        c.output("D1", "sample_type", sys_row("D1", "sample_type", "asserted", "cells"))
        self.assertIn("not in the vocabulary", self.problems(c))

    def test_mixed_reference_must_list_every_value(self):                           # decision 5
        c = Case()
        c.label("D1", "subtype", ref_row("D1", "subtype", "mixed", "TNBC"))
        self.assertIn("mixed needs every value listed", self.problems(c))

    def test_every_scored_field_needs_a_reference_label(self):
        c = Case()
        del c.ref["D1", "pr_status"]
        self.assertIn("no reference label", self.problems(c))

    def test_every_field_needs_a_system_row(self):
        c = Case()
        del c.out["S", "D1", "pr_status"]
        self.assertIn("no output row", self.problems(c))

    def test_system_accession_without_reference_labels(self):
        c = Case()
        c.out["S", "D9", "subtype"] = [sys_row("D9", "subtype")]
        self.assertIn("has no reference labels", self.problems(c))

    def test_receptor_value_needs_a_basis(self):
        c = Case()
        c.label("D1", "er_status", ref_row("D1", "er_status", "asserted", "negative", basis="not_applicable"))
        self.assertIn("needs the basis", self.problems(c))

    def test_stated_is_a_basis_for_a_receptor_value(self):
        c = Case()
        c.label("D1", "er_status", ref_row("D1", "er_status", "asserted", "positive", basis="stated"))
        c.output("D1", "er_status", sys_row("D1", "er_status", "asserted", "positive"))
        summary, _ = c.score()
        self.assertEqual(summary["systems"]["S"]["supported_receptor_claims_by_basis"], {"stated": 1})

    def test_also_supported_is_for_sample_type_only(self):
        c = Case()
        c.label("D1", "subtype", ref_row("D1", "subtype", "asserted", "TNBC", also="basal_like"))
        self.assertIn("also_supported is only for", self.problems(c))

    def test_part_label_needs_an_entity(self):
        c = Case()
        c.label("D1", "subtype", ref_row("D1", "subtype", "asserted", "TNBC", scope="cohort_subset"))
        self.assertIn("must name the entity", self.problems(c))

    def test_unconfirmed_label_stops_a_final_run_and_passes_a_draft_run(self):
        c = Case()
        c.label("D1", "subtype", ref_row("D1", "subtype", "asserted", "TNBC", status="proposed"))
        self.assertIn("not confirmed", self.problems(c))
        summary, _ = c.score(draft=True)
        self.assertTrue(summary["status"].startswith("DRAFT"))

    def test_value_state_needs_an_evidence_quote(self):
        c = Case()
        row = ref_row("D1", "subtype", "asserted", "TNBC")
        row["evidence_quote"] = ""
        c.label("D1", "subtype", row)
        self.assertIn("evidence quote is required", self.problems(c))

    def test_unexpected_column(self):
        c = Case()
        ref, out = c.write()
        ref.write_text(ref.read_text(encoding="utf-8").replace("accession\t", "accession\tnotes\t", 1), encoding="utf-8")
        with self.assertRaises(ss.ScoringError):
            ss.load_reference(ref, VOCAB)


class PxenrichAdapter(unittest.TestCase):
    def rows(self, **values):
        base = {f: {"accession": "D1", "field": f, "state": "unknown", "value": "", "scope": "dataset"} for f in FIELDS}
        for f, (state, value) in values.items():
            base[f].update(state=state, value=value)
        return list(base.values())

    def test_composite_sample_value_is_split(self):
        out = ss.pxenrich_rows_to_system(self.rows(sample_type=("asserted", "plasma; cell line / in vitro (extracellular-vesicle fraction)")),
                                         "px", ["D1"], VOCAB)
        self.assertEqual(next(r for r in out if r["field"] == "sample_type")["value"], "biofluid|cell_line|extracellular_vesicle")

    def test_known_values(self):
        out = ss.pxenrich_rows_to_system(self.rows(
            organism_context=("asserted", "animal model (mouse)"), subtype=("asserted", "triple-negative (TNBC)"),
            her2_status=("mixed", "negative; positive"), disease_context=("asserted", "breast cancer")), "px", ["D1"], VOCAB)
        got = {r["field"]: r["value"] for r in out}
        self.assertEqual((got["organism_context"], got["subtype"], got["her2_status"], got["disease_context"]),
                         ("animal_model", "TNBC", "negative|positive", "breast_cancer"))

    def test_unmapped_raw_value_stops_the_run(self):
        with self.assertRaises(ss.ScoringError) as caught:
            ss.pxenrich_rows_to_system(self.rows(sample_type=("asserted", "tumor spheres")), "px", ["D1"], VOCAB)
        self.assertIn("no entry in pxenrich_value_map", caught.exception.problems[0])

    def test_treatment_context_is_not_scored(self):
        rows = self.rows() + [{"accession": "D1", "field": "treatment_context", "state": "asserted", "value": "x", "scope": "dataset"}]
        self.assertEqual(len(ss.pxenrich_rows_to_system(rows, "px", ["D1"], VOCAB)), 7)


if __name__ == "__main__":
    unittest.main()
