"""Deadlock Avoidance & Detection Simulator (Banker's Algorithm + Resource Request)."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from .logger import activity_logger
from .validators import SimulationValidationError, validate_banker_inputs


def run_bankers_algorithm(
    available_raw: Any,
    max_raw: Any,
    allocation_raw: Any,
    request_pid: Optional[int] = None,
    request_vector_raw: Optional[List[int]] = None,
) -> Dict[str, Any]:
    available, max_mat, alloc_mat = validate_banker_inputs(
        available_raw, max_raw, allocation_raw
    )
    n_procs = len(max_mat)
    n_res = len(available)

    need_mat = [
        [max_mat[i][j] - alloc_mat[i][j] for j in range(n_res)]
        for i in range(n_procs)
    ]

    request_result: Optional[Dict[str, Any]] = None
    if request_pid is not None and request_vector_raw is not None:
        try:
            pid_idx = int(request_pid)
            req_vec = [int(x) for x in request_vector_raw]
        except (TypeError, ValueError) as exc:
            raise SimulationValidationError("Request PID and vector must be integers.") from exc

        if pid_idx < 0 or pid_idx >= n_procs:
            raise SimulationValidationError(f"Request PID index must be between 0 and {n_procs - 1}.")
        if len(req_vec) != n_res or any(x < 0 for x in req_vec):
            raise SimulationValidationError("Request vector length must match resources with non-negative values.")

        if any(req_vec[j] > need_mat[pid_idx][j] for j in range(n_res)):
            request_result = {
                "granted": False,
                "reason": f"Process P{pid_idx} exceeded its maximum claim (Request > Need).",
            }
        elif any(req_vec[j] > available[j] for j in range(n_res)):
            request_result = {
                "granted": False,
                "reason": f"Resources unavailable for P{pid_idx} (Request > Available); process must wait.",
            }
        else:
            # Tentatively allocate
            trial_avail = [available[j] - req_vec[j] for j in range(n_res)]
            trial_alloc = [list(row) for row in alloc_mat]
            trial_need = [list(row) for row in need_mat]
            for j in range(n_res):
                trial_alloc[pid_idx][j] += req_vec[j]
                trial_need[pid_idx][j] -= req_vec[j]

            safety_trial = _check_safety(trial_avail, trial_alloc, trial_need)
            if safety_trial["is_safe"]:
                available = trial_avail
                alloc_mat = trial_alloc
                need_mat = trial_need
                request_result = {
                    "granted": True,
                    "reason": f"Request for P{pid_idx} granted; system remains in a SAFE state.",
                }
            else:
                request_result = {
                    "granted": False,
                    "reason": f"Request for P{pid_idx} denied; granting it would lead to an UNSAFE state.",
                }

    safety = _check_safety(available, alloc_mat, need_mat)
    status_str = "SAFE" if safety["is_safe"] else "UNSAFE"
    activity_logger.log(
        "DEADLOCK",
        f"Banker's Safety Check -> {status_str}",
        "INFO" if safety["is_safe"] else "WARNING",
        f"sequence={safety['safe_sequence']}",
    )

    return {
        "is_safe": safety["is_safe"],
        "safe_sequence": safety["safe_sequence"],
        "trace": safety["trace"],
        "need_matrix": need_mat,
        "available": available,
        "allocation_matrix": alloc_mat,
        "max_matrix": max_mat,
        "request_evaluation": request_result,
    }


def _check_safety(
    available: List[int], alloc_mat: List[List[int]], need_mat: List[List[int]]
) -> Dict[str, Any]:
    n_procs = len(alloc_mat)
    n_res = len(available)
    work = list(available)
    finish = [False] * n_procs
    safe_seq: List[str] = []
    trace: List[Dict[str, Any]] = []

    while len(safe_seq) < n_procs:
        progressed = False
        for i in range(n_procs):
            if not finish[i] and all(need_mat[i][j] <= work[j] for j in range(n_res)):
                work_before = list(work)
                for j in range(n_res):
                    work[j] += alloc_mat[i][j]
                finish[i] = True
                pid_label = f"P{i}"
                safe_seq.append(pid_label)
                trace.append(
                    {
                        "step": len(safe_seq),
                        "process": pid_label,
                        "need": list(need_mat[i]),
                        "work_before": work_before,
                        "work_after": list(work),
                    }
                )
                progressed = True
        if not progressed:
            break

    return {
        "is_safe": len(safe_seq) == n_procs,
        "safe_sequence": safe_seq,
        "trace": trace,
    }
