from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from agents.repair_generator import RepairGenerator
from agents.rule_based_templates import render_repair_model, supported_repair_keys


class RepairGeneratorTest(unittest.TestCase):
    def test_render_softmax_repair(self) -> None:
        code = render_repair_model("t1_softmax", "wrong_result")

        self.assertIn("torch.max", code)
        self.assertIn("torch.exp", code)
        self.assertIn(("t1_softmax", "wrong_result"), supported_repair_keys())

    def test_generate_repair_candidate(self) -> None:
        repair = RepairGenerator().generate(
            {
                "benchmark_id": "t1_softmax",
                "candidate_id": "cand",
                "error_type": "wrong_result",
                "prompt_hint": "fix softmax",
                "actions": ["use stable softmax"],
                "regression_tests": ["small tensor"],
            }
        )

        self.assertEqual(repair.source, "rule_based_repair_template")
        self.assertIn("ModelNew", repair.code or "")


if __name__ == "__main__":
    unittest.main()

