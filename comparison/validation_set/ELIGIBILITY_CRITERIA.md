# Independent validation-set eligibility criteria

**Status:** Locked before replacement validation-set sampling.

This file defines eligibility for the primary independent validation cohort.
Eligibility is determined before pxEnrich, HAMLET, sdrf-skills, or direct-LLM
outputs from candidate accessions are inspected or scored.

## Primary validation cohort

The primary independent validation set is restricted to **PRIDE-hosted public
breast-cancer proteomics datasets**.

Other ProteomeXchange repositories (MassIVE, iProX, jPOST, etc.) may be
evaluated later as a separate cross-repository generalization analysis. They
are excluded from the primary cohort because pxEnrich currently has deeper
PRIDE-specific metadata retrieval than for every other repository.

## Inclusion criteria

A candidate must satisfy all of the following:

1. Public ProteomeXchange accession beginning with `PXD`.
2. Repository is PRIDE.
3. Proteomics / mass-spectrometry dataset relevant to the biological material
   being studied.
4. Breast cancer is the biological disease context of the measured material,
   experimental breast-cancer model, or breast-cancer-derived cell system.
5. Human or experimental animal/model material is allowed if breast cancer is
   genuinely the disease/model context.
6. Dataset was not used for pxEnrich training, calibration, worked examples,
   bug discovery, comparison-panel development, rule development, or previous
   benchmark scoring.
7. Dataset is not an explicitly linked companion/related project from the same
   study as an excluded development dataset.

## Exclusion criteria

Exclude a candidate when any of the following applies:

- "breast cancer" appears only in keywords, background text, gene/protein
  motivation, or an unrelated comparison and does not describe the measured
  biological material;
- the measured material is from a different disease/species/system and breast
  cancer is merely contextual;
- repository is not PRIDE for the primary validation analysis;
- accession was already exposed during student annotation or pxEnrich
  development;
- accession is a companion/linked project from the same biological study as a
  previously exposed accession;
- the project is not public or cannot be evaluated from the locked evidence
  hierarchy.

## Study-level leakage rule

Independence is assessed at the **study/project-family level**, not only by PXD
identifier.

If a candidate is explicitly linked by PRIDE/ProteomeXchange, publication,
study description, or project metadata to an accession already used during
development, the candidate is excluded from the primary validation set.

Example:

- `PXD046327` was used during pxEnrich calibration/development.
- Its linked companion `PXD046326` is therefore excluded from independent
  validation even though the accession itself was not used for calibration.

## Eligibility evidence

Eligibility decisions may use only metadata required to determine whether the
dataset belongs in the study cohort:

- ProteomeCentral / ProteomeXchange record;
- PRIDE project metadata;
- title and project description;
- organism/model metadata;
- explicit related-project links;
- linked publication identity when needed to determine project-family overlap.

Eligibility screening must not inspect or score pxEnrich/HAMLET/sdrf-skills
outputs for candidate accessions.

## Candidate manifest

Every screened accession must be retained in a machine-readable manifest with:

- accession
- repository
- species
- title
- mechanical_status
- prior_use and prior_use_sources
- study_family_exclusion and related_to
- biological_review
- final_eligibility (`yes`/`no`, assigned only after human review)
- exclusion_reason
- eligibility_evidence

Excluded records remain in the manifest. They are not silently deleted.

## Sampling

Sampling occurs only after the eligible cohort is frozen.

The random seed is:

`20261206`

The eligible accession list is sorted before sampling.

Target primary validation sample:

`12 PXDs`

If fewer than 12 eligible PRIDE breast-cancer datasets remain, the candidate
pool must be prospectively expanded. Exclusion criteria must not be weakened to
reach the target.

## Reproducibility requirement

The selector must not scan or depend on files it generates itself.

Running the final selector repeatedly from the committed repository state must
produce byte-identical:

- eligible accession list;
- selected validation set.


---

> **CLARIFICATION 2026-12-06** (appended; no prior text altered, no prior decision changed)
>
> **(a) Unresolved reviews.** `final_eligibility` admits a third value,
> **`unresolved`**, for records whose biological scope cannot be established
> (biological_review of `uncertain` or `source_unavailable`). Unresolved
> records are not eligible for sampling unless subsequently adjudicated to `yes`.
>
> **(b) Publication consultation and precedence.** Biological eligibility
> review may and should consult the linked publication's **Methods** and
> **Data/Materials Availability** statements to determine what material the
> DEPOSIT itself contains. Where the Data Availability statement identifies the
> specific deposited experiment, that identification takes precedence over the
> repository description's broader study framing.
>
> **(c) Accession-specific publication discovery.** The absence of a linked
> publication in a repository record or mirror is not evidence that no
> publication exists. Reviewers and adjudicators may locate the associated
> publication by searching on the dataset title, submitters, or accession;
> any publication so used must be identified by DOI/PMCID in the evidence.
>
> **(d) Permitted secondary evidence sources.** When the live PRIDE page is
> unavailable, review proceeds in fallback order: frozen local review record,
> then ProteomeCentral; established mirrors (e.g., OmicsDI) may serve as
> secondary evidence but never override clearer PRIDE or publication evidence.
> `source_unavailable` applies only after all permitted sources fail.
>
> **(e) Mixed-cohort rule.** A dataset containing both breast-cancer and
> non-breast-cancer material is eligible when the breast-cancer material is
> explicitly identifiable (e.g., by named cell line or labeled sample group);
> it is `unresolved` when the groups cannot be distinguished from permitted
> evidence. Indistinguishability, not multiplicity, is the bar for unresolved.
>
> **(f) Training exposure and study-family exclusions.** Accessions recorded in
> `training_exposed_register.tsv` (SOP worked examples, demonstration video,
> practice cases), and companion/related deposits from the same study, are
> excluded from the final validation cohort regardless of biological
> eligibility.
>
> **(g) Pre-sampling requirements.** The final deterministic selector MUST
> programmatically enforce (f) and the criteria's existing exclusions, fail
> loudly when the register is missing, and record in its provenance output
> which accessions each rule removed. Registration alone does not implement
> exclusion.
>
> Approved by Dr. Kalyani Dhusia on 2026-12-06.
