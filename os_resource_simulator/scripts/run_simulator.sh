#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$PROJECT_ROOT"

if ! command -v python3 >/dev/null 2>&1; then
  echo "Error: python3 is required but not installed." >&2
  exit 1
fi

MODE="${1:---gui}"
PORT="${2:-8765}"

case "$MODE" in
  --test)
    echo "Running unit & integration test suite..."
    python3 -m unittest discover -s tests -v
    ;;
  --analyze)
    bash "$SCRIPT_DIR/run_benchmarks.sh"
    ;;
  --cli)
    python3 main.py --cli
    ;;
  --gui|*)
    echo "Launching OSResourceSim Web GUI on http://127.0.0.1:${PORT} ..."
    python3 main.py --gui --port "$PORT"
    ;;
esac
