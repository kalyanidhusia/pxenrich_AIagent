#!/usr/bin/env python3
"""Full repository records for the DEVELOPMENT accessions, and the engine run on them.

Why this exists
    The bundled seed holds only the title, keywords and species of each dataset. The curators
    read the full repository record. This tool fetches the full public record for every
    development accession, so that the rules can be developed and tested on the text the
    engine will actually see in the evaluation.

Commands
    fetch     Download the public record of every development accession, once, with checksums.
              Needs network access to PRIDE and ProteomeCentral.
    run       Run rule:v0.1 on the saved records and compare it with the seed-only run.
    snapshot  Write the complete output of one rule version on the saved records. A snapshot
              that exists is never replaced; it is the reference that proves a frozen rule
              version still behaves the same.
    compare   Run two rule versions on the saved records and write every difference.
    Only fetch needs the network.

Safety
    Only development accessions are touched. The tool stops if any of them is in the
    eligibility review queue, so no candidate for the independent evaluation is ever fetched
    or run here. Submitter and laboratory contact details are removed before a record is saved.
"""
import argparse
import collections
import csv
import datetime as dt
import glob
import hashlib
import json
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO))

CONTACT_KEYS = ("submitters", "labPIs", "labHeads", "contacts")
FIELDS = ("disease_context", "organism_context", "sample_type", "subtype",
          "er_status", "pr_status", "her2_status", "treatment_context")
ASSERTING = ("asserted", "mixed")
BENCHMARKED = ("disease_context", "organism_context", "sample_type", "subtype", "er_status", "her2_status")
MANIFEST_COLUMNS = ("accession", "repository", "source", "status", "retrieved_utc", "description_chars", "sha256")


class DevEvidenceError(Exception):
    pass


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def seed_index(repo=REPO):
    seed = json.loads((repo / "data" / "seed" / "seed_datasets.json").read_text(encoding="utf-8"))
    return {d["accession"]: d for d in seed["datasets"]}


def development_accessions(repo=REPO):
    """Every accession named in the assignment list or in a student file."""
    found = set(re.findall(r"\bP[XR]D\d{6}\b", (repo / "docs" / "accession_assignments.md").read_text(encoding="utf-8")))
    for path in glob.glob(str(repo / "submissions" / "*" / "*.jsonl")):
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            if line.strip():
                found.add(json.loads(line, strict=False)["accession"])
    return sorted(found)


def guard_against_queue(accessions, repo=REPO):
    with open(repo / "comparison" / "validation_set" / "eligibility_review_queue.tsv", encoding="utf-8") as fh:
        queue = {r["accession"] for r in csv.DictReader(fh, delimiter="\t")}
    clash = sorted(set(accessions) & queue)
    if clash:
        raise DevEvidenceError("these accessions are in the eligibility review queue and must not be touched here: "
                               + ", ".join(clash))


def scrub(record):
    """Remove submitter and laboratory contact details. The rules never read them."""
    return {k: v for k, v in record.items() if k not in CONTACT_KEYS}


def description_of(source, record):
    if source == "pride_v3":
        return str(record.get("projectDescription") or record.get("description") or "")
    text = record.get("summary") or record.get("description") or ""
    return " ".join(str(t) for t in text) if isinstance(text, list) else str(text)


def fetch_one(accession, repository):
    """Returns (source, record). Raises on any failure; nothing is saved for a failed fetch."""
    from pxenrich.ingest import pride, proteomecentral
    if repository == "PRIDE":
        source, record = "pride_v3", pride.get_project(accession)
        got = record.get("accession") if isinstance(record, dict) else None
    else:
        source, record = "proxi_v0.1", proteomecentral.get_dataset_detail(accession)
        got = accession if isinstance(record, dict) else None      # PROXI detail records do not repeat the accession
    if not isinstance(record, dict) or not record:
        raise DevEvidenceError("the repository returned no record")
    if got != accession:
        raise DevEvidenceError(f"the repository returned a record for {got!r}")
    return source, scrub(record)


def write_manifest(out, errors=None):
    seed = seed_index()
    rows = []
    for path in sorted((out / "records").glob("*.json")):
        saved = json.loads(path.read_text(encoding="utf-8"))
        rows.append({"accession": saved["accession"], "repository": saved["repository"], "source": saved["source"],
                     "status": "ok", "retrieved_utc": saved["retrieved_utc"],
                     "description_chars": len(description_of(saved["source"], saved["record"])),
                     "sha256": sha256(path)})
    have = {r["accession"] for r in rows}
    for acc, why in sorted((errors or {}).items()):
        if acc not in have:
            rows.append({"accession": acc, "repository": seed.get(acc, {}).get("repository", ""), "source": "",
                         "status": "failed: " + why, "retrieved_utc": "", "description_chars": "", "sha256": ""})
    with open(out / "FETCH_MANIFEST.tsv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=MANIFEST_COLUMNS, delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: r["accession"]))
    (out / "SHA256SUMS").write_text(
        "".join(f"{r['sha256']}  records/{r['accession']}.json\n" for r in rows if r["sha256"]), encoding="utf-8")
    return rows


def cmd_fetch(args):
    out = Path(args.out)
    accessions = development_accessions()
    guard_against_queue(accessions)
    seed = seed_index()
    (out / "records").mkdir(parents=True, exist_ok=True)
    todo = accessions[:args.limit] if args.limit else accessions
    fetched = kept = 0
    errors = {}
    for i, acc in enumerate(todo, 1):
        target = out / "records" / f"{acc}.json"
        if target.exists():
            kept += 1                                   # a saved record is never replaced
            continue
        repository = seed.get(acc, {}).get("repository", "unknown")
        try:
            source, record = fetch_one(acc, repository)
        except Exception as exc:                        # a failure is recorded and the run continues
            errors[acc] = f"{type(exc).__name__}: {str(exc)[:120]}"
            print(f"[{i:2d}/{len(todo)}] {acc}  FAILED  {errors[acc]}")
        else:
            saved = {"accession": acc, "repository": repository, "source": source,
                     "retrieved_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                     "record": record}
            target.write_text(json.dumps(saved, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
            fetched += 1
            print(f"[{i:2d}/{len(todo)}] {acc}  saved  {repository:8s} description {len(description_of(source, record))} characters")
        time.sleep(args.sleep)
    rows = write_manifest(out, errors)
    ok = [r for r in rows if r["status"] == "ok"]
    empty = [r["accession"] for r in ok if not r["description_chars"]]
    print(f"\nDevelopment accessions: {len(accessions)}. Saved now: {fetched}. Already saved: {kept}. Failed: {len(errors)}.")
    print(f"Records on disk: {len(ok)} of {len(accessions)}. Records with an empty description: {len(empty)}.")
    print(f"Manifest: {out / 'FETCH_MANIFEST.tsv'}")
    print("FETCH COMPLETE" if len(ok) == len(accessions) else "FETCH DONE, BUT INCOMPLETE: run the same command again later")
    return 0


# ---------------------------------------------------------------------- run

def record_from_seed(d):
    from pxenrich.models import DatasetRecord
    detail = d.get("detail") or {}
    return DatasetRecord(accession=d["accession"], title=d["title"], repository=d.get("repository", "unknown"),
                         species=d.get("species"), instrument=d.get("instrument"),
                         announce_date=d.get("announce_date"), keywords=d.get("keywords"),
                         description=detail.get("description"), source="seed_snapshot")


def record_from_saved(saved, seed_row):
    """Build the engine input exactly as the ingest code does for a live record."""
    from pxenrich.ingest import pride, proteomecentral
    if saved["source"] == "pride_v3":
        return pride.normalize_project(saved["record"], saved["retrieved_utc"])
    return proteomecentral.merge_detail(record_from_seed(seed_row), saved["record"])


def label(assertion):
    state = assertion.status.value
    value = (assertion.value or "") if state in ASSERTING else ""
    return state, value


def kind_of_change(seed_label, full_label):
    (s_state, s_value), (f_state, f_value) = seed_label, full_label
    s_on, f_on = s_state in ASSERTING, f_state in ASSERTING
    if seed_label == full_label:
        return "same"
    if not s_on and f_on:
        return "newly_asserted"
    if s_on and not f_on:
        return "withdrawn"
    if s_on and f_on:
        return "value_changed" if s_value != f_value else "state_changed"
    return "state_changed"


def curator_values(repo=REPO):
    """Per (accession, field): how many curators recorded a value. Counts only; no label leaves this function."""
    held = collections.Counter()
    for path in glob.glob(str(repo / "submissions" / "*" / "*.jsonl")):
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line, strict=False)
                if r.get("expected_status") in ASSERTING:
                    held[r["accession"], r["field"]] += 1
    return held


def curator_label_counts(repo=REPO):
    """Per (accession, field): (labels that hold a value, all labels). Counts only."""
    held, total = collections.Counter(), collections.Counter()
    for path in glob.glob(str(repo / "submissions" / "*" / "*.jsonl")):
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line, strict=False)
                if str(r.get("expected_status") or "").strip():
                    total[r["accession"], r["field"]] += 1
                    held[r["accession"], r["field"]] += r.get("expected_status") in ASSERTING
    return held, total


def verified_records(out):
    """Saved records in accession order, each checked against its recorded checksum."""
    paths = sorted((out / "records").glob("*.json"))
    if not paths:
        raise DevEvidenceError(f"no saved records in {out / 'records'}; run the fetch command first")
    sums = out / "SHA256SUMS"
    recorded = dict(reversed(line.split(None, 1)) for line in sums.read_text(encoding="utf-8").splitlines() if line.strip())
    seed = seed_index()
    for path in paths:
        if recorded.get(f"records/{path.name}") != sha256(path):
            raise DevEvidenceError(f"{path.name} does not match its recorded checksum")
        saved = json.loads(path.read_text(encoding="utf-8"))
        guard_against_queue([saved["accession"]])
        yield saved, record_from_saved(saved, seed[saved["accession"]])


def assertion_row(assertion):
    """Every field of one assertion, as plain values."""
    return {"accession": assertion.dataset_accession, "field": assertion.field,
            "state": assertion.status.value, "value": assertion.value or "",
            "scope": assertion.scope.value, "confidence": assertion.confidence,
            "source_type": getattr(assertion.source_type, "value", "") or "",
            "source_url": assertion.source_url or "", "evidence_text": assertion.evidence_text or "",
            "note": assertion.note or "", "extracted_by": assertion.extracted_by}


def output_rows(version, out):
    from pxenrich import rules
    extract = rules.extractor(version)
    return [assertion_row(a) for _, rec in verified_records(out) for a in extract(rec)]


def snapshot_name(version):
    return version.replace(":", "_") + "_snapshot.jsonl"


def cmd_snapshot(args):
    out = Path(args.out)
    target = out / snapshot_name(args.rules)
    rows = output_rows(args.rules, out)
    text = "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows)
    if target.exists():
        if target.read_text(encoding="utf-8") == text:
            print(f"SNAPSHOT VERIFIED: {target.name} matches the current output of {args.rules} ({len(rows)} rows)")
            return 0
        raise DevEvidenceError(f"{target.name} exists and differs from the current output of {args.rules}. "
                               "A snapshot is never replaced. If the saved records changed, that is the cause; "
                               "if the rule file changed, a frozen version was edited.")
    target.write_text(text, encoding="utf-8")
    print(f"SNAPSHOT WRITTEN: {target.name}, {len(rows)} rows, "
          f"{sum(r['state'] in ASSERTING for r in rows)} asserted or mixed")
    return 0


def cmd_compare(args):
    from pxenrich import rules
    out = Path(args.out)
    old_x, new_x = rules.extractor(args.old), rules.extractor(args.new)
    rows = []
    for saved, rec in verified_records(out):
        old = {a.field: a for a in old_x(rec)}
        new = {a.field: a for a in new_x(rec)}
        for field in FIELDS:
            o, n = old[field], new[field]
            change = kind_of_change(label(o), label(n))
            if change == "same" and (o.status, o.scope) != (n.status, n.scope):
                change = "state_changed"
            rows.append({"accession": saved["accession"], "repository": saved["repository"], "field": field,
                         "old_version": args.old, "old_state": o.status.value, "old_value": o.value or "",
                         "old_scope": o.scope.value, "new_version": args.new, "new_state": n.status.value,
                         "new_value": n.value or "", "new_scope": n.scope.value, "change": change,
                         "new_note": n.note or ""})
    name = f"{args.old.replace(':', '_')}_vs_{args.new.replace(':', '_')}.tsv"
    with open(out / name, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

    print(f"{args.old} against {args.new} on {len(rows) // len(FIELDS)} saved records.")
    print(f"\n{'field':18s} {'old asserts':>11s} {'new asserts':>11s} {'new':>5s} {'changed':>8s} {'withdrawn':>10s} {'state only':>11s}")
    for field in FIELDS:
        sub = [r for r in rows if r["field"] == field]
        c = collections.Counter(r["change"] for r in sub)
        print(f"{field:18s} {sum(r['old_state'] in ASSERTING for r in sub):11d} "
              f"{sum(r['new_state'] in ASSERTING for r in sub):11d} {c['newly_asserted']:5d} "
              f"{c['value_changed']:8d} {c['withdrawn']:10d} {c['state_changed']:11d}")
    changed = [r for r in rows if r["change"] != "same"]
    print(f"\nRows that differ: {len(changed)} of {len(rows)}")
    for r in changed:
        print(f"  {r['accession']} {r['field']:17s} {r['old_state']}:{r['old_value'] or '-'}  ->  {r['new_state']}:{r['new_value'] or '-'}")

    held, total = curator_label_counts()
    by_key = {(r["accession"], r["field"]): r for r in rows}
    pairs = [k for k in total if k in by_key and k[1] in BENCHMARKED]
    if pairs:
        print(f"\nAgainst the curator labels, {len(pairs)} accession and field pairs, benchmarked fields only.")
        print("A pair counts as holding a value when at least half of its curator labels do.")
        print(f"{'':28s} {'curators hold a value':>22s} {'curators hold none':>19s}")
        for which in ("old", "new"):
            cells = collections.Counter()
            for k in pairs:
                engine = by_key[k][f"{which}_state"] in ASSERTING
                cells[engine, held[k] * 2 >= total[k]] += 1
            version = args.old if which == "old" else args.new
            print(f"{version + ' asserts':28s} {cells[True, True]:22d} {cells[True, False]:19d}")
            print(f"{version + ' silent':28s} {cells[False, True]:22d} {cells[False, False]:19d}")
        print("These counts compare states only. They are not accuracy, because the labels are not adjudicated.")
    print(f"\nWritten: {out / name}")
    print("COMPARE OK")
    return 0


def cmd_run(args):
    from pxenrich.extraction import RULE_VERSION, extract_assertions
    out = Path(args.out)
    seed = seed_index()
    paths = sorted((out / "records").glob("*.json"))
    if not paths:
        raise DevEvidenceError(f"no saved records in {out / 'records'}; run the fetch command first")
    sums = out / "SHA256SUMS"
    recorded = dict(reversed(line.split(None, 1)) for line in sums.read_text(encoding="utf-8").splitlines() if line.strip())
    rows = []
    for path in paths:
        if recorded.get(f"records/{path.name}") != sha256(path):
            raise DevEvidenceError(f"{path.name} does not match its recorded checksum")
        saved = json.loads(path.read_text(encoding="utf-8"))
        acc = saved["accession"]
        guard_against_queue([acc])
        full_rec = record_from_saved(saved, seed[acc])
        seed_out = {a.field: a for a in extract_assertions(record_from_seed(seed[acc]))}
        full_out = {a.field: a for a in extract_assertions(full_rec)}
        for field in FIELDS:
            s, f = label(seed_out[field]), label(full_out[field])
            rows.append({"accession": acc, "repository": saved["repository"], "field": field,
                         "rule_version": RULE_VERSION, "seed_state": s[0], "seed_value": s[1],
                         "full_state": f[0], "full_value": f[1], "full_scope": full_out[field].scope.value,
                         "full_source_type": getattr(full_out[field].source_type, "value", "") or "",
                         "change": kind_of_change(s, f), "description_chars": len(full_rec.description or "")})
    with open(out / "engine_fulltext_vs_seed.tsv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

    n_acc = len(paths)
    print(f"Rule version {RULE_VERSION}. Records: {n_acc}. With a description: "
          f"{len({r['accession'] for r in rows if r['description_chars']})}.")
    print(f"\n{'field':18s} {'seed asserts':>12s} {'full asserts':>12s} {'new':>5s} {'changed':>8s} {'withdrawn':>10s}")
    for field in FIELDS:
        sub = [r for r in rows if r["field"] == field]
        c = collections.Counter(r["change"] for r in sub)
        print(f"{field:18s} {sum(r['seed_state'] in ASSERTING for r in sub):12d} "
              f"{sum(r['full_state'] in ASSERTING for r in sub):12d} {c['newly_asserted']:5d} "
              f"{c['value_changed']:8d} {c['withdrawn']:10d}")

    held = curator_values()
    by_key = {(r["accession"], r["field"]): r for r in rows}
    pairs = [k for k in held if k in by_key]
    if pairs:
        silent_seed = sum(by_key[k]["seed_state"] not in ASSERTING for k in pairs)
        silent_full = sum(by_key[k]["full_state"] not in ASSERTING for k in pairs)
        print(f"\nAccession and field pairs where at least one curator recorded a value: {len(pairs)}")
        print(f"  engine silent with the seed text only:   {silent_seed}")
        print(f"  engine silent with the full record:      {silent_full}")
        print("  These counts compare states only. They are not accuracy, because the labels are not adjudicated.")
    print(f"\nWritten: {out / 'engine_fulltext_vs_seed.tsv'}")
    print("RUN OK")
    return 0


def main():
    parser = argparse.ArgumentParser(description="Full records for development accessions, and the engine run on them.")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("fetch")
    p.add_argument("--out", default=str(HERE))
    p.add_argument("--sleep", type=float, default=1.0, help="seconds to wait between requests")
    p.add_argument("--limit", type=int, default=0, help="fetch only the first N accessions, for a trial")
    p.set_defaults(func=cmd_fetch)
    p = sub.add_parser("run")
    p.add_argument("--out", default=str(HERE))
    p.set_defaults(func=cmd_run)
    p = sub.add_parser("snapshot")
    p.add_argument("--out", default=str(HERE))
    p.add_argument("--rules", default="rule:v0.1", help="rule version to record")
    p.set_defaults(func=cmd_snapshot)
    p = sub.add_parser("compare")
    p.add_argument("--out", default=str(HERE))
    p.add_argument("--old", default="rule:v0.1")
    p.add_argument("--new", default="rule:v0.2")
    p.set_defaults(func=cmd_compare)
    args = parser.parse_args()
    try:
        return args.func(args)
    except DevEvidenceError as exc:
        print("STOPPED: " + str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
