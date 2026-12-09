from main import FocusFlowApp

app = FocusFlowApp()
app.update()

# Active task is task-1 (est: 0/4)
task_before = app.data_manager.get_task_by_id(app.active_task["id"])
print("Active task before:", task_before["title"], "Pomodoros:", task_before["pomodoros"])
print("Timer mode before:", app.timer_mode, "Clock:", app.circle_timer.time_text)
print("Cycle count before:", app.pomodoro_cycle_count)

# Trigger timer completion
app._timer_completed()
app.update()

task_after = app.data_manager.get_task_by_id(app.active_task["id"])
print("Active task after:", task_after["title"], "Pomodoros:", task_after["pomodoros"])
print("Timer mode after:", app.timer_mode, "Clock:", app.circle_timer.time_text)
print("Cycle count after:", app.pomodoro_cycle_count)
print("Session dots text:", app.cycle_dots_label.cget("text"))

assert task_after["pomodoros"] == task_before["pomodoros"] + 1, "Pomodoro count was not incremented!"
assert app.timer_mode == "short_break", "Mode was not auto-switched to short_break!"
assert app.circle_timer.time_text == "05:00", "Clock was not reset to 05:00!"

app.destroy()
print("All timer completion logic verified successfully!")
