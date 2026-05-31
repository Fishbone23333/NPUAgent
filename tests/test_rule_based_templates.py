from __future__ import annotations

import ast
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from agents.rule_based_templates import render_rule_based_model, render_strategy_model, supported_benchmark_ids, supported_strategy_keys
from benchmark.manifest import load_manifest


class RuleBasedTemplatesTest(unittest.TestCase):
    def test_t1_gelu_template_contains_model_new(self) -> None:
        source = render_rule_based_model("t1_gelu")

        self.assertIn("class ModelNew", source)
        self.assertIn("torch.nn.functional.gelu", source)
        self.assertNotIn("class Model(", source)

    def test_supported_cases_cover_all_t1_templates(self) -> None:
        supported = supported_benchmark_ids()

        self.assertEqual(len(supported), 13)
        self.assertIn("t1_sigmoid_scale_sum", supported)

    def test_supported_cases_cover_manifest_and_parse(self) -> None:
        manifest = load_manifest(ROOT / "data" / "benchmark_manifest.json")
        manifest_ids = {task["benchmark_id"] for task in manifest["tasks"]}
        supported = set(supported_benchmark_ids())

        self.assertEqual(supported, manifest_ids)
        for benchmark_id in supported:
            source = render_rule_based_model(benchmark_id)
            ast.parse(source)
            self.assertIn("class ModelNew", source)

    def test_strategy_templates_parse_for_every_supported_case(self) -> None:
        supported = set(supported_benchmark_ids())
        grouped = {benchmark_id: 0 for benchmark_id in supported}

        for benchmark_id, strategy in supported_strategy_keys():
            source = render_strategy_model(benchmark_id, strategy)
            ast.parse(source)
            self.assertIn("class ModelNew", source)
            grouped[benchmark_id] += 1

        self.assertTrue(all(count == 4 for count in grouped.values()))


if __name__ == "__main__":
    unittest.main()
