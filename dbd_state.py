"""
DBD Match Scoreboard — STATE: модель данных, загрузка/сохранение.
"""
import json
import os
from dbd_constants import BASE_DIR, STATE_FILE, MAX_ROSTER

def empty_side(player=""):
    return {
        "player": player,
        "full_wipe": False,
        "stages": 0,
        "fresh": 0,
        "gens": 0,
        "entered": False,
    }


def empty_set(first="a"):
    return {
        "killer": "",
        "picked_by": None,   # None = "—" (пропуск/не указано), "a" или "b"
        "first": first,
        "winner": None,      # None / "a" / "b" — выбирается пользователем вручную
        "replay": False,     # пометка "переигровка" для этого сета
        "a": empty_side(),
        "b": empty_side(),
    }


def make_sets(n, existing=None):
    existing = existing or []
    sets = []
    for i in range(n):
        if i < len(existing):
            sets.append(existing[i])
        else:
            sets.append(empty_set("a" if i % 2 == 0 else "b"))
    return sets


def empty_roster_entry(name=""):
    return {"name": name, "sub": False, "captain": False}


DEFAULT_STATE = {
    "app_language": "en",     # язык интерфейса панели управления
    "overlay_mode": "tournament",  # "tournament" | "winstreak" | "scrims"
    "scrims": {
        "format_type": "killer",   # "killer" | "survivor"
        "pugs": False,             # только для survivor
        "balance": "",             # "dbdr" и т.п.
        "opponent": "",            # "vs Friends"
        "killer": "",              # имя убийцы из библиотеки
        "player_nick": "",         # ник игрока
        "show_overlay": True,      # показывать ли плашку под портретом
    },
    "scrims_style": {
        "opponent_border": False,
        "opponent_border_color": "#ffffff",
        "opponent_border_opacity": 0.18,
        "opponent_fill_color": "#ffffff",
        "opponent_fill_opacity": 0.04,
    },
    "scrims_text_scale": {
        "format": 1.0,
        "balance": 1.0,
        "opponent": 1.0,
    },
    "rotation_plate_hidden_scrims_only": False,
    "language": "en",         # язык виджета
    "tournament": "",
    "bo_format": 3,
    "show_picks": True,
    "show_all_killers": False,
    "label_case": "title",    # "title" | "lower" | "upper" -> Бо/Сет, бо/сет, БО/СЕТ
    "match_started": False,
    "teams": {
        "a": {"name": "Team A", "color": "#c0392b", "use_color": True, "roster": []},
        "b": {"name": "Team B", "color": "#2980b9", "use_color": True, "roster": []},
    },
    "sets": make_sets(3),
    "comments": [],           # [{"text": "...", "lifetime": 5, "modes": {"tournament": True, "winstreak": True, "scrims": True}}]
    "icons_dir": "",
    "icon_style": {"background": True, "color": "#000000", "opacity": 0.35},
    "background": {"color": "#2a0c10", "opacity": 0.55, "image": "", "image_opacity": 0.7},
    "portrait": {"side": "left", "gap": 0},
    "portrait_overlay": {
        "color": "#000000", "opacity": 0.55, "text_scale": 1.0,
        "show_team": False, "team_custom": "",
        "text_align": "left",
        "killer_bottom": True,
    },
    "portrait_scale": 1.0,
    "ws_label_font": {
        "label_size": 10, "label_bold": False, "label_mono": False,
        "value_size": 13, "value_bold": True, "value_mono": False,
    },
    "wincon_style": {
        "diamond_use_team_color": True,
        "diamond_color": "#888888",
        "diamond_visible": True,
        "border_color": "#ffffff",
        "border_opacity": 0.18,
        "fill_color": "#ffffff",
        "fill_opacity": 0.04,
    },
    "text_scale": {
        "tournament": 1.0,
        "format": 1.0,
        "teams": 1.0,
        "wincon": 1.0,
    },
    "ws_text_scale": {
        "name": 1.0,
        "killer": 1.0,
        "wr": 1.0,
    },
    "ws_style": {
        "wr_border_color": "#ffffff",
        "wr_border_opacity": 0.18,
        "wr_fill_color": "#ffffff",
        "wr_fill_opacity": 0.04,
    },
    "rotation_height": 46,
    "icon_inherit_card_bg": False,
    "bg_image_cover_portrait": False,  # изображение фона покрывает портрет
    "card_shadow": {"enabled": True, "intensity": 35},
    "score_gap": 10,
    "rotation_plate_hidden": False,
    "render_scale": 1,
    "rotation_plate_width": 100,   # % от ширины right-col
    "widget_width": 600,            # ширина виджета в px
    "background_gradient": {
        "enabled": False,
        "type": "color",           # "color" | "transparent"
        "color2": "#000000",
        "direction": "to bottom",  # "to bottom"|"to top"|"to right"|"to left"
    },
    "custom_font": {
        "enabled": False,
        "filename": "",            # имя файла в assets/fonts/
        "family": "",              # CSS font-family name
    },  # 1=без масштабирования, 2=2x для чёткости
    "rotation_plate_hidden_ws_only": False,
    "ws_label_style": "short",   # "short" | "full" | "lower"
    "display_override": {"set": None, "side": None},
}


# ---------------------------------------------------------------------------
# Производные значения / форматирование винкона
# ---------------------------------------------------------------------------

def format_wincon(side, language):
    if side["full_wipe"]:
        if language == "ru":
            return f"4K · {side['gens']} ген."
        return f"4K · {side['gens']} gens"
    if language == "ru":
        return f"{side['stages']}С · {side['fresh']}Ф"
    return f"{side['stages']}S · {side['fresh']}F"


def _derive_state(state):
    sets = state["sets"]
    bo = state["bo_format"]

    score_a = sum(1 for s in sets if s.get("winner") == "a")
    score_b = sum(1 for s in sets if s.get("winner") == "b")
    completed = sum(1 for s in sets if s.get("winner") in ("a", "b"))

    override = state.get("display_override", {}) or {}

    active_set = override.get("set")
    if active_set is None or not (0 <= active_set < bo):
        active_set = min(completed, bo - 1) if bo else 0

    active_side = override.get("side")
    if active_side not in ("a", "b"):
        cur = sets[active_set] if sets else None
        if cur:
            first = cur["first"]
            second = "b" if first == "a" else "a"
            if cur[first]["entered"] and not cur[second]["entered"]:
                active_side = second
            else:
                active_side = first
        else:
            active_side = "a"

    current_set = min(completed + 1, bo) if bo else 1

    sets_configured = bo > 0 and (
        all(s.get("killer") for s in sets) if bo != 3
        else sum(1 for s in sets if s.get("killer")) >= 2
    )
    teams_configured = bool(state["teams"]["a"]["roster"]) or bool(state["teams"]["b"]["roster"])
    match_ended_available = bo > 0 and len(sets) > 0 and sets[0].get("winner") in ("a", "b")

    return {
        "score_a": score_a,
        "score_b": score_b,
        "completed": completed,
        "current_set": current_set,
        "active_set": active_set,
        "active_side": active_side,
        "sets_configured": sets_configured,
        "teams_configured": teams_configured,
        "match_ended_available": match_ended_available,
    }


def with_derived(state):
    out = json.loads(json.dumps(state))
    d = _derive_state(state)
    out["derived"] = d
    lang = state["language"]

    icons_dir = active_icons_dir(state)
    killer_map = build_killer_map(icons_dir)

    for s in out["sets"]:
        icon = killer_map.get(s["killer"], "")
        for side in ("a", "b"):
            s[side]["icon"] = icon
            s[side]["killer_display"] = localize_killer(s["killer"], lang)

    active_set = out["sets"][d["active_set"]] if out["sets"] else None
    active_side = d["active_side"]

    if active_set:
        out["active_killer_icon"] = active_set["a"]["icon"]
        out["active_killer_name"] = localize_killer(active_set["killer"], lang)
        out["active_player"] = active_set[active_side]["player"]

        # Винкон показывается, когда сторона, играющая ПЕРВОЙ в этом сете,
        # внесла результат (флаг "entered"), независимо от того, какая
        # сторона сейчас активна на портрете.
        first_side = active_set["first"]
        fd = active_set[first_side]
        out["wincon_text"] = format_wincon(fd, lang) if fd["entered"] else ""
        out["wincon_side"] = first_side
    else:
        out["active_killer_icon"] = ""
        out["active_killer_name"] = ""
        out["active_player"] = ""
        out["wincon_text"] = ""
        out["wincon_side"] = "a"

    out["wincon_label"] = "ВИНКОН ВЫЖИВШИХ" if lang == "ru" else "SURVIVOR WINCON"
    out["pick_label"] = "пик" if lang == "ru" else "pick"
    out["killers_label"] = "Список убийц" if lang == "ru" else "Killer List"
    out["replay_label"] = "Переигровка" if lang == "ru" else "Replay"

    d_as = d["active_set"]
    out["active_set_replay"] = bool(out["sets"][d_as]["replay"]) if out["sets"] else False

    ov = state.get("portrait_overlay", {})
    if ov.get("show_team"):
        custom = (ov.get("team_custom") or "").strip()
        team_name = custom if custom else state["teams"][d["active_side"]]["name"]
    else:
        team_name = ""
    out["active_team_display"] = team_name

    if d["sets_configured"]:
        out["tournament_killers"] = [
            localize_killer(s["killer"], lang) for s in out["sets"]
        ]
    else:
        out["tournament_killers"] = []

    out["rotation_plate_hidden"] = state.get("rotation_plate_hidden", False)
    out["rotation_plate_hidden_ws_only"] = False
    out["portrait_scale"] = state.get("portrait_scale", 1.0)
    out["rotation_plate_width"] = state.get("rotation_plate_width", 100)
    out["background_gradient"] = state.get("background_gradient", {})
    out["custom_font"] = state.get("custom_font", {})

    # Wincon — всегда для команды A
    active_s = out["sets"][d_as] if out["sets"] else {}
    first_side = active_s.get("first", "a")
    first_data = active_s.get(first_side, {})
    if first_data.get("entered"):
        if first_data.get("full_wipe"):
            result_str = f"4k{first_data.get('gens', 0)}"
        else:
            stages = first_data.get("stages", 0)
            fresh = first_data.get("fresh", 0)
            if stages == 0:
                result_str = "0s"
            elif fresh == 0:
                result_str = f"{stages}s"
            else:
                result_str = f"{stages}s {fresh}f"
        wc = compute_wincon(result_str)
        second_side = "b" if first_side == "a" else "a"
        second_data = active_s.get(second_side, {})
        if not second_data.get("entered"):
            if first_side == "a":
                # A играла первой на убийце — показываем SURVIVOR WINCON для A
                out["wincon_text"] = wc["survivor_wincon"]
                out["wincon_label"] = "SURVIVOR WINCON" if lang == "en" else "ВИНКОН ВЫЖИВШИХ"
                out["wincon_side"] = "a"
            else:
                # A играла первой на выживших — показываем KILLER WINCON для A
                out["wincon_text"] = wc["killer_wincon"]
                out["wincon_label"] = "KILLER WINCON" if lang == "en" else "ВИНКОН УБИЙЦЫ"
                out["wincon_side"] = "a"

    out["widget_width"] = state.get("widget_width", 600)
    out["render_scale"] = 1
    return out


# ---------------------------------------------------------------------------
# Загрузка / сохранение состояния
# ---------------------------------------------------------------------------

def normalize_state(state):
    # Миграция старых имён убийц → новые
    _KILLER_RENAMES = {
        "The Yerkes":      "The Good Guy",
        "The Dracula":     "The Dark Lord",
        "The Master Mind": "The Mastermind",
        "The MasterMind":  "The Mastermind",
        "The SkullMerchant": "The Skull Merchant",
    }

    # Миграция старых имён команд → новые
    _TEAM_RENAMES = {
        "Команда A": "Team A",
        "Команда B": "Team B",
        "Команда А": "Team A",
        "Команда В": "Team B",
    }

    def _fix_killer(name):
        return _KILLER_RENAMES.get(name, name)

    for s in state.get("sets", []):
        if s.get("killer"):
            s["killer"] = _fix_killer(s["killer"])
        for side in ("a", "b"):
            if s.get(side, {}).get("killer_display"):
                s[side]["killer_display"] = ""  # пересчитается

    sc = state.get("scrims", {})
    if sc.get("killer"):
        sc["killer"] = _fix_killer(sc["killer"])

    # Мигрируем имена команд
    for side in ("a", "b"):
        team = state.get("teams", {}).get(side, {})
        old_name = team.get("name", "")
        if old_name in _TEAM_RENAMES:
            team["name"] = _TEAM_RENAMES[old_name]

    return state
    bo = state.get("bo_format", 3)
    state["sets"] = make_sets(bo, state.get("sets", []))
    for s in state["sets"]:
        s.setdefault("killer", "")
        s.setdefault("picked_by", None)
        s.setdefault("first", "a")
        s.setdefault("winner", None)
        s.setdefault("replay", False)
        for side in ("a", "b"):
            d = empty_side()
            d.update(s.get(side, {}))
            # совместимость со старыми сохранениями (fresh 1-4 -> 0-4 не требует миграции,
            # просто ограничиваем диапазон)
            d["fresh"] = max(0, min(4, int(d.get("fresh", 0))))
            d["stages"] = max(0, min(11, int(d.get("stages", 0))))
            d["gens"] = max(0, min(5, int(d.get("gens", 0))))
            s[side] = d

    for side in ("a", "b"):
        roster = state["teams"][side].get("roster", [])
        fixed = []
        captain_seen = False
        for entry in roster[:MAX_ROSTER]:
            if isinstance(entry, str):
                fixed.append(empty_roster_entry(entry))
            elif isinstance(entry, dict):
                captain = bool(entry.get("captain", False)) and not captain_seen
                if captain:
                    captain_seen = True
                fixed.append({
                    "name": entry.get("name", ""),
                    "sub": bool(entry.get("sub", False)),
                    "captain": captain,
                })
        state["teams"][side]["roster"] = fixed
        state["teams"][side].setdefault("use_color", True)

    return state


def merge_defaults(loaded):
    result = json.loads(json.dumps(DEFAULT_STATE))

    def merge(dst, src):
        for k, v in src.items():
            if isinstance(v, dict) and isinstance(dst.get(k), dict):
                merge(dst[k], v)
            else:
                dst[k] = v

    merge(result, loaded)
    return normalize_state(result)


def load_state():
    """Загружает состояние. При повреждении файла пробует резервную копию,
    затем возвращает DEFAULT_STATE."""
    backup_file = STATE_FILE + ".bak"

    for filepath in (STATE_FILE, backup_file):
        if not os.path.exists(filepath):
            continue
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                raw = f.read().strip()
            if not raw:
                continue
            data = json.loads(raw)
            if not isinstance(data, dict):
                continue
            state = merge_defaults(data)
            if filepath == backup_file:
                print("[WARN] Основной файл повреждён, загружена резервная копия.")
            return state
        except (json.JSONDecodeError, ValueError):
            # Файл повреждён — переименовываем чтобы не мешал
            broken = filepath + ".broken"
            try:
                os.replace(filepath, broken)
                print(f"[WARN] Повреждённый файл перемещён в {broken}")
            except Exception:
                pass
        except Exception as e:
            print(f"[WARN] Не удалось загрузить {filepath}: {e}")

    return normalize_state(json.loads(json.dumps(DEFAULT_STATE)))


def save_state(state):
    """Атомарное сохранение: сначала во временный файл, потом переименование.
    Если запись упала — основной файл не повреждается."""
    tmp_file = STATE_FILE + ".tmp"
    backup_file = STATE_FILE + ".bak"
    try:
        # Пишем во временный файл
        with open(tmp_file, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=2)
        # Делаем резервную копию текущего сохранения
        if os.path.exists(STATE_FILE):
            try:
                import shutil
                shutil.copy2(STATE_FILE, backup_file)
            except Exception:
                pass
        # Атомарно заменяем основной файл
        os.replace(tmp_file, STATE_FILE)
    except Exception as e:
        print("Ошибка сохранения состояния:", e)
        # Удаляем временный файл если остался
        try:
            if os.path.exists(tmp_file):
                os.remove(tmp_file)
        except Exception:
            pass


STATE = load_state()


# ---------------------------------------------------------------------------
# Пресеты оформления
# ---------------------------------------------------------------------------

# Ключи которые входят в пресет оформления
_APPEARANCE_KEYS = [
    "background", "background_gradient", "bg_image_cover_portrait",
    "portrait", "portrait_scale", "portrait_overlay",
    "icon_style", "icon_inherit_card_bg",
    "card_shadow", "score_gap",
    "rotation_height", "rotation_plate_width",
    "rotation_plate_hidden", "rotation_plate_hidden_ws_only", "rotation_plate_hidden_scrims_only",
    "text_scale", "ws_text_scale", "scrims_text_scale",
    "wincon_style", "ws_style", "scrims_style",
    "ws_label_font", "ws_label_style",
]


def extract_appearance(state):
    """Извлекает только настройки оформления из STATE."""
    import copy
    result = {}
    for k in _APPEARANCE_KEYS:
        if k in state:
            result[k] = copy.deepcopy(state[k])
    return result


def apply_appearance(state, preset_data):
    """Применяет пресет оформления к STATE."""
    import copy
    for k, v in preset_data.items():
        if k in _APPEARANCE_KEYS:
            state[k] = copy.deepcopy(v)


def load_appearance_presets():
    """Загружает пресеты из файла."""
    from dbd_constants import APPEARANCE_PRESETS_FILE
    if os.path.exists(APPEARANCE_PRESETS_FILE):
        try:
            with open(APPEARANCE_PRESETS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {}


def save_appearance_presets(presets):
    """Сохраняет пресеты в файл."""
    from dbd_constants import APPEARANCE_PRESETS_FILE
    tmp = APPEARANCE_PRESETS_FILE + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(presets, f, ensure_ascii=False, indent=2)
        os.replace(tmp, APPEARANCE_PRESETS_FILE)
    except Exception as e:
        print(f"Ошибка сохранения пресетов: {e}")

