"""FocusFlow - Modern Desktop Pomodoro & Task Manager.
Designed with a tomato-red glassmorphic aesthetic (#FF5252) and rounded-xl geometry.
100% offline, local JSON persistence, native audio chimes, and deep focus analytics.
"""

import os
import sys
import time
import math
import tkinter as tk
import customtkinter as ctk
from datetime import datetime, date, timedelta
from typing import Optional, Dict, Any, List

from data_manager import DataManager
from notifier import Notifier
from ui_components import (
    CircularProgress, MinimalWeeklyChart, TagDistributionWidget, TaskCard,
    TargetProgressWidget, MonthlyHeatmapWidget,
    TOMATO_ACCENT, TOMATO_HOVER, TOMATO_LIGHT
)

# Tomato-Red Design Tokens
TOMATO_RED = "#FF5252"
TOMATO_ACCENT = TOMATO_RED
TOMATO_HOVER = "#E03E3E"
TOMATO_LIGHT = "#FF6B6B"
TOMATO_TINT_BG = ("#FFEAEA", "#24181A")
TOMATO_TINT_TEXT = ("#D32F2F", "#FFFFFF")

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class ToastBanner(ctk.CTkFrame):
    """Sleek floating in-app toast notification with smooth auto-dismissal."""

    def __init__(self, master, title: str, message: str, color: str = TOMATO_RED, duration_ms: int = 4500, **kwargs):
        super().__init__(master, fg_color=color, corner_radius=12, **kwargs)
        self.master = master

        lbl_t = ctk.CTkLabel(
            self,
            text=title,
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            text_color="#FFFFFF"
        )
        lbl_t.pack(anchor="w", padx=16, pady=(10, 2))

        lbl_m = ctk.CTkLabel(
            self,
            text=message,
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color="#F8FAFC",
            wraplength=360,
            justify="left"
        )
        lbl_m.pack(anchor="w", padx=16, pady=(0, 10))

        self.place(relx=0.96, rely=0.03, anchor="ne")
        self.lift()
        self.after(duration_ms, self.destroy)


class FocusFlowApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("FocusFlow - Pomodoro & Task Manager")
        self.minsize(960, 600)

        # Frameless Window Configuration
        self.overrideredirect(True)
        self.is_maximized = False

        # Hardcode default startup size to 1200x750 centered on screen
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        start_w = 1200
        start_h = 750
        start_x = max(0, (sw - start_w) // 2)
        start_y = max(0, (sh - start_h) // 2)
        self.geometry(f"{start_w}x{start_h}+{start_x}+{start_y}")
        self.prev_geom = f"{start_w}x{start_h}+{start_x}+{start_y}"

        # Re-attach to Windows Taskbar
        try:
            import ctypes
            self.update_idletasks()
            hwnd = ctypes.windll.user32.GetParent(self.winfo_id())
            ctypes.windll.user32.SetWindowLongW(hwnd, -20, 0x00040000)
        except Exception:
            pass

        # Initialize data layer
        self.data_manager = DataManager()
        self.settings = self.data_manager.get_settings()

        saved_theme = self.settings.get("theme", "dark")
        ctk.set_appearance_mode(saved_theme)

        # Auto-rollover uncompleted tasks from previous weekdays of current cycle
        self.data_manager.auto_rollover_tasks()

        # Hydrate session state from local persistence (data.json)
        session_state = self.data_manager.get_session_state()
        self.pomodoro_cycle_count = session_state.get("pomodoro_cycle_count", 1)
        active_id = session_state.get("active_task_id")

        # Timer state
        self.timer_mode = "focus"
        self.is_running = False
        self.time_remaining = self.settings.get("focus_duration_min", 25) * 60
        self.total_duration = self.time_remaining
        self.target_end_time: Optional[float] = None
        self.timer_job: Optional[str] = None
        self.active_task: Optional[Dict[str, Any]] = None

        # Build UI layout
        self._build_layout()

        # Startup Hydration: restore saved active task or pick top available task
        if active_id:
            self.active_task = self.data_manager.get_task_by_id(active_id)
        if not self.active_task:
            tasks = self.data_manager.get_tasks(include_completed=False)
            if tasks:
                self.active_task = tasks[0]
                self.data_manager.update_session_state(active_task_id=self.active_task.get("id"))

        self._update_active_task_banner()
        self._update_sidebar_stats()
        self._render_tasks_list()
        self.set_timer_mode("focus")
        self.show_tab("dashboard")

        # Global Hotkeys
        self.bind("<space>", self._on_space_pressed)
        self.bind_all("<Control-space>", self.open_brain_dump_modal)
        self.bind_all("<Control-Key-space>", self.open_brain_dump_modal)
        self.bind_all("<Alt-n>", self.open_brain_dump_modal)
        self.bind_all("<Alt-N>", self.open_brain_dump_modal)
        self.brain_dump_overlay: Optional[ctk.CTkFrame] = None
        self.editing_planner_task_id: Optional[str] = None

        # Handle window close
        self.protocol("WM_DELETE_WINDOW", self._on_closing)

    def _build_layout(self):
        # --- 32px Draggable Frameless App Chrome Header ---
        self.title_bar = ctk.CTkFrame(self, height=32, fg_color="#0D0F14", corner_radius=0)
        self.title_bar.pack(side="top", fill="x")
        self.title_bar.pack_propagate(False)

        # Left App Title Badge
        app_icon_lbl = ctk.CTkLabel(
            self.title_bar,
            text=" 🍅 FocusFlow",
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            text_color="#888888"
        )
        app_icon_lbl.pack(side="left", padx=10)

        # Right Window Action Buttons (Minimize, Maximize, Close)
        btn_close = ctk.CTkButton(
            self.title_bar,
            text="✕",
            width=46,
            height=32,
            font=ctk.CTkFont(family="Segoe UI", size=11),
            fg_color="transparent",
            hover_color="#E81123",
            text_color="#A3A3A3",
            corner_radius=0,
            command=self._on_closing
        )
        btn_close.pack(side="right")
        btn_close.bind("<Enter>", lambda e: btn_close.configure(text_color="#FFFFFF"))
        btn_close.bind("<Leave>", lambda e: btn_close.configure(text_color="#A3A3A3"))

        self.btn_max = ctk.CTkButton(
            self.title_bar,
            text="□",
            width=44,
            height=32,
            font=ctk.CTkFont(family="Segoe UI", size=12),
            fg_color="transparent",
            hover_color="#222632",
            text_color="#A3A3A3",
            corner_radius=0,
            command=self.toggle_maximize
        )
        self.btn_max.pack(side="right")
        self.btn_max.bind("<Enter>", lambda e: self.btn_max.configure(text_color="#FFFFFF"))
        self.btn_max.bind("<Leave>", lambda e: self.btn_max.configure(text_color="#A3A3A3"))

        btn_min = ctk.CTkButton(
            self.title_bar,
            text="─",
            width=44,
            height=32,
            font=ctk.CTkFont(family="Segoe UI", size=11),
            fg_color="transparent",
            hover_color="#222632",
            text_color="#A3A3A3",
            corner_radius=0,
            command=self.minimize_window
        )
        btn_min.pack(side="right")
        btn_min.bind("<Enter>", lambda e: btn_min.configure(text_color="#FFFFFF"))
        btn_min.bind("<Leave>", lambda e: btn_min.configure(text_color="#A3A3A3"))

        # Header drag & double-click maximize bindings
        for w in [self.title_bar, app_icon_lbl]:
            w.bind("<Button-1>", self.start_drag)
            w.bind("<B1-Motion>", self.do_drag)
            w.bind("<Double-Button-1>", lambda e: self.toggle_maximize())

        # --- Responsive Main Container (flex-1, h-screen, w-full equivalent) ---
        self.main_container = ctk.CTkFrame(self, fg_color="transparent", corner_radius=0)
        self.main_container.pack(side="top", fill="both", expand=True)
        self.main_container.grid_columnconfigure(0, weight=0)  # Sidebar fixed
        self.main_container.grid_columnconfigure(1, weight=1)  # Main content dynamically stretches
        self.main_container.grid_rowconfigure(0, weight=1)     # Full height stretch

        # --- Left Sidebar ---
        self.sidebar = ctk.CTkFrame(
            self.main_container,
            width=220,
            corner_radius=0,
            fg_color=("#F1F5F9", "#11141A"),
            border_width=1,
            border_color=("#E2E8F0", "#1E222A")
        )
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_rowconfigure(6, weight=1)

        # Brand Logo & Title
        brand_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        brand_frame.grid(row=0, column=0, padx=18, pady=(22, 18), sticky="w")

        brand_label = ctk.CTkLabel(
            brand_frame,
            text="🍅 FocusFlow",
            font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold"),
            text_color=("#0F172A", "#F8FAFC")
        )
        brand_label.pack(anchor="w")

        sub_brand = ctk.CTkLabel(
            brand_frame,
            text="DEEP FOCUS COMPANION",
            font=ctk.CTkFont(family="Segoe UI", size=9, weight="bold"),
            text_color=TOMATO_RED
        )
        sub_brand.pack(anchor="w", pady=(1, 0))

        # Nav Buttons
        self.nav_buttons: Dict[str, ctk.CTkButton] = {}
        nav_items = [
            ("dashboard", "⏱  Dashboard"),
            ("tasks", "📝  Tasks"),
            ("insights", "📊  Insights"),
            ("settings", "⚙  Settings"),
            ("brain_dump", "🧠  Brain Dump")
        ]

        for idx, (tab_id, label) in enumerate(nav_items, start=1):
            btn = ctk.CTkButton(
                self.sidebar,
                text=label,
                font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
                anchor="w",
                height=42,
                corner_radius=8,
                fg_color="transparent",
                text_color="#737373",
                hover_color="#1C2028",
                command=lambda tid=tab_id: self.show_tab(tid)
            )
            btn.grid(row=idx, column=0, padx=12, pady=3, sticky="ew")
            self.nav_buttons[tab_id] = btn

        # Sidebar Footer: Daily Streak Mini Card
        self.sidebar_streak_frame = ctk.CTkFrame(
            self.sidebar,
            fg_color=("#E2E8F0", "#191D24"),
            corner_radius=12,
            border_width=1,
            border_color=("#CBD5E1", "#252B36")
        )
        self.sidebar_streak_frame.grid(row=7, column=0, padx=12, pady=(0, 18), sticky="ew")

        self.streak_label = ctk.CTkLabel(
            self.sidebar_streak_frame,
            text="🔥 Streak: 0 days",
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            text_color=TOMATO_RED
        )
        self.streak_label.pack(padx=12, pady=(8, 2), anchor="w")

        self.today_pomo_label = ctk.CTkLabel(
            self.sidebar_streak_frame,
            text="🍅 Today: 0 sessions",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color=("#64748B", "#94A3B8")
        )
        self.today_pomo_label.pack(padx=12, pady=(0, 8), anchor="w")

        # --- Content Container (Two-Column Layout inside main_container) ---
        self.content_frame = ctk.CTkFrame(self.main_container, fg_color="transparent")
        self.content_frame.grid(row=0, column=1, sticky="nsew", padx=20, pady=18)
        self.content_frame.grid_columnconfigure(0, weight=6)  # Task Hub (~60% width)
        self.content_frame.grid_columnconfigure(1, weight=4, minsize=400)  # Focus Zone (~40% width)
        self.content_frame.grid_rowconfigure(0, weight=1)

        # Left Panel: Task Hub / Focus Queue (~60% width) - Strictly Minimalist Dark Mode
        self.task_hub_panel = ctk.CTkFrame(
            self.content_frame,
            fg_color="#121212",  # Solid deep charcoal
            corner_radius=16,
            border_width=0       # Removed temporary blue border
        )
        self.task_hub_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 10))

        # Stark white, clean header at top
        header_frame = ctk.CTkFrame(self.task_hub_panel, fg_color="transparent")
        header_frame.pack(fill="x", padx=24, pady=(16, 8))

        self.task_hub_title = ctk.CTkLabel(
            header_frame,
            text="Focus Queue",
            font=ctk.CTkFont(family="Segoe UI", size=22, weight="bold"),
            text_color="#FFFFFF"
        )
        self.task_hub_title.pack(side="left")

        self.task_counter_label = ctk.CTkLabel(
            header_frame,
            text="",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color="#737373"
        )
        self.task_counter_label.pack(side="right")

        # Compact Mini-Form Card for adding tasks (shrink-wrapped, tight padding)
        self.input_card = ctk.CTkFrame(
            self.task_hub_panel,
            fg_color="#181818",
            corner_radius=8,
            border_width=1,
            border_color="#242424"
        )
        self.input_card.pack(fill="x", padx=24, pady=(0, 8))

        # Top: Standard Single-Line Text Input (tight 28px height, compact py)
        self.task_entry = ctk.CTkEntry(
            self.input_card,
            placeholder_text="What are you working on?...",
            placeholder_text_color="#666666",
            text_color="#FFFFFF",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            height=28,
            fg_color="transparent",
            border_width=0
        )
        self.task_entry.pack(fill="x", padx=10, pady=(6, 2))
        self.task_entry.bind("<FocusIn>", lambda e: self.input_card.configure(border_color="#404040"))
        self.task_entry.bind("<FocusOut>", lambda e: self.input_card.configure(border_color="#242424"))
        self.task_entry.bind("<Return>", lambda e: self._handle_add_task())

        # Single compact bottom control row directly below the text input
        available_tags = self.data_manager.get_available_tags()
        self.selected_queue_tags = [available_tags[0]] if available_tags else ["#Firmware"]

        bottom_row = ctk.CTkFrame(self.input_card, fg_color="transparent")
        bottom_row.pack(fill="x", padx=10, pady=(2, 6))

        # Tag Selector Dropdown
        self.tag_selector = ctk.CTkOptionMenu(
            bottom_row,
            values=available_tags if available_tags else ["#General"],
            width=80,
            height=24,
            font=ctk.CTkFont(family="Segoe UI", size=10),
            fg_color="#242424",
            button_color="#2E2E2E",
            button_hover_color="#383838",
            text_color="#A3A3A3",
            corner_radius=5,
            command=self._on_queue_tag_dropdown_selected
        )
        self.tag_selector.set("+ Tag")
        self.tag_selector.pack(side="left", padx=(0, 6))

        # Removable Selected Tag Pills inline beside dropdown
        self.queue_tags_pill_frame = ctk.CTkFrame(bottom_row, fg_color="transparent")
        self.queue_tags_pill_frame.pack(side="left", fill="x", expand=True)
        self._render_queue_selected_tag_pills()

        # Add CTA Button (Far Right)
        self.btn_add_task = ctk.CTkButton(
            bottom_row,
            text="+ Add",
            width=58,
            height=24,
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            fg_color=TOMATO_ACCENT,
            hover_color=TOMATO_HOVER,
            corner_radius=5,
            command=self._handle_add_task
        )
        self.btn_add_task.pack(side="right")

        # Number Stepper for Estimated Pomodoros (Right beside Add button)
        self.current_est_pomo = 1
        stepper_frame = ctk.CTkFrame(bottom_row, fg_color="#242424", corner_radius=5, height=24)
        stepper_frame.pack(side="right", padx=(0, 6))

        self.btn_minus_pomo = ctk.CTkButton(
            stepper_frame,
            text="−",
            width=18,
            height=22,
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            fg_color="transparent",
            hover_color="#333333",
            text_color="#A3A3A3",
            corner_radius=3,
            command=self._decrement_est_pomo
        )
        self.btn_minus_pomo.pack(side="left", padx=(1, 0))

        self.est_pomo_label = ctk.CTkLabel(
            stepper_frame,
            text="1 🍅",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            text_color="#FFFFFF",
            width=32
        )
        self.est_pomo_label.pack(side="left", padx=1)

        self.btn_plus_pomo = ctk.CTkButton(
            stepper_frame,
            text="+",
            width=18,
            height=22,
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            fg_color="transparent",
            hover_color="#333333",
            text_color="#A3A3A3",
            corner_radius=3,
            command=self._increment_est_pomo
        )
        self.btn_plus_pomo.pack(side="left", padx=(0, 1))

        # Scrollable list of minimalist Task Cards with custom thin 4px scrollbar
        self.task_scroll = ctk.CTkScrollableFrame(
            self.task_hub_panel,
            fg_color="transparent",
            scrollbar_fg_color="transparent",
            scrollbar_button_color="#333333",
            scrollbar_button_hover_color="#444444"
        )
        self.task_scroll.pack(fill="both", expand=True, padx=20, pady=(0, 16))
        try:
            self.task_scroll._scrollbar.configure(width=4)
        except Exception:
            pass

        # Right Panel: Focus Zone (~40% width / 390px) - Strictly Minimalist Dark Mode
        self.focus_zone_panel = ctk.CTkFrame(
            self.content_frame,
            width=390,
            fg_color="#121212",  # Solid deep charcoal / near-black
            corner_radius=16,
            border_width=0       # Zero visible borders
        )
        self.focus_zone_panel.grid(row=0, column=1, sticky="nsew", padx=(10, 0))

        # Mode Segmented Toggle (Above the timer ring) - Flat minimalist
        self.mode_selector = ctk.CTkSegmentedButton(
            self.focus_zone_panel,
            values=["Focus", "Short Break", "Long Break"],
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            selected_color="#262626",
            selected_hover_color="#333333",
            unselected_color="#181818",
            unselected_hover_color="#202020",
            text_color="#A3A3A3",
            corner_radius=8,
            command=self._on_mode_segment_changed
        )
        self.mode_selector.set("Focus")
        self.mode_selector.pack(pady=(22, 8), padx=24)

        # Duration Quick-Preset Pills (25m for DSA / 50m for Work)
        self.preset_frame = ctk.CTkFrame(self.focus_zone_panel, fg_color="transparent")
        self.preset_frame.pack(pady=(0, 8))

        self.btn_preset_25 = ctk.CTkButton(
            self.preset_frame,
            text="25m (DSA)",
            width=86,
            height=24,
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            fg_color="#181818",
            hover_color="#262626",
            text_color="#737373",
            corner_radius=12,
            border_width=1,
            border_color="#262626",
            command=lambda: self._set_focus_preset(25)
        )
        self.btn_preset_25.pack(side="left", padx=4)

        self.btn_preset_50 = ctk.CTkButton(
            self.preset_frame,
            text="50m (Work)",
            width=86,
            height=24,
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            fg_color="#262626",
            hover_color="#333333",
            text_color="#FFFFFF",
            corner_radius=12,
            border_width=1,
            border_color=TOMATO_ACCENT,
            command=lambda: self._set_focus_preset(50)
        )
        self.btn_preset_50.pack(side="left", padx=4)

        # Active Task indicator - borderless, minimal
        self.active_task_banner = ctk.CTkFrame(
            self.focus_zone_panel,
            fg_color="transparent"
        )
        self.active_task_banner.pack(fill="x", padx=28, pady=(0, 4))

        self.active_task_text = ctk.CTkLabel(
            self.active_task_banner,
            text="🎯 General Focus (No task selected)",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color="#737373"
        )
        self.active_task_text.pack(anchor="center")

        # Centered Circular Pomodoro Timer (Thin crisp line, pure white timer)
        self.circle_timer = CircularProgress(self.focus_zone_panel, size=280, thickness=6)
        self.circle_timer.pack(pady=(4, 6))

        # Session Dots indicator below timer
        self.cycle_dots_label = ctk.CTkLabel(
            self.focus_zone_panel,
            text="● ○ ○ ○",
            font=ctk.CTkFont(family="Segoe UI", size=14),
            text_color="#E05656"
        )
        self.cycle_dots_label.pack(pady=(0, 16))

        # Flat Minimalist Playback Controls with scale-up & color hover transitions
        controls_frame = ctk.CTkFrame(self.focus_zone_panel, fg_color="transparent")
        controls_frame.pack(pady=(0, 24))

        # Reset Flat Icon Symbol (Left)
        self.btn_reset = ctk.CTkButton(
            controls_frame,
            text="↺",
            width=48,
            height=48,
            font=ctk.CTkFont(family="Segoe UI", size=20),
            fg_color="transparent",
            hover_color="#1A1A1A",
            text_color="#A3A3A3",
            border_width=0,
            corner_radius=24,
            command=self.reset_timer
        )
        self.btn_reset.pack(side="left", padx=14)
        def _reset_enter(e):
            self.btn_reset.configure(text_color="#FFFFFF", font=ctk.CTkFont(family="Segoe UI", size=23, weight="bold"))
        def _reset_leave(e):
            self.btn_reset.configure(text_color="#A3A3A3", font=ctk.CTkFont(family="Segoe UI", size=20))
        self.btn_reset.bind("<Enter>", _reset_enter)
        self.btn_reset.bind("<Leave>", _reset_leave)

        # Large Clean Play/Pause Flat Icon Symbol (Center)
        self.btn_start = ctk.CTkButton(
            controls_frame,
            text="▶",
            width=58,
            height=58,
            font=ctk.CTkFont(family="Segoe UI", size=26, weight="bold"),
            fg_color="transparent",
            hover_color="#1A1A1A",
            text_color="#A3A3A3",
            border_width=0,
            corner_radius=29,
            command=self.toggle_timer
        )
        self.btn_start.pack(side="left", padx=14)
        def _start_enter(e):
            self.btn_start.configure(text_color="#FFFFFF", font=ctk.CTkFont(family="Segoe UI", size=30, weight="bold"))
        def _start_leave(e):
            tc = "#FFFFFF" if self.is_running else "#A3A3A3"
            self.btn_start.configure(text_color=tc, font=ctk.CTkFont(family="Segoe UI", size=26, weight="bold"))
        self.btn_start.bind("<Enter>", _start_enter)
        self.btn_start.bind("<Leave>", _start_leave)

        # Skip Flat Icon Symbol (Right)
        self.btn_skip = ctk.CTkButton(
            controls_frame,
            text="⏭",
            width=48,
            height=48,
            font=ctk.CTkFont(family="Segoe UI", size=17),
            fg_color="transparent",
            hover_color="#1A1A1A",
            text_color="#A3A3A3",
            border_width=0,
            corner_radius=24,
            command=self.skip_timer
        )
        self.btn_skip.pack(side="left", padx=14)
        def _skip_enter(e):
            self.btn_skip.configure(text_color="#FFFFFF", font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold"))
        def _skip_leave(e):
            self.btn_skip.configure(text_color="#A3A3A3", font=ctk.CTkFont(family="Segoe UI", size=17))
        self.btn_skip.bind("<Enter>", _skip_enter)
        self.btn_skip.bind("<Leave>", _skip_leave)

        self._update_sidebar_stats()

    def start_drag(self, event):
        self._drag_start_x = event.x
        self._drag_start_y = event.y

    def do_drag(self, event):
        deltax = event.x - self._drag_start_x
        deltay = event.y - self._drag_start_y
        x = self.winfo_x() + deltax
        y = self.winfo_y() + deltay
        self.geometry(f"+{x}+{y}")

    def minimize_window(self):
        try:
            import ctypes
            hwnd = ctypes.windll.user32.GetParent(self.winfo_id())
            ctypes.windll.user32.ShowWindow(hwnd, 6)
        except Exception:
            self.withdraw()
            self.overrideredirect(False)
            self.iconify()

    def toggle_maximize(self):
        if not getattr(self, "is_maximized", False):
            self.prev_geom = self.geometry()
            sw = self.winfo_screenwidth()
            sh = self.winfo_screenheight() - 44
            self.geometry(f"{sw}x{sh}+0+0")
            self.is_maximized = True
            if hasattr(self, "btn_max"):
                self.btn_max.configure(text="❐")
        else:
            self.geometry(self.prev_geom)
            self.is_maximized = False
            if hasattr(self, "btn_max"):
                self.btn_max.configure(text="□")

    # =========================================================================
    # GLOBAL 'BRAIN DUMP' MODAL (Quick-Capture Hotkey Feature)
    # =========================================================================
    def open_brain_dump_modal(self, event=None):
        if getattr(self, "brain_dump_overlay", None):
            if hasattr(self, "brain_dump_entry"):
                self.brain_dump_entry.focus_set()
            return

        # 1. Centered, glassmorphic dark modal overlay over the entire app (bg-black/80 backdrop-blur-sm)
        self.brain_dump_overlay = ctk.CTkFrame(
            self,
            fg_color="#0A0C10",
            corner_radius=0
        )
        self.brain_dump_overlay.place(relx=0, rely=0, relwidth=1, relheight=1)
        self.brain_dump_overlay.lift()

        # Center Dialog Card
        card = ctk.CTkFrame(
            self.brain_dump_overlay,
            width=580,
            height=165,
            fg_color="#141414",
            corner_radius=12,
            border_width=1,
            border_color="#2A2A2A"
        )
        card.place(relx=0.5, rely=0.42, anchor="center")
        card.pack_propagate(False)

        # Header row
        head_row = ctk.CTkFrame(card, fg_color="transparent")
        head_row.pack(fill="x", padx=20, pady=(16, 8))

        ctk.CTkLabel(
            head_row,
            text="🧠  BRAIN DUMP",
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            text_color=TOMATO_ACCENT
        ).pack(side="left")

        ctk.CTkLabel(
            head_row,
            text="Esc to cancel  •  Enter to save to Backlog",
            font=ctk.CTkFont(family="Segoe UI", size=10),
            text_color="#666666"
        ).pack(side="right")

        # Large auto-focused text input field
        self.brain_dump_entry = ctk.CTkEntry(
            card,
            placeholder_text="Brain dump... (Press Enter to save)",
            placeholder_text_color="#666666",
            text_color="#FFFFFF",
            font=ctk.CTkFont(family="Segoe UI", size=13),
            fg_color="#1E1E1E",
            border_width=1,
            border_color="#333333",
            height=44,
            corner_radius=8
        )
        self.brain_dump_entry.pack(fill="x", padx=20, pady=(4, 16))

        # Focus highlight
        self.brain_dump_entry.bind("<FocusIn>", lambda e: self.brain_dump_entry.configure(border_color=TOMATO_ACCENT))
        self.brain_dump_entry.bind("<FocusOut>", lambda e: self.brain_dump_entry.configure(border_color="#333333"))

        # Key bindings
        self.brain_dump_entry.bind("<Return>", lambda e: self._save_brain_dump())
        self.brain_dump_entry.bind("<Escape>", lambda e: self._close_brain_dump())
        self.brain_dump_overlay.bind("<Escape>", lambda e: self._close_brain_dump())
        self.brain_dump_overlay.bind("<Button-1>", lambda e: self._on_overlay_clicked(e, card))

        def _safe_focus():
            try:
                if getattr(self, "brain_dump_overlay", None) and hasattr(self, "brain_dump_entry"):
                    if self.brain_dump_entry.winfo_exists():
                        self.brain_dump_entry.focus_set()
            except Exception:
                pass

        self._brain_focus_job = self.after(50, _safe_focus)

    def _on_overlay_clicked(self, event, card):
        try:
            cx = card.winfo_rootx()
            cy = card.winfo_rooty()
            cw = card.winfo_width()
            ch = card.winfo_height()
            if not (cx <= event.x_root <= cx + cw and cy <= event.y_root <= cy + ch):
                self._close_brain_dump()
        except Exception:
            pass

    def _save_brain_dump(self):
        if not hasattr(self, "brain_dump_entry"):
            return
        thought = self.brain_dump_entry.get().strip()
        if not thought:
            self._close_brain_dump()
            return

        # Push thought into the dedicated brainDumps array, NOT the task backlog!
        self.data_manager.add_brain_dump(thought)

        # Auto-dismiss modal immediately
        self._close_brain_dump()

        # Update brain dump view if visible
        if hasattr(self, "brain_dump_view"):
            self._render_brain_dump_view()

        ToastBanner(
            self,
            title="🧠 Thought Captured",
            message=f"Saved to Brain Dump: '{thought[:35]}'",
            color=TOMATO_ACCENT,
            duration_ms=2500
        )

    def _close_brain_dump(self):
        if hasattr(self, "_brain_focus_job") and self._brain_focus_job:
            try:
                self.after_cancel(self._brain_focus_job)
            except Exception:
                pass
            self._brain_focus_job = None

        if getattr(self, "brain_dump_overlay", None):
            try:
                self.brain_dump_overlay.destroy()
            except Exception:
                pass
            self.brain_dump_overlay = None

    def show_tab(self, tab_id: str):
        for tid, btn in self.nav_buttons.items():
            if tid == tab_id:
                btn.configure(
                    fg_color="#1E222A",
                    text_color="#FFFFFF"
                )
            else:
                btn.configure(
                    fg_color="transparent",
                    text_color="#737373"
                )

        # View Routing: toggle between Focus Dashboard, Weekly Planner, Bento-Box Insights, Settings, and Brain Dump
        if hasattr(self, "content_frame"):
            self.content_frame.grid_forget()
        if hasattr(self, "planner_view"):
            self.planner_view.grid_forget()
        if hasattr(self, "insights_view"):
            self.insights_view.grid_forget()
        if hasattr(self, "settings_view"):
            self.settings_view.grid_forget()
        if hasattr(self, "brain_dump_view"):
            self.brain_dump_view.grid_forget()

        if tab_id == "dashboard":
            if not self.is_running:
                self.set_timer_mode(self.timer_mode)
            self.content_frame.grid(row=0, column=1, sticky="nsew", padx=20, pady=18)
        elif tab_id == "tasks":
            if not hasattr(self, "planner_view"):
                self.planner_view = self._build_planner_view()
            else:
                self._render_planner_view()
            self.planner_view.grid(row=0, column=1, sticky="nsew", padx=20, pady=18)
        elif tab_id == "insights":
            if not hasattr(self, "insights_view"):
                self.insights_view = self._build_insights_view()
            else:
                self._refresh_insights_data()
            self.insights_view.grid(row=0, column=1, sticky="nsew", padx=20, pady=18)
        elif tab_id == "settings":
            if not hasattr(self, "settings_view"):
                self.settings_view = self._build_settings_view()
            self.settings_view.grid(row=0, column=1, sticky="nsew", padx=20, pady=18)
        elif tab_id == "brain_dump":
            if not hasattr(self, "brain_dump_view"):
                self.brain_dump_view = self._build_brain_dump_view()
            else:
                self._render_brain_dump_view()
            self.brain_dump_view.grid(row=0, column=1, sticky="nsew", padx=20, pady=18)

        self._update_sidebar_stats()

    def _set_focus_preset(self, mins: int):
        if self.is_running:
            ToastBanner(
                self,
                title="Timer Running",
                message="Pause or reset the timer before switching duration presets.",
                color="#854D0E",
                duration_ms=2500
            )
            return

        # Update setting safely in local storage
        self.data_manager.update_settings(focus_duration_min=mins)
        self.settings = self.data_manager.get_settings()
        self.timer_mode = "focus"
        if hasattr(self, "mode_selector"):
            self.mode_selector.set("Focus")

        self.time_remaining = mins * 60
        self.total_duration = self.time_remaining
        if hasattr(self, "btn_start"):
            self.btn_start.configure(text="▶", text_color="#A3A3A3")

        self._update_timer_display()
        self._update_preset_buttons()

        label = "DSA / LeetCode" if mins == 25 else "Deep Work"
        ToastBanner(
            self,
            title="⏱ Preset Switched",
            message=f"Focus duration set to {mins} min ({label}).",
            color=TOMATO_ACCENT,
            duration_ms=2000
        )

    def _update_preset_buttons(self):
        if not hasattr(self, "btn_preset_25") or not hasattr(self, "btn_preset_50"):
            return
        curr_mins = self.settings.get("focus_duration_min", 25)

        if curr_mins == 25:
            self.btn_preset_25.configure(
                fg_color="#262626",
                text_color="#FFFFFF",
                border_color=TOMATO_ACCENT
            )
            self.btn_preset_50.configure(
                fg_color="#181818",
                text_color="#737373",
                border_color="#262626"
            )
        elif curr_mins == 50:
            self.btn_preset_50.configure(
                fg_color="#262626",
                text_color="#FFFFFF",
                border_color=TOMATO_ACCENT
            )
            self.btn_preset_25.configure(
                fg_color="#181818",
                text_color="#737373",
                border_color="#262626"
            )
        else:
            self.btn_preset_25.configure(
                fg_color="#181818",
                text_color="#737373",
                border_color="#262626"
            )
            self.btn_preset_50.configure(
                fg_color="#181818",
                text_color="#737373",
                border_color="#262626"
            )

    def _on_mode_segment_changed(self, value: str):
        if value == "Focus":
            self.set_timer_mode("focus")
        elif value == "Short Break":
            self.set_timer_mode("short_break")
        elif value == "Long Break":
            self.set_timer_mode("long_break")

    def set_timer_mode(self, mode: str):
        self.is_running = False
        if self.timer_job:
            self.after_cancel(self.timer_job)
            self.timer_job = None
        self.target_end_time = None

        self.settings = self.data_manager.get_settings()
        self.timer_mode = mode

        # Keep mode segmented toggle in sync
        if hasattr(self, "mode_selector"):
            mode_labels = {
                "focus": "Focus",
                "short_break": "Short Break",
                "long_break": "Long Break"
            }
            if mode in mode_labels:
                self.mode_selector.set(mode_labels[mode])

        mins = {
            "focus": self.settings.get("focus_duration_min", 25),
            "short_break": self.settings.get("short_break_min", 5),
            "long_break": self.settings.get("long_break_min", 15)
        }[mode]

        self.time_remaining = mins * 60
        self.total_duration = self.time_remaining
        if hasattr(self, "btn_start"):
            self.btn_start.configure(text="▶", text_color="#A3A3A3")
        self._update_timer_display()
        self._update_preset_buttons()

    def _get_mode_color(self) -> str:
        if self.timer_mode == "focus":
            return "#FF5252"
        elif self.timer_mode == "short_break":
            return "#10B981"
        else:
            return "#8B5CF6"

    def _update_timer_display(self, continuous_progress: Optional[float] = None, time_str: Optional[str] = None):
        if not hasattr(self, "circle_timer"):
            return

        if time_str is None:
            mins = self.time_remaining // 60
            secs = self.time_remaining % 60
            time_str = f"{mins:02d}:{secs:02d}"

        if continuous_progress is None:
            progress = (self.time_remaining / self.total_duration) if self.total_duration > 0 else 0.0
        else:
            progress = continuous_progress

        mode_titles = {
            "focus": "FOCUS",
            "short_break": "SHORT BREAK",
            "long_break": "LONG BREAK"
        }
        interval = self.settings.get("long_break_interval", 4)
        cycle_str = f"Session {self.pomodoro_cycle_count} of {interval}"

        # Dynamic Session Dots: Fill next dot with red accent as sessions complete
        completed_sessions = (self.pomodoro_cycle_count - 1) % interval
        dots = []
        for i in range(interval):
            if i < completed_sessions:
                dots.append("●")  # Finished session (red filled dot)
            elif i == completed_sessions and self.is_running and self.timer_mode == "focus":
                dots.append("●")  # Active in-progress focus session (red filled dot)
            else:
                dots.append("○")  # Empty dot

        if hasattr(self, "cycle_dots_label"):
            self.cycle_dots_label.configure(
                text=" ".join(dots),
                text_color="#FF5252"
            )

        self.circle_timer.set_appearance(
            progress=progress,
            time_str=time_str,
            mode_str=mode_titles[self.timer_mode],
            cycle_str=cycle_str,
            color=self._get_mode_color()
        )

        state_icon = "▶" if not self.is_running else "❚❚"
        self.title(f"{state_icon} {time_str} - FocusFlow")

    def _on_space_pressed(self, event):
        if isinstance(self.focus_get(), (ctk.CTkEntry, tk.Entry)):
            return
        self.toggle_timer()

    def toggle_timer(self):
        if self.is_running:
            # Pause state
            self.is_running = False
            if self.timer_job:
                self.after_cancel(self.timer_job)
                self.timer_job = None
            if hasattr(self, "btn_start"):
                self.btn_start.configure(text="▶", text_color="#A3A3A3")
            Notifier.play_sound_async("click", self.settings.get("sound_enabled", True))
            self._update_timer_display()
        else:
            # Play / Running state
            self.is_running = True
            self.target_end_time = time.time() + self.time_remaining
            if hasattr(self, "btn_start"):
                self.btn_start.configure(text="❚❚", text_color="#FFFFFF")
            Notifier.play_sound_async("click", self.settings.get("sound_enabled", True))
            self._timer_tick()

    def _timer_tick(self):
        if not self.is_running or not self.target_end_time:
            return

        now = time.time()
        remaining_seconds = max(0.0, self.target_end_time - now)
        self.time_remaining = int(math.ceil(remaining_seconds))

        # Percentage of time remaining: timeRemaining / totalSessionTime
        progress = (remaining_seconds / self.total_duration) if self.total_duration > 0 else 0.0

        mins = self.time_remaining // 60
        secs = self.time_remaining % 60
        time_str = f"{mins:02d}:{secs:02d}"

        self._update_timer_display(continuous_progress=progress, time_str=time_str)

        if remaining_seconds <= 0.0:
            self._timer_completed()
        else:
            # Smooth 50ms sub-second animation loop
            self.timer_job = self.after(50, self._timer_tick)

    def reset_timer(self):
        self.set_timer_mode(self.timer_mode)

    def skip_timer(self):
        self._advance_session(completed=False)

    def _timer_completed(self):
        self.is_running = False
        self.time_remaining = 0
        if self.timer_job:
            self.after_cancel(self.timer_job)
            self.timer_job = None
        self.target_end_time = None

        sound_enabled = self.settings.get("sound_enabled", True)
        notif_enabled = self.settings.get("notifications_enabled", True)

        # Use the actual configured duration of the completed session
        session_dur_min = max(1, self.total_duration // 60)

        if self.timer_mode == "focus":
            task_id = self.active_task.get("id") if self.active_task else None
            task_title = self.active_task.get("title") if self.active_task else "General Focus"

            # Record focus session and increment task completed pomodoro count
            self.data_manager.record_session("focus", session_dur_min, task_id, task_title)
            if task_id:
                self.active_task = self.data_manager.get_task_by_id(task_id)
            self._update_active_task_banner()
            self._render_tasks_list()

            # Trigger subtle notification chime
            Notifier.play_sound_async("focus_complete", sound_enabled)

            # Trigger system notification: "Focus session complete Time for a break."
            if notif_enabled:
                ToastBanner(
                    self,
                    title="Focus session complete",
                    message="Time for a break.",
                    color=TOMATO_RED
                )
        else:
            self.data_manager.record_session(self.timer_mode, session_dur_min)
            Notifier.play_sound_async("break_complete", sound_enabled)

            if notif_enabled:
                ToastBanner(
                    self,
                    title="Break complete",
                    message="Ready to start your next focus session?",
                    color="#059669"
                )

        try:
            self.deiconify()
            self.lift()
        except Exception:
            pass

        self._advance_session(completed=True)
        self._update_sidebar_stats()

    def _advance_session(self, completed: bool = True):
        self.settings = self.data_manager.get_settings()
        interval = self.settings.get("long_break_interval", 4)
        if self.timer_mode == "focus":
            if self.pomodoro_cycle_count >= interval:
                self.pomodoro_cycle_count = 1
                self.data_manager.update_session_state(pomodoro_cycle_count=1)
                self.set_timer_mode("long_break")
            else:
                self.pomodoro_cycle_count += 1
                self.data_manager.update_session_state(pomodoro_cycle_count=self.pomodoro_cycle_count)
                self.set_timer_mode("short_break")
        else:
            self.set_timer_mode("focus")

    def _increment_est_pomo(self):
        if self.current_est_pomo < 10:
            self.current_est_pomo += 1
            if hasattr(self, "est_pomo_label"):
                self.est_pomo_label.configure(text=f"{self.current_est_pomo} 🍅")

    def _decrement_est_pomo(self):
        if self.current_est_pomo > 1:
            self.current_est_pomo -= 1
            if hasattr(self, "est_pomo_label"):
                self.est_pomo_label.configure(text=f"{self.current_est_pomo} 🍅")

    def _render_queue_selected_tag_pills(self):
        if not hasattr(self, "queue_tags_pill_frame"):
            return
        for child in self.queue_tags_pill_frame.winfo_children():
            child.destroy()

        for tag in getattr(self, "selected_queue_tags", []):
            pill = ctk.CTkFrame(self.queue_tags_pill_frame, fg_color="#222222", corner_radius=4, height=20)
            pill.pack(side="left", padx=(0, 4), pady=2)

            lbl = ctk.CTkLabel(pill, text=tag, font=ctk.CTkFont(family="Segoe UI", size=9), text_color="#FFFFFF")
            lbl.pack(side="left", padx=(6, 2))

            del_x = ctk.CTkButton(
                pill,
                text="✕",
                width=16,
                height=16,
                font=ctk.CTkFont(family="Segoe UI", size=8),
                fg_color="transparent",
                hover_color="#2D1113",
                text_color="#737373",
                corner_radius=2,
                command=lambda t=tag: self._remove_queue_selected_tag(t)
            )
            del_x.pack(side="left", padx=(0, 4))
            del_x.bind("<Enter>", lambda e, b=del_x: b.configure(text_color="#EF4444"))
            del_x.bind("<Leave>", lambda e, b=del_x: b.configure(text_color="#737373"))

    def _render_tag_targets_settings(self):
        if not hasattr(self, "tag_targets_container"):
            return

        for child in self.tag_targets_container.winfo_children():
            child.destroy()

        current_tags = self.data_manager.get_available_tags()
        targets = self.data_manager.get_tag_targets()

        if not current_tags:
            lbl = ctk.CTkLabel(
                self.tag_targets_container,
                text="No tags available. Add a tag above to set goals.",
                font=ctk.CTkFont(family="Segoe UI", size=11),
                text_color="#555555"
            )
            lbl.pack(anchor="w", pady=4)
            return

        for tag in current_tags:
            row = ctk.CTkFrame(self.tag_targets_container, fg_color="#181818", corner_radius=6, height=36)
            row.pack(fill="x", pady=3)

            lbl = ctk.CTkLabel(
                row,
                text=tag,
                font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
                text_color="#FFFFFF"
            )
            lbl.pack(side="left", padx=12, pady=6)

            tgt_val = int(targets.get(tag, 0))

            stepper = ctk.CTkFrame(row, fg_color="#222222", corner_radius=5, height=26)
            stepper.pack(side="right", padx=10, pady=5)

            val_lbl = ctk.CTkLabel(
                stepper,
                text=f"{tgt_val} hrs" if tgt_val > 0 else "None",
                font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
                text_color=TOMATO_ACCENT if tgt_val > 0 else "#737373",
                width=52
            )

            def _decr(t=tag, vl=val_lbl):
                curr = int(self.data_manager.get_tag_targets().get(t, 0))
                if curr > 0:
                    new_v = max(0, curr - 5 if curr > 5 else 0)
                    self.data_manager.update_tag_target(t, new_v)
                    vl.configure(
                        text=f"{new_v} hrs" if new_v > 0 else "None",
                        text_color=TOMATO_ACCENT if new_v > 0 else "#737373"
                    )

            def _incr(t=tag, vl=val_lbl):
                curr = int(self.data_manager.get_tag_targets().get(t, 0))
                new_v = min(200, curr + 5 if curr >= 5 else 5)
                self.data_manager.update_tag_target(t, new_v)
                vl.configure(
                    text=f"{new_v} hrs",
                    text_color=TOMATO_ACCENT
                )

            btn_m = ctk.CTkButton(
                stepper, text="−", width=20, height=22,
                font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
                fg_color="transparent", hover_color="#2E2E2E", text_color="#A3A3A3",
                command=_decr
            )
            btn_m.pack(side="left", padx=(2, 0))

            val_lbl.pack(side="left", padx=2)

            btn_p = ctk.CTkButton(
                stepper, text="+", width=20, height=22,
                font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
                fg_color="transparent", hover_color="#2E2E2E", text_color="#A3A3A3",
                command=_incr
            )
            btn_p.pack(side="left", padx=(0, 2))


    def _on_queue_tag_dropdown_selected(self, tag_choice: str):
        if not hasattr(self, "selected_queue_tags"):
            self.selected_queue_tags = []
        if tag_choice and tag_choice != "+ Tag" and tag_choice not in self.selected_queue_tags:
            self.selected_queue_tags.append(tag_choice)
            self._render_queue_selected_tag_pills()
        if hasattr(self, "tag_selector"):
            self.tag_selector.set("+ Tag")

    def _remove_queue_selected_tag(self, tag_to_remove: str):
        if hasattr(self, "selected_queue_tags") and tag_to_remove in self.selected_queue_tags:
            self.selected_queue_tags.remove(tag_to_remove)
            self._render_queue_selected_tag_pills()

    def _handle_add_task(self):
        title = self.task_entry.get().strip()
        if not title:
            return

        tags = list(self.selected_queue_tags) if getattr(self, "selected_queue_tags", None) else ["#Firmware"]
        est_pomo = getattr(self, "current_est_pomo", 1)

        from data_manager import WEEKDAY_NAMES
        today_weekday = WEEKDAY_NAMES[datetime.now().weekday()]

        new_task = self.data_manager.add_task(
            title=title,
            category=tags[0].lstrip("#"),
            tags=tags,
            target_pomodoros=est_pomo,
            prepend=True,
            status=today_weekday,
            planner_status=today_weekday
        )

        # Clear input and reset stepper to 1
        self.task_entry.delete(0, "end")
        self.current_est_pomo = 1
        if hasattr(self, "est_pomo_label"):
            self.est_pomo_label.configure(text="1 🍅")

        # Set as active and render
        self.active_task = new_task
        self._update_active_task_banner()
        self._render_tasks_list()

    def _handle_task_inline_edit(self, task_id: str, title: str, tags: List[str], target_pomodoros: int):
        self.data_manager.update_task(task_id, title=title, tags=tags, target_pomodoros=target_pomodoros)
        if self.active_task and self.active_task.get("id") == task_id:
            self.active_task = self.data_manager.get_task_by_id(task_id)
            self._update_active_task_banner()
        self._render_tasks_list()
        if hasattr(self, "planner_view"):
            self._render_planner_view()
        if hasattr(self, "insights_view"):
            self._refresh_insights_data()

    def _render_tasks_list(self):
        if not hasattr(self, "task_scroll"):
            return

        for child in self.task_scroll.winfo_children():
            child.destroy()

        from data_manager import normalize_status, WEEKDAY_NAMES
        today = date.today()
        today_str = today.strftime("%Y-%m-%d")
        today_weekday = WEEKDAY_NAMES[today.weekday()]

        tasks = self.data_manager.get_tasks(include_completed=True)

        today_active = []
        today_completed = []

        for t in tasks:
            is_done = bool(t.get("completed"))
            status = normalize_status(t.get("status") or t.get("planner_status"))

            if not is_done:
                # Active task belongs to today if scheduled for today's weekday or due today
                if status == today_weekday or t.get("due_date") == today_str:
                    today_active.append(t)
            else:
                # Completed task ONLY belongs to today's queue if it was ACTUALLY completed today!
                comp_date = t.get("completed_date")
                if not comp_date:
                    comp_date = str(t.get("completed_at") or t.get("due_date") or t.get("created_at", ""))[:10]

                if comp_date == today_str:
                    today_completed.append(t)

        total_today_count = len(today_active) + len(today_completed)

        # Update counter in header
        if hasattr(self, "task_counter_label"):
            self.task_counter_label.configure(
                text=f"{len(today_completed)}/{total_today_count} done"
            )

        display_tasks = today_active + today_completed
        if not display_tasks:
            empty_msg = ctk.CTkLabel(
                self.task_scroll,
                text="No tasks scheduled for today.\nDrag tasks from the Backlog in the Tasks tab or add one above!",
                font=ctk.CTkFont(family="Segoe UI", size=12),
                text_color="#666666",
                justify="center"
            )
            empty_msg.pack(pady=40)
            return

        active_id = self.active_task.get("id") if self.active_task else None

        for task in display_tasks:
            card = TaskCard(
                self.task_scroll,
                task=task,
                on_toggle=self._handle_task_toggle,
                on_focus=self._handle_task_focus,
                on_delete=self._handle_task_delete,
                on_edit=self._handle_task_inline_edit,
                get_available_tags=self.data_manager.get_available_tags,
                is_active=(task.get("id") == active_id)
            )
            card.pack(fill="x", pady=0)

    def _handle_task_toggle(self, task_id: str):
        self.data_manager.toggle_task(task_id)
        if self.active_task and self.active_task.get("id") == task_id:
            t = self.data_manager.get_task_by_id(task_id)
            if t and t.get("completed"):
                self.active_task = None
                self._update_active_task_banner()
        self._render_tasks_list()
        self._update_sidebar_stats()

    def _handle_task_focus(self, task: Dict[str, Any]):
        self.active_task = task
        self._update_active_task_banner()
        self._render_tasks_list()

    def _handle_task_delete(self, task_id: str):
        if self.active_task and self.active_task.get("id") == task_id:
            self.active_task = None
            self._update_active_task_banner()
        self.data_manager.delete_task(task_id)
        self._render_tasks_list()
        self._update_sidebar_stats()

    def _update_active_task_banner(self):
        if self.active_task:
            task_data = self.data_manager.get_task_by_id(self.active_task.get("id")) or self.active_task
            done = task_data.get("pomodoros", 0)
            target = task_data.get("target_pomodoros", 1)
            self.active_task_text.configure(
                text=f"🎯 {task_data.get('title')} ({done}/{target} 🍅)",
                text_color="#FFFFFF"
            )
        else:
            self.active_task_text.configure(
                text="🎯 General Focus (No task selected)",
                text_color="#737373"
            )

    # =========================================================================
    # TAB 2: WEEKLY SPRINT PLANNER (Master Backlog & 7-Day Grid)
    # =========================================================================
    def _build_planner_view(self) -> ctk.CTkFrame:
        view = ctk.CTkFrame(self.main_container, fg_color="#121212", corner_radius=16, border_width=0)
        view.grid_columnconfigure(0, weight=1)
        view.grid_rowconfigure(1, weight=1)

        # 1. Header
        header_frame = ctk.CTkFrame(view, fg_color="transparent")
        header_frame.grid(row=0, column=0, sticky="ew", padx=24, pady=(20, 10))

        ctk.CTkLabel(
            header_frame,
            text="Weekly Sprint Planner",
            font=ctk.CTkFont(family="Segoe UI", size=22, weight="bold"),
            text_color="#FFFFFF"
        ).pack(side="left")

        ctk.CTkLabel(
            header_frame,
            text="Drag cards between Backlog and daily schedule",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color="#737373"
        ).pack(side="left", padx=16, pady=(3, 0))

        # 2. Horizontal Scrollable Container (overflow-x-auto, flex-nowrap)
        self.planner_scroll_container = ctk.CTkScrollableFrame(
            view,
            orientation="horizontal",
            fg_color="transparent",
            scrollbar_fg_color="transparent",
            scrollbar_button_color="#333333",
            scrollbar_button_hover_color="#444444"
        )
        self.planner_scroll_container.grid(row=1, column=0, sticky="nsew", padx=16, pady=(0, 16))
        try:
            self.planner_scroll_container._scrollbar.configure(height=6)
        except Exception:
            pass

        # Column 0: Master Backlog Pane (Fixed 320px width, shrink-0)
        self.backlog_pane = ctk.CTkFrame(
            self.planner_scroll_container,
            width=320,
            fg_color="#141414",
            corner_radius=10,
            border_width=1,
            border_color="#2A2A2A"
        )
        self.backlog_pane.pack(side="left", fill="y", padx=(4, 8))
        self.backlog_pane.pack_propagate(False)

        backlog_head = ctk.CTkFrame(self.backlog_pane, fg_color="#181818", corner_radius=8, height=36)
        backlog_head.pack(fill="x", padx=8, pady=(8, 6))

        ctk.CTkLabel(
            backlog_head,
            text="📋 Backlog",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            text_color="#FFFFFF"
        ).pack(side="left", padx=10)

        self.backlog_count_lbl = ctk.CTkLabel(
            backlog_head,
            text="0",
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            text_color="#737373"
        )
        self.backlog_count_lbl.pack(side="right", padx=10)

        # Stacked Backlog Input Form Card (Wider 320px column layout)
        self.backlog_input_card = ctk.CTkFrame(
            self.backlog_pane,
            fg_color="#181818",
            corner_radius=8,
            border_width=1,
            border_color="#242424"
        )
        self.backlog_input_card.pack(fill="x", padx=8, pady=(0, 10))

        # Top Row: Text Input
        self.backlog_entry = ctk.CTkEntry(
            self.backlog_input_card,
            placeholder_text="+ Add to backlog...",
            placeholder_text_color="#666666",
            text_color="#FFFFFF",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            height=32,
            fg_color="transparent",
            border_width=0
        )
        self.backlog_entry.pack(fill="x", padx=8, pady=(6, 4))
        self.backlog_entry.bind("<FocusIn>", lambda e: self.backlog_input_card.configure(border_color="#404040"))
        self.backlog_entry.bind("<FocusOut>", lambda e: self.backlog_input_card.configure(border_color="#242424"))
        self.backlog_entry.bind("<Return>", lambda e: self._handle_add_to_backlog())

        # Middle Row: Removable Selected Tag Pills
        available_tags = self.data_manager.get_available_tags()
        self.selected_backlog_tags = [available_tags[0]] if available_tags else ["#Firmware"]

        self.backlog_tags_pill_frame = ctk.CTkFrame(self.backlog_input_card, fg_color="transparent")
        self.backlog_tags_pill_frame.pack(fill="x", padx=8, pady=(0, 4))
        self._render_backlog_selected_tag_pills()

        # Bottom Row: Tag dropdown (left), Pomodoro stepper (middle), small text 'Add' button (right)
        bottom_row = ctk.CTkFrame(self.backlog_input_card, fg_color="transparent")
        bottom_row.pack(fill="x", padx=8, pady=(2, 8))

        # 1. Tag Selector Dropdown to append additional tags
        self.backlog_tag_selector = ctk.CTkOptionMenu(
            bottom_row,
            values=available_tags if available_tags else ["#General"],
            width=92,
            height=26,
            font=ctk.CTkFont(family="Segoe UI", size=10),
            fg_color="#242424",
            button_color="#2E2E2E",
            button_hover_color="#383838",
            text_color="#A3A3A3",
            corner_radius=5,
            command=self._on_backlog_tag_dropdown_selected
        )
        self.backlog_tag_selector.set("+ Tag")
        self.backlog_tag_selector.pack(side="left")

        # 2. Pomodoro Count Stepper (Middle)
        self.current_backlog_est_pomo = 1
        stepper_frame = ctk.CTkFrame(bottom_row, fg_color="#242424", corner_radius=5, height=26)
        stepper_frame.pack(side="left", padx=8)

        self.btn_backlog_minus = ctk.CTkButton(
            stepper_frame,
            text="−",
            width=18,
            height=22,
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            fg_color="transparent",
            hover_color="#333333",
            text_color="#A3A3A3",
            corner_radius=3,
            command=self._decrement_backlog_est_pomo
        )
        self.btn_backlog_minus.pack(side="left", padx=(2, 0))

        self.backlog_est_pomo_label = ctk.CTkLabel(
            stepper_frame,
            text="1 🍅",
            font=ctk.CTkFont(family="Segoe UI", size=9, weight="bold"),
            text_color="#FFFFFF",
            width=30
        )
        self.backlog_est_pomo_label.pack(side="left", padx=1)

        self.btn_backlog_plus = ctk.CTkButton(
            stepper_frame,
            text="+",
            width=18,
            height=22,
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            fg_color="transparent",
            hover_color="#333333",
            text_color="#A3A3A3",
            corner_radius=3,
            command=self._increment_backlog_est_pomo
        )
        self.btn_backlog_plus.pack(side="left", padx=(0, 2))

        # 3. Small Text 'Add' Button (Right)
        self.btn_add_backlog = ctk.CTkButton(
            bottom_row,
            text="Add",
            width=48,
            height=26,
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            fg_color=TOMATO_ACCENT,
            hover_color=TOMATO_HOVER,
            corner_radius=5,
            command=self._handle_add_to_backlog
        )
        self.btn_add_backlog.pack(side="right")

        self.backlog_scroll = ctk.CTkScrollableFrame(
            self.backlog_pane,
            fg_color="transparent",
            scrollbar_button_color="#333333"
        )
        self.backlog_scroll.pack(fill="both", expand=True, padx=6, pady=(0, 8))
        try:
            self.backlog_scroll._scrollbar.configure(width=4)
        except Exception:
            pass

        # Columns 1 to 7: 7 Day Columns Mon-Sun (Fixed 320px width each, shrink-0)
        self.day_cols = [
            ("Mon", "monday"),
            ("Tue", "tuesday"),
            ("Wed", "wednesday"),
            ("Thu", "thursday"),
            ("Fri", "friday"),
            ("Sat", "saturday"),
            ("Sun", "sunday")
        ]
        today_idx = datetime.now().weekday()  # 0=Mon, 6=Sun

        self.column_scrolls = {}
        self.column_frames = {}
        self.column_capacity_labels = {}

        for col_idx, (day_label, day_key) in enumerate(self.day_cols):
            is_today = (col_idx == today_idx)
            col_container = ctk.CTkFrame(
                self.planner_scroll_container,
                width=320,
                fg_color="#141414",
                corner_radius=8,
                border_width=1,
                border_color="#FF5252" if is_today else "#222222"
            )
            col_container.pack(side="left", fill="y", padx=4)
            col_container.pack_propagate(False)
            self.column_frames[day_key] = col_container

            # Column Header with Title (Left) and Daily Capacity Rollup (Right)
            head_bg = "#1F1416" if is_today else "#181818"
            head_fg = TOMATO_ACCENT if is_today else "#737373"
            col_head = ctk.CTkFrame(col_container, fg_color=head_bg, corner_radius=6, height=34)
            col_head.pack(fill="x", padx=6, pady=6)

            head_text = f"● {day_label}" if is_today else day_label
            lbl_day = ctk.CTkLabel(
                col_head,
                text=head_text,
                font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold" if is_today else "normal"),
                text_color=head_fg
            )
            lbl_day.pack(side="left", padx=8)

            lbl_capacity = ctk.CTkLabel(
                col_head,
                text="🍅 0",
                font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
                text_color="#737373"
            )
            lbl_capacity.pack(side="right", padx=8)
            self.column_capacity_labels[day_key] = lbl_capacity

            col_scroll = ctk.CTkScrollableFrame(
                col_container,
                fg_color="transparent",
                scrollbar_button_color="#2A2A2A"
            )
            col_scroll.pack(fill="both", expand=True, padx=4, pady=(0, 6))
            try:
                col_scroll._scrollbar.configure(width=3)
            except Exception:
                pass
            self.column_scrolls[day_key] = col_scroll

        self._dragging_task = None
        self._drag_ghost = None

        self._render_planner_view()
        return view

    def _render_backlog_selected_tag_pills(self):
        if not hasattr(self, "backlog_tags_pill_frame"):
            return
        for child in self.backlog_tags_pill_frame.winfo_children():
            child.destroy()

        for tag in getattr(self, "selected_backlog_tags", []):
            pill = ctk.CTkFrame(self.backlog_tags_pill_frame, fg_color="#222222", corner_radius=4, height=20)
            pill.pack(side="left", padx=(0, 4), pady=2)

            lbl = ctk.CTkLabel(pill, text=tag, font=ctk.CTkFont(family="Segoe UI", size=9), text_color="#FFFFFF")
            lbl.pack(side="left", padx=(6, 2))

            del_x = ctk.CTkButton(
                pill,
                text="✕",
                width=16,
                height=16,
                font=ctk.CTkFont(family="Segoe UI", size=8),
                fg_color="transparent",
                hover_color="#2D1113",
                text_color="#737373",
                corner_radius=2,
                command=lambda t=tag: self._remove_backlog_selected_tag(t)
            )
            del_x.pack(side="left", padx=(0, 4))
            del_x.bind("<Enter>", lambda e, b=del_x: b.configure(text_color="#EF4444"))
            del_x.bind("<Leave>", lambda e, b=del_x: b.configure(text_color="#737373"))

    def _on_backlog_tag_dropdown_selected(self, tag_choice: str):
        if not hasattr(self, "selected_backlog_tags"):
            self.selected_backlog_tags = []
        if tag_choice and tag_choice != "+ Tag" and tag_choice not in self.selected_backlog_tags:
            self.selected_backlog_tags.append(tag_choice)
            self._render_backlog_selected_tag_pills()
        if hasattr(self, "backlog_tag_selector"):
            self.backlog_tag_selector.set("+ Tag")

    def _remove_backlog_selected_tag(self, tag_to_remove: str):
        if hasattr(self, "selected_backlog_tags") and tag_to_remove in self.selected_backlog_tags:
            self.selected_backlog_tags.remove(tag_to_remove)
            self._render_backlog_selected_tag_pills()

    def _increment_backlog_est_pomo(self):
        if self.current_backlog_est_pomo < 10:
            self.current_backlog_est_pomo += 1
            if hasattr(self, "backlog_est_pomo_label"):
                self.backlog_est_pomo_label.configure(text=f"{self.current_backlog_est_pomo} 🍅")

    def _decrement_backlog_est_pomo(self):
        if self.current_backlog_est_pomo > 1:
            self.current_backlog_est_pomo -= 1
            if hasattr(self, "backlog_est_pomo_label"):
                self.backlog_est_pomo_label.configure(text=f"{self.current_backlog_est_pomo} 🍅")

    def _handle_add_to_backlog(self):
        if not hasattr(self, "backlog_entry"):
            return
        title = self.backlog_entry.get().strip()
        if not title:
            return

        tags = list(self.selected_backlog_tags) if getattr(self, "selected_backlog_tags", None) else ["#Firmware"]
        est_pomo = getattr(self, "current_backlog_est_pomo", 1)

        new_task = self.data_manager.add_task(
            title=title,
            category=tags[0].lstrip("#"),
            tags=tags,
            target_pomodoros=est_pomo,
            prepend=True,
            status="backlog",
            planner_status="backlog"
        )
        self.backlog_entry.delete(0, "end")
        self.current_backlog_est_pomo = 1
        if hasattr(self, "backlog_est_pomo_label"):
            self.backlog_est_pomo_label.configure(text="1 🍅")
        self._render_planner_view()

    def _render_planner_view(self):
        if not hasattr(self, "backlog_scroll") or not hasattr(self, "column_scrolls"):
            return

        for child in self.backlog_scroll.winfo_children():
            child.destroy()

        for scroll in self.column_scrolls.values():
            for child in scroll.winfo_children():
                child.destroy()

        tasks = self.data_manager.get_tasks(include_completed=False)

        from data_manager import normalize_status, WEEKDAY_NAMES
        backlog_count = 0
        day_pomo_counts = {day_key: 0 for _, day_key in self.day_cols}

        for task in tasks:
            status = normalize_status(task.get("status") or task.get("planner_status", "backlog"))
            if status in day_pomo_counts:
                day_pomo_counts[status] += task.get("target_pomodoros", 1)

            if status == "backlog" or status not in self.column_scrolls:
                backlog_count += 1
                self._render_planner_card(self.backlog_scroll, task)
            else:
                self._render_planner_card(self.column_scrolls[status], task)

        if hasattr(self, "backlog_count_lbl"):
            self.backlog_count_lbl.configure(text=str(backlog_count))

        # Dynamic Daily Capacity Rollup & Over-Scheduling Warning (> 10 pomodoros -> amber warning #F59E0B)
        today_weekday = WEEKDAY_NAMES[datetime.now().weekday()]
        for day_key, total_pomos in day_pomo_counts.items():
            if day_key in self.column_capacity_labels:
                lbl = self.column_capacity_labels[day_key]
                if total_pomos > 10:
                    lbl.configure(
                        text=f"🍅 {total_pomos} ⚠️",
                        text_color="#F59E0B"
                    )
                else:
                    col_fg = TOMATO_ACCENT if day_key == today_weekday else "#737373"
                    lbl.configure(
                        text=f"🍅 {total_pomos}",
                        text_color=col_fg
                    )

    def _render_planner_card(self, parent, task: Dict[str, Any]):
        # Check if this planner card is in edit mode
        if getattr(self, "editing_planner_task_id", None) == task.get("id"):
            card = ctk.CTkFrame(
                parent,
                fg_color="#181818",
                corner_radius=8,
                border_width=1,
                border_color="#383838"
            )
            card.pack(fill="x", padx=4, pady=4)

            # 1. Active Text Input
            edit_entry = ctk.CTkEntry(
                card,
                font=ctk.CTkFont(family="Segoe UI", size=12),
                text_color="#FFFFFF",
                fg_color="#222222",
                border_width=1,
                border_color="#333333",
                height=30
            )
            edit_entry.insert(0, task.get("title", ""))
            edit_entry.pack(fill="x", padx=10, pady=(8, 4))

            # 2. Multi-Tag selector with removable pills
            edit_tags = list(task.get("tags") or [f"#{task.get('category', 'Work')}"])
            tag_row = ctk.CTkFrame(card, fg_color="transparent")
            tag_row.pack(fill="x", padx=10, pady=(2, 4))

            pills_frame = ctk.CTkFrame(tag_row, fg_color="transparent")
            pills_frame.pack(side="left", fill="x", expand=True)

            def _refresh_pills():
                for c in pills_frame.winfo_children():
                    c.destroy()
                for tag in edit_tags:
                    pill = ctk.CTkFrame(pills_frame, fg_color="#222222", corner_radius=4, height=20)
                    pill.pack(side="left", padx=(0, 4), pady=1)
                    ctk.CTkLabel(pill, text=tag, font=ctk.CTkFont(family="Segoe UI", size=9), text_color="#FFFFFF").pack(side="left", padx=(5, 2))
                    del_x = ctk.CTkButton(
                        pill,
                        text="✕",
                        width=14,
                        height=16,
                        font=ctk.CTkFont(family="Segoe UI", size=8),
                        fg_color="transparent",
                        hover_color="#2D1113",
                        text_color="#737373",
                        corner_radius=2,
                        command=lambda t=tag: _remove_tag(t)
                    )
                    del_x.pack(side="left", padx=(0, 3))
                    del_x.bind("<Enter>", lambda e, b=del_x: b.configure(text_color="#EF4444"))
                    del_x.bind("<Leave>", lambda e, b=del_x: b.configure(text_color="#737373"))

            def _remove_tag(t):
                if t in edit_tags:
                    edit_tags.remove(t)
                    _refresh_pills()

            def _on_tag_menu(choice):
                if choice and choice != "+ Tag" and choice not in edit_tags:
                    edit_tags.append(choice)
                    _refresh_pills()
                tag_menu.set("+ Tag")

            tag_menu = ctk.CTkOptionMenu(
                tag_row,
                values=self.data_manager.get_available_tags(),
                width=80,
                height=22,
                font=ctk.CTkFont(family="Segoe UI", size=9),
                fg_color="#242424",
                button_color="#2E2E2E",
                text_color="#A3A3A3",
                corner_radius=4,
                command=_on_tag_menu
            )
            tag_menu.set("+ Tag")
            tag_menu.pack(side="right")
            _refresh_pills()

            # 3. Controls Row: Stepper + Cancel + Save
            ctrl_row = ctk.CTkFrame(card, fg_color="transparent")
            ctrl_row.pack(fill="x", padx=10, pady=(4, 8))

            cur_pomo = [task.get("target_pomodoros", 1)]
            stepper_frame = ctk.CTkFrame(ctrl_row, fg_color="#242424", corner_radius=5, height=24)
            stepper_frame.pack(side="left")

            pomo_lbl = ctk.CTkLabel(
                stepper_frame,
                text=f"{cur_pomo[0]} 🍅",
                font=ctk.CTkFont(family="Segoe UI", size=9, weight="bold"),
                text_color="#FFFFFF",
                width=32
            )

            def _inc():
                if cur_pomo[0] < 10:
                    cur_pomo[0] += 1
                    pomo_lbl.configure(text=f"{cur_pomo[0]} 🍅")

            def _dec():
                if cur_pomo[0] > 1:
                    cur_pomo[0] -= 1
                    pomo_lbl.configure(text=f"{cur_pomo[0]} 🍅")

            ctk.CTkButton(stepper_frame, text="−", width=18, height=20, font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"), fg_color="transparent", hover_color="#333333", text_color="#A3A3A3", command=_dec).pack(side="left", padx=(2, 0))
            pomo_lbl.pack(side="left", padx=2)
            ctk.CTkButton(stepper_frame, text="+", width=18, height=20, font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"), fg_color="transparent", hover_color="#333333", text_color="#A3A3A3", command=_inc).pack(side="left", padx=(0, 2))

            def _do_save():
                new_t = edit_entry.get().strip()
                if not new_t:
                    return
                t_tags = list(edit_tags) if edit_tags else ["#Work"]
                self.data_manager.update_task(task["id"], title=new_t, tags=t_tags, target_pomodoros=cur_pomo[0])
                self.editing_planner_task_id = None
                self._render_planner_view()
                self._render_tasks_list()
                if hasattr(self, "insights_view"):
                    self._refresh_insights_data()
                ToastBanner(self, title="✏️ Task Updated", message=f"Saved changes to '{new_t[:30]}'.", color=TOMATO_ACCENT, duration_ms=2500)

            def _do_cancel():
                self.editing_planner_task_id = None
                self._render_planner_view()

            ctk.CTkButton(ctrl_row, text="Save", width=48, height=24, font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"), fg_color=TOMATO_ACCENT, hover_color=TOMATO_HOVER, corner_radius=4, command=_do_save).pack(side="right")
            ctk.CTkButton(ctrl_row, text="Cancel", width=48, height=24, font=ctk.CTkFont(family="Segoe UI", size=10), fg_color="transparent", hover_color="#2A2A2A", text_color="#888888", corner_radius=4, command=_do_cancel).pack(side="right", padx=(0, 6))

            edit_entry.bind("<Return>", lambda e: _do_save())
            edit_entry.bind("<Escape>", lambda e: _do_cancel())
            card.bind("<Escape>", lambda e: _do_cancel())
            edit_entry.focus()
            return

        # Normal Planner Card View
        card = ctk.CTkFrame(
            parent,
            fg_color="#181818",
            corner_radius=8,
            border_width=1,
            border_color="#262626"
        )
        card.pack(fill="x", padx=4, pady=4)

        # Top Row: Title (Left) + Edit (✎) and Delete (✕) Buttons (Right)
        top_row = ctk.CTkFrame(card, fg_color="transparent")
        top_row.pack(fill="x", padx=10, pady=(8, 4))

        title_lbl = ctk.CTkLabel(
            top_row,
            text=task.get("title", ""),
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            text_color="#FFFFFF",
            wraplength=220,
            anchor="w",
            justify="left"
        )
        title_lbl.pack(side="left", fill="x", expand=True)

        card_actions = ctk.CTkFrame(top_row, fg_color="transparent")
        card_actions.pack(side="right")

        # Edit button (✎)
        btn_edit = ctk.CTkButton(
            card_actions,
            text="✎",
            width=20,
            height=20,
            font=ctk.CTkFont(family="Segoe UI", size=11),
            fg_color="transparent",
            hover_color="#262626",
            text_color="#666666",
            corner_radius=4,
            command=lambda tid=task["id"]: self._start_planner_task_edit(tid)
        )
        btn_edit.pack(side="left", padx=(0, 2))
        btn_edit.bind("<Enter>", lambda e, b=btn_edit: b.configure(text_color="#FFFFFF"))
        btn_edit.bind("<Leave>", lambda e, b=btn_edit: b.configure(text_color="#666666"))

        # Delete button (✕)
        btn_del = ctk.CTkButton(
            card_actions,
            text="✕",
            width=20,
            height=20,
            font=ctk.CTkFont(family="Segoe UI", size=10),
            fg_color="transparent",
            hover_color="#2D1113",
            text_color="#666666",
            corner_radius=4,
            command=lambda tid=task["id"], tt=task.get("title", ""): self._delete_planner_task(tid, tt)
        )
        btn_del.pack(side="left")
        btn_del.bind("<Enter>", lambda e, b=btn_del: b.configure(text_color="#EF4444"))
        btn_del.bind("<Leave>", lambda e, b=btn_del: b.configure(text_color="#666666"))

        # Bottom row with increased internal padding
        bottom_row = ctk.CTkFrame(card, fg_color="transparent")
        bottom_row.pack(fill="x", padx=10, pady=(0, 8))

        # Left: Category Tag Pills (Map over tags array, rendering multiple small inline pills)
        tags_list = task.get("tags") or [f"#{task.get('category', 'Work')}"]
        tag_box = ctk.CTkFrame(bottom_row, fg_color="transparent")
        tag_box.pack(side="left")
        for tag_name in tags_list:
            tag_lbl = ctk.CTkLabel(
                tag_box,
                text=tag_name,
                font=ctk.CTkFont(family="Segoe UI", size=9),
                text_color="#A3A3A3",
                fg_color="#222222",
                corner_radius=4,
                padx=5,
                pady=1
            )
            tag_lbl.pack(side="left", padx=(0, 4))

        # Right: Quick Move Action + Pomodoro Count & Dropdown Menu
        right_info = ctk.CTkFrame(bottom_row, fg_color="transparent")
        right_info.pack(side="right")

        # Quick-Move Action to Today (specifically when in Backlog)
        from data_manager import normalize_status
        task_st = normalize_status(task.get("status") or task.get("planner_status", "backlog"))
        if task_st == "backlog":
            btn_today = ctk.CTkButton(
                right_info,
                text="→",
                width=22,
                height=20,
                font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
                fg_color="#222222",
                hover_color="#331A1B",
                text_color=TOMATO_ACCENT,
                corner_radius=4,
                command=lambda tid=task["id"]: self._quick_assign_to_today(tid)
            )
            btn_today.pack(side="left", padx=(0, 6))

        pomo_str = f"{task.get('pomodoros', 0)}/{task.get('target_pomodoros', 1)} 🍅"
        pomo_lbl = ctk.CTkLabel(
            right_info,
            text=pomo_str,
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            text_color="#737373"
        )
        pomo_lbl.pack(side="left", padx=(0, 6))

        move_options = ["Backlog", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        move_menu = ctk.CTkOptionMenu(
            right_info,
            values=move_options,
            width=26,
            height=20,
            font=ctk.CTkFont(family="Segoe UI", size=9),
            fg_color="#222222",
            button_color="#2A2A2A",
            text_color="#888888",
            corner_radius=4,
            command=lambda choice, tid=task["id"]: self._on_quick_move(tid, choice)
        )
        move_menu.set("⇄")
        move_menu.pack(side="left")

        for w in [card, title_lbl, top_row, bottom_row]:
            w.bind("<Button-1>", lambda e, t=task: self._start_task_drag(e, t))
            w.bind("<B1-Motion>", self._on_task_drag_motion)
            w.bind("<ButtonRelease-1>", lambda e, t=task: self._on_task_drag_release(e, t))

    def _start_planner_task_edit(self, task_id: str):
        self.editing_planner_task_id = task_id
        self._render_planner_view()

    def _delete_planner_task(self, task_id: str, title: str = ""):
        if self.active_task and self.active_task.get("id") == task_id:
            self.active_task = None
            self._update_active_task_banner()
        self.data_manager.delete_task(task_id)
        self._render_planner_view()
        self._render_tasks_list()
        self._update_sidebar_stats()
        ToastBanner(
            self,
            title="🗑 Task Deleted",
            message=f"Removed '{title[:30]}'.",
            color="#991B1B",
            duration_ms=2500
        )

    def _quick_assign_to_today(self, task_id: str):
        from data_manager import WEEKDAY_NAMES
        today_weekday = WEEKDAY_NAMES[datetime.now().weekday()]
        self.data_manager.move_task_planner_status(task_id, today_weekday)
        self._render_planner_view()
        self._render_tasks_list()

    def _on_quick_move(self, task_id: str, choice: str):
        target_map = {
            "Backlog": "backlog", "Mon": "monday", "Tue": "tuesday",
            "Wed": "wednesday", "Thu": "thursday", "Fri": "friday",
            "Sat": "saturday", "Sun": "sunday"
        }
        target = target_map.get(choice, "backlog")
        self.data_manager.move_task_planner_status(task_id, target)
        self._render_planner_view()
        self._render_tasks_list()

    def _start_task_drag(self, event, task: Dict[str, Any]):
        self._dragging_task = task
        if self._drag_ghost:
            try:
                self._drag_ghost.destroy()
            except Exception:
                pass

        self._drag_ghost = tk.Toplevel(self)
        self._drag_ghost.overrideredirect(True)
        self._drag_ghost.attributes("-topmost", True)
        lbl = tk.Label(
            self._drag_ghost,
            text=f"📋 {task.get('title', '')[:20]}...",
            bg="#FF5252",
            fg="#FFFFFF",
            font=("Segoe UI", 9, "bold"),
            padx=8,
            pady=4
        )
        lbl.pack()
        self._drag_ghost.geometry(f"+{event.x_root + 10}+{event.y_root + 10}")

    def _on_task_drag_motion(self, event):
        if self._drag_ghost:
            self._drag_ghost.geometry(f"+{event.x_root + 10}+{event.y_root + 10}")

    def _on_task_drag_release(self, event, task: Dict[str, Any]):
        if self._drag_ghost:
            try:
                self._drag_ghost.destroy()
            except Exception:
                pass
            self._drag_ghost = None

        if not self._dragging_task:
            return

        mx, my = event.x_root, event.y_root
        target_status = None

        try:
            bx = self.backlog_pane.winfo_rootx()
            by = self.backlog_pane.winfo_rooty()
            bw = self.backlog_pane.winfo_width()
            bh = self.backlog_pane.winfo_height()
            if bx <= mx <= bx + bw and by <= my <= by + bh:
                target_status = "backlog"
        except Exception:
            pass

        if not target_status and hasattr(self, "column_frames"):
            for day_key, col_frame in self.column_frames.items():
                try:
                    cx = col_frame.winfo_rootx()
                    cy = col_frame.winfo_rooty()
                    cw = col_frame.winfo_width()
                    ch = col_frame.winfo_height()
                    if cx <= mx <= cx + cw and cy <= my <= cy + ch:
                        target_status = day_key
                        break
                except Exception:
                    pass

        if target_status:
            self.data_manager.move_task_planner_status(task["id"], target_status)
            self._render_planner_view()
            self._render_tasks_list()

        self._dragging_task = None

    # =========================================================================
    # TAB 3: INSIGHTS & HISTORY VIEW (Bento-Box Minimalist Dark Mode)
    # =========================================================================
    def _build_insights_view(self) -> ctk.CTkFrame:
        view = ctk.CTkFrame(self.main_container, fg_color="#121212", corner_radius=16, border_width=0)
        view.grid_columnconfigure(0, weight=1)
        view.grid_rowconfigure(1, weight=1)

        # 1. Stark white 'Focus Insights' header at top left
        header_frame = ctk.CTkFrame(view, fg_color="transparent")
        header_frame.grid(row=0, column=0, sticky="ew", padx=28, pady=(20, 10))

        ctk.CTkLabel(
            header_frame,
            text="Focus Insights",
            font=ctk.CTkFont(family="Segoe UI", size=24, weight="bold"),
            text_color="#FFFFFF"
        ).pack(side="left")

        ctk.CTkLabel(
            header_frame,
            text="Personal Productivity & Goal Retrospective",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color="#737373"
        ).pack(side="left", padx=16, pady=(4, 0))

        # Scrollable container for full analytics content
        scroll_content = ctk.CTkScrollableFrame(
            view,
            fg_color="transparent",
            scrollbar_fg_color="transparent",
            scrollbar_button_color="#333333",
            scrollbar_button_hover_color="#444444"
        )
        scroll_content.grid(row=1, column=0, sticky="nsew", padx=4, pady=(0, 16))
        try:
            scroll_content._scrollbar.configure(width=4)
        except Exception:
            pass

        # 2. Summary Metric Cards: 3 minimalist cards with Period-over-Period trend data
        metrics_row = ctk.CTkFrame(scroll_content, fg_color="transparent")
        metrics_row.pack(fill="x", padx=24, pady=(0, 14))
        for col in range(3):
            metrics_row.grid_columnconfigure(col, weight=1)

        trend = self.data_manager.get_focus_trend_summary()
        period_trends = self.data_manager.get_period_trends()
        tasks = self.data_manager.get_tasks(include_completed=True)
        completed_tasks_count = sum(1 for t in tasks if t.get("completed"))
        history = self.data_manager.data.get("history", [])
        hist_min = sum(h.get("duration_min", 0) for h in history if h.get("type") == "focus")
        task_pomos = sum(t.get("pomodoros", 0) for t in tasks)
        dur_min = self.settings.get("focus_duration_min", 25)
        total_focus_min = hist_min if hist_min > 0 else (task_pomos * dur_min)
        total_hours = total_focus_min / 60.0
        streak_days = trend.get("streak_days", 0)

        wow_pct = period_trends.get("wow_pct", 0.0)
        wow_symbol = "↑" if wow_pct >= 0 else "↓"
        wow_text = f"{wow_symbol} {abs(wow_pct):.1f}% vs last week"

        cards_data = [
            ("TOTAL FOCUS TIME", f"{total_hours:.1f} hrs", wow_text),
            ("TASKS COMPLETED", f"{completed_tasks_count}", f"{len(tasks) - completed_tasks_count} active in queue"),
            ("CURRENT STREAK", f"{streak_days} Days", "consistent daily focus")
        ]

        self.insights_cards = []
        for col, (title, val, sub) in enumerate(cards_data):
            card = ctk.CTkFrame(
                metrics_row,
                fg_color="#161616",
                corner_radius=12,
                border_width=1,
                border_color="#2A2A2A"
            )
            card.grid(row=0, column=col, padx=6, sticky="nsew")

            lbl_t = ctk.CTkLabel(
                card,
                text=title,
                font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
                text_color="#737373"
            )
            lbl_t.pack(anchor="w", padx=18, pady=(14, 2))

            lbl_v = ctk.CTkLabel(
                card,
                text=val,
                font=ctk.CTkFont(family="Segoe UI", size=28, weight="bold"),
                text_color="#FFFFFF"
            )
            lbl_v.pack(anchor="w", padx=18, pady=0)

            lbl_s = ctk.CTkLabel(
                card,
                text=sub,
                font=ctk.CTkFont(family="Segoe UI", size=10),
                text_color=TOMATO_ACCENT if "↑" in sub else "#A3A3A3"
            )
            lbl_s.pack(anchor="w", padx=18, pady=(2, 14))
            self.insights_cards.append((lbl_t, lbl_v, lbl_s))

        # 3. Focus Target Progress Card (Weekly & Monthly Focus Goal)
        self.target_widget = TargetProgressWidget(scroll_content)
        self.target_widget.pack(fill="x", padx=30, pady=(0, 14))
        target_data = self.data_manager.get_target_progress()
        self.target_widget.set_data(target_data)

        # 4. Bento-Box Grid: Left Column (Monthly Heatmap & Weekly Chart) + Right Column (Tag Goals & Distribution)
        bento_row = ctk.CTkFrame(scroll_content, fg_color="transparent")
        bento_row.pack(fill="x", padx=24, pady=(0, 20))
        bento_row.grid_columnconfigure(0, weight=6)
        bento_row.grid_columnconfigure(1, weight=4)

        bento_left = ctk.CTkFrame(bento_row, fg_color="transparent")
        bento_left.grid(row=0, column=0, sticky="nsew", padx=(6, 6))

        # Left Top: GitHub-Style Monthly Consistency Heatmap
        self.heatmap_widget = MonthlyHeatmapWidget(bento_left)
        self.heatmap_widget.pack(fill="x", pady=(0, 12))
        heatmap_data = self.data_manager.get_monthly_heatmap_data()
        self.heatmap_widget.set_data(heatmap_data)

        # Left Bottom: Weekly Activity Chart (Monday to Sunday)
        chart_card = ctk.CTkFrame(
            bento_left,
            fg_color="#161616",
            corner_radius=12,
            border_width=1,
            border_color="#2A2A2A"
        )
        chart_card.pack(fill="x")

        chart_head = ctk.CTkFrame(chart_card, fg_color="transparent")
        chart_head.pack(fill="x", padx=18, pady=(14, 0))

        ctk.CTkLabel(
            chart_head,
            text="WEEKLY ACTIVITY (MON - SUN)",
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            text_color="#737373"
        ).pack(side="left")

        today_pill = ctk.CTkLabel(
            chart_head,
            text="● Today Active",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            text_color=TOMATO_ACCENT
        )
        today_pill.pack(side="right")

        # Live Real Weekly Activity Data
        week_values, today_idx = self.data_manager.get_weekly_activity_mon_sun()
        self.weekly_chart = MinimalWeeklyChart(chart_card, height=160)
        self.weekly_chart.set_data(week_values, today_idx)
        self.weekly_chart.pack(fill="both", expand=True, padx=8, pady=(4, 12))

        # Right Column: Tag Distribution & Tag Targets Widget
        bento_right = ctk.CTkFrame(bento_row, fg_color="transparent")
        bento_right.grid(row=0, column=1, sticky="nsew", padx=(6, 6))

        self.tag_widget = TagDistributionWidget(bento_right)
        real_tags = self.data_manager.get_tag_distribution()
        tag_progress = self.data_manager.get_tag_monthly_progress()
        self.tag_widget.set_data(real_tags, tag_progress)
        self.tag_widget.pack(fill="both", expand=True)

        return view

    def _refresh_insights_data(self):
        if not hasattr(self, "insights_cards"):
            return
        trend = self.data_manager.get_focus_trend_summary()
        period_trends = self.data_manager.get_period_trends()
        tasks = self.data_manager.get_tasks(include_completed=True)
        completed_tasks_count = sum(1 for t in tasks if t.get("completed"))
        history = self.data_manager.data.get("history", [])
        hist_min = sum(h.get("duration_min", 0) for h in history if h.get("type") == "focus")
        task_pomos = sum(t.get("pomodoros", 0) for t in tasks)
        dur_min = self.settings.get("focus_duration_min", 25)
        total_focus_min = hist_min if hist_min > 0 else (task_pomos * dur_min)
        total_hours = total_focus_min / 60.0
        streak_days = trend.get("streak_days", 0)

        wow_pct = period_trends.get("wow_pct", 0.0)
        wow_symbol = "↑" if wow_pct >= 0 else "↓"
        wow_text = f"{wow_symbol} {abs(wow_pct):.1f}% vs last week"

        self.insights_cards[0][1].configure(text=f"{total_hours:.1f} hrs")
        self.insights_cards[0][2].configure(
            text=wow_text,
            text_color=TOMATO_ACCENT if "↑" in wow_text else "#A3A3A3"
        )

        self.insights_cards[1][1].configure(text=f"{completed_tasks_count}")
        self.insights_cards[1][2].configure(text=f"{len(tasks) - completed_tasks_count} active in queue")

        self.insights_cards[2][1].configure(text=f"{streak_days} Days")

        # Update Target Progress Widget
        if hasattr(self, "target_widget"):
            target_data = self.data_manager.get_target_progress()
            self.target_widget.set_data(target_data)

        # Update Monthly Heatmap Widget
        if hasattr(self, "heatmap_widget"):
            heatmap_data = self.data_manager.get_monthly_heatmap_data()
            self.heatmap_widget.set_data(heatmap_data)

        # Update Weekly Activity Chart
        if hasattr(self, "weekly_chart"):
            week_values, today_idx = self.data_manager.get_weekly_activity_mon_sun()
            self.weekly_chart.set_data(week_values, today_idx)

        # Update Tag Distribution & Tag Targets Widget
        if hasattr(self, "tag_widget"):
            real_tags = self.data_manager.get_tag_distribution()
            tag_progress = self.data_manager.get_tag_monthly_progress()
            self.tag_widget.set_data(real_tags, tag_progress)

    # =========================================================================
    # TAB 4: SETTINGS VIEW (Minimalist Dark Mode)
    # =========================================================================
    def _build_settings_view(self) -> ctk.CTkFrame:
        view = ctk.CTkFrame(self.main_container, fg_color="#121212", corner_radius=16, border_width=0)
        view.grid_columnconfigure(0, weight=1)

        # 1. Stark white 'Settings' header at top left
        header_frame = ctk.CTkFrame(view, fg_color="transparent")
        header_frame.pack(fill="x", padx=28, pady=(24, 16))

        ctk.CTkLabel(
            header_frame,
            text="Settings",
            font=ctk.CTkFont(family="Segoe UI", size=24, weight="bold"),
            text_color="#FFFFFF"
        ).pack(side="left")

        # Scrollable container for settings rows
        content = ctk.CTkScrollableFrame(
            view,
            fg_color="transparent",
            scrollbar_fg_color="transparent",
            scrollbar_button_color="#333333",
            scrollbar_button_hover_color="#444444"
        )
        content.pack(fill="both", expand=True, padx=4, pady=(0, 20))
        try:
            content._scrollbar.configure(width=4)
        except Exception:
            pass

        # Helper to create a clean minimalist row with subtle #2A2A2A bottom divider
        def _add_setting_row(parent, title: str, subtitle: str, widget_factory):
            row = ctk.CTkFrame(parent, fg_color="transparent")
            row.pack(fill="x", padx=28, pady=12)

            info = ctk.CTkFrame(row, fg_color="transparent")
            info.pack(side="left", fill="y")

            lbl_t = ctk.CTkLabel(
                info,
                text=title,
                font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
                text_color="#FFFFFF"
            )
            lbl_t.pack(anchor="w")

            lbl_s = ctk.CTkLabel(
                info,
                text=subtitle,
                font=ctk.CTkFont(family="Segoe UI", size=11),
                text_color="#737373"
            )
            lbl_s.pack(anchor="w", pady=(1, 0))

            ctrl = widget_factory(row)
            ctrl.pack(side="right")

            divider = ctk.CTkFrame(parent, height=1, fg_color="#2A2A2A")
            divider.pack(fill="x", padx=28)
            return row

        # Helper for small inline duration stepper
        def _make_stepper(setting_key: str, default_val: int, min_val: int = 1, max_val: int = 60, step: int = 1, unit: str = "min"):
            def _factory(parent):
                stepper_frame = ctk.CTkFrame(parent, fg_color="#181818", corner_radius=6, border_width=1, border_color="#2A2A2A", height=32)

                val = self.settings.get(setting_key, default_val)

                val_label = ctk.CTkLabel(
                    stepper_frame,
                    text=f"{val} {unit}",
                    font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
                    text_color="#FFFFFF",
                    width=58
                )

                def _step(delta: int):
                    nonlocal val
                    new_v = max(min_val, min(max_val, val + delta))
                    if new_v != val:
                        val = new_v
                        val_label.configure(text=f"{val} {unit}")
                        self.data_manager.update_settings(**{setting_key: val})
                        self.settings = self.data_manager.get_settings()
                        if unit == "min" and not self.is_running:
                            if "focus" in setting_key and self.timer_mode == "focus":
                                self.set_timer_mode("focus")
                            elif "short" in setting_key and self.timer_mode == "short_break":
                                self.set_timer_mode("short_break")
                            elif "long" in setting_key and self.timer_mode == "long_break":
                                self.set_timer_mode("long_break")

                btn_minus = ctk.CTkButton(
                    stepper_frame,
                    text="−",
                    width=26,
                    height=28,
                    font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
                    fg_color="transparent",
                    hover_color="#282828",
                    text_color="#A3A3A3",
                    corner_radius=4,
                    command=lambda: _step(-step)
                )
                btn_minus.pack(side="left", padx=(2, 1))

                val_label.pack(side="left", padx=2)

                btn_plus = ctk.CTkButton(
                    stepper_frame,
                    text="+",
                    width=26,
                    height=28,
                    font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
                    fg_color="transparent",
                    hover_color="#282828",
                    text_color="#A3A3A3",
                    corner_radius=4,
                    command=lambda: _step(step)
                )
                btn_plus.pack(side="left", padx=(1, 2))

                return stepper_frame
            return _factory

        # Helper for minimalist tomato-red toggle switch
        def _make_toggle(setting_key: str, default_val: bool):
            def _factory(parent):
                switch = ctk.CTkSwitch(
                    parent,
                    text="",
                    onvalue=True,
                    offvalue=False,
                    fg_color="#262626",
                    progress_color=TOMATO_ACCENT,
                    button_color="#FFFFFF",
                    button_hover_color="#E0E0E0",
                    width=46,
                    height=24
                )
                if self.settings.get(setting_key, default_val):
                    switch.select()
                else:
                    switch.deselect()

                def _toggle():
                    val = bool(switch.get())
                    self.data_manager.update_settings(**{setting_key: val})
                    self.settings = self.data_manager.get_settings()

                switch.configure(command=_toggle)
                return switch
            return _factory

        # Section 1: TIMER CONFIGURATION
        ctk.CTkLabel(
            content,
            text="TIMER CONFIGURATION",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            text_color="#737373"
        ).pack(anchor="w", padx=28, pady=(12, 4))

        _add_setting_row(
            content,
            "Focus Session",
            "Duration of continuous deep work interval (default: 25 min)",
            _make_stepper("focus_duration_min", 25, 1, 90, 5)
        )

        _add_setting_row(
            content,
            "Short Break",
            "Short recovery interval between sessions (default: 5 min)",
            _make_stepper("short_break_min", 5, 1, 30, 1)
        )

        _add_setting_row(
            content,
            "Long Break",
            "Extended break interval after completing 4 sessions (default: 15 min)",
            _make_stepper("long_break_min", 15, 1, 60, 5)
        )

        _add_setting_row(
            content,
            "Weekly Focus Target",
            "Target focus hours per week for productivity accountability (default: 20 hrs)",
            _make_stepper("weekly_target_hours", 20, 5, 80, 5, unit="hrs")
        )

        _add_setting_row(
            content,
            "Monthly Focus Target",
            "Target focus hours per calendar month (default: 80 hrs)",
            _make_stepper("monthly_target_hours", 80, 20, 300, 10, unit="hrs")
        )

        # Section 2: NOTIFICATION TOGGLES
        ctk.CTkLabel(
            content,
            text="NOTIFICATION TOGGLES",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            text_color="#737373"
        ).pack(anchor="w", padx=28, pady=(22, 4))

        _add_setting_row(
            content,
            "Sound Alarms",
            "Play melodic Windows chime when a timer hits 00:00",
            _make_toggle("sound_enabled", True)
        )

        _add_setting_row(
            content,
            "Desktop Notifications",
            "Display in-app toast alerts upon session completion",
            _make_toggle("notifications_enabled", True)
        )

        # Section 3: TAG MANAGEMENT
        ctk.CTkLabel(
            content,
            text="TAG MANAGEMENT",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            text_color="#737373"
        ).pack(anchor="w", padx=28, pady=(22, 4))

        tag_input_frame = ctk.CTkFrame(content, fg_color="transparent")
        tag_input_frame.pack(fill="x", padx=28, pady=(8, 10))

        self.new_tag_entry = ctk.CTkEntry(
            tag_input_frame,
            placeholder_text="Add new tag (e.g. Testing)...",
            placeholder_text_color="#666666",
            text_color="#FFFFFF",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            height=32,
            width=240,
            fg_color="#181818",
            border_width=1,
            border_color="#2A2A2A",
            corner_radius=6
        )
        self.new_tag_entry.pack(side="left", padx=(0, 8))
        self.new_tag_entry.bind("<Return>", lambda e: self._handle_add_custom_tag())

        add_tag_btn = ctk.CTkButton(
            tag_input_frame,
            text="+ Add Tag",
            width=80,
            height=32,
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            fg_color=TOMATO_ACCENT,
            hover_color=TOMATO_HOVER,
            corner_radius=6,
            command=self._handle_add_custom_tag
        )
        add_tag_btn.pack(side="left")

        # Container for small pill-shaped tags
        self.tag_pills_container = ctk.CTkFrame(content, fg_color="transparent")
        self.tag_pills_container.pack(fill="x", padx=28, pady=(4, 12))
        self._render_settings_tag_pills()

        # Monthly Tag Targets Section
        ctk.CTkLabel(
            content,
            text="MONTHLY TAG TARGETS (HOURS)",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            text_color="#737373"
        ).pack(anchor="w", padx=28, pady=(18, 4))

        self.tag_targets_container = ctk.CTkFrame(content, fg_color="transparent")
        self.tag_targets_container.pack(fill="x", padx=28, pady=(4, 12))
        self._render_tag_targets_settings()

        tag_divider = ctk.CTkFrame(content, height=1, fg_color="#2A2A2A")
        tag_divider.pack(fill="x", padx=28)

        # Section 4: DATA MANAGEMENT
        ctk.CTkLabel(
            content,
            text="DATA MANAGEMENT",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            text_color="#737373"
        ).pack(anchor="w", padx=28, pady=(22, 4))

        def _make_clear_btn(parent):
            return ctk.CTkButton(
                parent,
                text="Clear All Data",
                font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
                fg_color="transparent",
                hover_color="#2D1113",   # Subtle dark-red background on hover (hover:bg-red-900/30)
                border_width=1,
                border_color="#552224",
                text_color="#FF6B6B",
                corner_radius=6,
                height=32,
                width=124,
                command=self._confirm_clear_all_data
            )

        _add_setting_row(
            content,
            "Reset Local Storage",
            "Wipe all custom tasks, session logs, and daily streaks back to default",
            _make_clear_btn
        )

        return view

    def _handle_add_custom_tag(self):
        if not hasattr(self, "new_tag_entry"):
            return
        tag_text = self.new_tag_entry.get().strip()
        if not tag_text:
            return

        if self.data_manager.add_tag(tag_text):
            self.new_tag_entry.delete(0, "end")
            self._refresh_tag_options()
            self._render_settings_tag_pills()
            self._render_tag_targets_settings()

    def _handle_delete_custom_tag(self, tag_name: str):
        if self.data_manager.delete_tag(tag_name):
            self._refresh_tag_options()
            self._render_settings_tag_pills()
            self._render_tag_targets_settings()

    def _render_settings_tag_pills(self):
        if not hasattr(self, "tag_pills_container"):
            return

        for child in self.tag_pills_container.winfo_children():
            child.destroy()

        current_tags = self.data_manager.get_available_tags()
        if not current_tags:
            lbl = ctk.CTkLabel(
                self.tag_pills_container,
                text="No custom tags available. Add one above!",
                font=ctk.CTkFont(family="Segoe UI", size=11),
                text_color="#555555"
            )
            lbl.pack(anchor="w", pady=4)
            return

        flow_frame = ctk.CTkFrame(self.tag_pills_container, fg_color="transparent")
        flow_frame.pack(fill="x")

        for tag in current_tags:
            pill = ctk.CTkFrame(
                flow_frame,
                fg_color="#181818",
                corner_radius=6,
                border_width=1,
                border_color="#2A2A2A",
                height=28
            )
            pill.pack(side="left", padx=(0, 8), pady=4)

            lbl = ctk.CTkLabel(
                pill,
                text=tag,
                font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
                text_color="#FFFFFF"
            )
            lbl.pack(side="left", padx=(8, 4), pady=3)

            del_x = ctk.CTkButton(
                pill,
                text="✕",
                width=18,
                height=18,
                font=ctk.CTkFont(family="Segoe UI", size=9),
                fg_color="transparent",
                hover_color="#2D1113",
                text_color="#737373",
                corner_radius=3,
                command=lambda t=tag: self._handle_delete_custom_tag(t)
            )
            del_x.pack(side="left", padx=(0, 4), pady=3)
            del_x.bind("<Enter>", lambda e, b=del_x: b.configure(text_color="#EF4444"))
            del_x.bind("<Leave>", lambda e, b=del_x: b.configure(text_color="#737373"))

    def _refresh_tag_options(self):
        tags = self.data_manager.get_available_tags()
        display_values = tags if tags else ["#General"]
        if hasattr(self, "tag_selector"):
            self.tag_selector.configure(values=display_values)
            if self.tag_selector.get() not in tags:
                self.tag_selector.set(display_values[0])
        if hasattr(self, "backlog_tag_selector"):
            self.backlog_tag_selector.configure(values=display_values)
            if self.backlog_tag_selector.get() not in tags:
                self.backlog_tag_selector.set(display_values[0])

    def _confirm_clear_all_data(self):
        # 1. Wipe local storage file and reset data_manager
        self.data_manager.clear_all_data()

        # 2. Explicitly setState for all global variables back to empty/zero
        self.settings = self.data_manager.get_settings()
        self.active_task = None
        self.pomodoro_cycle_count = 1
        if self.timer_job:
            self.after_cancel(self.timer_job)
            self.timer_job = None
        self.is_running = False
        self.timer_mode = "focus"
        self.time_remaining = self.settings.get("focus_duration_min", 25) * 60
        self.total_duration = self.time_remaining
        if hasattr(self, "btn_start"):
            self.btn_start.configure(text="▶", text_color="#A3A3A3")

        # 3. Explicitly update all UI views immediately without needing restart
        self._render_tasks_list()
        self._update_sidebar_stats()
        self._update_active_task_banner()
        self._update_timer_display()
        self._refresh_tag_options()

        if hasattr(self, "insights_view"):
            self._refresh_insights_data()
        if hasattr(self, "tag_pills_container"):
            self._render_settings_tag_pills()
        if hasattr(self, "brain_dump_view"):
            self._render_brain_dump_view()

        ToastBanner(
            self,
            title="Data Cleared",
            message="All tasks, history, and statistics have been reset.",
            color="#991B1B"
        )

    # =========================================================================
    # TAB 5: BRAIN DUMP VIEW (Masonry / Vertical List & Promotion Workflow)
    # =========================================================================
    def _build_brain_dump_view(self) -> ctk.CTkFrame:
        view = ctk.CTkFrame(self.main_container, fg_color="#121212", corner_radius=16, border_width=0)
        view.grid_columnconfigure(0, weight=1)
        view.grid_rowconfigure(1, weight=1)

        # 1. Header
        header_frame = ctk.CTkFrame(view, fg_color="transparent")
        header_frame.grid(row=0, column=0, sticky="ew", padx=28, pady=(24, 16))

        title_lbl = ctk.CTkLabel(
            header_frame,
            text="Brain Dump",
            font=ctk.CTkFont(family="Segoe UI", size=24, weight="bold"),
            text_color="#FFFFFF"
        )
        title_lbl.pack(side="left")

        sub_lbl = ctk.CTkLabel(
            header_frame,
            text="Raw thoughts & quick captures. Promote to Backlog when ready to schedule.",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color="#737373"
        )
        sub_lbl.pack(side="left", padx=16, pady=(6, 0))

        self.brain_dump_count_lbl = ctk.CTkLabel(
            header_frame,
            text="0 thoughts",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            text_color="#737373"
        )
        self.brain_dump_count_lbl.pack(side="right")

        # 2. Scrollable container for thoughts
        self.brain_dump_scroll = ctk.CTkScrollableFrame(
            view,
            fg_color="transparent",
            scrollbar_fg_color="transparent",
            scrollbar_button_color="#333333",
            scrollbar_button_hover_color="#444444"
        )
        self.brain_dump_scroll.grid(row=1, column=0, sticky="nsew", padx=24, pady=(0, 20))
        try:
            self.brain_dump_scroll._scrollbar.configure(width=4)
        except Exception:
            pass

        self._render_brain_dump_view()
        return view

    def _render_brain_dump_view(self):
        if not hasattr(self, "brain_dump_scroll"):
            return

        for child in self.brain_dump_scroll.winfo_children():
            child.destroy()

        dumps = self.data_manager.get_brain_dumps()
        count_str = f"{len(dumps)} thought{'s' if len(dumps) != 1 else ''}"
        if hasattr(self, "brain_dump_count_lbl"):
            self.brain_dump_count_lbl.configure(text=count_str)

        if not dumps:
            empty_lbl = ctk.CTkLabel(
                self.brain_dump_scroll,
                text="No thoughts captured yet.\nPress Ctrl + Space anytime to brain dump without losing focus.",
                font=ctk.CTkFont(family="Segoe UI", size=13),
                text_color="#666666",
                justify="center"
            )
            empty_lbl.pack(pady=60)
            return

        for dump in dumps:
            card = ctk.CTkFrame(
                self.brain_dump_scroll,
                fg_color="#1A1A1A",
                corner_radius=8,
                border_width=1,
                border_color="#262626"
            )
            card.pack(fill="x", pady=5, padx=2)

            # Thought Text
            text_lbl = ctk.CTkLabel(
                card,
                text=dump.get("text", ""),
                font=ctk.CTkFont(family="Segoe UI", size=13),
                text_color="#FFFFFF",
                wraplength=700,
                justify="left",
                anchor="w"
            )
            text_lbl.pack(fill="x", padx=16, pady=(12, 6))

            # Bottom Row: Timestamp (Left) and Action Buttons (Right)
            bottom_row = ctk.CTkFrame(card, fg_color="transparent")
            bottom_row.pack(fill="x", padx=16, pady=(0, 10))

            # Format timestamp
            ts_str = dump.get("timestamp", "")
            formatted_time = ts_str[:16].replace("T", "  ")
            try:
                dt = datetime.fromisoformat(ts_str)
                formatted_time = dt.strftime("%b %d, %Y  •  %I:%M %p")
            except Exception:
                pass

            time_lbl = ctk.CTkLabel(
                bottom_row,
                text=formatted_time,
                font=ctk.CTkFont(family="Segoe UI", size=10),
                text_color="#666666"
            )
            time_lbl.pack(side="left")

            actions_frame = ctk.CTkFrame(bottom_row, fg_color="transparent")
            actions_frame.pack(side="right")

            # Promote Icon Button (Arrow Right / Promote to Task)
            btn_promote = ctk.CTkButton(
                actions_frame,
                text="→ Promote to Task",
                width=115,
                height=24,
                font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
                fg_color="#242424",
                hover_color=TOMATO_ACCENT,
                text_color="#888888",
                corner_radius=4,
                command=lambda did=dump["id"]: self._handle_promote_dump(did)
            )
            btn_promote.pack(side="left", padx=(0, 8))

            # Trash Icon Button (Delete)
            btn_trash = ctk.CTkButton(
                actions_frame,
                text="🗑",
                width=24,
                height=24,
                font=ctk.CTkFont(family="Segoe UI", size=11),
                fg_color="transparent",
                hover_color="#2D1113",
                text_color="#555555",
                corner_radius=4,
                command=lambda did=dump["id"]: self._handle_delete_dump(did)
            )
            btn_trash.pack(side="left")

            # Hover actions reveal styling
            def _card_enter(e, p=btn_promote, tr=btn_trash):
                p.configure(text_color="#FFFFFF")
                tr.configure(text_color="#888888")

            def _card_leave(e, p=btn_promote, tr=btn_trash):
                p.configure(text_color="#888888")
                tr.configure(text_color="#555555")

            btn_trash.bind("<Enter>", lambda e, b=btn_trash: b.configure(text_color="#EF4444"))
            btn_trash.bind("<Leave>", lambda e, b=btn_trash: b.configure(text_color="#888888"))

            for w in [card, text_lbl, bottom_row, time_lbl]:
                w.bind("<Enter>", _card_enter, add="+")
                w.bind("<Leave>", _card_leave, add="+")

    def _handle_delete_dump(self, dump_id: str):
        self.data_manager.delete_brain_dump(dump_id)
        self._render_brain_dump_view()

    def _handle_promote_dump(self, dump_id: str):
        new_task = self.data_manager.promote_brain_dump(dump_id)
        self._render_brain_dump_view()
        if hasattr(self, "planner_view"):
            self._render_planner_view()
        if new_task:
            ToastBanner(
                self,
                title="📋 Promoted to Backlog",
                message=f"Converted '{new_task.get('title', '')[:30]}' to task in Backlog.",
                color=TOMATO_ACCENT,
                duration_ms=2500
            )

    def _update_sidebar_stats(self):
        today = self.data_manager.get_today_stats()
        trend = self.data_manager.get_focus_trend_summary()
        self.streak_label.configure(text=f"🔥 Streak: {trend['streak_days']} day{'s' if trend['streak_days'] != 1 else ''}")
        self.today_pomo_label.configure(text=f"🍅 Today: {today['pomodoro_count']} sessions ({today['focus_minutes']}m)")

    def _on_closing(self):
        if self.timer_job:
            self.after_cancel(self.timer_job)
        self.destroy()


if __name__ == "__main__":
    app = FocusFlowApp()
    app.mainloop()
