"""Tests for the development evidence tool. The repository responses here are synthetic."""
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import dev_evidence as de


def setUpModule():
    """The commands print progress. Keep that out of the test report."""
    import contextlib
    import io
    quiet = contextlib.ExitStack()
    quiet.enter_context(contextlib.redirect_stdout(io.StringIO()))
    unittest.addModuleCleanup(quiet.close)


class ScopeTests(unittest.TestCase):
    def test_development_accessions_are_outside_the_review_queue(self):
        accessions = de.development_accessions()
        self.assertEqual(len(accessions), 58)
        de.guard_against_queue(accessions)                         # must not raise
        seed = de.seed_index()
        self.assertTrue(all(a in seed for a in accessions))

    def test_queue_accession_is_refused(self):
        import csv
        with open(de.REPO / "comparison" / "validation_set" / "eligibility_review_queue.tsv", encoding="utf-8") as fh:
            queued = next(csv.DictReader(fh, delimiter="\t"))["accession"]
        with self.assertRaises(de.DevEvidenceError):
            de.guard_against_queue([queued])

    def test_contact_details_are_removed(self):
        record = {"accession": "PXD900001", "title": "t", "submitters": [{"email": "a@example.org"}],
                  "labPIs": [{"firstName": "A"}], "contacts": [1], "projectDescription": "kept"}
        self.assertEqual(de.scrub(record), {"accession": "PXD900001", "title": "t", "projectDescription": "kept"})


class FetchTests(unittest.TestCase):
    def fake_project(self, accession):
        if accession.endswith("7"):
            raise RuntimeError("synthetic outage")
        return {"accession": accession, "title": "Synthetic title", "keywords": ["breast cancer"],
                "projectDescription": "MCF-7 cells were lysed.", "submitters": [{"email": "x@example.org"}]}

    def test_fetch_saves_once_records_failures_and_never_replaces(self):
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch("pxenrich.ingest.pride.get_project", side_effect=self.fake_project) as pride_call, \
                mock.patch("pxenrich.ingest.proteomecentral.get_dataset_detail",
                           return_value={"summary": "Synthetic summary.", "contacts": [{"name": "x"}]}):
            args = SimpleNamespace(out=tmp, sleep=0, limit=12)
            self.assertEqual(de.cmd_fetch(args), 0)
            saved = sorted(Path(tmp, "records").glob("*.json"))
            manifest = Path(tmp, "FETCH_MANIFEST.tsv").read_text()
            self.assertGreater(len(saved), 0)
            self.assertEqual(len(saved) + manifest.count("failed:"), 12)
            text = "".join(p.read_text() for p in saved)
            self.assertNotIn("example.org", text)                   # contacts never reach the disk
            self.assertNotIn('"contacts"', text)
            calls = pride_call.call_count
            before = {p.name: p.read_bytes() for p in saved}
            de.cmd_fetch(args)                                      # second run: only the failures are retried
            self.assertEqual(pride_call.call_count - calls, manifest.count("failed:"))
            self.assertEqual(before, {p.name: p.read_bytes() for p in saved})

    def test_wrong_accession_in_the_answer_is_rejected(self):
        with mock.patch("pxenrich.ingest.pride.get_project", return_value={"accession": "PXD000001", "title": "x"}):
            with self.assertRaises(de.DevEvidenceError):
                de.fetch_one("PXD999999", "PRIDE")


class RunTests(unittest.TestCase):
    def test_full_text_changes_are_classified(self):
        self.assertEqual(de.kind_of_change(("unknown", ""), ("asserted", "cell line")), "newly_asserted")
        self.assertEqual(de.kind_of_change(("asserted", "a"), ("asserted", "b")), "value_changed")
        self.assertEqual(de.kind_of_change(("asserted", "a"), ("abstained", "")), "withdrawn")
        self.assertEqual(de.kind_of_change(("unknown", ""), ("abstained", "")), "state_changed")
        self.assertEqual(de.kind_of_change(("asserted", "a"), ("asserted", "a")), "same")

    def test_run_reads_saved_records_and_checks_checksums(self):
        acc = de.development_accessions()[0]
        seed_row = de.seed_index()[acc]
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            (out / "records").mkdir()
            source = "pride_v3" if seed_row["repository"] == "PRIDE" else "proxi_v0.1"
            record = ({"accession": acc, "title": seed_row["title"], "projectDescription": "Synthetic: MCF-7 cells."}
                      if source == "pride_v3" else {"summary": "Synthetic: MCF-7 cells."})
            path = out / "records" / f"{acc}.json"
            path.write_text(json.dumps({"accession": acc, "repository": seed_row["repository"], "source": source,
                                        "retrieved_utc": "2026-12-22T00:00:00Z", "record": record}))
            de.write_manifest(out)
            self.assertEqual(de.cmd_run(SimpleNamespace(out=tmp)), 0)
            table = (out / "engine_fulltext_vs_seed.tsv").read_text().splitlines()
            self.assertEqual(len(table), 1 + len(de.FIELDS))
            path.write_text(path.read_text() + " ")                 # a changed record must stop the run
            with self.assertRaises(de.DevEvidenceError):
                de.cmd_run(SimpleNamespace(out=tmp))


if __name__ == "__main__":
    unittest.main()
