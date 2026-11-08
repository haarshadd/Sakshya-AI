from services.sarvam import split_translation_chunks, LANGUAGES, LLM_LANGUAGES
from services.exports import fir_text

def test_all_23_languages_present():
    assert len(LANGUAGES)==23
    assert len(LLM_LANGUAGES)==11

def test_translation_chunks_respect_limit():
    text=' '.join(['incident']*1000)
    chunks=split_translation_chunks(text,1900)
    assert chunks and all(len(c)<=1900 for c in chunks)
    assert ' '.join(chunks).replace('  ',' ') == text

def test_fir_export_does_not_invent_official_ids():
    output=fir_text({'draft_fir':{'fir_number':'DRAFT-2026-001','occurrence_of_offence':{'general_diary_reference':'GD 12'}}})
    assert 'NOT ASSIGNED' in output
    assert 'GD 12' not in output
