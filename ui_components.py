"""FocusFlow UI Components - Dedicated Dark Mode Theme with Tomato Accent (#FF5252).
Features:
- CircularProgress: Apple Watch style circular dial with rounded caps and mode badges
- HistoryChartCanvas: Vector bar chart with horizontal grid lines and tomato bar styling
- TaskCard: Rounded-XL card with category color-coding, mini pomodoro dots, and active focus glow
"""

import math
import tkinter as tk
import customtkinter as ctk
from typing import Callable, Optional, Dict, Any, List, Tuple
from data_manager import DataManager

# Design Tokens & Palette (Minimalist Dark Theme)
TOMATO_ACCENT = "#FF5252"  # Crisp tomato red accent
TOMATO_HOVER = "#E03E3E"
TOMATO_LIGHT = "#FF6B6B"
TRACK_INACTIVE = "#2A2A2A"  # Inactive dark gray track

CATEGORY_THEMES = {
    "Work": {"bg": "#1E293B", "text": "#60A5FA"},
    "Study": {"bg": "#2E1065", "text": "#C084FC"},
    "Project": {"bg": "#064E3B", "text": "#34D399"},
    "Personal": {"bg": "#451A03", "text": "#FBBF24"},
    "Admin": {"bg": "#1E222A", "text": "#94A3B8"},
}
DEFAULT_CAT_THEME = {"bg": "#1E222A", "text": "#94A3B8"}


class CircularProgress(ctk.CTkFrame):
    """Minimalist circular progress dial with a thin, crisp line and pure white timer."""

    def __init__(self, master, size: int = 280, thickness: int = 6, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.size = size
        self.thickness = thickness
        self.progress = 1.0
        self.color = TOMATO_ACCENT
        self.time_text = "25:00"
        self.mode_text = "FOCUS"
        self.cycle_text = "Session 1 of 4"

        self.canvas = tk.Canvas(
            self,
            width=self.size,
            height=self.size,
            bg="#121212",
            highlightthickness=0,
            bd=0
        )
        self.canvas.pack(padx=6, pady=6)
        self.redraw()

    def set_appearance(self, progress: float, time_str: str, mode_str: str,
                       cycle_str: str, color: str = TOMATO_ACCENT) -> None:
        self.progress = max(0.0, min(1.0, progress))
        self.time_text = time_str
        self.mode_text = mode_str
        self.cycle_text = cycle_str
        self.color = color
        self.redraw()

    def redraw(self) -> None:
        self.canvas.delete("all")
        self.canvas.configure(bg="#121212")

        center = self.size / 2
        radius = center - self.thickness - 12
        x0 = center - radius
        y0 = center - radius
        x1 = center + radius
        y1 = center + radius

        text_primary = "#FFFFFF"   # Stark pure white
        text_secondary = "#737373" # Neutral muted
        track_bg = TRACK_INACTIVE  # Very dark gray (#2A2A2A)

        # Background inactive track ring (thin crisp line)
        self.canvas.create_oval(
            x0, y0, x1, y1,
            outline=track_bg,
            width=self.thickness
        )

        # Active progress arc:
        # Starts at 12 o'clock (start=90) and smoothly empties counter-clockwise
        # based on percentage of time remaining (progress = timeRemaining / totalSessionTime)
        extent = self.progress * 359.99
        if abs(extent) > 0.5:
            self.canvas.create_arc(
                x0, y0, x1, y1,
                start=90,
                extent=extent,
                style=tk.ARC,
                outline=self.color,
                width=self.thickness
            )

        # Top Mode Text
        self.canvas.create_text(
            center, center - 52,
            text=self.mode_text.upper(),
            font=("Segoe UI", 10, "bold"),
            fill=self.color
        )

        # Stark, clean, large pure white central timer
        self.canvas.create_text(
            center, center - 2,
            text=self.time_text,
            font=("Segoe UI", 48, "bold"),
            fill=text_primary
        )

        # Session metadata below the time
        self.canvas.create_text(
            center, center + 46,
            text=self.cycle_text,
            font=("Segoe UI", 11),
            fill=text_secondary
        )


class MinimalWeeklyChart(ctk.CTkFrame):
    """Weekly Activity Bar Chart widget representing focus hours from Monday to Sunday.
    Uses thin vertical bars, highlighting Today in tomato-red (#FF5252) and others in muted gray (#333333)."""

    def __init__(self, master, height: int = 180, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.chart_height = height
        self.week_days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        # Default focus hours per day (Mon - Sun) is all zeroes
        self.values = [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
        # Today's index (0=Mon, 6=Sun)
        self.today_idx = datetime.now().weekday() if "datetime" in globals() else 4

        self.canvas = tk.Canvas(
            self,
            height=self.chart_height,
            bg="#161616",
            highlightthickness=0,
            bd=0
        )
        self.canvas.pack(fill="both", expand=True, padx=12, pady=10)
        self.canvas.bind("<Configure>", lambda e: self.redraw())

    def set_data(self, day_values: List[float], today_idx: Optional[int] = None):
        if day_values and len(day_values) == 7:
            self.values = day_values
        if today_idx is not None:
            self.today_idx = today_idx
        self.redraw()

    def redraw(self):
        self.canvas.delete("all")
        width = self.canvas.winfo_width()
        if width <= 20:
            return

        self.canvas.configure(bg="#161616")

        margin_bottom = 30
        margin_top = 26
        margin_side = 24
        usable_height = self.chart_height - margin_top - margin_bottom
        usable_width = width - (2 * margin_side)

        max_val = max(self.values) if max(self.values) > 0 else 4.0
        if max_val < 4.0:
            max_val = 4.0

        slot_width = usable_width / 7.0
        bar_width = 14  # Thin minimalist vertical bar

        base_y = self.chart_height - margin_bottom

        # Subtle bottom baseline
        self.canvas.create_line(
            margin_side, base_y, width - margin_side, base_y,
            fill="#2A2A2A", width=1
        )

        for i, day in enumerate(self.week_days):
            val = self.values[i]
            x_center = margin_side + (i * slot_width) + (slot_width / 2.0)
            x0 = x_center - (bar_width / 2.0)
            x1 = x_center + (bar_width / 2.0)

            bar_h = (val / max_val) * usable_height
            y_top = base_y - bar_h

            is_today = (i == self.today_idx)
            bar_color = TOMATO_ACCENT if is_today else "#333333"

            if val > 0:
                self.canvas.create_rectangle(
                    x0, y_top, x1, base_y,
                    fill=bar_color, outline="", width=0
                )
                val_text = f"{val:.1f}h" if val >= 1.0 else f"{int(val*60)}m"
                self.canvas.create_text(
                    x_center, y_top - 9,
                    text=val_text,
                    font=("Segoe UI", 8, "bold" if is_today else "normal"),
                    fill="#FFFFFF" if is_today else "#666666"
                )
            else:
                self.canvas.create_oval(
                    x_center - 2, base_y - 4, x_center + 2, base_y,
                    fill="#2A2A2A", outline=""
                )

            lbl_color = TOMATO_ACCENT if is_today else "#737373"
            self.canvas.create_text(
                x_center, base_y + 14,
                text=day,
                font=("Segoe UI", 9, "bold" if is_today else "normal"),
                fill=lbl_color
            )


class TargetProgressWidget(ctk.CTkFrame):
    """Bento widget displaying weekly and monthly focus target progress bars."""

    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color="#161616", corner_radius=12, border_width=1, border_color="#2A2A2A", **kwargs)

        header_row = ctk.CTkFrame(self, fg_color="transparent")
        header_row.pack(fill="x", padx=16, pady=(14, 10))

        ctk.CTkLabel(
            header_row,
            text="FOCUS TARGETS & RETROSPECTIVE",
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            text_color="#737373"
        ).pack(side="left")

        content = ctk.CTkFrame(self, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=16, pady=(0, 14))

        # --- Weekly Target ---
        w_top = ctk.CTkFrame(content, fg_color="transparent")
        w_top.pack(fill="x", pady=(2, 2))

        ctk.CTkLabel(
            w_top,
            text="Weekly Focus Target",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            text_color="#FFFFFF"
        ).pack(side="left")

        self.lbl_week_val = ctk.CTkLabel(
            w_top,
            text="0.0 / 20.0 hrs (0%)",
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            text_color="#FFFFFF"
        )
        self.lbl_week_val.pack(side="right")

        self.bar_week = ctk.CTkProgressBar(
            content,
            height=7,
            fg_color="#222222",
            progress_color=TOMATO_ACCENT,
            corner_radius=3
        )
        self.bar_week.pack(fill="x", pady=(2, 4))
        self.bar_week.set(0.0)

        self.lbl_week_sub = ctk.CTkLabel(
            content,
            text="20.0 hrs remaining this week",
            font=ctk.CTkFont(family="Segoe UI", size=10),
            text_color="#737373"
        )
        self.lbl_week_sub.pack(anchor="w", pady=(0, 10))

        # Divider
        ctk.CTkFrame(content, height=1, fg_color="#222222").pack(fill="x", pady=(0, 10))

        # --- Monthly Target ---
        m_top = ctk.CTkFrame(content, fg_color="transparent")
        m_top.pack(fill="x", pady=(2, 2))

        ctk.CTkLabel(
            m_top,
            text="Monthly Focus Target",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            text_color="#FFFFFF"
        ).pack(side="left")

        self.lbl_month_val = ctk.CTkLabel(
            m_top,
            text="0.0 / 80.0 hrs (0%)",
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            text_color="#FFFFFF"
        )
        self.lbl_month_val.pack(side="right")

        self.bar_month = ctk.CTkProgressBar(
            content,
            height=7,
            fg_color="#222222",
            progress_color=TOMATO_ACCENT,
            corner_radius=3
        )
        self.bar_month.pack(fill="x", pady=(2, 4))
        self.bar_month.set(0.0)

        self.lbl_month_sub = ctk.CTkLabel(
            content,
            text="80.0 hrs remaining this month",
            font=ctk.CTkFont(family="Segoe UI", size=10),
            text_color="#737373"
        )
        self.lbl_month_sub.pack(anchor="w")

    def set_data(self, data: Dict[str, Any]):
        w_hrs = data.get("week_hours", 0.0)
        w_tgt = data.get("weekly_target", 20.0)
        w_pct = data.get("week_pct", 0)
        w_rem = data.get("week_remaining", 0.0)

        m_hrs = data.get("month_hours", 0.0)
        m_tgt = data.get("monthly_target", 80.0)
        m_pct = data.get("month_pct", 0)
        m_rem = data.get("month_remaining", 0.0)

        self.lbl_week_val.configure(
            text=f"{w_hrs:.1f} / {w_tgt:.1f} hrs  ({w_pct}%)",
            text_color=TOMATO_ACCENT if w_pct >= 100 else "#FFFFFF"
        )
        self.bar_week.set(min(1.0, max(0.0, w_hrs / w_tgt)) if w_tgt > 0 else 0.0)
        if w_pct >= 100:
            self.lbl_week_sub.configure(text="Weekly target achieved! Outstanding focus 🎉", text_color=TOMATO_LIGHT)
        else:
            self.lbl_week_sub.configure(text=f"{w_rem:.1f} hrs left to hit your weekly target", text_color="#737373")

        self.lbl_month_val.configure(
            text=f"{m_hrs:.1f} / {m_tgt:.1f} hrs  ({m_pct}%)",
            text_color=TOMATO_ACCENT if m_pct >= 100 else "#FFFFFF"
        )
        self.bar_month.set(min(1.0, max(0.0, m_hrs / m_tgt)) if m_tgt > 0 else 0.0)
        if m_pct >= 100:
            self.lbl_month_sub.configure(text="Monthly target achieved! Goal completed 🎉", text_color=TOMATO_LIGHT)
        else:
            self.lbl_month_sub.configure(text=f"{m_rem:.1f} hrs left to hit your monthly target", text_color="#737373")


HEATMAP_COLORS = {
    0: {"bg": "#1E1E1E", "border": "#282828", "text": "#555555"},
    1: {"bg": "#4D1B1E", "border": "#612226", "text": "#E2E8F0"},
    2: {"bg": "#8A2227", "border": "#A32B31", "text": "#FFFFFF"},
    3: {"bg": "#C93238", "border": "#E03E44", "text": "#FFFFFF"},
    4: {"bg": "#FF5252", "border": "#FF7575", "text": "#FFFFFF"},
}


class MonthlyHeatmapWidget(ctk.CTkFrame):
    """GitHub-style Monthly Calendar Consistency Heatmap."""

    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color="#161616", corner_radius=12, border_width=1, border_color="#2A2A2A", **kwargs)
        self.heatmap_data: Dict[str, Any] = {}
        self.cell_boxes: List[Tuple[float, float, float, float, Dict[str, Any]]] = []

        # Header Frame with Title & Legend
        header_frame = ctk.CTkFrame(self, fg_color="transparent")
        header_frame.pack(fill="x", padx=18, pady=(14, 8))

        self.lbl_title = ctk.CTkLabel(
            header_frame,
            text="MONTHLY CONSISTENCY HEATMAP",
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            text_color="#737373"
        )
        self.lbl_title.pack(side="left")

        # Legend on right: Less [0][1][2][3][4] More
        legend_frame = ctk.CTkFrame(header_frame, fg_color="transparent")
        legend_frame.pack(side="right")

        ctk.CTkLabel(legend_frame, text="Less", font=ctk.CTkFont(family="Segoe UI", size=9), text_color="#555555").pack(side="left", padx=(0, 4))
        for lvl in range(5):
            c_info = HEATMAP_COLORS[lvl]
            sq = tk.Label(legend_frame, bg=c_info["bg"], width=1, height=1, bd=0)
            sq.pack(side="left", padx=1)
        ctk.CTkLabel(legend_frame, text="More", font=ctk.CTkFont(family="Segoe UI", size=9), text_color="#555555").pack(side="left", padx=(4, 0))

        # Canvas for interactive grid
        self.canvas = tk.Canvas(
            self,
            height=165,
            bg="#161616",
            highlightthickness=0,
            bd=0
        )
        self.canvas.pack(fill="both", expand=True, padx=14, pady=(2, 4))
        self.canvas.bind("<Configure>", lambda e: self.redraw())
        self.canvas.bind("<Motion>", self._on_mouse_move)

        # Hover tooltip / info banner
        self.lbl_tooltip = ctk.CTkLabel(
            self,
            text="Hover over any day to inspect focus hours",
            font=ctk.CTkFont(family="Segoe UI", size=10),
            text_color="#737373"
        )
        self.lbl_tooltip.pack(anchor="w", padx=18, pady=(0, 4))

        # Summary footer: Active Days • Total Hours • Daily Avg • Best Day
        self.lbl_summary = ctk.CTkLabel(
            self,
            text="",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            text_color="#A3A3A3"
        )
        self.lbl_summary.pack(anchor="w", padx=18, pady=(0, 12))

    def set_data(self, data: Dict[str, Any]):
        self.heatmap_data = data
        m_name = data.get("month_name", "").upper()
        year = data.get("year", "")
        self.lbl_title.configure(text=f"MONTHLY CONSISTENCY HEATMAP ({m_name} {year})")

        act_days = data.get("active_days", 0)
        num_days = data.get("num_days", 30)
        tot_hrs = data.get("total_hours", 0.0)
        avg_hrs = data.get("daily_avg", 0.0)
        best_day = data.get("best_day_str", "None")

        pct_act = int(round((act_days / num_days) * 100)) if num_days > 0 else 0
        summary_text = (
            f"Active: {act_days}/{num_days} days ({pct_act}%)   •   "
            f"Total: {tot_hrs:.1f} hrs   •   "
            f"Daily Avg: {avg_hrs:.1f} hrs   •   "
            f"Peak: {best_day}"
        )
        self.lbl_summary.configure(text=summary_text)
        self.redraw()

    def redraw(self):
        self.canvas.delete("all")
        self.cell_boxes = []
        if not self.heatmap_data or not self.heatmap_data.get("days"):
            return

        w = self.canvas.winfo_width()
        if w <= 50:
            return

        first_weekday = self.heatmap_data.get("first_weekday", 0)  # 0=Mon
        days = self.heatmap_data.get("days", [])

        # Weekday headers
        weekday_labels = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        col_count = 7
        cell_gap = 4
        margin_left = 12
        margin_top = 8

        # Calculate cell size based on canvas width
        usable_w = w - (margin_left * 2)
        cell_size = max(18.0, min(30.0, (usable_w - (col_count - 1) * cell_gap) / col_count))

        # Draw weekday headers
        header_y = margin_top + 8
        for col_idx, lbl in enumerate(weekday_labels):
            cx = margin_left + (col_idx * (cell_size + cell_gap)) + (cell_size / 2)
            self.canvas.create_text(
                cx, header_y,
                text=lbl,
                fill="#555555",
                font=("Segoe UI", 9, "bold")
            )

        start_grid_y = header_y + 14

        # Draw cells
        for day_obj in days:
            d_num = day_obj["day"]
            slot_idx = first_weekday + d_num - 1
            col = slot_idx % 7
            row = slot_idx // 7

            x0 = margin_left + col * (cell_size + cell_gap)
            y0 = start_grid_y + row * (cell_size + cell_gap)
            x1 = x0 + cell_size
            y1 = y0 + cell_size

            level = day_obj.get("level", 0)
            c_info = HEATMAP_COLORS.get(level, HEATMAP_COLORS[0])
            is_today = day_obj.get("is_today", False)

            outline_col = TOMATO_ACCENT if is_today else c_info["border"]
            outline_w = 2 if is_today else 1

            self.canvas.create_rectangle(
                x0, y0, x1, y1,
                fill=c_info["bg"],
                outline=outline_col,
                width=outline_w
            )

            # Day number inside cell
            self.canvas.create_text(
                (x0 + x1) / 2, (y0 + y1) / 2,
                text=str(d_num),
                fill=c_info["text"],
                font=("Segoe UI", 8 if cell_size < 24 else 9)
            )

            self.cell_boxes.append((x0, y0, x1, y1, day_obj))

    def _on_mouse_move(self, event):
        mx, my = event.x, event.y
        found = False
        for x0, y0, x1, y1, day_obj in self.cell_boxes:
            if x0 <= mx <= x1 and y0 <= my <= y1:
                d_str = day_obj["date"]
                hrs = day_obj["hours"]
                sess = day_obj["sessions"]
                today_flag = " (Today)" if day_obj.get("is_today") else ""
                status = f"📅 {d_str}{today_flag}: {hrs:.1f} hrs logged • {sess} focus session{'s' if sess != 1 else ''}"
                self.lbl_tooltip.configure(text=status, text_color="#FFFFFF")
                found = True
                break
        if not found:
            self.lbl_tooltip.configure(
                text="Hover over any day to inspect focus hours",
                text_color="#737373"
            )


class TagDistributionWidget(ctk.CTkFrame):
    """Bento widget showing focus time broken down by tag with thin horizontal progress bars."""

    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color="#161616", corner_radius=12, border_width=1, border_color="#2A2A2A", **kwargs)

        # Header
        ctk.CTkLabel(
            self,
            text="TAG DISTRIBUTION & TARGETS",
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            text_color="#737373"
        ).pack(anchor="w", padx=16, pady=(14, 10))

        self.items_container = ctk.CTkFrame(self, fg_color="transparent")
        self.items_container.pack(fill="both", expand=True)

        # Default initial data is empty
        self.set_data([])

    def set_data(self, tags_data: List[Tuple[str, int, bool]],
                 tag_targets_data: Optional[List[Dict[str, Any]]] = None):
        for child in self.items_container.winfo_children():
            child.destroy()

        active_targets = [item for item in (tag_targets_data or []) if item.get("has_target")]

        # If there are active monthly tag targets, display them first
        if active_targets:
            sec_lbl = ctk.CTkLabel(
                self.items_container,
                text="MONTHLY TAG GOALS",
                font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
                text_color="#A3A3A3"
            )
            sec_lbl.pack(anchor="w", padx=16, pady=(2, 4))

            for item in active_targets:
                tag = item.get("tag", "")
                actual = item.get("actual_hours", 0.0)
                target = item.get("target_hours", 0.0)
                pct = item.get("pct", 0)

                item_frame = ctk.CTkFrame(self.items_container, fg_color="transparent")
                item_frame.pack(fill="x", padx=16, pady=3)

                lbl_row = ctk.CTkFrame(item_frame, fg_color="transparent")
                lbl_row.pack(fill="x", pady=(0, 2))

                ctk.CTkLabel(
                    lbl_row,
                    text=tag,
                    font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
                    text_color="#FFFFFF"
                ).pack(side="left")

                ctk.CTkLabel(
                    lbl_row,
                    text=f"{actual:.1f} / {target:.1f} hrs ({pct}%)",
                    font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
                    text_color=TOMATO_ACCENT if pct >= 100 else "#A3A3A3"
                ).pack(side="right")

                bar = ctk.CTkProgressBar(
                    item_frame,
                    height=5,
                    fg_color="#222222",
                    progress_color=TOMATO_ACCENT,
                    corner_radius=3
                )
                bar.pack(fill="x")
                bar.set(min(1.0, max(0.0, actual / target)) if target > 0 else 0.0)

            # Divider between targets and distribution
            ctk.CTkFrame(self.items_container, height=1, fg_color="#2A2A2A").pack(fill="x", padx=16, pady=8)

        if not tags_data and not active_targets:
            empty_lbl = ctk.CTkLabel(
                self.items_container,
                text="No completed task tags yet",
                font=ctk.CTkFont(family="Segoe UI", size=11),
                text_color="#555555"
            )
            empty_lbl.pack(pady=28)
            return

        if tags_data:
            if active_targets:
                ctk.CTkLabel(
                    self.items_container,
                    text="OVERALL DISTRIBUTION",
                    font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
                    text_color="#A3A3A3"
                ).pack(anchor="w", padx=16, pady=(0, 4))

            for tag, pct, is_top in tags_data:
                item_frame = ctk.CTkFrame(self.items_container, fg_color="transparent")
                item_frame.pack(fill="x", padx=16, pady=3)

                lbl_row = ctk.CTkFrame(item_frame, fg_color="transparent")
                lbl_row.pack(fill="x", pady=(0, 2))

                lbl_tag = ctk.CTkLabel(
                    lbl_row,
                    text=tag,
                    font=ctk.CTkFont(family="Segoe UI", size=11),
                    text_color="#FFFFFF" if is_top else "#A3A3A3"
                )
                lbl_tag.pack(side="left")

                lbl_pct = ctk.CTkLabel(
                    lbl_row,
                    text=f"{pct}%",
                    font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
                    text_color="#FFFFFF" if is_top else "#737373"
                )
                lbl_pct.pack(side="right")

                bar_color = TOMATO_ACCENT if is_top else "#383838"
                bar = ctk.CTkProgressBar(
                    item_frame,
                    height=5,
                    fg_color="#222222",
                    progress_color=bar_color,
                    corner_radius=3
                )
                bar.pack(fill="x")
                bar.set(min(1.0, max(0.0, pct / 100.0)))

        ctk.CTkFrame(self.items_container, height=10, fg_color="transparent").pack()


# Backward compatibility alias
HistoryChartCanvas = MinimalWeeklyChart


class TaskCard(ctk.CTkFrame):
    """Minimalist compact task row with multi-tag rendering and inline isEditing state:
    - Maps over tags array to render multiple small inline tag pills.
    - Shows subtle edit pencil (✎) on hover.
    - Clicking ✎ toggles into isEditing state with active text input, multi-tag pills selector,
      Pomodoro stepper, and Escape-cancelable Save/Cancel buttons."""

    def __init__(self, master, task: Dict[str, Any],
                 on_toggle: Callable[[str], None],
                 on_focus: Callable[[Dict[str, Any]], None],
                 on_delete: Callable[[str], None],
                 on_edit: Optional[Callable[[str, str, List[str], int], None]] = None,
                 get_available_tags: Optional[Callable[[], List[str]]] = None,
                 is_active: bool = False, **kwargs):
        super().__init__(master, fg_color="transparent", corner_radius=0, **kwargs)
        self.task = task
        self.on_toggle = on_toggle
        self.on_focus = on_focus
        self.on_delete = on_delete
        self.on_edit = on_edit
        self.get_available_tags = get_available_tags or (lambda: ["#Firmware", "#Automation", "#DevOps"])
        self.is_active = is_active
        self.is_editing = False

        self.row_frame = None
        self.edit_frame = None

        self.render_normal_mode()

    def render_normal_mode(self):
        if self.edit_frame:
            try:
                self.edit_frame.destroy()
            except Exception:
                pass
            self.edit_frame = None

        if self.row_frame:
            try:
                self.row_frame.destroy()
            except Exception:
                pass

        is_completed = self.task.get("completed", False)
        row_bg = "#1A1A1A" if self.is_active else "transparent"
        self.row_frame = ctk.CTkFrame(self, fg_color=row_bg, corner_radius=4, height=36)
        self.row_frame.pack(fill="x", padx=1, pady=(1, 1))

        # Forced 4px Solid Left Border (active state)
        border_color = TOMATO_ACCENT if self.is_active else "#121212"
        self.left_bar = tk.Frame(
            self.row_frame,
            width=4,
            bg=border_color,
            bd=0,
            highlightthickness=0
        )
        self.left_bar.pack(side="left", fill="y", padx=(0, 8), pady=0)

        # 1. Circular Checkbox
        self.check_var = ctk.BooleanVar(value=is_completed)
        self.checkbox = ctk.CTkCheckBox(
            self.row_frame,
            text="",
            variable=self.check_var,
            width=18,
            checkbox_width=16,
            checkbox_height=16,
            corner_radius=8,
            border_width=1.5,
            border_color="#404040",
            fg_color=TOMATO_ACCENT,
            hover_color=TOMATO_HOVER,
            command=self._handle_toggle
        )
        self.checkbox.pack(side="left", padx=(0, 8), pady=5)

        # 2. Pure White Task Title
        self.title_font = ctk.CTkFont(family="Segoe UI", size=13, overstrike=is_completed)
        title_color = "#555555" if is_completed else "#FFFFFF"
        self.title_label = ctk.CTkLabel(
            self.row_frame,
            text=self.task.get("title", ""),
            font=self.title_font,
            text_color=title_color,
            anchor="w"
        )
        self.title_label.pack(side="left", padx=(0, 8), pady=5)

        # 3. Multi-Tag Rendering: Map over tags array rendering multiple small inline pills
        tags_list = self.task.get("tags")
        if not tags_list:
            raw = self.task.get("category", "General")
            tags_list = [raw if raw.startswith("#") else f"#{raw}"]

        self.tag_pills = []
        for t in tags_list:
            pill = ctk.CTkLabel(
                self.row_frame,
                text=t,
                font=ctk.CTkFont(family="Segoe UI", size=10),
                text_color="#A3A3A3",
                fg_color="#1E1E1E",
                corner_radius=5,
                padx=6,
                pady=1
            )
            pill.pack(side="left", padx=(0, 5), pady=5)
            pill.bind("<Button-1>", lambda e: self.on_focus(self.task))
            self.tag_pills.append(pill)

        # Right frame for metadata, hover edit icon, and delete
        right_frame = ctk.CTkFrame(self.row_frame, fg_color="transparent")
        right_frame.pack(side="right", padx=(6, 8), pady=4)

        # 'X' Delete Icon Button (far right)
        del_btn = ctk.CTkButton(
            right_frame,
            text="✕",
            width=20,
            height=20,
            font=ctk.CTkFont(family="Segoe UI", size=11),
            fg_color="transparent",
            hover_color="#1E1E1E",
            text_color="#666666",
            corner_radius=4,
            command=lambda: self.on_delete(self.task.get("id"))
        )
        del_btn.pack(side="right", padx=(4, 0))
        del_btn.bind("<Enter>", lambda e: del_btn.configure(text_color="#EF4444"))
        del_btn.bind("<Leave>", lambda e: del_btn.configure(text_color="#666666"))

        # Subtle 'Edit' (pencil) icon that appears on hover
        self.btn_edit = ctk.CTkButton(
            right_frame,
            text="✎",
            width=20,
            height=20,
            font=ctk.CTkFont(family="Segoe UI", size=11),
            fg_color="transparent",
            hover_color="#222222",
            text_color="#666666",
            corner_radius=4,
            command=self._enter_edit_mode
        )
        self.btn_edit.pack(side="right", padx=(2, 4))
        self.btn_edit.bind("<Enter>", lambda e: self.btn_edit.configure(text_color="#FFFFFF"))
        self.btn_edit.bind("<Leave>", lambda e: self.btn_edit.configure(text_color="#666666"))

        # Pomodoro Estimate (e.g. '0/4')
        pomo_count = self.task.get("pomodoros", 0)
        target_count = self.task.get("target_pomodoros", 1)
        self.estimate_label = ctk.CTkLabel(
            right_frame,
            text=f"{pomo_count}/{target_count}",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold" if self.is_active else "normal"),
            text_color="#FFFFFF" if self.is_active else "#737373"
        )
        self.estimate_label.pack(side="right", padx=(0, 4))

        # Click to select/activate task
        for w in [self.row_frame, self.title_label, self.estimate_label, right_frame] + self.tag_pills:
            w.bind("<Button-1>", lambda e: self.on_focus(self.task))

        # Hover micro-interactions (smooth background + reveal pencil icon)
        def _hover_enter(e):
            if not self.is_active:
                self.row_frame.configure(fg_color="#181818")
            self.btn_edit.configure(text_color="#A3A3A3")

        def _hover_leave(e):
            if not self.is_active:
                self.row_frame.configure(fg_color="transparent")
            self.btn_edit.configure(text_color="#202020" if not self.is_active else "#2A2A2A")

        for w in [self.row_frame, self.title_label, self.estimate_label, right_frame] + self.tag_pills:
            w.bind("<Enter>", _hover_enter, add="+")
            w.bind("<Leave>", _hover_leave, add="+")

        # Subtle dark divider
        divider = ctk.CTkFrame(self, height=1, fg_color="#2A2A2A")
        divider.pack(fill="x", padx=4)

    def _enter_edit_mode(self):
        if self.is_editing:
            return
        self.is_editing = True

        if self.row_frame:
            self.row_frame.pack_forget()

        # Build active inline editing container
        self.edit_frame = ctk.CTkFrame(
            self,
            fg_color="#181818",
            corner_radius=8,
            border_width=1,
            border_color="#383838"
        )
        self.edit_frame.pack(fill="x", padx=1, pady=3)

        # 1. Active Text Input
        self.edit_entry = ctk.CTkEntry(
            self.edit_frame,
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color="#FFFFFF",
            fg_color="#222222",
            border_width=1,
            border_color="#333333",
            height=30
        )
        self.edit_entry.insert(0, self.task.get("title", ""))
        self.edit_entry.pack(fill="x", padx=10, pady=(8, 4))
        self.edit_entry.bind("<Return>", lambda e: self._save_edit())
        self.edit_entry.bind("<Escape>", lambda e: self._cancel_edit())
        self.edit_frame.bind("<Escape>", lambda e: self._cancel_edit())

        # 2. Multi-Tag Selector with Removable Pills
        self.edit_tags = list(self.task.get("tags") or [f"#{self.task.get('category', 'Work')}"])

        tag_row = ctk.CTkFrame(self.edit_frame, fg_color="transparent")
        tag_row.pack(fill="x", padx=10, pady=(2, 4))

        self.edit_pills_frame = ctk.CTkFrame(tag_row, fg_color="transparent")
        self.edit_pills_frame.pack(side="left", fill="x", expand=True)

        available = self.get_available_tags()
        self.edit_tag_menu = ctk.CTkOptionMenu(
            tag_row,
            values=available,
            width=85,
            height=22,
            font=ctk.CTkFont(family="Segoe UI", size=9),
            fg_color="#242424",
            button_color="#2E2E2E",
            text_color="#A3A3A3",
            corner_radius=4,
            command=self._on_edit_tag_selected
        )
        self.edit_tag_menu.set("+ Tag")
        self.edit_tag_menu.pack(side="right", padx=(4, 0))

        self._render_edit_tag_pills()

        # 3. Controls Row: Pomodoro Stepper + Cancel & Save Buttons
        controls_row = ctk.CTkFrame(self.edit_frame, fg_color="transparent")
        controls_row.pack(fill="x", padx=10, pady=(4, 8))

        self.edit_pomo = self.task.get("target_pomodoros", 1)
        stepper_frame = ctk.CTkFrame(controls_row, fg_color="#242424", corner_radius=5, height=24)
        stepper_frame.pack(side="left")

        btn_minus = ctk.CTkButton(
            stepper_frame,
            text="−",
            width=18,
            height=20,
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            fg_color="transparent",
            hover_color="#333333",
            text_color="#A3A3A3",
            command=self._decrement_edit_pomo
        )
        btn_minus.pack(side="left", padx=(2, 0))

        self.edit_pomo_label = ctk.CTkLabel(
            stepper_frame,
            text=f"{self.edit_pomo} 🍅",
            font=ctk.CTkFont(family="Segoe UI", size=9, weight="bold"),
            text_color="#FFFFFF",
            width=32
        )
        self.edit_pomo_label.pack(side="left", padx=2)

        btn_plus = ctk.CTkButton(
            stepper_frame,
            text="+",
            width=18,
            height=20,
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            fg_color="transparent",
            hover_color="#333333",
            text_color="#A3A3A3",
            command=self._increment_edit_pomo
        )
        btn_plus.pack(side="left", padx=(0, 2))

        # Save and Cancel Buttons
        btn_save = ctk.CTkButton(
            controls_row,
            text="Save",
            width=48,
            height=24,
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            fg_color=TOMATO_ACCENT,
            hover_color=TOMATO_HOVER,
            corner_radius=4,
            command=self._save_edit
        )
        btn_save.pack(side="right")

        btn_cancel = ctk.CTkButton(
            controls_row,
            text="Cancel",
            width=48,
            height=24,
            font=ctk.CTkFont(family="Segoe UI", size=10),
            fg_color="transparent",
            hover_color="#2A2A2A",
            text_color="#888888",
            corner_radius=4,
            command=self._cancel_edit
        )
        btn_cancel.pack(side="right", padx=(0, 6))

        self.edit_entry.focus()

    def _render_edit_tag_pills(self):
        for child in self.edit_pills_frame.winfo_children():
            child.destroy()

        for tag in self.edit_tags:
            pill = ctk.CTkFrame(self.edit_pills_frame, fg_color="#222222", corner_radius=4, height=20)
            pill.pack(side="left", padx=(0, 4), pady=1)

            lbl = ctk.CTkLabel(
                pill,
                text=tag,
                font=ctk.CTkFont(family="Segoe UI", size=9),
                text_color="#FFFFFF"
            )
            lbl.pack(side="left", padx=(5, 2))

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
                command=lambda t=tag: self._remove_edit_tag(t)
            )
            del_x.pack(side="left", padx=(0, 3))
            del_x.bind("<Enter>", lambda e, b=del_x: b.configure(text_color="#EF4444"))
            del_x.bind("<Leave>", lambda e, b=del_x: b.configure(text_color="#737373"))

    def _on_edit_tag_selected(self, tag_choice: str):
        if tag_choice and tag_choice != "+ Tag" and tag_choice not in self.edit_tags:
            self.edit_tags.append(tag_choice)
            self._render_edit_tag_pills()
        self.edit_tag_menu.set("+ Tag")

    def _remove_edit_tag(self, tag_to_remove: str):
        if tag_to_remove in self.edit_tags:
            self.edit_tags.remove(tag_to_remove)
            self._render_edit_tag_pills()

    def _increment_edit_pomo(self):
        if self.edit_pomo < 10:
            self.edit_pomo += 1
            self.edit_pomo_label.configure(text=f"{self.edit_pomo} 🍅")

    def _decrement_edit_pomo(self):
        if self.edit_pomo > 1:
            self.edit_pomo -= 1
            self.edit_pomo_label.configure(text=f"{self.edit_pomo} 🍅")

    def _save_edit(self):
        updated_title = self.edit_entry.get().strip()
        if not updated_title:
            return

        updated_tags = list(self.edit_tags) if self.edit_tags else [f"#{self.task.get('category', 'Work')}"]
        updated_pomo = self.edit_pomo

        self.task["title"] = updated_title
        self.task["tags"] = updated_tags
        self.task["target_pomodoros"] = updated_pomo

        if self.on_edit:
            self.on_edit(self.task.get("id"), updated_title, updated_tags, updated_pomo)

        try:
            if self.winfo_exists():
                self.is_editing = False
                self.render_normal_mode()
        except Exception:
            pass

    def _cancel_edit(self):
        try:
            if self.winfo_exists():
                self.is_editing = False
                self.render_normal_mode()
        except Exception:
            pass

    def _handle_toggle(self):
        is_done = self.check_var.get()
        if is_done:
            self.title_font.configure(overstrike=True)
            self.title_label.configure(text_color="#555555")
        else:
            self.title_font.configure(overstrike=False)
            self.title_label.configure(text_color="#FFFFFF")
        self.on_toggle(self.task.get("id"))
