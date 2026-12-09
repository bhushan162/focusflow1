import React, { useState } from 'react';
import { HistoryEntry, Settings, Task } from '../types';

interface InsightsViewProps {
  history: HistoryEntry[];
  settings: Settings;
  tasks: Task[];
}

export const InsightsView: React.FC<InsightsViewProps> = ({ history, settings, tasks }) => {
  const [selectedDayInfo, setSelectedDayInfo] = useState<string | null>(null);

  const now = new Date();
  const currentYear = now.getFullYear();
  const currentMonth = now.getMonth(); // 0-indexed
  const todayStr = `${currentYear}-${String(currentMonth + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`;

  // 1. Calculate Total Focus Time & Trend
  const focusEntries = history.filter((h) => h.type === 'focus');
  const totalFocusMinutes = focusEntries.reduce((acc, h) => acc + (h.duration_min || 0), 0);
  const totalHours = (totalFocusMinutes / 60).toFixed(1);

  // Week-over-Week Calculation
  const dayOfWeek = now.getDay() === 0 ? 6 : now.getDay() - 1; // Mon = 0
  const startOfThisWeek = new Date(currentYear, currentMonth, now.getDate() - dayOfWeek);
  const startOfLastWeek = new Date(startOfThisWeek.getTime() - 7 * 86400000);
  const endOfLastWeek = new Date(startOfThisWeek.getTime() - 1);

  let thisWeekMin = 0;
  let lastWeekMin = 0;
  focusEntries.forEach((h) => {
    const entryDate = new Date(h.date);
    if (entryDate >= startOfThisWeek) {
      thisWeekMin += h.duration_min || 0;
    } else if (entryDate >= startOfLastWeek && entryDate <= endOfLastWeek) {
      lastWeekMin += h.duration_min || 0;
    }
  });

  const wowPct = lastWeekMin === 0
    ? (thisWeekMin > 0 ? 100 : 0)
    : Math.round(((thisWeekMin - lastWeekMin) / lastWeekMin) * 100);

  // 2. Targets Progress
  const weekHours = Number((thisWeekMin / 60).toFixed(1));
  const weekTarget = settings.weekly_target_hours || 20;
  const weekPct = Math.min(100, Math.round((weekHours / weekTarget) * 100));

  // Current Month focus hours
  const monthPrefix = `${currentYear}-${String(currentMonth + 1).padStart(2, '0')}`;
  const monthEntries = focusEntries.filter((h) => h.date.startsWith(monthPrefix));
  const monthMin = monthEntries.reduce((acc, h) => acc + (h.duration_min || 0), 0);
  const monthHours = Number((monthMin / 60).toFixed(1));
  const monthTarget = settings.monthly_target_hours || 80;
  const monthPct = Math.min(100, Math.round((monthHours / monthTarget) * 100));

  // 3. Monthly Heatmap Data
  const daysInMonth = new Date(currentYear, currentMonth + 1, 0).getDate();
  const firstDayWeekday = new Date(currentYear, currentMonth, 1).getDay();
  const adjustedFirstDay = firstDayWeekday === 0 ? 6 : firstDayWeekday - 1; // Mon = 0

  const dayMap: Record<string, { minutes: number; sessions: number }> = {};
  monthEntries.forEach((h) => {
    if (!dayMap[h.date]) dayMap[h.date] = { minutes: 0, sessions: 0 };
    dayMap[h.date].minutes += h.duration_min || 0;
    dayMap[h.date].sessions += 1;
  });

  const heatmapDays = [];
  let activeDaysCount = 0;
  let maxDayHours = 0;
  let peakDayStr = 'None';

  for (let d = 1; d <= daysInMonth; d++) {
    const dStr = `${currentYear}-${String(currentMonth + 1).padStart(2, '0')}-${String(d).padStart(2, '0')}`;
    const data = dayMap[dStr] || { minutes: 0, sessions: 0 };
    const hrs = Number((data.minutes / 60).toFixed(1));

    if (hrs > 0) activeDaysCount++;
    if (hrs > maxDayHours) {
      maxDayHours = hrs;
      peakDayStr = `Day ${d} (${hrs}h)`;
    }

    let level = 0;
    if (hrs > 4.0) level = 4;
    else if (hrs > 2.5) level = 3;
    else if (hrs > 1.0) level = 2;
    else if (hrs > 0) level = 1;

    heatmapDays.push({
      day: d,
      date: dStr,
      hours: hrs,
      sessions: data.sessions,
      level,
      isToday: dStr === todayStr
    });
  }

  const levelColors = ['#1E1E1E', '#4D1B1E', '#8A2227', '#C93238', '#FF5252'];

  // 4. Tag Targets & Distribution
  const tagHours: Record<string, number> = {};
  tasks.forEach((t) => {
    const dur = ((t.pomodoros || 0) * (settings.focus_duration_min || 25)) / 60;
    t.tags.forEach((tag) => {
      tagHours[tag] = (tagHours[tag] || 0) + dur;
    });
  });

  const monthName = now.toLocaleString('default', { month: 'short' }).toUpperCase();
  const completedTasksCount = tasks.filter((t) => t.completed).length;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
      <div>
        <h2 style={{ fontSize: 20, fontWeight: 800, color: '#FFFFFF' }}>Focus Insights</h2>
        <p style={{ fontSize: 11, color: 'var(--text-muted)' }}>
          Personal Productivity & Goal Retrospective
        </p>
      </div>

      {/* Metric Cards Row */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 8 }}>
        <div className="card" style={{ padding: '12px 10px', margin: 0 }}>
          <span style={{ fontSize: 9, fontWeight: 800, color: 'var(--text-muted)' }}>TOTAL FOCUS</span>
          <p style={{ fontSize: 20, fontWeight: 800, color: '#FFFFFF', margin: '4px 0 2px 0' }}>{totalHours}h</p>
          <span style={{ fontSize: 9, color: wowPct >= 0 ? 'var(--tomato-red)' : 'var(--text-muted)' }}>
            {wowPct >= 0 ? `↑ +${wowPct}%` : `↓ ${wowPct}%`} WoW
          </span>
        </div>

        <div className="card" style={{ padding: '12px 10px', margin: 0 }}>
          <span style={{ fontSize: 9, fontWeight: 800, color: 'var(--text-muted)' }}>COMPLETED</span>
          <p style={{ fontSize: 20, fontWeight: 800, color: '#FFFFFF', margin: '4px 0 2px 0' }}>{completedTasksCount}</p>
          <span style={{ fontSize: 9, color: 'var(--text-muted)' }}>{tasks.length - completedTasksCount} active</span>
        </div>

        <div className="card" style={{ padding: '12px 10px', margin: 0 }}>
          <span style={{ fontSize: 9, fontWeight: 800, color: 'var(--text-muted)' }}>ACTIVE DAYS</span>
          <p style={{ fontSize: 20, fontWeight: 800, color: '#FFFFFF', margin: '4px 0 2px 0' }}>{activeDaysCount}</p>
          <span style={{ fontSize: 9, color: 'var(--tomato-red)' }}>this month</span>
        </div>
      </div>

      {/* Focus Targets Progress Bars */}
      <div className="card" style={{ margin: 0 }}>
        <span style={{ fontSize: 10, fontWeight: 800, color: 'var(--text-muted)', letterSpacing: 1 }}>
          FOCUS TARGETS
        </span>

        {/* Weekly Target */}
        <div style={{ marginTop: 10 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12, fontWeight: 600 }}>
            <span>Weekly Target</span>
            <span style={{ color: weekPct >= 100 ? 'var(--tomato-red)' : '#FFFFFF' }}>
              {weekHours} / {weekTarget} hrs ({weekPct}%)
            </span>
          </div>
          <div style={{ height: 6, backgroundColor: '#222222', borderRadius: 3, marginTop: 4, overflow: 'hidden' }}>
            <div style={{ height: '100%', width: `${weekPct}%`, backgroundColor: 'var(--tomato-red)' }} />
          </div>
        </div>

        {/* Monthly Target */}
        <div style={{ marginTop: 12 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12, fontWeight: 600 }}>
            <span>Monthly Target</span>
            <span style={{ color: monthPct >= 100 ? 'var(--tomato-red)' : '#FFFFFF' }}>
              {monthHours} / {monthTarget} hrs ({monthPct}%)
            </span>
          </div>
          <div style={{ height: 6, backgroundColor: '#222222', borderRadius: 3, marginTop: 4, overflow: 'hidden' }}>
            <div style={{ height: '100%', width: `${monthPct}%`, backgroundColor: 'var(--tomato-red)' }} />
          </div>
        </div>
      </div>

      {/* GitHub-Style Monthly Consistency Heatmap */}
      <div className="card" style={{ margin: 0 }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
          <span style={{ fontSize: 10, fontWeight: 800, color: 'var(--text-muted)', letterSpacing: 1 }}>
            CONSISTENCY HEATMAP ({monthName} {currentYear})
          </span>
          <div style={{ display: 'flex', alignItems: 'center', gap: 3, fontSize: 8, color: 'var(--text-subtle)' }}>
            <span>Less</span>
            {levelColors.map((col, idx) => (
              <div key={idx} style={{ width: 8, height: 8, backgroundColor: col, borderRadius: 2 }} />
            ))}
            <span>More</span>
          </div>
        </div>

        {/* Weekday Labels */}
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(7, 1fr)', gap: 4, textAlign: 'center', marginBottom: 4 }}>
          {['M', 'T', 'W', 'T', 'F', 'S', 'S'].map((lbl, idx) => (
            <span key={idx} style={{ fontSize: 9, fontWeight: 700, color: 'var(--text-subtle)' }}>{lbl}</span>
          ))}
        </div>

        {/* Calendar Grid */}
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(7, 1fr)', gap: 4 }}>
          {Array.from({ length: adjustedFirstDay }).map((_, idx) => (
            <div key={`empty-${idx}`} style={{ height: 32 }} />
          ))}

          {heatmapDays.map((day) => (
            <div
              key={day.day}
              onClick={() => setSelectedDayInfo(`📅 ${day.date}: ${day.hours}h logged (${day.sessions} sessions)`)}
              style={{
                height: 32,
                backgroundColor: levelColors[day.level],
                border: day.isToday ? '2px solid var(--tomato-red)' : '1px solid #282828',
                borderRadius: 4,
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                fontSize: 10,
                fontWeight: 600,
                color: day.level > 1 ? '#FFFFFF' : '#888888',
                cursor: 'pointer'
              }}
            >
              {day.day}
            </div>
          ))}
        </div>

        {/* Day Inspection Status */}
        <p style={{ fontSize: 10, color: selectedDayInfo ? '#FFFFFF' : 'var(--text-muted)', marginTop: 8, textAlign: 'center' }}>
          {selectedDayInfo || `Peak: ${peakDayStr} • Daily Avg: ${(monthHours / Math.max(1, activeDaysCount)).toFixed(1)}h`}
        </p>
      </div>

      {/* Tag Goals & Targets */}
      <div className="card" style={{ margin: 0 }}>
        <span style={{ fontSize: 10, fontWeight: 800, color: 'var(--text-muted)', letterSpacing: 1 }}>
          TAG TARGETS & DISTRIBUTION
        </span>

        <div style={{ display: 'flex', flexDirection: 'column', gap: 8, marginTop: 10 }}>
          {Object.entries(settings.tag_targets_hours || {}).map(([tag, target]) => {
            const actual = Number((tagHours[tag] || 0).toFixed(1));
            const pct = Math.min(100, Math.round((actual / target) * 100));

            return (
              <div key={tag}>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 11, fontWeight: 600 }}>
                  <span style={{ color: '#FFFFFF' }}>{tag}</span>
                  <span style={{ color: pct >= 100 ? 'var(--tomato-red)' : 'var(--text-muted)' }}>
                    {actual} / {target} hrs ({pct}%)
                  </span>
                </div>
                <div style={{ height: 5, backgroundColor: '#222222', borderRadius: 3, marginTop: 3, overflow: 'hidden' }}>
                  <div style={{ height: '100%', width: `${pct}%`, backgroundColor: 'var(--tomato-red)' }} />
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};
