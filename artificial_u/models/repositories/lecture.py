"""
Lecture repository for database operations.
"""

from typing import Any, Dict, List, Optional

from sqlalchemy import ColumnElement, func, or_
from sqlalchemy.orm import joinedload

from artificial_u.models.core import Lecture
from artificial_u.models.database import CourseModel, LectureModel, StudentContentAttributeModel
from artificial_u.models.repositories.base import BaseRepository


class LectureRepository(BaseRepository):
    """Repository for Lecture operations."""

    @staticmethod
    def _calculate_word_count(content: Optional[str]) -> Optional[int]:
        if content is None:
            return None

        words = [word for word in content.strip().split() if word]
        return len(words)

    @staticmethod
    def _to_model(
        db_lecture: LectureModel, student_dict: Optional[Dict[str, Any]] = None
    ) -> Lecture:
        language = getattr(db_lecture, "language", None)
        if language is not None and not isinstance(language, str):
            language = None

        return Lecture(
            id=db_lecture.id,
            revision=db_lecture.revision,
            content=db_lecture.content,
            summary=db_lecture.summary,
            title=db_lecture.title,
            audio_url=db_lecture.audio_url,
            transcript_url=db_lecture.transcript_url,
            timeline_url=db_lecture.timeline_url,
            images_timeline_url=getattr(db_lecture, "images_timeline_url", None),
            language=language,
            course_id=db_lecture.course_id,
            topic_id=db_lecture.topic_id,
            voice_id=getattr(db_lecture, "voice_id", None),
            word_count=db_lecture.word_count,
            duration=db_lecture.duration,
            tts_backend=db_lecture.tts_backend,
            tts_model=db_lecture.tts_model,
            created_by=db_lecture.created_by,
            created_with=db_lecture.created_with,
            created_at=db_lecture.created_at,
            updated_at=db_lecture.updated_at,
            student=student_dict,
        )

    @staticmethod
    def _student_dict(db_lecture: LectureModel) -> Optional[Dict[str, Any]]:
        """Attribution details of the lecture's creator, if any."""
        student = db_lecture.student
        if not student:
            return None
        return {"id": student.id, "name": student.name, "email": student.email}

    @staticmethod
    def _latest_revisions(session, course_id: Optional[int] = None):
        """Subquery of (topic_id, max_revision), optionally limited to one course."""
        query = session.query(
            LectureModel.topic_id, func.max(LectureModel.revision).label("max_revision")
        )
        if course_id is not None:
            query = query.filter(LectureModel.course_id == course_id)
        return query.group_by(LectureModel.topic_id).subquery()

    @staticmethod
    def _is_latest(latest_revisions):
        """Join condition keeping only each topic's latest lecture revision."""
        return (LectureModel.topic_id == latest_revisions.c.topic_id) & (
            LectureModel.revision == latest_revisions.c.max_revision
        )

    @staticmethod
    def _apply_filters(
        query,
        *,
        course_id: Optional[int],
        professor_id: Optional[int],
        topic_id: Optional[int],
        search_query: Optional[str],
        course_filter: Optional[ColumnElement[bool]],
    ):
        """Apply the list/count filters to a lecture query."""
        if course_id is not None:
            query = query.filter(LectureModel.course_id == course_id)

        if professor_id is not None or course_filter is not None:
            query = query.join(CourseModel, LectureModel.course_id == CourseModel.id)
        if professor_id is not None:
            query = query.filter(CourseModel.professor_id == professor_id)
        if course_filter is not None:
            query = query.filter(course_filter)

        if topic_id is not None:
            query = query.filter(LectureModel.topic_id == topic_id)

        if search_query:
            # Search in content, summary, and title
            query = query.filter(
                or_(
                    LectureModel.content.ilike(f"%{search_query}%"),
                    LectureModel.summary.ilike(f"%{search_query}%"),
                    LectureModel.title.ilike(f"%{search_query}%"),
                )
            )
        return query

    def create(self, lecture: Lecture) -> Lecture:
        """Create a new lecture."""
        with self.get_session() as session:
            # If revision is not provided, calculate the next revision for the topic.
            if lecture.revision is None:
                max_revision = (
                    session.query(func.max(LectureModel.revision))
                    .filter(LectureModel.topic_id == lecture.topic_id)
                    .scalar()
                )
                lecture.revision = (max_revision or 0) + 1

            word_count = self._calculate_word_count(lecture.content)

            db_lecture = LectureModel(
                revision=lecture.revision,
                content=lecture.content,
                summary=lecture.summary,
                title=lecture.title,
                audio_url=lecture.audio_url,
                transcript_url=lecture.transcript_url,
                timeline_url=lecture.timeline_url,
                images_timeline_url=lecture.images_timeline_url,
                language=lecture.language,
                course_id=lecture.course_id,
                topic_id=lecture.topic_id,
                word_count=word_count,
                duration=lecture.duration,
                tts_backend=lecture.tts_backend,
                tts_model=lecture.tts_model,
                created_by=lecture.created_by,
                created_with=lecture.created_with,
            )

            session.add(db_lecture)
            session.commit()
            session.refresh(db_lecture)

            lecture.id = db_lecture.id
            lecture.word_count = word_count
            return lecture

    def get(self, lecture_id: int) -> Optional[Lecture]:
        """
        Get a lecture by ID.

        Args:
            lecture_id: The ID of the lecture to retrieve

        Returns:
            Optional[Lecture]: The lecture if found, None otherwise
        """
        with self.get_session() as session:
            db_lecture = (
                session.query(LectureModel)
                .options(joinedload(LectureModel.student))
                .filter_by(id=lecture_id)
                .first()
            )
            if not db_lecture:
                return None

            return self._to_model(db_lecture, self._student_dict(db_lecture))

    def get_content(self, lecture_id: int) -> Optional[str]:
        """
        Get the content of a lecture by ID.

        Args:
            lecture_id: The ID of the lecture to retrieve content for

        Returns:
            Optional[str]: The lecture content if found, None otherwise
        """
        with self.get_session() as session:
            lecture = session.query(LectureModel).filter_by(id=lecture_id).first()
            return lecture.content if lecture else None

    def get_audio_url(self, lecture_id: int) -> Optional[str]:
        """Get the audio URL for a lecture."""
        with self.get_session() as session:
            lecture = session.get(LectureModel, lecture_id)
            return lecture.audio_url if lecture else None

    def get_transcript_url(self, lecture_id: int) -> Optional[str]:
        """Get the transcript URL for a lecture."""
        with self.get_session() as session:
            lecture = session.get(LectureModel, lecture_id)
            return lecture.transcript_url if lecture else None

    def list_by_course(self, course_id: int) -> List[Lecture]:
        """
        List all lectures for a specific course, returning only the latest revision for each topic.

        Args:
            course_id: ID of the course to get lectures for

        Returns:
            List[Lecture]: List of lectures for the specified course (latest revision per topic)
        """
        with self.get_session() as session:
            latest_revisions = self._latest_revisions(session, course_id=course_id)

            # Query to get lectures with the latest revision
            query = session.query(LectureModel).join(
                latest_revisions, self._is_latest(latest_revisions)
            )
            # Eager-load student relationship for attribution metadata
            query = query.options(joinedload(LectureModel.student))

            db_lectures = query.all()

            results: List[Lecture] = []
            for lecture in db_lectures:
                results.append(self._to_model(lecture, self._student_dict(lecture)))

            return results

    def list_by_topic(self, topic_id: int) -> List[Lecture]:
        """
        List all lectures for a specific topic, returning only the latest revision.

        Args:
            topic_id: ID of the topic to get lectures for

        Returns:
            List[Lecture]: List containing the latest revision lecture for the specified topic
        """
        with self.get_session() as session:
            # Get the latest revision for this topic
            latest_revision = (
                session.query(func.max(LectureModel.revision))
                .filter(LectureModel.topic_id == topic_id)
                .scalar()
            )

            if latest_revision is None:
                return []

            # Get the lecture with the latest revision
            db_lecture = (
                session.query(LectureModel)
                .options(joinedload(LectureModel.student))
                .filter(LectureModel.topic_id == topic_id, LectureModel.revision == latest_revision)
                .first()
            )

            if not db_lecture:
                return []

            return [self._to_model(db_lecture, self._student_dict(db_lecture))]

    def list_all_revisions_by_topic(self, topic_id: int) -> List[Lecture]:
        """
        List every lecture revision for a topic, oldest first.

        Unlike ``list`` and ``list_by_topic``, this does not collapse to the latest revision.
        """
        with self.get_session() as session:
            db_lectures = (
                session.query(LectureModel)
                .filter(LectureModel.topic_id == topic_id)
                .order_by(LectureModel.revision)
                .all()
            )
            return [self._to_model(db_lecture) for db_lecture in db_lectures]

    def count(
        self,
        course_id: Optional[int] = None,
        professor_id: Optional[int] = None,
        topic_id: Optional[int] = None,
        search_query: Optional[str] = None,
        course_filter: Optional[ColumnElement[bool]] = None,
    ) -> int:
        """
        Count lectures with filtering, counting only the latest revision for each topic.

        Args:
            course_id: Filter by course ID
            professor_id: Filter by professor ID
            topic_id: Filter by topic ID
            search_query: Search query for content/summary/title
            course_filter: Criterion on CourseModel (e.g. discoverable_courses())

        Returns:
            int: Total count of latest revision lectures matching the filters
        """
        with self.get_session() as session:
            latest_revisions = self._latest_revisions(session)

            # Query to count lectures with the latest revision
            query = session.query(LectureModel).join(
                latest_revisions, self._is_latest(latest_revisions)
            )

            query = self._apply_filters(
                query,
                course_id=course_id,
                professor_id=professor_id,
                topic_id=topic_id,
                search_query=search_query,
                course_filter=course_filter,
            )

            return query.count()

    def list(
        self,
        page: int = 1,
        size: int = 10,
        course_id: Optional[int] = None,
        professor_id: Optional[int] = None,
        topic_id: Optional[int] = None,
        search_query: Optional[str] = None,
        course_filter: Optional[ColumnElement[bool]] = None,
    ) -> List[Lecture]:
        """
        List lectures with filtering and pagination,
        returning only the latest revision for each topic.

        Args:
            page: Page number (1-indexed)
            size: Items per page
            course_id: Filter by course ID
            professor_id: Filter by professor ID
            topic_id: Filter by topic ID
            search_query: Search query for content/summary/title
            course_filter: Criterion on CourseModel (e.g. discoverable_courses())

        Returns:
            List[Lecture]: List of lectures (latest revision per topic)
        """
        with self.get_session() as session:
            latest_revisions = self._latest_revisions(session)

            # Query to get lectures with the latest revision
            query = session.query(LectureModel).join(
                latest_revisions, self._is_latest(latest_revisions)
            )

            query = self._apply_filters(
                query,
                course_id=course_id,
                professor_id=professor_id,
                topic_id=topic_id,
                search_query=search_query,
                course_filter=course_filter,
            )

            # Eager-load student for attribution metadata (avoids one query per lecture)
            query = query.options(joinedload(LectureModel.student))

            # Apply pagination
            offset = (page - 1) * size
            query = query.order_by(LectureModel.id).offset(offset).limit(size)

            # Execute query
            db_lectures = query.all()

            results: List[Lecture] = []
            for lecture in db_lectures:
                results.append(self._to_model(lecture, self._student_dict(lecture)))

            return results

    def list_briefs(
        self,
        course_id: Optional[int] = None,
        limit: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """
        List lecture briefs (id, course_id, topic_id, title, summary only) for a course,
        returning only the latest revision for each topic.
        This method excludes the large 'content' field for better performance.

        Args:
            course_id: Filter by course ID (required)
            limit: Maximum number of lectures to return (optional)

        Returns:
            List[Dict]: List of lecture brief dictionaries with keys: id, course_id, topic_id, title, summary
        """
        with self.get_session() as session:
            latest_revisions = self._latest_revisions(session)

            # Query to get only the fields needed for LectureBrief
            query = session.query(
                LectureModel.id,
                LectureModel.course_id,
                LectureModel.topic_id,
                LectureModel.title,
                LectureModel.summary,
                LectureModel.audio_url,
                LectureModel.transcript_url,
                LectureModel.timeline_url,
                LectureModel.images_timeline_url,
            ).join(latest_revisions, self._is_latest(latest_revisions))

            # Apply course_id filter (required)
            if course_id is not None:
                query = query.filter(LectureModel.course_id == course_id)

            # Order by id for consistent results (must be before limit/offset)
            query = query.order_by(LectureModel.id)

            # Apply limit if provided
            if limit is not None:
                query = query.limit(limit)

            # Execute query and convert to list of dicts
            results = query.all()
            return [
                {
                    "id": row.id,
                    "course_id": row.course_id,
                    "topic_id": row.topic_id,
                    "title": row.title,
                    "summary": row.summary,
                    "audio_url": row.audio_url,
                    "transcript_url": row.transcript_url,
                    "timeline_url": row.timeline_url,
                    "images_timeline_url": row.images_timeline_url,
                }
                for row in results
            ]

    def update(self, lecture: Lecture) -> Lecture:
        """
        Update an existing lecture.

        Args:
            lecture: Lecture object with updated fields

        Returns:
            Lecture: Updated lecture
        """
        with self.get_session() as session:
            db_lecture = session.get(LectureModel, lecture.id)
            if not db_lecture:
                raise ValueError(f"Lecture with ID {lecture.id} not found")

            # Update fields
            db_lecture.content = lecture.content
            db_lecture.revision = lecture.revision
            db_lecture.summary = lecture.summary
            db_lecture.title = lecture.title
            db_lecture.audio_url = lecture.audio_url
            db_lecture.transcript_url = lecture.transcript_url
            db_lecture.timeline_url = lecture.timeline_url
            db_lecture.images_timeline_url = lecture.images_timeline_url
            db_lecture.course_id = lecture.course_id
            db_lecture.topic_id = lecture.topic_id
            db_lecture.word_count = self._calculate_word_count(lecture.content)
            db_lecture.duration = lecture.duration
            db_lecture.tts_backend = lecture.tts_backend
            db_lecture.tts_model = lecture.tts_model
            db_lecture.created_by = lecture.created_by
            db_lecture.created_with = lecture.created_with

            session.add(db_lecture)
            session.commit()

            lecture.word_count = db_lecture.word_count
            return lecture

    def update_fields(self, lecture_id: int, update_data: Dict[str, any]) -> Lecture:
        """
        Partially update fields on an existing lecture, avoiding lost updates.

        Only the fields provided in update_data will be modified.

        Args:
            lecture_id: ID of the lecture to update
            update_data: Mapping of column names to new values

        Returns:
            Lecture: The updated lecture model

        Raises:
            ValueError: If the lecture does not exist
        """
        with self.get_session() as session:
            db_lecture = session.get(LectureModel, lecture_id)
            if not db_lecture:
                raise ValueError(f"Lecture with ID {lecture_id} not found")

            # Apply only provided fields
            allowed_fields = {
                "content",
                "revision",
                "summary",
                "title",
                "audio_url",
                "transcript_url",
                "course_id",
                "timeline_url",
                "images_timeline_url",
                "language",
                "topic_id",
                "voice_id",
                "duration",
                "tts_backend",
                "tts_model",
                "created_by",
                "created_with",
            }
            for key, value in update_data.items():
                if key in allowed_fields:
                    setattr(db_lecture, key, value)

            if "content" in update_data:
                db_lecture.word_count = self._calculate_word_count(db_lecture.content)

            session.add(db_lecture)
            session.commit()
            session.refresh(db_lecture)

            return self._to_model(db_lecture)

    @staticmethod
    def _delete_lecture_attributes(session, lecture_ids: List[int]) -> None:
        """Remove per-student attributes that pointed at these lectures.

        ``student_content_attributes.target_id`` has no foreign key, so lecture
        deletion has to clear those rows explicitly.
        """
        if not lecture_ids:
            return
        session.query(StudentContentAttributeModel).filter(
            StudentContentAttributeModel.target_type == "lecture",
            StudentContentAttributeModel.target_id.in_(lecture_ids),
        ).delete(synchronize_session=False)

    def delete(self, lecture_id: int) -> bool:
        """
        Delete a lecture.

        Args:
            lecture_id: ID of the lecture to delete

        Returns:
            bool: True if lecture was deleted, False if not found
        """
        with self.get_session() as session:
            db_lecture = session.query(LectureModel).filter_by(id=lecture_id).first()

            if not db_lecture:
                return False

            self._delete_lecture_attributes(session, [lecture_id])
            session.delete(db_lecture)
            session.commit()

            return True

    def delete_by_course(self, course_id: int) -> int:
        """
        Delete all lectures for a specific course.

        Args:
            course_id: ID of the course whose lectures should be deleted

        Returns:
            Number of lectures deleted
        """
        with self.get_session() as session:
            lecture_ids = [
                row[0]
                for row in session.query(LectureModel.id).filter_by(course_id=course_id).all()
            ]
            self._delete_lecture_attributes(session, lecture_ids)
            result = session.query(LectureModel).filter_by(course_id=course_id).delete()
            session.commit()
            return result

    def delete_by_topic(self, topic_id: int) -> int:
        """
        Delete all lectures for a specific topic.

        Args:
            topic_id: ID of the topic whose lectures should be deleted

        Returns:
            Number of lectures deleted
        """
        with self.get_session() as session:
            lecture_ids = [
                row[0]
                for row in session.query(LectureModel.id).filter_by(topic_id=topic_id).all()
            ]
            self._delete_lecture_attributes(session, lecture_ids)
            result = session.query(LectureModel).filter_by(topic_id=topic_id).delete()
            session.commit()
            return result
