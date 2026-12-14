# Eligibility review assignment provenance

This note was generated on 2026-12-10 by `make_review_assignments.py`. It contains no student names and no accession lists.

## Inputs

- Frozen queue: `eligibility_review_queue.tsv`, 212 candidates, SHA-256 `15adceb6a82c89e69b2ac3d8c936fa66cbed99775c3fd5bd1653a9477362bc42` (verified against `FROZEN_INPUTS.sha256`).
- Training-exposed accessions removed before assignment (8): PXD003544, PXD005554, PXD008246, PXD020585, PXD021394, PXD024139, PXD051458, PXD060347.
- Study-family accessions removed before assignment (1): PXD015773.
- Accessions assigned: 203.

## Allocation

- Public seed: 20261210. The eligible accessions are sorted, shuffled with this seed, and the first 14 form the shared set.
- Shared set: 14 accessions, reviewed independently by all 6 reviewers (the agreement set).
- Solo sets: the remaining 189 accessions, dealt in turn to reviewer IDs R01 to R06. Each solo accession has one student reviewer, and the instructor verifies every solo recommendation during adjudication.
- Reviewer IDs are mapped to students by a private random draw that does not use the public seed. The mapping is held only by the instructor, outside this repository.

| Reviewer ID | Shared | Solo | Total |
|---|---:|---:|---:|
| R01 | 14 | 32 | 46 |
| R02 | 14 | 32 | 46 |
| R03 | 14 | 32 | 46 |
| R04 | 14 | 31 | 45 |
| R05 | 14 | 31 | 45 |
| R06 | 14 | 31 | 45 |

## Commitment hashes of the private assignment files

These SHA-256 values allow the released, de-identified assignment files to be verified later against what reviewers actually received.

| File | SHA-256 |
|---|---|
| `R01_shared_assigned.tsv` | `1918f718ab73b015ccc95f1258410b98c136d950bfc64f3c9129d1393c698a11` |
| `R01_solo_assigned.tsv` | `ad9e78e2ebf43afd8a6f2a3a6c0920206b737fcada7f7c84dbf099ba3baf3cb5` |
| `R02_shared_assigned.tsv` | `f75270be4fd72997c025865b1e9cb6bf4a2206e5d285366de653d179b933de43` |
| `R02_solo_assigned.tsv` | `f86ecb8dbf2ee332ee9e6a99e2d189aef016a66186af056ec21377664832723f` |
| `R03_shared_assigned.tsv` | `01013fac89aecb16a32743a2e2e687b28193086e05d40df0d6471b14469cd50d` |
| `R03_solo_assigned.tsv` | `eb050010b3cc1acada385a914a40188c9b4dfd59d4e61051a49f6dc19f35ee1d` |
| `R04_shared_assigned.tsv` | `461f67860d2a4f862d5d113ddc138bebef11421d50662c4a182c57dd9dad2543` |
| `R04_solo_assigned.tsv` | `6e3683b4b80cb418d5e5e6e8e9a6b496c9901b6e0624a7f0b819c74902d8ed97` |
| `R05_shared_assigned.tsv` | `9aa388ee24cbdf9dba60f00e0679880462f8302979260f383d8db0ea7bb87d9f` |
| `R05_solo_assigned.tsv` | `7bf8474642d095aa51ceb8d8727d50208bb2e50765545d65a2cd50d67c057415` |
| `R06_shared_assigned.tsv` | `cf2d7debc490ecfd278cf109990e275213c45bc7c791fd21892cb4961e22dba4` |
| `R06_solo_assigned.tsv` | `d21a7caa7b2f1c752b93ef5422bbe9145ca3d03a64cb7065f87de87b035eca18` |

## Process

- Submission deadline: Friday, January 15, 2027. Submissions are sent privately by email, as described in `STUDENT_SUBMISSION_INSTRUCTIONS.md`.
- Seven curators were recruited. One did not complete the calibration set and is not a reviewer in this study, so the review has six reviewers.
- This allocation supersedes the draft in pull request #24, which was closed without merging because its shared set contained a training-exposed accession and its files were named by student.
