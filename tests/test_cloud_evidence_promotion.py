from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from runtime.cloud_evidence_bundle import sha256_file
from runtime.cloud_evidence_promotion import promote_cloud_evidence


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def create_imported_evidence(
    root: Path,
    *,
    accepted: bool = True,
    verified: bool = True,
    include_unsafe: bool = False,
) -> Path:
    bundle_dir = root / "imported" / "npu_cloud_evidence_bundle" / "npu_cloud_evidence_bundle"
    files = [
        ("outputs/reports/npu_cloud_result_verification.json", "{}", "report"),
        ("outputs/npu_runner_results/rag_agent_cand1.json", "{}", "runner_json"),
        ("outputs/submissions/rag_agent_repaired_group_cand1.tar.gz", "pkg", "submission_after_repair"),
        ("outputs/reports/ai_asset_usage.json", "{}", "report"),
        ("README.md", "# ignored", "project_doc"),
    ]
    manifest_files: list[dict[str, Any]] = []
    for relative, content, category in files:
        path = bundle_dir / relative
        write_text(path, content)
        manifest_files.append(
            {
                "path": relative,
                "category": category,
                "size_bytes": path.stat().st_size,
                "sha256": sha256_file(path),
            }
        )
    if include_unsafe:
        manifest_files.append(
            {
                "path": "../escape.txt",
                "category": "report",
                "size_bytes": 1,
                "sha256": "unsafe",
            }
        )

    manifest = {
        "status": "complete",
        "file_count": len(manifest_files),
        "files": manifest_files,
        "evidence_summary": {
            "accepted_for_competition_metrics": accepted,
            "verification_status": "accepted_for_competition_metrics" if accepted else "weak_or_local_evidence",
        },
    }
    manifest_path = bundle_dir / "EVIDENCE_MANIFEST.json"
    write_json(manifest_path, manifest)

    import_report = {
        "status": "verified" if verified else "verification_failed",
        "archive_path": str(root / "npu_cloud_evidence_bundle.tar.gz"),
        "archive_sha256": "archive-sha",
        "import_dir": str(root / "imported" / "npu_cloud_evidence_bundle"),
        "bundle_dir": str(bundle_dir),
        "manifest_path": str(manifest_path),
        "manifest_summary": {
            "status": "complete",
            "file_count": len(manifest_files),
            "accepted_for_competition_metrics": accepted,
            "verification_status": "accepted_for_competition_metrics" if accepted else "weak_or_local_evidence",
        },
        "file_verification": {
            "checked_file_count": len(manifest_files),
            "passed": verified,
            "failure_count": 0 if verified else 1,
            "failures": [] if verified else [{"path": "x", "reason": "sha256_mismatch"}],
        },
    }
    import_report_path = root / "imported" / "npu_cloud_evidence_bundle" / "IMPORT_REPORT.json"
    write_json(import_report_path, import_report)
    return import_report_path


class CloudEvidencePromotionTest(unittest.TestCase):
    def test_accepted_evidence_dry_run_plans_only_allowlisted_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            import_report = create_imported_evidence(root, accepted=True)
            target = root / "workspace"

            payload = promote_cloud_evidence(
                import_report_path=import_report,
                target_root=target,
                dry_run=True,
                manifest_output=root / "promotion.json",
                report_output=root / "promotion.md",
            )

            planned_paths = {item["path"] for item in payload["planned_files"]}
            ignored_paths = {item["path"] for item in payload["ignored_files"]}

            self.assertEqual(payload["status"], "dry_run_ready")
            self.assertTrue(payload["official_metric_allowed"])
            self.assertIn("outputs/reports/npu_cloud_result_verification.json", planned_paths)
            self.assertIn("outputs/npu_runner_results/rag_agent_cand1.json", planned_paths)
            self.assertIn("outputs/submissions/rag_agent_repaired_group_cand1.tar.gz", planned_paths)
            self.assertIn("outputs/reports/ai_asset_usage.json", ignored_paths)
            self.assertFalse((target / "outputs" / "reports" / "npu_cloud_result_verification.json").exists())
            self.assertTrue((root / "promotion.json").exists())
            self.assertTrue((root / "promotion.md").exists())

    def test_weak_evidence_is_refused_by_default(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            import_report = create_imported_evidence(root, accepted=False)

            payload = promote_cloud_evidence(
                import_report_path=import_report,
                target_root=root / "workspace",
                dry_run=True,
            )

            self.assertEqual(payload["status"], "refused_weak_evidence")
            self.assertFalse(payload["official_metric_allowed"])
            self.assertEqual(payload["planned_file_count"], 0)

    def test_apply_promotes_only_allowlisted_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            import_report = create_imported_evidence(root, accepted=True)
            target = root / "workspace"

            payload = promote_cloud_evidence(
                import_report_path=import_report,
                target_root=target,
                dry_run=False,
                overwrite=True,
            )

            self.assertEqual(payload["status"], "promoted")
            self.assertEqual(payload["copied_file_count"], payload["planned_file_count"])
            self.assertTrue((target / "outputs" / "reports" / "npu_cloud_result_verification.json").exists())
            self.assertTrue((target / "outputs" / "npu_runner_results" / "rag_agent_cand1.json").exists())
            self.assertTrue((target / "outputs" / "submissions" / "rag_agent_repaired_group_cand1.tar.gz").exists())
            self.assertFalse((target / "outputs" / "reports" / "ai_asset_usage.json").exists())
            self.assertFalse((target / "README.md").exists())

    def test_unverified_import_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            import_report = create_imported_evidence(root, accepted=True, verified=False)

            payload = promote_cloud_evidence(
                import_report_path=import_report,
                target_root=root / "workspace",
                dry_run=True,
            )

            self.assertEqual(payload["status"], "refused_unverified_import")
            self.assertFalse(payload["official_metric_allowed"])

    def test_unsafe_manifest_path_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            import_report = create_imported_evidence(root, accepted=True, include_unsafe=True)

            payload = promote_cloud_evidence(
                import_report_path=import_report,
                target_root=root / "workspace",
                dry_run=True,
            )

            self.assertEqual(payload["status"], "refused_unsafe_manifest_path")
            self.assertEqual(payload["unsafe_file_count"], 1)


if __name__ == "__main__":
    unittest.main()
