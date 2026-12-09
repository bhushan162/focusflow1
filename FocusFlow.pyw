"""FocusFlow Desktop Launcher (No-Console Window).
Double-click this file directly to launch FocusFlow without any terminal window.
"""

from main import FocusFlowApp

if __name__ == "__main__":
    app = FocusFlowApp()
    app.mainloop()
