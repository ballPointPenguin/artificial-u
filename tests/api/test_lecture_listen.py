"""API tests for lecture listening state."""

from types import SimpleNamespace
from typing import Dict, List, Optional
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from artificial_u.api.app import app
from artificial_u.api.dependencies import get_repository_factory
from artificial_u.api.models.lecture_listen import LectureListenState, LectureListenStateList
from artificial_u.api.services.lecture_listen_service import LectureListenService


class FakeLectureRepo:
    def __init__(self, lecture_ids: List[int]):
        self.lecture_ids = set(lecture_ids)

    def get(self, lecture_id: int):
        if lecture_id in self.lecture_ids:
            return SimpleNamespace(id=lecture_id)
        return None


class FakeAttributeRepo:
    def __init__(self):
        self.rows: Dict[tuple, SimpleNamespace] = {}

    def list_for_targets(self, student_id, target_type, attribute, target_ids):
        return [
            row
            for key, row in self.rows.items()
            if key[0] == student_id
            and key[1] == target_type
            and key[3] == attribute
            and key[2] in target_ids
        ]

    def get(self, student_id, target_type, target_id, attribute):
        return self.rows.get((student_id, target_type, target_id, attribute))

    def upsert(self, student_id, target_type, target_id, attribute, value, details=None):
        row = SimpleNamespace(
            student_id=student_id,
            target_type=target_type,
            target_id=target_id,
            attribute=attribute,
            value=value,
            details=details,
        )
        self.rows[(student_id, target_type, target_id, attribute)] = row
        return row

    def delete(self, student_id, target_type, target_id, attribute):
        return self.rows.pop((student_id, target_type, target_id, attribute), None) is not None


class FakePlaylistRepo:
    def __init__(self):
        self.removed: List[tuple[int, int]] = []

    def remove_on_listen_complete(self, student_id: int, lecture_id: int) -> int:
        self.removed.append((student_id, lecture_id))
        return 1


def _service(lecture_ids: Optional[List[int]] = None) -> LectureListenService:
    factory = SimpleNamespace(
        lecture=FakeLectureRepo(lecture_ids if lecture_ids is not None else [1, 2]),
        student_content_attribute=FakeAttributeRepo(),
        playlist=FakePlaylistRepo(),
    )
    return LectureListenService(factory)  # type: ignore[arg-type]


@pytest.mark.unit
def test_manual_set_and_reset():
    service = _service()
    assert service.set_state(1, 1, "partial").state == "partial"
    assert service.set_state(1, 1, "complete").state == "complete"
    listed = service.list_states(1, [1, 2])
    assert [(item.lecture_id, item.state) for item in listed.items] == [(1, "complete")]
    assert service.set_state(1, 1, "unheard").state == "unheard"
    assert service.list_states(1, [1]).items == []


@pytest.mark.unit
def test_complete_transition_removes_from_playlist():
    service = _service()
    playlist = service.repository_factory.playlist
    assert service.set_state(1, 1, "complete").state == "complete"
    assert playlist.removed == [(1, 1)]
    # Already complete: no second removal
    assert service.set_state(1, 1, "complete").state == "complete"
    assert playlist.removed == [(1, 1)]
    # Playback-driven transition also removes
    service2 = _service()
    assert (
        service2.record_progress(1, 2, furthest_seconds=55, duration_seconds=60, ended=True).state
        == "complete"
    )
    assert service2.repository_factory.playlist.removed == [(1, 2)]


@pytest.mark.unit
def test_progress_advances_and_does_not_move_backward():
    service = _service()
    assert service.record_progress(1, 1, 1.0, 100.0, False).state == "unheard"
    assert service.record_progress(1, 1, 3.0, 100.0, False).state == "partial"
    assert service.record_progress(1, 1, 90.0, 100.0, False).state == "complete"
    assert service.record_progress(1, 1, 4.0, 100.0, False).state == "complete"


@pytest.mark.unit
def test_progress_boundaries():
    service = _service()
    assert service.record_progress(1, 1, 2.9, 100.0, False).state == "unheard"
    assert service.record_progress(1, 2, 89.9, 100.0, False).state == "partial"
    assert service.record_progress(1, 2, 90.0, 100.0, False).state == "complete"


@pytest.mark.unit
def test_missing_lecture_is_not_found():
    service = _service([1])
    with pytest.raises(Exception) as exc_info:
        service.set_state(1, 99, "partial")
    assert exc_info.value.status_code == 404
    with pytest.raises(Exception) as progress_exc:
        service.record_progress(1, 99, 10, 100, False)
    assert progress_exc.value.status_code == 404


@pytest.fixture
def mock_listen_service(monkeypatch):
    mock_service = {
        "list_states": MagicMock(
            return_value=LectureListenStateList(
                items=[LectureListenState(lecture_id=1, state="partial")]
            )
        ),
        "set_state": MagicMock(return_value=LectureListenState(lecture_id=1, state="complete")),
        "record_progress": MagicMock(
            return_value=LectureListenState(lecture_id=1, state="partial")
        ),
    }
    base = "artificial_u.api.services.lecture_listen_service.LectureListenService"
    monkeypatch.setattr(f"{base}.list_states", mock_service["list_states"])
    monkeypatch.setattr(f"{base}.set_state", mock_service["set_state"])
    monkeypatch.setattr(f"{base}.record_progress", mock_service["record_progress"])
    return mock_service


@pytest.mark.unit
def test_list_listen_states(client: TestClient, mock_listen_service):
    response = client.get("/api/v1/students/me/lecture-listen-states", params={"ids": "1,2"})
    assert response.status_code == 200
    assert response.json()["items"][0]["state"] == "partial"
    mock_listen_service["list_states"].assert_called_once_with(1, [1, 2])


@pytest.mark.unit
def test_set_listen_state(client: TestClient, mock_listen_service):
    response = client.put("/api/v1/lectures/1/listen-state", json={"state": "complete"})
    assert response.status_code == 200
    assert response.json() == {"lecture_id": 1, "state": "complete"}
    mock_listen_service["set_state"].assert_called_once_with(1, 1, "complete")


@pytest.mark.unit
def test_record_listen_progress(client: TestClient, mock_listen_service):
    response = client.post(
        "/api/v1/lectures/1/listen-progress",
        json={"furthest_seconds": 12, "duration_seconds": 100, "ended": False},
    )
    assert response.status_code == 200
    mock_listen_service["record_progress"].assert_called_once_with(1, 1, 12.0, 100.0, False)


@pytest.mark.unit
def test_list_rejects_too_many_ids(client: TestClient, mock_listen_service):
    ids = ",".join(str(i) for i in range(1, 202))
    response = client.get("/api/v1/students/me/lecture-listen-states", params={"ids": ids})
    assert response.status_code == 422
    mock_listen_service["list_states"].assert_not_called()


@pytest.mark.unit
def test_listen_endpoints_require_auth():
    app.dependency_overrides.clear()
    with TestClient(app) as unauthenticated:
        listed = unauthenticated.get("/api/v1/students/me/lecture-listen-states?ids=1")
        updated = unauthenticated.put("/api/v1/lectures/1/listen-state", json={"state": "partial"})
        progressed = unauthenticated.post(
            "/api/v1/lectures/1/listen-progress",
            json={"furthest_seconds": 4, "duration_seconds": 100, "ended": False},
        )
    assert listed.status_code in (401, 403)
    assert updated.status_code in (401, 403)
    assert progressed.status_code in (401, 403)


@pytest.mark.unit
def test_missing_lecture_endpoint_returns_404(client: TestClient, monkeypatch):
    factory = SimpleNamespace(
        lecture=FakeLectureRepo([]),
        student_content_attribute=FakeAttributeRepo(),
    )
    app.dependency_overrides[get_repository_factory] = lambda: factory
    try:
        response = client.put("/api/v1/lectures/99/listen-state", json={"state": "partial"})
        assert response.status_code == 404
    finally:
        app.dependency_overrides.pop(get_repository_factory, None)
