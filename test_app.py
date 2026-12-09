"""Unit tests for FocusFlow Pomodoro & Task Manager."""

import os
import unittest
import tempfile
from datetime import date, timedelta, datetime
from data_manager import DataManager
from notifier import Notifier


class TestDataManager(unittest.TestCase):
    def setUp(self):
        self.temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".json")
        self.temp_file.close()
        os.remove(self.temp_file.name)
        self.dm = DataManager(filepath=self.temp_file.name)

    def tearDown(self):
        if os.path.exists(self.temp_file.name):
            try:
                os.remove(self.temp_file.name)
            except Exception:
                pass

    def test_initial_data_structure(self):
        self.assertIn("settings", self.dm.data)
        self.assertIn("tasks", self.dm.data)
        self.assertIn("brain_dumps", self.dm.data)
        self.assertIn("categories", self.dm.data)
        self.assertIn("history", self.dm.data)

    def test_brain_dump_crud_and_promotion(self):
        # 1. Initial state
        self.assertEqual(self.dm.get_brain_dumps(), [])

        # 2. Add thought
        dump = self.dm.add_brain_dump("Investigate memory leak in buffer")
        self.assertEqual(dump["text"], "Investigate memory leak in buffer")
        self.assertIn("timestamp", dump)
        self.assertEqual(len(self.dm.get_brain_dumps()), 1)
        # Ensure tasks array remains completely empty
        self.assertEqual(len(self.dm.get_tasks()), 0)

        # 3. Promote thought to task
        promoted_task = self.dm.promote_brain_dump(dump["id"])
        self.assertIsNotNone(promoted_task)
        self.assertEqual(promoted_task["title"], "Investigate memory leak in buffer")
        self.assertEqual(promoted_task["status"], "backlog")
        self.assertEqual(promoted_task["planner_status"], "backlog")
        # Ensure dump is removed
        self.assertEqual(len(self.dm.get_brain_dumps()), 0)
        # Ensure task is now in tasks
        self.assertEqual(len(self.dm.get_tasks()), 1)

        # 4. Delete thought
        dump2 = self.dm.add_brain_dump("Another thought to delete")
        self.assertEqual(len(self.dm.get_brain_dumps()), 1)
        deleted = self.dm.delete_brain_dump(dump2["id"])
        self.assertTrue(deleted)
        self.assertEqual(len(self.dm.get_brain_dumps()), 0)

    def test_task_crud(self):
        task = self.dm.add_task("Test task 1", "Work", target_pomodoros=4)
        self.assertEqual(task["title"], "Test task 1")
        self.assertEqual(task["category"], "Work")
        self.assertFalse(task["completed"])
        self.assertEqual(task["pomodoros"], 0)
        self.assertEqual(task["target_pomodoros"], 4)

        new_state = self.dm.toggle_task(task["id"])
        self.assertTrue(new_state)

        dm2 = DataManager(filepath=self.temp_file.name)
        loaded_task = dm2.get_task_by_id(task["id"])
        self.assertIsNotNone(loaded_task)
        self.assertTrue(loaded_task["completed"])
        self.assertEqual(loaded_task["target_pomodoros"], 4)

        deleted = self.dm.delete_task(task["id"])
        self.assertTrue(deleted)
        self.assertIsNone(self.dm.get_task_by_id(task["id"]))

    def test_dynamic_tags_crud(self):
        tags = self.dm.get_available_tags()
        self.assertEqual(tags, ["#Firmware", "#Automation", "#DevOps", "#Dump"])

        # Add tag with auto-prefix
        added = self.dm.add_tag("Testing")
        self.assertTrue(added)
        self.assertIn("#Testing", self.dm.get_available_tags())

        # Duplicate tag prevention
        duplicate = self.dm.add_tag("#Testing")
        self.assertFalse(duplicate)

        # Persistence reload
        dm2 = DataManager(filepath=self.temp_file.name)
        self.assertIn("#Testing", dm2.get_available_tags())

        # Delete tag
        deleted = self.dm.delete_tag("#DevOps")
        self.assertTrue(deleted)
        self.assertNotIn("#DevOps", self.dm.get_available_tags())

    def test_planner_status_and_movement(self):
        task = self.dm.add_task("Planner test task", "Work", 2)
        self.assertEqual(task.get("planner_status"), "backlog")

        # Move to monday
        moved = self.dm.move_task_planner_status(task["id"], "mon")
        self.assertTrue(moved)
        updated = self.dm.get_task_by_id(task["id"])
        self.assertEqual(updated.get("planner_status"), "monday")

        # Reload persistence check
        dm2 = DataManager(filepath=self.temp_file.name)
        self.assertEqual(dm2.get_task_by_id(task["id"]).get("planner_status"), "monday")

        # Move back to backlog
        self.dm.move_task_planner_status(task["id"], "backlog")
        self.assertEqual(self.dm.get_task_by_id(task["id"]).get("planner_status"), "backlog")

    def test_auto_rollover_logic(self):
        from data_manager import WEEKDAY_NAMES
        today_idx = datetime.now().weekday()
        today_weekday = WEEKDAY_NAMES[today_idx]

        if today_idx > 0:
            past_weekday = WEEKDAY_NAMES[0]  # Monday
            task = self.dm.add_task("Past uncompleted task", "Work", 1, status=past_weekday)
            self.assertEqual(task["status"], past_weekday)

            rolled = self.dm.auto_rollover_tasks()
            self.assertGreaterEqual(rolled, 1)
            updated = self.dm.get_task_by_id(task["id"])
            self.assertEqual(updated["status"], today_weekday)

    def test_task_due_dates(self):
        t_today = self.dm.add_task("Task 1", "Work", 1, due_date="today")
        t_tmrw = self.dm.add_task("Task 2", "Study", 2, due_date="tomorrow")
        t_future = self.dm.add_task("Task 3", "Personal", 1, due_date="in 2 days")

        today_str = date.today().strftime("%Y-%m-%d")
        tmrw_str = (date.today() + timedelta(days=1)).strftime("%Y-%m-%d")

        self.assertEqual(t_today["due_date"], today_str)
        self.assertEqual(t_tmrw["due_date"], tmrw_str)

        # Verify status calculations
        s_today = DataManager.get_due_status(t_today["due_date"])
        self.assertEqual(s_today["status"], "today")

        s_tmrw = DataManager.get_due_status(t_tmrw["due_date"])
        self.assertEqual(s_tmrw["status"], "tomorrow")

        s_future = DataManager.get_due_status(t_future["due_date"])
        self.assertEqual(s_future["status"], "this_week")

        # Overdue test
        yesterday_str = (date.today() - timedelta(days=2)).strftime("%Y-%m-%d")
        s_overdue = DataManager.get_due_status(yesterday_str, completed=False)
        self.assertEqual(s_overdue["status"], "overdue")

        # Options generation test
        opts = DataManager.get_upcoming_days_options(num_days=8)
        self.assertGreaterEqual(len(opts), 8)
        self.assertTrue(opts[0]["label"].startswith("Today"))
        self.assertTrue(opts[1]["label"].startswith("Tomorrow"))

    def test_record_session_and_stats(self):
        task = self.dm.add_task("Focus target", "Study")

        entry = self.dm.record_session("focus", 25, task["id"], task["title"])
        self.assertEqual(entry["duration_min"], 25)

        updated_task = self.dm.get_task_by_id(task["id"])
        self.assertEqual(updated_task["pomodoros"], 1)

        today = self.dm.get_today_stats()
        self.assertEqual(today["focus_minutes"], 25)
        self.assertEqual(today["pomodoro_count"], 1)

    def test_streak_and_trend_calculation(self):
        today_str = date.today().strftime("%Y-%m-%d")
        yesterday_str = (date.today() - timedelta(days=1)).strftime("%Y-%m-%d")

        self.dm.data["history"].append({
            "id": "h1", "date": yesterday_str, "timestamp": f"{yesterday_str}T10:00:00",
            "type": "focus", "duration_min": 25, "task_id": None, "task_title": None
        })
        self.dm.data["history"].append({
            "id": "h2", "date": today_str, "timestamp": f"{today_str}T11:00:00",
            "type": "focus", "duration_min": 25, "task_id": None, "task_title": None
        })
        self.dm.save()

        summary = self.dm.get_focus_trend_summary()
        self.assertEqual(summary["streak_days"], 2)
        self.assertEqual(summary["all_time_pomodoros"], 2)

    def test_period_analytics(self):
        today_str = date.today().strftime("%Y-%m-%d")
        self.dm.data["history"].append({
            "id": "p1", "date": today_str, "timestamp": f"{today_str}T14:00:00",
            "type": "focus", "duration_min": 50, "task_id": None, "task_title": "Project Coding"
        })
        self.dm.save()

        res_today = self.dm.get_period_analytics("today")
        self.assertEqual(res_today["total_focus_min"], 50)
        self.assertEqual(res_today["total_pomodoros"], 1)

        res_7d = self.dm.get_period_analytics("7_days")
        self.assertGreaterEqual(res_7d["total_focus_min"], 50)

        res_30d = self.dm.get_period_analytics("30_days")
        self.assertGreaterEqual(res_30d["total_focus_min"], 50)

    def test_weekly_and_monthly_target_progress(self):
        self.dm.update_settings(weekly_target_hours=10, monthly_target_hours=40)
        today = date.today()
        today_str = today.strftime("%Y-%m-%d")

        # Log 120 minutes (2.0 hours) of focus today
        self.dm.data["history"].append({
            "id": "t1", "date": today_str, "timestamp": f"{today_str}T10:00:00",
            "type": "focus", "duration_min": 120, "task_id": None, "task_title": "Deep Work"
        })
        self.dm.save()

        progress = self.dm.get_target_progress()
        self.assertGreaterEqual(progress["week_hours"], 2.0)
        self.assertGreaterEqual(progress["month_hours"], 2.0)
        self.assertEqual(progress["weekly_target"], 10.0)
        self.assertEqual(progress["monthly_target"], 40.0)
        self.assertEqual(progress["week_pct"], int(round((progress["week_hours"] / 10.0) * 100)))
        self.assertEqual(progress["month_pct"], int(round((progress["month_hours"] / 40.0) * 100)))

    def test_monthly_heatmap_data(self):
        today = date.today()
        today_str = today.strftime("%Y-%m-%d")
        self.dm.data["history"].append({
            "id": "h1", "date": today_str, "timestamp": f"{today_str}T11:00:00",
            "type": "focus", "duration_min": 90, "task_id": None, "task_title": "Architecture"
        })
        self.dm.save()

        heatmap = self.dm.get_monthly_heatmap_data(today.year, today.month)
        self.assertEqual(heatmap["year"], today.year)
        self.assertEqual(heatmap["month"], today.month)
        self.assertGreaterEqual(len(heatmap["days"]), 28)
        self.assertGreaterEqual(heatmap["active_days"], 1)
        self.assertGreaterEqual(heatmap["total_hours"], 1.5)

        # Check today's cell
        today_cell = next(d for d in heatmap["days"] if d["date"] == today_str)
        self.assertTrue(today_cell["is_today"])
        self.assertGreaterEqual(today_cell["hours"], 1.5)
        self.assertGreaterEqual(today_cell["level"], 2)

    def test_tag_targets_and_monthly_progress(self):
        # Update target for #DSA
        self.dm.update_tag_target("DSA", 15.0)
        targets = self.dm.get_tag_targets()
        self.assertIn("#DSA", targets)
        self.assertEqual(targets["#DSA"], 15.0)

        # Create task with #DSA and log a focus session
        task = self.dm.add_task("Solve LeetCode", category="Study", tags=["#DSA"], target_pomodoros=2)
        today_str = date.today().strftime("%Y-%m-%d")
        self.dm.record_session("focus", 60, task_id=task["id"], task_title="Solve LeetCode")

        tag_progress = self.dm.get_tag_monthly_progress()
        dsa_entry = next((item for item in tag_progress if item["tag"] == "#DSA"), None)
        self.assertIsNotNone(dsa_entry)
        self.assertEqual(dsa_entry["target_hours"], 15.0)
        self.assertGreaterEqual(dsa_entry["actual_hours"], 1.0)
        self.assertTrue(dsa_entry["has_target"])

        # Delete target
        self.dm.update_tag_target("#DSA", 0)
        self.assertNotIn("#DSA", self.dm.get_tag_targets())

    def test_period_trends(self):
        today = date.today()
        today_str = today.strftime("%Y-%m-%d")
        self.dm.data["history"].append({
            "id": "tr1", "date": today_str, "timestamp": f"{today_str}T09:00:00",
            "type": "focus", "duration_min": 60, "task_id": None, "task_title": "Trend Test"
        })
        self.dm.save()

        trends = self.dm.get_period_trends()
        self.assertIn("this_week_hrs", trends)
        self.assertIn("prev_week_hrs", trends)
        self.assertIn("wow_pct", trends)
        self.assertIn("this_month_hrs", trends)
        self.assertIn("prev_month_hrs", trends)
        self.assertIn("mom_pct", trends)
        self.assertGreaterEqual(trends["this_week_hrs"], 1.0)
        self.assertGreaterEqual(trends["this_month_hrs"], 1.0)


class TestNotifier(unittest.TestCase):
    def test_audio_chimes(self):
        # Disabled mode shouldn't throw errors
        Notifier.play_sound_async("focus_complete", enabled=False)
        Notifier.play_sound_async("break_complete", enabled=False)


if __name__ == "__main__":
    unittest.main()
