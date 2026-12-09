import { AppData } from '../types';

const STORAGE_KEY = 'focusflow_app_data';

export const WEEKDAYS = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday'] as const;

export const DEFAULT_DATA: AppData = {
  settings: {
    focus_duration_min: 50,
    short_break_min: 5,
    long_break_min: 15,
    long_break_interval: 4,
    sound_enabled: true,
    notifications_enabled: true,
    weekly_target_hours: 20,
    monthly_target_hours: 80,
    tag_targets_hours: {
      '#DSA': 15,
      '#Work': 25
    }
  },
  categories: ['Work', 'Study', 'Personal', 'Project', 'Admin'],
  available_tags: ['#DSA', '#Work', '#Study', '#Build', '#Revise'],
  tasks: [],
  brain_dumps: [],
  session_state: {
    pomodoro_cycle_count: 1,
    active_task_id: null
  },
  history: []
};

export class StorageService {
  public static load(): AppData {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) {
        this.save(DEFAULT_DATA);
        return DEFAULT_DATA;
      }
      const parsed = JSON.parse(raw);
      // Merge defaults for missing keys
      return {
        ...DEFAULT_DATA,
        ...parsed,
        settings: { ...DEFAULT_DATA.settings, ...(parsed.settings || {}) },
        session_state: { ...DEFAULT_DATA.session_state, ...(parsed.session_state || {}) }
      };
    } catch {
      return DEFAULT_DATA;
    }
  }

  public static save(data: AppData): void {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(data));
    } catch (e) {
      console.error('Failed to save to localStorage', e);
    }
  }

  public static getTodayWeekday(): string {
    const dayIdx = new Date().getDay(); // 0 is Sunday
    // Convert to Monday = 0, Sunday = 6
    const adjustedIdx = dayIdx === 0 ? 6 : dayIdx - 1;
    return WEEKDAYS[adjustedIdx];
  }

  public static getTodayDateString(): string {
    const now = new Date();
    const year = now.getFullYear();
    const month = String(now.getMonth() + 1).padStart(2, '0');
    const day = String(now.getDate()).padStart(2, '0');
    return `${year}-${month}-${day}`;
  }

  public static autoRollover(data: AppData): AppData {
    const todayWeekday = this.getTodayWeekday();
    const todayIdx = WEEKDAYS.indexOf(todayWeekday as typeof WEEKDAYS[number]);
    const pastWeekdays = new Set(WEEKDAYS.slice(0, todayIdx));

    let modified = false;
    const updatedTasks = data.tasks.map((task) => {
      if (!task.completed && pastWeekdays.has(task.status.toLowerCase() as typeof WEEKDAYS[number])) {
        modified = true;
        return {
          ...task,
          status: todayWeekday,
          planner_status: todayWeekday
        };
      }
      return task;
    });

    if (modified) {
      const updatedData = { ...data, tasks: updatedTasks };
      this.save(updatedData);
      return updatedData;
    }
    return data;
  }
}
