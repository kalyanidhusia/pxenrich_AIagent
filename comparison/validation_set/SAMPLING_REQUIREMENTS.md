# Requirement: final selector MUST enforce exposure exclusions programmatically

`training_exposed_register.tsv` is a REGISTER, not an implementation. Registering
an accession does not exclude it from anything by itself.

Before the final deterministic sampling runs, the selector code MUST:
1. Load `training_exposed_register.tsv` and exclude every listed accession.
2. Apply the committed study-family exclusions so that accessions from the SAME
   STUDY as a training-exposed accession (companion/related deposits) are also
   excluded, exactly as ELIGIBILITY_CRITERIA.md's exclusion rules require.
3. Fail loudly (not silently skip) if the register file is missing or unreadable.
4. Record in its output provenance which accessions were removed by (1) and (2).

Status: OPEN ENGINEERING TASK - not yet implemented in any committed selector.
This file exists so the gap cannot be forgotten or claimed as done.

## STATUS UPDATE 2026-12-14: implemented

The selector described above is now committed at
`comparison/validation_set/cohort_selection/select_independent_cohort.py`, with tests.
It was committed before any student eligibility review was returned.

It meets the four requirements above:

1. It loads `training_exposed_register.tsv` and excludes every listed accession.
2. It loads `study_family_exclusions.tsv` and excludes every listed accession.
3. It stops with an error if either file is missing or unreadable.
4. It records every removed accession, with the reason, in `COHORT_PROVENANCE.md`.

It also excludes accessions in the bundled seed index, restricts the primary cohort to
human-derived specimens, and draws fixed strata with the reserved seed. The design is
recorded in `comparison/sdrf_tools/COMPARISON_PROTOCOL.md`, AMENDMENT 2026-12-14.
