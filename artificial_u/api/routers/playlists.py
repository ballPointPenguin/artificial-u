"""
User playlist endpoints.

MVP: one playlist per authenticated student. Public ids are opaque codes so
routes can later support shared/public playlists without exposing student ids.
"""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Path, status
from pydantic import BaseModel, Field, model_validator

from artificial_u.api.dependencies import ensure_student, get_repository_factory
from artificial_u.api.security.auth0 import require_auth
from artificial_u.models.core import Playlist, Student
from artificial_u.models.repositories import RepositoryFactory

router = APIRouter(
    prefix="/playlists",
    tags=["Playlists"],
    dependencies=[Depends(require_auth)],
)


# --- Request / Response models --- #


class PlaylistItemResponse(BaseModel):
    id: int
    playlist_id: int
    lecture_id: int
    position: int
    keep_after_listen: bool
    created_at: Optional[str] = None
    lecture_title: Optional[str] = None
    lecture_audio_url: Optional[str] = None
    lecture_timeline_url: Optional[str] = None
    lecture_images_timeline_url: Optional[str] = None
    lecture_duration: Optional[int] = None
    course_id: Optional[int] = None
    course_code: Optional[str] = None
    course_title: Optional[str] = None
    topic_id: Optional[int] = None
    topic_title: Optional[str] = None
    topic_week: Optional[int] = None
    topic_order: Optional[int] = None


class PlaylistResponse(BaseModel):
    id: int
    public_id: str
    student_id: int
    name: str
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    items: List[PlaylistItemResponse] = Field(default_factory=list)


class PlaylistItemCreate(BaseModel):
    """Add a lecture or every lecture-with-audio from a course."""

    lecture_id: Optional[int] = Field(None, description="Lecture to append")
    course_id: Optional[int] = Field(
        None, description="Course whose lectures-with-audio are appended in order"
    )

    @model_validator(mode="after")
    def exactly_one_source(self):
        if (self.lecture_id is None) == (self.course_id is None):
            raise ValueError("Provide exactly one of lecture_id or course_id")
        return self


class PlaylistReorderRequest(BaseModel):
    ordered_item_ids: List[int] = Field(..., description="Playlist item ids in the desired order")


class LectureListenResponse(BaseModel):
    lecture_id: int
    newly_listened: bool
    removed_from_playlist: int


# --- Helpers --- #


def _playlist_response(playlist: Playlist, items) -> PlaylistResponse:
    return PlaylistResponse(
        id=playlist.id,
        public_id=playlist.public_id,
        student_id=playlist.student_id,
        name=playlist.name,
        created_at=playlist.created_at.isoformat() if playlist.created_at else None,
        updated_at=playlist.updated_at.isoformat() if playlist.updated_at else None,
        items=[_item_response(item) for item in items],
    )


def _item_response(item) -> PlaylistItemResponse:
    return PlaylistItemResponse(
        id=item.id,
        playlist_id=item.playlist_id,
        lecture_id=item.lecture_id,
        position=item.position,
        keep_after_listen=item.keep_after_listen,
        created_at=item.created_at.isoformat() if item.created_at else None,
        lecture_title=item.lecture_title,
        lecture_audio_url=item.lecture_audio_url,
        lecture_timeline_url=item.lecture_timeline_url,
        lecture_images_timeline_url=item.lecture_images_timeline_url,
        lecture_duration=item.lecture_duration,
        course_id=item.course_id,
        course_code=item.course_code,
        course_title=item.course_title,
        topic_id=item.topic_id,
        topic_title=item.topic_title,
        topic_week=item.topic_week,
        topic_order=item.topic_order,
    )


def _require_owned_playlist(
    public_id: str,
    student: Student,
    repository_factory: RepositoryFactory,
) -> Playlist:
    playlist = repository_factory.playlist.get_by_public_id(public_id)
    if not playlist or playlist.student_id != student.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Playlist not found",
        )
    return playlist


# --- Endpoints --- #


@router.get(
    "/me",
    response_model=PlaylistResponse,
    summary="Get or create the current student's playlist",
)
async def get_my_playlist(
    student: Student = Depends(ensure_student),
    repository_factory: RepositoryFactory = Depends(get_repository_factory),
):
    playlist = repository_factory.playlist.get_or_create_for_student(student.id)
    items = repository_factory.playlist.list_items(playlist.id)
    return _playlist_response(playlist, items)


@router.post(
    "/lectures/{lecture_id}/listened",
    response_model=LectureListenResponse,
    summary="Mark a lecture as listened (completed)",
    description=(
        "Records listen completion for the current student. On the first transition "
        "to listened, removes the lecture from the student's playlist unless it was "
        "added after already being listened."
    ),
)
async def mark_lecture_listened(
    lecture_id: int = Path(..., ge=1),
    student: Student = Depends(ensure_student),
    repository_factory: RepositoryFactory = Depends(get_repository_factory),
):
    lecture = repository_factory.lecture.get(lecture_id)
    if not lecture:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Lecture {lecture_id} not found",
        )
    newly_listened, removed = repository_factory.playlist.mark_listened(student.id, lecture_id)
    return LectureListenResponse(
        lecture_id=lecture_id,
        newly_listened=newly_listened,
        removed_from_playlist=removed,
    )


@router.get(
    "/{public_id}",
    response_model=PlaylistResponse,
    summary="Get a playlist by public id",
)
async def get_playlist(
    public_id: str = Path(..., min_length=8, max_length=32),
    student: Student = Depends(ensure_student),
    repository_factory: RepositoryFactory = Depends(get_repository_factory),
):
    # MVP: owner-only. Future: public/shared playlists can relax this.
    playlist = _require_owned_playlist(public_id, student, repository_factory)
    items = repository_factory.playlist.list_items(playlist.id)
    return _playlist_response(playlist, items)


@router.post(
    "/{public_id}/items",
    response_model=PlaylistResponse,
    status_code=status.HTTP_200_OK,
    summary="Add a lecture or course lectures to the playlist",
)
async def add_playlist_items(
    data: PlaylistItemCreate,
    public_id: str = Path(..., min_length=8, max_length=32),
    student: Student = Depends(ensure_student),
    repository_factory: RepositoryFactory = Depends(get_repository_factory),
):
    playlist = _require_owned_playlist(public_id, student, repository_factory)

    if data.lecture_id is not None:
        lecture = repository_factory.lecture.get(data.lecture_id)
        if not lecture:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Lecture {data.lecture_id} not found",
            )
        if not lecture.audio_url:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Lecture has no audio and cannot be added to a playlist",
            )
        keep = repository_factory.playlist.has_listened(student.id, data.lecture_id)
        repository_factory.playlist.add_lecture(
            playlist.id, data.lecture_id, keep_after_listen=keep
        )
    else:
        course = repository_factory.course.get(data.course_id)
        if not course:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Course {data.course_id} not found",
            )
        lecture_ids = repository_factory.playlist.list_course_lectures_with_audio_ordered(
            data.course_id
        )
        if not lecture_ids:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Course has no lectures with audio",
            )
        listened = repository_factory.playlist.list_listened_lecture_ids(student.id, lecture_ids)
        repository_factory.playlist.add_lectures(
            playlist.id, lecture_ids, listened_lecture_ids=listened
        )

    items = repository_factory.playlist.list_items(playlist.id)
    # Refresh playlist timestamps
    playlist = repository_factory.playlist.get_by_public_id(public_id)
    return _playlist_response(playlist, items)


@router.delete(
    "/{public_id}/items/{item_id}",
    response_model=PlaylistResponse,
    summary="Remove an item from the playlist",
)
async def remove_playlist_item(
    public_id: str = Path(..., min_length=8, max_length=32),
    item_id: int = Path(..., ge=1),
    student: Student = Depends(ensure_student),
    repository_factory: RepositoryFactory = Depends(get_repository_factory),
):
    playlist = _require_owned_playlist(public_id, student, repository_factory)
    deleted = repository_factory.playlist.remove_item(playlist.id, item_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Playlist item not found",
        )
    items = repository_factory.playlist.list_items(playlist.id)
    playlist = repository_factory.playlist.get_by_public_id(public_id)
    return _playlist_response(playlist, items)


@router.put(
    "/{public_id}/items/reorder",
    response_model=PlaylistResponse,
    summary="Reorder playlist items",
)
async def reorder_playlist_items(
    data: PlaylistReorderRequest,
    public_id: str = Path(..., min_length=8, max_length=32),
    student: Student = Depends(ensure_student),
    repository_factory: RepositoryFactory = Depends(get_repository_factory),
):
    playlist = _require_owned_playlist(public_id, student, repository_factory)
    try:
        items = repository_factory.playlist.reorder_items(playlist.id, data.ordered_item_ids)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    playlist = repository_factory.playlist.get_by_public_id(public_id)
    return _playlist_response(playlist, items)
