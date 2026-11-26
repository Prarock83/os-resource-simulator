"""Comprehensive unit & integration test suite (valid, invalid, and boundary inputs)."""

from __future__ import annotations

import unittest

from src.analyzer import run_full_analysis
from src.bash_bridge import get_host_telemetry
from src.cpu_scheduler import compare_cpu_algorithms, simulate_cpu
from src.deadlock_manager import run_bankers_algorithm
from src.disk_scheduler import compare_disk_algorithms, simulate_disk
from src.memory_manager import (
    compare_memory_algorithms,
    simulate_page_replacement,
    simulate_partition_allocation,
)
from src.validators import SimulationValidationError


class TestCPUScheduler(unittest.TestCase):
    def setUp(self) -> None:
        self.procs = [
            {"pid": "P1", "arrival": 0, "burst": 5, "priority": 2},
            {"pid": "P2", "arrival": 1, "burst": 3, "priority": 1},
            {"pid": "P3", "arrival": 2, "burst": 1, "priority": 3},
        ]

    def test_valid_fcfs_and_compare(self) -> None:
        res = simulate_cpu(self.procs, algorithm="FCFS")
        self.assertEqual(res["metrics"]["total_time"], 9)
        self.assertGreater(res["metrics"]["cpu_utilization_pct"], 99.0)
        comp = compare_cpu_algorithms(self.procs, quantum=2)
        self.assertEqual(len(comp["comparison"]), 5)

    def test_boundary_single_process_with_idle(self) -> None:
        res = simulate_cpu([{"pid": "P1", "arrival": 4, "burst": 3, "priority": 1}], algorithm="RR", quantum=1)
        self.assertEqual(res["gantt"][0]["pid"], "IDLE")
        self.assertEqual(res["metrics"]["total_time"], 7)

    def test_invalid_inputs(self) -> None:
        with self.assertRaises(SimulationValidationError):
            simulate_cpu([], algorithm="FCFS")
        with self.assertRaises(SimulationValidationError):
            simulate_cpu([{"pid": "P1", "arrival": 0, "burst": 0, "priority": 1}], algorithm="SJF")
        with self.assertRaises(SimulationValidationError):
            simulate_cpu(
                [
                    {"pid": "P1", "arrival": 0, "burst": 2, "priority": 1},
                    {"pid": "P1", "arrival": 1, "burst": 2, "priority": 1},
                ],
                algorithm="FCFS",
            )
        with self.assertRaises(SimulationValidationError):
            simulate_cpu(self.procs, algorithm="RR", quantum=0)


class TestMemoryManager(unittest.TestCase):
    def test_valid_page_replacement(self) -> None:
        pages = [7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2]
        comp = compare_memory_algorithms(pages, 3)
        faults = {r["algorithm"]: r["page_faults"] for r in comp["comparison"]}
        self.assertLessEqual(faults["OPTIMAL"], faults["LRU"])

    def test_boundary_single_frame(self) -> None:
        res = simulate_page_replacement([1, 1, 2, 2], 1, algorithm="FIFO")
        self.assertEqual(res["page_faults"], 2)
        self.assertEqual(res["page_hits"], 2)

    def test_invalid_memory_inputs(self) -> None:
        with self.assertRaises(SimulationValidationError):
            simulate_page_replacement([1, -2, 3], 3, algorithm="LRU")
        with self.assertRaises(SimulationValidationError):
            simulate_page_replacement([1, 2, 3], 0, algorithm="FIFO")

    def test_partition_allocation(self) -> None:
        res = simulate_partition_allocation([100, 500, 200], [212, 50], strategy="BEST_FIT")
        self.assertEqual(res["allocated_count"], 2)


class TestDeadlockManager(unittest.TestCase):
    def test_safe_and_request_grant(self) -> None:
        avail = [3, 3, 2]
        max_m = [[7, 5, 3], [3, 2, 2], [9, 0, 2], [2, 2, 2], [4, 3, 3]]
        alloc = [[0, 1, 0], [2, 0, 0], [3, 0, 2], [2, 1, 1], [0, 0, 2]]
        res = run_bankers_algorithm(avail, max_m, alloc, request_pid=1, request_vector_raw=[1, 0, 2])
        self.assertTrue(res["is_safe"])
        self.assertTrue(res["request_evaluation"]["granted"])

    def test_unsafe_state_detection(self) -> None:
        res = run_bankers_algorithm([0, 0], [[2, 2], [2, 2]], [[1, 0], [0, 1]])
        self.assertFalse(res["is_safe"])

    def test_invalid_allocation_exceeds_max(self) -> None:
        with self.assertRaises(SimulationValidationError):
            run_bankers_algorithm([1], [[2]], [[3]])


class TestDiskScheduler(unittest.TestCase):
    def test_valid_disk_compare(self) -> None:
        reqs = [98, 183, 37, 122, 14, 124, 65, 67]
        comp = compare_disk_algorithms(reqs, 53, disk_size=200, direction="up")
        seeks = {r["algorithm"]: r["total_head_movement"] for r in comp["comparison"]}
        self.assertLess(seeks["SSTF"], seeks["FCFS"])

    def test_boundary_head_at_zero(self) -> None:
        res = simulate_disk([0, 199], 0, algorithm="LOOK", disk_size=200, direction="up")
        self.assertEqual(res["total_head_movement"], 199)

    def test_invalid_disk_request(self) -> None:
        with self.assertRaises(SimulationValidationError):
            simulate_disk([200], 50, algorithm="FCFS", disk_size=200)


class TestBashAndIntegration(unittest.TestCase):
    def test_bash_telemetry_and_full_analysis(self) -> None:
        tel = get_host_telemetry()
        self.assertIn("os_name", tel)
        self.assertGreater(tel["cpu_cores"], 0)
        summary = run_full_analysis(export_files=True)
        self.assertIn("cpu", summary)
        self.assertIn("memory", summary)
        self.assertIn("deadlock", summary)
        self.assertIn("disk", summary)


if __name__ == "__main__":
    unittest.main()
