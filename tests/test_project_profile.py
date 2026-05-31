from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from reporter.project_profile import render_project_profile_validation, validate_project_profile


class ProjectProfileValidationTest(unittest.TestCase):
    def test_missing_profile_requires_manual_fields_without_raw_values(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            payload = validate_project_profile(path=Path(tmp) / "missing.json")
            report = render_project_profile_validation(payload)

        self.assertEqual(payload["status"], "missing_profile")
        self.assertTrue(payload["manual_required"])
        self.assertFalse(payload["raw_values_included"])
        self.assertIn("Project Profile Validation", report)

    def test_invalid_email_and_non_gitlink_repo_are_reported(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            profile = Path(tmp) / "profile.json"
            profile.write_text(
                json.dumps(
                    {
                        "team_name": "Team",
                        "contact_name": "Alice",
                        "contact_email": "alice-at-example",
                        "affiliation": "Example University",
                        "gitlink_repo": "https://github.com/example/npu-agent",
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            payload = validate_project_profile(path=profile)

        status_by_field = {item["field"]: item["status"] for item in payload["field_checks"]}
        self.assertEqual(payload["status"], "invalid")
        self.assertEqual(status_by_field["contact_email"], "invalid")
        self.assertEqual(status_by_field["gitlink_repo"], "invalid")

    def test_valid_profile_is_ready_and_masks_personal_values(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            profile = Path(tmp) / "profile.json"
            profile.write_text(
                json.dumps(
                    {
                        "team_name": "NPUAgent Team",
                        "contact_name": "Alice",
                        "contact_email": "alice@example.com",
                        "affiliation": "Example University",
                        "gitlink_repo": "https://www.gitlink.org.cn/example/npu-agent",
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            payload = validate_project_profile(path=profile)
            report = render_project_profile_validation(payload)

        checks = {item["field"]: item for item in payload["field_checks"]}
        self.assertEqual(payload["status"], "ready_to_generate_application")
        self.assertTrue(payload["ready_to_generate_application"])
        self.assertEqual(checks["contact_email"]["masked_value"], "a***@example.com")
        self.assertNotIn("alice@example.com", report)
        self.assertFalse(payload["raw_values_included"])

    def test_init_project_profile_can_create_private_profile_from_env(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            example = root / "project_profile.example.json"
            profile = root / "project_profile.json"
            validation_json = root / "validation.json"
            validation_md = root / "validation.md"
            example.write_text(
                json.dumps(
                    {
                        "team_name": "待补充",
                        "contact_name": "待补充",
                        "contact_email": "待补充",
                        "affiliation": "待补充",
                        "gitlink_repo": "待补充",
                        "requested_duration": "初始 2 周",
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            env = {
                "NPUAGENT_TEAM_NAME": "NPUAgent Team",
                "NPUAGENT_CONTACT_NAME": "Alice",
                "NPUAGENT_CONTACT_EMAIL": "alice@example.com",
                "NPUAGENT_AFFILIATION": "Example University",
                "NPUAGENT_GITLINK_REPO": "https://www.gitlink.org.cn/example/npu-agent",
            }
            result = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "scripts" / "init_project_profile.py"),
                    "--example",
                    str(example),
                    "--profile",
                    str(profile),
                    "--json-output",
                    str(validation_json),
                    "--report-output",
                    str(validation_md),
                    "--strict",
                ],
                cwd=ROOT,
                env={**os.environ, **env},
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            payload = json.loads(validation_json.read_text(encoding="utf-8"))
            report = validation_md.read_text(encoding="utf-8")
            self.assertTrue(profile.exists())
            self.assertEqual(payload["status"], "ready_to_generate_application")
            self.assertEqual(payload["init_profile"]["applied_env_field_count"], 5)
            self.assertFalse(payload["raw_values_included"])
            self.assertNotIn("alice@example.com", result.stdout)
            self.assertNotIn("alice@example.com", report)


if __name__ == "__main__":
    unittest.main()
