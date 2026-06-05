"""Application configuration."""

import os

from eye_rest_reminder.settings import load_settings


_SETTINGS = load_settings()


def _seconds_from_env(name: str, default: int) -> int:
    raw_value = os.environ.get(name)
    if raw_value is None:
        return default

    try:
        value = int(raw_value)
    except ValueError:
        return default

    return value if value > 0 else default


def has_env_overrides() -> bool:
    return any(os.environ.get(name) for name in ENV_OVERRIDE_NAMES)


ENV_OVERRIDE_NAMES = (
    "EYE_REMINDER_WORK_SECONDS",
    "EYE_REMINDER_BREAK_SECONDS",
    "EYE_REMINDER_IDLE_SECONDS",
)

WORK_INTERVAL_SECONDS = _seconds_from_env(
    "EYE_REMINDER_WORK_SECONDS",
    _SETTINGS.work_interval_seconds,
)
BREAK_SECONDS = _seconds_from_env("EYE_REMINDER_BREAK_SECONDS", _SETTINGS.break_seconds)
IDLE_RESET_SECONDS = _seconds_from_env(
    "EYE_REMINDER_IDLE_SECONDS",
    _SETTINGS.idle_reset_seconds,
)
SHOW_PANEL_ON_STARTUP = _SETTINGS.show_panel_on_startup
ENABLE_SYSTEM_NOTIFICATION = _SETTINGS.enable_system_notification
UI_REFRESH_MS = 500
