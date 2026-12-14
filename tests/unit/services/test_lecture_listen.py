"""Unit tests for lecture listening-state rules."""

import pytest

from artificial_u.services.lecture_listen import advance_listen_state, state_from_progress


@pytest.mark.unit
def test_short_playback_stays_unheard():
    assert state_from_progress(2.9, 100, False) == "unheard"


@pytest.mark.unit
def test_three_seconds_is_partial():
    assert state_from_progress(3, 100, False) == "partial"


@pytest.mark.unit
def test_ninety_percent_is_complete():
    assert state_from_progress(90, 100, False) == "complete"


@pytest.mark.unit
def test_just_under_ninety_percent_stays_partial():
    assert state_from_progress(89.9, 100, False) == "partial"


@pytest.mark.unit
def test_fewer_than_five_seconds_remaining_is_complete():
    assert state_from_progress(96, 100, False) == "complete"
    assert state_from_progress(95, 100, False) == "complete"


@pytest.mark.unit
def test_ended_is_complete_even_when_short():
    assert state_from_progress(1, 100, True) == "complete"


@pytest.mark.unit
def test_progress_never_moves_state_backward():
    assert advance_listen_state("complete", "partial") == "complete"
    assert advance_listen_state("partial", "unheard") == "partial"
    assert advance_listen_state("unheard", "partial") == "partial"
    assert advance_listen_state(None, "complete") == "complete"
