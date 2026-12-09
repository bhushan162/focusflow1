from main import FocusFlowApp

app = FocusFlowApp()
app.update()

# 1. Verify default available tags in Focus Queue selector
print("--- 1. Default Available Tags ---")
initial_tags = app.data_manager.get_available_tags()
print("Available tags in DataManager:", initial_tags)
selector_values = app.tag_selector.cget("values")
print("Focus Queue selector values:", selector_values)
assert selector_values == ["#Firmware", "#Automation", "#DevOps"], "Default tags mismatch!"

# 2. Switch to Settings and check Tag Management UI
print("\n--- 2. Settings Tag Management UI ---")
app.show_tab("settings")
app.update()
pills_children = app.tag_pills_container.winfo_children()
print("Tag pills container mapped:", app.tag_pills_container.winfo_ismapped())
assert len(pills_children) > 0, "Tag pills not rendered!"

# 3. Add new tag (test automatic '#' prefixing)
print("\n--- 3. Adding New Tag 'Testing' (without '#') ---")
app.new_tag_entry.insert(0, "Testing")
app._handle_add_custom_tag()
app.update()

updated_tags = app.data_manager.get_available_tags()
print("Updated tags in DataManager:", updated_tags)
assert "#Testing" in updated_tags, "'#Testing' was not added or prefixed!"
assert "#Testing" in app.tag_selector.cget("values"), "Focus Queue selector was not dynamically updated!"

# 4. Delete a tag via delete handler (clicking 'X')
print("\n--- 4. Deleting Tag '#DevOps' ---")
app._handle_delete_custom_tag("#DevOps")
app.update()

after_delete_tags = app.data_manager.get_available_tags()
print("Tags after deleting #DevOps:", after_delete_tags)
assert "#DevOps" not in after_delete_tags, "'#DevOps' was not removed from DataManager!"
assert "#DevOps" not in app.tag_selector.cget("values"), "Focus Queue selector still contains deleted tag!"

app.destroy()
print("\nDynamic Tag Management (CRUD & Settings Pill Manager) 100% verified!")
