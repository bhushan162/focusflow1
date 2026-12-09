from main import FocusFlowApp
from datetime import datetime

app = FocusFlowApp()
app.update()

# 1. Test View Routing to Weekly Planner
print("--- 1. View Routing to Tasks / Weekly Sprint Planner ---")
app.show_tab("tasks")
app.update()

print("planner_view mapped:", app.planner_view.winfo_ismapped())
print("content_frame hidden:", not app.content_frame.winfo_ismapped())
print("Tasks nav button active fg_color:", app.nav_buttons["tasks"].cget("fg_color"))
assert app.planner_view.winfo_ismapped(), "Planner view is not mapped!"
assert app.nav_buttons["tasks"].cget("fg_color") == "#1E222A", "Tasks tab should have active styling!"

# 2. Test Split Layout & 7 Columns
print("\n--- 2. Split Layout & 7 Daily Columns ---")
print("Backlog pane mapped:", app.backlog_pane.winfo_ismapped())
print("Weekly grid pane mapped:", app.weekly_grid_pane.winfo_ismapped())
print("Columns count:", len(app.column_scrolls))
assert len(app.column_scrolls) == 7, "Must have exactly 7 daily columns (Mon-Sun)!"

today_idx = datetime.now().weekday()
today_key = app.day_cols[today_idx][1]
today_container = app.column_frames[today_key]
print("Today's key:", today_key, "Border color:", today_container.cget("border_color"))
assert today_container.cget("border_color") == "#FF5252", "Today's column should be highlighted in #FF5252!"

# 3. Test Task Placement & Planner Status
print("\n--- 3. Task Placement & Movement ---")
task = app.data_manager.add_task("Planner firmware test task", category="Firmware", target_pomodoros=3)
app._render_planner_view()
app.update()

# Verify task is in backlog
backlog_cards = app.backlog_scroll.winfo_children()
print("Backlog cards count:", len(backlog_cards))
assert len(backlog_cards) == 1, "Task should render in Backlog!"

# Move task to Monday
print("Moving task to Monday ('mon')...")
app.data_manager.move_task_planner_status(task["id"], "mon")
app._render_planner_view()
app.update()

print("Backlog cards count after move:", len(app.backlog_scroll.winfo_children()))
mon_cards = app.column_scrolls["mon"].winfo_children()
print("Monday column cards count:", len(mon_cards))
assert len(app.backlog_scroll.winfo_children()) == 0, "Backlog should be empty after move!"
assert len(mon_cards) == 1, "Monday column should contain the task!"

# Move task back to Backlog
print("Moving task back to Backlog...")
app.data_manager.move_task_planner_status(task["id"], "backlog")
app._render_planner_view()
app.update()
assert len(app.backlog_scroll.winfo_children()) == 1, "Task should return to Backlog!"

# Clean up
app._confirm_clear_all_data()
app.update()
app.destroy()
print("\nWeekly Sprint Planner 100% verified!")
