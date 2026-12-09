import React, { useState } from 'react';
import { Task } from '../types';

interface FocusQueueProps {
  tasks: Task[];
  activeTaskId: string | null;
  availableTags: string[];
  onAddTask: (title: string, tag: string, targetPomos: number) => void;
  onToggleTask: (taskId: string) => void;
  onSelectActiveTask: (taskId: string) => void;
  onDeleteTask: (taskId: string) => void;
}

export const FocusQueue: React.FC<FocusQueueProps> = ({
  tasks,
  activeTaskId,
  availableTags,
  onAddTask,
  onToggleTask,
  onSelectActiveTask,
  onDeleteTask
}) => {
  const [title, setTitle] = useState('');
  const [selectedTag, setSelectedTag] = useState(availableTags[0] || '#Work');
  const [targetPomos, setTargetPomos] = useState(1);

  const activeTask = tasks.find((t) => t.id === activeTaskId);

  // Filter tasks for Today's view
  const activeTasks = tasks.filter((t) => !t.completed);
  const completedTasks = tasks.filter((t) => t.completed);

  const handleSubmit = (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (!title.trim()) return;
    onAddTask(title.trim(), selectedTag, targetPomos);
    setTitle('');
  };

  return (
    <div style={{ marginTop: 8 }}>
      {/* Active Task Banner */}
      <div style={{
        backgroundColor: '#16181D',
        border: '1px solid var(--border-subtle)',
        borderRadius: 8,
        padding: '8px 12px',
        marginBottom: 12,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between'
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 6, overflow: 'hidden' }}>
          <span style={{ fontSize: 13 }}>🎯</span>
          <span style={{
            fontSize: 12,
            color: activeTask ? '#FFFFFF' : 'var(--text-muted)',
            fontWeight: activeTask ? 600 : 400,
            whiteSpace: 'nowrap',
            overflow: 'hidden',
            textOverflow: 'ellipsis'
          }}>
            {activeTask ? activeTask.title : 'General Focus (No task selected)'}
          </span>
        </div>
        {activeTask && (
          <span style={{ fontSize: 11, color: 'var(--tomato-red)', fontWeight: 700 }}>
            {activeTask.pomodoros}/{activeTask.target_pomodoros} 🍅
          </span>
        )}
      </div>

      {/* Compact Mini-Form Card for adding tasks */}
      <div className="card" style={{ padding: '8px 10px', marginBottom: 14 }}>
        <input
          type="text"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && handleSubmit()}
          placeholder="What are you working on?..."
          style={{
            width: '100%',
            height: 32,
            background: 'transparent',
            border: 'none',
            color: '#FFFFFF',
            fontSize: 13,
            outline: 'none',
            marginBottom: 6
          }}
        />

        {/* Bottom Control Row */}
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            {/* Tag Selector */}
            <select
              value={selectedTag}
              onChange={(e) => setSelectedTag(e.target.value)}
              style={{
                height: 26,
                backgroundColor: '#242424',
                color: '#FFFFFF',
                border: 'none',
                borderRadius: 5,
                padding: '0 8px',
                fontSize: 11,
                fontWeight: 600,
                outline: 'none'
              }}
            >
              {availableTags.map((tag) => (
                <option key={tag} value={tag}>{tag}</option>
              ))}
            </select>

            {/* Pomodoro Stepper */}
            <div style={{
              display: 'flex',
              alignItems: 'center',
              backgroundColor: '#242424',
              borderRadius: 5,
              height: 26,
              padding: '0 4px'
            }}>
              <button
                type="button"
                className="btn-touch"
                onClick={() => setTargetPomos((p) => Math.max(1, p - 1))}
                style={{ height: 22, width: 20, fontSize: 13, color: 'var(--text-muted)' }}
              >
                −
              </button>
              <span style={{ fontSize: 11, fontWeight: 700, margin: '0 4px', color: '#FFFFFF' }}>
                {targetPomos} 🍅
              </span>
              <button
                type="button"
                className="btn-touch"
                onClick={() => setTargetPomos((p) => Math.min(10, p + 1))}
                style={{ height: 22, width: 20, fontSize: 13, color: 'var(--text-muted)' }}
              >
                +
              </button>
            </div>
          </div>

          <button
            type="button"
            className="btn-touch"
            onClick={() => handleSubmit()}
            style={{
              height: 26,
              padding: '0 12px',
              backgroundColor: 'var(--tomato-red)',
              color: '#FFFFFF',
              borderRadius: 5,
              fontSize: 11,
              fontWeight: 700
            }}
          >
            + Add
          </button>
        </div>
      </div>

      {/* Focus Queue Header */}
      <div style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        margin: '14px 2px 8px 2px'
      }}>
        <span style={{ fontSize: 12, fontWeight: 800, letterSpacing: 1, color: 'var(--text-muted)' }}>
          TODAY'S FOCUS QUEUE
        </span>
        <span style={{ fontSize: 11, fontWeight: 600, color: 'var(--text-muted)' }}>
          {completedTasks.length}/{tasks.length} done
        </span>
      </div>

      {/* Task List */}
      {tasks.length === 0 ? (
        <div style={{
          textAlign: 'center',
          padding: '24px 0',
          color: 'var(--text-subtle)',
          fontSize: 12
        }}>
          No tasks scheduled for today.<br />Add a task above to start your flow!
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
          {/* Active Tasks */}
          {activeTasks.map((task) => (
            <div
              key={task.id}
              style={{
                backgroundColor: task.id === activeTaskId ? '#1E191A' : 'var(--bg-card)',
                border: task.id === activeTaskId ? '1px solid var(--tomato-red)' : '1px solid var(--border-subtle)',
                borderRadius: 8,
                padding: '10px 12px',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                transition: 'border 0.2s ease'
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: 10, flex: 1, overflow: 'hidden' }}>
                <input
                  type="checkbox"
                  checked={task.completed}
                  onChange={() => onToggleTask(task.id)}
                  style={{ width: 18, height: 18, accentColor: 'var(--tomato-red)', cursor: 'pointer' }}
                />
                <div style={{ display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
                  <span style={{
                    fontSize: 13,
                    fontWeight: 600,
                    color: '#FFFFFF',
                    whiteSpace: 'nowrap',
                    overflow: 'hidden',
                    textOverflow: 'ellipsis'
                  }}>
                    {task.title}
                  </span>
                  <div style={{ display: 'flex', gap: 6, marginTop: 2 }}>
                    {task.tags.map((t) => (
                      <span key={t} style={{ fontSize: 10, color: 'var(--tomato-light)', fontWeight: 600 }}>
                        {t}
                      </span>
                    ))}
                  </div>
                </div>
              </div>

              <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                <span style={{ fontSize: 11, color: 'var(--text-muted)', fontWeight: 600 }}>
                  {task.pomodoros}/{task.target_pomodoros} 🍅
                </span>
                <button
                  className="btn-touch"
                  onClick={() => onSelectActiveTask(task.id)}
                  style={{
                    height: 26,
                    padding: '0 8px',
                    borderRadius: 4,
                    fontSize: 11,
                    backgroundColor: task.id === activeTaskId ? 'var(--tomato-red)' : '#262626',
                    color: '#FFFFFF'
                  }}
                >
                  {task.id === activeTaskId ? 'Focused' : 'Focus'}
                </button>
                <button
                  className="btn-touch"
                  onClick={() => onDeleteTask(task.id)}
                  style={{ height: 26, width: 26, fontSize: 12, color: 'var(--text-subtle)' }}
                >
                  ✕
                </button>
              </div>
            </div>
          ))}

          {/* Completed Tasks */}
          {completedTasks.map((task) => (
            <div
              key={task.id}
              style={{
                backgroundColor: '#151515',
                border: '1px solid #1E1E1E',
                borderRadius: 8,
                padding: '8px 12px',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                opacity: 0.6
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: 10, flex: 1 }}>
                <input
                  type="checkbox"
                  checked={task.completed}
                  onChange={() => onToggleTask(task.id)}
                  style={{ width: 16, height: 16, accentColor: 'var(--tomato-red)', cursor: 'pointer' }}
                />
                <span style={{
                  fontSize: 13,
                  textDecoration: 'line-through',
                  color: 'var(--text-muted)'
                }}>
                  {task.title}
                </span>
              </div>
              <button
                className="btn-touch"
                onClick={() => onDeleteTask(task.id)}
                style={{ height: 24, width: 24, fontSize: 11, color: 'var(--text-subtle)' }}
              >
                ✕
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
