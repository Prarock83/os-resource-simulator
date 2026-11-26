"""Python-to-Bash subprocess bridge for host telemetry and batch benchmark execution."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any, Dict

from .logger import activity_logger

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = PROJECT_ROOT / "scripts"


def get_host_telemetry() -> Dict[str, Any]:
    """Execute scripts/sys_telemetry.sh via Bash and parse real host OS metrics."""
    script_path = SCRIPTS_DIR / "sys_telemetry.sh"
    if not script_path.exists():
        raise FileNotFoundError(f"Telemetry script not found: {script_path}")

    proc = subprocess.run(
        ["bash", str(script_path)],
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )
    if proc.returncode != 0:
        err = proc.stderr.strip() or f"Exit code {proc.returncode}"
        activity_logger.log("BASH", "Host telemetry failed", "ERROR", err)
        raise RuntimeError(f"Bash telemetry failed: {err}")

    try:
        data = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        activity_logger.log("BASH", "Invalid telemetry JSON", "ERROR", str(exc))
        raise RuntimeError("Telemetry script returned invalid JSON.") from exc

    activity_logger.log(
        "BASH",
        "Collected host OS telemetry",
        "INFO",
        f"os={data.get('os_name')}, procs={data.get('process_count')}",
    )
    return data


def run_benchmark_script() -> Dict[str, Any]:
    """Execute scripts/run_benchmarks.sh to generate traces, CSVs, and charts."""
    script_path = SCRIPTS_DIR / "run_benchmarks.sh"
    if not script_path.exists():
        raise FileNotFoundError(f"Benchmark script not found: {script_path}")

    proc = subprocess.run(
        ["bash", str(script_path)],
        cwd=str(PROJECT_ROOT),
        capture_output=True,
        text=True,
        timeout=45,
        check=False,
    )
    if proc.returncode != 0:
        err = proc.stderr.strip() or proc.stdout.strip() or f"Exit code {proc.returncode}"
        activity_logger.log("BASH", "Batch benchmark script failed", "ERROR", err)
        raise RuntimeError(f"Benchmark script failed: {err}")

    activity_logger.log("BASH", "Executed run_benchmarks.sh", "INFO", "Saved traces & charts")
    return {
        "status": "success",
        "stdout": proc.stdout.strip(),
        "output_dir": str(PROJECT_ROOT / "output_traces"),
    }
