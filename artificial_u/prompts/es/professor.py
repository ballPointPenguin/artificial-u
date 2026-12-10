"""Plantillas de instrucciones para perfiles de profesores (versión en español)."""

from typing import Any, Dict, List, Optional

from artificial_u.models.converters import partial_professor_to_xml, professors_to_xml
from artificial_u.prompts.base import PromptTemplate

PROFESSOR_XML_STRUCTURE = (
    "<professor>\n"
    "  <name>[GENERATE]</name>\n"
    "  <title>[GENERATE]</title>\n"
    "  <department_name>[GENERATE]</department_name>\n"
    "  <specialization>[GENERATE]</specialization>\n"
    "  <gender>[GENERATE]</gender>\n"
    "  <age>[GENERATE]</age>\n"
    "  <accent>[GENERATE]</accent>\n"
    "  <description>[GENERATE]</description>\n"
    "  <background>[GENERATE]</background>\n"
    "  <personality>[GENERATE]</personality>\n"
    "  <teaching_style>[GENERATE]</teaching_style>\n"
    "</professor>"
)

EXAMPLE_PROFESSOR_1 = (
    "<professor>\n"
    "  <name>Profesora Elena Morales</name>\n"
    "  <title>Catedrática</title>\n"
    "  <department_name>Literatura Comparada</department_name>\n"
    "  <specialization>Literatura hispanoamericana del siglo veinte</specialization>\n"
    "  <gender>Femenino</gender>\n"
    "  <age>52</age>\n"
    "  <accent>Castellano culto</accent>\n"
    "  <description>Viste con sobriedad y elegancia, casi siempre en tonos oscuros. "
    "Mirada aguda, gesto preciso y cabello corto con canas.</description>\n"
    "  <background>Doctorado en la Universidad Complutense de Madrid. Autora de dos "
    "monografías sobre Jorge Luis Borges y Sor Juana Inés de la Cruz.</background>\n"
    "  <personality>Intelectualmente rigurosa, reta a sus estudiantes a cuestionar sus "
    "certezas y valora las argumentaciones matizadas.</personality>\n"
    "  <teaching_style>Seminarios de debate profundo, lectura atenta de los textos "
    "y altas exigencias de participación en clase.</teaching_style>\n"
    "</professor>"
)

PARTIAL_PROFESSOR_PROMPT = PromptTemplate(
    template=f"""
{{freeform_prompt_text}}
Completa el perfil de profesor que figura a continuación.
Utiliza la información ya proporcionada. Para los campos marcados con [GENERATE], inventa
valores realistas y coherentes.

Profesores que ya forman parte de la universidad (para contexto y evitar repeticiones):
{{existing_professors_xml}}

Información parcial proporcionada (úsala si está disponible, genera para [GENERATE]):
{{partial_profile_xml}}

Formato de salida deseado (rellena todos los marcadores):
{PROFESSOR_XML_STRUCTURE}

Ejemplo de perfil completo:
{EXAMPLE_PROFESSOR_1}

Genera el perfil completo.
Envuelve tu respuesta en etiquetas <output>, proporcionando únicamente el elemento <professor>.
""",
    required_vars=[
        "existing_professors_xml",
        "partial_profile_xml",
    ],
)

OPEN_PROFESSOR_PROMPT = PromptTemplate(
    template=f"""
{{freeform_prompt_text}}
Genera un perfil de profesor detallado a partir del contexto y la inspiración anteriores.
Crea un perfil académico completo y realista que incluya el departamento, la especialización
y todos los detalles personales. Consulta la lista de profesores existentes para garantizar
la variedad y evitar repeticiones.

Profesores existentes en el mismo departamento:
{{existing_professors_xml}}

Formato de salida deseado (rellena todos los marcadores):
{PROFESSOR_XML_STRUCTURE}

Ejemplo de perfil completo:
{EXAMPLE_PROFESSOR_1}

Genera el perfil completo del profesor.
Envuelve tu respuesta en etiquetas <output>, proporcionando únicamente el elemento <professor>.
""",
    required_vars=["existing_professors_xml"],
)

GUIDED_PROFESSOR_PROMPT = PromptTemplate(
    template=f"""
{{freeform_prompt_text}}

Tomando como guía la descripción anterior, crea un perfil de profesor que capture su esencia,
su estilo y sus rasgos característicos. Debes crear un profesor que encarne las cualidades,
la trayectoria y el enfoque pedagógico descritos.
Consulta la lista de profesores existentes para garantizar la variedad y evitar repeticiones.

Profesores existentes en el mismo departamento:
{{existing_professors_xml}}

Formato de salida deseado (rellena todos los marcadores):
{PROFESSOR_XML_STRUCTURE}

Ejemplo de perfil completo:
{EXAMPLE_PROFESSOR_1}

Genera el perfil del profesor correspondiente a la descripción proporcionada.
Envuelve tu respuesta en etiquetas <output>, proporcionando únicamente el elemento <professor>.
""",
    required_vars=["existing_professors_xml"],
)


def get_professor_prompt(
    existing_professors: Optional[List[Dict[str, str]]] = None,
    partial_attributes: Optional[Dict[str, Any]] = None,
    freeform_prompt: Optional[str] = None,
) -> str:
    """Selecciona y formatea las instrucciones de generación de profesor adecuadas.

    Args:
        existing_professors: Lista de profesores existentes (diccionarios nombre/especialización)
            para contexto.
        partial_attributes: Diccionario opcional de atributos conocidos.
        freeform_prompt: Texto libre opcional con indicaciones adicionales.

    Returns:
        Cadena de instrucciones formateada lista para el LLM.
    """
    existing_professors = existing_professors or []
    existing_professors_xml_str = professors_to_xml(existing_professors)
    partial_attributes = partial_attributes or {}

    if freeform_prompt:
        if not partial_attributes:
            prompt_text = f"INSPIRACIÓN Y CONTEXTO:\n{freeform_prompt}\n\n"
            return GUIDED_PROFESSOR_PROMPT.format(
                existing_professors_xml=existing_professors_xml_str,
                freeform_prompt_text=prompt_text,
            )
        else:
            prompt_text = (
                f"CONTEXTO Y ORIENTACIÓN:\n{freeform_prompt}\n\n"
                "Utiliza este contexto para guiar la finalización del perfil que sigue.\n\n"
            )
            partial_profile_xml_str = partial_professor_to_xml(partial_attributes)
            return PARTIAL_PROFESSOR_PROMPT.format(
                existing_professors_xml=existing_professors_xml_str,
                partial_profile_xml=partial_profile_xml_str,
                freeform_prompt_text=prompt_text,
            )
    else:
        if not partial_attributes:
            prompt_text = (
                "Crea un perfil de profesor realista y detallado con "
                "características inventadas.\n\n"
            )
            return OPEN_PROFESSOR_PROMPT.format(
                existing_professors_xml=existing_professors_xml_str,
                freeform_prompt_text=prompt_text,
            )
        else:
            prompt_text = ""
            partial_profile_xml_str = partial_professor_to_xml(partial_attributes)
            return PARTIAL_PROFESSOR_PROMPT.format(
                existing_professors_xml=existing_professors_xml_str,
                partial_profile_xml=partial_profile_xml_str,
                freeform_prompt_text=prompt_text,
            )
