#!/usr/bin/env python3
"""Deterministic selector for the independent evaluation cohort.

This is the committed implementation required by SAMPLING_REQUIREMENTS.md and by
COMPARISON_PROTOCOL.md (AMENDMENT 2026-12-14). It is committed BEFORE any student
eligibility review is returned, so the selection cannot be tuned to the results.

What it does, in order
----------------------
1. Verifies the frozen review queue against FROZEN_INPUTS.sha256.
2. Removes, and records, every accession that may not be sampled:
     - training-exposed accessions (training_exposed_register.tsv),
     - study-family companions (study_family_exclusions.tsv),
     - engine-exposed accessions (present in the bundled seed index, so the
       engine has already produced output for them).
   It stops with an error if any of these files is missing or unreadable.
3. Reads the instructor-adjudicated eligibility decisions and the specimen
   classes, and stops with an error if anything needed is missing.
4. Draws each stratum with a fixed public seed:
     primary_clinical   eligible, human clinical specimens
     primary_model      eligible, experimental models of human disease, including
                        xenografts whose human and host proteins can be distinguished
     animal_model       eligible, animal models (reported separately)
     negative_control   adjudicated as NOT eligible (biologically ineligible)
   Unresolved accessions are never sampled.
5. Writes the cohort, the full reserve order for replacements, and a provenance
   note that contains no student names.

Usage (from the repository root, after adjudication is complete)
---------------------------------------------------------------
    python comparison/validation_set/cohort_selection/select_independent_cohort.py

Standard library only. Python 3.9 or newer.
"""
import argparse
import csv
import datetime as dt
import hashlib
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
VSET = HERE.parent
REPO = VSET.parent.parent

ELIGIBILITY = {"yes", "no", "unresolved"}
CLASSES = {"clinical_specimen", "experimental_model", "xenograft", "xenograft_unseparated", "animal_model"}
# "xenograft" means the human and host contributions to the measured proteome can be distinguished.
# "xenograft_unseparated" means they cannot. It is a valid class, and it is never sampled
# (COMPARISON_PROTOCOL.md, AMENDMENT 2026-12-14B).
XENOGRAFT_OPTIONS = {"primary_model", "animal_model"}
STRATA = ("primary_clinical", "primary_model", "animal_model", "negative_control")


class SelectionError(Exception):
    """Raised when the selection must not proceed."""


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_tsv(path, required):
    path = Path(path)
    if not path.is_file():
        raise SelectionError(f"required file is missing: {path}")
    try:
        with open(path, encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle, delimiter="\t")
            rows = list(reader)
            header = reader.fieldnames or []
    except (OSError, UnicodeError, csv.Error) as exc:
        raise SelectionError(f"cannot read {path}: {exc}")
    missing = [c for c in required if c not in header]
    if missing:
        raise SelectionError(f"{path.name} is missing column(s): {', '.join(missing)}")
    return rows


def no_duplicates(path, rows):
    """A table that lists an accession twice is ambiguous, and a dictionary would keep only the last row."""
    seen, twice = set(), []
    for r in rows:
        acc = r["accession"].strip()
        if acc and acc in seen:
            twice.append(acc)
        seen.add(acc)
    if twice:
        raise SelectionError(f"{path} lists these accessions more than once: " + ", ".join(sorted(set(twice))[:10]))
    return rows


def accessions_in(path):
    return [r["accession"].strip() for r in read_tsv(path, ["accession"]) if r["accession"].strip()]


def seed_accessions(path):
    path = Path(path)
    if not path.is_file():
        raise SelectionError(f"required file is missing: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise SelectionError(f"cannot read {path}: {exc}")
    records = data if isinstance(data, list) else data.get("datasets", [])
    found = {str(r.get("accession", "")).strip() for r in records if isinstance(r, dict)}
    found.discard("")
    if not found:
        raise SelectionError(f"no accessions found in {path}")
    return found


def check_frozen(queue_path, frozen_path, repo_root):
    rel = Path(queue_path).resolve().relative_to(Path(repo_root).resolve()).as_posix()
    expected = None
    for line in Path(frozen_path).read_text(encoding="utf-8").splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[1] == rel:
            expected = parts[0]
    actual = sha256(queue_path)
    if expected is None:
        raise SelectionError(f"{rel} is not listed in {Path(frozen_path).name}")
    if expected != actual:
        raise SelectionError("the review queue does not match its frozen SHA-256")
    return actual


def load_config(path):
    path = Path(path)
    if not path.is_file():
        raise SelectionError(f"required file is missing: {path}")
    cfg = json.loads(path.read_text(encoding="utf-8"))
    for key in ("seed", "targets", "xenograft_stratum", "negative_reasons"):
        if key not in cfg:
            raise SelectionError(f"cohort_strata.json is missing '{key}'")
    for stratum in STRATA:
        if not isinstance(cfg["targets"].get(stratum), int) or cfg["targets"][stratum] < 0:
            raise SelectionError(f"cohort_strata.json needs a whole-number target for '{stratum}'")
    return cfg


def ordered(items, seed, label):
    """Sorted, then shuffled with a seed that is specific to the stratum."""
    items = sorted(items)
    random.Random(f"{seed}:{label}").shuffle(items)
    return items


def select(queue, decisions, classes, excluded, cfg):
    """Pure selection logic. Returns (cohort, reserve, report).

    queue      list of accession strings (the frozen queue)
    decisions  {accession: {"final_eligibility": ..., "exclusion_reason": ...}}
    classes    {accession: specimen_class}
    excluded   {accession: reason} for accessions that may never be sampled
    cfg        parsed cohort_strata.json
    """
    queue_set = set(queue)
    if len(queue_set) != len(queue):
        raise SelectionError("the review queue contains duplicate accessions")

    stray = sorted(a for a in decisions if a not in queue_set)
    if stray:
        raise SelectionError("decisions exist for accessions outside the frozen queue: " + ", ".join(stray[:10]))

    candidates = [a for a in queue if a not in excluded]
    undecided = sorted(a for a in candidates
                       if decisions.get(a, {}).get("final_eligibility", "") not in ELIGIBILITY)
    if undecided:
        raise SelectionError(f"{len(undecided)} candidate accession(s) have no adjudicated yes/no/unresolved "
                             f"decision, for example {', '.join(undecided[:5])}. Finish adjudication first.")

    eligible = [a for a in candidates if decisions[a]["final_eligibility"] == "yes"]
    unclassed = sorted(a for a in eligible if classes.get(a, "") not in CLASSES)
    if unclassed:
        raise SelectionError(f"{len(unclassed)} eligible accession(s) have no valid specimen class, for example "
                             f"{', '.join(unclassed[:5])}. Allowed: {', '.join(sorted(CLASSES))}.")

    xeno = [a for a in eligible if classes[a] == "xenograft"]
    xeno_to = cfg["xenograft_stratum"]
    if xeno and xeno_to not in XENOGRAFT_OPTIONS:
        raise SelectionError(f"{len(xeno)} eligible xenograft accession(s) exist, but 'xenograft_stratum' is "
                             f"'{xeno_to}'. Record the expert decision by dated amendment and set it to one of: "
                             + ", ".join(sorted(XENOGRAFT_OPTIONS)) + ".")

    pools = {s: [] for s in STRATA}
    for a in eligible:
        c = classes[a]
        if c == "clinical_specimen":
            pools["primary_clinical"].append(a)
        elif c == "experimental_model":
            pools["primary_model"].append(a)
        elif c == "animal_model":
            pools["animal_model"].append(a)
        elif c == "xenograft":
            pools[xeno_to].append(a)
        # xenograft_unseparated is eligible but is not placed in any stratum
    pools["negative_control"] = [a for a in candidates if decisions[a]["final_eligibility"] == "no"]

    seed, targets = cfg["seed"], cfg["targets"]
    order = {s: ordered(pools[s], seed, s) for s in ("primary_clinical", "primary_model", "animal_model")}
    cohort, notes = {}, []

    # Human primary strata: draw each target, then fill a shortfall from the other human stratum.
    take = {s: min(targets[s], len(order[s])) for s in ("primary_clinical", "primary_model")}
    for short, other in (("primary_clinical", "primary_model"), ("primary_model", "primary_clinical")):
        gap = targets[short] - take[short]
        if gap > 0:
            extra = min(gap, len(order[other]) - take[other])
            take[other] += extra
            notes.append(f"{short}: {len(order[short])} available for a target of {targets[short]}; "
                         f"{extra} slot(s) filled from {other}, {gap - extra} left unfilled.")
    for s in ("primary_clinical", "primary_model"):
        cohort[s] = order[s][:take[s]]

    cohort["animal_model"] = order["animal_model"][:targets["animal_model"]]
    if len(cohort["animal_model"]) < targets["animal_model"]:
        notes.append(f"animal_model: {len(order['animal_model'])} available for a target of "
                     f"{targets['animal_model']}; all were taken.")

    # Negative controls: split evenly across the configured reasons, then fill from whatever remains.
    reasons = list(cfg["negative_reasons"])
    by_reason = {r: ordered([a for a in pools["negative_control"]
                             if decisions[a].get("exclusion_reason", "") == r], seed, f"negative_control:{r}")
                 for r in reasons}
    n_target = targets["negative_control"]
    share, remainder = divmod(n_target, len(reasons)) if reasons else (0, n_target)
    chosen = []
    for i, r in enumerate(reasons):
        chosen += by_reason[r][:share + (1 if i < remainder else 0)]
    rest = [a for a in ordered(pools["negative_control"], seed, "negative_control") if a not in chosen]
    order["negative_control"] = chosen + rest
    cohort["negative_control"] = order["negative_control"][:n_target]
    if len(cohort["negative_control"]) < n_target:
        notes.append(f"negative_control: {len(pools['negative_control'])} available for a target of "
                     f"{n_target}; all were taken.")

    selected = [a for s in STRATA for a in cohort[s]]
    assert len(selected) == len(set(selected)), "an accession was selected twice"
    assert not set(selected) & set(excluded), "an excluded accession was selected"
    assert all(decisions[a]["final_eligibility"] != "unresolved" for a in selected), "an unresolved accession was selected"

    reserve = {s: [a for a in order[s] if a not in selected] for s in STRATA}
    report = {
        "pools": {s: len(pools[s]) for s in STRATA},
        "selected": {s: len(cohort[s]) for s in STRATA},
        "targets": dict(targets),
        "notes": notes,
        "n_candidates": len(candidates),
        "n_unresolved": sum(1 for a in candidates if decisions[a]["final_eligibility"] == "unresolved"),
        "n_xenograft": len(xeno),
        "n_xenograft_unseparated": sum(1 for a in eligible if classes[a] == "xenograft_unseparated"),
    }
    return cohort, reserve, report


def gather_exclusions(queue, register_path, family_path, seed_path):
    queue_set = set(queue)
    excluded = {}
    for a in accessions_in(register_path):
        if a in queue_set:
            excluded[a] = "training_exposed"
    for a in accessions_in(family_path):
        if a in queue_set:
            excluded.setdefault(a, "study_family")
    for a in seed_accessions(seed_path):
        if a in queue_set:
            excluded.setdefault(a, "engine_exposed_seed")
    return excluded


def main():
    p = argparse.ArgumentParser(description="Select the independent evaluation cohort (deterministic).")
    p.add_argument("--decisions", type=Path, default=VSET / "eligibility_decisions.tsv")
    p.add_argument("--classes", type=Path, default=HERE / "specimen_class.tsv")
    p.add_argument("--config", type=Path, default=HERE / "cohort_strata.json")
    p.add_argument("--out", type=Path, default=HERE / "output")
    p.add_argument("--date", default=dt.date.today().isoformat())
    args = p.parse_args()

    queue_path = VSET / "eligibility_review_queue.tsv"
    try:
        queue_hash = check_frozen(queue_path, VSET / "FROZEN_INPUTS.sha256", REPO)
        queue = accessions_in(queue_path)
        cfg = load_config(args.config)
        excluded = gather_exclusions(queue, VSET / "training_exposed_register.tsv",
                                     VSET / "study_family_exclusions.tsv",
                                     REPO / "data" / "seed" / "seed_datasets.json")
        decisions = {r["accession"].strip(): {"final_eligibility": r["final_eligibility"].strip(),
                                              "exclusion_reason": r["exclusion_reason"].strip()}
                     for r in no_duplicates(args.decisions, read_tsv(
                         args.decisions, ["accession", "final_eligibility", "exclusion_reason"]))
                     if r["accession"].strip()}
        classes = {r["accession"].strip(): r["specimen_class"].strip()
                   for r in no_duplicates(args.classes, read_tsv(args.classes, ["accession", "specimen_class"]))
                   if r["accession"].strip()}
        cohort, reserve, report = select(queue, decisions, classes, excluded, cfg)
    except SelectionError as exc:
        print("STOPPED: " + str(exc), file=sys.stderr)
        return 1

    args.out.mkdir(parents=True, exist_ok=True)
    with open(args.out / "independent_cohort.tsv", "w", encoding="utf-8", newline="") as h:
        h.write("accession\tstratum\tspecimen_class\tfinal_eligibility\tdraw_order\n")
        for s in STRATA:
            for i, a in enumerate(cohort[s], 1):
                h.write(f"{a}\t{s}\t{classes.get(a, '')}\t{decisions[a]['final_eligibility']}\t{i}\n")
    with open(args.out / "reserve_order.tsv", "w", encoding="utf-8", newline="") as h:
        h.write("accession\tstratum\treserve_order\n")
        for s in STRATA:
            for i, a in enumerate(reserve[s], 1):
                h.write(f"{a}\t{s}\t{i}\n")

    by_reason = {}
    for a, why in excluded.items():
        by_reason.setdefault(why, []).append(a)
    lines = ["# Independent cohort selection provenance", "",
             f"Generated on {args.date} by `select_independent_cohort.py`. This note contains no student names.", "",
             "## Inputs", "",
             f"- Frozen queue: {len(queue)} candidates, SHA-256 `{queue_hash}` (verified).",
             f"- Adjudicated decisions: `{args.decisions.name}`, SHA-256 `{sha256(args.decisions)}`.",
             f"- Specimen classes: `{args.classes.name}`, SHA-256 `{sha256(args.classes)}`.",
             f"- Configuration: `{args.config.name}`, SHA-256 `{sha256(args.config)}`, seed {cfg['seed']}, "
             f"xenografts counted in `{cfg['xenograft_stratum']}`.", "",
             "## Accessions removed before sampling", ""]
    for why in ("training_exposed", "study_family", "engine_exposed_seed"):
        accs = sorted(by_reason.get(why, []))
        lines.append(f"- {why} ({len(accs)}): " + (", ".join(accs) if accs else "none") + ".")
    lines += ["", f"Candidates after removal: {report['n_candidates']}. Unresolved and never sampled: "
              f"{report['n_unresolved']}. Eligible xenografts with separable human and host proteins: {report['n_xenograft']}. "
              f"Eligible xenografts without that separation, never sampled: {report['n_xenograft_unseparated']}.", "",
              "## Strata", "", "| Stratum | Available | Target | Selected |", "|---|---:|---:|---:|"]
    for s in STRATA:
        lines.append(f"| {s} | {report['pools'][s]} | {report['targets'][s]} | {report['selected'][s]} |")
    lines += ["", "## Shortfalls and fills", ""]
    lines += [f"- {n}" for n in report["notes"]] or ["- None. Every target was met."]
    lines += ["", "## Replacement rule", "",
              "If a selected accession later proves unusable, it is replaced by the next accession in "
              "`reserve_order.tsv` for the same stratum. Each replacement is recorded as a dated amendment.", ""]
    (args.out / "COHORT_PROVENANCE.md").write_text("\n".join(lines), encoding="utf-8")

    for s in STRATA:
        print(f"{s:18s} available {report['pools'][s]:3d}  target {report['targets'][s]:3d}  selected {report['selected'][s]:3d}")
    for n in report["notes"]:
        print("NOTE: " + n)
    print(f"Removed before sampling: {len(excluded)}")
    print(f"Written to: {args.out}")
    print("COHORT SELECTION OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
