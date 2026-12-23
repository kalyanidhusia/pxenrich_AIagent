"""Deterministic evidence extraction, rule version rule:v0.2.

This module is a copy of pxenrich/extraction.py (rule:v0.1, frozen) with the
changes listed below. rule:v0.1 stays in its own file and is never edited, so
both versions can be run side by side. Every change is marked "v0.2" in a
comment and is covered by tests/test_rules_v02.py.

Changes in this version so far:
  * "ER" as a study focus is matched in upper case only, and not when it is
    the endoplasmic reticulum (issue #49).
  * Sample words inside other terms are ignored: plasma membrane, bovine serum
    albumin, blood-brain barrier and similar. MMTV-PyMT is a mouse model, not
    a cell line (issue #52).
  * Dependency rule: keywords alone never assert a subtype or a receptor
    value, and neither is asserted when disease_context is not (issue #51).
  * A negated phrase does not assert, and both values of one receptor give
    "mixed" (issue #56).

Original description of the rule set:
Deterministic evidence extraction for breast-cancer proteomics metadata.

Design rules (from the product brief):
  * The LLM is not the database — these rules are deterministic and reproducible.
  * Every assertion carries evidence_text, source, scope, and confidence.
  * "Unknown", "mixed", "conflicting", and "abstained" are valid outputs.
  * A study ABOUT a biomarker (study_focus) is NOT a claim that the cohort
    HAS that biomarker status (dataset scope). The two are kept distinct.

The rule set encodes the domain knowledge the pxEnrich team curated for
ER / PR / HER2 / subtype / sample scope. Extend RULE_VERSION when rules change
so regression tests can pin behavior to a rule version.
"""

from __future__ import annotations

import re
from typing import Optional

from .models import (
    AssertionStatus,
    DatasetRecord,
    EvidenceAssertion,
    Scope,
    SourceType,
)

RULE_VERSION = "rule:v0.2"

# ---------------------------------------------------------------------------
# Lexicons
# ---------------------------------------------------------------------------

# Human breast cancer cell lines commonly seen in proteomics metadata.
CELL_LINES_HUMAN = [
    "MCF-7", "MCF7", "MDA-MB-231", "MDA-MB231", "MDA-MB-468", "MDA-MB468",
    "T47D", "T-47D", "SK-BR-3", "SKBR3", "BT-474", "BT474", "HCC1937",
    "SUM-159", "SUM159", "ZR-75", "CAL-51", "HS578T", "CA1a", "CTC-ITB-01",
]
# Mouse mammary tumor lines / models.
CELL_LINES_MOUSE = ["4T1", "EMT6", "E0771"]
# v0.2: genetically engineered mouse models are animals, not cell lines.
MOUSE_MODELS = ["MMTV-PyMT", "MMTV-PyVT", "PyMT"]

ANIMAL_SPECIES = {
    "mus musculus": "mouse",
    "rattus norvegicus": "rat",
    "canis": "dog",
    "bos taurus": "cow",
    "nesolagus": "rabbit",
    "oryctolagus": "rabbit",
    "danio rerio": "zebrafish",
}
NON_DISEASE_SPECIES = ["escherichia coli", "saccharomyces", "bacillus"]

# Subtype vocabulary (pattern, canonical value).
SUBTYPE_PATTERNS = [
    (r"triple[\s-]?negative|TNBC", "triple-negative (TNBC)"),
    (r"luminal\s*A\b", "luminal A"),
    (r"luminal\s*B\b", "luminal B"),
    (r"HER2[\s-]?enriched", "HER2-enriched"),
    (r"basal[\s-]?like", "basal-like"),
]

# Receptor-status patterns asserting a COHORT status (not just topic focus).
ER_STATUS_PATTERNS = [
    (r"\bER[\s-]?positive\b|\bER\+", "positive"),
    (r"\bestrogen[\s-]?receptor[\s-]?positive\b", "positive"),
    (r"\bER[\s-]?negative\b|\bER-(?![\w])", "negative"),
    (r"\bestrogen[\s-]?receptor[\s-]?negative\b", "negative"),
]
PR_STATUS_PATTERNS = [
    (r"\bPR[\s-]?positive\b|\bPR\+", "positive"),
    (r"\bprogesterone[\s-]?receptor[\s-]?positive\b", "positive"),
    (r"\bPR[\s-]?negative\b", "negative"),
]
HER2_STATUS_PATTERNS = [
    (r"\bHER2[\s-]?low\b", "low"),
    (r"\bHER2[\s-]?positive\b|\bHER2\+", "positive"),
    (r"\bHER2[\s-]?negative\b|\bHER2-(?![\w])", "negative"),
]
# Mentions that indicate the study is ABOUT a receptor without asserting cohort status.
HER2_FOCUS = r"\bHER2\b|\bERBB2\b"
ER_FOCUS = r"\bER(?:alpha|α)?\b|\bESR1\b|\bestrogen receptor\b"   # v0.1 pattern, kept for reference

# v0.2: the abbreviation ER also stands for the endoplasmic reticulum.
ER_FOCUS_WORDS = re.compile(r"\bESR1\b|\bo?estrogen[\s-]receptor\b", re.I)
ER_FOCUS_ABBR = re.compile(r"\bER(?:alpha|α)?\b")          # upper case only
ER_ORGANELLE_BEFORE = re.compile(
    r"(?:mitochondri\w*|golgi|endosom\w*|lysosom\w*|peroxisom\w*)[\s\-–/]+$", re.I)
ER_ORGANELLE_AFTER = re.compile(
    r"^[\s\-–/]*(?:stress|junctions?|contacts?|membranes?|lumen|phagy|exit|export|"
    r"retention|resident|tubules?|sheets?|morpholog\w*|homeostasis|chaperones?|"
    r"golgi|mitochondri\w*|to[\s-]golgi)", re.I)
ENDOPLASMIC = re.compile(r"endoplasmic reticulum", re.I)
ESTROGEN_CONTEXT = re.compile(
    r"o?estrogen|\bESR1\b|\bER(?:alpha|α)|\bER[\s-]?(?:positive|negative)\b|\bER\+|"
    r"endocrine|tamoxifen|fulvestrant|aromatase|hormone[\s-]receptor", re.I)

# v0.2: words that look like a sample type but are part of another term.
SAMPLE_COMPOUND_TERMS = re.compile(
    r"plasma[\s-]membranes?|plasma cells?(?![\s-]?free)|"
    r"(?:f(?:o)?etal\s+)?(?:bovine|calf)\s+serum(?:\s+albumin)?|serum\s+albumin|"
    r"serum[\s-]?(?:free|starv\w+|depriv\w+|deplet\w+)|"
    r"blood[\s\-–]+brain[\s\-–]+barrier|blood\s+(?:vessels?|flow|pressure|supply)", re.I)

# v0.2: a negating word shortly before a subtype or receptor phrase, in the same clause.
NEGATION_BEFORE = re.compile(
    r"\b(?:without|no|not(?!\s+only)|non|lack(?:s|ing|ed)?|excluding|exclud(?:es|ed)|"
    r"except(?:\s+for)?|absence\s+of|other\s+than|free\s+of)\b[\s\w/,()-]{0,25}$", re.I)

# Sample-type vocabulary, ordered by specificity.
SAMPLE_PATTERNS = [
    (r"patient[\s-]?derived xenograft|\bPDX\b", "patient-derived xenograft (PDX)"),
    (r"tumou?roids?|organoids?", "organoid / tumoroid"),
    (r"circulating tumou?r cells?|\bCTCs?\b", "circulating tumor cells"),
    (r"\bFFPE\b|tumou?r tissue|tumor and (?:neighboring|adjacent)|tissue samples?|clinical samples?|breast tissue|microdissected", "tumor / clinical tissue"),
    (r"\bplasma\b", "plasma"),
    (r"\bserum\b", "serum"),
    (r"\burin(?:e|ary)\b", "urine"),
    (r"peripheral blood|\bPBMCs?\b|monocytes|lymphocytes|\bblood\b", "blood / immune cells"),
    (r"saliva", "saliva"),
    (r"extracellular vesicles?|exosomes?|\bEVs?\b", "extracellular vesicles"),
    (r"cell lines?|spheroids?|co[\s-]?culture", "cell line / in vitro"),
]

TNBC_RE = re.compile(r"triple[\s-]?negative|TNBC", re.I)

TREATMENT_PATTERNS = [
    (r"pre[\s-]?and post[\s-]?|before and after (?:surgery|treatment)|pre[\s-]?surgery|post[\s-]?surgery|neoadjuvant|adjuvant", "pre/post treatment comparison"),
    (r"resistan(?:t|ce)|persist(?:er|ence)", "therapy resistance / persistence"),
    (r"treated with|treatment response|exposed to|inhibitor|inhibition|drug repurposing|chemotherapy|endocrine therapy|tamoxifen|fulvestrant|palbociclib|paclitaxel|cisplatin|docetaxel|anastrozole|aromatase", "drug / treatment exposure"),
]


def _search(patterns, text: str):
    """Return (canonical_value, matched_text) for the first matching pattern."""
    for pat, value in patterns:
        m = re.search(pat, text, re.I)
        if m:
            return value, m.group(0)
    return None, None


def _mask_compounds(text: str) -> str:
    """v0.2: blank out compound terms, keeping every character position."""
    return SAMPLE_COMPOUND_TERMS.sub(lambda m: " " * len(m.group(0)), text)


def _negated(text: str, start: int) -> bool:
    """v0.2: is the phrase starting at `start` governed by a negating word?"""
    clause = re.split(r"[.;:]", text[max(0, start - 40):start])[-1]
    return bool(NEGATION_BEFORE.search(clause))


def _first_affirmed(pattern: str, text: str):
    """v0.2: first match of `pattern` that is not negated, and whether a negated one was seen."""
    saw_negated = False
    for m in re.finditer(pattern, text, re.I):
        if _negated(text, m.start()):
            saw_negated = True
            continue
        return m, saw_negated
    return None, saw_negated


def _snippet_at(text: str, start: int, end: int, width: int = 120) -> str:
    """v0.2: evidence snippet around a known match position."""
    a = max(0, start - width // 2)
    b = min(len(text), end + width // 2)
    prefix = "…" if a > 0 else ""
    suffix = "…" if b < len(text) else ""
    return f"{prefix}{text[a:b].strip()}{suffix}"


def _er_focus(text: str):
    """v0.2: a mention of the estrogen receptor as a study subject, or None."""
    m = ER_FOCUS_WORDS.search(text)
    if m:
        return m
    has_estrogen_context = bool(ESTROGEN_CONTEXT.search(text))
    for m in ER_FOCUS_ABBR.finditer(text):
        if ER_ORGANELLE_BEFORE.search(text[max(0, m.start() - 25):m.start()]):
            continue
        if ER_ORGANELLE_AFTER.match(text[m.end():m.end() + 25]):
            continue
        if ENDOPLASMIC.search(text) and not has_estrogen_context:
            continue
        return m
    return None


def _snippet(text: str, match: str, width: int = 120) -> str:
    """Return a short evidence snippet around the match."""
    idx = text.lower().find(match.lower())
    if idx < 0:
        return match
    start = max(0, idx - width // 2)
    end = min(len(text), idx + len(match) + width // 2)
    prefix = "…" if start > 0 else ""
    suffix = "…" if end < len(text) else ""
    return f"{prefix}{text[start:end].strip()}{suffix}"


# ---------------------------------------------------------------------------
# Extraction
# ---------------------------------------------------------------------------

def extract_assertions(rec: DatasetRecord) -> list[EvidenceAssertion]:
    """Run all deterministic rules over one dataset record.

    Returns one assertion per evidence field. Fields with no evidence get an
    UNKNOWN assertion so that downstream consumers never confuse "we did not
    look" with "we looked and found nothing".
    """
    out: list[EvidenceAssertion] = []
    acc = rec.accession
    title = rec.title or ""
    desc = rec.description or ""
    keyw = rec.keywords or ""
    species = (rec.species or "").lower()
    # Order matters: title and description are stronger evidence than keywords.
    sources = [
        (title, SourceType.TITLE, 0.85),
        (desc, SourceType.DESCRIPTION, 0.80),
        (keyw, SourceType.KEYWORDS, 0.60),
    ]
    all_text = f"{title}\n{desc}\n{keyw}"

    # --- organism / disease context -------------------------------------
    out.extend(_organism_and_disease(rec, species, all_text, title, desc, keyw))

    # --- subtype ----------------------------------------------------------
    subtype_hits = []
    subtype_negated = None      # v0.2: a subtype phrase that only appears negated
    for text, stype, conf in sources:
        if not text:
            continue
        for pat, value in SUBTYPE_PATTERNS:
            m, saw_negated = _first_affirmed(pat, text)
            if m:
                subtype_hits.append((value, m.group(0), text, stype, conf, m.start(), m.end()))
            elif saw_negated and subtype_negated is None:
                neg = re.search(pat, text, re.I)
                subtype_negated = (text, stype, neg.start(), neg.end())
    distinct = {v for v, *_ in subtype_hits}
    # v0.2 dependency rule: keywords alone are too weak to assert a subtype.
    keyword_only_subtype = bool(subtype_hits) and all(h[3] == SourceType.KEYWORDS for h in subtype_hits)
    tn_keyword_evidence = None
    # Mixed-cohort detection: a single subtype hit inside an ENUMERATION of
    # subtype groups ("HER2-negative luminal, HER2-positive, and triple-
    # negative...") is a mixed cohort, not a TNBC/luminal-only study.
    group_terms = len(set(re.findall(
        r"triple[\s-]?negative|TNBC|luminal(?:\s*[AB])?|HER2[\s-]?(?:positive|negative|enriched)|basal[\s-]?like",
        all_text, re.I)) )
    enumerated = len(re.findall(
        r"triple[\s-]?negative|TNBC|luminal|HER2[\s-]?(?:positive|negative|enriched)|basal[\s-]?like",
        all_text, re.I))
    if len(distinct) == 1 and enumerated >= 2 and group_terms >= 2 and \
            re.search(r"subtypes|spanning|across|cohort", all_text, re.I):
        hit_text = "; ".join(sorted(set(re.findall(
            r"triple[\s-]?negative|TNBC|luminal(?:\s*[AB])?|HER2[\s-]?(?:positive|negative|enriched)|basal[\s-]?like",
            all_text, re.I))))
        out.append(EvidenceAssertion(
            acc, "subtype", None, AssertionStatus.MIXED, Scope.DATASET, 0.7,
            evidence_text=f"Multiple subtype groups enumerated: {hit_text}",
            source_type=SourceType.DESCRIPTION, source_url=rec.repo_link,
            extracted_by=RULE_VERSION,
            note="The cohort spans several subtype groups; no single subtype label applies.",
        ))
        subtype_handled = True
    else:
        subtype_handled = False
    if subtype_handled:
        pass
    elif keyword_only_subtype:
        value, matched, text, stype, conf, s0, e0 = subtype_hits[0]
        if any("TNBC" in h[0] for h in subtype_hits):
            tn = next(h for h in subtype_hits if "TNBC" in h[0])
            tn_keyword_evidence = _snippet_at(tn[2], tn[5], tn[6])
        out.append(EvidenceAssertion(
            acc, "subtype", None, AssertionStatus.ABSTAINED, Scope.STUDY_FOCUS, 0.0,
            evidence_text=_snippet_at(text, s0, e0), source_type=SourceType.KEYWORDS,
            source_url=rec.repo_link, extracted_by=RULE_VERSION,
            note=("A subtype term appears only in submitter keywords, not in the title "
                  "or description. Keywords alone are not enough to assert a subtype."),
        ))
    elif len(distinct) > 1:
        values = ", ".join(sorted(distinct))
        out.append(EvidenceAssertion(
            acc, "subtype", values, AssertionStatus.MIXED, Scope.DATASET, 0.7,
            evidence_text="; ".join(sorted({f"'{m}'" for _, m, *_ in subtype_hits})),
            source_type=SourceType.DESCRIPTION, source_url=rec.repo_link,
            extracted_by=RULE_VERSION,
            note="Multiple subtypes mentioned — likely a mixed or comparative cohort.",
        ))
    elif len(distinct) == 1:
        value, matched, text, stype, conf, s0, e0 = subtype_hits[0]
        out.append(EvidenceAssertion(
            acc, "subtype", value, AssertionStatus.ASSERTED, Scope.DATASET, conf,
            evidence_text=_snippet_at(text, s0, e0), source_type=stype,
            source_url=rec.repo_link, extracted_by=RULE_VERSION,
        ))
    elif subtype_negated:
        text, stype, s0, e0 = subtype_negated
        out.append(EvidenceAssertion(
            acc, "subtype", None, AssertionStatus.ABSTAINED, Scope.STUDY_FOCUS, 0.0,
            evidence_text=_snippet_at(text, s0, e0), source_type=stype,
            source_url=rec.repo_link, extracted_by=RULE_VERSION,
            note="The subtype term appears in a negated phrase, so no subtype is asserted.",
        ))
    else:
        out.append(_unknown(acc, "subtype", rec,
                            "No subtype terms found in title, description, or keywords."))

    # --- receptor statuses -------------------------------------------------
    out.append(_receptor(rec, "er_status", ER_STATUS_PATTERNS, _er_focus, sources))
    out.append(_receptor(rec, "pr_status", PR_STATUS_PATTERNS, None, sources))
    out.append(_receptor(rec, "her2_status", HER2_STATUS_PATTERNS, HER2_FOCUS, sources))

    # v0.2 dependency rule (issue #51): a subtype or receptor value is not asserted
    # when the disease context itself is not asserted.
    disease = next(a for a in out if a.field == "disease_context")
    if disease.status != AssertionStatus.ASSERTED:
        for i, a in enumerate(out):
            if a.field in ("subtype", "er_status", "pr_status", "her2_status") and \
                    a.status in (AssertionStatus.ASSERTED, AssertionStatus.MIXED):
                out[i] = EvidenceAssertion(
                    acc, a.field, None, AssertionStatus.ABSTAINED, Scope.STUDY_FOCUS, 0.0,
                    evidence_text=a.evidence_text, source_type=a.source_type,
                    source_url=rec.repo_link, extracted_by=RULE_VERSION,
                    note=("disease_context is not asserted for this record, so this field "
                          "is not asserted either (dependency rule)."),
                )
    # v0.2: a triple-negative statement found only in keywords is relevant to the
    # receptors but not sufficient, so they are abstained rather than unknown.
    if tn_keyword_evidence:
        for i, a in enumerate(out):
            if a.field in ("er_status", "pr_status", "her2_status") and \
                    a.status == AssertionStatus.UNKNOWN:
                out[i] = EvidenceAssertion(
                    acc, a.field, None, AssertionStatus.ABSTAINED, Scope.STUDY_FOCUS, 0.0,
                    evidence_text=tn_keyword_evidence, source_type=SourceType.KEYWORDS,
                    source_url=rec.repo_link, extracted_by=RULE_VERSION,
                    note=("A triple-negative term appears only in submitter keywords. "
                          "That is not enough to infer receptor status."),
                )

    # TNBC implies ER-/PR-/HER2- at dataset scope — propagate when subtype asserted.
    if any(a.field == "subtype" and a.value and "TNBC" in a.value
           and a.status == AssertionStatus.ASSERTED for a in out):
        for f, implied in (("er_status", "negative"), ("pr_status", "negative"),
                           ("her2_status", "negative")):
            existing = next(a for a in out if a.field == f)
            if existing.status == AssertionStatus.UNKNOWN:
                idx = out.index(existing)
                out[idx] = EvidenceAssertion(
                    acc, f, implied, AssertionStatus.ASSERTED, Scope.DATASET, 0.7,
                    evidence_text="Implied by triple-negative subtype assertion.",
                    source_type=SourceType.DESCRIPTION, source_url=rec.repo_link,
                    extracted_by=RULE_VERSION,
                    note="Derived: triple-negative = ER-, PR-, HER2- by definition.",
                )

    # --- sample type --------------------------------------------------------
    sample_hits = []
    for text, stype, conf in sources:
        if not text:
            continue
        masked = _mask_compounds(text)      # v0.2: "plasma membrane" is not plasma
        for pat, value in SAMPLE_PATTERNS:
            m = re.search(pat, masked, re.I)
            if m and (value, ) not in [(v, ) for v, *_ in sample_hits]:
                sample_hits.append((value, m.group(0), text, stype, conf, m.start(), m.end()))
    # Cell-line names count as sample evidence too. v0.2: mouse models are not in this list.
    for line in CELL_LINES_HUMAN + CELL_LINES_MOUSE:
        m = re.search(re.escape(line), all_text, re.I)
        if m:
            sample_hits.append(("cell line / in vitro", line, all_text,
                                SourceType.TITLE, 0.9, m.start(), m.end()))
            break
    seen_vals = []
    for v, *_ in sample_hits:
        if v not in seen_vals:
            seen_vals.append(v)
    if not seen_vals:
        out.append(_unknown(acc, "sample_type", rec,
                            "No sample-type terms found in available metadata."))
    else:
        primary = [v for v in seen_vals if v != "extracellular vesicles"] or seen_vals
        value = "; ".join(primary[:3])
        if "extracellular vesicles" in seen_vals:
            value += " (extracellular-vesicle fraction)"
        first = next(h for h in sample_hits if h[0] == primary[0])
        out.append(EvidenceAssertion(
            acc, "sample_type", value, AssertionStatus.ASSERTED, Scope.DATASET,
            first[4], evidence_text=_snippet_at(first[2], first[5], first[6]),
            source_type=first[3], source_url=rec.repo_link, extracted_by=RULE_VERSION,
        ))

    # --- treatment context ---------------------------------------------------
    tvalue, tmatch = _search(TREATMENT_PATTERNS, all_text)
    if tvalue:
        out.append(EvidenceAssertion(
            acc, "treatment_context", tvalue, AssertionStatus.ASSERTED,
            Scope.DATASET, 0.65, evidence_text=_snippet(all_text, tmatch),
            source_type=SourceType.DESCRIPTION, source_url=rec.repo_link,
            extracted_by=RULE_VERSION,
        ))
    else:
        out.append(_unknown(acc, "treatment_context", rec,
                            "No treatment or therapy-response terms found."))

    return out


def _unknown(acc: str, fieldname: str, rec: DatasetRecord, note: str) -> EvidenceAssertion:
    return EvidenceAssertion(
        acc, fieldname, None, AssertionStatus.UNKNOWN, Scope.DATASET, 0.0,
        source_url=rec.repo_link, extracted_by=RULE_VERSION, note=note,
    )


def _receptor(rec, fieldname, status_patterns, focus, sources) -> EvidenceAssertion:
    """Receptor extraction distinguishing cohort status from study focus.

    v0.2: a negated phrase does not assert, both values of one receptor give
    "mixed", keywords alone do not assert, and `focus` may be a function.
    """
    acc = rec.accession
    strong = []             # affirmed matches in the title and the description
    keyword_hit = None
    negated = None
    for text, stype, conf in sources:
        if not text:
            continue
        for pat, value in status_patterns:
            m, saw_negated = _first_affirmed(pat, text)
            if m and stype == SourceType.KEYWORDS:
                keyword_hit = keyword_hit or (text, m)
            elif m:
                strong.append((value, m, text, stype, conf))
            elif saw_negated and negated is None:
                neg = re.search(pat, text, re.I)
                negated = (text, stype, neg.start(), neg.end())
    values = sorted({v for v, *_ in strong})
    if len(values) > 1:
        shown = []
        for v in values:
            _, m, text, _, _ = next(h for h in strong if h[0] == v)
            shown.append(_snippet_at(text, m.start(), m.end(), width=60))
        return EvidenceAssertion(
            acc, fieldname, "; ".join(values), AssertionStatus.MIXED, Scope.DATASET, 0.7,
            evidence_text=" | ".join(shown), source_type=strong[0][3],
            source_url=rec.repo_link, extracted_by=RULE_VERSION,
            note="More than one status is stated for this receptor; no single value applies.",
        )
    if strong:
        value, m, text, stype, conf = strong[0]
        return EvidenceAssertion(
            acc, fieldname, value, AssertionStatus.ASSERTED, Scope.DATASET,
            conf, evidence_text=_snippet_at(text, m.start(), m.end()), source_type=stype,
            source_url=rec.repo_link, extracted_by=RULE_VERSION,
        )
    if keyword_hit:
        text, m = keyword_hit
        return EvidenceAssertion(
            acc, fieldname, None, AssertionStatus.ABSTAINED, Scope.STUDY_FOCUS, 0.0,
            evidence_text=_snippet_at(text, m.start(), m.end()), source_type=SourceType.KEYWORDS,
            source_url=rec.repo_link, extracted_by=RULE_VERSION,
            note=("A receptor status appears only in submitter keywords, not in the title "
                  "or description. Keywords alone are not enough to assert it."),
        )
    if negated:
        text, stype, s0, e0 = negated
        return EvidenceAssertion(
            acc, fieldname, None, AssertionStatus.ABSTAINED, Scope.STUDY_FOCUS, 0.0,
            evidence_text=_snippet_at(text, s0, e0), source_type=stype,
            source_url=rec.repo_link, extracted_by=RULE_VERSION,
            note="The receptor status appears in a negated phrase, so no status is asserted.",
        )
    # No status pattern. Is the study ABOUT this receptor?
    if focus:
        all_text = "\n".join(t for t, _, _ in sources if t)
        m = focus(all_text) if callable(focus) else re.search(focus, all_text, re.I)
        if m:
            return EvidenceAssertion(
                acc, fieldname, None, AssertionStatus.ABSTAINED, Scope.STUDY_FOCUS,
                0.0, evidence_text=_snippet_at(all_text, m.start(), m.end()),
                source_type=SourceType.DESCRIPTION, source_url=rec.repo_link,
                extracted_by=RULE_VERSION,
                note=(f"The study involves {m.group(0)} as a subject of investigation, "
                      "but the metadata does not state the cohort's receptor status. "
                      "Studying a receptor is not the same as the samples being "
                      "receptor-positive or -negative."),
            )
    return _unknown(acc, fieldname, rec,
                    "No receptor-status statement found in available metadata.")


def _organism_and_disease(rec, species, all_text, title, desc, keyw):
    """Classify organism context and whether this is really a breast-cancer study."""
    acc = rec.accession
    out = []
    conflict = None
    if rec.to_dict(include_assertions=False).get("source") and isinstance(rec.description, str):
        if "sdrf lists homo sapiens" in (rec.description or "").lower() and \
           any(s in species for s in NON_DISEASE_SPECIES):
            conflict = ("Record species field and SDRF disagree "
                        f"(species field: {rec.species}; SDRF: Homo sapiens).")

    species_list = [s.strip() for s in re.split(r"[,;]", species) if s.strip()]
    kinds = set()
    for s in species_list:
        if "homo sapiens" in s or s == "human":
            kinds.add("human")
        elif any(k in s for k in ANIMAL_SPECIES):
            kinds.add("animal")
        elif any(k in s for k in NON_DISEASE_SPECIES):
            kinds.add("non_disease_system")
        elif s:
            kinds.add("other")

    human_cellline = any(re.search(re.escape(c), all_text, re.I) for c in CELL_LINES_HUMAN)
    mouse_model = any(re.search(re.escape(c), all_text, re.I) for c in CELL_LINES_MOUSE + MOUSE_MODELS)
    patienty = re.search(
        r"patients?\b|clinical samples?|cohort|women|tumou?r tissue|biopsy|FFPE|patient[\s-]?derived",
        all_text, re.I)

    if conflict:
        out.append(EvidenceAssertion(
            acc, "organism_context", None, AssertionStatus.CONFLICTING, Scope.DATASET,
            0.0, evidence_text=conflict, source_type=SourceType.SPECIES_FIELD,
            source_url=rec.repo_link, extracted_by=RULE_VERSION,
            note="Sources disagree about the organism; flagged for curator review.",
        ))
    elif kinds == {"human"}:
        if patienty and not human_cellline:
            value, note = "human — patient-derived samples", None
        elif patienty and human_cellline:
            value = "human — patient-derived and cell-line components"
            note = "Both patient material and established cell lines are mentioned."
        elif human_cellline:
            value = "human cell line (in vitro)"
            note = ("Human-derived but an established cell line, not patient tissue; "
                    "findings may not transfer directly to patients.")
        else:
            value, note = "human (sample source not detailed)", None
        ev = patienty.group(0) if patienty else (
            next((c for c in CELL_LINES_HUMAN if re.search(re.escape(c), all_text, re.I)), rec.species))
        out.append(EvidenceAssertion(
            acc, "organism_context", value, AssertionStatus.ASSERTED, Scope.DATASET,
            0.85, evidence_text=_snippet(all_text, ev) if ev else rec.species,
            source_type=SourceType.SPECIES_FIELD, source_url=rec.repo_link,
            extracted_by=RULE_VERSION, note=note,
        ))
    elif "human" in kinds and ("animal" in kinds or mouse_model):
        out.append(EvidenceAssertion(
            acc, "organism_context", "mixed: human and animal model",
            AssertionStatus.MIXED, Scope.DATASET, 0.8,
            evidence_text=f"Species field: {rec.species}",
            source_type=SourceType.SPECIES_FIELD, source_url=rec.repo_link,
            extracted_by=RULE_VERSION,
            note="Contains both human and animal-model material; interpret per-sample.",
        ))
    elif "animal" in kinds or mouse_model:
        animal = next((v for k, v in ANIMAL_SPECIES.items() if k in species), "animal")
        out.append(EvidenceAssertion(
            acc, "organism_context", f"animal model ({animal})",
            AssertionStatus.ASSERTED, Scope.DATASET, 0.9,
            evidence_text=f"Species field: {rec.species}",
            source_type=SourceType.SPECIES_FIELD, source_url=rec.repo_link,
            extracted_by=RULE_VERSION,
            note="Animal-model study: informative for biology, not direct evidence in humans.",
        ))
    elif "non_disease_system" in kinds:
        out.append(EvidenceAssertion(
            acc, "organism_context", f"non-disease experimental system ({rec.species})",
            AssertionStatus.ASSERTED, Scope.DATASET, 0.9,
            evidence_text=f"Species field: {rec.species}",
            source_type=SourceType.SPECIES_FIELD, source_url=rec.repo_link,
            extracted_by=RULE_VERSION,
            note="e.g. recombinant protein work; not a study of patients or tumors.",
        ))
    else:
        out.append(_unknown(acc, "organism_context", rec, "Species field missing or unrecognized."))

    # Disease context: is this truly a breast-cancer study, or keyword-only?
    bc_strong = re.search(r"breast (?:cancer|carcinoma|tumou?r|adenocarcinoma)|mammary (?:tumou?r|gland|tumorigenesis)|TNBC|triple[\s-]negative", f"{title}\n{desc}", re.I)
    bc_kw_only = re.search(r"breast cancer", keyw, re.I)
    if bc_strong:
        out.append(EvidenceAssertion(
            acc, "disease_context", "breast cancer", AssertionStatus.ASSERTED,
            Scope.DATASET, 0.9, evidence_text=_snippet(f"{title}\n{desc}", bc_strong.group(0)),
            source_type=SourceType.TITLE, source_url=rec.repo_link,
            extracted_by=RULE_VERSION,
        ))
    elif bc_kw_only:
        out.append(EvidenceAssertion(
            acc, "disease_context", None, AssertionStatus.ABSTAINED, Scope.STUDY_FOCUS,
            0.0, evidence_text=_snippet(keyw, "breast cancer"),
            source_type=SourceType.KEYWORDS, source_url=rec.repo_link,
            extracted_by=RULE_VERSION,
            note=("'breast cancer' appears only in submitter keywords, not in the "
                  "title or description. The study may be related to breast-cancer "
                  "biology without being a breast-cancer study; not confidently labeled."),
        ))
    else:
        out.append(_unknown(acc, "disease_context", rec,
                            "No breast-cancer terms found in available metadata."))
    return out


def enrich_record(rec: DatasetRecord) -> DatasetRecord:
    """Attach extracted assertions to a record (idempotent)."""
    rec.assertions = extract_assertions(rec)
    return rec
