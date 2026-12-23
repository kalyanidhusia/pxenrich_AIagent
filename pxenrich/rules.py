"""Registry of deterministic rule versions.

rule:v0.1 is the frozen baseline of the comparison protocol and lives in
pxenrich/extraction.py, which is never edited. Later versions live in their own
modules. The product entrypoints keep using rule:v0.1 until a later version is
locked by a tagged commit; evaluation code asks for a version by name.
"""

from __future__ import annotations

from . import extraction, extraction_v02

DEFAULT_VERSION = extraction.RULE_VERSION

_EXTRACTORS = {
    extraction.RULE_VERSION: extraction.extract_assertions,
    extraction_v02.RULE_VERSION: extraction_v02.extract_assertions,
}


def versions() -> list[str]:
    """Rule versions that can be run, oldest first."""
    return list(_EXTRACTORS)


def extractor(version: str = DEFAULT_VERSION):
    """Return the extract_assertions function of one rule version."""
    try:
        return _EXTRACTORS[version]
    except KeyError:
        raise ValueError(f"unknown rule version {version!r}; available: {', '.join(_EXTRACTORS)}") from None
