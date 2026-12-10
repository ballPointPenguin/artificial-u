"""Plantillas de instrucciones para cursos (versión en español)."""

from typing import Any, Dict, List, Optional

from artificial_u.models.converters import (
    connected_courses_to_xml,
    courses_to_xml,
    department_to_xml,
    partial_course_to_xml,
    professor_to_xml,
    topics_to_xml,
)
from artificial_u.prompts.base import PromptTemplate

COURSE_XML_STRUCTURE = """<course>
  <code>[Código del curso]</code>
  <title>[Título del curso]</title>
  <description>[Descripción del curso]</description>
  <level>[Nivel del curso: "Licenciatura" o "Posgrado"]</level>
  <lectures_per_week>[Número de sesiones por semana]</lectures_per_week>
  <total_weeks>[Número total de semanas]</total_weeks>
  <notes>[Indicación pedagógica o lingüística opcional; omitir o dejar vacío]</notes>
  <topics>
    <topic>
      <title>[Tema semanal o título de la unidad]</title>
      <week>[Número de semana]</week>
      <order>[Orden dentro de la semana]</order>
      <content>
        <lecture>[Título o descripción sugerente de la clase]</lecture>
        <readings>
          <reading>[Obra de referencia, artículo o texto primario]</reading>
          <reading>[Lectura 2]</reading>
        </readings>
        <objectives>
          <objective>[Objetivo de aprendizaje 1]</objective>
          <objective>[Objetivo de aprendizaje 2]</objective>
        </objectives>
      </content>
    </topic>
  </topics>
</course>"""

EXAMPLE_COURSE_1 = """<course>
  <code>FILO215</code>
  <title>Filosofía de la mente y la conciencia</title>
  <description>Una indagación sobre la naturaleza de la vida mental, la experiencia subjetiva,
  la identidad personal y la inteligencia artificial, desde el dualismo cartesiano hasta las
  ciencias cognitivas contemporáneas.</description>
  <level>Licenciatura</level>
  <lectures_per_week>1</lectures_per_week>
  <total_weeks>4</total_weeks>
  <topics>
    <topic>
      <title>El «problema difícil» de la conciencia</title>
      <week>1</week>
      <order>1</order>
      <content>
        <lecture>¿Qué se siente ser un murciélago? Definir la experiencia subjetiva</lecture>
        <readings>
          <reading>Nagel, Thomas. «¿Cómo es ser un murciélago?»</reading>
          <reading>Chalmers, David. «Afrontando el problema de la conciencia».</reading>
        </readings>
        <objectives>
          <objective>Distinguir la conciencia fenoménica de la explicación funcional</objective>
        </objectives>
      </content>
    </topic>
    <topic>
      <title>Fisicalismo y qualia</title>
      <week>2</week>
      <order>1</order>
      <content>
        <lecture>La habitación de Mary y el argumento del conocimiento</lecture>
        <readings>
          <reading>Jackson, Frank. «Epiphenomenal Qualia».</reading>
          <reading>Dennett, Daniel. La conciencia explicada (selección).</reading>
        </readings>
        <objectives>
          <objective>Evaluar las respuestas fisicalistas al argumento del conocimiento</objective>
        </objectives>
      </content>
    </topic>
  </topics>
</course>"""

COURSE_PROMPT = PromptTemplate(
    template=f"""
Genera un curso universitario completo junto con su programa semanal (temario) en formato XML,
transformando temas amplios, ideas libres o referencias a investigadores, autores y pensadores
en un plan de estudios coherente y riguroso.

Estructura XML:
{COURSE_XML_STRUCTURE}

Pasos y pautas:
1. Definir la identidad del curso:
   - `<code>` y `<title>`: Crea un código de curso adecuado y un título académico sugerente.
   - `<description>`: Redacta una presentación concisa al estilo de un catálogo universitario que
     sintetice el alcance intelectual y la problemática central del curso.
   - `<level>`: Elige "Licenciatura" o "Posgrado" según la complejidad y el público destinatario.
   - `<total_weeks>` y `<lectures_per_week>`:
     - Por defecto, planifica de 10 a 12 semanas con 1 tema principal por semana, o aumenta a
       2 temas por semana cuando el campo sea amplio o interdisciplinario (máximo 3 sesiones por semana).
     - Respeta cualquier valor solicitado explícitamente por el usuario.
   - `<notes>` (opcional):
     - Omite `<notes>` o déjalo vacío por defecto. NO copies las instrucciones en bruto del
       usuario ni repitas aquí la descripción del curso.
     - Rellena `<notes>` con una directriz clara y concisa únicamente si la petición contiene una
       indicación pedagógica, estilística, de formato o de idioma importante para la redacción de
       las futuras clases (p. ej.: «Aunque es un curso de matemáticas, prioriza un enfoque narrativo
       adaptado al audio sin fórmulas pesadas»). Si `<user_notes>` ya aparece en los datos parciales,
       consérvalo o refínalo.

2. Diseñar el programa semana a semana (`<topics>`):
   - Organiza la materia en una progresión lógica de unidades `<topic>` que cubran cada hueco
     desde la semana 1 hasta `total_weeks` y desde el orden 1 hasta `lectures_per_week`
     (`total_weeks * lectures_per_week` elementos `<topic>` en total).
   - `<title>`: Asigna a cada unidad un tema conceptual claro que impulse el hilo argumental del curso.
   - `<content>`:
     - `<lecture>`: Incluye un título de sesión atractivo o una breve descripción conceptual.
     - `<readings>`: Asocia a cada tema sugerencias de lecturas pertinentes (obras fundacionales,
       artículos, ensayos o fuentes primarias).
     - `<objectives>` (opcional) y `<notes>` (opcional): Objetivos de aprendizaje o contexto.

3. Tono y salvaguardas:
   - Académico y conciso: Adopta un estilo erudito, informativo y sintético que privilegie la
     estructura conceptual y las conexiones intelectuales.
   - El fondo antes que la logística: Céntrate estrictamente en la arquitectura intelectual (temas,
     sesiones, lecturas). No incluyas cláusulas administrativas (criterios de evaluación, asistencia)
     ni sesiones de «repaso / recapitulación» sin contenido nuevo.
   - Escapa los caracteres sensibles en XML dentro de los nodos de texto, especialmente `&` (`&amp;`),
     `<` (`&lt;`) y `>` (`&gt;`).
   - Si a continuación se proporciona ya un borrador de programa junto con nuevas indicaciones del
     usuario, trata los detalles del curso y los temas existentes como un borrador de trabajo y
     revisa todos los campos (`title`, `code`, `description`, `level`, `lectures_per_week`,
     `total_weeks`) así como `<topics>` que sea necesario ajustar para atender los cambios solicitados.

Cursos existentes (para contexto y evitar repeticiones):
{{existing_courses_xml}}

Cursos vinculados (prerrequisitos o secuencias explícitas — alinéate con ellos):
{{connected_courses_xml}}
{{related_courses_topics_context}}
Información del departamento:
{{department_xml}}

Información del profesor:
{{professor_xml}}

Información parcial del curso:
{{partial_course_xml}}
{{existing_topics_context}}
{{freeform_prompt_text}}

Ejemplo de curso correctamente formateado (abreviado a 2 semanas a modo de muestra):
{EXAMPLE_COURSE_1}

Envuelve tu respuesta en etiquetas <output>, proporcionando únicamente el elemento <course> (con su bloque <topics>).
""",
    required_vars=[
        "existing_courses_xml",
        "connected_courses_xml",
        "related_courses_topics_context",
        "department_xml",
        "professor_xml",
        "partial_course_xml",
        "existing_topics_context",
        "freeform_prompt_text",
    ],
)


def get_course_prompt(
    existing_courses: List[Dict[str, Any]],
    department_data: Dict[str, Any],
    professor_data: Dict[str, Any],
    partial_course_attrs: Dict[str, Any],
    freeform_prompt: Optional[str] = None,
    connected_courses: Optional[List[Dict[str, Any]]] = None,
    existing_topics: Optional[List[Dict[str, Any]]] = None,
    related_courses_topics_context: Optional[str] = None,
) -> str:
    """Genera las instrucciones de curso y programa a partir de los datos proporcionados.

    Args:
        existing_courses: Lista de diccionarios de atributos de cursos existentes.
        department_data: Diccionario de atributos del departamento.
        professor_data: Diccionario de atributos del profesor.
        partial_course_attrs: Diccionario de atributos conocidos o parciales del curso.
        freeform_prompt: Texto libre opcional para contexto o indicaciones de revisión.
        connected_courses: Cursos vinculados explícitamente para contexto de secuencia.
        existing_topics: Lista opcional de temas del borrador actual en una revisión.
        related_courses_topics_context: Contexto opcional de temas de cursos vinculados.

    Returns:
        Cadena de instrucciones formateada.
    """
    existing_courses_xml_str = courses_to_xml(existing_courses)
    connected_courses_xml_str = connected_courses_to_xml(connected_courses or [])
    department_xml_str = department_to_xml(department_data, missing_marker="[no especificado]")
    professor_xml_str = professor_to_xml(professor_data, missing_marker="[no especificado]")
    partial_course_xml_str = partial_course_to_xml(partial_course_attrs)

    topics_list = existing_topics or partial_course_attrs.get("topics")
    existing_topics_context = ""
    if topics_list:
        existing_topics_xml = topics_to_xml(topics_list)
        existing_topics_context = (
            "\nTemas actuales del borrador del programa (revisa y actualiza estos temas "
            f"así como los detalles del curso según las indicaciones del usuario):\n{existing_topics_xml}\n"
        )

    related_context = (
        f"\n{related_courses_topics_context}\n" if related_courses_topics_context else ""
    )

    freeform_prompt_text = (
        f"Indicaciones / ideas del usuario para el curso:\n{freeform_prompt}\n"
        if freeform_prompt
        else ""
    )

    try:
        return COURSE_PROMPT.format(
            existing_courses_xml=existing_courses_xml_str,
            connected_courses_xml=connected_courses_xml_str,
            related_courses_topics_context=related_context,
            department_xml=department_xml_str,
            professor_xml=professor_xml_str,
            partial_course_xml=partial_course_xml_str,
            existing_topics_context=existing_topics_context,
            freeform_prompt_text=freeform_prompt_text,
        )
    except ValueError as e:
        raise ValueError(f"Error al formatear COURSE_PROMPT: {e}")
