"""CPU Process Scheduling Simulator (FCFS, SJF, SRTF, Priority, Round Robin)."""

from __future__ import annotations

from collections import deque
from typing import Any, Dict, List

from .logger import activity_logger
from .validators import SimulationValidationError, validate_processes, validate_quantum


def _finalize_metrics(
    processes: List[Dict[str, int]],
    gantt: List[Dict[str, Any]],
    completion: Dict[str, int],
    first_run: Dict[str, int],
    algorithm: str,
) -> Dict[str, Any]:
    rows = []
    total_burst = 0
    total_wait = 0
    total_tat = 0
    total_resp = 0

    for p in processes:
        pid = p["pid"]
        comp = completion[pid]
        tat = comp - p["arrival"]
        wait = tat - p["burst"]
        resp = first_run[pid] - p["arrival"]
        total_burst += p["burst"]
        total_wait += wait
        total_tat += tat
        total_resp += resp
        rows.append(
            {
                "pid": pid,
                "arrival": p["arrival"],
                "burst": p["burst"],
                "priority": p["priority"],
                "completion": comp,
                "turnaround": tat,
                "waiting": wait,
                "response": resp,
            }
        )

    start_time = gantt[0]["start"] if gantt else 0
    end_time = gantt[-1]["end"] if gantt else 0
    total_span = max(1, end_time - start_time)
    n = len(processes)
    context_switches = sum(
        1
        for i in range(1, len(gantt))
        if gantt[i]["pid"] != gantt[i - 1]["pid"] and gantt[i]["pid"] != "IDLE"
    )

    merged_gantt: List[Dict[str, Any]] = []
    for seg in gantt:
        if merged_gantt and merged_gantt[-1]["pid"] == seg["pid"] and merged_gantt[-1]["end"] == seg["start"]:
            merged_gantt[-1]["end"] = seg["end"]
        else:
            merged_gantt.append(dict(seg))

    return {
        "algorithm": algorithm,
        "gantt": merged_gantt,
        "processes": rows,
        "metrics": {
            "avg_waiting_time": round(total_wait / n, 3),
            "avg_turnaround_time": round(total_tat / n, 3),
            "avg_response_time": round(total_resp / n, 3),
            "cpu_utilization_pct": round((total_burst / total_span) * 100.0, 2),
            "throughput": round(n / total_span, 4),
            "total_time": end_time,
            "context_switches": context_switches,
        },
    }


def simulate_cpu(
    processes_raw: Any,
    algorithm: str = "FCFS",
    quantum: int = 2,
) -> Dict[str, Any]:
    processes = validate_processes(processes_raw)
    algo = str(algorithm).strip().upper()
    valid_algos = {"FCFS", "SJF", "SRTF", "PRIORITY", "RR"}
    if algo not in valid_algos:
        raise SimulationValidationError(
            f"Unsupported CPU algorithm '{algorithm}'. Choose from: {', '.join(sorted(valid_algos))}."
        )

    if algo == "RR":
        q = validate_quantum(quantum)
    else:
        q = int(quantum) if quantum else 2

    sorted_procs = sorted(processes, key=lambda x: (x["arrival"], x["pid"]))
    n = len(sorted_procs)
    gantt: List[Dict[str, Any]] = []
    completion: Dict[str, int] = {}
    first_run: Dict[str, int] = {}

    if algo == "FCFS":
        time = 0
        for p in sorted_procs:
            if time < p["arrival"]:
                gantt.append({"pid": "IDLE", "start": time, "end": p["arrival"]})
                time = p["arrival"]
            first_run[p["pid"]] = time
            start = time
            time += p["burst"]
            completion[p["pid"]] = time
            gantt.append({"pid": p["pid"], "start": start, "end": time})

    elif algo in ("SJF", "PRIORITY"):
        remaining = list(sorted_procs)
        time = 0
        while remaining:
            ready = [p for p in remaining if p["arrival"] <= time]
            if not ready:
                next_arr = remaining[0]["arrival"]
                gantt.append({"pid": "IDLE", "start": time, "end": next_arr})
                time = next_arr
                ready = [p for p in remaining if p["arrival"] <= time]
            if algo == "SJF":
                chosen = min(ready, key=lambda p: (p["burst"], p["arrival"], p["pid"]))
            else:
                chosen = min(ready, key=lambda p: (p["priority"], p["arrival"], p["pid"]))
            first_run[chosen["pid"]] = time
            start = time
            time += chosen["burst"]
            completion[chosen["pid"]] = time
            gantt.append({"pid": chosen["pid"], "start": start, "end": time})
            remaining.remove(chosen)

    elif algo == "SRTF":
        rem_burst = {p["pid"]: p["burst"] for p in sorted_procs}
        done = 0
        time = 0
        while done < n:
            ready = [p for p in sorted_procs if p["arrival"] <= time and rem_burst[p["pid"]] > 0]
            if not ready:
                future = [p["arrival"] for p in sorted_procs if rem_burst[p["pid"]] > 0]
                next_arr = min(future)
                gantt.append({"pid": "IDLE", "start": time, "end": next_arr})
                time = next_arr
                continue
            chosen = min(ready, key=lambda p: (rem_burst[p["pid"]], p["arrival"], p["pid"]))
            pid = chosen["pid"]
            if pid not in first_run:
                first_run[pid] = time
            gantt.append({"pid": pid, "start": time, "end": time + 1})
            rem_burst[pid] -= 1
            time += 1
            if rem_burst[pid] == 0:
                completion[pid] = time
                done += 1

    elif algo == "RR":
        rem_burst = {p["pid"]: p["burst"] for p in sorted_procs}
        queue: deque[Dict[str, int]] = deque()
        idx = 0
        time = 0
        while idx < n or queue:
            if not queue and idx < n and sorted_procs[idx]["arrival"] > time:
                next_arr = sorted_procs[idx]["arrival"]
                gantt.append({"pid": "IDLE", "start": time, "end": next_arr})
                time = next_arr
            while idx < n and sorted_procs[idx]["arrival"] <= time:
                queue.append(sorted_procs[idx])
                idx += 1
            if not queue:
                continue
            proc = queue.popleft()
            pid = proc["pid"]
            if pid not in first_run:
                first_run[pid] = time
            run_for = min(q, rem_burst[pid])
            gantt.append({"pid": pid, "start": time, "end": time + run_for})
            time += run_for
            rem_burst[pid] -= run_for
            while idx < n and sorted_procs[idx]["arrival"] <= time:
                queue.append(sorted_procs[idx])
                idx += 1
            if rem_burst[pid] > 0:
                queue.append(proc)
            else:
                completion[pid] = time

    result = _finalize_metrics(processes, gantt, completion, first_run, algo)
    activity_logger.log(
        "CPU",
        f"Simulated {algo}",
        "INFO",
        f"processes={n}, avg_wait={result['metrics']['avg_waiting_time']}, avg_tat={result['metrics']['avg_turnaround_time']}",
    )
    return result


def compare_cpu_algorithms(processes_raw: Any, quantum: int = 2) -> Dict[str, Any]:
    results = []
    for algo in ("FCFS", "SJF", "SRTF", "PRIORITY", "RR"):
        res = simulate_cpu(processes_raw, algo, quantum=quantum)
        results.append(
            {
                "algorithm": algo,
                **res["metrics"],
            }
        )
    best_wait = min(results, key=lambda r: r["avg_waiting_time"])["algorithm"]
    best_tat = min(results, key=lambda r: r["avg_turnaround_time"])["algorithm"]
    activity_logger.log(
        "CPU",
        "Compared all CPU algorithms",
        "INFO",
        f"best_wait={best_wait}, best_tat={best_tat}",
    )
    return {
        "comparison": results,
        "best_waiting_algorithm": best_wait,
        "best_turnaround_algorithm": best_tat,
    }
