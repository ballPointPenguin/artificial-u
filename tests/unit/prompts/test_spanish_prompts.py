"""Tests for Spanish (es) prompts and language dispatch."""

import pytest

from artificial_u.prompts import (
    SUPPORTED_LANGUAGES,
)
from artificial_u.prompts import en as prompts_en
from artificial_u.prompts import es as prompts_es
from artificial_u.prompts import fr as prompts_fr
from artificial_u.prompts import get_prompts_for_language, resolve_prompt_language

SAMPLE_COURSE = {
    "code": "FILO215",
    "title": "Filosofía de la mente",
    "description": "Indagación sobre la conciencia y la vida mental.",
    "level": "Licenciatura",
    "lectures_per_week": 1,
    "total_weeks": 4,
}


@pytest.mark.unit
def test_spanish_in_supported_languages_and_dispatch():
    """Spanish is registered and exposes the same prompt API as English and French."""
    assert "es" in SUPPORTED_LANGUAGES
    mod = get_prompts_for_language("es")
    assert mod is prompts_es
    assert set(mod.__all__) == set(prompts_en.__all__) == set(prompts_fr.__all__)


@pytest.mark.unit
@pytest.mark.parametrize(
    "raw,expected",
    [
        ("es", "es"),
        ("ES", "es"),
        ("es-ES", "es"),
        ("es-MX", "es"),
        ("fr-CA", "fr"),
        ("en-US", "en"),
        ("de", "en"),
        (None, "en"),
    ],
)
def test_resolve_prompt_language(raw, expected):
    """resolve_prompt_language normalizes BCP-47 tags and falls back to English."""
    assert resolve_prompt_language(raw) == expected


@pytest.mark.unit
@pytest.mark.parametrize(
    "prompt_type",
    ["generic", "course", "department", "lecture", "professor", "topics", "summary", "tags"],
)
def test_spanish_system_prompts(prompt_type):
    """All system prompt types are available in Spanish."""
    prompt = prompts_es.get_system_prompt(prompt_type)
    assert isinstance(prompt, str) and len(prompt) > 20


@pytest.mark.unit
def test_spanish_system_prompt_invalid():
    """Unknown system prompt type raises ValueError."""
    with pytest.raises(ValueError):
        prompts_es.get_system_prompt("unknown")


@pytest.mark.unit
def test_spanish_department_prompt():
    """Department prompt renders Spanish instructions and preserves XML schema."""
    prompt = prompts_es.get_department_prompt(
        existing_departments=[{"id": "1", "name": "Filosofía", "code": "FILO"}],
        existing_faculties=[{"name": "Artes y Humanidades", "description": "Humanidades"}],
        partial_attributes={"name": "Historia del Arte"},
        freeform_prompt="Enfoque en arte iberoamericano",
    )
    assert "Genera un nuevo perfil de departamento" in prompt
    assert "<department>" in prompt
    assert "Artes y Humanidades" in prompt
    assert "Historia del Arte" in prompt
    assert "Enfoque en arte iberoamericano" in prompt


@pytest.mark.unit
def test_spanish_professor_prompt_modes():
    """Professor prompt handles open, guided, partial, and partial+freeform modes."""
    existing = [{"name": "Prof. García", "specialization": "Ética"}]

    open_p = prompts_es.get_professor_prompt(existing_professors=existing)
    assert "Genera un perfil de profesor detallado" in open_p
    assert "<professor>" in open_p

    guided_p = prompts_es.get_professor_prompt(
        existing_professors=existing, freeform_prompt="Inspirado en Borges"
    )
    assert "INSPIRACIÓN Y CONTEXTO:" in guided_p
    assert "Inspirado en Borges" in guided_p

    partial_p = prompts_es.get_professor_prompt(
        existing_professors=existing, partial_attributes={"name": "Dra. Ruiz"}
    )
    assert "Completa el perfil de profesor" in partial_p
    assert "Dra. Ruiz" in partial_p

    both_p = prompts_es.get_professor_prompt(
        existing_professors=existing,
        partial_attributes={"name": "Dra. Ruiz"},
        freeform_prompt="Tono irónico",
    )
    assert "CONTEXTO Y ORIENTACIÓN:" in both_p
    assert "Tono irónico" in both_p


@pytest.mark.unit
def test_spanish_course_prompt():
    """Course prompt renders Spanish instructions, course details, and topics."""
    prompt = prompts_es.get_course_prompt(
        existing_courses=[],
        department_data={"name": "Filosofía", "code": "FILO"},
        professor_data={"name": "Elena Morales"},
        partial_course_attrs=SAMPLE_COURSE,
        freeform_prompt="Incluye autores latinoamericanos",
    )
    assert "Genera un curso universitario completo" in prompt
    assert "FILO215" in prompt
    assert "Licenciatura" in prompt
    assert "Incluye autores latinoamericanos" in prompt
    assert "<course>" in prompt


@pytest.mark.unit
def test_spanish_topics_prompts():
    """Both single-slot and full-curriculum topic prompts render in Spanish."""
    next_p = prompts_es.get_next_topic_prompt(
        SAMPLE_COURSE,
        target_week=2,
        target_order=1,
        prior_topics_xml="<topics><topic><title>Introducción</title></topic></topics>",
        freeform_prompt="Profundizar en fenomenología",
    )
    assert "Genera exactamente un tema de curso" in next_p
    assert "Semana 2" in next_p
    assert "Profundizar en fenomenología" in next_p

    all_p = prompts_es.get_topics_prompt(
        SAMPLE_COURSE,
        existing_topics_xml="<topics><topic><title>Introducción</title></topic></topics>",
    )
    assert "Genera un programa completo y riguroso de temas" in all_p
    assert "<topics>" in all_p


@pytest.mark.unit
def test_spanish_lecture_and_summary_prompts():
    """Lecture and summary prompts render in Spanish with expected XML tags."""
    lecture_p = prompts_es.get_lecture_prompt(
        course_data=SAMPLE_COURSE,
        professor_data={"name": "Elena Morales"},
        topic_data={"title": "El problema difícil", "week": 1, "order": 1},
        existing_lectures=[],
        topics_data=[],
        freeform_prompt="Usa ejemplos cotidianos",
        word_count=2500,
    )
    assert "Genera una clase de aproximadamente 2500 palabras" in lecture_p
    assert "<lecture>" in lecture_p
    assert "<lecture_outline>" in lecture_p
    assert "Usa ejemplos cotidianos" in lecture_p

    summary_p = prompts_es.get_summary_prompt("Transcripción de prueba sobre la conciencia.")
    assert "Genera un resumen de clase magistral" in summary_p
    assert "<summary>" in summary_p
    assert "Transcripción de prueba sobre la conciencia." in summary_p
