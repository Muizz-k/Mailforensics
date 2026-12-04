"""Startup helpers: port fallback (Windows WinError 10013 case) and data-directory resolution."""
import socket

import run
from app.config import BASE_DIR, Settings


def test_busy_preferred_port_falls_back(monkeypatch):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as blocker:
        blocker.bind(("127.0.0.1", 0))
        blocker.listen()
        busy = blocker.getsockname()[1]
        monkeypatch.setenv("MF_PORT", str(busy))
        chosen = run.choose_port()
        assert chosen != busy and run.port_is_free(chosen)


def test_relative_data_dir_is_inside_project(monkeypatch, tmp_path):
    monkeypatch.setenv("MF_DATA_DIR", "instance")
    monkeypatch.chdir(tmp_path)            # start from a different folder
    assert Settings().data_dir == BASE_DIR / "instance"
