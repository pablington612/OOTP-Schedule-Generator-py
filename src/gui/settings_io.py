import traceback
from tkinter import filedialog

from gui.config import BOUNDS, DAYS, PROJECT_DIR
from ini_loader import IniLoader


class SettingsMixin:
    def collect_settings(self):
        """Same shape IniLoader.load() returns: {section: {key: str or list}}."""
        settings = {}
        for (section, key), (kind, var) in self.vars.items():
            if kind == "bool":
                value = "true" if var.get() else "false"
            elif kind == "days":
                value = [d for d in DAYS if var[d].get()]
            elif kind == "int":
                lo, hi, _ = BOUNDS[key]
                v = self._int(var)
                value = str(lo if v is None else min(max(v, lo), hi))
            else:
                value = var.get().strip()
            if kind == "day" and value == "none":
                continue
            settings.setdefault(section, {})[key] = value
        settings["general"]["structure"] = self.structure_string()
        return settings

    def apply_settings(self, settings):
        """Fills the form from IniLoader.load() output; missing day settings reset to none/unchecked."""
        for (section, key), (kind, var) in self.vars.items():
            value = settings.get(section, {}).get(key)
            if kind == "days":
                for d in DAYS:
                    var[d].set(d in (value or []))
            elif kind == "day":
                var.set(value or "none")
            elif value is None:
                continue
            elif kind == "bool":
                var.set(str(value).lower() == "true")
            else:
                var.set(int(value))
        structure = settings.get("general", {}).get("structure")
        if structure:
            self.apply_structure(structure)

    def open_settings(self):
        path = filedialog.askopenfilename(initialdir=PROJECT_DIR, filetypes=[("Settings", "*.ini"), ("All files", "*")])
        if not path:
            return
        try:
            self.apply_settings(IniLoader(path).load())
            self.out.put(("Loaded settings from " + path + "\n", "ok"))
        except Exception:
            self.out.put((traceback.format_exc(), "error"))

    def save_settings(self):
        path = filedialog.asksaveasfilename(initialdir=PROJECT_DIR, defaultextension=".ini",
                                            filetypes=[("Settings", "*.ini")])
        if not path:
            return
        lines = []
        for section, values in self.collect_settings().items():
            lines.append("[" + section + "]")
            for key, value in values.items():
                if isinstance(value, list):
                    if not value:  # IniLoader can't read an empty list; a missing key means none
                        continue
                    value = "List:" + "|".join(value)
                lines.append(key + "=" + value)
            lines.append("")
        with open(path, "w") as f:
            f.write("\n".join(lines))
        self.out.put(("Saved settings to " + path + "\n", "ok"))
