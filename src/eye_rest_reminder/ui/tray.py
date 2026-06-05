"""System tray entry point."""

from __future__ import annotations

import threading
from typing import Protocol

import pystray
from PIL import Image, ImageDraw


class TrayActions(Protocol):
    def show_panel(self) -> None:
        ...

    def toggle_pause(self) -> None:
        ...

    def start_break_now(self) -> None:
        ...

    def exit_app(self) -> None:
        ...

    def pause_label(self) -> str:
        ...


class TrayController:
    def __init__(self, actions: TrayActions) -> None:
        self.actions = actions
        self._thread = None
        self._lock = threading.Lock()
        self._started = False
        self.icon = pystray.Icon(
            "eye_rest_reminder",
            self._create_icon(),
            "护眼休息提醒",
            self._create_menu(),
        )

    def start(self) -> None:
        with self._lock:
            if self._started:
                return
            self._started = True

        self._thread = threading.Thread(target=self.icon.run, name="eye-rest-tray")
        self._thread.start()

    def stop(self) -> None:
        with self._lock:
            if not self._started:
                return
            self._started = False

        try:
            self.icon.stop()
        except Exception:
            pass

        if (
            self._thread is not None
            and self._thread.is_alive()
            and threading.current_thread() is not self._thread
        ):
            self._thread.join(timeout=2)

    def refresh(self) -> None:
        try:
            self.icon.update_menu()
        except Exception:
            pass

    def _create_menu(self) -> pystray.Menu:
        return pystray.Menu(
            pystray.MenuItem("打开面板", self._show_panel, default=True),
            pystray.MenuItem(lambda _item: self.actions.pause_label(), self._toggle_pause),
            pystray.MenuItem("立即休息", self._start_break_now),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("退出", self._exit),
        )

    def _show_panel(self, _icon: pystray.Icon, _item: pystray.MenuItem) -> None:
        self.actions.show_panel()

    def _toggle_pause(self, _icon: pystray.Icon, _item: pystray.MenuItem) -> None:
        self.actions.toggle_pause()
        self.refresh()

    def _start_break_now(self, _icon: pystray.Icon, _item: pystray.MenuItem) -> None:
        self.actions.start_break_now()

    def _exit(self, _icon: pystray.Icon, _item: pystray.MenuItem) -> None:
        self.actions.exit_app()

    def _create_icon(self) -> Image.Image:
        image = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        draw.ellipse((8, 18, 56, 46), fill=(42, 157, 143), outline=(20, 92, 80), width=3)
        draw.ellipse((25, 25, 39, 39), fill=(255, 255, 255))
        draw.ellipse((30, 30, 36, 36), fill=(38, 70, 83))
        draw.arc((14, 12, 50, 52), start=205, end=335, fill=(233, 196, 106), width=4)
        return image
