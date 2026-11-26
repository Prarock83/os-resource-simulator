#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$PROJECT_ROOT"

echo "=== OSResourceSim Batch Benchmark Runner ==="
echo "Project root: $PROJECT_ROOT"
echo "Running cross-algorithm analysis on sample datasets..."

python3 main.py --analyze

echo "Generated files in $PROJECT_ROOT/output_traces:"
ls -lh "$PROJECT_ROOT/output_traces"
