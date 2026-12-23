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

---

## AMENDMENT 2026-12-14: Independent evaluation design after expert review

**What changed.** This amendment revises section 2C (independent validation set) and section 14 (human reference and adjudication). The primary endpoint in section 1 is unchanged.

1. **Human-only primary cohort.** The primary independent evaluation is restricted to human-derived specimens. Animal models are evaluated as a separate secondary set and are not pooled into the primary estimate.

2. **Specimen class.** At eligibility adjudication, the instructor records one specimen class for every eligible accession in the sidecar file `comparison/validation_set/cohort_selection/specimen_class.tsv`. The classes are `clinical_specimen`, `experimental_model` (for example human cell lines and organoids), `xenograft` and `animal_model`. Clinical specimens and experimental models of human disease are sampled and reported as separate strata. The stratum that receives xenografts awaits the domain expert's decision. The selector refuses to run while that setting is pending, and the decision will be recorded by a dated amendment before selection.

3. **Cohort size.** The target of "at least 12 independent PXDs" is replaced by fixed targets: 15 clinical specimens and 15 experimental models in the primary cohort, 6 animal models in the secondary set, and 10 biologically ineligible negative controls, for 46 accessions. If one human stratum has fewer eligible accessions than its target, the unfilled slots are taken from the other human stratum, and the shortfall is reported. Other shortfalls are reported and not backfilled. A selected accession that later proves unusable is replaced by the next accession in the committed reserve order for its stratum, and each replacement is recorded by a dated amendment.

4. **Negative controls.** Ten accessions adjudicated as not eligible are sampled, split evenly between the reason codes `breast_cancer_context_only` and `not_breast_cancer_material` where available. They receive reference labels in the same way as the primary cohort. The negative-control result is the proportion of these accessions for which a system asserts breast cancer as the disease of the measured material, or asserts a breast cancer subtype or receptor status. It is reported separately and is not pooled into the primary estimate.

5. **Seven scored fields.** PR status is added as a scored field in the independent evaluation, alongside disease context, organism context, sample type, subtype, ER status and HER2 status. The development benchmark remains a six-field resource and is not relabeled under this amendment.

6. **Reference labels come first.** Each selected accession is labeled on the seven fields by two reviewers who work independently and who are blind to every system output: one student reviewer and the instructor. System outputs are then compared with the frozen reference by committed code. This satisfies the two-reviewer requirement in section 14. System assertions that the reference cannot decide, such as scope errors, are reviewed by two reviewers who are blind to system identity.

7. **Safeguards for the instructor as reviewer.** The instructor developed pxEnrich. Two safeguards therefore apply. First, no system output for a cohort accession is generated or viewed between cohort selection and the freezing of both sets of reference labels, and the SHA-256 of each frozen label file is recorded before any system is run. Second, the instructor does not resolve disagreements between her own labels and a student's labels. Differences that the committed normalization rules classify as value variants are not disagreements. The remaining disagreements are settled by the designated domain expert, who records an assessment before seeing either reviewer's label. If the remaining disagreements exceed the number the expert has agreed to review, which will be recorded by a dated amendment before labeling begins, the excess is resolved by a third student reviewer who is blind to both labels and to all system outputs, and the expert reviews a random sample of those resolutions. Each resolved disagreement records whether the expert or a third reviewer settled it, so that results can be reported with that distinction.

8. **Expert review of eligibility decisions.** The domain expert reviews the eligibility disagreements that internal adjudication cannot settle, together with a seeded random sample of cases on which the student reviewers agree. In every case the expert's assessment is recorded before any student or computational answer is shown. The sample sizes will be fixed by a dated amendment before January 15, 2027.

9. **Second review of solo accessions.** Each solo accession has one student reviewer. The second review named in project documents is the instructor's verification of every solo recommendation during adjudication.

10. **Engine-exposed accessions.** In addition to the training-exposure and study-family exclusions, accessions present in the bundled seed index (`data/seed/seed_datasets.json`) are not eligible for sampling, because the engine has already produced output for them. On this date that removes 22 further accessions from the 212-accession queue, leaving 181 candidates. These accessions remain in the student review assignments and contribute to the eligibility agreement statistics only.

11. **Selector.** The deterministic selector required by `SAMPLING_REQUIREMENTS.md` is implemented in `comparison/validation_set/cohort_selection/select_independent_cohort.py`, with its tests and its locked configuration `cohort_strata.json`. It uses the sampling seed reserved in `PROVENANCE.json` (20261206).

12. **Specimen-level heterogeneity, exploratory.** The accession-level scope of pxEnrich assertions is a stated limitation. As a secondary descriptive analysis of Experiment A-extended, the specimen-level values in the community SDRF files are compared with the accession-level engine status for the same field. This analysis was first run on 2026-12-14, before this amendment, and found more than one specimen-level disease value in 4 of the 10 accessions. It is therefore exploratory and is reported as such.

13. **Schedule.** Reference labeling is assigned on January 29, 2027 and is due on February 19, 2027. The target submission date is March 19, 2027.

14. **Rule lock.** `rule:v0.2` is locked by a tagged commit before the first student eligibility submission is opened, and no later than January 15, 2027. This is earlier than the lock point in section 3, because the instructor reads the candidate datasets during eligibility adjudication and reference labeling. A rule change made after that tag does not enter the primary analysis. If `rule:v0.2` is not locked by that date, the primary analysis uses `rule:v0.1`, and any later version is reported as a secondary result.

15. **Demonstration cases.** Demonstration, showcase and documentation examples are drawn only from datasets already used in development, training or the retrospective comparison, or from synthetic fixtures. No cohort accession is used for demonstration, rule development or debugging before scoring is complete.

**Why.** The designated cancer-proteomics domain expert reviewed the project brief on 2026-12-14 and recommended items 1, 2, 4 and 5, the review of agreed cases in item 8, and attention to specimen-level granularity. The project leader agreed to a larger cohort and a March submission on the same day, and the instructor then set the cohort targets in item 3. Twelve accessions could not support separate reporting of the strata the expert requested.

**Outputs inspected before this change.** No student eligibility review had been returned. No reference label existed for any queue accession, and the cohort had not been selected. The instructor had seen the automatic eligibility prescreen for the queue, which concerns eligibility only. Engine output existed for the seed-index accessions, which item 10 removes. An earlier exploratory survey applied preliminary extraction rules in bulk to breast-cancer-related PRIDE records, and per-accession outputs from that survey are not consulted during cohort selection or reference labeling. The exploratory result in item 12 concerns the retrospective set only.

**Effect on the analysis.** The population and size of the primary analysis change, and PR status is added to the scored fields. The primary endpoint, the comparison systems and the scoring definitions are unchanged. The lock point for `rule:v0.2` moves earlier. The animal-model set, the negative-control result and the heterogeneity analysis are secondary.

---

## AMENDMENT 2026-12-14B: Expert decisions on xenografts, triple-negative inference and review sizes

**What changed.** This amendment records three decisions that AMENDMENT 2026-12-14 left open. The designated domain expert gave them in writing on 2026-12-14.

1. **Xenografts.** Patient-derived xenografts count as experimental models of human disease in the primary human cohort, provided that the human and murine contributions to the measured proteome can be distinguished. At specimen class assignment, the instructor records `xenograft` only when the source documents that separation, for example a species-specific database search or reported human-specific peptides. A xenograft without documented separation is recorded as `xenograft_unseparated`. It remains biologically eligible, it is not sampled in any stratum, and its count is reported. The reason for each choice is recorded in the `basis` column of `specimen_class.tsv`. The setting `xenograft_stratum` in `cohort_strata.json` is now `primary_model`.

2. **Triple-negative inference.** When a credible source explicitly describes a tumor or a cell line as triple negative, ER, PR and HER2 may each be recorded as negative. Every such label is marked as inferred from the triple-negative statement, and it is kept distinct from a label supported by documented receptor assay results. The inference applies only to the specimens that the source describes as triple negative, and it is never extended to the other specimens in a mixed deposit. This policy governs the reference labels of the independent evaluation, the adjudication of the development benchmark, and `rule:v0.2`. The evidence basis, assay or inferred, is recorded for each receptor reference label. In the primary endpoint, an inferred negative that rests on an explicit triple-negative statement for the correct specimens is a supported assertion. Results by evidence basis are reported as a secondary analysis.

3. **Expert review sizes.** The expert reviews up to 15 cases in each of two rounds, and records an assessment before any student, instructor or computational answer is shown.

   - **Round 1, eligibility, late January 2027.** Up to 9 cases are drawn from the eligibility disagreements that internal adjudication cannot settle. At least 6 cases are drawn from accessions on which the reviewing parties agree, split evenly between agreed eligible and agreed not eligible where available. If fewer than 9 disagreements exist, the remaining places go to agreed cases. Draws use the reserved seed 20261206 with the label `expert_round1`. A disagreement that is not sent to the expert stays `unresolved` and is never sampled.

   - **Round 2, reference labels, late February 2027.** Every disagreement between the student label and the instructor label that remains after normalization goes to a third student reviewer, who is blind to both labels and to all system outputs. The expert independently adjudicates 10 of those disagreements, drawn with the seed 20261206 and the label `expert_round2` and spread as evenly as possible across the seven fields, together with 5 agreed items drawn the same way. The expert's decision is final for every case the expert reviews. For the 10 disagreements, agreement between the third reviewer's resolution and the expert's decision is reported as a check on the third-reviewer procedure. This fixes the numbers that items 7 and 8 of AMENDMENT 2026-12-14 left to a later amendment.

**Why.** The domain expert answered the three open questions on 2026-12-14. Fixing them now, before any student eligibility review is returned and before any cohort accession is selected, keeps them prospective.

**Outputs inspected before this change.** No student eligibility review had been returned, no cohort accession had been selected, and no reference label existed. The triple-negative question arose from the development benchmark, where reviewers disagreed on the calibration accession PXD046327 and where `rule:v0.1` treats ER and HER2 inconsistently for that accession. The expert was told that students and current rules disagreed. The expert was not shown any individual student label or any engine output.

**Effect on the analysis.** The primary endpoint is unchanged. The triple-negative policy determines how receptor labels are set in the reference and how supported assertions are judged. The xenograft decision determines the composition of the experimental-model stratum. The evidence-basis breakdown and the third-reviewer check are secondary.

---

## CLARIFICATION 2026-12-14: How the round 1 expert decisions are recorded

**What is clarified.** AMENDMENT 2026-12-14B fixed the size of the expert's round 1 review of eligibility. This note states how its results enter the record. It adds no analysis and it changes no endpoint.

1. Internal adjudication of every assigned accession is completed before the round 1 cases are drawn. The cases are drawn once and are not redrawn.

2. The expert's decision is final for each round 1 case the expert answers, including a case on which the students and the instructor had agreed. The number of agreed cases the expert overturns is reported with an exact binomial 95% interval, as a descriptive estimate of the error that remains in the agreed eligibility decisions. Decisions outside the reviewed cases are not changed on the basis of that estimate. Each selected accession is examined again by two reviewers during reference labeling, and item 3 of AMENDMENT 2026-12-14 governs its replacement if it proves unusable.

3. If the expert returns no answer for a case, a disagreement stays `unresolved`, and an agreed case keeps the decision it had before the draw. The number of unanswered cases is reported.

4. The published decision table records who settled each accession as a role, `instructor` or `expert`, and it records no names. The reason codes of adjudicated decisions are the codes of the approved submission format.

**Why.** These rules are built into the intake tool, `comparison/validation_set/review_intake/intake_reviews.py`. The tool and this note are committed together, before any review is returned, so that none of these rules can be chosen after the data are seen.

**Outputs inspected before this change.** None. No student eligibility review had been returned, and the tool was tested only on synthetic submissions.

---

## AMENDMENT 2026-12-22: Scoring rules and reference labels, fixed before any reference label exists

**What changed.** Sections 8 to 13 define the scoring. This amendment records how the scorer in `comparison/scoring` applies them, adds the method for uncertainty, and records the decisions the instructor made on 2026-12-22 after scoring 35 development cases by hand. The primary endpoint in section 1 is unchanged.

1. **Measured material.** A reference label describes the measured material of the deposit. Material that appears only in another experiment of the publication, such as a validation xenograft or a tissue cohort used for staining, is not part of the label.

2. **Scoring unit.** The primary endpoint counts claims as section 9 defines them: one value, for one field of one accession, at one scope. An output with the state `mixed` is evaluable and makes one claim per value, each for part of the deposit. An output with the state `asserted` and several values is scored the same way. A statement at study focus scope is not a claim. The same counts by field are reported beside the claim counts.

3. **Categories.** A claim is `supported`, `supported_coarser`, `wrong_scope` or `unsupported_value`. A value that is true but coarser than the reference counts as supported and is reported separately. A value that is finer than the reference is unsupported. A value claimed for the whole deposit that the reference holds for a part only is wrong scope. A mixed output that lists no values is one claim, supported only when the reference holds more than one value.

4. **Reference labels.** Labels use the controlled vocabulary in `comparison/scoring/vocabulary.json`. A `mixed` label lists every value. A value that holds for part of the deposit names that part. The format is specified in `comparison/scoring/REFERENCE_LABEL_FORMAT.md`.

5. **Statements in titles.** A subtype or receptor statement in a title counts as a description of the specimens only when the words apply to the measured cells or tumors.

6. **Disease context.** A named breast cancer cell line establishes the disease context. A deposit that measures breast cancer material together with another cancer is `mixed`.

7. **Sample type.** The label records the biological source and the measured fraction, and a claim of either is supported.

8. **Triple-negative inference in a deposit with several specimens.** AMENDMENT 2026-12-14B limits the inference to the specimens described as triple negative. Such a value is therefore labelled for the named part, and a claim of it for the whole deposit is wrong scope.

9. **Murine models.** A murine model that a source calls triple negative receives no inferred receptor values.

10. **Evidence basis.** A receptor status that the source states in words, without assay detail, is recorded with the basis `stated`, beside `assay` and `inferred_tn`. Results are reported by all three.

11. **Coverage.** Section 11 is reported as supported-claim recall, which is the reference values matched by a supported claim divided by all reference values, and as the fraction of scored fields with an evaluable assertion and with a supported assertion.

12. **Uncertainty.** The primary rate of each system, and each paired difference between systems, is reported with a 95 percent percentile interval from a cluster bootstrap that resamples accessions, with 10,000 resamples and the seed 20270115. Exact numerators and denominators are always reported.

13. **Fail closed.** The scorer stops when a value is outside the vocabulary, a label is incomplete or not confirmed, or a system has no row for a scored field. A missing output is written as an explicit row with a category of section 13.

Items 7, 9 and 10 hold until the designated domain expert advises otherwise. A change to any of them would be recorded as a dated amendment before reference labeling begins on January 29, 2027.

**Why.** The hand-scoring exercise showed that the scoring rules were not complete enough to give one answer for every case. Curators had also labelled material from the publication that the deposit did not measure. Fixing the rules now, in code and in this text, prevents any of them from being chosen after the independent results are seen.

**Outputs inspected before this change.** Only development material: the 58 development accessions, the output of `rule:v0.1` and of the unlocked `rule:v0.2` on them, and the curator labels of the development benchmark. No student eligibility submission had been opened, no cohort accession had been selected, and no reference label of the independent evaluation existed.

**Effect on the analysis.** The primary endpoint, the comparison systems and the cohort are unchanged. The scoring unit, the categories, the coverage measures and the method for uncertainty are now fixed. `rule:v0.2` follows items 5, 6, 8 and 9. Results by evidence basis gain a third class.
