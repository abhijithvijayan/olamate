"""Start/stop OlaMate's telemetry collector from the local connection UI."""

import os
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = Path(os.environ.get("DB_PATH") or ROOT / "olamate.db")
_process: subprocess.Popen | None = None
_ip: str | None = None


def _telemetry_is_fresh() -> bool:
    if not DB_PATH.is_file():
        return False
    try:
        with sqlite3.connect(DB_PATH, timeout=1) as conn:
            row = conn.execute("SELECT MAX(timestamp) FROM telemetry").fetchone()
        return bool(row and row[0] and time.time() - float(row[0]) < 8)
    except sqlite3.Error:
        return False


def start(ip: str) -> bool:
    """Start a managed collector unless telemetry is already arriving."""
    global _process, _ip
    if _process is not None and _process.poll() is None:
        if _ip == ip:
            return False
        _process.terminate()
        try:
            _process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            _process.kill()
    elif _process is None and _telemetry_is_fresh():
        return False

    env = os.environ.copy()
    env["SCOOTER_IP"] = ip
    env["DB_PATH"] = str(DB_PATH)
    _process = subprocess.Popen(
        [sys.executable, "-m", "collector.main"],
        cwd=ROOT,
        env=env,
    )
    _ip = ip
    return True


def stop() -> None:
    global _process, _ip
    if _process is not None and _process.poll() is None:
        _process.terminate()
        try:
            _process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            _process.kill()
    _process = None
    _ip = None
