"""Input validation helpers and custom exceptions for OS Resource-Management Simulator."""

from __future__ import annotations

from typing import Any, Dict, List


class SimulationValidationError(ValueError):
    """Raised when simulation inputs fail domain or boundary validation."""


def validate_processes(processes: Any) -> List[Dict[str, int]]:
    if not isinstance(processes, list) or len(processes) == 0:
        raise SimulationValidationError("Process list must be a non-empty list.")
    if len(processes) > 100:
        raise SimulationValidationError("Process count exceeds maximum limit of 100.")

    seen_pids = set()
    cleaned: List[Dict[str, int]] = []
    for idx, proc in enumerate(processes):
        if not isinstance(proc, dict):
            raise SimulationValidationError(f"Process entry at index {idx} must be an object.")
        pid = str(proc.get("pid", f"P{idx + 1}")).strip()
        if not pid:
            raise SimulationValidationError(f"Process at index {idx} has an empty PID.")
        if pid in seen_pids:
            raise SimulationValidationError(f"Duplicate PID detected: '{pid}'.")
        seen_pids.add(pid)

        try:
            arrival = int(proc["arrival"])
            burst = int(proc["burst"])
            priority = int(proc.get("priority", 1))
        except (KeyError, TypeError, ValueError) as exc:
            raise SimulationValidationError(
                f"Process '{pid}' must have integer arrival, burst, and priority values."
            ) from exc

        if arrival < 0:
            raise SimulationValidationError(f"Process '{pid}' arrival time cannot be negative ({arrival}).")
        if burst <= 0:
            raise SimulationValidationError(f"Process '{pid}' burst time must be > 0 ({burst}).")
        if priority < 0:
            raise SimulationValidationError(f"Process '{pid}' priority cannot be negative ({priority}).")

        cleaned.append(
            {"pid": pid, "arrival": arrival, "burst": burst, "priority": priority}
        )
    return cleaned


def validate_quantum(quantum: Any) -> int:
    try:
        q = int(quantum)
    except (TypeError, ValueError) as exc:
        raise SimulationValidationError("Time quantum must be an integer.") from exc
    if q <= 0 or q > 1000:
        raise SimulationValidationError("Time quantum must be between 1 and 1000.")
    return q


def validate_memory_inputs(pages: Any, frames: Any) -> tuple[List[int], int]:
    if not isinstance(pages, list) or len(pages) == 0:
        raise SimulationValidationError("Page reference string must be a non-empty list.")
    if len(pages) > 500:
        raise SimulationValidationError("Page reference string exceeds maximum length of 500.")

    cleaned_pages: List[int] = []
    for idx, page in enumerate(pages):
        try:
            p = int(page)
        except (TypeError, ValueError) as exc:
            raise SimulationValidationError(f"Page reference at index {idx} is not an integer.") from exc
        if p < 0:
            raise SimulationValidationError(f"Page number cannot be negative ({p}).")
        cleaned_pages.append(p)

    try:
        f = int(frames)
    except (TypeError, ValueError) as exc:
        raise SimulationValidationError("Frame count must be an integer.") from exc
    if f <= 0 or f > 64:
        raise SimulationValidationError("Frame count must be between 1 and 64.")

    return cleaned_pages, f


def validate_banker_inputs(
    available: Any, max_matrix: Any, allocation_matrix: Any
) -> tuple[List[int], List[List[int]], List[List[int]]]:
    if not isinstance(available, list) or len(available) == 0:
        raise SimulationValidationError("Available vector must be a non-empty list.")
    if not isinstance(max_matrix, list) or not isinstance(allocation_matrix, list):
        raise SimulationValidationError("Max and Allocation must be 2D matrices.")
    if len(max_matrix) == 0 or len(max_matrix) != len(allocation_matrix):
        raise SimulationValidationError("Max and Allocation matrices must have the same non-zero number of processes.")

    num_resources = len(available)
    try:
        avail_clean = [int(x) for x in available]
    except (TypeError, ValueError) as exc:
        raise SimulationValidationError("Available vector must contain integers.") from exc
    if any(x < 0 for x in avail_clean):
        raise SimulationValidationError("Available resources cannot be negative.")

    max_clean: List[List[int]] = []
    alloc_clean: List[List[int]] = []
    for i, (m_row, a_row) in enumerate(zip(max_matrix, allocation_matrix)):
        if not isinstance(m_row, list) or not isinstance(a_row, list):
            raise SimulationValidationError(f"Row {i} in Max/Allocation must be a list.")
        if len(m_row) != num_resources or len(a_row) != num_resources:
            raise SimulationValidationError(
                f"Process P{i} resource vector length does not match Available ({num_resources})."
            )
        try:
            m_vals = [int(x) for x in m_row]
            a_vals = [int(x) for x in a_row]
        except (TypeError, ValueError) as exc:
            raise SimulationValidationError(f"Process P{i} matrices must contain integers.") from exc
        if any(x < 0 for x in m_vals) or any(x < 0 for x in a_vals):
            raise SimulationValidationError(f"Process P{i} cannot have negative resource values.")
        for j in range(num_resources):
            if a_vals[j] > m_vals[j]:
                raise SimulationValidationError(
                    f"Process P{i} Allocation[{j}]={a_vals[j]} exceeds Max[{j}]={m_vals[j]}."
                )
        max_clean.append(m_vals)
        alloc_clean.append(a_vals)

    return avail_clean, max_clean, alloc_clean


def validate_disk_inputs(
    requests: Any, head: Any, disk_size: Any = 200, direction: str = "up"
) -> tuple[List[int], int, int, str]:
    try:
        d_size = int(disk_size)
        h = int(head)
    except (TypeError, ValueError) as exc:
        raise SimulationValidationError("Disk size and initial head must be integers.") from exc

    if d_size <= 1 or d_size > 10000:
        raise SimulationValidationError("Disk size (cylinders) must be between 2 and 10000.")
    if h < 0 or h >= d_size:
        raise SimulationValidationError(f"Initial head ({h}) must be within [0, {d_size - 1}].")

    if not isinstance(requests, list) or len(requests) == 0:
        raise SimulationValidationError("Disk request queue must be a non-empty list.")
    cleaned_reqs: List[int] = []
    for idx, req in enumerate(requests):
        try:
            r = int(req)
        except (TypeError, ValueError) as exc:
            raise SimulationValidationError(f"Disk request at index {idx} is not an integer.") from exc
        if r < 0 or r >= d_size:
            raise SimulationValidationError(f"Disk request {r} out of range [0, {d_size - 1}].")
        cleaned_reqs.append(r)

    dir_norm = str(direction).strip().lower()
    if dir_norm not in ("up", "down"):
        raise SimulationValidationError("Direction must be 'up' or 'down'.")

    return cleaned_reqs, h, d_size, dir_norm
