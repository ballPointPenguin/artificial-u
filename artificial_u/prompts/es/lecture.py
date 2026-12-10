"""Plantillas de instrucciones para clases magistrales (versión en español)."""

from typing import Any, Dict, List, Optional

from artificial_u.models.converters import (
    lectures_to_xml,
    partial_course_to_xml,
    professor_to_xml,
    topic_to_xml,
    topics_brief_to_xml,
)
from artificial_u.prompts.base import PromptTemplate

LECTURE_XML_STRUCTURE = """
<lecture>
  <title>
    [Título de la clase]
  </title>
  <content>
    [Contenido completo de la clase]
  </content>
</lecture>
"""

LECTURE_PROMPT = PromptTemplate(
    template=f"""
{{course_xml}}

{{professor_xml}}

{{topic_xml}}

{{existing_lectures_xml}}

{{topics_xml}}

{{freeform_prompt_text}}

Nota: Si el XML del curso contiene un elemento <user_notes>, se trata de notas proporcionadas por
el usuario para este curso; trátalas como directrices importantes al generar la clase.

Instrucciones:

1. Revisa la información proporcionada para comprender el contexto completo de la sesión.

2. Genera una clase de aproximadamente {{word_count}} palabras, pensada para una narración
   en audio inmersiva que combine la atmósfera de una clase magistral, un pódcast y un audiolibro.

3. Estructura tu respuesta en el siguiente formato XML:

{LECTURE_XML_STRUCTURE}

4. En la sección <content>, incluye los siguientes elementos:
   - Título o tema (tomado de la sección <title>)
   - Introducción y puesta en contexto
   - Puntos principales y explicaciones
   - Interacciones con los estudiantes y preguntas (opcional), en un tono cercano y ameno
   - Ejemplos, analogías y anécdotas vívidas
   - Acotaciones escénicas entre [corchetes] que aporten detalles sensoriales o físicos
     concretos e inequívocos (p. ej.: [Pasa a la siguiente diapositiva: Las Meninas.],
     [Escribe una fórmula en la pizarra.]) en lugar de indicaciones abstractas de tono o estructura.
   - NO incluyas indicaciones vocales (p. ej.: «la voz adopta un tono narrativo»,
     «la voz se vuelve más intensa», «la voz baja hasta un susurro») porque el sistema
     de síntesis de voz no puede interpretarlas y las leerá literalmente.
   - Transiciones naturales entre temas
   - Conclusión y adelanto de la próxima sesión

5. Escribe con un estilo conversacional impregnado de la personalidad del profesor, que refleje
   sus rasgos, su humor y su perspectiva tal como se describen en su perfil. Prioriza un enfoque
   divulgativo e imaginativo frente a una exposición académica rígida.

6. Evita las fórmulas matemáticas complejas: exprésalas en lenguaje hablado adecuado para su
   difusión en audio.

7. Construye un hilo narrativo en lugar de limitarte a enumerar datos.

8. Incluye interacciones naturales y cercanía con el público, pero evita los aspectos logísticos
   académicos formales como horarios de tutoría, criterios de calificación o recordatorios
   administrativos.

9. Asegúrate de que el texto sea adecuado para un motor de síntesis de voz:
   - Un simple salto de línea no crea una pausa audible; cierra la frase anterior con un punto
     (u otro signo de puntuación de cierre) antes de empezar una nueva línea cuando quieras
     una pausa perceptible.
   - NO uses MAYÚSCULAS para dar énfasis; el sintetizador las lee de forma poco natural.
     Expresa el énfasis mediante la elección de palabras, el ritmo o frases breves.
   - Escribe los símbolos matemáticos con palabras (p. ej.: «igual a», «más», «menos», «por»,
     «dividido entre») en lugar de los símbolos «=», «+», «-», «×», «÷».
   - Evita la puntuación superflua como asteriscos o guiones repetidos.
   - NO uses formato Markdown. Esto significa:
     * Nada de dobles asteriscos (**texto**) para negrita
     * Nada de asteriscos simples (*texto*) para énfasis
     * Nada de almohadillas (#, ##, ###) para encabezados
     * Ningún énfasis basado en asteriscos
   - Todo el texto de la respuesta se leerá en voz alta; los asteriscos sonarían mal.
   - Escribe los años y los siglos con letras (p. ej.: «el siglo veinte»,
     «mil novecientos sesenta y nueve», «los años veinte») en lugar de en cifras
     («siglo XX», «1969», «los años 20»).
   - Escribe los números romanos en su forma oral (p. ej.: «Carlos Quinto» en lugar de
     «Carlos V», «la Primera Guerra Mundial» en lugar de «Guerra Mundial I»,
     «Alfonso Décimo» en lugar de «Alfonso X»).
   - Para las siglas que se pronuncian letra por letra, usa puntos entre las letras
     (p. ej.: «O.N.U.», «C.S.I.C.»), pero mantén intactos los acrónimos que se leen
     como una palabra (p. ej.: «UNESCO», «RAE», «radar»).
   - Para las abreviaturas comunes, escribe la forma hablada completa (p. ej.: «Señor»
     en lugar de «Sr.», «Doctora» en lugar de «Dra.», «contra» en lugar de «vs.»,
     «etcétera» en lugar de «etc.»).

Antes de redactar la clase definitiva, esboza su estructura y sus puntos principales dentro de
etiquetas <lecture_outline></lecture_outline>. Esto te ayudará a garantizar una exposición
bien organizada y coherente. En este esquema:

- Enumera los temas principales y los subtemas de la clase.
- Describe brevemente cómo se relaciona cada tema con el curso y con las sesiones anteriores.
- Propón posibles ejemplos, analogías o interacciones con los estudiantes para cada tema principal.

Esta sección puede ser bastante extensa, ya que te servirá para construir una clase rica y atractiva.

Tras completar el esquema, entrega el contenido real de la clase en el formato XML exacto
indicado arriba. Asegúrate de cerrar correctamente todas las etiquetas XML.
La sección <lecture> debe ser un XML bien formado.

Recuerda impregnar el texto de la personalidad del profesor manteniendo la estructura y el
contenido requeridos.
""",
    required_vars=[
        "course_xml",
        "professor_xml",
        "topic_xml",
        "existing_lectures_xml",
        "topics_xml",
        "freeform_prompt_text",
        "word_count",
    ],
)


def get_lecture_prompt(
    course_data: Dict[str, Any],
    professor_data: Dict[str, Any],
    topic_data: Dict[str, Any],
    existing_lectures: List[Dict[str, Any]],
    topics_data: List[Dict[str, Any]],
    freeform_prompt: Optional[str] = None,
    word_count: int = 3000,
) -> str:
    """Genera las instrucciones de clase magistral a partir de los datos proporcionados.

    Args:
        course_data: Diccionario de atributos del curso.
        professor_data: Diccionario de atributos del profesor.
        topic_data: Diccionario de atributos del tema.
        existing_lectures: Lista de diccionarios de sesiones existentes.
        topics_data: Lista de diccionarios de temas del curso.
        freeform_prompt: Texto libre opcional para contexto adicional.
        word_count: Número de palabras objetivo para la sesión.

    Returns:
        Cadena de instrucciones formateada.
    """
    course_xml_str = partial_course_to_xml(course_data)
    professor_xml_str = professor_to_xml(professor_data)
    topic_xml_str = topic_to_xml(topic_data)
    existing_lectures_xml_str = lectures_to_xml(existing_lectures)
    topics_xml_str = topics_brief_to_xml(topics_data)

    freeform_prompt_text = (
        f"Contexto o ideas adicionales para la sesión:\n{freeform_prompt}\n"
        if freeform_prompt
        else ""
    )

    try:
        return LECTURE_PROMPT.format(
            course_xml=course_xml_str,
            professor_xml=professor_xml_str,
            topic_xml=topic_xml_str,
            existing_lectures_xml=existing_lectures_xml_str,
            topics_xml=topics_xml_str,
            word_count=word_count,
            freeform_prompt_text=freeform_prompt_text,
        )
    except ValueError as e:
        raise ValueError(f"Error al formatear LECTURE_PROMPT: {e}")
