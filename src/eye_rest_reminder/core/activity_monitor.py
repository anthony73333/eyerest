"""Global mouse activity monitor."""

from typing import Optional

from pynput import mouse

from eye_rest_reminder.core.controller import ReminderController


class ActivityMonitor:
    """Listens for mouse activity and forwards timestamp-only events."""

    def __init__(self, controller: ReminderController) -> None:
        self.controller = controller
        self._listener: Optional[mouse.Listener] = None
        self._started = False

    def start(self) -> None:
        if self._started:
            return

        # pynput passes coordinates to these callbacks. They are deliberately
        # ignored so no coordinate trail is stored, printed, or persisted.
        self._listener = mouse.Listener(
            on_move=self._on_move,
            on_click=self._on_click,
            on_scroll=self._on_scroll,
        )
        self._listener.start()
        self._started = True

    def stop(self) -> None:
        if self._listener is None:
            return

        self._listener.stop()
        self._started = False

    def join(self, timeout: Optional[float] = None) -> None:
        if self._listener is None:
            return

        self._listener.join(timeout=timeout)

    def _record_activity(self) -> None:
        self.controller.record_activity()

    def _on_move(self, _x: int, _y: int) -> None:
        self._record_activity()

    def _on_click(self, _x: int, _y: int, _button: mouse.Button, _pressed: bool) -> None:
        self._record_activity()

    def _on_scroll(self, _x: int, _y: int, _dx: int, _dy: int) -> None:
        self._record_activity()
