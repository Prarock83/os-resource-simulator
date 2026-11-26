"""Disk / Storage Scheduling Simulator (FCFS, SSTF, SCAN, C-SCAN, LOOK)."""

from __future__ import annotations

from typing import Any, Dict, List

from .logger import activity_logger
from .validators import SimulationValidationError, validate_disk_inputs


def simulate_disk(
    requests_raw: Any,
    head_raw: Any,
    algorithm: str = "SCAN",
    disk_size: int = 200,
    direction: str = "up",
) -> Dict[str, Any]:
    requests, head, d_size, dir_norm = validate_disk_inputs(
        requests_raw, head_raw, disk_size=disk_size, direction=direction
    )
    algo = str(algorithm).strip().upper()
    valid = {"FCFS", "SSTF", "SCAN", "C-SCAN", "LOOK"}
    if algo not in valid:
        raise SimulationValidationError(
            f"Unsupported disk algorithm '{algorithm}'. Choose from: {', '.join(sorted(valid))}."
        )

    sequence: List[int] = [head]
    if algo == "FCFS":
        sequence.extend(requests)

    elif algo == "SSTF":
        pending = list(requests)
        curr = head
        while pending:
            nearest = min(pending, key=lambda r: (abs(r - curr), r))
            sequence.append(nearest)
            pending.remove(nearest)
            curr = nearest

    elif algo in ("SCAN", "C-SCAN", "LOOK"):
        left = sorted([r for r in requests if r < head])
        right = sorted([r for r in requests if r >= head])

        if algo == "SCAN":
            if dir_norm == "up":
                sequence.extend(right)
                if left:
                    if not right or right[-1] != d_size - 1:
                        sequence.append(d_size - 1)
                    sequence.extend(reversed(left))
            else:
                sequence.extend(reversed(left))
                if right:
                    if not left or left[0] != 0:
                        sequence.append(0)
                    sequence.extend(right)

        elif algo == "C-SCAN":
            if dir_norm == "up":
                sequence.extend(right)
                if left:
                    if not right or right[-1] != d_size - 1:
                        sequence.append(d_size - 1)
                    sequence.append(0)
                    sequence.extend(left)
            else:
                sequence.extend(reversed(left))
                if right:
                    if not left or left[0] != 0:
                        sequence.append(0)
                    sequence.append(d_size - 1)
                    sequence.extend(reversed(right))

        elif algo == "LOOK":
            if dir_norm == "up":
                sequence.extend(right)
                sequence.extend(reversed(left))
            else:
                sequence.extend(reversed(left))
                sequence.extend(right)

    steps = []
    total_seek = 0
    for i in range(1, len(sequence)):
        dist = abs(sequence[i] - sequence[i - 1])
        total_seek += dist
        steps.append(
            {
                "step": i,
                "from": sequence[i - 1],
                "to": sequence[i],
                "distance": dist,
            }
        )

    avg_seek = round(total_seek / len(requests), 2)
    activity_logger.log(
        "STORAGE",
        f"Simulated {algo} Disk Scheduling",
        "INFO",
        f"requests={len(requests)}, total_seek={total_seek}, avg_seek={avg_seek}",
    )
    return {
        "algorithm": algo,
        "initial_head": head,
        "disk_size": d_size,
        "direction": dir_norm,
        "sequence": sequence,
        "steps": steps,
        "total_head_movement": total_seek,
        "avg_seek_distance": avg_seek,
    }


def compare_disk_algorithms(
    requests_raw: Any, head_raw: Any, disk_size: int = 200, direction: str = "up"
) -> Dict[str, Any]:
    results = []
    for algo in ("FCFS", "SSTF", "SCAN", "C-SCAN", "LOOK"):
        res = simulate_disk(
            requests_raw, head_raw, algorithm=algo, disk_size=disk_size, direction=direction
        )
        results.append(
            {
                "algorithm": algo,
                "total_head_movement": res["total_head_movement"],
                "avg_seek_distance": res["avg_seek_distance"],
            }
        )
    best = min(results, key=lambda r: r["total_head_movement"])["algorithm"]
    return {"comparison": results, "best_algorithm": best}
