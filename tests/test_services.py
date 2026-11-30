import copy
import sys
import types
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from services import sarvam
from services.sarvam import (LANGUAGES, LLM_LANGUAGES, SCHEMA, _extract_json,
                             _normalize, analyze_incident, split_translation_chunks)
from services.exports import fir_text
from services.grounding import check_excerpts
from services.legal_reference import lookup_legacy_section, search_references


# ---------- language coverage ----------
def test_all_23_languages_present():
    assert len(LANGUAGES) == 23
    assert len(LLM_LANGUAGES) == 11
    assert LLM_LANGUAGES <= set(LANGUAGES)


# ---------- chunking ----------
def test_translation_chunks_respect_limit():
    text = " ".join(["incident"] * 1000)
    chunks = split_translation_chunks(text, 1900)
    assert chunks and all(len(c) <= 1900 for c in chunks)
    assert " ".join(chunks).replace("  ", " ") == text


def test_empty_text_gives_no_chunks():
    assert split_translation_chunks("   ") == []


# ---------- JSON extraction ----------
def test_extract_json_handles_code_fence_and_prose():
    assert _extract_json('```json\n{"a": 1}\n```') == {"a": 1}
    assert _extract_json('Sure! {"a": {"b": 2}} done') == {"a": {"b": 2}}


@pytest.mark.parametrize("bad", ["", "no json here", "[1, 2]"])
def test_extract_json_rejects_non_objects(bad):
    with pytest.raises(Exception):
        _extract_json(bad)


# ---------- normalization / safety invariants ----------
def test_normalize_does_not_mutate_schema_template():
    before = copy.deepcopy(SCHEMA)
    out = _normalize({}, "text", False)
    out["reported_events"].append({"x": 1})
    out["draft_fir"]["acts_and_sections"].append("junk")
    out["incident_assessment"]["potential_legal_issues"].append("junk")
    assert SCHEMA == before


def test_normalize_has_no_placeholder_event_when_model_omits_events():
    assert _normalize({}, "text", False)["reported_events"] == []


def test_normalize_overrides_official_fields_and_legal_conclusions():
    model_output = {
        "draft_fir": {"fir_number": "123/2026",
                      "occurrence_of_offence": {"general_diary_reference": "GD 9"},
                      "action_taken": "Arrested accused"},
        "incident_assessment": {"severity_level": "Catastrophic",
                                "cognizable_status": "Cognizable",
                                "fir_guidance": "FIR mandatory"},
        "legal_review": {"assessment": "Offence committed"},
    }
    out = _normalize(model_output, "text", False)
    assert out["draft_fir"]["fir_number"] is None
    assert out["draft_fir"]["occurrence_of_offence"]["general_diary_reference"] is None
    assert out["draft_fir"]["action_taken"].startswith("Not provided")
    assert out["incident_assessment"]["severity_level"] == "Undetermined"
    assert out["incident_assessment"]["cognizable_status"] == "Not determined"
    assert out["incident_assessment"]["fir_guidance"] == "Requires qualified legal review"
    assert out["legal_review"]["assessment"] == "Requires qualified legal review"


def test_normalize_marks_translated_excerpts():
    out = _normalize({"reported_events": [{"event_description": "x", "source_excerpt": "y"}]}, "t", True)
    assert out["reported_events"][0]["source_excerpt_is_translation"] is True


# ---------- grounding ----------
NARR = "I saw a person in a dark jacket arguing with a delivery rider near the gate."

def test_grounding_accepts_verbatim_and_elided_excerpts():
    events = [{"source_excerpt": "a person in a dark jacket arguing"},
              {"source_excerpt": "I saw a person ... near the gate"}]
    assert check_excerpts(events, NARR, False)["ungrounded"] == []


def test_grounding_flags_invented_excerpt():
    events = [{"source_excerpt": "the man hit the rider with a rod"}]
    result = check_excerpts(events, NARR, False)
    assert result["checked"] and result["ungrounded"][0]["event"] == 1


def test_grounding_skipped_for_translated_text():
    result = check_excerpts([{"source_excerpt": "anything"}], NARR, True)
    assert result["checked"] is False and result["reason"]


# ---------- end-to-end with a fake Sarvam client ----------
class _FakeClient:
    def __init__(self, content):
        self._content = content
        msg = types.SimpleNamespace(content=content)
        choice = types.SimpleNamespace(message=msg)
        self.chat = types.SimpleNamespace(
            completions=lambda **kw: types.SimpleNamespace(choices=[choice]))


def test_analyze_incident_end_to_end(monkeypatch):
    payload = ('{"incident_summary": "Narrator saw an argument.", "reported_events": '
               '[{"event_description": "Argument", "source_excerpt": "arguing with a delivery rider"}]}')
    fake = types.ModuleType("sarvamai")
    fake.SarvamAI = lambda api_subscription_key=None: _FakeClient(payload)
    monkeypatch.setitem(sys.modules, "sarvamai", fake)
    out = analyze_incident(NARR, "English", "dummy")
    assert out["translation_used"] is False
    assert out["grounding"]["checked"] and out["grounding"]["ungrounded"] == []
    assert out["original_narrative"] == NARR


def test_retry_recovers_from_transient_error(monkeypatch):
    monkeypatch.setattr(sarvam.time, "sleep", lambda s: None)
    calls = {"n": 0}
    def flaky():
        calls["n"] += 1
        if calls["n"] < 3:
            raise RuntimeError("503")
        return "ok"
    assert sarvam._with_retry(flaky) == "ok" and calls["n"] == 3


# ---------- exports ----------
def test_fir_export_does_not_invent_official_ids():
    output = fir_text({"draft_fir": {"fir_number": "DRAFT-2026-001",
                                     "occurrence_of_offence": {"general_diary_reference": "GD 12"}}})
    assert "NOT ASSIGNED" in output
    assert "GD 12" not in output


# ---------- legal reference ----------
def test_search_finds_bnss_173_for_fir_query():
    assert any(r["section"] == "173" for r in search_references("FIR registration"))


def test_search_returns_nothing_for_unknown_topic():
    assert search_references("quantum entanglement") == []


@pytest.mark.parametrize("act,sec,expected", [("IPC", "323", "115(2)"), ("IPC", "504", "352"), ("CrPC", "154", "173")])
def test_legacy_mapping(act, sec, expected):
    assert expected in lookup_legacy_section(act, sec)["successor"]


def test_legacy_mapping_unknown_returns_none():
    assert lookup_legacy_section("IPC", "999") is None