from eye_rest_reminder.activity_tracker import ActivityTracker, TrackerState


def make_tracker() -> ActivityTracker:
    return ActivityTracker(
        work_interval_seconds=10,
        break_seconds=3,
        idle_reset_seconds=5,
    )


def test_active_time_reaching_threshold_triggers_reminder() -> None:
    tracker = make_tracker()

    tracker.record_activity(now=0)
    tracker.record_activity(now=9)
    result = tracker.tick(now=10)

    assert result.should_notify is True
    assert tracker.state is TrackerState.RESTING
    assert tracker.rest_started_at == 10


def test_idle_time_exceeding_threshold_resets_current_round() -> None:
    tracker = make_tracker()

    tracker.record_activity(now=0)
    result = tracker.tick(now=5)

    assert result.idle_reset is True
    assert tracker.active_since is None
    assert tracker.state is TrackerState.ACTIVE


def test_after_break_finishes_tracker_starts_a_new_round() -> None:
    tracker = make_tracker()

    tracker.record_activity(now=0)
    tracker.record_activity(now=9)
    notify_result = tracker.tick(now=10)
    tracker.record_activity(now=11)
    break_result = tracker.tick(now=13)

    assert notify_result.should_notify is True
    assert break_result.break_finished is True
    assert tracker.state is TrackerState.ACTIVE
    assert tracker.rest_started_at is None
    assert tracker.active_since == 13

    second_round_result = tracker.tick(now=22)

    assert second_round_result.should_notify is False
