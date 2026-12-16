"""Request and response models for lecture listening state."""

from typing import List, Literal

from pydantic import BaseModel, Field

ListenState = Literal["unheard", "partial", "complete"]


class LectureListenState(BaseModel):
    """Listening state for one lecture and the current student."""

    lecture_id: int = Field(..., description="Lecture identifier")
    state: ListenState = Field(..., description="Listening state for the current student")


class LectureListenStateList(BaseModel):
    """Stored listening states. Lectures without a row are unheard and omitted."""

    items: List[LectureListenState] = Field(..., description="Stored listening states")


class LectureListenStateUpdate(BaseModel):
    """Manual listening-state choice."""

    state: ListenState = Field(..., description="State to store for the current student")


class LectureListenProgress(BaseModel):
    """Playback progress used to advance listening state."""

    furthest_seconds: float = Field(..., ge=0, description="Furthest playback position in seconds")
    duration_seconds: float = Field(..., ge=0, description="Lecture audio duration in seconds")
    ended: bool = Field(False, description="Whether playback reached the end of the audio")
