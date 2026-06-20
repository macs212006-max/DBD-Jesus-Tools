"""
DBD Match Scoreboard — Винстрик: данные, логика, WR/PB.
"""
import json
import os
import uuid
from datetime import datetime
from dbd_constants import WINSTREAK_FILE, localize_killer, active_icons_dir, build_killer_map

SURVIVOR_ICON = "Survivor.png"

def empty_winstreak(name="", side="killer", killer="", world_record=0):
    import datetime
    return {
        "id": datetime.datetime.now().strftime("%Y%m%d%H%M%S%f"),
        "name": name,
        "side": side,          # "killer" | "survivor"
        "killer": killer,
        "world_record": world_record,
        "current_score": 0,
        "personal_best": 0,
        "attempts": [],        # [{"date": "...", "score": N}]
    }


_KILLER_RENAMES = {
    "The Yerkes":        "The Good Guy",
    "The Dracula":       "The Dark Lord",
    "The Master Mind":   "The Mastermind",
    "The MasterMind":    "The Mastermind",
    "The SkullMerchant": "The Skull Merchant",
}


def load_winstreaks():
    if os.path.exists(WINSTREAK_FILE):
        try:
            with open(WINSTREAK_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            # Миграция старых имён убийц
            changed = False
            for streak in data.get("streaks", []):
                old = streak.get("killer", "")
                new = _KILLER_RENAMES.get(old, old)
                if new != old:
                    streak["killer"] = new
                    changed = True
            if changed:
                save_winstreaks(data)
            return data
        except Exception:
            pass
    return {"streaks": [], "active_id": None}


def save_winstreaks(data):
    tmp = WINSTREAK_FILE + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, WINSTREAK_FILE)
    except Exception as e:
        print("Ошибка сохранения винстриков:", e)
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
        except Exception:
            pass


def get_active_streak(data):
    if not data["streaks"] or data["active_id"] is None:
        return None
    for s in data["streaks"]:
        if s["id"] == data["active_id"]:
            return s
    return data["streaks"][0] if data["streaks"] else None


WS_LABELS = {
    "ru": {
        "short": ("МР", "ЛП"),
        "full":  ("Мировой Рекорд", "Лучший предыдущий"),
        "lower": ("мировой рекорд", "лучший предыдущий"),
    },
    "en": {
        "short": ("WR", "PB"),
        "full":  ("World Record", "Previous Best"),
        "lower": ("world record", "previous best"),
    },
}


def _ws_label(which, lang, style):
    lang_key = "ru" if lang == "ru" else "en"
    style_key = style if style in ("short", "full", "lower") else "short"
    wr, pb = WS_LABELS[lang_key][style_key]
    return wr if which == "wr" else pb


def winstreak_with_derived(data, state):
    """Собирает данные для отправки в виджет в режиме винстрика."""
    streak = get_active_streak(data)
    lang = state.get("language", "ru")

    if not streak:
        return {
            "overlay_mode": "winstreak",
            "no_streak": True,
            "language": lang,
        }

    icons_dir = active_icons_dir(state)
    killer_map = build_killer_map(icons_dir)

    if streak["side"] == "killer":
        icon = killer_map.get(streak["killer"], "")
        display_name = localize_killer(streak["killer"], lang) if streak["killer"] else ""
    else:
        icon = SURVIVOR_ICON
        display_name = "Survivor"

    return {
        "overlay_mode": "winstreak",
        "no_streak": False,
        "streak_name": streak["name"],
        "side": streak["side"],
        "killer": streak["killer"],
        "killer_display": display_name,
        "active_killer_icon": icon,
        "icons_dir": state.get("icons_dir", ""),
        "current_score": streak["current_score"],
        "personal_best": streak["personal_best"],
        "world_record": streak["world_record"],
        "language": lang,
        "label_case": state.get("label_case", "title"),
        "background": state.get("background", {}),
        "portrait": state.get("portrait", {}),
        "icon_style": state.get("icon_style", {}),
        "icon_inherit_card_bg": state.get("icon_inherit_card_bg", False),
        "card_shadow": state.get("card_shadow", {}),
        "text_scale": state.get("text_scale", {}),
        "wincon_style": state.get("wincon_style", {}),
        "rotation_height": state.get("rotation_height", 46),
        "comments": state.get("comments", []),
        "show_all_killers": False,
        "show_picks": False,
        "tournament_killers": [],
        "pick_label": "",
        "killers_label": "",
        "wr_label": _ws_label("wr", lang, state.get("ws_label_style", "short")),
        "pb_label": _ws_label("pb", lang, state.get("ws_label_style", "short")),
        "rotation_plate_hidden": state.get("rotation_plate_hidden", False),
        "rotation_plate_hidden_ws_only": state.get("rotation_plate_hidden_ws_only", False),
        "ws_style": state.get("ws_style", {}),
        "ws_text_scale": state.get("ws_text_scale", {}),
        "portrait_scale": state.get("portrait_scale", 1.0),
        "ws_label_font": state.get("ws_label_font", {}),
        "render_scale": state.get("render_scale", 1),
        "portrait_overlay": state.get("portrait_overlay", {}),
        "bg_image_cover_portrait": state.get("bg_image_cover_portrait", False),
        "background_gradient": state.get("background_gradient", {}),
        "widget_width": state.get("widget_width", 600),
    }


def generate_ws_broadcast(state, ws_data):
    """Выбирает что отправить в виджет в зависимости от режима."""
    mode = state.get("overlay_mode", "tournament")
    if mode == "winstreak":
        return json.dumps(ws_data)
    return json.dumps(with_derived(state))



# ---------------------------------------------------------------------------
# Wincon — градация результатов и вычисление
# ---------------------------------------------------------------------------

WINCON_SCALE = [
    "4k5", "4k4", "4k3", "4k2", "4k1", "4k0",
    "11s",
    "10s",
    "9s 4f", "9s 3f",
    "8s 4f", "8s 3f",
    "7s 4f", "7s 3f",
    "6s 4f", "6s 3f", "6s 2f",
    "5s 4f", "5s 3f", "5s 2f",
    "4s 4f", "4s 3f", "4s 2f",
    "3s 3f", "3s 2f", "3s 1f",
    "2s 2f", "2s 1f",
    "1s",
    "0s",
]

TIE_CONDITION = "Tie condition"


def compute_wincon(result_str):
    """Вычисляет винкон для обеих сторон на основе результата первого матча.

    Returns dict:
        killer_wincon  — что нужно команде на убийце (вверх по шкале от result)
        survivor_wincon — что нужно команде на выживших (вниз по шкале от result)
    """
    result = (result_str or "").strip()
    if not result or result not in WINCON_SCALE:
        return {"killer_wincon": "", "survivor_wincon": ""}

    idx = WINCON_SCALE.index(result)

    # Убийца — нужно хуже для выживших → вверх (меньший индекс)
    if idx == 0:
        killer_wc = TIE_CONDITION
    else:
        killer_wc = WINCON_SCALE[idx - 1]

    # Выживший — нужно лучше для выживших → вниз (больший индекс)
    if idx == len(WINCON_SCALE) - 1:
        survivor_wc = TIE_CONDITION
    else:
        survivor_wc = WINCON_SCALE[idx + 1]

    return {"killer_wincon": killer_wc, "survivor_wincon": survivor_wc}


