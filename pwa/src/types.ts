export type TimerMode = 'focus' | 'short_break' | 'long_break';
export type TabType = 'dashboard' | 'planner' | 'insights' | 'settings';

export interface Task {
  id: string;
  title: string;
  category: string;
  tags: string[];
  completed: boolean;
  completed_date?: string | null;
  completed_at?: string | null;
  pomodoros: number;
  target_pomodoros: number;
  due_date: string | null;
  status: string; // 'monday', ..., 'sunday', 'backlog'
  planner_status: string;
  created_at: string;
}

export interface BrainDump {
  id: string;
  text: string;
  timestamp: string;
}

export interface HistoryEntry {
  id: string;
  date: string; // YYYY-MM-DD
  timestamp: string; // ISO
  type: TimerMode;
  duration_min: number;
  task_id: string | null;
  task_title: string | null;
}

export interface Settings {
  focus_duration_min: number;
  short_break_min: number;
  long_break_min: number;
  long_break_interval: number;
  sound_enabled: boolean;
  notifications_enabled: boolean;
  weekly_target_hours: number;
  monthly_target_hours: number;
  tag_targets_hours: Record<string, number>;
}

export interface SessionState {
  pomodoro_cycle_count: number;
  active_task_id: string | null;
}

export interface AppData {
  settings: Settings;
  categories: string[];
  available_tags: string[];
  tasks: Task[];
  brain_dumps: BrainDump[];
  session_state: SessionState;
  history: HistoryEntry[];
}
