# OSResourceSim — Integrated Python & Bash OS Resource-Management Simulator

OSResourceSim is a unified Python + Bash application with an interactive Web GUI (plus CLI fallback) that simulates core Operating System resource-management subsystems, compares algorithms on shared datasets, validates boundary/invalid inputs, logs activity, and integrates real host OS telemetry via Bash.

## Architecture Overview

- `main.py` — Unified entry point (`--gui`, `--cli`, `--analyze`, `--port`)
- `src/cpu_scheduler.py` — CPU Scheduling (FCFS, SJF, SRTF, Priority, Round Robin)
- `src/memory_manager.py` — Page Replacement (FIFO, LRU, Optimal) & Partition Allocation (First/Best/Worst Fit)
- `src/deadlock_manager.py` — Banker's Algorithm (Safety Check, Need Matrix, Resource Request Evaluation)
- `src/disk_scheduler.py` — Disk Arm Scheduling (FCFS, SSTF, SCAN, C-SCAN, LOOK)
- `src/bash_bridge.py` — Python-to-Bash subprocess bridge
- `src/analyzer.py` — Cross-algorithm comparison, CSV export, and `matplotlib` chart generation
- `src/validators.py` & `src/logger.py` — Input validation, custom exceptions, and centralized logging
- `src/web_gui.py` & `web/` — Zero-dependency HTTP server + interactive dashboard GUI
- `scripts/sys_telemetry.sh` — Live host OS telemetry collector (CPU, memory, disk, processes)
- `scripts/run_benchmarks.sh` — Batch dataset benchmark runner
- `scripts/run_simulator.sh` — Unified Bash launcher

## Prerequisites

- Python 3.9+ (standard library only for the GUI, CLI, and core simulator; `matplotlib` optional for PNG chart export)
- Bash (`bash`)

## Execution Steps

### 1. Launch the Interactive Web GUI (Recommended)
```bash
bash scripts/run_simulator.sh --gui
```
Or directly with Python:
```bash
python3 main.py --gui --port 8765
```
This starts the local server at `http://127.0.0.1:8765` and opens the dashboard in your default browser.

### 2. Launch the Interactive CLI Menu
```bash
bash scripts/run_simulator.sh --cli
```

### 3. Run Batch Benchmarks & Export Traces/Charts
```bash
bash scripts/run_benchmarks.sh
```
Outputs are written to `output_traces/` (`analysis_trace.json`, `*.csv`, `*.png`).

### 4. Run the Test Suite
```bash
bash scripts/run_simulator.sh --test
```
Or:
```bash
python3 -m unittest discover -s tests -v
```
