# pxEnrich AIagent — Evidence and acceptance criteria

Snapshot: 2026-12-14

Status: BUILT = implemented, not necessarily tested; VERIFIED = named acceptance gate met; REPORTED = local/prior evidence; ACTIVE = in progress; PENDING = not established; BLOCKED = known blocker.

| # | Milestone | Status | Evidence | Acceptance / next gate |
|---:|---|---|---|---|
| 1 | Define research gap | REPORTED | Prior project results: 962-dataset landscape; exact analysis receipts still to archive. | Archive source data, code and summary results. |
| 2 | Build evidence engine | BUILT | `pxenrich/extraction.py` (rule:v0.1), `models.py`, `db.py`, `ingest/`. | Clean-checkout ingest and extraction tests. |
| 3 | Web API and MCP tools | BUILT | `pxenrich/api.py`, `frontend/`, `pxenrich/mcp_server.py`: four tool definitions. | Smoke-test web API and each MCP tool. |
| 4 | Adjudicate student reference | ACTIVE | PRs #14/#23/#27; tracker reports 6/7 in adjudication queue, not adjudicated. | Resolve disagreements and freeze development reference with provenance. |
| 5 | Select ten example PXDs | VERIFIED | User-approved fixed retrospective panel; related cohorts retained. | Ten IDs recorded; no new selection required. |
| 6 | Run three-resource comparison | ACTIVE | Local logs: 6 external validations completed (BigBio 3 pass incl. warning; HAMLET 3 fail). | Pin 20 artifacts and ten inputs, run v0.1, validate 20 SDRFs and generate six-field coverage CSV/figure. |
| 7 | Score biological assertions | PENDING | No completed correctness table verified. | Adjudicate example claims; score support, scope, recall and coverage. |
| 8 | Correct biological rules v0.2 | PENDING | Main still reports rule:v0.1. | Freeze reference, fix documented failures, run regressions. |
| 9 | Evidence escalation and verification | PENDING | Current code supports retrieval and optional narrative; autonomous escalation not verified. | Trace planning, source retrieval, scope verification and justified abstention on a fixed suite. |
| 10 | End-to-end acceptance tests | PENDING | Runtime acceptance receipts not independently verified. | Pass clean-checkout tests, answer grounding, missing-source and clinical-boundary cases. |
| 11 | Public web and MCP demo | PENDING | Deployment instructions exist; public endpoint unverified. | Test HTTPS endpoints, client integration, secrets, rate limits and release tag. |
| 12 | Submit one BioData Mining paper | PENDING | Protocol PR #19 merged; results and manuscript not complete. | Amend protocol if needed; freeze evaluation, run direct LLM and feasible specialist comparator, finish figures and manuscript. |

Student tracker evidence: submissions/README.md, GitHub audit 2026-12-10 UTC

## Comparison evidence

| Accession | Context | Component | Status | Evidence |
|---|---|---|---|---|
| PXD002619 | Clinical tumors / reference material | bigbio_artifact | Available | comparison/sdrf_tools/retro10 (20 files, SHA256SUMS verified), merged in PR #32 |
| PXD002619 | Clinical tumors / reference material | hamlet_artifact | Available | comparison/sdrf_tools/retro10 (20 files, SHA256SUMS verified), merged in PR #32 |
| PXD002619 | Clinical tumors / reference material | bigbio_validation | Pass | comparison/sdrf_tools/retro10/validation_results.txt, sdrf-pipelines 0.1.6, merged in PR #32 |
| PXD002619 | Clinical tumors / reference material | hamlet_validation | Fail | comparison/sdrf_tools/retro10/validation_results.txt, sdrf-pipelines 0.1.6, merged in PR #32 |
| PXD002619 | Clinical tumors / reference material | pxenrich | Unverified | — |
| PXD002619 | Clinical tumors / reference material | scoring | Unverified | — |
| PXD018830 | Breast-tumor DIA | bigbio_artifact | Available | comparison/sdrf_tools/retro10 (20 files, SHA256SUMS verified), merged in PR #32 |
| PXD018830 | Breast-tumor DIA | hamlet_artifact | Available | comparison/sdrf_tools/retro10 (20 files, SHA256SUMS verified), merged in PR #32 |
| PXD018830 | Breast-tumor DIA | bigbio_validation | Pass + warning | comparison/sdrf_tools/retro10/validation_results.txt, sdrf-pipelines 0.1.6, merged in PR #32 |
| PXD018830 | Breast-tumor DIA | hamlet_validation | Fail | comparison/sdrf_tools/retro10/validation_results.txt, sdrf-pipelines 0.1.6, merged in PR #32 |
| PXD018830 | Breast-tumor DIA | pxenrich | Unverified | — |
| PXD018830 | Breast-tumor DIA | scoring | Unverified | — |
| PXD015790 | TNBC experiment | bigbio_artifact | Available | comparison/sdrf_tools/retro10 (20 files, SHA256SUMS verified), merged in PR #32 |
| PXD015790 | TNBC experiment | hamlet_artifact | Available | comparison/sdrf_tools/retro10 (20 files, SHA256SUMS verified), merged in PR #32 |
| PXD015790 | TNBC experiment | bigbio_validation | Pass | comparison/sdrf_tools/retro10/validation_results.txt, sdrf-pipelines 0.1.6, merged in PR #32 |
| PXD015790 | TNBC experiment | hamlet_validation | Fail | comparison/sdrf_tools/retro10/validation_results.txt, sdrf-pipelines 0.1.6, merged in PR #32 |
| PXD015790 | TNBC experiment | pxenrich | Unverified | — |
| PXD015790 | TNBC experiment | scoring | Unverified | — |
| PXD005554 | Mixed breast/ovarian ECM | bigbio_artifact | Available | comparison/sdrf_tools/retro10 (20 files, SHA256SUMS verified), merged in PR #32 |
| PXD005554 | Mixed breast/ovarian ECM | hamlet_artifact | Available | comparison/sdrf_tools/retro10 (20 files, SHA256SUMS verified), merged in PR #32 |
| PXD005554 | Mixed breast/ovarian ECM | bigbio_validation | Pass + warning | comparison/sdrf_tools/retro10/validation_results.txt, sdrf-pipelines 0.1.6, merged in PR #32 |
| PXD005554 | Mixed breast/ovarian ECM | hamlet_validation | Fail | comparison/sdrf_tools/retro10/validation_results.txt, sdrf-pipelines 0.1.6, merged in PR #32 |
| PXD005554 | Mixed breast/ovarian ECM | pxenrich | Unverified | — |
| PXD005554 | Mixed breast/ovarian ECM | scoring | Unverified | — |
| PXD008012 | Breast cancer phosphoproteomics | bigbio_artifact | Available | comparison/sdrf_tools/retro10 (20 files, SHA256SUMS verified), merged in PR #32 |
| PXD008012 | Breast cancer phosphoproteomics | hamlet_artifact | Available | comparison/sdrf_tools/retro10 (20 files, SHA256SUMS verified), merged in PR #32 |
| PXD008012 | Breast cancer phosphoproteomics | bigbio_validation | Pass + warning | comparison/sdrf_tools/retro10/validation_results.txt, sdrf-pipelines 0.1.6, merged in PR #32 |
| PXD008012 | Breast cancer phosphoproteomics | hamlet_validation | Fail | comparison/sdrf_tools/retro10/validation_results.txt, sdrf-pipelines 0.1.6, merged in PR #32 |
| PXD008012 | Breast cancer phosphoproteomics | pxenrich | Unverified | — |
| PXD008012 | Breast cancer phosphoproteomics | scoring | Unverified | — |
| PXD003977 | MCF-7 proteome | bigbio_artifact | Available | comparison/sdrf_tools/retro10 (20 files, SHA256SUMS verified), merged in PR #32 |
| PXD003977 | MCF-7 proteome | hamlet_artifact | Available | comparison/sdrf_tools/retro10 (20 files, SHA256SUMS verified), merged in PR #32 |
| PXD003977 | MCF-7 proteome | bigbio_validation | Pass + warning | comparison/sdrf_tools/retro10/validation_results.txt, sdrf-pipelines 0.1.6, merged in PR #32 |
| PXD003977 | MCF-7 proteome | hamlet_validation | Fail | comparison/sdrf_tools/retro10/validation_results.txt, sdrf-pipelines 0.1.6, merged in PR #32 |
| PXD003977 | MCF-7 proteome | pxenrich | Unverified | — |
| PXD003977 | MCF-7 proteome | scoring | Unverified | — |
| PXD021394 | Clinical cohort (related to PXD018830) | bigbio_artifact | Available | comparison/sdrf_tools/retro10 (20 files, SHA256SUMS verified), merged in PR #32 |
| PXD021394 | Clinical cohort (related to PXD018830) | hamlet_artifact | Available | comparison/sdrf_tools/retro10 (20 files, SHA256SUMS verified), merged in PR #32 |
| PXD021394 | Clinical cohort (related to PXD018830) | bigbio_validation | Pass | comparison/sdrf_tools/retro10/validation_results.txt, sdrf-pipelines 0.1.6, merged in PR #32 |
| PXD021394 | Clinical cohort (related to PXD018830) | hamlet_validation | Fail | comparison/sdrf_tools/retro10/validation_results.txt, sdrf-pipelines 0.1.6, merged in PR #32 |
| PXD021394 | Clinical cohort (related to PXD018830) | pxenrich | Unverified | — |
| PXD021394 | Clinical cohort (related to PXD018830) | scoring | Unverified | — |
| PXD001558 | Cancer/endothelial models | bigbio_artifact | Available | comparison/sdrf_tools/retro10 (20 files, SHA256SUMS verified), merged in PR #32 |
| PXD001558 | Cancer/endothelial models | hamlet_artifact | Available | comparison/sdrf_tools/retro10 (20 files, SHA256SUMS verified), merged in PR #32 |
| PXD001558 | Cancer/endothelial models | bigbio_validation | Pass + warning | comparison/sdrf_tools/retro10/validation_results.txt, sdrf-pipelines 0.1.6, merged in PR #32 |
| PXD001558 | Cancer/endothelial models | hamlet_validation | Fail | comparison/sdrf_tools/retro10/validation_results.txt, sdrf-pipelines 0.1.6, merged in PR #32 |
| PXD001558 | Cancer/endothelial models | pxenrich | Unverified | — |
| PXD001558 | Cancer/endothelial models | scoring | Unverified | — |
| PXD012640 | Mixed cell systems | bigbio_artifact | Available | comparison/sdrf_tools/retro10 (20 files, SHA256SUMS verified), merged in PR #32 |
| PXD012640 | Mixed cell systems | hamlet_artifact | Available | comparison/sdrf_tools/retro10 (20 files, SHA256SUMS verified), merged in PR #32 |
| PXD012640 | Mixed cell systems | bigbio_validation | Pass | comparison/sdrf_tools/retro10/validation_results.txt, sdrf-pipelines 0.1.6, merged in PR #32 |
| PXD012640 | Mixed cell systems | hamlet_validation | Fail | comparison/sdrf_tools/retro10/validation_results.txt, sdrf-pipelines 0.1.6, merged in PR #32 |
| PXD012640 | Mixed cell systems | pxenrich | Unverified | — |
| PXD012640 | Mixed cell systems | scoring | Unverified | — |
| PXD021232 | Mouse cancer-associated muscle | bigbio_artifact | Available | comparison/sdrf_tools/retro10 (20 files, SHA256SUMS verified), merged in PR #32 |
| PXD021232 | Mouse cancer-associated muscle | hamlet_artifact | Available | comparison/sdrf_tools/retro10 (20 files, SHA256SUMS verified), merged in PR #32 |
| PXD021232 | Mouse cancer-associated muscle | bigbio_validation | Pass + warning | comparison/sdrf_tools/retro10/validation_results.txt, sdrf-pipelines 0.1.6, merged in PR #32 |
| PXD021232 | Mouse cancer-associated muscle | hamlet_validation | Fail | comparison/sdrf_tools/retro10/validation_results.txt, sdrf-pipelines 0.1.6, merged in PR #32 |
| PXD021232 | Mouse cancer-associated muscle | pxenrich | Unverified | — |
| PXD021232 | Mouse cancer-associated muscle | scoring | Unverified | — |

Preserve the existing independent-validation framework separately. This retrospective demonstration is not an independent holdout. Do not expose private curator judgments, credentials or embargoed data.
