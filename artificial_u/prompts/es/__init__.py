"""Módulo de instrucciones en español (es) para ArtificialU."""

from artificial_u.prompts.es.course import get_course_prompt
from artificial_u.prompts.es.department import get_department_prompt
from artificial_u.prompts.es.lecture import get_lecture_prompt
from artificial_u.prompts.es.professor import get_professor_prompt
from artificial_u.prompts.es.summary import get_summary_prompt
from artificial_u.prompts.es.system import get_system_prompt
from artificial_u.prompts.es.tags import get_course_tags_prompt
from artificial_u.prompts.es.topics import get_next_topic_prompt, get_topics_prompt

__all__ = [
    "get_course_prompt",
    "get_department_prompt",
    "get_lecture_prompt",
    "get_professor_prompt",
    "get_summary_prompt",
    "get_system_prompt",
    "get_course_tags_prompt",
    "get_next_topic_prompt",
    "get_topics_prompt",
]
