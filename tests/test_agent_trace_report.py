from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from reporter.agent_trace import build_agent_trace_report, render_agent_trace_markdown


class AgentTraceReportTest(unittest.TestCase):
    def test_build_agent_trace_report_summarizes_generation_and_repairs(self) -> None:
        candidate_group = {
            "teams": [
                {
                    "team": "rag_agent_cand1",
                    "candidate_index": 1,
                    "records": [
                        {
                            "benchmark_id": "t1_softmax",
                            "task": {"op_name": "softmax", "op_type": "softmax", "tier": "t1", "dtype": "float32"},
                            "plan": {"generation_hints": ["correctness first"]},
                            "retrieval": {
                                "query": "softmax prompt skill",
                                "results": [
                                    {
                                        "asset_id": "prompts::coder::akg_candidate.md",
                                        "asset_type": "prompt",
                                        "path": "prompts/coder/akg_candidate.md",
                                        "title": "Coder",
                                        "score": 7,
                                    },
                                    {
                                        "asset_id": "skills::reduction_ops::SKILL.md",
                                        "asset_type": "skill",
                                        "path": "skills/reduction_ops/SKILL.md",
                                        "title": "Reduction",
                                        "score": 3,
                                    },
                                ],
                            },
                            "candidate": {
                                "candidate_id": "t1_softmax_cand_1",
                                "strategy": "correctness_first",
                                "source": "rule_based_strategy_template",
                                "code": "class ModelNew:\n    pass\n",
                            },
                            "written_file": "outputs/submissions/rag_agent_cand1/t1/softmax.py",
                        }
                    ],
                }
            ]
        }
        failure_library = {
            "cases": [
                {
                    "benchmark_id": "t1_softmax",
                    "error_type": "wrong_result",
                    "npu_verified": False,
                }
            ]
        }
        repair_metadata = {
            "teams": [
                {
                    "team": "rag_agent_repaired_group_cand1",
                    "candidate_index": 1,
                    "repairs": [
                        {
                            "benchmark_id": "t1_softmax",
                            "source": "rule_based_repair_template",
                        }
                    ],
                }
            ]
        }

        payload = build_agent_trace_report(
            candidate_group_metadata=candidate_group,
            repair_metadata=repair_metadata,
            failure_library=failure_library,
        )
        report = render_agent_trace_markdown(payload)

        self.assertEqual(payload["status"], "complete")
        self.assertEqual(payload["case_count"], 1)
        self.assertEqual(payload["record_count"], 1)
        self.assertEqual(payload["retrieved_asset_count"], 2)
        self.assertEqual(payload["repair_record_count"], 1)
        self.assertEqual(payload["cases"][0]["failure_case_count"], 1)
        self.assertEqual(payload["cases"][0]["retrieved_asset_type_counts"], {"prompt": 1, "skill": 1})
        self.assertIn("Agent Trace And RAG Evidence", report)
        self.assertIn("t1_softmax", report)

    def test_empty_metadata_marks_missing(self) -> None:
        payload = build_agent_trace_report(candidate_group_metadata=None)

        self.assertEqual(payload["status"], "missing")
        self.assertEqual(payload["record_count"], 0)


if __name__ == "__main__":
    unittest.main()
