"""Plantilla de instrucciones para las etiquetas de cursos (versión en español)."""

from typing import Any, Dict, List, Optional

from artificial_u.models.converters import partial_course_to_xml
from artificial_u.prompts.base import PromptTemplate

TAGS_XML_STRUCTURE = """<tags>
  <tag>[Nombre de la etiqueta]</tag>
  <tag>[Otro nombre de etiqueta]</tag>
</tags>"""

EXAMPLE_TAGS = """<tags>
  <tag>Filosofía de la Mente</tag>
  <tag>Conciencia</tag>
  <tag>Ciencias Cognitivas</tag>
  <tag>Neurociencia</tag>
</tags>"""

# Límite del contexto de temario para no sobrecargar las instrucciones
MAX_TOPIC_TITLES = 30

COURSE_TAGS_PROMPT = PromptTemplate(
    template=f"""
Genera etiquetas temáticas para el curso universitario descrito a continuación.

Reglas:
- Devuelve entre 3 y 7 elementos `<tag>`.
- Cada etiqueta debe ser un sintagma nominal breve en español, de una a tres palabras,
  con mayúscula inicial.
- Las etiquetas describen el contenido del curso: ámbitos, temas y métodos.
  Una etiqueta sobre el nivel o carácter del curso (p. ej., «Introducción», «Práctico»)
  es bienvenida si resulta distintiva.
- Prioriza ENCARECIDAMENTE la reutilización de etiquetas del vocabulario existente cuando
  encajen; inventa una etiqueta nueva solo si ninguna del vocabulario aplica.
- No te limites a repetir el nombre del departamento; las etiquetas deben aportar
  información adicional.
- Sin duplicados ni casi duplicados (p. ej., no devuelvas a la vez «Ética» y «Éticas»).
- Escapa los caracteres sensibles en XML dentro de los nodos de texto,
  en especial `&`, `<` y `>`.

Estructura XML requerida:
{TAGS_XML_STRUCTURE}

Información del curso:
{{course_xml}}
{{department_context}}{{topics_context}}{{vocabulary_context}}
Ejemplo de salida correctamente formateada:
{EXAMPLE_TAGS}

Envuelve tu respuesta en etiquetas <output>, proporcionando únicamente el elemento <tags>.
""",
    required_vars=[
        "course_xml",
        "department_context",
        "topics_context",
        "vocabulary_context",
    ],
)


def get_course_tags_prompt(
    course_data: Dict[str, Any],
    *,
    department_name: Optional[str] = None,
    topic_titles: Optional[List[str]] = None,
    existing_tags: Optional[List[str]] = None,
) -> str:
    """Genera las instrucciones de creación de etiquetas para un curso.

    Args:
        course_data: Atributos del curso (código, título, descripción, nivel, ...).
        department_name: Nombre del departamento que imparte el curso.
        topic_titles: Títulos de los temas del programa del curso.
        existing_tags: Vocabulario de etiquetas existente a priorizar, de mayor a menor uso.
    """
    course_xml_str = partial_course_to_xml(course_data)

    department_context = f"Departamento: {department_name}\n" if department_name else ""

    topics_context = ""
    if topic_titles:
        titles = "\n".join(f"- {title}" for title in topic_titles[:MAX_TOPIC_TITLES])
        topics_context = f"Títulos de los temas del programa del curso:\n{titles}\n"

    vocabulary_context = ""
    if existing_tags:
        vocabulary = "\n".join(f"- {name}" for name in existing_tags)
        vocabulary_context = (
            "Vocabulario de etiquetas existente (de mayor a menor uso, "
            f"reutilizar con preferencia):\n{vocabulary}\n"
        )

    try:
        return COURSE_TAGS_PROMPT.format(
            course_xml=course_xml_str,
            department_context=department_context,
            topics_context=topics_context,
            vocabulary_context=vocabulary_context,
        )
    except ValueError as e:
        raise ValueError(f"Error al formatear COURSE_TAGS_PROMPT: {e}")
