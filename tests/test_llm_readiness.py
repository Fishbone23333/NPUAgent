from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from runtime.llm_readiness import check_llm_backend_readiness, write_llm_readiness_outputs


class LLMReadinessTest(unittest.TestCase):
    def test_fixture_backend_is_ready_but_not_competition_verified(self) -> None:
        payload = check_llm_backend_readiness(backend_name="fixture", smoke_test=True)

        self.assertEqual(payload["status"], "fixture_ready")
        self.assertTrue(payload["smoke_passed"])
        self.assertFalse(payload["backend_verified_for_competition"])

    def test_openai_compatible_missing_env_is_reported_without_network(self) -> None:
        clean_env = {
            key: value
            for key, value in os.environ.items()
            if not key.startswith("NPUAGENT_LLM_")
        }
        with patch.dict(os.environ, clean_env, clear=True):
            payload = check_llm_backend_readiness(backend_name="openai-compatible", smoke_test=False)

        self.assertEqual(payload["status"], "missing_env")
        self.assertFalse(payload["config_complete"])
        self.assertIn("NPUAGENT_LLM_BASE_URL", payload["missing_required_env"])
        self.assertFalse(payload["backend_verified_for_competition"])

    def test_openai_compatible_configured_without_smoke_is_not_verified(self) -> None:
        env = {
            "NPUAGENT_LLM_BASE_URL": "https://example.invalid/v1",
            "NPUAGENT_LLM_API_KEY": "secret-key",
            "NPUAGENT_LLM_MODEL": "code-model",
        }
        with patch.dict(os.environ, env, clear=True):
            payload = check_llm_backend_readiness(backend_name="openai-compatible", smoke_test=False)

        api_key_status = next(item for item in payload["env"] if item["name"] == "NPUAGENT_LLM_API_KEY")
        self.assertEqual(payload["status"], "configured_not_verified")
        self.assertTrue(payload["config_complete"])
        self.assertFalse(payload["smoke_passed"])
        self.assertFalse(payload["backend_verified_for_competition"])
        self.assertNotIn("secret-key", api_key_status["display_value"])

    def test_write_outputs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            payload = check_llm_backend_readiness(backend_name="fixture", smoke_test=True)
            json_output = Path(tmp) / "llm.json"
            report_output = Path(tmp) / "llm.md"

            write_llm_readiness_outputs(
                payload=payload,
                json_output=json_output,
                report_output=report_output,
            )

            self.assertTrue(json_output.exists())
            self.assertIn("LLM Backend Readiness", report_output.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
