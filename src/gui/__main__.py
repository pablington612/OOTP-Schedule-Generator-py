import os
import sys
import tkinter as tk

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from gui.app import App  # noqa: E402

root = tk.Tk()
App(root)
root.mainloop()
