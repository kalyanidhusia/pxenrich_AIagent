# Intake of the eligibility reviews

This folder holds the instructor's tool for receiving the private eligibility reviews. It was committed in December 2026, before any review was returned. The design is recorded in `comparison/sdrf_tools/COMPARISON_PROTOCOL.md`, in the amendments dated 2026-12-14 and 2026-12-14B and in the clarification dated 2026-12-14.

Everything private stays in the private folder, outside the repository. The tool refuses to run if that folder is inside the repository. The tool writes three public files, and none of them contains a name: `SUBMISSION_COMMITMENT.md`, `ADJUDICATION_SUMMARY.md` and the adjudicated `eligibility_decisions.tsv`.

## Before you start

Save each returned file, exactly as received, in a folder named `submissions` inside the private folder, next to the existing `assignments` folder. Keep the file names the students used, such as `R01_shared.tsv` and `R01_solo.tsv`.

## Step 1. Freeze, on January 15

```bash
python comparison/validation_set/review_intake/intake_reviews.py freeze \
  --private-dir ../pxenrich_private/eligibility_review
```

This validates every file against its assignment, records the SHA-256 of each file, and computes agreement on the shared set before any adjudication. It writes four private files in `intake/`: the checksums, the agreement summary, an evidence digest, and the adjudication worksheet. The worksheet is created once and is never overwritten.

It also writes `SUBMISSION_COMMITMENT.md` in this folder. Commit it the same day, because it is the public proof that the submissions were fixed before adjudication.

If a file has not arrived, add `--allow-missing`. A file that fails validation always stops the intake.

A frozen file is never replaced. Running `freeze` again only checks every file against its recorded checksum and rewrites nothing. If a frozen file has changed or is missing, the tool stops, so please keep any correction a student sends under a new name outside the `submissions` folder and record it as a deviation.

When a missing file arrives later, save it in `submissions` and run the step with `--add-late-files`. The new file is recorded with its own date in `intake/FREEZE_LOG.tsv` and in the public note. Rows for new accessions are added to your worksheet, and your existing entries are kept. If a late file changes the student votes on a row you had already adjudicated, that row receives a `RECHECK` note. A late file cannot be added after the expert's cases have been drawn.

## Step 2. Adjudicate in the worksheet

Open `intake/eligibility_adjudication_WORKSHEET.tsv`. The first eight columns summarize what the students returned, including their votes and their reason codes. Fill in the remaining columns for every row. The evidence the students quoted is in `intake/evidence_digest.md`.

| Column | What to enter |
|---|---|
| `instructor_agrees` | `yes` or `no`, for every row where the students gave one recommendation. Leave it blank for a split row. |
| `adjudicated_eligibility` | `yes`, `no` or `unresolved`. Leave it blank for a row you mark `needs_expert`. |
| `adjudicated_reason` | For `no`: `not_breast_cancer_material` or `breast_cancer_context_only`. For `unresolved`: `mixed_scope_not_resolvable`, `insufficient_evidence`, `conflicting_evidence` or `source_unavailable`. Blank for `yes`. |
| `needs_expert` | `yes` for a disagreement you cannot settle yourself. |
| `expert_eligibility` | Leave blank until Step 4. |
| `specimen_class` | For every `yes`: `clinical_specimen`, `experimental_model`, `xenograft`, `xenograft_unseparated` or `animal_model`. Use `xenograft` only when the source documents that human and mouse proteins were distinguished. |
| `class_basis` | One short phrase giving the evidence for the class. |
| `adjudicator` | `instructor`. The tool accepts only the roles `instructor` and `expert`, because this column is published. |
| `adjudication_date` | The date, as `2027-01-22`. |

## Step 3. Draw the expert's cases

```bash
python comparison/validation_set/review_intake/intake_reviews.py expert-sample \
  --private-dir ../pxenrich_private/eligibility_review
```

The draw runs only when Step 2 is finished for every row, because an unfinished worksheet would bias the sample of agreed cases. It draws up to 15 cases with the reserved seed: up to 9 rows marked `needs_expert`, and at least 6 rows on which the students and the instructor agree, split between eligible and not eligible. The cases are drawn once, and the tool refuses to draw them again.

It writes three private files in `expert_round1/`. The questionnaire exists as a Markdown file, which can be pasted into an email, and as an HTML file, which opens in any browser and prints to PDF. Both show the repository evidence and no answers. The third file is the private key, which also stores the decision each agreed case had before the expert saw it.

## Step 4. Enter the expert's answers

For each of the drawn cases, enter the expert's answer in `expert_eligibility` as `yes`, `no` or `unresolved`. The expert's decision is final for the cases the expert answers, so set `adjudicated_eligibility` to the same value, set `adjudicator` to `expert`, and complete the reason or the specimen class as in Step 2.

If the expert does not answer a case, enter `not_returned`. A disagreement then stays `unresolved`, and an agreed case keeps the decision it had before the draw. A row marked `needs_expert` that was not drawn also stays `unresolved`, with a reason code.

## Step 5. Export, then select the cohort

```bash
python comparison/validation_set/review_intake/intake_reviews.py export \
  --private-dir ../pxenrich_private/eligibility_review
python comparison/validation_set/cohort_selection/select_independent_cohort.py
```

The export runs only after the expert's cases have been drawn, because the protocol sends agreed cases to the expert even when there is no disagreement. The draw and the export both check the frozen files against their checksums first. The export then checks every row against the rules above and stops with a list if any row breaks one. It then writes the adjudicated decisions to `eligibility_decisions.tsv`, the specimen classes to `cohort_selection/specimen_class.tsv`, and `ADJUDICATION_SUMMARY.md` in this folder. The summary gives the counts the manuscript needs, including how many agreed cases the expert overturned, with an exact 95% interval.

## Tests

```bash
cd comparison/validation_set/review_intake
python -m unittest test_intake_reviews
```

The tests use synthetic accessions and synthetic labels only.
