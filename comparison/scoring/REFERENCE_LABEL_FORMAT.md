# Reference label format v1 and strict scoring rules

This folder holds the scorer for the comparison study and the format of the reference labels it reads. The scorer implements sections 8 to 13 of `comparison/sdrf_tools/COMPARISON_PROTOCOL.md`, the negative control definition of AMENDMENT 2026-12-14 and the evidence basis of AMENDMENT 2026-12-14B. It was written before any reference label of the independent evaluation exists.

| File | Content |
|---|---|
| `strict_scorer.py` | The scorer. It reads reference labels and normalized system output, and it writes exact counts. |
| `vocabulary.json` | The scored fields, the controlled values, the states, the scopes, the evidence basis values and the map from pxEnrich wording to controlled values. |
| `test_strict_scorer.py` | The tests. Every label in them is synthetic. |

No reference label is stored in this folder. Reference labels stay outside the public repository until they are frozen and hashed.

## The five scoring decisions

The instructor made these decisions on 2026-12-22, after scoring 35 development cases by hand.

1. An output with the state `mixed` counts as an evaluable assertion.
2. A value that is true but coarser than the reference counts as supported and is reported separately as `supported_coarser`.
3. An output with the state `asserted` and several values is scored as a mixed output.
4. A triple-negative statement in a title counts as a description of the specimens only when the words apply to the measured cells or tumors.
5. Reference labels use the controlled vocabulary, and a `mixed` label lists every value.

One principle came out of the same exercise and governs every label: a reference label describes the measured material of the deposit, not everything in the publication. A xenograft or a patient cohort that appears only in a validation experiment of the paper is not part of the label.

Four further decisions were made the same day. They hold until the domain expert advises otherwise, and a change would be recorded as a dated amendment before reference labeling begins.

6. For `sample_type`, the label records the biological source and the measured fraction, and a claim of either is supported. Vesicles isolated from a cell line are an example.
7. In a deposit with several specimens, a receptor value inferred from a triple-negative statement is labelled for the named part only. A claim of that value for the whole deposit is `wrong_scope`.
8. A murine model that a source calls triple negative receives no inferred receptor values.
9. A receptor status that the source states in words, without assay detail, has the basis `stated`.

The same exercise settled three points of interpretation. A named breast cancer cell line establishes the disease context. A deposit that measures breast cancer material together with another cancer is `mixed`. Patient material that appears only in a companion experiment, such as immunohistochemistry, does not count for the organism or the sample type.

## Reference label file

The file is tab separated with these columns, in this order.

| Column | Content |
|---|---|
| `accession` | The dataset accession. |
| `field` | One of the seven scored fields: `disease_context`, `organism_context`, `sample_type`, `subtype`, `er_status`, `pr_status`, `her2_status`. |
| `entity` | The part of the deposit the label describes, for example one cell line. Empty when the label describes the whole deposit. |
| `scope` | `dataset` for the whole deposit, `cohort_subset` or `sample` for a part. |
| `ref_state` | `asserted`, `mixed`, `unknown`, `abstained`, `conflicting` or `not_evaluable`. |
| `ref_value` | Controlled values, separated by a vertical bar. Empty unless the state is `asserted` or `mixed`. |
| `basis` | For a receptor value: `assay`, `stated` or `inferred_tn`. Otherwise `not_applicable`. |
| `evidence_quote` | The exact sentence that supports the label. |
| `source_step` | 1 to 5, as in the curation assignment. |
| `source_url` | Where the sentence was read. |
| `reviewer` | A role such as `instructor`. No names. |
| `date` | The date of the label. |
| `also_supported` | Optional, for `sample_type` only. Further values that are also true of the same measured material, under decision 6. |
| `review_status` | Optional. `confirmed`, `proposed` or `held`. A file without this column is treated as confirmed. |

Rules that the scorer checks before it scores anything:

- Every accession has a label for each of the seven fields, also when the label is `unknown`.
- `asserted` carries exactly one value. `mixed` carries at least two and describes the whole deposit.
- A value that holds for part of the deposit is written as `asserted` with the scope `cohort_subset` or `sample` and a named entity. Several parts get one row each. Use this form when the rest of the deposit has no value for the field, and use `mixed` when the listed values together describe the whole deposit.
- A receptor value needs a basis. Any other label has the basis `not_applicable`.
- A label with the state `asserted`, `mixed`, `abstained` or `conflicting` needs an evidence quote.

## System output table

Every system is scored from the same table: `system`, `accession`, `field`, `state`, `value`, `scope`. The state is one of the six states or one of the missing-output categories of protocol section 13, such as `not_produced`. A system must have a row for every field that the reference covers. A field the system did not produce is written as an explicit `not_produced` row.

The command `from-pxenrich` builds this table from pxEnrich assertion rows. The map from pxEnrich wording to controlled values is in `vocabulary.json`. Normalizing SDRF output is a separate step with its own frozen mapping, as protocol section 6 requires.

## How a claim is judged

The scoring unit is the claim of protocol section 9: one value, for one field of one accession, at one scope. An output with one value for the whole deposit is one claim about the whole deposit. A mixed output, or an asserted output with several values, makes one claim per value, and each claim says that the value holds for part of the deposit. An output with the scope `study_focus` is not a claim.

| Category | When |
|---|---|
| `supported` | The value is in the reference, or in `also_supported`, and the claim does not reach further than the reference does. |
| `supported_coarser` | The same, with a value that is a defined parent of the reference value. The parents are listed in `vocabulary.json`. |
| `wrong_scope` | The value is claimed for the whole deposit, and the reference holds it for a part only. |
| `unsupported_value` | The value is not in the reference, or the reference holds no value. |

Each field also receives one category, for reading the results case by case. A field with no claim is `missed` when the reference holds a value, `correct_non_assertion` when it does not, and `missing_output` when the system reported a missing-output category. A field with claims takes the worst category among them, in the order unsupported value, wrong scope, supported but coarser, supported. All non-assertion states are equivalent for scoring.

## What is reported

- **Primary endpoint.** Claims that are `unsupported_value` or `wrong_scope`, divided by all evaluable claims, with the exact numerator and denominator. A system with no claim has no rate.
- **Supported-claim recall.** Reference values matched by a supported claim, divided by all reference values.
- **Coverage.** Fields with an evaluable assertion, and fields whose category is supported, each divided by all scored fields.
- **By field and by stratum.** The same counts for each field, and for each specimen class when a strata file is given.
- **Negative controls.** For the stratum `negative_control`: the accessions for which the system asserts breast cancer as the disease, or asserts any subtype or receptor status.
- **Evidence basis.** Supported receptor claims, split by the basis of the reference label they match.
- **Missing output.** Counted by category and never added to the unsupported claims.
- **Uncertainty.** A cluster bootstrap by accession gives a 95 percent percentile interval for the primary rate of each system and for the paired difference between systems.

## Fail closed

The scorer stops and lists every problem when a value is outside the vocabulary, a label is incomplete, a system lacks a row, a system reports an accession without reference labels, or a label is not confirmed. With `--draft` it accepts unconfirmed labels and missing quotes, and every output line is stamped `DRAFT`.

## Points that still need the instructor's confirmation

These follow from the protocol or were needed to make the rules complete. They are implemented as described and are easy to change.

1. The protocol defines the scoring unit as the claim, so the primary endpoint counts claims. The hand-scoring guide counted fields. Both are reported, and the claim count is the primary one.
2. A mixed output that lists no values is treated as one claim. It is supported only when the reference holds more than one value.
3. A value that is finer than the reference value is unsupported, because the reference does not support the added detail.
4. The bootstrap, its 10,000 resamples and its seed are not yet in the protocol. They belong in a dated amendment before the reference labels are opened.
5. Three choices in the pxEnrich map: `blood / immune cells` becomes `biofluid`, `circulating tumor cells` becomes `other`, and `mixed: human and animal model` becomes the two values `human` and `animal_model`.

## Commands

```bash
cd comparison/scoring
python -m unittest test_strict_scorer
python strict_scorer.py validate --reference REFERENCE.tsv
python strict_scorer.py from-pxenrich --rows ROWS.jsonl --system-name "pxEnrich rule:v0.1" --reference REFERENCE.tsv --out SYSTEM.tsv
python strict_scorer.py score --reference REFERENCE.tsv --system SYSTEM.tsv --strata STRATA.tsv --out RESULT
```

`score` writes `claims.tsv`, `fields.tsv` and `summary.json`. The summary records the SHA-256 of the reference file, of the system output and of the vocabulary.
