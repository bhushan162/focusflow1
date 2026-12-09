import React from 'react';

interface DurationPresetsProps {
  currentMinutes: number;
  isRunning: boolean;
  onSelectPreset: (minutes: number) => void;
}

export const DurationPresets: React.FC<DurationPresetsProps> = ({
  currentMinutes,
  isRunning,
  onSelectPreset
}) => {
  return (
    <div style={{
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      gap: 10,
      margin: '6px 0 12px 0'
    }}>
      <button
        className="btn-touch"
        onClick={() => onSelectPreset(25)}
        style={{
          height: 30,
          padding: '0 14px',
          borderRadius: 15,
          fontSize: 11,
          fontWeight: 700,
          backgroundColor: currentMinutes === 25 ? '#262626' : '#181818',
          color: currentMinutes === 25 ? '#FFFFFF' : 'var(--text-muted)',
          border: currentMinutes === 25 ? '1px solid var(--tomato-red)' : '1px solid var(--border-subtle)',
          cursor: isRunning ? 'not-allowed' : 'pointer',
          opacity: isRunning && currentMinutes !== 25 ? 0.4 : 1
        }}
      >
        25m (DSA)
      </button>

      <button
        className="btn-touch"
        onClick={() => onSelectPreset(50)}
        style={{
          height: 30,
          padding: '0 14px',
          borderRadius: 15,
          fontSize: 11,
          fontWeight: 700,
          backgroundColor: currentMinutes === 50 ? '#262626' : '#181818',
          color: currentMinutes === 50 ? '#FFFFFF' : 'var(--text-muted)',
          border: currentMinutes === 50 ? '1px solid var(--tomato-red)' : '1px solid var(--border-subtle)',
          cursor: isRunning ? 'not-allowed' : 'pointer',
          opacity: isRunning && currentMinutes !== 50 ? 0.4 : 1
        }}
      >
        50m (Work)
      </button>
    </div>
  );
};
