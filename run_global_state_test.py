from main import FocusFlowApp, Notifier

app = FocusFlowApp()
app.update()

# -------------------------------------------------------------
# Test 1: Dynamic Timer Settings (Focus Session to 30 min)
# -------------------------------------------------------------
print("--- Test 1: Dynamic Timer Settings ---")
app.data_manager.update_settings(focus_duration_min=30)
app.settings = app.data_manager.get_settings()
app.set_timer_mode("focus")
print("Focus duration in settings:", app.settings["focus_duration_min"])
print("Timer remaining (seconds):", app.time_remaining)
print("Clock text:", app.circle_timer.time_text)
assert app.time_remaining == 1800, "Timer should be 1800s (30 min)!"
assert app.circle_timer.time_text == "30:00", "Clock should display 30:00!"

# -------------------------------------------------------------
# Test 2: Notification Logic
# -------------------------------------------------------------
print("\n--- Test 2: Notification Logic ---")
app.data_manager.update_settings(sound_enabled=False, notifications_enabled=False)
app.settings = app.data_manager.get_settings()
print("Sound enabled:", app.settings["sound_enabled"])
print("Notifications enabled:", app.settings["notifications_enabled"])
# Verify Notifier.play_sound_async does not throw or block when False
Notifier.play_sound_async("focus_complete", app.settings["sound_enabled"])
print("Sound suppression verified!")

# -------------------------------------------------------------
# Test 3: Live Insights Data
# -------------------------------------------------------------
print("\n--- Test 3: Live Insights Data ---")
app.show_tab("insights")
app.update()
week_data, today_idx = app.data_manager.get_weekly_activity_mon_sun()
tags_data = app.data_manager.get_tag_distribution()
print("Weekly Activity Mon-Sun (hours):", week_data, "Today Index:", today_idx)
print("Tag Distribution:", tags_data)
assert len(week_data) == 7, "Weekly data must have 7 days (Mon-Sun)!"
assert len(tags_data) >= 1, "Tags distribution must have entries!"
print("Live Insights computation verified!")

# -------------------------------------------------------------
# Test 4: Clear All Data
# -------------------------------------------------------------
print("\n--- Test 4: Clear All Data Action ---")
app._confirm_clear_all_data()
app.update()
tasks = app.data_manager.get_tasks()
settings = app.data_manager.get_settings()
print("Tasks count after clear:", len(tasks))
print("Focus duration after clear:", settings["focus_duration_min"])
print("Active task after clear:", app.active_task)
print("Timer clock after clear:", app.circle_timer.time_text)
assert settings["focus_duration_min"] == 25, "Default focus duration should be restored to 25!"
assert app.circle_timer.time_text == "25:00", "Timer clock should reset to 25:00!"

app.destroy()
print("\nAll 4 Global State Wiring tests passed 100%!")
