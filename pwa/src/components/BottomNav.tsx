import React from 'react';
import { TabType } from '../types';

interface BottomNavProps {
  activeTab: TabType;
  onChangeTab: (tab: TabType) => void;
  onOpenBrainDump: () => void;
}

export const BottomNav: React.FC<BottomNavProps> = ({ activeTab, onChangeTab, onOpenBrainDump }) => {
  return (
    <div style={{
      position: 'fixed',
      bottom: 0,
      left: 0,
      right: 0,
      height: 'calc(60px + var(--safe-bottom))',
      backgroundColor: 'var(--bg-chrome)',
      borderTop: '1px solid var(--border-subtle)',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'space-around',
      paddingBottom: 'var(--safe-bottom)',
      zIndex: 100
    }}>
      <button
        className="btn-touch"
        onClick={() => onChangeTab('dashboard')}
        style={{
          flex: 1,
          flexDirection: 'column',
          gap: 2,
          color: activeTab === 'dashboard' ? 'var(--tomato-red)' : 'var(--text-muted)',
          fontSize: 10
        }}
      >
        <span style={{ fontSize: 18 }}>⏱</span>
        <span>Dashboard</span>
      </button>

      <button
        className="btn-touch"
        onClick={() => onChangeTab('planner')}
        style={{
          flex: 1,
          flexDirection: 'column',
          gap: 2,
          color: activeTab === 'planner' ? 'var(--tomato-red)' : 'var(--text-muted)',
          fontSize: 10
        }}
      >
        <span style={{ fontSize: 18 }}>📋</span>
        <span>Tasks</span>
      </button>

      {/* Floating Center Brain Dump Action */}
      <button
        className="btn-touch"
        onClick={onOpenBrainDump}
        style={{
          width: 44,
          height: 44,
          borderRadius: 22,
          backgroundColor: '#222222',
          border: '1px solid var(--border-medium)',
          color: '#FFFFFF',
          fontSize: 20,
          margin: '0 4px',
          boxShadow: '0 4px 12px rgba(0,0,0,0.5)'
        }}
        title="Quick Brain Dump"
      >
        🧠
      </button>

      <button
        className="btn-touch"
        onClick={() => onChangeTab('insights')}
        style={{
          flex: 1,
          flexDirection: 'column',
          gap: 2,
          color: activeTab === 'insights' ? 'var(--tomato-red)' : 'var(--text-muted)',
          fontSize: 10
        }}
      >
        <span style={{ fontSize: 18 }}>📊</span>
        <span>Insights</span>
      </button>

      <button
        className="btn-touch"
        onClick={() => onChangeTab('settings')}
        style={{
          flex: 1,
          flexDirection: 'column',
          gap: 2,
          color: activeTab === 'settings' ? 'var(--tomato-red)' : 'var(--text-muted)',
          fontSize: 10
        }}
      >
        <span style={{ fontSize: 18 }}>⚙️</span>
        <span>Settings</span>
      </button>
    </div>
  );
};
