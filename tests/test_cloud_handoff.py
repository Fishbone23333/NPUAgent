from __future__ import annotations

import json
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from runtime.cloud_handoff import (
    HandoffSpec,
    build_cloud_handoff,
    candidate_package_specs,
    default_cloud_commands,
    safe_tar_members,
    validate_cloud_handoff,
)


def write_text(path: Path, text: str = "x") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


class CloudHandoffTest(unittest.TestCase):
    def create_minimal_project(self, root: Path) -> None:
        write_text(root / "README.md", "# test\n")
        write_text(root / "开发计划.md", "# plan\n")
        write_text(root / "pyproject.toml", "[project]\nname='test'\n")
        write_text(root / "src" / "module.py", "VALUE = 1\n")
        write_text(root / "scripts" / "run.py", "print('ok')\n")
        write_text(root / "tests" / "test_sample.py", "def test_sample(): pass\n")
        write_text(root / "data" / "benchmark_manifest.json", "{}\n")
        write_text(root / "data" / "project_profile.json", '{"contact_email": "private@example.com"}\n')
        write_text(root / "data" / "project_profile.example.json", "{}\n")
        write_text(root / "docs" / "npu_cloud_runbook.md", "# runbook\n")
        write_text(root / "outputs" / "reports" / "stage_a_preflight.md", "# preflight\n")
        write_text(root / "outputs" / "reports" / "tmp_project_profile_validation.md", "# temporary private check\n")
        write_text(root / "prompts" / "coder" / "akg_candidate.md", "prompt\n")
        write_text(root / "skills" / "base_ops" / "SKILL.md", "skill\n")
        write_text(
            root / ".external" / "akg" / "akg_agents" / "benchmark" / "akg_kernels_bench_lite" / "tools" / "run_bench.py",
            "print('runner')\n",
        )
        for spec in candidate_package_specs():
            write_text(root / spec.relative_path, "fake tarball\n")

    def test_build_cloud_handoff_copies_files_and_creates_archive(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.create_minimal_project(root)

            payload = build_cloud_handoff(
                source_root=root,
                output_dir=root / "outputs" / "cloud_handoff",
                overwrite=True,
            )

            bundle_dir = Path(payload["bundle_dir"])
            archive_path = Path(payload["archive_path"])
            manifest = json.loads((bundle_dir / "HANDOFF_MANIFEST.json").read_text(encoding="utf-8"))

            self.assertEqual(payload["status"], "complete")
            self.assertTrue((bundle_dir / "README.md").exists())
            self.assertTrue((bundle_dir / "CLOUD_COMMANDS.md").exists())
            self.assertTrue(archive_path.exists())
            self.assertEqual(manifest["status"], "complete")
            self.assertTrue(all(len(item["sha256"]) == 64 for item in manifest["files"]))
            self.assertIn("archive_sha256", manifest)

            with tarfile.open(archive_path, "r:gz") as archive:
                names = archive.getnames()
            self.assertIn("npu_cloud_handoff/README.md", names)
            self.assertIn("npu_cloud_handoff/HANDOFF_MANIFEST.json", names)
            self.assertIn("npu_cloud_handoff/CLOUD_COMMANDS.md", names)
            self.assertIn("npu_cloud_handoff/data/project_profile.example.json", names)
            self.assertIn("npu_cloud_handoff/outputs/reports/stage_a_preflight.md", names)
            self.assertNotIn("npu_cloud_handoff/data/project_profile.json", names)
            self.assertNotIn("npu_cloud_handoff/outputs/reports/tmp_project_profile_validation.md", names)

            validation = validate_cloud_handoff(
                archive_path=archive_path,
                required_members=[
                    "HANDOFF_MANIFEST.json",
                    "CLOUD_COMMANDS.md",
                    "README.md",
                    "scripts/run.py",
                    "data/project_profile.example.json",
                ],
                json_output=root / "validation.json",
                report_output=root / "validation.md",
            )

            self.assertEqual(validation["status"], "valid")
            self.assertTrue(validation["file_verification"]["passed"])
            self.assertTrue(validation["archive_sha256_matches_manifest"])
            self.assertFalse(validation["forbidden_members_present"])
            self.assertTrue((root / "validation.json").exists())
            self.assertTrue((root / "validation.md").exists())

    def test_missing_required_file_marks_bundle_incomplete(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            payload = build_cloud_handoff(
                source_root=root,
                output_dir=root / "handoff",
                specs=[HandoffSpec("missing_required.txt", "required", required=True, recursive=False)],
                overwrite=True,
                create_tarball=False,
            )

            self.assertEqual(payload["status"], "missing_required_files")
            self.assertEqual(payload["missing"][0]["path"], "missing_required.txt")
            self.assertTrue((Path(payload["bundle_dir"]) / "HANDOFF_REPORT.md").exists())

    def test_default_commands_cover_required_npu_flow(self) -> None:
        commands = {item["name"]: item["command"] for item in default_cloud_commands()}

        self.assertIn("--require-npu", commands["check_npu_environment"])
        self.assertIn("--dry-run-smoke", commands["base_group_smoke"])
        self.assertIn("rag_agent_repaired_group", commands["repaired_group_official"])
        self.assertIn("build_npu_cloud_evidence_bundle.py", commands["build_cloud_evidence_bundle"])
        self.assertIn("diagnose_cloud_flow.py", commands["diagnose_cloud_flow_if_failed"])
        self.assertIn("audit_development_plan.py", commands["audit_plan"])
        self.assertIn("check_llm_backend.py --smoke-test", commands["check_real_llm_backend_optional"])

    def test_validate_cloud_handoff_reports_missing_required_member(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.create_minimal_project(root)
            payload = build_cloud_handoff(
                source_root=root,
                output_dir=root / "outputs" / "cloud_handoff",
                overwrite=True,
            )

            validation = validate_cloud_handoff(
                archive_path=Path(payload["archive_path"]),
                required_members=["HANDOFF_MANIFEST.json", "missing.py"],
            )

        self.assertEqual(validation["status"], "invalid")
        self.assertEqual(validation["missing_required_members"], ["missing.py"])

    def test_validate_cloud_handoff_reports_forbidden_member(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.create_minimal_project(root)
            payload = build_cloud_handoff(
                source_root=root,
                output_dir=root / "outputs" / "cloud_handoff",
                overwrite=True,
            )
            archive_path = Path(payload["archive_path"])
            bundle_dir = Path(payload["bundle_dir"])
            write_text(bundle_dir / "data" / "project_profile.json", '{"contact_email": "private@example.com"}\n')
            with tarfile.open(archive_path, "w:gz") as archive:
                archive.add(bundle_dir, arcname="npu_cloud_handoff")

            validation = validate_cloud_handoff(
                archive_path=archive_path,
                forbidden_members=["data/project_profile.json"],
                required_members=["HANDOFF_MANIFEST.json"],
            )

        self.assertEqual(validation["status"], "invalid")
        self.assertEqual(validation["forbidden_members_present"], ["data/project_profile.json"])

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
