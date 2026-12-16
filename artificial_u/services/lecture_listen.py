"""Rules that turn playback progress into a lecture listening state."""

from typing import Literal, Optional

ListenState = Literal["unheard", "partial", "complete"]

LISTEN_UNHEARD: ListenState = "unheard"
LISTEN_PARTIAL: ListenState = "partial"
LISTEN_COMPLETE: ListenState = "complete"

LISTEN_RANK = {
    LISTEN_UNHEARD: 0,
    LISTEN_PARTIAL: 1,
    LISTEN_COMPLETE: 2,
}

PARTIAL_AFTER_SECONDS = 3.0
COMPLETE_FRACTION = 0.9
COMPLETE_REMAINING_SECONDS = 5.0


def state_from_progress(
    furthest_seconds: float, duration_seconds: float, ended: bool
) -> ListenState:
    """Return the listening state implied by playback progress.

    Ending the track, reaching 90% of the duration, or having fewer than 5
    seconds remaining (after playback has started) counts as complete.
    Otherwise, 3 seconds of playback counts as partial.
    """
    if ended:
        return LISTEN_COMPLETE
    if duration_seconds > 0 and furthest_seconds > 0:
        if furthest_seconds >= COMPLETE_FRACTION * duration_seconds:
            return LISTEN_COMPLETE
        if duration_seconds - furthest_seconds <= COMPLETE_REMAINING_SECONDS:
            return LISTEN_COMPLETE
    if furthest_seconds >= PARTIAL_AFTER_SECONDS:
        return LISTEN_PARTIAL
    return LISTEN_UNHEARD


def advance_listen_state(current: Optional[str], candidate: str) -> str:
    """Keep the further of the current state and a playback candidate."""
    current_state = current if current in LISTEN_RANK else LISTEN_UNHEARD
    if LISTEN_RANK.get(candidate, 0) > LISTEN_RANK[current_state]:
        return candidate
    return current_state
