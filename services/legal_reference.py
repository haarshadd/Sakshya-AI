"""Small, curated legal-reference index. Not a legal opinion engine.

Entries point to primary/official sources. Search is local and makes no API calls.
"""
from __future__ import annotations
import re

REFERENCES = [
    {
        "act": "Bharatiya Nagarik Suraksha Sanhita, 2023 (BNSS)",
        "section": "173", "title": "Information in cognizable cases",
        "summary": "Procedure for giving information relating to a cognizable offence to the officer in charge of a police station. Includes oral/electronic information and other statutory requirements. Sub-section (3) contains a limited preliminary-enquiry provision for specified offences, subject to prior permission and statutory conditions.",
        "topics": "FIR first information cognizable registration zero FIR electronic information preliminary inquiry police",
        "url": "https://www.indiacode.nic.in/indiacode/bitstream/123456789/21180/1/bharatiya_nagarik_suraksha_sanhita%2C_2023_1723877824_66c049c04ad7c_%281%29.pdf",
        "note": "Successor provision to CrPC section 154 for the BNSS regime. Applicability depends on the relevant date and transitional law.",
    },
    {
        "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)",
        "section": "115(2)", "title": "Voluntarily causing hurt",
        "summary": "Punishment provision for voluntarily causing hurt. Whether the facts satisfy the elements of the offence requires assessment of the act, intention/knowledge, hurt and available evidence.",
        "topics": "hurt injury assault causing physical pain voluntarily causing hurt IPC 323",
        "url": "https://www.indiacode.nic.in/indiacode/bitstream/123456789/20062/1/a202345.pdf",
        "note": "Often shown in comparative tables as corresponding to IPC section 323; do not apply without checking offence date and statutory elements.",
    },
    {
        "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)",
        "section": "126(2)", "title": "Punishment for wrongful restraint",
        "summary": "Punishment provision for wrongful restraint. The underlying statutory definition and its elements must be checked; an argument alone does not establish restraint.",
        "topics": "wrongful restraint obstruct passage block way prevent movement IPC 341",
        "url": "https://www.indiacode.nic.in/indiacode/bitstream/123456789/20062/1/a202345.pdf",
        "note": "Do not infer wrongful restraint merely because people argued or were near each other.",
    },
    {
        "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)",
        "section": "352", "title": "Intentional insult with intent to provoke breach of peace",
        "summary": "Concerns intentional insult accompanied by the statutory intent/knowledge relating to provocation and breach of peace. A disagreement or argument alone is insufficient to establish these elements.",
        "topics": "intentional insult provoke breach peace abusive words IPC 504",
        "url": "https://www.indiacode.nic.in/indiacode/bitstream/123456789/20062/1/a202345.pdf",
        "note": "Potential correspondence to IPC section 504; verify statutory text and offence date.",
    },
    {
        "act": "Supreme Court of India — Lalita Kumari v. Government of Uttar Pradesh (2013)",
        "section": "W.P. (Criminal) No. 68 of 2008", "title": "FIR registration where information discloses a cognizable offence",
        "summary": "The Constitution Bench held under CrPC section 154 that registration of an FIR is mandatory where the information discloses commission of a cognizable offence; a limited preliminary inquiry may be permissible in specified categories to determine whether a cognizable offence is disclosed. This judgment predates BNSS and must be read with current BNSS section 173, including section 173(3).",
        "topics": "Lalita Kumari Supreme Court precedent case law FIR mandatory cognizable preliminary inquiry CrPC 154 BNSS 173",
        "url": "https://mphc.gov.in/PDF/web_pdf/JJC/UPLOADED/Lalita%20Kumari%20vs%20Govt%20of%20UP%20and%20Ors%20%28Writ%20Petition%20%28Criminal%29%20No%2068%20of%202008%29.pdf",
        "note": "Do not treat the judgment as an automated decision that a particular narrative discloses a cognizable offence. Apply the current statute, its commencement/transitional rules and the full facts.",
    },
    {
        "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)",
        "section": "3", "title": "General explanations",
        "summary": "General interpretive provisions relevant to reading the Sanhita. Consult the complete statutory text for the precise rule relevant to a question.",
        "topics": "general explanation interpretation definitions common intention knowledge law",
        "url": "https://www.indiacode.nic.in/indiacode/bitstream/123456789/20062/1/a202345.pdf",
        "note": "Reference only; not a substitute for reading the provision in context.",
    },
]

CRPC_TO_BNSS = {
    "154": {"successor": "BNSS section 173", "note": "General successor provision; verify transitional applicability."},
}
IPC_TO_BNS = {
    "323": {"successor": "BNS section 115(2)", "note": "Commonly mapped in comparative tables; verify elements and offence date."},
    "341": {"successor": "BNS section 126(2)", "note": "Commonly mapped in comparative tables; verify elements and offence date."},
    "504": {"successor": "BNS section 352", "note": "Commonly mapped in comparative tables; verify elements and offence date."},
}

def search_references(query: str, limit: int = 6) -> list[dict]:
    tokens = {t for t in re.findall(r"[a-z0-9]+", query.lower()) if len(t) > 2}
    scored=[]
    for item in REFERENCES:
        haystack = " ".join([item["act"], item["section"], item["title"], item["summary"], item["topics"]]).lower()
        words=set(re.findall(r"[a-z0-9]+", haystack))
        score=len(tokens & words)
        if score:
            scored.append((score,item))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [dict(item, match_score=score) for score,item in scored[:limit]]


def lookup_legacy_section(act: str, section: str) -> dict | None:
    mapping = IPC_TO_BNS if act.upper().startswith("IPC") else CRPC_TO_BNSS if act.upper().startswith("CRPC") else {}
    return mapping.get(section.strip())
