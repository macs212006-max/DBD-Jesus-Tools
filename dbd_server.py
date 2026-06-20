"""
DBD Match Scoreboard — WS/HTTP серверы, broadcast.
match_widget.html отдаётся из памяти (встроен в dbd_widget.py).
"""
import asyncio
import json
import os
import socket
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from dbd_constants import WS_HOST, WS_PORT, HTTP_PORT, BASE_DIR, active_icons_dir

try:
    import websockets
except ImportError:
    websockets = None

CONNECTED = set()
ASYNC_LOOP = None

WS_ERROR = None
HTTP_ERROR = None

_get_ws_message = None
_get_state = None
_show_error = None
_icons_data = {}  # {filename: bytes} — загружается при старте


def init_server(get_state_fn, build_ws_msg_fn, show_error_fn=None):
    global _get_state, _get_ws_message, _show_error
    _get_state = get_state_fn
    _get_ws_message = build_ws_msg_fn
    _show_error = show_error_fn


def load_icons():
    """Загружает иконки в память и распаковывает во временную папку."""
    global _icons_data
    import base64
    try:
        from dbd_icons import ICONS_B64
        _icons_data = {
            name: base64.b64decode(b64)
            for name, b64 in ICONS_B64.items()
        }
        print(f"[OK] Загружено иконок: {len(_icons_data)}")
        slasher = [k for k in _icons_data if 'Slasher' in k]
        print(f"[OK] Slasher keys: {slasher}")

        # Сбрасываем кэш и принудительно распаковываем иконки
        # чтобы App.killer_map нашёл все иконки включая новые
        try:
            import dbd_icons as _di
            _di._temp_icons_dir = None
            from dbd_icons import get_icons_dir
            icons_dir = get_icons_dir()
            print(f"[OK] Иконки в папке: {icons_dir}")
        except Exception:
            pass

    except ImportError:
        import os
        from dbd_constants import active_icons_dir
        state = _get_state() if _get_state else {}
        icons_dir = active_icons_dir(state)
        if os.path.isdir(icons_dir):
            for fn in os.listdir(icons_dir):
                fp = os.path.join(icons_dir, fn)
                if os.path.isfile(fp):
                    with open(fp, "rb") as f:
                        _icons_data[fn] = f.read()
            print(f"[OK] Загружено иконок с диска: {len(_icons_data)}")
        else:
            print("[WARN] Папка иконок не найдена")
    except Exception as e:
        print(f"[WARN] Ошибка загрузки иконок: {e}")
def check_port(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(1)
        try:
            s.bind((WS_HOST, port))
            return True
        except OSError:
            return False


def check_ports_available():
    busy = []
    if not check_port(WS_PORT):
        busy.append(WS_PORT)
    if not check_port(HTTP_PORT):
        busy.append(HTTP_PORT)
    return busy


async def ws_handler(websocket):
    CONNECTED.add(websocket)
    try:
        msg = _get_ws_message()
        await websocket.send(msg)
        async for _ in websocket:
            pass
    except Exception:
        pass
    finally:
        CONNECTED.discard(websocket)


async def broadcast():
    if not CONNECTED:
        return
    msg = _get_ws_message()
    await asyncio.gather(
        *(ws.send(msg) for ws in list(CONNECTED)), return_exceptions=True
    )


def push_update():
    from dbd_state import save_state
    state = _get_state() if _get_state else {}
    save_state(state)
    if ASYNC_LOOP is not None:
        try:
            asyncio.run_coroutine_threadsafe(broadcast(), ASYNC_LOOP)
        except Exception as e:
            print("Ошибка broadcast:", e)


def start_ws_server():
    global ASYNC_LOOP, WS_ERROR
    if websockets is None:
        WS_ERROR = "websockets не установлен"
        if _show_error:
            _show_error("WebSocket", WS_ERROR)
        return

    async def _run():
        global ASYNC_LOOP
        ASYNC_LOOP = asyncio.get_running_loop()
        async with websockets.serve(ws_handler, WS_HOST, WS_PORT):
            await asyncio.Future()

    try:
        asyncio.run(_run())
    except OSError:
        WS_ERROR = f"Порт {WS_PORT} занят"
        if _show_error:
            _show_error("WebSocket", f"Порт {WS_PORT} занят.\n\nЗакройте другую копию программы и перезапустите.")
    except Exception as e:
        WS_ERROR = str(e)
        print("Ошибка WebSocket-сервера:", e)


# ---------------------------------------------------------------------------
# HTTP-сервер — отдаёт виджет из памяти, иконки с диска
# ---------------------------------------------------------------------------

def _guess_mime(path):
    ext = os.path.splitext(path)[1].lower()
    return {
        ".html": "text/html; charset=utf-8",
        ".css":  "text/css",
        ".js":   "application/javascript",
        ".png":  "image/png",
        ".jpg":  "image/jpeg",
        ".jpeg": "image/jpeg",
        ".gif":  "image/gif",
        ".webp": "image/webp",
        ".ico":  "image/x-icon",
        ".svg":  "image/svg+xml",
        ".ttf":  "font/ttf",
        ".otf":  "font/otf",
        ".woff": "font/woff",
        ".woff2":"font/woff2",
        ".json": "application/json",
    }.get(ext, "application/octet-stream")


class WidgetHandler(BaseHTTPRequestHandler):

    def do_GET(self):
        path = self.path.split("?", 1)[0]

        # Виджет — отдаём из памяти
        if path in ("/", "/match_widget.html", "/widget.html"):
            self._serve_widget()
            return

        # Встроенные иконки (state.icons_dir не задан)
        if path.startswith("/icons/"):
            rel = path[len("/icons/"):].lstrip("/")
            self._serve_icon_builtin(rel)
            return

        # Пользовательские иконки (state.icons_dir задан)
        if path.startswith("/custom_icons/"):
            rel = path[len("/custom_icons/"):].lstrip("/")
            state = _get_state() if _get_state else {}
            file_path = os.path.join(active_icons_dir(state), rel)
            self._serve_file(file_path)
            return

        # Фоновые изображения
        if path.startswith("/backgrounds/"):
            rel = path[len("/backgrounds/"):].lstrip("/")
            file_path = os.path.join(BASE_DIR, "assets", "backgrounds", rel)
            self._serve_file(file_path)
            return

        # Шрифты
        if path.startswith("/fonts/"):
            rel = path[len("/fonts/"):].lstrip("/")
            file_path = os.path.join(BASE_DIR, "assets", "fonts", rel)
            self._serve_file(file_path)
            return

        # Всё остальное — 404
        self.send_error(404, "Not found")

    def _serve_widget(self):
        try:
            from dbd_widget import get_widget_html
            html = get_widget_html().encode("utf-8")
        except Exception as e:
            self.send_error(500, f"Widget error: {e}")
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(html)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(html)

    def _serve_icon_builtin(self, filename):
        """Отдаёт встроенную иконку из предзагруженного словаря."""
        try:
            if not _icons_data or filename not in _icons_data:
                self.send_error(404, "Icon not found")
                return
            data = _icons_data[filename]
        except Exception as e:
            self.send_error(500, f"Icon error: {e}")
            return
        mime = _guess_mime(filename)
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "max-age=3600")
        self.end_headers()
        self.wfile.write(data)

    def _serve_file(self, file_path):
        if not os.path.isfile(file_path):
            self.send_error(404, "File not found")
            return
        try:
            with open(file_path, "rb") as f:
                data = f.read()
        except Exception:
            self.send_error(500, "Read error")
            return
        mime = _guess_mime(file_path)
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args, **kwargs):
        pass


def start_http_server():
    global HTTP_ERROR
    try:
        httpd = HTTPServer((WS_HOST, HTTP_PORT), WidgetHandler)
        httpd.serve_forever()
    except OSError:
        HTTP_ERROR = f"Порт {HTTP_PORT} занят"
        if _show_error:
            _show_error("HTTP", f"Порт {HTTP_PORT} занят.\n\nЗакройте другую копию программы и перезапустите.")
    except Exception as e:
        HTTP_ERROR = str(e)
        print("Ошибка HTTP-сервера:", e)
