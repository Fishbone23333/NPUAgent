from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from fill_project_book import build_paragraph_updates, profile_value


class FillProjectBookTest(unittest.TestCase):
    def test_profile_value_uses_fallback_for_missing_or_placeholder(self) -> None:
        self.assertEqual(profile_value({}, "team_name", "待补充"), "待补充")
        self.assertEqual(profile_value({"team_name": "待补充"}, "team_name", "fallback"), "fallback")
        self.assertEqual(profile_value({"team_name": "NPUAgent"}, "team_name", "fallback"), "NPUAgent")

    def test_paragraph_updates_include_latest_project_evidence_terms(self) -> None:
        text = "\n".join(build_paragraph_updates().values())

        self.assertIn("akg_kernels_bench_lite", text)
        self.assertIn("rag_agent_cand1..4", text)
        self.assertIn("correct_i", text)
        self.assertIn("受控晋升", text)
        self.assertIn("npu_cloud_handoff.tar.gz", text)


if __name__ == "__main__":
    unittest.main()
