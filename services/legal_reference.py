"""Curated, source-linked Indian criminal-law reference catalogue.

This is a retrieval aid and element checklist, not a legal opinion engine.
The statutory text remains authoritative; applicability and interpretation
must be checked by a qualified Indian legal professional.
"""
from __future__ import annotations

import re
import math
from datetime import date

BNS_URL = "https://www.indiacode.nic.in/bitstream/123456789/20062/1/a2023-45.pdf"
BNSS_URL = "https://www.indiacode.nic.in/bitstream/123456789/21920/1/the_bharatiya_nagarik_suraksha_sanhita%2C_2023.pdf"
BSA_URL = "https://www.indiacode.nic.in/indiacode/bitstream/123456789/20063/1/a2023-47.pdf"
LALITA_KUMARI_URL = "https://mphc.gov.in/PDF/web_pdf/JJC/UPLOADED/Lalita%20Kumari%20vs%20Govt%20of%20UP%20and%20Ors%20%28Writ%20Petition%20%28Criminal%29%20No%2068%20of%202008%29.pdf"
BNS_COMMENCEMENT = date(2024, 7, 1)


def _element(key: str, description: str, prompts: list[str]) -> dict:
    return {"id": key, "description": description, "review_prompts": prompts}


def _ref(ref_id: str, act: str, section: str, title: str, summary: str,
         topics: str, elements: list[dict] | None, url: str, note: str,
         category: str, commencement: str | None = None) -> dict:
    return {
        "id": ref_id, "act": act, "section": section, "title": title,
        "summary": summary, "topics": topics, "elements": elements or [],
        "url": url, "note": note, "category": category,
        "commencement": commencement,
    }


REFERENCES = [
    _ref("bns_114", "Bharatiya Nyaya Sanhita, 2023 (BNS)", "114", "Hurt — definition",
         "Defines hurt as causing bodily pain, disease or infirmity. This is a definition, not a standalone punishment provision.",
         "hurt bodily pain disease infirmity injury pain", [], BNS_URL,
         "Read with the relevant offence provision, including section 115. Medical evidence and context may matter.", "definition", "2024-07-01"),
    _ref("bns_115_2", "Bharatiya Nyaya Sanhita, 2023 (BNS)", "115(2)", "Voluntarily causing hurt",
         "Punishment provision where hurt is voluntarily caused within section 115(1); section 114 defines hurt.",
         "hurt injury beating hit slap punch bodily pain disease infirmity assault", [
             _element("act_causing_hurt", "An act by the person concerned caused bodily pain, disease or infirmity.", ["What act is said to have caused the hurt?", "What injury or bodily pain is reported?"]),
             _element("mental_element", "The act was done with intention to cause hurt, or knowledge that hurt was likely.", ["What facts are reported about intention or knowledge?", "Is the mental element merely assumed from the outcome?"]),
             _element("causation", "Hurt was in fact caused by that act.", ["What connects the reported act to the reported hurt?", "Is the cause directly observed or uncertain?"]),
         ], BNS_URL, "Do not infer intention, causation or injury severity from a fall, argument or ambulance attendance alone.", "offence", "2024-07-01"),
    _ref("bns_116_117", "Bharatiya Nyaya Sanhita, 2023 (BNS)", "116–117", "Grievous hurt and voluntarily causing grievous hurt",
         "Section 116 lists the categories of grievous hurt; section 117 requires both the relevant mental element and actual grievous hurt.",
         "grievous hurt fracture dislocation permanent disfigurement loss sight hearing severe pain 15 days life endangering", [
             _element("listed_grievous_category", "The reported injury fits one of the categories enumerated in section 116 (for example, fracture/dislocation, permanent loss or impairment specified there, life-endangering hurt, or the specified 15-day severe-pain/inability condition).", ["Is a specific section 116 category documented?", "Is there medical or other reliable supporting material?"]),
             _element("mental_element", "The person intended, or knew themselves likely, to cause grievous hurt.", ["What facts could bear on intention or knowledge?", "Is this element not stated in the account?"]),
             _element("actual_grievous_hurt", "The injury actually caused is grievous within section 116.", ["What evidence establishes the actual injury category?", "Is the injury still unassessed?"]),
         ], BNS_URL, "A lay description such as 'serious injury' does not by itself establish section 116. Do not infer grievous hurt without the statutory category and evidence.", "offence", "2024-07-01"),
    _ref("bns_118", "Bharatiya Nyaya Sanhita, 2023 (BNS)", "118", "Voluntarily causing hurt or grievous hurt by dangerous weapons or means",
         "Covers specified forms of voluntarily caused hurt/grievous hurt using the instruments or means described in the provision.",
         "weapon knife blade firearm gun acid poison fire explosive dangerous weapon hurt injury", [
             _element("hurt_or_grievous_hurt", "Hurt or grievous hurt was caused.", ["What injury is reported and how is it described?"]),
             _element("specified_means", "The reported means fall within the instruments or means specified in section 118.", ["What exact object or means is reported?", "Is it identified, recovered or independently verified?"]),
             _element("voluntary_mental_element", "The applicable voluntary-hurt mental element is present.", ["What facts are reported about intention or knowledge?"]),
         ], BNS_URL, "Do not label an object a statutory dangerous weapon without the full facts and legal review.", "offence", "2024-07-01"),
    _ref("bns_126", "Bharatiya Nyaya Sanhita, 2023 (BNS)", "126", "Wrongful restraint",
         "Voluntary obstruction that prevents a person from proceeding in a direction in which that person has a right to proceed, subject to the statutory exception.",
         "wrongful restraint block obstruct stop passage prevent leaving way road path", [
             _element("voluntary_obstruction", "A person voluntarily obstructed another person.", ["What physical or other obstruction is described?"]),
             _element("prevented_direction", "The obstruction prevented movement in a direction the person had a right to take.", ["Which direction or route was blocked?", "Was the person actually prevented from proceeding?"]),
             _element("right_to_proceed_and_exception", "The person had a right to proceed and the statutory private-way good-faith exception does not apply.", ["What establishes the right to proceed?", "Is there any claimed lawful right to obstruct a private way?"]),
         ], BNS_URL, "An argument, proximity or verbal disagreement alone does not establish obstruction.", "offence", "2024-07-01"),
    _ref("bns_127", "Bharatiya Nyaya Sanhita, 2023 (BNS)", "127", "Wrongful confinement",
         "Wrongful restraint in a manner that prevents a person from proceeding beyond circumscribing limits; further sub-sections address duration and purpose.",
         "wrongful confinement locked trapped detained held prevented exit unable leave room house", [
             _element("wrongful_restraint", "The facts first disclose restraint of the person.", ["What act restricted the person's movement?"]),
             _element("circumscribed_limits", "The restraint prevented the person from proceeding beyond defined/circumscribing limits.", ["What were the limits (room, building, area or other boundary)?", "Could the person leave by another route?"]),
             _element("duration_and_aggravating_purpose", "Any claimed duration or special purpose under further sub-sections is specifically stated.", ["How long did the alleged confinement last?", "Is any purpose such as extortion or concealment actually reported?"]),
         ], BNS_URL, "Do not infer confinement merely because someone was asked to stay or did not leave; assess the actual restriction and full statutory context.", "offence", "2024-07-01"),
    _ref("bns_129", "Bharatiya Nyaya Sanhita, 2023 (BNS)", "129", "Criminal force",
         "Intentional use of force without consent, for committing an offence or with the specified intention/knowledge of causing injury, fear or annoyance.",
         "criminal force push shove grab hit touch without consent force injury fear annoyance", [
             _element("use_of_force", "Force, as defined in section 128, was intentionally used against a person.", ["What physical act or induced movement is described?"]),
             _element("without_consent", "The force was used without the person's consent.", ["What facts address consent or absence of consent?"]),
             _element("purpose_or_mental_element", "The force was used to commit an offence, or with intention/knowledge of likely injury, fear or annoyance.", ["What facts support the stated purpose or mental element?", "Is it unstated or ambiguous?"]),
         ], BNS_URL, "Distinguish force, criminal force and assault; mere words do not automatically satisfy section 129.", "offence", "2024-07-01"),
    _ref("bns_130", "Bharatiya Nyaya Sanhita, 2023 (BNS)", "130", "Assault",
         "A gesture or preparation intended, or known likely, to cause a person present to apprehend that criminal force is about to be used; mere words alone are insufficient.",
         "assault threat gesture raised fist preparation apprehend imminent force", [
             _element("gesture_or_preparation", "A gesture or preparation is reported.", ["What specific gesture or preparation is described?"]),
             _element("presence_and_apprehension", "A person was present and apprehended that criminal force was about to be used.", ["Who was present?", "What indicates apprehension of imminent force?"]),
             _element("mental_element", "The gesture/preparation was intended, or known likely, to cause that apprehension.", ["What facts support intention or knowledge?"]),
         ], BNS_URL, "The statute expressly says mere words do not amount to assault; context may give gestures/preparations meaning.", "offence", "2024-07-01"),
    _ref("bns_131", "Bharatiya Nyaya Sanhita, 2023 (BNS)", "131", "Punishment for assault or criminal force otherwise than on grave provocation",
         "Punishment provision for assault or criminal force, subject to the section's terms and explanations.",
         "assault criminal force grave sudden provocation punishment", [
             _element("underlying_assault_or_force", "Conduct meeting section 129 or 130 is established for review.", ["Which underlying conduct is reported: criminal force, assault, or both?"]),
             _element("provocation_context", "Facts relevant to the statutory grave-and-sudden-provocation language are available for review.", ["Is any provocation reported?", "What happened immediately before the alleged act?"]),
         ], BNS_URL, "Section 131 is a punishment provision; first examine the underlying definitions and applicable exceptions.", "offence", "2024-07-01"),
    _ref("bns_303", "Bharatiya Nyaya Sanhita, 2023 (BNS)", "303", "Theft",
         "Dishonest intention to take movable property out of another person's possession without consent, with movement of the property to that end.",
         "theft stolen missing phone mobile bag wallet property taken pickpocket dishonestly without consent", [
             _element("movable_property_and_possession", "Identifiable movable property was in another person's possession.", ["What property is involved?", "Who possessed it immediately before the alleged taking?"]),
             _element("dishonest_intention", "The taking was with dishonest intention.", ["What facts indicate dishonest intention?", "Could loss, misplacement or mistaken taking also fit the account?"]),
             _element("without_consent", "The property was taken without express or implied consent.", ["What is reported about consent or authority?"]),
             _element("movement_for_taking", "The property was moved to accomplish the taking.", ["Was the property actually moved?", "Did the narrator see the taking or only discover the property missing?"]),
         ], BNS_URL, "A missing item alone does not establish theft or identify who took it. Distinguish observed taking from later discovery of loss.", "offence", "2024-07-01"),
    _ref("bns_304", "Bharatiya Nyaya Sanhita, 2023 (BNS)", "304", "Snatching",
         "A form of theft involving suddenly, quickly or forcibly seizing, securing, grabbing or taking movable property from a person or their possession.",
         "snatching chain bag phone purse grab yank forcibly seize suddenly", [
             _element("theft_context", "The conduct meets the underlying concept of theft.", ["What property was taken and from whose possession?"]),
             _element("sudden_quick_or_forcible_seizure", "The property was suddenly, quickly or forcibly seized, secured, grabbed or taken.", ["How was the property taken?", "Was the act sudden, quick or forceful?"]),
         ], BNS_URL, "A lost or missing item without an observed sudden/quick/forcible taking does not establish snatching.", "offence", "2024-07-01"),
    _ref("bns_308", "Bharatiya Nyaya Sanhita, 2023 (BNS)", "308", "Extortion",
         "Intentionally placing a person in fear of injury and thereby dishonestly inducing delivery of property or specified valuable instruments; the section also contains attempt-related sub-sections.",
         "extortion demand money threat blackmail fear injury property valuable security", [
             _element("fear_of_injury", "A person was intentionally put in fear of injury to themselves or another.", ["What threat or fear is reported?", "What injury was threatened?"]),
             _element("dishonest_inducement", "The fear dishonestly induced the person to deliver property or a specified valuable instrument.", ["Was anything actually delivered or signed?", "What connects the fear to the delivery?"]),
             _element("property_or_valuable_instrument", "The subject delivered falls within the statutory description.", ["What property, valuable security or instrument was delivered?"]),
         ], BNS_URL, "A demand or threat without the required induced delivery may raise a different issue, including attempt provisions; professional review required.", "offence", "2024-07-01"),
    _ref("bns_309", "Bharatiya Nyaya Sanhita, 2023 (BNS)", "309", "Robbery",
         "Robbery is defined through specified forms of theft or extortion accompanied by the statutory violence, attempted violence or fear of instant harm/restraint.",
         "robbery armed robbery snatch violence hurt instant fear theft extortion", [
             _element("underlying_theft_or_extortion", "The conduct includes theft or extortion as defined by the statute.", ["Which underlying taking or delivery is reported?"]),
             _element("statutory_violence_or_instant_fear", "For theft: the specified death, hurt, wrongful restraint or instant fear is used/attempted for the stated purpose; or for extortion: the statutory presence and instant-fear conditions apply.", ["What violence, attempted violence or instant fear is reported?", "When and why did it occur relative to the taking?"]),
         ], BNS_URL, "Do not equate every snatching or theft with robbery; the additional statutory conditions matter.", "offence", "2024-07-01"),
    _ref("bns_324", "Bharatiya Nyaya Sanhita, 2023 (BNS)", "324", "Mischief",
         "Intent/knowledge of likely wrongful loss or damage plus destruction of property or a change that destroys/diminishes value or utility or affects it injuriously.",
         "mischief vandalism damage property destroy break scratch damage vehicle window", [
             _element("property_destruction_or_injurious_change", "Property was destroyed or changed in a way that diminishes value/utility or affects it injuriously.", ["What property was damaged and what changed?"]),
             _element("wrongful_loss_or_damage", "Wrongful loss or damage to the public or a person resulted or was likely within the statutory formulation.", ["What loss or damage is described?"]),
             _element("mental_element", "The person intended, or knew likely, to cause the wrongful loss or damage.", ["What facts bear on intention or knowledge?"]),
         ], BNS_URL, "Accidental damage and disputed ownership require context; do not infer intent from damage alone.", "offence", "2024-07-01"),
    _ref("bns_329", "Bharatiya Nyaya Sanhita, 2023 (BNS)", "329", "Criminal trespass and house-trespass",
         "Entry onto property in another's possession, or unlawful remaining after lawful entry, with the specified intent to commit an offence or intimidate, insult or annoy; house-trespass is separately defined.",
         "criminal trespass house trespass enter property remain unlawfully private property dwelling", [
             _element("possession_of_another", "The property was in another person's possession.", ["Who possessed or controlled the property?"]),
             _element("entry_or_unlawful_remaining", "The person entered the property or unlawfully remained after lawful entry.", ["What entry or remaining is described?", "Was permission initially given and later withdrawn?"]),
             _element("specific_intent", "At entry or unlawful remaining, the specified intent to commit an offence or intimidate, insult or annoy was present.", ["What facts support the required intent?", "Is mere presence being mistaken for criminal intent?"]),
         ], BNS_URL, "Entry alone is not enough; possession, manner of entry/remaining and the statutory intent require review.", "offence", "2024-07-01"),
    _ref("bns_351", "Bharatiya Nyaya Sanhita, 2023 (BNS)", "351", "Criminal intimidation",
         "Threat of injury to person, reputation or property (including a person of interest), with intent to cause alarm or compel/omit an act as described by the provision.",
         "criminal intimidation threat threaten threatened threatening death harm injury reputation property alarm coercion", [
             _element("threat_of_injury", "A threat of injury to person, reputation or property (within the statutory scope) was made.", ["What exact threat is reported?", "Who or what was threatened?"]),
             _element("intent_to_cause_alarm_or_compel", "The threat was intended to cause alarm or to compel/omit an act in the manner stated in the provision.", ["What facts indicate the purpose or intended effect?"]),
             _element("statutory_context", "The target and context fall within the provision, including any claimed aggravated/anonymous form.", ["Was the threat anonymous?", "Was a death/grievous-hurt or other aggravated threat alleged?"]),
         ], BNS_URL, "Angry words, insult or a vague disagreement do not automatically satisfy the statutory threat and intent elements.", "offence", "2024-07-01"),
    _ref("bns_352", "Bharatiya Nyaya Sanhita, 2023 (BNS)", "352", "Intentional insult with intent to provoke breach of peace",
         "Intentional insult that gives provocation, with intent or knowledge that the provocation is likely to cause breach of public peace or another offence.",
         "intentional insult abusive words provoke breach peace public order argument", [
             _element("intentional_insult", "An intentional insult is reported.", ["What words or conduct are reported, and in what context?"]),
             _element("provocation", "The insult gave provocation to a person.", ["What response or provocation is described?"]),
             _element("mental_element_and_likely_consequence", "The person intended, or knew likely, that the provocation would cause breach of public peace or another offence.", ["What facts support this intent/knowledge?", "Is this merely an argument or offensive language without the further element?"]),
         ], BNS_URL, "An argument or offensive language alone does not establish the full section 352 elements.", "offence", "2024-07-01"),
    _ref("bnss_173", "Bharatiya Nagarik Suraksha Sanhita, 2023 (BNSS)", "173", "Information in cognizable cases",
         "Procedure for giving information relating to a cognizable offence, including oral/electronic communication and statutory recording requirements.",
         "FIR first information cognizable offence police station zero FIR electronic information", [], BNSS_URL,
         "This is procedural law, not a tool for Sakshya AI to decide whether facts disclose a cognizable offence. Check current text, state rules and transitional applicability.", "procedure", "2024-07-01"),
    _ref("bnss_174", "Bharatiya Nagarik Suraksha Sanhita, 2023 (BNSS)", "174", "Information as to non-cognizable cases and investigation",
         "Procedure when information relates to a non-cognizable offence, including recording and referral/investigation restrictions in the section.",
         "non cognizable information police station magistrate investigation", [], BNSS_URL,
         "Do not classify an alleged offence as non-cognizable from a narrative; the applicable schedule and facts require legal review.", "procedure", "2024-07-01"),
    _ref("bnss_175", "Bharatiya Nagarik Suraksha Sanhita, 2023 (BNSS)", "175", "Police officer's power to investigate cognizable case",
         "Sets out police power to investigate a cognizable case without a Magistrate's order, subject to statutory terms.",
         "investigation police powers cognizable case magistrate", [], BNSS_URL,
         "Procedural reference only; does not confer investigative authority on the application or user.", "procedure", "2024-07-01"),
    _ref("bnss_179", "Bharatiya Nagarik Suraksha Sanhita, 2023 (BNSS)", "179", "Police officer's power to require attendance of witnesses",
         "Addresses written requirements for attendance of persons acquainted with facts and circumstances, subject to the section's safeguards and exceptions.",
         "witness attendance police investigation summon statement", [], BNSS_URL,
         "Sakshya AI must not issue notices or imply that a witness is legally compelled by this app.", "procedure", "2024-07-01"),
    _ref("bnss_180", "Bharatiya Nagarik Suraksha Sanhita, 2023 (BNSS)", "180", "Examination of witnesses by police",
         "Addresses oral examination of persons supposed to be acquainted with case facts during investigation and recording requirements.",
         "witness examination police statement interview investigation", [], BNSS_URL,
         "This provision concerns authorized investigation; generated questions in Sakshya AI are voluntary clarification prompts only.", "procedure", "2024-07-01"),
    _ref("bnss_183", "Bharatiya Nagarik Suraksha Sanhita, 2023 (BNSS)", "183", "Recording of confessions and statements",
         "Provides for recording of confessions and statements by a Magistrate in the circumstances and manner specified in the section.",
         "magistrate confession statement witness recording", [], BNSS_URL,
         "An AI-organized narrative or draft is not a statement recorded under this statutory procedure.", "procedure", "2024-07-01"),
    _ref("bsa_61_63", "Bharatiya Sakshya Adhiniyam, 2023 (BSA)", "61–63", "Electronic or digital records",
         "Sections 61–63 address the legal effect and proof/admissibility framework for electronic or digital records, including conditions for computer output.",
         "electronic digital evidence records CCTV audio video whatsapp messages metadata certificate 63", [], BSA_URL,
         "Do not state that a recording is admissible merely because it exists. Preservation, source, integrity, statutory conditions and legal review matter.", "evidence", "2024-07-01"),
    _ref("lalita_kumari_2013", "Supreme Court of India — Lalita Kumari v. Government of Uttar Pradesh (2013)",
         "W.P. (Criminal) No. 68 of 2008", "FIR registration under CrPC section 154",
         "Constitution Bench decision concerning registration where information discloses a cognizable offence under the then CrPC framework.",
         "Lalita Kumari Supreme Court FIR registration preliminary inquiry CrPC 154 BNSS 173", [], LALITA_KUMARI_URL,
         "Predates BNSS. Read with current BNSS section 173, including subsection (3), and applicable commencement/transitional rules. Not an automated decision rule.", "precedent", None),
]


def _tokens(text: str) -> set[str]:
    stop = {"the", "and", "for", "with", "from", "that", "this", "what", "when", "where", "who", "how", "was", "were", "are", "is", "to", "of", "in", "on", "or", "a", "an", "it", "as", "by", "be", "did", "does", "do", "not", "any", "person", "another", "reported", "facts", "fact", "my", "his", "her", "their", "someone", "somebody", "people"}
    aliases = {
        "threatened": "threaten", "threatening": "threaten", "threatens": "threaten",
        "stolen": "steal", "stole": "steal", "stealing": "steal",
        "taken": "take", "taking": "take", "took": "take",
        "missing": "miss", "blocked": "block", "blocking": "block",
        "broke": "break", "broken": "break", "damaged": "damage",
        "grabbed": "grab", "grabbing": "grab", "grab": "grab",
        "argued": "argue", "arguing": "argue", "arguments": "argument",
    }
    raw = {t for t in re.findall(r"[a-z0-9]+", (text or "").lower()) if len(t) > 1 and t not in stop}
    return {aliases.get(t, t) for t in raw}


def search_references(query: str, limit: int = 8, category: str | None = None,
                      include_elements: bool = True) -> list[dict]:
    """Rank curated references by query overlap; never implies completeness."""
    if limit < 1:
        return []
    tokens = _tokens(query)
    if not tokens:
        return []
    scored = []
    document_tokens = []
    for item in REFERENCES:
        haystack = " ".join([item["act"], item["section"], item["title"],
                             item["summary"], item["topics"], item["note"]])
        document_tokens.append(_tokens(haystack))
    document_frequency = {token: sum(token in words for words in document_tokens) for token in tokens}
    for item, words in zip(REFERENCES, document_tokens):
        if category and item["category"] != category:
            continue
        score = sum(1.0 + math.log((len(REFERENCES) + 1) / (document_frequency[token] + 1))
                    for token in tokens & words)
        # Exact section and common legacy section searches should be discoverable.
        compact_query = re.sub(r"\s+", "", (query or "").lower())
        compact_section = re.sub(r"\s+", "", item["section"].lower())
        if compact_section and compact_section in compact_query:
            score += 5
        if score:
            result = dict(item, match_score=score)
            if not include_elements:
                result.pop("elements", None)
            scored.append(result)
    scored.sort(key=lambda x: (-x["match_score"], x["act"], x["section"]))
    return scored[:limit]


def get_reference(ref_id: str) -> dict | None:
    for item in REFERENCES:
        if item["id"] == ref_id:
            return dict(item)
    return None


def get_applicability(offence_date: str | date | None) -> dict:
    """Return a cautious regime flag; never auto-convert IPC/CrPC sections."""
    if offence_date in (None, ""):
        return {"status": "date_unknown", "message": "Offence date not supplied. BNS/BNSS applicability cannot be assumed; current-law references are provisional only."}
    try:
        parsed = offence_date if isinstance(offence_date, date) else date.fromisoformat(str(offence_date))
    except (TypeError, ValueError):
        return {"status": "invalid_date", "message": "Offence date is not a valid ISO date (YYYY-MM-DD). Legal regime is unresolved."}
    if parsed < BNS_COMMENCEMENT:
        return {"status": "pre_bns_bnss", "message": "The reported date precedes 1 July 2024. This BNS/BNSS catalogue must not be applied as if it governed the event; IPC/CrPC savings and transitional law require separate professional review."}
    return {"status": "bns_bnss_period", "message": "The reported date is on/after 1 July 2024. BNS/BNSS references may be relevant, subject to exact commencement, amendments, territorial rules and legal review."}


IPC_TO_BNS = {
    "323": {"successor": "BNS section 115(2)", "note": "Comparative search aid only. Verify offence date, full elements, savings/transitional law and official sources; not an automatic legal conversion."},
    "341": {"successor": "BNS section 126(2)", "note": "Comparative search aid only. Verify offence date, full elements, savings/transitional law and official sources; not an automatic legal conversion."},
    "504": {"successor": "BNS section 352", "note": "Comparative search aid only. Verify offence date, full elements, savings/transitional law and official sources; not an automatic legal conversion."},
}
CRPC_TO_BNSS = {
    "154": {"successor": "BNSS section 173", "note": "Comparative search aid only. Verify offence date and savings/transitional law; not an automatic legal conversion."},
}

def lookup_legacy_section(act: str, section: str) -> dict | None:
    """Return a clearly caveated comparative search aid, never a legal conclusion."""
    mapping = IPC_TO_BNS if act.upper().startswith("IPC") else CRPC_TO_BNSS if act.upper().startswith("CRPC") else {}
    return mapping.get(section.strip())
