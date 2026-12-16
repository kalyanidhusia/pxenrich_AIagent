# Superseded validation-set selection

These files preserve the first deterministic validation-set selection performed
in PR #20.

They are retained for provenance but MUST NOT be used for manuscript scoring.

The first-pass procedure sampled from `data/seed/seed_datasets.json`, which is a
development snapshot of the first 100 ProteomeCentral keyword-search matches
rather than a biologically verified breast-cancer eligibility cohort.

Two problems were identified before formal scoring:

1. Keyword-level false positives could enter the pool. For example, PXD074833
   is "Rabbit Lymphoid Proteomics Data" (Nesolagus netscheri) and contains
   "breast cancer" only in keywords.
2. Accession-level exclusions did not prevent study-level leakage. PXD046326
   was selected although the related PXD046327 project had already been used
   during pxEnrich calibration/development.

The original selector also scanned `comparison/**/*`, including its own
generated output directory, so rerunning it after committing the first output
could change the selected set.

No formal cross-system scoring was performed using this superseded set.

The replacement procedure uses a prospectively defined PRIDE-focused eligibility
manifest, explicit biological inclusion/exclusion criteria, study-level leakage
checks, and a selector whose inputs do not include its own outputs.
