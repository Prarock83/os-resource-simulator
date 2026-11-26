"""Built-in Python HTTP Server & REST API serving the interactive Web GUI."""

from __future__ import annotations

import json
import mimetypes
import threading
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict
from urllib.parse import urlparse

from .analyzer import load_sample_datasets, run_full_analysis
from .bash_bridge import get_host_telemetry, run_benchmark_script
from .cpu_scheduler import compare_cpu_algorithms, simulate_cpu
from .deadlock_manager import run_bankers_algorithm
from .disk_scheduler import compare_disk_algorithms, simulate_disk
from .logger import activity_logger
from .memory_manager import (
    compare_memory_algorithms,
    simulate_page_replacement,
    simulate_partition_allocation,
)
from .validators import SimulationValidationError

PROJECT_ROOT = Path(__file__).resolve().parent.parent
WEB_DIR = PROJECT_ROOT / "web"


class SimulatorHTTPHandler(BaseHTTPRequestHandler):
    """Serves static GUI assets and JSON simulation endpoints."""

    def log_message(self, format: str, *args: Any) -> None:
        # Suppress noisy stdout HTTP logs; rely on activity_logger
        return

    def _send_json(self, payload: Any, status: int = HTTPStatus.OK) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _read_json_body(self) -> Dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0:
            return {}
        raw = self.rfile.read(length).decode("utf-8")
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise SimulationValidationError("Request body contains invalid JSON.") from exc
        if not isinstance(data, dict):
            raise SimulationValidationError("Request body must be a JSON object.")
        return data

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        try:
            if path == "/api/health":
                self._send_json({"status": "ok", "app": "OSResourceSim"})
                return
            if path == "/api/datasets":
                self._send_json(load_sample_datasets())
                return
            if path == "/api/telemetry":
                self._send_json(get_host_telemetry())
                return
            if path == "/api/logs":
                self._send_json({"logs": activity_logger.get_recent(80)})
                return
            if path == "/api/analyze":
                self._send_json(run_full_analysis(export_files=True))
                return

            # Static files
            rel = "index.html" if path == "/" else path.lstrip("/")
            target = (WEB_DIR / rel).resolve()
            if not str(target).startswith(str(WEB_DIR.resolve())) or not target.is_file():
                self.send_error(HTTPStatus.NOT_FOUND, "File not found")
                return

            mime, _ = mimetypes.guess_type(str(target))
            data = target.read_bytes()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", f"{mime or 'application/octet-stream'}; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        except Exception as exc:
            activity_logger.log("API", f"GET {path} error", "ERROR", str(exc))
            self._send_json({"error": str(exc)}, status=HTTPStatus.INTERNAL_SERVER_ERROR)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        try:
            body = self._read_json_body()

            if path == "/api/cpu":
                res = simulate_cpu(
                    body.get("processes"),
                    algorithm=body.get("algorithm", "FCFS"),
                    quantum=body.get("quantum", 2),
                )
                self._send_json(res)
            elif path == "/api/cpu/compare":
                res = compare_cpu_algorithms(
                    body.get("processes"),
                    quantum=body.get("quantum", 2),
                )
                self._send_json(res)
            elif path == "/api/memory":
                res = simulate_page_replacement(
                    body.get("pages"),
                    body.get("frames"),
                    algorithm=body.get("algorithm", "LRU"),
                )
                self._send_json(res)
            elif path == "/api/memory/compare":
                res = compare_memory_algorithms(
                    body.get("pages"),
                    body.get("frames"),
                )
                self._send_json(res)
            elif path == "/api/memory/partition":
                res = simulate_partition_allocation(
                    body.get("blocks"),
                    body.get("process_sizes"),
                    strategy=body.get("strategy", "FIRST_FIT"),
                )
                self._send_json(res)
            elif path == "/api/deadlock":
                res = run_bankers_algorithm(
                    body.get("available"),
                    body.get("max"),
                    body.get("allocation"),
                    request_pid=body.get("request_pid"),
                    request_vector_raw=body.get("request_vector"),
                )
                self._send_json(res)
            elif path == "/api/disk":
                res = simulate_disk(
                    body.get("requests"),
                    body.get("head"),
                    algorithm=body.get("algorithm", "SCAN"),
                    disk_size=body.get("disk_size", 200),
                    direction=body.get("direction", "up"),
                )
                self._send_json(res)
            elif path == "/api/disk/compare":
                res = compare_disk_algorithms(
                    body.get("requests"),
                    body.get("head"),
                    disk_size=body.get("disk_size", 200),
                    direction=body.get("direction", "up"),
                )
                self._send_json(res)
            elif path == "/api/bash/benchmarks":
                self._send_json(run_benchmark_script())
            elif path == "/api/logs/clear":
                activity_logger.clear()
                self._send_json({"status": "cleared"})
            else:
                self._send_json({"error": f"Unknown endpoint: {path}"}, status=HTTPStatus.NOT_FOUND)

        except SimulationValidationError as exc:
            activity_logger.log("VALIDATION", f"POST {path}", "WARNING", str(exc))
            self._send_json({"error": str(exc)}, status=HTTPStatus.BAD_REQUEST)
        except Exception as exc:
            activity_logger.log("API", f"POST {path} error", "ERROR", str(exc))
            self._send_json({"error": str(exc)}, status=HTTPStatus.INTERNAL_SERVER_ERROR)


def start_web_gui(host: str = "127.0.0.1", port: int = 8765, open_browser: bool = True) -> None:
    server = ThreadingHTTPServer((host, port), SimulatorHTTPHandler)
    url = f"http://{host}:{port}"
    activity_logger.log("GUI", "Started Web GUI server", "INFO", url)
    print(f"OSResourceSim Web GUI running at {url} (Press Ctrl+C to stop)")

    if open_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down OSResourceSim...")
    finally:
        server.server_close()
