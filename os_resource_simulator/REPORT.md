# OSResourceSim — Technical Project Report

## 1. System Design and Planning (Phase 1)
OSResourceSim is structured as a single integrated application rather than disconnected scripts. A unified entry point (`main.py`) routes execution to a Web GUI (`src/web_gui.py`), a terminal menu (`src/cli.py`), or a batch benchmark pipeline (`src/analyzer.py`). Shared data schemas in `data/*.json` feed all four resource-management engines, while `src/validators.py` enforces strict domain and boundary checks before simulation, and `src/logger.py` records every action to `logs/simulator.log` and an in-memory buffer displayed in the GUI.

## 2. Core Resource-Management Modules & Bash Integration (Phase 2)
- **CPU Scheduling (`src/cpu_scheduler.py`)**: Implements FCFS, SJF (non-preemptive), SRTF (preemptive), Priority, and Round Robin with idle-gap tracking, context switch counting, and per-process turnaround, waiting, and response times.
- **Memory Management (`src/memory_manager.py`)**: Implements FIFO, LRU, and Optimal page replacement with step-by-step frame state tracking, plus First-Fit, Best-Fit, and Worst-Fit contiguous partition allocation.
- **Deadlock Avoidance (`src/deadlock_manager.py`)**: Implements Banker's Algorithm, computing the Need matrix (`Max - Allocation`), searching for a safe execution sequence, and testing hypothetical resource requests.
- **Disk Scheduling (`src/disk_scheduler.py`)**: Implements FCFS, SSTF, SCAN, C-SCAN, and LOOK with directional arm movement and total/average seek distance metrics.
- **Bash Integration (`scripts/` + `src/bash_bridge.py`)**: `sys_telemetry.sh` gathers live host OS metrics (kernel, CPU cores, load average, memory, disk usage, process count) as JSON for the GUI Overview tab; `run_benchmarks.sh` automates cross-algorithm dataset evaluation and artifact generation.

## 3. Analysis and Comparison (Phase 3)
Running the common sample datasets via `python3 main.py --analyze` produces comparative CSVs, JSON traces, and bar charts in `output_traces/`:
- **CPU Scheduling**: Preemptive SRTF and non-preemptive SJF minimize average waiting time compared to FCFS (which suffers from convoy effect on long early bursts), while Round Robin balances responsiveness across concurrent arrivals.
- **Page Replacement**: Optimal establishes the theoretical lower bound on page faults; LRU closely tracks Optimal under temporal locality, whereas FIFO can exhibit higher fault counts on working-set transitions.
- **Disk Scheduling**: SSTF and LOOK substantially reduce total head movement compared to FCFS by servicing nearby cylinders first and avoiding unnecessary boundary sweeps.

## 4. Testing and Reliability (Phase 4)
`tests/test_simulator.py` verifies valid, invalid, and boundary cases across all modules, including empty/duplicate process lists, zero/negative burst times, single-frame memory boundaries, `Allocation > Max` violations in Banker's Algorithm, out-of-range disk cylinder requests, and live Bash telemetry execution. All validation failures raise `SimulationValidationError`, returning structured HTTP 400 errors to the GUI and warning entries in the activity log.

## 5. Documentation and Demonstration (Phase 5)
Full execution instructions are documented in `README.md`. Real execution traces (`output_traces/`) and GUI screenshots (`screenshots/`) accompany the codebase to demonstrate end-to-end operation.
