from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from benchmark.manifest import load_manifest, summarize_manifest


class ManifestTest(unittest.TestCase):
    def test_real_manifest_loads(self) -> None:
        manifest = load_manifest(ROOT / "data" / "benchmark_manifest.json")
        summary = summarize_manifest(manifest)

        self.assertEqual(summary["task_count"], 13)
        self.assertIn("activation", summary["counts_by_type"])
        self.assertIn("matmul", summary["counts_by_type"])
        self.assertIn("normalization", summary["counts_by_type"])

    def test_seed_manifest_loads(self) -> None:
        manifest = load_manifest(ROOT / "data" / "seed_benchmark_manifest.json")
        summary = summarize_manifest(manifest)

        self.assertEqual(summary["task_count"], 3)
        self.assertEqual(summary["counts_by_type"]["elementwise"], 1)
        self.assertEqual(summary["counts_by_type"]["broadcast"], 1)
        self.assertEqual(summary["counts_by_type"]["reduction"], 1)


if __name__ == "__main__":
    unittest.main()
