# FocusFlow - Desktop Pomodoro & Task Manager

A clean, modern, offline desktop Pomodoro timer and task manager designed specifically for office Windows laptops. Features an immersive frameless window (`#0D0F14`), strictly Minimalist Dark Mode (`#121212`), Tomato Red accents (`#FF5252`), local persistence that survives restarts, an expansive Weekly Sprint Planner with Daily Capacity Rollup, a Bento-Box Insights dashboard, an integrated Settings view, dynamic Multi-Tag Management, Inline Card Editing, a dedicated Brain Dump view with promotion workflow, and a global Brain Dump quick-capture modal.

## 🚀 How to Launch

1. **Direct Double-Click (Recommended):**  
   Double-click **`FocusFlow.pyw`** in File Explorer.  
   *Launches directly with zero black console window in a 1200x750 centered frameless window.*

2. **Via Batch Script:**  
   Double-click **`run_pomodoro.bat`** or run in terminal:
   ```cmd
   py main.py
   ```

3. **Desktop Shortcut:**  
   Right-click **`FocusFlow.pyw`** → **Send to** → **Desktop (create shortcut)**.

---

## 🔒 100% Policy-Safe & Offline

- **Zero Subprocesses & Zero PowerShell:** Does not invoke `powershell.exe`, `wscript.exe`, or background shells.
- **Zero Network Activity:** No HTTP/HTTPS, telemetry, or external APIs.
- **Zero Admin Privileges:** Runs strictly in user space without requiring system administrative rights.
- **Local JSON Storage:** All data persists safely in `data.json` inside this directory and is immune to browser cache clearing.

---

## ✨ Features

- **🧠 Dedicated 'Brain Dump' Tab & Promotion Workflow:**
  - **Isolated Data State:** Raw thoughts are stored in a dedicated `brain_dumps` array (`{ id, text, timestamp }`) completely isolated from actionable tasks.
  - **Global Quick-Capture (<kbd>Ctrl</kbd> + <kbd>Space</kbd> / <kbd>Alt</kbd> + <kbd>N</kbd>):** Pressing the shortcut opens a dark glassmorphic modal (`#0A0C10`, border `#2A2A2A`) with an auto-focused text field. Pressing <kbd>Enter</kbd> routes thoughts straight into `brain_dumps` without cluttering tasks, and auto-dismisses immediately back to your active timer.
  - **Sidebar Navigation:** A dedicated `🧠  Brain Dump` tab in the left sidebar directly below `Settings`.
  - **Clean Stark Layout:** Each thought is rendered on a minimalist dark card (`#1A1A1A`, border `#262626`) showing the captured thought and a formatted timestamp (`Oct 25, 2026 • 10:45 AM`).
  - **Hover Action Buttons:**
    - **`→ Promote to Task`:** Instantly converts the raw thought into a standard task object, removes it from `brain_dumps`, pushes it directly into the Master Backlog ready for scheduling, and notifies via toast.
    - **`🗑` Trash:** Permanently deletes the captured thought.
- **🪟 Frameless App Chrome:**
  - 32px draggable dark header (`#0D0F14`) replacing the default OS title bar.
  - Native custom Minimize (`─`), Maximize / Restore (`□` / `❐`), and Close (`✕`) buttons.
  - Double-click header to toggle Maximize.
- **🧭 View Routing & Navigation:**
  - **`⏱ Dashboard`:** Displays the responsive two-column layout (Focus Queue ~60% and Focus Zone ~40%) strictly filtered to **Today's scheduled tasks**.
  - **`📝 Tasks (Weekly Sprint Planner)`:** Horizontal scrolling sprint planner with Master Backlog and 7-day Mon-Sun grid.
  - **`📊 Insights`:** Dedicated Bento-Box analytics view with weekly activity chart and multi-tag distribution.
  - **`⚙ Settings`:** Dedicated configuration view for timer durations, notifications, custom tag management, and data management.
  - **`🧠 Brain Dump`:** Dedicated view for raw thought capture and one-click backlog promotion.
  - Sleek active navigation tab styling (`#1E222A` background with pure white typography).
- **🏷 Multi-Tag Data Structure & Input UI:**
  - **Array Data Model:** Tasks support an array of tags (e.g. `tags: ['#Firmware', '#Testing', '#Automation']`).
  - **Removable Tag Pills:** In both the Dashboard Focus Queue and the Planner Backlog input forms, choosing tags from the dropdown appends them as removable pills. Clicking any pill's `✕` removes it from the current selection.
  - **Multi-Pill Card Rendering:** All task cards across the Queue and Planner render multiple inline pills next to the title.
- **✏️ Inline Card Editing (`isEditing` State):**
  - **Hover Pencil Icon:** Hovering over any task card reveals a subtle **`✎`** edit button.
  - **Live Inline Controls:** Clicking `✎` replaces the static card with:
    - Active text input prefilled with task title (<kbd>Return</kbd> to save, <kbd>Escape</kbd> to cancel).
    - Multi-tag selector with removable pills and dropdown to append tags.
    - Pomodoro count stepper (`[ − ]  X 🍅  [ + ]`).
    - Small red **`Save`** button and **`Cancel`** button.
  - Persists edits back to `data.json` and updates the Dashboard and Planner immediately.
- **📅 Weekly Sprint Planner (`📝 Tasks` Tab):**
  - **Horizontal Scroll Container (`overflow-x-auto, flex-nowrap`):**
    - Expansive side-scrolling canvas with custom ultra-thin dark scrollbar.
  - **Fixed Column Widths (`320px`, `shrink-0`):**
    - The Master Backlog and all 7 Day columns (`Mon` to `Sun`) maintain fixed 320px widths to prevent shrinking.
  - **Stacked Backlog Input Form:**
    - Text input field + Multi-tag removable pills + Pomodoro count stepper + `'Add'` button.
  - **⚡ Quick-Move Action (Backlog → Today):**
    - Subtle **`→`** icon on Backlog cards. Clicking instantly assigns the task to the current system day without requiring drag-and-drop.
  - **🍅 Daily Capacity Rollup & ⚠️ Over-Scheduling Warning:**
    - Day headers display total scheduled Pomodoros (e.g. `🍅 4`). Overbooked days (> 10 Pomodoros) trigger an amber warning color (`#F59E0B` with `⚠️`).
  - **🔄 Auto-Rollover Logic:**
    - On application startup, any uncompleted tasks assigned to previous weekdays of the current cycle automatically roll over to today.
  - **Today Highlight:** Current actual day is highlighted with an active badge in **Tomato-Red (`#FF5252`)**.
  - **Drag and Drop & State Persistence:**
    - Full drag-and-drop support with floating Tomato-Red ghost tag and 1-click quick-move (`⇄`) dropdown.
- **🎯 The 'Today' Filter on Dashboard (Crucial Focus Rule):**
  - The main Dashboard's Focus Queue **only renders tasks whose status matches the current system day**.
  - Tasks in the Backlog or scheduled for other days do not clutter the Focus Queue.
  - Tasks added directly via the Dashboard input are automatically scheduled for today.
- **📝 Left Panel: Focus Queue (Mini-Form & Task Hub):**
  - Stark white `Focus Queue` header.
  - **Graceful Empty State:** When no tasks are scheduled for today, displays:  
    *`"No tasks scheduled for today. Drag tasks from the Backlog in the Tasks tab or add one above!"`*
  - **Mini-Form Task Creator:**
    - Title entry field with active focus highlight.
    - Multi-tag selection with removable pills.
    - Estimated Pomodoro stepper (`[-] 1 🍅 [+]`).
    - `+ Add` button or press <kbd>Enter</kbd> to prepend directly to the top of the queue.
  - Compact single-row task cards separated by subtle dark gray `#2A2A2A` bottom dividers.
  - Dynamic completion strikethrough upon checking the circular checkbox.
  - **Active Focus State:** Clicking any task activates it with a `#1A1A1A` background and an unmistakable **4px solid Tomato Red left border**.
- **⏱ Right Panel: Focus Zone:**
  - Dynamic active task title displayed right above the timer.
  - Minimalist segmented toggle (`Focus / Short Break / Long Break`).
  - **Live Countdown & Counter-Clockwise Animated Ring:**
    - Real interval timer decreases `timeRemaining` by 1 every second.
    - Progress arc empties smoothly counter-clockwise based on `(timeRemaining / totalSessionTime)`.
    - Live digital countdown display (`25:00` → `24:59`).
  - **Play / Pause Toggle:** Central icon toggles between `▶` (Play) and `❚❚` (Pause).
  - **Dynamic Session Dots:** Fills dots (`●`) in Tomato Red as sessions complete.
  - Scaling media controls with hover micro-interactions.
- **🍱 Bento-Box Insights Page:**
  - Stark white `Focus Insights` header at top left.
  - **3 Border-Only Summary Metric Cards (`border-[#2A2A2A]`):**
    - `TOTAL FOCUS TIME` computed strictly from actual completed sessions (defaults to `0.0 hrs`).
    - `TASKS COMPLETED` showing finished count and active items in queue (defaults to `0`).
    - `CURRENT STREAK` tracking consecutive daily focus days (defaults to `0 Days`).
  - **Wide Weekly Activity Bar Chart (Mon - Sun):**
    - Minimalist vertical bars representing daily focus hours for the current week (defaults to flat all zeroes).
    - **Today's bar highlighted in Tomato-Red (`#FF5252`)**, with past and upcoming days in muted `#333333`.
  - **Tag Distribution Widget:**
    - Dynamic breakdown based on completed task tags with percentages aligned cleanly to the right edge.
- **⚙ Settings Configuration Page:**
  - Stark white `Settings` header matching the Insights view.
  - Strict Minimalist Dark Mode: Pure `#121212` canvas with subtle `#2A2A2A` divider lines between rows.
  - **Timer Configuration:**
    - Inline steppers `[ − ]  XX min  [ + ]` for **Focus Session** (25 min), **Short Break** (5 min), and **Long Break** (15 min).
    - Changes auto-save instantly and update the active countdown when paused.
  - **Notification Toggles:**
    - Minimalist toggle switches with Tomato-Red (`#FF5252`) active tracks for **Sound Alarms** and **Desktop Notifications**.
  - **Tag Manager:**
    - Custom tag creator and pill-shaped manager with delete actions.
  - **Immediate Local Storage Wipe:**
    - Destructive button labeled **`Clear All Data`** with subtle dark-red hover (`hover:bg-red-900/30` / `#2D1113`).
    - Completely wipes `data.json`, clears memory cache, and resets state variables to empty arrays and zeroes immediately without requiring an application restart.
- **🔔 Pleasant Alerts:** Non-blocking melodic chime via Windows standard `winsound` plus in-app visual toast banners.
