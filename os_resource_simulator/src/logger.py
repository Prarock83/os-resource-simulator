"""Centralized activity logging for the OS Resource-Management Simulator."""

from __future__ import annotations

import logging
from collections import deque
from datetime import datetime
from pathlib import Path
from typing import Deque, Dict, List

LOG_DIR = Path(__file__).resolve().parent.parent / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)
LOG_FILE = LOG_DIR / "simulator.log"


class ActivityLogger:
    """Thread-safe activity logger storing entries to file and an in-memory buffer."""

    def __init__(self, max_entries: int = 300) -> None:
        self._entries: Deque[Dict[str, str]] = deque(maxlen=max_entries)
        self._logger = logging.getLogger("OSResourceSim")
        self._logger.setLevel(logging.INFO)
        if not self._logger.handlers:
            fh = logging.FileHandler(LOG_FILE, encoding="utf-8")
            formatter = logging.Formatter(
                "%(asctime)s | %(levelname)s | %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S",
            )
            fh.setFormatter(formatter)
            self._logger.addHandler(fh)

    def log(self, module: str, action: str, status: str = "INFO", detail: str = "") -> Dict[str, str]:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        entry = {
            "timestamp": timestamp,
            "module": module,
            "action": action,
            "status": status.upper(),
            "detail": detail,
        }
        self._entries.appendleft(entry)
        msg = f"[{module}] {action}" + (f" - {detail}" if detail else "")
        level = status.upper()
        if level == "ERROR":
            self._logger.error(msg)
        elif level == "WARNING":
            self._logger.warning(msg)
        else:
            self._logger.info(msg)
        return entry

    def get_recent(self, limit: int = 50) -> List[Dict[str, str]]:
        return list(self._entries)[:limit]

    def clear(self) -> None:
        self._entries.clear()
        self.log("SYSTEM", "Activity log cleared", "INFO")


activity_logger = ActivityLogger()
