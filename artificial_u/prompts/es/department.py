"""Plantillas de instrucciones para departamentos (versión en español)."""

from typing import Any, Dict, List, Optional

from artificial_u.models.converters import (
    departments_to_xml,
    faculties_to_xml,
    partial_department_to_xml,
)
from artificial_u.prompts.base import PromptTemplate

DEPARTMENT_XML_STRUCTURE = """
<output>
  <department>
    <name>[GENERATE]</name>
    <code>[GENERATE]</code>
    <faculty>[GENERATE]</faculty>
    <description>[GENERATE]</description>
  </department>
</output>
"""

DEPARTMENT_PROMPT = PromptTemplate(
    template=f"""
Genera un nuevo perfil de departamento respetando esta estructura XML:
{DEPARTMENT_XML_STRUCTURE}

Instrucciones:
- Todos los campos (marcados con [GENERATE]) deben completarse con valores generados.
- Si un campo en 'Información parcial sobre el departamento' ya contiene un valor
  (no [GENERATE]), copia ese valor exactamente en tu salida — no lo sustituyas.
- Asegúrate de que <name> y <code> sean únicos respecto a los listados bajo
  <existing_departments> (comprobación sin distinguir mayúsculas y minúsculas).
- <code> debe ser una abreviatura breve y memorable (de 2 a 8 letras mayúsculas).
- <faculty> DEBE seleccionarse de la lista <existing_faculties> que figura a continuación.
  NO puedes crear facultades nuevas: elige únicamente entre las opciones existentes.
  Escoge la facultad más adecuada según el enfoque del departamento.
  Utiliza el nombre exacto de la facultad tal como aparece en la lista.
- <description> debe ser clara, concisa e informativa sobre las áreas de especialidad del departamento.

Tras generar el perfil, verifica que <name> y <code> sean únicos, que <faculty> coincida
exactamente con una de las facultades existentes (distinguiendo mayúsculas y minúsculas) y
que todos los campos cumplan los requisitos. Si falla alguna validación, corrige y regenera
la salida. Recuerda: solo puedes elegir entre las facultades existentes, nunca crear nuevas.
{{existing_departments_xml}}

{{existing_faculties_xml}}

Información parcial sobre el departamento:
{{partial_department_xml}}

{{freeform_prompt_text}}

Requisitos de formato y salida:
- Devuelve únicamente el bloque XML envuelto en etiquetas <output>,
  conteniendo un único elemento <department> tal como se indica.
- No se permite ningún texto, nota ni marcado fuera del bloque <output>.
""",
    required_vars=[
        "existing_departments_xml",
        "existing_faculties_xml",
        "partial_department_xml",
    ],
)


def get_department_prompt(
    existing_departments: Optional[List[Dict[str, str]]] = None,
    existing_faculties: Optional[List[Dict[str, Any]]] = None,
    partial_attributes: Optional[Dict[str, Any]] = None,
    freeform_prompt: Optional[str] = None,
) -> str:
    """Genera las instrucciones de creación de departamento a partir de los datos proporcionados.

    Args:
        existing_departments: Lista de departamentos existentes como contexto.
        existing_faculties: Lista de facultades existentes para la selección.
        partial_attributes: Diccionario opcional de atributos conocidos para guiar la generación.
        freeform_prompt: Texto libre opcional con indicaciones adicionales.

    Returns:
        Cadena de instrucciones formateada.
    """
    existing_departments_xml_str = departments_to_xml(existing_departments or [])
    existing_faculties_xml_str = faculties_to_xml(existing_faculties or [])
    partial_department_xml_str = partial_department_to_xml(partial_attributes or {})

    prompt_text = f"Indicaciones adicionales:\n{freeform_prompt}\n" if freeform_prompt else ""

    try:
        return DEPARTMENT_PROMPT.format(
            existing_departments_xml=existing_departments_xml_str,
            existing_faculties_xml=existing_faculties_xml_str,
            partial_department_xml=partial_department_xml_str,
            freeform_prompt_text=prompt_text,
        )
    except ValueError as e:
        raise ValueError(f"Error al formatear DEPARTMENT_PROMPT: {e}")
