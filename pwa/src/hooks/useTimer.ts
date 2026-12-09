import { useState, useEffect, useRef, useCallback } from 'react';
import { TimerMode, Settings } from '../types';
import { audio } from '../services/audio';

interface UseTimerProps {
  settings: Settings;
  onSessionComplete: (mode: TimerMode, durationMin: number) => void;
}

export function useTimer({ settings, onSessionComplete }: UseTimerProps) {
  const [mode, setMode] = useState<TimerMode>('focus');
  const [isRunning, setIsRunning] = useState<boolean>(false);
  const [timeRemaining, setTimeRemaining] = useState<number>(() => settings.focus_duration_min * 60);
  const [totalDuration, setTotalDuration] = useState<number>(() => settings.focus_duration_min * 60);

  const targetEndTimeRef = useRef<number | null>(null);
  const timerJobRef = useRef<number | null>(null);

  // Helper to get duration in seconds for a given mode
  const getModeDurationSec = useCallback((targetMode: TimerMode, customFocusMin?: number): number => {
    if (targetMode === 'focus') {
      return (customFocusMin ?? settings.focus_duration_min) * 60;
    }
    if (targetMode === 'short_break') {
      return settings.short_break_min * 60;
    }
    return settings.long_break_min * 60;
  }, [settings]);

  // Set mode cleanly (when paused)
  const changeMode = useCallback((newMode: TimerMode, customFocusMin?: number) => {
    setIsRunning(false);
    targetEndTimeRef.current = null;
    if (timerJobRef.current) {
      clearInterval(timerJobRef.current);
      timerJobRef.current = null;
    }

    const dur = getModeDurationSec(newMode, customFocusMin);
    setMode(newMode);
    setTimeRemaining(dur);
    setTotalDuration(dur);
  }, [getModeDurationSec]);

  // Start or resume timer
  const startTimer = useCallback(() => {
    if (isRunning) return;

    audio.playClick();
    const targetEnd = Date.now() + timeRemaining * 1000;
    targetEndTimeRef.current = targetEnd;
    setIsRunning(true);
  }, [isRunning, timeRemaining]);

  // Pause timer
  const pauseTimer = useCallback(() => {
    if (!isRunning) return;

    audio.playClick();
    if (targetEndTimeRef.current) {
      const remainingSec = Math.max(0, Math.ceil((targetEndTimeRef.current - Date.now()) / 1000));
      setTimeRemaining(remainingSec);
    }
    targetEndTimeRef.current = null;
    setIsRunning(false);
    if (timerJobRef.current) {
      clearInterval(timerJobRef.current);
      timerJobRef.current = null;
    }
  }, [isRunning]);

  // Toggle start / pause
  const toggleTimer = useCallback(() => {
    if (isRunning) {
      pauseTimer();
    } else {
      startTimer();
    }
  }, [isRunning, pauseTimer, startTimer]);

  // Reset timer
  const resetTimer = useCallback(() => {
    pauseTimer();
    const dur = getModeDurationSec(mode);
    setTimeRemaining(dur);
    setTotalDuration(dur);
  }, [mode, getModeDurationSec, pauseTimer]);

  // Main tick loop & background resumption
  useEffect(() => {
    if (!isRunning) return;

    const tick = () => {
      if (!targetEndTimeRef.current) return;

      const now = Date.now();
      const diffMs = targetEndTimeRef.current - now;
      const remainingSec = Math.max(0, Math.ceil(diffMs / 1000));

      setTimeRemaining(remainingSec);

      if (remainingSec <= 0) {
        // Complete session
        setIsRunning(false);
        targetEndTimeRef.current = null;
        if (timerJobRef.current) {
          clearInterval(timerJobRef.current);
          timerJobRef.current = null;
        }

        const completedMin = Math.max(1, Math.round(totalDuration / 60));
        if (mode === 'focus') {
          if (settings.sound_enabled) audio.playFocusComplete();
        } else {
          if (settings.sound_enabled) audio.playBreakComplete();
        }

        onSessionComplete(mode, completedMin);
      }
    };

    // Run interval every 200ms for smooth responsive ticks
    timerJobRef.current = window.setInterval(tick, 200);

    // Immediate calculation when returning to app (screen unlock or tab switch)
    const handleVisibilityChange = () => {
      if (document.visibilityState === 'visible') {
        tick();
      }
    };

    document.addEventListener('visibilitychange', handleVisibilityChange);
    window.addEventListener('focus', handleVisibilityChange);

    return () => {
      if (timerJobRef.current) {
        clearInterval(timerJobRef.current);
        timerJobRef.current = null;
      }
      document.removeEventListener('visibilitychange', handleVisibilityChange);
      window.removeEventListener('focus', handleVisibilityChange);
    };
  }, [isRunning, mode, totalDuration, settings, onSessionComplete]);

  // Sync if settings change while paused
  useEffect(() => {
    if (!isRunning) {
      const dur = getModeDurationSec(mode);
      setTimeRemaining(dur);
      setTotalDuration(dur);
    }
  }, [settings.focus_duration_min, settings.short_break_min, settings.long_break_min, mode, isRunning, getModeDurationSec]);

  return {
    mode,
    isRunning,
    timeRemaining,
    totalDuration,
    startTimer,
    pauseTimer,
    toggleTimer,
    resetTimer,
    changeMode
  };
}
