"""Optional desktop notification wrapper."""

from __future__ import annotations

from plyer import notification


NOTIFICATION_TITLE = "护眼休息提醒"
NOTIFICATION_MESSAGE = "该休息眼睛了：请看 20 英尺外 20 秒。"


class DesktopNotifier:
    def notify_rest(self) -> None:
        notification.notify(
            title=NOTIFICATION_TITLE,
            message=NOTIFICATION_MESSAGE,
            app_name="Eye Rest Reminder",
            timeout=10,
        )

