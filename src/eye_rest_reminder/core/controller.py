"""Thread-safe state machine for the eye rest reminder."""

import threading
from time import monotonic
from typing import Callable, Optional

from eye_rest_reminder.config import (
    BREAK_SECONDS,
    IDLE_RESET_SECONDS,
    WORK_INTERVAL_SECONDS,
)
from eye_rest_reminder.core.state import AppState, ControllerSnapshot, StatsSnapshot


class ReminderController:
    """Owns reminder state and timestamp-only business logic."""

    def __init__(
        self,
        work_interval_seconds: float = WORK_INTERVAL_SECONDS,
        break_seconds: float = BREAK_SECONDS,
        idle_reset_seconds: float = IDLE_RESET_SECONDS,
        clock: Callable[[], float] = monotonic,
    ) -> None:
        self.work_interval_seconds = work_interval_seconds
        self.break_seconds = break_seconds
        self.idle_reset_seconds = idle_reset_seconds
        self._clock = clock
        self._lock = threading.RLock()

        self._state = AppState.WAITING
        self._active_since: Optional[float] = None
        self._last_activity_at: Optional[float] = None
        self._break_started_at: Optional[float] = None

        started_at = self._clock()
        self._app_started_at = started_at
        self._last_accounted_at = started_at
        self._completed_work_cycles = 0
        self._breaks_started = 0
        self._breaks_skipped = 0
        self._total_work_seconds = 0.0
        self._total_break_seconds = 0.0

    def record_activity(self, now: Optional[float] = None) -> None:
        """Record mouse activity without storing coordinates or event details."""

        timestamp = self._now(now)
        with self._lock:
            self._account_elapsed(timestamp)
            if self._state in (AppState.PAUSED, AppState.BREAKING):
                return

            self._last_activity_at = timestamp

            if self._state is AppState.WAITING:
                self._state = AppState.WORKING
                self._active_since = timestamp

    def tick(self, now: Optional[float] = None) -> AppState:
        timestamp = self._now(now)
        with self._lock:
            self._account_elapsed(timestamp)
            if self._state is AppState.WORKING:
                if self._last_activity_at is None or self._active_since is None:
                    self._reset_to_waiting()
                elif timestamp - self._last_activity_at >= self.idle_reset_seconds:
                    self._reset_to_waiting(clear_last_activity=False)
                elif timestamp - self._active_since >= self.work_interval_seconds:
                    self._completed_work_cycles += 1
                    self._enter_break(timestamp)
            elif self._state is AppState.BREAKING:
                if self._break_started_at is None:
                    self._break_started_at = timestamp
                elif timestamp - self._break_started_at >= self.break_seconds:
                    self._reset_to_waiting()

            return self._state

    def pause(self, now: Optional[float] = None) -> None:
        timestamp = self._now(now)
        with self._lock:
            self._account_elapsed(timestamp)
            if self._state is not AppState.PAUSED:
                self._state = AppState.PAUSED
                self._active_since = None
                self._break_started_at = None

    def resume(self, now: Optional[float] = None) -> None:
        timestamp = self._now(now)
        with self._lock:
            self._account_elapsed(timestamp)
            if self._state is AppState.PAUSED:
                self._reset_to_waiting()

    def toggle_pause(self, now: Optional[float] = None) -> AppState:
        with self._lock:
            if self._state is AppState.PAUSED:
                self.resume(now)
            else:
                self.pause(now)

            return self._state

    def start_break_now(self, now: Optional[float] = None) -> bool:
        timestamp = self._now(now)
        with self._lock:
            self._account_elapsed(timestamp)
            if self._state is AppState.BREAKING:
                return False

            self._enter_break(timestamp)
            return True

    def reset(self, now: Optional[float] = None) -> None:
        timestamp = self._now(now)
        with self._lock:
            self._account_elapsed(timestamp)
            self._reset_to_waiting()

    def skip_break(self, now: Optional[float] = None) -> None:
        timestamp = self._now(now)
        with self._lock:
            self._account_elapsed(timestamp)
            if self._state is AppState.BREAKING:
                self._breaks_skipped += 1
                self._reset_to_waiting()

    def continue_break(self, now: Optional[float] = None) -> None:
        timestamp = self._now(now)
        with self._lock:
            self._account_elapsed(timestamp)
            if self._state is AppState.BREAKING:
                self._break_started_at = timestamp

    def update_config(
        self,
        work_interval_seconds: int,
        break_seconds: int,
        idle_reset_seconds: int,
        reset_current_cycle: bool = True,
    ) -> None:
        with self._lock:
            self._account_elapsed(self._now(None))
            self.work_interval_seconds = work_interval_seconds
            self.break_seconds = break_seconds
            self.idle_reset_seconds = idle_reset_seconds

            if reset_current_cycle and self._state is not AppState.BREAKING:
                self._reset_to_waiting()

    def snapshot(self, now: Optional[float] = None) -> ControllerSnapshot:
        timestamp = self._now(now)
        with self._lock:
            return ControllerSnapshot(
                state=self._state,
                now=timestamp,
                active_since=self._active_since,
                last_activity_at=self._last_activity_at,
                break_started_at=self._break_started_at,
                work_interval_seconds=self.work_interval_seconds,
                break_seconds=self.break_seconds,
                idle_reset_seconds=self.idle_reset_seconds,
            )

    def get_stats_snapshot(self, now: Optional[float] = None) -> StatsSnapshot:
        timestamp = self._now(now)
        with self._lock:
            work_seconds = self._total_work_seconds
            break_seconds = self._total_break_seconds

            if timestamp > self._last_accounted_at:
                elapsed = timestamp - self._last_accounted_at
                if self._state is AppState.WORKING:
                    work_seconds += elapsed
                elif self._state is AppState.BREAKING:
                    break_seconds += elapsed

            seconds_until_next_break = None
            if self._state is AppState.WORKING and self._active_since is not None:
                seconds_until_next_break = max(
                    0.0,
                    self.work_interval_seconds - (timestamp - self._active_since),
                )

            return StatsSnapshot(
                app_uptime_seconds=max(0.0, timestamp - self._app_started_at),
                completed_work_cycles=self._completed_work_cycles,
                breaks_started=self._breaks_started,
                breaks_skipped=self._breaks_skipped,
                total_work_seconds=work_seconds,
                total_break_seconds=break_seconds,
                current_state=self._state,
                seconds_until_next_break=seconds_until_next_break,
            )

    def _enter_break(self, now: float) -> None:
        self._state = AppState.BREAKING
        self._active_since = None
        self._break_started_at = now
        self._breaks_started += 1

    def _reset_to_waiting(self, clear_last_activity: bool = True) -> None:
        self._state = AppState.WAITING
        self._active_since = None
        self._break_started_at = None
        if clear_last_activity:
            self._last_activity_at = None

    def _now(self, now: Optional[float]) -> float:
        return self._clock() if now is None else now

    def _account_elapsed(self, now: float) -> None:
        if now <= self._last_accounted_at:
            return

        elapsed = now - self._last_accounted_at
        if self._state is AppState.WORKING:
            self._total_work_seconds += elapsed
        elif self._state is AppState.BREAKING:
            self._total_break_seconds += elapsed

        self._last_accounted_at = now
