from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from agents.coder import CoderAgent
from agents.llm_backend import FixtureLLMBackend
from agents.planner import PlannerAgent
from benchmark.manifest import load_manifest


class CoderContextTest(unittest.TestCase):
    def test_generate_with_context_uses_rule_template_for_supported_case(self) -> None:
        manifest = load_manifest(ROOT / "data" / "benchmark_manifest.json")
        task = next(task for task in manifest["tasks"] if task["benchmark_id"] == "t1_gelu")
        plan = PlannerAgent().plan(task)
        candidates = CoderAgent().generate_with_context(
            plan,
            [{"path": "docs/benchmark_notes/t1_gelu.md", "score": 10}],
        )

        self.assertEqual(len(candidates), 4)
        self.assertEqual(candidates[0].source, "rule_based_strategy_template")
        self.assertIn("ModelNew", candidates[0].code or "")
        self.assertEqual(candidates[1].source, "rule_based_strategy_template")
        self.assertIn("torch.erf", candidates[1].code or "")

    def test_generate_repair_with_llm_feeds_fixer_suggestion_back_to_coder(self) -> None:
        manifest = load_manifest(ROOT / "data" / "benchmark_manifest.json")
        task = next(task for task in manifest["tasks"] if task["benchmark_id"] == "t1_softmax")
        backend = FixtureLLMBackend(
            {
                "t1_softmax": """
import torch

class ModelNew(torch.nn.Module):
    def forward(self, input_tensor):
        return torch.softmax(input_tensor, dim=-1)
"""
            }
        )

        repair = CoderAgent().generate_repair_with_llm(
            {
                "benchmark_id": "t1_softmax",
                "candidate_id": "bad",
                "error_type": "wrong_result",
                "severity": "high",
                "summary": "wrong softmax dim",
                "likely_causes": ["Softmax dimension differs"],
                "actions": ["Use the same dim argument as the reference Model."],
                "regression_tests": ["tiny tensor"],
                "prompt_hint": "repair softmax dim",
            },
            task,
            [{"path": "skills/error_fix/SKILL.md", "score": 5}],
            backend,
            original_code="class ModelNew: pass",
        )

        self.assertEqual(repair.candidate_id, "bad_llm_repair_1")
        self.assertEqual(repair.source, "llm_repair_fixture")
        self.assertIn("ModelNew", repair.code or "")
        metadata = repair.llm_metadata or {}
        self.assertEqual(metadata["repair_source"]["source_candidate_id"], "bad")
        self.assertIn("repair_wrong_result", metadata["request"]["strategy"])
        self.assertFalse(metadata["backend_verified"])


if __name__ == "__main__":
    unittest.main()
