from eye_rest_reminder.settings import AppSettings, load_settings, save_settings


def test_default_settings_load_when_file_is_missing(tmp_path) -> None:
    settings = load_settings(tmp_path / "missing.json")

    assert settings == AppSettings()
    assert settings.auto_start_on_login is False
    assert settings.break_window_mode == "topmost"


def test_settings_json_saves_and_loads(tmp_path) -> None:
    settings_file = tmp_path / "settings.json"
    expected = AppSettings(
        work_interval_seconds=900,
        break_seconds=30,
        idle_reset_seconds=180,
        show_panel_on_startup=False,
        enable_system_notification=False,
    )

    save_settings(expected, settings_file)

    assert load_settings(settings_file) == expected


def test_corrupt_settings_json_falls_back_to_defaults(tmp_path) -> None:
    settings_file = tmp_path / "settings.json"
    settings_file.write_text("{not valid json", encoding="utf-8")

    assert load_settings(settings_file) == AppSettings()


def test_invalid_break_window_mode_falls_back_to_default(tmp_path) -> None:
    settings_file = tmp_path / "settings.json"
    settings_file.write_text(
        '{"break_window_mode": "locked"}',
        encoding="utf-8",
    )

    assert load_settings(settings_file).break_window_mode == "topmost"
