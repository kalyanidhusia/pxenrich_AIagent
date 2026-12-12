# PIPELINE_LOCK.md — pxEnrich compatibility lock
**Audited:** 2026-12-02 · repo `kalyanidhusia/pxenrich_AIagent` @ `main` (6e688f4) · read-only audit, no core files modified
**Purpose:** freeze what exists before any gap-closing upgrade attaches. Everything new ships as **additive modules or sidecar files**; nothing below may be deleted, renamed, or schema-broken.

---

## A. What is built and passing (verified this audit)

| Component | File(s) | Status |
|---|---|---|
| Deterministic extraction engine `rule:v0.1` | `pxenrich/extraction.py` (439 L) | ✅ built; 3 confirmed bugs queued for `rule:v0.2` (see §D) |
| Data models (6 assertion states, 8 source types, scope) | `pxenrich/models.py` | ✅ stdlib dataclasses, serialized by API + MCP |
| SQLite + FTS5 evidence DB | `pxenrich/db.py` — tables `datasets`, `assertions`, `datasets_fts` (FTS5), `tool_log` | ✅ |
| Ingestion (PX/PRIDE/MassIVE/ProteomeCentral) | `pxenrich/ingest/` (4 modules) | ✅ metadata-level; SDRF file download/parse noted in code as a v1.1 milestone |
| Flask read API (10 endpoints) | `pxenrich/api.py` | ✅ `/api/health,stats,topics,topics/<t>,search,datasets/<acc>,datasets/<acc>/explain/<field>,compare,/,/<path>` |
| Read-only MCP server (4 tools) | `pxenrich/mcp_server.py` — `search_cancer_evidence`, `find_proteomics_datasets`, `get_dataset_evidence`, `compare_studies` | ✅ all read-only, calls logged to `tool_log` |
| Grounded-narrative LLM layer (optional, abstaining, key-gated) | `pxenrich/llm.py` | ✅ retrieval-only without a key; LLM never adds facts |
| Frontend | `frontend/` | ✅ static app over the API |
| Unit tests | `tests/test_pxenrich.py` | ✅ **16/16 passing** (2026-12-02) |
| Benchmark harness (selective prediction) | `tests/run_benchmark.py` + `tests/benchmark/benchmark_schema.json` + `example_records.jsonl` | ✅ exit 0 on example set; exits 1 iff false_assertion_rate > 0 |
| Student benchmark program | `submissions/<student>/`, `docs/` v4 training package, `.github/workflows/benchmark-submissions.yml` | ✅ 5/7 calibration PRs open (#3–#7); CI: schema = hard gate, harness = continue-on-error |

## B. Schemas and interfaces that must remain backward-compatible (FROZEN)

1. **Benchmark record JSONL** (`tests/benchmark/benchmark_schema.json`): fields `accession`, `field` (8 names: er_status, pr_status, her2_status, subtype, sample_type, organism_context, disease_context, treatment_context), `expected_status` (6 states), `expected_value`, `value_match`, `rationale`, `set`. Student submissions and CI depend on it mid-flight. **No changes until after v1.0 tag.** New per-record information goes in NEW optional fields or sidecar files, never by renaming/removing.
2. **`EvidenceAssertion` / `DatasetRecord` dataclass shapes** (`models.py`) as serialized by API + MCP. New metadata (confidence calibration, evidence anchors) = new optional attributes only.
3. **SQLite schema**: existing columns of `datasets`, `assertions`, `datasets_fts`, `tool_log` are append-only; new data = new columns with defaults or new tables.
4. **All 10 API routes and all 4 MCP tool names/signatures.** New capability = new endpoint/tool.
5. **`seed_datasets.json` record shape** and the seeded assignment reproduction (seed 20261113, the `' '.join(r.get('keywords',[]))` quirk, EXCLUDE set, calibration pair) — byte-identical regeneration is asserted; never "fix" the quirk.
6. **CI semantics**: JSON/schema validation = hard gate; harness disagreement = finding, not failure. Unchanged.
7. **Rules freeze**: `rule:v0.1` and the v4 RULES_CARD stay frozen until benchmark v1.0 (Dec 12 adjudication). Confirmed bugs land only as versioned `rule:v0.2` after the freeze.

## C. What this repo does NOT contain (scope honesty)

The upgrade brief references "our existing OLS ontology mapper," "HUPO-PSI `.sdrf.tsv` outputs," and "`.raw` header extraction." **None of these exist in this repository.** They belong to the original ARPILOT pxEnrich pipeline (HPC/local), which is not in this workspace and could not be audited here. Hooks marked **[ARPILOT]** in UPGRADE_PLAN.md attach there; auditing that codebase requires it to be pushed or attached.

## D. Known defects queued (do not fix before freeze)

`rule:v0.2` fix list (confirmed 2026-12-01, PXD042941, reporter: A. Martin): (1) subtype asserts from keyword-only evidence while disease_context correctly refuses it; (2) TNBC→ER−/PR−/HER2− derivation fires off keyword-only TNBC and hard-codes `source_type="description"`; (3) "patient-derived xenograft" matched as human patient-derived instead of mixed (RULES_CARD L47). PXD042941 joins the regression suite with the fix.

## E. Exact insertion hooks for the gap-closing upgrades

| Hook | Where | Attaches |
|---|---|---|
| H1 Ingest plugins | `pxenrich/ingest/` — new sibling modules; `run_ingest.py` gains optional flags | supplementary-file discovery, OmicsDI/GEO/BioSamples cross-links, manifest byte-size pre-flight |
| H2 Per-cell provenance | new optional fields on `EvidenceAssertion` + sidecar `*.provenance.json` | `{value, confidence, evidence_anchor}` without touching frozen schema |
| H3 Reconciliation | new module `pxenrich/reconcile.py` (+ external parsers) | 3-way raw-header × search-output × supplementary-table mapping **[mostly ARPILOT]** |
| H4 Student triage | new `tools/triage_report.py` + Form/CI additions | confidence-tiered review queue, gold-seed QC, error taxonomy, ORCID headers |
| H5 Anti-leakage sidecar | new emitter `pxenrich/cohort_graph.py` → `*.cohort_graph.json` | patient→biospecimen→plex→fraction graph for GroupKFold |
| H6 Validation gates | CI workflow additions | `parse_sdrf validate-sdrf` **[ARPILOT outputs]**, pre-flight receipts |

## F. External claims requiring verification before citation

bigbio/sdrf-annotated-datasets scale ("18,300 accessions"), completeness figures (37% disease / 10% age), HAMLET yield (16.8%), PXD030304 gold-standard composition, PRIDE Chatbot backend. **Verify against primary sources before any appears in a doc, grant, or manuscript.**
