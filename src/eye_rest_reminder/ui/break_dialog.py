"""Break reminder dialog."""

from __future__ import annotations

import tkinter as tk
from math import ceil

import customtkinter as ctk

from eye_rest_reminder.core.controller import ReminderController
from eye_rest_reminder.core.state import ControllerSnapshot


BG = "#F7F7F8"
SURFACE = "#FFFFFF"
BORDER = "#E5E7EB"
TEXT = "#111827"
MUTED = "#6B7280"
GREEN = "#10A37F"
GREEN_HOVER = "#0E8F70"
SECONDARY = "#F3F4F6"
SECONDARY_HOVER = "#E5E7EB"
FONT_FAMILY = "Microsoft YaHei UI"
FONT_FAMILY_FALLBACK = "Segoe UI"


class BreakDialog:
    def __init__(
        self,
        parent: ctk.CTk,
        controller: ReminderController,
        mode: str = "topmost",
    ) -> None:
        self.parent = parent
        self.controller = controller
        self.mode = mode
        self.window = ctk.CTkToplevel(parent)
        self.window.title("该休息眼睛了")
        self.window.geometry("460x320")
        self.window.resizable(False, False)
        self.window.configure(fg_color=BG)
        self.window.protocol("WM_DELETE_WINDOW", self.skip)
        self.window.bind("<Escape>", lambda _event: self.skip())

        self.countdown_var = tk.StringVar(value="00:20")

        self._build()
        self._apply_window_mode()
        self.window.update_idletasks()
        self._center_over_parent()
        self.window.focus_force()

    def render(self, snapshot: ControllerSnapshot) -> None:
        remaining = snapshot.break_seconds_remaining
        if remaining is None:
            return

        self.countdown_var.set(self._clock_text(remaining))

    def skip(self) -> None:
        self.controller.skip_break()

    def continue_break(self) -> None:
        self.controller.continue_break()

    def close(self) -> None:
        if self.window.winfo_exists():
            self.window.destroy()

    def _build(self) -> None:
        self.window.grid_columnconfigure(0, weight=1)
        self.window.grid_rowconfigure(0, weight=1)

        card = ctk.CTkFrame(
            self.window,
            fg_color=SURFACE,
            corner_radius=18,
            border_width=1,
            border_color=BORDER,
        )
        padding = 18 if self.mode != "fullscreen" else 80
        card.grid(row=0, column=0, sticky="nsew", padx=padding, pady=padding)
        card.grid_columnconfigure(0, weight=1)
        card.grid_rowconfigure(0, weight=1)
        card.grid_rowconfigure(1, weight=0)

        body = ctk.CTkFrame(card, fg_color="transparent", corner_radius=0)
        body.grid(row=0, column=0, sticky="nsew", padx=24, pady=(22, 8))
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(0, weight=1)
        body.grid_rowconfigure(4, weight=1)

        ctk.CTkLabel(
            body,
            text="该休息眼睛了",
            text_color=TEXT,
            font=ctk.CTkFont(family=FONT_FAMILY, size=24, weight="bold"),
        ).grid(row=1, column=0, pady=(0, 6), sticky="ew")

        ctk.CTkLabel(
            body,
            text="请看远处至少 20 秒",
            text_color=MUTED,
            font=ctk.CTkFont(family=FONT_FAMILY, size=15),
        ).grid(row=2, column=0, pady=(0, 16), sticky="ew")

        ctk.CTkLabel(
            body,
            textvariable=self.countdown_var,
            text_color=TEXT,
            font=ctk.CTkFont(
                family=FONT_FAMILY_FALLBACK,
                size=72 if self.mode == "fullscreen" else 54,
                weight="bold",
            ),
        ).grid(row=3, column=0, pady=(0, 0), sticky="ew")

        buttons = ctk.CTkFrame(card, fg_color="transparent")
        buttons.grid(row=1, column=0, sticky="ew", padx=24, pady=(0, 24))
        buttons.grid_columnconfigure(0, weight=1)
        buttons.grid_columnconfigure(1, weight=1)

        ctk.CTkButton(
            buttons,
            text="跳过本次",
            height=38,
            corner_radius=10,
            fg_color=SECONDARY,
            hover_color=SECONDARY_HOVER,
            text_color=TEXT,
            font=ctk.CTkFont(family=FONT_FAMILY, size=14),
            command=self.skip,
        ).grid(row=0, column=0, sticky="ew", padx=(0, 8))

        ctk.CTkButton(
            buttons,
            text="继续休息",
            height=38,
            corner_radius=10,
            fg_color=GREEN,
            hover_color=GREEN_HOVER,
            text_color="#FFFFFF",
            font=ctk.CTkFont(family=FONT_FAMILY, size=14),
            command=self.continue_break,
        ).grid(row=0, column=1, sticky="ew", padx=(8, 0))

    def _center_over_parent(self) -> None:
        if self.mode == "fullscreen":
            return

        width = self.window.winfo_width()
        height = self.window.winfo_height()
        parent_x = self.parent.winfo_rootx()
        parent_y = self.parent.winfo_rooty()
        parent_width = max(self.parent.winfo_width(), 860)
        parent_height = max(self.parent.winfo_height(), 620)
        x = parent_x + (parent_width - width) // 2
        y = parent_y + (parent_height - height) // 2
        self.window.geometry("+{}+{}".format(max(0, x), max(0, y)))

    def _apply_window_mode(self) -> None:
        if self.mode == "fullscreen":
            self.window.attributes("-fullscreen", True)
            self.window.attributes("-topmost", True)
            return

        if self.mode == "topmost":
            self.window.attributes("-topmost", True)
            self.window.lift()

    def _clock_text(self, seconds: float) -> str:
        total_seconds = max(0, int(ceil(seconds)))
        minutes = total_seconds // 60
        remainder = total_seconds % 60
        return "{:02d}:{:02d}".format(minutes, remainder)
