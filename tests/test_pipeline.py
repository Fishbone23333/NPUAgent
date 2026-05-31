from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from benchmark.manifest import load_manifest
from pipeline.dry_run import dry_run_manifest, dry_run_task


class PipelineTest(unittest.TestCase):
    def test_dry_run_task_emits_four_candidates(self) -> None:
        manifest = load_manifest(ROOT / "data" / "benchmark_manifest.json")
        payload = dry_run_task(manifest["tasks"][0])

        self.assertEqual(len(payload["candidates"]), 4)
        self.assertEqual(len(payload["results"]), 4)
        self.assertEqual(payload["summary"]["pass_at_4"], 1.0)
        self.assertIn("official_raw_score", payload["results"][0])
        self.assertIn("tier_weight", payload["results"][0])
        self.assertIn("official_weighted_score", payload["results"][0])

    def test_dry_run_manifest_covers_all_tasks(self) -> None:
        manifest = load_manifest(ROOT / "data" / "benchmark_manifest.json")
        payload = dry_run_manifest(manifest)

        self.assertEqual(payload["task_count"], len(manifest["tasks"]))
        self.assertEqual(payload["candidate_count"], len(manifest["tasks"]) * 4)
        self.assertEqual(payload["overall_summary"]["pass_at_4"], 1.0)


if __name__ == "__main__":
    unittest.main()
