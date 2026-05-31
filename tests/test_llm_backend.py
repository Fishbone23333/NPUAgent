from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from agents.coder import CoderAgent
from agents.llm_backend import FixtureLLMBackend, build_candidate_prompt, build_repair_prompt, extract_python_code
from agents.planner import PlannerAgent
from benchmark.manifest import load_manifest


class LLMBackendTest(unittest.TestCase):
    def test_extract_python_code_from_fence(self) -> None:
        text = """Here is code:
```python
class ModelNew:
    def forward(self, x):
        return x
```
"""
        self.assertIn("class ModelNew", extract_python_code(text) or "")

    def test_generate_with_fixture_llm_marks_unverified_metadata(self) -> None:
        manifest = load_manifest(ROOT / "data" / "benchmark_manifest.json")
        task = next(task for task in manifest["tasks"] if task["benchmark_id"] == "t1_gelu")
        plan = PlannerAgent().plan(task)
        backend = FixtureLLMBackend(
            {
                "t1_gelu": """
import torch
class ModelNew(torch.nn.Module):
    def forward(self, input_tensor):
        return input_tensor
"""
            }
        )
        candidates = CoderAgent().generate_with_llm(plan, task, [], backend, count=1)

        self.assertEqual(candidates[0].source, "llm_fixture")
        self.assertIn("ModelNew", candidates[0].code or "")
        self.assertFalse((candidates[0].llm_metadata or {})["backend_verified"])
        self.assertEqual((candidates[0].llm_metadata or {})["provider"], "fixture")

    def test_build_candidate_prompt_contains_task_constraints(self) -> None:
        manifest = load_manifest(ROOT / "data" / "benchmark_manifest.json")
        task = next(task for task in manifest["tasks"] if task["benchmark_id"] == "t1_softmax")
        plan = PlannerAgent().plan(task)
        request = build_candidate_prompt(plan=plan, task=task, retrieved_context=[], strategy="correctness_first")

        self.assertIn("t1_softmax", request.user_prompt)
        self.assertIn("Forward args", request.user_prompt)
        self.assertIn("ModelNew", request.system_prompt)

    def test_build_repair_prompt_contains_fixer_actions_and_original_code(self) -> None:
        manifest = load_manifest(ROOT / "data" / "benchmark_manifest.json")
        task = next(task for task in manifest["tasks"] if task["benchmark_id"] == "t1_softmax")
        request = build_repair_prompt(
            task=task,
            suggestion={
                "benchmark_id": "t1_softmax",
                "candidate_id": "bad",
                "error_type": "wrong_result",
                "severity": "high",
                "summary": "shape mismatch",
                "likely_causes": ["Output shape differs"],
                "actions": ["Align reshape"],
                "regression_tests": ["tiny tensor"],
                "prompt_hint": "preserve dim",
                "correctness_details": {"expected_shapes": [[2, 4]], "actual_shapes": [[2, 1]]},
            },
            retrieved_context=[{"path": "skills/error_fix/SKILL.md", "title": "Error Fix", "score": 9}],
            original_code="class ModelNew: pass",
        )

        self.assertIn("Align reshape", request.user_prompt)
        self.assertIn("expected_shapes", request.user_prompt)
        self.assertIn("class ModelNew: pass", request.user_prompt)
        self.assertTrue(request.metadata["has_original_code"])


if __name__ == "__main__":
    unittest.main()
