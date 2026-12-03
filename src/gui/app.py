import os
import queue
import sys
import threading
import time
import tkinter as tk
import traceback
from tkinter import filedialog, ttk
from tkinter.scrolledtext import ScrolledText

from gui.config import FIELDS, PAD, TABS, UCL
from gui.league_picker import LeaguePickerMixin
from gui.settings_io import SettingsMixin
from gui.special_tab import SpecialMixin
from gui.structure_tab import StructureMixin
from gui.widgets import QueueWriter, Tooltip, WidgetsMixin
from main import team_from_command
from ootp_schedule_file_writer import write_schedule_file
from scheduler import Scheduler
from special_schedules.ucl import run as run_ucl


class App(WidgetsMixin, StructureMixin, SpecialMixin, LeaguePickerMixin, SettingsMixin):
    def __init__(self, root):
        self.root = root
        root.title("OOTP Schedule Generator")
        root.geometry("1000x720")
        root.minsize(760, 520)
        self.vars = {}
        self.s = None
        self.sch = None
        self.out = queue.Queue()
        sys.stdout = QueueWriter(self.out)

        self._add_menu()

        status = ttk.Frame(root, padding=(PAD, 2, PAD, 4))
        status.pack(side="bottom", fill="x")
        self.status = tk.StringVar(value="Ready")
        ttk.Label(status, textvariable=self.status).pack(side="left")
        self.progress = ttk.Progressbar(status, mode="indeterminate", length=160)  # packed only while busy

        paned = ttk.PanedWindow(root, orient="vertical")
        paned.pack(fill="both", expand=True, padx=PAD, pady=(PAD, 0))
        top = ttk.Frame(paned)
        self.paned, self.top_pane = paned, top
        paned.add(top, weight=0)

        tabs = ttk.Notebook(top)
        tabs.pack(fill="x")
        frames = {}
        for section, key, label, kind, default, tip in FIELDS:
            if section not in frames:
                frames[section] = ttk.Frame(tabs, padding=PAD)
                tabs.add(frames[section], text=TABS[section])
            self._add_field(frames[section], section, key, label, kind, default, tip)
        self._add_structure(frames["general"])
        special = ttk.Frame(tabs, padding=PAD)
        tabs.add(special, text="Special Schedules")
        self._add_special(special)

        self._add_toolbar(top)

        log_frame = ttk.Frame(paned)
        paned.add(log_frame, weight=1)
        self.log = ScrolledText(log_frame, font=("Consolas", 10), height=20, width=120, state="disabled")
        self.log.pack(fill="both", expand=True, pady=(PAD, PAD))
        self.log.tag_configure("error", foreground="#c00000")
        self.log.tag_configure("ok", foreground="#007a00")

        root.bind_all("<Control-g>", lambda e: self.generate_btn.invoke())
        root.bind_all("<Control-o>", lambda e: self.open_settings())
        root.bind_all("<Control-s>", lambda e: self.save_settings())
        root.bind_all("<Control-l>", lambda e: self.clear_log())

        self.set_buttons(busy=False)
        self.drain()

    def _add_menu(self):
        menu = tk.Menu(self.root)
        file_menu = tk.Menu(menu, tearoff=0)
        file_menu.add_command(label="Open settings...", accelerator="Ctrl+O", command=self.open_settings)
        file_menu.add_command(label="Save settings...", accelerator="Ctrl+S", command=self.save_settings)
        file_menu.add_separator()
        file_menu.add_command(label="Save log...", command=self.save_log)
        file_menu.add_command(label="Clear log", accelerator="Ctrl+L", command=self.clear_log)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.destroy)
        menu.add_cascade(label="File", menu=file_menu)
        self.root.config(menu=menu)

    def _add_toolbar(self, parent):
        bar = ttk.Frame(parent)
        bar.pack(fill="x", pady=(PAD, 0))

        run_box = ttk.LabelFrame(bar, text="Run", padding=(PAD, 4))
        run_box.pack(side="left", fill="y")
        self.debug = tk.BooleanVar(value=False)
        self.generate_btn = ttk.Button(run_box, text="Generate", command=self.generate)
        self.generate_btn.grid(row=0, column=0, sticky="w")
        ttk.Checkbutton(run_box, text="Debug", variable=self.debug).grid(row=0, column=1, padx=PAD)
        self.write_btn = ttk.Button(run_box, text="Write", command=lambda: self.run(
            lambda d: write_schedule_file(self.s, self.sch, d), self.out_dir.get()))
        self.write_btn.grid(row=0, column=2, sticky="w")
        Tooltip(self.write_btn, "Write the schedule file (.lsdl) to the output folder.")
        folder = ttk.Frame(run_box)
        folder.grid(row=1, column=0, columnspan=3, sticky="w", pady=(4, 0))
        self.out_dir = tk.StringVar(value=os.getcwd())
        ttk.Label(folder, text="Output folder").pack(side="left")
        ttk.Entry(folder, textvariable=self.out_dir, width=32).pack(side="left", padx=4)
        ttk.Button(folder, text="Browse...", command=self.browse_out_dir).pack(side="left")

        view_box = ttk.LabelFrame(bar, text="View", padding=(PAD, 4))
        view_box.pack(side="left", fill="y", padx=PAD)
        self.team = tk.StringVar()
        team_label = ttk.Label(view_box, text="Team #")
        team_label.pack(side="left")
        Tooltip(team_label, "Team number for Matchups/Team. Leave blank in Matchups to show every team.")
        ttk.Entry(view_box, textvariable=self.team, width=5).pack(side="left", padx=(2, PAD))
        self.matchups_btn = ttk.Button(view_box, text="Matchups",
                                       command=lambda: self.run(self.matchups, self.team.get().strip()))
        self.team_btn = ttk.Button(view_box, text="Team",
                                   command=lambda: self.run(self.team_schedule, self.team.get().strip()))
        self.days_btn = ttk.Button(view_box, text="Days", command=lambda: self.run(lambda: self.sch.print_schedule_by_day()))
        self.grid_btn = ttk.Button(view_box, text="Grid", command=lambda: self.run(lambda: self.sch.print_schedule_grid()))
        for b in (self.matchups_btn, self.team_btn, self.days_btn, self.grid_btn):
            b.pack(side="left", padx=2)

        ttk.Button(bar, text="Clear log", command=self.clear_log).pack(side="right", anchor="s")

    def save_log(self):
        path = filedialog.asksaveasfilename(initialdir=self.out_dir.get(), defaultextension=".txt",
                                            filetypes=[("Text", "*.txt")])
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(self.log.get("1.0", "end"))

    def clear_log(self):
        self.log.config(state="normal")
        self.log.delete("1.0", "end")
        self.log.config(state="disabled")

    def browse_out_dir(self):
        path = filedialog.askdirectory(initialdir=self.out_dir.get())
        if path:
            self.out_dir.set(path)

    def set_buttons(self, busy, status=None):
        have = self.sch is not None and not busy
        ok = have and self.sch.success
        self.generate_btn.config(state="disabled" if busy else "normal",
                                 text="Regen" if self.sch is not None else "Generate")
        for b in (self.matchups_btn, self.team_btn, self.days_btn, self.write_btn):
            b.config(state="normal" if ok else "disabled")
        self.grid_btn.config(state="normal" if have else "disabled")
        if busy:
            self.progress.pack(side="right")
            self.progress.start(10)
            self.status.set("Working...")
        else:
            self.progress.stop()
            self.progress.pack_forget()
            if status:
                self.status.set(status)

    def run(self, action, *args):
        """Runs action on a worker thread, logging any error instead of crashing.
        action may return a status-bar message; otherwise the status reads "Done"."""
        self.set_buttons(busy=True)

        def work():
            try:
                status = action(*args) or "Done"
            except BaseException:
                self.out.put((traceback.format_exc(), "error"))
                status = "Error (see log)"
            self.out.put(lambda: self.set_buttons(busy=False, status=status))  # run on the Tk thread by drain()

        threading.Thread(target=work, daemon=True).start()

    def generate(self):
        out_dir = self.out_dir.get()
        if self.special.get() == UCL:
            args = (self._int(self.ucl_pots) or 1, max(self._int(self.ucl_teams) or 0, 2), self.ucl_own_pot.get(),
                    self.ucl_start_day.get(), out_dir)

            def ucl_action():
                self.sch = None
                run_ucl(*args)

            self.run(ucl_action)
            return

        settings = self.collect_settings()
        debug = self.debug.get()

        def action():
            self.sch = None
            s = Scheduler()
            s.load_settings(settings)
            Scheduler.DEBUG = debug
            start_time = int(time.time() * 1000)
            sch = s.schedule()
            total_time = (int(time.time() * 1000) - start_time) / 1000.0
            self.out.put(("Scheduled " + str(sch.total_series_scheduled) + " series (" + str(sch.total_games_scheduled)
                          + " games) in " + str(total_time) + " seconds\n", "ok"))
            rate = sch.total_series_scheduled / total_time if total_time else float("inf")
            print(str(rate) + " series/sec")
            self.s, self.sch = s, sch
            if not sch.success:
                self.out.put(("Scheduling failed with " + str(sch.slot_conflicts)
                              + " resolved slot conflicts. Regen to retry.\n", "error"))
                return "Scheduling failed - Regen to retry"

        self.run(action)

    def selected_team(self, team):
        t = team_from_command(self.s, "team " + team)
        if t is None:
            print("No such team: '" + team + "'")
        return t

    def matchups(self, team):
        if not team:
            for t in self.s.league.get_teams():
                t.print_schedule_summary(self.sch)
        else:
            t = self.selected_team(team)
            if t is not None:
                t.print_schedule_summary(self.sch)

    def team_schedule(self, team):
        t = self.selected_team(team)
        if t is not None:
            t.print_schedule(self.sch)

    def drain(self):
        if not self.out.empty():
            self.log.config(state="normal")
            while not self.out.empty():
                item = self.out.get_nowait()
                if callable(item):
                    item()
                else:
                    text, tag = item if isinstance(item, tuple) else (item, ())
                    self.log.insert("end", text, tag)
            self.log.config(state="disabled")
            self.log.see("end")
        self.root.after(50, self.drain)
