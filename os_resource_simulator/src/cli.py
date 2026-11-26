"""Interactive terminal menu flow for OS Resource-Management Simulator."""

from __future__ import annotations

import json

from .analyzer import load_sample_datasets, run_full_analysis
from .bash_bridge import get_host_telemetry
from .cpu_scheduler import compare_cpu_algorithms, simulate_cpu
from .deadlock_manager import run_bankers_algorithm
from .disk_scheduler import compare_disk_algorithms, simulate_disk
from .logger import activity_logger
from .memory_manager import compare_memory_algorithms, simulate_page_replacement
from .validators import SimulationValidationError


def run_cli_menu() -> None:
    datasets = load_sample_datasets()
    while True:
        print("\n=== OSResourceSim :: Interactive CLI Menu ===")
        print("1. CPU Scheduling Simulation & Comparison")
        print("2. Memory Page Replacement Simulation & Comparison")
        print("3. Deadlock Avoidance (Banker's Algorithm)")
        print("4. Disk Arm Scheduling Simulation & Comparison")
        print("5. Host OS Telemetry (via Bash)")
        print("6. Run Full Cross-Algorithm Benchmark & Export Traces")
        print("7. View Recent Activity Logs")
        print("0. Exit")

        choice = input("Select an option [0-7]: ").strip()
        try:
            if choice == "0":
                print("Exiting OSResourceSim.")
                break
            elif choice == "1":
                algo = input("Algorithm (FCFS/SJF/SRTF/PRIORITY/RR/ALL) [ALL]: ").strip().upper() or "ALL"
                procs = datasets["processes"]["processes"]
                q = datasets["processes"].get("quantum", 3)
                if algo == "ALL":
                    print(json.dumps(compare_cpu_algorithms(procs, quantum=q), indent=2))
                else:
                    print(json.dumps(simulate_cpu(procs, algorithm=algo, quantum=q), indent=2))
            elif choice == "2":
                algo = input("Algorithm (FIFO/LRU/OPTIMAL/ALL) [ALL]: ").strip().upper() or "ALL"
                pages = datasets["memory"]["pages"]
                frames = datasets["memory"]["frames"]
                if algo == "ALL":
                    print(json.dumps(compare_memory_algorithms(pages, frames), indent=2))
                else:
                    print(json.dumps(simulate_page_replacement(pages, frames, algorithm=algo), indent=2))
            elif choice == "3":
                b = datasets["banker"]
                print(json.dumps(run_bankers_algorithm(b["available"], b["max"], b["allocation"]), indent=2))
            elif choice == "4":
                algo = input("Algorithm (FCFS/SSTF/SCAN/C-SCAN/LOOK/ALL) [ALL]: ").strip().upper() or "ALL"
                d = datasets["disk"]
                if algo == "ALL":
                    print(json.dumps(compare_disk_algorithms(d["requests"], d["head"], d["disk_size"], d["direction"]), indent=2))
                else:
                    print(json.dumps(simulate_disk(d["requests"], d["head"], algo, d["disk_size"], d["direction"]), indent=2))
            elif choice == "5":
                print(json.dumps(get_host_telemetry(), indent=2))
            elif choice == "6":
                res = run_full_analysis(export_files=True)
                print("Full analysis complete. Summary:")
                print(json.dumps(res, indent=2))
            elif choice == "7":
                for entry in activity_logger.get_recent(15):
                    print(f"{entry['timestamp']} [{entry['status']}] {entry['module']}: {entry['action']} ({entry['detail']})")
            else:
                print("Invalid choice. Please enter a number between 0 and 7.")
        except SimulationValidationError as exc:
            print(f"Validation Error: {exc}")
        except Exception as exc:
            print(f"Runtime Error: {exc}")
