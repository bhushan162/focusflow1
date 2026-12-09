import React, { useState } from 'react';
import { Settings } from '../types';

interface SettingsViewProps {
  settings: Settings;
  availableTags: string[];
  onUpdateSettings: (newSettings: Partial<Settings>) => void;
  onAddTag: (tag: string) => void;
  onDeleteTag: (tag: string) => void;
  onExportData: () => void;
  onImportData: (jsonStr: string) => void;
  onClearAllData: () => void;
}

export const SettingsView: React.FC<SettingsViewProps> = ({
  settings,
  availableTags,
  onUpdateSettings,
  onAddTag,
  onDeleteTag,
  onExportData,
  onImportData,
  onClearAllData
}) => {
  const [newTagInput, setNewTagInput] = useState('');

  const handleAddTag = () => {
    if (!newTagInput.trim()) return;
    const clean = newTagInput.trim().startsWith('#') ? newTagInput.trim() : `#${newTagInput.trim()}`;
    onAddTag(clean);
    setNewTagInput('');
  };

  const handleTagTargetChange = (tag: string, delta: number) => {
    const targets = { ...(settings.tag_targets_hours || {}) };
    const current = targets[tag] || 0;
    const nextVal = Math.max(0, current + delta);
    if (nextVal === 0) {
      delete targets[tag];
    } else {
      targets[tag] = nextVal;
    }
    onUpdateSettings({ tag_targets_hours: targets });
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <div>
        <h2 style={{ fontSize: 20, fontWeight: 800, color: '#FFFFFF' }}>Settings</h2>
        <p style={{ fontSize: 11, color: 'var(--text-muted)' }}>
          Configure timers, targets, dynamic tags, and audio
        </p>
      </div>

      {/* Section 1: Timer Intervals */}
      <div className="card" style={{ margin: 0 }}>
        <span style={{ fontSize: 10, fontWeight: 800, color: 'var(--text-muted)', letterSpacing: 1 }}>
          TIMER INTERVALS
        </span>

        {/* Focus Duration */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: 12 }}>
          <div>
            <p style={{ fontSize: 13, fontWeight: 600, color: '#FFFFFF' }}>Focus Session</p>
            <p style={{ fontSize: 11, color: 'var(--text-muted)' }}>Duration of deep work interval</p>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', backgroundColor: '#222222', borderRadius: 6, padding: '2px 4px' }}>
            <button
              className="btn-touch"
              onClick={() => onUpdateSettings({ focus_duration_min: Math.max(5, settings.focus_duration_min - 5) })}
              style={{ width: 26, height: 26, color: '#FFFFFF', fontSize: 14 }}
            >
              −
            </button>
            <span style={{ fontSize: 12, fontWeight: 700, margin: '0 8px', color: '#FFFFFF' }}>
              {settings.focus_duration_min} min
            </span>
            <button
              className="btn-touch"
              onClick={() => onUpdateSettings({ focus_duration_min: Math.min(90, settings.focus_duration_min + 5) })}
              style={{ width: 26, height: 26, color: '#FFFFFF', fontSize: 14 }}
            >
              +
            </button>
          </div>
        </div>

        {/* Short Break */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: 12 }}>
          <div>
            <p style={{ fontSize: 13, fontWeight: 600, color: '#FFFFFF' }}>Short Break</p>
            <p style={{ fontSize: 11, color: 'var(--text-muted)' }}>Recovery between sessions</p>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', backgroundColor: '#222222', borderRadius: 6, padding: '2px 4px' }}>
            <button
              className="btn-touch"
              onClick={() => onUpdateSettings({ short_break_min: Math.max(1, settings.short_break_min - 1) })}
              style={{ width: 26, height: 26, color: '#FFFFFF', fontSize: 14 }}
            >
              −
            </button>
            <span style={{ fontSize: 12, fontWeight: 700, margin: '0 8px', color: '#FFFFFF' }}>
              {settings.short_break_min} min
            </span>
            <button
              className="btn-touch"
              onClick={() => onUpdateSettings({ short_break_min: Math.min(30, settings.short_break_min + 1) })}
              style={{ width: 26, height: 26, color: '#FFFFFF', fontSize: 14 }}
            >
              +
            </button>
          </div>
        </div>

        {/* Long Break */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: 12 }}>
          <div>
            <p style={{ fontSize: 13, fontWeight: 600, color: '#FFFFFF' }}>Long Break</p>
            <p style={{ fontSize: 11, color: 'var(--text-muted)' }}>Extended recovery interval</p>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', backgroundColor: '#222222', borderRadius: 6, padding: '2px 4px' }}>
            <button
              className="btn-touch"
              onClick={() => onUpdateSettings({ long_break_min: Math.max(5, settings.long_break_min - 5) })}
              style={{ width: 26, height: 26, color: '#FFFFFF', fontSize: 14 }}
            >
              −
            </button>
            <span style={{ fontSize: 12, fontWeight: 700, margin: '0 8px', color: '#FFFFFF' }}>
              {settings.long_break_min} min
            </span>
            <button
              className="btn-touch"
              onClick={() => onUpdateSettings({ long_break_min: Math.min(60, settings.long_break_min + 5) })}
              style={{ width: 26, height: 26, color: '#FFFFFF', fontSize: 14 }}
            >
              +
            </button>
          </div>
        </div>
      </div>

      {/* Section 2: Productivity Targets */}
      <div className="card" style={{ margin: 0 }}>
        <span style={{ fontSize: 10, fontWeight: 800, color: 'var(--text-muted)', letterSpacing: 1 }}>
          FOCUS TARGETS (HOURS)
        </span>

        {/* Weekly Target */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: 12 }}>
          <div>
            <p style={{ fontSize: 13, fontWeight: 600, color: '#FFFFFF' }}>Weekly Target</p>
            <p style={{ fontSize: 11, color: 'var(--text-muted)' }}>Target focus hours per week</p>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', backgroundColor: '#222222', borderRadius: 6, padding: '2px 4px' }}>
            <button
              className="btn-touch"
              onClick={() => onUpdateSettings({ weekly_target_hours: Math.max(5, settings.weekly_target_hours - 5) })}
              style={{ width: 26, height: 26, color: '#FFFFFF', fontSize: 14 }}
            >
              −
            </button>
            <span style={{ fontSize: 12, fontWeight: 700, margin: '0 8px', color: '#FFFFFF' }}>
              {settings.weekly_target_hours} hrs
            </span>
            <button
              className="btn-touch"
              onClick={() => onUpdateSettings({ weekly_target_hours: Math.min(100, settings.weekly_target_hours + 5) })}
              style={{ width: 26, height: 26, color: '#FFFFFF', fontSize: 14 }}
            >
              +
            </button>
          </div>
        </div>

        {/* Monthly Target */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: 12 }}>
          <div>
            <p style={{ fontSize: 13, fontWeight: 600, color: '#FFFFFF' }}>Monthly Target</p>
            <p style={{ fontSize: 11, color: 'var(--text-muted)' }}>Target focus hours per calendar month</p>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', backgroundColor: '#222222', borderRadius: 6, padding: '2px 4px' }}>
            <button
              className="btn-touch"
              onClick={() => onUpdateSettings({ monthly_target_hours: Math.max(20, settings.monthly_target_hours - 10) })}
              style={{ width: 26, height: 26, color: '#FFFFFF', fontSize: 14 }}
            >
              −
            </button>
            <span style={{ fontSize: 12, fontWeight: 700, margin: '0 8px', color: '#FFFFFF' }}>
              {settings.monthly_target_hours} hrs
            </span>
            <button
              className="btn-touch"
              onClick={() => onUpdateSettings({ monthly_target_hours: Math.min(300, settings.monthly_target_hours + 10) })}
              style={{ width: 26, height: 26, color: '#FFFFFF', fontSize: 14 }}
            >
              +
            </button>
          </div>
        </div>
      </div>

      {/* Section 3: Tag Monthly Goals */}
      <div className="card" style={{ margin: 0 }}>
        <span style={{ fontSize: 10, fontWeight: 800, color: 'var(--text-muted)', letterSpacing: 1 }}>
          MONTHLY TAG TARGETS (HOURS)
        </span>
        <p style={{ fontSize: 11, color: 'var(--text-muted)', marginTop: 2, marginBottom: 8 }}>
          Set monthly targets for personal study or work tags
        </p>

        <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
          {availableTags.map((tag) => {
            const tgt = (settings.tag_targets_hours || {})[tag] || 0;
            return (
              <div
                key={tag}
                style={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  padding: '6px 0',
                  borderBottom: '1px solid #202020'
                }}
              >
                <span style={{ fontSize: 12, fontWeight: 600, color: '#FFFFFF' }}>{tag}</span>
                <div style={{ display: 'flex', alignItems: 'center', backgroundColor: '#222222', borderRadius: 5, padding: '1px 3px' }}>
                  <button
                    className="btn-touch"
                    onClick={() => handleTagTargetChange(tag, -5)}
                    style={{ width: 22, height: 22, fontSize: 12, color: 'var(--text-muted)' }}
                  >
                    −
                  </button>
                  <span style={{ fontSize: 11, fontWeight: 700, margin: '0 6px', color: tgt > 0 ? 'var(--tomato-red)' : 'var(--text-muted)' }}>
                    {tgt > 0 ? `${tgt} hrs` : 'None'}
                  </span>
                  <button
                    className="btn-touch"
                    onClick={() => handleTagTargetChange(tag, 5)}
                    style={{ width: 22, height: 22, fontSize: 12, color: 'var(--text-muted)' }}
                  >
                    +
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Section 4: Dynamic Tag Management */}
      <div className="card" style={{ margin: 0 }}>
        <span style={{ fontSize: 10, fontWeight: 800, color: 'var(--text-muted)', letterSpacing: 1 }}>
          TAG MANAGER
        </span>

        <div style={{ display: 'flex', gap: 6, margin: '10px 0' }}>
          <input
            type="text"
            value={newTagInput}
            onChange={(e) => setNewTagInput(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleAddTag()}
            placeholder="#NewTag..."
            style={{
              flex: 1,
              height: 32,
              backgroundColor: '#222222',
              border: '1px solid var(--border-subtle)',
              borderRadius: 6,
              padding: '0 10px',
              color: '#FFFFFF',
              fontSize: 12,
              outline: 'none'
            }}
          />
          <button
            className="btn-touch"
            onClick={handleAddTag}
            style={{
              height: 32,
              padding: '0 12px',
              backgroundColor: '#262626',
              color: '#FFFFFF',
              borderRadius: 6,
              fontSize: 11,
              fontWeight: 700
            }}
          >
            Add
          </button>
        </div>

        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
          {availableTags.map((tag) => (
            <div
              key={tag}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: 4,
                backgroundColor: '#222222',
                border: '1px solid var(--border-subtle)',
                borderRadius: 6,
                padding: '4px 8px'
              }}
            >
              <span style={{ fontSize: 11, color: '#FFFFFF', fontWeight: 600 }}>{tag}</span>
              <button
                className="btn-touch"
                onClick={() => onDeleteTag(tag)}
                style={{ height: 16, width: 16, fontSize: 10, color: 'var(--text-subtle)' }}
              >
                ✕
              </button>
            </div>
          ))}
        </div>
      </div>

      {/* Section 5: Audio & Notifications */}
      <div className="card" style={{ margin: 0 }}>
        <span style={{ fontSize: 10, fontWeight: 800, color: 'var(--text-muted)', letterSpacing: 1 }}>
          AUDIO ALERTS
        </span>

        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: 12 }}>
          <div>
            <p style={{ fontSize: 13, fontWeight: 600, color: '#FFFFFF' }}>Sound Chimes</p>
            <p style={{ fontSize: 11, color: 'var(--text-muted)' }}>Play pleasant bell chimes on session completion</p>
          </div>
          <input
            type="checkbox"
            checked={settings.sound_enabled}
            onChange={(e) => onUpdateSettings({ sound_enabled: e.target.checked })}
            style={{ width: 22, height: 22, accentColor: 'var(--tomato-red)', cursor: 'pointer' }}
          />
        </div>
      </div>

      {/* Section 6: Data Backup & Restore */}
      <div className="card" style={{ margin: 0 }}>
        <span style={{ fontSize: 10, fontWeight: 800, color: 'var(--text-muted)', letterSpacing: 1 }}>
          BACKUP & RESTORE (OFFLINE)
        </span>
        <p style={{ fontSize: 11, color: 'var(--text-muted)', margin: '4px 0 10px 0' }}>
          Export your tasks and history to your iPhone Files app or restore from a backup file.
        </p>

        <div style={{ display: 'flex', gap: 10 }}>
          <button
            className="btn-touch"
            onClick={onExportData}
            style={{
              flex: 1,
              height: 36,
              backgroundColor: '#262626',
              border: '1px solid var(--border-medium)',
              color: '#FFFFFF',
              borderRadius: 8,
              fontSize: 12,
              fontWeight: 700
            }}
          >
            📥 Export Backup
          </button>

          <label
            className="btn-touch"
            style={{
              flex: 1,
              height: 36,
              backgroundColor: '#262626',
              border: '1px solid var(--border-medium)',
              color: '#FFFFFF',
              borderRadius: 8,
              fontSize: 12,
              fontWeight: 700,
              cursor: 'pointer'
            }}
          >
            📤 Import Backup
            <input
              type="file"
              accept=".json,application/json"
              style={{ display: 'none' }}
              onChange={(e) => {
                const file = e.target.files?.[0];
                if (!file) return;
                const reader = new FileReader();
                reader.onload = (event) => {
                  const content = event.target?.result as string;
                  if (content) onImportData(content);
                };
                reader.readAsText(file);
                e.target.value = '';
              }}
            />
          </label>
        </div>
      </div>

      {/* Section 7: Data Wipe */}
      <div className="card" style={{ margin: '0 0 20px 0', border: '1px solid #3B1619' }}>
        <span style={{ fontSize: 10, fontWeight: 800, color: 'var(--tomato-red)', letterSpacing: 1 }}>
          DATA RESET
        </span>
        <p style={{ fontSize: 11, color: 'var(--text-muted)', margin: '4px 0 10px 0' }}>
          Wipe all tasks, session history, and reset settings back to default
        </p>

        <button
          className="btn-touch"
          onClick={() => {
            if (window.confirm('Are you sure you want to completely clear all data? This cannot be undone.')) {
              onClearAllData();
            }
          }}
          style={{
            height: 36,
            width: '100%',
            backgroundColor: '#2D1113',
            border: '1px solid #552224',
            color: 'var(--tomato-light)',
            borderRadius: 8,
            fontSize: 12,
            fontWeight: 700
          }}
        >
          Clear All Local Data
        </button>
      </div>
    </div>
  );
};
