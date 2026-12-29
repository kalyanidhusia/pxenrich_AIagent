"""Natural-language question parsing and evidence search.

The parser maps a plain-language question to deterministic filters over the
assertion index plus an FTS query. No LLM is required for retrieval; the LLM
(when configured) only explains what retrieval found.
"""

from __future__ import annotations

import re
import sqlite3
from dataclasses import dataclass, field
from typing import Optional

from .db import get_dataset
from .models import DatasetRecord

# Topic filters the UI exposes as browseable chips. Each maps to assertion filters.
TOPICS = {
    "triple-negative": {"field": "subtype", "exact_values": ("triple-negative (tnbc)", "tnbc")},
    # A receptor study focus is not a receptor status. Specialised topics
    # match exact stored values; mixed records may match for a subset.
    "her2": {"field": "her2_status", "any_signal": True},
    "her2-positive": {"field": "her2_status", "exact_value": "positive"},
    "her2-negative": {"field": "her2_status", "exact_value": "negative"},
    "her2-low": {"field": "her2_status", "exact_value": "low"},
    "er": {"field": "er_status", "any_signal": True},
    "er-positive": {"field": "er_status", "exact_value": "positive"},
    "er-negative": {"field": "er_status", "exact_value": "negative"},
    "pr": {"field": "pr_status", "any_signal": True},
    "pr-positive": {"field": "pr_status", "exact_value": "positive"},
    "pr-negative": {"field": "pr_status", "exact_value": "negative"},
    "luminal": {"field": "subtype", "value_like": "%luminal%"},
    "luminal-a": {"field": "subtype", "exact_values": ("luminal a",)},
    "luminal-b": {"field": "subtype", "exact_values": ("luminal b",)},
    "her2-enriched": {"field": "subtype", "exact_values": ("her2-enriched",)},
    "basal-like": {"field": "subtype", "exact_values": ("basal-like",)},
    "tumor-tissue": {"field": "sample_type", "value_like": "%tissue%"},
    "plasma": {"field": "sample_type", "value_like": "%plasma%"},
    "serum": {"field": "sample_type", "value_like": "%serum%"},
    "blood": {"field": "sample_type", "value_like": "%blood%"},
    "urine": {"field": "sample_type", "value_like": "%urine%"},
    "cell-line": {"field": "sample_type", "value_like": "%cell line%"},
    "human-patient": {"field": "organism_context", "value_like": "%patient-derived%"},
    "animal-model": {"field": "organism_context", "value_like": "%animal model%"},
    "treatment": {"field": "treatment_context", "any_signal": True},
    "pre-post-treatment": {"field": "treatment_context", "value_like": "%pre/post%"},
}


@dataclass
class ParsedQuery:
    raw: str
    fts_terms: list[str] = field(default_factory=list)
    topics: list[str] = field(default_factory=list)
    human_only: bool = False
    require_known: Optional[str] = None
    known_fields: list[str] = field(default_factory=list)
    accessions: list[str] = field(default_factory=list)
    unsupported: Optional[str] = None


# Accession identifiers take precedence over topical search. An absent one
# is not an invitation to find unrelated "similar" records.
_ACCESSION = re.compile(r"\b(?:PXD|MSV)\d{6,}\b", re.I)

# Order matters: consume specific status phrases before generic focus terms.
# A trailing minus is recognized only at a token boundary (not "HER2-driven").
_SIGN = r"(?:[\s-]*(?:positive\b|negative\b|low\b)|\s*[+−–-](?![\w-]))"
_RECEPTORS = (
    (r"\bHER2\b", "her2"),
    (r"\b(?:ER|estrogen receptor)\b", "er"),
    (r"\b(?:PR|progesterone receptor)\b", "pr"),
)
_NEGATED_BEFORE = re.compile(
    r"\b(?:without|not|no|exclud(?:e|es|ed|ing)|except|non)\s*[- ]?"
    r"(?:[\w-]+\s+){0,2}$", re.I)
_NEGATED_AFTER = re.compile(r"^(?:\s*[- ]free\b|\s+(?:was |were |is |are )?excluded\b)", re.I)
_QUESTION_RULES = [
    (r"\b(?:triple[\s-]?negative|TNBC)\b", "triple-negative"),
    (r"\bluminal\b", "luminal"),
    (r"\bplasma\b", "plasma"),
    (r"\b(?:urine|urinary)\b", "urine"),
    (r"\bserum\b", "serum"),
    (r"\b(?:blood|PBMC|monocytes?|lymphocytes?)\b", "blood"),
    (r"\b(?:tumou?r tissue|tissue|biopsy|FFPE)\b", "tumor-tissue"),
    (r"\bcell[\s-]?lines?\b", "cell-line"),
    (r"\b(?:patient[\s-]?derived|in humans|human (?:studies|tumou?rs|samples)|patients)\b", "human-patient"),
    (r"\b(?:animal|mouse|murine|mice)\b", "animal-model"),
    (r"\b(?:before and after|pre[\s-]?and[\s-]?post|pre/post)\b", "pre-post-treatment"),
    (r"\b(?:treatment|therapy|drug response|resistance)\b", "treatment"),
]

_STOPWORDS = set("""a an and are be been can could did do does for from had has have how
in is it its of on or research researchers show me studied studies study that the there
to using was were what which who why with has have does did been exist about know mean
protein proteins proteomics level types kinds public datasets dataset find list give please
retrieve search results result available evidence matching match status known""".split())


def parse_question(q: str) -> ParsedQuery:
    pq = ParsedQuery(raw=q)
    pq.accessions = list(dict.fromkeys(m.group().upper() for m in _ACCESSION.finditer(q)))
    if pq.accessions:
        return pq
    residual = list(q)
    spans = []

    def register(m, topic):
        # Do not reinterpret fragments already consumed by a stronger rule.
        if any(m.start() < end and start < m.end() for start, end in spans):
            return
        if topic in {"luminal-a", "luminal-b", "her2-enriched"} and re.match(
                r"\s*[- ]like\b", q[m.end():], re.I):
            pq.unsupported = "A '-like' surrogate is not an exact molecular subtype label."
        if (_NEGATED_BEFORE.search(q[:m.start()]) or _NEGATED_AFTER.match(q[m.end():])):
            pq.unsupported = ("The index cannot establish the requested exclusion from "
                              "missing or alternative annotations. Search for an explicit "
                              "stored status instead.")
        if topic not in pq.topics:
            pq.topics.append(topic)
        spans.append(m.span())
        residual[m.start():m.end()] = " " * (m.end() - m.start())

    # Expression subtype labels are not receptor-status labels.
    for pattern, topic in (
        (r"\bHER2[\s-]?enriched\b", "her2-enriched"),
        (r"\bluminal[\s-]*A\b", "luminal-a"),
        (r"\bluminal[\s-]*B\b", "luminal-b"),
        (r"\bbasal[\s-]?like\b", "basal-like"),
    ):
        for m in re.finditer(pattern, q, re.I):
            register(m, topic)
    # First consume forward status phrases for every receptor (including
    # adjacent phrases such as ER-positive HER2-negative). Only then consider
    # reverse phrasings, known status and generic focus.
    for pattern, receptor in _RECEPTORS:
        status_pattern = pattern + r"(?:\s+status(?:\s+is)?\s*|\s+is\s*)?" + _SIGN
        for m in re.finditer(status_pattern, q, re.I):
            suffix = re.search(r"(positive|negative|low|[+−–-])$", m.group(), re.I).group().lower()
            value = {"+": "positive", "-": "negative", "−": "negative", "–": "negative"}.get(suffix, suffix)
            if receptor + "-" + value in TOPICS:
                register(m, receptor + "-" + value)
            else:
                pq.unsupported = "That receptor status is not represented by the index."
    for pattern, receptor in _RECEPTORS:
        for m in re.finditer(r"\b(positive|negative|low)\s+(?:for\s+)?" + pattern, q, re.I):
            if any(m.start() < end and start < m.end() for start, end in spans):
                continue
            topic = receptor + "-" + m.group(1).lower()
            if topic in TOPICS:
                register(m, topic)
            else:
                pq.unsupported = "That receptor status is not represented by the index."
        # A request for known status requires an explicit value for that
        # receptor; a study-focus mention is not enough.
        for m in re.finditer(pattern + r"\s+(?:status\s+)?(?:is\s+)?known\b", q, re.I):
            register(m, receptor)
            if receptor + "_status" not in pq.known_fields:
                pq.known_fields.append(receptor + "_status")
        for m in re.finditer(pattern, q, re.I):
            register(m, receptor)

    for pattern, topic in _QUESTION_RULES:
        for m in re.finditer(pattern, q, re.I):
            register(m, topic)
    if re.search(r"in humans|human (?:studies|tumou?rs)|\bpatients?\b", q, re.I):
        pq.human_only = True
    if pq.known_fields:
        pq.require_known = "receptor_status"
    # The parser supports conjunctive filters, not arbitrary Boolean or
    # exclusion logic. Refuse explicit OR rather than silently reinterpret it.
    if re.search(r"\bor\b|\bwhich\b.+\band\s+which\b", q, re.I):
        pq.unsupported = "OR and multi-group enumeration queries require separate searches for each alternative."
    if re.search(r"\b(?:without|exclud(?:e|es|ed|ing)|except|not|no)\b", "".join(residual), re.I):
        pq.unsupported = "Exclusion queries are not supported; absence of an annotation is not negative evidence."
    # Unconsumed content words must all match; no single-word fallback.
    remaining = "".join(residual)
    words = re.findall(r"[A-Za-z][A-Za-z0-9\-]{1,}", remaining.lower())
    pq.fts_terms = list(dict.fromkeys(w for w in words if w not in _STOPWORDS))
    return pq


def _topic_accessions(conn: sqlite3.Connection, topic: str) -> set[str]:
    spec = TOPICS[topic]
    if "exact_value" in spec or "exact_values" in spec:
        rows = conn.execute(
            """SELECT dataset_accession a, value FROM assertions
               WHERE field = ? AND status IN ('asserted','mixed')
                 AND scope IN ('dataset','cohort_subset','sample')""",
            (spec["field"],)).fetchall()
        values = set(spec["exact_values"] if "exact_values" in spec else (spec["exact_value"],))
        return {r["a"] for r in rows if values.intersection(
                part.strip().lower() for part in re.split(r"[;,|]", r["value"] or ""))}
    if spec.get("any_signal"):
        rows = conn.execute(
            """SELECT DISTINCT dataset_accession a FROM assertions
               WHERE field = ? AND (status IN ('asserted','mixed')
                     OR (status = 'abstained' AND scope = 'study_focus'))""",
            (spec["field"],)).fetchall()
    else:
        rows = conn.execute(
            """SELECT DISTINCT dataset_accession a FROM assertions
               WHERE field = ? AND status IN ('asserted','mixed')
                 AND scope IN ('dataset','cohort_subset','sample')
                 AND value LIKE ?""",
            (spec["field"], spec["value_like"])).fetchall()
    return {r["a"] for r in rows}


def search(conn: sqlite3.Connection, question: str, limit: int = 20,
           topics: Optional[list[str]] = None) -> dict:
    """Search the evidence index without implicit broadening."""
    pq = parse_question(question or "")
    limit = max(0, limit)
    missing: list[str] = []
    mode = "conjunctive"
    message = ""
    records: list[DatasetRecord] = []

    if pq.accessions:
        mode = "exact_accession"
        found = []
        for accession in pq.accessions:
            rec = get_dataset(conn, accession)
            if rec is None:
                missing.append(accession)
            else:
                found.append(rec)
        records = found[:limit]
        ordered = [r.accession for r in found]
        message = ("Exact local accession lookup only; presence in the index does not "
                   "establish the biological property in the question.")
        if missing:
            message += " Not in the local index: " + ", ".join(missing) + "."
    else:
        for topic in topics or []:
            if topic not in TOPICS:
                pq.unsupported = f"Unknown topic '{topic}'."
            elif topic not in pq.topics:
                pq.topics.append(topic)
        ordered = []
        if pq.unsupported:
            mode = "unsupported_query"
            message = pq.unsupported
        else:
            candidate_sets = [_topic_accessions(conn, topic) for topic in pq.topics]
            fts_hits = []
            if pq.fts_terms:
                match = " AND ".join(f'"{t}"' for t in pq.fts_terms)
                try:
                    rows = conn.execute(
                        """SELECT accession, rank FROM datasets_fts
                           WHERE datasets_fts MATCH ? ORDER BY rank, accession""",
                        (match,)).fetchall()
                    fts_hits = [r["accession"] for r in rows]
                    candidate_sets.append(set(fts_hits))
                except sqlite3.OperationalError:
                    # Failed lexical retrieval must not fall back to broad topics.
                    mode = "retrieval_error"
                    message = "Full-text retrieval failed; no fallback search was performed."
                    candidate_sets.append(set())
            if pq.human_only:
                candidate_sets.append(_topic_accessions(conn, "human-patient") | {
                    r["a"] for r in conn.execute(
                        """SELECT DISTINCT dataset_accession a FROM assertions
                           WHERE field='organism_context' AND status='asserted'
                             AND scope IN ('dataset','cohort_subset','sample')
                             AND value LIKE 'human%'""").fetchall()})
            for known_field in pq.known_fields:
                receptor = known_field.removesuffix("_status")
                candidate_sets.append(set().union(*(
                    _topic_accessions(conn, name) for name in
                    (receptor + "-positive", receptor + "-negative", receptor + "-low")
                    if name in TOPICS
                )))
            if candidate_sets:
                accs = set.intersection(*candidate_sets)
                ranked = [a for a in fts_hits if a in accs]
                ordered = ranked + sorted(accs - set(ranked))
            if mode == "conjunctive":
                message = ("All applied filters must match. A matched assertion can describe "
                           "a cohort subset or mixed material; it does not establish "
                           "co-occurrence at specimen level.")
            for accession in ordered[:limit]:
                rec = get_dataset(conn, accession)
                if rec:
                    records.append(rec)

    return {
        "question": question,
        "parsed": {
            "topics": pq.topics,
            "fts_terms": pq.fts_terms,
            "human_only": pq.human_only,
            "require_known": pq.require_known,
            "known_fields": pq.known_fields,
            "accessions": pq.accessions,
            "missing_accessions": missing,
            "mode": mode,
            "message": message,
        },
        "total_matches": len(ordered),
        "returned": len(records),
        "records": records,
    }


def browse_topic(conn: sqlite3.Connection, topic: str, limit: int = 50) -> list[DatasetRecord]:
    if topic not in TOPICS:
        raise KeyError(f"Unknown topic '{topic}'. Valid topics: {', '.join(TOPICS)}")
    accs = sorted(_topic_accessions(conn, topic))[:limit]
    return [get_dataset(conn, a) for a in accs if a]
