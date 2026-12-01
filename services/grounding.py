"""Programmatic checks for model-produced quotations.

A prompt can request exact quotations, but a model may still paraphrase or
invent them. These helpers provide a narrow text-match check; they do not prove
that the underlying account is true or that a generated summary is complete.
"""
from __future__ import annotations

import re
from typing import Any


def _norm(text: str) -> str:
    return " ".join((text or "").split()).casefold()


def _parts(excerpt: str) -> list[str]:
    # Models sometimes use an ellipsis to omit text from a quotation.
    return [
        part.strip(" \"'“”‘’")
        for part in re.split(r"\.{3,}|…", excerpt)
        if part.strip(" \"'“”‘’")
    ]


def excerpt_supported(excerpt: str, source_text: str) -> bool:
    """Check that all quote fragments occur in the source, in the same order."""
    parts = _parts(excerpt)
    haystack = _norm(source_text)
    if not parts or not haystack:
        return False

    cursor = 0
    for part in parts:
        needle = _norm(part)
        position = haystack.find(needle, cursor)
        if position < 0:
            return False
        cursor = position + len(needle)
    return True


def check_excerpts(events: list, narrative: str, was_translated: bool) -> dict:
    """Check event excerpts against the original narrative when comparable.

    Translated analyses cannot be checked against the original language, so the
    check is explicitly skipped rather than giving false reassurance.
    """
    if was_translated:
        return {
            "checked": False,
            "ungrounded": [],
            "missing": [],
            "reason": (
                "Analysis ran on an English translation; excerpts cannot be "
                "matched to the original text."
            ),
        }

    ungrounded = []
    missing = []
    for index, event in enumerate(events, 1):
        if not isinstance(event, dict):
            continue
        excerpt = event.get("source_excerpt") or ""
        if not isinstance(excerpt, str) or not excerpt.strip():
            missing.append({"event": index})
        elif not excerpt_supported(excerpt, narrative):
            ungrounded.append({"event": index, "excerpt": excerpt})

    return {
        "checked": True,
        "ungrounded": ungrounded,
        "missing": missing,
        "reason": "",
    }


def check_witness_quotes(comparison: dict, prepared_statements: dict[str, dict]) -> dict:
    """Check model-labelled source quotes against the relevant statement text.

    Quotes nested under a witness-specific account are checked against that
    witness. Quotes under a shared point are checked only against the witnesses
    the model itself lists for that point. For translated witnesses, matching is
    against the English text sent to the model, not the original-language text.
    """
    quotes: list[tuple[str, str, str | None, list[str] | None]] = []

    def visit(
        node: Any,
        path: str = "",
        witness_hint: str | None = None,
        witness_scope: list[str] | None = None,
    ) -> None:
        if isinstance(node, dict):
            current_witness = node.get("witness")
            if not isinstance(current_witness, str):
                current_witness = witness_hint
            current_scope = node.get("witnesses")
            if not isinstance(current_scope, list):
                current_scope = witness_scope
            else:
                current_scope = [name for name in current_scope if isinstance(name, str)]
            for key, value in node.items():
                next_path = f"{path}.{key}" if path else key
                if key in {"source_quote", "source_quotes"}:
                    collect(value, next_path, current_witness, current_scope)
                else:
                    visit(value, next_path, current_witness, current_scope)
        elif isinstance(node, list):
            for index, value in enumerate(node):
                visit(value, f"{path}[{index}]", witness_hint, witness_scope)

    def collect(
        value: Any,
        path: str,
        witness_hint: str | None,
        witness_scope: list[str] | None,
    ) -> None:
        if isinstance(value, str):
            if value.strip():
                quotes.append((path, value, witness_hint, witness_scope))
        elif isinstance(value, list):
            for index, item in enumerate(value):
                collect(item, f"{path}[{index}]", witness_hint, witness_scope)
        elif isinstance(value, dict):
            visit(value, path, witness_hint, witness_scope)

    visit(comparison)
    unverified = []
    verified_count = 0
    for path, quote, witness_hint, witness_scope in quotes:
        if witness_hint in prepared_statements:
            candidates = {witness_hint: prepared_statements[witness_hint]}
        elif witness_scope is not None:
            candidates = {
                name: prepared_statements[name]
                for name in witness_scope
                if name in prepared_statements
            }
        else:
            candidates = prepared_statements

        supported = any(
            excerpt_supported(quote, statement.get("analysis", ""))
            for statement in candidates.values()
        )
        if supported:
            verified_count += 1
        else:
            unverified.append({"path": path, "quote": quote, "witness": witness_hint})

    return {
        "checked": True,
        "total": len(quotes),
        "verified": verified_count,
        "unverified": unverified,
    }
