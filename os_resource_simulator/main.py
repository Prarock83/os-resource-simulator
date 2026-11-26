"""Unified entry point for OSResourceSim (Python + Bash + GUI)."""

from __future__ import annotations

import argparse
import json

from src.analyzer import run_full_analysis
from src.cli import run_cli_menu
from src.web_gui import start_web_gui


def main() -> None:
    parser = argparse.ArgumentParser(
        description="OSResourceSim: Integrated Python & Bash OS Resource-Management Simulator"
    )
    parser.add_argument("--gui", action="store_true", help="Launch Web GUI (default)")
    parser.add_argument("--cli", action="store_true", help="Launch interactive CLI menu")
    parser.add_argument("--analyze", action="store_true", help="Run batch comparison & export traces")
    parser.add_argument("--port", type=int, default=8765, help="Web GUI port (default: 8765)")
    parser.add_argument("--no-browser", action="store_true", help="Do not auto-open browser")
    args = parser.parse_args()

    if args.cli:
        run_cli_menu()
    elif args.analyze:
        summary = run_full_analysis(export_files=True)
        print(json.dumps(summary, indent=2))
    else:
        start_web_gui(port=args.port, open_browser=not args.no_browser)


if __name__ == "__main__":
    main()
