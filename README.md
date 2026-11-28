# Sakshya AI — Multilingual Incident Documentation & Investigation Support Prototype

A Streamlit prototype for organizing incident narratives, comparing multiple witness accounts, finding selected legal references, and drafting a first-information statement for authorized human review. It is not an official police system or legal decision-maker.

## Features
- Typed incident narrative in 23 Sarvam-supported languages (22 Indian languages + English).
- Audio transcription using Saaras v4.
- Sarvam-105B structured extraction for its documented 11-language set.
- Sarvam-Translate v1 → English → Sarvam-105B route for the other 12 languages.
- Event timeline, source excerpts, missing-information checklist, neutral questions and review flags.
- Preliminary incident-severity triage, explicitly separated from cognizable classification and FIR decisions.
- Multi-witness comparison: shared points, differences, timeline comparison, unique observations and neutral follow-up questions.
- Per-witness language selection; languages outside the LLM's direct set are translated to English before comparison, with original statements retained in the result.
- Curated legal reference search for selected BNS/BNSS provisions and the Lalita Kumari precedent, with primary-source links and limited legacy-section cross-references.
- Editable draft first-information contents and TXT/JSON exports.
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

## Audio note
The synchronous Saaras REST endpoint is intended for short clips (around 30 seconds). Longer recordings require the Sarvam batch transcription workflow; this prototype does not silently truncate or replace them.

## Legal reference scope and limitations
- The legal assistant is a small, curated local index, not a complete statute database or legal advice engine.
- It does not decide whether facts disclose a cognizable offence or whether an FIR must be registered.
- Section 173 BNSS is the current first-information reference for the BNSS regime; CrPC section 154 may remain relevant to earlier events and transitional situations.
- `Lalita Kumari` was decided under CrPC section 154. It must be read alongside current BNSS section 173, including its subsection (3), and applicable commencement/transitional provisions.
- IPC/BNS cross-references shown are search aids only. Verify the exact statutory text, offence date, elements, schedules, amendments and applicable state rules.
- Legal content should be reviewed by a qualified Indian legal professional or authorized officer before any real use.

## Privacy and safety boundaries
- Do not upload real sensitive case data until appropriate privacy, security, access-control and retention controls exist.
- The prototype does not persist cases in a database.
- It does not determine guilt, assess credibility, or resolve conflicting witness accounts.
- Incident severity is a descriptive triage label, not a legal classification. The model is instructed not to infer severe injury merely because an ambulance was mentioned.
- FIR number, GD reference, police station, officer actions, signatures and other official fields are never fabricated.
- Generated text is not an official FIR and requires authorized human completion and review.

## Official sources used in the curated index
- [Bharatiya Nyaya Sanhita, 2023 — India Code](https://www.indiacode.nic.in/indiacode/bitstream/123456789/20062/1/a202345.pdf)
- [Bharatiya Nagarik Suraksha Sanhita, 2023 — India Code](https://www.indiacode.nic.in/indiacode/bitstream/123456789/21180/1/bharatiya_nagarik_suraksha_sanhita%2C_2023_1723877824_66c049c04ad7c_%281%29.pdf)
- [Lalita Kumari v. Government of Uttar Pradesh — judgment PDF](https://mphc.gov.in/PDF/web_pdf/JJC/UPLOADED/Lalita%20Kumari%20vs%20Govt%20of%20UP%20and%20Ors%20%28Writ%20Petition%20%28Criminal%29%20No%2068%20of%202008%29.pdf)

## Sarvam models
- Saaras v4: speech recognition in 22 Indian languages + English.
- Sarvam-Translate v1: text translation in 22 Indian languages + English.
- Sarvam-105B Conversations: structured chat model; documented support set is 10 Indian languages + English.
