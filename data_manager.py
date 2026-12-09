"""Data persistence and analytics module for the Pomodoro & Task Manager app.
Handles local storage in data.json and provides query helpers for tasks, settings, and focus history.
"""

import json
import os
import uuid
import calendar
from datetime import datetime, date, timedelta
from typing import Dict, List, Any, Optional, Tuple

DATA_FILE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data.json")

WEEKDAY_NAMES = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]

def normalize_status(val: Optional[str]) -> str:
    if not val:
        return "backlog"
    v = str(val).strip().lower()
    mapping = {
        "mon": "monday", "monday": "monday",
        "tue": "tuesday", "tuesday": "tuesday",
        "wed": "wednesday", "wednesday": "wednesday",
        "thu": "thursday", "thursday": "thursday",
        "fri": "friday", "friday": "friday",
        "sat": "saturday", "saturday": "saturday",
        "sun": "sunday", "sunday": "sunday",
        "backlog": "backlog"
    }
    return mapping.get(v, "backlog")

DEFAULT_DATA: Dict[str, Any] = {
    "settings": {
        "focus_duration_min": 25,
        "short_break_min": 5,
        "long_break_min": 15,
        "long_break_interval": 4,
        "sound_enabled": True,
        "notifications_enabled": True,
        "theme": "dark",
        "weekly_target_hours": 20,
        "monthly_target_hours": 80,
        "tag_targets_hours": {}
    },
    "categories": ["Work", "Study", "Personal", "Project", "Admin"],
    "available_tags": ["#Firmware", "#Automation", "#DevOps", "#Dump"],
    "tasks": [],
    "brain_dumps": [],
    "session_state": {
        "pomodoro_cycle_count": 1,
        "active_task_id": None
    },
    "history": []
}


class DataManager:
    def __init__(self, filepath: str = DATA_FILE_PATH):
        self.filepath = filepath
        self.data: Dict[str, Any] = {}
        self.load()

    def load(self) -> None:
        """Load data from JSON file or create initial data if absent or corrupted."""
        if os.path.exists(self.filepath):
            try:
                with open(self.filepath, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                    # Merge defaults for any missing keys
                    for key, val in DEFAULT_DATA.items():
                        if key not in loaded:
                            loaded[key] = val
                        elif isinstance(val, dict):
                            for sub_key, sub_val in val.items():
                                if sub_key not in loaded[key]:
                                    loaded[key][sub_key] = sub_val
                    # Ensure all tasks have target_pomodoros, due_date, planner_status, and tags fields
                    today_str = date.today().strftime("%Y-%m-%d")
                    for t in loaded.get("tasks", []):
                        if "target_pomodoros" not in t:
                            t["target_pomodoros"] = max(1, t.get("pomodoros", 1))
                        if "due_date" not in t:
                            created = t.get("created_at", "")
                            t["due_date"] = created[:10] if len(created) >= 10 else today_str
                        st = normalize_status(t.get("status") or t.get("planner_status", "backlog"))
                        t["status"] = st
                        t["planner_status"] = st
                        if "tags" not in t:
                            t["tags"] = [f"#{t.get('category', 'Work')}"]
                        elif isinstance(t["tags"], str):
                            t["tags"] = [t["tags"]]
                    self.data = loaded
                    return
            except Exception as e:
                print(f"[DataManager] Warning: Error loading data.json ({e}). Backing up and resetting.")
                backup_path = self.filepath + f".bak.{int(datetime.now().timestamp())}"
                try:
                    os.rename(self.filepath, backup_path)
                except Exception:
                    pass

        # If file does not exist or was corrupted
        self.data = json.loads(json.dumps(DEFAULT_DATA))
        self.save()

    def save(self) -> None:
        """Persist current state atomically to data.json."""
        temp_path = self.filepath + ".tmp"
        try:
            with open(temp_path, "w", encoding="utf-8") as f:
                json.dump(self.data, f, indent=2, ensure_ascii=False)
            if os.path.exists(self.filepath):
                os.replace(temp_path, self.filepath)
            else:
                os.rename(temp_path, self.filepath)
        except Exception as e:
            print(f"[DataManager] Error saving data: {e}")
            if os.path.exists(temp_path):
                try:
                    os.remove(temp_path)
                except Exception:
                    pass

    # --- Settings ---
    def get_settings(self) -> Dict[str, Any]:
        return self.data.get("settings", DEFAULT_DATA["settings"])

    def update_settings(self, **kwargs) -> None:
        if "settings" not in self.data:
            self.data["settings"] = {}
        for k, v in kwargs.items():
            self.data["settings"][k] = v
        self.save()

    # --- Session State Persistence ---
    def get_session_state(self) -> Dict[str, Any]:
        """Returns the serialized session state (cycle count, active task ID)."""
        return self.data.get("session_state", DEFAULT_DATA["session_state"])

    def update_session_state(self, **kwargs) -> None:
        """Atomically updates and persists the session state to data.json."""
        if "session_state" not in self.data:
            self.data["session_state"] = dict(DEFAULT_DATA["session_state"])
        for k, v in kwargs.items():
            self.data["session_state"][k] = v
        self.save()

    # --- Categories ---
    def get_categories(self) -> List[str]:
        return self.data.get("categories", ["General"])

    def add_category(self, name: str) -> bool:
        clean = name.strip()
        if not clean or clean in self.data.get("categories", []):
            return False
        self.data.setdefault("categories", []).append(clean)
        self.save()
        return True

    def delete_category(self, name: str) -> None:
        if name in self.data.get("categories", []):
            self.data["categories"].remove(name)
            # Reassign any tasks with this category to General or first category
            fallback = self.data["categories"][0] if self.data["categories"] else "General"
            for t in self.data.get("tasks", []):
                if t.get("category") == name:
                    t["category"] = fallback
            self.save()

    # --- Dynamic Available Tags ---
    def get_available_tags(self) -> List[str]:
        """Returns the list of available tags (defaulting to ['#Firmware', '#Automation', '#DevOps'])."""
        tags = self.data.get("available_tags")
        if not tags:
            tags = list(DEFAULT_DATA["available_tags"])
            self.data["available_tags"] = tags
        return tags

    def add_tag(self, tag_name: str) -> bool:
        """Adds a new custom tag, ensuring it is prefixed with '#' and saving to local storage."""
        clean = tag_name.strip()
        if not clean:
            return False
        if not clean.startswith("#"):
            clean = f"#{clean}"

        current_tags = self.get_available_tags()
        if clean in current_tags:
            return False

        current_tags.append(clean)
        self.data["available_tags"] = current_tags
        self.save()
        return True

    def delete_tag(self, tag_name: str) -> bool:
        """Removes a tag from available_tags and updates local storage."""
        clean = tag_name.strip()
        if not clean.startswith("#"):
            clean = f"#{clean}"

        current_tags = self.get_available_tags()
        if clean in current_tags:
            current_tags.remove(clean)
            self.data["available_tags"] = current_tags
            self.save()
            return True
        return False

    # --- Brain Dump Collection ---
    def get_brain_dumps(self) -> List[Dict[str, Any]]:
        """Returns the list of raw captured thoughts, completely separate from tasks."""
        return self.data.get("brain_dumps", [])

    def add_brain_dump(self, text: str) -> Dict[str, Any]:
        """Saves a raw thought into the brain_dumps collection."""
        dump = {
            "id": str(uuid.uuid4())[:8],
            "text": text.strip(),
            "timestamp": datetime.now().isoformat()
        }
        self.data.setdefault("brain_dumps", []).insert(0, dump)
        self.save()
        return dump

    def delete_brain_dump(self, dump_id: str) -> bool:
        """Removes a brain dump item from storage."""
        dumps = self.data.get("brain_dumps", [])
        for i, d in enumerate(dumps):
            if d.get("id") == dump_id:
                dumps.pop(i)
                self.save()
                return True
        return False

    def promote_brain_dump(self, dump_id: str) -> Optional[Dict[str, Any]]:
        """Converts a brain dump into a standard task in the Backlog and deletes the dump."""
        dumps = self.data.get("brain_dumps", [])
        target_dump = None
        for i, d in enumerate(dumps):
            if d.get("id") == dump_id:
                target_dump = dumps.pop(i)
                break
        if not target_dump:
            return None

        new_task = self.add_task(
            title=target_dump.get("text", ""),
            category="Work",
            tags=["#Work"],
            target_pomodoros=1,
            prepend=True,
            status="backlog",
            planner_status="backlog"
        )
        return new_task

    # --- Tasks ---
    def get_tasks(self, include_completed: bool = True) -> List[Dict[str, Any]]:
        tasks = self.data.get("tasks", [])
        if include_completed:
            return list(tasks)
        return [t for t in tasks if not t.get("completed", False)]

    def get_task_by_id(self, task_id: str) -> Optional[Dict[str, Any]]:
        for t in self.data.get("tasks", []):
            if t.get("id") == task_id:
                return t
        return None

    def add_task(self, title: str, category: str = "Work", target_pomodoros: int = 1,
                 due_date: Optional[str] = None, tags: Optional[List[str]] = None,
                 prepend: bool = True, planner_status: str = "backlog",
                 status: Optional[str] = None) -> Dict[str, Any]:
        today = date.today()
        if due_date is None or (isinstance(due_date, str) and due_date.lower() == "today"):
            resolved_due = today.strftime("%Y-%m-%d")
        elif isinstance(due_date, str) and due_date.lower() == "tomorrow":
            resolved_due = (today + timedelta(days=1)).strftime("%Y-%m-%d")
        elif isinstance(due_date, str) and due_date.lower() in ("in 2 days", "in_2_days"):
            resolved_due = (today + timedelta(days=2)).strftime("%Y-%m-%d")
        elif isinstance(due_date, str) and due_date.lower() in ("next week", "next_week"):
            resolved_due = (today + timedelta(days=7)).strftime("%Y-%m-%d")
        elif isinstance(due_date, str) and due_date.lower() in ("no date", "none", "someday", ""):
            resolved_due = None
        else:
            resolved_due = due_date

        if tags is None:
            tags = [category if category.startswith("#") else f"#{category}"]
        elif isinstance(tags, str):
            tags = [tags if tags.startswith("#") else f"#{tags}"]
        else:
            tags = [t if t.startswith("#") else f"#{t}" for t in tags if t]

        norm_status = normalize_status(status or planner_status)

        task = {
            "id": str(uuid.uuid4())[:8],
            "title": title.strip(),
            "category": category.lstrip("#"),
            "tags": tags,
            "completed": False,
            "completed_date": None,
            "completed_at": None,
            "pomodoros": 0,
            "target_pomodoros": max(1, int(target_pomodoros)),
            "due_date": resolved_due,
            "status": norm_status,
            "planner_status": norm_status,
            "created_at": datetime.now().isoformat()
        }
        if prepend:
            self.data.setdefault("tasks", []).insert(0, task)
        else:
            self.data.setdefault("tasks", []).append(task)
        self.save()
        return task

    def move_task_planner_status(self, task_id: str, new_status: str) -> bool:
        """Moves a task to a new planner status ('backlog', 'monday', etc.)."""
        norm = normalize_status(new_status)
        for t in self.data.get("tasks", []):
            if t.get("id") == task_id:
                t["status"] = norm
                t["planner_status"] = norm
                self.save()
                return True
        return False

    def auto_rollover_tasks(self) -> int:
        """Checks uncompleted tasks assigned to previous weekdays and rolls them over to today."""
        today_idx = datetime.now().weekday()  # 0 = Monday, 6 = Sunday
        today_weekday = WEEKDAY_NAMES[today_idx]
        past_weekdays = set(WEEKDAY_NAMES[:today_idx])

        rolled_over_count = 0
        for task in self.data.get("tasks", []):
            if not task.get("completed"):
                st = normalize_status(task.get("status") or task.get("planner_status", "backlog"))
                if st in past_weekdays:
                    task["status"] = today_weekday
                    task["planner_status"] = today_weekday
                    rolled_over_count += 1

        if rolled_over_count > 0:
            self.save()
        return rolled_over_count

    @staticmethod
    def get_upcoming_days_options(num_days: int = 8) -> List[Dict[str, str]]:
        """Generates friendly date options for planning the week ahead."""
        today = date.today()
        options = []
        for i in range(num_days):
            d = today + timedelta(days=i)
            iso = d.strftime("%Y-%m-%d")
            if i == 0:
                label = f"Today ({d.strftime('%a, %b %d')})"
            elif i == 1:
                label = f"Tomorrow ({d.strftime('%a, %b %d')})"
            else:
                label = d.strftime("%a, %b %d")
            options.append({"label": label, "iso": iso})

        in_2_weeks = today + timedelta(days=14)
        options.append({"label": f"In 2 Weeks ({in_2_weeks.strftime('%b %d')})", "iso": in_2_weeks.strftime("%Y-%m-%d")})
        options.append({"label": "Custom Date...", "iso": "CUSTOM"})
        options.append({"label": "No Date (Someday)", "iso": ""})
        return options

    @staticmethod
    def get_due_status(due_date_str: Optional[str], completed: bool = False) -> Dict[str, Any]:
        """Calculates friendly due status, formatted label, and status category."""
        if not due_date_str:
            return {"status": "none", "label": "No date", "tag": "none"}

        today = date.today()
        try:
            task_date = datetime.strptime(due_date_str, "%Y-%m-%d").date()
        except Exception:
            return {"status": "none", "label": due_date_str, "tag": "none"}

        delta = (task_date - today).days

        if delta < 0:
            if completed:
                return {"status": "past", "label": task_date.strftime("%b %d"), "tag": "past"}
            return {"status": "overdue", "label": f"⚠️ Overdue ({task_date.strftime('%b %d')})", "tag": "overdue"}
        elif delta == 0:
            return {"status": "today", "label": "📅 Today", "tag": "today"}
        elif delta == 1:
            return {"status": "tomorrow", "label": "🌅 Tomorrow", "tag": "tomorrow"}
        elif delta <= 7:
            return {"status": "this_week", "label": f"📆 {task_date.strftime('%a, %b %d')}", "tag": "this_week"}
        else:
            return {"status": "upcoming", "label": f"🗓 {task_date.strftime('%b %d')}", "tag": "upcoming"}

    def update_task(self, task_id: str, title: Optional[str] = None,
                    tags: Optional[List[str]] = None,
                    target_pomodoros: Optional[int] = None,
                    **kwargs) -> bool:
        for t in self.data.get("tasks", []):
            if t.get("id") == task_id:
                if title is not None and title.strip():
                    t["title"] = title.strip()
                if tags is not None:
                    clean_tags = [tag if tag.startswith("#") else f"#{tag}" for tag in tags if tag]
                    t["tags"] = clean_tags
                    if clean_tags:
                        t["category"] = clean_tags[0].lstrip("#")
                if target_pomodoros is not None:
                    t["target_pomodoros"] = max(1, int(target_pomodoros))
                for k, v in kwargs.items():
                    t[k] = v
                    if k == "completed":
                        if v:
                            t["completed_date"] = date.today().strftime("%Y-%m-%d")
                            t["completed_at"] = datetime.now().isoformat()
                        else:
                            t.pop("completed_date", None)
                            t.pop("completed_at", None)
                self.save()
                return True
        return False

    def toggle_task(self, task_id: str) -> bool:
        today_str = date.today().strftime("%Y-%m-%d")
        now_iso = datetime.now().isoformat()
        for t in self.data.get("tasks", []):
            if t.get("id") == task_id:
                is_comp = not t.get("completed", False)
                t["completed"] = is_comp
                if is_comp:
                    t["completed_date"] = today_str
                    t["completed_at"] = now_iso
                else:
                    t.pop("completed_date", None)
                    t.pop("completed_at", None)
                self.save()
                return t["completed"]
        return False

    def increment_task_pomodoro(self, task_id: str) -> int:
        for t in self.data.get("tasks", []):
            if t.get("id") == task_id:
                t["pomodoros"] = t.get("pomodoros", 0) + 1
                self.save()
                return t["pomodoros"]
        return 0

    def delete_task(self, task_id: str) -> bool:
        tasks = self.data.get("tasks", [])
        initial_len = len(tasks)
        self.data["tasks"] = [t for t in tasks if t.get("id") != task_id]
        if len(self.data["tasks"]) < initial_len:
            self.save()
            return True
        return False

    # --- History & Analytics ---
    def record_session(self, session_type: str, duration_min: int,
                       task_id: Optional[str] = None, task_title: Optional[str] = None) -> Dict[str, Any]:
        """Record a completed focus or break session."""
        now = datetime.now()
        entry = {
            "id": str(uuid.uuid4())[:8],
            "date": now.strftime("%Y-%m-%d"),
            "timestamp": now.isoformat(),
            "type": session_type,  # 'focus', 'short_break', 'long_break'
            "duration_min": duration_min,
            "task_id": task_id,
            "task_title": task_title
        }
        self.data.setdefault("history", []).append(entry)

        # If it was a focus session with an attached task, increment task count
        if session_type == "focus" and task_id:
            self.increment_task_pomodoro(task_id)

        self.save()
        return entry

    def get_today_stats(self) -> Dict[str, Any]:
        today_str = date.today().strftime("%Y-%m-%d")
        history = self.data.get("history", [])

        focus_sessions = [
            h for h in history
            if h.get("date") == today_str and h.get("type") == "focus"
        ]
        total_focus_min = sum(h.get("duration_min", 0) for h in focus_sessions)
        completed_tasks_today = sum(
            1 for t in self.data.get("tasks", [])
            if t.get("completed") and t.get("created_at", "").startswith(today_str)
        )

        return {
            "focus_minutes": total_focus_min,
            "pomodoro_count": len(focus_sessions),
            "completed_tasks": completed_tasks_today
        }

    def get_daily_history(self, days: int = 14) -> List[Dict[str, Any]]:
        """Return daily focus metrics for the past `days` days."""
        today = date.today()
        history = self.data.get("history", [])

        # Group focus sessions by date
        daily_map: Dict[str, int] = {}
        daily_count: Dict[str, int] = {}
        for h in history:
            if h.get("type") == "focus":
                d = h.get("date")
                dur = h.get("duration_min", 0)
                daily_map[d] = daily_map.get(d, 0) + dur
                daily_count[d] = daily_count.get(d, 0) + 1

        result = []
        for i in range(days - 1, -1, -1):
            d = today - timedelta(days=i)
            d_str = d.strftime("%Y-%m-%d")
            result.append({
                "date": d_str,
                "label": d.strftime("%b %d"),
                "weekday": d.strftime("%a"),
                "focus_minutes": daily_map.get(d_str, 0),
                "pomodoro_count": daily_count.get(d_str, 0)
            })
        return result

    def get_category_distribution(self, days: int = 30) -> Dict[str, int]:
        """Distribution of focus minutes per category over the last `days` days."""
        since_date = (date.today() - timedelta(days=days)).strftime("%Y-%m-%d")
        history = self.data.get("history", [])
        tasks_map = {t["id"]: t.get("category", "Uncategorized") for t in self.data.get("tasks", [])}

        distribution: Dict[str, int] = {}
        for h in history:
            if h.get("type") == "focus" and h.get("date", "") >= since_date:
                t_id = h.get("task_id")
                cat = tasks_map.get(t_id, "General") if t_id else "General"
                dur = h.get("duration_min", 0)
                distribution[cat] = distribution.get(cat, 0) + dur

        return distribution

    def get_period_analytics(self, period: str = "7_days") -> Dict[str, Any]:
        """
        Returns analytics dictionary tailored to the chosen period:
        'today', '7_days', or '30_days'.
        """
        today = date.today()
        today_str = today.strftime("%Y-%m-%d")
        yesterday_str = (today - timedelta(days=1)).strftime("%Y-%m-%d")
        history = self.data.get("history", [])

        focus_today = [h for h in history if h.get("date") == today_str and h.get("type") == "focus"]
        focus_yesterday = [h for h in history if h.get("date") == yesterday_str and h.get("type") == "focus"]
        streak = self.get_focus_trend_summary()["streak_days"]

        if period == "today":
            today_min = sum(h.get("duration_min", 0) for h in focus_today)
            yest_min = sum(h.get("duration_min", 0) for h in focus_yesterday)
            pomo_count = len(focus_today)

            if yest_min == 0:
                pct = 100.0 if today_min > 0 else 0.0
            else:
                pct = round(((today_min - yest_min) / yest_min) * 100.0, 1)

            # Hourly distribution for today
            hour_map: Dict[int, int] = {}
            for h in focus_today:
                ts = h.get("timestamp", "")
                try:
                    hr = datetime.fromisoformat(ts).hour
                    hour_map[hr] = hour_map.get(hr, 0) + h.get("duration_min", 0)
                except Exception:
                    pass

            chart_data = []
            min_hr = min(hour_map.keys(), default=9)
            max_hr = max(hour_map.keys(), default=18)
            start_hr = max(0, min(8, min_hr))
            end_hr = min(23, max(19, max_hr))
            for hr in range(start_hr, end_hr + 1):
                am_pm = f"{hr % 12 or 12}{'am' if hr < 12 else 'pm'}"
                chart_data.append({
                    "date": today_str,
                    "label": am_pm,
                    "weekday": am_pm,
                    "focus_minutes": hour_map.get(hr, 0),
                    "pomodoro_count": 1 if hour_map.get(hr, 0) > 0 else 0
                })

            period_sessions = [h for h in history if h.get("date") == today_str]

            return {
                "period": "today",
                "chart_title": f"Today's Hourly Focus ({today.strftime('%b %d')})",
                "total_focus_min": today_min,
                "total_pomodoros": pomo_count,
                "card_1": ("Today's Focus", f"{today_min} min", f"{pomo_count} pomodoros"),
                "card_2": ("vs Yesterday", f"{'+' if pct > 0 else ''}{pct}%", f"{yest_min}m yesterday"),
                "card_3": ("Current Streak", f"{streak} Day{'s' if streak != 1 else ''}", "active streak"),
                "card_4": ("Daily Goal (2h)", f"{min(100, int((today_min / 120.0) * 100))}%", f"{today_min}/120 min"),
                "chart_data": chart_data,
                "sessions": list(reversed(period_sessions))
            }

        elif period == "7_days":
            daily_14 = self.get_daily_history(days=14)
            last_7 = daily_14[7:]
            prev_7 = daily_14[:7]

            sum_last_7 = sum(d["focus_minutes"] for d in last_7)
            sum_prev_7 = sum(d["focus_minutes"] for d in prev_7)
            pomo_7 = sum(d["pomodoro_count"] for d in last_7)
            avg_daily = round(sum_last_7 / 7.0, 1)

            if sum_prev_7 == 0:
                pct = 100.0 if sum_last_7 > 0 else 0.0
            else:
                pct = round(((sum_last_7 - sum_prev_7) / sum_prev_7) * 100.0, 1)

            since_date = (today - timedelta(days=7)).strftime("%Y-%m-%d")
            period_sessions = [h for h in history if h.get("date", "") >= since_date]

            return {
                "period": "7_days",
                "chart_title": "Daily Focus Time (Past 7 Days)",
                "total_focus_min": sum_last_7,
                "total_pomodoros": pomo_7,
                "card_1": ("7-Day Focus", f"{round(sum_last_7 / 60.0, 1)} hrs", f"{sum_last_7} minutes"),
                "card_2": ("Week-over-Week", f"{'+' if pct > 0 else ''}{pct}%", f"vs prev 7 days ({sum_prev_7}m)"),
                "card_3": ("Daily Average", f"{int(avg_daily)} min/day", f"{pomo_7} total sessions"),
                "card_4": ("Current Streak", f"{streak} Day{'s' if streak != 1 else ''}", "consistent focus"),
                "chart_data": last_7,
                "sessions": list(reversed(period_sessions))
            }

        else:  # "30_days"
            daily_60 = self.get_daily_history(days=60)
            last_30 = daily_60[30:]
            prev_30 = daily_60[:30]

            sum_last_30 = sum(d["focus_minutes"] for d in last_30)
            sum_prev_30 = sum(d["focus_minutes"] for d in prev_30)
            pomo_30 = sum(d["pomodoro_count"] for d in last_30)
            avg_daily = round(sum_last_30 / 30.0, 1)

            best_day = max(last_30, key=lambda d: d["focus_minutes"], default={"focus_minutes": 0, "label": "-"})

            if sum_prev_30 == 0:
                pct = 100.0 if sum_last_30 > 0 else 0.0
            else:
                pct = round(((sum_last_30 - sum_prev_30) / sum_prev_30) * 100.0, 1)

            since_date = (today - timedelta(days=30)).strftime("%Y-%m-%d")
            period_sessions = [h for h in history if h.get("date", "") >= since_date]

            return {
                "period": "30_days",
                "chart_title": "Daily Focus Time (Past 30 Days)",
                "total_focus_min": sum_last_30,
                "total_pomodoros": pomo_30,
                "card_1": ("30-Day Focus", f"{round(sum_last_30 / 60.0, 1)} hrs", f"{sum_last_30} minutes"),
                "card_2": ("Month-over-Month", f"{'+' if pct > 0 else ''}{pct}%", f"vs prev 30 days ({sum_prev_30}m)"),
                "card_3": ("Daily Average", f"{int(avg_daily)} min/day", f"{pomo_30} total sessions"),
                "card_4": ("Best Day", f"{best_day.get('focus_minutes', 0)} min", f"{best_day.get('label', '')}"),
                "chart_data": last_30,
                "sessions": list(reversed(period_sessions))
            }

    def get_focus_trend_summary(self) -> Dict[str, Any]:
        """Calculates total hours, streak, and focus trend (last 7 days vs previous 7 days)."""
        daily_14 = self.get_daily_history(days=14)
        last_7 = daily_14[7:]
        prev_7 = daily_14[:7]

        sum_last_7 = sum(d["focus_minutes"] for d in last_7)
        sum_prev_7 = sum(d["focus_minutes"] for d in prev_7)

        if sum_prev_7 == 0:
            pct_change = 100.0 if sum_last_7 > 0 else 0.0
        else:
            pct_change = ((sum_last_7 - sum_prev_7) / sum_prev_7) * 100.0

        # Calculate current streak of consecutive days with at least 1 focus session
        streak = 0
        history_dates = {
            h.get("date") for h in self.data.get("history", []) if h.get("type") == "focus"
        }
        check_date = date.today()
        # If no session today yet, check if yesterday had one to maintain streak
        if check_date.strftime("%Y-%m-%d") not in history_dates:
            check_date -= timedelta(days=1)

        while check_date.strftime("%Y-%m-%d") in history_dates:
            streak += 1
            check_date -= timedelta(days=1)

        all_focus_min = sum(
            h.get("duration_min", 0)
            for h in self.data.get("history", [])
            if h.get("type") == "focus"
        )

        return {
            "last_7_days_min": sum_last_7,
            "prev_7_days_min": sum_prev_7,
            "pct_change": round(pct_change, 1),
            "streak_days": streak,
            "all_time_focus_hours": round(all_focus_min / 60.0, 1),
            "all_time_pomodoros": sum(1 for h in self.data.get("history", []) if h.get("type") == "focus")
        }

    def get_weekly_activity_mon_sun(self) -> Tuple[List[float], int]:
        """Calculates actual focus hours for Monday through Sunday of the current week."""
        today = date.today()
        today_idx = today.weekday()  # 0 = Mon, 6 = Sun
        start_of_week = today - timedelta(days=today_idx)

        history = self.data.get("history", [])
        daily_hours = [0.0] * 7

        date_to_idx = {
            (start_of_week + timedelta(days=i)).strftime("%Y-%m-%d"): i
            for i in range(7)
        }

        for h in history:
            if h.get("type") == "focus":
                d_str = h.get("date")
                if d_str in date_to_idx:
                    idx = date_to_idx[d_str]
                    daily_hours[idx] += h.get("duration_min", 0) / 60.0

        daily_hours = [round(h, 1) for h in daily_hours]
        return daily_hours, today_idx

    def get_tag_distribution(self) -> List[Tuple[str, int, bool]]:
        """Calculates tag distribution percentages based on completed tasks and pomodoro progress."""
        tasks = self.data.get("tasks", [])
        tag_weights: Dict[str, float] = {}

        for t in tasks:
            w = t.get("pomodoros", 0)
            if t.get("completed"):
                w = max(w, t.get("target_pomodoros", 1))

            if w <= 0:
                continue

            tags = t.get("tags") or [f"#{t.get('category', 'Work')}"]
            for tag in tags:
                clean_tag = tag if tag.startswith("#") else f"#{tag}"
                tag_weights[clean_tag] = tag_weights.get(clean_tag, 0.0) + w

        if not tag_weights:
            return []

        total_weight = sum(tag_weights.values())
        sorted_tags = sorted(tag_weights.items(), key=lambda item: item[1], reverse=True)

        result: List[Tuple[str, int, bool]] = []
        for i, (tag, weight) in enumerate(sorted_tags[:4]):
            pct = int(round((weight / total_weight) * 100)) if total_weight > 0 else 0
            is_top = (i == 0)
            result.append((tag, pct, is_top))

        # Adjust top item percentage so sum is 100
        if result and sum(p for _, p, _ in result) > 0:
            diff = 100 - sum(p for _, p, _ in result)
            tag0, pct0, is_top0 = result[0]
            result[0] = (tag0, max(0, pct0 + diff), is_top0)

        return result

    def get_weekly_focus_hours(self) -> float:
        """Returns total focus hours logged for Monday through Sunday of the current week."""
        daily_hours, _ = self.get_weekly_activity_mon_sun()
        return round(sum(daily_hours), 1)

    def get_monthly_focus_hours(self, year: Optional[int] = None, month: Optional[int] = None) -> float:
        """Returns total focus hours logged in the specified (or current) calendar month."""
        today = date.today()
        target_year = year if year is not None else today.year
        target_month = month if month is not None else today.month
        month_prefix = f"{target_year:04d}-{target_month:02d}"

        total_min = sum(
            h.get("duration_min", 0)
            for h in self.data.get("history", [])
            if h.get("type") == "focus" and str(h.get("date", "")).startswith(month_prefix)
        )
        return round(total_min / 60.0, 1)

    def get_target_progress(self) -> Dict[str, Any]:
        """Calculates weekly and monthly target progress against user-defined goals."""
        settings = self.get_settings()
        weekly_target = float(settings.get("weekly_target_hours", 20))
        monthly_target = float(settings.get("monthly_target_hours", 80))

        week_hours = self.get_weekly_focus_hours()
        month_hours = self.get_monthly_focus_hours()

        week_pct = int(round((week_hours / weekly_target) * 100)) if weekly_target > 0 else 0
        month_pct = int(round((month_hours / monthly_target) * 100)) if monthly_target > 0 else 0

        week_remaining = max(0.0, round(weekly_target - week_hours, 1))
        month_remaining = max(0.0, round(monthly_target - month_hours, 1))

        week_status = "Target Hit! 🎉" if week_hours >= weekly_target else f"{week_remaining} hrs left"
        month_status = "Target Hit! 🎉" if month_hours >= monthly_target else f"{month_remaining} hrs left"

        return {
            "week_hours": week_hours,
            "weekly_target": weekly_target,
            "week_pct": week_pct,
            "week_remaining": week_remaining,
            "week_status": week_status,
            "month_hours": month_hours,
            "monthly_target": monthly_target,
            "month_pct": month_pct,
            "month_remaining": month_remaining,
            "month_status": month_status,
        }

    def get_monthly_heatmap_data(self, year: Optional[int] = None, month: Optional[int] = None) -> Dict[str, Any]:
        """
        Returns GitHub-style calendar heatmap data for the given (or current) month.
        Includes day intensities (0-4), active days count, total hours, and peak session day.
        """
        today = date.today()
        target_year = year if year is not None else today.year
        target_month = month if month is not None else today.month

        first_weekday, num_days = calendar.monthrange(target_year, target_month)
        month_name = calendar.month_name[target_month]

        # Map date strings to focus minutes & session count
        history = self.data.get("history", [])
        day_minutes: Dict[str, int] = {}
        day_sessions: Dict[str, int] = {}

        month_prefix = f"{target_year:04d}-{target_month:02d}"
        for h in history:
            if h.get("type") == "focus" and str(h.get("date", "")).startswith(month_prefix):
                d_str = h.get("date", "")
                dur = h.get("duration_min", 0)
                day_minutes[d_str] = day_minutes.get(d_str, 0) + dur
                day_sessions[d_str] = day_sessions.get(d_str, 0) + 1

        days = []
        for d in range(1, num_days + 1):
            d_str = f"{target_year:04d}-{target_month:02d}-{d:02d}"
            dur_min = day_minutes.get(d_str, 0)
            hours = round(dur_min / 60.0, 1)
            sessions = day_sessions.get(d_str, 0)

            # Intensity levels: 0 (0h), 1 (<=1h), 2 (<=2.5h), 3 (<=4h), 4 (>4h)
            if hours <= 0.0:
                level = 0
            elif hours <= 1.0:
                level = 1
            elif hours <= 2.5:
                level = 2
            elif hours <= 4.0:
                level = 3
            else:
                level = 4

            weekday_idx = (first_weekday + d - 1) % 7  # 0=Mon, 6=Sun
            is_today = (d_str == today.strftime("%Y-%m-%d"))

            days.append({
                "day": d,
                "date": d_str,
                "weekday": weekday_idx,
                "hours": hours,
                "sessions": sessions,
                "level": level,
                "is_today": is_today
            })

        active_days = sum(1 for d in days if d["hours"] > 0)
        total_hours = round(sum(d["hours"] for d in days), 1)
        daily_avg = round(total_hours / max(1, active_days), 1) if active_days > 0 else 0.0

        best_day_obj = max(days, key=lambda x: x["hours"], default=None)
        best_day_str = f"Day {best_day_obj['day']} ({best_day_obj['hours']}h)" if best_day_obj and best_day_obj["hours"] > 0 else "None"

        return {
            "year": target_year,
            "month": target_month,
            "month_name": month_name,
            "first_weekday": first_weekday,
            "num_days": num_days,
            "days": days,
            "active_days": active_days,
            "total_hours": total_hours,
            "daily_avg": daily_avg,
            "best_day_str": best_day_str,
        }

    def get_tag_targets(self) -> Dict[str, float]:
        """Returns the dictionary of monthly target hours per tag."""
        return self.get_settings().get("tag_targets_hours", {})

    def update_tag_target(self, tag_name: str, target_hours: float) -> None:
        """Sets or removes target hours for a specific tag."""
        clean = tag_name.strip()
        if not clean.startswith("#"):
            clean = f"#{clean}"

        current_targets = dict(self.get_tag_targets())
        if target_hours <= 0:
            current_targets.pop(clean, None)
        else:
            current_targets[clean] = round(float(target_hours), 1)

        self.update_settings(tag_targets_hours=current_targets)

    def get_tag_monthly_progress(self) -> List[Dict[str, Any]]:
        """
        Calculates monthly progress towards per-tag target hours.
        Combines history logs and task pomodoro weights for tags.
        """
        today = date.today()
        month_prefix = f"{today.year:04d}-{today.month:02d}"

        # Build task ID to tags mapping
        tasks = self.data.get("tasks", [])
        task_tags_map: Dict[str, List[str]] = {}
        for t in tasks:
            t_tags = t.get("tags") or [f"#{t.get('category', 'Work')}"]
            task_tags_map[t.get("id", "")] = [tag if tag.startswith("#") else f"#{tag}" for tag in t_tags]

        # Accumulate actual hours from history for the current month
        tag_hours_map: Dict[str, float] = {}
        history = self.data.get("history", [])
        for h in history:
            if h.get("type") == "focus" and str(h.get("date", "")).startswith(month_prefix):
                t_id = h.get("task_id")
                tags = task_tags_map.get(t_id, ["#Work"]) if t_id else ["#Work"]
                dur_hr = h.get("duration_min", 0) / 60.0
                for tag in tags:
                    tag_hours_map[tag] = tag_hours_map.get(tag, 0.0) + dur_hr

        # Also ensure tasks completed or worked on this month are reflected if history was empty
        if not tag_hours_map:
            dur_hr = self.get_settings().get("focus_duration_min", 25) / 60.0
            for t in tasks:
                pomo = t.get("pomodoros", 0)
                if pomo > 0:
                    t_tags = t.get("tags") or [f"#{t.get('category', 'Work')}"]
                    for tag in t_tags:
                        clean = tag if tag.startswith("#") else f"#{tag}"
                        tag_hours_map[clean] = tag_hours_map.get(clean, 0.0) + (pomo * dur_hr)

        tag_targets = self.get_tag_targets()
        available_tags = self.get_available_tags()

        # Combine all tags that either have a target or have logged hours
        all_tags = set(available_tags) | set(tag_targets.keys()) | set(tag_hours_map.keys())

        result = []
        for tag in all_tags:
            actual = round(tag_hours_map.get(tag, 0.0), 1)
            target = round(float(tag_targets.get(tag, 0.0)), 1)
            pct = int(round((actual / target) * 100)) if target > 0 else 0
            has_target = target > 0

            result.append({
                "tag": tag,
                "actual_hours": actual,
                "target_hours": target,
                "pct": pct,
                "has_target": has_target
            })

        # Sort tags: tags with targets first (by target descending), then by actual hours
        result.sort(key=lambda x: (1 if x["has_target"] else 0, x["target_hours"], x["actual_hours"]), reverse=True)
        return result

    def get_period_trends(self) -> Dict[str, Any]:
        """
        Calculates Week-over-Week (WoW) and Month-over-Month (MoM) performance trends.
        """
        today = date.today()
        today_idx = today.weekday()  # 0 = Monday, 6 = Sunday

        # Current Week (Mon-Sun) vs Previous Week (Mon-Sun)
        this_week_start = today - timedelta(days=today_idx)
        this_week_end = this_week_start + timedelta(days=6)
        prev_week_start = this_week_start - timedelta(days=7)
        prev_week_end = this_week_start - timedelta(days=1)

        this_week_min = 0
        prev_week_min = 0
        for h in self.data.get("history", []):
            if h.get("type") == "focus":
                d_str = h.get("date", "")
                try:
                    d = date.fromisoformat(d_str)
                    if this_week_start <= d <= this_week_end:
                        this_week_min += h.get("duration_min", 0)
                    elif prev_week_start <= d <= prev_week_end:
                        prev_week_min += h.get("duration_min", 0)
                except Exception:
                    pass

        this_week_hrs = round(this_week_min / 60.0, 1)
        prev_week_hrs = round(prev_week_min / 60.0, 1)
        if prev_week_hrs == 0:
            wow_pct = 100.0 if this_week_hrs > 0 else 0.0
        else:
            wow_pct = round(((this_week_hrs - prev_week_hrs) / prev_week_hrs) * 100.0, 1)

        # Current Month vs Previous Month
        this_month_prefix = f"{today.year:04d}-{today.month:02d}"
        prev_year = today.year if today.month > 1 else today.year - 1
        prev_month = today.month - 1 if today.month > 1 else 12
        prev_month_prefix = f"{prev_year:04d}-{prev_month:02d}"

        this_month_min = 0
        prev_month_min = 0
        for h in self.data.get("history", []):
            if h.get("type") == "focus":
                d_str = h.get("date", "")
                if d_str.startswith(this_month_prefix):
                    this_month_min += h.get("duration_min", 0)
                elif d_str.startswith(prev_month_prefix):
                    prev_month_min += h.get("duration_min", 0)

        this_month_hrs = round(this_month_min / 60.0, 1)
        prev_month_hrs = round(prev_month_min / 60.0, 1)
        if prev_month_hrs == 0:
            mom_pct = 100.0 if this_month_hrs > 0 else 0.0
        else:
            mom_pct = round(((this_month_hrs - prev_month_hrs) / prev_month_hrs) * 100.0, 1)

        return {
            "this_week_hrs": this_week_hrs,
            "prev_week_hrs": prev_week_hrs,
            "wow_pct": wow_pct,
            "this_month_hrs": this_month_hrs,
            "prev_month_hrs": prev_month_hrs,
            "mom_pct": mom_pct,
        }

    def clear_all_data(self) -> None:
        """Completely wipes local storage file and resets memory cache to DEFAULT_DATA."""
        import copy
        self.data = copy.deepcopy(DEFAULT_DATA)
        self.save()
