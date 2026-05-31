from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from benchmark.failure_cases import (
    build_failure_library,
    extract_failure_cases,
    render_failure_case_markdown,
    render_failure_library_report,
)
from benchmark.manifest import load_manifest


class FailureCasesTest(unittest.TestCase):
    def test_extract_failure_cases_from_candidate_group_summary(self) -> None:
        manifest = load_manifest(ROOT / "data" / "benchmark_manifest.json")
        tasks_by_id = {task["benchmark_id"]: task for task in manifest["tasks"]}
        payload = {
            "npu_verified": False,
            "devices": ["cpu"],
            "tasks": [
                {
                    "benchmark_id": "t1_softmax",
                    "candidates": [
                        {
                            "benchmark_id": "t1_softmax",
                            "candidate_id": "rag_agent_cand1_t1_softmax",
                            "candidate_team": "rag_agent_cand1",
                            "candidate_index": 1,
                            "correct_i": False,
                            "compile_success": True,
                            "runtime_success": True,
                            "error_type": "wrong_result",
                            "error": "numeric mismatch",
                            "max_abs_error": 0.2,
                            "max_rel_error": 0.3,
                            "correctness_details": {
                                "output_count_match": True,
                                "shape_match": False,
                                "expected_shapes": [[2, 4]],
                                "actual_shapes": [[2, 1]],
                                "dtype_match": True,
                            },
                        },
                        {
                            "benchmark_id": "t1_softmax",
                            "candidate_id": "rag_agent_cand2_t1_softmax",
                            "candidate_team": "rag_agent_cand2",
                            "candidate_index": 2,
                            "correct_i": True,
                        },
                    ],
                }
            ],
        }

        cases = extract_failure_cases(payload, tasks_by_id=tasks_by_id, source_path="summary.json")
        library = build_failure_library(cases)
        markdown = render_failure_case_markdown(cases[0])
        report = render_failure_library_report(library)

        self.assertEqual(len(cases), 1)
        self.assertEqual(cases[0]["error_type"], "wrong_result")
        self.assertEqual(cases[0]["op_type"], "softmax")
        self.assertFalse(cases[0]["correctness_details"]["shape_match"])
        self.assertIn("Use the same dim argument", " ".join(cases[0]["fix_suggestion"]["actions"]))
        self.assertIn("Align reshape", " ".join(cases[0]["fix_suggestion"]["actions"]))
        self.assertIn("Failure Case", markdown)
        self.assertIn("Correctness Details", markdown)
        self.assertIn("expected_shapes", markdown)
        self.assertIn("Failure Case Library", report)
        self.assertEqual(library["error_type_counts"]["wrong_result"], 1)


if __name__ == "__main__":
    unittest.main()
