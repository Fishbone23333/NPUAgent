from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from benchmark.baseline import run_seed_baseline
from benchmark.manifest import load_manifest


class SeedBaselineTest(unittest.TestCase):
    def test_seed_baseline_runs_for_all_seed_tasks(self) -> None:
        manifest = load_manifest(ROOT / "data" / "seed_benchmark_manifest.json")
        for task in manifest["tasks"]:
            result = run_seed_baseline(task, repeats=2)
            self.assertEqual(result["benchmark_id"], task["benchmark_id"])
            self.assertGreaterEqual(result["latency_ms"], 0.0)
            self.assertIsNotNone(result["output_preview"])


if __name__ == "__main__":
    unittest.main()
