import tkinter as tk
from tkinter import ttk

from gui.config import BOUNDS, DAYS, PAD


class QueueWriter:
    """Stands in for sys.stdout; the Tk loop drains the queue into the log pane."""

    def __init__(self, q):
        self.q = q

    def write(self, text):
        self.q.put(text)

    def flush(self):
        pass


class Tooltip:
    """Shows text in a small popup while the pointer is over widget."""

    def __init__(self, widget, text):
        self.widget, self.text, self.tip = widget, text, None
        widget.bind("<Enter>", self.show, add="+")
        widget.bind("<Leave>", self.hide, add="+")

    def show(self, _):
        x = self.widget.winfo_rootx() + 16
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 4
        self.tip = tk.Toplevel(self.widget)
        self.tip.wm_overrideredirect(True)
        self.tip.wm_geometry("+%d+%d" % (x, y))
        tk.Label(self.tip, text=self.text, justify="left", background="#ffffe0", relief="solid",
                 borderwidth=1, wraplength=320, padx=4, pady=2).pack()

    def hide(self, _):
        if self.tip is not None:
            self.tip.destroy()
            self.tip = None

class WidgetsMixin:
    def _add_field(self, frame, section, key, label, kind, default, tip):
        row = frame.grid_size()[1]
        lbl = ttk.Label(frame, text=label)
        lbl.grid(row=row, column=0, sticky="w", padx=(0, PAD), pady=2)
        Tooltip(lbl, tip)
        if kind == "bool":
            var = tk.BooleanVar(value=default)
            ttk.Checkbutton(frame, variable=var).grid(row=row, column=1, sticky="w")
        elif kind == "int":
            var = tk.IntVar(value=default)
            lo, hi, step = BOUNDS[key]
            self._spinbox(frame, var, hi, lo, step).grid(row=row, column=1, sticky="w")
        elif kind == "day":
            var = tk.StringVar(value=default)
            ttk.Combobox(frame, textvariable=var, values=["none"] + DAYS, state="readonly",
                         width=12).grid(row=row, column=1, sticky="w")
        else:
            var = {d: tk.BooleanVar(value=d in default) for d in DAYS}
            box = ttk.Frame(frame)
            box.grid(row=row, column=1, sticky="w")
            for d in DAYS:
                ttk.Checkbutton(box, text=d[:3], variable=var[d]).pack(side="left")
        self.vars[(section, key)] = (kind, var)

    @staticmethod
    def _int(var):
        """var's value, or None while the field is blank."""
        try:
            return var.get()
        except tk.TclError:
            return None

    def _spinbox(self, parent, var, hi, lo=1, step=1):
        """Typable lo..hi spinbox: digits only, values over hi snap to hi, blank/under lo snaps to lo on leave."""
        def cap(*_):
            v = self._int(var)
            if v is not None and v > hi:
                var.set(hi)

        def floor(_):
            v = self._int(var)
            if v is None or v < lo:
                var.set(lo)

        def valid(p):
            if lo < 0 and p.startswith("-"):
                p = p[1:]
            return p == "" or p.isdigit()

        var.trace_add("write", cap)
        sb = ttk.Spinbox(parent, from_=lo, to=hi, increment=step, textvariable=var, width=6, validate="key",
                         validatecommand=(parent.register(valid), "%P"))
        sb.bind("<FocusOut>", floor)
        sb.bind("<Return>", floor)
        return sb
