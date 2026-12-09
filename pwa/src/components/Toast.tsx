import React, { useEffect } from 'react';

export interface ToastMessage {
  id: string;
  title: string;
  message: string;
  color?: string;
}

interface ToastProps {
  toast: ToastMessage | null;
  onDismiss: () => void;
}

export const Toast: React.FC<ToastProps> = ({ toast, onDismiss }) => {
  useEffect(() => {
    if (!toast) return;
    const timer = setTimeout(() => {
      onDismiss();
    }, 3000);
    return () => clearTimeout(timer);
  }, [toast, onDismiss]);

  if (!toast) return null;

  return (
    <div style={{
      position: 'fixed',
      top: 'calc(16px + var(--safe-top))',
      left: 16,
      right: 16,
      backgroundColor: '#1C1D22',
      borderLeft: `4px solid ${toast.color || 'var(--tomato-red)'}`,
      borderRadius: 10,
      padding: '10px 14px',
      display: 'flex',
      flexDirection: 'column',
      gap: 2,
      zIndex: 300,
      boxShadow: '0 8px 24px rgba(0,0,0,0.6)',
      animation: 'slideDown 0.25s ease'
    }}>
      <span style={{ fontSize: 13, fontWeight: 700, color: '#FFFFFF' }}>{toast.title}</span>
      <span style={{ fontSize: 11, color: 'var(--text-muted)' }}>{toast.message}</span>
    </div>
  );
};
