from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from reporter.asset_usage import iter_asset_references, render_asset_usage_report, summarize_asset_usage


class AssetUsageReportTest(unittest.TestCase):
    def test_iter_asset_references_preserves_candidate_context(self) -> None:
        payload = {
            "records": [
                {
                    "benchmark_id": "t1_gelu",
                    "candidate": {
                        "candidate_id": "t1_gelu_cand_1",
                        "strategy": "correctness_first",
                        "retrieval_context": [
                            {
                                "asset_id": "prompts::coder::akg_candidate.md",
                                "asset_type": "prompt",
                                "path": "prompts/coder/akg_candidate.md",
                                "title": "Coder Agent Prompt",
                                "score": 7,
                            }
                        ],
                    },
                }
            ]
        }

        refs = list(iter_asset_references(payload, source_path="candidate.json"))

        self.assertEqual(len(refs), 1)
        self.assertEqual(refs[0].benchmark_id, "t1_gelu")
        self.assertEqual(refs[0].candidate_id, "t1_gelu_cand_1")
        self.assertEqual(refs[0].strategy, "correctness_first")

    def test_summarize_asset_usage_counts_assets_and_repairs(self) -> None:
        candidate_payload = {
            "records": [
                {
                    "benchmark_id": "t1_softmax",
                    "candidate": {
                        "candidate_id": "t1_softmax_cand_3",
                        "strategy": "shape_specialized",
                        "retrieval_context": [
                            {
                                "asset_id": "skills::error_fix::SKILL.md",
                                "asset_type": "skill",
                                "path": "skills/error_fix/SKILL.md",
                                "title": "错误修复技能",
                            }
                        ],
                    },
                }
            ]
        }
        asset_index = {
            "documents": [
                {"asset_id": "skills::error_fix::SKILL.md", "asset_type": "skill"},
                {"asset_id": "skills::performance::SKILL.md", "asset_type": "skill"},
            ]
        }
        failure_library = {
            "cases": [
                {
                    "error_type": "wrong_result",
                    "npu_verified": False,
                    "fix_suggestion": {"prompt_hint": "repair softmax"},
                }
            ]
        }
        repair_metadata = {
            "teams": [
                {
                    "written_files": ["outputs/submissions/team/t1/softmax.py"],
                    "repairs": [{"source": "rule_based_repair_template"}],
                }
            ]
        }

        summary = summarize_asset_usage(
            candidate_payloads=[("candidate.json", candidate_payload)],
            asset_index=asset_index,
            failure_library=failure_library,
            repair_metadata=repair_metadata,
        )
        report = render_asset_usage_report(summary)

        self.assertEqual(summary["reference_count"], 1)
        self.assertEqual(summary["unique_asset_count"], 1)
        self.assertEqual(summary["counts_by_type"], {"skill": 1})
        self.assertEqual(summary["failure_and_repair_evidence"]["prompt_hint_count"], 1)
        self.assertEqual(summary["failure_and_repair_evidence"]["repair_record_count"], 1)
        self.assertIn("AI Asset Usage Report", report)
        self.assertIn("skills::performance::SKILL.md", report)


if __name__ == "__main__":
    unittest.main()
