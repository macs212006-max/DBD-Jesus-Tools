"""
DBD Jesus Tools v. 1.0
by wydeka & Monroe

Точка входа. Запускает WS-сервер (:8766), HTTP-сервер (:8767) и UI.

Для распространения нужно только:
  DBD_Match_Scoreboard.exe  (или match_server.py)
  assets\icons\             (иконки убийц)
  assets\backgrounds\       (фоны, опционально)
"""
import sys
import threading
import tkinter as tk
from tkinter import messagebox

from dbd_strings import _set_state_getter
from dbd_server import start_ws_server, start_http_server, init_server, check_ports_available, load_icons
from dbd_app import App, STATE, _build_ws_message
from dbd_constants import WS_PORT, HTTP_PORT
# Явный импорт dbd_icons чтобы Nuitka включила его в сборку
try:
    import dbd_icons  # noqa: F401
except ImportError:
    pass


def show_server_error(server_type, message):
    try:
        messagebox.showerror(f"Ошибка сервера — {server_type}", message)
    except Exception:
        print(f"[ERROR] {server_type}: {message}")


def main():
    _set_state_getter(lambda: STATE)

    # Проверяем порты до запуска
    busy_ports = check_ports_available()
    if busy_ports:
        root_check = tk.Tk()
        root_check.withdraw()
        ports_str = " и ".join(str(p) for p in busy_ports)
        messagebox.showerror(
            "DBD Jesus Tools — Ошибка запуска",
            f"Порт{'ы' if len(busy_ports) > 1 else ''} {ports_str} уже "
            f"{'заняты' if len(busy_ports) > 1 else 'занят'}.\n\n"
            f"Скорее всего программа уже запущена.\n"
            f"Закройте другую копию и попробуйте снова."
        )
        root_check.destroy()
        sys.exit(1)

    init_server(lambda: STATE, _build_ws_message, show_server_error)

    # Загружаем иконки в память до запуска серверов
    load_icons()

    threading.Thread(target=start_ws_server, daemon=True).start()
    threading.Thread(target=start_http_server, daemon=True).start()

    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
