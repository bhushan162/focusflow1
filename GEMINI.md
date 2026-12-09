# GEMINI.md - FocusFlow (Desktop Pomodoro & Task Manager)

## Project Overview

**FocusFlow** is an offline, corporate-safe desktop Pomodoro timer and task management application tailored for Windows desktop environments. It is built using Python and **CustomTkinter** with a frameless, minimalist dark mode aesthetic (`#121212` background, `#0D0F14` app chrome, and Tomato Red accents `#FF5252`).

### Key Technologies & Libraries
- **Language:** Python 3.10+
- **GUI Framework:** [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) (`customtkinter>=5.2.0`) on top of Tkinter
- **Image Processing:** Pillow (`pillow>=10.0.0`)
- **System Audio:** Native Windows `winsound` standard library (melodic chimes via daemon threads)
- **Persistence:** Local atomic JSON storage (`data.json`)
- **OS Integration:** Windows API via `ctypes` (taskbar integration and frameless window styling)

### Core Architecture

```
01.pomodoro/
├── FocusFlow.pyw             # Primary no-console GUI launcher (pyw)
├── main.py                   # Central application logic & view routing (FocusFlowApp)
├── ui_components.py          # CustomTkinter widgets (CircularProgress, WeeklyChart, TaskCard)
├── data_manager.py           # Local persistence, JSON schema validation, analytics & state
├── notifier.py               # Asynchronous audio chime alerts (winsound, zero subprocesses)
├── data.json                 # Active local database (tasks, brain dumps, history, settings)
├── run_pomodoro.bat          # Windows batch launcher
├── requirements.txt          # Python dependencies
├── test_app.py               # Unit test suite (DataManager, Tag CRUD, Brain Dump)
└── verify_*.py / run_*.py    # Automated GUI state & integration verification scripts
```

#### Architectural Principles & Design Patterns
1. **100% Policy-Safe & Offline:** Zero external network calls (no telemetry or APIs), zero subprocess executions (no `subprocess`, `powershell.exe`, or `wscript`), and no administrative privilege requirements.
2. **Atomic Data Persistence:** All application state is persisted in `data.json`. Updates write to a temporary file (`data.json.tmp`) before atomic replacement (`os.replace`) to prevent file corruption. Corrupt reads automatically trigger timestamped backups (`data.json.bak.<ts>`).
3. **Session Hydration & Auto-Rollover:** Active task, Pomodoro cycle count (`Session X of 4`), and custom timer settings hydrate on startup. Uncompleted tasks from prior weekdays automatically roll over to today upon application launch.
4. **View Routing & Navigation:**
   - **Dashboard:** Filtered exclusively to *Today's* scheduled tasks with two columns: Focus Queue (~60%) and Focus Zone with animated countdown ring (~40%).
   - **Tasks (Weekly Sprint Planner):** Horizontal scrolling sprint planner with Master Backlog and 7-day Mon-Sun columns (fixed 320px width), daily capacity rollups, and drag-and-drop / quick-move assignment.
   - **Insights:** Bento-box analytics dashboard computing total focus time, task completion metrics, daily streak, weekly Mon-Sun bar chart, and tag distribution.
   - **Settings:** In-app configuration for timer intervals (Focus, Short Break, Long Break), audio/notification toggles, dynamic tag management, and atomic local storage wipe.
   - **Brain Dump:** Isolated thought capture with global shortcut (<kbd>Ctrl</kbd> + <kbd>Space</kbd> / <kbd>Alt</kbd> + <kbd>N</kbd>) and one-click promotion to backlog tasks.

---

## Building and Running

### Prerequisites
- Python 3.10+ on Windows
- Dependencies installed in active environment:
  ```powershell
  py -m pip install -r requirements.txt
  ```

### Launching the Application
- **Direct GUI Launch (No Terminal Window):**
  Double-click `FocusFlow.pyw` or run:
  ```powershell
  pyw FocusFlow.pyw
  ```
- **Via Batch Script:**
  Double-click `run_pomodoro.bat`.
- **From Terminal (with Debug Output):**
  ```powershell
  py main.py
  ```

### Testing and Verification

#### 1. Unit Tests
Run the core unit test suite covering `DataManager`, brain dump workflows, task lifecycle, and dynamic tag management:
```powershell
py -m unittest test_app.py
```

#### 2. Functional & Integration Verification Scripts
The repository includes automated GUI verification scripts that instantiate `FocusFlowApp`, perform state transitions, and assert UI and data consistency:
- **Restart & State Hydration:**
  ```powershell
  py test_restart_persistence.py
  ```
- **Timer Completion & Cycle Progression:**
  ```powershell
  py run_user_test.py
  ```
- **Global Settings Wiring & Insights Analytics:**
  ```powershell
  py run_global_state_test.py
  ```
- **Tag Management End-to-End (CRUD, Pill Selectors, Settings):**
  ```powershell
  py verify_tags_e2e.py
  ```
- **Weekly Sprint Planner & Task Status Moves:**
  ```powershell
  py verify_weekly_planner.py
  ```
- **Retrospective Targets, Monthly Heatmap & Period Trends:**
  ```powershell
  py verify_insights_and_targets.py
  ```

---

## Development Conventions

### Coding Style & Standards
- **Strict Policy Compliance:** NEVER introduce `subprocess.Popen`, `os.system`, PowerShell invocation, or external HTTP requests. Use Python standard library equivalents (`winsound`, `threading`, `json`).
- **Typing:** Use explicit Python type hints (`Optional`, `Dict[str, Any]`, `List[str]`, `Tuple`, etc.) on all function declarations.
- **Design Tokens:**
  - Backgrounds: `#121212` (canvas), `#0D0F14` (window chrome/header), `#1A1A1A` (cards), `#1E222A` (active navigation / pills).
  - Accents: `#FF5252` (Tomato Red), `#E03E3E` (hover), `#FF6B6B` (light).
  - Borders & Dividers: `#2A2A2A` and `#262626`.
  - Typography: Pure stark white (`#FFFFFF`) for headers/titles, muted gray (`#737373` / `#94A3B8`) for secondary text.
- **Data Model Conventions:**
  - Status normalization: Planner status must use normalized lowercase weekday names (`"monday"`, `"tuesday"`, etc.) or `"backlog"`. Use `normalize_status()` in `data_manager.py`.
  - Task objects require: `id` (uuid hex), `title`, `category`, `tags` (list of strings prefixed with `#`), `completed` (bool), `pomodoros` (int), `target_pomodoros` (int), `due_date` (`YYYY-MM-DD`), `status`, `planner_status`, and `created_at` (ISO timestamp).
  - Brain Dump objects: `{ "id": str, "text": str, "timestamp": str }` isolated from tasks until explicitly promoted.
- **Threading:** Audio chimes (`Notifier.play_sound_async`) and background timers must run on daemon threads or Tkinter `.after()` callbacks to prevent locking the UI thread.
