from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from runtime.stage_preflight import (
    CommandRecord,
    build_preflight_payload,
    candidate_team_names,
    evaluate_project_status,
    expected_package_paths,
    render_preflight_markdown,
)


class StagePreflightTest(unittest.TestCase):
    def test_candidate_team_names_follow_candidate_group_convention(self) -> None:
        self.assertEqual(
            candidate_team_names("rag_agent_repaired_group", 4),
            [
                "rag_agent_repaired_group_cand1",
                "rag_agent_repaired_group_cand2",
                "rag_agent_repaired_group_cand3",
                "rag_agent_repaired_group_cand4",
            ],
        )

    def test_expected_package_paths(self) -> None:
        paths = expected_package_paths(Path("outputs/submissions"), "rag_agent", 2)
        self.assertEqual(paths, [Path("outputs/submissions/rag_agent_cand1.tar.gz"), Path("outputs/submissions/rag_agent_cand2.tar.gz")])

    def test_project_status_rejects_cpu_payload_marked_as_npu(self) -> None:
        payload = {
            "manifest": {"task_count": 13},
            "assets": {"document_count": 16},
            "runner_device": "cpu",
            "npu_verified": True,
            "candidate_group": {
                "available": True,
                "team_prefix": "rag_agent",
                "task_count": 2,
                "devices": ["cpu"],
                "npu_verified": False,
            },
        }

        gates = evaluate_project_status(payload)
        boundary = {gate.name: gate for gate in gates}["npu_verification_boundary_consistent"]
        self.assertFalse(boundary.passed)

    def test_project_status_requires_unverified_warning_when_not_npu_verified(self) -> None:
        payload = {
            "manifest": {"task_count": 13},
            "assets": {"document_count": 16},
            "runner_device": "cpu",
            "npu_verified": False,
            "candidate_group": {
                "available": True,
                "team_prefix": "rag_agent",
                "task_count": 2,
                "devices": ["cpu"],
                "npu_verified": False,
            },
        }
        report = "NPU 真实验证：未完成\n不能作为比赛真实正确性或性能成绩"

        gates = evaluate_project_status(payload, report_text=report)
        gate_by_name = {gate.name: gate for gate in gates}
        self.assertTrue(gate_by_name["npu_verification_boundary_consistent"].passed)
        self.assertTrue(gate_by_name["unverified_report_warning_present"].passed)

    def test_preflight_payload_and_markdown(self) -> None:
        payload = build_preflight_payload(
            commands=[CommandRecord(name="unit_tests", command=["python", "-m", "unittest"], returncode=0)],
            gates=[],
            team_prefix="rag_agent",
            candidate_count=4,
        )
        report = render_preflight_markdown(payload)

        self.assertTrue(payload["passed"])
        self.assertIn("Stage A Preflight Report", report)
        self.assertIn("unit_tests", report)


if __name__ == "__main__":
    unittest.main()
