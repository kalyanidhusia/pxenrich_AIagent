# Start here: biological eligibility review

Welcome back, and thank you for the care you put into the benchmark. This is the next assignment in the pxEnrich project. You will decide, one dataset at a time, whether the material measured in a public proteomics deposit represents breast cancer. Your reviews will help us choose datasets for the independent evaluation in our paper.

This page gives you the steps in order, with dates. Everything you need is linked from here.

## Key dates

| Date | What is due |
|---|---|
| **Friday, December 18, 2026** | Your practice exercise, emailed to Dr. Dhusia. Earlier is welcome. |
| **Within two working days of your practice email** | Dr. Dhusia returns feedback, your authorization to begin, your reviewer ID and your two assignment files. |
| **Monday, January 4, 2027** | Suggested checkpoint. Aim to have your shared set finished by this date. This is guidance and not a deadline. |
| **Friday, January 15, 2027, 11:59 PM Central Time** | Final deadline. Both completed files are emailed privately to Dr. Dhusia. |
| **Friday, January 29, 2027** | The next round begins. Reference labeling assignments are sent. See "What comes after January 15" below. |
| **Friday, February 19, 2027** | Reference labeling is due. |

The review is self-paced over the winter break. Once you are comfortable with the SOP, most accessions take roughly ten to fifteen minutes, and you will have between 45 and 46 accessions, so please plan for about ten to twelve hours in total. These times are estimates, and a careful slow review is always better than a fast one.

## The steps, in order

| Step | What to do | Where | Approximate time |
|---|---|---|---|
| 1 | Update your copy of the repository. | See the commands below. | 2 minutes |
| 2 | Read the approved SOP. It is the governing document. | `comparison/validation_set/training/SOP_biological_eligibility_review.md` | 30 minutes |
| 3 | Read the decision tree. | `comparison/validation_set/training/01_decision_tree.md` | 15 minutes |
| 4 | Complete the practice exercise and email it to Dr. Dhusia. | `comparison/validation_set/training/03_practice_exercise.md` | 45 to 60 minutes |
| 5 | Wait for feedback and authorization. Your reviewer ID and your two assignment files arrive in the same email. | Your institutional email | |
| 6 | Read the submission instructions once, from start to finish. | `comparison/validation_set/review_submission/STUDENT_SUBMISSION_INSTRUCTIONS.md` | 15 minutes |
| 7 | Review your shared set first, and then your solo set. | Your private working folder | The main work |
| 8 | Run the validator on both files until each one prints `PASS`. | Section 5 of the submission instructions | 5 minutes |
| 9 | Email both files privately, with the short statement from the instructions. | Section 6 of the submission instructions | 5 minutes |

### Step 1 commands

Keep your earlier benchmark work as it is. Create a separate copy of the repository for this assignment. Run the following commands from the parent directory of your existing repository.

```bash
git clone --branch main --single-branch https://github.com/kalyanidhusia/pxenrich_AIagent.git pxenrich-eligibility
cd pxenrich-eligibility
```

### Step 4, the practice exercise

Copy `comparison/validation_set/training/practice_submission_template.tsv` to a private folder outside the repository. Complete the five practice cases and email the completed TSV to Dr. Dhusia with the subject line below.

Use your name in the reviewer column for this private practice exercise. You will receive your reviewer ID later. Do not run the actual assignment validator on the practice file because the practice set includes a synthetic accession.

```text
pxEnrich | Eligibility practice | Your Name
```

The practice exercise is not graded. Its purpose is to let you try the method safely and to let Dr. Dhusia answer your questions before the real review begins.

## The four rules that matter most

1. **This assignment is submitted by private email, and not by pull request.** The benchmark used pull requests. This review does not, because part of it measures how well independent reviewers agree, and that only works when nobody can see anyone else's answers. Please do not upload your review files to GitHub.
2. **Please work independently.** Please do not discuss your assigned accessions or your answers with other reviewers until Dr. Dhusia tells you that the independent review is closed. Questions about the process are welcome at any time.
3. **Please do not use AI tools or automated predictions to decide an accession.** You may look up a general definition, but the judgment about each dataset must be yours and must rest on the source evidence. The SOP lists exactly what is permitted.
4. **An honest `uncertain` is a good answer.** When the evidence does not settle the question, please say so and document what you found. Please do not force a yes or a no.

## Where your files live

| Item | Location |
|---|---|
| Your assignment files and your completed review files | A private folder on your own computer, outside the repository, for example `Documents/pxenrich_private_review` |
| Instructions, SOP, decision tree, validator | This repository |
| Your submission | An email reply to Dr. Dhusia, with two attachments |

Your earlier benchmark files stay where they are, in `submissions/<your-folder>/`, and nothing about them changes.

## What comes after January 15

Nothing in this section changes your current assignment. It is here so that you can plan your spring.

A cancer proteomics expert has reviewed the project and joined it as our scientific advisor. The expert agreed with the approach and suggested ways to make the final evaluation stronger. With Dr. Faith's agreement, we have adopted them.

After the eligibility review, there will be one more round, called reference labeling. It works much like the benchmark you already completed.

- We will select 46 datasets from the ones you and your teammates judged. They will include patient specimens, laboratory models, animal models, and some datasets that are not breast cancer at all.
- Each of you will label a share of them on seven fields. These are the six fields you know from the benchmark, plus PR status.
- Dr. Dhusia will label every dataset independently as the second reviewer, so the workload for each of you is about 55 to 70 judgments. The benchmark was 60.
- Assignments will be sent on Friday, January 29, 2027, and the work is due on Friday, February 19, 2027.

Full instructions will be posted in January. The paper is now planned for submission in March 2027.

## Questions

Please email Dr. Dhusia. Questions about the process, the format or the tools are always welcome, and a question that seems small often helps everyone. If your question is about a specific accession, please send it privately so that the other reviewers stay independent.

Thank you for your careful work. It is a real contribution to the paper.
