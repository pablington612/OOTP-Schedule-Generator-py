import csv
import tkinter as tk
import traceback
from tkinter import filedialog, ttk
from tkinter.scrolledtext import ScrolledText

from gui.config import DAYS, PAD, PROJECT_DIR, UCL
from gui.widgets import Tooltip


class SpecialMixin:
    def _add_special(self, frame):
        """Special schedule picker; UCL options only show while UCL is selected."""
        self.special = tk.StringVar(value="None")
        lbl = ttk.Label(frame, text="Special schedule")
        lbl.grid(row=0, column=0, sticky="w", padx=(0, PAD), pady=2)
        Tooltip(lbl, "When set, Generate builds this schedule instead of using the other tabs, "
                     "and writes it straight to the output folder.")
        ttk.Combobox(frame, textvariable=self.special, values=["None", UCL], state="readonly",
                     width=24).grid(row=0, column=1, sticky="w")

        ucl = ttk.Frame(frame)
        ucl.grid(row=1, column=0, columnspan=2, sticky="w")
        self.ucl_pots = tk.IntVar(value=4)
        self.ucl_teams = tk.IntVar(value=9)
        self.ucl_own_pot = tk.BooleanVar(value=True)
        self.ucl_start_day = tk.StringVar(value="Wednesday")
        rows = [
            ("Pots to use", self._spinbox(ucl, self.ucl_pots, 50), "Number of pots teams are drawn from."),
            ("Teams in each pot", self._spinbox(ucl, self.ucl_teams, 50, lo=2), "Teams per pot."),
            ("Include own pot", ttk.Checkbutton(ucl, variable=self.ucl_own_pot),
             "Teams also play two games against teams from their own pot."),
            ("Start day", ttk.Combobox(ucl, textvariable=self.ucl_start_day, values=DAYS, state="readonly",
                                       width=12), "Day of the week the schedule starts on."),
        ]
        for r, (text, widget, tip) in enumerate(rows):
            lbl = ttk.Label(ucl, text=text)
            lbl.grid(row=r, column=0, sticky="w", padx=(0, PAD), pady=2)
            Tooltip(lbl, tip)
            widget.grid(row=r, column=1, sticky="w")

        def show_ucl(*_):
            ucl.grid() if self.special.get() == UCL else ucl.grid_remove()

        def fit_top_pane():
            # A ttk PanedWindow doesn't resize a pane after first layout, so the toolbar would be clipped.
            self.root.update_idletasks()
            self.paned.sashpos(0, self.top_pane.winfo_reqheight())

        self.special.trace_add("write", lambda *_: (show_ucl(), fit_top_pane()))
        show_ucl()

        self._add_teams(frame)

    def _add_teams(self, frame):
        """Team list for special schedules: imported from teams.csv or plain text; display only for now."""
        self.special_teams = []  # (name, nickname)
        self.league_names = {}  # league_id -> name, from the optional leagues.csv
        box = ttk.LabelFrame(frame, text="Teams", padding=PAD)
        box.grid(row=2, column=0, columnspan=2, sticky="w", pady=(PAD, 0))
        buttons = ttk.Frame(box)
        buttons.grid(row=0, column=0, sticky="w")
        self.leagues_btn = ttk.Button(buttons, text="Import leagues.csv...", command=self.import_leagues_csv)
        self.leagues_btn.pack(side="left")
        Tooltip(self.leagues_btn, "Optional. Import before teams.csv: league names from leagues.csv are shown "
                                  "instead of league numbers when picking leagues. Disabled after teams.csv is "
                                  "imported without it; Clear the teams to re-enable.")
        csv_btn = ttk.Button(buttons, text="Import teams.csv...", command=self.import_teams_csv)
        csv_btn.pack(side="left", padx=PAD)
        Tooltip(csv_btn, "Import teams from a teams.csv exported from an OOTP save's database. "
                         "Replaces the current list.")
        ttk.Button(buttons, text="Import text...", command=self.import_teams_text).pack(side="left")
        ttk.Button(buttons, text="Clear", command=lambda: self.set_special_teams([])).pack(side="left")
        self.teams_count = tk.StringVar(value="0 teams")
        ttk.Label(buttons, textvariable=self.teams_count).pack(side="left", padx=PAD)
        lst = ttk.Frame(box)
        lst.grid(row=1, column=0, sticky="w", pady=(4, 0))
        self.teams_list = tk.Listbox(lst, height=8, width=40, activestyle="none")
        sb = ttk.Scrollbar(lst, orient="vertical", command=self.teams_list.yview)
        self.teams_list.config(yscrollcommand=sb.set)
        self.teams_list.pack(side="left")
        sb.pack(side="left", fill="y")

    def set_special_teams(self, teams, from_csv=False):
        self.special_teams = teams
        self.leagues_btn.config(state="disabled" if from_csv and not self.league_names else "normal")
        self.teams_list.delete(0, "end")
        for name, nick in teams:
            self.teams_list.insert("end", (name + " " + nick).strip())
        self.teams_count.set(str(len(teams)) + " team" + ("" if len(teams) == 1 else "s"))

    def import_leagues_csv(self):
        path = filedialog.askopenfilename(initialdir=PROJECT_DIR, filetypes=[("CSV", "*.csv"), ("All files", "*")])
        if not path:
            return
        try:
            with open(path, newline="", encoding="utf-8-sig", errors="replace") as f:
                names = {(r.get("league_id") or "").strip(): (r.get("name") or "").strip() for r in csv.DictReader(f)}
            self.league_names = {lid: name for lid, name in names.items() if lid and name}
            self.out.put(("Loaded " + str(len(self.league_names)) + " league names from " + path + "\n", "ok"))
        except Exception:
            self.out.put((traceback.format_exc(), "error"))

    def import_teams_csv(self):
        path = filedialog.askopenfilename(initialdir=PROJECT_DIR, filetypes=[("CSV", "*.csv"), ("All files", "*")])
        if not path:
            return
        try:
            with open(path, newline="", encoding="utf-8-sig", errors="replace") as f:
                rows = [r for r in csv.DictReader(f) if (r.get("allstar_team") or "").strip() != "1"]
            leagues = {}
            for r in rows:
                leagues.setdefault((r.get("league_id") or "").strip(), []).append(r)
            if len(leagues) > 1:
                chosen = self._pick_leagues(leagues)
                if chosen is None:
                    return
                rows = [r for r in rows if (r.get("league_id") or "").strip() in chosen]
            teams = [((r.get("name") or "").strip(), (r.get("nickname") or "").strip()) for r in rows]
            teams = [t for t in teams if t[0]]
            self.set_special_teams(teams, from_csv=True)
            self.out.put(("Imported " + str(len(teams)) + " teams from " + path + "\n", "ok"))
        except Exception:
            self.out.put((traceback.format_exc(), "error"))

    def import_teams_text(self):
        win = tk.Toplevel(self.root)
        win.title("Import teams from text")
        win.transient(self.root)
        body = ttk.Frame(win, padding=PAD)
        body.pack(fill="both", expand=True)
        ttk.Label(body, text="One team per line: Name,Nickname (Nickname is optional)").pack(anchor="w")
        text = ScrolledText(body, width=50, height=16)
        text.pack(fill="both", expand=True, pady=4)

        def do_import():
            teams = []
            for line in text.get("1.0", "end").splitlines():
                name, _, nick = line.partition(",")
                if name.strip():
                    teams.append((name.strip(), nick.strip()))
            self.set_special_teams(teams)
            self.out.put(("Imported " + str(len(teams)) + " teams from text\n", "ok"))
            win.destroy()

        btns = ttk.Frame(body)
        btns.pack()
        ttk.Button(btns, text="Import", command=do_import).pack(side="left", padx=2)
        ttk.Button(btns, text="Cancel", command=win.destroy).pack(side="left", padx=2)
