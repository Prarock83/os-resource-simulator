"""Memory Management Simulator: Page Replacement (FIFO, LRU, Optimal) & Partition Allocation."""

from __future__ import annotations

from typing import Any, Dict, List

from .logger import activity_logger
from .validators import SimulationValidationError, validate_memory_inputs


def simulate_page_replacement(
    pages_raw: Any, frames_raw: Any, algorithm: str = "LRU"
) -> Dict[str, Any]:
    pages, frame_count = validate_memory_inputs(pages_raw, frames_raw)
    algo = str(algorithm).strip().upper()
    valid = {"FIFO", "LRU", "OPTIMAL"}
    if algo not in valid:
        raise SimulationValidationError(
            f"Unsupported page replacement algorithm '{algorithm}'. Choose from: {', '.join(sorted(valid))}."
        )

    frames: List[int] = []
    fifo_pointer = 0
    last_used: Dict[int, int] = {}
    steps: List[Dict[str, Any]] = []
    faults = 0
    hits = 0

    for idx, page in enumerate(pages):
        evicted = None
        if page in frames:
            hits += 1
            status = "HIT"
            last_used[page] = idx
        else:
            faults += 1
            status = "FAULT"
            if len(frames) < frame_count:
                frames.append(page)
            else:
                if algo == "FIFO":
                    evicted = frames[fifo_pointer]
                    frames[fifo_pointer] = page
                    fifo_pointer = (fifo_pointer + 1) % frame_count
                elif algo == "LRU":
                    lru_page = min(frames, key=lambda p: last_used.get(p, -1))
                    evict_idx = frames.index(lru_page)
                    evicted = lru_page
                    frames[evict_idx] = page
                elif algo == "OPTIMAL":
                    future_slice = pages[idx + 1 :]
                    farthest_pos = -1
                    evict_idx = 0
                    for f_i, f_page in enumerate(frames):
                        if f_page not in future_slice:
                            evict_idx = f_i
                            break
                        pos = future_slice.index(f_page)
                        if pos > farthest_pos:
                            farthest_pos = pos
                            evict_idx = f_i
                    evicted = frames[evict_idx]
                    frames[evict_idx] = page
            last_used[page] = idx

        padded = list(frames) + [None] * (frame_count - len(frames))
        steps.append(
            {
                "step": idx + 1,
                "page": page,
                "status": status,
                "evicted": evicted,
                "frames": padded,
            }
        )

    total = len(pages)
    fault_rate = round((faults / total) * 100.0, 2)
    hit_ratio = round((hits / total) * 100.0, 2)

    activity_logger.log(
        "MEMORY",
        f"Simulated {algo} Page Replacement",
        "INFO",
        f"pages={total}, frames={frame_count}, faults={faults}, hit_ratio={hit_ratio}%",
    )

    return {
        "algorithm": algo,
        "frame_count": frame_count,
        "total_references": total,
        "page_faults": faults,
        "page_hits": hits,
        "fault_rate_pct": fault_rate,
        "hit_ratio_pct": hit_ratio,
        "steps": steps,
    }


def compare_memory_algorithms(pages_raw: Any, frames_raw: Any) -> Dict[str, Any]:
    results = []
    for algo in ("FIFO", "LRU", "OPTIMAL"):
        res = simulate_page_replacement(pages_raw, frames_raw, algo)
        results.append(
            {
                "algorithm": algo,
                "page_faults": res["page_faults"],
                "page_hits": res["page_hits"],
                "fault_rate_pct": res["fault_rate_pct"],
                "hit_ratio_pct": res["hit_ratio_pct"],
            }
        )
    best = min(results, key=lambda r: r["page_faults"])["algorithm"]
    return {"comparison": results, "best_algorithm": best}


def simulate_partition_allocation(
    blocks_raw: Any, process_sizes_raw: Any, strategy: str = "FIRST_FIT"
) -> Dict[str, Any]:
    if not isinstance(blocks_raw, list) or not blocks_raw:
        raise SimulationValidationError("Memory blocks list must be non-empty.")
    if not isinstance(process_sizes_raw, list) or not process_sizes_raw:
        raise SimulationValidationError("Process sizes list must be non-empty.")

    try:
        blocks = [int(b) for b in blocks_raw]
        procs = [int(p) for p in process_sizes_raw]
    except (TypeError, ValueError) as exc:
        raise SimulationValidationError("Block and process sizes must be integers.") from exc

    if any(b <= 0 for b in blocks) or any(p <= 0 for p in procs):
        raise SimulationValidationError("Block and process sizes must be strictly positive.")

    strat = str(strategy).strip().upper()
    if strat not in {"FIRST_FIT", "BEST_FIT", "WORST_FIT"}:
        raise SimulationValidationError("Strategy must be FIRST_FIT, BEST_FIT, or WORST_FIT.")

    remaining = list(blocks)
    allocations = []
    internal_frag = 0

    for i, p_size in enumerate(procs):
        chosen_idx = -1
        candidates = [idx for idx, b_size in enumerate(remaining) if b_size >= p_size]
        if candidates:
            if strat == "FIRST_FIT":
                chosen_idx = candidates[0]
            elif strat == "BEST_FIT":
                chosen_idx = min(candidates, key=lambda idx: remaining[idx])
            elif strat == "WORST_FIT":
                chosen_idx = max(candidates, key=lambda idx: remaining[idx])

        if chosen_idx != -1:
            frag = remaining[chosen_idx] - p_size
            internal_frag += frag
            remaining[chosen_idx] -= p_size
            allocations.append(
                {
                    "process": f"P{i + 1}",
                    "size": p_size,
                    "block_index": chosen_idx + 1,
                    "allocated": True,
                    "remaining_in_block": remaining[chosen_idx],
                }
            )
        else:
            allocations.append(
                {
                    "process": f"P{i + 1}",
                    "size": p_size,
                    "block_index": None,
                    "allocated": False,
                    "remaining_in_block": None,
                }
            )

    allocated_count = sum(1 for a in allocations if a["allocated"])
    activity_logger.log(
        "MEMORY",
        f"Partition allocation ({strat})",
        "INFO",
        f"allocated={allocated_count}/{len(procs)}, total_free={sum(remaining)}",
    )
    return {
        "strategy": strat,
        "initial_blocks": blocks,
        "remaining_blocks": remaining,
        "allocations": allocations,
        "allocated_count": allocated_count,
        "unallocated_count": len(procs) - allocated_count,
        "total_free_memory": sum(remaining),
    }
