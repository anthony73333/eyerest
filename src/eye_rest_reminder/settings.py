"""Persistent user settings for EyeRest."""

import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, Optional


DEFAULT_WORK_INTERVAL_SECONDS = 20 * 60
DEFAULT_BREAK_SECONDS = 20
DEFAULT_IDLE_RESET_SECONDS = 2 * 60
DEFAULT_SHOW_PANEL_ON_STARTUP = True
DEFAULT_ENABLE_SYSTEM_NOTIFICATION = True
DEFAULT_AUTO_START_ON_LOGIN = False
DEFAULT_BREAK_WINDOW_MODE = "topmost"
VALID_BREAK_WINDOW_MODES = ("normal", "topmost", "fullscreen")


@dataclass(frozen=True)
class AppSettings:
    work_interval_seconds: int = DEFAULT_WORK_INTERVAL_SECONDS
    break_seconds: int = DEFAULT_BREAK_SECONDS
    idle_reset_seconds: int = DEFAULT_IDLE_RESET_SECONDS
    show_panel_on_startup: bool = DEFAULT_SHOW_PANEL_ON_STARTUP
    enable_system_notification: bool = DEFAULT_ENABLE_SYSTEM_NOTIFICATION
    auto_start_on_login: bool = DEFAULT_AUTO_START_ON_LOGIN
    break_window_mode: str = DEFAULT_BREAK_WINDOW_MODE


def settings_path() -> Path:
    if os.name == "nt":
        return Path.home() / "AppData" / "Roaming" / "EyeRest" / "settings.json"

    return Path.home() / ".eyerest" / "settings.json"


def load_settings(path: Optional[Path] = None) -> AppSettings:
    target = path or settings_path()
    if not target.exists():
        return AppSettings()

    try:
        payload = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return AppSettings()

    if not isinstance(payload, dict):
        return AppSettings()

    return _settings_from_dict(payload)


def save_settings(settings: AppSettings, path: Optional[Path] = None) -> None:
    target = path or settings_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(asdict(settings), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def default_settings() -> AppSettings:
    return AppSettings()


def _settings_from_dict(payload: Dict[str, Any]) -> AppSettings:
    defaults = AppSettings()
    return AppSettings(
        work_interval_seconds=_positive_int(
            payload.get("work_interval_seconds"),
            defaults.work_interval_seconds,
        ),
        break_seconds=_positive_int(payload.get("break_seconds"), defaults.break_seconds),
        idle_reset_seconds=_positive_int(
            payload.get("idle_reset_seconds"),
            defaults.idle_reset_seconds,
        ),
        show_panel_on_startup=_bool_value(
            payload.get("show_panel_on_startup"),
            defaults.show_panel_on_startup,
        ),
        enable_system_notification=_bool_value(
            payload.get("enable_system_notification"),
            defaults.enable_system_notification,
        ),
        auto_start_on_login=_bool_value(
            payload.get("auto_start_on_login"),
            defaults.auto_start_on_login,
        ),
        break_window_mode=_break_window_mode(
            payload.get("break_window_mode"),
            defaults.break_window_mode,
        ),
    )


def _positive_int(value: Any, default: int) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return default

    return parsed if parsed > 0 else default


def _bool_value(value: Any, default: bool) -> bool:
    return value if isinstance(value, bool) else default


def _break_window_mode(value: Any, default: str) -> str:
    return value if value in VALID_BREAK_WINDOW_MODES else default
