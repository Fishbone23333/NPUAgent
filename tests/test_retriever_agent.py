from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from agents.planner import PlannerAgent
from agents.retriever import RetrieverAgent
from benchmark.manifest import load_manifest


class RetrieverAgentTest(unittest.TestCase):
    def test_retrieve_t1_gelu_context(self) -> None:
        manifest = load_manifest(ROOT / "data" / "benchmark_manifest.json")
        task = next(task for task in manifest["tasks"] if task["benchmark_id"] == "t1_gelu")
        plan = PlannerAgent().plan(task)
        context = RetrieverAgent(ROOT).retrieve(task, plan)

        self.assertIn("t1_gelu", context.query)
        self.assertTrue(context.results)
        self.assertTrue(any("t1_gelu" in item["path"] for item in context.results))
        self.assertFalse(any(item["path"].startswith("docs/failure_cases/") for item in context.results))

    def test_retrieve_softmax_includes_required_skills_and_failure_cases(self) -> None:
        manifest = load_manifest(ROOT / "data" / "benchmark_manifest.json")
        task = next(task for task in manifest["tasks"] if task["benchmark_id"] == "t1_softmax")
        plan = PlannerAgent().plan(task)
        context = RetrieverAgent(ROOT).retrieve(task, plan)
        paths = {item["path"] for item in context.results}

        self.assertIn("skills/reduction_ops/SKILL.md", paths)
        self.assertIn("skills/error_fix/SKILL.md", paths)
        self.assertIn("skills/performance/SKILL.md", paths)
        self.assertTrue(any(path.startswith("docs/failure_cases/") for path in paths))


if __name__ == "__main__":
    unittest.main()
