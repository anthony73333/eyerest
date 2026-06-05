"""Application entry point."""

import signal
import threading

import customtkinter as ctk

from eye_rest_reminder.config import SHOW_PANEL_ON_STARTUP
from eye_rest_reminder.core.activity_monitor import ActivityMonitor
from eye_rest_reminder.core.controller import ReminderController
from eye_rest_reminder.core.state import AppState
from eye_rest_reminder.ui.panel import MainPanel
from eye_rest_reminder.ui.tray import TrayController


class EyeRestReminderApp:
    def __init__(self) -> None:
        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("green")

        self.root = ctk.CTk()
        self.controller = ReminderController()
        self.activity_monitor = ActivityMonitor(self.controller)
        self.panel = MainPanel(
            root=self.root,
            controller=self.controller,
            on_minimize_to_tray=self.minimize_to_tray,
            on_exit=self.exit_app,
            on_state_changed=self.refresh_tray,
        )
        self.tray = TrayController(self)
        self._closing = False
        self._shutdown_complete = False
        self._main_thread = threading.current_thread()

    def run(self) -> None:
        self.activity_monitor.start()
        self.tray.start()
        self._install_signal_handlers()
        if not SHOW_PANEL_ON_STARTUP:
            self.root.withdraw()

        try:
            self.root.mainloop()
        finally:
            self._shutdown()

    def show_panel(self) -> None:
        self._run_on_ui_thread(self.panel.show)

    def minimize_to_tray(self) -> None:
        self.root.withdraw()

    def toggle_pause(self) -> None:
        self._run_on_ui_thread(self._toggle_pause_on_ui_thread)

    def start_break_now(self) -> None:
        self._run_on_ui_thread(self._start_break_now_on_ui_thread)

    def exit_app(self) -> None:
        self._run_on_ui_thread(self._exit_on_ui_thread)

    def pause_label(self) -> str:
        snapshot = self.controller.snapshot()
        return "继续" if snapshot.state is AppState.PAUSED else "暂停"

    def refresh_tray(self) -> None:
        if hasattr(self, "tray"):
            self.tray.refresh()

    def _toggle_pause_on_ui_thread(self) -> None:
        self.controller.toggle_pause()
        self.panel.refresh_once()
        self.tray.refresh()

    def _start_break_now_on_ui_thread(self) -> None:
        self.controller.start_break_now()
        self.panel.refresh_once()

    def _exit_on_ui_thread(self) -> None:
        if self._closing:
            return

        self._closing = True
        self._shutdown()

    def _shutdown(self) -> None:
        if self._shutdown_complete:
            return

        if not self._closing:
            self._closing = True

        self.activity_monitor.stop()
        self.activity_monitor.join(timeout=2)
        self.tray.stop()
        self.panel.close_all()
        self._shutdown_complete = True

    def _run_on_ui_thread(self, callback) -> None:
        if threading.current_thread() is self._main_thread:
            callback()
            return

        try:
            self.root.after(0, callback)
        except RuntimeError:
            pass

    def _install_signal_handlers(self) -> None:
        def stop_app(_signum, _frame) -> None:
            self.exit_app()

        signal.signal(signal.SIGINT, stop_app)
        signal.signal(signal.SIGTERM, stop_app)


def main() -> None:
    app = EyeRestReminderApp()
    app.run()


if __name__ == "__main__":
    main()
