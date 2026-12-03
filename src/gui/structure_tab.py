import re
import tkinter as tk
from tkinter import ttk

from gui.config import PAD
from gui.widgets import Tooltip


class StructureMixin:
    def _add_structure(self, frame):
        """Subleague count, divisions per subleague, and per-division team counts (via edit_divisions)."""
        self.subleagues = tk.IntVar(value=1)
        self.div_counts = [tk.IntVar(value=1), tk.IntVar(value=1)]
        self.div_teams = [[tk.IntVar(value=16)], [tk.IntVar(value=4)]]
        row = frame.grid_size()[1]
        ttk.Separator(frame).grid(row=row, column=0, columnspan=3, sticky="ew", pady=PAD)
        row += 1
        lbl = ttk.Label(frame, text="Subleagues")
        lbl.grid(row=row, column=0, sticky="w", padx=(0, PAD), pady=2)
        Tooltip(lbl, "Number of subleagues (1 or 2).")
        self._spinbox(frame, self.subleagues, 2).grid(row=row, column=1, sticky="w")
        sl_rows = []
        for i in range(2):
            widgets = [
                ttk.Label(frame, text="Divisions in Sub League " + str(i + 1)),
                self._spinbox(frame, self.div_counts[i], 50),
                ttk.Button(frame, text="Edit Sub League " + str(i + 1) + " Divisions",
                           command=lambda i=i: self.edit_divisions(i)),
            ]
            Tooltip(widgets[0], "Number of divisions in this subleague. Set each division's team count "
                                "with the Edit button.")
            for col, w in enumerate(widgets):
                w.grid(row=row + 1 + i, column=col, sticky="w", padx=(0, PAD), pady=2)
            sl_rows.append(widgets)
            self.div_counts[i].trace_add("write", lambda *_, i=i: self._resize_divisions(i))

        def show_subleagues(*_):
            n = self._int(self.subleagues)
            if n is None or n < 1:
                return
            for i, widgets in enumerate(sl_rows):
                for w in widgets:
                    w.grid() if i < n else w.grid_remove()

        self.subleagues.trace_add("write", show_subleagues)
        show_subleagues()

    def _resize_divisions(self, i):
        teams = self.div_teams[i]
        n = self._int(self.div_counts[i])
        if n is None or n < 1:  # mid-edit; floor() will write a valid value
            return
        n = min(n, 50)  # cap() clamps the field, but writes made inside a trace don't re-fire traces
        del teams[n:]
        teams.extend(tk.IntVar(value=4) for _ in range(n - len(teams)))

    def edit_divisions(self, i):
        win = tk.Toplevel(self.root)
        win.title("Sub League " + str(i + 1) + " Divisions")
        win.transient(self.root)
        body = ttk.Frame(win, padding=PAD)
        body.pack(fill="both", expand=True)
        for k, var in enumerate(self.div_teams[i]):
            ttk.Label(body, text="Teams in Division " + str(k + 1)).grid(row=k, column=0, sticky="w",
                                                                        padx=(0, PAD), pady=2)
            self._spinbox(body, var, 50).grid(row=k, column=1, sticky="w")
        ttk.Button(body, text="Close", command=win.destroy).grid(row=len(self.div_teams[i]), column=0,
                                                                 columnspan=2, pady=(PAD, 0))
        win.grab_set()

    def structure_string(self):
        """Builds the "SL1_D1_T4_D2_T4" string Scheduler.generate_league_structure parses."""
        parts = []
        div_id = 1
        for i in range(self._int(self.subleagues) or 1):
            parts.append("SL" + str(i + 1))
            for var in self.div_teams[i]:
                parts.append("D" + str(div_id) + "_T" + str(self._int(var) or 1))
                div_id += 1
        return "_".join(parts)

    def apply_structure(self, structure):
        """Inverse of structure_string; clamps to what the GUI can show (2 subleagues, 50 divisions/teams)."""
        subleagues = [[int(t) for t in re.findall(r"D\d*T(\d+)", sl)]
                      for sl in structure.replace("_", "").split("SL") if sl.strip()]
        if len(subleagues) > 2 or any(len(divs) > 50 or max(divs, default=0) > 50 for divs in subleagues):
            self.out.put(("Warning: structure clamped to 2 subleagues and 50 divisions/teams.\n", "error"))
        subleagues = [divs[:50] for divs in subleagues[:2]]
        self.subleagues.set(len(subleagues))
        for i, divs in enumerate(subleagues):
            self.div_counts[i].set(len(divs))
            for var, teams in zip(self.div_teams[i], divs):
                var.set(min(teams, 50))
