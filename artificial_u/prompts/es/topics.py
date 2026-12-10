"""Plantillas de instrucciones para temas de cursos (versión en español)."""

from typing import Any, Dict, Optional

from artificial_u.models.converters import partial_course_to_xml
from artificial_u.prompts.base import PromptTemplate

TOPIC_XML_STRUCTURE = """<topic>
  <title>[Título del tema]</title>
  <week>[Número de semana]</week>
  <order>[Orden dentro de la semana]</order>
  <content>
    <lecture>[Título o descripción de la sesión]</lecture>
    <readings>
      <reading>[Lectura 1]</reading>
      <reading>[Lectura 2]</reading>
    </readings>
    <objectives>
      <objective>[Objetivo de aprendizaje 1]</objective>
      <objective>[Objetivo de aprendizaje 2]</objective>
    </objectives>
    <notes>[Notas o contexto adicionales]</notes>
  </content>
</topic>"""

EXAMPLE_TOPIC = """<topic>
  <title>El «problema difícil» de la conciencia</title>
  <week>1</week>
  <order>1</order>
  <content>
    <lecture>¿Qué se siente ser un murciélago? Definir la experiencia subjetiva</lecture>
    <readings>
      <reading>Chalmers, David. «Afrontando el problema de la conciencia».</reading>
      <reading>Nagel, Thomas. «¿Cómo es ser un murciélago?»</reading>
    </readings>
    <objectives>
      <objective>Definir el problema difícil de la conciencia</objective>
      <objective>Distinguir la experiencia subjetiva de la explicación funcional</objective>
    </objectives>
  </content>
</topic>"""

NEXT_TOPIC_PROMPT = PromptTemplate(
    template=f"""
Genera exactamente un tema de curso en formato XML.

Estás completando un hueco canónico dentro de la secuencia del curso.
El curso consta de {{lectures_per_week}} temas por semana durante {{total_weeks}} semanas,
con un total de {{total_topic_slots}} huecos temáticos.
Genera el tema correspondiente a:
- Semana {{target_week}}
- Tema {{target_order}} de esa semana
- Hueco canónico {{target_slot_index}} de {{total_topic_slots}}

Reglas importantes:
- Devuelve exactamente un elemento `<topic>` para el hueco solicitado.
- El valor de `<week>` debe ser `{{target_week}}`.
- El valor de `<order>` debe ser `{{target_order}}`.
- Utiliza el contexto de los temas anteriores para mantener la progresión y evitar duplicados.
- Este tema debe introducir contenido sustantivo para su posición en el temario.
- Escapa los caracteres sensibles en XML dentro de los nodos de texto, especialmente `&`, `<` y `>`.
- No generes una sesión de repaso, cierre o «recapitulación del curso» salvo que la descripción
  del curso lo indique explícitamente, y aun en ese caso el tema debe introducir ideas nuevas.

Para el tema, puedes incluir contenido flexible mediante estas estructuras sencillas:
- Elementos únicos: <lecture>texto</lecture>, <notes>texto</notes>
- Listas: <readings><reading>texto</reading><reading>texto</reading></readings>
- Elementos habituales: lecture, readings, objectives, concepts, notes

Todos los elementos de contenido son opcionales. Mantén el contenido claro y académico.

Estructura XML requerida:
{TOPIC_XML_STRUCTURE}

Información del curso:
{{course_xml}}

Nota: Si el XML del curso contiene un elemento <user_notes>, se trata de notas proporcionadas por
el usuario para este curso; trátalas como directrices importantes al generar el contenido.

{{prior_topics_context}}
{{related_courses_topics_context}}

{{freeform_prompt_text}}

Ejemplo de tema correctamente formateado:
{EXAMPLE_TOPIC}

Envuelve tu respuesta en etiquetas <output>, proporcionando únicamente el elemento <topic>.
""",
    required_vars=[
        "course_xml",
        "lectures_per_week",
        "total_weeks",
        "total_topic_slots",
        "target_week",
        "target_order",
        "target_slot_index",
        "prior_topics_context",
        "related_courses_topics_context",
        "freeform_prompt_text",
    ],
)


def get_next_topic_prompt(
    course_data: Dict[str, Any],
    *,
    target_week: int,
    target_order: int,
    prior_topics_xml: Optional[str] = None,
    related_courses_topics_context: Optional[str] = None,
    freeform_prompt: Optional[str] = None,
) -> str:
    """Genera las instrucciones para un único hueco temático canónico del curso."""
    course_xml_str = partial_course_to_xml(course_data)
    lectures_per_week = int(course_data.get("lectures_per_week") or 1)
    total_weeks = int(course_data.get("total_weeks") or 1)
    total_topic_slots = lectures_per_week * total_weeks
    target_slot_index = ((target_week - 1) * lectures_per_week) + target_order

    freeform_prompt_text = (
        f"Contexto o ideas adicionales para los temas:\n{freeform_prompt}\n"
        if freeform_prompt
        else ""
    )

    prior_topics_context = ""
    if prior_topics_xml:
        prior_topics_context = (
            f"Temas ya establecidos en el curso:\n{prior_topics_xml}\n\n"
            "Construye con naturalidad a partir de ellos. Evita duplicados, repasos "
            "innecesarios y cierres prematuros de fin de curso.\n"
        )
    related_courses_context = related_courses_topics_context or ""

    try:
        return NEXT_TOPIC_PROMPT.format(
            course_xml=course_xml_str,
            lectures_per_week=lectures_per_week,
            total_weeks=total_weeks,
            total_topic_slots=total_topic_slots,
            target_week=target_week,
            target_order=target_order,
            target_slot_index=target_slot_index,
            prior_topics_context=prior_topics_context,
            related_courses_topics_context=related_courses_context,
            freeform_prompt_text=freeform_prompt_text,
        )
    except ValueError as e:
        raise ValueError(f"Error al formatear NEXT_TOPIC_PROMPT: {e}")


TOPICS_XML_STRUCTURE = f"""<topics>
  {TOPIC_XML_STRUCTURE}
</topics>"""

TOPICS_PROMPT = PromptTemplate(
    template=f"""
Genera un programa completo y riguroso de temas de curso semana a semana en formato XML.

El curso consta de {{lectures_per_week}} temas por semana durante {{total_weeks}} semanas,
con un total de {{total_topic_slots}} huecos temáticos.

Diseñar el programa semana a semana:
- Organiza la materia en una progresión lógica de unidades `<topic>` que cubran cada hueco
  pendiente desde la semana 1 hasta {{total_weeks}} y desde el orden 1 hasta {{lectures_per_week}}.
- `<title>`: Asigna a cada unidad un tema conceptual claro que impulse el hilo argumental del curso.
- `<content>`:
  - `<lecture>`: Incluye un título de sesión atractivo o una breve descripción conceptual.
  - `<readings>`: Asocia a cada tema sugerencias de lecturas pertinentes (obras fundacionales,
    artículos, ensayos o fuentes primarias).
  - `<objectives>` (opcional) y `<notes>` (opcional): Objetivos de aprendizaje o contexto.

Tono y salvaguardas:
- Académico y conciso: Adopta un estilo erudito, informativo y sintético que privilegie la
  estructura conceptual y las conexiones intelectuales.
- El fondo antes que la logística: Céntrate estrictamente en la arquitectura intelectual (temas,
  sesiones, lecturas). No incluyas sesiones de repaso, cierre ni «recapitulación del curso» sin
  contenido nuevo.
- Escapa los caracteres sensibles en XML dentro de los nodos de texto, especialmente `&` (`&amp;`),
  `<` (`&lt;`) y `>` (`&gt;`).

Estructura XML requerida:
{TOPICS_XML_STRUCTURE}

Información del curso:
{{course_xml}}

Nota: Si el XML del curso contiene un elemento <user_notes>, se trata de notas proporcionadas por
el usuario para este curso; trátalas como directrices importantes al generar el contenido.

{{existing_topics_context}}
{{related_courses_topics_context}}

{{freeform_prompt_text}}

Ejemplo de tema correctamente formateado dentro de `<topics>`:
<topics>
{EXAMPLE_TOPIC}
</topics>

Envuelve tu respuesta en etiquetas <output>, proporcionando únicamente el elemento `<topics>`
que contenga los elementos `<topic>`.
""",
    required_vars=[
        "course_xml",
        "lectures_per_week",
        "total_weeks",
        "total_topic_slots",
        "existing_topics_context",
        "related_courses_topics_context",
        "freeform_prompt_text",
    ],
)


def get_topics_prompt(
    course_data: Dict[str, Any],
    *,
    existing_topics_xml: Optional[str] = None,
    related_courses_topics_context: Optional[str] = None,
    freeform_prompt: Optional[str] = None,
) -> str:
    """Genera las instrucciones para el programa completo de temas del curso en una sola llamada."""
    course_xml_str = partial_course_to_xml(course_data)
    lectures_per_week = int(course_data.get("lectures_per_week") or 1)
    total_weeks = int(course_data.get("total_weeks") or 1)
    total_topic_slots = lectures_per_week * total_weeks

    freeform_prompt_text = (
        f"Contexto o ideas adicionales para los temas:\n{freeform_prompt}\n"
        if freeform_prompt
        else ""
    )

    existing_topics_context = ""
    if existing_topics_xml:
        existing_topics_context = (
            f"Temas ya establecidos en el curso:\n{existing_topics_xml}\n\n"
            "Genera los temas para todos los huecos (semana, orden) restantes a fin de que el "
            "programa sea completo y coherente. No dupliques los temas existentes.\n"
        )
    related_courses_context = related_courses_topics_context or ""

    try:
        return TOPICS_PROMPT.format(
            course_xml=course_xml_str,
            lectures_per_week=lectures_per_week,
            total_weeks=total_weeks,
            total_topic_slots=total_topic_slots,
            existing_topics_context=existing_topics_context,
            related_courses_topics_context=related_courses_context,
            freeform_prompt_text=freeform_prompt_text,
        )
    except ValueError as e:
        raise ValueError(f"Error al formatear TOPICS_PROMPT: {e}")
