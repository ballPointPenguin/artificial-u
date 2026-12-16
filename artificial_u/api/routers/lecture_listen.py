"""Endpoints for the current student's lecture listening state."""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query, status

from artificial_u.api.dependencies import ensure_student, get_repository_factory
from artificial_u.api.models.lecture_listen import (
    LectureListenProgress,
    LectureListenState,
    LectureListenStateList,
    LectureListenStateUpdate,
)
from artificial_u.api.services.lecture_listen_service import LectureListenService
from artificial_u.models.core import Student
from artificial_u.models.repositories.factory import RepositoryFactory

router = APIRouter(tags=["lecture-listen"])

MAX_LISTEN_STATE_IDS = 200


def get_lecture_listen_service(
    repository_factory: RepositoryFactory = Depends(get_repository_factory),
) -> LectureListenService:
    """Build the lecture listening service."""
    return LectureListenService(repository_factory)


def parse_lecture_ids(ids: str) -> List[int]:
    """Parse a comma-separated lecture id list, capped at 200 ids."""
    if not ids.strip():
        return []
    parts = [part.strip() for part in ids.split(",") if part.strip()]
    if len(parts) > MAX_LISTEN_STATE_IDS:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"At most {MAX_LISTEN_STATE_IDS} lecture ids can be requested",
        )
    parsed: List[int] = []
    seen = set()
    for part in parts:
        try:
            lecture_id = int(part)
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Lecture ids must be integers",
            ) from exc
        if lecture_id not in seen:
            seen.add(lecture_id)
            parsed.append(lecture_id)
    return parsed


@router.get(
    "/students/me/lecture-listen-states",
    response_model=LectureListenStateList,
    summary="List lecture listening states",
    description="Return stored listening states for the current student. Omitted ids are unheard.",
)
def list_lecture_listen_states(
    ids: str = Query("", description="Comma-separated lecture ids, at most 200"),
    student: Student = Depends(ensure_student),
    service: LectureListenService = Depends(get_lecture_listen_service),
) -> LectureListenStateList:
    """Return stored listening states for the requested lectures."""
    return service.list_states(student.id, parse_lecture_ids(ids))


@router.put(
    "/lectures/{lecture_id}/listen-state",
    response_model=LectureListenState,
    summary="Set lecture listening state",
    description="Store a manual listening state for the current student.",
)
def set_lecture_listen_state(
    lecture_id: int,
    body: LectureListenStateUpdate,
    student: Student = Depends(ensure_student),
    service: LectureListenService = Depends(get_lecture_listen_service),
) -> LectureListenState:
    """Set the current student's listening state for one lecture."""
    return service.set_state(student.id, lecture_id, body.state)


@router.post(
    "/lectures/{lecture_id}/listen-progress",
    response_model=LectureListenState,
    summary="Record lecture playback progress",
    description="Advance listening state from playback progress. State never moves backward.",
)
def record_lecture_listen_progress(
    lecture_id: int,
    body: LectureListenProgress,
    student: Student = Depends(ensure_student),
    service: LectureListenService = Depends(get_lecture_listen_service),
) -> LectureListenState:
    """Advance the current student's listening state from playback progress."""
    return service.record_progress(
        student.id,
        lecture_id,
        body.furthest_seconds,
        body.duration_seconds,
        body.ended,
    )
