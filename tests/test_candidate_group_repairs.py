from __future__ import annotations

import json
import tempfile
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from benchmark.manifest import load_manifest
from scripts.generate_candidate_group_repairs import generate_repaired_candidate_group


class CandidateGroupRepairsTest(unittest.TestCase):
    def test_generate_repaired_candidate_group_patches_failed_candidate_team(self) -> None:
        manifest = load_manifest(ROOT / "data" / "benchmark_manifest.json")
        failure_library = {
            "case_count": 1,
            "cases": [
                {
                    "case_id": "softmax_case",
                    "benchmark_id": "t1_softmax",
                    "candidate_id": "agent_cand1_t1_softmax",
                    "candidate_team": "agent_cand1",
                    "candidate_index": 1,
                    "fix_suggestion": {
                        "benchmark_id": "t1_softmax",
                        "candidate_id": "agent_cand1_t1_softmax",
                        "error_type": "wrong_result",
                        "prompt_hint": "Use stable softmax.",
                        "actions": ["Use stable softmax."],
                        "regression_tests": ["Compare with torch.softmax."],
                    },
                }
            ],
        }

        with tempfile.TemporaryDirectory() as temp_dir:
            submissions_dir = Path(temp_dir)
            for index in (1, 2):
                team_root = submissions_dir / f"agent_cand{index}"
                team_dir = team_root / "t1"
                team_dir.mkdir(parents=True)
                (team_dir / "softmax.py").write_text("# old softmax\n", encoding="utf-8")
                (team_root / "meta.json").write_text(
                    json.dumps(
                        {
                            "team_name": f"agent_cand{index}",
                            "generated_cases": ["t1_softmax", "t2_rope"],
                        }
                    ),
                    encoding="utf-8",
                )

            payload = generate_repaired_candidate_group(
                failure_library=failure_library,
                manifest=manifest,
                base_team_prefix="agent",
                target_team_prefix="agent_repaired",
                candidate_count=2,
                submissions_dir=submissions_dir,
                overwrite=False,
            )

            repaired_code = (submissions_dir / "agent_repaired_cand1" / "t1" / "softmax.py").read_text(
                encoding="utf-8"
            )
            copied_code = (submissions_dir / "agent_repaired_cand2" / "t1" / "softmax.py").read_text(
                encoding="utf-8"
            )

            self.assertIn("torch.max", repaired_code)
            self.assertEqual(copied_code, "# old softmax\n")
            self.assertEqual(payload["teams"][0]["failure_case_count"], 1)
            self.assertEqual(payload["teams"][1]["failure_case_count"], 0)
            self.assertTrue((submissions_dir / "agent_repaired_cand1" / "meta.json").exists())
            self.assertEqual(payload["teams"][0]["generated_cases"], ["t1_softmax", "t2_rope"])
            repaired_meta = json.loads(
                (submissions_dir / "agent_repaired_cand1" / "meta.json").read_text(encoding="utf-8")
            )
            self.assertEqual(repaired_meta["inherited_case_count"], 2)
            self.assertEqual(repaired_meta["case_file_count"], 1)


if __name__ == "__main__":
    unittest.main()
