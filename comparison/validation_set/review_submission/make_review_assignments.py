#!/usr/bin/env python3
"""Generate PRIVATE eligibility-review assignment files (instructor use only).

What this script does
---------------------
1. Reads the frozen review queue and checks its SHA-256 against
   FROZEN_INPUTS.sha256, so the assignment is tied to the frozen input.
2. Removes every accession listed in training_exposed_register.tsv and in
   study_family_exclusions.tsv. Reviewers must never be assigned an accession
   whose answer they have already seen in training.
3. Draws a shared set (reviewed by every reviewer) and deals the remaining
   accessions as solo sets, using a fixed public seed. The allocation to
   reviewer IDs (R01, R02, ...) is therefore reproducible by anyone.
4. Keeps the reviewer-ID-to-student mapping PRIVATE. The mapping is created
   once with the operating system's random source (not the public seed) and is
   stored only in the private folder. It is never written inside the repository.
5. Writes the assignment files to the private folder, and writes a public
   provenance note (no names, no accession lists) into the repository.

Usage (from the repository root)
--------------------------------
    python comparison/validation_set/review_submission/make_review_assignments.py \
        --private-dir ../pxenrich_private/eligibility_review

Standard library only. Python 3.9 or newer.
"""
import argparse
import csv
import datetime as dt
import hashlib
import random
import sys
from pathlib import Path

HEADER = ("accession", "biological_review", "final_eligibility",
          "exclusion_reason", "eligibility_evidence", "reviewer", "review_date")

SEED = 20261210
N_SHARED = 14
DUE_DATE = "Friday, January 15, 2027"

# Students with a completed calibration set. Names are already public in the
# repository; only the mapping from reviewer ID to name is private.
DEFAULT_STUDENTS = (
    "andrew-martin", "colson-sipe", "josiah-duvalin",
    "micah-kelley", "nathanael-williams", "oliver-pham",
)

HERE = Path(__file__).resolve().parent            # .../review_submission
VSET = HERE.parent                                # .../validation_set
REPO = VSET.parent.parent                         # repository root
QUEUE = VSET / "eligibility_review_queue.tsv"
REGISTER = VSET / "training_exposed_register.tsv"
FAMILY = VSET / "study_family_exclusions.tsv"
FROZEN = VSET / "FROZEN_INPUTS.sha256"
PROVENANCE = HERE / "ASSIGNMENT_PROVENANCE.md"


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def stop(message):
    print("STOPPED: " + message, file=sys.stderr)
    sys.exit(1)


def read_accessions(path):
    with open(path, encoding="utf-8", newline="") as handle:
        return [row["accession"].strip() for row in csv.DictReader(handle, delimiter="\t")
                if row.get("accession", "").strip()]


def check_frozen_queue():
    actual = sha256(QUEUE)
    rel = QUEUE.relative_to(REPO).as_posix()
    expected = None
    for line in FROZEN.read_text(encoding="utf-8").splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[1] == rel:
            expected = parts[0]
    if expected is None:
        stop(f"{rel} is not listed in FROZEN_INPUTS.sha256")
    if expected != actual:
        stop("the review queue does not match its frozen SHA-256; do not assign from a changed queue")
    return actual


def load_or_create_mapping(private_dir, students):
    """Return {reviewer_id: student}. Created once, privately, then reused."""
    path = private_dir / "reviewer_id_map_private.tsv"
    if path.exists():
        with open(path, encoding="utf-8", newline="") as handle:
            mapping = {r["reviewer_id"]: r["student"] for r in csv.DictReader(handle, delimiter="\t")}
        if sorted(mapping.values()) != sorted(students):
            stop("the existing private mapping lists different students than requested; "
                 "move the old private folder aside before generating a new assignment")
        return mapping, False
    order = list(students)
    random.SystemRandom().shuffle(order)          # private randomness, not the public seed
    mapping = {f"R{i:02d}": student for i, student in enumerate(order, 1)}
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write("reviewer_id\tstudent\n")
        for rid, student in mapping.items():
            handle.write(f"{rid}\t{student}\n")
    return mapping, True


def write_assignment(path, accessions, reviewer_id):
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write("\t".join(HEADER) + "\n")
        for acc in accessions:
            handle.write("\t".join([acc, "", "", "", "", reviewer_id, ""]) + "\n")


def main():
    parser = argparse.ArgumentParser(description="Generate private eligibility-review assignments.")
    parser.add_argument("--private-dir", required=True, type=Path,
                        help="folder OUTSIDE the repository for assignment files and the ID mapping")
    parser.add_argument("--students", nargs="+", default=list(DEFAULT_STUDENTS),
                        help="student folder names (default: the six with completed calibration)")
    parser.add_argument("--date", default=dt.date.today().isoformat(),
                        help="generation date recorded in the provenance note (YYYY-MM-DD)")
    args = parser.parse_args()

    private_dir = args.private_dir.resolve()
    if private_dir == REPO or REPO in private_dir.parents:
        stop("the private folder must be OUTSIDE the repository so that nothing private can be committed")
    out_dir = private_dir / "assignments"
    out_dir.mkdir(parents=True, exist_ok=True)

    queue_hash = check_frozen_queue()
    queue = read_accessions(QUEUE)
    if len(queue) != len(set(queue)):
        stop("the review queue contains duplicate accessions")

    exposed = set(read_accessions(REGISTER))
    family = set(read_accessions(FAMILY))
    removed_exposed = sorted(a for a in queue if a in exposed)
    removed_family = sorted(a for a in queue if a in family and a not in exposed)
    eligible = sorted(a for a in queue if a not in exposed and a not in family)

    students = sorted(set(args.students))
    n = len(students)
    if n < 2:
        stop("at least two reviewers are needed")
    if len(eligible) <= N_SHARED:
        stop("not enough eligible accessions for a shared set and solo sets")

    shuffled = list(eligible)
    random.Random(SEED).shuffle(shuffled)         # public, reproducible allocation
    shared = sorted(shuffled[:N_SHARED])
    solo_pool = shuffled[N_SHARED:]
    reviewer_ids = [f"R{i:02d}" for i in range(1, n + 1)]
    solo = {rid: sorted(solo_pool[i::n]) for i, rid in enumerate(reviewer_ids)}

    # Safety checks before anything is written.
    all_solo = [a for rid in reviewer_ids for a in solo[rid]]
    assert len(all_solo) == len(set(all_solo)), "a solo accession was assigned twice"
    assert not set(all_solo) & set(shared), "an accession is in both the shared and a solo set"
    assert set(all_solo) | set(shared) == set(eligible), "an eligible accession was left unassigned"
    assert not (set(all_solo) | set(shared)) & (exposed | family), "an excluded accession was assigned"

    mapping, created = load_or_create_mapping(private_dir, students)

    hashes = {}
    for rid in reviewer_ids:
        shared_path = out_dir / f"{rid}_shared_assigned.tsv"
        solo_path = out_dir / f"{rid}_solo_assigned.tsv"
        write_assignment(shared_path, shared, rid)
        write_assignment(solo_path, solo[rid], rid)
        hashes[shared_path.name] = sha256(shared_path)
        hashes[solo_path.name] = sha256(solo_path)

    (private_dir / "ASSIGNMENT_SHA256SUMS.txt").write_text(
        "".join(f"{digest}  {name}\n" for name, digest in sorted(hashes.items())), encoding="utf-8")

    lines = [
        "# Eligibility review assignment provenance",
        "",
        f"This note was generated on {args.date} by `make_review_assignments.py`. "
        "It contains no student names and no accession lists.",
        "",
        "## Inputs",
        "",
        f"- Frozen queue: `eligibility_review_queue.tsv`, {len(queue)} candidates, "
        f"SHA-256 `{queue_hash}` (verified against `FROZEN_INPUTS.sha256`).",
        f"- Training-exposed accessions removed before assignment ({len(removed_exposed)}): "
        + (", ".join(removed_exposed) if removed_exposed else "none in the queue") + ".",
        f"- Study-family accessions removed before assignment ({len(removed_family)}): "
        + (", ".join(removed_family) if removed_family else "none in the queue") + ".",
        f"- Accessions assigned: {len(eligible)}.",
        "",
        "## Allocation",
        "",
        f"- Public seed: {SEED}. The eligible accessions are sorted, shuffled with this seed, "
        f"and the first {N_SHARED} form the shared set.",
        f"- Shared set: {N_SHARED} accessions, reviewed independently by all {n} reviewers "
        "(the agreement set).",
        f"- Solo sets: the remaining {len(solo_pool)} accessions, dealt in turn to reviewer IDs "
        f"R01 to R{n:02d}. Each solo accession has one student reviewer, and the instructor "
        "verifies every solo recommendation during adjudication.",
        "- Reviewer IDs are mapped to students by a private random draw that does not use the "
        "public seed. The mapping is held only by the instructor, outside this repository.",
        "",
        "| Reviewer ID | Shared | Solo | Total |",
        "|---|---:|---:|---:|",
    ]
    for rid in reviewer_ids:
        lines.append(f"| {rid} | {len(shared)} | {len(solo[rid])} | {len(shared) + len(solo[rid])} |")
    lines += [
        "",
        "## Commitment hashes of the private assignment files",
        "",
        "These SHA-256 values allow the released, de-identified assignment files to be "
        "verified later against what reviewers actually received.",
        "",
        "| File | SHA-256 |",
        "|---|---|",
    ]
    for name, digest in sorted(hashes.items()):
        lines.append(f"| `{name}` | `{digest}` |")
    lines += [
        "",
        "## Process",
        "",
        f"- Submission deadline: {DUE_DATE}. Submissions are sent privately by email, "
        "as described in `STUDENT_SUBMISSION_INSTRUCTIONS.md`.",
        "- Seven curators were recruited. One did not complete the calibration set and is not "
        "a reviewer in this study, so the review has six reviewers.",
        "- This allocation supersedes the draft in pull request #24, which was closed without "
        "merging because its shared set contained a training-exposed accession and its files "
        "were named by student.",
        "",
    ]
    PROVENANCE.write_text("\n".join(lines), encoding="utf-8")

    print(f"Queue candidates:            {len(queue)}")
    print(f"Removed (training-exposed):  {len(removed_exposed)}  {removed_exposed}")
    print(f"Removed (study family):      {len(removed_family)}  {removed_family}")
    print(f"Assigned:                    {len(eligible)}  (shared {len(shared)}, solo {len(solo_pool)})")
    for rid in reviewer_ids:
        print(f"  {rid}: shared {len(shared)}, solo {len(solo[rid])}")
    print(f"Private files written to:    {out_dir}")
    print(f"Private ID mapping:          {private_dir / 'reviewer_id_map_private.tsv'} "
          f"({'created now' if created else 'already existed, reused'})")
    print(f"Public provenance note:      {PROVENANCE.relative_to(REPO)}")
    print("ASSIGNMENTS OK")


if __name__ == "__main__":
    main()
