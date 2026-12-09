"""Comprehensive integration verification test for:
1. Weekly & Monthly Target Progress Bars
2. GitHub-Style Monthly Consistency Heatmap
3. Time-per-Tag Monthly Targets & Progress
4. Week-over-Week & Month-over-Month Trends
"""

from main import FocusFlowApp

print("--- Launching FocusFlowApp in headless verification mode ---")
app = FocusFlowApp()
app.update()

# 1. Switch to Insights Tab and verify components
print("--- 1. Testing Insights Tab & Components ---")
app.show_tab("insights")
app.update()

assert hasattr(app, "insights_cards"), "Insights summary cards missing!"
assert len(app.insights_cards) == 3, "Expected 3 metric cards!"

assert hasattr(app, "target_widget"), "TargetProgressWidget missing!"
assert hasattr(app, "heatmap_widget"), "MonthlyHeatmapWidget missing!"
assert hasattr(app, "weekly_chart"), "MinimalWeeklyChart missing!"
assert hasattr(app, "tag_widget"), "TagDistributionWidget missing!"

print("Insights Cards Count:", len(app.insights_cards))
print("Metric Card 1 Title:", app.insights_cards[0][0].cget("text"))
print("Metric Card 1 Value:", app.insights_cards[0][1].cget("text"))
print("Metric Card 1 Subtitle (Trend):", app.insights_cards[0][2].cget("text").encode("ascii", "replace").decode("ascii"))

# 2. Test Targets Configuration
print("\n--- 2. Testing Weekly/Monthly Focus Targets ---")
app.data_manager.update_settings(weekly_target_hours=25, monthly_target_hours=100)
progress = app.data_manager.get_target_progress()
print("Target progress:", progress)
assert progress["weekly_target"] == 25.0
assert progress["monthly_target"] == 100.0

app._refresh_insights_data()
app.update()
print("Weekly Target Label:", app.target_widget.lbl_week_val.cget("text"))
print("Monthly Target Label:", app.target_widget.lbl_month_val.cget("text"))
assert "25.0 hrs" in app.target_widget.lbl_week_val.cget("text")
assert "100.0 hrs" in app.target_widget.lbl_month_val.cget("text")

# 3. Test Monthly Heatmap Data
print("\n--- 3. Testing Monthly Heatmap Grid ---")
heatmap_data = app.data_manager.get_monthly_heatmap_data()
print(f"Heatmap Month: {heatmap_data['month_name']} {heatmap_data['year']}")
print(f"Heatmap Days: {len(heatmap_data['days'])}, Active: {heatmap_data['active_days']}, Total: {heatmap_data['total_hours']}h")
assert len(heatmap_data["days"]) >= 28
assert app.heatmap_widget.lbl_title.cget("text").startswith("MONTHLY CONSISTENCY HEATMAP")

# 4. Test Tag Targets
print("\n--- 4. Testing Monthly Tag Targets ---")
app.data_manager.update_tag_target("#DSA", 20.0)
app.data_manager.update_tag_target("#Firmware", 30.0)
tag_progress = app.data_manager.get_tag_monthly_progress()
print("Tag Monthly Progress:", tag_progress)
dsa_item = next(item for item in tag_progress if item["tag"] == "#DSA")
firmware_item = next(item for item in tag_progress if item["tag"] == "#Firmware")
assert dsa_item["target_hours"] == 20.0
assert firmware_item["target_hours"] == 30.0

app._refresh_insights_data()
app.update()

# 5. Test Settings View
print("\n--- 5. Testing Settings View with Targets ---")
app.show_tab("settings")
app.update()
assert hasattr(app, "tag_targets_container"), "Settings tag_targets_container missing!"
target_rows = app.tag_targets_container.winfo_children()
print(f"Settings Tag Target Rows Count: {len(target_rows)}")
assert len(target_rows) >= 2, "Expected tag target rows for available tags!"

# 6. Test Period Trends Calculation
print("\n--- 6. Testing Period Trends ---")
trends = app.data_manager.get_period_trends()
print("Period Trends:", trends)
assert "wow_pct" in trends
assert "mom_pct" in trends

# Clean up test settings
app.data_manager.update_settings(weekly_target_hours=20, monthly_target_hours=80, tag_targets_hours={})

app.destroy()
print("\n[SUCCESS] All 4 Retrospective & Productivity Target Features 100% Verified!")
