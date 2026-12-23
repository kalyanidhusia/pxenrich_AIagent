#!/usr/bin/env python3
"""Intake of the private eligibility reviews (instructor use only).

Three steps, each a subcommand. All private material stays in the private
folder, outside the repository. Only notes without names are written here.

  freeze         Validate the returned files, record their SHA-256, compute
                 agreement on the shared set BEFORE any adjudication, and
                 create the adjudication worksheet (created once, never
                 overwritten).
  expert-sample  After internal adjudication, draw the round 1 cases for the
                 domain expert and write a blind questionnaire (drawn once,
                 never redrawn).
  export         After the expert has replied, check the worksheet against
                 the protocol, then write the adjudicated decisions, the
                 specimen classes that the cohort selector reads, and a
                 summary without names.

A frozen submission is never replaced. Running freeze again only verifies the
recorded checksums. A file that arrives later is added with --add-late-files,
and the draw and the export both check the checksums before they run.

Expected private layout (the folder given as --private-dir):

    assignments/R01_shared_assigned.tsv, R01_solo_assigned.tsv, ...
    submissions/R01_shared.tsv, R01_solo.tsv, ...        (as received)
    intake/                                              (written by this script)
    expert_round1/                                       (written by this script)

Design: COMPARISON_PROTOCOL.md, AMENDMENT 2026-12-14 and 2026-12-14B.
Standard library only. Python 3.9 or newer.
"""
import argparse
import csv
import datetime as dt
import hashlib
import html
import itertools
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
VSET = HERE.parent
REPO = VSET.parent.parent
sys.path.insert(0, str(VSET / "review_submission"))
from validate_eligibility_submission import HEADER, RULES, validate  # noqa: E402

SEED = 20261206                      # reserved sampling seed (PROVENANCE.json)
ELIGIBILITY = ("yes", "no", "unresolved")
BIOLOGICAL = ("confirmed_breast_cancer", "not_breast_cancer", "uncertain", "source_unavailable")
CLASSES = {"clinical_specimen", "experimental_model", "xenograft", "xenograft_unseparated", "animal_model"}
MAX_EXPERT_CASES, MAX_DISAGREEMENTS, MIN_AGREED = 15, 9, 6
# Reason codes come from the approved submission rules, so the two tools cannot drift apart.
REASONS = {final: set() for final in ("no", "unresolved")}
for _final, _codes in RULES.values():
    if _final in REASONS:
        REASONS[_final] |= _codes
ADJUDICATORS = ("instructor", "expert")          # roles, never names
EXPERT_ANSWERS = ELIGIBILITY + ("not_returned",)

WORKSHEET_COLUMNS = (
    "accession", "set", "n_reviewers", "votes_final_eligibility", "votes_biological_review",
    "votes_exclusion_reason", "student_agreement", "student_recommendation",
    # the instructor fills the columns below
    "instructor_agrees", "adjudicated_eligibility", "adjudicated_reason", "needs_expert",
    "expert_eligibility", "specimen_class", "class_basis", "adjudicator", "adjudication_date", "notes")


class IntakeError(Exception):
    pass


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_tsv(path):
    with open(path, encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def write_tsv(path, columns, rows):
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(columns), delimiter="\t",
                                lineterminator="\n", extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def private_dir(arg):
    path = Path(arg).resolve()
    if path == REPO or REPO in path.parents:
        raise IntakeError("the private folder must be OUTSIDE the repository")
    if not (path / "assignments").is_dir():
        raise IntakeError(f"no assignments folder found in {path}")
    return path


def reviewer_ids(pdir):
    ids = sorted({m.group(1) for f in (pdir / "assignments").glob("*_shared_assigned.tsv")
                  if (m := re.fullmatch(r"(R\d{2})_shared_assigned\.tsv", f.name))})
    if len(ids) < 2:
        raise IntakeError("fewer than two reviewer assignment files were found")
    return ids


# ---------------------------------------------------------------- agreement

def fleiss_kappa(table, categories):
    """table: list of lists of labels, one inner list per item, equal length.
    Returns (kappa or None, mean observed agreement, chance agreement)."""
    n_items = len(table)
    n = len(table[0]) if table else 0
    if n_items == 0 or n < 2 or any(len(row) != n for row in table):
        return None, None, None
    counts = [[row.count(c) for c in categories] for row in table]
    p_i = [(sum(x * x for x in row) - n) / (n * (n - 1)) for row in counts]
    p_bar = sum(p_i) / n_items
    totals = [sum(row[j] for row in counts) for j in range(len(categories))]
    p_e = sum((t / (n_items * n)) ** 2 for t in totals)
    if p_e >= 1.0:
        return None, p_bar, p_e
    return (p_bar - p_e) / (1 - p_e), p_bar, p_e


def mean_pairwise(table):
    scores = []
    for row in table:
        pairs = list(itertools.combinations(row, 2))
        if pairs:
            scores.append(sum(a == b for a, b in pairs) / len(pairs))
    return sum(scores) / len(scores) if scores else None


def votes(labels):
    return ";".join(f"{k}:{v}" for k, v in sorted(Counter(labels).items(), key=lambda kv: (-kv[1], kv[0])))


# ------------------------------------------------------------------- freeze

def load_submissions(pdir, ids, allow_missing=False):
    """Validate and load every returned file. Returns (records, file_info, problems)."""
    records, info, problems = [], [], []
    for rid in ids:
        for kind in ("shared", "solo"):
            sub = pdir / "submissions" / f"{rid}_{kind}.tsv"
            assigned = pdir / "assignments" / f"{rid}_{kind}_assigned.tsv"
            if not sub.is_file():
                problems.append(f"missing submission: {sub.name}")
                continue
            errors, _ = validate(sub, assigned, rid)
            if errors:
                problems.append(f"{sub.name}: {len(errors)} validation error(s), first: {errors[0]}")
                continue
            rows = read_tsv(sub)
            info.append({"file": sub.name, "sha256": sha256(sub), "rows": len(rows)})
            for row in rows:
                records.append(dict(row, reviewer_id=rid, set=kind))
    missing_only = all(p.startswith("missing submission") for p in problems)
    if problems and not (allow_missing and missing_only):
        raise IntakeError("intake stopped:\n  " + "\n  ".join(problems))
    return records, info, problems


SUMMARY_COLUMNS = WORKSHEET_COLUMNS[:8]          # written by the tool; the rest belong to the instructor
INSTRUCTOR_COLUMNS = tuple(c for c in WORKSHEET_COLUMNS[8:] if c != "notes")
LOG_COLUMNS = ("file", "sha256", "rows", "frozen_on")


def read_freeze_log(intake):
    """The record of what was frozen and when. Empty when nothing has been frozen yet."""
    path = intake / "FREEZE_LOG.tsv"
    if path.is_file():
        return read_tsv(path)
    sums = intake / "SUBMISSION_SHA256SUMS.txt"            # a record written before the log existed
    if sums.is_file():
        rows = []
        for line in sums.read_text(encoding="utf-8").splitlines():
            if line.strip():
                digest, name = line.split(None, 1)
                rows.append({"file": name.strip(), "sha256": digest, "rows": "", "frozen_on": "before FREEZE_LOG"})
        return rows
    return []


def compare_with_record(info, log):
    """Returns (changed, gone, new). A frozen file may never change or disappear."""
    recorded = {r["file"]: r["sha256"] for r in log}
    now = {i["file"]: i["sha256"] for i in info}
    changed = sorted(f for f in recorded if f in now and now[f] != recorded[f])
    gone = sorted(f for f in recorded if f not in now)
    new = sorted(f for f in now if f not in recorded)
    return changed, gone, new


def verify_frozen(pdir):
    """Stop unless every frozen submission is still present and unchanged."""
    intake = pdir / "intake"
    log = read_freeze_log(intake)
    if not log:
        raise IntakeError("nothing has been frozen yet; run the freeze step first")
    bad = []
    for r in log:
        path = pdir / "submissions" / r["file"]
        if not path.is_file():
            bad.append(f"{r['file']}: missing")
        elif sha256(path) != r["sha256"]:
            bad.append(f"{r['file']}: changed since it was frozen")
    if bad:
        raise IntakeError("the frozen submissions no longer match their recorded checksums:\n  " + "\n  ".join(bad))
    return log


def merge_late_rows(existing, fresh, date):
    """Add rows for late files to an existing worksheet without touching the instructor's entries.

    A new accession is appended. For an accession already present, only the columns that summarize
    the students' answers are refreshed; if the instructor had already entered anything for that
    row, a RECHECK note is added because the votes she saw have changed.
    Returns (rows, n_added, n_updated, n_recheck).
    """
    by_acc = {r["accession"]: r for r in existing}
    added = updated = recheck = 0
    for f in fresh:
        row = by_acc.get(f["accession"])
        if row is None:
            by_acc[f["accession"]] = dict({c: "" for c in WORKSHEET_COLUMNS}, **f)
            added += 1
        elif any(str(row.get(c, "")) != str(f[c]) for c in SUMMARY_COLUMNS):
            touched = any((row.get(c) or "").strip() for c in INSTRUCTOR_COLUMNS)
            row.update({c: f[c] for c in SUMMARY_COLUMNS})
            updated += 1
            if touched:
                note = f"RECHECK: student votes changed when a late file was added on {date}"
                row["notes"] = (row.get("notes") or "").strip()
                row["notes"] = f"{row['notes']}; {note}" if row["notes"] else note
                recheck += 1
    return [by_acc[a] for a in sorted(by_acc)], added, updated, recheck


def build_worksheet(records):
    by_acc = {}
    for r in records:
        by_acc.setdefault(r["accession"], []).append(r)
    rows = []
    for acc in sorted(by_acc):
        group = sorted(by_acc[acc], key=lambda r: r["reviewer_id"])
        finals = [g["final_eligibility"] for g in group]
        kind = group[0]["set"]
        if len(group) == 1:
            agreement = "single"
        else:
            agreement = "unanimous" if len(set(finals)) == 1 else "split"
        rows.append({
            "accession": acc, "set": kind, "n_reviewers": len(group),
            "votes_final_eligibility": votes(finals),
            "votes_biological_review": votes([g["biological_review"] for g in group]),
            "votes_exclusion_reason": votes([g["exclusion_reason"] for g in group if g["exclusion_reason"]]),
            "student_agreement": agreement,
            "student_recommendation": finals[0] if agreement in ("single", "unanimous") else "",
        })
    return rows, by_acc


def agreement_summary(by_acc, ids):
    shared = {a: g for a, g in by_acc.items() if g[0]["set"] == "shared"}
    complete = {a: sorted(g, key=lambda r: r["reviewer_id"]) for a, g in shared.items() if len(g) == len(ids)}
    out = {"n_shared_accessions": len(shared), "n_with_all_reviewers": len(complete), "n_reviewers": len(ids)}
    for field, cats in (("final_eligibility", ELIGIBILITY), ("biological_review", BIOLOGICAL)):
        table = [[r[field] for r in g] for _, g in sorted(complete.items())]
        kappa, p_bar, p_e = fleiss_kappa(table, cats)
        out[field] = {
            "fleiss_kappa": None if kappa is None else round(kappa, 3),
            "mean_pairwise_agreement": None if not table else round(mean_pairwise(table), 3),
            "n_unanimous": sum(1 for row in table if len(set(row)) == 1),
            "note": "kappa undefined: every rating is in one category" if (kappa is None and table) else "",
        }
    return out


def cmd_freeze(args):
    pdir = private_dir(args.private_dir)
    ids = reviewer_ids(pdir)
    records, info, problems = load_submissions(pdir, ids, args.allow_missing)
    intake = pdir / "intake"
    intake.mkdir(exist_ok=True)

    log = read_freeze_log(intake)
    late = []
    if log:
        changed, gone, late = compare_with_record(info, log)
        if changed or gone:
            raise IntakeError(
                "a frozen submission has changed or is missing, and a frozen file is never replaced:\n  "
                + "\n  ".join([f"{f}: changed" for f in changed] + [f"{f}: missing or no longer valid" for f in gone])
                + "\nRestore the original file. If a student sent a correction, keep it under a new name "
                  "outside the submissions folder and record it as a deviation.")
        if not late:
            print(f"Already frozen: {len(log)} file(s) verified against their recorded checksums. Nothing was rewritten.")
            for p in problems:
                print("NOTE: " + p)
            print("FREEZE VERIFIED")
            return 0
        if not args.add_late_files:
            raise IntakeError("file(s) arrived after the freeze: " + ", ".join(late)
                              + "\nTo add them, run the freeze step again with --add-late-files. "
                                "Files already frozen stay exactly as recorded.")
        if (pdir / "expert_round1" / "cases_PRIVATE_KEY.tsv").exists():
            raise IntakeError("late files cannot be added after the expert's cases were drawn: " + ", ".join(late)
                              + "\nRecord the late return as a protocol deviation.")

    frozen_now = [i for i in info if not log or i["file"] in late]
    log = log + [{"file": i["file"], "sha256": i["sha256"], "rows": i["rows"], "frozen_on": args.date}
                 for i in sorted(frozen_now, key=lambda i: i["file"])]
    write_tsv(intake / "FREEZE_LOG.tsv", LOG_COLUMNS, log)
    (intake / "SUBMISSION_SHA256SUMS.txt").write_text(
        "".join(f"{r['sha256']}  {r['file']}\n" for r in sorted(log, key=lambda r: r["file"])), encoding="utf-8")

    rows, by_acc = build_worksheet(records)
    summary = agreement_summary(by_acc, ids)
    (intake / "shared_agreement_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    digest = ["# Evidence digest (private)", ""]
    for row in rows:
        digest.append(f"## {row['accession']} ({row['set']}, {row['student_agreement']})")
        for g in sorted(by_acc[row["accession"]], key=lambda r: r["reviewer_id"]):
            reason = f" / {g['exclusion_reason']}" if g["exclusion_reason"] else ""
            digest += ["", f"**{g['reviewer_id']}**: {g['biological_review']} / {g['final_eligibility']}{reason}", "",
                       g["eligibility_evidence"]]
        digest.append("")
    (intake / "evidence_digest.md").write_text("\n".join(digest), encoding="utf-8")

    worksheet = intake / "eligibility_adjudication_WORKSHEET.tsv"
    if worksheet.exists():
        merged, n_added, n_updated, n_recheck = merge_late_rows(read_tsv(worksheet), rows, args.date)
        write_tsv(worksheet, WORKSHEET_COLUMNS, merged)
        print(f"Worksheet kept; late files added {n_added} row(s) and refreshed the student votes of {n_updated} row(s).")
        if n_recheck:
            print(f"ATTENTION: {n_recheck} row(s) you had already adjudicated now carry a RECHECK note.")
    else:
        write_tsv(worksheet, WORKSHEET_COLUMNS, rows)

    dates = sorted({str(r["frozen_on"]) for r in log})
    opening = (f"Recorded on {dates[0]} by `intake_reviews.py freeze`, before any adjudication. "
               "This note contains no student names.")
    if len(dates) > 1:
        opening += (f" It was updated on {dates[-1]} when files that arrived late were added. Adjudication of other "
                    "accessions may have begun by then. Any accession whose student votes changed was flagged for a "
                    "second look, and the agreement values below include every file listed.")
    note = ["# Eligibility review submissions: commitment note", "", opening, "",
            f"- Reviewers: {len(ids)}. Files received and validated: {len(info)} of {2 * len(ids)}.",
            f"- Accessions with at least one review: {len(rows)}.",
            f"- Shared accessions reviewed by every reviewer: {summary['n_with_all_reviewers']} "
            f"of {summary['n_shared_accessions']}.", "",
            "## Agreement on the shared set, before adjudication", "",
            "| Label | Fleiss' kappa | Mean pairwise agreement | Unanimous accessions |", "|---|---:|---:|---:|"]
    for field in ("final_eligibility", "biological_review"):
        s = summary[field]
        kappa = "undefined" if s["fleiss_kappa"] is None else s["fleiss_kappa"]
        note.append(f"| {field} | {kappa} | {s['mean_pairwise_agreement']} | {s['n_unanimous']} |")
    if problems:
        note += ["", "## Files not yet received", ""] + [f"- {p.replace('missing submission: ', '')}" for p in problems]
    note += ["", "## SHA-256 of each file as received", "",
             "A frozen file is never replaced. A file that arrived later carries its own date.", "",
             "| File | Rows | Frozen on | SHA-256 |", "|---|---:|---|---|"]
    note += [f"| `{r['file']}` | {r['rows']} | {r['frozen_on']} | `{r['sha256']}` |"
             for r in sorted(log, key=lambda r: r["file"])]
    (HERE / "SUBMISSION_COMMITMENT.md").write_text("\n".join(note) + "\n", encoding="utf-8")

    print(f"Files validated: {len(info)} of {2 * len(ids)}")
    for p in problems:
        print("NOTE: " + p)
    for field in ("final_eligibility", "biological_review"):
        s = summary[field]
        print(f"{field:20s} kappa {s['fleiss_kappa']}  pairwise {s['mean_pairwise_agreement']}  "
              f"unanimous {s['n_unanimous']} of {summary['n_with_all_reviewers']}")
    print(f"Private outputs: {intake}")
    print(f"Public note:     {(HERE / 'SUBMISSION_COMMITMENT.md').relative_to(REPO)}")
    print("FREEZE OK")
    return 0


# ------------------------------------------------------------ expert sample

def cell(row, key):
    return (row.get(key) or "").strip()


def flag(row, key):
    return cell(row, key).lower() == "yes"


def load_worksheet(pdir):
    path = pdir / "intake" / "eligibility_adjudication_WORKSHEET.tsv"
    if not path.is_file():
        raise IntakeError("the worksheet does not exist yet; run the freeze step first")
    rows = read_tsv(path)
    missing = [c for c in WORKSHEET_COLUMNS if rows and c not in rows[0]]
    if missing:
        raise IntakeError("the worksheet has lost column(s): " + ", ".join(missing))
    return rows


def seeded(items, label):
    items = sorted(items)
    random.Random(f"{SEED}:{label}").shuffle(items)
    return items


def check_ready_for_expert(rows):
    """Internal adjudication must be finished before the draw, or the agreed pool is incomplete."""
    problems = []
    for r in rows:
        acc, elig = r["accession"], cell(r, "adjudicated_eligibility")
        if flag(r, "needs_expert"):
            if elig not in ("", "unresolved"):
                problems.append(f"{acc}: marked needs_expert, so adjudicated_eligibility must be blank or unresolved for now")
        elif elig not in ELIGIBILITY:
            problems.append(f"{acc}: adjudicated_eligibility must be yes, no or unresolved (or mark needs_expert)")
        if r["student_agreement"] in ("unanimous", "single") and cell(r, "instructor_agrees").lower() not in ("yes", "no"):
            problems.append(f"{acc}: instructor_agrees must be yes or no")
    return problems


def draw_expert_round1(rows):
    """Returns the list of (accession, case_type) drawn for the expert, and the disagreement count."""
    disagreements = [r["accession"] for r in rows if flag(r, "needs_expert")]
    agreed = [r for r in rows
              if not flag(r, "needs_expert")
              and r["student_agreement"] in ("unanimous", "single")
              and flag(r, "instructor_agrees")
              and cell(r, "adjudicated_eligibility") == r["student_recommendation"]]
    agreed_yes = seeded([r["accession"] for r in agreed if cell(r, "adjudicated_eligibility") == "yes"],
                        "expert_round1:agreed_yes")
    agreed_no = seeded([r["accession"] for r in agreed if cell(r, "adjudicated_eligibility") == "no"],
                       "expert_round1:agreed_no")
    chosen_dis = seeded(disagreements, "expert_round1:disagreement")[:MAX_DISAGREEMENTS]
    n_agreed = max(MIN_AGREED, MAX_EXPERT_CASES - len(chosen_dis))
    half = n_agreed // 2
    take_yes = agreed_yes[:half + n_agreed % 2]
    take_no = agreed_no[:half]
    short = n_agreed - len(take_yes) - len(take_no)
    if short > 0:                                    # one side ran out: fill from the other
        take_yes += agreed_yes[len(take_yes):len(take_yes) + short]
        short = n_agreed - len(take_yes) - len(take_no)
        take_no += agreed_no[len(take_no):len(take_no) + max(short, 0)]
    cases = [(a, "disagreement") for a in chosen_dis] + \
            [(a, "agreed_eligible") for a in take_yes] + [(a, "agreed_not_eligible") for a in take_no]
    return cases, len(disagreements)


QUESTIONNAIRE_INTRO = (
    "For each case, please decide from the evidence whether the material measured by mass "
    "spectrometry in this deposit is breast cancer material. Please record your assessment "
    "before looking at any other annotation. No student, instructor or software answer is shown here.")
ANSWER_LINES = (
    "Measured material: ______________________________",
    "Breast cancer material?  yes / no / cannot be determined",
    "Specimen type:  clinical specimen / experimental model / xenograft / animal model",
    "If xenograft, are human and mouse proteins distinguished?  yes / no / not stated",
    "Comment: ______________________________")


def case_facts(acc, rec):
    return (("PRIDE", f"https://www.ebi.ac.uk/pride/archive/projects/{acc}"),
            ("Title", rec.get("pride_title") or rec.get("seed_title") or "not available"),
            ("Species", rec.get("pride_species") or rec.get("seed_species") or "not available"),
            ("PubMed", rec.get("pubmed_ids") or "not listed"),
            ("DOI", rec.get("dois") or "not listed"))


def questionnaire_markdown(order, queue):
    q = ["# pxEnrich eligibility review: expert assessment, round 1", "", QUESTIONNAIRE_INTRO, ""]
    for i, acc in enumerate(order, 1):
        rec = queue.get(acc, {})
        q += [f"## Case {i}: {acc}", ""] + [f"- {k}: {v}" for k, v in case_facts(acc, rec)]
        q += ["", "**Repository description**", "", rec.get("pride_description") or "not available", "",
              "**Your assessment**", ""] + [f"- {line}" for line in ANSWER_LINES] + [""]
    return "\n".join(q)


def questionnaire_html(order, queue):
    e = html.escape
    out = ["<!doctype html><html lang='en'><head><meta charset='utf-8'>",
           "<title>pxEnrich expert assessment, round 1</title>",
           "<style>body{font-family:Georgia,serif;max-width:46em;margin:2em auto;padding:0 1em;line-height:1.45}"
           "section{page-break-inside:avoid;border-top:1px solid #999;margin-top:1.6em;padding-top:.6em}"
           "h2{font-size:1.1em}.d{white-space:pre-wrap}.a li{margin:.55em 0}</style></head><body>",
           "<h1>pxEnrich eligibility review: expert assessment, round 1</h1>", f"<p>{e(QUESTIONNAIRE_INTRO)}</p>"]
    for i, acc in enumerate(order, 1):
        rec = queue.get(acc, {})
        out.append(f"<section><h2>Case {i}: {e(acc)}</h2><ul>")
        for k, v in case_facts(acc, rec):
            v = f"<a href='{e(v)}'>{e(v)}</a>" if k == "PRIDE" else e(v)
            out.append(f"<li>{e(k)}: {v}</li>")
        out.append(f"</ul><p><strong>Repository description</strong></p><p class='d'>"
                   f"{e(rec.get('pride_description') or 'not available')}</p><p><strong>Your assessment</strong></p>"
                   "<ul class='a'>" + "".join(f"<li>{e(line)}</li>" for line in ANSWER_LINES) + "</ul></section>")
    out.append("</body></html>")
    return "\n".join(out)


def cmd_expert_sample(args):
    pdir = private_dir(args.private_dir)
    out = pdir / "expert_round1"
    key_path = out / "cases_PRIVATE_KEY.tsv"
    if key_path.exists():
        raise IntakeError(f"the round 1 cases were already drawn and are not redrawn: {key_path}")
    verify_frozen(pdir)
    rows = load_worksheet(pdir)
    problems = check_ready_for_expert(rows)
    if problems:
        raise IntakeError(f"{len(problems)} row(s) are not ready for the draw, for example:\n  " + "\n  ".join(problems[:8]))
    cases, n_dis = draw_expert_round1(rows)
    if not cases:
        raise IntakeError("no cases can be drawn; fill in the worksheet first")
    queue = {r["accession"]: r for r in read_tsv(VSET / "eligibility_review_queue.tsv")}
    order = seeded([a for a, _ in cases], "expert_round1:presentation")
    kind = dict(cases)
    before = {r["accession"]: cell(r, "adjudicated_eligibility") for r in rows}
    out.mkdir(exist_ok=True)
    (out / "expert_round1_questionnaire.md").write_text(questionnaire_markdown(order, queue), encoding="utf-8")
    (out / "expert_round1_questionnaire.html").write_text(questionnaire_html(order, queue), encoding="utf-8")
    write_tsv(key_path, ("case_number", "accession", "case_type", "pre_expert_decision"),
              [{"case_number": i, "accession": a, "case_type": kind[a],
                "pre_expert_decision": "" if kind[a] == "disagreement" else before[a]}
               for i, a in enumerate(order, 1)])
    counts = Counter(kind.values())
    print(f"Disagreements marked for the expert: {n_dis}; drawn: {counts.get('disagreement', 0)}")
    print(f"Agreed eligible drawn: {counts.get('agreed_eligible', 0)}; "
          f"agreed not eligible drawn: {counts.get('agreed_not_eligible', 0)}")
    print(f"Total cases: {len(cases)} (maximum {MAX_EXPERT_CASES})")
    print(f"Written to: {out}")
    print("EXPERT SAMPLE OK")
    return 0


# ------------------------------------------------------------------- export

def check_worksheet_complete(rows, key=None):
    """key: {accession: key row} from the round 1 draw, or None when no draw was needed."""
    key = key or {}
    problems = []
    for r in rows:
        acc, elig = r["accession"], cell(r, "adjudicated_eligibility")
        reason, who, expert = cell(r, "adjudicated_reason"), cell(r, "adjudicator"), cell(r, "expert_eligibility")
        if elig not in ELIGIBILITY:
            problems.append(f"{acc}: adjudicated_eligibility must be yes, no or unresolved")
            continue
        if elig == "yes" and cell(r, "specimen_class") not in CLASSES:
            problems.append(f"{acc}: an eligible accession needs a specimen_class")
        if elig == "yes" and cell(r, "specimen_class") in CLASSES and not cell(r, "class_basis"):
            problems.append(f"{acc}: please record the class_basis")
        if elig == "yes" and reason:
            problems.append(f"{acc}: an eligible accession has no adjudicated_reason")
        if elig != "yes" and reason not in REASONS[elig]:
            problems.append(f"{acc}: a decision of {elig} needs one of these reason codes: "
                            + ", ".join(sorted(REASONS[elig])))
        if who not in ADJUDICATORS or not cell(r, "adjudication_date"):
            problems.append(f"{acc}: adjudicator must be instructor or expert, with an adjudication_date")
        if r["student_agreement"] in ("unanimous", "single") and cell(r, "instructor_agrees").lower() not in ("yes", "no"):
            problems.append(f"{acc}: instructor_agrees must be yes or no")

        drawn = key.get(acc)
        if drawn is None:
            if expert:
                problems.append(f"{acc}: expert_eligibility is filled, but this accession was not sent to the expert")
            if who == "expert":
                problems.append(f"{acc}: adjudicator is expert, but this accession was not sent to the expert")
            if flag(r, "needs_expert") and elig != "unresolved":
                problems.append(f"{acc}: a disagreement that was not sent to the expert stays unresolved")
            continue
        if expert not in EXPERT_ANSWERS:
            problems.append(f"{acc}: sent to the expert, so expert_eligibility must be yes, no, unresolved or not_returned")
            continue
        if drawn["case_type"] == "disagreement" and not flag(r, "needs_expert"):
            problems.append(f"{acc}: was drawn as a disagreement; needs_expert must stay yes")
        if expert == "not_returned":
            fallback = "unresolved" if drawn["case_type"] == "disagreement" else drawn["pre_expert_decision"]
            if elig != fallback or who != "instructor":
                problems.append(f"{acc}: no expert answer, so the decision stays {fallback} with adjudicator instructor")
        elif elig != expert or who != "expert":
            problems.append(f"{acc}: the expert's decision is final here; set adjudicated_eligibility to "
                            f"{expert} and adjudicator to expert")
    stray = sorted(set(key) - {r["accession"] for r in rows})
    if stray:
        problems.append("drawn case(s) missing from the worksheet: " + ", ".join(stray))
    return problems


def exact_interval(k, n, level=0.95):
    """Clopper-Pearson interval by bisection on the binomial tail (standard library only)."""
    if n == 0:
        return None

    def cdf(x, p):
        q, total, term = 1 - p, 0.0, None
        for i in range(x + 1):
            term = (q ** n) if i == 0 else term * (n - i + 1) / i * p / q
            total += term
        return total

    def solve(target, x, lo=1e-12, hi=1 - 1e-12):
        for _ in range(200):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if cdf(x, mid) > target else (lo, mid)
        return (lo + hi) / 2

    alpha = 1 - level
    lower = 0.0 if k == 0 else solve(1 - alpha / 2, k - 1)
    upper = 1.0 if k == n else solve(alpha / 2, k)
    return round(lower, 3), round(upper, 3)


def adjudication_summary(rows, key):
    decided = Counter(cell(r, "adjudicated_eligibility") for r in rows)
    classes = Counter(cell(r, "specimen_class") for r in rows if cell(r, "adjudicated_eligibility") == "yes")
    reasons = Counter(cell(r, "adjudicated_reason") for r in rows if cell(r, "adjudicated_eligibility") != "yes")
    by_acc = {r["accession"]: r for r in rows}
    one_rec = [r for r in rows if r["student_agreement"] in ("unanimous", "single")]
    answered = {a: k for a, k in key.items() if cell(by_acc[a], "expert_eligibility") != "not_returned"}
    agreed = [a for a, k in answered.items() if k["case_type"] != "disagreement"]
    overturned = [a for a in agreed if cell(by_acc[a], "expert_eligibility") != key[a]["pre_expert_decision"]]
    return {
        "n_accessions": len(rows), "decisions": dict(decided), "specimen_classes": dict(classes),
        "reasons_not_eligible_or_unresolved": dict(reasons),
        "student_recommendations": len(one_rec),
        "student_recommendations_instructor_disagreed": sum(1 for r in one_rec if not flag(r, "instructor_agrees")),
        "split_shared_accessions": sum(1 for r in rows if r["student_agreement"] == "split"),
        "disagreements_marked_for_expert": sum(1 for r in rows if flag(r, "needs_expert")),
        "expert_cases_sent": len(key), "expert_cases_answered": len(answered),
        "expert_disagreements_settled": sum(1 for a, k in answered.items() if k["case_type"] == "disagreement"
                                            and cell(by_acc[a], "expert_eligibility") != "unresolved"),
        "expert_agreed_cases_answered": len(agreed), "expert_agreed_cases_overturned": len(overturned),
        "expert_overturn_interval_95": exact_interval(len(overturned), len(agreed)),
        "settled_by": dict(Counter(cell(r, "adjudicator") for r in rows)),
    }


def summary_markdown(s, date):
    def table(title, counts):
        return [f"| {title} | Accessions |", "|---|---:|"] + [f"| `{k}` | {v} |" for k, v in sorted(counts.items())] + [""]
    interval = s["expert_overturn_interval_95"]
    lines = ["# Eligibility adjudication summary", "",
             f"Written on {date} by `intake_reviews.py export`. This note contains no names.", "",
             f"Accessions adjudicated: {s['n_accessions']}.", ""]
    lines += table("Adjudicated eligibility", s["decisions"])
    lines += table("Specimen class of eligible accessions", s["specimen_classes"])
    lines += table("Reason code, not eligible or unresolved", s["reasons_not_eligible_or_unresolved"])
    lines += ["## Internal adjudication", "",
              f"The students gave a single recommendation for {s['student_recommendations']} accessions, and the "
              f"instructor disagreed with {s['student_recommendations_instructor_disagreed']} of them. "
              f"The shared reviewers were split on {s['split_shared_accessions']} accessions. "
              f"The instructor marked {s['disagreements_marked_for_expert']} disagreements as not settled internally.", "",
              "## Expert review, round 1", "",
              f"Cases sent: {s['expert_cases_sent']}. Cases answered: {s['expert_cases_answered']}. "
              f"Disagreements settled by the expert: {s['expert_disagreements_settled']}. "
              f"Agreed cases answered: {s['expert_agreed_cases_answered']}, of which the expert overturned "
              f"{s['expert_agreed_cases_overturned']}"
              + (f" (exact 95% interval for the overturn proportion {interval[0]} to {interval[1]})." if interval else "."),
              "", "## Who settled each accession", ""]
    lines += table("Settled by", s["settled_by"])
    return "\n".join(lines)


def cmd_export(args):
    pdir = private_dir(args.private_dir)
    rows = load_worksheet(pdir)
    key_path = pdir / "expert_round1" / "cases_PRIVATE_KEY.tsv"
    verify_frozen(pdir)
    key = {k["accession"]: k for k in read_tsv(key_path)} if key_path.is_file() else {}
    if not key:
        raise IntakeError("the expert's round 1 cases were never drawn. The protocol sends agreed cases to the "
                          "expert even when there is no disagreement, so run the expert-sample step first.")
    problems = check_worksheet_complete(rows, key)
    if problems:
        raise IntakeError(f"{len(problems)} worksheet problem(s), for example:\n  " + "\n  ".join(problems[:8]))
    by_acc = {r["accession"]: r for r in rows}
    bio = {"yes": "confirmed_breast_cancer", "no": "not_breast_cancer", "unresolved": "uncertain"}

    master_path = VSET / "eligibility_decisions.tsv"
    master = read_tsv(master_path)
    unknown = sorted(set(by_acc) - {m["accession"] for m in master})
    if unknown:
        raise IntakeError("worksheet accessions missing from the master table: " + ", ".join(unknown[:8]))
    for m in master:
        r = by_acc.get(m["accession"])
        if r is None:
            continue
        elig, reason = cell(r, "adjudicated_eligibility"), cell(r, "adjudicated_reason")
        m.update({"final_eligibility": elig,
                  "biological_review": "source_unavailable" if reason == "source_unavailable" else bio[elig],
                  "exclusion_reason": "" if elig == "yes" else reason,
                  "eligibility_evidence": "Adjudicated decision. De-identified review records are released separately.",
                  "reviewer": cell(r, "adjudicator"), "review_date": cell(r, "adjudication_date")})
    write_tsv(master_path, HEADER, master)

    classes = [{"accession": r["accession"], "specimen_class": cell(r, "specimen_class"),
                "assigned_by": "instructor", "assigned_date": cell(r, "adjudication_date"),
                "basis": cell(r, "class_basis")}
               for r in rows if cell(r, "adjudicated_eligibility") == "yes"]
    write_tsv(VSET / "cohort_selection" / "specimen_class.tsv",
              ("accession", "specimen_class", "assigned_by", "assigned_date", "basis"), classes)

    summary = adjudication_summary(rows, key)
    (pdir / "intake" / "adjudication_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    (HERE / "ADJUDICATION_SUMMARY.md").write_text(summary_markdown(summary, args.date) + "\n", encoding="utf-8")

    d = summary["decisions"]
    print(f"Adjudicated accessions: {len(rows)}  yes {d.get('yes', 0)}  no {d.get('no', 0)}  "
          f"unresolved {d.get('unresolved', 0)}")
    print("Specimen classes: " + ", ".join(f"{k} {v}" for k, v in sorted(summary["specimen_classes"].items())))
    print(f"Expert round 1: sent {summary['expert_cases_sent']}, answered {summary['expert_cases_answered']}, "
          f"agreed cases overturned {summary['expert_agreed_cases_overturned']} of {summary['expert_agreed_cases_answered']}")
    print(f"Updated: {master_path.relative_to(REPO)}")
    print(f"Written: {(VSET / 'cohort_selection' / 'specimen_class.tsv').relative_to(REPO)}")
    print(f"Written: {(HERE / 'ADJUDICATION_SUMMARY.md').relative_to(REPO)}")
    print("Next: python comparison/validation_set/cohort_selection/select_independent_cohort.py")
    print("EXPORT OK")
    return 0


def main():
    parser = argparse.ArgumentParser(description="Intake of private eligibility reviews.")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("freeze")
    p.add_argument("--private-dir", required=True)
    p.add_argument("--add-late-files", action="store_true",
                   help="after a freeze, add files that arrived later; frozen files are never replaced")
    p.add_argument("--allow-missing", action="store_true",
                   help="proceed when some files have not arrived; invalid files still stop the intake")
    p.add_argument("--date", default=dt.date.today().isoformat())
    p.set_defaults(func=cmd_freeze)
    p = sub.add_parser("expert-sample")
    p.add_argument("--private-dir", required=True)
    p.set_defaults(func=cmd_expert_sample)
    p = sub.add_parser("export")
    p.add_argument("--private-dir", required=True)
    p.add_argument("--date", default=dt.date.today().isoformat())
    p.set_defaults(func=cmd_export)
    args = parser.parse_args()
    try:
        return args.func(args)
    except IntakeError as exc:
        print("STOPPED: " + str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
