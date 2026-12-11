# pxEnrich biological eligibility review: how to complete and submit your review

Thank you for taking part in this review. Your judgments decide which datasets can enter the independent evaluation of the paper, so careful and honest work here matters a great deal. Please read this page once from start to finish before you begin, and keep it open while you work.

**Submission deadline:** Friday, January 15, 2027, by 11:59 PM Central Time.

**Please wait for authorization.** You may begin your actual review only after Dr. Dhusia has returned feedback on your practice exercise and has emailed you your reviewer ID and your assignment files.

These instructions explain the practical steps. They supplement the approved `../training/SOP_biological_eligibility_review.md` (December 6, 2026). They do not change the scientific eligibility criteria in that SOP or in `../ELIGIBILITY_CRITERIA.md`. If anything here seems to conflict with the SOP, please follow the SOP and tell Dr. Dhusia.

## 1. Your assignment

You will receive two files by email, together with your reviewer ID. This page uses `R01` as the example ID, so please replace it with your own ID everywhere.

| File you receive | What it contains |
|---|---|
| `R01_shared_assigned.tsv` | The shared set. Every reviewer reviews these same accessions independently. |
| `R01_solo_assigned.tsv` | Your solo set. You are the only student reviewer for these accessions. |

Please review only the accessions in your two files. Please do not add, remove or repeat any accession.

Please create a private working folder that is **outside** your copy of the repository, for example a folder named `pxenrich_private_review` inside your Documents folder. Keeping your files outside the repository makes it impossible to publish them by accident.

Save the two files you received in that folder and leave them unchanged, because the validator compares your work against them. Then make a working copy of each one with the following names.

| Original file, keep unchanged | Your working copy |
|---|---|
| `R01_shared_assigned.tsv` | `R01_shared.tsv` |
| `R01_solo_assigned.tsv` | `R01_solo.tsv` |

Please use your reviewer ID on every row, and please do not put your name or email address inside either file. Dr. Dhusia keeps the private list that connects reviewer IDs to students.

The file `eligibility_submission_template.tsv` in this folder shows the header only. It is a reference and it is not your assignment, so please do not submit it.

## 2. The scientific review

Please read the approved SOP before you begin, and work with it open beside you.

**What you may use.** You may use the frozen record for each assigned accession, the PRIDE page, and the other permitted primary sources that the SOP lists. Please consult the linked publication when you need it to identify the measured material or to resolve an ambiguity. To see the frozen record, run this command from the repository root with your accession in place of the example.

```bash
python comparison/validation_set/show_review_candidate.py PXD000000
```

**What you may not use.** Please do not look at pxEnrich output, HAMLET, sdrf-skills, BigBio or community-annotated SDRF files, AI predictions, automatic prescreen labels, other students' answers, or instructor keys. Please do not ask an AI tool to classify a dataset. You do not need to download any raw mass spectrometry data. Please do not discuss your assigned accessions or your answers with anyone until Dr. Dhusia tells you that the independent review is closed.

**The question you are answering.** For each accession, the question is whether breast cancer is the biological context of the material that was actually measured in that deposit. The question is not whether the paper mentions breast cancer.

- A mixed deposit can be eligible when its breast-cancer material is explicitly distinguishable from the rest.
- If the evidence is still ambiguous after you have followed the SOP's permitted steps, please choose `uncertain`. An honest `uncertain` is a correct and valuable answer, and a guess is not.
- Please use `source_unavailable` only after you have tried every permitted fallback source.
- Dr. Dhusia handles mechanical exclusions, prior exposure, study-family exclusions and the final cohort selection, so you do not need to think about those.

## 3. File format

Your files are tab-separated text files in UTF-8 with the extension `.tsv`. Please keep the header exactly as supplied, in the same order.

```text
accession	biological_review	final_eligibility	exclusion_reason	eligibility_evidence	reviewer	review_date
```

Each accession occupies one line, and each line has seven columns separated by real tab characters. Please do not add an index column, notes outside the table, or blank lines, and please do not put a tab or a line break inside a cell.

You can edit the file in a plain text editor such as VS Code, which is the safest choice. You can also open it in a spreadsheet as tab-separated text and export it again as tab-separated text. If you use a spreadsheet, please check the exported file afterward, because spreadsheets sometimes change dates or wrap a cell in quotation marks. Please submit `.tsv` files only. Files in `.xlsx`, `.docx`, PDF or CSV format, and screenshots, cannot be accepted.

| Column | What to enter |
|---|---|
| `accession` | The assigned PXD identifier, copied exactly. |
| `biological_review` | One of the four exact labels in the next table. |
| `final_eligibility` | `yes`, `no` or `unresolved`. This is your recommendation as a reviewer. The instructor makes the final decision. |
| `exclusion_reason` | Leave this cell empty when your recommendation is `yes`. Otherwise enter an approved reason code. |
| `eligibility_evidence` | Your evidence statement, in the format described in section 4. |
| `reviewer` | Your reviewer ID, for example `R01`. |
| `review_date` | The date on which you completed this accession, written as YYYY-MM-DD. |

### Allowed label combinations

Only the seven combinations in this table are valid.

| biological_review | final_eligibility | exclusion_reason |
|---|---|---|
| `confirmed_breast_cancer` | `yes` | *(empty cell)* |
| `not_breast_cancer` | `no` | `not_breast_cancer_material` |
| `not_breast_cancer` | `no` | `breast_cancer_context_only` |
| `uncertain` | `unresolved` | `mixed_scope_not_resolvable` |
| `uncertain` | `unresolved` | `insufficient_evidence` |
| `uncertain` | `unresolved` | `conflicting_evidence` |
| `source_unavailable` | `unresolved` | `source_unavailable` |

Please type the codes in lowercase exactly as written. Please do not type `blank`, `NA`, `N/A`, `unknown`, `maybe`, `true` or `false` in place of a code. In a completed row, the only cell that is ever empty is `exclusion_reason`, and only when your recommendation is `yes`.

## 4. The evidence statement

Each accession needs one evidence statement in the `eligibility_evidence` cell. Please use the structure below. The text in square brackets tells you what to write, and you replace it with your own content.

```text
Material: [the material that was actually measured, or unresolved] | Source: [URL, DOI or PMCID, or frozen record] | Location: [the field or section where you found it] | Evidence: [quote: exact text OR summary: accurate paraphrase] | Reason: [how this supports your recommendation] | Accessed: [YYYY-MM-DD]
```

A good evidence statement follows these rules.

1. It identifies the measured material and not only the motivation of the study.
2. It contains the PXD identifier somewhere, for example inside the PRIDE URL or in the Reason.
3. When you cite a publication, it gives the DOI or PMCID, explains how the publication is linked to the accession, and names the relevant section, such as Methods or Data Availability. A publication title alone is not enough when the scope is unclear.
4. It labels exact wording with `quote:` and copies it word for word. It labels your own wording with `summary:`. Please never invent a quote.
5. It is plain text on one line. Please do not use quotation marks around your quotes, because the `quote:` label already marks them and quotation marks can break a spreadsheet export. The sequence of a space, a vertical bar and a space separates the six parts, so please avoid that sequence inside a part.
6. When you need more than one source, add a second complete block in the same cell, separated from the first by ` || `. Each block carries its own access date. If the sources conflict, please say so plainly in the Reason.
7. When a source cannot be reached, write `Material: unresolved`, list the sources you tried, give the dates you tried them, and explain in the Reason what you could not verify. A source that you cannot open is not evidence that the material is not cancer.

### Two formatting examples

These two accessions are the worked examples from the approved SOP. They were used in training, so they are not in anyone's assignment. They are here only to show you the format. Please replace `YYYY-MM-DD` with a real date in your own rows.

**PXD060347** is `confirmed_breast_cancer` with `yes` and an empty `exclusion_reason`.

```text
Material: ESR1-mutant breast cancer and matched comparison specimens | Source: https://www.ebi.ac.uk/pride/archive/projects/PXD060347 | Location: project description | Evidence: summary: The SCAN-B cohort includes 27 ESR1-mutant breast cancers and 108 matched comparison samples | Reason: PXD060347 contains measured clinical breast-cancer material; the matched comparison samples are not assumed to be healthy controls | Accessed: YYYY-MM-DD
```

**PXD051458** is `not_breast_cancer` with `no` and `breast_cancer_context_only`.

```text
Material: Non-cancer breast tissue grouped by BMI | Source: https://www.ebi.ac.uk/pride/archive/projects/PXD051458 | Location: project description | Evidence: summary: The analyzed breast tissue is non-cancer tissue grouped by BMI | Reason: PXD051458 concerns breast-cancer risk but the measured material is not breast cancer | Accessed: YYYY-MM-DD
```

## 5. Check your files with the validator

A small validator is provided so that you can catch formatting problems before you send anything. It needs Python 3.9 or newer and nothing else. It checks the header, the rows, that every assigned accession appears exactly once, your reviewer ID, the label combinations, the dates and the structure of each evidence statement. It does not judge whether your biological conclusion is correct.

Please open a terminal in the repository root and run the command for your system, with your own reviewer ID and your own folder.

On macOS or Linux:

```bash
python comparison/validation_set/review_submission/validate_eligibility_submission.py \
  ~/Documents/pxenrich_private_review/R01_shared.tsv \
  --assigned ~/Documents/pxenrich_private_review/R01_shared_assigned.tsv --reviewer R01
```

On Windows PowerShell, as one line:

```powershell
python comparison\validation_set\review_submission\validate_eligibility_submission.py $HOME\Documents\pxenrich_private_review\R01_shared.tsv --assigned $HOME\Documents\pxenrich_private_review\R01_shared_assigned.tsv --reviewer R01
```

Then run the same command again for your solo file, with `R01_solo.tsv` and `R01_solo_assigned.tsv`.

A successful check prints a line that begins with `PASS`, followed by the number of completed rows. If the validator reports errors, each message names the file, the line and the problem. Please fix the formatting and run it again. Please never change a scientific label only to make an error disappear or to agree with someone else. A well-documented `unresolved` decision passes the validator.

## 6. Submit privately by email

Please send your two completed files, `R01_shared.tsv` and `R01_solo.tsv`, as attachments in a reply to the email in which Dr. Dhusia sent your assignment files. Please use your institutional email account.

**Please do not open a pull request for this assignment, and please do not upload your answers to GitHub or share them in a group chat.** This is different from the benchmark assignment, where pull requests were the right way to submit. The reason is simple. The shared set measures how well independent reviewers agree, and that measurement is only valid when no reviewer can see another reviewer's answers.

Please use this subject line, with your own ID.

```text
pxEnrich | Eligibility review | R01
```

Please copy this short statement into the body of your email, and answer each line truthfully. An honest note about a deviation is always welcome and will never be held against you.

```text
Reviewer ID: R01
Shared rows submitted: [number]
Solo rows submitted: [number]
Independent review: [yes, or no with an explanation]
Exposure to another reviewer's answers or to automated predictions: [none, or what and when]
AI assistance: [none, or a description of what you asked and when]
Format validation: [passed, or a description of any technical problem]
```

If you need to correct a file after you have sent it, please send the revised file in a new reply. Please explain the reason for the change, and say whether you saw any other answers or predictions after your first submission. Dr. Dhusia keeps both versions, so there is no need to withdraw the earlier one.

## 7. Final checklist

Please confirm each item before you send your email.

- [ ] I reviewed only my assigned accessions, and I used only permitted evidence.
- [ ] Every assigned accession appears exactly once in the correct file.
- [ ] I used the approved labels and reason codes, and my evidence supports each recommendation.
- [ ] I identified the measured material in each case, recorded my sources and dates, and marked unresolved cases honestly.
- [ ] The validator printed `PASS` for both files, or I have described the technical problem in my email.
- [ ] I have disclosed any exposure and any AI use truthfully, and I am sending my files privately by email.

## What happens after you submit

Dr. Dhusia saves the original submissions unchanged before any agreement statistics are computed. Adjudication happens separately, and you will be told when the independent review is closed and discussion is welcome. Only de-identified research records are released, and only after review. Passing the validator is a formatting check, and a reviewer recommendation is not yet a final cohort decision.

If you are unsure about anything, please email Dr. Dhusia before you guess. A question about the process or the format is always welcome. A question about a specific accession should go to Dr. Dhusia privately, so that the other reviewers stay independent.
