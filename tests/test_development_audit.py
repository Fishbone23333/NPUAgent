from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from reporter.development_audit import (
    STATUS_COMPLETE,
    STATUS_EXTERNAL_REQUIRED,
    build_development_audit,
    has_defense_qa_artifact,
    has_ppt_or_demo_artifact,
    render_development_audit_report,
)


class DevelopmentAuditTest(unittest.TestCase):
    def test_detects_presentation_index_html_as_ppt_artifact(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            presentation = root / "docs" / "presentation"
            presentation.mkdir(parents=True)
            (presentation / "index.html").write_text("<html></html>", encoding="utf-8")

            self.assertTrue(has_ppt_or_demo_artifact(root))

    def test_detects_defense_qa_artifact_with_required_topics(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            docs = root / "docs"
            docs.mkdir()
            (docs / "defense_qa.md").write_text(
                "证据边界\nAKG/AIKG-first\nPass@4\n",
                encoding="utf-8",
            )

            self.assertTrue(has_defense_qa_artifact(root))

    def test_audit_marks_real_npu_gate_external_when_only_cpu_evidence_exists(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "README.md").write_text("", encoding="utf-8")
            docs = root / "docs"
            docs.mkdir()
            for name in ["technical_design.md", "reproduction.md", "npu_cloud_runbook.md", "progress.md"]:
                (docs / name).write_text("", encoding="utf-8")
            (docs / "defense_qa.md").write_text("证据边界\nAKG/AIKG-first\nPass@4\n", encoding="utf-8")
            outputs = root / "outputs" / "submissions"
            outputs.mkdir(parents=True)
            (outputs / "rag_agent_repaired_group_cand1.tar.gz").write_text("", encoding="utf-8")
            (root / "CCF开源创新大赛-MindSpore赛道项目书_初稿.docx").write_text("", encoding="utf-8")

            payload = build_development_audit(
                root=root,
                development_plan_text="AKG/AIKG-first Pass@4 NPU 真实验证",
                project_status={
                    "runner_device": "cpu",
                    "npu_verified": False,
                    "candidate_group": {
                        "available": True,
                        "task_count": 2,
                        "npu_verified": False,
                    },
                },
                stage_preflight={
                    "passed": True,
                    "commands": [
                        {"name": f"validate:rag_agent_repaired_group_cand{index}.tar.gz", "passed": True}
                        for index in range(1, 5)
                    ],
                },
                ai_asset_usage={
                    "reference_count": 10,
                    "referenced_asset_index_rate": 0.9,
                },
                failure_library={"npu_verified_count": 0},
                candidate_metadata={
                    "records": [
                        {
                            "candidates": [
                                {
                                    "candidate_id": "t1_gelu_cand_1",
                                    "source": "rule_based_strategy_template",
                                }
                            ]
                        }
                    ]
                },
                llm_candidate_metadata={
                    "records": [
                        {
                            "candidates": [
                                {
                                    "candidate_id": "fixture",
                                    "source": "llm_fixture",
                                    "llm_metadata": {"provider": "fixture", "backend_verified": False},
                                }
                            ]
                        }
                    ]
                },
                npu_cloud_verification={
                    "status": "weak_or_local_evidence",
                    "accepted_for_competition_metrics": False,
                    "summary": {},
                    "metric_quality": {
                        "checked_case_count": 2,
                        "correctness_metrics_complete": True,
                        "performance_metrics_complete_for_correct": True,
                        "missing_correctness_count": 0,
                        "missing_performance_count": 0,
                    },
                },
                resource_application={
                    "status": "needs_personal_info",
                    "technical_ready": True,
                    "manual_required": True,
                    "manual_field_names": ["team_name"],
                },
                project_profile_validation={
                    "status": "needs_personal_info",
                    "ready_to_generate_application": False,
                    "manual_required": True,
                    "raw_values_included": False,
                },
                cloud_official_flow={
                    "status": "planned",
                    "step_count": 11,
                    "execute": False,
                },
                cloud_evidence_bundle={
                    "status": "complete",
                    "file_count": 10,
                    "evidence_summary": {"accepted_for_competition_metrics": False},
                },
                imported_cloud_evidence={
                    "status": "verified",
                    "file_verification": {"checked_file_count": 10},
                },
                cloud_evidence_promotion={
                    "status": "refused_weak_evidence",
                    "official_metric_allowed": False,
                    "planned_file_count": 0,
                    "copied_file_count": 0,
                },
                llm_backend_readiness={
                    "status": "missing_env",
                    "backend": "openai-compatible",
                    "config_complete": False,
                    "smoke_passed": False,
                    "backend_verified_for_competition": False,
                },
                llm_codegen_task_package={
                    "status": "complete",
                    "request_count": 52,
                    "selected_cases": [f"case_{index}" for index in range(13)],
                    "candidate_count_per_case": 4,
                },
                llm_repair_metadata={
                    "backend": "fixture",
                    "suggestion_count": 1,
                    "record_count": 1,
                    "verified_llm_repair_count": 0,
                    "records": [
                        {
                            "repair_candidate": {
                                "llm_metadata": {
                                    "request": {"strategy": "repair_wrong_result"},
                                }
                            }
                        }
                    ],
                },
                benchmark_coverage={
                    "status": "complete",
                    "coverage_ready": True,
                    "manifest_task_count": 13,
                    "template_covered_count": 13,
                    "candidate_group_selected_count": 13,
                    "teams_ready": True,
                },
                benchmark_coverage_repaired={
                    "status": "complete",
                    "coverage_ready": True,
                    "manifest_task_count": 13,
                    "candidate_group_selected_count": 13,
                    "candidate_group_selected_source": "teams.generated_cases",
                    "teams_ready": True,
                },
                cloud_handoff_validation={
                    "status": "valid",
                    "file_verification": {"checked_file_count": 10},
                    "missing_required_members": [],
                    "forbidden_members_present": [],
                },
                agent_trace={
                    "status": "complete",
                    "case_count": 13,
                    "record_count": 52,
                    "retrieved_asset_count": 440,
                    "repair_record_count": 3,
                },
                ai_contribution={
                    "status": "ready_for_cloud_ablation",
                    "local_process_evidence_ready": True,
                    "competition_metric_allowed": False,
                },
                candidate_judge={
                    "status": "complete",
                    "evidence_level": "local_fixture_or_dry_run",
                    "selected_correct_rate": 1.0,
                    "selected_fast_rate": 1.0,
                },
                candidate_group_summary={
                    "official_score_summary": {
                        "aggregation": "candidate_group_task_best",
                        "total_task_best_weighted_score": 60.0,
                        "max_possible_weighted_score": 100.0,
                        "tiers": {"t1": {"task_count": 1}},
                    }
                },
                runner_import_metrics={
                    "team_name": "fixture",
                    "candidate_results": [
                        {
                            "candidate_id": "x",
                            "correctness_details": {"max_abs_diff": 0.0, "max_rel_diff": 0.0},
                        }
                    ],
                },
                submission_package_audit={
                    "status": "replay_ready_external_or_manual_pending",
                    "summary": {
                        "replay_package_ready": True,
                        "final_submission_ready": False,
                        "replay_blocker_count": 0,
                        "external_required_count": 1,
                        "manual_required_count": 1,
                    },
                },
            )

        status_by_requirement = {item["requirement"]: item["status"] for item in payload["checks"]}

        self.assertEqual(status_by_requirement["阶段 A 本地门禁通过"], STATUS_COMPLETE)
        self.assertEqual(status_by_requirement["官方 runner correctness 细节可导入并保留"], STATUS_COMPLETE)
        self.assertEqual(
            status_by_requirement["云端结果验收包含 correctness/performance 字段完整性检查"],
            STATUS_COMPLETE,
        )
        self.assertEqual(
            status_by_requirement["复赛提交包/重放审计可生成并覆盖官方提交物"],
            STATUS_COMPLETE,
        )
        self.assertEqual(
            status_by_requirement["真实 LLM 上线前的 codegen 请求包可生成"],
            STATUS_COMPLETE,
        )
        self.assertEqual(
            status_by_requirement["Fixer 输出可回流到 CoderAgent 形成 LLM 修复请求"],
            STATUS_COMPLETE,
        )
        self.assertEqual(
            status_by_requirement["私有 project_profile 校验报告可生成且不泄露原始联系人信息"],
            STATUS_COMPLETE,
        )
        self.assertEqual(status_by_requirement["真实昇腾 NPU 官方 runner 已跑通"], STATUS_EXTERNAL_REQUIRED)
        self.assertFalse(payload["summary"]["can_mark_goal_complete"])
        self.assertGreater(payload["summary"]["final_gate_open_count"], 0)

    def test_audit_can_mark_complete_when_final_gates_have_npu_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for path in [
                "README.md",
                "docs/technical_design.md",
                "docs/reproduction.md",
                "docs/npu_cloud_runbook.md",
                "docs/progress.md",
                "docs/defense_qa.md",
            ]:
                target = root / path
                target.parent.mkdir(parents=True, exist_ok=True)
                text = "证据边界\nAKG/AIKG-first\nPass@4\n" if path.endswith("defense_qa.md") else ""
                target.write_text(text, encoding="utf-8")
            submissions = root / "outputs" / "submissions"
            submissions.mkdir(parents=True)
            (submissions / "rag_agent_repaired_group_cand1.tar.gz").write_text("", encoding="utf-8")

            payload = build_development_audit(
                root=root,
                development_plan_text="AKG/AIKG-first Pass@4 NPU 真实验证",
                project_status={
                    "runner_device": "Ascend 910B",
                    "npu_verified": True,
                    "candidate_group": {
                        "available": True,
                        "task_count": 6,
                        "npu_verified": True,
                        "task_fast_1_0": 0.5,
                        "task_fast_1_1": 0.25,
                    },
                },
                stage_preflight={
                    "passed": True,
                    "commands": [
                        {"name": f"validate:rag_agent_repaired_group_cand{index}.tar.gz", "passed": True}
                        for index in range(1, 5)
                    ],
                },
                ai_asset_usage={
                    "reference_count": 10,
                    "referenced_asset_index_rate": 0.9,
                },
                failure_library={"npu_verified_count": 2},
                candidate_metadata={"records": [{"candidates": [{"candidate_id": "x", "source": "llm_backend"}]}]},
                llm_candidate_metadata={
                    "records": [
                        {
                            "candidates": [
                                {
                                    "candidate_id": "real_llm",
                                    "source": "llm_openai_compatible",
                                    "llm_metadata": {
                                        "provider": "openai_compatible",
                                        "backend_verified": True,
                                    },
                                }
                            ]
                        }
                    ]
                },
                npu_cloud_verification={
                    "status": "accepted_for_competition_metrics",
                    "accepted_for_competition_metrics": True,
                    "summary": {
                        "task_count": 6,
                        "task_fast_1_0": 0.5,
                        "task_fast_1_1": 0.25,
                    },
                    "metric_quality": {
                        "checked_case_count": 24,
                        "correctness_metrics_complete": True,
                        "performance_metrics_complete_for_correct": True,
                        "missing_correctness_count": 0,
                        "missing_performance_count": 0,
                    },
                },
                resource_application={
                    "status": "ready_to_send",
                    "technical_ready": True,
                    "manual_required": False,
                    "manual_field_names": [],
                },
                project_profile_validation={
                    "status": "ready_to_generate_application",
                    "ready_to_generate_application": True,
                    "manual_required": False,
                    "raw_values_included": False,
                },
                cloud_official_flow={
                    "status": "planned",
                    "step_count": 11,
                    "execute": False,
                },
                cloud_evidence_bundle={
                    "status": "complete",
                    "file_count": 10,
                    "evidence_summary": {"accepted_for_competition_metrics": True},
                },
                imported_cloud_evidence={
                    "status": "verified",
                    "file_verification": {"checked_file_count": 10},
                },
                cloud_evidence_promotion={
                    "status": "dry_run_ready",
                    "official_metric_allowed": True,
                    "planned_file_count": 4,
                    "copied_file_count": 0,
                },
                llm_backend_readiness={
                    "status": "verified",
                    "backend": "openai-compatible",
                    "config_complete": True,
                    "smoke_passed": True,
                    "backend_verified_for_competition": True,
                },
                llm_codegen_task_package={
                    "status": "complete",
                    "request_count": 52,
                    "selected_cases": [f"case_{index}" for index in range(13)],
                    "candidate_count_per_case": 4,
                },
                llm_repair_metadata={
                    "backend": "openai-compatible",
                    "suggestion_count": 1,
                    "record_count": 1,
                    "verified_llm_repair_count": 1,
                    "records": [
                        {
                            "repair_candidate": {
                                "llm_metadata": {
                                    "request": {"strategy": "repair_wrong_result"},
                                }
                            }
                        }
                    ],
                },
                benchmark_coverage={
                    "status": "complete",
                    "coverage_ready": True,
                    "manifest_task_count": 13,
                    "template_covered_count": 13,
                    "candidate_group_selected_count": 13,
                    "teams_ready": True,
                },
                benchmark_coverage_repaired={
                    "status": "complete",
                    "coverage_ready": True,
                    "manifest_task_count": 13,
                    "candidate_group_selected_count": 13,
                    "candidate_group_selected_source": "teams.generated_cases",
                    "teams_ready": True,
                },
                cloud_handoff_validation={
                    "status": "valid",
                    "file_verification": {"checked_file_count": 10},
                    "missing_required_members": [],
                    "forbidden_members_present": [],
                },
                agent_trace={
                    "status": "complete",
                    "case_count": 13,
                    "record_count": 52,
                    "retrieved_asset_count": 440,
                    "repair_record_count": 3,
                },
                ai_contribution={
                    "status": "competition_evidence_ready",
                    "local_process_evidence_ready": True,
                    "competition_metric_allowed": True,
                },
                candidate_judge={
                    "status": "complete",
                    "evidence_level": "real_npu_runner",
                    "selected_correct_rate": 1.0,
                    "selected_fast_rate": 0.7,
                },
                candidate_group_summary={
                    "official_score_summary": {
                        "aggregation": "candidate_group_task_best",
                        "total_task_best_weighted_score": 60.0,
                        "max_possible_weighted_score": 100.0,
                        "tiers": {"t1": {"task_count": 1}},
                    }
                },
                runner_import_metrics={
                    "team_name": "real_npu",
                    "candidate_results": [
                        {
                            "candidate_id": "x",
                            "correctness_details": {"max_abs_diff": 0.0, "max_rel_diff": 0.0},
                        }
                    ],
                },
                submission_package_audit={
                    "status": "final_ready",
                    "summary": {
                        "replay_package_ready": True,
                        "final_submission_ready": True,
                        "replay_blocker_count": 0,
                        "external_required_count": 0,
                        "manual_required_count": 0,
                    },
                },
            )
            report = render_development_audit_report(payload)

        self.assertIn("Development Plan Audit", report)
        self.assertFalse(payload["final_gates_open"])


if __name__ == "__main__":
    unittest.main()
