import React, { useState } from 'react';
import { Task } from '../types';
import { WEEKDAYS, StorageService } from '../services/storage';

interface WeeklyPlannerProps {
  tasks: Task[];
  availableTags: string[];
  onAddTask: (title: string, tag: string, targetPomos: number, status: string) => void;
  onMoveTask: (taskId: string, targetStatus: string) => void;
  onToggleTask: (taskId: string) => void;
  onDeleteTask: (taskId: string) => void;
}

export const WeeklyPlanner: React.FC<WeeklyPlannerProps> = ({
  tasks,
  availableTags,
  onAddTask,
  onMoveTask,
  onToggleTask,
  onDeleteTask
}) => {
  const [backlogInput, setBacklogInput] = useState('');
  const [selectedTag, setSelectedTag] = useState(availableTags[0] || '#Work');
  const [moveMenuTaskId, setMoveMenuTaskId] = useState<string | null>(null);

  const todayWeekday = StorageService.getTodayWeekday();

  const handleAddBacklog = (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (!backlogInput.trim()) return;
    onAddTask(backlogInput.trim(), selectedTag, 1, 'backlog');
    setBacklogInput('');
  };

  const columns = [
    { key: 'backlog', title: '📋 Backlog' },
    ...WEEKDAYS.map((day) => ({
      key: day,
      title: `${day.slice(0, 3).toUpperCase()}${day === todayWeekday ? ' (Today)' : ''}`
    }))
  ];

  return (
    <div>
      <div style={{ marginBottom: 12 }}>
        <h2 style={{ fontSize: 20, fontWeight: 800, color: '#FFFFFF' }}>Weekly Sprint Planner</h2>
        <p style={{ fontSize: 11, color: 'var(--text-muted)' }}>
          Swipe horizontally across days to organize your weekly sprint
        </p>
      </div>

      {/* Quick Add to Backlog */}
      <div className="card" style={{ padding: '8px 10px', marginBottom: 14 }}>
        <div style={{ display: 'flex', gap: 6, alignItems: 'center' }}>
          <select
            value={selectedTag}
            onChange={(e) => setSelectedTag(e.target.value)}
            style={{
              height: 28,
              backgroundColor: '#242424',
              color: '#FFFFFF',
              border: 'none',
              borderRadius: 5,
              padding: '0 6px',
              fontSize: 10,
              fontWeight: 600,
              outline: 'none'
            }}
          >
            {availableTags.map((tag) => (
              <option key={tag} value={tag}>{tag}</option>
            ))}
          </select>
          <input
            type="text"
            value={backlogInput}
            onChange={(e) => setBacklogInput(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleAddBacklog()}
            placeholder="Add new task to Backlog..."
            style={{
              flex: 1,
              height: 30,
              background: 'transparent',
              border: 'none',
              color: '#FFFFFF',
              fontSize: 12,
              outline: 'none'
            }}
          />
          <button
            className="btn-touch"
            onClick={() => handleAddBacklog()}
            style={{
              height: 28,
              padding: '0 10px',
              backgroundColor: 'var(--tomato-red)',
              color: '#FFFFFF',
              borderRadius: 6,
              fontSize: 11,
              fontWeight: 700
            }}
          >
            + Add
          </button>
        </div>
      </div>

      {/* Horizontal Scrolling Day Columns */}
      <div style={{
        display: 'flex',
        overflowX: 'auto',
        gap: 12,
        paddingBottom: 16,
        WebkitOverflowScrolling: 'touch'
      }}>
        {columns.map((col) => {
          const colTasks = tasks.filter((t) => {
            const st = (t.status || t.planner_status || 'backlog').toLowerCase();
            return st === col.key;
          });

          const totalPomos = colTasks.reduce((acc, t) => acc + (t.target_pomodoros || 1), 0);
          const isToday = col.key === todayWeekday;

          return (
            <div
              key={col.key}
              style={{
                minWidth: 260,
                maxWidth: 280,
                flex: '0 0 auto',
                backgroundColor: '#161616',
                border: isToday ? '1px solid var(--tomato-red)' : '1px solid var(--border-subtle)',
                borderRadius: 10,
                padding: 10,
                display: 'flex',
                flexDirection: 'column',
                height: 'calc(100vh - 270px)'
              }}
            >
              {/* Column Header */}
              <div style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                paddingBottom: 8,
                borderBottom: '1px solid var(--border-subtle)',
                marginBottom: 8
              }}>
                <span style={{
                  fontSize: 12,
                  fontWeight: 700,
                  color: isToday ? 'var(--tomato-red)' : '#FFFFFF'
                }}>
                  {col.title}
                </span>
                <span style={{
                  fontSize: 10,
                  fontWeight: 700,
                  color: totalPomos > 10 ? '#F59E0B' : 'var(--text-muted)',
                  backgroundColor: '#202020',
                  padding: '2px 6px',
                  borderRadius: 4
                }}>
                  {totalPomos} 🍅
                </span>
              </div>

              {/* Tasks List */}
              <div style={{
                flex: 1,
                overflowY: 'auto',
                display: 'flex',
                flexDirection: 'column',
                gap: 6
              }}>
                {colTasks.length === 0 ? (
                  <div style={{
                    textAlign: 'center',
                    padding: '30px 0',
                    color: 'var(--text-subtle)',
                    fontSize: 11
                  }}>
                    No tasks
                  </div>
                ) : (
                  colTasks.map((task) => (
                    <div
                      key={task.id}
                      style={{
                        backgroundColor: '#1F1F1F',
                        border: '1px solid var(--border-subtle)',
                        borderRadius: 6,
                        padding: '8px 10px',
                        display: 'flex',
                        flexDirection: 'column',
                        gap: 4
                      }}
                    >
                      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: 6, flex: 1, overflow: 'hidden' }}>
                          <input
                            type="checkbox"
                            checked={task.completed}
                            onChange={() => onToggleTask(task.id)}
                            style={{ width: 14, height: 14, accentColor: 'var(--tomato-red)', cursor: 'pointer' }}
                          />
                          <span style={{
                            fontSize: 12,
                            fontWeight: 600,
                            color: task.completed ? 'var(--text-muted)' : '#FFFFFF',
                            textDecoration: task.completed ? 'line-through' : 'none',
                            whiteSpace: 'nowrap',
                            overflow: 'hidden',
                            textOverflow: 'ellipsis'
                          }}>
                            {task.title}
                          </span>
                        </div>
                        <span style={{ fontSize: 10, color: 'var(--text-muted)', marginLeft: 4 }}>
                          {task.pomodoros}/{task.target_pomodoros} 🍅
                        </span>
                      </div>

                      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginTop: 4 }}>
                        <div style={{ display: 'flex', gap: 4 }}>
                          {task.tags.map((t) => (
                            <span key={t} style={{ fontSize: 9, color: 'var(--tomato-light)' }}>
                              {t}
                            </span>
                          ))}
                        </div>

                        {/* Quick Move Button */}
                        <div style={{ display: 'flex', gap: 4 }}>
                          <button
                            className="btn-touch"
                            onClick={() => setMoveMenuTaskId(moveMenuTaskId === task.id ? null : task.id)}
                            style={{
                              height: 22,
                              padding: '0 6px',
                              borderRadius: 4,
                              fontSize: 10,
                              backgroundColor: '#2A2A2A',
                              color: '#FFFFFF'
                            }}
                          >
                            Move ▾
                          </button>
                          <button
                            className="btn-touch"
                            onClick={() => onDeleteTask(task.id)}
                            style={{ height: 22, width: 22, fontSize: 10, color: 'var(--text-subtle)' }}
                          >
                            ✕
                          </button>
                        </div>
                      </div>

                      {/* Move Dropdown Menu */}
                      {moveMenuTaskId === task.id && (
                        <div style={{
                          marginTop: 6,
                          padding: 6,
                          backgroundColor: '#262626',
                          borderRadius: 6,
                          display: 'grid',
                          gridTemplateColumns: 'repeat(4, 1fr)',
                          gap: 4
                        }}>
                          {columns.map((c) => (
                            <button
                              key={c.key}
                              className="btn-touch"
                              onClick={() => {
                                onMoveTask(task.id, c.key);
                                setMoveMenuTaskId(null);
                              }}
                              style={{
                                height: 24,
                                fontSize: 9,
                                fontWeight: 600,
                                backgroundColor: c.key === col.key ? 'var(--tomato-red)' : '#181818',
                                color: '#FFFFFF',
                                borderRadius: 3
                              }}
                            >
                              {c.key === 'backlog' ? 'Backlog' : c.key.slice(0, 3)}
                            </button>
                          ))}
                        </div>
                      )}
                    </div>
                  ))
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
