from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from reporter.candidate_judge import build_candidate_judge_report, render_candidate_judge_markdown


class CandidateJudgeReportTest(unittest.TestCase):
    def test_judge_ranks_correct_fast_candidate_first_and_marks_boundary(self) -> None:
        summary = {
            "team_prefix": "rag_agent",
            "devices": ["cpu"],
            "npu_verified": False,
            "candidate_count": 4,
            "tasks": [
                {
                    "benchmark_id": "t1_softmax",
                    "pass_at_1": 0.0,
                    "pass_at_4": 1.0,
                    "fast_1_0": 0.25,
                    "fast_1_1": 0.25,
                    "best_speedup_i": 1.25,
                    "candidates": [
                        {
                            "candidate_id": "cand1",
                            "candidate_team": "rag_agent_cand1",
                            "candidate_index": 1,
                            "compile_success": True,
                            "runtime_success": True,
                            "correct_i": False,
                            "error_type": "wrong_result",
                        },
                        {
                            "candidate_id": "cand2",
                            "candidate_team": "rag_agent_cand2",
                            "candidate_index": 2,
                            "compile_success": True,
                            "runtime_success": True,
                            "correct_i": True,
                            "latency_ms": 0.8,
                            "baseline_latency_ms": 1.0,
                            "speedup_i": 1.25,
                            "weighted_score": 62.5,
                        },
                    ],
                }
            ],
        }

        payload = build_candidate_judge_report(
            candidate_group_summary=summary,
            npu_cloud_verification={"accepted_for_competition_metrics": False},
        )
        report = render_candidate_judge_markdown(payload)

        self.assertEqual(payload["status"], "complete")
        self.assertEqual(payload["evidence_level"], "local_fixture_or_dry_run")
        self.assertFalse(payload["competition_metric_allowed"])
        self.assertEqual(payload["tasks"][0]["selected_candidate"]["candidate_id"], "cand2")
        self.assertEqual(payload["tasks"][0]["selected_candidate"]["classification"], "correct_fast_1_1")
        self.assertEqual(payload["tasks"][0]["next_action"], "keep_best_and_profile_variants")
        self.assertIn("Candidate Judge And Profiler Report", report)
        self.assertIn("Official claims require accepted real NPU runner evidence", report)

    def test_missing_summary_is_missing(self) -> None:
        payload = build_candidate_judge_report(candidate_group_summary=None)

        self.assertEqual(payload["status"], "missing")
        self.assertEqual(payload["task_count"], 0)


if __name__ == "__main__":
    unittest.main()
