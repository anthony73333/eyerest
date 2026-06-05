import importlib

import eye_rest_reminder.config as config
import eye_rest_reminder.settings as settings_module
from eye_rest_reminder.settings import AppSettings, save_settings


def reload_config_with_settings_path(monkeypatch, tmp_path):
    settings_file = tmp_path / "settings.json"
    monkeypatch.setattr(settings_module, "settings_path", lambda: settings_file)
    return importlib.reload(config)


def test_config_reads_fast_test_values_from_environment(monkeypatch, tmp_path) -> None:
    save_settings(
        AppSettings(
            work_interval_seconds=30,
            break_seconds=7,
            idle_reset_seconds=9,
        ),
        tmp_path / "settings.json",
    )
    monkeypatch.setenv("EYE_REMINDER_WORK_SECONDS", "10")
    monkeypatch.setenv("EYE_REMINDER_BREAK_SECONDS", "5")
    monkeypatch.setenv("EYE_REMINDER_IDLE_SECONDS", "6")

    reloaded = reload_config_with_settings_path(monkeypatch, tmp_path)

    assert reloaded.WORK_INTERVAL_SECONDS == 10
    assert reloaded.BREAK_SECONDS == 5
    assert reloaded.IDLE_RESET_SECONDS == 6

    monkeypatch.delenv("EYE_REMINDER_WORK_SECONDS")
    monkeypatch.delenv("EYE_REMINDER_BREAK_SECONDS")
    monkeypatch.delenv("EYE_REMINDER_IDLE_SECONDS")
    importlib.reload(config)


def test_config_uses_settings_json_when_environment_is_missing(monkeypatch, tmp_path) -> None:
    save_settings(
        AppSettings(
            work_interval_seconds=600,
            break_seconds=15,
            idle_reset_seconds=45,
        ),
        tmp_path / "settings.json",
    )
    monkeypatch.delenv("EYE_REMINDER_WORK_SECONDS", raising=False)
    monkeypatch.delenv("EYE_REMINDER_BREAK_SECONDS", raising=False)
    monkeypatch.delenv("EYE_REMINDER_IDLE_SECONDS", raising=False)

    reloaded = reload_config_with_settings_path(monkeypatch, tmp_path)

    assert reloaded.WORK_INTERVAL_SECONDS == 600
    assert reloaded.BREAK_SECONDS == 15
    assert reloaded.IDLE_RESET_SECONDS == 45


def test_config_ignores_invalid_environment_values(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("EYE_REMINDER_WORK_SECONDS", "not-a-number")
    monkeypatch.setenv("EYE_REMINDER_BREAK_SECONDS", "0")
    monkeypatch.setenv("EYE_REMINDER_IDLE_SECONDS", "-1")

    reloaded = reload_config_with_settings_path(monkeypatch, tmp_path)

    assert reloaded.WORK_INTERVAL_SECONDS == 20 * 60
    assert reloaded.BREAK_SECONDS == 20
    assert reloaded.IDLE_RESET_SECONDS == 2 * 60

    monkeypatch.delenv("EYE_REMINDER_WORK_SECONDS")
    monkeypatch.delenv("EYE_REMINDER_BREAK_SECONDS")
    monkeypatch.delenv("EYE_REMINDER_IDLE_SECONDS")
    importlib.reload(config)
