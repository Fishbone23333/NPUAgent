from __future__ import annotations

import json
import subprocess
import tempfile
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from benchmark.candidate_groups import (
    load_candidate_group_reports,
    render_candidate_group_summary,
    summarize_candidate_group,
)


def write_runner_report(path: Path, team_name: str, status: str, correctness: bool, speedup: float | None) -> None:
    payload = {
        "team_name": team_name,
        "device": "npu",
        "cases": [
            {
                "case": "t1/gelu",
                "tier": "t1",
                "status": status,
                "correctness": correctness,
                "baseline_ms": 1.0 if speedup is not None else None,
                "solution_ms": (1.0 / speedup) if speedup else None,
                "speedup": speedup,
                "score": 60.0 if correctness else 0.0,
                "weighted_score": 60.0 if correctness else 0.0,
                "error": None if correctness else "numeric mismatch",
            }
        ],
        "summary": {"total": 1, "passed": 1 if correctness else 0, "failed": 0 if correctness else 1},
    }
    path.write_text(json.dumps(payload), encoding="utf-8")


class CandidateGroupsTest(unittest.TestCase):
    def test_summarize_candidate_group_computes_task_pass_at_4(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            runner_dir = Path(temp_dir)
            write_runner_report(runner_dir / "agent_cand1.json", "agent_cand1", "fail", False, None)
            write_runner_report(runner_dir / "agent_cand2.json", "agent_cand2", "pass", True, 1.3)
            write_runner_report(runner_dir / "agent_cand3.json", "agent_cand3", "fail", False, None)
            write_runner_report(runner_dir / "agent_cand4.json", "agent_cand4", "pass", True, 0.9)

            reports = load_candidate_group_reports(runner_dir, team_prefix="agent", candidate_count=4)
            payload = summarize_candidate_group(reports)
            report = render_candidate_group_summary(payload)

            self.assertEqual(payload["task_count"], 1)
            self.assertEqual(payload["task_pass_at_1"], 0.0)
            self.assertEqual(payload["task_pass_at_4"], 1.0)
            self.assertEqual(payload["task_fast_1_0"], 0.25)
            self.assertAlmostEqual(payload["tasks"][0]["task_best_weighted_score"], 63.0)
            self.assertAlmostEqual(payload["official_score_summary"]["total_task_best_weighted_score"], 63.0)
            self.assertAlmostEqual(payload["official_score_summary"]["max_possible_weighted_score"], 100.0)
            self.assertEqual(payload["official_score_summary"]["tiers"]["t1"]["pass_at_4_task_count"], 1)
            self.assertIn("Candidate Group Summary", report)
            self.assertIn("Tier Score Summary", report)

    def test_summary_script_refuses_to_overwrite_with_empty_runner_dir(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            metrics_output = temp_root / "summary.json"
            report_output = temp_root / "summary.md"
            result = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "scripts" / "summarize_candidate_group_results.py"),
                    "--runner-dir",
                    str(temp_root / "missing_runner_results"),
                    "--metrics-output",
                    str(metrics_output),
                    "--report-output",
                    str(report_output),
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 2)
            self.assertIn("Refusing to overwrite", result.stderr)
            self.assertFalse(metrics_output.exists())
            self.assertFalse(report_output.exists())


if __name__ == "__main__":
    unittest.main()
