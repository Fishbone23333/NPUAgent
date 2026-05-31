from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from runtime.cloud_flow_diagnostics import (
    classify_failure,
    diagnose_cloud_flow,
    render_cloud_flow_diagnostics,
)


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


class CloudFlowDiagnosticsTest(unittest.TestCase):
    def test_classify_failure_detects_missing_npu_runtime(self) -> None:
        hints = classify_failure("ModuleNotFoundError: No module named 'torch_npu'\nNPU is required")
        categories = {hint["category"] for hint in hints}

        self.assertIn("missing_torch_npu", categories)
        self.assertIn("missing_npu", categories)

    def test_diagnose_failed_flow_summarizes_first_failure_and_skips(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            log_dir = root / "outputs" / "cloud_flow_logs"
            stdout = log_dir / "01_check_npu_environment.stdout.log"
            stderr = log_dir / "01_check_npu_environment.stderr.log"
            write_text(stdout, "checking env\n")
            write_text(stderr, "ModuleNotFoundError: No module named 'torch_npu'\nNPU is required\n")
            flow = {
                "status": "failed",
                "execute": True,
                "stopped_after": "check_npu_environment",
                "stop_reason": "Required step failed with returncode 1",
                "step_count": 3,
                "executed_step_count": 2,
                "steps": [
                    {
                        "index": 1,
                        "name": "check_npu_environment",
                        "required": True,
                        "status": "failed",
                        "returncode": 1,
                        "command": "python scripts/check_npu_environment.py --require-npu",
                        "stdout_path": str(stdout),
                        "stderr_path": str(stderr),
                    },
                    {
                        "index": 2,
                        "name": "base_group_official",
                        "required": True,
                        "status": "skipped",
                        "skip_reason": "Stopped after required failure: check_npu_environment",
                    },
                ],
            }
            flow_report = root / "outputs" / "reports" / "npu_cloud_official_flow.json"
            write_text(flow_report, json.dumps(flow))

            payload = diagnose_cloud_flow(root=root, flow_report=flow_report)
            report = render_cloud_flow_diagnostics(payload)

        self.assertEqual(payload["status"], "action_required")
        self.assertEqual(payload["first_failed_step"]["name"], "check_npu_environment")
        categories = {hint["category"] for hint in payload["first_failed_step"]["hints"]}
        self.assertIn("missing_torch_npu", categories)
        self.assertIn("base_group_official", report)
        self.assertIn("torch_npu", report)

    def test_diagnose_plan_only_reports_no_failed_steps(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            flow_report = root / "flow.json"
            write_text(
                flow_report,
                json.dumps({"status": "planned", "execute": False, "steps": [{"name": "x", "status": "planned"}]}),
            )

            payload = diagnose_cloud_flow(root=root, flow_report=flow_report)

        self.assertEqual(payload["status"], "no_failed_steps")
        self.assertFalse(payload["failed_steps"])


if __name__ == "__main__":
    unittest.main()
