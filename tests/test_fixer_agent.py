from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from agents.fixer import FixerAgent, build_fix_plan, classify_error


class FixerAgentTest(unittest.TestCase):
    def test_classify_wrong_result(self) -> None:
        result = {"correct_i": False, "error": "numeric mismatch"}
        self.assertEqual(classify_error(result), "wrong_result")

    def test_missing_dependency_suggestion(self) -> None:
        result = {
            "benchmark_id": "t1_gelu",
            "candidate_id": "cand_1",
            "correct_i": None,
            "error_type": "missing_dependency",
        }
        suggestion = FixerAgent().suggest(result)
        self.assertEqual(suggestion.severity, "environment")
        self.assertIn("MindSpore/AKG/Ascend environment", " ".join(suggestion.actions))

    def test_wrong_result_uses_correctness_details(self) -> None:
        result = {
            "benchmark_id": "t1_softmax",
            "candidate_id": "bad",
            "correct_i": False,
            "error_type": "wrong_result",
            "correctness_details": {
                "output_count_match": False,
                "shape_match": False,
                "expected_shapes": [[2, 4]],
                "actual_shapes": [[2, 1]],
                "dtype_match": False,
                "expected_dtypes": ["float16"],
                "actual_dtypes": ["float32"],
            },
        }

        suggestion = FixerAgent().suggest(result)
        actions = " ".join(suggestion.actions)
        causes = " ".join(suggestion.likely_causes)

        self.assertIn("same number of tensors", actions)
        self.assertIn("Align reshape", actions)
        self.assertIn("Preserve the reference dtype", actions)
        self.assertIn("Output shape differs", causes)

    def test_build_fix_plan_groups_failures(self) -> None:
        plan = build_fix_plan(
            [
                {"benchmark_id": "t1_gelu", "candidate_id": "ok", "correct_i": True, "speedup_i": 1.2},
                {"benchmark_id": "t1_softmax", "candidate_id": "bad", "correct_i": False, "error_type": "wrong_result"},
            ]
        )
        self.assertEqual(plan["failed_count"], 1)
        self.assertEqual(plan["error_type_counts"]["wrong_result"], 1)


if __name__ == "__main__":
    unittest.main()
