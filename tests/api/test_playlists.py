"""
Unit tests for playlist API endpoints (mocked repository layer).
"""

from datetime import datetime
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from artificial_u.api.app import app
from artificial_u.api.dependencies import ensure_student, get_repository_factory
from artificial_u.api.security.auth0 import require_auth
from artificial_u.models.core import Lecture, Playlist, PlaylistItem, Student

MOCK_JWT_PAYLOAD = {
    "sub": "test-user-123",
    "email": "test@example.com",
    "name": "Test User",
}


def mock_require_auth() -> dict:
    return MOCK_JWT_PAYLOAD


def mock_ensure_student() -> Student:
    return Student(
        id=1,
        name="Test User",
        email="test@example.com",
        auth0_sub="test-user-123",
        role="viewer",
        coins=10,
        is_active=True,
    )


@pytest.fixture
def playlist_client():
    """Client with auth overrides; repository factory patched per-test."""
    app.dependency_overrides[require_auth] = mock_require_auth
    app.dependency_overrides[ensure_student] = mock_ensure_student
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


def _playlist(**overrides) -> Playlist:
    data = {
        "id": 10,
        "public_id": "abc123XYZ_01",
        "student_id": 1,
        "name": "My Playlist",
        "created_at": datetime(2026, 3, 16, 12, 0, 0),
        "updated_at": datetime(2026, 3, 16, 12, 0, 0),
    }
    data.update(overrides)
    return Playlist(**data)


def _item(**overrides) -> PlaylistItem:
    data = {
        "id": 100,
        "playlist_id": 10,
        "lecture_id": 5,
        "position": 0,
        "keep_after_listen": False,
        "created_at": datetime(2026, 3, 16, 12, 0, 0),
        "lecture_title": "Intro",
        "lecture_audio_url": "https://example.com/a.mp3",
        "course_id": 2,
        "course_code": "CS101",
        "course_title": "Intro CS",
        "topic_id": 3,
        "topic_title": "Week 1",
        "topic_week": 1,
        "topic_order": 1,
    }
    data.update(overrides)
    return PlaylistItem(**data)


def _lecture(**overrides) -> Lecture:
    data = {
        "id": 5,
        "revision": 1,
        "title": "Intro",
        "content": "Hello",
        "summary": None,
        "audio_url": "https://example.com/a.mp3",
        "transcript_url": None,
        "timeline_url": None,
        "images_timeline_url": None,
        "course_id": 2,
        "topic_id": 3,
        "word_count": 10,
        "duration": 60,
    }
    data.update(overrides)
    return Lecture(**data)


@pytest.fixture
def mock_factory():
    factory = MagicMock()
    playlist = _playlist()
    factory.playlist.get_or_create_for_student.return_value = playlist
    factory.playlist.get_by_public_id.return_value = playlist
    factory.playlist.list_items.return_value = [_item()]
    factory.playlist.has_listened.return_value = False
    factory.playlist.add_lecture.return_value = _item()
    factory.playlist.remove_item.return_value = True
    factory.playlist.reorder_items.return_value = [_item()]
    factory.playlist.mark_listened.return_value = (True, 1)
    factory.playlist.list_course_lectures_with_audio_ordered.return_value = [5, 6]
    factory.playlist.list_listened_lecture_ids.return_value = set()
    factory.playlist.add_lectures.return_value = [_item(), _item(id=101, lecture_id=6, position=1)]
    factory.lecture.get.return_value = _lecture()
    factory.course.get.return_value = MagicMock(id=2, title="Intro CS")
    app.dependency_overrides[get_repository_factory] = lambda: factory
    yield factory
    app.dependency_overrides.pop(get_repository_factory, None)


def test_get_my_playlist(playlist_client, mock_factory):
    response = playlist_client.get("/api/v1/playlists/me")
    assert response.status_code == 200
    body = response.json()
    assert body["public_id"] == "abc123XYZ_01"
    assert len(body["items"]) == 1
    assert body["items"][0]["lecture_title"] == "Intro"
    mock_factory.playlist.get_or_create_for_student.assert_called_once_with(1)


def test_get_playlist_by_public_id(playlist_client, mock_factory):
    response = playlist_client.get("/api/v1/playlists/abc123XYZ_01")
    assert response.status_code == 200
    assert response.json()["public_id"] == "abc123XYZ_01"


def test_get_playlist_not_owner(playlist_client, mock_factory):
    mock_factory.playlist.get_by_public_id.return_value = _playlist(student_id=99)
    response = playlist_client.get("/api/v1/playlists/abc123XYZ_01")
    assert response.status_code == 404


def test_add_lecture_to_playlist(playlist_client, mock_factory):
    response = playlist_client.post(
        "/api/v1/playlists/abc123XYZ_01/items",
        json={"lecture_id": 5},
    )
    assert response.status_code == 200
    mock_factory.playlist.add_lecture.assert_called_once_with(10, 5, keep_after_listen=False)


def test_add_already_listened_lecture_keeps_after_listen(playlist_client, mock_factory):
    mock_factory.playlist.has_listened.return_value = True
    response = playlist_client.post(
        "/api/v1/playlists/abc123XYZ_01/items",
        json={"lecture_id": 5},
    )
    assert response.status_code == 200
    mock_factory.playlist.add_lecture.assert_called_once_with(10, 5, keep_after_listen=True)


def test_add_lecture_without_audio_rejected(playlist_client, mock_factory):
    mock_factory.lecture.get.return_value = _lecture(audio_url=None)
    response = playlist_client.post(
        "/api/v1/playlists/abc123XYZ_01/items",
        json={"lecture_id": 5},
    )
    assert response.status_code == 400


def test_add_course_lectures(playlist_client, mock_factory):
    response = playlist_client.post(
        "/api/v1/playlists/abc123XYZ_01/items",
        json={"course_id": 2},
    )
    assert response.status_code == 200
    mock_factory.playlist.add_lectures.assert_called_once()
    args, kwargs = mock_factory.playlist.add_lectures.call_args
    assert args[0] == 10
    assert list(args[1]) == [5, 6]


def test_remove_item(playlist_client, mock_factory):
    response = playlist_client.delete("/api/v1/playlists/abc123XYZ_01/items/100")
    assert response.status_code == 200
    mock_factory.playlist.remove_item.assert_called_once_with(10, 100)


def test_reorder_items(playlist_client, mock_factory):
    response = playlist_client.put(
        "/api/v1/playlists/abc123XYZ_01/items/reorder",
        json={"ordered_item_ids": [100]},
    )
    assert response.status_code == 200
    mock_factory.playlist.reorder_items.assert_called_once_with(10, [100])


def test_mark_listened(playlist_client, mock_factory):
    response = playlist_client.post("/api/v1/playlists/lectures/5/listened")
    assert response.status_code == 200
    body = response.json()
    assert body["newly_listened"] is True
    assert body["removed_from_playlist"] == 1
    mock_factory.playlist.mark_listened.assert_called_once_with(1, 5)


def test_add_requires_exactly_one_source(playlist_client, mock_factory):
    response = playlist_client.post(
        "/api/v1/playlists/abc123XYZ_01/items",
        json={},
    )
    assert response.status_code == 422
