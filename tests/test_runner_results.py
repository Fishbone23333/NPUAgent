from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from benchmark.runner_results import import_runner_report, render_import_summary


class RunnerResultsTest(unittest.TestCase):
    def test_import_runner_report(self) -> None:
        payload = import_runner_report(ROOT / "tests" / "fixtures" / "runner_report_sample.json")

        self.assertEqual(payload["team_name"], "rule_based_agent")
        self.assertEqual(len(payload["candidate_results"]), 2)
        self.assertEqual(payload["candidate_results"][0]["benchmark_id"], "t1_gelu")
        self.assertTrue(payload["candidate_results"][0]["correct_i"])
        self.assertEqual(payload["candidate_results"][0]["correctness_details"]["max_abs_diff"], 0.0)
        self.assertEqual(payload["candidate_results"][0]["correctness_details"]["rtol"], 0.01)
        self.assertEqual(payload["candidate_results"][1]["error_type"], "wrong_result")
        self.assertEqual(payload["summary"]["fast_1_2"], 0.5)

    def test_import_runner_report_preserves_nested_correctness_details(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            report_path = Path(tmp) / "runner.json"
            report_path.write_text(
                """
{
  "team_name": "detail_agent",
  "device": "Ascend 910B",
  "bench_config": {"rtol": 0.01, "atol": 0.01},
  "cases": [
    {
      "case": "t1/gelu",
      "tier": "t1",
      "status": "pass",
      "correctness": {
        "passed": true,
        "output_count_match": true,
        "expected_shapes": [[2, 3]],
        "actual_shapes": [[2, 3]]
      },
      "correctness_details": {
        "dtype_match": true,
        "expected_dtypes": ["float16"],
        "actual_dtypes": ["float16"]
      },
      "max_abs_diff": 0.001,
      "max_rel_diff": 0.002,
      "baseline_ms": 1.0,
      "solution_ms": 0.5,
      "speedup": 2.0
    }
  ]
}
""",
                encoding="utf-8",
            )

            payload = import_runner_report(report_path)

        result = payload["candidate_results"][0]
        details = result["correctness_details"]
        self.assertTrue(result["correct_i"])
        self.assertTrue(details["output_count_match"])
        self.assertEqual(details["expected_shapes"], [[2, 3]])
        self.assertTrue(details["dtype_match"])
        self.assertEqual(details["expected_dtypes"], ["float16"])
        self.assertEqual(details["max_abs_diff"], 0.001)
        self.assertEqual(details["rtol"], 0.01)

    def test_render_import_summary(self) -> None:
        payload = import_runner_report(ROOT / "tests" / "fixtures" / "runner_report_sample.json")
        report = render_import_summary(payload)

        self.assertIn("Runner Import Summary", report)
        self.assertIn("t1/gelu", report)
        self.assertIn("fast_1.2", report)
        self.assertIn("max_abs", report)


if __name__ == "__main__":
    unittest.main()
