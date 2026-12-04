# Curation log — Andrew Martin (gmartin4)

One entry per accession: deepest source step reached, time taken, anything ambiguous, and any record where I changed my mind.

**AI use:** Used Claude (AI assistant) to explain terminology (CDK4, ER, HER2, endoplasmic reticulum, H460 and MCF7 cell lines, 2D/3D culture), to explain how the status ladder distinguishes statuses (e.g. abstained vs unknown) without being given labels, and to fix JSON formatting. Labels and rationales are my own.

> **Note for Dr. Dhusia — labels made before the v4 rules.** I labeled both calibration accessions on Nov 14 using the original assignment (Oct 12 version). I did not know about the v4 materials (merged Nov 19: `START_HERE.md`, `RULES_CARD.md`, response forms, the Nov 24 calibration deadline) until after I had finished. Because of that:
> - **I ran the benchmark harness before committing my labels.** The "commit before your first harness run" rule did not exist in the version I was using.
> - **Some labels changed after I saw engine output**, all for PXD046327, each recorded under "Changed my mind" below: `her2_status` (unknown → derived negative from TNBC) and `er_status` (unknown → derived negative from TNBC). Other edits were value wording only (e.g. cell line values, "unknown" moved from the value slot to the status slot).
> - **My pre-harness labels still exist** in local backups taken before the first harness run on each accession, and I can provide them for the agreement statistics.
> - My TNBC → ER-/HER2- derivations followed the original assignment's trap rule ("TNBC implies ER−, PR−, HER2−"). The v4 rules card lists only ER−+PR−+HER2− → TNBC as a permitted inference, and my log and records are not yet in the v4 formats (Form 1, `null` quotes for unknown). I will bring them in line with whatever you advise.

## PXD046327 (calibration)

- **Deepest step reached:** 5
- **Time taken:** 1 hour 2 minutes
- **Ambiguities / notes:**
  - NOTICE: "mitochondria-ER" does NOT relate to (ER+/ER-) estrogen receptors. It stands for endoplasmic reticulum. This may trick the machine. Worth noting to Dr. Dhusia.
  - **Possible extraction bug (confirmed in harness output): "ER" = endoplasmic reticulum is read as estrogen receptor.**
    - Engine output for `er_status`: status `abstained`, scope `study_focus`, note: "The study involves ER as a subject of investigation, but the metadata does not state the cohort's receptor status."
    - Trigger: the submitter keyword "Mitochondria-ER-contacts". The `ER_FOCUS` pattern in `pxenrich/extraction.py` (line 82, `\bER(?:alpha|α)?\b`, case-insensitive) matches "ER" there because the hyphens count as word boundaries.
    - Knock-on effect: the TNBC rule (`extraction.py` lines 218–231) derives ER-/PR-/HER2- but only overwrites fields that are still `unknown`. Because `er_status` was already (wrongly) `abstained`, the engine derived HER2-negative from TNBC but not ER-negative for the same record.
    - My benchmark record for `er_status` disagrees with the engine's `abstained`; the engine's reason is a false match on endoplasmic reticulum, not an estrogen-receptor mention.
- **Changed my mind:**
  - changed my mind about her2_status after running the engine. found out that TNBC = ER-, PR-, and HER2-
  - sample_type: value changed from "Breast Cancer cell lines" to "cell lines".
  - er_status: first labeled `unknown`, because the only "ER" in the paper is the endoplasmic reticulum (mitochondria-ER contacts), not the estrogen receptor. Changed to `asserted` negative, derived from TNBC (TNBC = ER-, PR-, HER2-), the same reasoning I used for her2_status. The endoplasmic reticulum mention is still worth flagging because the medical jargon looks the same to an AI model (see the bug note above). 

## PXD037256 (calibration)

- **Deepest step reached:** 5
- **Time taken:** 1 hour 20 minutes
- **Ambiguities / notes:**
  - There is only one mention of HER2 in this accession, in the paper, and it is used as a reference; HER2 is not brought up again and no HER2 status is given for the cells.
- **Changed my mind:**
  - organism_context: value changed from "H460 and MCF7" (the cell line names) to the category "human cell line".
  - subtype: changed from "HER2" to no subtype stated.

## PXD007721

- **Deepest step reached:** 5
- **Time taken:** 1 hour 12 minutes
- **AI use:** asked Claude to explain terminology (syntenin, exosomes, knockout, 4T1) and to check JSON format/consistency. No labels or rationales were provided.
- **Ambiguities / notes:**
  - The study uses two cell lines: 4T1 (mouse, described as "triple-negative") and MCF-7 (human, described as "hormone receptor-positive"). That is why subtype is `mixed`.
  - "Triple-negative" appears in the paper near a discussion of previous studies, so it was unclear whether it described this study's cells. I decided the "observed differences between triple-negative 4T1 and hormone receptor-positive MCF-7 cells" sentence refers to this study's cells.
  - For ER and HER2, I could not find anything stating whether the cells came out positive or negative. TNBC suggests negative, but it is never stated directly, so I abstained. This differs from PXD046327, where I derived ER-/HER2- from TNBC under the original assignment's rule; the v4 rules card does not list TNBC → ER-/HER2- as a permitted inference (question raised in my PR).
  
- **Changed my mind (all before the first harness run):**
  - disease_context: status `asserted` with value "Mixed" → status `mixed`, value null (format fix).
  - organism_context: `asserted` "animal model" (quote about the mice) → `asserted` "human / animal model" → `mixed` "human and animal" (the rules card value), because the study uses both a mouse cell line (4T1) and a human cell line (MCF-7).
  - subtype: "Breast cancer" → "MDA-MB-231" → `unknown` → `asserted` TNBC → `mixed`, because the study uses both a triple-negative line (4T1) and a hormone receptor-positive line (MCF-7). MDA-MB-231 was dropped because the paper only suggests it for future studies.
  - er_status: `asserted` positive → `unknown` → `abstained` (TNBC is mentioned, but ER status is never stated).
  - her2_status: `unknown` → `abstained` (same reasoning as er_status).
- **Harness disagreements (labels committed before the run in 6ab9765; 0/6 agree with the engine):**
  - The engine's stored metadata for PXD007721 has no mention of MCF-7 or "triple-negative". It works from repository metadata and does not read the paper, which is where I found that evidence. This explains most of the disagreements below.

    | Field | My label | Engine | Harness outcome |
    |---|---|---|---|
    | disease_context | mixed | asserted "breast cancer" | false_assertion |
    | organism_context | mixed "human and animal" | asserted "animal model (mouse)" | false_assertion |
    | sample_type | asserted "4T1" | asserted "cell line / in vitro (extracellular-vesicle fraction)" | scope_error (value wording doesn't contain "4T1") |
    | subtype | mixed | unknown | scope_error |
    | er_status | abstained | unknown | scope_error |
    | her2_status | abstained | unknown | scope_error |

  - No labels changed after the harness run.

## PXD042941

- **Deepest step reached:** 2, thats all that was provided
- **Time taken:** 2 hour 10
- **Ambiguities / notes:**
- After looking into this PXD file, I was not able to find the publication of this article, the `PRIDE` page was empty, and nothing in the description of the PXD dataset mentioned anything about breast cancer
- The only thing I found was  `keywords:`  `triple negative breast cancer`, `breast cancer`, `patient-derived xenograft`; `organoid`, and `mass spectrometry`.
- All of these things were only found in the keywords. Nowhere else. 
- I also came across a few mentions of cell lines in the ProteomeCentral raw file list (step 1): QEp22-2406_Park_scramb1-MDA-MB231.raw and QEp22-2384_Park_scramb1-U87.raw. These are both cancer cell lines, the first being a breast cancer cell line and the second a brain cancer cell line.
- At first I did not use these file names as evidence, because they do not appear anywhere else in the files I was given, and there is no publication (pending) to explain them. I changed my mind and now use them as evidence for disease_context, sample_type, subtype, er_status and her2_status, since they are the only place that names the samples specifically.
- AI use: asked Claude to explain terminology (TRA2β, lncRNA, poison exon, antisense oligonucleotide, organoid, PDX / in vivo, MDA-MB-231, U87) and to check JSON format/consistency. No labels or rationales were provided.
- sample_type: at first I left the samples as organoid and PDX only, because the raw files did not state that the cell lines were also used. I then added the breast and brain cancer cell lines, to match the other fields that use the raw files as evidence.

- **Changed my mind (all before the first harness run):**
  - disease_context: `asserted` "TRA2β" -> `asserted` "cancer cell" -> `mixed` (file names show a breast cancer line and a brain cancer line).
  - sample_type: "organoid" -> "PDX" -> "PDX and organoid" -> "PDX and organoid and breast cancer cell lines and brain cancer cell lines" (added the raw-file quote) -> status `mixed`, since the study uses several kinds of samples.
  - subtype: `unknown` (source_step 5 -> 2, no publication available) -> `mixed`, source_step 1, with the file-name quote.
  - er_status: `unknown` -> `abstained` (breast cancer line named, but ER never mentioned).
  - her2_status: `unknown` -> `abstained` (breast cancer line named, but HER2 never mentioned). 
- **Harness disagreements (labels committed before the run in fdf6e39; 0/6 agree with the engine):**

    | Field | My label | Engine | Engine's evidence (source_type) | Harness outcome |
    |---|---|---|---|---|
    | disease_context | mixed | abstained | keywords; note: "'breast cancer' appears only in submitter keywords" | scope_error |
    | organism_context | mixed "human and animal" | asserted "human – patient-derived samples" | keyword list (labeled `species_field`) | false_assertion |
    | sample_type | mixed | asserted "patient-derived xenograft (PDX); organoid / tumoroid" | keywords | false_assertion |
    | subtype | mixed | asserted "triple-negative (TNBC)" | keywords | false_assertion |
    | er_status | abstained | asserted negative | "Derived: triple-negative = ER-, PR-, HER2-" (labeled `description`) | false_assertion |
    | her2_status | abstained | asserted negative | same derivation (labeled `description`) | false_assertion |

  - **Possible engine bug (keyword-only assertions):** the engine abstains on disease_context because "breast cancer" is keywords-only, but asserts subtype = TNBC from the same keyword list. That keyword-only TNBC then drives derived ER-negative and HER2-negative, whose source_type says `description` even though they came from keywords. The rules card says keywords alone cannot establish disease context, and v4 does not list TNBC → ER-/HER2- as a permitted inference. organism_context also turns the keyword "patient-derived xenograft" into "patient-derived samples", while the rules card treats PDX as `mixed` / `human and animal`.
  - No labels changed after the harness run.

## PXD045048

- **Deepest step reached:** 5
- **Time taken:** 45 minutes
- **AI use:** asked Claude to explain terminology (p53 / TP53, tumor suppressor, AKR1B1, metastasis, whole-cell extracts, 4T1-AKR1B1 / 4T1-GFP, biological triplicates, orthotopic model) and to check JSON format/consistency. No labels or rationales were provided.
- **Ambiguities / notes:**
  - The PRIDE record (step 2) lists "Diseases: Breast cancer" and describes the proteomics samples as whole-cell extracts of 4T1-AKR1B1 and 4T1-GFP cells.
  - 4T1-AKR1B1 and 4T1-GFP are two engineered versions of one cell line (4T1), with GFP as the control, so sample_type is a single cell line.
  - "Murine" (mouse) and "triple-negative" are only stated in the paper (step 5), so organism_context, subtype, er_status and her2_status use step 5 quotes.
  - For ER and HER2, the paper calls the cells triple-negative but never states ER or HER2 status directly, so I abstained. This matches how I handled PXD007721.
  - The paper also used a 4T1 orthotopic model (cells implanted in live mice) for the metastasis experiment. I could not really find another spot that mentions using the live mice so I didnt see its importance that much
- **Changed my mind (all before the first harness run):**
  - organism_context: value "animal" -> "animal model" (rules card wording); quote changed to the paper's "murine" sentence; source_step 2 -> 5.
  - sample_type: `mixed` -> `asserted` "cell line" (one cell line in two engineered versions, not several sample types).
  - er_status / her2_status: rationale wording fixed (TNBC implies ER-/HER2-, but neither is stated directly); status unchanged.
- **Harness disagreements (labels committed before the run in cbcb1be; 2/6 agree with the engine, no false assertions):**

    | Field | My label | Engine | Engine's note | Harness outcome |
    |---|---|---|---|---|
    | disease_context | asserted "Breast cancer" | asserted "breast cancer" (title) | — | pass |
    | organism_context | asserted "animal model" | asserted "animal model (mouse)" (species field) | — | pass |
    | sample_type | asserted "cell line" | unknown | "No sample-type terms found in available metadata." | missed_value |
    | subtype | asserted "TNBC" | unknown | "No subtype terms found in title, description, or keywords." | missed_value |
    | er_status | abstained | unknown | "No receptor-status statement found in available metadata." | scope_error |
    | her2_status | abstained | unknown | same | scope_error |

  - subtype, er_status and her2_status: my evidence ("triple-negative") is only in the paper (step 5), which the engine does not read. This is the same gap as PXD007721.
  - sample_type: my evidence is on the PRIDE page itself (step 2, in the `sampleProcessingProtocol` field), but the engine still found no sample-type terms. It appears to read only the title, description and keywords, not the sample processing protocol. Filed as BUG-gmartin4-07.
  - No labels changed after the harness run.

## PXD048700

- **Deepest step reached:** 2 (MassIVE page MSV000093890). No linked publication found yet.
- **Time taken:** 40 minutes
- **AI use:** asked Claude whether the MassIVE / ProteomeCentral pages count as valid sources (the dataset is marked "Non peer-reviewed") and how `unknown` differs from `abstained`. Claude also fixed two JSON syntax problems after I synced from my laptop: a tab character pasted from ProteomeCentral inside the organism_context quote, and a disease_context line that was accidentally deleted (restored as an empty placeholder). No labels or rationales were provided.
- **Ambiguities / notes:**
  - This dataset is hosted on MassIVE, not PRIDE, so step 2 is the MassIVE page.
  - The title and description talk about ER+ breast cancer and endocrine therapy, but I could not find anything describing the actual samples that were measured (what they tested on).
  - Most of this accession was done on my laptop and synced through my fork.
- **Changed my mind (all before the first harness run):**
  - At first I wasn't sure the page was a good source and considered marking all six fields `unknown`. After checking the rules (`unknown` is only for when no relevant evidence exists anywhere in the trail), I decided each field separately: abstained where the title/description mention the topic but don't describe the samples, unknown where I found nothing.
- **Harness disagreements (labels committed before the run in 590b924; 2/6 agree with the engine, 3 false assertions):**

    | Field | My label | Engine | Engine's evidence / note | Harness outcome |
    |---|---|---|---|---|
    | disease_context | abstained | asserted "breast cancer" | title | false_assertion |
    | organism_context | asserted "patient-derived" | asserted "human – patient-derived samples" | species field | pass |
    | sample_type | unknown | asserted "patient-derived xenograft (PDX)" | description: "...fulvestrant caused regression of patient-derived xenografts." | false_assertion |
    | subtype | abstained | unknown | "No subtype terms found in title, description, or keywords." | scope_error |
    | er_status | abstained | asserted "positive" | title ("...in ER+ breast cancer") | false_assertion |
    | her2_status | unknown | unknown | "No receptor-status statement found in available metadata." | pass |

  - disease_context and er_status: the engine took "ER+ breast cancer" in the title as a statement about the samples; I treated the title as the study topic.
  - sample_type: the engine found a sentence about patient-derived xenografts in the description that I need to review. This is all in the title, so its not too valid especially becasuse no information is found outside of the title 
  - No labels changed after the harness run (so far).

## PXD059164

- **Deepest step reached:** 4
- **Time taken:** 30 minutes
- **AI use:** asked Claude to explain terminology (MMTV-PyMT, murine, top-down proteomics, proteoform) and to check JSON format/consistency. No labels or rationales were provided.
- **Ambiguities / notes:** 
- **Changed my mind:** 
- **Harness disagreements (labels committed before the run in 590b924; 4/6 agree with the engine, 2 false assertions):**

    | Field | My label | Engine | Engine's evidence / note | Harness outcome |
    |---|---|---|---|---|
    | disease_context | abstained | abstained | "'breast cancer' appears only in submitter keywords, not in the title or description." | pass |
    | organism_context | abstained | asserted "animal model (mouse)" | species field: Mus musculus | false_assertion |
    | sample_type | abstained | asserted "cell line / in vitro" | title | false_assertion |
    | subtype | unknown | unknown | "No subtype terms found in title, description, or keywords." | pass |
    | er_status | unknown | unknown | "No receptor-status statement found in available metadata." | pass |
    | her2_status | unknown | unknown | same | pass |

  - organism_context and sample_type: after the first run I changed both from `abstained` to `asserted` ("animal model" and "tumor tissue") so the status matches my own rationale. Committed separately in 9f5078d.
- **Re-run after label changes (9f5078d; 5/6 agree with the engine, no false assertions):**

    | Field | My label | Engine | Harness outcome |
    |---|---|---|---|
    | disease_context | abstained | abstained | pass |
    | organism_context | asserted "animal model" | asserted "animal model (mouse)" | pass |
    | sample_type | asserted "tumor tissue" | asserted "cell line / in vitro" (from the title) | scope_error |
    | subtype | unknown | unknown | pass |
    | er_status | unknown | unknown | pass |
    | her2_status | unknown | unknown | pass |

  - sample_type: the engine says "cell line / in vitro" based on the title, which mentions MMTV-PyMT tumors, not cell lines. 

## PXD062508

- **Deepest step reached:** 4
- **Time taken:** 30 minutes
- **AI use:** asked Claude to explain terminology (MCF10DCIS.com, RAB5A, secretome, SILAC, collective motility) and to check JSON format/consistency. Claude also moved my disease_context and sample_type entries, which I had accidentally typed into the PXD066103 lines, into the PXD062508 lines. No labels or rationales were provided.
- **Ambiguities / notes:** 
- **Changed my mind (before the first harness run):**
  - organism_context: value "patient-derived" -> "cell line" (MCF10DCIS.com is a cell line, not patient material).
- **Harness disagreements (labels committed before the run in ad89dd5; 4/6 agree with the engine, no false assertions):**

    | Field | My label | Engine | Engine's evidence / note | Harness outcome |
    |---|---|---|---|---|
    | disease_context | asserted "breast cancer" | asserted "breast cancer" | title | pass |
    | organism_context | asserted "cell line" | asserted "human (sample source not detailed)" | species field: Homo sapiens | scope_error |
    | sample_type | asserted "MCF10A" | unknown | "No sample-type terms found in available metadata." | missed_value |
    | subtype | unknown | unknown | "No subtype terms found in title, description, or keywords." | pass |
    | er_status | unknown | unknown | "No receptor-status statement found in available metadata." | pass |
    | her2_status | unknown | unknown | same | pass |

  - organism_context: the engine only used the species field and did not pick up the named cell line (MCF10DCIS.com) in the description.
  - sample_type: after the first run I changed `asserted "MCF10A"` -> `unknown`, because MCF10A does not appear in this dataset's sources (the description names MCF10DCIS.com). Committed separately in c6d854d.
- **Re-run after the label change (c6d854d; 5/6 agree with the engine, no false assertions):** sample_type now passes (both unknown); organism_context is still a scope_error (my "cell line" vs the engine's "human (sample source not detailed)").

## PXD066103

- **Deepest step reached:** 5 (Yokoyama et al., Cancers 2025, PMID 40940979)
- **Time taken:** FILL IN
- **AI use:** asked Claude to explain terminology (RIME, ERBB2, interactome, mIgG control, MARCKS, TCGA) and to check JSON format/consistency. Claude also replaced a pasted tab character that broke the JSON and changed a `"null"` string to JSON `null`. No labels or rationales were provided.
- **Ambiguities / notes:**
  - This dataset is hosted on jPOST (JPST003937), not PRIDE, so step 2 is the jPOST page.
  - The er_status quote is from a TCGA analysis (public database tumors), not the specimens in this dataset, so I abstained.
- **Changed my mind (all before the first harness run):**
  - her2_status: asserted "negative" -> asserted "positive" -> abstained. HER2 was the target of the RIME pulldown, but no source states whether the specimen was HER2-positive or -negative.
  - sample_type: value "tumor-tissue" -> "cancer tissue" to match the paper's wording; source_step set to 5.
  - organism_context: fixed spelling of "patient-derived".
- **Harness disagreements (labels committed before the run in 050786a; 3/6 agree with the engine, no false assertions):**

    | Field | My label | Engine | Engine's evidence / note | Harness outcome |
    |---|---|---|---|---|
    | disease_context | asserted "breast cancer" | asserted "breast cancer" | title | pass |
    | organism_context | asserted "patient-derived" | asserted "human (sample source not detailed)" | species field: Homo sapiens | scope_error |
    | sample_type | asserted "cancer tissue" | unknown | "No sample-type terms found in available metadata." | missed_value |
    | subtype | unknown | unknown | "No subtype terms found in title, description, or keywords." | pass |
    | er_status | abstained | unknown | "No receptor-status statement found in available metadata." | scope_error |
    | her2_status | abstained | abstained | "Studying a receptor is not the same as the samples being receptor-positive or -negative." | pass |

  - sample_type and er_status: my evidence is only in the paper (step 5), which the engine does not read.
  - organism_context: FILL IN (the engine says the sample source is not detailed; my quote is the species list).
  - No labels changed after the harness run.

## PXD068299

- **Deepest step reached:** 2 (iProX IPX0013391000). No SDRF exists and the publication is pending, so steps 4 and 5 were not available.
- **Time taken:** FILL IN
- **AI use:** asked Claude to explain terminology (si-FoxO3a, apoptosis, DOX / doxorubicin, cell lysis and cell pellets, KEGG pathway names) and what can be learned from the raw files (file names only), and to check JSON format/consistency. Claude also replaced a pasted tab character that broke the JSON. No labels or rationales were provided.
- **Ambiguities / notes:**
  - This dataset is hosted on iProX, not PRIDE, so step 2 is the iProX page.
  - The raw files fall into two subprojects: `XA02436LQ_Ctrl_DOX` / `XA02436LQ_Si_DOX` (iProX subproject titled "XA02436LQ_MDA-M...") and `DE532LQ_Ctrl.TAM` / `DE532LQ_Si.TAM` (subproject titled "DE532LQ_MCF-7..."). The description only mentions the MDA-MB-231 / DOX experiment. FILL IN: how I handled the MCF-7 / tamoxifen subproject.
- **Changed my mind (all before the first harness run):**
  - organism_context: "patient-derived" -> "cell line" (the material is the MDA-MB-231 cell line, not patient material).
- **Harness disagreements (labels committed before the run in 30a5157; 3/6 agree with the engine, 1 false assertion by the harness's count):**

    | Field | My label | Engine | Engine's evidence / note | Harness outcome |
    |---|---|---|---|---|
    | disease_context | abstained | asserted "breast cancer" | title | false_assertion |
    | organism_context | asserted "cell line" | asserted "human (sample source not detailed)" | species field: Homo sapiens | scope_error |
    | sample_type | asserted "MDA-MB-231" | unknown | "No sample-type terms found in available metadata." | missed_value |
    | subtype | unknown | unknown | "No subtype terms found in title, description, or keywords." | pass |
    | er_status | unknown | unknown | "No receptor-status statement found in available metadata." | pass |
    | her2_status | unknown | unknown | same | pass |

  - disease_context: the engine asserted breast cancer from the title ("...in breast cancer cells..."); I had abstained even though my own rationale said the title gives breast cancer.
  - sample_type: the description names MDA-MB-231, but the engine found no sample-type terms.
  - After the first run I changed disease_context from `abstained` to `asserted "breast cancer"` so the status matches my rationale, and added the deepest step to the er_status / her2_status rationales. Committed separately in 37c0ece.
- **Re-run after the label change (37c0ece; 4/6 agree with the engine, no false assertions):** disease_context now passes. organism_context (scope_error) and sample_type (missed_value) are unchanged: the engine only reads the species field and finds no sample-type terms, so it misses the MDA-MB-231 cell line named in the description.
