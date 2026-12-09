from main import FocusFlowApp

# Run instance 1: create a task and set cycle count
app1 = FocusFlowApp()
app1.task_entry.insert(0, "Verify local restart persistence test")
app1.tag_selector.set("#Automation")
app1._increment_est_pomo() # 2 pomodoros
app1._handle_add_task()
app1.pomodoro_cycle_count = 3
app1.data_manager.update_session_state(pomodoro_cycle_count=3, active_task_id=app1.active_task["id"])
task_id = app1.active_task["id"]
app1.destroy()

# Run instance 2 (simulating fresh application launch):
app2 = FocusFlowApp()
app2.update()

print("Instance 2 hydrated active task:", app2.active_task["title"])
print("Instance 2 active task ID matches:", app2.active_task["id"] == task_id)
print("Instance 2 hydrated cycle count:", app2.pomodoro_cycle_count)
print("Instance 2 session dots:", app2.cycle_dots_label.cget("text"))

assert app2.active_task["id"] == task_id, "Active task was not hydrated!"
assert app2.pomodoro_cycle_count == 3, "Cycle count was not hydrated!"
assert app2.active_task["target_pomodoros"] == 2, "Target pomodoros was not hydrated!"

app2.destroy()
print("Local persistence and restart hydration 100% verified!")
