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

- **Deepest step reached:**
- **Time taken:**
- **Ambiguities / notes:**
- **Changed my mind:**

## PXD042941

- **Deepest step reached:**
- **Time taken:**
- **Ambiguities / notes:**
- **Changed my mind:**

## PXD045048

- **Deepest step reached:**
- **Time taken:**
- **Ambiguities / notes:**
- **Changed my mind:**

## PXD048700

- **Deepest step reached:**
- **Time taken:**
- **Ambiguities / notes:**
- **Changed my mind:**

## PXD059164

- **Deepest step reached:**
- **Time taken:**
- **Ambiguities / notes:**
- **Changed my mind:**

## PXD062508

- **Deepest step reached:**
- **Time taken:**
- **Ambiguities / notes:**
- **Changed my mind:**

## PXD066103

- **Deepest step reached:**
- **Time taken:**
- **Ambiguities / notes:**
- **Changed my mind:**

## PXD068299

- **Deepest step reached:**
- **Time taken:**
- **Ambiguities / notes:**
- **Changed my mind:**
