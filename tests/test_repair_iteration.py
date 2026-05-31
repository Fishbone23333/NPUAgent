from __future__ import annotations

import tempfile
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from benchmark.manifest import load_manifest
from scripts.run_repair_iteration import apply_repairs, validate_package


class RepairIterationTest(unittest.TestCase):
    def test_apply_repairs_writes_supported_repair_template(self) -> None:
        manifest = load_manifest(ROOT / "data" / "benchmark_manifest.json")
        plan = {
            "failed_count": 1,
            "suggestions": [
                {
                    "benchmark_id": "t1_softmax",
                    "candidate_id": "softmax_bad",
                    "error_type": "wrong_result",
                    "prompt_hint": "Check softmax dim and numerical stability.",
                    "actions": ["Use stable softmax."],
                    "regression_tests": ["Compare with torch.softmax on the last dimension."],
                }
            ],
        }

        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            base_dir = temp_root / "base"
            target_dir = temp_root / "repaired"
            (base_dir / "t1").mkdir(parents=True)
            (base_dir / "t1" / "softmax.py").write_text("# old candidate\n", encoding="utf-8")

            metadata = apply_repairs(
                plan=plan,
                manifest=manifest,
                base_dir=base_dir,
                target_dir=target_dir,
                base_team="base",
                team="repaired",
                overwrite=False,
            )

            repaired_code = (target_dir / "t1" / "softmax.py").read_text(encoding="utf-8")
            self.assertIn("torch.max", repaired_code)
            self.assertEqual(len(metadata["written_files"]), 1)
            self.assertEqual(metadata["repairs"][0]["source"], "rule_based_repair_template")

    def test_validate_package_skips_missing_validator(self) -> None:
        payload = validate_package(
            ROOT / "missing.tar.gz",
            ROOT / "missing_validate_submission.py",
            ROOT / "missing_bench_dir",
        )

        self.assertEqual(payload["status"], "skipped_missing_validator")


if __name__ == "__main__":
    unittest.main()
