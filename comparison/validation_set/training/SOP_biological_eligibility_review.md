# pxEnrich — Student Biological Eligibility Review SOP

**Status:** Approved, 2026-12-06, by Dr. Kalyani Dhusia. Released for guided student training. Actual review requires separate instructor authorization. The governing document is `../ELIGIBILITY_CRITERIA.md` with its approved amendments.

## Purpose
Decide whether the material measured by mass spectrometry represents breast cancer. This is a biological eligibility review, not a test of the extraction engine, subtype prediction, SDRF quality, or final selection. Stage 1 mechanical screening precedes your work; Stage 3 instructor adjudication and Stage 4 deterministic sampling follow it. A positive biological judgment does not guarantee independent cohort membership.

## 1. Allowed sources
Use the assigned frozen record and public primary evidence. For actual queue accessions, from the repository root:

```bash
python comparison/validation_set/show_review_candidate.py PXDXXXXXX
```

Replace the placeholder with the assigned accession. For guided practice, use the standalone JSONs in `practice_evidence_packet/`; the queue viewer is not the practice viewer. Consult PRIDE at `https://www.ebi.ac.uk/pride/archive/projects/PXDXXXXXX`. If the live page is inaccessible, consult the frozen local record, then ProteomeCentral (`https://proteomecentral.proteomexchange.org/cgi/GetDataset?ID=PXDXXXXXX`) and, where needed, established repository mirrors (e.g., OmicsDI), subject to the approved criteria clarification. Distinguish source summaries from exact quotations. Examine title, description, organism, disease, sample processing, file names and related-project metadata as relevant. No raw-data download is required. Consult associated publication Methods, Data/Materials Availability and supplementary sample descriptions when necessary to establish measured material or resolve ambiguity. Publications discovered by accession-specific search must be explicitly linked to the deposit; document DOI/PMCID and the linkage. Do not assume every experiment in a paper belongs to the accession. For the synthetic case use only the simulated evidence; do not search a fabricated accession.

## 2. Forbidden sources
Do not inspect pxEnrich, HAMLET, sdrf-skills, BigBio/AI-generated SDRF annotations, direct-LLM verdicts, comparator outputs, prescreen labels, other students' answers, instructor answer keys, or final cohort selection. Do not ask an AI to decide an accession. Generic definitions may be consulted without asking AI to classify an accession. Do not inspect community-annotated SDRF contents as eligibility evidence. Do not post individual answers publicly.

## 3. Evidence priority
Accession-specific evidence of the measured material takes precedence over broad study-level context. Repository sample-processing details and publication accession-to-experiment mapping can resolve misleading titles, disease fields or keywords. Secondary mirrors cannot override clearer primary evidence. Record unresolved contradictions rather than guessing.

## 4. Five questions
1. Is usable source evidence available? Exhaust permitted fallback sources before `source_unavailable`. If some evidence exists but cannot establish the material, use `uncertain` instead. Mechanical exclusions are handled by the instructor, not by biological reviewers.
2. What material actually entered the mass spectrometer? Identify tissue, cells, exosomes, organoids, xenograft, model, purified proteins or other material, as supported by evidence.
3. Does it represent breast cancer? Clearly identified primary/metastatic breast tumors, breast-cancer cell lines, defined breast-cancer models, organoids, xenografts and their derived materials may qualify; animal models may qualify. Breast-cancer risk, background, gene motivation, or a disease keyword alone do not establish eligibility. A non-cancer tissue or purified recombinant-protein assay does not become breast cancer because the surrounding study investigates it. Before a negative or uncertain decision, consult an associated publication when available and relevant to resolving the scope; document any access limitation.
4. Are multiple biological groups present? A mixed deposit may qualify if the breast-cancer material is explicitly identifiable separately. If scope cannot be resolved after permitted source escalation, mark `uncertain`. Do not assign a cancer-specific claim to an entire mixed cohort.
5. Is the evidence consistent? If repository evidence alone is sufficient and unambiguous, a publication need not be consulted. If sources are ambiguous or materially conflicting, consult accession-specific Methods/Data Availability and other permitted evidence before finalizing. If unresolved, document the conflict. Apply the resolved evidence to Q3/Q4; consistency alone is not proof of breast-cancer material.

## 5. Biological-review labels
Use exactly `confirmed_breast_cancer`, `not_breast_cancer`, `uncertain`, or `source_unavailable`.

## 6. Reviewer eligibility labels
Use exactly `yes`, `no`, or `unresolved` as a reviewer recommendation pending instructor adjudication. Map `confirmed_breast_cancer` to `yes`; `not_breast_cancer` to `no`; `uncertain` and `source_unavailable` to `unresolved`. Unresolved records cannot be sampled unless adjudicated to yes. Prior exposure and study-family exclusion are separate instructor gates.

## 7. Reasons
For `yes`, leave exclusion_reason blank. For `no`, use `not_breast_cancer_material` or `breast_cancer_context_only`. For `unresolved`, use `mixed_scope_not_resolvable`, `insufficient_evidence`, `conflicting_evidence`, or `source_unavailable` as applicable. Record the detail in the evidence statement.

## 8. Evidence statement
Record material + source + why it supports the decision, with the accession, source URL/DOI, source field or section, and access date in the evidence statement where available. Quote exactly when quoting; otherwise describe the source as a summary. Do not write simply “breast cancer dataset.”

## Worked examples (training-exposed, excluded from independent sampling)
**PXD060347:** [PRIDE](https://www.ebi.ac.uk/pride/archive/projects/PXD060347); [publication](https://www.nature.com/articles/s42003-026-11096-w). The repository describes ESR1-mutant breast cancers from the SCAN-B cohort, 27 ESR1-mutant samples and 108 matched comparison samples. The matched samples are not necessarily healthy/non-cancer controls. The clinical breast-cancer material supports `confirmed_breast_cancer / yes` biologically. No exclusion reason for the biological judgment; the accession is nevertheless training-exposed.

**PXD051458:** [PRIDE](https://www.ebi.ac.uk/pride/archive/projects/PXD051458); [publication](https://europepmc.org/article/MED/39380725). PRIDE identifies non-cancer breast tissue analyzed by BMI category, despite the Disease field listing breast cancer. The associated publication investigates obesity-related breast-tissue changes relevant to breast-cancer risk. `not_breast_cancer / no / breast_cancer_context_only`.

## 9. Structured metadata is not conclusive
Disease fields and keywords may refer to study motivation or only one subset. Ask what entered the mass spectrometer.

## 10. Do not infer subtype or receptor status
This task concerns biological eligibility only. Do not infer TNBC, Luminal A/B, HER2-enriched, ER, PR or HER2 status from protein abundance or unrelated study context.

## 11. Prescreen is not truth
Do not inspect automatic prescreen classifications. Review the source evidence yourself.

## 12. Submission
Use the instructor-assigned private reviewer file. For guided practice use `practice_submission_template.tsv`. The seven columns are `accession`, `biological_review`, `final_eligibility`, `exclusion_reason`, `eligibility_evidence`, `reviewer`, `review_date` (YYYY-MM-DD). Fill only your assigned rows; leave the master decision table and other reviewers' files untouched. Submit privately as directed by the instructor. Do not begin actual queue assignments until guided practice feedback and explicit authorization.

## 13. Unresolved is valid
If sources fail, scope is ambiguous, groups cannot be distinguished, or conflicts cannot be resolved, document the limitation. Do not force a yes/no. The instructor adjudicates unresolved cases.

## 14. Final self-check
Material identified; not keyword-only or Disease-field-only; PRIDE/frozen source checked; publication consulted when needed and available; no forbidden sources; evidence supports judgment; permitted labels used; uncertainty recorded without guessing. Submit only after completing this check.
