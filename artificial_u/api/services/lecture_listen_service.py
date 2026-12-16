"""API service for per-student lecture listening state."""

from typing import Any, Dict, List, Optional

from fastapi import HTTPException, status

from artificial_u.api.models.lecture_listen import (
    LectureListenState,
    LectureListenStateList,
)
from artificial_u.models.repositories.factory import RepositoryFactory
from artificial_u.models.repositories.student_content_attribute import (
    ATTRIBUTE_LISTEN,
    TARGET_LECTURE,
)
from artificial_u.services.lecture_listen import (
    LISTEN_COMPLETE,
    LISTEN_UNHEARD,
    advance_listen_state,
    state_from_progress,
)


class LectureListenService:
    """Load and update the current student's lecture listening state."""

    def __init__(self, repository_factory: RepositoryFactory):
        self.repository_factory = repository_factory

    def _require_lecture(self, lecture_id: int) -> None:
        if self.repository_factory.lecture.get(lecture_id) is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Lecture {lecture_id} not found",
            )

    def _maybe_remove_from_playlist(
        self, student_id: int, lecture_id: int, previous: str, next_state: str
    ) -> None:
        """Drop the lecture from playlists on the first transition to complete."""
        if previous == LISTEN_COMPLETE or next_state != LISTEN_COMPLETE:
            return
        self.repository_factory.playlist.remove_on_listen_complete(student_id, lecture_id)

    def list_states(self, student_id: int, lecture_ids: List[int]) -> LectureListenStateList:
        rows = self.repository_factory.student_content_attribute.list_for_targets(
            student_id, TARGET_LECTURE, ATTRIBUTE_LISTEN, lecture_ids
        )
        items = [
            LectureListenState(lecture_id=row.target_id, state=row.value)
            for row in rows
            if row.value in ("partial", "complete")
        ]
        return LectureListenStateList(items=items)

    def set_state(self, student_id: int, lecture_id: int, state: str) -> LectureListenState:
        self._require_lecture(lecture_id)
        repo = self.repository_factory.student_content_attribute
        existing = repo.get(student_id, TARGET_LECTURE, lecture_id, ATTRIBUTE_LISTEN)
        previous = existing.value if existing is not None else LISTEN_UNHEARD

        if state == LISTEN_UNHEARD:
            repo.delete(student_id, TARGET_LECTURE, lecture_id, ATTRIBUTE_LISTEN)
            return LectureListenState(lecture_id=lecture_id, state=LISTEN_UNHEARD)

        details: Dict[str, Any] = dict(existing.details or {}) if existing is not None else {}
        details["source"] = "manual"
        repo.upsert(
            student_id,
            TARGET_LECTURE,
            lecture_id,
            ATTRIBUTE_LISTEN,
            state,
            details,
        )
        self._maybe_remove_from_playlist(student_id, lecture_id, previous, state)
        return LectureListenState(lecture_id=lecture_id, state=state)  # type: ignore[arg-type]

    def record_progress(
        self,
        student_id: int,
        lecture_id: int,
        furthest_seconds: float,
        duration_seconds: float,
        ended: bool,
    ) -> LectureListenState:
        self._require_lecture(lecture_id)
        repo = self.repository_factory.student_content_attribute
        existing = repo.get(student_id, TARGET_LECTURE, lecture_id, ATTRIBUTE_LISTEN)
        current = existing.value if existing is not None else LISTEN_UNHEARD
        candidate = state_from_progress(furthest_seconds, duration_seconds, ended)
        next_state = advance_listen_state(current, candidate)

        previous_furthest = 0.0
        if existing is not None and isinstance(existing.details, dict):
            stored = existing.details.get("furthest_seconds")
            if isinstance(stored, (int, float)):
                previous_furthest = float(stored)
        furthest = max(previous_furthest, furthest_seconds)

        if next_state == LISTEN_UNHEARD:
            return LectureListenState(lecture_id=lecture_id, state=LISTEN_UNHEARD)

        details: Optional[Dict[str, Any]] = {
            "furthest_seconds": furthest,
            "duration_seconds": duration_seconds,
            "source": "playback",
        }
        if existing is None or next_state != current or furthest != previous_furthest:
            repo.upsert(
                student_id,
                TARGET_LECTURE,
                lecture_id,
                ATTRIBUTE_LISTEN,
                next_state,
                details,
            )
            self._maybe_remove_from_playlist(student_id, lecture_id, current, next_state)
        return LectureListenState(lecture_id=lecture_id, state=next_state)  # type: ignore[arg-type]
