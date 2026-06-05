"""Timestamp-only activity tracking for the eye rest reminder."""

from enum import Enum
from time import monotonic
from typing import Callable, Optional


class TrackerState(str, Enum):
    ACTIVE = "active"
    RESTING = "resting"


class TickResult:
    def __init__(
        self,
        should_notify: bool = False,
        idle_reset: bool = False,
        break_finished: bool = False,
    ) -> None:
        self.should_notify = should_notify
        self.idle_reset = idle_reset
        self.break_finished = break_finished


class ActivityTracker:
    """Tracks mouse activity using timestamps only.

    The tracker intentionally stores no mouse coordinates and no activity log.
    Mouse event callbacks should call :meth:`record_activity`; timer code should
    call :meth:`tick` from a worker thread or event loop.
    """

    def __init__(
        self,
        work_interval_seconds: float,
        break_seconds: float,
        idle_reset_seconds: float,
        clock: Callable[[], float] = monotonic,
    ) -> None:
        self.work_interval_seconds = work_interval_seconds
        self.break_seconds = break_seconds
        self.idle_reset_seconds = idle_reset_seconds
        self._clock = clock

        self.last_activity_at: Optional[float] = None
        self.active_since: Optional[float] = None
        self.rest_started_at: Optional[float] = None
        self.state = TrackerState.ACTIVE

    def record_activity(self, now: Optional[float] = None) -> None:
        """Record that some mouse activity happened.

        Coordinates and event details are deliberately not accepted here.
        """

        timestamp = self._resolve_now(now)
        self.last_activity_at = timestamp

        if self.state is TrackerState.ACTIVE and self.active_since is None:
            self.active_since = timestamp

    def tick(self, now: Optional[float] = None) -> TickResult:
        """Advance time-based state and report notable transitions."""

        timestamp = self._resolve_now(now)

        if self.state is TrackerState.RESTING:
            if self.rest_started_at is None:
                self.rest_started_at = timestamp

            if timestamp - self.rest_started_at >= self.break_seconds:
                self.state = TrackerState.ACTIVE
                self.rest_started_at = None
                self.active_since = self._next_active_start(timestamp)
                return TickResult(break_finished=True)

            return TickResult()

        if self.last_activity_at is None or self.active_since is None:
            return TickResult()

        if timestamp - self.last_activity_at >= self.idle_reset_seconds:
            self.active_since = None
            return TickResult(idle_reset=True)

        if timestamp - self.active_since >= self.work_interval_seconds:
            self.state = TrackerState.RESTING
            self.rest_started_at = timestamp
            self.active_since = None
            return TickResult(should_notify=True)

        return TickResult()

    def _next_active_start(self, now: float) -> Optional[float]:
        if self.last_activity_at is None:
            return None

        if now - self.last_activity_at >= self.idle_reset_seconds:
            return None

        return now

    def _resolve_now(self, now: Optional[float]) -> float:
        return self._clock() if now is None else now
