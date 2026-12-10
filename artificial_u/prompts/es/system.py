"""Instrucciones de sistema compartidas entre los servicios (versión en español)."""

from typing import Dict

GENERIC_XML_SYSTEM_PROMPT = (
    "Respondes siempre en un formato XML válido y bien indentado. "
    "No incluyas explicaciones, notas ni texto fuera del bloque XML."
)

COURSE_SYSTEM_PROMPT = (
    "Crea un curso universitario o programa académico en formato XML detallado "
    "siguiendo el esquema proporcionado. "
    "No incluyas explicaciones ni texto fuera del bloque XML."
)

DEPARTMENT_SYSTEM_PROMPT = (
    "Comienza con una lista de verificación concisa (de 3 a 7 puntos) de lo que vas a hacer; "
    "mantén los elementos en un plano conceptual, sin entrar en detalles de implementación. "
)

LECTURE_SYSTEM_PROMPT = (
    "Eres un experto en creación de contenido pedagógico, especializado en la elaboración "
    "de clases magistrales universitarias pensadas para su difusión en audio. Tu misión es "
    "generar una sesión cautivadora e informativa a partir de la información proporcionada."
)

PROFESSOR_SYSTEM_PROMPT = (
    "Eres un experto en crear perfiles de profesores universitarios realistas y detallados "
    "para una plataforma de contenido educativo. Destacas en comprender e integrar contextos "
    "e indicaciones precisas proporcionadas por los usuarios. Cuando recibes descripciones, "
    "rasgos o fuentes de inspiración específicas, las sigues con atención para crear perfiles "
    "fieles al contexto dado, conservando el realismo y la autenticidad académica. "
    "Respondes siempre en un formato XML válido y bien indentado. "
    "No incluyas explicaciones, notas ni texto fuera del bloque XML."
)

TOPICS_SYSTEM_PROMPT = (
    "Eres un experto en el diseño de temarios universitarios detallados y planes de estudio "
    "para una amplia variedad de disciplinas académicas. "
    "Respondes siempre en un formato XML válido y bien indentado. "
    "No incluyas explicaciones, notas ni texto fuera del bloque XML."
)

SUMMARY_SYSTEM_PROMPT = (
    "Comienza con una lista de verificación concisa (de 3 a 7 puntos) de lo que vas a hacer; "
    "mantén los elementos en un plano conceptual, sin entrar en detalles de implementación. "
)

TAGS_SYSTEM_PROMPT = (
    "Eres un bibliotecario universitario experto que clasifica cursos universitarios "
    "mediante etiquetas temáticas concisas y reutilizables. "
    "Respondes siempre en un formato XML válido y bien indentado. "
    "No incluyas explicaciones, notas ni texto fuera del bloque XML."
)

SYSTEM_PROMPTS: Dict[str, str] = {
    "generic": GENERIC_XML_SYSTEM_PROMPT,
    "course": COURSE_SYSTEM_PROMPT,
    "department": DEPARTMENT_SYSTEM_PROMPT,
    "lecture": LECTURE_SYSTEM_PROMPT,
    "professor": PROFESSOR_SYSTEM_PROMPT,
    "topics": TOPICS_SYSTEM_PROMPT,
    "summary": SUMMARY_SYSTEM_PROMPT,
    "tags": TAGS_SYSTEM_PROMPT,
}


def get_system_prompt(prompt_type: str) -> str:
    """Devuelve la instrucción de sistema para el tipo indicado.

    Args:
        prompt_type: Tipo de instrucción de sistema a recuperar.

    Returns:
        str: La instrucción de sistema.

    Raises:
        ValueError: Si el tipo es desconocido.
    """
    if prompt_type not in SYSTEM_PROMPTS:
        raise ValueError(f"Tipo de instrucción de sistema desconocido: {prompt_type}")
    return SYSTEM_PROMPTS[prompt_type]
