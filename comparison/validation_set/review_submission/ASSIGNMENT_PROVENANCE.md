# Eligibility review assignment provenance

This note was generated on 2026-12-10 by `make_review_assignments.py`. It contains no student names and no accession lists.

## Inputs

- Frozen queue: `eligibility_review_queue.tsv`, 212 candidates, SHA-256 `15adceb6a82c89e69b2ac3d8c936fa66cbed99775c3fd5bd1653a9477362bc42` (verified against `FROZEN_INPUTS.sha256`).
- Training-exposed accessions removed before assignment (2): PXD051458, PXD060347.
- Study-family accessions removed before assignment (0): none in the queue.
- Accessions assigned: 210.

## Allocation

- Public seed: 20261210. The eligible accessions are sorted, shuffled with this seed, and the first 14 form the shared set.
- Shared set: 14 accessions, reviewed independently by all 6 reviewers (the agreement set).
- Solo sets: the remaining 196 accessions, dealt in turn to reviewer IDs R01 to R06. Each solo accession has one student reviewer, and the instructor verifies every solo recommendation during adjudication.
- Reviewer IDs are mapped to students by a private random draw that does not use the public seed. The mapping is held only by the instructor, outside this repository.

| Reviewer ID | Shared | Solo | Total |
|---|---:|---:|---:|
| R01 | 14 | 33 | 47 |
| R02 | 14 | 33 | 47 |
| R03 | 14 | 33 | 47 |
| R04 | 14 | 33 | 47 |
| R05 | 14 | 32 | 46 |
| R06 | 14 | 32 | 46 |

## Commitment hashes of the private assignment files

These SHA-256 values allow the released, de-identified assignment files to be verified later against what reviewers actually received.

| File | SHA-256 |
|---|---|
| `R01_shared_assigned.tsv` | `7878963abe6cf23a4e370b0cfdee5ab2e8e10c5758abe640207f00f8d3342ac1` |
| `R01_solo_assigned.tsv` | `1dabe517897c9c5c9b6164fff87d45be31f9d4b8d6f4d14e57d2f523be67c188` |
| `R02_shared_assigned.tsv` | `69034a6f980fa04d6a21dad93f782b8eb30843516ff353b9f0d144cac0db2134` |
| `R02_solo_assigned.tsv` | `32c9e86d4cebdb168590c35d17bb7748aed2d85a003619f17961ef78189f96ac` |
| `R03_shared_assigned.tsv` | `4d0475249494c1f6e92d7157dde311f4ac79e813c44c1cd443b28d055624abca` |
| `R03_solo_assigned.tsv` | `1e022fd4081c02e76efbe76ed5fb268664e2c6ac8516e84a40e783af7c27e9d9` |
| `R04_shared_assigned.tsv` | `aa0c16d961b2716b0ccd63862749b517f29167e5326a74fe1162e12a9d03b4c3` |
| `R04_solo_assigned.tsv` | `324da4948ec358840088158bf516cbec319a8017c04e04122eaaf8ad511fdf02` |
| `R05_shared_assigned.tsv` | `1165a9083ac0d8b50f3393e8313cc4de514497b8a51a14d3fa5d2ea47251efbe` |
| `R05_solo_assigned.tsv` | `1a90a08cbf5a299c653949708b2f4f40b14b1f7df89dec5fde3801262d72fd4c` |
| `R06_shared_assigned.tsv` | `7eadba90d5a421462ea91bf8c83eea98e8a48484ae35b821d14a677db0c112f1` |
| `R06_solo_assigned.tsv` | `b71cfcb7059d3fe7483c695e9192670f8ff46e54fe8aeadf3bc689f0ace77d83` |

## Process

- Submission deadline: Friday, January 15, 2027. Submissions are sent privately by email, as described in `STUDENT_SUBMISSION_INSTRUCTIONS.md`.
- Seven curators were recruited. One did not complete the calibration set and is not a reviewer in this study, so the review has six reviewers.
- This allocation supersedes the draft in pull request #24, which was closed without merging because its shared set contained a training-exposed accession and its files were named by student.
