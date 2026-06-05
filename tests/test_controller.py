from eye_rest_reminder.core.controller import ReminderController
from eye_rest_reminder.core.state import AppState


def make_controller() -> ReminderController:
    return ReminderController(
        work_interval_seconds=20 * 60,
        break_seconds=20,
        idle_reset_seconds=2 * 60,
        clock=lambda: 0,
    )


def test_waiting_state_enters_working_after_mouse_activity() -> None:
    controller = make_controller()

    controller.record_activity(now=0)

    assert controller.snapshot(now=0).state is AppState.WORKING


def test_working_reaches_breaking_after_work_interval() -> None:
    controller = make_controller()

    controller.record_activity(now=0)
    controller.record_activity(now=20 * 60 - 1)
    controller.tick(now=20 * 60)

    snapshot = controller.snapshot(now=20 * 60)
    assert snapshot.state is AppState.BREAKING
    assert snapshot.break_started_at == 20 * 60


def test_idle_timeout_returns_to_waiting() -> None:
    controller = make_controller()

    controller.record_activity(now=0)
    controller.tick(now=2 * 60)

    snapshot = controller.snapshot(now=2 * 60)
    assert snapshot.state is AppState.WAITING
    assert snapshot.active_since is None
    assert snapshot.last_activity_at == 0


def test_start_break_now_enters_breaking_only_once() -> None:
    controller = make_controller()

    first_started = controller.start_break_now(now=10)
    second_started = controller.start_break_now(now=12)

    snapshot = controller.snapshot(now=12)
    assert first_started is True
    assert second_started is False
    assert snapshot.state is AppState.BREAKING
    assert snapshot.break_started_at == 10


def test_break_ends_after_break_seconds_and_returns_to_waiting() -> None:
    controller = make_controller()

    controller.start_break_now(now=10)
    controller.tick(now=30)

    assert controller.snapshot(now=30).state is AppState.WAITING


def test_paused_state_does_not_automatically_enter_breaking() -> None:
    controller = make_controller()

    controller.record_activity(now=0)
    controller.pause(now=10)
    controller.tick(now=20 * 60 + 10)

    assert controller.snapshot(now=20 * 60 + 10).state is AppState.PAUSED


def test_update_config_applies_new_work_interval() -> None:
    controller = make_controller()

    controller.update_config(
        work_interval_seconds=5,
        break_seconds=3,
        idle_reset_seconds=20,
    )
    controller.record_activity(now=0)
    controller.record_activity(now=4)
    controller.tick(now=5)

    snapshot = controller.snapshot(now=5)
    assert snapshot.state is AppState.BREAKING
    assert snapshot.work_interval_seconds == 5
    assert snapshot.break_seconds == 3
    assert snapshot.idle_reset_seconds == 20


def test_update_config_resets_working_cycle_to_waiting() -> None:
    controller = make_controller()

    controller.record_activity(now=0)
    controller.update_config(
        work_interval_seconds=5,
        break_seconds=3,
        idle_reset_seconds=20,
    )

    snapshot = controller.snapshot(now=1)
    assert snapshot.state is AppState.WAITING
    assert snapshot.active_since is None


def test_update_config_does_not_force_breaking_state_to_exit() -> None:
    controller = make_controller()

    controller.start_break_now(now=10)
    controller.update_config(
        work_interval_seconds=5,
        break_seconds=3,
        idle_reset_seconds=20,
    )

    snapshot = controller.snapshot(now=11)
    assert snapshot.state is AppState.BREAKING
    assert snapshot.break_started_at == 10
    assert snapshot.break_seconds == 3


def test_stats_increment_after_completed_work_cycle() -> None:
    controller = make_controller()

    controller.record_activity(now=0)
    controller.record_activity(now=20 * 60 - 1)
    controller.tick(now=20 * 60)

    stats = controller.get_stats_snapshot(now=20 * 60)
    assert stats.completed_work_cycles == 1
    assert stats.breaks_started == 1


def test_stats_increment_after_skipping_break() -> None:
    controller = make_controller()

    controller.start_break_now(now=0)
    controller.skip_break(now=5)

    stats = controller.get_stats_snapshot(now=5)
    assert stats.breaks_started == 1
    assert stats.breaks_skipped == 1
    assert stats.total_break_seconds == 5


def test_stats_paused_state_does_not_accumulate_work_time() -> None:
    controller = make_controller()

    controller.record_activity(now=0)
    controller.pause(now=10)

    stats = controller.get_stats_snapshot(now=50)
    assert stats.total_work_seconds == 10
    assert stats.current_state is AppState.PAUSED


def test_stats_waiting_state_does_not_accumulate_work_time() -> None:
    controller = make_controller()

    stats = controller.get_stats_snapshot(now=100)

    assert stats.total_work_seconds == 0
    assert stats.total_break_seconds == 0
    assert stats.current_state is AppState.WAITING
