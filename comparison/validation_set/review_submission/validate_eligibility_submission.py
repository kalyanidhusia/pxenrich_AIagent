#!/usr/bin/env python3
"""Validate a completed private eligibility TSV against its original assignment.
Standard library only. This is a format/completeness check, not biological scoring.
"""
import argparse
import datetime as dt
from pathlib import Path
import re
import sys

HEADER = ('accession', 'biological_review', 'final_eligibility',
          'exclusion_reason', 'eligibility_evidence', 'reviewer', 'review_date')
RULES = {
    'confirmed_breast_cancer': ('yes', {''}),
    'not_breast_cancer': ('no', {'not_breast_cancer_material', 'breast_cancer_context_only'}),
    'uncertain': ('unresolved', {'mixed_scope_not_resolvable', 'insufficient_evidence', 'conflicting_evidence'}),
    'source_unavailable': ('unresolved', {'source_unavailable'}),
}
LABELS = ('Material: ', 'Source: ', 'Location: ', 'Evidence: ', 'Reason: ', 'Accessed: ')


def valid_date(s):
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', s):
        return False
    try:
        dt.date.fromisoformat(s)
        return True
    except ValueError:
        return False


def load_tsv(path, errors):
    rows = {}
    try:
        lines = path.read_text(encoding='utf-8-sig').splitlines()
    except (OSError, UnicodeError) as exc:
        errors.append(f'{path.name}: cannot read UTF-8 TSV ({exc})')
        return rows
    if not lines or tuple(lines[0].split('\t')) != HEADER:
        errors.append(f'{path.name}: header must contain the seven specified columns in order, separated by tabs')
        return rows
    if len(lines) == 1:
        errors.append(f'{path.name}: no accession rows')
    for i, line in enumerate(lines[1:], 2):
        cells = line.split('\t')
        if len(cells) != len(HEADER):
            errors.append(f'{path.name}:{i}: expected 7 columns, found {len(cells)}; check tabs/newlines')
            continue
        if any(len(c) > 1 and c.startswith('"') and c.endswith('"') for c in cells):
            errors.append(f'{path.name}:{i}: a cell is wrapped in double quotation marks. A spreadsheet '
                          'usually adds these on export when the text contains a quotation mark. Please '
                          'remove the quotation marks around the cell (and any doubled "" inside it), or '
                          'remove quotation marks from the evidence text; the quote: label is enough.')
            continue
        row = dict(zip(HEADER, cells))
        acc = row['accession']
        if not re.fullmatch(r'PXD\d+', acc):
            errors.append(f'{path.name}:{i}: invalid actual PXD accession: {acc!r}')
        if acc in rows:
            errors.append(f'{path.name}:{i}: duplicate accession {acc}')
            continue
        rows[acc] = (i, row)
    return rows


def check_evidence(text, acc):
    errors = []
    if acc not in text:
        errors.append('evidence must identify the accession')
    for n, block in enumerate(text.split(' || '), 1):
        parts = block.split(' | ')
        if len(parts) != len(LABELS):
            errors.append(f'evidence block {n}: expected six labeled components')
            continue
        values = []
        for prefix, part in zip(LABELS, parts):
            if not part.startswith(prefix) or not part[len(prefix):].strip():
                errors.append(f'evidence block {n}: missing or empty {prefix.strip()}')
                break
            values.append(part[len(prefix):].strip())
        if len(values) != len(LABELS):
            continue
        evidence = values[3]
        if not re.match(r'^(quote|summary):\s*\S', evidence):
            errors.append(f'evidence block {n}: Evidence must begin with quote: or summary: followed by text')
        if not valid_date(values[5]):
            errors.append(f'evidence block {n}: Accessed must be a real YYYY-MM-DD date')
    return errors


def validate(submission, assigned, reviewer):
    errors = []
    if not re.fullmatch(r'[A-Za-z0-9-]+', reviewer):
        errors.append('reviewer ID must be the instructor-issued ID (letters, digits, hyphen)')
    if submission.name not in {f'{reviewer}_shared.tsv', f'{reviewer}_solo.tsv'}:
        errors.append(f'submission filename must be {reviewer}_shared.tsv or {reviewer}_solo.tsv')
    if assigned.resolve() == submission.resolve():
        errors.append('assignment and completed submission must be separate files')
    if assigned.name != submission.stem + '_assigned.tsv':
        errors.append(f'expected original assignment filename {submission.stem}_assigned.tsv')
    expected = load_tsv(assigned, errors)
    rows = load_tsv(submission, errors)
    if expected.keys() - rows.keys():
        errors.append('missing assigned accessions: ' + ', '.join(sorted(expected.keys() - rows.keys())))
    if rows.keys() - expected.keys():
        errors.append('unassigned accessions: ' + ', '.join(sorted(rows.keys() - expected.keys())))
    for acc, (i, row) in expected.items():
        if row['reviewer'] and row['reviewer'] != reviewer:
            errors.append(f'{assigned.name}:{i}: assigned reviewer differs from --reviewer')
    for acc, (i, row) in rows.items():
        prefix = f'{submission.name}:{i} ({acc})'
        status = row['biological_review']
        if status not in RULES:
            errors.append(f'{prefix}: invalid biological_review {status!r}')
        else:
            eligibility, reasons = RULES[status]
            if row['final_eligibility'] != eligibility:
                errors.append(f'{prefix}: {status} requires final_eligibility={eligibility}')
            if row['exclusion_reason'] not in reasons:
                errors.append(f'{prefix}: exclusion_reason must be one of {sorted(reasons)!r}')
        if row['reviewer'] != reviewer:
            errors.append(f'{prefix}: reviewer must equal {reviewer!r}')
        if not valid_date(row['review_date']):
            errors.append(f'{prefix}: review_date must be a real YYYY-MM-DD date')
        for msg in check_evidence(row['eligibility_evidence'], acc):
            errors.append(f'{prefix}: {msg}')
    return errors, len(rows)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('submission', type=Path)
    p.add_argument('--assigned', required=True, type=Path, help='unchanged instructor assignment TSV')
    p.add_argument('--reviewer', required=True, help='instructor-assigned reviewer ID')
    args = p.parse_args()
    errors, count = validate(args.submission, args.assigned, args.reviewer)
    if errors:
        for error in errors:
            print('ERROR: ' + error, file=sys.stderr)
        print(f'FAIL: {len(errors)} format/completeness issue(s)', file=sys.stderr)
        return 1
    print(f'PASS: {args.submission.name}: {count} assigned accessions, format and completeness valid.')
    print('Biological correctness, evidence fidelity and independence require instructor review.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
