"""
DBD Match Scoreboard — derive: вычисление производных данных для виджета.
"""
import json
from dbd_constants import localize_killer, active_icons_dir, build_killer_map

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


def format_wincon(side, language):
    if side["full_wipe"]:
        if language == "ru":
            return f"4K · {side['gens']} ген."
        return f"4K · {side['gens']} gens"
    if language == "ru":
        return f"{side['stages']}С · {side['fresh']}Ф"
    return f"{side['stages']}S · {side['fresh']}F"


def derive(state):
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
    match_ended_available = (
        bo > 0 and state.get("match_started", False) and len(sets) > 0
    )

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
    d = derive(state)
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




def scrims_with_derived(state):
    """Данные для виджета в режиме Скримы/Паги."""
    lang = state.get("language", "ru")
    sc = state.get("scrims", {})
    icons_dir = active_icons_dir(state)
    killer_map = build_killer_map(icons_dir)
    killer = sc.get("killer", "")
    icon = killer_map.get(killer, "")
    killer_display = localize_killer(killer, lang)

    # Вычисляем отображаемый формат
    fmt_type = sc.get("format_type", "killer")
    pugs = sc.get("pugs", False)
    if fmt_type == "killer":
        game_format = "Killer Scrims"
    else:
        game_format = "Survivor Scrims" + (" · Pugs" if pugs else "")

    return {
        "overlay_mode": "scrims",
        "game_format": game_format,
        "balance": sc.get("balance", ""),
        "opponent": sc.get("opponent", ""),
        "killer": killer,
        "killer_display": killer_display,
        "active_killer_icon": icon,
        "player_nick": sc.get("player_nick", ""),
        "show_overlay": sc.get("show_overlay", True),
        "language": lang,
        "icons_dir": state.get("icons_dir", ""),
        "background": state.get("background", {}),
        "portrait": state.get("portrait", {}),
        "portrait_overlay": state.get("portrait_overlay", {}),
        "icon_style": state.get("icon_style", {}),
        "icon_inherit_card_bg": state.get("icon_inherit_card_bg", False),
        "card_shadow": state.get("card_shadow", {}),
        "scrims_style": state.get("scrims_style", {}),
        "scrims_text_scale": state.get("scrims_text_scale", {}),
        "portrait_scale": state.get("portrait_scale", 1.0),
        "render_scale": 1,
        "widget_width": state.get("widget_width", 600),
        "rotation_plate_width": state.get("rotation_plate_width", 100),
        "background_gradient": state.get("background_gradient", {}),
        "custom_font": state.get("custom_font", {}),
        "rotation_height": state.get("rotation_height", 46),
        "rotation_plate_hidden": state.get("rotation_plate_hidden", False),
        "rotation_plate_hidden_scrims_only": state.get("rotation_plate_hidden_scrims_only", False),
        "comments": state.get("comments", []),
        "show_all_killers": False,
        "show_picks": False,
        "tournament_killers": [],
        "bg_image_cover_portrait": state.get("bg_image_cover_portrait", False),
        "pick_label": "",
        "killers_label": "",
        "scrims_vs_label": "против" if lang == "ru" else "vs",
    }


