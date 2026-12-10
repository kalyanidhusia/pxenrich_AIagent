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
