import React from 'react';
import { TimerMode } from '../types';

interface TimerDialProps {
  mode: TimerMode;
  isRunning: boolean;
  timeRemaining: number;
  totalDuration: number;
  cycleCount: number;
  cycleInterval: number;
  onToggleTimer: () => void;
  onResetTimer: () => void;
  onSkipTimer: () => void;
  onChangeMode: (mode: TimerMode) => void;
}

export const TimerDial: React.FC<TimerDialProps> = ({
  mode,
  isRunning,
  timeRemaining,
  totalDuration,
  cycleCount,
  cycleInterval,
  onToggleTimer,
  onResetTimer,
  onSkipTimer,
  onChangeMode
}) => {
  const size = 260;
  const strokeWidth = 6;
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const progress = totalDuration > 0 ? timeRemaining / totalDuration : 0;
  const strokeDashoffset = circumference * (1 - progress);

  const mins = Math.floor(timeRemaining / 60);
  const secs = timeRemaining % 60;
  const timeStr = `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;

  const modeColor =
    mode === 'focus'
      ? 'var(--tomato-red)'
      : mode === 'short_break'
      ? 'var(--emerald-green)'
      : 'var(--purple-accent)';

  const modeLabel =
    mode === 'focus'
      ? 'FOCUS'
      : mode === 'short_break'
      ? 'SHORT BREAK'
      : 'LONG BREAK';

  return (
    <div style={{
      display: 'flex',
      flexDirection: 'column',
      alignItems: 'center',
      justifyContent: 'center',
      padding: '8px 0'
    }}>
      {/* Mode Segmented Selector */}
      <div style={{
        display: 'flex',
        backgroundColor: '#181818',
        borderRadius: 8,
        padding: 3,
        marginBottom: 10,
        border: '1px solid var(--border-subtle)'
      }}>
        <button
          className="btn-touch"
          onClick={() => onChangeMode('focus')}
          style={{
            height: 30,
            padding: '0 12px',
            borderRadius: 6,
            fontSize: 12,
            backgroundColor: mode === 'focus' ? '#262626' : 'transparent',
            color: mode === 'focus' ? '#FFFFFF' : 'var(--text-muted)'
          }}
        >
          Focus
        </button>
        <button
          className="btn-touch"
          onClick={() => onChangeMode('short_break')}
          style={{
            height: 30,
            padding: '0 12px',
            borderRadius: 6,
            fontSize: 12,
            backgroundColor: mode === 'short_break' ? '#262626' : 'transparent',
            color: mode === 'short_break' ? '#FFFFFF' : 'var(--text-muted)'
          }}
        >
          Short Break
        </button>
        <button
          className="btn-touch"
          onClick={() => onChangeMode('long_break')}
          style={{
            height: 30,
            padding: '0 12px',
            borderRadius: 6,
            fontSize: 12,
            backgroundColor: mode === 'long_break' ? '#262626' : 'transparent',
            color: mode === 'long_break' ? '#FFFFFF' : 'var(--text-muted)'
          }}
        >
          Long Break
        </button>
      </div>

      {/* SVG Circular Ring Dial */}
      <div style={{ position: 'relative', width: size, height: size }}>
        <svg width={size} height={size} style={{ transform: 'rotate(-90deg)' }}>
          {/* Subtle track */}
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="transparent"
            stroke="#1C1E24"
            strokeWidth={strokeWidth}
          />
          {/* Animated progress arc */}
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="transparent"
            stroke={modeColor}
            strokeWidth={strokeWidth}
            strokeDasharray={circumference}
            strokeDashoffset={strokeDashoffset}
            strokeLinecap="round"
            style={{ transition: 'stroke-dashoffset 0.2s ease, stroke 0.3s ease' }}
          />
        </svg>

        {/* Center Clock & Mode Text */}
        <div style={{
          position: 'absolute',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center'
        }}>
          <span style={{
            fontSize: 11,
            fontWeight: 800,
            letterSpacing: 2,
            color: modeColor,
            marginBottom: 4
          }}>
            {modeLabel}
          </span>
          <span style={{
            fontSize: 48,
            fontWeight: 800,
            color: '#FFFFFF',
            fontVariantNumeric: 'tabular-nums',
            letterSpacing: -1
          }}>
            {timeStr}
          </span>
          <span style={{
            fontSize: 11,
            color: 'var(--text-muted)',
            marginTop: 4
          }}>
            Session {cycleCount} of {cycleInterval}
          </span>
        </div>
      </div>

      {/* Cycle Indicator Dots */}
      <div style={{ display: 'flex', gap: 6, margin: '12px 0 16px 0' }}>
        {Array.from({ length: cycleInterval }).map((_, idx) => (
          <div
            key={idx}
            style={{
              width: 8,
              height: 8,
              borderRadius: 4,
              backgroundColor: idx < cycleCount ? modeColor : '#2A2A2A',
              transition: 'background-color 0.2s ease'
            }}
          />
        ))}
      </div>

      {/* Controls: Reset, Play/Pause, Skip */}
      <div style={{ display: 'flex', alignItems: 'center', gap: 20 }}>
        <button
          className="btn-touch"
          onClick={onResetTimer}
          style={{
            width: 44,
            height: 44,
            borderRadius: 22,
            backgroundColor: '#181818',
            color: 'var(--text-muted)',
            fontSize: 18,
            border: '1px solid var(--border-subtle)'
          }}
          title="Reset"
        >
          ↺
        </button>

        <button
          className="btn-touch"
          onClick={onToggleTimer}
          style={{
            width: 64,
            height: 64,
            borderRadius: 32,
            backgroundColor: modeColor,
            color: '#FFFFFF',
            fontSize: 24,
            boxShadow: `0 4px 18px ${modeColor}40`
          }}
          title={isRunning ? 'Pause' : 'Start'}
        >
          {isRunning ? '⏸' : '▶'}
        </button>

        <button
          className="btn-touch"
          onClick={onSkipTimer}
          style={{
            width: 44,
            height: 44,
            borderRadius: 22,
            backgroundColor: '#181818',
            color: 'var(--text-muted)',
            fontSize: 16,
            border: '1px solid var(--border-subtle)'
          }}
          title="Skip"
        >
          ⏭
        </button>
      </div>
    </div>
  );
};
