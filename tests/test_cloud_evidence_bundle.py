from __future__ import annotations

import json
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from runtime.cloud_evidence_bundle import (
    EvidenceSpec,
    build_cloud_evidence_bundle,
    default_evidence_specs,
    import_cloud_evidence_bundle,
    safe_tar_members,
)


def write_text(path: Path, text: str = "x") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


class CloudEvidenceBundleTest(unittest.TestCase):
    def test_build_evidence_bundle_collects_cloud_outputs_and_archive(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_text(root / "outputs" / "npu_runner_results" / "rag_agent_cand1.json", "{}")
            write_text(root / "outputs" / "cloud_flow_logs" / "01_check.stdout.log", "ok")
            write_text(root / "outputs" / "reports" / "npu_cloud_flow_diagnostics.json", "{}")
            write_text(root / "outputs" / "reports" / "npu_cloud_flow_diagnostics.md", "# diagnostics")
            write_text(
                root / "outputs" / "reports" / "npu_cloud_result_verification.json",
                json.dumps({"status": "accepted_for_competition_metrics", "accepted_for_competition_metrics": True}),
            )
            write_text(root / "outputs" / "reports" / "npu_cloud_result_verification.md", "# verification")
            write_text(root / "data" / "failure_cases" / "index.json", "{}")
            write_text(root / "outputs" / "submissions" / "rag_agent_repaired_group_cand1.tar.gz", "pkg")

            payload = build_cloud_evidence_bundle(
                source_root=root,
                output_dir=root / "outputs" / "cloud_return",
                overwrite=True,
            )

            bundle_dir = Path(payload["bundle_dir"])
            archive_path = Path(payload["archive_path"])
            manifest = json.loads((bundle_dir / "EVIDENCE_MANIFEST.json").read_text(encoding="utf-8"))

            self.assertEqual(payload["status"], "complete")
            self.assertTrue(payload["evidence_summary"]["accepted_for_competition_metrics"])
            self.assertTrue((bundle_dir / "outputs" / "npu_runner_results" / "rag_agent_cand1.json").exists())
            self.assertEqual(payload["categories"]["cloud_flow_diagnostic"]["file_count"], 2)
            self.assertTrue((bundle_dir / "EVIDENCE_REPORT.md").exists())
            self.assertEqual(manifest["status"], "complete")
            self.assertIn("archive_sha256", manifest)
            self.assertTrue(archive_path.exists())

            with tarfile.open(archive_path, "r:gz") as archive:
                names = archive.getnames()
            self.assertIn("npu_cloud_evidence_bundle/EVIDENCE_MANIFEST.json", names)
            self.assertIn("npu_cloud_evidence_bundle/outputs/npu_runner_results/rag_agent_cand1.json", names)

    def test_missing_required_report_marks_bundle_incomplete(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            payload = build_cloud_evidence_bundle(
                source_root=root,
                output_dir=root / "return",
                specs=[EvidenceSpec("missing_report.md", "report", required=True, recursive=False)],
                overwrite=True,
                create_tarball=False,
            )

            self.assertEqual(payload["status"], "missing_required_files")
            self.assertEqual(payload["missing"][0]["path"], "missing_report.md")

    def test_default_specs_include_logs_and_runner_json(self) -> None:
        specs = {spec.relative_path: spec.category for spec in default_evidence_specs()}

        self.assertEqual(specs["outputs/npu_runner_results"], "runner_json")
        self.assertEqual(specs["outputs/cloud_flow_logs"], "cloud_flow_log")
        self.assertEqual(specs["outputs/reports"], "report")

    def test_import_evidence_bundle_verifies_manifest_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "source"
            write_text(root / "outputs" / "reports" / "npu_cloud_result_verification.json", "{}")
            built = build_cloud_evidence_bundle(
                source_root=root,
                output_dir=root / "outputs" / "cloud_return",
                overwrite=True,
            )

            payload = import_cloud_evidence_bundle(
                archive_path=Path(built["archive_path"]),
                output_dir=Path(tmp) / "imported",
            )

        self.assertEqual(payload["status"], "verified")
        self.assertTrue(payload["file_verification"]["passed"])
        self.assertGreater(payload["file_verification"]["checked_file_count"], 0)
        self.assertIn("IMPORT_REPORT.md", payload["import_report"])

    def test_import_reports_sha_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "source"
            write_text(root / "outputs" / "reports" / "npu_cloud_result_verification.json", "{}")
            built = build_cloud_evidence_bundle(
                source_root=root,
                output_dir=root / "outputs" / "cloud_return",
                overwrite=True,
            )
            archive_path = Path(built["archive_path"])
            extracted = Path(tmp) / "mutated"
            import_cloud_evidence_bundle(archive_path=archive_path, output_dir=extracted)
            evidence_file = (
                extracted
                / "npu_cloud_evidence_bundle"
                / "npu_cloud_evidence_bundle"
                / "outputs"
                / "reports"
                / "npu_cloud_result_verification.json"
            )
            evidence_file.write_text("{\"mutated\": true}", encoding="utf-8")
            mutated_archive = Path(tmp) / "mutated.tar.gz"
            with tarfile.open(mutated_archive, "w:gz") as archive:
                archive.add(
                    extracted / "npu_cloud_evidence_bundle" / "npu_cloud_evidence_bundle",
                    arcname="npu_cloud_evidence_bundle",
                )

            payload = import_cloud_evidence_bundle(
                archive_path=mutated_archive,
                output_dir=Path(tmp) / "imported_mutated",
            )

        self.assertEqual(payload["status"], "verification_failed")
        self.assertFalse(payload["file_verification"]["passed"])
        self.assertEqual(payload["file_verification"]["failures"][0]["reason"], "sha256_mismatch")

    def test_safe_tar_members_rejects_path_traversal(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            archive_path = Path(tmp) / "bad.tar.gz"
            payload = Path(tmp) / "payload.txt"
            payload.write_text("bad", encoding="utf-8")
            with tarfile.open(archive_path, "w:gz") as archive:
                archive.add(payload, arcname="../escape.txt")

            with self.assertRaises(ValueError):
                safe_tar_members(archive_path)


if __name__ == "__main__":
    unittest.main()
