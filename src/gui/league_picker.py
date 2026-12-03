import tkinter as tk
from tkinter import ttk

from gui.config import PAD


class LeaguePickerMixin:
    def _pick_leagues(self, leagues):
        """Modal league checkbox dialog; columns reflow with the window width and the scrollbar only shows when
        needed. Returns the set of chosen league_ids, or None if cancelled."""
        win = tk.Toplevel(self.root)
        win.title("Select leagues")
        win.transient(self.root)
        body = ttk.Frame(win, padding=PAD)
        body.pack(fill="both", expand=True)
        header = ttk.Label(body, text="Import teams from these leagues:")
        header.pack(anchor="w", pady=(0, 4))
        result = []
        vars_ = {}

        def ok():
            result.append({lid for lid, v in vars_.items() if v.get()})
            win.destroy()

        btns = ttk.Frame(body)
        btns.pack(side="bottom", pady=(PAD, 0))  # packed before the list so it is never pushed off-screen
        ok_btn = ttk.Button(btns, text="OK", command=ok)
        ok_btn.pack(side="left", padx=2)
        ttk.Button(btns, text="Cancel", command=win.destroy).pack(side="left", padx=2)

        area = ttk.Frame(body)
        area.pack(fill="both", expand=True)
        area.columnconfigure(0, weight=1)
        area.rowconfigure(0, weight=1)
        canvas = tk.Canvas(area, highlightthickness=0, height=1, background=ttk.Style().lookup("TFrame", "background"))
        scroll = ttk.Scrollbar(area, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scroll.set)
        canvas.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        inner = ttk.Frame(canvas)
        canvas.create_window((0, 0), window=inner, anchor="nw")

        boxes = []
        for lid, rows in leagues.items():
            vars_[lid] = tk.BooleanVar(value=False)
            if lid in self.league_names:
                label = self.league_names[lid] + " (" + str(len(rows)) + " teams)"
            else:
                label = ("League " + lid + " (" + str(len(rows)) + " teams, e.g. "
                         + (rows[0].get("name") or "").strip() + ")")
            boxes.append(ttk.Checkbutton(inner, variable=vars_[lid], text=label))
        colw = max(b.winfo_reqwidth() for b in boxes) + PAD
        rowh = boxes[0].winfo_reqheight()
        sbw = scroll.winfo_reqwidth()
        canvas.configure(yscrollincrement=rowh)
        cols = 0
        pending = None

        def regrid(n):
            nonlocal cols
            cols = n
            per_col = -(-len(boxes) // cols)
            for i, b in enumerate(boxes):
                b.grid(row=i % per_col, column=i // per_col, sticky="w", padx=(0, PAD))

        def toggle_scroll():
            if not win.winfo_exists():
                return
            if inner.winfo_height() > canvas.winfo_height():
                scroll.grid()
            else:
                scroll.grid_remove()
                canvas.yview_moveto(0)

        def update_scroll(_=None):
            canvas.configure(scrollregion=canvas.bbox("all"))
            # Deferred: hiding the scrollbar inside the configure handler leaves the checkbuttons unpainted.
            win.after_idle(toggle_scroll)

        def reflow():
            nonlocal pending
            pending = None
            # The scrollbar's width is always reserved so showing/hiding it never changes the column count.
            n = max(1, (area.winfo_width() - sbw) // colw)
            if n != cols:
                regrid(n)

        def on_area_resize(_):
            # Deferred so checkbuttons are never re-gridded inside the configure handler itself.
            nonlocal pending
            if pending is None:
                pending = win.after_idle(reflow)

        def wheel(e):
            if scroll.winfo_ismapped():
                canvas.yview_scroll(-1 if e.delta > 0 else 1, "units")

        # Open wide enough for every league, capped to the screen; tall enough for the resulting rows.
        # The checkbuttons are gridded before the window is shown so they're painted on first display.
        width = min(colw * len(boxes), int(win.winfo_screenwidth() * 0.8)) + sbw + 4 * PAD
        regrid(max(1, (width - sbw - 4 * PAD) // colw))
        # No update_idletasks() before showing the window: on Windows it leaves the checkbuttons unpainted
        # until a resize. Frames' requested sizes aren't known yet, so measure the leaf widgets instead.
        extra = header.winfo_reqheight() + ok_btn.winfo_reqheight() + 5 * PAD
        height = min(-(-len(boxes) // cols) * rowh + extra, int(win.winfo_screenheight() * 0.7))

        inner.bind("<Configure>", update_scroll)
        canvas.bind("<Configure>", update_scroll)
        area.bind("<Configure>", on_area_resize)
        win.bind_all("<MouseWheel>", wheel)

        def on_destroy(e):
            if e.widget is win:
                win.unbind_all("<MouseWheel>")
                if pending is not None:
                    win.after_cancel(pending)

        win.bind("<Destroy>", on_destroy)
        win.geometry(str(width) + "x" + str(height))
        win.grab_set()
        self.root.wait_window(win)
        return result[0] if result else None
