# pxEnrich: how I visualize the paired metadata-extraction benchmark

I am developing pxEnrich because a proteomics researcher looking for a particular breast cancer subtype or receptor status needs more than a keyword match in ProteomeXchange. I want to know whether a system can distinguish a study's stated scientific motivation from the biological material that was actually measured, and whether it can refrain from making a clinical or biological claim when the repository description is insufficient.

These figures are part of that evaluation. I am sharing the plotting procedure before releasing the biological benchmark results. I am keeping the inference records, adjudicated references and independent evaluation material separate while the study is in progress.

## What I compared

I use 58 development accessions, two prompting conditions and seven metadata fields: disease context, organism context, specimen/sample type, subtype, ER, PR and HER2. The development set is not my independent evaluation set. The minimally guided prompt is not a zero-knowledge or zero-instruction condition: both prompts use the same controlled schema, constrained vocabulary, repository evidence and abstention instructions. The biologically guided condition adds specific interpretation rules. I keep the same evidence available to both conditions.

My final development design has 14 models across NRP, OpenAI, Anthropic and Google. I use the model identifiers recorded in the frozen plans and preserve returned model identities in the existing exports. The three counts are 58 accessions, 1,624 planned biological requests (58 × 14 × 2) and 11,368 planned field decisions (1,624 × 7). I do not interpret field decisions as independent biological samples. One accession contributes several correlated field decisions. Synthetic compatibility requests are separate; they are not breast cancer observations or independent replicates.

I retain failed technical requests in the study record. A model that supplied nothing because of truncation, timeout or service failure did not necessarily decide that a receptor status was unknown. Conversely, a model may return a valid schema and still make an unsupported claim. I need to see both behaviors separately.

## What each figure asks

I am saving the following individual panels rather than making decisions about the final manuscript layout before all evidence is available.

| File stem | Question I want to answer | Denominator and boundary |
| --- | --- | --- |
| A_paired_field_change | Does the same model assert a field more or less often after I provide biological guidance? | Jointly produced fields for each model and field, up to 58 pairs; difference in percentage points, with the pair count printed. |
| B_accession_change | Is the change spread across accessions, or concentrated in a few? | Accession-level differences on seven jointly produced fields; show the complete-pair count out of 58. Individual points and median, no pseudoreplication. |
| C_paired_transitions | Did guidance cause new assertions, withheld assertions, changes to a value/scope/entity, or no change? | 406 planned pairs per model; technical unavailable pairs shown separately. Changed non-assertion states are separate from changed assertions. |
| D_technical_outcomes | Did the requests execute and return schema-valid responses? | 58 planned requests per model/arm; failures are retained. |
| S01_coverage | What changes if I look only at produced fields instead of all planned fields? | Show both denominators, plus unproduced-field rate. |
| S02_paired_disagreement | How often did the two prompts produce distinct decisions on the same available field? | Jointly produced field pairs; disagreement is not an error or a biological improvement. |
| S03_evidence_quotes | Does a model provide literal evidence spans from the supplied text? | Emitted claims, not fields; exact numerator/denominator. Literal quotation does not by itself establish biological support. |
| S04_latency | How long did successful requests take? | Median and IQR for reported successful-request latencies; includes service and network effects, not isolated inference speed. |
| S05_input_tokens / S06_output_tokens | How much provider-reported input and output was used? | Median and IQR among successful requests with reported values. Accounting differs by provider; output includes reported reasoning where available. |
| S07_estimated_cost | What did the paid biological requests cost according to the local estimates and reserves? | Fully accounted paid arms only. Estimates/reservations are not invoices; missing estimates and free-provider rows are not represented as zero. |
| S08_request_failure_anatomy | What kinds of terminal request outcomes were retained? | Exact exporter categories with counts by arm. These do not identify biological errors. |
| S09_synthetic_compatibility | Did the saved connector compatibility tests work? | Synthetic requests only; retain failed attempts. Token and latency examples use the first valid response per arm. NRP canaries are not in this commercial/Google synthetic export. |

For panels A and B I made the availability rule explicit. I compare claims only when both prompts produced the field. In B an accession needs all seven fields available under both prompts. This avoids treating technical absence as abstention. It also conditions on successful output, so I show the missingness and complete-pair denominators rather than treating these analyses as representative of all planned work. Panel C retains the technically unavailable pairs. I use a fixed provider/model order, not an order selected from the observed performance.

## What I deliberately have not scored

My development biological correctness analysis requires reviewed reference labels, including the PR field. I will not substitute a held or disputed reference with a negative label. I also reserve four panels for the independent evaluation: unsupported/wrong-scope claim risk versus supported-claim recall, paired risk differences versus rule v0.2, claim-error anatomy by field and negative controls. The intended independent study has 30 primary human accessions, 6 animal models and 10 negative controls; I will report actual achieved sizes and keep them separate. I will lock comparator selection and validate the scorer before exposing independent results. I will use the agreed accession-cluster paired bootstrap (10,000 draws, seed 20270115) when the reference and scorer are ready. I am not treating this plotting design, prepared after development inference began, as a retrospective preregistration.

The pending panels contain no fabricated numbers. They stay blank until the necessary reviewed data and scorer output exist. I will return to the score adapter once the scorer contract is locked. The current script does not calculate accuracy, risk, recall, uncertainty intervals or adjudication decisions.

## Reproducing my figures locally

I run the existing offline export notebook first. It creates timestamped directories with the data tables, source hashes and manifests. I then point this plotting script at the saved development export; it will also read a sibling synthetic export when available. The plotting script verifies the hashes for the input TSVs it reads. It fails on duplicate model/arm/accession records, inconsistent summaries and incompatible field sets. It does not contact providers or load reference labels.

From the repository root:

```bash
python -m unittest discover -s comparison/multimodel -p 'test_plot_benchmark.py' -v
python comparison/multimodel/plot_benchmark.py \
  --export results/multimodel/paired_dev58/benchmark-export-YYYYMMDDTHHMMSSZ/development \
  --out results/multimodel/paired_dev58/figures-YYYYMMDDTHHMMSSZ
```

The dependencies are Python 3.10+, pandas, NumPy and Matplotlib (tested on Python 3.12.16, pandas 2.2.3, NumPy 2.3.5 and Matplotlib 3.10.8). The new folder must not exist. Each figure is saved as PNG (300 DPI), SVG, PDF and an exact plotting-source TSV. A figure index and hash manifest preserve the script, table hashes and package versions. I use a new folder for each export instead of replacing a previous figure.

The legacy export can contain an earlier 348-request Gemini plan in the status table. The plotting script tolerates this only for a not-started Gemini group; the final design has two Google models and 232 biological requests. I do not silently include Neon. Models without completed exports occupy visibly pending slots; partial or paused group results do not enter the coverage or paired scores until completed. The technical outcome charts can show recorded partial exports.

For a summary-only diagnostic preview, add `--summary-preview`. It deliberately does not claim manifest verification; panels requiring individual request or field records remain blank. I do not use that preview for final manuscript figures.

The accompanying unit tests generate entirely artificial model outputs and accessions, check both 12-model and 14-model representations, ensure pending values are not treated as zero, reject tampering and duplicate keys, and render every figure format. I do not publish the actual biological inference tables or any independent adjudication records in this plotting-code release.
