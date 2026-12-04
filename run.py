"""Start MailForensics locally:  python run.py

* Reads settings from .env (copy .env.example to .env).
* Uses MF_PORT (default 8765). If that port is busy or blocked by Windows
  (WinError 10013, common with Hyper-V / WSL port reservations), it automatically
  tries the next free port and prints the address to open.
* Set MF_OPEN_BROWSER=1 to open the browser automatically (start.bat does this).
"""
from __future__ import annotations

import os
import socket
import threading
import webbrowser

import uvicorn

from app.config import load_dotenv  # loads .env BEFORE the port is read

HOST = "127.0.0.1"  # localhost only: this is a local lab system, never exposed to the network
FALLBACK_PORTS = [8765, 8080, 5050, 9123, 18765, 28765]


def port_is_free(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind((HOST, port))
            return True
        except OSError:
            return False


def choose_port() -> int:
    try:
        preferred = int(os.environ.get("MF_PORT", "8765"))
    except ValueError:
        preferred = 8765
    for port in [preferred] + [p for p in FALLBACK_PORTS if p != preferred]:
        if port_is_free(port):
            if port != preferred:
                print(f"Port {preferred} is busy or blocked on this computer; using port {port} instead.")
            return port
    raise SystemExit("No free port found. Set MF_PORT in .env to a free port number (e.g. 9500).")


def main() -> None:
    load_dotenv()
    port = choose_port()
    url = f"http://{HOST}:{port}"
    print("\n" + "=" * 60 + f"\n  MailForensics is starting:  {url}\n  Press Ctrl+C to stop.\n" + "=" * 60 + "\n")
    if os.environ.get("MF_OPEN_BROWSER", "").strip().lower() in {"1", "true", "yes"}:
        threading.Timer(2.0, lambda: webbrowser.open(url)).start()
    uvicorn.run("app.main:create_app", factory=True, host=HOST, port=port, log_level="info")


if __name__ == "__main__":
    main()
