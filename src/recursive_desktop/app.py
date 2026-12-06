"""Recursive desktop entry — native window or browser around the local runner."""

from __future__ import annotations

import argparse
import socket
import threading
import time
import webbrowser

from recursive_desktop.server import make_server
from recursive_desktop.store import app_data_dir, load_settings, save_settings


def _free_port(preferred: int = 8765) -> int:
    for port in range(preferred, preferred + 40):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            try:
                sock.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    return preferred


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Recursive desktop research runner")
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--project", help="Default project directory")
    parser.add_argument("--browser", action="store_true", help="Use the system browser")
    args = parser.parse_args(argv)

    settings = load_settings()
    if args.project:
        settings["project_dir"] = args.project
        save_settings(settings)
    elif not settings.get("project_dir"):
        # Default to the Recursive checkout when launched from source.
        from pathlib import Path
        here = Path(__file__).resolve().parents[2]
        if (here / "lessons" / "mini_world.py").exists():
            settings["project_dir"] = str(here)
            save_settings(settings)

    port = args.port or _free_port(8765)
    server = make_server("127.0.0.1", port)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    url = f"http://127.0.0.1:{port}/"
    print(f"Recursive desktop → {url}")
    print(f"App data → {app_data_dir()}")

    if args.browser:
        webbrowser.open(url)
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            server.shutdown()
        return

    try:
        import webview
    except ImportError:
        print("pywebview not installed; opening the system browser. uv sync --extra desktop")
        webbrowser.open(url)
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            server.shutdown()
        return

    webview.create_window("Recursive", url, width=1280, height=860, min_size=(900, 600))
    webview.start()
    server.shutdown()


if __name__ == "__main__":
    main()
