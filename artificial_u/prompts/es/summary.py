"""Plantilla de instrucciones para el resumen de clase magistral (versión en español)."""

from artificial_u.prompts.base import PromptTemplate

SUMMARY_XML_STRUCTURE = """
<output>
  <summary>[GENERAR]</summary>
</output>
"""

EXAMPLE_SUMMARY = """
<summary>
  La sesión introduce la geología glaciar mediante prácticas de laboratorio, muestras de campo
  y ejercicios cartográficos, con especial atención a los procesos de erosión, transporte y
  sedimentación. Aborda formaciones características de los Pirineos y de la cordillera de los
  Andes, como morrenas, valles en artesa y depósitos fluvioglaciares. Los avisos cubren los
  protocolos de seguridad en el campo, el próximo tema dedicado a la dinámica de los glaciares
  y las lecturas recomendadas.
</summary>
"""

SUMMARY_PROMPT = PromptTemplate(
    template=f"""
Genera un resumen de clase magistral respetando esta estructura XML:
{SUMMARY_XML_STRUCTURE}

Instrucciones:
- Todos los campos (marcados con [GENERAR]) deben completarse con valores generados.
- Resume la transcripción de la clase que figura a continuación en 50 a 100 palabras,
  abarcando los temas generales tratados y los principales avisos o actividades.
- Devuelve únicamente el resumen, envuelto en una única etiqueta <summary>.

Ejemplo:
{EXAMPLE_SUMMARY}

Transcripción de la clase:
{{lecture_content}}
""",
    required_vars=["lecture_content"],
)


def get_summary_prompt(lecture_content: str) -> str:
    """Genera las instrucciones de resumen para una clase magistral."""
    return SUMMARY_PROMPT.format(lecture_content=lecture_content)
