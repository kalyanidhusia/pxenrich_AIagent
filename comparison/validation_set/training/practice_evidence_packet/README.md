# Practice Evidence Packet (student edition, frozen)
Standalone records for the practice exercise; these accessions are NOT in the
live biological-review queue, so show_review_candidate.py will not find them.

Each record contains exactly:
- accession
- source_metadata: repository fields (repository, species, instrument, title,
  keywords, announce_date)
- source_evidence: a list of items, each with source, url, section, retrieved,
  access_status, evidence_class and content. evidence_class is one of:
  verbatim_quote (exact source text) | source_summary (faithful summary, not
  verbatim) | synthetic (constructed training content, labeled) | unavailable
  (source located or attempted but content not retrieved). Some items carry a
  normalization_note documenting a preserved source typo.
- record_built, builder_note

There are no interpretation or answer fields in this edition. Apply the SOP to
the evidence yourself. SHA256SUMS freezes the set. PXD9TEST01 is synthetic.
