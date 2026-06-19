"""
DBD Match Scoreboard — история матчей, экспорт.
"""
import json
import os
from datetime import datetime
from dbd_constants import HISTORY_FILE, BASE_DIR
from dbd_derive import derive

def load_history():
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                raw = f.read().strip()
            if raw:
                data = json.loads(raw)
                if isinstance(data, list):
                    return data
        except (json.JSONDecodeError, ValueError):
            broken = HISTORY_FILE + ".broken"
            try:
                os.replace(HISTORY_FILE, broken)
                print(f"[WARN] История повреждена, перемещена в {broken}")
            except Exception:
                pass
        except Exception:
            pass
    return []


def save_history(history):
    tmp = HISTORY_FILE + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(history, f, ensure_ascii=False, indent=2)
        os.replace(tmp, HISTORY_FILE)
    except Exception as e:
        print("Ошибка сохранения истории:", e)
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
        except Exception:
            pass


def make_history_entry(state):
    """Создаёт снэпшот завершённого матча для сохранения в историю."""
    import datetime
    now = datetime.datetime.now()
    d = derive(state)
    sets_played = [s for s in state["sets"] if s.get("winner") in ("a", "b")]
    return {
        "datetime_auto": now.strftime("%d.%m.%Y %H:%M"),
        "datetime_display": now.strftime("%d.%m.%Y %H:%M"),
        "match_time_custom": "",
        "tournament": state.get("tournament", ""),
        "team_a": state["teams"]["a"]["name"],
        "team_b": state["teams"]["b"]["name"],
        "score_a": d["score_a"],
        "score_b": d["score_b"],
        "sets": [
            {
                "killer": s.get("killer", ""),
                "picked_by": s.get("picked_by"),
                "first": s.get("first", "a"),
                "winner": s.get("winner"),
                "replay": s.get("replay", False),
                "a": {
                    "player": s["a"].get("player", ""),
                    "full_wipe": s["a"].get("full_wipe", False),
                    "stages": s["a"].get("stages", 0),
                    "fresh": s["a"].get("fresh", 0),
                    "gens": s["a"].get("gens", 0),
                    "entered": s["a"].get("entered", False),
                },
                "b": {
                    "player": s["b"].get("player", ""),
                    "full_wipe": s["b"].get("full_wipe", False),
                    "stages": s["b"].get("stages", 0),
                    "fresh": s["b"].get("fresh", 0),
                    "gens": s["b"].get("gens", 0),
                    "entered": s["b"].get("entered", False),
                },
            }
            for s in sets_played
        ],
    }


def _ordinal(n):
    """12 -> '12th', 1 -> '1st' и т.д."""
    if 11 <= n % 100 <= 13:
        return f"{n}th"
    return f"{n}{['th','st','nd','rd','th'][min(n % 10, 4)]}"


MONTH_NAMES = ["January","February","March","April","May","June",
               "July","August","September","October","November","December"]


def format_date(dt_str, fmt):
    """dt_str: 'DD.MM.YYYY HH:MM', fmt: 'numeric'|'text'"""
    try:
        parts = dt_str.split(" ")
        date_part, time_part = parts[0], parts[1] if len(parts) > 1 else ""
        d, m, y = date_part.split(".")
        d, m = int(d), int(m)
        if fmt == "text":
            date_formatted = f"{_ordinal(d)} {MONTH_NAMES[m-1]} {y}"
        else:
            date_formatted = date_part
        return f"{date_formatted} {time_part}".strip()
    except Exception:
        return dt_str


# ---------------------------------------------------------------------------
# Данные режима Винстрик
# ---------------------------------------------------------------------------

SURVIVOR_ICON = "survivor.png"


def generate_export_text(entry, settings):
    """Генерирует текст результата матча для публикации в Discord."""
    lines = []
    bar_top = "¯" * 44
    bar_bot = "_" * 44

    lines.append("```")
    lines.append(bar_top)

    header_parts = []
    if settings.get("include_tournament") and entry.get("tournament"):
        header_parts.append(entry["tournament"])

    dt_raw = entry.get("match_time_custom") or entry.get("datetime_display", "")
    if settings.get("include_datetime") and dt_raw:
        date_fmt = settings.get("date_format", "numeric")
        header_parts.append(format_date(dt_raw, date_fmt))

    if header_parts:
        lines.append("  " + "  ·  ".join(header_parts))

    if settings.get("include_score"):
        a_name = entry["team_a"]
        b_name = entry["team_b"]
        sa = entry["score_a"]
        sb = entry["score_b"]
        winner_name = a_name if sa > sb else (b_name if sb > sa else None)
        lines.append(f"  {a_name}  vs  {b_name}")
        lines.append(bar_bot)
        if winner_name:
            lines.append(f"  Winner: {winner_name}  [{sa} : {sb}]")
    else:
        lines.append(bar_bot)

    a_name = entry["team_a"]
    b_name = entry["team_b"]

    for i, s in enumerate(entry.get("sets", []), 1):
        lines.append("")
        set_header_parts = [f"Set {i}"]

        if settings.get("include_set_details"):
            killer = s.get("killer") or "?"
            set_header_parts.append(killer)
            pb = s.get("picked_by")
            if pb == "a":
                set_header_parts.append(f"Pick: {a_name}")
            elif pb == "b":
                set_header_parts.append(f"Pick: {b_name}")
            else:
                set_header_parts.append("Tiebreaker")
            first = s.get("first", "a")
            first_name = a_name if first == "a" else b_name
            set_header_parts.append(f"First: {first_name}")

        if s.get("replay"):
            set_header_parts.append("[Replay]")

        lines.append("  " + " | ".join(set_header_parts))

        if settings.get("include_results") or settings.get("include_players") or settings.get("include_winner"):
            # Вычисляем максимальную длину имени команды для выравнивания
            max_name = max(len(a_name), len(b_name))

            for side, team_name in (("a", a_name), ("b", b_name)):
                sd = s[side]
                parts_line = []

                player = sd.get("player", "") if settings.get("include_players") else ""
                name_col = f"{team_name}"
                if player:
                    name_col += f"  ({player})"

                result_col = ""
                if settings.get("include_results") and sd.get("entered", False):
                    if sd.get("full_wipe"):
                        result_col = f"4K · {sd['gens']}G"
                    else:
                        result_col = f"{sd['stages']}S · {sd['fresh']}F"

                is_winner = settings.get("include_winner") and s.get("winner") == side

                # Выравниваем имя команды по ширине
                padded = name_col.ljust(max_name + (len(f"  ({player})") if player else 0) + 2)
                row = f"  {padded}"
                if result_col:
                    row += f"  {result_col}"
                if is_winner:
                    row += "  ◄ WIN"

                lines.append(row)

    lines.append("")
    lines.append(bar_bot)
    lines.append("```")
    return "\n".join(lines)




# ---------------------------------------------------------------------------
# WebSocket сервер
# ---------------------------------------------------------------------------

CONNECTED = set()
ASYNC_LOOP = None


WS_DATA = {}   # кэш данных винстрика для broadcast


async def ws_handler(websocket):
    CONNECTED.add(websocket)
    try:
        msg = _build_ws_message()
        await websocket.send(msg)
        async for _ in websocket:
            pass
    except Exception:
        pass
    finally:
        CONNECTED.discard(websocket)


