from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from reporter.submission_package import (  # noqa: E402
    STATUS_COMPLETE,
    STATUS_EXTERNAL_REQUIRED,
    STATUS_MISSING,
    build_submission_package_audit,
    render_submission_package_markdown,
)


def touch(root: Path, relative_path: str, text: str = "") -> None:
    path = root / relative_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def mkdir(root: Path, relative_path: str) -> None:
    (root / relative_path).mkdir(parents=True, exist_ok=True)


class SubmissionPackageAuditTest(unittest.TestCase):
    def create_replay_artifacts(self, root: Path) -> None:
        for path in [
            "src/agents/planner.py",
            "src/agents/retriever.py",
            "src/agents/coder.py",
            "src/agents/fixer.py",
            "src/agents/repair_generator.py",
            "data/benchmark_manifest.json",
            "docs/benchmark_notes/t1_gelu.md",
            "prompts/coder.md",
            "skills/operator/SKILL.md",
            "outputs/cloud_handoff/npu_cloud_handoff.tar.gz",
            "README.md",
            "docs/reproduction.md",
            "docs/npu_cloud_runbook.md",
            "docs/technical_design.md",
            "docs/demo_script.md",
            "docs/defense_qa.md",
            "docs/presentation/index.html",
            "CCF开源创新大赛-MindSpore赛道项目书_初稿.docx",
            "outputs/resource_application/resource_application_package.json",
            "outputs/resource_application/resource_application_package.md",
            "outputs/resource_application/email_draft.md",
            "outputs/resource_application/submission_checklist.md",
        ]:
            touch(root, path)
        mkdir(root, ".external/akg/akg_agents/benchmark/akg_kernels_bench_lite")
        for index in range(1, 5):
            touch(root, f"outputs/submissions/rag_agent_cand{index}.tar.gz")
            touch(root, f"outputs/submissions/rag_agent_repaired_group_cand{index}.tar.gz")
        for report in [
            "development_plan_audit",
            "stage_a_preflight",
            "benchmark_generation_coverage",
            "benchmark_generation_coverage_repaired",
            "agent_trace",
            "ai_asset_usage",
            "ai_contribution",
            "candidate_judge",
            "npu_cloud_result_verification",
            "cloud_evidence_promotion",
        ]:
            touch(root, f"outputs/reports/{report}.json", "{}")

    def test_replay_ready_package_still_marks_real_npu_metrics_external(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.create_replay_artifacts(root)
            payload = build_submission_package_audit(
                root=root,
                development_audit={"summary": {"final_gate_open_count": 4}},
                stage_preflight={
                    "passed": True,
                    "commands": [
                        {"name": f"validate:rag_agent_cand{index}.tar.gz", "passed": True}
                        for index in range(1, 5)
                    ]
                    + [
                        {"name": f"validate:rag_agent_repaired_group_cand{index}.tar.gz", "passed": True}
                        for index in range(1, 5)
                    ],
                },
                benchmark_coverage={"coverage_ready": True},
                benchmark_coverage_repaired={"coverage_ready": True},
                agent_trace={"status": "complete"},
                ai_asset_usage={"reference_count": 3},
                ai_contribution={"local_process_evidence_ready": True},
                candidate_judge={"status": "complete"},
                npu_cloud_verification={
                    "status": "weak_or_local_evidence",
                    "accepted_for_competition_metrics": False,
                },
                cloud_evidence_promotion={
                    "status": "refused_weak_evidence",
                    "official_metric_allowed": False,
                },
                cloud_handoff_validation={"status": "valid"},
                project_book_audit={
                    "technical_content_ready": True,
                    "submit_ready": False,
                    "placeholder_count": 8,
                },
                project_profile_validation={
                    "status": "needs_personal_info",
                    "ready_to_generate_application": False,
                },
                resource_application={
                    "technical_ready": True,
                    "manual_required": True,
                    "manual_field_names": ["team_name"],
                },
            )
            report = render_submission_package_markdown(payload)

        status_by_requirement = {item["requirement"]: item["status"] for item in payload["items"]}
        self.assertTrue(payload["summary"]["replay_package_ready"])
        self.assertFalse(payload["summary"]["final_submission_ready"])
        self.assertEqual(payload["status"], "replay_ready_external_or_manual_pending")
        self.assertEqual(status_by_requirement["可运行 Agent 核心代码齐备"], STATUS_COMPLETE)
        self.assertEqual(
            status_by_requirement["真实昇腾 NPU 官方 runner 指标已验收并允许进入正式口径"],
            STATUS_EXTERNAL_REQUIRED,
        )
        self.assertIn("Official correctness/performance claims require accepted real Ascend NPU runner evidence", report)

    def test_missing_agent_code_blocks_replay_package(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            payload = build_submission_package_audit(root=root)

        status_by_requirement = {item["requirement"]: item["status"] for item in payload["items"]}
        self.assertFalse(payload["summary"]["replay_package_ready"])
        self.assertEqual(payload["status"], "incomplete")
        self.assertEqual(status_by_requirement["可运行 Agent 核心代码齐备"], STATUS_MISSING)


if __name__ == "__main__":
    unittest.main()
