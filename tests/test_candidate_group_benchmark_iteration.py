from __future__ import annotations

import argparse
import json
import tempfile
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from scripts.run_candidate_group_benchmark_iteration import run_candidate_group_benchmark_iteration


def write_runner_report(path: Path, team_name: str, *, correct: bool, speedup: float | None) -> None:
    payload = {
        "team_name": team_name,
        "device": "npu",
        "cases": [
            {
                "case": "t1/gelu",
                "tier": "t1",
                "status": "pass" if correct else "fail",
                "correctness": correct,
                "max_abs_diff": 0.0 if correct else 0.2,
                "max_rel_diff": 0.0 if correct else 0.3,
                "baseline_ms": 1.0 if speedup is not None else None,
                "solution_ms": (1.0 / speedup) if speedup else None,
                "speedup": speedup,
                "score": 60.0 if correct else 0.0,
                "weighted_score": 60.0 if correct else 0.0,
                "error": None if correct else "numeric mismatch",
            }
        ],
        "summary": {
            "total": 1,
            "passed": 1 if correct else 0,
            "failed": 0 if correct else 1,
        },
    }
    path.write_text(json.dumps(payload), encoding="utf-8")


def make_args(temp_root: Path) -> argparse.Namespace:
    runner_json_dir = temp_root / "runner_json"
    runner_json_dir.mkdir()
    write_runner_report(runner_json_dir / "agent_cand1.json", "agent_cand1", correct=False, speedup=None)
    write_runner_report(runner_json_dir / "agent_cand2.json", "agent_cand2", correct=True, speedup=1.4)
    write_runner_report(runner_json_dir / "agent_cand3.json", "agent_cand3", correct=False, speedup=None)
    write_runner_report(runner_json_dir / "agent_cand4.json", "agent_cand4", correct=True, speedup=0.9)
    return argparse.Namespace(
        team_prefix="agent",
        candidate_count=4,
        manifest=ROOT / "data" / "benchmark_manifest.json",
        submissions_dir=ROOT / "outputs" / "submissions",
        bench_dir=ROOT / ".external" / "akg" / "akg_agents" / "benchmark" / "akg_kernels_bench_lite",
        runner_script=None,
        runner_output_dir=temp_root / "runner_output",
        runner_json_dir=runner_json_dir,
        skip_run=True,
        require_npu=False,
        rtol=1e-2,
        atol=1e-2,
        warmup=10,
        iterations=100,
        num_trials=3,
        timeout=300,
        dry_run_smoke=False,
        asset_index=ROOT / "data" / "asset_index.json",
        env_json_output=temp_root / "reports" / "npu_environment.json",
        env_report_output=temp_root / "reports" / "npu_environment.md",
        iteration_output=temp_root / "metrics" / "group_iteration.json",
        group_metrics_output=temp_root / "metrics" / "group_summary.json",
        group_report_output=temp_root / "reports" / "group_summary.md",
        stop_on_failure=False,
    )


class CandidateGroupBenchmarkIterationTest(unittest.TestCase):
    def test_group_iteration_imports_existing_runner_reports(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            args = make_args(Path(temp_dir))
            payload = run_candidate_group_benchmark_iteration(args)

            self.assertEqual(payload["status"], "complete")
            self.assertEqual(payload["task_pass_at_4"], 1.0)
            self.assertEqual(payload["task_fast_1_0"], 0.25)
            self.assertTrue(args.group_metrics_output.exists())
            self.assertTrue(args.group_report_output.exists())
            report = args.group_report_output.read_text(encoding="utf-8")
            self.assertIn("Candidate Group Summary", report)
            self.assertIn("task Pass@4: 1.00", report)


if __name__ == "__main__":
    unittest.main()
