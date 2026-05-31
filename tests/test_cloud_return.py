from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from runtime.cloud_return import process_cloud_return


def write_runner_report(path: Path, team_name: str, *, correct: bool, device: str = "Ascend 910B") -> None:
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
                "max_abs_diff": 0.0 if correct else 0.2,
                "max_rel_diff": 0.0 if correct else 0.3,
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


def write_environment(path: Path, *, ready: bool = True) -> None:
    payload = {
        "ready_for_official_runner": ready,
        "modules": {"torch_npu": {"available": ready}},
        "npu": {
            "torch_npu_available": ready,
            "device_count": 1 if ready else 0,
            "device_name": "Ascend 910B" if ready else None,
        },
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


class CloudReturnTest(unittest.TestCase):
    def test_process_cloud_return_writes_summary_verification_and_failures(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            runner_dir = root / "runner"
            runner_dir.mkdir()
            write_runner_report(runner_dir / "rag_agent_cand1.json", "rag_agent_cand1", correct=False)
            write_runner_report(runner_dir / "rag_agent_cand2.json", "rag_agent_cand2", correct=True)
            write_runner_report(runner_dir / "rag_agent_cand3.json", "rag_agent_cand3", correct=True)
            write_runner_report(runner_dir / "rag_agent_cand4.json", "rag_agent_cand4", correct=True)
            environment = root / "reports" / "npu_environment.json"
            write_environment(environment)

            payload = process_cloud_return(
                root=root,
                manifest_path=ROOT / "data" / "benchmark_manifest.json",
                runner_dir=runner_dir,
                environment_path=environment,
                team_prefix="rag_agent",
                candidate_count=4,
                min_task_count=1,
                group_metrics_output=root / "metrics" / "group_summary.json",
                group_report_output=root / "reports" / "group_summary.md",
                verification_json_output=root / "reports" / "verification.json",
                verification_report_output=root / "reports" / "verification.md",
                failure_json_dir=root / "data" / "failure_cases",
                failure_docs_dir=root / "docs" / "failure_cases",
                failure_library_output=root / "data" / "failure_cases" / "index.json",
                failure_report_output=root / "docs" / "failure_cases" / "index.md",
                project_status_json=root / "reports" / "project_status.json",
                project_status_report=root / "reports" / "project_status.md",
                return_json_output=root / "reports" / "return.json",
                return_report_output=root / "reports" / "return.md",
            )

            self.assertEqual(payload["status"], "accepted_for_competition_metrics")
            self.assertTrue((root / "reports" / "verification.md").exists())
            self.assertTrue((root / "docs" / "failure_cases" / "index.md").exists())
            self.assertEqual(payload["failure_library"]["case_count"], 1)
            self.assertEqual(payload["failure_library"]["npu_verified_count"], 1)
            self.assertTrue((root / "reports" / "project_status.md").exists())


if __name__ == "__main__":
    unittest.main()
