#!/usr/bin/env python3
"""Strict scorer for biological metadata claims against reference labels.

It implements sections 8 to 13 of comparison/sdrf_tools/COMPARISON_PROTOCOL.md and the
five scoring decisions recorded in REFERENCE_LABEL_FORMAT.md. It knows nothing about any
particular system: every system is scored from the same normalized output table.

    python strict_scorer.py validate --reference REF.tsv
    python strict_scorer.py score --reference REF.tsv --system OUT.tsv --out RESULT_DIR
    python strict_scorer.py from-pxenrich --rows ROWS.jsonl --system-name NAME --reference REF.tsv --out OUT.tsv

The scorer fails closed. It stops, and lists every problem, when a value is outside the
controlled vocabulary, when a reference label is incomplete, when a system has no row
for a field that the reference covers, or when a label is not yet confirmed. The option
--draft allows unconfirmed labels and stamps every output as a draft.

Only the Python standard library is used.
"""
import argparse
import collections
import csv
import hashlib
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REFERENCE_COLUMNS = ("accession", "field", "entity", "scope", "ref_state", "ref_value", "basis",
                     "evidence_quote", "source_step", "source_url", "reviewer", "date")
OPTIONAL_REFERENCE_COLUMNS = ("also_supported", "review_status")
SYSTEM_COLUMNS = ("system", "accession", "field", "state", "value", "scope")
OPTIONAL_SYSTEM_COLUMNS = ("entity",)
BAD = ("unsupported_value", "wrong_scope")
GOOD = ("supported", "supported_coarser")
UNSPECIFIED = "<mixed, no values listed>"


class ScoringError(Exception):
    """One message per problem; the scorer reports all of them and stops."""

    def __init__(self, problems):
        self.problems = list(problems)
        super().__init__(f"{len(self.problems)} problem(s)")


def load_vocabulary(path=None):
    return json.loads(Path(path or HERE / "vocabulary.json").read_text(encoding="utf-8"))


def read_table(path, required, optional=()):
    with open(path, encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh, delimiter="\t")
        header = tuple(reader.fieldnames or ())
        missing = [c for c in required if c not in header]
        extra = [c for c in header if c not in required and c not in optional]
        if missing or extra:
            raise ScoringError([f"{Path(path).name}: missing columns {missing}, unexpected columns {extra}"])
        return [{k: (v or "").strip() for k, v in row.items()} for row in reader]


def split_values(text):
    return [v.strip() for v in text.split("|") if v.strip()]


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# ------------------------------------------------------------------ reference labels

def load_reference(path, vocab, draft=False):
    """Validate the reference labels and return {(accession, field): reference dict}.

    A reference dict has: values = [{value, accept, part, basis, entity}], whole (True
    when the listed values describe the whole deposit), state (the state of the label
    when it holds no value), status (confirmed, proposed or held). `accept` is the value
    together with the values in also_supported: a claim of any of them is supported.
    """
    rows = read_table(path, REFERENCE_COLUMNS, OPTIONAL_REFERENCE_COLUMNS)
    problems, grouped = [], collections.defaultdict(list)
    for n, r in enumerate(rows, 2):
        where = f"line {n} ({r['accession']} {r['field']})"
        if r["field"] not in vocab["scored_fields"]:
            problems.append(f"{where}: field is not a scored field")
            continue
        if r["ref_state"] not in vocab["states"]:
            problems.append(f"{where}: ref_state '{r['ref_state']}' is not a state")
            continue
        values = split_values(r["ref_value"])
        allowed = vocab["values"][r["field"]]
        for v in values:
            if v not in allowed:
                problems.append(f"{where}: value '{v}' is not in the vocabulary of {r['field']}")
        if len(set(values)) != len(values):
            problems.append(f"{where}: a value is listed twice")
        if r["ref_state"] == "asserted" and len(values) != 1:
            problems.append(f"{where}: asserted needs exactly one value")
        if r["ref_state"] == "mixed" and len(values) < 2:
            problems.append(f"{where}: mixed needs every value listed, at least two (decision 5)")
        if r["ref_state"] not in vocab["value_states"] and values:
            problems.append(f"{where}: state {r['ref_state']} cannot carry a value")
        also = split_values(r.get("also_supported", ""))
        if also and (r["field"] not in vocab["also_supported_fields"] or r["ref_state"] != "asserted"):
            problems.append(f"{where}: also_supported is only for an asserted label of {vocab['also_supported_fields']}")
        for v in also:
            if v not in allowed:
                problems.append(f"{where}: also_supported value '{v}' is not in the vocabulary of {r['field']}")
            if v in values:
                problems.append(f"{where}: also_supported repeats the value of the label")
        if r["scope"] not in vocab["scopes"]:
            problems.append(f"{where}: scope '{r['scope']}' is not one of {vocab['scopes']}")
        if r["scope"] != "dataset" and not r["entity"]:
            problems.append(f"{where}: a label for part of the deposit must name the entity")
        if r["ref_state"] == "mixed" and r["scope"] != "dataset":
            problems.append(f"{where}: mixed describes the whole deposit, so its scope is dataset")
        if r["basis"] not in vocab["basis"]:
            problems.append(f"{where}: basis '{r['basis']}' is not one of {vocab['basis']}")
        holds_value = r["ref_state"] in vocab["value_states"]
        if r["field"] in vocab["receptor_fields"] and holds_value and r["basis"] == "not_applicable":
            problems.append(f"{where}: a receptor value needs the basis assay, stated or inferred_tn")
        if (r["field"] not in vocab["receptor_fields"] or not holds_value) and r["basis"] != "not_applicable":
            problems.append(f"{where}: basis must be not_applicable here")
        status = r.get("review_status") or "confirmed"
        if status not in vocab["review_status"]:
            problems.append(f"{where}: review_status '{status}' is not one of {vocab['review_status']}")
        if status != "confirmed" and not draft:
            problems.append(f"{where}: the label is '{status}', not confirmed. Use --draft to score anyway.")
        if not draft:
            if r["ref_state"] in vocab["value_states"] + ["abstained", "conflicting"] and not r["evidence_quote"]:
                problems.append(f"{where}: an evidence quote is required for the state {r['ref_state']}")
            if r["source_step"] not in ("1", "2", "3", "4", "5"):
                problems.append(f"{where}: source_step must be 1 to 5")
            if not r["reviewer"] or not r["date"]:
                problems.append(f"{where}: reviewer and date are required")
        grouped[r["accession"], r["field"]].append(r)

    reference = {}
    for (acc, field), group in grouped.items():
        where = f"{acc} {field}"
        whole_rows = [r for r in group if r["scope"] == "dataset"]
        part_rows = [r for r in group if r["scope"] != "dataset"]
        if whole_rows and part_rows:
            problems.append(f"{where}: a label for the whole deposit cannot be combined with labels for parts")
        if len(whole_rows) > 1:
            problems.append(f"{where}: more than one label for the whole deposit")
        entities = [r["entity"] for r in part_rows]
        if len(set(entities)) != len(entities):
            problems.append(f"{where}: the same entity is labelled twice")
        values = []
        for r in group:
            part = r["scope"] != "dataset" or r["ref_state"] == "mixed"
            for v in split_values(r["ref_value"]):
                values.append({"value": v, "part": part, "basis": r["basis"], "entity": r["entity"],
                               "accept": {v} | set(split_values(r.get("also_supported", "")))})
        statuses = {r.get("review_status") or "confirmed" for r in group}
        reference[acc, field] = {
            "values": values,
            "whole": bool(whole_rows) and whole_rows[0]["ref_state"] in vocab["value_states"],
            "state": (group[0]["ref_state"] if not values else "asserted_for_part" if part_rows
                      else "mixed" if len(values) > 1 else "asserted"),
            "status": "confirmed" if statuses == {"confirmed"} else sorted(statuses - {"confirmed"})[-1],
        }
    accessions = sorted({acc for acc, _ in reference})
    for acc in accessions:
        for field in vocab["scored_fields"]:
            if (acc, field) not in reference:
                problems.append(f"{acc} {field}: no reference label. Every scored field needs one, even when it is unknown.")
    if problems:
        raise ScoringError(problems)
    return reference, accessions


# --------------------------------------------------------------------- system output

def load_system(path, vocab, reference, accessions):
    """Validate the normalized output of one or more systems. Returns {system: {(acc, field): [rows]}}."""
    rows = read_table(path, SYSTEM_COLUMNS, OPTIONAL_SYSTEM_COLUMNS)
    problems, systems = [], collections.defaultdict(lambda: collections.defaultdict(list))
    known_states = vocab["states"] + vocab["missing_output_states"]
    for n, r in enumerate(rows, 2):
        where = f"line {n} ({r['system']} {r['accession']} {r['field']})"
        if not r["system"]:
            problems.append(f"{where}: the system name is empty")
        if r["accession"] not in accessions:
            problems.append(f"{where}: the accession has no reference labels")
            continue
        if r["field"] not in vocab["scored_fields"]:
            problems.append(f"{where}: field is not a scored field")
            continue
        if r["state"] not in known_states:
            problems.append(f"{where}: state '{r['state']}' is not a state or a missing-output category")
        values = split_values(r["value"])
        for v in values:
            if v not in vocab["values"][r["field"]]:
                problems.append(f"{where}: value '{v}' is not in the vocabulary of {r['field']}")
        if r["state"] not in vocab["value_states"] and values:
            problems.append(f"{where}: state {r['state']} cannot carry a value")
        if r["state"] == "asserted" and not values:
            problems.append(f"{where}: asserted without a value")
        if r["state"] in vocab["value_states"] and r["scope"] not in vocab["scopes"] + vocab["non_assertion_scopes"]:
            problems.append(f"{where}: scope '{r['scope']}' is not a scope")
        systems[r["system"]][r["accession"], r["field"]].append(r)
    for name, table in systems.items():
        for acc in accessions:
            for field in vocab["scored_fields"]:
                if (acc, field) not in table:
                    problems.append(f"{name} {acc} {field}: no output row. A missing output must be written as an "
                                    "explicit row with a missing-output category such as not_produced.")
    if problems:
        raise ScoringError(problems)
    return systems


# --------------------------------------------------------------------------- scoring

def system_claims(rows, vocab):
    """Evaluable claims of one system for one accession and field (protocol section 9).

    Returns (claims, missing_reason). A claim is {value, whole}. `whole` is True when one
    value is asserted for the whole deposit. A mixed output, or an asserted output with
    several values (decision 3), says that each value holds for part of the deposit.
    """
    claims, missing = [], None
    for r in rows:
        if r["state"] in vocab["missing_output_states"]:
            missing = r["state"]
            continue
        if r["state"] not in vocab["value_states"] or r["scope"] in vocab["non_assertion_scopes"]:
            continue
        values = split_values(r["value"])
        if not values:
            claims.append({"value": UNSPECIFIED, "whole": False})
            continue
        several = len(values) > 1 or r["state"] == "mixed"
        for v in values:
            claims.append({"value": v, "whole": r["scope"] == "dataset" and not several})
    return claims, missing


def judge_claim(claim, ref, coarser):
    """Category of one system claim, and the reference values it matches."""
    ref_values = [x["value"] for x in ref["values"]]
    if claim["value"] == UNSPECIFIED:
        return ("supported" if len(set(ref_values)) > 1 else "unsupported_value"), []
    children = set(coarser.get(claim["value"], ()))
    matched = [x for x in ref["values"] if claim["value"] in x["accept"] or x["accept"] & children]
    if not matched:
        return "unsupported_value", []
    if claim["whole"]:
        covers_everything = ref["whole"] and len(matched) == len(ref["values"])
        if not covers_everything:
            return "wrong_scope", []
    exact = all(claim["value"] in x["accept"] for x in matched)
    return ("supported" if exact else "supported_coarser"), matched


def score_field(rows, ref, vocab, field):
    coarser = vocab["coarser"].get(field, {})
    claims, missing = system_claims(rows, vocab)
    judged, recovered = [], set()
    for c in claims:
        category, matched = judge_claim(c, ref, coarser)
        judged.append({"value": c["value"], "whole": c["whole"], "category": category,
                       "basis": "|".join(sorted({m["basis"] for m in matched})) or ""})
        recovered.update(m["value"] for m in matched)
    ref_values = [x["value"] for x in ref["values"]]
    categories = [j["category"] for j in judged]
    if not judged:
        if missing:
            rollup = "missing_output"
        else:
            rollup = "missed" if ref_values else "correct_non_assertion"
    elif "unsupported_value" in categories:
        rollup = "unsupported_value"
    elif "wrong_scope" in categories:
        rollup = "wrong_scope"
    elif "supported_coarser" in categories:
        rollup = "supported_coarser"
    else:
        rollup = "supported"
    return {"claims": judged, "rollup": rollup, "missing_reason": missing or "",
            "ref_values": ref_values, "ref_recovered": sorted(recovered),
            "ref_missed": sorted(set(ref_values) - recovered)}


def score_system(table, reference, accessions, vocab):
    return {(acc, field): score_field(table[acc, field], reference[acc, field], vocab, field)
            for acc in accessions for field in vocab["scored_fields"]}


def tally(scored, keys):
    """Exact counts over a set of (accession, field) keys."""
    t = collections.Counter()
    for k in keys:
        s = scored[k]
        t["fields"] += 1
        t["field_" + s["rollup"]] += 1
        t["fields_with_assertion"] += bool(s["claims"])
        t["fields_bad"] += s["rollup"] in BAD
        t["fields_good"] += s["rollup"] in GOOD
        for c in s["claims"]:
            t["claims"] += 1
            t["claim_" + c["category"]] += 1
            t["claims_bad"] += c["category"] in BAD
        t["ref_values"] += len(set(s["ref_values"]))
        t["ref_recovered"] += len(s["ref_recovered"])
    return t


def rate(numerator, denominator):
    return None if not denominator else numerator / denominator


def summarize(t):
    return {
        "primary_unsupported_or_wrong_scope_rate": rate(t["claims_bad"], t["claims"]),
        "primary_numerator": t["claims_bad"], "primary_denominator": t["claims"],
        "claims_supported": t["claim_supported"], "claims_supported_coarser": t["claim_supported_coarser"],
        "claims_wrong_scope": t["claim_wrong_scope"], "claims_unsupported_value": t["claim_unsupported_value"],
        "supported_claim_recall": rate(t["ref_recovered"], t["ref_values"]),
        "recall_numerator": t["ref_recovered"], "recall_denominator": t["ref_values"],
        "fields": t["fields"], "fields_with_assertion": t["fields_with_assertion"],
        "assertion_coverage": rate(t["fields_with_assertion"], t["fields"]),
        "supported_field_coverage": rate(t["fields_good"], t["fields"]),
        "field_level_bad_rate": rate(t["fields_bad"], t["fields_with_assertion"]),
        "field_rollup": {k[6:]: v for k, v in sorted(t.items()) if k.startswith("field_")},
    }


def negative_control_result(scored, accessions, vocab):
    """Protocol amendment 2026-12-14, item 4: accessions for which the system asserts breast cancer
    as the disease, or asserts any subtype or receptor status."""
    hits = []
    for acc in accessions:
        disease = any(c["value"] == "breast_cancer" for c in scored[acc, "disease_context"]["claims"])
        other = any(scored[acc, f]["claims"] for f in ["subtype"] + vocab["receptor_fields"])
        if disease or other:
            hits.append(acc)
    return {"accessions": len(accessions), "with_breast_cancer_assertion": len(hits),
            "proportion": rate(len(hits), len(accessions)), "which": hits}


def bootstrap(scored_by_system, accessions, fields, resamples, seed):
    """Cluster bootstrap by accession: percentile 95% intervals for the primary rate of each
    system and for every paired difference. Resamples with an empty denominator are dropped
    and counted."""
    rng = random.Random(seed)
    per = {name: {acc: tally(scored, [(acc, f) for f in fields]) for acc in accessions}
           for name, scored in scored_by_system.items()}
    names = sorted(per)
    draws, dropped = {n: [] for n in names}, {n: 0 for n in names}
    diffs = {(a, b): [] for i, a in enumerate(names) for b in names[i + 1:]}
    for _ in range(resamples):
        sample = [accessions[rng.randrange(len(accessions))] for _ in accessions]
        current = {}
        for n in names:
            bad = sum(per[n][a]["claims_bad"] for a in sample)
            total = sum(per[n][a]["claims"] for a in sample)
            if total:
                current[n] = bad / total
                draws[n].append(current[n])
            else:
                dropped[n] += 1
        for a, b in diffs:
            if a in current and b in current:
                diffs[a, b].append(current[a] - current[b])

    def interval(xs):
        if len(xs) < 2:
            return None
        xs = sorted(xs)
        return [xs[int(0.025 * (len(xs) - 1))], xs[int(round(0.975 * (len(xs) - 1)))]]

    return {"method": "cluster bootstrap by accession, percentile interval", "resamples": resamples, "seed": seed,
            "accessions": len(accessions),
            "primary_rate_95": {n: interval(draws[n]) for n in names},
            "dropped_empty_resamples": dropped,
            "paired_difference_95": {f"{a} minus {b}": interval(v) for (a, b), v in diffs.items()}}


# ---------------------------------------------------------------------------- output

def load_strata(path, accessions):
    if not path:
        return {}
    rows = read_table(path, ("accession", "stratum"))
    strata = {r["accession"]: r["stratum"] for r in rows}
    missing = [a for a in accessions if a not in strata]
    if missing:
        raise ScoringError([f"no stratum for {a}" for a in missing])
    return strata


def run_scoring(reference_path, system_path, out_dir, strata_path=None, draft=False,
                resamples=10000, seed=20270115, vocabulary_path=None):
    vocab = load_vocabulary(vocabulary_path)
    reference, accessions = load_reference(reference_path, vocab, draft)
    systems = load_system(system_path, vocab, reference, accessions)
    strata = load_strata(strata_path, accessions)
    fields = vocab["scored_fields"]
    scored = {name: score_system(table, reference, accessions, vocab) for name, table in systems.items()}

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    stamp = "DRAFT: reference labels are not all confirmed" if draft else "final"
    with open(out / "fields.tsv", "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(["status", "system", "accession", "stratum", "field", "category", "missing_reason",
                    "system_claims", "reference_state", "reference_values", "reference_values_missed", "label_status"])
        for name in sorted(scored):
            for acc in accessions:
                for f in fields:
                    s, ref = scored[name][acc, f], reference[acc, f]
                    shown = "|".join(f"{c['value']}{'' if c['whole'] else ' (part)'}={c['category']}" for c in s["claims"])
                    w.writerow([stamp, name, acc, strata.get(acc, ""), f, s["rollup"], s["missing_reason"], shown,
                                ref["state"], "|".join(s["ref_values"]), "|".join(s["ref_missed"]), ref["status"]])
    with open(out / "claims.tsv", "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(["status", "system", "accession", "stratum", "field", "claimed_value", "claimed_for",
                    "category", "reference_basis"])
        for name in sorted(scored):
            for acc in accessions:
                for f in fields:
                    for c in scored[name][acc, f]["claims"]:
                        w.writerow([stamp, name, acc, strata.get(acc, ""), f, c["value"],
                                    "whole deposit" if c["whole"] else "part of the deposit", c["category"], c["basis"]])

    summary = {"status": stamp, "reference": {"file": Path(reference_path).name, "sha256": sha256(reference_path),
                                              "accessions": len(accessions)},
               "system_output": {"file": Path(system_path).name, "sha256": sha256(system_path)},
               "vocabulary_sha256": sha256(vocabulary_path or HERE / "vocabulary.json"), "systems": {}}
    all_keys = [(a, f) for a in accessions for f in fields]
    for name in sorted(scored):
        entry = {"overall": summarize(tally(scored[name], all_keys)),
                 "by_field": {f: summarize(tally(scored[name], [(a, f) for a in accessions])) for f in fields}}
        basis = collections.Counter()
        for k in all_keys:
            for c in scored[name][k]["claims"]:
                if c["category"] in GOOD and k[1] in vocab["receptor_fields"]:
                    basis[c["basis"] or "not_recorded"] += 1
        entry["supported_receptor_claims_by_basis"] = dict(basis)
        entry["missing_output"] = dict(collections.Counter(
            scored[name][k]["missing_reason"] for k in all_keys if scored[name][k]["missing_reason"]))
        if strata:
            entry["by_stratum"] = {}
            for stratum in sorted(set(strata.values())):
                accs = [a for a in accessions if strata[a] == stratum]
                entry["by_stratum"][stratum] = summarize(tally(scored[name], [(a, f) for a in accs for f in fields]))
                if stratum == "negative_control":
                    entry["negative_control_result"] = negative_control_result(scored[name], accs, vocab)
        summary["systems"][name] = entry
    summary["uncertainty"] = bootstrap(scored, accessions, fields, resamples, seed)
    (out / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return summary, scored


def print_summary(summary):
    print(f"Status: {summary['status']}")
    print(f"Reference: {summary['reference']['accessions']} accessions, sha256 {summary['reference']['sha256'][:12]}")
    for name, entry in summary["systems"].items():
        o = entry["overall"]
        interval = summary["uncertainty"]["primary_rate_95"].get(name)
        shown = "not available" if o["primary_unsupported_or_wrong_scope_rate"] is None else \
            f"{o['primary_unsupported_or_wrong_scope_rate']:.3f}"
        print(f"\n{name}")
        print(f"  primary endpoint, unsupported or wrong scope: {o['primary_numerator']} of "
              f"{o['primary_denominator']} evaluable claims = {shown}"
              + (f", 95% interval {interval[0]:.3f} to {interval[1]:.3f}" if interval else ""))
        print(f"    supported {o['claims_supported']}, supported but coarser {o['claims_supported_coarser']}, "
              f"wrong scope {o['claims_wrong_scope']}, unsupported value {o['claims_unsupported_value']}")
        print(f"  supported-claim recall: {o['recall_numerator']} of {o['recall_denominator']} reference values")
        print(f"  fields with an evaluable assertion: {o['fields_with_assertion']} of {o['fields']}")
        print(f"  field categories: {o['field_rollup']}")
        if entry["missing_output"]:
            print(f"  missing output: {entry['missing_output']}")
        if "negative_control_result" in entry:
            n = entry["negative_control_result"]
            print(f"  negative controls with a breast cancer assertion: {n['with_breast_cancer_assertion']} of {n['accessions']}")


# ------------------------------------------------------------------ pxEnrich adapter

def pxenrich_rows_to_system(rows, system_name, accessions, vocab):
    """Map pxEnrich assertion rows (accession, field, state, value, scope) to the normalized
    output table. Every raw value must be in the map; an unmapped value stops the run."""
    table, prefixes = vocab["pxenrich_value_map"], vocab["pxenrich_value_map"]["organism_context_prefixes"]
    out, problems, seen = [], [], set()
    for r in rows:
        acc, field = r["accession"], r["field"]
        if acc not in accessions or field not in vocab["scored_fields"]:
            continue
        seen.add((acc, field))
        raw, values = (r.get("value") or "").strip(), []
        if raw and r["state"] in vocab["value_states"]:
            if field == "organism_context":
                parts = [raw]
            else:
                tagged = raw.endswith("(extracellular-vesicle fraction)")
                body = raw[:-len("(extracellular-vesicle fraction)")].strip() if tagged else raw
                parts = [p.strip() for chunk in body.split(";") for p in chunk.split(",") if p.strip()]
                if tagged:
                    parts.append("extracellular vesicles")
            for p in parts:
                mapped = table[field].get(p)
                if mapped is None and field == "organism_context":
                    mapped = next((v for k, v in prefixes.items() if p.startswith(k)), None)
                if mapped is None:
                    problems.append(f"{acc} {field}: raw value '{p}' has no entry in pxenrich_value_map")
                else:
                    values.extend(v for v in split_values(mapped) if v not in values)
        out.append({"system": system_name, "accession": acc, "field": field, "state": r["state"],
                    "value": "|".join(values), "scope": r["scope"]})
    for acc in accessions:
        for field in vocab["scored_fields"]:
            if (acc, field) not in seen:
                problems.append(f"{acc} {field}: no pxEnrich row")
    if problems:
        raise ScoringError(problems)
    return out


def write_system(rows, path):
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(SYSTEM_COLUMNS), delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


# ------------------------------------------------------------------------------- cli

def main(argv=None):
    parser = argparse.ArgumentParser(description="Strict scorer for biological metadata claims.")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("validate", help="check a reference label file")
    p.add_argument("--reference", required=True)
    p.add_argument("--draft", action="store_true")
    p = sub.add_parser("score", help="score normalized system output against reference labels")
    p.add_argument("--reference", required=True)
    p.add_argument("--system", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--strata")
    p.add_argument("--draft", action="store_true", help="allow labels that are not confirmed; outputs are stamped DRAFT")
    p.add_argument("--resamples", type=int, default=10000)
    p.add_argument("--seed", type=int, default=20270115)
    p = sub.add_parser("from-pxenrich", help="normalize pxEnrich assertion rows (JSON lines)")
    p.add_argument("--rows", required=True)
    p.add_argument("--system-name", required=True)
    p.add_argument("--reference", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--draft", action="store_true")
    args = parser.parse_args(argv)
    try:
        vocab = load_vocabulary()
        if args.command == "validate":
            reference, accessions = load_reference(args.reference, vocab, args.draft)
            print(f"REFERENCE OK: {len(accessions)} accessions, {len(reference)} labelled fields")
        elif args.command == "score":
            summary, _ = run_scoring(args.reference, args.system, args.out, args.strata, args.draft,
                                     args.resamples, args.seed)
            print_summary(summary)
            print(f"\nWritten: fields.tsv, claims.tsv and summary.json in {args.out}")
        else:
            _, accessions = load_reference(args.reference, vocab, args.draft)
            rows = [json.loads(line) for line in Path(args.rows).read_text(encoding="utf-8").splitlines() if line.strip()]
            write_system(pxenrich_rows_to_system(rows, args.system_name, accessions, vocab), args.out)
            print(f"Written: {args.out}")
    except ScoringError as exc:
        print(f"STOPPED: {len(exc.problems)} problem(s). Nothing was scored.", file=sys.stderr)
        for line in exc.problems[:60]:
            print("  " + line, file=sys.stderr)
        if len(exc.problems) > 60:
            print(f"  and {len(exc.problems) - 60} more", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
