"""Synthetic tests for the cohort selector. Accessions here are placeholders, not research data."""
import unittest

from select_independent_cohort import SelectionError, no_duplicates, select

CFG = {"seed": 7,
       "targets": {"primary_clinical": 3, "primary_model": 3, "animal_model": 2, "negative_control": 4},
       "xenograft_stratum": "pending_expert_decision",
       "negative_reasons": ["breast_cancer_context_only", "not_breast_cancer_material"]}


def acc(i):
    return f"PXD9{i:05d}"


def world():
    """40 accessions: 8 clinical, 8 model, 4 animal, 10 no, 4 unresolved, 6 excluded."""
    queue = [acc(i) for i in range(40)]
    decisions, classes = {}, {}
    for i in range(0, 8):
        decisions[acc(i)] = {"final_eligibility": "yes", "exclusion_reason": ""}
        classes[acc(i)] = "clinical_specimen"
    for i in range(8, 16):
        decisions[acc(i)] = {"final_eligibility": "yes", "exclusion_reason": ""}
        classes[acc(i)] = "experimental_model"
    for i in range(16, 20):
        decisions[acc(i)] = {"final_eligibility": "yes", "exclusion_reason": ""}
        classes[acc(i)] = "animal_model"
    for i in range(20, 30):
        reason = "breast_cancer_context_only" if i % 2 == 0 else "not_breast_cancer_material"
        decisions[acc(i)] = {"final_eligibility": "no", "exclusion_reason": reason}
    for i in range(30, 34):
        decisions[acc(i)] = {"final_eligibility": "unresolved", "exclusion_reason": "insufficient_evidence"}
    excluded = {acc(i): "training_exposed" for i in range(34, 40)}
    return queue, decisions, classes, excluded


class SelectorTests(unittest.TestCase):
    def test_targets_met(self):
        cohort, reserve, report = select(*world(), CFG)
        self.assertEqual({s: len(v) for s, v in cohort.items()},
                         {"primary_clinical": 3, "primary_model": 3, "animal_model": 2, "negative_control": 4})
        self.assertEqual(report["notes"], [])

    def test_deterministic(self):
        self.assertEqual(select(*world(), CFG)[0], select(*world(), CFG)[0])

    def test_seed_changes_draw(self):
        other = dict(CFG, seed=8)
        self.assertNotEqual(select(*world(), CFG)[0], select(*world(), other)[0])

    def test_excluded_and_unresolved_never_selected(self):
        queue, decisions, classes, excluded = world()
        cohort, reserve, _ = select(queue, decisions, classes, excluded, CFG)
        chosen = {a for v in cohort.values() for a in v} | {a for v in reserve.values() for a in v}
        self.assertFalse(chosen & set(excluded))
        self.assertFalse({a for a in chosen if decisions[a]["final_eligibility"] == "unresolved"})

    def test_strata_are_pure(self):
        queue, decisions, classes, excluded = world()
        cohort, _, _ = select(queue, decisions, classes, excluded, CFG)
        self.assertTrue(all(classes[a] == "clinical_specimen" for a in cohort["primary_clinical"]))
        self.assertTrue(all(classes[a] == "experimental_model" for a in cohort["primary_model"]))
        self.assertTrue(all(decisions[a]["final_eligibility"] == "no" for a in cohort["negative_control"]))

    def test_negative_controls_split_by_reason(self):
        queue, decisions, classes, excluded = world()
        cohort, _, _ = select(queue, decisions, classes, excluded, CFG)
        reasons = [decisions[a]["exclusion_reason"] for a in cohort["negative_control"]]
        self.assertEqual(reasons.count("breast_cancer_context_only"), 2)
        self.assertEqual(reasons.count("not_breast_cancer_material"), 2)

    def test_shortfall_filled_from_other_human_stratum(self):
        queue, decisions, classes, excluded = world()
        for i in range(1, 8):                       # leave only one clinical specimen
            classes[acc(i)] = "experimental_model"
        cohort, _, report = select(queue, decisions, classes, excluded, CFG)
        self.assertEqual(len(cohort["primary_clinical"]), 1)
        self.assertEqual(len(cohort["primary_model"]), 5)
        self.assertTrue(any("primary_clinical" in n for n in report["notes"]))

    def test_missing_decision_stops(self):
        queue, decisions, classes, excluded = world()
        decisions[acc(3)]["final_eligibility"] = ""
        with self.assertRaises(SelectionError):
            select(queue, decisions, classes, excluded, CFG)

    def test_eligible_without_class_stops(self):
        queue, decisions, classes, excluded = world()
        del classes[acc(9)]
        with self.assertRaises(SelectionError):
            select(queue, decisions, classes, excluded, CFG)

    def test_decision_outside_queue_stops(self):
        queue, decisions, classes, excluded = world()
        decisions["PXD000001"] = {"final_eligibility": "yes", "exclusion_reason": ""}
        with self.assertRaises(SelectionError):
            select(queue, decisions, classes, excluded, CFG)

    def test_xenograft_pending_stops(self):
        queue, decisions, classes, excluded = world()
        classes[acc(10)] = "xenograft"
        with self.assertRaises(SelectionError):
            select(queue, decisions, classes, excluded, CFG)

    def test_xenograft_mapped_is_counted(self):
        queue, decisions, classes, excluded = world()
        for i in range(8, 16):
            classes[acc(i)] = "xenograft"
        as_model = select(queue, decisions, classes, excluded, dict(CFG, xenograft_stratum="primary_model"))[0]
        as_animal = select(queue, decisions, classes, excluded, dict(CFG, xenograft_stratum="animal_model"))[2]
        self.assertEqual(len(as_model["primary_model"]), 3)
        self.assertEqual(as_animal["pools"]["animal_model"], 12)

    def test_unseparated_xenograft_is_valid_and_never_sampled(self):
        queue, decisions, classes, excluded = world()
        for i in range(8, 12):
            classes[acc(i)] = "xenograft_unseparated"
        cfg = dict(CFG, xenograft_stratum="primary_model")
        cohort, reserve, report = select(queue, decisions, classes, excluded, cfg)
        seen = {a for v in cohort.values() for a in v} | {a for v in reserve.values() for a in v}
        self.assertFalse(seen & {acc(i) for i in range(8, 12)})
        self.assertEqual(report["n_xenograft_unseparated"], 4)
        self.assertEqual(report["pools"]["primary_model"], 4)

    def test_unseparated_xenograft_does_not_need_the_mapping(self):
        queue, decisions, classes, excluded = world()
        classes[acc(10)] = "xenograft_unseparated"
        select(queue, decisions, classes, excluded, CFG)   # mapping still pending, must not raise

    def test_excluded_accession_needs_no_decision(self):
        queue, decisions, classes, excluded = world()
        self.assertNotIn(acc(36), decisions)
        select(queue, decisions, classes, excluded, CFG)   # must not raise

    def test_duplicate_accession_in_an_input_table_stops_the_run(self):
        rows = [{"accession": acc(1)}, {"accession": acc(2)}, {"accession": " " + acc(1)}]
        with self.assertRaises(SelectionError):
            no_duplicates("decisions.tsv", rows)
        self.assertEqual(len(no_duplicates("decisions.tsv", rows[:2])), 2)


if __name__ == "__main__":
    unittest.main()
