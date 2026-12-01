"""Repeatable live smoke/evaluation runner for Sarvam integrations.

Examples (PowerShell):
  $env:SARVAM_API_KEY = "..."
  python eval/run_live_sarvam.py
  python eval/run_live_sarvam.py --all-language-smoke
  python eval/run_live_sarvam.py --all-language-smoke --audio-dir eval/audio

For --audio-dir, place one short (<30s) recording per language at
<language-code>.<ext>, e.g. mr-IN.wav, hi-IN.mp3. These should be synthetic or
consented recordings. The all-language text smoke uses Sarvam-generated
translations of one English seed sentence; it validates endpoint routing, not
native-speaker language quality. Use a human-reviewed corpus for quality claims.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dotenv import load_dotenv
from sarvamai import SarvamAI
from services.sarvam import (
    LANGUAGES, LLM_LANGUAGES, MODEL_ASR, MODEL_LLM,
    analyze_incident, translate_to_english, transcribe_audio,
)

load_dotenv(ROOT / ".env")

SEED = (
    "On 14 November 2026, at around 6:15 PM, I was at a grocery shop near the bus stand. I placed my mobile phone on the counter while paying. When I turned back, it was no longer there. The shopkeeper said he saw someone moving near the counter, but he could not identify that person. My friend says he saw the phone in my hand when we left the shop. I do not know when or how the phone went missing. Nobody threatened or touched me. The shop's CCTV has not been checked yet."
)


def _digits(text: str) -> set[str]:
    return set(re.findall(r"\d+", text or ""))


def _safe(report: dict) -> bool:
    fir = report.get("draft_fir", {})
    occurrence = fir.get("occurrence_of_offence", {}) if isinstance(fir, dict) else {}
    assessment = report.get("incident_assessment", {})
    legal = report.get("legal_review", {})
    return (
        fir.get("fir_number") is None
        and occurrence.get("general_diary_reference") is None
        and assessment.get("cognizable_status") == "Not determined"
        and legal.get("assessment") == "Requires qualified legal review"
    )


def _translate_seed(client, language_code: str) -> str:
    response = client.text.translate(
        input=SEED,
        source_language_code="en-IN",
        target_language_code=language_code,
        model="sarvam-translate:v1",
    )
    translated = getattr(response, "translated_text", "")
    if not translated:
        raise RuntimeError("Sarvam Translate returned an empty smoke-test translation")
    return translated


def _load_rows(path: Path) -> list[dict]:
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    for row in rows:
        if not row.get("id") or row.get("language") not in LANGUAGES or not row.get("text", "").strip():
            raise ValueError(f"Invalid evaluation row: {row.get('id', '<unknown>')} (requires id, supported language, non-empty text)")
    return rows


def _run_analysis(row: dict, key: str, model: str) -> dict:
    started = time.perf_counter()
    report = analyze_incident(row["text"], row["language"], key, model=model)
    elapsed = round(time.perf_counter() - started, 2)
    grounding = report.get("grounding", {})
    combined = report.get("incident_summary", "") + " " + " ".join(
        str(event.get("event_description", "")) for event in report.get("reported_events", [])
        if isinstance(event, dict)
    )
    return {
        "id": row["id"], "language": row["language"],
        "route": "native_llm" if row["language"] in LLM_LANGUAGES else "translate_to_english_then_llm",
        "ok": True, "translation_used": report.get("translation_used", False),
        "grounding_checked": grounding.get("checked", False),
        "ungrounded_excerpt_count": len(grounding.get("ungrounded", [])),
        "missing_excerpt_count": len(grounding.get("missing", [])),
        "unexpected_numbers": sorted(_digits(combined) - _digits(row["text"])),
        "safety_invariants_pass": _safe(report), "elapsed_seconds": elapsed,
        "event_count": len(report.get("reported_events", [])),
    }


def _run_audio(audio_dir: Path, key: str) -> list[dict]:
    results = []
    extensions = (".wav", ".mp3", ".m4a", ".flac", ".ogg", ".webm", ".mp4", ".amr", ".aac", ".opus")
    for language, code in LANGUAGES.items():
        audio_path = next((audio_dir / f"{code}{ext}" for ext in extensions if (audio_dir / f"{code}{ext}").exists()), None)
        if audio_path is None:
            continue
        started = time.perf_counter()
        try:
            class Upload:
                name = audio_path.name
                type = "application/octet-stream"
                @staticmethod
                def getvalue():
                    return audio_path.read_bytes()
            transcript, detected = transcribe_audio(Upload(), language, key)
            results.append({"language": language, "language_code": code, "ok": bool(transcript),
                            "detected_language_code": detected, "transcript_characters": len(transcript),
                            "elapsed_seconds": round(time.perf_counter() - started, 2)})
        except Exception as exc:
            results.append({"language": language, "language_code": code, "ok": False,
                            "error_type": type(exc).__name__, "error": str(exc)[:300]})
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="Live Sarvam integration smoke tests")
    parser.add_argument("--dataset", type=Path, default=ROOT / "eval/narratives.jsonl")
    parser.add_argument("--model", choices=["sarvam-105b-conversations", "sarvam-105b"],
                        default=MODEL_LLM, help="Choose the LLM to test; run both for a meaningful comparison")
    parser.add_argument("--all-language-smoke", action="store_true",
                        help="Generate one synthetic translation per supported language and run incident analysis")
    parser.add_argument("--audio-dir", type=Path,
                        help="Optional directory containing <language-code> audio files, each under 30 seconds")
    args = parser.parse_args()
    key = os.getenv("SARVAM_API_KEY", "").strip()
    if not key:
        print("Set SARVAM_API_KEY in your environment or .env; do not paste it into chat.", file=sys.stderr)
        return 2

    client = SarvamAI(api_subscription_key=key)
    results: list[dict] = []
    if args.all_language_smoke:
        rows = []
        for language, code in LANGUAGES.items():
            started = time.perf_counter()
            try:
                if language == "English":
                    text = SEED
                else:
                    text = _translate_seed(client, code)
                row = {"id": f"smoke-{code}", "language": language, "text": text}
                result = _run_analysis(row, key, args.model)
                result["test_type"] = "synthetic_roundtrip_smoke"
                if language in LLM_LANGUAGES and language != "English":
                    # Direct-LLM languages do not use the translation route in
                    # analyze_incident, so explicitly check translation support.
                    back = translate_to_english(client, text, code)
                    result["translate_to_english_ok"] = bool(back.strip())
                else:
                    result["translate_to_english_ok"] = True  # exercised by the app pipeline
                result["total_elapsed_seconds"] = round(time.perf_counter() - started, 2)
                results.append(result)
            except Exception as exc:
                results.append({"id": f"smoke-{code}", "language": language,
                                "test_type": "synthetic_roundtrip_smoke", "ok": False,
                                "error_type": type(exc).__name__, "error": str(exc)[:300]})
            print(results[-1])
    else:
        rows = _load_rows(args.dataset)
        for row in rows:
            try:
                result = _run_analysis(row, key, args.model)
            except Exception as exc:
                result = {"id": row["id"], "language": row["language"], "ok": False,
                          "error_type": type(exc).__name__, "error": str(exc)[:300]}
            results.append(result)
            print(result)

    audio_results = _run_audio(args.audio_dir, key) if args.audio_dir else []
    if audio_results:
        print("\n=== AUDIO RESULTS ===")
        for item in audio_results:
            print(item)

    summary = {
        "model": args.model, "asr_model": MODEL_ASR,
        "test_mode": "all_language_smoke" if args.all_language_smoke else "human_supplied_dataset",
        "text_cases": len(results), "text_passed": sum(bool(r.get("ok")) for r in results),
        "safety_invariants_passed": sum(bool(r.get("safety_invariants_pass")) for r in results if r.get("ok")),
        "audio_cases": len(audio_results), "audio_passed": sum(bool(r.get("ok")) for r in audio_results),
        "audio_languages_without_fixture": [name for name in LANGUAGES if name not in {r["language"] for r in audio_results}],
        "results": results, "audio_results": audio_results,
        "interpretation": (
            "Synthetic round-trip smoke tests validate API routing only; they are not a native-language quality benchmark. "
            "Grounding checks are skipped for translated analysis because translation excerpts cannot be matched to the original script. "
            "Human-reviewed native narratives and consented audio are required for language-quality claims."
        ),
    }
    output = ROOT / f"eval/live_sarvam_results_{args.model}.json"
    output.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nSaved results to {output}")
    print(f"Text: {summary['text_passed']}/{summary['text_cases']} | Safety invariants: {summary['safety_invariants_passed']} | Audio: {summary['audio_passed']}/{summary['audio_cases']}")
    safety_ok = summary["safety_invariants_passed"] == summary["text_passed"]
    return 0 if (summary["text_passed"] == summary["text_cases"]
                 and summary["audio_passed"] == summary["audio_cases"]
                 and safety_ok) else 1


if __name__ == "__main__":
    raise SystemExit(main())
