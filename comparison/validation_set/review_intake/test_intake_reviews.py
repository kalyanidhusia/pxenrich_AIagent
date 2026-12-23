"""Synthetic tests for the intake tool. Accessions and labels here are placeholders."""
import unittest

from intake_reviews import (ELIGIBILITY, MAX_DISAGREEMENTS, MAX_EXPERT_CASES, REASONS, adjudication_summary,
                            build_worksheet, check_ready_for_expert, check_worksheet_complete,
                            draw_expert_round1, exact_interval, fleiss_kappa, mean_pairwise,
                            questionnaire_html, questionnaire_markdown)


def rec(acc, rid, final, kind="shared"):
    bio = {"yes": "confirmed_breast_cancer", "no": "not_breast_cancer", "unresolved": "uncertain"}[final]
    return {"accession": acc, "reviewer_id": rid, "set": kind, "final_eligibility": final,
            "biological_review": bio, "exclusion_reason": "", "eligibility_evidence": "synthetic"}


def sheet_row(acc, agreement="single", rec_value="yes", agrees="yes", adjudicated="yes", needs=""):
    return {"accession": acc, "set": "solo", "n_reviewers": "1", "student_agreement": agreement,
            "student_recommendation": rec_value, "instructor_agrees": agrees,
            "adjudicated_eligibility": adjudicated, "adjudicated_reason": "" if adjudicated == "yes" else "not_breast_cancer_material",
            "needs_expert": needs, "expert_eligibility": "",
            "specimen_class": "experimental_model" if adjudicated == "yes" else "",
            "class_basis": "synthetic", "adjudicator": "instructor", "adjudication_date": "2027-01-20", "notes": ""}


def key_row(acc, case_type, before=""):
    return {"accession": acc, "case_type": case_type, "pre_expert_decision": before}


class AgreementTests(unittest.TestCase):
    def test_perfect_agreement_is_one(self):
        kappa, p_bar, _ = fleiss_kappa([["yes"] * 4, ["no"] * 4, ["yes"] * 4], ELIGIBILITY)
        self.assertAlmostEqual(kappa, 1.0)
        self.assertAlmostEqual(p_bar, 1.0)

    def test_single_category_is_undefined(self):
        kappa, p_bar, p_e = fleiss_kappa([["yes"] * 3, ["yes"] * 3], ELIGIBILITY)
        self.assertIsNone(kappa)
        self.assertAlmostEqual(p_e, 1.0)

    def test_known_value(self):
        # 4 items, 3 raters: two unanimous, two split 2 to 1.
        table = [["yes", "yes", "yes"], ["no", "no", "no"], ["yes", "yes", "no"], ["no", "no", "yes"]]
        kappa, p_bar, p_e = fleiss_kappa(table, ("yes", "no"))
        self.assertAlmostEqual(p_bar, (1 + 1 + 1 / 3 + 1 / 3) / 4)
        self.assertAlmostEqual(p_e, 0.5)
        self.assertAlmostEqual(kappa, (p_bar - 0.5) / 0.5)

    def test_unequal_raters_is_undefined(self):
        self.assertEqual(fleiss_kappa([["yes", "no"], ["yes"]], ELIGIBILITY), (None, None, None))

    def test_mean_pairwise(self):
        self.assertAlmostEqual(mean_pairwise([["yes", "yes", "no"]]), 1 / 3)


class WorksheetTests(unittest.TestCase):
    def test_agreement_labels(self):
        records = [rec("PXD900001", "R01", "yes"), rec("PXD900001", "R02", "yes"),
                   rec("PXD900002", "R01", "yes"), rec("PXD900002", "R02", "no"),
                   rec("PXD900003", "R01", "no", "solo")]
        rows, _ = build_worksheet(records)
        got = {r["accession"]: (r["student_agreement"], r["student_recommendation"]) for r in rows}
        self.assertEqual(got, {"PXD900001": ("unanimous", "yes"), "PXD900002": ("split", ""),
                               "PXD900003": ("single", "no")})

    def test_incomplete_worksheet_is_reported(self):
        good = sheet_row("PXD900001")
        no_class = dict(sheet_row("PXD900002"), specimen_class="")
        no_decision = dict(sheet_row("PXD900003"), adjudicated_eligibility="")
        no_reason = dict(sheet_row("PXD900004", adjudicated="no"), adjudicated_reason="")
        self.assertEqual(check_worksheet_complete([good]), [])
        self.assertEqual(len(check_worksheet_complete([good, no_class, no_decision, no_reason])), 3)

    def test_reason_codes_follow_the_approved_rules(self):
        self.assertEqual(REASONS["no"], {"not_breast_cancer_material", "breast_cancer_context_only"})
        self.assertIn("source_unavailable", REASONS["unresolved"])
        wrong_code = dict(sheet_row("PXD900005", adjudicated="no"), adjudicated_reason="insufficient_evidence")
        named = dict(sheet_row("PXD900006"), adjudicator="KD")
        self.assertEqual(len(check_worksheet_complete([wrong_code])), 1)
        self.assertEqual(len(check_worksheet_complete([named])), 1)


class ExpertDecisionTests(unittest.TestCase):
    """The export step must hold the worksheet to the protocol."""

    def dis(self, acc, **changes):
        base = dict(sheet_row(acc, "split", "", "", "unresolved", "yes"), adjudicated_reason="conflicting_evidence")
        return dict(base, **changes)

    def test_unsent_disagreement_must_stay_unresolved(self):
        settled_alone = self.dis("PXD950001", adjudicated_eligibility="yes", adjudicated_reason="")
        self.assertTrue(any("stays unresolved" in p for p in check_worksheet_complete([settled_alone], {})))
        self.assertEqual(check_worksheet_complete([self.dis("PXD950001")], {}), [])

    def test_sent_case_needs_the_expert_answer(self):
        key = {"PXD950002": key_row("PXD950002", "disagreement")}
        self.assertTrue(any("expert_eligibility" in p for p in check_worksheet_complete([self.dis("PXD950002")], key)))

    def test_expert_decision_is_final(self):
        key = {"PXD950003": key_row("PXD950003", "disagreement")}
        ignored = self.dis("PXD950003", expert_eligibility="yes")
        followed = self.dis("PXD950003", expert_eligibility="yes", adjudicated_eligibility="yes",
                            adjudicated_reason="", adjudicator="expert", specimen_class="clinical_specimen")
        self.assertTrue(any("final" in p for p in check_worksheet_complete([ignored], key)))
        self.assertEqual(check_worksheet_complete([followed], key), [])

    def test_not_returned_falls_back(self):
        key = {"PXD950004": key_row("PXD950004", "disagreement"), "PXD950005": key_row("PXD950005", "agreed_eligible", "yes")}
        rows = [self.dis("PXD950004", expert_eligibility="not_returned"),
                dict(sheet_row("PXD950005"), expert_eligibility="not_returned")]
        self.assertEqual(check_worksheet_complete(rows, key), [])
        changed = [rows[0], dict(sheet_row("PXD950005", adjudicated="no"), expert_eligibility="not_returned")]
        self.assertTrue(any("no expert answer" in p for p in check_worksheet_complete(changed, key)))

    def test_expert_answer_outside_the_draw_is_rejected(self):
        row = dict(sheet_row("PXD950006"), expert_eligibility="yes")
        self.assertTrue(any("not sent" in p for p in check_worksheet_complete([row], {})))

    def test_summary_counts_overturned_agreed_cases(self):
        key = {"PXD950007": key_row("PXD950007", "agreed_eligible", "yes"),
               "PXD950008": key_row("PXD950008", "agreed_not_eligible", "no"),
               "PXD950009": key_row("PXD950009", "disagreement")}
        rows = [dict(sheet_row("PXD950007"), expert_eligibility="yes", adjudicator="expert"),
                dict(sheet_row("PXD950008", rec_value="no"), expert_eligibility="yes", adjudicator="expert"),
                self.dis("PXD950009", expert_eligibility="no", adjudicated_eligibility="no",
                         adjudicated_reason="not_breast_cancer_material", adjudicator="expert"),
                sheet_row("PXD950010", agrees="no", adjudicated="no")]
        self.assertEqual(check_worksheet_complete(rows, key), [])
        s = adjudication_summary(rows, key)
        self.assertEqual((s["expert_agreed_cases_answered"], s["expert_agreed_cases_overturned"]), (2, 1))
        self.assertEqual(s["expert_disagreements_settled"], 1)
        self.assertEqual(s["student_recommendations_instructor_disagreed"], 1)
        self.assertEqual(s["settled_by"], {"expert": 3, "instructor": 1})

    def test_exact_interval(self):
        self.assertEqual(exact_interval(0, 6), (0.0, 0.459))       # 1 - 0.025 ** (1 / 6)
        self.assertEqual(exact_interval(6, 6), (0.541, 1.0))
        self.assertEqual(exact_interval(5, 10), (0.187, 0.813))    # published Clopper-Pearson value
        self.assertIsNone(exact_interval(0, 0))


class ExpertSampleTests(unittest.TestCase):
    def rows(self, n_dis, n_yes, n_no):
        out = [sheet_row(f"PXD91{i:04d}", "split", "", "", "unresolved", "yes") for i in range(n_dis)]
        out += [sheet_row(f"PXD92{i:04d}") for i in range(n_yes)]
        out += [sheet_row(f"PXD93{i:04d}", rec_value="no", adjudicated="no") for i in range(n_no)]
        return out

    def test_caps_and_mix(self):
        cases, n_dis = draw_expert_round1(self.rows(20, 30, 30))
        kinds = [k for _, k in cases]
        self.assertEqual(n_dis, 20)
        self.assertEqual(len(cases), MAX_EXPERT_CASES)
        self.assertEqual(kinds.count("disagreement"), MAX_DISAGREEMENTS)
        self.assertEqual(kinds.count("agreed_eligible"), 3)
        self.assertEqual(kinds.count("agreed_not_eligible"), 3)

    def test_few_disagreements_gives_places_to_agreed(self):
        cases, _ = draw_expert_round1(self.rows(2, 30, 30))
        kinds = [k for _, k in cases]
        self.assertEqual(len(cases), MAX_EXPERT_CASES)
        self.assertEqual(kinds.count("disagreement"), 2)
        self.assertEqual(kinds.count("agreed_eligible") + kinds.count("agreed_not_eligible"), 13)

    def test_short_side_is_filled_from_the_other(self):
        cases, _ = draw_expert_round1(self.rows(9, 30, 1))
        kinds = [k for _, k in cases]
        self.assertEqual(kinds.count("agreed_not_eligible"), 1)
        self.assertEqual(kinds.count("agreed_eligible"), 5)

    def test_deterministic_and_unique(self):
        a, _ = draw_expert_round1(self.rows(12, 20, 20))
        b, _ = draw_expert_round1(list(reversed(self.rows(12, 20, 20))))
        self.assertEqual(a, b)
        self.assertEqual(len({acc for acc, _ in a}), len(a))

    def test_instructor_disagreement_is_not_an_agreed_case(self):
        rows = self.rows(0, 0, 0) + [sheet_row("PXD940001", agrees="no", adjudicated="no")]
        cases, _ = draw_expert_round1(rows)
        self.assertEqual(cases, [])

    def test_draw_waits_for_internal_adjudication(self):
        unfinished = dict(sheet_row("PXD940002"), adjudicated_eligibility="")
        early = sheet_row("PXD940003", "split", "", "", "yes", "yes")
        self.assertEqual(len(check_ready_for_expert([unfinished, early])), 2)
        self.assertEqual(check_ready_for_expert(self.rows(3, 3, 3)), [])

    def test_questionnaire_shows_evidence_and_no_answers(self):
        queue = {"PXD940004": {"pride_title": "Synthetic <title>", "pride_description": "Synthetic description.",
                               "pride_species": "Homo sapiens", "final_eligibility": "SECRET_ANSWER",
                               "eligibility_evidence": "SECRET_EVIDENCE"}}
        for text in (questionnaire_markdown(["PXD940004"], queue), questionnaire_html(["PXD940004"], queue)):
            self.assertIn("Synthetic description.", text)
            self.assertNotIn("SECRET", text)
        self.assertIn("Synthetic &lt;title&gt;", questionnaire_html(["PXD940004"], queue))


class FreezeIsImmutableTests(unittest.TestCase):
    """A frozen submission is never replaced, and late files never disturb the instructor's entries."""

    def test_changed_missing_and_new_files_are_told_apart(self):
        from intake_reviews import compare_with_record
        log = [{"file": "R01_shared.tsv", "sha256": "aa"}, {"file": "R01_solo.tsv", "sha256": "bb"},
               {"file": "R02_shared.tsv", "sha256": "cc"}]
        info = [{"file": "R01_shared.tsv", "sha256": "aa"}, {"file": "R01_solo.tsv", "sha256": "XX"},
                {"file": "R03_solo.tsv", "sha256": "dd"}]
        self.assertEqual(compare_with_record(info, log), (["R01_solo.tsv"], ["R02_shared.tsv"], ["R03_solo.tsv"]))
        self.assertEqual(compare_with_record(info[:1], log[:1]), ([], [], []))

    def test_verify_frozen_detects_a_changed_file(self):
        import tempfile
        from pathlib import Path
        from intake_reviews import IntakeError, sha256, verify_frozen, write_tsv
        with tempfile.TemporaryDirectory() as tmp:
            pdir = Path(tmp)
            (pdir / "submissions").mkdir()
            (pdir / "intake").mkdir()
            with self.assertRaises(IntakeError):                      # nothing frozen yet
                verify_frozen(pdir)
            f = pdir / "submissions" / "R01_solo.tsv"
            f.write_text("synthetic original\n", encoding="utf-8")
            write_tsv(pdir / "intake" / "FREEZE_LOG.tsv", ("file", "sha256", "rows", "frozen_on"),
                      [{"file": f.name, "sha256": sha256(f), "rows": 1, "frozen_on": "2027-01-15"}])
            self.assertEqual(len(verify_frozen(pdir)), 1)
            f.write_text("synthetic edited\n", encoding="utf-8")
            with self.assertRaises(IntakeError):
                verify_frozen(pdir)
            f.unlink()
            with self.assertRaises(IntakeError):
                verify_frozen(pdir)

    def test_late_file_adds_rows_and_keeps_adjudication(self):
        from intake_reviews import WORKSHEET_COLUMNS, merge_late_rows
        blank = {c: "" for c in WORKSHEET_COLUMNS}
        done = dict(blank, accession="PXD960001", set="shared", n_reviewers="5", votes_final_eligibility="yes x5",
                    student_agreement="unanimous", student_recommendation="yes",
                    instructor_agrees="yes", adjudicated_eligibility="yes", specimen_class="clinical_specimen")
        untouched = dict(blank, accession="PXD960002", set="shared", n_reviewers="5", votes_final_eligibility="no x5",
                         student_agreement="unanimous", student_recommendation="no")
        fresh = [dict(accession="PXD960001", set="shared", n_reviewers=6, votes_final_eligibility="yes x5; no x1",
                      votes_biological_review="", votes_exclusion_reason="", student_agreement="split",
                      student_recommendation=""),
                 dict(accession="PXD960002", set="shared", n_reviewers=6, votes_final_eligibility="no x6",
                      votes_biological_review="", votes_exclusion_reason="", student_agreement="unanimous",
                      student_recommendation="no"),
                 dict(accession="PXD960003", set="solo", n_reviewers=1, votes_final_eligibility="yes x1",
                      votes_biological_review="", votes_exclusion_reason="", student_agreement="single",
                      student_recommendation="yes")]
        rows, added, updated, recheck = merge_late_rows([done, untouched], fresh, "2027-01-18")
        self.assertEqual((added, updated, recheck), (1, 2, 1))
        by = {r["accession"]: r for r in rows}
        self.assertEqual(by["PXD960001"]["adjudicated_eligibility"], "yes")          # her entry is kept
        self.assertEqual(by["PXD960001"]["student_agreement"], "split")              # the votes are refreshed
        self.assertIn("RECHECK", by["PXD960001"]["notes"])
        self.assertEqual(by["PXD960002"]["notes"], "")                               # nothing adjudicated, no flag
        self.assertEqual(set(by["PXD960003"]), set(WORKSHEET_COLUMNS))
        again, a2, u2, r2 = merge_late_rows(rows, fresh, "2027-01-19")               # running twice changes nothing
        self.assertEqual((a2, u2, r2), (0, 0, 0))


if __name__ == "__main__":
    unittest.main()
