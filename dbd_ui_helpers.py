"""
DBD Match Scoreboard — вспомогательные UI-компоненты.
"""
import tkinter as tk
from tkinter import ttk

class ScrollableFrame(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.canvas = tk.Canvas(self, highlightthickness=0, borderwidth=0)
        self.scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.inner = ttk.Frame(self.canvas)
        self.inner_id = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")

        self.inner.bind("<Configure>", self._on_inner_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")

        self.canvas.bind("<Enter>", lambda e: self.canvas.bind_all("<MouseWheel>", self._on_mousewheel))
        self.canvas.bind("<Leave>", lambda e: self.canvas.unbind_all("<MouseWheel>"))

    def _on_inner_configure(self, event):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas_configure(self, event):
        self.canvas.itemconfig(self.inner_id, width=event.width)

    def _on_mousewheel(self, event):
        self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")


def setup_autocomplete(combo, get_options):
    def on_keyrelease(event):
        if event.keysym in ("Up", "Down", "Return", "Tab", "Escape", "Shift_L", "Shift_R",
                             "Control_L", "Control_R", "Alt_L", "Alt_R"):
            return
        typed = combo.get()
        options = get_options()
        if typed == "":
            filtered = options
        else:
            filtered = [o for o in options if typed.lower() in o.lower()]
        combo["values"] = filtered if filtered else options
        # Автоматически открываем дропдаун при наличии вариантов
        if filtered:
            try:
                combo.event_generate("<Down>")
            except Exception:
                pass

    combo.bind("<KeyRelease>", on_keyrelease)


def safe_int(var, fallback):
    try:
        return int(var.get())
    except Exception:
        return fallback


SIDE_LABEL = {"a": "A", "b": "B"}
SIDE_FROM_LABEL = {"A": "a", "B": "b"}


# ---------------------------------------------------------------------------
# Панель управления
# ---------------------------------------------------------------------------

