"""
Repository for Playlist and lecture-listen operations.
"""

from __future__ import annotations

import secrets
from datetime import datetime
from typing import List, Optional, Sequence

from sqlalchemy import func
from sqlalchemy.orm import joinedload

from artificial_u.models.core import LectureListen, Playlist, PlaylistItem
from artificial_u.models.database import (
    CourseModel,
    LectureListenModel,
    LectureModel,
    PlaylistItemModel,
    PlaylistModel,
    TopicModel,
)
from artificial_u.models.repositories.base import BaseRepository
from artificial_u.models.repositories.lecture import LectureRepository


def generate_playlist_public_id() -> str:
    """Opaque URL-safe id (no student id leakage)."""
    return secrets.token_urlsafe(12)


class PlaylistRepository(BaseRepository):
    """Repository for playlists, items, and listen completion."""

    @staticmethod
    def _playlist_to_model(row: PlaylistModel) -> Playlist:
        return Playlist(
            id=row.id,
            public_id=row.public_id,
            student_id=row.student_id,
            name=row.name,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )

    @staticmethod
    def _item_to_model(
        row: PlaylistItemModel,
        *,
        lecture: Optional[LectureModel] = None,
        topic: Optional[TopicModel] = None,
        course: Optional[CourseModel] = None,
    ) -> PlaylistItem:
        lecture = lecture or row.lecture
        topic = topic or (lecture.topic if lecture is not None else None)
        course = course or (lecture.course if lecture is not None else None)
        return PlaylistItem(
            id=row.id,
            playlist_id=row.playlist_id,
            lecture_id=row.lecture_id,
            position=row.position,
            keep_after_listen=bool(row.keep_after_listen),
            created_at=row.created_at,
            lecture_title=lecture.title if lecture is not None else None,
            lecture_audio_url=lecture.audio_url if lecture is not None else None,
            lecture_timeline_url=lecture.timeline_url if lecture is not None else None,
            lecture_images_timeline_url=(
                getattr(lecture, "images_timeline_url", None) if lecture is not None else None
            ),
            lecture_duration=lecture.duration if lecture is not None else None,
            course_id=lecture.course_id if lecture is not None else None,
            course_code=course.code if course is not None else None,
            course_title=course.title if course is not None else None,
            topic_id=lecture.topic_id if lecture is not None else None,
            topic_title=topic.title if topic is not None else None,
            topic_week=topic.week if topic is not None else None,
            topic_order=topic.order if topic is not None else None,
        )

    @staticmethod
    def _listen_to_model(row: LectureListenModel) -> LectureListen:
        return LectureListen(
            id=row.id,
            student_id=row.student_id,
            lecture_id=row.lecture_id,
            listened_at=row.listened_at,
        )

    def get_by_public_id(self, public_id: str) -> Optional[Playlist]:
        with self.get_session() as session:
            row = session.query(PlaylistModel).filter(PlaylistModel.public_id == public_id).first()
            return self._playlist_to_model(row) if row else None

    def get_by_student_id(self, student_id: int) -> Optional[Playlist]:
        with self.get_session() as session:
            row = (
                session.query(PlaylistModel).filter(PlaylistModel.student_id == student_id).first()
            )
            return self._playlist_to_model(row) if row else None

    def get_or_create_for_student(self, student_id: int, *, name: str = "My Playlist") -> Playlist:
        """Return the student's playlist, creating one if needed (MVP: one per student)."""
        with self.get_session() as session:
            row = (
                session.query(PlaylistModel).filter(PlaylistModel.student_id == student_id).first()
            )
            if row:
                return self._playlist_to_model(row)

            now = datetime.now()
            row = PlaylistModel(
                public_id=generate_playlist_public_id(),
                student_id=student_id,
                name=name,
                created_at=now,
                updated_at=now,
            )
            session.add(row)
            session.commit()
            session.refresh(row)
            return self._playlist_to_model(row)

    def list_items(self, playlist_id: int) -> List[PlaylistItem]:
        with self.get_session() as session:
            rows = (
                session.query(PlaylistItemModel)
                .options(
                    joinedload(PlaylistItemModel.lecture).joinedload(LectureModel.topic),
                    joinedload(PlaylistItemModel.lecture).joinedload(LectureModel.course),
                )
                .filter(PlaylistItemModel.playlist_id == playlist_id)
                .order_by(PlaylistItemModel.position, PlaylistItemModel.id)
                .all()
            )
            return [self._item_to_model(row) for row in rows]

    def has_listened(self, student_id: int, lecture_id: int) -> bool:
        with self.get_session() as session:
            return (
                session.query(LectureListenModel.id)
                .filter(
                    LectureListenModel.student_id == student_id,
                    LectureListenModel.lecture_id == lecture_id,
                )
                .first()
                is not None
            )

    def _next_position(self, session, playlist_id: int) -> int:
        max_pos = (
            session.query(func.max(PlaylistItemModel.position))
            .filter(PlaylistItemModel.playlist_id == playlist_id)
            .scalar()
        )
        return 0 if max_pos is None else int(max_pos) + 1

    def add_lecture(
        self,
        playlist_id: int,
        lecture_id: int,
        *,
        keep_after_listen: bool,
    ) -> PlaylistItem:
        """
        Append a lecture to the playlist. Idempotent: if already present, returns existing.
        """
        with self.get_session() as session:
            existing = (
                session.query(PlaylistItemModel)
                .options(
                    joinedload(PlaylistItemModel.lecture).joinedload(LectureModel.topic),
                    joinedload(PlaylistItemModel.lecture).joinedload(LectureModel.course),
                )
                .filter(
                    PlaylistItemModel.playlist_id == playlist_id,
                    PlaylistItemModel.lecture_id == lecture_id,
                )
                .first()
            )
            if existing:
                return self._item_to_model(existing)

            row = PlaylistItemModel(
                playlist_id=playlist_id,
                lecture_id=lecture_id,
                position=self._next_position(session, playlist_id),
                keep_after_listen=keep_after_listen,
                created_at=datetime.now(),
            )
            session.add(row)
            playlist = session.get(PlaylistModel, playlist_id)
            if playlist:
                playlist.updated_at = datetime.now()
            session.commit()
            session.refresh(row)
            # Re-load with relationships
            row = (
                session.query(PlaylistItemModel)
                .options(
                    joinedload(PlaylistItemModel.lecture).joinedload(LectureModel.topic),
                    joinedload(PlaylistItemModel.lecture).joinedload(LectureModel.course),
                )
                .filter(PlaylistItemModel.id == row.id)
                .one()
            )
            return self._item_to_model(row)

    def add_lectures(
        self,
        playlist_id: int,
        lecture_ids: Sequence[int],
        *,
        listened_lecture_ids: set[int],
    ) -> List[PlaylistItem]:
        """Append multiple lectures in order, skipping duplicates."""
        added: List[PlaylistItem] = []
        for lecture_id in lecture_ids:
            item = self.add_lecture(
                playlist_id,
                lecture_id,
                keep_after_listen=lecture_id in listened_lecture_ids,
            )
            added.append(item)
        return added

    def remove_item(self, playlist_id: int, item_id: int) -> bool:
        with self.get_session() as session:
            row = (
                session.query(PlaylistItemModel)
                .filter(
                    PlaylistItemModel.id == item_id,
                    PlaylistItemModel.playlist_id == playlist_id,
                )
                .first()
            )
            if not row:
                return False
            session.delete(row)
            playlist = session.get(PlaylistModel, playlist_id)
            if playlist:
                playlist.updated_at = datetime.now()
            session.commit()
            return True

    def reorder_items(
        self, playlist_id: int, ordered_item_ids: Sequence[int]
    ) -> List[PlaylistItem]:
        """
        Set positions from the given ordered list of item ids.
        All ids must belong to the playlist; extras keep relative order after.
        """
        with self.get_session() as session:
            rows = (
                session.query(PlaylistItemModel)
                .filter(PlaylistItemModel.playlist_id == playlist_id)
                .all()
            )
            by_id = {row.id: row for row in rows}
            if not ordered_item_ids:
                return [self._item_to_model(r) for r in sorted(rows, key=lambda r: r.position)]

            missing = [item_id for item_id in ordered_item_ids if item_id not in by_id]
            if missing:
                raise ValueError(f"Playlist items not found: {missing}")

            seen = set(ordered_item_ids)
            remainder = [
                row.id
                for row in sorted(rows, key=lambda r: (r.position, r.id))
                if row.id not in seen
            ]
            final_order = list(ordered_item_ids) + remainder

            for index, item_id in enumerate(final_order):
                by_id[item_id].position = index

            playlist = session.get(PlaylistModel, playlist_id)
            if playlist:
                playlist.updated_at = datetime.now()
            session.commit()

        return self.list_items(playlist_id)

    def mark_listened(self, student_id: int, lecture_id: int) -> tuple[bool, int]:
        """
        Record a completed listen. On first transition to listened, remove matching
        playlist items that are not keep_after_listen.

        Returns:
            (newly_listened, removed_item_count)
        """
        with self.get_session() as session:
            existing = (
                session.query(LectureListenModel)
                .filter(
                    LectureListenModel.student_id == student_id,
                    LectureListenModel.lecture_id == lecture_id,
                )
                .first()
            )
            if existing:
                return False, 0

            session.add(
                LectureListenModel(
                    student_id=student_id,
                    lecture_id=lecture_id,
                    listened_at=datetime.now(),
                )
            )

            playlists = (
                session.query(PlaylistModel).filter(PlaylistModel.student_id == student_id).all()
            )
            removed = 0
            for playlist in playlists:
                items = (
                    session.query(PlaylistItemModel)
                    .filter(
                        PlaylistItemModel.playlist_id == playlist.id,
                        PlaylistItemModel.lecture_id == lecture_id,
                        PlaylistItemModel.keep_after_listen.is_(False),
                    )
                    .all()
                )
                for item in items:
                    session.delete(item)
                    removed += 1
                if items:
                    playlist.updated_at = datetime.now()

            session.commit()
            return True, removed

    def list_listened_lecture_ids(self, student_id: int, lecture_ids: Sequence[int]) -> set[int]:
        if not lecture_ids:
            return set()
        with self.get_session() as session:
            rows = (
                session.query(LectureListenModel.lecture_id)
                .filter(
                    LectureListenModel.student_id == student_id,
                    LectureListenModel.lecture_id.in_(list(lecture_ids)),
                )
                .all()
            )
            return {row[0] for row in rows}

    def list_course_lectures_with_audio_ordered(self, course_id: int) -> List[int]:
        """
        Return latest-revision lecture ids for a course that have audio,
        ordered by topic week then order.
        """
        with self.get_session() as session:
            latest_revisions = LectureRepository._latest_revisions(session, course_id=course_id)
            rows = (
                session.query(LectureModel.id)
                .join(latest_revisions, LectureRepository._is_latest(latest_revisions))
                .join(TopicModel, LectureModel.topic_id == TopicModel.id)
                .filter(
                    LectureModel.course_id == course_id,
                    LectureModel.audio_url.isnot(None),
                    LectureModel.audio_url != "",
                )
                .order_by(TopicModel.week, TopicModel.order, LectureModel.id)
                .all()
            )
            return [row[0] for row in rows]

    def get_item(self, playlist_id: int, item_id: int) -> Optional[PlaylistItem]:
        with self.get_session() as session:
            row = (
                session.query(PlaylistItemModel)
                .options(
                    joinedload(PlaylistItemModel.lecture).joinedload(LectureModel.topic),
                    joinedload(PlaylistItemModel.lecture).joinedload(LectureModel.course),
                )
                .filter(
                    PlaylistItemModel.id == item_id,
                    PlaylistItemModel.playlist_id == playlist_id,
                )
                .first()
            )
            return self._item_to_model(row) if row else None
