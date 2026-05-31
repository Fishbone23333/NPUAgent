from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from runtime.cloud_results import (
    ACCEPTED_STATUS,
    WEAK_STATUS,
    build_cloud_result_verification,
    render_cloud_result_verification,
)


def write_runner_report(path: Path, team_name: str, *, device: str, correct: bool = True) -> None:
    payload = {
        "team_name": team_name,
        "device": device,
        "timestamp": "2026-05-31T10:30:00",
        "bench_config": {"iterations": 100},
        "cases": [
            {
                "case": "t1/gelu",
                "tier": "t1",
                "status": "pass" if correct else "fail",
                "correctness": correct,
                "max_abs_diff": 0.0 if correct else 0.1,
                "max_rel_diff": 0.0 if correct else 0.2,
                "baseline_ms": 1.0 if correct else None,
                "solution_ms": 0.8 if correct else None,
                "speedup": 1.25 if correct else None,
                "score": 60.0 if correct else 0.0,
                "weighted_score": 60.0 if correct else 0.0,
                "error": None if correct else "numeric mismatch",
            }
        ],
        "summary": {"total": 1, "passed": 1 if correct else 0, "failed": 0 if correct else 1},
    }
    path.write_text(json.dumps(payload), encoding="utf-8")


def write_runner_report_without_performance(path: Path, team_name: str, *, device: str) -> None:
    payload = {
        "team_name": team_name,
        "device": device,
        "timestamp": "2026-05-31T10:30:00",
        "bench_config": {"iterations": 100},
        "cases": [
            {
                "case": "t1/gelu",
                "tier": "t1",
                "status": "pass",
                "correctness": True,
                "max_abs_diff": 0.0,
                "max_rel_diff": 0.0,
                "error": None,
            }
        ],
        "summary": {"total": 1, "passed": 1, "failed": 0},
    }
    path.write_text(json.dumps(payload), encoding="utf-8")


def ready_environment() -> dict[str, object]:
    return {
        "ready_for_official_runner": True,
        "modules": {
            "torch_npu": {"available": True},
        },
        "npu": {
            "torch_npu_available": True,
            "device_count": 1,
            "device_name": "Ascend 910B",
        },
    }


class CloudResultsTest(unittest.TestCase):
    def test_cpu_runner_reports_are_weak_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            runner_dir = Path(tmp)
            for index in range(1, 5):
                write_runner_report(runner_dir / f"rag_agent_cand{index}.json", f"rag_agent_cand{index}", device="cpu")

            payload = build_cloud_result_verification(
                environment=None,
                runner_dir=runner_dir,
                team_prefix="rag_agent",
                candidate_count=4,
                min_task_count=1,
            )
            report = render_cloud_result_verification(payload)

        self.assertEqual(payload["status"], WEAK_STATUS)
        self.assertFalse(payload["accepted_for_competition_metrics"])
        self.assertIn("environment_ready_for_official_runner", report)
        self.assertTrue(payload["final_gates_open"])

    def test_ready_environment_and_npu_reports_are_accepted(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            runner_dir = Path(tmp)
            for index in range(1, 5):
                write_runner_report(
                    runner_dir / f"rag_agent_cand{index}.json",
                    f"rag_agent_cand{index}",
                    device="Ascend 910B",
                )

            payload = build_cloud_result_verification(
                environment=ready_environment(),
                runner_dir=runner_dir,
                team_prefix="rag_agent",
                candidate_count=4,
                min_task_count=1,
            )

        self.assertEqual(payload["status"], ACCEPTED_STATUS)
        self.assertTrue(payload["accepted_for_competition_metrics"])
        self.assertFalse(payload["final_gates_open"])
        self.assertEqual(payload["summary"]["task_count"], 1)
        self.assertEqual(payload["summary"]["task_pass_at_4"], 1.0)
        self.assertTrue(payload["metric_quality"]["correctness_metrics_complete"])
        self.assertTrue(payload["metric_quality"]["performance_metrics_complete_for_correct"])

    def test_missing_performance_metrics_keep_npu_reports_out_of_competition_metrics(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            runner_dir = Path(tmp)
            for index in range(1, 5):
                write_runner_report_without_performance(
                    runner_dir / f"rag_agent_cand{index}.json",
                    f"rag_agent_cand{index}",
                    device="Ascend 910B",
                )

            payload = build_cloud_result_verification(
                environment=ready_environment(),
                runner_dir=runner_dir,
                team_prefix="rag_agent",
                candidate_count=4,
                min_task_count=1,
            )
            report = render_cloud_result_verification(payload)

        self.assertFalse(payload["accepted_for_competition_metrics"])
        self.assertTrue(payload["metric_quality"]["correctness_metrics_complete"])
        self.assertFalse(payload["metric_quality"]["performance_metrics_complete_for_correct"])
        self.assertIn("runner_performance_metrics_complete_for_correct", report)
        self.assertIn("Missing Performance Metrics", report)


if __name__ == "__main__":
    unittest.main()
