"""
DBD Match Scoreboard — App UI + точка входа.
"""
import asyncio
import json
import os
import shutil
import threading
import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox, simpledialog, ttk

from dbd_constants import (
    BASE_DIR, ASSETS_DIR, BUILTIN_ICONS_DIR, BG_DIR,
    STATE_FILE, PRESETS_FILE, HISTORY_FILE, WINSTREAK_FILE,
    WS_HOST, WS_PORT, HTTP_PORT,
    MAX_ROSTER, ICON_PATTERN, KILLER_RU,
    localize_killer, build_killer_map, active_icons_dir,
)
from dbd_strings import STRINGS, T, _set_state_getter as _strings_set_getter
from dbd_state import (
    DEFAULT_STATE, empty_side, empty_set, make_sets, empty_roster_entry,
    normalize_state, merge_defaults, load_state, save_state,
    extract_appearance, apply_appearance,
    load_appearance_presets, save_appearance_presets,
)
from dbd_history import (
    load_history, save_history, make_history_entry, generate_export_text,
)
from dbd_winstreak import (
    empty_winstreak, load_winstreaks, save_winstreaks, get_active_streak,
    winstreak_with_derived, generate_ws_broadcast,
)
import dbd_derive as _dbd_derive_mod
from dbd_derive import (
    derive, with_derived, compute_wincon, scrims_with_derived,
    WINCON_SCALE, TIE_CONDITION,
)
try:
    from dbd_derive import format_wincon
except ImportError:
    def format_wincon(side, language):
        return ""
from dbd_server import (
    CONNECTED, start_ws_server, start_http_server, push_update,
    init_server,
)
from dbd_ui_helpers import ScrollableFrame, setup_autocomplete, safe_int

try:
    import websockets
except ImportError:
    websockets = None

STATE = load_state()


def _build_ws_message():
    mode = STATE.get("overlay_mode", "tournament")
    if mode == "winstreak":
        ws_data = load_winstreaks()
        return __import__('json').dumps(winstreak_with_derived(ws_data, STATE))
    if mode == "scrims":
        return __import__('json').dumps(scrims_with_derived(STATE))
    return __import__('json').dumps(with_derived(STATE))


# ---------------------------------------------------------------------------
# Темы оформления панели
# ---------------------------------------------------------------------------

THEMES = {
    "dark": {
        "bg": "#1e1e24",
        "fg": "#e8e8ec",
        "field_bg": "#2a2a32",
        "select_bg": "#3a3a44",
        "accent_fg": "#ffffff",
    },
    "light": {
        "bg": "#f2f2f5",
        "fg": "#202024",
        "field_bg": "#ffffff",
        "select_bg": "#dcdce4",
        "accent_fg": "#000000",
    },
}


SIDE_LABEL = {"a": "A", "b": "B"}
SIDE_FROM_LABEL = {"A": "a", "B": "b"}


class App:
    def __init__(self, root):
        self.root = root
        self.killer_map = build_killer_map(active_icons_dir(STATE))
        self.set_vars = {}
        self.team_vars = {}
        self.live_vars = {}
        self._push_job = None
        self.i18n = []
        self.i18n_titles = []

        self.style = ttk.Style()
        try:
            self.style.theme_use("clam")
        except Exception:
            pass

        root.title("DBD Jesus Tools v. 1.1 · by wydeka & Monroe")
        try:
            sw = root.winfo_screenwidth()
            sh = root.winfo_screenheight()
            w = min(1100, max(900, int(sw * 0.75)))
            h = min(820, max(650, int(sh * 0.8)))
            root.geometry(f"{w}x{h}")
        except Exception:
            root.geometry("980x760")
        root.minsize(880, 600)

        top = ttk.Frame(root)
        top.pack(fill="x", padx=10, pady=8)

        self.theme_label = ttk.Label(top, text="")
        self.theme_label.pack(side="left", padx=(0, 4))
        self.i18n.append((self.theme_label, "theme_label"))
        self.theme_var = tk.StringVar(value="dark")
        theme_combo = ttk.Combobox(top, textvariable=self.theme_var, values=["dark", "light"],
                                    state="readonly", width=8)
        theme_combo.pack(side="left", padx=(0, 18))
        theme_combo.bind("<<ComboboxSelected>>", lambda e: self.apply_theme(self.theme_var.get()))

        self.app_lang_label = ttk.Label(top, text="")
        self.app_lang_label.pack(side="left", padx=(0, 4))
        self.i18n.append((self.app_lang_label, "app_lang_label"))
        self.app_lang_var = tk.StringVar(value="Русский" if STATE["app_language"] == "ru" else "English")
        app_lang_combo = ttk.Combobox(top, textvariable=self.app_lang_var, values=["Русский", "English"],
                                       state="readonly", width=10)
        app_lang_combo.pack(side="left")
        app_lang_combo.bind("<<ComboboxSelected>>", lambda e: self.on_app_language_change())

        # Язык виджета
        self.widget_lang_label = ttk.Label(top, text="")
        self.widget_lang_label.pack(side="left", padx=(14, 4))
        self.i18n.append((self.widget_lang_label, "widget_lang_label"))
        self.widget_lang_var = tk.StringVar(value="Русский" if STATE["language"] == "ru" else "English")
        widget_lang_combo = ttk.Combobox(top, textvariable=self.widget_lang_var,
                                          values=["Русский", "English"], state="readonly", width=10)
        widget_lang_combo.pack(side="left")
        widget_lang_combo.bind("<<ComboboxSelected>>", lambda e: self.on_widget_language_change())

        # Режим оверлея
        self.overlay_mode_label = ttk.Label(top, text="")
        self.overlay_mode_label.pack(side="left", padx=(14, 4))
        self.i18n.append((self.overlay_mode_label, "overlay_mode_label"))
        _mode_init = STATE.get("overlay_mode", "tournament")
        _mode_label = (T("overlay_scrims") if _mode_init == "scrims"
                       else T("overlay_winstreak") if _mode_init == "winstreak"
                       else T("overlay_tournament"))
        self.overlay_mode_var = tk.StringVar(value=_mode_label)
        self.overlay_combo = ttk.Combobox(top, textvariable=self.overlay_mode_var,
                                      values=[T("overlay_tournament"), T("overlay_winstreak"), T("overlay_scrims")],
                                      state="readonly", width=12)
        self.overlay_combo.pack(side="left")
        self.overlay_combo.bind("<<ComboboxSelected>>", lambda e: self.on_overlay_mode_change())

        # Кнопка копирования ссылки для OBS
        self.copy_url_btn = ttk.Button(top, text="", command=self.copy_obs_url)
        self.copy_url_btn.pack(side="left", padx=(18, 0))
        self.i18n.append((self.copy_url_btn, "copy_obs_url_btn"))

        # Индикатор подключения — только точка с tooltip
        self.connection_dot = tk.Label(top, text="●", font=("", 13),
                                        fg="#555555", bg="#1e1e24", cursor="hand2")
        self.connection_dot.pack(side="left", padx=(12, 0))
        self._conn_tooltip = None
        self.connection_dot.bind("<Enter>", self._show_conn_tooltip)
        self.connection_dot.bind("<Leave>", self._hide_conn_tooltip)
        self.root.after(1000, self._update_connection_indicator)

        notebook = ttk.Notebook(root)
        notebook.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.notebook = notebook

        self.teams_frame = ttk.Frame(notebook)
        self.match_frame = ttk.Frame(notebook)
        self.sets_scroll = ScrollableFrame(notebook)
        self.appearance_scroll = ScrollableFrame(notebook)
        self.icons_frame = ttk.Frame(notebook)
        self.extra_frame = ttk.Frame(notebook)
        self.history_frame = ttk.Frame(notebook)
        self.winstreak_frame = ttk.Frame(notebook)
        self.attempts_frame = ttk.Frame(notebook)
        self.scrims_frame = ttk.Frame(notebook)
        self.help_frame = ttk.Frame(notebook)

        # Все вкладки добавляются — видимость управляется через notebook.tab(state)
        notebook.add(self.winstreak_frame, text="")
        notebook.add(self.scrims_frame, text="")
        notebook.add(self.match_frame, text="")
        notebook.add(self.sets_scroll, text="")
        notebook.add(self.teams_frame, text="")
        notebook.add(self.appearance_scroll, text="")
        notebook.add(self.icons_frame, text="")
        notebook.add(self.extra_frame, text="")
        notebook.add(self.history_frame, text="")
        notebook.add(self.attempts_frame, text="")
        notebook.add(self.help_frame, text="")

        # индексы: 0=winstreak, 1=scrims, 2=match, 3=sets, 4=teams,
        #          5=appearance, 6=icons, 7=extra, 8=history, 9=attempts, 10=help
        self.i18n_titles = [
            (notebook, 0, "tab_winstreak"),
            (notebook, 1, "tab_scrims"),
            (notebook, 2, "tab_match"),
            (notebook, 3, "tab_sets"),
            (notebook, 4, "tab_teams"),
            (notebook, 5, "tab_appearance"),
            (notebook, 6, "tab_icons"),
            (notebook, 7, "tab_extra"),
            (notebook, 8, "tab_history"),
            (notebook, 9, "tab_attempts"),
            (notebook, 10, "tab_help"),
        ]

        self.build_teams_tab()
        self.build_match_tab()
        self.build_appearance_tab()
        self.build_icons_tab()
        self.build_extra_tab()
        self.build_history_tab()
        self.build_winstreak_tab()
        self.build_attempts_tab()
        self.build_scrims_tab()
        self.build_help_tab()
        self.build_sets_tab()

        self.retranslate_all()
        self.apply_theme("dark")
        self.apply_overlay_mode_visibility()

        # П.2: отключаем mousewheel на всех Combobox чтобы скролл не менял значения
        root.bind_class("TCombobox", "<MouseWheel>", lambda e: "break")
        root.bind_class("TCombobox", "<Button-4>", lambda e: "break")
        root.bind_class("TCombobox", "<Button-5>", lambda e: "break")

        root.protocol("WM_DELETE_WINDOW", self.on_close)

        if websockets is None:
            messagebox.showwarning(
                "websockets",
                "Модуль 'websockets' не найден. Установите: pip install websockets\n"
                "Without it, the WebSocket server (port 8766) will not start."
            )

    # ------------------------------------------------------------------
    # Общие
    # ------------------------------------------------------------------

    def schedule_push(self):
        if self._push_job is not None:
            try:
                self.root.after_cancel(self._push_job)
            except Exception:
                pass
        self._push_job = self.root.after(50, push_update)

    def on_close(self):
        save_state(STATE)
        self.root.destroy()

    def retranslate_all(self):
        for nb, idx, key in self.i18n_titles:
            try:
                nb.tab(idx, text=T(key))
            except Exception:
                pass
        for widget, key in self.i18n:
            try:
                widget.configure(text=T(key))
            except Exception:
                pass
        # Обновляем overlay_combo — значения и текущий выбор на новом языке
        try:
            mode = STATE.get("overlay_mode", "tournament")
            new_values = [T("overlay_tournament"), T("overlay_winstreak"), T("overlay_scrims")]
            self.overlay_combo["values"] = new_values
            if mode == "scrims":
                self.overlay_mode_var.set(T("overlay_scrims"))
            elif mode == "winstreak":
                self.overlay_mode_var.set(T("overlay_winstreak"))
            else:
                self.overlay_mode_var.set(T("overlay_tournament"))
        except Exception:
            pass

    def rebuild_all_tabs(self):
        for frame in (self.match_frame, self.teams_frame, self.icons_frame,
                      self.extra_frame, self.history_frame,
                      self.winstreak_frame, self.attempts_frame,
                      self.scrims_frame, self.help_frame):
            for child in frame.winfo_children():
                child.destroy()
        for child in self.sets_scroll.inner.winfo_children():
            child.destroy()
        for child in self.appearance_scroll.inner.winfo_children():
            child.destroy()

        self.set_vars = {}
        self.team_vars = {}
        self.live_vars = {}

        self.build_teams_tab()
        self.build_match_tab()
        self.build_appearance_tab()
        self.build_icons_tab()
        self.build_extra_tab()
        self.build_history_tab()
        self.build_winstreak_tab()
        self.build_attempts_tab()
        self.build_scrims_tab()
        self.build_help_tab()
        self.build_sets_tab()

        self.retranslate_all()
        self.apply_theme(self.theme_var.get())
        self.apply_overlay_mode_visibility()

    def on_overlay_mode_change(self):
        val = self.overlay_mode_var.get()
        ws_values = {STRINGS["ru"]["overlay_winstreak"], STRINGS["en"]["overlay_winstreak"]}
        sc_values = {STRINGS["ru"]["overlay_scrims"], STRINGS["en"]["overlay_scrims"]}
        if val in ws_values:
            STATE["overlay_mode"] = "winstreak"
        elif val in sc_values:
            STATE["overlay_mode"] = "scrims"
        else:
            STATE["overlay_mode"] = "tournament"
        self.apply_overlay_mode_visibility()
        self.schedule_push()

    def apply_overlay_mode_visibility(self):
        """Скрываем/показываем вкладки в зависимости от режима оверлея."""
        nb = self.notebook
        mode = STATE.get("overlay_mode", "tournament")
        # индексы: 0=winstreak, 1=scrims, 2=match, 3=sets, 4=teams,
        #          5=appearance, 6=icons, 7=extra, 8=history, 9=attempts, 10=help
        tournament_only = {2, 3, 4, 8}
        winstreak_only  = {0, 9}
        scrims_only     = {1}
        # 5,6,7,10 (appearance, icons, extra, help) — всегда видны

        for idx in range(11):
            try:
                if idx in tournament_only:
                    nb.tab(idx, state="normal" if mode == "tournament" else "hidden")
                elif idx in winstreak_only:
                    nb.tab(idx, state="normal" if mode == "winstreak" else "hidden")
                elif idx in scrims_only:
                    nb.tab(idx, state="normal" if mode == "scrims" else "hidden")
            except Exception:
                pass

        try:
            self.build_appearance_tab()
        except Exception:
            pass

        try:
            cur = nb.index(nb.select())
            hidden_for_mode = (
                winstreak_only | scrims_only if mode == "tournament" else
                tournament_only | scrims_only if mode == "winstreak" else
                tournament_only | winstreak_only
            )
            if cur in hidden_for_mode:
                first = (2 if mode == "tournament" else
                         0 if mode == "winstreak" else 1)
                nb.select(first)
        except Exception:
            pass

    def on_app_language_change(self):
        STATE["app_language"] = "ru" if self.app_lang_var.get() == "Русский" else "en"
        self.rebuild_all_tabs()
        self.schedule_push()

    def _update_connection_indicator(self):
        try:
            from dbd_server import CONNECTED
            n = len(CONNECTED)
            if n > 0:
                self.connection_dot.configure(fg="#4caf50")
                self._conn_text = T("obs_connected").format(n=n)
            else:
                self.connection_dot.configure(fg="#555555")
                self._conn_text = T("obs_disconnected")
        except Exception:
            self._conn_text = ""
        self.root.after(2000, self._update_connection_indicator)

    def _show_conn_tooltip(self, event=None):
        text = getattr(self, "_conn_text", "")
        if not text:
            return
        x = self.connection_dot.winfo_rootx() + 10
        y = self.connection_dot.winfo_rooty() + 22
        self._conn_tooltip = tk.Toplevel(self.root)
        self._conn_tooltip.wm_overrideredirect(True)
        self._conn_tooltip.wm_geometry(f"+{x}+{y}")
        tk.Label(self._conn_tooltip, text=text, background="#2a2a32",
                 foreground="#e8e8ec", relief="flat", padx=8, pady=4,
                 font=("", 9)).pack()

    def _hide_conn_tooltip(self, event=None):
        if self._conn_tooltip:
            try:
                self._conn_tooltip.destroy()
            except Exception:
                pass
            self._conn_tooltip = None

    def open_widget_in_browser(self):
        import webbrowser
        webbrowser.open(f"http://localhost:{HTTP_PORT}/")

    def copy_obs_url(self):
        url = f"http://localhost:{HTTP_PORT}/match_widget.html"
        try:
            self.root.clipboard_clear()
            self.root.clipboard_append(url)
            # Временно меняем текст кнопки на подтверждение
            self.copy_url_btn.configure(text=T("copy_obs_url_copied"))
            self.root.after(2000, lambda: self.copy_url_btn.configure(text=T("copy_obs_url_btn")))
        except Exception:
            pass

    def on_widget_language_change(self):
        STATE["language"] = "ru" if self.widget_lang_var.get() == "Русский" else "en"
        self.schedule_push()

    def on_widget_width_change(self):
        try:
            w = max(300, min(1400, int(getattr(self, "widget_width_var", None).get())))
        except Exception:
            return
        STATE["widget_width"] = w
        try:
            self.widget_width_value_label.configure(text=f"{w}px")
        except Exception:
            pass
        self.schedule_push()

    def on_show_picks_change(self):
        STATE["show_picks"] = self.show_picks_var.get()
        self.schedule_push()

    def on_tournament_change(self):
        STATE["tournament"] = self.tournament_var.get()
        self.schedule_push()

    # ------------------------------------------------------------------
    # Команды (Teams)
    # ------------------------------------------------------------------

    def build_teams_tab(self):
        f = self.teams_frame
        for col, side in enumerate(("a", "b")):
            t = STATE["teams"][side]
            lf = ttk.LabelFrame(f, text=T("team_label", x=SIDE_LABEL[side]))
            lf.grid(row=0, column=col, sticky="nsew", padx=10, pady=10)
            f.columnconfigure(col, weight=1)
            f.rowconfigure(0, weight=1)
            lf.columnconfigure(1, weight=1)

            ttk.Label(lf, text=T("name_label")).grid(row=0, column=0, sticky="w", padx=6, pady=6)
            name_var = tk.StringVar(value=t["name"])
            ttk.Entry(lf, textvariable=name_var, width=24).grid(row=0, column=1, sticky="we", padx=6, pady=6)

            ttk.Label(lf, text=T("color_label")).grid(row=1, column=0, sticky="w", padx=6, pady=6)
            color_row = ttk.Frame(lf)
            color_row.grid(row=1, column=1, sticky="w", padx=6, pady=6)
            color_btn = tk.Button(color_row, text="        ", bg=t["color"], relief="raised",
                                   command=lambda s=side: self.pick_team_color(s))
            color_btn.pack(side="left")
            use_color_var = tk.BooleanVar(value=t.get("use_color", True))
            ttk.Checkbutton(color_row, text=T("use_color_label"), variable=use_color_var,
                            command=lambda s=side: self.on_use_color_change(s)).pack(side="left", padx=(8, 0))

            ttk.Label(lf, text=T("roster_label")).grid(row=2, column=0, columnspan=2, sticky="w", padx=6, pady=(6, 0))

            roster_container = ttk.Frame(lf)
            roster_container.grid(row=3, column=0, columnspan=2, sticky="nsew", padx=6, pady=4)
            lf.rowconfigure(3, weight=1)

            add_btn = ttk.Button(lf, text=T("add_player_button"), command=lambda s=side: self.add_roster_player(s))
            add_btn.grid(row=4, column=0, columnspan=2, sticky="w", padx=6, pady=2)

            limit_label = ttk.Label(lf, text="", foreground="#cc8844")
            limit_label.grid(row=5, column=0, columnspan=2, sticky="w", padx=6, pady=(0, 4))

            ttk.Separator(lf, orient="horizontal").grid(row=6, column=0, columnspan=2, sticky="ew", padx=6, pady=6)

            ttk.Label(lf, text=T("presets_group")).grid(row=7, column=0, columnspan=2, sticky="w", padx=6)
            preset_row = ttk.Frame(lf)
            preset_row.grid(row=8, column=0, columnspan=2, sticky="w", padx=6, pady=(2, 6))
            ttk.Button(preset_row, text=T("preset_save"),
                       command=lambda s=side: self.save_preset(s)).pack(side="left", padx=(0, 4))
            preset_var = tk.StringVar()
            preset_combo = ttk.Combobox(preset_row, textvariable=preset_var, values=self.preset_names(),
                                         width=14, state="readonly")
            preset_combo.pack(side="left", padx=4)
            ttk.Button(preset_row, text=T("preset_load"),
                       command=lambda s=side, pv=preset_var: self.load_preset(s, pv.get())).pack(side="left", padx=4)
            ttk.Button(preset_row, text=T("preset_delete"),
                       command=lambda s=side, pv=preset_var: self.delete_preset(s, pv.get())).pack(side="left", padx=4)

            self.team_vars[side] = {
                "name": name_var,
                "color_btn": color_btn,
                "use_color_var": use_color_var,
                "roster_container": roster_container,
                "add_btn": add_btn,
                "limit_label": limit_label,
                "preset_var": preset_var,
                "preset_combo": preset_combo,
                "player_rows": [],
            }

            name_var.trace_add("write", lambda *a, s=side: self.on_team_name_change(s))
            self.build_roster_rows(side)

    def build_roster_rows(self, side):
        tv = self.team_vars[side]
        container = tv["roster_container"]
        for child in container.winfo_children():
            child.destroy()
        tv["player_rows"] = []

        roster = STATE["teams"][side]["roster"]
        for idx, entry in enumerate(roster):
            row = ttk.Frame(container)
            row.pack(fill="x", pady=1)

            name_var = tk.StringVar(value=entry.get("name", ""))
            name_entry = ttk.Entry(row, textvariable=name_var, width=18)
            name_entry.pack(side="left", padx=(0, 4))

            sub_var = tk.BooleanVar(value=entry.get("sub", False))
            ttk.Checkbutton(row, text=T("sub_label"), variable=sub_var).pack(side="left", padx=(0, 4))

            captain_var = tk.BooleanVar(value=entry.get("captain", False))
            ttk.Checkbutton(row, text=T("captain_label"), variable=captain_var,
                            command=lambda s=side, i=idx: self.on_captain_toggle(s, i)).pack(side="left", padx=(0, 4))

            ttk.Button(row, text=T("remove_label"), width=3,
                       command=lambda s=side, i=idx: self.remove_roster_player(s, i)).pack(side="left")

            name_var.trace_add("write", lambda *a, s=side: self.on_roster_field_change(s))
            sub_var.trace_add("write", lambda *a, s=side: self.on_roster_field_change(s))

            tv["player_rows"].append({"frame": row, "name_var": name_var, "sub_var": sub_var,
                                       "captain_var": captain_var})

        full = len(roster) >= MAX_ROSTER
        tv["add_btn"].configure(state="disabled" if full else "normal")
        tv["limit_label"].configure(text=T("roster_limit_note") if full else "")

    def on_roster_field_change(self, side):
        tv = self.team_vars[side]
        roster = []
        for row in tv["player_rows"]:
            roster.append({
                "name": row["name_var"].get().strip(),
                "sub": row["sub_var"].get(),
                "captain": row["captain_var"].get(),
            })
        STATE["teams"][side]["roster"] = roster
        self.refresh_score_display()
        self.refresh_set_player_combos()
        self.build_live_panel()
        self.schedule_push()

    def on_captain_toggle(self, side, idx):
        tv = self.team_vars[side]
        if tv["player_rows"][idx]["captain_var"].get():
            for i, row in enumerate(tv["player_rows"]):
                if i != idx:
                    row["captain_var"].set(False)
        self.on_roster_field_change(side)

    def on_use_color_change(self, side):
        STATE["teams"][side]["use_color"] = self.team_vars[side]["use_color_var"].get()
        self.schedule_push()

    def add_roster_player(self, side):
        roster = STATE["teams"][side]["roster"]
        if len(roster) >= MAX_ROSTER:
            return
        roster.append(empty_roster_entry())
        self.build_roster_rows(side)
        self.schedule_push()

    def remove_roster_player(self, side, idx):
        roster = STATE["teams"][side]["roster"]
        if 0 <= idx < len(roster):
            del roster[idx]
        self.build_roster_rows(side)
        self.refresh_set_player_combos()
        self.build_live_panel()
        self.schedule_push()

    def on_team_name_change(self, side):
        tv = self.team_vars[side]
        STATE["teams"][side]["name"] = tv["name"].get()
        self.refresh_score_display()
        self.refresh_banners()
        self.build_live_panel()
        self.build_sets_tab()
        self.schedule_push()

    def pick_team_color(self, side):
        color = colorchooser.askcolor(color=STATE["teams"][side]["color"], title=T("color_label"))[1]
        if color:
            STATE["teams"][side]["color"] = color
            self.team_vars[side]["color_btn"].configure(bg=color)
            self.schedule_push()

    # ------------------------------------------------------------------
    # Пресеты составов команд
    # ------------------------------------------------------------------

    def load_presets_file(self):
        if os.path.exists(PRESETS_FILE):
            try:
                with open(PRESETS_FILE, "r", encoding="utf-8") as f:
                    return json.load(f).get("presets", [])
            except Exception:
                return []
        return []

    def save_presets_file(self, presets):
        try:
            with open(PRESETS_FILE, "w", encoding="utf-8") as f:
                json.dump({"presets": presets}, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print("Ошибка сохранения пресетов:", e)

    def preset_names(self):
        return [p["name"] for p in self.load_presets_file()]

    def save_preset(self, side):
        default_name = STATE["teams"][side]["name"]
        name = simpledialog.askstring(T("presets_group"), T("preset_name_prompt"),
                                       initialvalue=default_name, parent=self.root)
        if not name:
            return
        presets = [p for p in self.load_presets_file() if p["name"] != name]
        presets.append({
            "name": name,
            "team_name": STATE["teams"][side]["name"],
            "color": STATE["teams"][side]["color"],
            "roster": STATE["teams"][side]["roster"],
        })
        self.save_presets_file(presets)
        for s in ("a", "b"):
            self.team_vars[s]["preset_combo"]["values"] = self.preset_names()
        messagebox.showinfo(T("presets_group"), T("preset_saved", name=name))

    def delete_preset(self, side, name):
        if not name:
            return
        presets = [p for p in self.load_presets_file() if p["name"] != name]
        self.save_presets_file(presets)
        for s in ("a", "b"):
            tv = self.team_vars[s]
            tv["preset_combo"]["values"] = self.preset_names()
            if tv["preset_var"].get() == name:
                tv["preset_var"].set("")

    def load_preset(self, side, name):
        if not name:
            return
        for p in self.load_presets_file():
            if p["name"] != name:
                continue
            STATE["teams"][side]["name"] = p.get("team_name", name)
            STATE["teams"][side]["color"] = p.get("color", STATE["teams"][side]["color"])
            roster = p.get("roster", [])
            fixed = []
            captain_seen = False
            for entry in roster[:MAX_ROSTER]:
                if isinstance(entry, str):
                    fixed.append(empty_roster_entry(entry))
                elif isinstance(entry, dict):
                    captain = bool(entry.get("captain", False)) and not captain_seen
                    if captain:
                        captain_seen = True
                    fixed.append({"name": entry.get("name", ""), "sub": bool(entry.get("sub", False)),
                                   "captain": captain})
            STATE["teams"][side]["roster"] = fixed

            tv = self.team_vars[side]
            tv["name"].set(STATE["teams"][side]["name"])
            tv["color_btn"].configure(bg=STATE["teams"][side]["color"])
            self.build_roster_rows(side)
            self.refresh_score_display()
            self.refresh_banners()
            self.refresh_set_player_combos()
            self.build_live_panel()
            self.build_sets_tab()
            self.schedule_push()
            break

    # ------------------------------------------------------------------
    # Матч
    # ------------------------------------------------------------------

    def build_match_tab(self):
        f = self.match_frame
        pad = {"padx": 8, "pady": 6}

        self.banner_no_sets = ttk.Label(f, text="", font=("", 10, "bold"))
        self.banner_no_sets.grid(row=0, column=0, columnspan=5, sticky="w", padx=8, pady=(8, 0))
        self.banner_no_teams = ttk.Label(f, text="")
        self.banner_no_teams.grid(row=1, column=0, columnspan=5, sticky="w", padx=8, pady=(0, 8))

        ttk.Label(f, text=T("tournament_label")).grid(row=2, column=0, sticky="w", **pad)
        self.tournament_var = tk.StringVar(value=STATE["tournament"])
        ttk.Entry(f, textvariable=self.tournament_var, width=36).grid(row=2, column=1, columnspan=4, sticky="w", **pad)
        self.tournament_var.trace_add("write", lambda *a: self.on_tournament_change())

        ttk.Label(f, text=T("format_label")).grid(row=3, column=0, sticky="w", **pad)
        bo_frame = ttk.Frame(f)
        bo_frame.grid(row=3, column=1, columnspan=4, sticky="w")
        bo = STATE["bo_format"]
        self.bo_var = tk.IntVar(value=bo if bo in (1, 3, 5, 7) else -1)
        for val in (1, 3, 5, 7):
            ttk.Radiobutton(bo_frame, text=f"Bo{val}", variable=self.bo_var, value=val,
                            command=self.on_bo_change).pack(side="left", padx=3)
        ttk.Radiobutton(bo_frame, text=T("custom_label"), variable=self.bo_var, value=-1,
                        command=self.on_bo_change).pack(side="left", padx=(10, 3))
        self.bo_custom_var = tk.IntVar(value=bo if bo not in (1, 3, 5, 7) else 9)
        self.bo_custom_spin = ttk.Spinbox(bo_frame, from_=1, to=15, textvariable=self.bo_custom_var, width=4,
                                          command=self.on_bo_custom_change)
        self.bo_custom_spin.pack(side="left")
        if self.bo_var.get() != -1:
            self.bo_custom_spin.configure(state="disabled")

        checks_frame = ttk.Frame(f)
        checks_frame.grid(row=4, column=0, columnspan=5, sticky="w", **pad)

        self.show_picks_var = tk.BooleanVar(value=STATE["show_picks"])
        ttk.Checkbutton(checks_frame, text=T("show_picks_label"), variable=self.show_picks_var,
                        command=self.on_show_picks_change).pack(anchor="w")

        self.show_all_killers_var = tk.BooleanVar(value=STATE["show_all_killers"])
        ttk.Checkbutton(checks_frame, text=T("show_all_killers_label"), variable=self.show_all_killers_var,
                        command=self.on_show_all_killers_change).pack(anchor="w")

        ttk.Separator(f, orient="horizontal").grid(row=6, column=0, columnspan=5, sticky="ew", pady=8)

        ttk.Label(f, text=T("display_override_label")).grid(row=7, column=0, sticky="w", **pad)
        ov = STATE.get("display_override", {}) or {}

        ttk.Label(f, text=T("set_word")).grid(row=7, column=1, sticky="e", **pad)
        self.display_set_var = tk.StringVar(
            value=T("auto_word") if ov.get("set") is None else str(ov["set"] + 1))
        self.display_set_combo = ttk.Combobox(f, textvariable=self.display_set_var, state="readonly", width=8)
        self.display_set_combo.grid(row=7, column=2, sticky="w", **pad)
        self.display_set_combo.bind("<<ComboboxSelected>>", lambda e: self.on_display_override_change())
        self.update_display_set_values()

        ttk.Label(f, text=T("side_word")).grid(row=7, column=3, sticky="e", **pad)
        side_label = T("auto_word")
        if ov.get("side") in ("a", "b"):
            side_label = SIDE_LABEL[ov["side"]]
        self.display_side_var = tk.StringVar(value=side_label)
        self.display_side_combo = ttk.Combobox(f, textvariable=self.display_side_var,
                                                values=[T("auto_word"), "A", "B"], state="readonly", width=8)
        self.display_side_combo.grid(row=7, column=4, sticky="w", **pad)
        self.display_side_combo.bind("<<ComboboxSelected>>", lambda e: self.on_display_override_change())

        ttk.Separator(f, orient="horizontal").grid(row=8, column=0, columnspan=5, sticky="ew", pady=8)

        self.score_label = ttk.Label(f, text="", font=("", 16, "bold"))
        self.score_label.grid(row=9, column=0, columnspan=5, sticky="w", **pad)

        btn_row = ttk.Frame(f)
        btn_row.grid(row=10, column=0, columnspan=5, sticky="w", **pad)
        self.start_match_btn = ttk.Button(btn_row, text=T("start_match_button"), command=self.on_start_match)
        self.start_match_btn.pack(side="left", padx=(0, 8))
        self.match_ended_btn = ttk.Button(btn_row, text=T("match_ended_button"), command=self.on_match_ended)
        self.match_ended_btn.pack(side="left")
        self.match_ended_hint = ttk.Label(btn_row, text="", foreground="#cc8844")
        self.match_ended_hint.pack(side="left", padx=(10, 0))

        self.match_status_label = ttk.Label(f, text="")
        self.match_status_label.grid(row=11, column=0, columnspan=5, sticky="w", padx=8, pady=(0, 4))
        self._match_end_pending = False
        self._match_end_timer = None

        ttk.Separator(f, orient="horizontal").grid(row=12, column=0, columnspan=5, sticky="ew", pady=8)

        self.live_panel = ttk.LabelFrame(f, text=T("live_panel_title"))
        self.live_panel.grid(row=13, column=0, columnspan=5, sticky="nsew", padx=8, pady=8)

        for c in range(5):
            f.columnconfigure(c, weight=0)
        f.columnconfigure(1, weight=1)
        f.rowconfigure(13, weight=1)

        self.build_live_panel()
        self.refresh_score_display()
        self.refresh_banners()

    def update_display_set_values(self):
        bo = STATE["bo_format"]
        values = [T("auto_word")] + [str(i + 1) for i in range(bo)]
        self.display_set_combo["values"] = values
        if self.display_set_var.get() not in values:
            self.display_set_var.set(T("auto_word"))

    def on_display_override_change(self):
        sv = self.display_set_var.get()
        STATE["display_override"]["set"] = None if sv == T("auto_word") else int(sv) - 1
        side = self.display_side_var.get()
        STATE["display_override"]["side"] = None if side == T("auto_word") else SIDE_FROM_LABEL.get(side)
        self.refresh_score_display()
        self.build_live_panel()
        self.schedule_push()

    def on_bo_change(self):
        val = self.bo_var.get()
        if val == -1:
            self.bo_custom_spin.configure(state="normal")
            self.apply_bo(self.bo_custom_var.get())
        else:
            self.bo_custom_spin.configure(state="disabled")
            self.apply_bo(val)

    def on_bo_custom_change(self):
        if self.bo_var.get() == -1:
            self.apply_bo(self.bo_custom_var.get())

    def apply_bo(self, new_bo):
        try:
            new_bo = max(1, min(15, int(new_bo)))
        except Exception:
            return
        STATE["bo_format"] = new_bo
        STATE["sets"] = make_sets(new_bo, STATE["sets"])
        self.build_sets_tab()
        self.update_display_set_values()
        self.refresh_score_display()
        self.refresh_banners()
        self.build_live_panel()
        self.schedule_push()

    def refresh_banners(self):
        d = derive(STATE)
        self.banner_no_sets.configure(text="" if d["sets_configured"] else T("banner_no_sets"),
                                       foreground="#e0883a")
        self.banner_no_teams.configure(text="" if d["teams_configured"] else T("banner_no_teams"),
                                        foreground="#8a93a6")
        self.refresh_match_status()

    def refresh_score_display(self):
        d = derive(STATE)
        a_name = STATE["teams"]["a"]["name"]
        b_name = STATE["teams"]["b"]["name"]
        bo = STATE["bo_format"]
        self.score_label.configure(text=T("score_template", a=a_name, b=b_name,
                                            sa=d["score_a"], sb=d["score_b"],
                                            cur=d["current_set"], bo=bo))
        self.refresh_match_status()

    def refresh_match_status(self):
        d = derive(STATE)
        if STATE["match_started"]:
            self.start_match_btn.configure(state="disabled")
            self.match_status_label.configure(text=T("match_started_status"), foreground="#4caf50")
        else:
            self.start_match_btn.configure(state="normal" if d["sets_configured"] else "disabled")
            self.match_status_label.configure(text=T("match_not_started_status"), foreground="#999999")
        available = d["match_ended_available"]
        self.match_ended_btn.configure(state="normal" if available else "disabled")

    def on_start_match(self):
        STATE["match_started"] = True
        self.refresh_banners()
        self.refresh_score_display()
        self.refresh_match_status()
        self.build_live_panel()
        self.schedule_push()

    def _cancel_match_end_pending(self):
        self._match_end_pending = False
        # Инкрементируем blink_id — все pending after() с другим id проигнорируются
        self._blink_id = getattr(self, "_blink_id", 0) + 1
        if self._match_end_timer is not None:
            try:
                self.root.after_cancel(self._match_end_timer)
            except Exception:
                pass
            self._match_end_timer = None
        self.match_ended_hint.configure(text="")

    def _blink_hint(self, text, blinks=6, on=True, blink_id=None):
        """Мигает текстом hint заданное число раз, затем оставляет его видимым."""
        # Если blink_id устарел — мигание отменено
        if blink_id is not None and blink_id != getattr(self, "_blink_id", 0):
            return
        if blinks <= 0:
            self.match_ended_hint.configure(text=text)
            return
        self.match_ended_hint.configure(text=text if on else "")
        bid = getattr(self, "_blink_id", 0)
        self.root.after(220, lambda: self._blink_hint(text, blinks - 1, not on, bid))

    def on_match_ended(self):
        if not getattr(self, "_match_end_pending", False):
            # Первый клик — показываем подсказку
            self._match_end_pending = True
            self._blink_id = getattr(self, "_blink_id", 0) + 1
            self._blink_hint(T("match_ended_confirm"), blink_id=self._blink_id)
            self._match_end_timer = self.root.after(5000, self._cancel_match_end_pending)
        else:
            # Второй клик — подтверждение, сбрасываем матч
            self._match_end_pending = False
            self._blink_id = getattr(self, "_blink_id", 0) + 1
            if self._match_end_timer is not None:
                try:
                    self.root.after_cancel(self._match_end_timer)
                except Exception:
                    pass
                self._match_end_timer = None
            try:
                self.match_ended_hint.configure(text="")
            except Exception:
                pass

            try:
                # Сохраняем историю
                d = derive(STATE)
                if d["completed"] > 0:
                    history = load_history()
                    history.append(make_history_entry(STATE))
                    save_history(history)
                    if hasattr(self, "history_frame"):
                        self.build_history_tab()

                # Сбрасываем матч
                STATE["sets"] = make_sets(STATE["bo_format"])
                STATE["match_started"] = False
                STATE["display_override"] = {"set": None, "side": None}
                try:
                    self.display_side_var.set(T("auto_word"))
                except Exception:
                    pass
                self.build_sets_tab()
                self.update_display_set_values()
                self.refresh_score_display()
                self.refresh_banners()
                self.build_live_panel()
                self.schedule_push()
            except Exception as e:
                import traceback
                err = traceback.format_exc()
                print(f"[ERROR] on_match_ended: {err}")
                try:
                    from tkinter import messagebox
                    messagebox.showerror("Ошибка сброса матча", str(e))
                except Exception:
                    pass

    def on_show_all_killers_change(self):
        STATE["show_all_killers"] = self.show_all_killers_var.get()
        self.schedule_push()

    # ------------------------------------------------------------------
    # Live-панель текущего сета (ввод результатов)
    # ------------------------------------------------------------------

    def build_live_panel(self):
        panel = self.live_panel
        for child in panel.winfo_children():
            child.destroy()
        self.live_vars = {}

        if not STATE["sets"]:
            ttk.Label(panel, text=T("no_active_set")).pack(padx=8, pady=8)
            return

        d = derive(STATE)
        active_set = d["active_set"]
        if not (0 <= active_set < len(STATE["sets"])):
            ttk.Label(panel, text=T("no_active_set")).pack(padx=8, pady=8)
            return

        s = STATE["sets"][active_set]
        enabled = STATE["match_started"]
        active_side = d["active_side"]

        header = ttk.Frame(panel)
        header.pack(fill="x", padx=6, pady=4)
        killer_text = s["killer"] or "—"
        ttk.Label(header, text=f"{T('set_n', n=active_set + 1)}   ·   {T('killer_word')} {killer_text}",
                  font=("", 11, "bold")).pack(side="left")
        if s.get("replay"):
            ttk.Label(header, text="  " + T("replay_badge"), foreground="#e0883a",
                      font=("", 11, "bold")).pack(side="left")

        replay_var = tk.BooleanVar(value=s.get("replay", False))
        replay_chk = ttk.Checkbutton(header, text=T("replay_label"), variable=replay_var,
                                      command=lambda: self.on_replay_toggle(replay_var))
        replay_chk.pack(side="right")
        if not enabled:
            replay_chk.configure(state="disabled")

        body = ttk.Frame(panel)
        body.pack(fill="x", padx=6, pady=4)

        for col, side in enumerate(("a", "b")):
            sd = s[side]
            box = ttk.LabelFrame(body, text=STATE["teams"][side]["name"])
            box.grid(row=0, column=col, sticky="nsew", padx=4, pady=4)
            body.columnconfigure(col, weight=1)

            ttk.Label(box, text=f"{T('player_word')} {sd['player'] or '—'}").grid(
                row=0, column=0, columnspan=2, sticky="w", padx=4, pady=2)

            full_wipe_var = tk.BooleanVar(value=sd["full_wipe"])
            fw_chk = ttk.Checkbutton(box, text=T("full_wipe_label"), variable=full_wipe_var)
            fw_chk.grid(row=1, column=0, columnspan=2, sticky="w", padx=4, pady=2)

            ttk.Label(box, text=T("stages_label")).grid(row=2, column=0, sticky="w", padx=4, pady=2)
            stages_var = tk.IntVar(value=sd["stages"])
            stages_spin = ttk.Spinbox(box, from_=0, to=11, textvariable=stages_var, width=5)
            stages_spin.grid(row=2, column=1, sticky="w", padx=4, pady=2)

            ttk.Label(box, text=T("fresh_label")).grid(row=3, column=0, sticky="w", padx=4, pady=2)
            fresh_var = tk.IntVar(value=sd["fresh"])
            fresh_spin = ttk.Spinbox(box, from_=0, to=4, textvariable=fresh_var, width=5)
            fresh_spin.grid(row=3, column=1, sticky="w", padx=4, pady=2)

            ttk.Label(box, text=T("gens_label")).grid(row=4, column=0, sticky="w", padx=4, pady=2)
            gens_var = tk.IntVar(value=sd["gens"])
            gens_spin = ttk.Spinbox(box, from_=0, to=5, textvariable=gens_var, width=5)
            gens_spin.grid(row=4, column=1, sticky="w", padx=4, pady=2)

            entered_var = tk.BooleanVar(value=sd["entered"])
            entered_chk = ttk.Checkbutton(box, text=T("entered_label"), variable=entered_var)
            entered_chk.grid(row=5, column=0, columnspan=2, sticky="w", padx=4, pady=2)

            widget_state = "normal" if enabled else "disabled"
            # Поля результата редактируются только для активной стороны
            # (та, что сейчас "играет"); чекбокс "Результат внесён" доступен
            # для обеих сторон, чтобы можно было переключиться обратно.
            result_state = widget_state if (enabled and side == active_side) else "disabled"
            for w in (fw_chk, stages_spin, fresh_spin, gens_spin):
                w.configure(state=result_state)
            entered_chk.configure(state=widget_state)

            sv = {"full_wipe": full_wipe_var, "stages": stages_var, "stages_spin": stages_spin,
                  "fresh": fresh_var, "fresh_spin": fresh_spin, "gens": gens_var, "gens_spin": gens_spin,
                  "entered": entered_var}
            self.live_vars[side] = sv

            def apply_fw_state(sv=sv, active=(side == active_side)):
                if not enabled or not active:
                    return
                fw = sv["full_wipe"].get()
                sv["stages_spin"].configure(state="disabled" if fw else "normal")
                sv["fresh_spin"].configure(state="disabled" if fw else "normal")
                sv["gens_spin"].configure(state="normal" if fw else "disabled")

            apply_fw_state()

            def on_change(*_a, apply_fw_state=apply_fw_state):
                apply_fw_state()
                self.on_live_result_change()

            for v in (full_wipe_var, stages_var, fresh_var, gens_var):
                v.trace_add("write", on_change)

            entered_var.trace_add("write", lambda *_a: self.on_entered_toggle())

        footer = ttk.Frame(panel)
        footer.pack(fill="x", padx=6, pady=6)
        ttk.Label(footer, text=T("winner_label")).pack(side="left", padx=(0, 4))
        winner_val = s.get("winner")
        winner_text = T("winner_none") if winner_val not in ("a", "b") else SIDE_LABEL[winner_val]
        self.winner_var = tk.StringVar(value=winner_text)
        winner_combo = ttk.Combobox(footer, textvariable=self.winner_var,
                                     values=[T("winner_none"), "A", "B"],
                                     state="readonly" if enabled else "disabled", width=6)
        winner_combo.pack(side="left")
        winner_combo.bind("<<ComboboxSelected>>", lambda e: self.on_winner_change())

        # --- Кнопка Следующий сет ---
        d_local = derive(STATE)
        cur_set_idx = d_local["active_set"]
        bo = STATE["bo_format"]
        s_current = STATE["sets"][cur_set_idx]
        has_result = s_current["a"]["entered"] or s_current["b"]["entered"]
        has_winner = s_current.get("winner") in ("a", "b")
        is_last = cur_set_idx >= bo - 1
        can_next = enabled and has_result and has_winner and not is_last

        next_label = T("sets_finished_button") if is_last else T("next_set_button")
        self.next_set_btn = ttk.Button(footer, text=next_label, command=self.on_next_set,
                                        state="normal" if can_next else "disabled")
        self.next_set_btn.pack(side="left", padx=(16, 0))

    def on_live_result_change(self):
        d = derive(STATE)
        s = STATE["sets"][d["active_set"]]
        for side in ("a", "b"):
            sv = self.live_vars[side]
            sd = s[side]
            sd["full_wipe"] = sv["full_wipe"].get()
            sd["stages"] = max(0, min(11, safe_int(sv["stages"], sd["stages"])))
            sd["fresh"] = max(0, min(4, safe_int(sv["fresh"], sd["fresh"])))
            sd["gens"] = max(0, min(5, safe_int(sv["gens"], sd["gens"])))
        self.refresh_score_display()
        self.schedule_push()

    def on_entered_toggle(self):
        d = derive(STATE)
        s = STATE["sets"][d["active_set"]]
        for side in ("a", "b"):
            sd = s[side]
            sd["entered"] = self.live_vars[side]["entered"].get()
        self.refresh_score_display()
        self.build_live_panel()
        self.schedule_push()

    def on_replay_toggle(self, replay_var):
        d = derive(STATE)
        s = STATE["sets"][d["active_set"]]
        was_replay = s.get("replay", False)
        now_replay = replay_var.get()
        s["replay"] = now_replay
        if now_replay and not was_replay:
            for side in ("a", "b"):
                s[side]["full_wipe"] = False
                s[side]["stages"] = 0
                s[side]["fresh"] = 0
                s[side]["gens"] = 0
                s[side]["entered"] = False
            s["winner"] = None
        self.refresh_score_display()
        self.refresh_banners()
        self.build_live_panel()
        self.schedule_push()

    def on_winner_change(self):
        val = self.winner_var.get()
        winner = None if val == T("winner_none") else SIDE_FROM_LABEL.get(val)
        d = derive(STATE)
        s = STATE["sets"][d["active_set"]]
        s["winner"] = winner
        self.refresh_score_display()
        self.build_live_panel()
        self.schedule_push()

    def on_next_set(self):
        d = derive(STATE)
        cur = d["active_set"]
        bo = STATE["bo_format"]
        next_idx = cur + 1
        if next_idx >= bo:
            return
        # авто-следующий сет совпадает с тем, куда хочет перейти —
        # в этом случае снимаем override, иначе ставим явно
        auto_next = min(d["completed"], bo - 1)
        if auto_next == next_idx:
            STATE["display_override"]["set"] = None
        else:
            STATE["display_override"]["set"] = next_idx
        STATE["display_override"]["side"] = None
        self.display_set_var.set(T("auto_word") if STATE["display_override"]["set"] is None
                                  else str(next_idx + 1))
        self.display_side_var.set(T("auto_word"))
        self.refresh_score_display()
        self.build_live_panel()
        self.schedule_push()

    # ------------------------------------------------------------------
    # Сеты
    # ------------------------------------------------------------------

    def build_sets_tab(self):
        for child in self.sets_scroll.inner.winfo_children():
            child.destroy()
        self.set_vars = {}
        self.sets_scroll.inner.columnconfigure(0, weight=1)

        top = ttk.Frame(self.sets_scroll.inner)
        top.grid(row=0, column=0, sticky="ew", padx=6, pady=8)
        ttk.Label(top, text=T("first_picker_label")).pack(side="left", padx=(0, 4))
        if not hasattr(self, "first_picker_var"):
            self.first_picker_var = tk.StringVar(value="A")
        ttk.Combobox(top, textvariable=self.first_picker_var, values=["A", "B"],
                     state="readonly", width=4).pack(side="left", padx=(0, 12))
        ttk.Button(top, text=T("autofill_button"), command=self.on_autofill_picks).pack(side="left")

        for i in range(STATE["bo_format"]):
            self.build_set_frame(self.sets_scroll.inner, i, row=i + 1)

    def on_autofill_picks(self):
        turn = self.first_picker_var.get().lower()
        for s in STATE["sets"]:
            s["picked_by"] = turn
            s["first"] = turn
            turn = "b" if turn == "a" else "a"
        self.build_sets_tab()
        self.refresh_score_display()
        self.refresh_banners()
        self.build_live_panel()
        self.schedule_push()

    def build_set_frame(self, parent, index, row):
        s = STATE["sets"][index]
        outer = ttk.LabelFrame(parent, text=T("set_n", n=index + 1))
        outer.grid(row=row, column=0, sticky="ew", padx=6, pady=5)
        outer.columnconfigure(1, weight=1)
        outer.columnconfigure(3, weight=1)

        ttk.Label(outer, text=T("killer_word")).grid(row=0, column=0, sticky="w", padx=4, pady=4)
        killer_var = tk.StringVar(value=s["killer"])
        killer_combo = ttk.Combobox(outer, textvariable=killer_var, values=list(self.killer_map.keys()), width=24)
        killer_combo.grid(row=0, column=1, sticky="ew", padx=4, pady=4)
        setup_autocomplete(killer_combo, lambda: list(self.killer_map.keys()))

        ttk.Label(outer, text=T("picked_by_label")).grid(row=0, column=2, sticky="e", padx=4, pady=4)
        pb = s.get("picked_by")
        picked_var = tk.StringVar(value=T("skip_word") if pb not in ("a", "b") else SIDE_LABEL[pb])
        picked_combo = ttk.Combobox(outer, textvariable=picked_var, values=[T("skip_word"), "A", "B"],
                                     state="readonly", width=4)
        picked_combo.grid(row=0, column=3, sticky="w", padx=4, pady=4)

        ttk.Label(outer, text=T("first_label")).grid(row=1, column=0, sticky="w", padx=4, pady=4)
        first_var = tk.StringVar(value=SIDE_LABEL[s["first"]])
        first_combo = ttk.Combobox(outer, textvariable=first_var, values=["A", "B"], state="readonly", width=4)
        first_combo.grid(row=1, column=1, sticky="w", padx=4, pady=4)

        status_label = ttk.Label(outer, text="")
        status_label.grid(row=1, column=2, columnspan=2, sticky="w", padx=4, pady=4)

        vars_ = {
            "killer": killer_var, "killer_combo": killer_combo,
            "picked_by": picked_var, "first": first_var, "status_label": status_label,
        }

        for side, col in (("a", 0), ("b", 2)):
            sd = s[side]
            ttk.Label(outer, text=f"{T('player_word')} ({STATE['teams'][side]['name']})").grid(
                row=2, column=col, sticky="w", padx=4, pady=4)
            player_var = tk.StringVar(value=sd["player"])
            roster_names = [p["name"] for p in STATE["teams"][side]["roster"] if p["name"]]
            player_combo = ttk.Combobox(outer, textvariable=player_var, values=roster_names, width=16)
            player_combo.grid(row=2, column=col + 1, sticky="ew", padx=4, pady=4)
            setup_autocomplete(player_combo,
                                lambda s=side: [p["name"] for p in STATE["teams"][s]["roster"] if p["name"]])
            vars_[side] = {"player": player_var, "player_combo": player_combo}
            player_var.trace_add("write", lambda *a, i=index: self.on_set_change(i))

        for v in (killer_var, picked_var, first_var):
            v.trace_add("write", lambda *a, i=index: self.on_set_change(i))

        self.set_vars[index] = vars_
        self.update_set_status(index)

    def update_set_status(self, index):
        s = STATE["sets"][index]
        vars_ = self.set_vars[index]
        if s["killer"]:
            vars_["status_label"].configure(text="")
        else:
            vars_["status_label"].configure(text="⚠ " + T("killer_not_set"), foreground="#e0883a")

    def on_set_change(self, index):
        vars_ = self.set_vars[index]
        s = STATE["sets"][index]

        s["killer"] = vars_["killer"].get().strip()

        pb = vars_["picked_by"].get()
        s["picked_by"] = None if pb == T("skip_word") else SIDE_FROM_LABEL.get(pb)

        s["first"] = SIDE_FROM_LABEL.get(vars_["first"].get(), s["first"])

        for side in ("a", "b"):
            s[side]["player"] = vars_[side]["player"].get().strip()

        self.update_set_status(index)
        self.refresh_score_display()
        self.refresh_banners()
        self.build_live_panel()
        self.schedule_push()

    def refresh_set_player_combos(self):
        for side in ("a", "b"):
            names = [p["name"] for p in STATE["teams"][side]["roster"] if p["name"]]
            for vars_ in self.set_vars.values():
                vars_[side]["player_combo"]["values"] = names

    def refresh_killer_combos(self):
        values = list(self.killer_map.keys())
        for vars_ in self.set_vars.values():
            vars_["killer_combo"]["values"] = values

    # ------------------------------------------------------------------
    # Оформление: фон карточки, портрет, иконки
    # ------------------------------------------------------------------

    def build_appearance_tab(self):
        f = self.appearance_scroll.inner
        for child in f.winfo_children():
            child.destroy()
        mode = STATE.get("overlay_mode", "tournament")
        if mode == "winstreak":
            self._build_appearance_winstreak(f)
        elif mode == "scrims":
            self._build_appearance_scrims(f)
        else:
            self._build_appearance_tournament(f)

    def _build_presets_group(self, parent):
        """Группа пресетов оформления — в самом верху каждого режима."""
        pad = {"padx": 6, "pady": 4}
        grp = ttk.LabelFrame(parent, text=T("appearance_presets_group"))
        grp.grid(row=0, column=0, sticky="ew", padx=8, pady=(8, 4))
        grp.columnconfigure(1, weight=1)

        # Выпадающий список пресетов
        ttk.Label(grp, text=T("appearance_preset_select")).grid(row=0, column=0, sticky="w", **pad)
        self._presets_data = load_appearance_presets()
        self.preset_select_var = tk.StringVar()
        self.preset_combo = ttk.Combobox(grp, textvariable=self.preset_select_var,
                                          values=list(self._presets_data.keys()),
                                          state="readonly", width=22)
        self.preset_combo.grid(row=0, column=1, sticky="ew", **pad)
        ttk.Button(grp, text=T("appearance_preset_load"),
                   command=self.on_load_appearance_preset).grid(row=0, column=2, **pad)
        ttk.Button(grp, text=T("appearance_preset_delete"),
                   command=self.on_delete_appearance_preset).grid(row=0, column=3, **pad)

        # Сохранение нового пресета
        ttk.Label(grp, text=T("appearance_preset_name")).grid(row=1, column=0, sticky="w", **pad)
        self.preset_name_var = tk.StringVar()
        ttk.Entry(grp, textvariable=self.preset_name_var, width=22).grid(row=1, column=1, sticky="ew", **pad)
        ttk.Button(grp, text=T("appearance_preset_save"),
                   command=self.on_save_appearance_preset).grid(row=1, column=2, **pad)
        return grp

    def on_save_appearance_preset(self):
        name = self.preset_name_var.get().strip()
        if not name:
            messagebox.showwarning(T("appearance_presets_group"), T("appearance_preset_name_empty"))
            return
        self._presets_data = load_appearance_presets()
        self._presets_data[name] = extract_appearance(STATE)
        save_appearance_presets(self._presets_data)
        self.preset_combo.configure(values=list(self._presets_data.keys()))
        self.preset_select_var.set(name)
        self.preset_name_var.set("")

    def on_load_appearance_preset(self):
        name = self.preset_select_var.get()
        if not name or name not in self._presets_data:
            return
        apply_appearance(STATE, self._presets_data[name])
        self.build_appearance_tab()
        self.schedule_push()

    def on_delete_appearance_preset(self):
        name = self.preset_select_var.get()
        if not name or name not in self._presets_data:
            return
        if not messagebox.askyesno(T("appearance_presets_group"),
                                    T("appearance_preset_confirm_delete").format(name=name)):
            return
        del self._presets_data[name]
        save_appearance_presets(self._presets_data)
        self.preset_combo.configure(values=list(self._presets_data.keys()))
        self.preset_select_var.set("")

    def _build_bg_group(self, parent, row, show_gradient=True):
        """Общий блок 'Фон карточки' с градиентом — используется во всех трёх режимах."""
        pad = {"padx": 8, "pady": 5}
        bg = STATE["background"]
        grad = STATE.get("background_gradient", {})

        grp = ttk.LabelFrame(parent, text=T("bg_group"))
        grp.grid(row=row, column=0, sticky="ew", padx=8, pady=8)
        grp.columnconfigure(1, weight=1)

        # Цвет
        ttk.Label(grp, text=T("bg_color_label")).grid(row=0, column=0, sticky="w", **pad)
        self.bg_color_btn = tk.Button(grp, text="        ", bg=bg["color"], relief="raised",
                                       command=self.pick_bg_color)
        self.bg_color_btn.grid(row=0, column=1, sticky="w", **pad)

        # Прозрачность фона
        ttk.Label(grp, text=T("bg_opacity_label")).grid(row=1, column=0, sticky="w", **pad)
        self.bg_opacity_var = tk.DoubleVar(value=bg["opacity"] * 100)
        self.bg_opacity_scale = tk.Scale(grp, from_=0, to=100, orient="horizontal",
                  variable=self.bg_opacity_var, showvalue=False, command=lambda v: self.on_bg_opacity_change())
        self.bg_opacity_scale.grid(row=1, column=1, sticky="ew", **pad)
        self.bg_opacity_value_label = ttk.Label(grp, text=f"{int(bg['opacity'] * 100)}%")
        self.bg_opacity_value_label.grid(row=1, column=2, sticky="w", **pad)

        # Изображение
        ttk.Label(grp, text=T("bg_image_label")).grid(row=2, column=0, sticky="w", **pad)
        self.bg_image_label = ttk.Label(grp, text=bg["image"] or T("bg_image_none"))
        self.bg_image_label.grid(row=2, column=1, sticky="w", **pad)
        bg_btns = ttk.Frame(grp)
        bg_btns.grid(row=3, column=1, sticky="w", **pad)
        ttk.Button(bg_btns, text=T("bg_upload_button"), command=self.upload_bg_image).pack(side="left", padx=(0, 6))
        ttk.Button(bg_btns, text=T("bg_clear_button"), command=self.clear_bg_image).pack(side="left")
        ttk.Label(grp, text=T("bg_image_hint"), foreground="#8a93a6").grid(
            row=4, column=0, columnspan=3, sticky="w", padx=8, pady=(0, 2))

        # Прозрачность изображения — только если загружено
        self._build_image_opacity_row(grp, row=5, pad=pad, bg=bg)

        if not show_gradient:
            return grp

        # Градиент — в той же группе (row=7/8 чтобы не перекрывать чекбокс на row=6)
        ttk.Separator(grp, orient="horizontal").grid(row=7, column=0, columnspan=3, sticky="ew", pady=4)
        self.grad_enabled_var = tk.BooleanVar(value=grad.get("enabled", False))
        ttk.Checkbutton(grp, text=T("bg_gradient_enabled"), variable=self.grad_enabled_var,
                        command=self.on_gradient_change).grid(row=8, column=0, columnspan=3, sticky="w", padx=8, pady=2)

        self.grad_type_var = tk.StringVar(value=grad.get("type", "color"))
        ttk.Radiobutton(grp, text=T("bg_gradient_type_color"), variable=self.grad_type_var,
                        value="color", command=self.on_gradient_change).grid(row=9, column=0, sticky="w", padx=(8,4), pady=2)
        ttk.Radiobutton(grp, text=T("bg_gradient_type_transparent"), variable=self.grad_type_var,
                        value="transparent", command=self.on_gradient_change).grid(row=9, column=1, sticky="w", pady=2)

        ttk.Label(grp, text=T("bg_gradient_color2_label")).grid(row=10, column=0, sticky="w", **pad)
        self.grad_color2_btn = tk.Button(grp, text="        ", bg=grad.get("color2", "#000000"),
                                          relief="raised", command=self.pick_gradient_color2)
        self.grad_color2_btn.grid(row=10, column=1, sticky="w", **pad)

        self._grad_dir_options = [
            ("to bottom", "bg_gradient_to_bottom"), ("to top", "bg_gradient_to_top"),
            ("to right", "bg_gradient_to_right"), ("to left", "bg_gradient_to_left"),
        ]
        ttk.Label(grp, text=T("bg_gradient_direction_label")).grid(row=11, column=0, sticky="w", **pad)
        self.grad_dir_var = tk.StringVar(value=grad.get("direction", "to bottom"))
        dir_combo = ttk.Combobox(grp, textvariable=self.grad_dir_var,
                                  values=[T(k) for _, k in self._grad_dir_options], state="readonly", width=18)
        dir_combo.grid(row=11, column=1, sticky="w", **pad)
        dir_combo.bind("<<ComboboxSelected>>", lambda e: self.on_gradient_change())
        return grp

    def _build_image_opacity_row(self, parent, row, pad, bg):
        """Прозрачность изображения и чекбокс покрытия портрета — только если изображение загружено."""
        if bg.get("image"):
            ttk.Label(parent, text=T("bg_image_opacity_label")).grid(row=row, column=0, sticky="w", **pad)
            self.bg_image_opacity_var = tk.DoubleVar(value=bg.get("image_opacity", 0.7) * 100)
            self.bg_image_opacity_scale = tk.Scale(parent, from_=0, to=100, orient="horizontal",
                      variable=self.bg_image_opacity_var, showvalue=False,
                      command=lambda v: self.on_bg_image_opacity_change())
            self.bg_image_opacity_scale.grid(row=row, column=1, sticky="ew", **pad)
            self.bg_image_opacity_value_label = ttk.Label(parent, text=f"{int(bg.get('image_opacity', 0.7) * 100)}%")
            self.bg_image_opacity_value_label.grid(row=row, column=2, sticky="w", **pad)

        else:
            self.bg_image_opacity_var = tk.DoubleVar(value=bg.get("image_opacity", 0.7) * 100)
            self.bg_image_opacity_value_label = ttk.Label(parent, text="")

    def _build_portrait_group(self, parent, row):
        """Портрет и иконка убийцы — объединённая группа."""
        pad = {"padx": 8, "pady": 5}
        pdata = STATE["portrait"]
        istyle = STATE["icon_style"]

        grp = ttk.LabelFrame(parent, text=T("portrait_group"))
        grp.grid(row=row, column=0, sticky="ew", padx=8, pady=8)
        grp.columnconfigure(1, weight=1)

        # Сторона
        ttk.Label(grp, text=T("portrait_side_label")).grid(row=0, column=0, sticky="w", **pad)
        self.portrait_side_var = tk.StringVar(value=T("side_left") if pdata["side"] == "left" else T("side_right"))
        side_combo = ttk.Combobox(grp, textvariable=self.portrait_side_var,
                                   values=[T("side_left"), T("side_right")], state="readonly", width=12)
        side_combo.grid(row=0, column=1, sticky="w", **pad)
        side_combo.bind("<<ComboboxSelected>>", lambda e: self.on_portrait_change())

        # Отступ
        ttk.Label(grp, text=T("portrait_gap_label")).grid(row=1, column=0, sticky="w", **pad)
        self.portrait_gap_var = tk.IntVar(value=pdata["gap"])
        gap_spin = ttk.Spinbox(grp, from_=0, to=200, textvariable=self.portrait_gap_var, width=6,
                                command=self.on_portrait_change)
        gap_spin.grid(row=1, column=1, sticky="w", **pad)
        gap_spin.bind("<KeyRelease>", lambda e: self.on_portrait_change())

        # Масштаб портрета
        ttk.Label(grp, text=T("portrait_scale_label")).grid(row=2, column=0, sticky="w", **pad)
        self.portrait_scale_var = tk.DoubleVar(value=STATE.get("portrait_scale", 1.0) * 100)
        self.portrait_scale_scale = tk.Scale(grp, from_=100, to=150, orient="horizontal",
                  variable=self.portrait_scale_var, showvalue=False,
                  command=lambda v: self.on_portrait_scale_change())
        self.portrait_scale_scale.grid(row=2, column=1, sticky="ew", **pad)
        self.portrait_scale_value_label = ttk.Label(grp, text=f"{int(STATE.get('portrait_scale', 1.0) * 100)}%")
        self.portrait_scale_value_label.grid(row=2, column=2, sticky="w", **pad)

        ttk.Separator(grp, orient="horizontal").grid(row=3, column=0, columnspan=3, sticky="ew", pady=4)

        # Иконка: фон
        self.icon_bg_var = tk.BooleanVar(value=istyle["background"])
        ttk.Checkbutton(grp, text=T("icon_bg_toggle_label"), variable=self.icon_bg_var,
                        command=self.on_icon_style_change).grid(row=4, column=0, columnspan=2, sticky="w", **pad)
        ttk.Label(grp, text=T("icon_color_label")).grid(row=5, column=0, sticky="w", **pad)
        self.icon_color_btn = tk.Button(grp, text="        ", bg=istyle.get("color", "#000000"),
                                         relief="raised", command=self.pick_icon_color)
        self.icon_color_btn.grid(row=5, column=1, sticky="w", **pad)
        ttk.Label(grp, text=T("icon_bg_opacity_label")).grid(row=6, column=0, sticky="w", **pad)
        self.icon_bg_opacity_var = tk.DoubleVar(value=istyle["opacity"] * 100)
        self.icon_bg_opacity_scale = tk.Scale(grp, from_=0, to=100, orient="horizontal",
                  variable=self.icon_bg_opacity_var, showvalue=False, command=lambda v: self.on_icon_style_change())
        self.icon_bg_opacity_scale.grid(row=6, column=1, sticky="ew", **pad)
        self.icon_bg_opacity_value_label = ttk.Label(grp, text=f"{int(istyle['opacity'] * 100)}%")
        self.icon_bg_opacity_value_label.grid(row=6, column=2, sticky="w", **pad)

        # Фон иконки наследует фон карточки
        self.icon_inherit_bg_var = tk.BooleanVar(value=STATE.get("icon_inherit_card_bg", False))
        ttk.Checkbutton(grp, text=T("icon_inherit_bg_label"), variable=self.icon_inherit_bg_var,
                        command=self.on_icon_inherit_bg_change).grid(row=7, column=0, columnspan=2, sticky="w", **pad)
        return grp

    def _build_plate_overlay_group(self, parent, row):
        """Плашка под портретом убийцы — цвет, выравнивание, команда, сдвиг."""
        pad = {"padx": 8, "pady": 5}
        ov = STATE["portrait_overlay"]
        grp = ttk.LabelFrame(parent, text=T("overlay_group"))
        grp.grid(row=row, column=0, sticky="ew", padx=8, pady=8)
        grp.columnconfigure(1, weight=1)

        # Цвет и прозрачность
        ttk.Label(grp, text=T("overlay_color_label")).grid(row=0, column=0, sticky="w", **pad)
        self.overlay_color_btn = tk.Button(grp, text="        ", bg=ov["color"], relief="raised",
                                            command=self.pick_overlay_color)
        self.overlay_color_btn.grid(row=0, column=1, sticky="w", **pad)
        ttk.Label(grp, text=T("overlay_opacity_label")).grid(row=1, column=0, sticky="w", **pad)
        self.overlay_opacity_var = tk.DoubleVar(value=ov["opacity"] * 100)
        self.overlay_opacity_scale = tk.Scale(grp, from_=0, to=100, orient="horizontal",
                  variable=self.overlay_opacity_var, showvalue=False, command=lambda v: self.on_overlay_change())
        self.overlay_opacity_scale.grid(row=1, column=1, sticky="ew", **pad)
        self.overlay_opacity_value_label = ttk.Label(grp, text=f"{int(ov['opacity'] * 100)}%")
        self.overlay_opacity_value_label.grid(row=1, column=2, sticky="w", **pad)

        # Масштаб текста
        ttk.Label(grp, text=T("overlay_scale_label")).grid(row=2, column=0, sticky="w", **pad)
        self.overlay_scale_var = tk.DoubleVar(value=ov["text_scale"] * 100)
        self.overlay_scale_scale = tk.Scale(grp, from_=50, to=200, orient="horizontal",
                  variable=self.overlay_scale_var, showvalue=False, command=lambda v: self.on_overlay_change())
        self.overlay_scale_scale.grid(row=2, column=1, sticky="ew", **pad)
        self.overlay_scale_value_label = ttk.Label(grp, text=f"{int(ov['text_scale'] * 100)}%")
        self.overlay_scale_value_label.grid(row=2, column=2, sticky="w", **pad)

        # Команда (только в режиме турнир — show_team)
        self.overlay_show_team_var = tk.BooleanVar(value=ov.get("show_team", False))
        ttk.Checkbutton(grp, text=T("overlay_show_team_label"),
                        variable=self.overlay_show_team_var,
                        command=self.on_overlay_change).grid(row=4, column=0, columnspan=3, sticky="w", **pad)
        ttk.Label(grp, text=T("overlay_team_custom_label")).grid(row=5, column=0, sticky="w", **pad)
        self.overlay_team_custom_var = tk.StringVar(value=ov.get("team_custom", ""))
        ttk.Entry(grp, textvariable=self.overlay_team_custom_var, width=20).grid(row=5, column=1, sticky="ew", **pad)
        self.overlay_team_custom_var.trace_add("write", lambda *a: self.on_overlay_change())

        return grp

    def _build_bottom_plate_group(self, parent, row, mode):
        """Нижняя плашка: высота, ширина, скрытие — объединённая группа."""
        pad = {"padx": 8, "pady": 5}
        grp = ttk.LabelFrame(parent, text=T("bottom_plate_group"))
        grp.grid(row=row, column=0, sticky="ew", padx=8, pady=8)
        grp.columnconfigure(1, weight=1)

        # Высота
        ttk.Label(grp, text=T("rotation_height_label")).grid(row=0, column=0, sticky="w", **pad)
        self.rotation_height_var = tk.IntVar(value=STATE.get("rotation_height", 46))
        rh_spin = ttk.Spinbox(grp, from_=46, to=200, textvariable=self.rotation_height_var,
                               width=6, command=self.on_rotation_height_change)
        rh_spin.grid(row=0, column=1, sticky="w", **pad)
        rh_spin.bind("<KeyRelease>", lambda e: self.on_rotation_height_change())

        # Ширина
        ttk.Label(grp, text=T("rotation_plate_width_label")).grid(row=1, column=0, sticky="w", **pad)
        self.rotation_plate_width_var = tk.IntVar(value=STATE.get("rotation_plate_width", 100))
        rpw_scale = tk.Scale(grp, from_=30, to=100, orient="horizontal",
                              variable=self.rotation_plate_width_var, showvalue=False,
                              command=lambda v: self.on_rotation_plate_width_change())
        rpw_scale.grid(row=1, column=1, sticky="ew", **pad)
        self.rotation_plate_width_lbl = ttk.Label(grp, text=f"{STATE.get('rotation_plate_width', 100)}%")
        self.rotation_plate_width_lbl.grid(row=1, column=2, sticky="w", **pad)

        # Чекбоксы скрытия
        self.rotation_plate_hidden_var = tk.BooleanVar(value=STATE.get("rotation_plate_hidden", False))
        ttk.Checkbutton(grp, text=T("rotation_plate_hidden_label"),
                        variable=self.rotation_plate_hidden_var,
                        command=self.on_rotation_plate_hidden_change).grid(row=2, column=0, columnspan=3, sticky="w", **pad)
        self.rotation_plate_hidden_ws_var = tk.BooleanVar(value=STATE.get("rotation_plate_hidden_ws_only", False))
        ttk.Checkbutton(grp, text=T("rotation_plate_hidden_ws_label"),
                        variable=self.rotation_plate_hidden_ws_var,
                        command=self.on_rotation_plate_hidden_change).grid(row=3, column=0, columnspan=3, sticky="w", padx=8, pady=2)
        self.rotation_plate_hidden_scrims_var = tk.BooleanVar(value=STATE.get("rotation_plate_hidden_scrims_only", False))
        ttk.Checkbutton(grp, text=T("rotation_plate_hidden_scrims_label"),
                        variable=self.rotation_plate_hidden_scrims_var,
                        command=self.on_rotation_plate_hidden_change).grid(row=4, column=0, columnspan=3, sticky="w", padx=8, pady=(2, 6))
        return grp

    def _build_shadow_gap_group(self, parent, row):
        """Тень + score_gap."""
        pad = {"padx": 8, "pady": 5}
        shadow = STATE.get("card_shadow", {"enabled": True, "intensity": 35})
        grp = ttk.LabelFrame(parent, text=T("shadow_group"))
        grp.grid(row=row, column=0, sticky="ew", padx=8, pady=8)
        grp.columnconfigure(1, weight=1)
        self.shadow_enabled_var = tk.BooleanVar(value=shadow.get("enabled", True))
        ttk.Checkbutton(grp, text=T("shadow_enabled_label"), variable=self.shadow_enabled_var,
                        command=self.on_shadow_change).grid(row=0, column=0, columnspan=3, sticky="w", padx=6, pady=4)
        ttk.Label(grp, text=T("shadow_intensity_label")).grid(row=1, column=0, sticky="w", padx=6, pady=4)
        self.shadow_intensity_var = tk.DoubleVar(value=shadow.get("intensity", 35))
        self.shadow_intensity_scale = tk.Scale(grp, from_=0, to=100, orient="horizontal",
                  variable=self.shadow_intensity_var, showvalue=False, command=lambda v: self.on_shadow_change())
        self.shadow_intensity_scale.grid(row=1, column=1, sticky="ew", padx=6, pady=4)
        self.shadow_intensity_value_label = ttk.Label(grp, text=f"{int(shadow.get('intensity', 35))}%")
        self.shadow_intensity_value_label.grid(row=1, column=2, sticky="w", padx=4, pady=4)

        ttk.Label(grp, text=T("score_gap_label")).grid(row=2, column=0, sticky="w", padx=6, pady=4)
        self.score_gap_var = tk.IntVar(value=STATE.get("score_gap", 10))
        self.score_gap_scale = tk.Scale(grp, from_=0, to=200, orient="horizontal",
                  variable=self.score_gap_var, showvalue=False, command=lambda v: self.on_score_gap_change())
        self.score_gap_scale.grid(row=2, column=1, sticky="ew", padx=6, pady=4)
        self.score_gap_value_label = ttk.Label(grp, text=f"{STATE.get('score_gap', 10)}px")
        self.score_gap_value_label.grid(row=2, column=2, sticky="w", padx=4, pady=4)
        ttk.Button(grp, text=T("score_gap_reset"), command=self.on_score_gap_reset).grid(
            row=2, column=3, sticky="w", padx=(0, 6), pady=4)
        return grp

    def _build_appearance_winstreak(self, f):
        """Оформление Винстрик — компактная версия."""
        f.columnconfigure(0, weight=1)

        # 1. Фон + градиент
        self._build_presets_group(f)

        # 2. Фон + градиент
        self._build_bg_group(f, row=1)

        # 3. Портрет + иконка
        self._build_portrait_group(f, row=2)

        # 3. WR/PB стиль надписей + масштаб текста + шрифт — объединено
        pad = {"padx": 8, "pady": 5}
        ws_ts = STATE.get("ws_text_scale", {})
        lf_data = STATE.get("ws_label_font", {})

        grp_ws_text = ttk.LabelFrame(f, text=T("ws_text_scale_group"))
        grp_ws_text.grid(row=3, column=0, sticky="ew", padx=8, pady=8)
        grp_ws_text.columnconfigure(1, weight=1)

        # Масштаб текста: название + убийца + WR
        self.ws_ts_vars = {}
        for r, (key, lkey) in enumerate([("name", "ws_ts_name"), ("killer", "ws_ts_killer")]):
            ttk.Label(grp_ws_text, text=T(lkey)).grid(row=r, column=0, sticky="w", **pad)
            var = tk.DoubleVar(value=ws_ts.get(key, 1.0) * 100)
            sc = tk.Scale(grp_ws_text, from_=50, to=200, orient="horizontal", variable=var,
                          showvalue=False, command=lambda v, k=key: self.on_ws_ts_change(k))
            sc.grid(row=r, column=1, sticky="ew", **pad)
            lbl = ttk.Label(grp_ws_text, text=f"{int(ws_ts.get(key, 1.0) * 100)}%")
            lbl.grid(row=r, column=2, sticky="w", padx=4)
            self.ws_ts_vars[key] = {"var": var, "label": lbl, "scale": sc}

        ttk.Separator(grp_ws_text, orient="horizontal").grid(
            row=3, column=0, columnspan=3, sticky="ew", pady=6)

        # Стиль надписей WR/PB
        ttk.Label(grp_ws_text, text=T("ws_label_style_group")).grid(
            row=4, column=0, sticky="w", padx=6, pady=(4, 0))
        self.ws_label_style_var = tk.StringVar(value=STATE.get("ws_label_style", "short"))
        lbl_style_row = ttk.Frame(grp_ws_text)
        lbl_style_row.grid(row=5, column=0, columnspan=3, sticky="w", padx=6, pady=2)
        for val, key in [("short", "ws_label_short"), ("full", "ws_label_full"), ("lower", "ws_label_lower")]:
            ttk.Radiobutton(lbl_style_row, text=T(key), variable=self.ws_label_style_var, value=val,
                            command=self.on_ws_label_style_change).pack(side="left", padx=(0, 12))

        ttk.Separator(grp_ws_text, orient="horizontal").grid(
            row=6, column=0, columnspan=3, sticky="ew", pady=6)

        # Шрифт WR/PB: лейбл и значение
        ttk.Label(grp_ws_text, text=T("ws_label_font_group"), font=("", 9, "bold")).grid(
            row=7, column=0, columnspan=3, sticky="w", padx=6, pady=(2, 4))

        for sub_row, (size_var_name, bold_var_name, mono_var_name, size_key, bold_key, mono_key, size_str, dft_sz, dft_bold) in enumerate([
            ("ws_lf_label_size_var", "ws_lf_label_bold_var", "ws_lf_label_mono_var",
             "ws_lf_label_size", "ws_lf_label_bold", "ws_lf_label_mono", "ws_lf_label_size", 10, False),
            ("ws_lf_value_size_var", "ws_lf_value_bold_var", "ws_lf_value_mono_var",
             "ws_lf_value_size", "ws_lf_value_bold", "ws_lf_value_mono", "ws_lf_value_size", 13, True),
        ]):
            base_row = 8 + sub_row * 4
            lbl_text = T(size_str)
            ttk.Label(grp_ws_text, text=lbl_text).grid(row=base_row, column=0, sticky="w", padx=6, pady=3)
            size_var = tk.IntVar(value=lf_data.get(size_str.replace("ws_lf_","").replace("_size","_size"), dft_sz))
            setattr(self, size_var_name, size_var)
            ttk.Spinbox(grp_ws_text, from_=6, to=48 if "value" in size_var_name else 32,
                        textvariable=size_var, width=5,
                        command=self.on_ws_label_font_change).grid(row=base_row, column=1, sticky="w", padx=6, pady=3)
            size_var.trace_add("write", lambda *a: self.on_ws_label_font_change())
            bold_var = tk.BooleanVar(value=lf_data.get(bold_key, dft_bold))
            setattr(self, bold_var_name, bold_var)
            mono_var = tk.BooleanVar(value=lf_data.get(mono_key, False))
            setattr(self, mono_var_name, mono_var)
            flags_row = ttk.Frame(grp_ws_text)
            flags_row.grid(row=base_row+1, column=0, columnspan=3, sticky="w", padx=6, pady=2)
            ttk.Checkbutton(flags_row, text=T(bold_key), variable=bold_var,
                            command=self.on_ws_label_font_change).pack(side="left", padx=(0,12))
            ttk.Checkbutton(flags_row, text=T(mono_key), variable=mono_var,
                            command=self.on_ws_label_font_change).pack(side="left")

        # 4. WR/PB плашка стиль (рамка)
        ws_style = STATE.get("ws_style", {})
        grp_ws_style = ttk.LabelFrame(f, text=T("ws_wr_plate_group"))
        grp_ws_style.grid(row=4, column=0, sticky="ew", padx=8, pady=8)
        grp_ws_style.columnconfigure(1, weight=1)
        ttk.Label(grp_ws_style, text=T("ws_wr_border_color_label")).grid(row=0, column=0, sticky="w", **pad)
        self.ws_wr_border_color_btn = tk.Button(grp_ws_style, text="        ",
                                                 bg=ws_style.get("wr_border_color", "#ffffff"), relief="raised",
                                                 command=self.pick_ws_wr_border_color)
        self.ws_wr_border_color_btn.grid(row=0, column=1, sticky="w", **pad)
        ttk.Label(grp_ws_style, text=T("ws_wr_border_opacity_label")).grid(row=1, column=0, sticky="w", **pad)
        self.ws_wr_border_opacity_var = tk.DoubleVar(value=ws_style.get("wr_border_opacity", 0.18) * 100)
        tk.Scale(grp_ws_style, from_=0, to=100, orient="horizontal", variable=self.ws_wr_border_opacity_var,
                 showvalue=False, command=lambda v: self.on_ws_style_change()).grid(row=1, column=1, sticky="ew", **pad)
        ttk.Label(grp_ws_style, text=T("ws_wr_fill_color_label")).grid(row=2, column=0, sticky="w", **pad)
        self.ws_wr_fill_color_btn = tk.Button(grp_ws_style, text="        ",
                                               bg=ws_style.get("wr_fill_color", "#ffffff"), relief="raised",
                                               command=self.pick_ws_wr_fill_color)
        self.ws_wr_fill_color_btn.grid(row=2, column=1, sticky="w", **pad)
        ttk.Label(grp_ws_style, text=T("ws_wr_fill_opacity_label")).grid(row=3, column=0, sticky="w", **pad)
        self.ws_wr_fill_opacity_var = tk.DoubleVar(value=ws_style.get("wr_fill_opacity", 0.04) * 100)
        tk.Scale(grp_ws_style, from_=0, to=100, orient="horizontal", variable=self.ws_wr_fill_opacity_var,
                 showvalue=False, command=lambda v: self.on_ws_style_change()).grid(row=3, column=1, sticky="ew", **pad)

        # 5. Нижняя плашка
        self._build_bottom_plate_group(f, row=5, mode="winstreak")

        # 6. Тень + gap
        self._build_shadow_gap_group(f, row=6)


    def _build_appearance_scrims(self, f):
        """Оформление Скримы — компактная версия."""
        f.columnconfigure(0, weight=1)
        pad = {"padx": 8, "pady": 5}

        # 1. Фон + градиент
        self._build_presets_group(f)

        # 2. Фон + градиент
        self._build_bg_group(f, row=1)

        # 3. Портрет + иконка
        self._build_portrait_group(f, row=2)

        # 3. Плашка убийцы/игрока
        self._build_plate_overlay_group(f, row=3)

        # 4. Строка "против кого"
        ss = STATE.get("scrims_style", {})
        grp_opp = ttk.LabelFrame(f, text=T("scrims_opponent_border_label"))
        grp_opp.grid(row=4, column=0, sticky="ew", padx=8, pady=8)
        grp_opp.columnconfigure(1, weight=1)
        self.scrims_border_var = tk.BooleanVar(value=ss.get("opponent_border", False))
        ttk.Checkbutton(grp_opp, text=T("scrims_opponent_border_label"), variable=self.scrims_border_var,
                        command=self.on_scrims_style_change).grid(row=0, column=0, columnspan=3, sticky="w", **pad)
        ttk.Label(grp_opp, text=T("scrims_border_color_label")).grid(row=1, column=0, sticky="w", **pad)
        self.scrims_border_color_btn = tk.Button(grp_opp, text="        ",
                                                  bg=ss.get("opponent_border_color", "#ffffff"), relief="raised",
                                                  command=self.pick_scrims_border_color)
        self.scrims_border_color_btn.grid(row=1, column=1, sticky="w", **pad)
        ttk.Label(grp_opp, text=T("scrims_border_opacity_label")).grid(row=2, column=0, sticky="w", **pad)
        self.scrims_border_opacity_var = tk.DoubleVar(value=ss.get("opponent_border_opacity", 0.18) * 100)
        self.scrims_border_opacity_scale = tk.Scale(grp_opp, from_=0, to=100, orient="horizontal",
                  variable=self.scrims_border_opacity_var, showvalue=False,
                  command=lambda v: self.on_scrims_style_change())
        self.scrims_border_opacity_scale.grid(row=2, column=1, sticky="ew", **pad)
        self.scrims_border_opacity_lbl = ttk.Label(grp_opp, text=f"{int(ss.get('opponent_border_opacity', 0.18)*100)}%")
        self.scrims_border_opacity_lbl.grid(row=2, column=2, sticky="w", **pad)
        ttk.Label(grp_opp, text=T("scrims_fill_color_label")).grid(row=3, column=0, sticky="w", **pad)
        self.scrims_fill_color_btn = tk.Button(grp_opp, text="        ",
                                                bg=ss.get("opponent_fill_color", "#ffffff"), relief="raised",
                                                command=self.pick_scrims_fill_color)
        self.scrims_fill_color_btn.grid(row=3, column=1, sticky="w", **pad)
        ttk.Label(grp_opp, text=T("scrims_fill_opacity_label")).grid(row=4, column=0, sticky="w", **pad)
        self.scrims_fill_opacity_var = tk.DoubleVar(value=ss.get("opponent_fill_opacity", 0.04) * 100)
        self.scrims_fill_opacity_scale = tk.Scale(grp_opp, from_=0, to=100, orient="horizontal",
                  variable=self.scrims_fill_opacity_var, showvalue=False,
                  command=lambda v: self.on_scrims_style_change())
        self.scrims_fill_opacity_scale.grid(row=4, column=1, sticky="ew", **pad)
        self.scrims_fill_opacity_lbl = ttk.Label(grp_opp, text=f"{int(ss.get('opponent_fill_opacity', 0.04)*100)}%")
        self.scrims_fill_opacity_lbl.grid(row=4, column=2, sticky="w", **pad)

        # 5. Масштаб текста скримов
        grp_ts = ttk.LabelFrame(f, text=T("scrims_text_scale_group"))
        grp_ts.grid(row=5, column=0, sticky="ew", padx=8, pady=8)
        grp_ts.columnconfigure(1, weight=1)
        sc_ts = STATE.get("scrims_text_scale", {})
        self.scrims_ts_vars = {}
        for r, (key, lkey) in enumerate([("format","scrims_ts_format"),("balance","scrims_ts_balance"),("opponent","scrims_ts_opponent")]):
            ttk.Label(grp_ts, text=T(lkey)).grid(row=r, column=0, sticky="w", **pad)
            var = tk.DoubleVar(value=sc_ts.get(key, 1.0) * 100)
            sc = tk.Scale(grp_ts, from_=50, to=200, orient="horizontal", variable=var,
                          showvalue=False, command=lambda v, k=key: self.on_scrims_ts_change(k))
            sc.grid(row=r, column=1, sticky="ew", **pad)
            lbl = ttk.Label(grp_ts, text=f"{int(sc_ts.get(key, 1.0) * 100)}%")
            lbl.grid(row=r, column=2, sticky="w", padx=4)
            self.scrims_ts_vars[key] = {"var": var, "label": lbl, "scale": sc}

        # 6. Тень + gap
        self._build_shadow_gap_group(f, row=6)

        # 7. Нижняя плашка
        self._build_bottom_plate_group(f, row=7, mode="scrims")


    def _build_appearance_tournament(self, f):
        """Оформление Турнир — компактная версия."""
        f.columnconfigure(0, weight=1)
        pad = {"padx": 8, "pady": 5}

        # 1. Фон + градиент
        self._build_presets_group(f)

        # 2. Фон + градиент
        self._build_bg_group(f, row=1)

        # 3. Портрет + иконка
        self._build_portrait_group(f, row=2)

        # 3. Плашка убийцы/игрока
        self._build_plate_overlay_group(f, row=3)

        # 4. Wincon
        wcs = STATE.get("wincon_style", {})
        grp_wc = ttk.LabelFrame(f, text=T("wincon_group"))
        grp_wc.grid(row=4, column=0, sticky="ew", padx=8, pady=8)
        grp_wc.columnconfigure(1, weight=1)
        self.wincon_diamond_use_team_color_var = tk.BooleanVar(value=wcs.get("diamond_use_team_color", True))
        ttk.Checkbutton(grp_wc, text=T("wincon_diamond_team_color_label"),
                        variable=self.wincon_diamond_use_team_color_var,
                        command=self.on_wincon_style_change).grid(row=0, column=0, columnspan=3, sticky="w", **pad)
        self.wincon_diamond_visible_var = tk.BooleanVar(value=wcs.get("diamond_visible", True))
        ttk.Checkbutton(grp_wc, text=T("wincon_diamond_visible_label"),
                        variable=self.wincon_diamond_visible_var,
                        command=self.on_wincon_style_change).grid(row=1, column=0, columnspan=3, sticky="w", **pad)
        ttk.Label(grp_wc, text=T("wincon_diamond_color_label")).grid(row=2, column=0, sticky="w", **pad)
        self.wincon_diamond_color_btn = tk.Button(grp_wc, text="        ",
                                                   bg=wcs.get("diamond_color", "#888888"), relief="raised",
                                                   command=self.pick_wincon_diamond_color)
        self.wincon_diamond_color_btn.grid(row=2, column=1, sticky="w", **pad)
        ttk.Label(grp_wc, text=T("wincon_border_color_label")).grid(row=3, column=0, sticky="w", **pad)
        self.wincon_border_color_btn = tk.Button(grp_wc, text="        ",
                                                  bg=wcs.get("border_color", "#ffffff"), relief="raised",
                                                  command=self.pick_wincon_border_color)
        self.wincon_border_color_btn.grid(row=3, column=1, sticky="w", **pad)
        ttk.Label(grp_wc, text=T("wincon_border_opacity_label")).grid(row=4, column=0, sticky="w", **pad)
        self.wincon_border_opacity_var = tk.DoubleVar(value=wcs.get("border_opacity", 0.18) * 100)
        tk.Scale(grp_wc, from_=0, to=100, orient="horizontal", variable=self.wincon_border_opacity_var,
                 showvalue=False, command=lambda v: self.on_wincon_style_change()).grid(row=4, column=1, sticky="ew", **pad)
        ttk.Label(grp_wc, text=T("wincon_fill_color_label")).grid(row=5, column=0, sticky="w", **pad)
        self.wincon_fill_color_btn = tk.Button(grp_wc, text="        ",
                                                bg=wcs.get("fill_color", "#ffffff"), relief="raised",
                                                command=self.pick_wincon_fill_color)
        self.wincon_fill_color_btn.grid(row=5, column=1, sticky="w", **pad)
        ttk.Label(grp_wc, text=T("wincon_fill_opacity_label")).grid(row=6, column=0, sticky="w", **pad)
        self.wincon_fill_opacity_var = tk.DoubleVar(value=wcs.get("fill_opacity", 0.04) * 100)
        tk.Scale(grp_wc, from_=0, to=100, orient="horizontal", variable=self.wincon_fill_opacity_var,
                 showvalue=False, command=lambda v: self.on_wincon_style_change()).grid(row=6, column=1, sticky="ew", **pad)

        # 5. Масштаб текста
        grp_ts = ttk.LabelFrame(f, text=T("text_scale_group"))
        grp_ts.grid(row=5, column=0, sticky="ew", padx=8, pady=8)
        grp_ts.columnconfigure(1, weight=1)
        ts = STATE.get("text_scale", {})
        self.text_scale_vars = {}
        for r, (key, lkey) in enumerate([
            ("tournament", "ts_tournament_label"),
            ("format",     "ts_format_label"),
            ("teams",      "ts_teams_label"),
            ("wincon",     "ts_wincon_label"),
        ]):
            ttk.Label(grp_ts, text=T(lkey)).grid(row=r, column=0, sticky="w", **pad)
            var = tk.DoubleVar(value=ts.get(key, 1.0) * 100)
            sc = tk.Scale(grp_ts, from_=50, to=200, orient="horizontal", variable=var,
                          showvalue=False, command=lambda v, k=key: self.on_text_scale_change(k))
            sc.grid(row=r, column=1, sticky="ew", **pad)
            lbl = ttk.Label(grp_ts, text=f"{int(ts.get(key, 1.0) * 100)}%")
            lbl.grid(row=r, column=2, sticky="w", padx=4)
            self.text_scale_vars[key] = {"var": var, "label": lbl}

        # Регистр
        ttk.Label(grp_ts, text=T("label_case_label")).grid(row=4, column=0, sticky="w", **pad)
        self.label_case_var = tk.StringVar(value=STATE.get("label_case", "title"))
        lc_frame = ttk.Frame(grp_ts)
        lc_frame.grid(row=4, column=1, columnspan=2, sticky="w", **pad)
        for c_val, c_key in [("title", "label_case_title"), ("upper", "label_case_upper"), ("lower", "label_case_lower")]:
            ttk.Radiobutton(lc_frame, text=T(c_key), variable=self.label_case_var, value=c_val,
                            command=self.on_label_case_change).pack(side="left", padx=(0, 10))

        # 6. Тень + gap
        self._build_shadow_gap_group(f, row=6)

        # 7. Нижняя плашка
        self._build_bottom_plate_group(f, row=7, mode="tournament")


    def pick_bg_color(self):
        color = colorchooser.askcolor(color=STATE["background"]["color"], title=T("bg_color_label"))[1]
        if color:
            STATE["background"]["color"] = color
            self.bg_color_btn.configure(bg=color)
            self.schedule_push()

    def on_bg_opacity_change(self):
        val = self.bg_opacity_var.get()
        STATE["background"]["opacity"] = round(val / 100, 2)
        self.bg_opacity_value_label.configure(text=f"{int(val)}%")
        self.schedule_push()

    def upload_bg_image(self):
        path = filedialog.askopenfilename(
            title=T("bg_upload_button"),
            filetypes=[("Images", "*.png *.jpg *.jpeg *.gif *.webp"), ("All files", "*.*")],
        )
        if not path:
            return
        fname = os.path.basename(path)
        try:
            shutil.copy(path, os.path.join(BG_DIR, fname))
        except Exception as e:
            messagebox.showerror("Error", str(e))
            return
        STATE["background"]["image"] = fname
        # Пересоздаём вкладку оформления чтобы появился ползунок прозрачности
        self.build_appearance_tab()
        self.schedule_push()

    def clear_bg_image(self):
        STATE["background"]["image"] = ""
        # Пересоздаём вкладку оформления чтобы скрыть ползунок прозрачности
        self.build_appearance_tab()
        self.schedule_push()

    def on_render_scale_change(self):
        STATE["render_scale"] = self.render_scale_var.get()
        self.schedule_push()

    def on_portrait_scale_change(self):
        try:
            STATE["portrait_scale"] = round(max(1.0, min(1.5, self.portrait_scale_var.get() / 100)), 2)
        except Exception:
            STATE["portrait_scale"] = 1.0
        self.portrait_scale_value_label.configure(text=f"{int(STATE['portrait_scale'] * 100)}%")
        self.schedule_push()

    def on_ws_label_font_change(self):
        lf = STATE.setdefault("ws_label_font", {})
        try:
            lf["label_size"] = max(6, min(32, int(self.ws_lf_label_size_var.get())))
        except Exception:
            lf["label_size"] = 10
        lf["label_bold"] = self.ws_lf_label_bold_var.get()
        lf["label_mono"] = self.ws_lf_label_mono_var.get()
        try:
            lf["value_size"] = max(6, min(48, int(self.ws_lf_value_size_var.get())))
        except Exception:
            lf["value_size"] = 13
        lf["value_bold"] = self.ws_lf_value_bold_var.get()
        lf["value_mono"] = self.ws_lf_value_mono_var.get()
        self.schedule_push()

    def on_portrait_change(self):
        STATE["portrait"]["side"] = "left" if self.portrait_side_var.get() == T("side_left") else "right"
        try:
            STATE["portrait"]["gap"] = max(0, min(200, int(self.portrait_gap_var.get())))
        except Exception:
            pass
        self.schedule_push()

    def on_bg_image_cover_portrait_change(self):
        try:
            val = self.bg_image_cover_portrait_var.get()
            STATE["bg_image_cover_portrait"] = val
            print(f"[DEBUG] bg_image_cover_portrait → {val}")
        except AttributeError as e:
            print(f"[DEBUG] bg_image_cover_portrait ERROR: {e}")
        self.schedule_push()

    def on_bg_image_opacity_change(self):
        val = self.bg_image_opacity_var.get()
        STATE["background"]["image_opacity"] = round(val / 100, 2)
        self.bg_image_opacity_value_label.configure(text=f"{int(val)}%")
        self.schedule_push()

    def pick_icon_color(self):
        color = colorchooser.askcolor(color=STATE["icon_style"].get("color", "#000000"),
                                       title=T("icon_color_label"))[1]
        if color:
            STATE["icon_style"]["color"] = color
            self.icon_color_btn.configure(bg=color)
            self.schedule_push()

    def on_icon_style_change(self):
        STATE["icon_style"]["background"] = self.icon_bg_var.get()
        val = self.icon_bg_opacity_var.get()
        STATE["icon_style"]["opacity"] = round(val / 100, 2)
        self.icon_bg_opacity_value_label.configure(text=f"{int(val)}%")
        self.schedule_push()

    def pick_overlay_color(self):
        color = colorchooser.askcolor(color=STATE["portrait_overlay"]["color"],
                                       title=T("overlay_color_label"))[1]
        if color:
            STATE["portrait_overlay"]["color"] = color
            self.overlay_color_btn.configure(bg=color)
            self.schedule_push()

    def on_overlay_change(self):
        ov = STATE["portrait_overlay"]
        try:
            op = self.overlay_opacity_var.get()
            ov["opacity"] = round(op / 100, 2)
            self.overlay_opacity_value_label.configure(text=f"{int(op)}%")
        except AttributeError:
            pass
        try:
            sc = self.overlay_scale_var.get()
            ov["text_scale"] = round(sc / 100, 2)
            self.overlay_scale_value_label.configure(text=f"{int(sc)}%")
        except AttributeError:
            pass
        try:
            align = self.overlay_align_var.get()
            ov["text_align"] = align
            print(f"[DEBUG] text_align → {align!r}")
        except AttributeError as e:
            print(f"[DEBUG] text_align ERROR: {e}")
        try:
            ov["show_team"] = self.overlay_show_team_var.get()
            ov["team_custom"] = self.overlay_team_custom_var.get().strip()
        except AttributeError:
            pass
        try:
            kb = self.overlay_killer_bottom_var.get()
            ov["killer_bottom"] = kb
            print(f"[DEBUG] killer_bottom → {kb}")
        except AttributeError as e:
            print(f"[DEBUG] killer_bottom ERROR: {e}")
        self.schedule_push()

    def pick_wincon_diamond_color(self):
        color = colorchooser.askcolor(color=STATE["wincon_style"]["diamond_color"],
                                       title=T("wincon_diamond_color_label"))[1]
        if color:
            STATE["wincon_style"]["diamond_color"] = color
            self.wincon_diamond_color_btn.configure(bg=color)
            self.schedule_push()

    def pick_wincon_border_color(self):
        color = colorchooser.askcolor(color=STATE["wincon_style"]["border_color"],
                                       title=T("wincon_border_color_label"))[1]
        if color:
            STATE["wincon_style"]["border_color"] = color
            self.wincon_border_color_btn.configure(bg=color)
            self.schedule_push()

    def on_wincon_style_change(self):
        wcs = STATE.setdefault("wincon_style", {})
        try:
            wcs["diamond_visible"] = self.wincon_diamond_visible_var.get()
        except AttributeError:
            pass
        try:
            use_team = self.wincon_diamond_use_team_color_var.get()
            wcs["diamond_use_team_color"] = use_team
            self.wincon_diamond_color_btn.configure(state="disabled" if use_team else "normal")
        except AttributeError:
            pass
        try:
            val = self.wincon_border_opacity_var.get()
            wcs["border_opacity"] = round(val / 100, 2)
        except AttributeError:
            pass
        try:
            fill_val = self.wincon_fill_opacity_var.get()
            wcs["fill_opacity"] = round(fill_val / 100, 2)
        except AttributeError:
            pass
        self.schedule_push()

    def pick_wincon_fill_color(self):
        color = colorchooser.askcolor(color=STATE["wincon_style"].get("fill_color", "#ffffff"),
                                       title=T("wincon_fill_color_label"))[1]
        if color:
            STATE["wincon_style"]["fill_color"] = color
            self.wincon_fill_color_btn.configure(bg=color)
            self.schedule_push()

    def on_scrims_style_change(self):
        ss = STATE.setdefault("scrims_style", {})
        ss["opponent_border"] = self.scrims_border_var.get()
        val = self.scrims_border_opacity_var.get()
        ss["opponent_border_opacity"] = round(val / 100, 2)
        self.scrims_border_opacity_lbl.configure(text=f"{int(val)}%")
        val2 = self.scrims_fill_opacity_var.get()
        ss["opponent_fill_opacity"] = round(val2 / 100, 2)
        self.scrims_fill_opacity_lbl.configure(text=f"{int(val2)}%")
        self.schedule_push()

    def pick_scrims_border_color(self):
        color = colorchooser.askcolor(color=STATE.get("scrims_style", {}).get("opponent_border_color", "#ffffff"),
                                       title=T("scrims_border_color_label"))[1]
        if color:
            STATE.setdefault("scrims_style", {})["opponent_border_color"] = color
            self.scrims_border_color_btn.configure(bg=color)
            self.schedule_push()

    def pick_scrims_fill_color(self):
        color = colorchooser.askcolor(color=STATE.get("scrims_style", {}).get("opponent_fill_color", "#ffffff"),
                                       title=T("scrims_fill_color_label"))[1]
        if color:
            STATE.setdefault("scrims_style", {})["opponent_fill_color"] = color
            self.scrims_fill_color_btn.configure(bg=color)
            self.schedule_push()

    def on_scrims_ts_change(self, key):
        var = self.scrims_ts_vars[key]["var"]
        val = var.get()
        STATE.setdefault("scrims_text_scale", {})[key] = round(val / 100, 2)
        self.scrims_ts_vars[key]["label"].configure(text=f"{int(val)}%")
        self.schedule_push()

    def on_ws_style_change(self):
        wc = STATE.setdefault("ws_style", {})
        try:
            val = self.ws_wr_border_opacity_var.get()
            wc["wr_border_opacity"] = round(val / 100, 2)
        except AttributeError:
            pass
        try:
            val2 = self.ws_wr_fill_opacity_var.get()
            wc["wr_fill_opacity"] = round(val2 / 100, 2)
        except AttributeError:
            pass
        self.schedule_push()

    def pick_ws_wr_border_color(self):
        color = colorchooser.askcolor(
            color=STATE.get("ws_style", {}).get("wr_border_color", "#ffffff"),
            title=T("ws_wr_border_color_label"))[1]
        if color:
            STATE.setdefault("ws_style", {})["wr_border_color"] = color
            try:
                self.ws_wr_border_color_btn.configure(bg=color)
            except AttributeError:
                pass
            self.schedule_push()

    def pick_ws_wr_fill_color(self):
        color = colorchooser.askcolor(
            color=STATE.get("ws_style", {}).get("wr_fill_color", "#ffffff"),
            title=T("ws_wr_fill_color_label"))[1]
        if color:
            STATE.setdefault("ws_style", {})["wr_fill_color"] = color
            try:
                self.ws_wr_fill_color_btn.configure(bg=color)
            except AttributeError:
                pass
            self.schedule_push()

    def on_ws_ts_change(self, key):
        var = self.ws_ts_vars[key]["var"]
        val = var.get()
        STATE.setdefault("ws_text_scale", {})[key] = round(val / 100, 2)
        self.ws_ts_vars[key]["label"].configure(text=f"{int(val)}%")
        self.schedule_push()

    def on_ws_label_style_change(self):
        STATE["ws_label_style"] = self.ws_label_style_var.get()
        self.schedule_push()

    def on_rotation_plate_hidden_change(self):
        STATE["rotation_plate_hidden"] = self.rotation_plate_hidden_var.get()
        STATE["rotation_plate_hidden_ws_only"] = self.rotation_plate_hidden_ws_var.get()
        STATE["rotation_plate_hidden_scrims_only"] = getattr(self, "rotation_plate_hidden_scrims_var",
                                                               tk.BooleanVar()).get()
        self.schedule_push()

    def on_shadow_change(self):
        enabled = self.shadow_enabled_var.get()
        intensity = int(self.shadow_intensity_var.get())
        STATE["card_shadow"] = {"enabled": enabled, "intensity": intensity}
        self.shadow_intensity_value_label.configure(text=f"{intensity}%")
        self.schedule_push()

    def on_score_gap_change(self):
        try:
            gap = max(0, min(200, int(self.score_gap_var.get())))
        except Exception:
            gap = 10
        STATE["score_gap"] = gap
        self.score_gap_value_label.configure(text=f"{gap}px")
        self.schedule_push()

    def on_score_gap_reset(self):
        STATE["score_gap"] = 10
        self.score_gap_var.set(10)
        self.score_gap_value_label.configure(text="10px")
        self.schedule_push()

    def on_label_case_change(self):
        STATE["label_case"] = self.label_case_var.get()
        self.schedule_push()

    def on_text_scale_change(self, key):
        try:
            var = self.text_scale_vars[key]["var"]
        except (AttributeError, KeyError):
            try:
                var = self.ts_vars[key]["var"]
            except (AttributeError, KeyError):
                return
        val = var.get()
        STATE.setdefault("text_scale", {})[key] = round(val / 100, 2)
        try:
            self.text_scale_vars[key]["label"].configure(text=f"{int(val)}%")
        except (AttributeError, KeyError):
            try:
                self.ts_vars[key]["label"].configure(text=f"{int(val)}%")
            except Exception:
                pass
        self.schedule_push()

    def on_rotation_height_change(self):
        try:
            h = max(46, min(200, int(self.rotation_height_var.get())))
        except Exception:
            h = 46
        STATE["rotation_height"] = h
        self.schedule_push()

    def on_icon_inherit_bg_change(self):
        STATE["icon_inherit_card_bg"] = self.icon_inherit_bg_var.get()
        self.schedule_push()



    # ------------------------------------------------------------------
    # Иконки убийц: папка + список сопоставлений
    # ------------------------------------------------------------------

    def build_icons_tab(self):
        f = self.icons_frame
        f.columnconfigure(0, weight=1)
        f.rowconfigure(2, weight=1)

        group = ttk.LabelFrame(f, text=T("icons_folder_group"))
        group.grid(row=0, column=0, sticky="ew", padx=8, pady=8)
        group.columnconfigure(0, weight=1)

        self.icons_path_label = ttk.Label(group, text="", foreground="#8a93a6")
        self.icons_path_label.grid(row=0, column=0, sticky="w", padx=6, pady=6)

        btns = ttk.Frame(group)
        btns.grid(row=1, column=0, sticky="w", padx=6, pady=(0, 4))
        ttk.Button(btns, text=T("icons_folder_browse"), command=self.on_browse_icons_folder).pack(side="left", padx=(0, 6))
        ttk.Button(btns, text=T("icons_folder_reset"), command=self.on_reset_icons_folder).pack(side="left", padx=(0, 6))
        ttk.Button(btns, text=T("icons_refresh_button"), command=self.on_refresh_icons).pack(side="left")

        ttk.Label(group, text=T("icons_folder_hint"), foreground="#8a93a6",
                  wraplength=420, justify="left").grid(row=2, column=0, sticky="w", padx=6, pady=(0, 8))

        self.icons_count_label = ttk.Label(f, text="")
        self.icons_count_label.grid(row=1, column=0, sticky="w", padx=8, pady=(8, 0))

        list_frame = ttk.LabelFrame(f, text=T("icons_list_title"))
        list_frame.grid(row=2, column=0, sticky="nsew", padx=8, pady=8)
        list_frame.columnconfigure(0, weight=1)
        list_frame.rowconfigure(0, weight=1)
        self.icons_list = tk.Listbox(list_frame, height=14, relief="flat", borderwidth=0)
        self.icons_list.grid(row=0, column=0, sticky="nsew", padx=4, pady=4)
        sb = ttk.Scrollbar(list_frame, orient="vertical", command=self.icons_list.yview)
        sb.grid(row=0, column=1, sticky="ns")
        self.icons_list.configure(yscrollcommand=sb.set)

        self.refresh_icons_tab_labels()

    def refresh_icons_tab_labels(self):
        self.killer_map = build_killer_map(active_icons_dir(STATE))
        self.icons_count_label.configure(text=T("icons_count", n=len(self.killer_map)))
        self.icons_list.delete(0, "end")
        for name, fname in self.killer_map.items():
            ru = KILLER_RU.get(name, "")
            label = name
            if ru:
                label += f"  ({ru})"
            label += f"   →   {fname}"
            self.icons_list.insert("end", label)
        custom = (STATE.get("icons_dir") or "").strip()
        self.icons_path_label.configure(text=custom if custom else T("icons_folder_builtin"))

    def on_browse_icons_folder(self):
        path = filedialog.askdirectory(title=T("icons_folder_browse"))
        if not path:
            return
        STATE["icons_dir"] = path
        self.refresh_icons_tab_labels()
        self.refresh_killer_combos()
        self.build_live_panel()
        self.schedule_push()

    def on_reset_icons_folder(self):
        STATE["icons_dir"] = ""
        self.refresh_icons_tab_labels()
        self.refresh_killer_combos()
        self.build_live_panel()
        self.schedule_push()

    def on_refresh_icons(self):
        self.refresh_icons_tab_labels()
        self.refresh_killer_combos()
        self.build_live_panel()

    # ------------------------------------------------------------------
    # Дополнительно: комментарии в нижней плашке
    # ------------------------------------------------------------------

    def build_extra_tab(self):
        f = self.extra_frame
        f.columnconfigure(0, weight=1)
        f.rowconfigure(1, weight=1)

        grp = ttk.LabelFrame(f, text=T("comments_group"))
        grp.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)
        grp.columnconfigure(0, weight=1)

        self.comments_container = ttk.Frame(grp)
        self.comments_container.grid(row=0, column=0, sticky="nsew", padx=6, pady=6)
        self.comments_container.columnconfigure(0, weight=1)

        ttk.Button(grp, text=T("add_comment_button"), command=self.add_comment).grid(
            row=1, column=0, sticky="w", padx=6, pady=(0, 6))

        self.comment_rows = []
        self.build_comment_rows()

    def build_comment_rows(self):
        container = self.comments_container
        for child in container.winfo_children():
            child.destroy()
        self.comment_rows = []

        for idx, c in enumerate(STATE["comments"]):
            row = ttk.Frame(container)
            row.grid(row=idx, column=0, sticky="ew", pady=2)
            row.columnconfigure(1, weight=1)

            # Строка 1: текст + время + удалить
            ttk.Label(row, text=T("comment_text_label")).grid(row=0, column=0, sticky="w", padx=(0, 4))
            text_var = tk.StringVar(value=c.get("text", ""))
            ttk.Entry(row, textvariable=text_var, width=40).grid(row=0, column=1, sticky="ew", padx=(0, 8))
            ttk.Label(row, text=T("comment_lifetime_label")).grid(row=0, column=2, sticky="e", padx=(0, 4))
            lifetime_var = tk.IntVar(value=c.get("lifetime", 5))
            ttk.Spinbox(row, from_=2, to=8, textvariable=lifetime_var, width=4,
                        command=lambda i=idx: self.on_comment_change(i)).grid(row=0, column=3, sticky="w")
            ttk.Button(row, text=T("remove_label"), width=3,
                       command=lambda i=idx: self.remove_comment(i)).grid(row=0, column=4, sticky="w", padx=(8, 0))

            # Строка 2: пояснение + чекбоксы режимов
            modes_frame = ttk.Frame(row)
            modes_frame.grid(row=1, column=0, columnspan=5, sticky="w", padx=(0, 4), pady=(2, 6))
            ttk.Label(modes_frame, text=T("comment_modes_label"),
                      foreground="#8a93a6").pack(side="left", padx=(0, 8))
            modes = c.get("modes", {"tournament": True, "winstreak": True, "scrims": True})
            mode_vars = {}
            for mode_key, mode_lbl in [
                ("tournament", T("overlay_tournament")),
                ("winstreak",  T("overlay_winstreak")),
                ("scrims",     T("overlay_scrims")),
            ]:
                var = tk.BooleanVar(value=modes.get(mode_key, True))
                ttk.Checkbutton(modes_frame, text=mode_lbl, variable=var,
                                command=lambda i=idx: self.on_comment_change(i)).pack(side="left", padx=(0, 12))
                mode_vars[mode_key] = var

            text_var.trace_add("write", lambda *a, i=idx: self.on_comment_change(i))
            lifetime_var.trace_add("write", lambda *a, i=idx: self.on_comment_change(i))

            self.comment_rows.append({
                "text_var": text_var,
                "lifetime_var": lifetime_var,
                "mode_vars": mode_vars,
            })

    def add_comment(self):
        STATE["comments"].append({
            "text": "",
            "lifetime": 5,
            "modes": {"tournament": True, "winstreak": True, "scrims": True},
        })
        self.build_comment_rows()
        self.schedule_push()

    def remove_comment(self, idx):
        if 0 <= idx < len(STATE["comments"]):
            del STATE["comments"][idx]
        self.build_comment_rows()
        self.schedule_push()

    def on_comment_change(self, idx):
        if idx >= len(self.comment_rows):
            return
        row = self.comment_rows[idx]
        text = row["text_var"].get()
        try:
            lifetime = max(2, min(8, int(row["lifetime_var"].get())))
        except Exception:
            lifetime = 5
        modes = {k: v.get() for k, v in row["mode_vars"].items()}
        STATE["comments"][idx] = {"text": text, "lifetime": lifetime, "modes": modes}
        self.schedule_push()

    # ------------------------------------------------------------------
    # Тема оформления панели (включая фикс hover для тёмной темы)
    # ------------------------------------------------------------------

    def apply_theme(self, name):
        STATE["_ui_theme"] = name
        t = THEMES.get(name, THEMES["dark"])
        s = self.style

        self.root.configure(bg=t["bg"])

        s.configure(".", background=t["bg"], foreground=t["fg"], fieldbackground=t["field_bg"])
        s.configure("TFrame", background=t["bg"])
        s.configure("TLabel", background=t["bg"], foreground=t["fg"])
        s.configure("TLabelframe", background=t["bg"], foreground=t["fg"])
        s.configure("TLabelframe.Label", background=t["bg"], foreground=t["fg"])
        s.configure("TNotebook", background=t["bg"])
        s.configure("TNotebook.Tab", background=t["field_bg"], foreground=t["fg"], padding=(10, 4))
        s.configure("TButton", background=t["field_bg"], foreground=t["fg"])
        s.configure("TCheckbutton", background=t["bg"], foreground=t["fg"])
        s.configure("TRadiobutton", background=t["bg"], foreground=t["fg"])
        s.configure("TEntry", fieldbackground=t["field_bg"], foreground=t["fg"], insertcolor=t["fg"])
        s.configure("TCombobox", fieldbackground=t["field_bg"], foreground=t["fg"],
                     background=t["field_bg"], arrowcolor=t["fg"])
        s.configure("TSpinbox", fieldbackground=t["field_bg"], foreground=t["fg"],
                     background=t["field_bg"], arrowcolor=t["fg"])
        s.configure("TScale", background=t["bg"], troughcolor=t["field_bg"])
        s.configure("TSeparator", background=t["select_bg"])
        s.configure("Vertical.TScrollbar", background=t["field_bg"], troughcolor=t["bg"], arrowcolor=t["fg"])
        s.configure("Horizontal.TScrollbar", background=t["field_bg"], troughcolor=t["bg"], arrowcolor=t["fg"])

        # --- Ключевой фикс: состояния hover/active/pressed/disabled должны
        # сохранять читаемый текст в тёмной теме (раньше при наведении
        # появлялась светлая подложка со светлым же текстом).
        s.map("TButton",
              background=[("active", t["select_bg"]), ("pressed", t["select_bg"]), ("disabled", t["bg"])],
              foreground=[("active", t["accent_fg"]), ("pressed", t["accent_fg"]), ("disabled", t["select_bg"])])

        s.map("TCheckbutton",
              background=[("active", t["bg"])],
              foreground=[("active", t["accent_fg"]), ("disabled", t["select_bg"])])

        s.map("TRadiobutton",
              background=[("active", t["bg"])],
              foreground=[("active", t["accent_fg"]), ("disabled", t["select_bg"])])

        s.map("TNotebook.Tab",
              background=[("selected", t["select_bg"]), ("active", t["select_bg"])],
              foreground=[("selected", t["accent_fg"]), ("active", t["accent_fg"])])

        s.map("TCombobox",
              fieldbackground=[("readonly", t["field_bg"]), ("active", t["field_bg"]),
                                ("focus", t["field_bg"]), ("disabled", t["bg"])],
              foreground=[("readonly", t["fg"]), ("active", t["fg"]),
                          ("focus", t["fg"]), ("disabled", t["select_bg"])],
              selectbackground=[("readonly", t["select_bg"]), ("focus", t["select_bg"])],
              selectforeground=[("readonly", t["accent_fg"]), ("focus", t["accent_fg"])],
              background=[("readonly", t["field_bg"]), ("active", t["select_bg"])],
              arrowcolor=[("active", t["accent_fg"]), ("disabled", t["select_bg"])])

        s.map("TSpinbox",
              fieldbackground=[("active", t["field_bg"]), ("focus", t["field_bg"]), ("disabled", t["bg"])],
              foreground=[("active", t["fg"]), ("focus", t["fg"]), ("disabled", t["select_bg"])],
              arrowcolor=[("active", t["accent_fg"]), ("disabled", t["select_bg"])])

        s.map("TEntry",
              fieldbackground=[("focus", t["field_bg"]), ("disabled", t["bg"])],
              foreground=[("focus", t["fg"]), ("disabled", t["select_bg"])])

        # Listbox / tk.Scale / Tk-кнопки (не ttk) — настраиваем напрямую
        base_scales = [getattr(self, "bg_opacity_scale", None), getattr(self, "icon_bg_opacity_scale", None),
                       getattr(self, "bg_image_opacity_scale", None), getattr(self, "overlay_opacity_scale", None),
                       getattr(self, "overlay_scale_scale", None), getattr(self, "wincon_border_opacity_scale", None),
                       getattr(self, "wincon_fill_opacity_scale", None),
                       getattr(self, "shadow_intensity_scale", None),
                       getattr(self, "score_gap_scale", None)]
        ts_scales = [v["scale"] for v in getattr(self, "ts_vars", {}).values() if v.get("scale")]
        for scale in base_scales + ts_scales:
            if scale is not None:
                try:
                    scale.configure(bg=t["bg"], fg=t["fg"], troughcolor=t["field_bg"],
                                     highlightthickness=0, activebackground=t["select_bg"])
                except Exception:
                    pass
        try:
            self.icons_list.configure(bg=t["field_bg"], fg=t["fg"],
                                       selectbackground=t["select_bg"], selectforeground=t["accent_fg"],
                                       highlightthickness=0)
        except Exception:
            pass

        for side in ("a", "b"):
            tv = self.team_vars.get(side)
            if tv:
                for row in tv["player_rows"]:
                    pass  # ttk-виджеты подхватят стиль автоматически


    def build_history_tab(self):
        f = self.history_frame
        for child in f.winfo_children():
            child.destroy()
        f.columnconfigure(0, weight=1)
        f.rowconfigure(1, weight=1)

        # Верхняя панель кнопок
        top = ttk.Frame(f)
        top.grid(row=0, column=0, sticky="ew", padx=8, pady=(8, 4))
        ttk.Button(top, text=T("history_clear_all"), command=self.on_history_clear_all).pack(side="right")

        history = load_history()
        if not history:
            ttk.Label(f, text=T("history_empty"), foreground="#8a93a6").grid(
                row=1, column=0, sticky="nsew", padx=8, pady=8)
            return

        scroll = ScrollableFrame(f)
        scroll.grid(row=1, column=0, sticky="nsew", padx=4, pady=4)
        scroll.inner.columnconfigure(0, weight=1)

        for idx, entry in enumerate(reversed(history)):
            real_idx = len(history) - 1 - idx
            self._build_history_entry(scroll.inner, entry, real_idx, idx)

    def _build_history_entry(self, parent, entry, real_idx, display_idx):
        sa = entry.get("score_a", 0)
        sb = entry.get("score_b", 0)
        dt = entry.get("match_time_custom") or entry.get("datetime_display", "")
        tournament = entry.get("tournament", "")
        a_name = entry.get("team_a", "A")
        b_name = entry.get("team_b", "B")

        card = ttk.LabelFrame(parent,
            text=f"{dt}  ·  {tournament or '—'}  ·  {a_name} {sa}:{sb} {b_name}")
        card.grid(row=display_idx, column=0, sticky="ew", padx=6, pady=4)
        card.columnconfigure(0, weight=1)

        # Редактируемое поле времени
        time_row = ttk.Frame(card)
        time_row.grid(row=0, column=0, sticky="ew", padx=6, pady=(4, 0))
        ttk.Label(time_row, text=T("history_match_time_label")).pack(side="left", padx=(0, 4))
        time_var = tk.StringVar(value=entry.get("match_time_custom") or dt)
        time_entry = ttk.Entry(time_row, textvariable=time_var, width=24)
        time_entry.pack(side="left")

        def on_time_change(*_, ri=real_idx, tv=time_var):
            h = load_history()
            if ri < len(h):
                h[ri]["match_time_custom"] = tv.get().strip()
                save_history(h)

        time_var.trace_add("write", on_time_change)

        # Детали сетов
        sets = entry.get("sets", [])
        detail_text = tk.Text(card, height=len(sets) * 3 + 1, wrap="word",
                              relief="flat", state="normal",
                              font=("Courier New", 9))
        detail_text.grid(row=1, column=0, sticky="ew", padx=6, pady=4)
        for i, s in enumerate(sets, 1):
            killer = s.get("killer", "?")
            pb = s.get("picked_by")
            pick_str = f"Pick: {a_name if pb == 'a' else (b_name if pb == 'b' else 'Tiebreaker')}"
            first_name = a_name if s.get("first") == "a" else b_name
            winner = s.get("winner")
            winner_str = f"  ► {a_name if winner == 'a' else b_name}" if winner else ""
            replay_str = "  [Replay]" if s.get("replay") else ""
            detail_text.insert("end", f"Set {i} | {killer} | {pick_str} | First: {first_name}{replay_str}{winner_str}\n")
            for side, team in (("a", a_name), ("b", b_name)):
                sd = s[side]
                player = f" ({sd['player']})" if sd.get("player") else ""
                if sd.get("entered"):
                    res = f"4K · {sd['gens']}G" if sd.get("full_wipe") else f"{sd['stages']}S · {sd['fresh']}F"
                else:
                    res = "—"
                detail_text.insert("end", f"  {team}{player}: {res}\n")
        detail_text.configure(state="disabled")

        # Кнопки
        btn_row = ttk.Frame(card)
        btn_row.grid(row=2, column=0, sticky="w", padx=6, pady=(0, 6))
        ttk.Button(btn_row, text=T("history_export"),
                   command=lambda e=entry: self.open_export_window(e)).pack(side="left", padx=(0, 6))
        ttk.Button(btn_row, text=T("history_delete"),
                   command=lambda ri=real_idx: self.on_history_delete(ri)).pack(side="left")

    def on_history_delete(self, idx):
        history = load_history()
        if 0 <= idx < len(history):
            del history[idx]
            save_history(history)
        self.build_history_tab()

    def on_history_clear_all(self):
        save_history([])
        self.build_history_tab()

    # ------------------------------------------------------------------
    # Окно экспорта результата
    # ------------------------------------------------------------------

    def open_export_window(self, entry):
        win = tk.Toplevel(self.root)
        win.title(T("export_window_title"))
        win.geometry("680x620")
        win.resizable(True, True)

        t = THEMES.get(self.theme_var.get(), THEMES["dark"])

        # --- Настройки включения ---
        settings_frame = ttk.LabelFrame(win, text=T("export_settings_group"))
        settings_frame.pack(fill="x", padx=10, pady=(10, 6))

        export_settings = {
            "include_datetime":    tk.BooleanVar(value=True),
            "include_tournament":  tk.BooleanVar(value=True),
            "include_score":       tk.BooleanVar(value=True),
            "include_set_details": tk.BooleanVar(value=True),
            "include_results":     tk.BooleanVar(value=True),
            "include_players":     tk.BooleanVar(value=True),
            "include_winner":      tk.BooleanVar(value=True),
        }
        checkboxes = [
            ("include_datetime",    "export_include_datetime"),
            ("include_tournament",  "export_include_tournament"),
            ("include_score",       "export_include_score"),
            ("include_set_details", "export_include_set_details"),
            ("include_results",     "export_include_results"),
            ("include_players",     "export_include_players"),
            ("include_winner",      "export_include_winner"),
        ]
        cols = ttk.Frame(settings_frame)
        cols.pack(fill="x", padx=6, pady=4)
        for i, (key, label_key) in enumerate(checkboxes):
            col = i % 2
            row = i // 2
            ttk.Checkbutton(cols, text=T(label_key), variable=export_settings[key]).grid(
                row=row, column=col, sticky="w", padx=8, pady=2)

        # Формат даты
        date_row = ttk.Frame(settings_frame)
        date_row.pack(fill="x", padx=6, pady=(0, 6))
        ttk.Label(date_row, text=T("export_date_format_label")).pack(side="left", padx=(0, 6))
        date_fmt_var = tk.StringVar(value="numeric")
        ttk.Radiobutton(date_row, text=T("export_date_numeric"), variable=date_fmt_var,
                        value="numeric").pack(side="left", padx=4)
        ttk.Radiobutton(date_row, text=T("export_date_text"), variable=date_fmt_var,
                        value="text").pack(side="left", padx=4)

        # --- Поле результата ---
        text_frame = ttk.Frame(win)
        text_frame.pack(fill="both", expand=True, padx=10, pady=4)
        result_text = tk.Text(text_frame, wrap="word", relief="flat",
                               font=("Courier New", 10),
                               bg=t["field_bg"], fg=t["fg"],
                               insertbackground=t["fg"])
        result_text.pack(side="left", fill="both", expand=True)
        sb = ttk.Scrollbar(text_frame, orient="vertical", command=result_text.yview)
        sb.pack(side="right", fill="y")
        result_text.configure(yscrollcommand=sb.set)

        def regenerate():
            settings = {k: v.get() for k, v in export_settings.items()}
            settings["date_format"] = date_fmt_var.get()
            text = generate_export_text(entry, settings)
            result_text.configure(state="normal")
            result_text.delete("1.0", "end")
            result_text.insert("1.0", text)
            result_text.configure(state="disabled")

        regenerate()

        # Привязываем чекбоксы к автоперегенерации
        for var in list(export_settings.values()) + [date_fmt_var]:
            var.trace_add("write", lambda *_: regenerate())

        # --- Кнопки ---
        btn_row = ttk.Frame(win)
        btn_row.pack(fill="x", padx=10, pady=(4, 10))

        copy_lbl = ttk.Label(btn_row, text="")
        copy_lbl.pack(side="right", padx=(6, 0))

        def copy_all():
            win.clipboard_clear()
            content = result_text.get("1.0", "end-1c")
            win.clipboard_append(content)
            copy_lbl.configure(text=T("export_copied"), foreground="#4caf50")
            win.after(2000, lambda: copy_lbl.configure(text=""))

        ttk.Button(btn_row, text=T("export_copy_button"), command=copy_all).pack(side="right")
        ttk.Button(btn_row, text=T("export_regenerate"), command=regenerate).pack(side="right", padx=(0, 6))

# ------------------------------------------------------------------
    # Вкладка Винстрик
    # ------------------------------------------------------------------

    def build_winstreak_tab(self):
        f = self.winstreak_frame
        for child in f.winfo_children():
            child.destroy()
        f.columnconfigure(0, weight=1)

        ws_data = load_winstreaks()
        streaks = ws_data.get("streaks", [])

        # Верхняя панель: выбор активного стрика + кнопка создать
        top = ttk.Frame(f)
        top.grid(row=0, column=0, sticky="ew", padx=8, pady=8)
        top.columnconfigure(1, weight=1)

        # Язык виджета
        lang_row = ttk.Frame(f)
        lang_row.grid(row=0, column=0, sticky="ew", padx=8, pady=(8, 0))
        ttk.Label(lang_row, text=T("ws_widget_lang_label")).pack(side="left", padx=(0, 4))
        self.ws_lang_var = tk.StringVar(value="Русский" if STATE["language"] == "ru" else "English")
        ws_lang_combo = ttk.Combobox(lang_row, textvariable=self.ws_lang_var,
                                      values=["Русский", "English"], state="readonly", width=12)
        ws_lang_combo.pack(side="left")
        ws_lang_combo.bind("<<ComboboxSelected>>", lambda e: self.on_widget_language_change())

        top = ttk.Frame(f)
        top.grid(row=1, column=0, sticky="ew", padx=8, pady=8)
        top.columnconfigure(1, weight=1)

        ttk.Label(top, text=T("ws_active_label")).grid(row=0, column=0, sticky="w", padx=(0, 6))
        streak_names = [s["name"] for s in streaks]
        active = ws_data.get("active_id")
        active_name = ""
        for s in streaks:
            if s["id"] == active:
                active_name = s["name"]
                break
        if not active_name and streaks:
            active_name = streaks[0]["name"]

        self.ws_active_var = tk.StringVar(value=active_name)
        self.ws_active_combo = ttk.Combobox(top, textvariable=self.ws_active_var,
                                             values=streak_names, state="readonly", width=24)
        self.ws_active_combo.grid(row=0, column=1, sticky="ew", padx=(0, 6))
        self.ws_active_combo.bind("<<ComboboxSelected>>", lambda e: self.on_ws_active_change())

        ttk.Button(top, text=T("ws_create_button"), command=self.on_ws_create).grid(row=0, column=2, sticky="e")

        if not streaks:
            ttk.Label(f, text=T("ws_no_streaks"), foreground="#8a93a6").grid(
                row=2, column=0, sticky="nsew", padx=8, pady=20)
            return

        streak = get_active_streak(ws_data)
        if not streak:
            return

        # Основная форма редактирования активного стрика
        pad = {"padx": 8, "pady": 5}
        main = ttk.Frame(f)
        main.grid(row=2, column=0, sticky="ew", padx=8, pady=4)
        main.columnconfigure(1, weight=1)

        ttk.Label(main, text=T("ws_name_label")).grid(row=0, column=0, sticky="w", **pad)
        self.ws_name_var = tk.StringVar(value=streak["name"])
        ttk.Entry(main, textvariable=self.ws_name_var, width=28).grid(row=0, column=1, sticky="ew", **pad)
        self.ws_name_var.trace_add("write", lambda *a: self.on_ws_field_change())

        ttk.Label(main, text=T("ws_side_label")).grid(row=1, column=0, sticky="w", **pad)
        side_frame = ttk.Frame(main)
        side_frame.grid(row=1, column=1, sticky="w", **pad)
        self.ws_side_var = tk.StringVar(value=T("ws_side_killer") if streak["side"] == "killer" else T("ws_side_survivor"))
        ttk.Radiobutton(side_frame, text=T("ws_side_killer"), variable=self.ws_side_var,
                        value=T("ws_side_killer"), command=self.on_ws_side_change).pack(side="left", padx=(0, 12))
        ttk.Radiobutton(side_frame, text=T("ws_side_survivor"), variable=self.ws_side_var,
                        value=T("ws_side_survivor"), command=self.on_ws_side_change).pack(side="left")

        ttk.Label(main, text=T("ws_killer_label")).grid(row=2, column=0, sticky="w", **pad)
        self.ws_killer_var = tk.StringVar(value=streak["killer"])
        self.ws_killer_combo = ttk.Combobox(main, textvariable=self.ws_killer_var,
                                             values=list(self.killer_map.keys()), width=24)
        self.ws_killer_combo.grid(row=2, column=1, sticky="ew", **pad)
        setup_autocomplete(self.ws_killer_combo, lambda: list(self.killer_map.keys()))
        self.ws_killer_var.trace_add("write", lambda *a: self.on_ws_field_change())
        self.ws_killer_combo.bind("<<ComboboxSelected>>", lambda e: self.on_ws_killer_selected())
        if streak["side"] == "survivor":
            self.ws_killer_combo.configure(state="disabled")

        ttk.Label(main, text=T("ws_wr_label")).grid(row=3, column=0, sticky="w", **pad)
        self.ws_wr_var = tk.IntVar(value=streak["world_record"])
        ttk.Spinbox(main, from_=0, to=99999, textvariable=self.ws_wr_var, width=10,
                    command=self.on_ws_field_change).grid(row=3, column=1, sticky="w", **pad)
        self.ws_wr_var.trace_add("write", lambda *a: self.on_ws_field_change())

        ttk.Separator(f, orient="horizontal").grid(row=3, column=0, sticky="ew", padx=8, pady=6)

        # Счёт
        score_frame = ttk.LabelFrame(f, text="")
        score_frame.grid(row=4, column=0, sticky="ew", padx=8, pady=4)
        score_frame.columnconfigure(1, weight=1)

        ttk.Label(score_frame, text=T("ws_current_score_label")).grid(row=0, column=0, sticky="w", padx=8, pady=6)
        self.ws_score_label = ttk.Label(score_frame, text=str(streak["current_score"]),
                                         font=("", 24, "bold"))
        self.ws_score_label.grid(row=0, column=1, sticky="w", padx=8, pady=6)

        ttk.Label(score_frame, text=T("ws_personal_best_label")).grid(row=1, column=0, sticky="w", padx=8, pady=4)
        self.ws_pb_label = ttk.Label(score_frame, text=str(streak["personal_best"]), foreground="#8a93a6")
        self.ws_pb_label.grid(row=1, column=1, sticky="w", padx=8, pady=4)

        btn_frame = ttk.Frame(score_frame)
        btn_frame.grid(row=2, column=0, columnspan=2, sticky="w", padx=8, pady=(4, 8))
        ttk.Button(btn_frame, text=T("ws_add_win_button"), command=self.on_ws_add_win).pack(side="left", padx=(0, 8))
        ttk.Button(btn_frame, text=T("ws_reset_button"), command=self.on_ws_reset).pack(side="left", padx=(0, 20))
        ttk.Button(btn_frame, text=T("ws_delete_streak"), command=lambda: self.on_ws_delete(streak["id"])).pack(side="left")

    # ------------------------------------------------------------------
    # Обработчики Винстрик
    # ------------------------------------------------------------------

    def _save_ws_field(self):
        """Сохраняет текущие значения полей в активный стрик."""
        ws_data = load_winstreaks()
        streak = get_active_streak(ws_data)
        if not streak:
            return ws_data
        streak["name"] = self.ws_name_var.get().strip()
        side_str = self.ws_side_var.get()
        streak["side"] = "survivor" if side_str == T("ws_side_survivor") else "killer"
        streak["killer"] = self.ws_killer_var.get().strip() if streak["side"] == "killer" else ""
        try:
            streak["world_record"] = max(0, int(self.ws_wr_var.get()))
        except Exception:
            pass
        save_winstreaks(ws_data)
        return ws_data

    def on_ws_killer_selected(self):
        """Вызывается при выборе убийцы из списка — мгновенное обновление."""
        self._save_ws_field()
        push_update()

    def on_ws_field_change(self):
        self._save_ws_field()
        self.schedule_push()

    def on_ws_side_change(self):
        side = self.ws_side_var.get()
        is_survivor = (side == T("ws_side_survivor"))
        self.ws_killer_combo.configure(state="disabled" if is_survivor else "normal")
        self._save_ws_field()
        self.schedule_push()

    def on_ws_active_change(self):
        name = self.ws_active_var.get()
        ws_data = load_winstreaks()
        for s in ws_data["streaks"]:
            if s["name"] == name:
                ws_data["active_id"] = s["id"]
                break
        save_winstreaks(ws_data)
        self.build_winstreak_tab()
        self.build_attempts_tab()
        self.schedule_push()

    def on_ws_create(self):
        """Диалог создания нового стрика."""
        win = tk.Toplevel(self.root)
        win.title(T("ws_dialog_title"))
        win.geometry("420x280")
        win.resizable(False, False)

        pad = {"padx": 10, "pady": 6}
        f = ttk.Frame(win)
        f.pack(fill="both", expand=True, padx=10, pady=10)
        f.columnconfigure(1, weight=1)

        ttk.Label(f, text=T("ws_name_label")).grid(row=0, column=0, sticky="w", **pad)
        name_var = tk.StringVar()
        ttk.Entry(f, textvariable=name_var, width=26).grid(row=0, column=1, sticky="ew", **pad)

        ttk.Label(f, text=T("ws_side_label")).grid(row=1, column=0, sticky="w", **pad)
        side_var = tk.StringVar(value=T("ws_side_killer"))
        side_frame = ttk.Frame(f)
        side_frame.grid(row=1, column=1, sticky="w", **pad)
        ttk.Radiobutton(side_frame, text=T("ws_side_killer"), variable=side_var,
                        value=T("ws_side_killer")).pack(side="left", padx=(0, 10))
        ttk.Radiobutton(side_frame, text=T("ws_side_survivor"), variable=side_var,
                        value=T("ws_side_survivor")).pack(side="left")

        ttk.Label(f, text=T("ws_killer_label")).grid(row=2, column=0, sticky="w", **pad)
        killer_var = tk.StringVar()
        killer_combo = ttk.Combobox(f, textvariable=killer_var,
                                     values=list(self.killer_map.keys()), width=24)
        killer_combo.grid(row=2, column=1, sticky="ew", **pad)
        setup_autocomplete(killer_combo, lambda: list(self.killer_map.keys()))

        def on_side_change(*_):
            is_surv = side_var.get() == T("ws_side_survivor")
            killer_combo.configure(state="disabled" if is_surv else "normal")
        side_var.trace_add("write", on_side_change)

        ttk.Label(f, text=T("ws_wr_label")).grid(row=3, column=0, sticky="w", **pad)
        wr_var = tk.IntVar(value=0)
        ttk.Spinbox(f, from_=0, to=99999, textvariable=wr_var, width=10).grid(row=3, column=1, sticky="w", **pad)

        err_label = ttk.Label(f, text="", foreground="#e05050")
        err_label.grid(row=4, column=0, columnspan=2, sticky="w", padx=10)

        def do_create():
            name = name_var.get().strip()
            if not name:
                err_label.configure(text=T("preset_empty_name"))
                return
            side = "survivor" if side_var.get() == T("ws_side_survivor") else "killer"
            killer = killer_var.get().strip() if side == "killer" else ""
            try:
                wr = max(0, int(wr_var.get()))
            except Exception:
                wr = 0
            ws_data = load_winstreaks()
            new_streak = empty_winstreak(name=name, side=side, killer=killer, world_record=wr)
            ws_data["streaks"].append(new_streak)
            ws_data["active_id"] = new_streak["id"]
            save_winstreaks(ws_data)
            win.destroy()
            self.build_winstreak_tab()
            self.build_attempts_tab()
            self.schedule_push()

        ttk.Button(f, text=T("ws_create_button"), command=do_create).grid(row=5, column=1, sticky="e", **pad)

    def on_ws_add_win(self):
        ws_data = self._save_ws_field()
        streak = get_active_streak(ws_data)
        if not streak:
            return
        streak["current_score"] += 1
        if streak["current_score"] > streak["personal_best"]:
            streak["personal_best"] = streak["current_score"]
        save_winstreaks(ws_data)
        self.ws_score_label.configure(text=str(streak["current_score"]))
        self.ws_pb_label.configure(text=str(streak["personal_best"]))
        # Мгновенное обновление — не через schedule_push
        push_update()

    def on_ws_reset(self):
        import datetime
        ws_data = self._save_ws_field()
        streak = get_active_streak(ws_data)
        if not streak:
            return
        if streak["current_score"] > streak["personal_best"]:
            streak["personal_best"] = streak["current_score"]
        if streak["current_score"] > 0:
            streak["attempts"].append({
                "date": datetime.datetime.now().strftime("%d.%m.%Y %H:%M"),
                "score": streak["current_score"],
            })
        streak["current_score"] = 0
        save_winstreaks(ws_data)
        self.ws_score_label.configure(text="0")
        self.ws_pb_label.configure(text=str(streak["personal_best"]))
        self.build_attempts_tab()
        self.schedule_push()

    def on_ws_delete(self, streak_id):
        ws_data = load_winstreaks()
        streak = next((s for s in ws_data["streaks"] if s["id"] == streak_id), None)
        if not streak:
            return
        if not messagebox.askyesno(T("ws_delete_streak"),
                                    T("ws_delete_confirm", name=streak["name"])):
            return
        ws_data["streaks"] = [s for s in ws_data["streaks"] if s["id"] != streak_id]
        if ws_data["active_id"] == streak_id:
            ws_data["active_id"] = ws_data["streaks"][0]["id"] if ws_data["streaks"] else None
        save_winstreaks(ws_data)
        self.build_winstreak_tab()
        self.build_attempts_tab()
        self.schedule_push()

    # ------------------------------------------------------------------
    # Вкладка Попытки
    # ------------------------------------------------------------------

    def build_attempts_tab(self):
        f = self.attempts_frame
        for child in f.winfo_children():
            child.destroy()
        f.columnconfigure(0, weight=1)
        f.rowconfigure(0, weight=1)

        ws_data = load_winstreaks()
        streak = get_active_streak(ws_data)
        attempts = streak["attempts"][::-1] if streak else []

        if not attempts:
            ttk.Label(f, text=T("attempts_empty"), foreground="#8a93a6").grid(
                row=0, column=0, sticky="nsew", padx=8, pady=20)
            return

        scroll = ScrollableFrame(f)
        scroll.grid(row=0, column=0, sticky="nsew", padx=4, pady=4)
        scroll.inner.columnconfigure(0, weight=1)

        for idx, attempt in enumerate(attempts):
            real_idx = len(streak["attempts"]) - 1 - idx
            row = ttk.Frame(scroll.inner)
            row.grid(row=idx, column=0, sticky="ew", padx=6, pady=2)
            row.columnconfigure(0, weight=1)

            text = f"{attempt['date']}  —  {T('ws_current_score_label')} {attempt['score']}"
            ttk.Label(row, text=text).grid(row=0, column=0, sticky="w")
            ttk.Button(row, text=T("attempts_delete"), width=8,
                       command=lambda ri=real_idx: self.on_attempt_delete(ri)).grid(row=0, column=1, sticky="e")

    def on_attempt_delete(self, idx):
        ws_data = load_winstreaks()
        streak = get_active_streak(ws_data)
        if streak and 0 <= idx < len(streak["attempts"]):
            del streak["attempts"][idx]
            save_winstreaks(ws_data)
        self.build_attempts_tab()

# ------------------------------------------------------------------
    # Вкладка Игры (Скримы/Паги)
    # ------------------------------------------------------------------

    def build_scrims_tab(self):
        f = self.scrims_frame
        for child in f.winfo_children():
            child.destroy()
        f.columnconfigure(0, weight=1)
        sc = STATE.get("scrims", {})
        pad = {"padx": 8, "pady": 5}

        main = ttk.Frame(f)
        main.grid(row=0, column=0, sticky="ew", padx=8, pady=8)
        main.columnconfigure(1, weight=1)

        # Формат игры — два варианта
        ttk.Label(main, text=T("scrims_format_type_label")).grid(row=0, column=0, sticky="w", **pad)
        fmt_row = ttk.Frame(main)
        fmt_row.grid(row=0, column=1, sticky="w", **pad)
        self.scrims_format_type_var = tk.StringVar(value=sc.get("format_type", "killer"))
        ttk.Radiobutton(fmt_row, text=T("scrims_killer_scrims"), variable=self.scrims_format_type_var,
                        value="killer", command=self.on_scrims_format_type_change).pack(side="left", padx=(0, 8))
        ttk.Radiobutton(fmt_row, text=T("scrims_survivor_scrims"), variable=self.scrims_format_type_var,
                        value="survivor", command=self.on_scrims_format_type_change).pack(side="left")

        # Pugs чекбокс (виден только для survivor)
        self.scrims_pugs_frame = ttk.Frame(main)
        self.scrims_pugs_frame.grid(row=1, column=1, sticky="w", padx=8, pady=2)
        self.scrims_pugs_var = tk.BooleanVar(value=sc.get("pugs", False))
        self.scrims_pugs_cb = ttk.Checkbutton(self.scrims_pugs_frame, text=T("scrims_pugs_label"),
                                               variable=self.scrims_pugs_var,
                                               command=self.on_scrims_field_change)
        self.scrims_pugs_cb.pack(side="left")
        # Показываем/скрываем в зависимости от типа
        if sc.get("format_type", "killer") != "survivor":
            self.scrims_pugs_frame.grid_remove()

        # Убийца
        ttk.Label(main, text=T("scrims_killer_label")).grid(row=2, column=0, sticky="w", **pad)
        self.scrims_killer_var = tk.StringVar(value=sc.get("killer", ""))
        self.scrims_killer_combo = ttk.Combobox(main, textvariable=self.scrims_killer_var,
                                                 values=list(self.killer_map.keys()), width=24)
        self.scrims_killer_combo.grid(row=2, column=1, sticky="ew", **pad)
        setup_autocomplete(self.scrims_killer_combo, lambda: list(self.killer_map.keys()))
        self.scrims_killer_var.trace_add("write", lambda *a: self.on_scrims_field_change())

        # Показывать плашку
        self.scrims_show_overlay_var = tk.BooleanVar(value=sc.get("show_overlay", True))
        ttk.Checkbutton(main, text=T("scrims_show_overlay_label"), variable=self.scrims_show_overlay_var,
                        command=self.on_scrims_field_change).grid(row=4, column=0, columnspan=2, sticky="w", **pad)

        ttk.Separator(f, orient="horizontal").grid(row=1, column=0, sticky="ew", padx=8, pady=6)

        info = ttk.Frame(f)
        info.grid(row=2, column=0, sticky="ew", padx=8, pady=4)
        info.columnconfigure(1, weight=1)

        # Баланс
        ttk.Label(info, text=T("scrims_balance_label")).grid(row=0, column=0, sticky="w", **pad)
        self.scrims_balance_var = tk.StringVar(value=sc.get("balance", ""))
        ttk.Entry(info, textvariable=self.scrims_balance_var, width=28).grid(row=0, column=1, sticky="ew", **pad)
        self.scrims_balance_var.trace_add("write", lambda *a: self.on_scrims_field_change())

        # Против кого
        ttk.Label(info, text=T("scrims_opponent_label")).grid(row=1, column=0, sticky="w", **pad)
        self.scrims_opponent_var = tk.StringVar(value=sc.get("opponent", ""))
        ttk.Entry(info, textvariable=self.scrims_opponent_var, width=28).grid(row=1, column=1, sticky="ew", **pad)
        self.scrims_opponent_var.trace_add("write", lambda *a: self.on_scrims_field_change())

    def on_scrims_format_type_change(self):
        val = self.scrims_format_type_var.get()
        if val == "survivor":
            self.scrims_pugs_frame.grid()
        else:
            self.scrims_pugs_frame.grid_remove()
        self.on_scrims_field_change()

    def on_scrims_field_change(self):
        sc = STATE.setdefault("scrims", {})
        sc["format_type"] = self.scrims_format_type_var.get()
        sc["pugs"] = self.scrims_pugs_var.get()
        sc["killer"] = self.scrims_killer_var.get().strip()
        sc["player_nick"] = getattr(self.scrims_nick_var, '_v', '') if hasattr(self, 'scrims_nick_var') else sc.get("player_nick", "")
        sc["show_overlay"] = self.scrims_show_overlay_var.get()
        sc["balance"] = self.scrims_balance_var.get().strip()
        sc["opponent"] = self.scrims_opponent_var.get().strip()
        # Обновляем game_format на основе типа
        lang = STATE.get("language", "en")
        ft = sc["format_type"]
        if ft == "killer":
            sc["game_format"] = "Killer Scrims"
        else:
            sc["game_format"] = "Survivor Scrims" + (" · Pugs" if sc["pugs"] else "")
        self.schedule_push()

# ------------------------------------------------------------------
    # Общие доп. настройки оформления (градиент, шрифт, ширина плашки)
    # ------------------------------------------------------------------

    def _build_common_extra_settings(self, f, start_row):
        """Блоки: градиент фона, ширина нижней плашки, пользовательский шрифт."""
        pad = {"padx": 8, "pady": 6}
        bg = STATE.get("background_gradient", {})

        # Градиент
        grp_grad = ttk.LabelFrame(f, text=T("bg_gradient_group"))
        grp_grad.grid(row=start_row, column=0, sticky="ew", padx=8, pady=8)
        grp_grad.columnconfigure(1, weight=1)

        self.grad_enabled_var = tk.BooleanVar(value=bg.get("enabled", False))
        ttk.Checkbutton(grp_grad, text=T("bg_gradient_enabled"), variable=self.grad_enabled_var,
                        command=self.on_gradient_change).grid(row=0, column=0, columnspan=3, sticky="w", **pad)

        self.grad_type_var = tk.StringVar(value=bg.get("type", "color"))
        ttk.Radiobutton(grp_grad, text=T("bg_gradient_type_color"), variable=self.grad_type_var,
                        value="color", command=self.on_gradient_change).grid(row=1, column=0, sticky="w", padx=(8,4), pady=2)
        ttk.Radiobutton(grp_grad, text=T("bg_gradient_type_transparent"), variable=self.grad_type_var,
                        value="transparent", command=self.on_gradient_change).grid(row=1, column=1, sticky="w", pady=2)

        ttk.Label(grp_grad, text=T("bg_gradient_color2_label")).grid(row=2, column=0, sticky="w", **pad)
        self.grad_color2_btn = tk.Button(grp_grad, text="        ", bg=bg.get("color2", "#000000"),
                                          relief="raised", command=self.pick_gradient_color2)
        self.grad_color2_btn.grid(row=2, column=1, sticky="w", **pad)

        ttk.Label(grp_grad, text=T("bg_gradient_direction_label")).grid(row=3, column=0, sticky="w", **pad)
        dir_options = [
            ("to bottom", "bg_gradient_to_bottom"),
            ("to top",    "bg_gradient_to_top"),
            ("to right",  "bg_gradient_to_right"),
            ("to left",   "bg_gradient_to_left"),
        ]
        self.grad_dir_var = tk.StringVar(value=bg.get("direction", "to bottom"))
        dir_combo = ttk.Combobox(grp_grad, textvariable=self.grad_dir_var,
                                  values=[T(k) for _, k in dir_options], state="readonly", width=18)
        dir_combo.grid(row=3, column=1, sticky="w", **pad)
        dir_combo.bind("<<ComboboxSelected>>", lambda e: self.on_gradient_change())
        self._grad_dir_options = dir_options

        # Ширина нижней плашки
        grp_rpw = ttk.LabelFrame(f, text="")
        grp_rpw.grid(row=start_row + 1, column=0, sticky="ew", padx=8, pady=8)
        grp_rpw.columnconfigure(1, weight=1)
        ttk.Label(grp_rpw, text=T("rotation_plate_width_label")).grid(row=0, column=0, sticky="w", padx=6, pady=6)
        self.rotation_plate_width_var = tk.IntVar(value=STATE.get("rotation_plate_width", 100))
        self.rotation_plate_width_scale = tk.Scale(grp_rpw, from_=30, to=100, orient="horizontal",
                  variable=self.rotation_plate_width_var, showvalue=False,
                  command=lambda v: self.on_rotation_plate_width_change())
        self.rotation_plate_width_scale.grid(row=0, column=1, sticky="ew", padx=6, pady=6)
        self.rotation_plate_width_lbl = ttk.Label(grp_rpw, text=f"{STATE.get('rotation_plate_width', 100)}%")
        self.rotation_plate_width_lbl.grid(row=0, column=2, sticky="w", padx=4, pady=6)

    def on_gradient_change(self):
        bg = STATE.setdefault("background_gradient", {})
        bg["enabled"] = self.grad_enabled_var.get()
        bg["type"] = self.grad_type_var.get()
        # Восстанавливаем direction из CSS значения по выбранному тексту
        selected_text = self.grad_dir_var.get()
        for css_val, key in self._grad_dir_options:
            if T(key) == selected_text:
                bg["direction"] = css_val
                break
        self.schedule_push()

    def pick_gradient_color2(self):
        color = colorchooser.askcolor(
            color=STATE.get("background_gradient", {}).get("color2", "#000000"),
            title=T("bg_gradient_color2_label"))[1]
        if color:
            STATE.setdefault("background_gradient", {})["color2"] = color
            self.grad_color2_btn.configure(bg=color)
            self.schedule_push()

    def on_rotation_plate_width_change(self):
        try:
            w = max(30, min(100, int(self.rotation_plate_width_var.get())))
        except Exception:
            w = 100
        STATE["rotation_plate_width"] = w
        self.rotation_plate_width_lbl.configure(text=f"{w}%")
        self.schedule_push()

    def on_custom_font_change(self):
        STATE.setdefault("custom_font", {})["enabled"] = self.cf_enabled_var.get()
        self.schedule_push()

    def on_load_font(self):
        import shutil
        path = filedialog.askopenfilename(
            title=T("custom_font_load"),
            filetypes=[("Font files", "*.ttf *.otf"), ("All files", "*.*")]
        )
        if not path:
            return
        fonts_dir = os.path.join(BASE_DIR, "assets", "fonts")
        os.makedirs(fonts_dir, exist_ok=True)
        fname = os.path.basename(path)
        dest = os.path.join(fonts_dir, fname)
        try:
            shutil.copy2(path, dest)
        except Exception as e:
            messagebox.showerror("Error", str(e))
            return
        # Извлекаем имя семейства из имени файла (упрощённо)
        family = os.path.splitext(fname)[0].replace("-", " ").replace("_", " ")
        cf = STATE.setdefault("custom_font", {})
        cf["filename"] = fname
        cf["family"] = family
        cf["enabled"] = True
        self.cf_enabled_var.set(True)
        self.cf_name_label.configure(text=T("custom_font_current") + fname)
        self.schedule_push()

    def on_clear_font(self):
        cf = STATE.setdefault("custom_font", {})
        cf["filename"] = ""
        cf["family"] = ""
        cf["enabled"] = False
        self.cf_enabled_var.set(False)
        self.cf_name_label.configure(text=T("custom_font_current") + T("custom_font_none"))
        self.schedule_push()

    # ------------------------------------------------------------------
    # Вкладка Справка
    # ------------------------------------------------------------------

    def build_help_tab(self):
        f = self.help_frame
        for child in f.winfo_children():
            child.destroy()
        f.columnconfigure(0, weight=1)

        scroll = ScrollableFrame(f)
        scroll.grid(row=0, column=0, sticky="nsew", padx=4, pady=4)
        f.rowconfigure(0, weight=1)
        inner = scroll.inner
        inner.columnconfigure(0, weight=1)

        sections = [
            ("help_about_title",   "help_about_text"),
            ("help_modes_title",   "help_modes_text"),
            ("help_hotkeys_title", "help_hotkeys_text"),
        ]
        for row, (title_key, text_key) in enumerate(sections):
            ttk.Label(inner, text=T(title_key), font=("", 11, "bold")).grid(
                row=row * 2, column=0, sticky="w", padx=10, pady=(12, 2))
            txt = tk.Text(inner, wrap="word", relief="flat", height=6,
                          state="normal", cursor="arrow")
            txt.insert("1.0", T(text_key))
            txt.configure(state="disabled")
            txt.grid(row=row * 2 + 1, column=0, sticky="ew", padx=10, pady=(0, 4))



# ---------------------------------------------------------------------------
# Точка входа
# ---------------------------------------------------------------------------

def main():
    threading.Thread(target=start_ws_server, daemon=True).start()
    threading.Thread(target=start_http_server, daemon=True).start()

    root = tk.Tk()
    App(root)
    root.mainloop()






if __name__ == "__main__":
    main()
