from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from reporter.resource_application import (
    build_resource_application_package,
    render_application_summary,
    render_email_draft,
    render_submission_checklist,
)


def write_text(path: Path, text: str = "x") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


class ResourceApplicationTest(unittest.TestCase):
    def base_payloads(self, root: Path) -> dict[str, object]:
        handoff_archive = root / "outputs" / "cloud_handoff" / "npu_cloud_handoff.tar.gz"
        write_text(handoff_archive, "archive")
        write_text(root / "outputs" / "reports" / "development_plan_audit.md", "# audit")
        write_text(root / "outputs" / "reports" / "npu_cloud_handoff_validation.md", "# validation")
        write_text(root / "outputs" / "reports" / "p0_readiness.md", "# p0")
        write_text(root / "outputs" / "reports" / "ai_asset_usage.md", "# usage")
        write_text(root / "outputs" / "reports" / "agent_trace.md", "# trace")
        write_text(root / "outputs" / "reports" / "ai_contribution.md", "# contribution")
        write_text(root / "outputs" / "reports" / "candidate_judge.md", "# judge")
        write_text(root / "outputs" / "reports" / "llm_backend_readiness.md", "# llm")
        write_text(root / "outputs" / "reports" / "benchmark_generation_coverage.md", "# coverage")
        write_text(root / "outputs" / "reports" / "benchmark_generation_coverage_repaired.md", "# repaired coverage")
        write_text(root / "outputs" / "reports" / "npu_cloud_official_flow.md", "# flow")
        write_text(root / "outputs" / "cloud_return" / "npu_cloud_evidence_bundle.tar.gz", "return")
        write_text(root / "project_book.docx", "fake docx")
        return {
            "project_book_audit": {
                "status": "technical_ready",
                "selected_path": str(root / "project_book.docx"),
                "technical_content_ready": True,
                "submit_ready": False,
                "placeholder_count": 11,
            },
            "p0_readiness": {
                "ready": True,
                "ready_team_count": 8,
                "team_count": 8,
                "manifest_task_count": 6,
                "p0_task_ids": ["t1_gelu", "t1_softmax"],
            },
            "cloud_handoff": {
                "status": "complete",
                "archive_path": str(handoff_archive),
                "archive_sha256": "a" * 64,
                "commands": [
                    {"name": "check", "command": "python scripts/check_npu_environment.py --require-npu"},
                    {"name": "run", "command": "python scripts/run_candidate_group_benchmark_iteration.py --team-prefix rag_agent --require-npu"},
                ],
            },
            "cloud_handoff_validation": {
                "status": "valid",
                "file_verification": {"checked_file_count": 100},
                "missing_required_members": [],
                "forbidden_members_present": [],
            },
            "development_audit": {
                "summary": {
                    "final_gate_open_count": 4,
                    "can_mark_goal_complete": False,
                    "counts_by_status": {"complete": 10, "external_required": 4},
                },
                "final_gates_open": [
                    {
                        "stage": "B",
                        "requirement": "真实昇腾 NPU 官方 runner 已跑通",
                        "detail": "cloud_verification_status=weak_or_local_evidence",
                    }
                ],
            },
            "ai_asset_usage": {
                "reference_count": 731,
                "referenced_asset_index_rate": 0.88,
            },
            "agent_trace": {
                "status": "complete",
                "case_count": 13,
                "record_count": 52,
                "retrieved_asset_count": 440,
                "repair_record_count": 3,
            },
            "ai_contribution": {
                "status": "ready_for_cloud_ablation",
                "local_process_evidence_ready": True,
                "competition_metric_allowed": False,
            },
            "candidate_judge": {
                "status": "complete",
                "evidence_level": "local_fixture_or_dry_run",
                "selected_correct_rate": 1.0,
                "selected_fast_rate": 1.0,
            },
            "llm_backend_readiness": {
                "status": "missing_env",
                "backend": "openai-compatible",
                "config_complete": False,
                "backend_verified_for_competition": False,
            },
            "benchmark_coverage": {
                "status": "complete",
                "coverage_ready": True,
                "manifest_task_count": 13,
                "template_covered_count": 13,
                "teams_ready": True,
            },
            "benchmark_coverage_repaired": {
                "status": "complete",
                "coverage_ready": True,
                "manifest_task_count": 13,
                "candidate_group_selected_count": 13,
                "candidate_group_selected_source": "teams.generated_cases",
                "teams_ready": True,
            },
        }

    def test_application_package_is_technical_ready_but_needs_personal_info(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            payloads = self.base_payloads(root)

            package = build_resource_application_package(root=root, **payloads)
            summary = render_application_summary(package)
            email = render_email_draft(package)
            checklist = render_submission_checklist(package)

        self.assertEqual(package["status"], "needs_personal_info")
        self.assertTrue(package["technical_ready"])
        self.assertFalse(package["ready_to_send"])
        self.assertIn("team_name", package["manual_field_names"])
        self.assertIn("P0候选组上云前就绪", checklist)
        self.assertIn("NPU云端交接包上传前自检", checklist)
        self.assertIn("云端官方流程计划", checklist)
        self.assertIn("云端证据回传包", checklist)
        self.assertIn("模型API readiness报告", checklist)
        self.assertIn("Agent Trace/RAG过程证据", checklist)
        self.assertIn("AI贡献/消融准备报告", checklist)
        self.assertIn("候选Judge/Profiler排序报告", checklist)
        self.assertIn("Benchmark静态生成覆盖", checklist)
        self.assertIn("Benchmark修复组静态生成覆盖", checklist)
        self.assertIn("Benchmark修复组静态生成覆盖", email)
        self.assertIn("Agent Trace/RAG过程证据", email)
        self.assertIn("AI贡献/消融准备", email)
        self.assertIn("候选Judge/Profiler排序", email)
        self.assertIn("交接包上传前自检", email)
        self.assertIn("--require-npu", email)
        self.assertIn("cloud_handoff_sha256", summary)
        self.assertIn("ai_contribution_status", summary)
        self.assertIn("candidate_judge_status", summary)
        self.assertNotEqual(package["resource_request"]["npu"], "待补充")

    def test_application_package_can_be_ready_to_send_when_manual_fields_are_filled(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            payloads = self.base_payloads(root)
            payloads["project_book_audit"] = {
                **payloads["project_book_audit"],
                "submit_ready": True,
                "placeholder_count": 0,
            }

            package = build_resource_application_package(
                root=root,
                **payloads,
                team_name="NPUAgent Team",
                contact_name="Alice",
                contact_email="alice@example.com",
                affiliation="Example University",
                gitlink_repo="https://www.gitlink.org.cn/example/npu-agent",
            )

        self.assertEqual(package["status"], "ready_to_send")
        self.assertTrue(package["ready_to_send"])
        self.assertFalse(package["manual_required"])

    def test_missing_handoff_keeps_package_in_technical_work_state(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            payloads = self.base_payloads(root)
            payloads["cloud_handoff"] = {"status": "missing_required_files"}

            package = build_resource_application_package(
                root=root,
                **payloads,
                team_name="Team",
                contact_name="Alice",
                contact_email="alice@example.com",
                affiliation="Example University",
                gitlink_repo="https://www.gitlink.org.cn/example/npu-agent",
            )

        self.assertEqual(package["status"], "needs_technical_work")
        self.assertFalse(package["technical_ready"])


if __name__ == "__main__":
    unittest.main()
