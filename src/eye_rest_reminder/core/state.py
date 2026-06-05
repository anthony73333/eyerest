"""State types used by the reminder controller."""

from enum import Enum
from typing import Optional


class AppState(str, Enum):
    WAITING = "waiting"
    WORKING = "working"
    BREAKING = "breaking"
    PAUSED = "paused"


class ControllerSnapshot:
    def __init__(
        self,
        state: AppState,
        now: float,
        active_since: Optional[float],
        last_activity_at: Optional[float],
        break_started_at: Optional[float],
        work_interval_seconds: float,
        break_seconds: float,
        idle_reset_seconds: float,
    ) -> None:
        self.state = state
        self.now = now
        self.active_since = active_since
        self.last_activity_at = last_activity_at
        self.break_started_at = break_started_at
        self.work_interval_seconds = work_interval_seconds
        self.break_seconds = break_seconds
        self.idle_reset_seconds = idle_reset_seconds

    @property
    def seconds_until_break(self) -> Optional[float]:
        if self.state is not AppState.WORKING or self.active_since is None:
            return None

        return max(0.0, self.work_interval_seconds - (self.now - self.active_since))

    @property
    def seconds_since_activity(self) -> Optional[float]:
        if self.last_activity_at is None:
            return None

        return max(0.0, self.now - self.last_activity_at)

    @property
    def break_seconds_remaining(self) -> Optional[float]:
        if self.state is not AppState.BREAKING or self.break_started_at is None:
            return None

        return max(0.0, self.break_seconds - (self.now - self.break_started_at))


class StatsSnapshot:
    def __init__(
        self,
        app_uptime_seconds: float,
        completed_work_cycles: int,
        breaks_started: int,
        breaks_skipped: int,
        total_work_seconds: float,
        total_break_seconds: float,
        current_state: AppState,
        seconds_until_next_break: Optional[float],
    ) -> None:
        self.app_uptime_seconds = app_uptime_seconds
        self.completed_work_cycles = completed_work_cycles
        self.breaks_started = breaks_started
        self.breaks_skipped = breaks_skipped
        self.total_work_seconds = total_work_seconds
        self.total_break_seconds = total_break_seconds
        self.current_state = current_state
        self.seconds_until_next_break = seconds_until_next_break
