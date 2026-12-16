"""
Repository module for ArtificialU database operations.
"""

from artificial_u.models.repositories.base import BaseRepository
from artificial_u.models.repositories.course import CourseRepository
from artificial_u.models.repositories.department import DepartmentRepository
from artificial_u.models.repositories.factory import RepositoryFactory
from artificial_u.models.repositories.faculty import FacultyRepository
from artificial_u.models.repositories.featured import FeaturedItemRepository
from artificial_u.models.repositories.lecture import LectureRepository
from artificial_u.models.repositories.playlist import PlaylistRepository
from artificial_u.models.repositories.professor import ProfessorRepository
from artificial_u.models.repositories.student import StudentRepository
from artificial_u.models.repositories.tag import TagRepository
from artificial_u.models.repositories.topic import TopicRepository
from artificial_u.models.repositories.voice import VoiceRepository

__all__ = [
    "BaseRepository",
    "CourseRepository",
    "DepartmentRepository",
    "FacultyRepository",
    "FeaturedItemRepository",
    "LectureRepository",
    "PlaylistRepository",
    "ProfessorRepository",
    "StudentRepository",
    "RepositoryFactory",
    "TagRepository",
    "TopicRepository",
    "VoiceRepository",
]
