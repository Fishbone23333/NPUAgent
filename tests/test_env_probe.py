from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from runtime.env_probe import probe_module, probe_runtime_environment, render_environment_report


class EnvProbeTest(unittest.TestCase):
    def test_probe_builtin_module(self) -> None:
        payload = probe_module("json")

        self.assertTrue(payload["available"])
        self.assertIsNone(payload["error"])

    def test_probe_runtime_environment_shape(self) -> None:
        payload = probe_runtime_environment()

        self.assertIn("python", payload)
        self.assertIn("modules", payload)
        self.assertIn("npu", payload)
        self.assertIn("ready_for_official_runner", payload)

    def test_render_environment_report(self) -> None:
        report = render_environment_report(probe_runtime_environment())

        self.assertIn("NPU Runtime Environment", report)
        self.assertIn("ready_for_official_runner", report)


if __name__ == "__main__":
    unittest.main()
