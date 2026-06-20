"""
DBD Match Scoreboard — константы, пути, словарь убийц.
"""
import os
import re

WS_HOST = "localhost"
WS_PORT = 8766
HTTP_PORT = 8767

import sys

def _get_base_dir():
    # Nuitka --onefile: __file__ указывает во временную папку распаковки.
    # sys.argv[0] или sys.executable указывают на реальный .exe.
    # Nuitka устанавливает __compiled__ когда код скомпилирован.
    if getattr(sys, "frozen", False):
        # PyInstaller
        return os.path.dirname(sys.executable)
    if "__compiled__" in dir():
        # Nuitka -- используем путь к .exe
        return os.path.dirname(os.path.abspath(sys.argv[0]))
    # Обычный запуск через Python
    return os.path.dirname(os.path.abspath(__file__))

BASE_DIR = _get_base_dir()
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
BUILTIN_ICONS_DIR = os.path.join(ASSETS_DIR, "icons")
BG_DIR = os.path.join(ASSETS_DIR, "backgrounds")
STATE_FILE = os.path.join(BASE_DIR, "match_state.json")
PRESETS_FILE = os.path.join(BASE_DIR, "team_presets.json")
HISTORY_FILE = os.path.join(BASE_DIR, "match_history.json")
APPEARANCE_PRESETS_FILE = os.path.join(BASE_DIR, "appearance_presets.json")
WINSTREAK_FILE = os.path.join(BASE_DIR, "winstreak_data.json")

os.makedirs(BUILTIN_ICONS_DIR, exist_ok=True)
os.makedirs(BG_DIR, exist_ok=True)

ICON_PATTERN = re.compile(r"^(?:.*_)?K\d+_The(.+)_Portrait\.(png|jpe?g|gif|webp)$", re.IGNORECASE)
MAX_ROSTER = 12

KILLER_RU = {
    "The Animatronic": "Аниматроник",
    "The Artist": "Художница",
    "The Blight": "Мор",
    "The Cannibal": "Каннибал",
    "The Cenobite": "Сенобит",
    "The Clown": "Клоун",
    "The Deathslinger": "Стрелок",
    "The Demogorgon": "Демогоргон",
    "The Doctor": "Доктор",
    "The Dark Lord": "Тёмный властелин",
    "The Dredge": "Грязь",
    "The Executioner": "Палач",
    "The First": "Первый",
    "The Ghostface": "Гоуст Фейс",
    "The Ghoul": "Гуль",
    "The Hag": "Ведьма",
    "The Hillbilly": "Деревенщина",
    "The Houndmaster": "Егерь",
    "The Huntress": "Охотница",
    "The Knight": "Рыцарь",
    "The Krasue": "Красу",
    "The Legion": "Легион",
    "The Lich": "Лич",
    "The Mastermind": "Кукловод",
    "The Nemesis": "Немезис",
    "The Nightmare": "Кошмар",
    "The Nurse": "Медсестра",
    "The Oni": "Они",
    "The Onryo": "Онрё",
    "The Pig": "Свинья",
    "The Plague": "Чума",
    "The Shape": "Тень",
    "The Skull Merchant": "Торговка Черепами",
    "The Singularity": "Сингулярность",
    "The Spirit": "Дух",
    "The Trapper": "Траппер",
    "The Trickster": "Трюкач",
    "The Twins": "Близнецы",
    "The Unknown": "Неведомое",
    "The Slasher": "Рубака",
    "The Wraith": "Призрак",
    "The Xenomorph": "Ксеноморф",
    "The Good Guy": "Хороший парень",
}


def localize_killer(name, language):
    if language == "ru":
        return KILLER_RU.get(name, name)
    return name


# Переименования: как имя выглядит в файле -> правильное отображаемое имя
KILLER_NAME_FIXES = {
    "The MasterMind":   "The Mastermind",
    "Slasher":          "The Slasher",
    "The Yerkes":       "The Good Guy",
    "The Dracula":      "The Dark Lord",
    "The SkullMerchant": "The Skull Merchant",
}


# Паттерн для файлов без "The" в имени (например T_UI_K43_Slasher_Portrait.png)
ICON_PATTERN_ALT = re.compile(
    r"^(?:T_UI_)?K\d+_([A-Za-z][A-Za-z0-9]*)_Portrait\.(png|jpe?g|gif|webp)$",
    re.IGNORECASE
)


def _map_filename(fn):
    """Извлекает display_name из имени файла иконки. Возвращает None если не подходит."""
    m = ICON_PATTERN.match(fn)
    if m:
        raw = m.group(1).replace("_", " ")
        display = f"The {raw}"
        return KILLER_NAME_FIXES.get(display, display)
    m2 = ICON_PATTERN_ALT.match(fn)
    if m2:
        raw = m2.group(1)
        display_the = f"The {raw}"
        return KILLER_NAME_FIXES.get(raw, KILLER_NAME_FIXES.get(display_the, display_the))
    return None


def build_killer_map(icons_dir=None):
    """Возвращает {display_name: filename}.
    Если icons_dir не задан или пуст — строит из встроенных ICONS_B64."""
    result = {}

    # Сначала пробуем из ICONS_B64 (встроенные — всегда актуальны)
    try:
        from dbd_icons import ICONS_B64
        for fn in sorted(ICONS_B64.keys()):
            display = _map_filename(fn)
            if display and display not in result:
                result[display] = fn
        if result:
            return result
    except ImportError:
        pass

    # Fallback: читаем из папки на диске
    if icons_dir and os.path.isdir(icons_dir):
        for fn in sorted(os.listdir(icons_dir)):
            display = _map_filename(fn)
            if display and display not in result:
                result[display] = fn

    return result


def active_icons_dir(state):
    """Возвращает папку с иконками.
    Если пользователь указал свою — используем её.
    Иначе — встроенные иконки из dbd_icons.py."""
    custom = state.get("icons_dir", "")
    if custom and os.path.isdir(custom):
        return custom
    # Встроенные иконки
    try:
        from dbd_icons import get_icons_dir
        return get_icons_dir()
    except ImportError:
        pass
    # Запасной вариант — папка рядом с программой
    return BUILTIN_ICONS_DIR
