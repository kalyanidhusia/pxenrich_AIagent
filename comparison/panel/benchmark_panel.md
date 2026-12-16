# Benchmark Comparison Panel (`benchmark_panel.md`)

* **Version:** v1.0 (All 10 accessions verified against PRIDE, `bigbio/sdrf-annotated-datasets`, `known-issues.md`, and `NCEMS/HAMLET`)
* **Date:** 2026-12-02
* **Scoring Axes:**
  * **A1 — Selective Prediction & Abstention:** 0.0% false assertion rate; Step-5 publication recovery with valid evidence anchors
  * **A2 — Sample-to-File & Multiplex Reconciliation:** Run-to-sample + TMT/label channel mapping accuracy and clinical completeness
  * **A3 — Schema & Ontology Validity:** `parse_sdrf validate-sdrf` pass rate and exact OBO/OLS IRI granularity (`NCBITaxon`, `Uberon`, `DOID`, `ChEBI`, `Cellosaurus`)
  * **A4 — Pre-Flight Deposit Integrity:** Quarantine of 0-byte/stub/corrupt files and XML-vs-`.raw` header contradictions
  * **A5 — ML Anti-Leakage & Curator Efficiency:** `cohort_graph.json` subject/plex grouping and triage time per PXD

| PXD ID | Tier | Verified Repository Title (PRIDE / PX) | Community Coverage (Verified) | Primary Stress Test / Complication | Target Scoring Axes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `PXD030304` | Tier 1: Gold Standard & Scale | Pan-cancer proteomic map of 949 human cell lines (ProCan-DepMapSanger) | `bigbio`: YES (`PXD030304.sdrf.tsv`, 5,798 rows) · `HAMLET`: NONE | 949 cell lines across 5,798 runs; Cellosaurus linking; technical triplicates across instruments | A2, A3, A5 |
| `PXD018830` | Tier 2: Direct Head-to-Head | DIA-MS analysis of 21 breast cancer tissues | `bigbio`: YES (`PXD018830-DIA.sdrf.tsv`, 25 rows, 2 warnings) · `HAMLET`: YES (`PXD018830.sdrf_refinement_report.json`, 301 rows) | Cryptic `.raw` filenames; breast cancer receptor/subtype extraction; direct 3-way diff (`bigbio` vs. `HAMLET` vs. `pxEnrich`) | A1, A2, A3 |
| `PXD042941` | Tier 3: Keyword & PDX Trap | Antisense oligonucleotide-mediated inclusion of the TRA2β ultraconserved poison exon induces... | `bigbio`: NONE · `HAMLET`: NONE | Regression case (`rule:v0.2`): keyword-only `"TNBC"` leak and mixed-species `"patient-derived xenograft"` trap | A1, A3 |
| `PXD007721` | Tier 3: Step-5 Publication Escalation | Characterization of syntenin knockout exosomes from 4T1 murine breast cancer cells | `bigbio`: YES (`PXD007721.sdrf.tsv`) · `HAMLET`: NONE | Step-5 escalation case: key biological/experimental context lives in full-text paper rather than PRIDE XML | A1, A3 |
| `PXD000561` | Tier 3: Multi-Tissue Atlas | A draft map of the human proteome | `bigbio`: YES (`PXD000561.sdrf.tsv`) · `HAMLET`: PARTIAL (extraction JSONs only; no promoted SDRF) | Fine-grained normal human tissue mapping (`Uberon` parent vs. leaf granularity; normal vs. disease separation) | A2, A3 |
| `PXD010154` | Tier 3: Multi-Tissue Atlas | A deep proteome and transcriptome abundance atlas of 29 healthy human tissues | `bigbio`: YES (`PXD010154.sdrf.tsv`) · `HAMLET`: YES (`PXD010154.sdrf.tsv` + SLURM v3.0.1) | 29 healthy human tissues; multi-omics cross-linking (`PXD` ↔ transcriptomics) and baseline `Uberon` mapping | A2, A3 |
| `PXD016999` | Tier 3: Multiplexed Tissue Map | A Quantitative Proteome Map of the Human Body | `bigbio`: NONE · `HAMLET`: NONE | TMT multiplexed human tissues; 3-way reconciliation (`.raw` + search outputs + supplements) and `plex_id` anti-leakage grouping | A2, A3, A5 |
| `PXD043396` | Tier 4: Corrupt / Renamed Raw File | IPed-MS results with anti-Strep in VdΔulpb/Strep-SUMO strain | `bigbio`: YES + `known-issues.md` L29 (`peptides2.raw` = 14,333 B `.xlsx` renamed to `.raw`) · `HAMLET`: NONE | Fake `.raw` file (Excel workbook masquerading as `.raw`) that breaks downstream MS parsers if not quarantined in Stage 1 | A4 |
| `PXD055203` | Tier 4: Unmapped Clinical TMT Cohort | A Proteogenomic Analysis of Cervical Cancer Reveals Therapeutic and Biological Insights | `bigbio`: `known-issues.md` L56 (139 patients, TMTpro 16-plex + DIA, archive-level `_GroupNN.tar` sources) · `HAMLET`: NONE | Unmapped TMTpro 16-plex channels across 139 cervical cancer patients; tests clinical phenotype backfill + `cohort_graph.json` leakage guard | A1, A2, A4, A5 |
| `PXD084802` | Tier 1/3: Internal Ground-Truth Control | `[PRIVATE/EMBARGOED ON PRIDE]` HGSOC Th17 Vaccine Proteomics Cohort (118 files, 195 GB) | Private embargo (evaluated from local deposit ground truth) | Known wet-lab experimental design and sample hierarchy owned by submitting lab; tests local-to-SDRF fidelity | A1, A2, A3, A5 |
