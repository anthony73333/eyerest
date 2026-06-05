"""Windows current-user autostart integration."""

import os
import sys
from typing import Optional


RUN_KEY_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
VALUE_NAME = "EyeRest"


def is_supported() -> bool:
    return os.name == "nt"


def get_startup_command() -> str:
    executable = _quote(sys.executable)
    if _is_frozen_executable():
        return executable

    return "{} -m eye_rest_reminder".format(executable)


def is_enabled() -> bool:
    if not is_supported():
        return False

    winreg = _winreg()
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY_PATH, 0, winreg.KEY_READ) as key:
            current, _value_type = winreg.QueryValueEx(key, VALUE_NAME)
    except OSError:
        return False

    return current == get_startup_command()


def enable() -> None:
    if not is_supported():
        return

    winreg = _winreg()
    with winreg.OpenKey(
        winreg.HKEY_CURRENT_USER,
        RUN_KEY_PATH,
        0,
        winreg.KEY_SET_VALUE,
    ) as key:
        winreg.SetValueEx(key, VALUE_NAME, 0, winreg.REG_SZ, get_startup_command())


def disable() -> None:
    if not is_supported():
        return

    winreg = _winreg()
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            RUN_KEY_PATH,
            0,
            winreg.KEY_SET_VALUE,
        ) as key:
            winreg.DeleteValue(key, VALUE_NAME)
    except FileNotFoundError:
        return
    except OSError:
        return


def set_enabled(enabled: bool) -> None:
    if enabled:
        enable()
    else:
        disable()


def _quote(value: str) -> str:
    escaped = value.replace('"', r'\"')
    return '"{}"'.format(escaped)


def _is_frozen_executable() -> bool:
    return bool(getattr(sys, "frozen", False))


def _winreg():
    import winreg

    return winreg
