from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from benchmark.manifest import load_manifest
from benchmark.runner_results import import_runner_report
from pipeline.dry_run import dry_run_manifest
from reporter.project_status import build_project_status, render_project_status_report
from retrieval.asset_index import build_asset_index


class ProjectStatusReportTest(unittest.TestCase):
    def test_build_project_status_marks_cpu_runner_as_not_npu_verified(self) -> None:
        manifest = load_manifest(ROOT / "data" / "benchmark_manifest.json")
        dry_run = dry_run_manifest({"schema_version": manifest["schema_version"], "status": manifest["status"], "tasks": manifest["tasks"][:1]})
        runner = import_runner_report(ROOT / "tests" / "fixtures" / "runner_report_sample.json")
        asset_docs = build_asset_index(ROOT)
        asset_index = {
            "document_count": len(asset_docs),
            "documents": [doc.to_dict() for doc in asset_docs],
            "sample_results": [],
        }

        payload = build_project_status(
            manifest=manifest,
            dry_run_metrics=dry_run,
            runner_metrics=runner,
            fix_plan={"failed_count": 1, "error_type_counts": {"wrong_result": 1}, "suggestions": [{}]},
            asset_index=asset_index,
            submissions_dir=ROOT / "outputs" / "submissions",
        )

        self.assertFalse(payload["npu_verified"])
        self.assertEqual(payload["manifest"]["task_count"], 13)
        self.assertGreaterEqual(payload["assets"]["document_count"], 10)
        self.assertEqual(payload["fix_plan"]["suggestion_count"], 1)

    def test_render_project_status_report_contains_required_sections(self) -> None:
        manifest = load_manifest(ROOT / "data" / "benchmark_manifest.json")
        payload = build_project_status(
            manifest=manifest,
            dry_run_metrics=None,
            runner_metrics=None,
            fix_plan=None,
            asset_index=None,
            submissions_dir=ROOT / "missing_submissions_dir",
        )
        report = render_project_status_report(payload)

        self.assertIn("NPUAgent 阶段状态报告", report)
        self.assertIn("NPU 真实验证：未完成", report)
        self.assertIn("dry-run 只验证 Agent 工作流", report)
        self.assertIn("下一步行动", report)

    def test_npu_device_string_alone_does_not_mark_real_verification(self) -> None:
        manifest = load_manifest(ROOT / "data" / "benchmark_manifest.json")

        payload = build_project_status(
            manifest=manifest,
            dry_run_metrics=None,
            runner_metrics={
                "team_name": "weak_runner",
                "device": "npu",
                "candidate_results": [],
            },
            fix_plan=None,
            asset_index=None,
            submissions_dir=ROOT / "missing_submissions_dir",
            candidate_group_metrics={
                "npu_verified": False,
                "devices": ["npu"],
                "task_count": 1,
                "candidate_count": 1,
            },
        )

        self.assertFalse(payload["npu_verified"])

    def test_candidate_group_verification_marks_real_npu_status(self) -> None:
        manifest = load_manifest(ROOT / "data" / "benchmark_manifest.json")

        payload = build_project_status(
            manifest=manifest,
            dry_run_metrics=None,
            runner_metrics=None,
            fix_plan=None,
            asset_index=None,
            submissions_dir=ROOT / "missing_submissions_dir",
            candidate_group_metrics={
                "npu_verified": True,
                "devices": ["Ascend 910B"],
                "task_count": 6,
                "candidate_count": 24,
            },
        )

        self.assertTrue(payload["npu_verified"])


if __name__ == "__main__":
    unittest.main()
