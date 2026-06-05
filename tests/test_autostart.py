from types import SimpleNamespace

from eye_rest_reminder.services import autostart


def test_startup_command_for_source_run_contains_python_and_module(monkeypatch) -> None:
    monkeypatch.setattr(autostart.sys, "executable", r"C:\Python 310\python.exe")
    monkeypatch.setattr(autostart.sys, "frozen", False, raising=False)

    command = autostart.get_startup_command()

    assert command.startswith('"C:\\Python 310\\python.exe"')
    assert "-m eye_rest_reminder" in command


def test_is_supported_false_on_non_windows(monkeypatch) -> None:
    monkeypatch.setattr(autostart.os, "name", "posix", raising=False)

    assert autostart.is_supported() is False


def test_enable_writes_current_user_run_key(monkeypatch) -> None:
    calls = []

    class FakeKey:
        def __enter__(self):
            return self

        def __exit__(self, _exc_type, _exc, _traceback):
            return False

    fake_winreg = SimpleNamespace(
        HKEY_CURRENT_USER="HKCU",
        KEY_SET_VALUE=2,
        REG_SZ=1,
        OpenKey=lambda *args: calls.append(("OpenKey", args)) or FakeKey(),
        SetValueEx=lambda *args: calls.append(("SetValueEx", args)),
    )

    monkeypatch.setattr(autostart.os, "name", "nt", raising=False)
    monkeypatch.setattr(autostart, "_winreg", lambda: fake_winreg)

    autostart.enable()

    assert calls[0][0] == "OpenKey"
    assert calls[0][1][0] == "HKCU"
    assert calls[0][1][1] == autostart.RUN_KEY_PATH
    assert calls[1][0] == "SetValueEx"
    assert calls[1][1][1] == autostart.VALUE_NAME
