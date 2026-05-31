from __future__ import annotations

import tempfile
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from benchmark.manifest import load_manifest
from scripts.generate_candidate_group_submissions import generate_candidate_group, team_name


class CandidateGroupSubmissionsTest(unittest.TestCase):
    def test_team_name(self) -> None:
        self.assertEqual(team_name("rag_agent", 0), "rag_agent_cand1")
        self.assertEqual(team_name("rag_agent", 3), "rag_agent_cand4")

    def test_generate_candidate_group_writes_four_teams(self) -> None:
        manifest = load_manifest(ROOT / "data" / "benchmark_manifest.json")
        with tempfile.TemporaryDirectory() as temp_dir:
            output_dir = Path(temp_dir)
            payload = generate_candidate_group(
                manifest=manifest,
                selected_ids=["t1_gelu"],
                team_prefix="test_agent",
                candidate_count=4,
                output_dir=output_dir,
                retrieval_limit=2,
            )

            self.assertEqual(len(payload["teams"]), 4)
            for index in range(1, 5):
                team_dir = output_dir / f"test_agent_cand{index}"
                self.assertTrue((team_dir / "meta.json").exists())
                self.assertTrue((team_dir / "t1" / "gelu.py").exists())
                code = (team_dir / "t1" / "gelu.py").read_text(encoding="utf-8")
                self.assertIn("ModelNew", code)


if __name__ == "__main__":
    unittest.main()
