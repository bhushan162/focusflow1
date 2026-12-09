import React, { useState, useCallback } from 'react';
import { AppData, TabType, TimerMode, Task, BrainDump, Settings } from './types';
import { StorageService, DEFAULT_DATA } from './services/storage';
import { useTimer } from './hooks/useTimer';
import { TimerDial } from './components/TimerDial';
import { DurationPresets } from './components/DurationPresets';
import { FocusQueue } from './components/FocusQueue';
import { WeeklyPlanner } from './components/WeeklyPlanner';
import { InsightsView } from './components/InsightsView';
import { SettingsView } from './components/SettingsView';
import { BrainDumpModal } from './components/BrainDumpModal';
import { BottomNav } from './components/BottomNav';
import { Toast, ToastMessage } from './components/Toast';

export const App: React.FC = () => {
  const [data, setData] = useState<AppData>(() => {
    const loaded = StorageService.load();
    return StorageService.autoRollover(loaded);
  });

  const [activeTab, setActiveTab] = useState<TabType>('dashboard');
  const [isBrainDumpOpen, setIsBrainDumpOpen] = useState(false);
  const [toast, setToast] = useState<ToastMessage | null>(null);

  const showToast = useCallback((title: string, message: string, color?: string) => {
    setToast({
      id: String(Date.now()),
      title,
      message,
      color
    });
  }, []);

  // Save changes to localStorage
  const updateData = useCallback((updater: (prev: AppData) => AppData) => {
    setData((prev) => {
      const next = updater(prev);
      StorageService.save(next);
      return next;
    });
  }, []);

  // Session completion handler
  const handleSessionComplete = useCallback((completedMode: TimerMode, durationMin: number) => {
    const todayStr = StorageService.getTodayDateString();
    const nowIso = new Date().toISOString();

    updateData((prev) => {
      const activeTask = prev.tasks.find((t) => t.id === prev.session_state.active_task_id);

      // 1. Record History Entry
      const newHistoryEntry = {
        id: Math.random().toString(36).substring(2, 9),
        date: todayStr,
        timestamp: nowIso,
        type: completedMode,
        duration_min: durationMin,
        task_id: activeTask ? activeTask.id : null,
        task_title: activeTask ? activeTask.title : null
      };

      // 2. Increment task pomodoro count if in focus mode
      let updatedTasks = prev.tasks;
      if (completedMode === 'focus' && activeTask) {
        updatedTasks = prev.tasks.map((t) =>
          t.id === activeTask.id ? { ...t, pomodoros: (t.pomodoros || 0) + 1 } : t
        );
      }

      // 3. Advance Session Cycle
      let nextCycle = prev.session_state.pomodoro_cycle_count;
      let nextMode: TimerMode = 'focus';

      if (completedMode === 'focus') {
        if (nextCycle >= prev.settings.long_break_interval) {
          nextCycle = 1;
          nextMode = 'long_break';
          showToast('Focus session complete!', 'Time for an extended long break.', '#8B5CF6');
        } else {
          nextCycle += 1;
          nextMode = 'short_break';
          showToast('Focus session complete!', 'Time for a 5 min short break.', '#10B981');
        }
      } else {
        nextMode = 'focus';
        showToast('Break complete!', 'Ready to start your next focus session?', '#FF5252');
      }

      changeMode(nextMode);

      return {
        ...prev,
        history: [...prev.history, newHistoryEntry],
        tasks: updatedTasks,
        session_state: {
          ...prev.session_state,
          pomodoro_cycle_count: nextCycle
        }
      };
    });
  }, [updateData, showToast]);

  const {
    mode,
    isRunning,
    timeRemaining,
    totalDuration,
    toggleTimer,
    resetTimer,
    changeMode
  } = useTimer({
    settings: data.settings,
    onSessionComplete: handleSessionComplete
  });

  // Skip Timer manually
  const handleSkipTimer = () => {
    if (mode === 'focus') {
      changeMode('short_break');
      showToast('Session Skipped', 'Moved to break.', '#10B981');
    } else {
      changeMode('focus');
      showToast('Break Skipped', 'Ready to focus.', '#FF5252');
    }
  };

  // 1-Click Duration Preset Switcher
  const handleSelectPreset = (mins: number) => {
    if (isRunning) {
      showToast('Timer Running', 'Pause or reset before switching presets.', '#F59E0B');
      return;
    }
    updateData((prev) => ({
      ...prev,
      settings: { ...prev.settings, focus_duration_min: mins }
    }));
    changeMode('focus', mins);
    const label = mins === 25 ? 'DSA / LeetCode' : 'Deep Work';
    showToast('⏱ Preset Switched', `Focus duration set to ${mins} min (${label}).`, 'var(--tomato-red)');
  };

  // Task Handlers
  const handleAddTask = (title: string, tag: string, targetPomos: number, status?: string) => {
    const todayWeekday = StorageService.getTodayWeekday();
    const todayStr = StorageService.getTodayDateString();

    const newTask: Task = {
      id: Math.random().toString(36).substring(2, 9),
      title: title.trim(),
      category: tag.replace('#', ''),
      tags: [tag],
      completed: false,
      completed_date: null,
      completed_at: null,
      pomodoros: 0,
      target_pomodoros: targetPomos,
      due_date: todayStr,
      status: status || todayWeekday,
      planner_status: status || todayWeekday,
      created_at: new Date().toISOString()
    };

    updateData((prev) => ({
      ...prev,
      tasks: [newTask, ...prev.tasks],
      session_state: {
        ...prev.session_state,
        active_task_id: prev.session_state.active_task_id || newTask.id
      }
    }));
    showToast('Task Created', `Added "${title}" to your queue.`);
  };

  const handleToggleTask = (taskId: string) => {
    const todayStr = StorageService.getTodayDateString();
    const nowIso = new Date().toISOString();

    updateData((prev) => ({
      ...prev,
      tasks: prev.tasks.map((t) => {
        if (t.id === taskId) {
          const nextComp = !t.completed;
          return {
            ...t,
            completed: nextComp,
            completed_date: nextComp ? todayStr : null,
            completed_at: nextComp ? nowIso : null
          };
        }
        return t;
      })
    }));
  };

  const handleSelectActiveTask = (taskId: string) => {
    updateData((prev) => ({
      ...prev,
      session_state: {
        ...prev.session_state,
        active_task_id: taskId
      }
    }));
    const t = data.tasks.find((task) => task.id === taskId);
    if (t) showToast('Active Task Set', `Now focusing on "${t.title}".`);
  };

  const handleMoveTask = (taskId: string, targetStatus: string) => {
    updateData((prev) => ({
      ...prev,
      tasks: prev.tasks.map((t) =>
        t.id === taskId
          ? { ...t, status: targetStatus, planner_status: targetStatus }
          : t
      )
    }));
    showToast('Task Moved', `Moved task to ${targetStatus.toUpperCase()}.`);
  };

  const handleDeleteTask = (taskId: string) => {
    updateData((prev) => ({
      ...prev,
      tasks: prev.tasks.filter((t) => t.id !== taskId),
      session_state: {
        ...prev.session_state,
        active_task_id: prev.session_state.active_task_id === taskId ? null : prev.session_state.active_task_id
      }
    }));
  };

  // Brain Dump Handlers
  const handleAddDump = (text: string) => {
    const newDump: BrainDump = {
      id: Math.random().toString(36).substring(2, 9),
      text,
      timestamp: new Date().toISOString()
    };
    updateData((prev) => ({
      ...prev,
      brain_dumps: [newDump, ...prev.brain_dumps]
    }));
    showToast('🧠 Saved to Brain Dump', text);
  };

  const handlePromoteDump = (dumpId: string) => {
    const dump = data.brain_dumps.find((d) => d.id === dumpId);
    if (!dump) return;

    handleAddTask(dump.text, '#Dump', 1, 'backlog');
    handleDeleteDump(dumpId);
  };

  const handleDeleteDump = (dumpId: string) => {
    updateData((prev) => ({
      ...prev,
      brain_dumps: prev.brain_dumps.filter((d) => d.id !== dumpId)
    }));
  };

  // Settings Handlers
  const handleUpdateSettings = (newSettings: Partial<Settings>) => {
    updateData((prev) => ({
      ...prev,
      settings: { ...prev.settings, ...newSettings }
    }));
  };

  const handleAddTag = (tag: string) => {
    if (data.available_tags.includes(tag)) return;
    updateData((prev) => ({
      ...prev,
      available_tags: [...prev.available_tags, tag]
    }));
  };

  const handleDeleteTag = (tag: string) => {
    updateData((prev) => ({
      ...prev,
      available_tags: prev.available_tags.filter((t) => t !== tag)
    }));
  };

  const handleClearAllData = () => {
    setData(DEFAULT_DATA);
    StorageService.save(DEFAULT_DATA);
    resetTimer();
    showToast('Data Cleared', 'All tasks, history, and brain dumps wiped.');
  };

  // Export backup file
  const handleExportData = () => {
    try {
      const dataStr = 'data:text/json;charset=utf-8,' + encodeURIComponent(JSON.stringify(data, null, 2));
      const downloadAnchor = document.createElement('a');
      downloadAnchor.setAttribute('href', dataStr);
      const nowStr = StorageService.getTodayDateString();
      downloadAnchor.setAttribute('download', `focusflow_backup_${nowStr}.json`);
      document.body.appendChild(downloadAnchor);
      downloadAnchor.click();
      downloadAnchor.remove();
      showToast('Backup Exported', 'Saved focusflow_backup.json to your device.');
    } catch {
      showToast('Export Failed', 'Could not export backup.', '#EF4444');
    }
  };

  // Import backup file
  const handleImportData = (jsonStr: string) => {
    try {
      const parsed = JSON.parse(jsonStr);
      if (!parsed || typeof parsed !== 'object') {
        throw new Error('Invalid JSON');
      }
      const restored: AppData = {
        ...DEFAULT_DATA,
        ...parsed,
        settings: { ...DEFAULT_DATA.settings, ...(parsed.settings || {}) },
        session_state: { ...DEFAULT_DATA.session_state, ...(parsed.session_state || {}) }
      };
      setData(restored);
      StorageService.save(restored);
      showToast('Backup Restored', `Restored ${restored.tasks.length} tasks and ${restored.history.length} sessions.`, 'var(--tomato-red)');
    } catch {
      showToast('Import Error', 'The selected file is not a valid FocusFlow backup.', '#EF4444');
    }
  };

  return (
    <>
      <Toast toast={toast} onDismiss={() => setToast(null)} />

      {/* Main Tab Content */}
      <div className="app-content">
        {activeTab === 'dashboard' && (
          <div>
            <TimerDial
              mode={mode}
              isRunning={isRunning}
              timeRemaining={timeRemaining}
              totalDuration={totalDuration}
              cycleCount={data.session_state.pomodoro_cycle_count}
              cycleInterval={data.settings.long_break_interval}
              onToggleTimer={toggleTimer}
              onResetTimer={resetTimer}
              onSkipTimer={handleSkipTimer}
              onChangeMode={changeMode}
            />

            <DurationPresets
              currentMinutes={data.settings.focus_duration_min}
              isRunning={isRunning}
              onSelectPreset={handleSelectPreset}
            />

            <FocusQueue
              tasks={data.tasks}
              activeTaskId={data.session_state.active_task_id}
              availableTags={data.available_tags}
              onAddTask={(title, tag, pomos) => handleAddTask(title, tag, pomos)}
              onToggleTask={handleToggleTask}
              onSelectActiveTask={handleSelectActiveTask}
              onDeleteTask={handleDeleteTask}
            />
          </div>
        )}

        {activeTab === 'planner' && (
          <WeeklyPlanner
            tasks={data.tasks}
            availableTags={data.available_tags}
            onAddTask={handleAddTask}
            onMoveTask={handleMoveTask}
            onToggleTask={handleToggleTask}
            onDeleteTask={handleDeleteTask}
          />
        )}

        {activeTab === 'insights' && (
          <InsightsView
            history={data.history}
            settings={data.settings}
            tasks={data.tasks}
          />
        )}

        {activeTab === 'settings' && (
          <SettingsView
            settings={data.settings}
            availableTags={data.available_tags}
            onUpdateSettings={handleUpdateSettings}
            onAddTag={handleAddTag}
            onDeleteTag={handleDeleteTag}
            onExportData={handleExportData}
            onImportData={handleImportData}
            onClearAllData={handleClearAllData}
          />
        )}
      </div>

      {/* Brain Dump Sheet */}
      <BrainDumpModal
        isOpen={isBrainDumpOpen}
        dumps={data.brain_dumps}
        onClose={() => setIsBrainDumpOpen(false)}
        onAddDump={handleAddDump}
        onPromoteDump={handlePromoteDump}
        onDeleteDump={handleDeleteDump}
      />

      {/* iOS Native Bottom Tab Bar */}
      <BottomNav
        activeTab={activeTab}
        onChangeTab={setActiveTab}
        onOpenBrainDump={() => setIsBrainDumpOpen(true)}
      />
    </>
  );
};
