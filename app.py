from __future__ import annotations
import os, html, uuid
from pathlib import Path
import streamlit as st
from dotenv import load_dotenv
from services.sarvam import LANGUAGES, LLM_LANGUAGES, MODEL_ASR, MODEL_LLM, analyze_incident, transcribe_audio, compare_witness_statements
from services.legal_reference import search_references, lookup_legacy_section
from services.legal_analysis import analyze_legal_elements
from services.exports import incident_text, fir_text, full_json
from services.evidence_register import item_review_flags, register_csv, register_json
from services.grounding import check_excerpts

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
if "scene_items" not in st.session_state: st.session_state.scene_items=[]
if "pending_transcript" in st.session_state:
    st.session_state.narrative = st.session_state.pop("pending_transcript")

st.markdown('<div class="hero"><h1>⚖️ Sakshya AI</h1><p>Turn incident accounts into reviewable timelines, witness comparisons, and scene notes.</p><p class="small-muted">Multilingual investigation support • Source-linked facts • Human-reviewed outputs</p></div>',unsafe_allow_html=True)
st.markdown('<div class="notice"><b>Responsible-use notice:</b> Sakshya AI organizes information supplied by the user. It does not verify allegations, determine guilt, assess credibility, decide whether an FIR must be registered, or replace legal advice or police authority. When live features are used, narratives and audio are transmitted to the Sarvam AI API for processing. This prototype does not save case records to an application database. Do not submit real sensitive case data.</div>',unsafe_allow_html=True)

with st.sidebar:
    st.header("Configuration")
    entered=st.text_input("Sarvam API key",value=key,type="password",help="Prefer SARVAM_API_KEY in .env or Streamlit secrets.")
    active_key=entered.strip()
    demo=st.toggle("Demo mode (fictional scenario only)",value=False)
    st.divider(); st.subheader("Language support")
    st.caption("23 languages via Saaras v4 speech recognition and Sarvam Translate. Sarvam-105B directly supports 11 listed languages; the other 12 use translation to English before analysis.")
    st.caption(f"Analysis model: {MODEL_LLM}\nSpeech model: {MODEL_ASR}")
    st.divider(); st.caption("Live narratives/audio are sent to Sarvam AI for processing. The app has no case database or access-control layer; use fictional data only.")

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
    st.caption("Saaras v4 supports 22 Indian languages plus English. This prototype sends the language selected above. The synchronous REST endpoint accepts audio up to 30 seconds; longer recordings need a future batch-transcription workflow.")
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
    # Clear any previous output before validating the new request. A failed run
    # must never leave an older report looking like the result for new input.
    st.session_state.report = None
    narrative=st.session_state.narrative.strip()
    if not narrative: st.error("Enter an incident narrative first.")
    elif demo:
        if narrative != scenario: st.error("Demo mode is limited to the built-in fictional scenario. Turn off Demo mode and configure a Sarvam key to analyze other narratives.")
        else:
            st.warning("Demo mode does not call Sarvam. Use live mode for an actual model-generated report.")
            st.session_state.report={"incident_summary":"In this fictional account, the narrator reports seeing an argument near a college gate, then hearing a loud noise and noticing a delivery rider had fallen. The narrator says they did not see what caused the fall. Another person called for help; the narrator left after an ambulance arrived.",
                "reported_events":[
                    {"event_description":"The narrator reports seeing a person in a dark jacket arguing with a delivery rider.","date":None,"time":"Around 7:30 PM (yesterday evening, as reported)","location":"Near the main gate of a college in Pune","people_mentioned":["Person wearing a dark jacket","Delivery rider"],"source_excerpt":"I saw a person wearing a dark jacket arguing with a delivery rider.","source_excerpt_is_translation":False},
                    {"event_description":"A few minutes later, the narrator heard a loud noise and noticed the rider had fallen. The narrator did not see what caused the fall.","date":None,"time":"A few minutes after the argument (as reported)","location":"Near the main gate of a college in Pune","people_mentioned":["Delivery rider"],"source_excerpt":"A few minutes later, I heard a loud noise and noticed that the rider had fallen. I did not see exactly what caused the fall.","source_excerpt_is_translation":False},
                    {"event_description":"The narrator reports that another person called for help; an ambulance later arrived.","date":None,"time":None,"location":None,"people_mentioned":["Another person","Delivery rider"],"source_excerpt":"Another person standing nearby called for help. I left after the ambulance arrived.","source_excerpt_is_translation":False}],
                "people_mentioned":["Person wearing a dark jacket","Delivery rider","Another person","Narrator"],"locations_mentioned":["Near the main gate of a college in Pune"],"dates_and_times":["Yesterday evening","Around 7:30 PM","A few minutes later"],
                "missing_information":["Exact calendar date","Exact college and gate location","Whether the rider was injured and any confirmed condition","What caused the rider to fall (the narrator did not see this)","Identities or contact details of other people, if known"],
                "clarification_questions":["Can you identify the exact college and gate?","What was the calendar date?","What did you personally observe after the rider fell?","Did you speak with the person who called for help?"],
                "potential_inconsistencies":[],"translated_summary":"","incident_assessment":{"severity_level":"Undetermined","severity_basis":"The account says the rider fell but does not report an injury or current danger.","injury_status":"Not specified","immediate_danger":"Not specified","cognizable_status":"Not determined","fir_guidance":"Requires qualified legal review","potential_legal_issues":[]},
                "legal_review":{"assessment":"Requires qualified legal review","potential_issues_for_review":[]},"draft_fir":{"first_information_contents":narrative},"original_narrative":narrative,"demo":True}
            st.session_state.report["grounding"]=check_excerpts(st.session_state.report["reported_events"],narrative,False)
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
    report_language = report.get("selected_language")
    report_is_stale = (
        report.get("original_narrative", "") != st.session_state.narrative.strip()
        or (report_language is not None and report_language != language)
    )
    if report_is_stale:
        st.warning("The displayed report was generated from an earlier narrative or language selection. Re-run analysis before treating it as current.")
    st.divider(); st.header("3. Incident documentation")
    if report.get("demo"): st.warning("DEMO OUTPUT — not generated by Sarvam")
    else:
        st.success(f"Live Sarvam analysis • {report.get('selected_language','')} • {report.get('analysis_language','')}")
        if report.get("translation_used"): st.warning("This language was translated into English before LLM analysis. Translation may alter nuance; compare all details with the original account.")
    grounding=report.get("grounding") or {}
    if grounding.get("checked") and (grounding.get("ungrounded") or grounding.get("missing")):
        st.warning(
            f"Source-quote check: {len(grounding.get('ungrounded', []))} excerpt(s) did not match "
            f"and {len(grounding.get('missing', []))} event(s) had no excerpt. Review these events against the original narrative."
        )
    elif grounding.get("checked"):
        st.caption("Automated text matching found the returned event excerpts in the original narrative. This does not verify the event descriptions or the underlying account.")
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
st.header("4. Scene documentation & evidence register")
st.write("Record neutral observations about potential items and document custody handoffs. This is a working note-taking aid, not evidence authentication or a validated chain-of-custody system.")
st.warning("Use only fictional or appropriately authorized information. Follow applicable scene safety, evidence handling, consent, and agency procedures; this tool does not guide collection or preservation. Records stay in this browser session and are lost when the session ends unless exported.")
if demo and st.button("Load fictional scene item",disabled=any(x.get("item_id")=="DEMO-ITEM-01" for x in st.session_state.scene_items)):
    st.session_state.scene_items.append({"item_id":"DEMO-ITEM-01","observed_at":"Fictional example — time not specified","description":"Fictional example: dark-colored object visible near the gate; identity and relevance not established.","found_location":"Fictional college gate area","documented_by":"Demo user","condition_notes":"Example only. No real item, image, or scene was examined.","packaging_or_seal_reference":"","storage_location":"","custody_events":[]})
    st.rerun()
with st.expander("Add a scene item", expanded=not st.session_state.scene_items):
    with st.form("scene_item_form", clear_on_submit=True):
        e1,e2=st.columns(2)
        item_id=e1.text_input("Item / reference ID",placeholder="e.g. ITEM-01")
        observed_at=e2.text_input("Observed date and time",placeholder="User-entered; include timezone if known")
        description=st.text_area("Neutral description",placeholder="Describe only what is visible or reported. Avoid conclusions about source, ownership, or significance.")
        e3,e4=st.columns(2)
        found_location=e3.text_input("Observed location",placeholder="Specific location as documented")
        documented_by=e4.text_input("Documented by",placeholder="Name or role, as appropriate")
        condition_notes=st.text_area("Condition / context notes",placeholder="Visible condition, context, or uncertainty; distinguish observation from reported information.")
        e5,e6=st.columns(2)
        seal_ref=e5.text_input("Packaging / seal reference",placeholder="If applicable and recorded by authorized personnel")
        storage=e6.text_input("Storage location reference",placeholder="If applicable")
        add_item=st.form_submit_button("Add item to session register",type="primary")
    if add_item:
        if not item_id.strip() or any(x.get("item_id", "").casefold()==item_id.strip().casefold() for x in st.session_state.scene_items):
            st.error("Enter a unique item / reference ID.")
        else:
            st.session_state.scene_items.append({"item_id":item_id.strip(),"observed_at":observed_at.strip(),
                "description":description.strip(),"found_location":found_location.strip(),"documented_by":documented_by.strip(),
                "condition_notes":condition_notes.strip(),"packaging_or_seal_reference":seal_ref.strip(),
                "storage_location":storage.strip(),"custody_events":[]})
            st.rerun()
if st.session_state.scene_items:
    st.caption(f"{len(st.session_state.scene_items)} item(s) in this session")
    for ix,item in enumerate(st.session_state.scene_items):
        with st.container(border=True):
            st.markdown(f"**{item['item_id']}** · {item.get('description') or 'Description not entered'}")
            st.write(f"Observed location: {item.get('found_location') or 'Not entered'} · Observed at: {item.get('observed_at') or 'Not entered'}")
            flags=item_review_flags(item)
            if flags: st.warning("Documentation fields to review: " + ", ".join(flags))
            else: st.caption("Core documentation fields are filled. This does not verify the record or item.")
            if item.get("condition_notes"): st.caption("Notes: " + item["condition_notes"])
            st.caption(f"Documented by: {item.get('documented_by') or 'Not entered'} · Packaging/seal ref: {item.get('packaging_or_seal_reference') or 'Not entered'} · Storage ref: {item.get('storage_location') or 'Not entered'}")
            with st.expander(f"Custody handoffs ({len(item.get('custody_events', []))})"):
                for event in item.get("custody_events", []):
                    st.write(f"{event.get('recorded_at') or 'Time not entered'} · {event.get('from_person') or 'Unknown'} → {event.get('to_person') or 'Unknown'} · {event.get('purpose') or 'Purpose not entered'}")
                with st.form(f"custody_form_{ix}"):
                    h1,h2=st.columns(2)
                    from_person=h1.text_input("Handed over by",key=f"custody_from_{ix}")
                    to_person=h2.text_input("Received by",key=f"custody_to_{ix}")
                    recorded_at=st.text_input("Handoff date/time",key=f"custody_at_{ix}",placeholder="User-entered; include timezone if known")
                    purpose=st.text_input("Purpose / destination",key=f"custody_purpose_{ix}")
                    add_handoff=st.form_submit_button("Record handoff")
                if add_handoff:
                    item.setdefault("custody_events",[]).append({"event_id":f"{item['item_id']}-H{len(item.get('custody_events', []))+1}",
                        "from_person":from_person.strip(),"to_person":to_person.strip(),"recorded_at":recorded_at.strip(),"purpose":purpose.strip()})
                    st.rerun()
    d1,d2=st.columns(2)
    d1.download_button("Download register (.json)",register_json(st.session_state.scene_items),file_name="sakshya_scene_register_draft.json",mime="application/json",use_container_width=True)
    d2.download_button("Download register (.csv)",register_csv(st.session_state.scene_items),file_name="sakshya_scene_register_draft.csv",mime="text/csv",use_container_width=True)
    if st.button("Clear this session's scene register"):
        st.session_state.scene_items=[]
        st.rerun()

st.divider()
st.header("5. Multi-witness comparison")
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
    comparison_is_stale = comparison.get("original_statements", {}) != witness_texts
    if comparison_is_stale:
        st.warning("These comparison results were generated from earlier witness statements. Re-run the comparison after editing the inputs.")
    st.subheader("Witness comparison results")
    st.warning(comparison.get("limitations","Textual comparison only; human review required."))
    quote_check = comparison.get("quote_grounding", {})
    if quote_check.get("checked") and quote_check.get("total", 0):
        if quote_check.get("unverified"):
            st.warning(f"{len(quote_check['unverified'])} of {quote_check['total']} model-labelled source quotations could not be matched to the submitted statement text. Verify or discard them.")
            with st.expander("Review unmatched quotations"):
                for item in quote_check["unverified"]:
                    st.write(f"{item.get('path', 'Quote')}: {item.get('quote', '')}")
        else:
            st.caption(f"Automated text matching found all {quote_check['verified']} returned source quotations in the submitted statement text. This does not establish truth or correct attribution.")
    elif quote_check.get("checked"):
        st.caption("No source quotations were returned for automatic text matching.")
    if comparison.get("translated_witnesses"):
        st.info("These statements were translated to English before comparison: "+", ".join(comparison["translated_witnesses"])+". Review each result against the original language statement.")
    with st.expander("Original statements supplied for comparison"):
        for witness, original in comparison.get("original_statements",{}).items():
            st.markdown(f"**{witness} ({comparison.get('source_languages',{}).get(witness,'Unknown')})**")
            st.write(original)
    st.download_button("Download witness comparison (.json)",full_json(comparison),file_name="sakshya_witness_comparison.json",mime="application/json")
    ct1,ct2,ct3,ct4,ct5=st.tabs(["Shared points","Differences","Timeline","Unique observations","Follow-up questions"])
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
        unique = comparison.get("unique_observations", [])
        if not unique: st.caption("No unique observations were returned.")
        for item in unique:
            st.markdown(f"**{item.get('witness', 'Witness')}:** {item.get('observation', '')}")
            if item.get("source_quote"):
                st.caption(f"> {item['source_quote']}")
    with ct5:
        for item in comparison.get("unknowns_and_followups",[]):
            st.write("- "+item.get("question", ""))
            st.caption(item.get("reason", ""))
            if item.get("ask_witnesses"):
                st.caption("Ask: " + ", ".join(item["ask_witnesses"]))

st.divider()
st.header("6. Legal reference & element review")
st.write("Search a curated, source-linked catalogue of BNS, BNSS and BSA references. The element review maps reported text to a checklist for human review; it does not decide that an offence occurred.")

with st.expander("Element-based legal issue spotting", expanded=True):
    st.warning("Prototype legal information only. The narrative is sent to Sarvam AI for translation/analysis when you run this feature. Do not use real sensitive case data. This does not determine an offence, cognizability, bailability, FIR duty, guilt or legal liability.")
    offence_date = st.text_input("Reported incident date (YYYY-MM-DD; leave blank if unknown)", placeholder="e.g. 2025-04-18", key="legal_offence_date")
    if st.button("Review statutory elements against this narrative", disabled=not active_key, use_container_width=True):
        st.session_state.pop("legal_element_result", None)
        current_narrative = st.session_state.get("narrative", "").strip()
        if not current_narrative:
            st.error("Enter an incident narrative before running legal element review.")
        else:
            try:
                with st.spinner("Retrieving curated provisions and checking reported facts against their elements…"):
                    legal_result = analyze_legal_elements(
                        current_narrative, language, active_key, offence_date.strip() or None
                    )
                st.session_state.legal_element_result = legal_result
                st.session_state.legal_element_source = current_narrative
                st.session_state.legal_element_language = language
                st.session_state.legal_element_date = offence_date.strip()
            except Exception as exc:
                st.session_state.pop("legal_element_result", None)
                st.error(f"Legal element review failed: {type(exc).__name__}: {exc}")
    if not active_key:
        st.caption("Configure a Sarvam API key to run element-based review.")
    legal_result = st.session_state.get("legal_element_result")
    if legal_result:
        if (st.session_state.get("legal_element_source") != st.session_state.get("narrative", "").strip()
                or st.session_state.get("legal_element_language") != language
                or st.session_state.get("legal_element_date") != offence_date.strip()):
            st.warning("This legal element review belongs to an earlier narrative or language selection. Run it again before relying on the display.")
        applicability = legal_result.get("applicability", {})
        st.info(applicability.get("message", "Legal regime applicability requires review."))
        if legal_result.get("provision_assessments"):
            st.caption("Statuses describe only what the supplied narrative reports. They are not findings that an element is legally proved.")
            for assessment in legal_result["provision_assessments"]:
                with st.container(border=True):
                    st.markdown(f"**{assessment['act']} — Section {assessment['section']}: {assessment['title']}**")
                    st.write(assessment["summary"])
                    st.markdown(f"[Open official statutory source]({assessment['url']})")
                    for element in assessment["elements"]:
                        st.markdown(f"**{element['element_id']} — {element['status'].replace('_', ' ').title()}**")
                        st.write(element["element_description"])
                        if element.get("source_excerpt"):
                            quote_label = "English translation of source excerpt" if element.get("source_excerpt_is_translation") else "Matched source excerpt"
                            st.caption(quote_label)
                            st.write(f"> {element['source_excerpt']}")
                        if element.get("explanation"):
                            st.caption(element["explanation"])
                        if element.get("follow_up_question"):
                            st.write("Review question: " + element["follow_up_question"])
                    if assessment.get("overall_observation"):
                        st.caption(assessment["overall_observation"])
        else:
            st.info("No element checklist was generated from the limited catalogue. This does not mean no law applies.")
        if legal_result.get("cross_cutting_gaps"):
            st.markdown("**Cross-cutting factual gaps**")
            for gap in legal_result["cross_cutting_gaps"]:
                st.write("- " + gap)
        st.caption(legal_result.get("source_excerpt_note", ""))
        st.warning(legal_result.get("limitations", "Human legal review is required."))

q1,q2=st.columns([3,1])
with q1: legal_query=st.text_input("Search legal topics or sections",placeholder="e.g. FIR registration, hurt, wrongful restraint, IPC 323")
with q2: legal_category=st.selectbox("Reference type",["All","Offence elements","Procedure","Evidence","Definition","Precedent"],index=0)
category_map={"All":None,"Offence elements":"offence","Procedure":"procedure","Evidence":"evidence","Definition":"definition","Precedent":"precedent"}
legacy_act=st.selectbox("Legacy comparative lookup",["None","IPC","CrPC"],index=0)
if legal_query.strip():
    results=search_references(legal_query, category=category_map[legal_category])
    if results:
        for item in results:
            with st.container(border=True):
                st.markdown(f"**{item['act']} — Section {item['section']}: {item['title']}**")
                st.write(item['summary'])
                st.caption(item['note'])
                st.markdown(f"[Open official primary source]({item['url']})")
                if item.get("elements"):
                    with st.expander("Statutory element checklist and review questions"):
                        for element in item["elements"]:
                            st.markdown(f"**{element['id']}** — {element['description']}")
                            for question in element["review_prompts"]:
                                st.write("- " + question)
    else: st.info("No matching entry in the current curated index. Do not infer that no relevant law exists.")
if legacy_act in {"IPC","CrPC"}:
    old_section=st.text_input(f"{legacy_act} section number",key="legacy_section")
    if old_section.strip():
        mapping=lookup_legacy_section(legacy_act,old_section)
        if mapping: st.info(f"Comparative search aid: {mapping['successor']}. {mapping['note']}")
        else: st.warning("No mapping is included in this curated index. Consult the full repeal/savings and comparative provisions; do not guess a successor section.")
st.caption("Catalogue scope is deliberately limited. Check the complete current statute, amendments, commencement, schedules, state rules and transitional provisions with a qualified Indian legal professional.")

st.divider()
st.caption("Sakshya AI • Prototype • No official police affiliation • Powered by Sarvam AI")
