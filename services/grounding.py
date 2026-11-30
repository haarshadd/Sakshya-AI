"""Programmatic grounding check for model-produced source excerpts.

The system prompt tells the model to quote the narrative exactly. A prompt is a
request, not a guarantee, so this module verifies it after the fact.
"""
from __future__ import annotations
import re


def _norm(text: str) -> str:
    return " ".join((text or "").split()).casefold()


def _parts(excerpt: str) -> list[str]:
    # Models often elide with "..." or "…"; each fragment must appear verbatim.
    return [p.strip(" \"'“”‘’") for p in re.split(r"\.{3,}|…", excerpt) if p.strip(" \"'“”‘’")]


def check_excerpts(events: list, narrative: str, was_translated: bool) -> dict:
    """Return which event excerpts are NOT found verbatim in the narrative.

    Translated analyses cannot be checked against the original language, so the
    check is skipped (and says so) rather than giving false reassurance.
    """
    if was_translated:
        return {"checked": False, "ungrounded": [],
                "reason": "Analysis ran on an English translation; excerpts cannot be matched to the original text."}
    haystack = _norm(narrative)
    ungrounded = []
    for i, ev in enumerate(events, 1):
        if not isinstance(ev, dict):
            continue
        excerpt = ev.get("source_excerpt") or ""
        if excerpt and not all(_norm(p) in haystack for p in _parts(excerpt)):
            ungrounded.append({"event": i, "excerpt": excerpt})
    return {"checked": True, "ungrounded": ungrounded, "reason": ""}