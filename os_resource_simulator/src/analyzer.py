"""Cross-algorithm comparative analysis, CSV export, and chart generation."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any, Dict

from .cpu_scheduler import compare_cpu_algorithms
from .deadlock_manager import run_bankers_algorithm
from .disk_scheduler import compare_disk_algorithms
from .logger import activity_logger
from .memory_manager import compare_memory_algorithms

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
OUTPUT_DIR = PROJECT_ROOT / "output_traces"


def load_sample_datasets() -> Dict[str, Any]:
    datasets: Dict[str, Any] = {}
    for name in ("sample_processes.json", "sample_memory.json", "sample_banker.json", "sample_disk.json"):
        path = DATA_DIR / name
        if path.exists():
            with path.open("r", encoding="utf-8") as fh:
                datasets[name.replace("sample_", "").replace(".json", "")] = json.load(fh)
    return datasets


def run_full_analysis(export_files: bool = True) -> Dict[str, Any]:
    datasets = load_sample_datasets()
    cpu_data = datasets["processes"]
    mem_data = datasets["memory"]
    banker_data = datasets["banker"]
    disk_data = datasets["disk"]

    cpu_comp = compare_cpu_algorithms(cpu_data["processes"], quantum=cpu_data.get("quantum", 3))
    mem_comp = compare_memory_algorithms(mem_data["pages"], mem_data["frames"])
    banker_res = run_bankers_algorithm(
        banker_data["available"],
        banker_data["max"],
        banker_data["allocation"],
    )
    disk_comp = compare_disk_algorithms(
        disk_data["requests"],
        disk_data["head"],
        disk_size=disk_data.get("disk_size", 200),
        direction=disk_data.get("direction", "up"),
    )

    summary = {
        "cpu": cpu_comp,
        "memory": mem_comp,
        "deadlock": {
            "is_safe": banker_res["is_safe"],
            "safe_sequence": banker_res["safe_sequence"],
            "available": banker_res["available"],
        },
        "disk": disk_comp,
    }

    if export_files:
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        _write_csv(OUTPUT_DIR / "cpu_comparison.csv", cpu_comp["comparison"])
        _write_csv(OUTPUT_DIR / "memory_comparison.csv", mem_comp["comparison"])
        _write_csv(OUTPUT_DIR / "disk_comparison.csv", disk_comp["comparison"])
        with (OUTPUT_DIR / "analysis_trace.json").open("w", encoding="utf-8") as fh:
            json.dump(summary, fh, indent=2)
        _generate_charts(cpu_comp, mem_comp, disk_comp)

    activity_logger.log(
        "ANALYZER",
        "Completed full cross-module benchmark analysis",
        "INFO",
        f"best_cpu={cpu_comp['best_waiting_algorithm']}, best_mem={mem_comp['best_algorithm']}, best_disk={disk_comp['best_algorithm']}",
    )
    return summary


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def _generate_charts(cpu_comp: Dict[str, Any], mem_comp: Dict[str, Any], disk_comp: Dict[str, Any]) -> None:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        activity_logger.log("ANALYZER", "matplotlib not installed; skipped PNG charts", "WARNING")
        return

    # 1. CPU Comparison Chart
    algos = [r["algorithm"] for r in cpu_comp["comparison"]]
    waits = [r["avg_waiting_time"] for r in cpu_comp["comparison"]]
    tats = [r["avg_turnaround_time"] for r in cpu_comp["comparison"]]

    fig, ax = plt.subplots(figsize=(7.5, 4.2), dpi=140)
    x = range(len(algos))
    w = 0.35
    ax.bar([i - w / 2 for i in x], waits, width=w, label="Avg Waiting Time", color="#38bdf8")
    ax.bar([i + w / 2 for i in x], tats, width=w, label="Avg Turnaround Time", color="#818cf8")
    ax.set_xticks(list(x))
    ax.set_xticklabels(algos)
    ax.set_ylabel("Time Units")
    ax.set_title("CPU Scheduling Algorithm Comparison")
    ax.legend()
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "cpu_comparison.png")
    plt.close(fig)

    # 2. Memory Comparison Chart
    m_algos = [r["algorithm"] for r in mem_comp["comparison"]]
    faults = [r["page_faults"] for r in mem_comp["comparison"]]
    hits = [r["page_hits"] for r in mem_comp["comparison"]]

    fig, ax = plt.subplots(figsize=(6.5, 4.0), dpi=140)
    mx = range(len(m_algos))
    ax.bar([i - w / 2 for i in mx], faults, width=w, label="Page Faults", color="#f87171")
    ax.bar([i + w / 2 for i in mx], hits, width=w, label="Page Hits", color="#34d399")
    ax.set_xticks(list(mx))
    ax.set_xticklabels(m_algos)
    ax.set_ylabel("Count")
    ax.set_title("Page Replacement Comparison (Faults vs Hits)")
    ax.legend()
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "memory_comparison.png")
    plt.close(fig)

    # 3. Disk Comparison Chart
    d_algos = [r["algorithm"] for r in disk_comp["comparison"]]
    seeks = [r["total_head_movement"] for r in disk_comp["comparison"]]

    fig, ax = plt.subplots(figsize=(7.0, 4.0), dpi=140)
    bars = ax.bar(d_algos, seeks, color="#fbbf24")
    ax.bar_label(bars, padding=3)
    ax.set_ylabel("Total Head Movement (Cylinders)")
    ax.set_title("Disk Scheduling Seek Distance Comparison")
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "disk_comparison.png")
    plt.close(fig)
