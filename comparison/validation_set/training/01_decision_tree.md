# Eligibility Review — One-Page Decision Tree
*(Companion to the Student Biological Eligibility Review SOP. The SOP is authoritative; this page is a map.)*

**The one question underneath everything:**
> **What biological material actually entered the mass spectrometer?**

```
START: your assigned PXD accession
│
│  ALLOWED SOURCES ONLY (SOP §1):
│   PRIDE page → frozen local record → ProteomeCentral → permitted secondary mirror;
│   consult accession-linked publication as needed (see SOP §1)
│  NEVER (SOP §2): pxEnrich / HAMLET / sdrf-skills / BigBio SDRFs / LLM verdicts /
│   other students' answers / prescreen labels / selection lists
│
▼
Q1  Can you retrieve usable evidence for this accession?
│   Try IN ORDER: live PRIDE page → frozen local record → ProteomeCentral
│   → permitted secondary mirror, when needed.
│   Only when ALL permitted sources fail to provide usable evidence:
│
├─ ALL FAIL ────────► biological_review = source_unavailable
│                     final_eligibility = unresolved
│                     exclusion_reason  = source_unavailable
│                     (document what failed — do NOT guess)
│
└─ YES
   ▼
Q2  Write down WHAT MATERIAL WAS MEASURED (before judging anything):
    tumor? cell line? organoid? xenograft? normal tissue? plasma? mixture?
   ▼
Q3  Does that material actually REPRESENT breast cancer?
│
│   COUNTS: primary/metastatic breast tumors · breast-cancer cell lines ·
│           organoids · xenografts/models · cancer + controls (cancer identifiable)
│   DOES NOT COUNT: breast cancer only in keywords / Disease field / risk /
│           BRCA background / motivation / prevention context
│
│   GATE before finalizing NO or UNRESOLVED at Q3/Q4: if a publication exists
│   and it is accessible and you have not consulted its Methods / Data Availability, consult it
│   first — it states what THIS deposit contains and can overturn the
│   description's framing in either direction.
│
├─ CLEARLY NO (publication checked when available; conflicts resolved)
│                 ──► biological_review = not_breast_cancer
│                     final_eligibility = no
│                     exclusion_reason  = not_breast_cancer_material
│                                         (or breast_cancer_context_only)
│
├─ CAN'T TELL ──────► biological_review = uncertain
│                     final_eligibility = unresolved
│                     exclusion_reason  = insufficient_evidence
│
└─ YES / PARTLY
   ▼
Q4  Multiple biological groups present?
│
├─ YES, and breast-cancer samples ARE distinguishable ──► continue to Q5
├─ YES, and they are NOT distinguishable (and the publication, if any,
│   was consulted if accessible and did not resolve it) ──────────────► uncertain / unresolved
│                                            exclusion_reason = mixed_scope_not_resolvable
└─ NO (single group) ───────────────────────────────────► continue to Q5
   ▼
Q5  Is the evidence consistent across the sources you consulted?
│   If repository evidence alone is sufficient and unambiguous, a publication
│   need not be consulted — Q5 is satisfied by the repository evidence.
│   If a publication WAS consulted (or the deposit's content is in doubt),
│   check its Methods / Data Availability: they state what THIS deposit contains.
│
├─ CONSISTENT AND BREAST-CANCER MATERIAL CONFIRMED
│                 ──► biological_review = confirmed_breast_cancer
│                     final_eligibility = yes
│                     exclusion_reason  = (blank)
│
├─ CONFLICT, resolvable with more reading ──► resolve it, then decide
└─ CONFLICT, not resolvable ────────────────► uncertain / unresolved
                                              exclusion_reason = conflicting_evidence
```

**Before you submit (SOP §14):** material identified · not keywords-alone · not
Disease-field-alone · PRIDE description read · publication checked if ambiguous ·
no forbidden sources · evidence statement actually supports the decision ·
only permitted labels · `unresolved` instead of a guess.

**Evidence statement = material + source + why** (SOP §8). One or two sentences.
`"Breast cancer dataset."` is never acceptable.

**Remember:** `unresolved` is a *correct answer*, not a failure. Abstaining on
insufficient evidence is an important review skill.

---

## Where YOUR review sits in the pipeline (four distinct stages)

```
STAGE 1  MECHANICAL SCREENING (already done, automated + frozen)
         non-PXD / non-PRIDE / prior-use / study-family exclusions
         -> these never reach you; their labels (exclude_non_pride, ...) are
            bookkeeping, not biology
STAGE 2  HUMAN BIOLOGICAL REVIEW (= you, this SOP)
         one question: does the measured material represent breast cancer?
STAGE 3  INSTRUCTOR ADJUDICATION
         resolves uncertain/conflicting reviews; may escalate to the
         domain expert; records reasons
STAGE 4  FINAL DETERMINISTIC SAMPLING (automated, seeded, after stages 1-3)
         draws the validation cohort from eligible accessions; training-exposed
         accessions are excluded here even if biologically eligible
```
You work ONLY in Stage 2. You never see Stage 1 labels, other reviewers'
Stage 2 answers, or Stage 4 selections.
