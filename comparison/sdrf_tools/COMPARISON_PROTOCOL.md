# Prospectively locked comparison protocol — pxEnrich, HAMLET, and SDRF-agent baselines

**Protocol drafted:** 2026-12-06
**Status:** LOCKED upon merge to `main`.

This protocol was written after preliminary ecosystem reconnaissance and inspection of selected public metadata resources, but **before formal cross-system scoring and before final independent-validation evaluation**.

After merge, changes to the study design, endpoints, normalization rules, or scoring definitions must be recorded as dated amendments. Previously locked text is not silently rewritten.

---

## 1. Primary research question

Among biological metadata claims emitted for public breast-cancer proteomics datasets, does pxEnrich's evidence-grounded selective-prediction framework reduce **unsupported or wrong-scope biological assertions** while retaining useful evidence-supported coverage compared with external SDRF-generation approaches?

The primary analysis evaluates assertion reliability jointly with coverage. A system is not considered superior merely because it abstains more frequently.

---

## 2. Study design

The evaluation contains three distinct dataset groups.

### A. External artifact comparison set

These datasets are used to compare existing public SDRF artifacts across ecosystems. They are **not an independent holdout**.

| PXD | Rationale |
|---|---|
| `PXD002619` | Clinical breast-tumor proteomics spanning ER/PR-positive, HER2-positive, and triple-negative groups; BigBio and HAMLET v2.2.5 SDRFs available |
| `PXD018830` | Human breast-tumor dataset with subtype-level annotations and acquisition/sample-mapping complexity; BigBio and HAMLET v2.2.5 SDRFs available |
| `PXD015790` | TNBC breast-cancer cell-line experiment; provides a model-system contrast to patient-tissue datasets; BigBio and HAMLET v2.2.5 SDRFs available |

This set is used primarily for cross-ecosystem representation, scope, provenance, completeness, and SDRF-validity analyses.

### B. Development / adversarial regression set

These datasets were previously examined during pxEnrich development, student annotation, documentation, or failure analysis. They **must not contribute to the primary independent-validation performance estimate for `rule:v0.2`**.

| PXD | Role |
|---|---|
| `PXD042941` | Known keyword-only TNBC / receptor-derivation / PDX-scope failure case for `rule:v0.1` |
| `PXD046327` | Shared student calibration case containing abbreviation/context challenges and TNBC cell-line metadata |
| `PXD007721` | Murine breast-cancer/publication-escalation case |
| `PXD052290` | Worked-example and provenance/quote-correction case |

These cases test whether known failure modes are repaired without introducing regressions.

### C. Independent validation set

The final primary performance analysis will use a prospectively selected set of public breast-cancer ProteomeXchange/PRIDE datasets that were not used for:

- student calibration or annotation training;
- biology-primer or quiz examples;
- pxEnrich worked examples;
- rule-development debugging;
- known regression cases;
- manual development of `rule:v0.2`.

Eligibility and sampling code will be committed before labels or system outputs from the selected validation accessions are reviewed.

The selection procedure, random seed, eligible-accession manifest, exclusions, and final selected accession list will be preserved in git.

Target: at least **12 independent PXDs**, subject to the preregistered eligibility criteria.

---

## 3. Systems and artifacts

| Arm/resource | Role | Versioning requirement |
|---|---|---|
| pxEnrich `rule:v0.1` | Frozen development baseline | exact git commit / release |
| pxEnrich `rule:v0.2` | Post-freeze corrected system | locked commit before independent-validation scoring |
| HAMLET | External agentic metadata/SDRF comparator | exact release and git SHA; v2.2.5 artifacts where specified |
| `bigbio/sdrf-skills` | Agentic SDRF baseline only if reproducibly executed under this protocol | exact release/commit + agent runtime + model |
| Direct LLM | Optional controlled baseline | exact model/version/settings |
| BigBio `sdrf-annotated-datasets` | External community annotation corpus | exact git SHA |
| `sdrf-pipelines` | Neutral SDRF validator | exact version |
| SDRF-Proteomics specification | Normative standard | exact specification version |
| `sdrf-templates` | Validation/template rules | exact commit/version |

CompOmics `agentic-metadata` is treated as architectural lineage relevant to HAMLET and is not counted as an independent comparator unless a clearly distinct standalone configuration is evaluated.

---

## 4. Controlled vs. historical comparisons

Existing HAMLET and BigBio artifacts were generated under their own historical pipelines and source-access conditions. They are therefore analyzed as an **external artifact comparison**, not as if all systems received identical inputs.

For formal scoring, all system outputs are evaluated against the same frozen evidence package for each PXD.

Where `sdrf-skills` or a direct LLM is executed prospectively, those controlled baselines receive the same predefined source package.

Generation provenance and scoring provenance are recorded separately.

---

## 5. Evidence package used for scoring

The scoring package for each PXD may contain, according to the locked evidence hierarchy:

1. ProteomeCentral / ProteomeXchange project record;
2. repository record and structured metadata;
3. PRIDE API/project file metadata;
4. deposited SDRF or equivalent sample metadata when available;
5. linked publication;
6. relevant publication supplements when required for the scored field.

The evidence package is frozen before adjudication of system outputs.

A value appearing in one compared system is never used by itself as evidence that another system's assertion is correct.

---

## 6. Biological fields

The pxEnrich biological comparison focuses on:

- `disease_context`
- `organism_context`
- `sample_type`
- `subtype`
- `er_status`
- `her2_status`

The mapping from SDRF columns to these fields is defined in a separate version-controlled mapping specification and applied identically across SDRF-producing systems.

The mapping specification must be frozen before formal scoring.

No post-hoc column selection is permitted because a particular mapping improves one system's result.

---

## 7. SDRF-to-pxEnrich mapping principles

SDRF metadata is not assumed to be semantically identical to the pxEnrich schema.

Examples include:

- `characteristics[organism]` providing evidence for `organism_context`;
- `characteristics[disease]` and appropriately scoped `factor value[disease]` providing evidence for `disease_context`;
- `characteristics[organism part]`, `characteristics[cell type]`, `characteristics[cell line]`, and `characteristics[material type]` contributing distinct evidence about sample/model context;
- explicitly labeled subtype or receptor-status columns/factors contributing evidence for `subtype`, `er_status`, or `her2_status`.

Absence of a corresponding field is recorded as `not_produced`.

A missing field is **not** counted as a false assertion.

Implicit biological inference is not introduced during SDRF normalization unless the exact inference rule was frozen before scoring.

---

## 8. Scope

Permitted biological scopes are:

- `dataset`
- `cohort_subset`
- `sample`
- `study_focus_mention`

A biological term mentioned as study motivation or background is not treated as a sample-level or cohort-level assertion.

Assertions are scored at the scope at which the system actually makes them.

---

## 9. Scoring unit

The scoring unit is a normalized biological claim:

`(PXD, biological_scope, entity_or_subset, field, normalized_value)`

Repeated SDRF values across technical runs are collapsed so that datasets with many MS files do not receive disproportionate statistical weight.

Technical duplicate rows are not treated as independent biological observations.

---

## 10. Primary endpoint

### Unsupported or wrong-scope assertion rate

An assertion is counted as unsupported when:

- the asserted biological value is not supported by the frozen evidence package; or
- the value is biologically supportable somewhere in the study but is asserted at an unsupported broader or different scope.

The primary rate is:

`unsupported_or_wrong_scope_assertions / all evaluable biological assertions emitted`

Exact numerator and denominator are reported.

A system emitting no assertions cannot be declared superior on this endpoint alone.

---

## 11. Coverage requirement

The primary reliability endpoint is interpreted jointly with:

- evidence-supported assertion coverage;
- supported-claim recall against the adjudicated reference;
- number and fraction of fields for which the system produces an evaluable assertion.

Risk-versus-coverage results are reported to prevent an always-abstain strategy from appearing optimal.

---

## 12. Secondary endpoints

Secondary analyses include:

- supported-claim recall;
- field-level coverage;
- evidence/provenance completeness;
- explicit non-assertion or uncertainty behavior;
- biological scope error;
- SDRF structural/template validity using pinned `sdrf-pipelines`;
- source-step requirements;
- human correction burden where prospectively measured;
- runtime;
- tool/API calls;
- commercial API cost where applicable.

Because SDRF systems may encode `not available` rather than an explicit epistemic abstention state, system-specific uncertainty semantics are preserved rather than automatically equating every missing SDRF value with pxEnrich `abstained`.

---

## 13. Missing-output categories

The following are recorded separately from incorrect assertions:

- `not_produced`
- `explicit_unknown_or_not_available`
- `tool_unavailable_for_accession`
- `artifact_not_available_at_pinned_version`
- `artifact_version_ambiguous`
- `field_not_representable_in_native_schema`

These categories do not automatically count as false assertions.

---

## 14. Human reference and adjudication

System outputs are normalized before human scoring.

Where feasible, reviewers are blinded to system identity.

Each evaluable claim is independently reviewed by at least two trained reviewers against the frozen evidence package.

Disagreements are resolved by adjudication. Difficult biological cases may be escalated to the designated cancer-proteomics domain expert.

Known development/regression datasets are excluded from the primary independent-validation estimate even when they undergo expert adjudication.

Reviewer identity, disagreement, adjudication decision, evidence source, and reason for the final decision are retained.

---

## 15. `sdrf-skills` policy

`sdrf-skills` is included as a scored arm only if a reproducible output can be attributed to a pinned `sdrf-skills` version and documented agent/model configuration.

A BigBio SDRF is not assumed to represent `sdrf-skills` merely because it resides in `sdrf-annotated-datasets`.

If a reproducible `sdrf-skills` run is not performed, the project remains part of Related Work rather than being assigned quantitative performance values.

---

## 16. Direct LLM control

If performed, the direct-LLM baseline receives the same frozen evidence package and output schema as the controlled comparison arm but does not receive pxEnrich's deterministic evidence policy, verifier, or selective-prediction rules.

Model name, exact version, provider, temperature, prompt, date, token use, and cost are recorded.

---

## 17. lesSDRF

lesSDRF is not treated as an autonomous competing algorithm.

A quantitative lesSDRF comparison is permitted only under a separately frozen human-assisted protocol specifying:

- source material;
- curator;
- time limit;
- allowed interactions;
- suggestion acceptance/rejection rules;
- manual corrections;
- elapsed time.

Otherwise lesSDRF appears only in Related Work.

---

## 18. Downstream reuse

CupCAKE, MaxQuant, and jPOST/JPDM are ecosystem/context tools rather than primary scored arms.

quantms is evaluated only as a downstream interoperability demonstration.

Potential reuse checks include:

`SDRF validation → sample/file mapping → interpretable factor values → quantms configuration generation`

Successful downstream parsing does not by itself establish biological correctness.

---

## 19. Amendments

After this protocol is merged, methodological changes are appended as:

`AMENDMENT YYYY-MM-DD`

Each amendment states:

- what changed;
- why;
- whether any relevant outputs had already been inspected;
- whether the change affects the primary analysis, secondary analysis, or interpretation.

No prior protocol text is silently rewritten after lock.

---
## AMENDMENT 2026-12-09 — Experiment A-extended: retrospective 10-dataset artifact comparison
**What changed:** adds a retrospective, availability-selected comparison set of
10 breast-cancer PXDs for descriptive cross-ecosystem analysis (bigbio vs
HAMLET historical artifacts vs pxEnrich engine output): PXD002619, PXD018830,
PXD015790 (SS2A anchors) + PXD005554, PXD008012, PXD003977, PXD021394,
PXD001558, PXD012640, PXD021232. Selection: programmatic intersection of both
stores (1,088 pairs), breast-cancer evidence screen (37), then biological
variety (tissue/cell-line, TNBC/ER+, mixed-disease, mouse model, cohort size)
— never tool performance. Selection code and candidate tables committed.
**Why:** the SS2B engineering panel has both-store artifact coverage for only
5/10 members (verified 2026-12-09); a dedicated availability-selected set is
required for a complete 3-way descriptive figure.
**Independence note:** none of the 10 overlap student training, development
cases, or the benchmark corpus (verified: zero intersection with the 68
benchmark accessions). This set remains descriptive (coverage/validity/
representation); correctness scoring stays governed by SS2C.
**Outputs inspected before change:** artifact presence and bigbio SDRF biology
columns only; no correctness evaluation of any arm was performed.

---

## CLARIFICATION 2026-12-10 — Retrospective provenance and independence

Experiment A-extended remains a retrospective descriptive comparison,
not an independent holdout.

The reported zero intersection with the earlier benchmark accession
list does not establish absence of previous inspection. The three
anchor datasets had been examined previously, including descriptive
coverage and structural validation work. No biological correctness
evaluation was used for selection. The exact timing of earlier
validation results relative to the selection decision is not asserted.

The retrospective selection exercise also exposed biological
annotations for candidates outside the final ten-PXD panel.

These accessions, an additional conservatively excluded screening
case, and a verified same-study companion have been recorded in the
eligibility exclusion registers. Private reviewer assignments are
regenerated before release. The frozen candidate queue is unchanged.

HAMLET artifacts are identified by their pinned repository commit,
original store path and file checksum. Two artifacts originate from
v2.0.0 result directories; the remaining eight originate from the
store-explorer directory. A uniform HAMLET generation version is
not claimed.

This clarification affects provenance and independence interpretation,
not the biological eligibility criteria or primary scoring endpoints.
