# Sakshya AI — Multilingual Incident Documentation & Investigation Support Prototype

A multilingual investigation-support prototype for turning incident accounts into reviewable documentation. Sakshya AI combines speech transcription, source-linked event extraction, multi-witness comparison, a curated Indian legal reference index, and a session-only scene item / custody register. It is a documentation aid, not an official police system, forensic tool, or legal decision-maker.


**Problem:** Early incident information is often fragmented across spoken narratives, witness accounts, and scene notes. Language differences and uncertainty make it easy to lose context or accidentally overstate what is known.

**Approach:** Preserve the original account, extract attributed facts with source excerpts, surface gaps as neutral questions, compare witness statements without ranking credibility, and let a human record scene observations and custody handoffs.

**What makes this a useful AI engineering project:** It combines a multilingual API workflow with schema validation, quote-grounding checks, explicit translation disclosures, legal-date gates, retry handling, and a small reproducible evaluation harness. Model output remains visibly provisional; unsupported or official conclusions are blocked.

**Current boundary:** Streamlit session state only. No accounts, database, access control, audit-grade custody log, forensic image analysis, or production security. Use fictional data for demos and do not present the tool as validated for operational casework.

### How the code works

- `app.py` owns the Streamlit interface, session state, validation messages, and workflow orchestration.
- `services/sarvam.py` routes speech transcription, translation, incident extraction, and witness comparison to Sarvam; it normalizes model responses and enforces fixed safety fields.
- `services/grounding.py` checks returned source excerpts against submitted text when the analysis language allows exact comparison. Translated excerpts are clearly marked and are not falsely described as verbatim originals.
- `services/legal_reference.py` searches the local curated catalogue; `services/legal_analysis.py` gates and checks the limited element-review workflow.
- `services/evidence_register.py` prepares the scene-note register's review flags and JSON/CSV exports. The register itself lives only in Streamlit session state.
- `services/exports.py` builds the incident and draft first-information downloads. `eval/` contains small live-call runners; its starter data is not a representative model benchmark.

**Sarvam credit plan:** Start with the no-cost fictional demo. Before any live benchmark, estimate the expected usage in the Sarvam dashboard, then use a small, fixed set of synthetic cases to compare the current model with one alternative. Save inputs, outputs, model names, and per-case review notes; spend the remaining credits only after that first comparison answers a concrete question. Do not send real case records to stretch a prototype evaluation.

### Resume-ready description

Built Sakshya AI, a multilingual incident-documentation prototype using Sarvam speech recognition, translation, and structured language models; implemented source-excerpt checks, uncertainty-preserving witness comparison, date-gated legal issue spotting, and a session-only scene evidence register with custody handoff exports.

### Short demo flow

1. Load the fictional Pune scenario, enable Demo mode, and run it to show the hand-authored sample timeline, source excerpts, and how uncertainty is preserved when the narrator did not see what caused a fall. This path makes no Sarvam call.
2. Open the event timeline and review the original narrative beside the extracted events and source excerpts.
3. Add two fictional witness statements to show shared observations and differences without a credibility score.
4. Load the fictional scene item, add a custody handoff, then export the session register as JSON or CSV.
5. Show the curated legal references and explain that the app does not decide guilt, legal classification, or FIR registration.


## Features
- Typed incident narrative in 23 Sarvam-supported languages (22 Indian languages + English).
- Audio transcription using Saaras v4.
- Sarvam-105B structured extraction for its documented 11-language set.
- Sarvam-Translate v1 → English → Sarvam-105B route for the other 12 languages.
- Event timeline, source excerpts, missing-information checklist, neutral questions and review flags.
- Preliminary incident-severity triage, explicitly separated from cognizable classification and FIR decisions.
- Multi-witness comparison: shared points, differences, timeline comparison, unique observations and neutral follow-up questions.
- Per-witness language selection; languages outside the LLM's direct set are translated to English before comparison, with original statements retained in the result.
- Curated legal reference catalogue covering 25 source-linked BNS, BNSS and BSA definitions, offence provisions, procedure/evidence references and one Supreme Court precedent.
- Element-based legal issue-spotting for selected BNS provisions: each statutory element is marked reported support / not stated / ambiguous / reported against / needs human verification, with source-excerpt checks and neutral follow-up questions.
- Offence-date gate: BNS/BNSS element analysis is withheld for dates before 1 July 2024; no automatic IPC/CrPC-to-BNS/BNSS conversion is performed.
- Editable draft first-information contents and TXT/JSON exports.
- Session-only scene documentation register with neutral item descriptions, observed location/time, documentation gaps, custody handoff entries, and JSON/CSV export.
- No forensic conclusions: the register records user-entered observations and does not authenticate items or establish an audit-grade chain of custody.
- Explicit demo mode; API errors never silently substitute unrelated demo data.

## Important language coverage note
Speech-to-text and Sarvam Translate cover 23 languages. Sarvam-105B is documented for 11 languages. For the remaining 12 languages the app translates to English before structured extraction/comparison. This is not equivalent to native LLM support; translation nuance must be reviewed against the original statement.

## Setup
```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
# Windows PowerShell: Copy-Item .env.example .env
# macOS/Linux: cp .env.example .env
# Add SARVAM_API_KEY to .env
streamlit run app.py
```

Alternatively, enter the key in the sidebar or configure Streamlit secrets. Do not commit `.env`.

## Run tests
```bash
pytest -q
```

## Live Sarvam validation
The live runner uses real API calls and requires an active Sarvam key with sufficient credits. It never writes the key to its result file.

```powershell
# PowerShell: set key for this terminal only (or put it in .env)
$env:SARVAM_API_KEY = "YOUR_KEY"
python eval/run_live_sarvam.py

# Synthetic endpoint-routing smoke test for all 23 supported input languages
python eval/run_live_sarvam.py --all-language-smoke

# Compare the flagship reasoning model with the conversational variant
python eval/run_live_sarvam.py --all-language-smoke --model sarvam-105b
python eval/run_live_sarvam.py --all-language-smoke --model sarvam-105b-conversations

# Optional: test Saaras v4 using short, consented audio clips named by language code
# Example: eval/audio/mr-IN.wav, eval/audio/hi-IN.wav
python eval/run_live_sarvam.py --all-language-smoke --audio-dir eval/audio
```

`--all-language-smoke` translates one synthetic English sentence into each supported language and runs the application route. This checks endpoint/model routing and response handling, **not native-speaker translation or extraction quality**. For quality claims, populate `eval/narratives.jsonl` with human-authored or human-reviewed narratives across languages and have fluent speakers annotate expected facts. Saaras audio checks run only for audio files supplied in the optional directory; each synchronous REST clip must be under 30 seconds.

The included automated suite uses local/fake clients for service-level checks. It does not make live Sarvam API calls or establish production reliability. The small `eval/narratives.jsonl` set is a starter smoke-evaluation set, not a representative multilingual benchmark.

## Engineering checkpoint — 1 December 2026
- Automated service tests: **47 passed** in the current audit workspace.
- Python compilation completed successfully.
- The service tests use fake Sarvam clients; they validate local logic and safety invariants, not live model quality.
- The live runner has been added but has not yet been run with a real API key.
- Streamlit browser launch and live API calls remain pending.
- The legal catalogue now contains 25 curated references; the element review is a prototype and requires legal-professional review.

## Audio note
The synchronous Saaras REST endpoint accepts audio up to 30 seconds per request. Longer recordings require the Sarvam batch transcription workflow; this prototype does not silently truncate or replace them.

## Legal reference scope and limitations
- The legal assistant is a 25-entry curated local index with selected element checklists, not a complete statute database or legal advice engine.
- It does not decide whether facts disclose a cognizable offence or whether an FIR must be registered.
- Section 173 BNSS is the current first-information reference for the BNSS regime; CrPC section 154 may remain relevant to earlier events and transitional situations.
- `Lalita Kumari` was decided under CrPC section 154. It must be read alongside current BNSS section 173, including its subsection (3), and applicable commencement/transitional provisions.
- IPC/BNS and CrPC/BNSS comparative references are search aids only. No automatic conversion is performed. Verify the exact statutory text, offence date, elements, schedules, amendments and applicable state rules.
- Element statuses describe only what the supplied narrative reports. A text excerpt match is not proof of truth, admissibility, legal sufficiency or guilt. The model is restricted to the curated candidate list and every excerpt is checked against the English analysis text; translated excerpts are not verbatim original-language quotations.
- Legal content should be reviewed by a qualified Indian legal professional or authorized officer before any real use.

## Privacy and safety boundaries
- Live narrative analysis, witness comparison, translation and audio transcription send the submitted text/audio to the Sarvam AI API for processing. Review the provider's current terms and data-handling documentation before using any non-fictional information.
- Do not upload real sensitive case data until appropriate privacy, security, access-control, consent and retention controls exist.
- The prototype does not persist cases in an application database; this is not a guarantee that third-party processing leaves no provider-side records.
- It does not determine guilt, assess credibility, or resolve conflicting witness accounts.
- Incident severity is a descriptive triage label, not a legal classification. The model is instructed not to infer severe injury merely because an ambulance was mentioned.
- FIR number, GD reference, police station, officer actions, signatures and other official fields are never fabricated.
- Generated text is not an official FIR and requires authorized human completion and review.

## Official sources used in the curated index
- [Bharatiya Nyaya Sanhita, 2023 — India Code](https://www.indiacode.nic.in/indiacode/bitstream/123456789/20062/1/a202345.pdf)
- [Bharatiya Nagarik Suraksha Sanhita, 2023 — India Code](https://www.indiacode.nic.in/bitstream/123456789/21920/1/the_bharatiya_nagarik_suraksha_sanhita%2C_2023.pdf)
- [Bharatiya Sakshya Adhiniyam, 2023 — India Code](https://www.indiacode.nic.in/indiacode/bitstream/123456789/20063/1/a2023-47.pdf)
- [Lalita Kumari v. Government of Uttar Pradesh — judgment PDF](https://mphc.gov.in/PDF/web_pdf/JJC/UPLOADED/Lalita%20Kumari%20vs%20Govt%20of%20UP%20and%20Ors%20%28Writ%20Petition%20%28Criminal%29%20No%2068%20of%202008%29.pdf)

## Sarvam models
- Saaras v4: speech recognition in 22 Indian languages + English.
- Sarvam-Translate v1: text translation in 22 Indian languages + English.
- `sarvam-105b-conversations`: current incident/witness extraction model; documented support set is 10 Indian languages + English.
- `sarvam-105b`: used for the new element-based legal review; flagship reasoning model with the same 11-language coverage. The live runner can compare both models on the same synthetic smoke cases.
