## pxEnrich AIagent — Project tracker

Evidence snapshot: **2026-12-14** · One product, one BioData Mining manuscript.

![Serpentine project roadmap: numbered milestones and status labels](pxenrich_roadmap.svg)

**3/12** milestones implemented or verified (2 code implemented, 1 verified); **2** active. This is a milestone count, not an estimate of remaining effort.

| Progress indicator | Count | Progress |
|---|---:|---|
| Curators in adjudication queue | 6/7 | `██████████████░░` |
| Example accessions selected | 10/10 | `████████████████` |
| External artifacts reported/available | 20/20 | `████████████████` |
| External validation outcomes (pass or fail) | 20/20 | `████████████████` |
| pxEnrich example runs complete | 0/10 | `░░░░░░░░░░░░░░░░` |
| Example accessions correctness-scored | 0/10 | `░░░░░░░░░░░░░░░░` |

A failed SDRF validation is a completed evaluation outcome, not a passing result. Reported means local evidence has been supplied; unverified is not a failure. Student queue counts are not completed adjudications.

### Fixed ten-PXD retrospective comparison

| Accession | BigBio artifact / validation | HAMLET artifact / validation | pxEnrich run | Correctness |
|---|---|---|---|---|
| PXD002619 | Available / Pass | Available / Fail | Unverified | Unverified |
| PXD018830 | Available / Pass + warning | Available / Fail | Unverified | Unverified |
| PXD015790 | Available / Pass | Available / Fail | Unverified | Unverified |
| PXD005554 | Available / Pass + warning | Available / Fail | Unverified | Unverified |
| PXD008012 | Available / Pass + warning | Available / Fail | Unverified | Unverified |
| PXD003977 | Available / Pass + warning | Available / Fail | Unverified | Unverified |
| PXD021394 | Available / Pass | Available / Fail | Unverified | Unverified |
| PXD001558 | Available / Pass + warning | Available / Fail | Unverified | Unverified |
| PXD012640 | Available / Pass | Available / Fail | Unverified | Unverified |
| PXD021232 | Available / Pass + warning | Available / Fail | Unverified | Unverified |

BigBio and HAMLET are historical SDRF artifacts; sdrf-pipelines is the validator, not a metadata extraction arm. Native pxEnrich JSON is not scored for SDRF validity. Six biological fields; coverage is not correctness.

Full milestone acceptance criteria and evidence: [tracker details](STATUS.md) · [milestone CSV](milestones.csv) · [comparison CSV](comparison_status.csv).
