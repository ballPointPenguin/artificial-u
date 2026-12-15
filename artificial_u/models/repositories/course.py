from typing import List, Optional, Tuple

from sqlalchemy import ColumnElement, and_, func, literal, not_, or_
from sqlalchemy.engine import Engine
from sqlalchemy.orm import joinedload, selectinload

from artificial_u.models.core import Course, CourseSettings, Student, Tag
from artificial_u.models.database import (
    CourseConnectionModel,
    CourseModel,
    CourseTagModel,
    DepartmentModel,
    LectureModel,
    ProfessorModel,
    StudentContentAttributeModel,
    StudentModel,
    TagModel,
    TopicModel,
)
from artificial_u.models.repositories.base import BaseRepository
from artificial_u.models.repositories.student_content_attribute import (
    ATTRIBUTE_LISTEN,
    TARGET_LECTURE,
)
from artificial_u.models.visibility import discoverable_courses

# Sort fields that require an outer join on a related table (driven by sort_by value)
_RELATION_JOIN_COLUMNS = {
    "professor": (ProfessorModel, CourseModel.professor_id == ProfessorModel.id),
    "department": (DepartmentModel, CourseModel.department_id == DepartmentModel.id),
    "creator": (StudentModel, CourseModel.created_by == StudentModel.id),
}


class CourseRepository(BaseRepository):
    def __init__(
        self,
        db_url: Optional[str] = None,
        engine: Optional[Engine] = None,
    ):
        super().__init__(db_url=db_url, engine=engine)
        self.model = CourseModel

    # ------------------------------------------------------------------
    # CRUD helpers
    # ------------------------------------------------------------------

    def _convert_student(self, db_student) -> Optional[Student]:
        if not db_student:
            return None
        if getattr(db_student, "id", None) is None:
            return None
        return Student(
            id=db_student.id,
            name=db_student.name,
            email=db_student.email,
            auth0_sub=getattr(db_student, "auth0_sub", None),
            role=getattr(db_student, "role", "viewer"),
            coins=getattr(db_student, "coins", 0),
            is_active=getattr(db_student, "is_active", True),
        )

    def _convert_course(self, db_course: CourseModel) -> Course:
        student_obj = getattr(db_course, "student", None)
        course_student = None
        if student_obj is not None and isinstance(getattr(student_obj, "id", None), int):
            course_student = self._convert_student(student_obj)

        language = getattr(db_course, "language", None)
        if language is not None and not isinstance(language, str):
            language = None

        settings = getattr(db_course, "settings", None)
        if not isinstance(settings, dict):
            settings = {}

        return Course(
            id=db_course.id,
            code=db_course.code,
            title=db_course.title,
            description=db_course.description,
            lectures_per_week=db_course.lectures_per_week,
            level=db_course.level,
            total_weeks=db_course.total_weeks,
            language=language,
            status=db_course.status,
            notes=getattr(db_course, "notes", None),
            department_id=db_course.department_id,
            professor_id=db_course.professor_id,
            created_by=db_course.created_by,
            created_with=db_course.created_with,
            image_url=db_course.image_url,
            image_created_with=db_course.image_created_with,
            settings=CourseSettings.model_validate(settings),
            created_at=db_course.created_at,
            updated_at=db_course.updated_at,
            student=course_student,
            connected_course_ids=list(db_course.connected_course_ids),
            tags=[
                Tag(
                    id=tag.id,
                    slug=tag.slug,
                    name=tag.name,
                    language=tag.language,
                    created_at=tag.created_at,
                )
                for tag in (getattr(db_course, "tags", None) or [])
            ],
            lectures_with_audio_count=0,
            lectures_listened_count=0,
            topics_count=0,
        )

    # ------------------------------------------------------------------
    # Legacy CRUD interface (used by services/tests)
    # ------------------------------------------------------------------

    def create(self, course: Course) -> Course:
        with self.get_session() as session:
            db_course = CourseModel(
                code=course.code,
                title=course.title,
                description=course.description,
                lectures_per_week=course.lectures_per_week,
                level=course.level,
                total_weeks=course.total_weeks,
                language=course.language,
                status=course.status,
                notes=getattr(course, "notes", None),
                department_id=course.department_id,
                professor_id=course.professor_id,
                created_by=course.created_by,
                created_with=course.created_with,
                image_url=getattr(course, "image_url", None),
                image_created_with=getattr(course, "image_created_with", None),
                settings=course.settings.model_dump(exclude_none=True),
            )

            session.add(db_course)
            session.commit()
            session.refresh(db_course)

            created_course = self._convert_course(db_course)
            course.id = created_course.id
            course.created_at = created_course.created_at
            course.updated_at = created_course.updated_at
            return course

    def get(self, course_id: int) -> Optional[Course]:
        with self.get_session() as session:
            db_course = (
                session.query(self.model)
                .options(joinedload(self.model.student), selectinload(self.model.tags))
                .filter_by(id=course_id)
                .first()
            )
            if db_course:
                return self._convert_course(db_course)
        return None

    def get_by_code(self, code: str) -> Optional[Course]:
        with self.get_session() as session:
            db_course = (
                session.query(self.model)
                .options(selectinload(self.model.tags))
                .filter_by(code=code)
                .first()
            )
            if db_course:
                return self._convert_course(db_course)
        return None

    def list(
        self,
        department_id: Optional[int] = None,
        professor_id: Optional[int] = None,
        course_filter: Optional[ColumnElement[bool]] = None,
    ) -> List[Course]:
        """
        List courses, optionally by department/professor. `course_filter` is an
        extra criterion on CourseModel (e.g. discoverable_courses()).
        """
        with self.get_session() as session:
            query = session.query(self.model)
            if department_id is not None:
                query = query.filter_by(department_id=department_id)
            if professor_id is not None:
                query = query.filter_by(professor_id=professor_id)
            if course_filter is not None:
                query = query.filter(course_filter)
            db_courses = query.all()
            return [self._convert_course(course) for course in db_courses]

    def update(self, course: Course) -> Course:
        with self.get_session() as session:
            db_course = session.query(self.model).filter_by(id=course.id).first()
            if not db_course:
                raise ValueError(f"Course with ID {course.id} not found")

            db_course.code = course.code
            db_course.title = course.title
            db_course.description = course.description
            db_course.lectures_per_week = course.lectures_per_week
            db_course.level = course.level
            db_course.total_weeks = course.total_weeks
            db_course.language = course.language
            db_course.status = course.status
            db_course.notes = getattr(course, "notes", None)
            db_course.department_id = course.department_id
            db_course.professor_id = course.professor_id
            db_course.created_by = course.created_by
            db_course.created_with = course.created_with
            if hasattr(db_course, "image_url"):
                db_course.image_url = getattr(course, "image_url", None)
            if hasattr(db_course, "image_created_with"):
                db_course.image_created_with = getattr(course, "image_created_with", None)
            # Assign a fresh dict so SQLAlchemy detects the JSONB change
            db_course.settings = course.settings.model_dump(exclude_none=True)

            session.commit()
            session.refresh(db_course)

            updated_course = self._convert_course(db_course)
            course.updated_at = updated_course.updated_at
            return course

    def delete(self, course_id: int) -> bool:
        with self.get_session() as session:
            db_course = session.query(self.model).filter_by(id=course_id).first()
            if not db_course:
                return False
            session.delete(db_course)
            session.commit()
            return True

    def find_disallowed_connections(
        self,
        course_id: Optional[int],
        connected_course_ids: List[int],
        viewer: Optional[Student],
    ) -> List[int]:
        """
        Return the IDs in `connected_course_ids` that `viewer` may not newly connect.

        A connection makes a course discoverable from the other course's page, so
        new connections are limited to courses `viewer` may discover (published,
        their own hidden courses, or anything for admins). Existing connections
        are always kept, even if the connected course has since been hidden.

        Args:
            course_id: The course being edited, or None when creating a course
            connected_course_ids: The requested set of connected course IDs
            viewer: The student making the change
        """
        if not connected_course_ids:
            return []
        with self.get_session() as session:
            existing: set[int] = set()
            if course_id is not None:
                db_course = session.query(self.model).filter_by(id=course_id).first()
                if db_course:
                    existing = set(db_course.connected_course_ids)
            # Unknown IDs aren't matched here; set_connected_courses reports them
            undiscoverable_ids = {
                row[0]
                for row in session.query(CourseModel.id).filter(
                    CourseModel.id.in_(set(connected_course_ids)),
                    not_(discoverable_courses(viewer)),
                )
            }
            return sorted(undiscoverable_ids - existing)

    def set_connected_courses(self, course_id: int, connected_course_ids: List[int]) -> Course:
        with self.get_session() as session:
            db_course = session.query(self.model).filter_by(id=course_id).first()
            if not db_course:
                raise ValueError(f"Course with ID {course_id} not found")

            if course_id in (connected_course_ids or []):
                raise ValueError("A course cannot be connected to itself")

            normalized_ids = sorted(set(connected_course_ids or []))

            if normalized_ids:
                existing_ids = {
                    row[0]
                    for row in session.query(CourseModel.id)
                    .filter(CourseModel.id.in_(normalized_ids))
                    .all()
                }
                missing_ids = sorted(set(normalized_ids) - existing_ids)
                if missing_ids:
                    raise ValueError(f"Connected course IDs not found: {missing_ids}")

            session.query(CourseConnectionModel).filter(
                or_(
                    CourseConnectionModel.course_id == course_id,
                    CourseConnectionModel.connected_course_id == course_id,
                )
            ).delete(synchronize_session=False)

            for connected_id in normalized_ids:
                source_id, target_id = sorted((course_id, connected_id))
                session.add(
                    CourseConnectionModel(
                        course_id=source_id,
                        connected_course_id=target_id,
                    )
                )

            session.commit()
            session.refresh(db_course)
            return self._convert_course(db_course)

    @staticmethod
    def _lectures_listened_subquery(session, requesting_student_id: Optional[int]):
        """
        Distinct topics the student has marked listen=complete, per course.

        Partial listens are ignored. Returns (subquery_or_None, selectable column).
        """
        if requesting_student_id is None:
            return None, literal(0).label("listen_count")

        lectures_listened_sq = (
            session.query(
                LectureModel.course_id,
                func.count(func.distinct(LectureModel.topic_id)).label("listen_count"),
            )
            .join(
                StudentContentAttributeModel,
                and_(
                    StudentContentAttributeModel.target_id == LectureModel.id,
                    StudentContentAttributeModel.target_type == TARGET_LECTURE,
                    StudentContentAttributeModel.attribute == ATTRIBUTE_LISTEN,
                    StudentContentAttributeModel.value == "complete",
                    StudentContentAttributeModel.student_id == requesting_student_id,
                ),
            )
            .group_by(LectureModel.course_id)
            .subquery()
        )
        return lectures_listened_sq, lectures_listened_sq.c.listen_count

    @staticmethod
    def _apply_list_filters(
        query,
        session,
        *,
        department_id: Optional[int],
        professor_id: Optional[int],
        level: Optional[str],
        title: Optional[str],
        created_by: Optional[int],
        language: Optional[str],
        tags: Optional[List[str]],
        status: Optional[str],
        include_own_hidden: bool,
        requesting_student_id: Optional[int],
    ):
        """Apply list filters to a course query (mutates and returns query)."""
        if department_id:
            query = query.filter(CourseModel.department_id == department_id)
        if professor_id:
            query = query.filter(CourseModel.professor_id == professor_id)
        if level:
            query = query.filter(CourseModel.level == level)
        if title:
            query = query.filter(CourseModel.title.ilike(f"%{title}%"))
        if created_by:
            query = query.filter(CourseModel.created_by == created_by)
        if language is not None:
            query = query.filter(CourseModel.language == language)
        for tag_slug in tags or []:
            query = query.filter(
                CourseModel.id.in_(
                    session.query(CourseTagModel.course_id)
                    .join(TagModel, TagModel.id == CourseTagModel.tag_id)
                    .filter(TagModel.slug == tag_slug)
                )
            )

        if status:
            if include_own_hidden and requesting_student_id:
                query = query.filter(
                    or_(
                        CourseModel.status == status,
                        (CourseModel.status == "hidden")
                        & (CourseModel.created_by == requesting_student_id),
                    )
                )
            else:
                query = query.filter(CourseModel.status == status)

        return query

    def list_and_count(
        self,
        page: int = 1,
        size: int = 10,
        sort_by: str = "updated_at",
        order: str = "desc",
        department_id: Optional[int] = None,
        professor_id: Optional[int] = None,
        level: Optional[str] = None,
        title: Optional[str] = None,
        created_by: Optional[int] = None,
        status: Optional[str] = None,
        include_own_hidden: bool = False,
        requesting_student_id: Optional[int] = None,
        language: Optional[str] = None,
        tags: Optional[List[str]] = None,
    ) -> Tuple[List[Course], int]:
        """
        List courses with advanced filtering, sorting, pagination, and counts.
        Returns a tuple of (courses, total_count).

        Args:
            include_own_hidden: If True, include hidden courses created by requesting_student_id
            requesting_student_id: ID of the student making the request (for own hidden courses)
            tags: Tag slugs the course must all carry (AND semantics)
        """
        with self.get_session() as session:
            # Subquery for lectures with audio
            # Count distinct topics (not total lectures) to handle multiple revisions
            lectures_audio_sq = (
                session.query(
                    LectureModel.course_id,
                    func.count(func.distinct(LectureModel.topic_id)).label("audio_count"),
                )
                .filter(LectureModel.audio_url.isnot(None))
                .group_by(LectureModel.course_id)
                .subquery()
            )

            # Subquery for total topics
            topics_sq = (
                session.query(
                    TopicModel.course_id,
                    func.count(TopicModel.id).label("topics_count"),
                )
                .group_by(TopicModel.course_id)
                .subquery()
            )

            lectures_listened_sq, listen_count_column = self._lectures_listened_subquery(
                session, requesting_student_id
            )

            # Main query
            query = (
                session.query(
                    CourseModel,
                    lectures_audio_sq.c.audio_count,
                    topics_sq.c.topics_count,
                    listen_count_column,
                )
                .outerjoin(lectures_audio_sq, CourseModel.id == lectures_audio_sq.c.course_id)
                .outerjoin(topics_sq, CourseModel.id == topics_sq.c.course_id)
                .options(
                    joinedload(CourseModel.professor),
                    joinedload(CourseModel.department),
                    joinedload(CourseModel.student),
                    selectinload(CourseModel.tags),
                )
            )
            if lectures_listened_sq is not None:
                query = query.outerjoin(
                    lectures_listened_sq, CourseModel.id == lectures_listened_sq.c.course_id
                )

            query = self._apply_list_filters(
                query,
                session,
                department_id=department_id,
                professor_id=professor_id,
                level=level,
                title=title,
                created_by=created_by,
                language=language,
                tags=tags,
                status=status,
                include_own_hidden=include_own_hidden,
                requesting_student_id=requesting_student_id,
            )

            # Get total count before sorting and pagination
            total_count = query.count()

            # Sorting - explicit whitelist of supported sort columns.
            # Coalesce the two subquery counts so courses with no audio/topics
            # (NULL via OUTER JOIN) sort as 0 rather than as "largest".
            listen_sort = (
                func.coalesce(lectures_listened_sq.c.listen_count, 0)
                if lectures_listened_sq is not None
                else literal(0)
            )
            sort_column_map = {
                "code": CourseModel.code,
                "title": CourseModel.title,
                "level": CourseModel.level,
                "status": CourseModel.status,
                "created_at": CourseModel.created_at,
                "updated_at": CourseModel.updated_at,
                "professor": ProfessorModel.name,
                "department": DepartmentModel.name,
                "creator": StudentModel.name,
                "audio_count": func.coalesce(lectures_audio_sq.c.audio_count, 0),
                "topics_count": func.coalesce(topics_sq.c.topics_count, 0),
                "listen_count": listen_sort,
            }

            # Add the join required to sort by a related table's column
            join_spec = _RELATION_JOIN_COLUMNS.get(sort_by or "")
            if join_spec is not None:
                join_model, join_on = join_spec
                query = query.outerjoin(join_model, join_on)

            sort_column = sort_column_map.get(sort_by or "", CourseModel.updated_at)
            direction_fn = sort_column.asc if order == "asc" else sort_column.desc
            # Secondary sort by id keeps pagination stable when primary values tie
            query = query.order_by(direction_fn(), CourseModel.id.desc())

            # Pagination
            query = query.limit(size).offset((page - 1) * size)

            # Execute query
            results = query.all()

            # Process results into Course models
            courses = []
            for course_model, audio_count, topics_count, listen_count in results:
                course = Course.model_validate(course_model, from_attributes=True)
                course.lectures_with_audio_count = audio_count or 0
                course.topics_count = topics_count or 0
                course.lectures_listened_count = listen_count or 0
                courses.append(course)

            return courses, total_count

    def list_recent(self, limit: int = 20) -> List[Course]:
        """List most recent courses ordered by ID descending."""
        with self.get_session() as session:
            db_courses = (
                session.query(self.model)
                .options(
                    joinedload(self.model.professor),
                    joinedload(self.model.department),
                    joinedload(self.model.student),
                    selectinload(self.model.tags),
                )
                .order_by(self.model.id.desc())
                .limit(limit)
                .all()
            )
            return [Course.model_validate(c, from_attributes=True) for c in db_courses]
