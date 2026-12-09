"""Audio and Notification module for the FocusFlow app.
Uses 100% native standard library (winsound) with ZERO subprocesses,
ensuring strict compliance with corporate IT and EDR security policies.
"""

import threading
import time

try:
    import winsound
    HAS_WINSOUND = True
except ImportError:
    HAS_WINSOUND = False


class Notifier:
    @staticmethod
    def play_sound_async(sound_type: str = "focus_complete", enabled: bool = True) -> None:
        """Play a non-blocking pleasant melodic chime in a background daemon thread."""
        if not enabled or not HAS_WINSOUND:
            return

        def _worker():
            try:
                if sound_type == "focus_complete":
                    # Uplifting chime: C5 -> E5 -> G5 -> C6
                    melody = [(523, 140), (659, 140), (784, 160), (1046, 320)]
                    for freq, dur in melody:
                        winsound.Beep(freq, dur)
                        time.sleep(0.04)
                elif sound_type == "break_complete":
                    # Back to focus chime: G5 -> E5 -> C5
                    melody = [(784, 140), (659, 140), (523, 280)]
                    for freq, dur in melody:
                        winsound.Beep(freq, dur)
                        time.sleep(0.04)
                elif sound_type == "click":
                    winsound.Beep(880, 50)
                else:
                    winsound.MessageBeep(winsound.MB_ICONASTERISK)
            except Exception:
                # Silently ignore if audio hardware is occupied or muted
                pass

        thread = threading.Thread(target=_worker, daemon=True)
        thread.start()
