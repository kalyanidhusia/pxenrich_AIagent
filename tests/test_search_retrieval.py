"""Issue #57: offline search/answer tests, using only synthetic and seed records.

No live repository calls, independent benchmark labels, or LLM calls.
"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pxenrich import db
from pxenrich.answer import compose_answer
from pxenrich.models import AssertionStatus, DatasetRecord, EvidenceAssertion, Scope
from pxenrich.search import browse_topic, parse_question, search


def make_record(acc, title, assertions, keywords=None):
    record = DatasetRecord(accession=acc, title=title, repository="synthetic",
                           keywords=keywords)
    record.assertions = [
        EvidenceAssertion(dataset_accession=acc, field=field, value=value,
                          status=AssertionStatus(status), scope=Scope(scope),
                          evidence_text="synthetic fixture only", extracted_by="rule:test")
        for field, value, status, scope in assertions
    ]
    return record


class TestSearchRetrieval(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = str(Path(self.temp.name) / "test.db")
        self.conn = db.connect(self.path)
        self.add("PXD900001", "Breast cancer tissue", [
            ("her2_status", "positive", "asserted", "dataset"),
            ("er_status", "positive", "asserted", "dataset"),
            ("sample_type", "tumor / clinical tissue", "asserted", "dataset"),
            ("subtype", "HER2-enriched", "asserted", "dataset"),
        ])
        self.add("PXD900002", "Breast cancer cell lines", [
            ("her2_status", "negative", "asserted", "dataset"),
            ("pr_status", "negative", "asserted", "dataset"),
            ("subtype", "triple-negative (TNBC)", "asserted", "dataset"),
            ("sample_type", "cell line / in vitro", "asserted", "dataset"),
        ])
        self.add("PXD900003", "Breast cancer HER2-positive signaling", [
            ("her2_status", None, "abstained", "study_focus"),
            ("er_status", "negative", "asserted", "dataset"),
        ])
        self.add("PXD900004", "Breast cancer heterogeneous specimens", [
            ("her2_status", "positive; negative", "mixed", "dataset"),
        ])
        self.add("PXD900005", "Breast cancer HER2-low samples", [
            ("her2_status", "low", "asserted", "cohort_subset"),
        ])
        self.add("PXD900006", "Breast cancer plasma", [
            ("her2_status", None, "unknown", "dataset"),
            ("sample_type", "plasma", "asserted", "dataset"),
        ])
        self.add("PXD900007", "Breast cancer TNBC background", [
            ("subtype", None, "abstained", "study_focus"),
            ("her2_status", "positive", "asserted", "study_focus"),
        ])
        self.add("PXD900008", "Other cancer research", [
            ("her2_status", "not positive", "asserted", "dataset"),
        ])
        self.add("PXD900009", "Breast cancer serum", [
            ("sample_type", "serum", "asserted", "dataset"),
        ])
        self.add("PXD900010", "Breast cancer luminal B study", [
            ("subtype", "luminal B", "asserted", "dataset"),
        ])
        self.conn.commit()

    def add(self, acc, title, assertions):
        db.upsert_record(self.conn, make_record(acc, title, assertions))

    def tearDown(self):
        self.conn.close()
        self.temp.cleanup()

    def ids(self, question, **kwargs):
        return {r.accession for r in search(self.conn, question, **kwargs)["records"]}

    def test_unknown_accession_with_other_terms_does_not_fall_back(self):
        r = search(self.conn, "Is PXD999999 a breast cancer dataset?")
        self.assertEqual(r["total_matches"], 0)
        self.assertEqual(r["parsed"]["mode"], "exact_accession")
        self.assertEqual(r["parsed"]["missing_accessions"], ["PXD999999"])
        # No LLM may turn an absent identifier into a biological explanation.
        with patch("pxenrich.answer.llm_narrative", side_effect=AssertionError("LLM invoked")):
            a = compose_answer(r["question"], r, use_llm=True)
        self.assertIn("PXD999999", a["answer"])
        self.assertEqual(a["status"], "insufficient_evidence")
        self.assertEqual(a["sources"], [])

    def test_known_accession_is_exact_case_insensitive_lookup(self):
        r = search(self.conn, "Is pxd900002 HER2-positive?")
        self.assertEqual([x.accession for x in r["records"]], ["PXD900002"])
        self.assertIn("does not establish", r["parsed"]["message"])
        with patch("pxenrich.answer.llm_narrative", side_effect=AssertionError("LLM invoked")):
            a = compose_answer(r["question"], r, use_llm=True)
        self.assertIn("does not establish", a["answer"])
        self.assertEqual([x["accession"] for x in a["sources"]], ["PXD900002"])

    def test_multiple_accessions_preserve_order_and_report_missing(self):
        r = search(self.conn, "Compare pxd900002 and PXD999999 and PXD900001 PXD900002")
        self.assertEqual([x.accession for x in r["records"]], ["PXD900002", "PXD900001"])
        self.assertEqual(r["parsed"]["missing_accessions"], ["PXD999999"])

    def test_exact_accession_precedes_ui_topics(self):
        self.assertEqual(self.ids("PXD900002", topics=["her2-positive"]), {"PXD900002"})

    def test_receptor_polarity_and_mixed_scope(self):
        self.assertEqual(self.ids("HER2-positive"), {"PXD900001", "PXD900004"})
        self.assertEqual(self.ids("HER2-negative"), {"PXD900002", "PXD900004"})
        self.assertEqual(self.ids("HER2-low"), {"PXD900005"})
        self.assertEqual(self.ids("ER+"), {"PXD900001"})
        self.assertEqual(self.ids("ER−"), {"PXD900003"})
        self.assertEqual(self.ids("PR-negative"), {"PXD900002"})
        self.assertEqual(self.ids("negative for HER2"), {"PXD900002", "PXD900004"})
        self.assertEqual(self.ids("HER2 status is negative"), {"PXD900002", "PXD900004"})

    def test_tnbc_is_not_any_mention(self):
        self.assertEqual(self.ids("TNBC"), {"PXD900002"})

    def test_exclusion_and_unknown_are_not_negative_status(self):
        for q in ("without TNBC", "not TNBC", "TNBC-free", "no TNBC", "not HER2-positive"):
            with self.subTest(q=q):
                r = search(self.conn, q)
                self.assertEqual(r["total_matches"], 0)
                self.assertEqual(r["parsed"]["mode"], "unsupported_query")
                self.assertEqual(compose_answer(q, r)["status"], "insufficient_evidence")

    def test_explicit_or_is_not_implicitly_reinterpreted(self):
        r = search(self.conn, "HER2-positive or HER2-negative")
        self.assertEqual(r["parsed"]["mode"], "unsupported_query")
        self.assertEqual(r["records"], [])

    def test_fts_does_not_fall_back_to_single_word(self):
        self.assertEqual(self.ids("breast cancer zebrafish"), set())
        self.assertEqual(self.ids("HER2-positive zebrafish"), set())

    def test_no_union_fallback_if_topic_intersection_is_empty(self):
        self.assertEqual(self.ids("TNBC plasma"), set())
        self.assertEqual(self.ids("TNBC", topics=["plasma"]), set())

    def test_combined_filters_intersect(self):
        self.assertEqual(self.ids("HER2-positive ER-positive"), {"PXD900001"})
        self.assertEqual(self.ids("ER-positive HER2-positive"), {"PXD900001"})
        self.assertEqual(set(parse_question("ER-positive HER2-negative").topics),
                         {"er-positive", "her2-negative"})
        self.assertEqual(self.ids("ER-positive HER2-negative"), set())

    def test_exact_expression_subtype_is_not_receptor_polarity(self):
        self.add("PXD900011", "Breast cancer HER2-enriched study", [
            ("subtype", "HER2-enriched", "asserted", "dataset"),
            ("her2_status", "negative", "asserted", "dataset"),
        ])
        self.assertEqual(self.ids("HER2-enriched"), {"PXD900001", "PXD900011"})
        self.assertNotIn("PXD900011", self.ids("HER2-positive"))
        self.assertEqual(self.ids("luminal A"), set())
        self.assertEqual(self.ids("luminal B"), {"PXD900010"})
        self.assertEqual(search(self.conn, "luminal A-like")["parsed"]["mode"],
                         "unsupported_query")

    def test_serum_not_mapped_to_blood(self):
        self.assertEqual(self.ids("serum"), {"PXD900009"})

    def test_known_status_requires_that_receptor_not_bystander(self):
        self.assertEqual(self.ids("HER2 status known"),
                         {"PXD900001", "PXD900002", "PXD900004", "PXD900005"})
        self.assertNotIn("PXD900003", self.ids("HER2 status known"))

    def test_browse_and_text_share_value_filters(self):
        self.assertEqual({r.accession for r in browse_topic(self.conn, "her2-negative")},
                         self.ids("HER2-negative"))

    def test_fts_error_never_broadens_to_topics(self):
        self.conn.execute("DROP TABLE datasets_fts")
        r = search(self.conn, "HER2-positive zebrafish")
        self.assertEqual(r["parsed"]["mode"], "retrieval_error")
        self.assertEqual(r["records"], [])

    def test_web_api_uses_same_search_if_flask_available(self):
        try:
            import flask  # noqa: F401
        except ImportError:
            self.skipTest("Flask not installed")
        from pxenrich import api
        with patch.object(api, "_conn", side_effect=lambda: db_connect(self.path)), \
             patch("pxenrich.answer.llm_available", return_value=False):
            client = api.app.test_client()
            res = client.get("/api/search", query_string={
                "q": "Is PXD999999 a breast cancer dataset?"})
            self.assertEqual(res.status_code, 200)
            self.assertEqual(res.json["records"], [])
            self.assertEqual(res.json["parsed"]["missing_accessions"], ["PXD999999"])
            res = client.get("/api/search", query_string={"q": "HER2-negative"})
            self.assertEqual({x["accession"] for x in res.json["records"]},
                             {"PXD900002", "PXD900004"})

    def test_mcp_tools_against_ephemeral_index_if_sdk_available(self):
        try:
            import mcp  # noqa: F401
        except ImportError:
            self.skipTest("MCP SDK not installed")
        from pxenrich import mcp_server
        with patch.object(mcp_server.dbmod, "connect", side_effect=lambda: db_connect(self.path)), \
             patch("pxenrich.answer.llm_available", return_value=False):
            missing = json.loads(mcp_server.search_cancer_evidence(
                "Is PXD999999 a breast cancer dataset?"))
            self.assertEqual(missing["records"], [])
            self.assertEqual(missing["parsed"]["missing_accessions"], ["PXD999999"])
            output = json.loads(mcp_server.find_proteomics_datasets(
                query="HER2-negative", topic="her2-positive"))
            self.assertEqual([r["accession"] for r in output["records"]], ["PXD900004"])
            missing = json.loads(mcp_server.find_proteomics_datasets(
                query="Is PXD999999 breast cancer?", topic="her2-positive"))
            self.assertEqual(missing["count"], 0)


# Keep the original callable before mocking the module attribute.
db_connect = db.connect


class TestSearchSeedRegression(unittest.TestCase):
    def test_three_reported_failures_on_bundled_seed(self):
        from pxenrich.ingest.run_ingest import ingest_seed
        with tempfile.TemporaryDirectory() as directory:
            conn = db.connect(str(Path(directory) / "seed.db"))
            try:
                self.assertGreater(ingest_seed(conn), 0)
                missing = search(conn, "Is PXD999999 a breast cancer dataset?")
                self.assertEqual(missing["total_matches"], 0)
                positive = {r.accession for r in search(conn, "HER2-positive", limit=200)["records"]}
                negative = {r.accession for r in search(conn, "HER2-negative", limit=200)["records"]}
                self.assertTrue(positive and negative)
                self.assertNotEqual(positive, negative)
                self.assertTrue(search(conn, "TNBC")["records"])
                self.assertEqual(search(conn, "without TNBC")["records"], [])
                # The old seed has no asserted HER2-low value. Verify the
                # result against stored claims, not the presence of a topic.
                result = search(conn, "HER2-low", limit=200)
                expected = {r["dataset_accession"] for r in conn.execute(
                    """SELECT dataset_accession FROM assertions
                       WHERE field='her2_status' AND status='asserted' AND value='low'""")}
                self.assertEqual({r.accession for r in result["records"]}, expected)
            finally:
                conn.close()


if __name__ == "__main__":
    unittest.main()
