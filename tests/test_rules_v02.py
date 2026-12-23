"""Tests for rule:v0.2. Each case quotes the sentence that showed the defect.

Real sentences come from the saved development records and are marked with their
accession. Sentences marked SYNTHETIC were written for the test.

Runs under pytest or plain unittest:
    python -m pytest tests/test_rules_v02.py -q
    python -m unittest tests.test_rules_v02
"""

from __future__ import annotations

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pxenrich import extraction, extraction_v02, rules  # noqa: E402
from pxenrich.models import DatasetRecord  # noqa: E402


def run(version, title="", desc=None, keywords=None, species="Homo sapiens"):
    rec = DatasetRecord(accession="PXDTEST01", title=title, repository="PRIDE",
                        species=species, keywords=keywords, description=desc)
    return {a.field: a for a in rules.extractor(version)(rec)}


def v2(**kw):
    return run("rule:v0.2", **kw)


def v1(**kw):
    return run("rule:v0.1", **kw)


def label(assertion):
    return assertion.status.value, assertion.value


class TestVersions(unittest.TestCase):
    def test_both_versions_are_registered_and_v01_is_the_default(self):
        self.assertEqual(rules.versions(), ["rule:v0.1", "rule:v0.2"])
        self.assertEqual(rules.DEFAULT_VERSION, "rule:v0.1")
        self.assertEqual(extraction.RULE_VERSION, "rule:v0.1")
        self.assertEqual(extraction_v02.RULE_VERSION, "rule:v0.2")
        with self.assertRaises(ValueError):
            rules.extractor("rule:v9")

    def test_each_version_signs_its_own_output(self):
        self.assertEqual({a.extracted_by for a in v1(title="Breast cancer cells").values()}, {"rule:v0.1"})
        self.assertEqual({a.extracted_by for a in v2(title="Breast cancer cells").values()}, {"rule:v0.2"})


class TestErIsNotTheEndoplasmicReticulum(unittest.TestCase):
    """Issue #49."""

    PXD046327 = dict(
        title="Deciphering the role of CDK4 in regulating metabolism and cell fate of triple-negative breast cancer cells",
        desc=("we assayed the proteome and phosphoproteome of purified mitochondria-ER junctions "
              "in WT and Cdk4 KO triple negative breast cancer cells (MDA-MB-231)."))

    def test_v01_abstains_because_of_the_organelle(self):
        out = v1(**self.PXD046327)
        self.assertEqual(label(out["er_status"]), ("abstained", None))
        self.assertEqual(label(out["her2_status"]), ("asserted", "negative"))

    def test_v02_gives_three_consistent_receptor_values(self):
        out = v2(**self.PXD046327)
        for field in ("er_status", "pr_status", "her2_status"):
            self.assertEqual(label(out[field]), ("asserted", "negative"), field)

    def test_lower_case_keyword_is_not_a_receptor(self):
        # PXD046353 keyword
        out = v2(title="Breast cancer cell metabolism", keywords="Mitochondria-er-contacts, Breast cancer, Metabolism")
        self.assertEqual(out["er_status"].status.value, "unknown")

    def test_organelle_phrases(self):
        for phrase in ("ER stress is induced in breast cancer cells",
                       "proteins of the ER membrane in breast cancer cells",
                       "the endoplasmic reticulum (ER) of breast cancer cells"):     # SYNTHETIC
            self.assertEqual(v2(title=phrase)["er_status"].status.value, "unknown", phrase)

    def test_estrogen_receptor_as_a_study_subject_still_abstains(self):
        for phrase in ("The role of ER in endocrine therapy of breast cancer",       # SYNTHETIC
                       "ERα signalling in breast cancer cells",                       # SYNTHETIC
                       "Estrogen receptor interactome in breast cancer"):             # SYNTHETIC
            out = v2(title=phrase)["er_status"]
            self.assertEqual((out.status.value, out.scope.value), ("abstained", "study_focus"), phrase)

    def test_explicit_status_is_unchanged(self):
        # PXD046652 title
        out = v2(title="FOXA1 proximity labeling reveals novel interactions with NR2C2 in ER+ breast cancer")
        self.assertEqual(label(out["er_status"]), ("asserted", "positive"))

    def test_evidence_shows_the_sentence_that_matched(self):
        out = v2(title="Deciphering the estrogen receptor network in breast cancer")   # SYNTHETIC
        self.assertIn("estrogen receptor", out["er_status"].evidence_text)


class TestSampleWordsInsideOtherTerms(unittest.TestCase):
    """Issue #52."""

    def test_plasma_membrane(self):
        # PXD052819
        desc = "EPLINα is recruited to actin in plasma membrane ruffles and endosomes"
        self.assertEqual(label(v1(title="Breast cancer invasion", desc=desc)["sample_type"]), ("asserted", "plasma"))
        self.assertEqual(v2(title="Breast cancer invasion", desc=desc)["sample_type"].status.value, "unknown")

    def test_bovine_serum_albumin(self):
        # PXD037256
        out = v2(title="Proteomic analysis of H460 and MCF7 cell lines grown in 2D and 3D culture conditions",
                 desc="20ng/ml Recombinant Human bFGF, 0.1% Bovine Serum Albumin (BSA) and 1% (v/v) of penicillin")
        self.assertEqual(label(out["sample_type"]), ("asserted", "cell line / in vitro"))

    def test_blood_brain_barrier(self):
        # PXD053436 title
        out = v2(title=("Breast cancer-derived extracellular vesicles modulate the cytoplasmic metabolism and "
                        "cytoskeletal mechanics of blood-brain barrier endothelial cells"))
        self.assertNotIn("blood", out["sample_type"].value or "")

    def test_other_compound_terms(self):
        for phrase in ("cells were kept in serum-free medium", "10% fetal bovine serum",
                       "plasma cells infiltrate the tumor stroma", "tumor blood vessels"):     # SYNTHETIC
            out = v2(title="Breast cancer study", desc=phrase)["sample_type"]
            for word in ("plasma", "serum", "blood"):
                self.assertNotIn(word, out.value or "", phrase)

    def test_real_biofluids_are_still_found(self):
        for phrase, expected in (("plasma samples from breast cancer patients", "plasma"),
                                 ("plasma cell-free proteins in breast cancer", "plasma"),
                                 ("serum of breast cancer patients", "serum"),
                                 ("peripheral blood of breast cancer patients", "blood / immune cells")):   # SYNTHETIC
            self.assertIn(expected, v2(title=phrase)["sample_type"].value or "", phrase)

    def test_evidence_skips_the_compound_term(self):
        out = v2(title="Breast cancer", desc="The plasma membrane was removed. Later, plasma was collected from patients.")  # SYNTHETIC
        self.assertIn("plasma was collected", out["sample_type"].evidence_text)

    def test_transgenic_mouse_model_is_not_a_cell_line(self):
        # PXD059164
        kw = dict(title="Top-down murine MMTV-PyMT proteoform landscape",
                  desc="characterize late-stage, primary tumor tissues harvested from MMTV-PyVT mice, a murine model of breast cancer.",
                  species="Mus musculus (mouse)")
        self.assertIn("cell line", v1(**kw)["sample_type"].value)
        self.assertEqual(label(v2(**kw)["sample_type"]), ("asserted", "tumor / clinical tissue"))
        self.assertEqual(v2(**kw)["organism_context"].value, "animal model (mouse)")

    def test_mouse_cell_line_is_still_a_cell_line(self):
        out = v2(title="Exosomes from 4T1 murine breast cancer cells", species="Mus musculus")
        self.assertIn("cell line", out["sample_type"].value)


class TestDependencyRule(unittest.TestCase):
    """Issue #51, proposed in a curator reflection."""

    PXD042941 = dict(
        title="Antisense oligonucleotide-mediated inclusion of the TRA2β ultraconserved poison exon",
        desc="We demonstrate efficacy of TRA2β-PE-targeting ASOs in preclinical 3D organoid models.",
        keywords="splicing factors; alternative rna splicing; breast cancer; splicing factor; triple negative breast cancer")

    def test_v01_asserts_four_values_beside_an_abstained_disease(self):
        out = v1(**self.PXD042941)
        self.assertEqual(out["disease_context"].status.value, "abstained")
        self.assertEqual(label(out["subtype"]), ("asserted", "triple-negative (TNBC)"))
        self.assertEqual(label(out["er_status"]), ("asserted", "negative"))

    def test_v02_abstains_on_all_four_with_the_keyword_as_evidence(self):
        out = v2(**self.PXD042941)
        self.assertEqual(out["disease_context"].status.value, "abstained")
        for field in ("subtype", "er_status", "pr_status", "her2_status"):
            a = out[field]
            self.assertEqual((a.status.value, a.value, a.source_type.value), ("abstained", None, "keywords"), field)
            self.assertIn("triple negative", a.evidence_text, field)

    def test_keyword_only_receptor_status_is_abstained(self):
        out = v2(title="Proteomics of breast cancer cells", keywords="ER-positive; proteomics")       # SYNTHETIC
        self.assertEqual((out["er_status"].status.value, out["er_status"].source_type.value), ("abstained", "keywords"))

    def test_title_statement_with_supporting_keyword_is_still_asserted(self):
        out = v2(title="Phosphoproteome of triple-negative breast cancer cells", keywords="TNBC")       # SYNTHETIC
        self.assertEqual(label(out["subtype"]), ("asserted", "triple-negative (TNBC)"))

    def test_no_receptor_assertion_without_a_disease_context(self):
        out = v2(title="Proteome of HER2-positive gastric tumors")                                      # SYNTHETIC
        self.assertNotEqual(out["disease_context"].status.value, "asserted")
        self.assertEqual(out["her2_status"].status.value, "abstained")
        self.assertIn("dependency rule", out["her2_status"].note)


class TestNegation(unittest.TestCase):
    """Issue #56. All three titles are SYNTHETIC; no real instance exists in the development records."""

    def test_without_tnbc(self):
        title = "Breast cancer without TNBC samples"
        self.assertEqual(label(v1(title=title)["subtype"]), ("asserted", "triple-negative (TNBC)"))
        out = v2(title=title)
        self.assertEqual(out["subtype"].status.value, "abstained")
        for field in ("er_status", "pr_status", "her2_status"):
            self.assertNotEqual(out[field].status.value, "asserted", field)

    def test_without_er_positive(self):
        title = "Patients without ER-positive breast cancer"
        self.assertEqual(label(v1(title=title)["er_status"]), ("asserted", "positive"))
        self.assertEqual(v2(title=title)["er_status"].status.value, "abstained")

    def test_both_values_of_one_receptor_give_mixed(self):
        title = "Breast cancer HER2-negative and HER2-positive samples"
        self.assertEqual(label(v1(title=title)["her2_status"]), ("asserted", "positive"))
        self.assertEqual(label(v2(title=title)["her2_status"]), ("mixed", "negative; positive"))

    def test_not_only_is_not_a_negation(self):
        out = v2(title="Kinase signalling not only in ER-positive breast cancer cells")
        self.assertEqual(label(out["er_status"]), ("asserted", "positive"))

    def test_negation_in_an_earlier_sentence_does_not_carry_over(self):
        out = v2(title="Breast cancer", desc="Controls had no disease. ER-positive tumors were analysed.")
        self.assertEqual(label(out["er_status"]), ("asserted", "positive"))


if __name__ == "__main__":
    unittest.main()
