from __future__ import annotations
import os, json, html , uuid
from pathlib import Path
import streamlit as st
from dotenv import load_dotenv
from services.sarvam import LANGUAGES, LLM_LANGUAGES, MODEL_ASR, MODEL_LLM, analyze_incident, transcribe_audio, compare_witness_statements
from services.legal_reference import search_references, lookup_legacy_section
from services.exports import incident_text, fir_text, full_json

ROOT=Path(__file__).parent
load_dotenv(ROOT/".env")
st.set_page_config(page_title="Sakshya AI",page_icon="⚖️",layout="wide")

st.markdown("""<style>
:root{color-scheme:dark} .stApp{background:#0b1220;color:#e5e7eb}
.block-container{max-width:1250px;padding-top:2rem;padding-bottom:3rem}
.hero{background:linear-gradient(120deg,#111c30,#12313b);border:1px solid #24465a;border-radius:18px;padding:26px 30px;margin-bottom:18px}
.hero h1{font-size:2.35rem;margin:0;color:#f8fafc}.hero p{color:#a8c5d0;margin:.45rem 0 0}
.notice{background:#332b18;border:1px solid #7c6228;padding:13px 16px;border-radius:10px;color:#f8e7b5;margin:14px 0}
.small-muted{color:#9ca3af;font-size:.9rem}
div[data-testid="stMetric"]{background:#111c30;border:1px solid #24354d;padding:12px;border-radius:12px}
</style>""",unsafe_allow_html=True)

def api_key():
    key=os.getenv("SARVAM_API_KEY","").strip()
    try:
        if not key: key=st.secrets.get("SARVAM_API_KEY","").strip()
    except Exception: pass
    return key

key=api_key()
if "narrative" not in st.session_state: st.session_state.narrative=""
if "report" not in st.session_state: st.session_state.report=None
if "witness_comparison" not in st.session_state: st.session_state.witness_comparison=None
if "transcript_language" not in st.session_state: st.session_state.transcript_language=None
if "pending_transcript" in st.session_state:
    st.session_state.narrative = st.session_state.pop("pending_transcript")

st.markdown('<div class="hero"><h1>⚖️ Sakshya AI</h1><p>From spoken account to structured incident report and draft FIR statement.</p><p class="small-muted">Multilingual incident documentation • Sarvam AI • Human-reviewed outputs</p></div>',unsafe_allow_html=True)
st.markdown('<div class="notice"><b>Responsible-use notice:</b> Sakshya AI organizes information supplied by the user. It does not verify allegations, determine guilt, assess credibility, decide whether an FIR must be registered, or replace legal advice or police authority. All generated material is a draft requiring human review.</div>',unsafe_allow_html=True)

with st.sidebar:
    st.header("Configuration")
    entered=st.text_input("Sarvam API key",value=key,type="password",help="Prefer SARVAM_API_KEY in .env or Streamlit secrets.")
    active_key=entered.strip()
    demo=st.toggle("Demo mode (fictional scenario only)",value=False)
    st.divider(); st.subheader("Language support")
    st.caption("23 languages via Saaras v4 speech recognition and Sarvam Translate. Sarvam-105B directly supports 11 listed languages; the other 12 use translation to English before analysis.")
    st.caption(f"Analysis model: {MODEL_LLM}\nSpeech model: {MODEL_ASR}")
    st.divider(); st.caption("No uploaded narrative is saved to a database. Avoid entering real sensitive case information in this prototype.")

c1,c2=st.columns([2,1])
with c1:
    language=st.selectbox("Narrator's language",list(LANGUAGES.keys()),index=list(LANGUAGES.keys()).index("English"))
with c2:
    st.selectbox("Report language",["English (working draft)","Original language (narrative retained)"],index=0,disabled=True,help="The structured legal draft is currently generated in English to avoid unsupported legal translation claims.")

scenario=("Yesterday evening, around 7:30 PM, I was near the main gate of a college in Pune. I saw a person wearing a dark jacket arguing with a delivery rider. A few minutes later, I heard a loud noise and noticed that the rider had fallen. I did not see exactly what caused the fall. Another person standing nearby called for help. I left after the ambulance arrived.")
sc1,sc2=st.columns([1,5])
with sc1:
    if st.button("Load fictional Pune scenario",use_container_width=True):
        st.session_state.narrative=scenario; st.session_state.report=None
with sc2:
    st.caption("Fictional demonstration only. This example deliberately preserves uncertainty about the cause of the fall.")

if st.session_state.get("transcription_notice"):
    st.success(st.session_state.pop("transcription_notice"))
st.subheader("1. Incident narrative")
st.text_area("Type the account in the selected language",key="narrative",height=190,placeholder="Describe what you personally saw, heard, experienced, or were told. Keep uncertainty explicit.")

with st.expander("🎙️ Transcribe an audio statement"):
    audio=st.file_uploader("Audio file",type=["wav","mp3","m4a","aac","ogg","flac","webm","mp4","amr","opus"])
    st.caption("Saaras v4 supports the 23-language set and automatic language detection. This prototype uses the selected language. The REST transcription endpoint has a short-audio limit (about 30 seconds); longer recordings need a future batch-transcription workflow.")
    if audio is not None:
        st.audio(audio)
        if st.button("Transcribe with Saaras v4",disabled=not active_key):
            try:
                with st.spinner("Transcribing with Sarvam Saaras v4…"):
                    transcript,detected=transcribe_audio(audio,language,active_key)
                st.session_state.pending_transcript=transcript
                st.session_state.transcript_language=detected
                st.session_state.transcription_notice=f"Transcription complete. Detected language: {detected or 'not returned'}. Review and correct the transcript before analysis."
                st.rerun()
            except Exception as e: st.error(f"Transcription failed: {type(e).__name__}: {e}")

st.subheader("2. Generate structured documentation")
if demo:
    st.info("Demo mode only processes the built-in fictional Pune scenario. It will not return a precomputed report for an unrelated narrative.")
if st.button("Analyze incident & draft FIR statement",type="primary",use_container_width=True):
    narrative=st.session_state.narrative.strip()
    if not narrative: st.error("Enter an incident narrative first.")
    elif demo:
        if narrative != scenario: st.error("Demo mode is limited to the built-in fictional scenario. Turn off Demo mode and configure a Sarvam key to analyze other narratives.")
        else:
            st.warning("Demo mode does not call Sarvam. Use live mode for an actual model-generated report.")
            st.session_state.report={"incident_summary":"Fictional demo scenario loaded. No live AI analysis was performed.","reported_events":[],"people_mentioned":[],"locations_mentioned":[],"dates_and_times":[],"missing_information":["Exact date and time","Identity and contact details of people, if known","Exact location"],"clarification_questions":["What date did this occur?","Can you identify the exact location?","Did you personally observe what caused the rider to fall?"],"potential_inconsistencies":[],"translated_summary":"","legal_review":{"assessment":"Requires qualified legal review","potential_issues_for_review":[]},"draft_fir":{"first_information_contents":narrative},"original_narrative":narrative,"demo":True}
    elif not active_key: st.error("No Sarvam API key found. Add SARVAM_API_KEY to .env or enter it in the sidebar. No unrelated fallback report will be shown.")
    else:
        try:
            with st.spinner("Processing narrative with Sarvam. Extended languages may require translation before analysis…"):
                report=analyze_incident(narrative,language,active_key)
                report["report_id"]=uuid.uuid4().hex[:8]
            report["selected_language"]=language
            st.session_state.report=report
            st.success("Analysis completed. Review every extracted detail against the original narrative.")
        except Exception as e:
            st.session_state.report=None
            st.error(f"Analysis failed: {type(e).__name__}: {e}")
            st.caption("No demo result was substituted. Correct the input or retry after checking the API key, model access, credits and connection.")

report=st.session_state.report
if report:
    st.divider(); st.header("3. Incident documentation")
    if report.get("demo"): st.warning("DEMO OUTPUT — not generated by Sarvam")
    else:
        st.success(f"Live Sarvam analysis • {report.get('selected_language','')} • {report.get('analysis_language','')}")
        if report.get("translation_used"): st.warning("This language was translated into English before LLM analysis. Translation may alter nuance; compare all details with the original account.")
    grounding=report.get("grounding") or {}
    if grounding.get("checked") and grounding.get("ungrounded"):
        st.warning(f"{len(grounding['ungrounded'])} source excerpt(s) could not be found verbatim in the narrative and may be paraphrased or invented. Verify before relying on them.")
    elif grounding.get("checked"):
        st.caption("✓ All source excerpts were found verbatim in the narrative.")
    elif grounding.get("reason"):
        st.caption(grounding["reason"])
    st.markdown("**Original narrative**")
    st.write(report.get("original_narrative",""))
    st.markdown("**Neutral incident summary**")
    st.info(report.get("incident_summary","Not generated"))
    assessment=report.get("incident_assessment",{})
    st.subheader("Preliminary incident severity & legal triage")
    st.caption("This is a descriptive triage label based on the account, not a legal finding, offence classification or determination of guilt.")
    sev=assessment.get("severity_level","Undetermined")
    sev_color={"Critical":"#b91c1c","High":"#c2410c","Moderate":"#a16207","Low":"#166534"}.get(sev,"#475569")
    st.markdown(f"<div style='border:1px solid {sev_color};border-left:6px solid {sev_color};border-radius:10px;padding:14px 16px;background:#111827'><b>PRELIMINARY SEVERITY: {sev.upper()}</b><br><span style='color:#cbd5e1'>{html.escape(str(assessment.get('severity_basis') or 'Insufficient information to assess severity.'))}</span></div>",unsafe_allow_html=True)
    a1,a2,a3=st.columns(3)
    a1.metric("Injury status",assessment.get("injury_status") or "Not specified")
    a2.metric("Immediate danger",assessment.get("immediate_danger") or "Not specified")
    a3.metric("Cognizable status","Not determined")
    st.warning("FIR registration / cognizable classification is not determined by Sakshya AI. A qualified police/legal reviewer must assess the complete facts and applicable law.")
    for issue in assessment.get("potential_legal_issues",[]): st.write("- "+str(issue))
    if report.get("translated_summary"): 
        with st.expander("English summary / translation"): st.write(report["translated_summary"])
    m1,m2,m3,m4=st.columns(4)
    m1.metric("Events",len(report.get("reported_events",[]))); m2.metric("People",len(report.get("people_mentioned",[])))
    m3.metric("Locations",len(report.get("locations_mentioned",[]))); m4.metric("Questions",len(report.get("clarification_questions",[])))
    t1,t2,t3,t4=st.tabs(["Event timeline","Clarifications & review","Draft FIR statement","Exports"])
    with t1:
        events=report.get("reported_events",[])
        if not events: st.caption("No events were extracted.")
        for i,e in enumerate(events,1):
            with st.container(border=True):
                st.markdown(f"**Event {i}: {e.get('event_description','Not described')}**")
                st.caption(f"Date: {e.get('date') or 'Not specified'} · Time: {e.get('time') or 'Not specified'} · Location: {e.get('location') or 'Not specified'}")
                if e.get("people_mentioned"): st.write("People mentioned:",", ".join(e["people_mentioned"]))
                if e.get("source_excerpt"):
                    st.caption("Translated excerpt — verify against original" if e.get("source_excerpt_is_translation") else "Source excerpt")
                    st.write(f"> {e['source_excerpt']}")
        st.caption("Undated events are shown in the order reported, not asserted to be chronologically verified.")
    with t2:
        left,right=st.columns(2)
        with left:
            st.markdown("**Missing information**")
            for x in report.get("missing_information",[]): st.write("- "+str(x))
            st.markdown("**Neutral clarification questions**")
            for i,x in enumerate(report.get("clarification_questions",[]),1): st.checkbox(str(x),key=f"clarify_{report.get('report_id','demo')}_{i}")
        with right:
            st.markdown("**Potential inconsistencies / ambiguities**")
            flags=report.get("potential_inconsistencies",[])
            if flags:
                for x in flags: st.warning(str(x)+" — Requires human review")
            else: st.caption("No potential inconsistency was returned. This does not verify the account.")
    with t3:
        st.warning("DRAFT ONLY — This is not an official FIR, does not assign an FIR number, and does not establish that an offence is cognizable or that an FIR must be registered.")
        fir=report.get("draft_fir",{})
        legal=report.get("legal_review",{})
        st.markdown("**Legal review status:** Requires qualified legal review")
        for x in legal.get("potential_issues_for_review",[]): st.write("- "+str(x))
        st.markdown("**Draft first-information contents**")
        contents=st.text_area("Editable draft",value=fir.get("first_information_contents") or report.get("original_narrative",""),height=220,key=f"fir_contents_{report.get('report_id','demo')}")
        st.markdown("**Administrative fields — left blank unless supplied and verified**")
        f1,f2,f3=st.columns(3)
        with f1: district=st.text_input("District",value=fir.get("district") or "")
        with f2: police_station=st.text_input("Police station",value=fir.get("police_station") or "")
        with f3: informant=st.text_input("Informant name",value=(fir.get("complainant_informant") or {}).get("name") or "")
        # Reflect only user-confirmed edits in export; no generated official identifiers.
        report["draft_fir"]["first_information_contents"]=contents
        report["draft_fir"]["district"]=district or None
        report["draft_fir"]["police_station"]=police_station or None
        report["draft_fir"].setdefault("complainant_informant",{})["name"]=informant or None
        st.caption("Legal provisions are intentionally not auto-filled as authoritative conclusions. A qualified reviewer must determine the applicable law and sections.")
    with t4:
        st.download_button("Download incident report (.txt)",incident_text(report),file_name="sakshya_incident_report_draft.txt",mime="text/plain",use_container_width=True)
        st.download_button("Download draft FIR statement (.txt)",fir_text(report),file_name="sakshya_draft_fir_statement.txt",mime="text/plain",use_container_width=True)
        st.download_button("Download complete data (.json)",full_json(report),file_name="sakshya_incident_data.json",mime="application/json",use_container_width=True)
        st.caption("Exports are drafts and should be checked against the original narrative before use.")

st.divider()
st.header("4. Multi-witness comparison")
st.write("Compare separate accounts of the same incident. Sakshya identifies shared points, differences, timeline conflicts and neutral follow-up questions. It never ranks witness credibility.")
with st.expander("Add witness statements", expanded=False):
    witness_texts={}
    witness_languages={}
    for idx in range(1,6):
        with st.container(border=True):
            name=st.text_input(f"Witness {idx} label",value=f"Witness {idx}",key=f"witness_name_{idx}")
            witness_language=st.selectbox(f"Witness {idx} language",list(LANGUAGES.keys()),index=list(LANGUAGES.keys()).index("English"),key=f"witness_language_{idx}")
            statement=st.text_area(f"Witness {idx} statement",height=110,key=f"witness_statement_{idx}",placeholder="Paste or type this witness's statement. Keep each witness separate.")
            if statement.strip():
                label=name.strip() or f"Witness {idx}"
                if label in witness_texts: label=f"{label} ({idx})"
                witness_texts[label]=statement.strip()
                witness_languages[label]=witness_language
    if st.button("Compare witness statements",type="primary",disabled=not active_key or len(witness_texts)<2):
        try:
            with st.spinner("Comparing statements with Sarvam AI…"):
                st.session_state.witness_comparison=compare_witness_statements(witness_texts,active_key,witness_languages)
            st.success("Comparison generated. Check every quote against the original statements.")
        except Exception as e:
            st.session_state.witness_comparison=None
            st.error(f"Comparison failed: {type(e).__name__}: {e}")
    if not active_key: st.caption("Enter your Sarvam API key to run a live comparison. No mock comparison is substituted.")
    if len(witness_texts)<2: st.caption("At least two non-empty statements are required.")

comparison=st.session_state.get("witness_comparison")
if comparison:
    st.subheader("Witness comparison results")
    st.warning(comparison.get("limitations","Textual comparison only; human review required."))
    if comparison.get("translated_witnesses"):
        st.info("These statements were translated to English before comparison: "+", ".join(comparison["translated_witnesses"])+". Review each result against the original language statement.")
    with st.expander("Original statements supplied for comparison"):
        for witness, original in comparison.get("original_statements",{}).items():
            st.markdown(f"**{witness} ({comparison.get('source_languages',{}).get(witness,'Unknown')})**")
            st.write(original)
    st.download_button("Download witness comparison (.json)",full_json(comparison),file_name="sakshya_witness_comparison.json",mime="application/json")
    ct1,ct2,ct3,ct4=st.tabs(["Shared points","Differences","Timeline","Follow-up questions"])
    with ct1:
        for item in comparison.get("shared_points",[]):
            st.markdown(f"**{item.get('point','')}** · {', '.join(item.get('witnesses',[]))}")
            for q in item.get("source_quotes",[]): st.caption(f"> {q}")
    with ct2:
        for item in comparison.get("differences",[]):
            with st.container(border=True):
                st.markdown(f"**{item.get('topic','Difference')}**")
                for account in item.get("accounts",[]):
                    st.write(f"**{account.get('witness','Witness')}:** {account.get('account','')}")
                    if account.get("source_quote"): st.caption(f"> {account['source_quote']}")
                st.caption(item.get("why_review_needed","Requires human review"))
    with ct3:
        for item in comparison.get("timeline_comparison",[]):
            st.markdown(f"**{item.get('event','Event')}** · {item.get('time_status','Unspecified')}")
            for account in item.get("witness_accounts",[]): st.write("- "+str(account))
    with ct4:
        for item in comparison.get("unknowns_and_followups",[]):
            st.write("- "+item.get("question", ""))
            st.caption(item.get("reason", ""))

st.divider()
st.header("5. Legal reference assistant")
st.write("Search a small curated index of statutory references. Results link to primary legal sources; this is a reference finder, not a legal opinion or offence-classification engine.")
q1,q2=st.columns([3,1])
with q1: legal_query=st.text_input("Search legal topics or sections",placeholder="e.g. FIR registration, hurt, wrongful restraint, IPC 323")
with q2: legacy_act=st.selectbox("Legacy law",["None","IPC","CrPC"])
if legal_query.strip():
    results=search_references(legal_query)
    if results:
        for item in results:
            with st.container(border=True):
                st.markdown(f"**{item['act']} — Section {item['section']}: {item['title']}**")
                st.write(item['summary'])
                st.caption(item['note'])
                st.markdown(f"[Open primary statute source]({item['url']})")
    else: st.info("No matching entry in the current curated index. Do not infer that no relevant law exists.")
if legacy_act in {"IPC","CrPC"}:
    old_section=st.text_input(f"{legacy_act} section number",key="legacy_section")
    if old_section.strip():
        mapping=lookup_legacy_section(legacy_act,old_section)
        if mapping: st.info(f"Reference mapping: {mapping['successor']}. {mapping['note']}")
        else: st.warning("No mapping is included in this small index. Consult the full repeal/savings and comparative provisions; do not guess a successor section.")
st.caption("Reference index is intentionally limited. Check the complete statute, amendments, commencement and transitional provisions with a qualified legal professional.")

st.divider()
st.caption("Sakshya AI • Prototype • No official police affiliation • Powered by Sarvam AI")
