# Eye Rest Reminder

A small Python 3.10 desktop app with a main panel that listens for global mouse activity and reminds you to rest your eyes after sustained computer use.

The app follows the 20-20 rule:

> 该休息眼睛了：请看 20 英尺外 20 秒。

## Features

- Listens for global mouse movement, clicks, and scroll events with `pynput`.
- Shows a CustomTkinter main panel with current status, next break countdown, and recent activity age.
- Opens a CustomTkinter break reminder panel when it is time to rest.
- Keeps a small system tray entry for background access.
- Tracks only timestamps in memory.
- Does not store mouse coordinates, behavior logs, or activity history.
- Resets the current work session after a long idle period.
- Keeps mouse callbacks lightweight; timing work runs in a background thread.

## Install

Use Python 3.10.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
```

If you only want runtime dependencies:

```powershell
python -m pip install -r requirements.txt
```

## Run

After installing the project in editable mode:

```powershell
python -m eye_rest_reminder.main
```

You can also use the package entry point:

```powershell
python -m eye_rest_reminder
```

When you run from the project root, this command also works before editable
installation because the repository includes a small development import shim.

The app opens a CustomTkinter main panel and creates a system tray icon. Use the main
panel for normal interaction. The tray is only a background entry point.

## Interface

The UI uses a light, neutral desktop style:

- `EyeRest` window at `860x620`, with a minimum size of `820x580`.
- Left sidebar with clickable `今日`, `计时`, and `设置` pages.
- Main content area with rounded cards, weak borders, and generous spacing.
- Fixed bottom action bar for pause/resume, immediate break, and reset.
- Primary action color `#10A37F`; secondary actions use light gray; exit uses red.
- The tray remains a background entry point, not the primary interface.

## Main Panel

The default `计时` page shows:

- Current status.
- Large `MM:SS` countdown until the next break or break end.
- How long ago the most recent mouse activity happened.
- Work cycle, break duration, and idle reset values.
- Buttons for pause/resume, immediate break, reset, minimize to tray, and exit.

The `今日` page shows current-run statistics. It does not save data after the app closes.

The `设置` page shows the active configuration values and saves changes to `settings.json`.
The `设置` page lets you edit:

- Work cycle in minutes.
- Break duration in seconds.
- Idle reset threshold in seconds.
- Whether to show the main panel on startup.
- Whether to send an extra system notification when a break starts.
- Whether to start EyeRest automatically after Windows login.
- Break reminder mode: normal window, topmost window, or fullscreen reminder.

## Break Panel

When a break starts, the app opens a rest reminder window showing:

- `该休息眼睛了`
- `请看远处至少 20 秒`
- A large `MM:SS` countdown.
- Buttons for skipping this break or continuing to rest.

## Tray Menu

- `打开面板` shows the main panel.
- `暂停` / `继续` pauses or resumes reminder logic.
- `立即休息` opens the break panel immediately and starts a 20 second break.
- `退出` stops the mouse listener and closes the tray app.

## Autostart

On Windows, EyeRest can start automatically after the current user logs in. This uses the current-user Run registry key:

```text
HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Run
```

The value name is `EyeRest`. It does not require administrator permission and does not write to `HKEY_LOCAL_MACHINE`.

On macOS and Linux, autostart is not implemented in this version. The Settings page disables the switch and shows that the current platform is unsupported.

## Current-Run Statistics

The `今日` page tracks only the current application run:

- Startup time.
- Uptime.
- Completed work cycles.
- Breaks started.
- Breaks skipped.
- Total work time.
- Total break time.
- Current state.
- Time until the next break.

These values are kept in memory only. Closing the app clears them. EyeRest does not save mouse activity logs or mouse coordinates.

## Break Reminder Modes

The Settings page supports three break window modes:

- `普通窗口`: a normal reminder window.
- `置顶窗口`: a reminder window that stays topmost until the break ends.
- `全屏提醒`: a fullscreen reminder with centered content.

Fullscreen reminders can be exited with `跳过本次`, `继续休息`, or the `Esc` key. `Esc` skips the current break so the user is never trapped in fullscreen mode.

## Test With A 10 Second Work Interval

For quick manual testing in PowerShell, set environment variables before launching:

```powershell
$env:EYE_REMINDER_WORK_SECONDS = "10"
$env:EYE_REMINDER_BREAK_SECONDS = "5"
$env:EYE_REMINDER_IDLE_SECONDS = "6"
python -m eye_rest_reminder.main
```

These variables only apply to the current PowerShell session. To clear them:

```powershell
Remove-Item Env:EYE_REMINDER_WORK_SECONDS
Remove-Item Env:EYE_REMINDER_BREAK_SECONDS
Remove-Item Env:EYE_REMINDER_IDLE_SECONDS
```

Move or click the mouse continuously for about 10 seconds. A break panel should appear, then the app enters a 5 second rest period before returning to the waiting state. If you stop moving the mouse for 6 seconds during a work round, the app resets to waiting.

## Configuration

Configuration priority is:

1. Environment variables, useful for quick tests.
2. `settings.json`, saved from the Settings page.
3. Built-in defaults.

The supported environment variables are:

```powershell
$env:EYE_REMINDER_WORK_SECONDS = "10"
$env:EYE_REMINDER_BREAK_SECONDS = "5"
$env:EYE_REMINDER_IDLE_SECONDS = "6"
```

When any of these variables exist, they override the matching saved timing values for the current run. Saving from the Settings page still writes `settings.json`, but the saved timing values fully apply after the environment variables are removed.

The settings file is stored at:

- Windows: `%USERPROFILE%\AppData\Roaming\EyeRest\settings.json`
- macOS/Linux: `~/.eyerest/settings.json`

The built-in defaults are:

```python
WORK_INTERVAL_SECONDS = 20 * 60
BREAK_SECONDS = 20
IDLE_RESET_SECONDS = 2 * 60
UI_REFRESH_MS = 500
```

The settings file only stores configuration. It does not store mouse activity logs or mouse coordinates.

## Privacy

This app does not upload, save, or print mouse coordinates. Mouse callbacks ignore the coordinates passed by `pynput` and only update a timestamp in memory.

## Platform Notes

- Windows should work directly after dependencies are installed.
- macOS may require granting Input Monitoring and/or Accessibility permissions to the terminal or Python app that runs this program.
- Linux tray support depends on the desktop environment and system tray implementation.

## Tests

```powershell
python -m pip install -e ".[dev]"
python -m pytest
```

## Windows Packaging

EyeRest uses PyInstaller for Windows builds. Install PyInstaller first:

```powershell
python -m pip install pyinstaller
```

The recommended first build is a debug build that keeps the console window visible:

```powershell
.\scripts\build_windows.ps1 -Console -Clean
```

For a formal desktop build, use the default `onedir` windowed build:

```powershell
.\scripts\build_windows.ps1 -Windowed -Clean
```

An optional `onefile` build is available, but it is not the default:

```powershell
.\scripts\build_windows.ps1 -Windowed -OneFile -Clean
```

`onedir` output:

```text
dist\EyeRest\EyeRest.exe
```

`onefile` output:

```text
dist\EyeRest.exe
```

The default strategy is `onedir` because CustomTkinter includes theme, font, JSON, and other resource files. `onedir` is more stable for the first packaged version and easier to debug when a resource is missing.

The build script uses this default PyInstaller shape:

```powershell
python -m PyInstaller `
  --name EyeRest `
  --onedir `
  --windowed `
  --collect-data customtkinter `
  --collect-submodules customtkinter `
  src/eye_rest_reminder/__main__.py
```

If `assets/eyerest.ico` exists, the script automatically adds it as the app icon.

### Packaging Checklist

- Main panel opens.
- `今日` page statistics refresh.
- Settings page saves successfully.
- `settings.json` is still written to `%USERPROFILE%\AppData\Roaming\EyeRest\settings.json`.
- Autostart can write/delete the HKCU Run value.
- Mouse activity starts the timer.
- Break time opens the reminder window.
- `普通窗口`, `置顶窗口`, and `全屏提醒` all work.
- `Esc` exits fullscreen reminder.
- System notification switch takes effect.
- Tray icon appears.
- Left-click/double-clicking the tray icon opens the control panel.
- Minimizing to tray and restoring works.
- Exiting leaves no `EyeRest.exe` process in Task Manager.

### Packaging Troubleshooting

- If the exe appears to do nothing, rebuild with `.\scripts\build_windows.ps1 -Console -Clean` and read the console error.
- If CustomTkinter themes or fonts are missing, confirm the build includes `--collect-data customtkinter`.
- If the tray icon does not appear, run the app in a real Windows desktop session, not a headless or no-GUI environment.
- If `pynput` cannot listen to the mouse, check Windows permissions and security software restrictions.
- If system notifications do not appear, check Windows notification settings and the in-app notification switch.

## Manual Stability Checks

Run these checks in a real desktop session after installing dependencies:

1. Start the app with `python -m eye_rest_reminder.main`; confirm the tray icon appears.
2. Confirm the main window uses the modern sidebar/card layout and the bottom action bar is always visible.
3. Confirm the left sidebar displays `EyeRest`, `护眼休息助手`, `今日`, `计时`, and `设置`.
4. Click `今日`, `计时`, and `设置`; confirm only the right content area changes and the active menu item is highlighted.
5. Confirm the countdown refreshes every 500ms.
6. Confirm the `今日` page updates current-run statistics.
7. Change settings, save them, and confirm the values take effect.
8. On Windows, toggle autostart and confirm the current-user Run registry value changes.
9. Click `暂停`, then `继续`; confirm the button text changes with state.
10. Click `立即休息`; confirm a single modern break window appears.
11. Test `普通窗口`, `置顶窗口`, and `全屏提醒`; confirm `Esc` exits fullscreen by skipping the break.
12. Wait for break end; confirm the break window closes automatically.
13. Click `最小化到托盘`, then click/double-click the tray icon or use `打开面板` from the tray menu to restore it.
14. Click `退出`; confirm all windows close, the tray icon disappears, and no `python.exe` for this app remains in Task Manager.
