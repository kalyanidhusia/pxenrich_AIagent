# Practice Exercise — Eligibility Review (5 review cases + 1 pipeline demo)
**Student-facing. Do this BEFORE touching your assigned accessions.**
Estimated time: 45–60 minutes. Submit your decisions to Dr. Dhusia for feedback before starting real reviews.

**Evidence to use:** the frozen records in `practice_evidence_packet/` (one JSON per case — these accessions are NOT in the live review queue, so `show_review_candidate.py` will not find them) plus, where the record says the dataset is real and public, the PRIDE/ProteomeCentral pages. This is guided practice, not independent scoring. All SOP rules apply: allowed sources only, evidence priority, the five questions, permitted labels, real evidence statements.

**Why these cases are safe to practice on:** every real accession here is already excluded from the independent validation cohort (prior project use or mechanical exclusion) and is recorded in `training_exposed_register.tsv`. They must remain excluded from independent sampling, along with verified same-study companion accessions. One case is synthetic and says so in its record.

---

## Part A — Pipeline demo (not an ordinary review)

### Demo case — PXD074833
Open `practice_evidence_packet/PXD074833.json` and look at the **repository** field, then at the keywords.

This accession never reaches human biological review: it is removed at **Stage 1 (mechanical screening)** because the hosting repository is not PRIDE — before anyone asks a biological question. Notice that its keywords mention "breast cancer" even though the material is rabbit lymphoid tissue: a perfect illustration of why keyword matching is neither a mechanical rule nor a biological answer.

*Nothing to submit for this case.* Write one sentence in your notes: which stage excluded it, and why that is not your job in Stage 2.

---

## Part B — Biological review cases (submit all five)

For each: run the five questions on the frozen record (+ public pages where the record is real), choose `biological_review`, `final_eligibility`, `exclusion_reason` (if any), and write an evidence statement (material + source + why).

### Case 1 — PXD052290
The frozen record carries a repository description summary AND evidence from the linked publication. Remember what you are classifying: the material in THIS deposit, not the research program the description summarizes. The publication's Data Availability section tells you which experiment the deposit belongs to — follow it.

### Case 2 — PXD007721
The organism is not human. Decide what the SOP's inclusion criteria say about that, from what was actually measured.

### Case 3 — PXD042941
The mirror record lists two diseases, a coarse tissue field, and shows no linked publication — but the packet also contains evidence from the study's actual publication, found by searching. Use everything the packet gives you, apply the mixed-cohort rule, and note the general lesson about mirrors and 'no publication linked'.

### Case 4 — PXD037256
Two cell lines are named in the title. Work through Question 4 explicitly: are the breast-cancer-representing samples distinguishable from the others?

### Case 5 — PXD9TEST01 *(synthetic — the record says so)*
Work Q1's full fallback order: live page → frozen record → ProteomeCentral → permitted secondary mirror. Only when every permitted source fails do you record source_unavailable. This case exists so the first time you exhaust the fallbacks, it isn't on a real assignment.

---

**Submission format (per case):**
```text
accession
biological_review
final_eligibility
exclusion_reason
eligibility_evidence (1–2 sentences: material + source + why)
reviewer
review_date
```

**Self-check:** did you decide any case from a keyword or Disease field alone? Did you guess anywhere the evidence was insufficient? Did you ask an AI to decide a case for you? (If yes to any — redo that case.)
