# UPGRADE_PLAN.md — mapping the 6 gap-closing capabilities onto the existing pipeline
**Status:** proposal only (STEP 2 + STEP 3). Nothing here is implemented. Applies AFTER benchmark v1.0 freeze (Dec 12) except where marked "freeze-safe." Governed by PIPELINE_LOCK.md: additive modules and sidecars only.

**Stage naming.** The original 4-stage plan (Ingestion → Extraction → Validation → SDRF + Master Table) spans two codebases: this repo (`pxenrich_AIagent` — evidence engine, benchmark, API/MCP) and the ARPILOT pipeline (HPC/local — SDRF generation, ontology mapping, raw files). Items marked **[ARPILOT]** attach there and need that codebase in a workspace before diffs can be written.

---

## STEP 2 — capability map

### Stage 1 · Ingestion (keep: `pxenrich/ingest/` PX/PRIDE/MassIVE/ProteomeCentral fetchers)
| Add | Module (new) | Gap | Notes |
|---|---|---|---|
| Supplementary `.xlsx/.csv/.pdf` discovery (list + fetch from PRIDE file manifest) | `ingest/supplementary.py` | 1 | discovery freeze-safe; parsing is v2 |
| OmicsDI cross-linking PXD↔GSE/BioSample | `ingest/omicsdi.py` | 1 | additive columns on `datasets` or sidecar |
| Pre-flight manifest byte-size check (flag 0-byte/stub files) | `ingest/preflight.py` → `*.preflight.json` | 5 | freeze-safe; deterministic |
| `.raw` header extraction (ThermoRawFileParser) | **[ARPILOT]** | 2,5 | heavy downloads; not in this repo |

### Stage 2 · Extraction (keep: deterministic `rule:v0.1` engine + abstention states + grounded LLM layer)
| Add | Module (new) | Gap | Notes |
|---|---|---|---|
| Per-cell `{value, confidence, evidence_anchor}` | optional fields on `EvidenceAssertion` + `*.provenance.json` sidecar | 3 | anchor grammar: `[PX_API]`, `[Paper §S:P]`, `[SuppTable:Sheet:Row]`, `[SearchOutput:File:Header]`, `[RAW_Header:Scan]` |
| Source-escalation agent layer (local → ProteomeCentral → PRIDE REST → SDRF → publication; no free web) | `pxenrich/agent/` (tracker tasks 9–15, already planned) | 1 | step-5 benchmark records (Martin, PXD007721) are its ground truth |
| 3-way reconciliation (raw headers × `msms.txt`/`mqpar.xml`/DIA-NN reports × supp tables) | `pxenrich/reconcile.py` + **[ARPILOT]** parsers | 2 | second-paper scope; design doc first |
| `rule:v0.2` bug fixes (PXD042941 cluster) | `extraction.py`, versioned | — | post-freeze; PXD042941 → regression suite |

### Stage 3 · Validation & student triage (keep: benchmark schema, harness, CI, Forms 1–4, blinding rule)
| Add | Where | Gap | Notes |
|---|---|---|---|
| Confidence-tiered triage report (green ≥ threshold auto-locked, amber/red routed with anchors) | `tools/triage_report.py` (reads engine output + provenance sidecar) | 3 | threshold calibrated from calibration-round data, not assumed 0.95 |
| Gold-seed QC injection (~10% known-answer records in assignments) | assignment generator v3 | 6 | seed from OUR adjudicated v1.0 records first; PXD030304 only after verification |
| Error taxonomy on every adjudicated disagreement (`missing_supplement`, `wrong_granularity`, `factor_vs_characteristic`, `keyword_only_evidence`, …) | Form 3 field + task-8 notebook | 6 | retro-taggable onto calibration round |
| source_step-stratified scoring (steps 1–4 = engine bugs vs step 5 = evidence gaps) | task-8 agreement notebook | — | already committed to; freeze-safe |
| Student ORCID provenance | benchmark v1.0 metadata header + manuscript | 6 | collect 7 ORCIDs before Dec 12 tag; real credit, zero code |
| Adversarial review receipts (SHA-256 over reviewed artifact) | CI step | 3 | freeze-safe, additive |

### Stage 4 · FAIR output & master table (keep: API, MCP tools, master JSONL/DB outputs)
| Add | Where | Gap | Notes |
|---|---|---|---|
| `cohort_graph.json` sidecar (patient→biospecimen→plex→fraction→data_file) per dataset | `pxenrich/cohort_graph.py` + API `/api/datasets/<acc>/cohort_graph` (new route) | 4 | **first post-freeze build** — small, novel, additive, ML-reviewer-facing |
| `parse_sdrf validate-sdrf` hard gate on `.sdrf.tsv` leaving sandbox | **[ARPILOT]** CI | 5 | conda: `bioconda::sdrf-pipelines` |
| Pre-flight execution receipt required before "reusable" flag | **[ARPILOT]** + `preflight.json` from Stage 1 | 5 | |

## STEP 3 — incremental diff sequence (one PR each, testable in isolation)

| # | PR | Files | When | Risk |
|---|---|---|---|---|
| 1 | Docs: this plan + lock | `PIPELINE_LOCK.md`, `UPGRADE_PLAN.md` | now (freeze-safe) | none |
| 2 | task-8 agreement notebook, source_step-stratified (conda env.yml) | `analysis/` (new dir) | before Dec 12 | none — read-only analysis |
| 3 | ORCID collection + v1.0 metadata header | `docs/`, tag metadata | before Dec 12 tag | none |
| 4 | `rule:v0.2`: 3 bug fixes + PXD042941 regression records | `extraction.py`, `tests/benchmark/` | after freeze | contained; harness guards |
| 5 | `preflight.py` + `*.preflight.json` | `pxenrich/ingest/` | after freeze | none — new module |
| 6 | Provenance sidecar: optional assertion fields + `*.provenance.json` | `models.py` (additive), new writer | after freeze | low — optional fields only |
| 7 | `cohort_graph.py` + new API route + schema doc | new module | after freeze | low — sidecar |
| 8 | `supplementary.py` + `omicsdi.py` discovery | `pxenrich/ingest/` | v2 | medium — network surface |
| 9 | Triage report generator + error taxonomy | `tools/`, Form 3 | v2 | low |
| 10 | Agent layer (tracker 9–15), scored on step-5 records | `pxenrich/agent/` | v2 / paper 2 | the research itself |
| 11 | 3-way reconciliation design doc, then build | `docs/RECONCILE_DESIGN.md` → **[ARPILOT]** | paper 2 | high effort |

**Rule of application:** each PR merges only with 16/16 unit tests passing, harness exit 0 on the regression set, and no change to any frozen interface in PIPELINE_LOCK.md §B.

---

## Architecture diagram (amended)

Two corrections vs. the draft diagram this is based on: (a) in this repo the original Stage-2 extractor is the **deterministic rule engine** (`rule:v0.1`) — the LLM layer never extracts facts, it only narrates over retrieved records; (b) students in the benchmark track annotate **blind** (commit-before-compare), they do not edit engine output — the triage UI below is a separate v2 *production-curation* role and must never replace the blind benchmark track.

```
ORIGINAL (as built today — two codebases)
[PRIDE/PX/MassIVE API] ─▶ [Deterministic rule:v0.1 engine, abstention-first] ─▶ [BLIND student benchmark
 (this repo, metadata)     (this repo; LLM = narrative only, never facts)        + harness CI gate]
                                                                                  │
[ARPILOT, HPC/local]: LLM text parse ─▶ OLS ontology map ─▶ .sdrf.tsv + Master Table

UPGRADED (additive layers; [NEW] = UPGRADE_PLAN items, [ARPILOT] where marked)
STAGE 1  MULTI-MODAL INGESTION & PRE-FLIGHT
         core PX-XML/API (kept) · supp .xlsx/.pdf + OmicsDI/GEO/BioSamples [NEW]
         byte-size manifest + .raw-header contradiction quarantine [NEW, raw part ARPILOT]
STAGE 2  RECONCILIATION & PROVENANCE
         deterministic rules (kept) · deterministic MS params from .raw/mqpar/DIA-NN [NEW, ARPILOT]
         3-way sample↔file reconciliation [NEW, paper 2] · per-cell {confidence, evidence_anchor}
         provenance sidecar [NEW]
STAGE 3  VALIDATION, ADVERSARIAL REVIEW & HUMAN ROLES (two tracks)
         track A (kept, frozen): blind student benchmark, commit-before-compare, harness gate
         track B [NEW, v2]: triage UI — high-confidence cells locked, amber/red routed with
         anchors + adversarial critique + SHA-256 receipts · gold-seed QC · error taxonomy
         OLS ontology mapping (kept) [ARPILOT]
STAGE 4  FAIR OUTPUTS & ANTI-LEAKAGE
         API/MCP + master outputs (kept) · parse_sdrf hard gate [ARPILOT] ·
         curator ORCID headers [NEW] · cohort_graph.json patient→biospecimen→plex→fraction [NEW]
```
