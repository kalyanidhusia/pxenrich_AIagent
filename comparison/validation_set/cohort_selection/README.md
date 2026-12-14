# Independent cohort selection

This folder holds the deterministic selector for the independent evaluation cohort. It was committed on December 14, 2026, before any student eligibility review was returned. The design is recorded in `comparison/sdrf_tools/COMPARISON_PROTOCOL.md`, AMENDMENT 2026-12-14.

## Files

| File | Purpose |
|---|---|
| `select_independent_cohort.py` | The selector. Standard library only. |
| `cohort_strata.json` | Locked targets, seed and xenograft setting. Change it only by a dated amendment. |
| `specimen_class_template.tsv` | Header for the instructor's specimen class file. |
| `test_select_independent_cohort.py` | Fifteen synthetic tests. |

## What must exist before the selector can run

1. Every candidate accession has an adjudicated `yes`, `no` or `unresolved` in `comparison/validation_set/eligibility_decisions.tsv`.
2. Every eligible accession has a class in `specimen_class.tsv` in this folder. Copy the template, and use `clinical_specimen`, `experimental_model`, `xenograft`, `xenograft_unseparated` or `animal_model`. Use `xenograft` only when the source shows that human and host proteins can be distinguished, and `xenograft_unseparated` when it does not. Record the reason in the `basis` column.
3. The `xenograft_stratum` value in `cohort_strata.json` is `primary_model`. The domain expert decided this on December 14, 2026, and AMENDMENT 2026-12-14B records it.

The selector stops with a clear message if any of these is missing. It also stops if the exposure register, the study-family file or the seed index cannot be read.

## Running it

From the repository root:

```bash
python comparison/validation_set/cohort_selection/select_independent_cohort.py
```

It writes three files to `output/` in this folder: `independent_cohort.tsv`, `reserve_order.tsv` and `COHORT_PROVENANCE.md`. Running it again with the same inputs gives the same cohort.

## Running the tests

```bash
cd comparison/validation_set/cohort_selection
python -m unittest test_select_independent_cohort
```
