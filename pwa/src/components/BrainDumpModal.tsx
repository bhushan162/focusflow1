import React, { useState } from 'react';
import { BrainDump } from '../types';

interface BrainDumpModalProps {
  isOpen: boolean;
  dumps: BrainDump[];
  onClose: () => void;
  onAddDump: (text: string) => void;
  onPromoteDump: (dumpId: string) => void;
  onDeleteDump: (dumpId: string) => void;
}

export const BrainDumpModal: React.FC<BrainDumpModalProps> = ({
  isOpen,
  dumps,
  onClose,
  onAddDump,
  onPromoteDump,
  onDeleteDump
}) => {
  const [text, setText] = useState('');

  if (!isOpen) return null;

  const handleAdd = () => {
    if (!text.trim()) return;
    onAddDump(text.trim());
    setText('');
  };

  return (
    <div style={{
      position: 'fixed',
      top: 0,
      left: 0,
      right: 0,
      bottom: 0,
      backgroundColor: 'rgba(0,0,0,0.7)',
      backdropFilter: 'blur(8px)',
      WebkitBackdropFilter: 'blur(8px)',
      display: 'flex',
      alignItems: 'flex-end',
      justifyContent: 'center',
      zIndex: 200
    }}>
      <div style={{
        width: '100%',
        maxWidth: 500,
        backgroundColor: '#161616',
        borderTop: '1px solid var(--border-medium)',
        borderTopLeftRadius: 18,
        borderTopRightRadius: 18,
        padding: '16px 18px calc(24px + var(--safe-bottom)) 18px',
        maxHeight: '85vh',
        display: 'flex',
        flexDirection: 'column',
        boxShadow: '0 -8px 32px rgba(0,0,0,0.6)'
      }}>
        {/* Header */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <span style={{ fontSize: 18 }}>🧠</span>
            <span style={{ fontSize: 16, fontWeight: 800, color: '#FFFFFF' }}>Brain Dump</span>
          </div>
          <button
            className="btn-touch"
            onClick={onClose}
            style={{ width: 32, height: 32, borderRadius: 16, backgroundColor: '#242424', color: '#FFFFFF', fontSize: 12 }}
          >
            ✕
          </button>
        </div>

        {/* Thought Input */}
        <div style={{ marginBottom: 14 }}>
          <textarea
            autoFocus
            rows={3}
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="Dump raw thoughts, ideas, or distractions here to keep your focus clear..."
            style={{
              width: '100%',
              backgroundColor: '#1E1E1E',
              border: '1px solid var(--border-subtle)',
              borderRadius: 8,
              padding: 10,
              color: '#FFFFFF',
              fontSize: 13,
              fontFamily: 'inherit',
              resize: 'none',
              outline: 'none',
              marginBottom: 8
            }}
          />
          <button
            className="btn-touch"
            onClick={handleAdd}
            style={{
              width: '100%',
              height: 36,
              backgroundColor: 'var(--tomato-red)',
              color: '#FFFFFF',
              borderRadius: 8,
              fontSize: 13,
              fontWeight: 700
            }}
          >
            + Save Thought
          </button>
        </div>

        {/* Dumps List */}
        <div style={{ flex: 1, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: 8 }}>
          <span style={{ fontSize: 10, fontWeight: 800, color: 'var(--text-muted)', letterSpacing: 1 }}>
            SAVED THOUGHTS ({dumps.length})
          </span>

          {dumps.length === 0 ? (
            <p style={{ textAlign: 'center', color: 'var(--text-subtle)', fontSize: 12, padding: '20px 0' }}>
              Your brain dump is clear.
            </p>
          ) : (
            dumps.map((dump) => (
              <div
                key={dump.id}
                style={{
                  backgroundColor: '#1E1E1E',
                  border: '1px solid var(--border-subtle)',
                  borderRadius: 8,
                  padding: '10px 12px',
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  gap: 8
                }}
              >
                <span style={{ fontSize: 12, color: '#FFFFFF', flex: 1 }}>
                  {dump.text}
                </span>

                <div style={{ display: 'flex', gap: 6 }}>
                  <button
                    className="btn-touch"
                    onClick={() => onPromoteDump(dump.id)}
                    style={{
                      height: 26,
                      padding: '0 8px',
                      borderRadius: 4,
                      fontSize: 10,
                      fontWeight: 700,
                      backgroundColor: '#2A2A2A',
                      color: 'var(--tomato-light)'
                    }}
                    title="Promote to Backlog Task"
                  >
                    + Backlog
                  </button>
                  <button
                    className="btn-touch"
                    onClick={() => onDeleteDump(dump.id)}
                    style={{ height: 26, width: 26, fontSize: 11, color: 'var(--text-subtle)' }}
                  >
                    ✕
                  </button>
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
};
