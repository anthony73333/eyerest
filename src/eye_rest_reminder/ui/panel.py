"""Main CustomTkinter panel."""

from __future__ import annotations

import tkinter as tk
from datetime import datetime
from math import ceil
from typing import Callable, Optional

import customtkinter as ctk

from eye_rest_reminder.config import UI_REFRESH_MS
from eye_rest_reminder.config import has_env_overrides
from eye_rest_reminder.core.controller import ReminderController
from eye_rest_reminder.core.state import AppState, ControllerSnapshot
from eye_rest_reminder.services import autostart
from eye_rest_reminder.services.notifier import DesktopNotifier
from eye_rest_reminder.settings import AppSettings, default_settings, load_settings, save_settings
from eye_rest_reminder.ui.break_dialog import BreakDialog


BG = "#F7F7F8"
SURFACE = "#FFFFFF"
BORDER = "#E5E7EB"
TEXT = "#111827"
MUTED = "#6B7280"
WEAK = "#9CA3AF"
GREEN = "#10A37F"
GREEN_HOVER = "#0E8F70"
SECONDARY = "#F3F4F6"
SECONDARY_HOVER = "#E5E7EB"
DANGER = "#DC2626"
DANGER_HOVER = "#B91C1C"

FONT_FAMILY = "Microsoft YaHei UI"
FONT_FAMILY_FALLBACK = "Segoe UI"

PAGE_TODAY = "today"
PAGE_TIMER = "timer"
PAGE_SETTINGS = "settings"

BREAK_MODE_LABELS = {
    "普通窗口": "normal",
    "置顶窗口": "topmost",
    "全屏提醒": "fullscreen",
}
BREAK_MODE_VALUES = {value: label for label, value in BREAK_MODE_LABELS.items()}


class MainPanel:
    def __init__(
        self,
        root: ctk.CTk,
        controller: ReminderController,
        on_minimize_to_tray: Callable[[], None],
        on_exit: Callable[[], None],
        on_state_changed: Callable[[], None],
    ) -> None:
        self.root = root
        self.controller = controller
        self.on_minimize_to_tray = on_minimize_to_tray
        self.on_exit = on_exit
        self.on_state_changed = on_state_changed
        self._break_dialog: Optional[BreakDialog] = None
        self._running = True
        self._active_page = PAGE_TIMER
        self._nav_buttons: dict[str, ctk.CTkButton] = {}
        self._settings = load_settings()
        self._notifier = DesktopNotifier()
        self._last_notified_break_started_at: Optional[float] = None
        self._pending_settings: Optional[AppSettings] = None
        self._started_wall_time = datetime.now()

        self.root.title("EyeRest")
        self.root.geometry("860x620")
        self.root.minsize(820, 580)
        self.root.configure(fg_color=BG)
        self.root.protocol("WM_DELETE_WINDOW", self.minimize_to_tray)

        self.state_var = tk.StringVar()
        self.countdown_var = tk.StringVar()
        self.status_note_var = tk.StringVar()
        self.last_activity_var = tk.StringVar()
        self.work_cycle_var = tk.StringVar()
        self.break_duration_var = tk.StringVar()
        self.idle_reset_var = tk.StringVar()
        self.pause_button_var = tk.StringVar()
        self.today_worked_var = tk.StringVar()
        self.today_next_break_var = tk.StringVar()
        self.today_state_var = tk.StringVar()
        self.settings_work_var = tk.StringVar()
        self.settings_break_var = tk.StringVar()
        self.settings_idle_var = tk.StringVar()
        self.settings_refresh_var = tk.StringVar()
        self.settings_status_var = tk.StringVar()
        self.stats_started_at_var = tk.StringVar()
        self.stats_uptime_var = tk.StringVar()
        self.stats_completed_cycles_var = tk.StringVar()
        self.stats_breaks_started_var = tk.StringVar()
        self.stats_breaks_skipped_var = tk.StringVar()
        self.stats_total_work_var = tk.StringVar()
        self.stats_total_break_var = tk.StringVar()
        self.stats_state_var = tk.StringVar()
        self.stats_next_break_var = tk.StringVar()
        self.work_minutes_entry: Optional[ctk.CTkEntry] = None
        self.break_seconds_entry: Optional[ctk.CTkEntry] = None
        self.idle_seconds_entry: Optional[ctk.CTkEntry] = None
        self.show_panel_switch_var = tk.BooleanVar(value=self._settings.show_panel_on_startup)
        self.notification_switch_var = tk.BooleanVar(
            value=self._settings.enable_system_notification
        )
        self.auto_start_switch_var = tk.BooleanVar(
            value=self._settings.auto_start_on_login if autostart.is_supported() else False
        )
        self.break_mode_var = tk.StringVar(
            value=BREAK_MODE_VALUES.get(self._settings.break_window_mode, "置顶窗口")
        )

        self._build()
        self._show_page(PAGE_TIMER)
        self.refresh()

    def show(self) -> None:
        self.root.state("normal")
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()
        self.root.attributes("-topmost", True)
        self.root.after(150, self._clear_topmost)

    def minimize_to_tray(self) -> None:
        self.on_minimize_to_tray()

    def close_all(self) -> None:
        self._running = False
        if self._break_dialog is not None:
            self._break_dialog.close()
            self._break_dialog = None

        if self.root.winfo_exists():
            self.root.destroy()

    def refresh(self) -> None:
        if not self._running:
            return

        self.controller.tick()
        snapshot = self.controller.snapshot()
        self._render(snapshot)
        self._sync_break_dialog(snapshot)
        self.root.after(UI_REFRESH_MS, self.refresh)

    def refresh_once(self) -> None:
        snapshot = self.controller.snapshot()
        self._render(snapshot)
        self._sync_break_dialog(snapshot)

    def toggle_pause(self) -> None:
        self.controller.toggle_pause()
        self.refresh_once()
        self.on_state_changed()

    def start_break_now(self) -> None:
        self.controller.start_break_now()
        self.refresh_once()
        self.on_state_changed()

    def reset(self) -> None:
        self.controller.reset()
        self.refresh_once()
        self.on_state_changed()

    def _build(self) -> None:
        self.root.grid_columnconfigure(0, weight=0)
        self.root.grid_columnconfigure(1, weight=1)
        self.root.grid_rowconfigure(0, weight=1)

        self._build_sidebar()
        self._build_main_frame()

    def _build_sidebar(self) -> None:
        sidebar = ctk.CTkFrame(
            self.root,
            width=220,
            corner_radius=0,
            fg_color=SURFACE,
            border_width=0,
        )
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)
        sidebar.grid_rowconfigure(8, weight=1)
        sidebar.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            sidebar,
            text="EyeRest",
            text_color=TEXT,
            font=self._font(22, "bold"),
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=22, pady=(28, 2))

        ctk.CTkLabel(
            sidebar,
            text="护眼休息助手",
            text_color=MUTED,
            font=self._font(13),
            anchor="w",
        ).grid(row=1, column=0, sticky="ew", padx=22, pady=(0, 30))

        nav_items = (
            (PAGE_TODAY, "今日"),
            (PAGE_TIMER, "计时"),
            (PAGE_SETTINGS, "设置"),
        )
        for row, (page, label) in enumerate(nav_items, start=2):
            button = ctk.CTkButton(
                sidebar,
                text=label,
                height=44,
                corner_radius=10,
                fg_color="transparent",
                hover_color=SECONDARY_HOVER,
                text_color=TEXT,
                font=self._font(14),
                anchor="w",
                command=lambda selected=page: self._show_page(selected),
            )
            button.grid(row=row, column=0, sticky="ew", padx=14, pady=4)
            self._nav_buttons[page] = button

        ctk.CTkButton(
            sidebar,
            text="最小化到托盘",
            height=38,
            corner_radius=10,
            fg_color=SECONDARY,
            hover_color=SECONDARY_HOVER,
            text_color=TEXT,
            font=self._font(14),
            command=self.minimize_to_tray,
        ).grid(row=9, column=0, sticky="ew", padx=14, pady=(0, 8))

        ctk.CTkButton(
            sidebar,
            text="退出",
            height=38,
            corner_radius=10,
            fg_color=DANGER,
            hover_color=DANGER_HOVER,
            text_color="#FFFFFF",
            font=self._font(14),
            command=self.on_exit,
        ).grid(row=10, column=0, sticky="ew", padx=14, pady=(0, 20))

    def _build_main_frame(self) -> None:
        main = ctk.CTkFrame(self.root, fg_color=BG, corner_radius=0)
        main.grid(row=0, column=1, sticky="nsew")
        main.grid_columnconfigure(0, weight=1)
        main.grid_rowconfigure(0, weight=0)
        main.grid_rowconfigure(1, weight=1)
        main.grid_rowconfigure(2, weight=0)

        header = ctk.CTkFrame(main, fg_color=BG, corner_radius=0)
        header.grid(row=0, column=0, sticky="ew", padx=36, pady=(32, 22))
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header,
            text="护眼休息提醒",
            text_color=TEXT,
            font=self._font(24, "bold"),
            anchor="w",
        ).grid(row=0, column=0, sticky="ew")

        ctk.CTkLabel(
            header,
            text="根据鼠标活动自动判断工作时长",
            text_color=MUTED,
            font=self._font(14),
            anchor="w",
        ).grid(row=1, column=0, sticky="ew", pady=(6, 0))

        self.content_frame = ctk.CTkScrollableFrame(
            main,
            fg_color=BG,
            corner_radius=0,
            scrollbar_button_color=SECONDARY_HOVER,
            scrollbar_button_hover_color=WEAK,
        )
        self.content_frame.grid(row=1, column=0, sticky="nsew", padx=36, pady=(0, 20))
        self.content_frame.grid_columnconfigure(0, weight=1)
        self.content_frame.grid_rowconfigure(0, weight=0)

        self.action_bar = ctk.CTkFrame(main, fg_color=BG, corner_radius=0)
        self.action_bar.grid(row=2, column=0, sticky="e", padx=36, pady=(0, 28))

        self.pause_button = ctk.CTkButton(
            self.action_bar,
            textvariable=self.pause_button_var,
            width=160,
            height=44,
            corner_radius=10,
            fg_color=GREEN,
            hover_color=GREEN_HOVER,
            text_color="#FFFFFF",
            font=self._font(14),
            command=self.toggle_pause,
        )
        self.pause_button.grid(row=0, column=0, padx=(0, 8))

        self.break_button = ctk.CTkButton(
            self.action_bar,
            text="立即休息",
            width=160,
            height=44,
            corner_radius=10,
            fg_color=SECONDARY,
            hover_color=SECONDARY_HOVER,
            text_color=TEXT,
            font=self._font(14),
            command=self.start_break_now,
        )
        self.break_button.grid(row=0, column=1, padx=8)

        self.reset_button = ctk.CTkButton(
            self.action_bar,
            text="重置计时",
            width=160,
            height=44,
            corner_radius=10,
            fg_color=SECONDARY,
            hover_color=SECONDARY_HOVER,
            text_color=TEXT,
            font=self._font(14),
            command=self.reset,
        )
        self.reset_button.grid(row=0, column=2, padx=(8, 0))

    def _show_page(self, page: str) -> None:
        self._active_page = page
        self._update_nav_state()

        for child in self.content_frame.winfo_children():
            child.destroy()

        if page == PAGE_TODAY:
            self._build_today_page()
        elif page == PAGE_SETTINGS:
            self._build_settings_page()
        else:
            self._build_timer_page()

        self.refresh_once()

    def _update_nav_state(self) -> None:
        for page, button in self._nav_buttons.items():
            button.configure(
                fg_color=SECONDARY if page == self._active_page else "transparent",
                text_color=TEXT,
            )

    def _build_timer_page(self) -> None:
        self._primary_status_card(self.content_frame).grid(row=0, column=0, sticky="ew")
        self._info_card(self.content_frame).grid(row=1, column=0, sticky="ew", pady=(20, 0))

    def _build_today_page(self) -> None:
        overview = self._card(self.content_frame)
        overview.grid(row=0, column=0, sticky="ew")
        overview.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            overview,
            text="本次运行概览",
            text_color=TEXT,
            font=self._font(22, "bold"),
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=24, pady=(24, 14))

        self._summary_row(overview, 1, "本次启动时间", self.stats_started_at_var)
        self._summary_row(overview, 2, "本次运行时长", self.stats_uptime_var)
        self._summary_row(overview, 3, "当前状态", self.stats_state_var)
        self._summary_row(overview, 4, "距离下次休息", self.stats_next_break_var)

        grid = ctk.CTkFrame(self.content_frame, fg_color=BG, corner_radius=0)
        grid.grid(row=1, column=0, sticky="ew", pady=(20, 0))
        for column in range(3):
            grid.grid_columnconfigure(column, weight=1)

        self._stat_card(grid, 0, 0, "已完成工作轮数", self.stats_completed_cycles_var)
        self._stat_card(grid, 0, 1, "已触发休息次数", self.stats_breaks_started_var)
        self._stat_card(grid, 0, 2, "已跳过休息次数", self.stats_breaks_skipped_var)
        self._stat_card(grid, 1, 0, "累计工作时长", self.stats_total_work_var)
        self._stat_card(grid, 1, 1, "累计休息时长", self.stats_total_break_var)
        self._stat_card(grid, 1, 2, "本轮已工作时间", self.today_worked_var)

        note = self._card(self.content_frame)
        note.grid(row=2, column=0, sticky="ew", pady=(20, 0))
        note.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            note,
            text="当前版本仅统计本次运行数据，关闭应用后不会保存。",
            text_color=WEAK,
            font=self._font(13),
            anchor="w",
            wraplength=560,
        ).grid(row=0, column=0, sticky="ew", padx=24, pady=22)

    def _build_settings_page(self) -> None:
        card = self._card(self.content_frame)
        card.grid(row=0, column=0, sticky="ew")
        card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            card,
            text="设置",
            text_color=TEXT,
            font=self._font(22, "bold"),
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=24, pady=(24, 18))

        snapshot = self.controller.snapshot()
        self.work_minutes_entry = self._setting_entry_row(
            card,
            1,
            "工作周期",
            "单位：分钟。保存后非休息状态会重置本轮计时。",
            str(max(1, int(snapshot.work_interval_seconds // 60))),
        )
        self.break_seconds_entry = self._setting_entry_row(
            card,
            2,
            "休息时长",
            "单位：秒。休息中保存时从下一轮开始生效。",
            str(int(snapshot.break_seconds)),
        )
        self.idle_seconds_entry = self._setting_entry_row(
            card,
            3,
            "空闲重置",
            "单位：秒。超过该时间无鼠标活动后回到等待状态。",
            str(int(snapshot.idle_reset_seconds)),
        )
        self._setting_switch_row(
            card,
            4,
            "启动时显示主面板",
            "关闭后，下次启动将直接驻留托盘。",
            self.show_panel_switch_var,
        )
        self._setting_switch_row(
            card,
            5,
            "到点时发送系统通知",
            "休息窗口出现时额外发送一次系统通知。",
            self.notification_switch_var,
        )
        self._setting_switch_row(
            card,
            6,
            "开机时自动启动",
            "登录 Windows 后自动启动 EyeRest。",
            self.auto_start_switch_var,
            enabled=autostart.is_supported(),
        )
        self._setting_mode_row(
            card,
            7,
            "休息提醒模式",
            "选择普通窗口、置顶窗口或全屏提醒。",
        )

        ctk.CTkLabel(
            card,
            textvariable=self.settings_status_var,
            text_color=MUTED,
            font=self._font(13),
            anchor="w",
            wraplength=560,
        ).grid(row=8, column=0, sticky="ew", padx=24, pady=(18, 10))

        actions = ctk.CTkFrame(card, fg_color="transparent", corner_radius=0)
        actions.grid(row=9, column=0, sticky="e", padx=24, pady=(0, 24))

        ctk.CTkButton(
            actions,
            text="恢复默认",
            width=120,
            height=38,
            corner_radius=10,
            fg_color=SECONDARY,
            hover_color=SECONDARY_HOVER,
            text_color=TEXT,
            font=self._font(14),
            command=self.restore_default_settings,
        ).grid(row=0, column=0, padx=(0, 10))

        ctk.CTkButton(
            actions,
            text="保存设置",
            width=120,
            height=38,
            corner_radius=10,
            fg_color=GREEN,
            hover_color=GREEN_HOVER,
            text_color="#FFFFFF",
            font=self._font(14),
            command=self.save_settings,
        ).grid(row=0, column=1)

    def _primary_status_card(self, parent: ctk.CTkFrame) -> ctk.CTkFrame:
        card = self._card(parent)
        card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            card,
            text="当前状态",
            text_color=MUTED,
            font=self._font(13),
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=24, pady=(24, 2))

        ctk.CTkLabel(
            card,
            textvariable=self.state_var,
            text_color=TEXT,
            font=self._font(18, "bold"),
            anchor="w",
        ).grid(row=1, column=0, sticky="ew", padx=24)

        ctk.CTkLabel(
            card,
            textvariable=self.countdown_var,
            text_color=TEXT,
            font=self._font(56, "bold", family=FONT_FAMILY_FALLBACK),
        ).grid(row=2, column=0, sticky="ew", padx=24, pady=(12, 2))

        ctk.CTkLabel(
            card,
            textvariable=self.status_note_var,
            text_color=MUTED,
            font=self._font(14),
        ).grid(row=3, column=0, sticky="ew", padx=24, pady=(0, 24))

        return card

    def _setting_entry_row(
        self,
        parent: ctk.CTkFrame,
        row: int,
        label: str,
        description: str,
        value: str,
    ) -> ctk.CTkEntry:
        frame = self._setting_row_frame(parent, row)
        self._setting_row_text(frame, label, description)
        entry = ctk.CTkEntry(
            frame,
            width=140,
            height=36,
            corner_radius=10,
            border_color=BORDER,
            fg_color=SURFACE,
            text_color=TEXT,
            font=self._font(14),
        )
        entry.insert(0, value)
        entry.grid(row=0, column=1, sticky="e", padx=(18, 0))
        return entry

    def _setting_switch_row(
        self,
        parent: ctk.CTkFrame,
        row: int,
        label: str,
        description: str,
        variable: tk.BooleanVar,
        enabled: bool = True,
    ) -> None:
        frame = self._setting_row_frame(parent, row)
        final_description = description if enabled else "{} 当前平台暂不支持。".format(description)
        self._setting_row_text(frame, label, final_description)
        ctk.CTkSwitch(
            frame,
            text="",
            variable=variable,
            width=56,
            progress_color=GREEN,
            button_color=SURFACE,
            button_hover_color=SECONDARY_HOVER,
            state="normal" if enabled else "disabled",
        ).grid(row=0, column=1, sticky="e", padx=(18, 0))

    def _setting_mode_row(
        self,
        parent: ctk.CTkFrame,
        row: int,
        label: str,
        description: str,
    ) -> None:
        frame = self._setting_row_frame(parent, row)
        self._setting_row_text(frame, label, description)
        ctk.CTkSegmentedButton(
            frame,
            values=list(BREAK_MODE_LABELS.keys()),
            variable=self.break_mode_var,
            width=240,
            height=34,
            corner_radius=10,
            selected_color=GREEN,
            selected_hover_color=GREEN_HOVER,
            unselected_color=SECONDARY,
            unselected_hover_color=SECONDARY_HOVER,
            text_color=TEXT,
            font=self._font(13),
        ).grid(row=0, column=1, sticky="e", padx=(18, 0))

    def _setting_row_frame(self, parent: ctk.CTkFrame, row: int) -> ctk.CTkFrame:
        frame = ctk.CTkFrame(parent, fg_color="transparent", corner_radius=0)
        frame.grid(row=row, column=0, sticky="ew", padx=24, pady=10)
        frame.grid_columnconfigure(0, weight=1)
        frame.grid_columnconfigure(1, weight=0)
        return frame

    def _setting_row_text(self, frame: ctk.CTkFrame, label: str, description: str) -> None:
        text_frame = ctk.CTkFrame(frame, fg_color="transparent", corner_radius=0)
        text_frame.grid(row=0, column=0, sticky="ew")
        text_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            text_frame,
            text=label,
            text_color=TEXT,
            font=self._font(14, "bold"),
            anchor="w",
        ).grid(row=0, column=0, sticky="ew")

        ctk.CTkLabel(
            text_frame,
            text=description,
            text_color=WEAK,
            font=self._font(12),
            anchor="w",
            wraplength=430,
        ).grid(row=1, column=0, sticky="ew", pady=(4, 0))

    def _info_card(self, parent: ctk.CTkFrame) -> ctk.CTkFrame:
        card = self._card(parent)
        for column in range(4):
            card.grid_columnconfigure(column, weight=1)

        self._metric(card, 0, "最近鼠标活动", self.last_activity_var)
        self._metric(card, 1, "工作周期", self.work_cycle_var)
        self._metric(card, 2, "休息时长", self.break_duration_var)
        self._metric(card, 3, "空闲重置", self.idle_reset_var)
        return card

    def _card(self, parent: ctk.CTkFrame) -> ctk.CTkFrame:
        return ctk.CTkFrame(
            parent,
            fg_color=SURFACE,
            corner_radius=18,
            border_width=1,
            border_color=BORDER,
        )

    def _metric(
        self,
        parent: ctk.CTkFrame,
        column: int,
        label: str,
        value_var: tk.StringVar,
    ) -> None:
        cell = ctk.CTkFrame(parent, fg_color="transparent", corner_radius=0)
        cell.grid(row=0, column=column, sticky="ew", padx=18, pady=20)

        ctk.CTkLabel(
            cell,
            text=label,
            text_color=MUTED,
            font=self._font(13),
            anchor="w",
        ).pack(anchor="w")

        ctk.CTkLabel(
            cell,
            textvariable=value_var,
            text_color=TEXT,
            font=self._font(18, "bold", family=FONT_FAMILY_FALLBACK),
            anchor="w",
        ).pack(anchor="w", pady=(6, 0))

    def _summary_row(
        self,
        parent: ctk.CTkFrame,
        row: int,
        label: str,
        value_var: tk.StringVar,
    ) -> None:
        frame = ctk.CTkFrame(parent, fg_color="transparent", corner_radius=0)
        frame.grid(row=row, column=0, sticky="ew", padx=24, pady=7)
        frame.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            frame,
            text=label,
            text_color=MUTED,
            font=self._font(13),
            anchor="w",
            width=120,
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(
            frame,
            textvariable=value_var,
            text_color=TEXT,
            font=self._font(18, "bold"),
            anchor="w",
        ).grid(row=0, column=1, sticky="ew")

    def _stat_card(
        self,
        parent: ctk.CTkFrame,
        row: int,
        column: int,
        label: str,
        value_var: tk.StringVar,
    ) -> None:
        card = self._card(parent)
        card.grid(row=row, column=column, sticky="nsew", padx=8, pady=8)
        card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            card,
            text=label,
            text_color=MUTED,
            font=self._font(13),
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=18, pady=(18, 5))

        ctk.CTkLabel(
            card,
            textvariable=value_var,
            text_color=TEXT,
            font=self._font(18, "bold"),
            anchor="w",
        ).grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 18))

    def _render(self, snapshot: ControllerSnapshot) -> None:
        self._apply_pending_settings_if_ready(snapshot)
        snapshot = self.controller.snapshot()
        self.state_var.set(self._state_text(snapshot.state))
        self.countdown_var.set(self._countdown_text(snapshot))
        self.status_note_var.set(self._status_note(snapshot.state))
        self.last_activity_var.set(self._last_activity_text(snapshot))
        self.work_cycle_var.set(self._duration_label(snapshot.work_interval_seconds))
        self.break_duration_var.set(self._duration_label(snapshot.break_seconds))
        self.idle_reset_var.set(self._duration_label(snapshot.idle_reset_seconds))
        self.pause_button_var.set("继续" if snapshot.state is AppState.PAUSED else "暂停")
        self.today_worked_var.set(self._worked_time_text(snapshot))
        self.today_next_break_var.set(self._next_break_text(snapshot))
        self.today_state_var.set(self._state_text(snapshot.state))
        self._render_stats()
        self.settings_work_var.set(self._settings_duration(snapshot.work_interval_seconds))
        self.settings_break_var.set(self._settings_duration(snapshot.break_seconds))
        self.settings_idle_var.set(self._settings_duration(snapshot.idle_reset_seconds))
        self.settings_refresh_var.set("{} ms".format(UI_REFRESH_MS))

        self.break_button.configure(
            state="disabled" if snapshot.state is AppState.BREAKING else "normal"
        )

    def save_settings(self) -> None:
        parsed = self._read_settings_form()
        if parsed is None:
            return

        save_settings(parsed)
        self._settings = parsed
        if has_env_overrides():
            message = "当前存在环境变量覆盖，保存后的设置将在移除环境变量后完全生效。"
        else:
            self._apply_settings_to_controller(parsed)
            message = "设置已保存并生效"
        try:
            autostart.set_enabled(parsed.auto_start_on_login)
        except Exception as exc:
            self.settings_status_var.set("设置已保存，但同步开机自启动失败：{}".format(exc))
            self.refresh_once()
            return
        self.settings_status_var.set(message)
        self.refresh_once()

    def restore_default_settings(self) -> None:
        self._fill_settings_form(default_settings())
        self.save_settings()

    def _read_settings_form(self) -> Optional[AppSettings]:
        work_minutes = self._positive_int_from_entry(self.work_minutes_entry, "工作周期")
        break_seconds = self._positive_int_from_entry(self.break_seconds_entry, "休息时长")
        idle_seconds = self._positive_int_from_entry(self.idle_seconds_entry, "空闲重置")

        if work_minutes is None or break_seconds is None or idle_seconds is None:
            return None

        return AppSettings(
            work_interval_seconds=work_minutes * 60,
            break_seconds=break_seconds,
            idle_reset_seconds=idle_seconds,
            show_panel_on_startup=bool(self.show_panel_switch_var.get()),
            enable_system_notification=bool(self.notification_switch_var.get()),
            auto_start_on_login=bool(self.auto_start_switch_var.get())
            if autostart.is_supported()
            else False,
            break_window_mode=BREAK_MODE_LABELS.get(self.break_mode_var.get(), "topmost"),
        )

    def _positive_int_from_entry(
        self,
        entry: Optional[ctk.CTkEntry],
        label: str,
    ) -> Optional[int]:
        value = "" if entry is None else entry.get().strip()
        try:
            parsed = int(value)
        except ValueError:
            self.settings_status_var.set("{}必须是正整数。".format(label))
            return None

        if parsed <= 0:
            self.settings_status_var.set("{}必须大于 0。".format(label))
            return None

        return parsed

    def _fill_settings_form(self, settings: AppSettings) -> None:
        self._set_entry_value(
            self.work_minutes_entry,
            str(max(1, settings.work_interval_seconds // 60)),
        )
        self._set_entry_value(self.break_seconds_entry, str(settings.break_seconds))
        self._set_entry_value(self.idle_seconds_entry, str(settings.idle_reset_seconds))
        self.show_panel_switch_var.set(settings.show_panel_on_startup)
        self.notification_switch_var.set(settings.enable_system_notification)
        self.auto_start_switch_var.set(
            settings.auto_start_on_login if autostart.is_supported() else False
        )
        self.break_mode_var.set(BREAK_MODE_VALUES.get(settings.break_window_mode, "置顶窗口"))

    def _set_entry_value(self, entry: Optional[ctk.CTkEntry], value: str) -> None:
        if entry is None:
            return
        entry.delete(0, "end")
        entry.insert(0, value)

    def _apply_settings_to_controller(self, settings: AppSettings) -> None:
        snapshot = self.controller.snapshot()
        if snapshot.state is AppState.BREAKING:
            self._pending_settings = settings
            return

        self.controller.update_config(
            work_interval_seconds=settings.work_interval_seconds,
            break_seconds=settings.break_seconds,
            idle_reset_seconds=settings.idle_reset_seconds,
            reset_current_cycle=True,
        )

    def _render_stats(self) -> None:
        stats = self.controller.get_stats_snapshot()
        self.stats_started_at_var.set(self._started_wall_time.strftime("%H:%M:%S"))
        self.stats_uptime_var.set(self._duration_label(stats.app_uptime_seconds))
        self.stats_completed_cycles_var.set(str(stats.completed_work_cycles))
        self.stats_breaks_started_var.set(str(stats.breaks_started))
        self.stats_breaks_skipped_var.set(str(stats.breaks_skipped))
        self.stats_total_work_var.set(self._duration_label(stats.total_work_seconds))
        self.stats_total_break_var.set(self._duration_label(stats.total_break_seconds))
        self.stats_state_var.set(self._state_text(stats.current_state))
        if stats.seconds_until_next_break is None:
            self.stats_next_break_var.set(self._next_break_text(self.controller.snapshot()))
        else:
            self.stats_next_break_var.set(self._clock_text(stats.seconds_until_next_break))

    def _apply_pending_settings_if_ready(self, snapshot: ControllerSnapshot) -> None:
        if self._pending_settings is None or snapshot.state is AppState.BREAKING:
            return

        settings = self._pending_settings
        self._pending_settings = None
        self.controller.update_config(
            work_interval_seconds=settings.work_interval_seconds,
            break_seconds=settings.break_seconds,
            idle_reset_seconds=settings.idle_reset_seconds,
            reset_current_cycle=True,
        )

    def _sync_break_dialog(self, snapshot: ControllerSnapshot) -> None:
        if snapshot.state is AppState.BREAKING:
            if self._break_dialog is None:
                self._break_dialog = BreakDialog(
                    self.root,
                    self.controller,
                    mode=self._settings.break_window_mode,
                )
                self._notify_for_break_if_enabled(snapshot)
            self._break_dialog.render(snapshot)
            return

        if self._break_dialog is not None:
            self._break_dialog.close()
            self._break_dialog = None

    def _notify_for_break_if_enabled(self, snapshot: ControllerSnapshot) -> None:
        if not self._settings.enable_system_notification:
            return
        if snapshot.break_started_at is None:
            return
        if self._last_notified_break_started_at == snapshot.break_started_at:
            return

        self._last_notified_break_started_at = snapshot.break_started_at
        try:
            self._notifier.notify_rest()
        except Exception:
            pass

    def _state_text(self, state: AppState) -> str:
        labels = {
            AppState.WAITING: "等待鼠标活动",
            AppState.WORKING: "工作计时中",
            AppState.BREAKING: "休息中",
            AppState.PAUSED: "已暂停",
        }
        return labels[state]

    def _status_note(self, state: AppState) -> str:
        notes = {
            AppState.WAITING: "移动、点击或滚动鼠标后开始计时",
            AppState.WORKING: "检测到你正在使用电脑",
            AppState.BREAKING: "看向远处，让眼睛放松一下",
            AppState.PAUSED: "提醒已暂停，继续后将重新等待鼠标活动",
        }
        return notes[state]

    def _countdown_text(self, snapshot: ControllerSnapshot) -> str:
        if snapshot.state is AppState.WORKING:
            return self._clock_text(snapshot.seconds_until_break)

        if snapshot.state is AppState.BREAKING:
            return self._clock_text(snapshot.break_seconds_remaining)

        return "--:--"

    def _next_break_text(self, snapshot: ControllerSnapshot) -> str:
        if snapshot.state is AppState.WORKING:
            return self._clock_text(snapshot.seconds_until_break)
        if snapshot.state is AppState.BREAKING:
            return "休息中"
        if snapshot.state is AppState.PAUSED:
            return "已暂停"
        return "等待开始"

    def _worked_time_text(self, snapshot: ControllerSnapshot) -> str:
        if snapshot.state is not AppState.WORKING or snapshot.active_since is None:
            return "0 秒"

        return self._duration_label(snapshot.now - snapshot.active_since)

    def _last_activity_text(self, snapshot: ControllerSnapshot) -> str:
        elapsed = snapshot.seconds_since_activity
        if elapsed is None:
            return "暂无"

        seconds = self._ceil_seconds(elapsed)
        if seconds < 60:
            return "{} 秒前".format(seconds)

        return "{} 分钟前".format(max(1, int(seconds // 60)))

    def _clock_text(self, seconds: Optional[float]) -> str:
        total_seconds = self._ceil_seconds(seconds)
        minutes = total_seconds // 60
        remainder = total_seconds % 60
        return "{:02d}:{:02d}".format(minutes, remainder)

    def _duration_label(self, seconds: float) -> str:
        total_seconds = self._ceil_seconds(seconds)
        if total_seconds < 60:
            return "{} 秒".format(total_seconds)

        minutes = total_seconds // 60
        if total_seconds % 60 == 0:
            return "{} 分钟".format(minutes)

        return "{} 分 {} 秒".format(minutes, total_seconds % 60)

    def _settings_duration(self, seconds: float) -> str:
        total_seconds = self._ceil_seconds(seconds)
        if total_seconds >= 60 and total_seconds % 60 == 0:
            return "{} 秒 / {} 分钟".format(total_seconds, total_seconds // 60)

        return "{} 秒".format(total_seconds)

    def _ceil_seconds(self, value: Optional[float]) -> int:
        if value is None:
            return 0

        return max(0, int(ceil(value)))

    def _font(
        self,
        size: int,
        weight: Optional[str] = None,
        family: str = FONT_FAMILY,
    ) -> ctk.CTkFont:
        if weight is None:
            return ctk.CTkFont(family=family, size=size)

        return ctk.CTkFont(family=family, size=size, weight=weight)

    def _clear_topmost(self) -> None:
        try:
            if self.root.winfo_exists():
                self.root.attributes("-topmost", False)
        except tk.TclError:
            pass
