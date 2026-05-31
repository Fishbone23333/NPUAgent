from __future__ import annotations

import sys
import tempfile
import importlib.util
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from runtime.cloud_flow import (
    CloudFlowStep,
    default_official_flow_steps,
    render_cloud_flow_report,
    run_cloud_official_flow,
    should_generate_failure_diagnostics,
)


def load_flow_script_module():
    spec = importlib.util.spec_from_file_location(
        "run_npu_cloud_official_flow_script",
        ROOT / "scripts" / "run_npu_cloud_official_flow.py",
    )
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def write_text(path: Path, text: str = "x") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


class CloudFlowTest(unittest.TestCase):
    def test_default_flow_contains_required_npu_gates(self) -> None:
        steps = default_official_flow_steps()
        commands = {step.name: step.command for step in steps}

        self.assertIn("--require-npu", commands["check_npu_environment"])
        self.assertIn("--dry-run-smoke", commands["base_group_smoke"])
        self.assertIn("process_npu_cloud_return.py --team-prefix rag_agent", commands["process_base_cloud_return"])
        self.assertIn("rag_agent_repaired_group", commands["repaired_group_official"])
        self.assertIn("repaired_index.json", commands["process_repaired_cloud_return"])
        self.assertIn("audit_development_plan.py", commands["audit_development_plan"])
        self.assertIn("build_npu_cloud_evidence_bundle.py", commands["build_cloud_evidence_bundle"])
        self.assertTrue(next(step for step in steps if step.name == "build_cloud_evidence_bundle").always_run)

    def test_optional_llm_flow_checks_backend_before_generation(self) -> None:
        steps = default_official_flow_steps(include_optional_llm=True)
        names = [step.name for step in steps]
        commands = {step.name: step.command for step in steps}

        self.assertLess(names.index("check_real_llm_backend"), names.index("generate_real_llm_metadata"))
        self.assertIn("check_llm_backend.py --smoke-test", commands["check_real_llm_backend"])
        self.assertFalse(next(step for step in steps if step.name == "check_real_llm_backend").required)

    def test_plan_only_does_not_execute_commands(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            steps = [
                CloudFlowStep(
                    name="would_fail_if_executed",
                    command="python -c \"raise SystemExit(5)\"",
                    description="plan only",
                )
            ]
            payload = run_cloud_official_flow(root=root, steps=steps, execute=False)
            report = render_cloud_flow_report(payload)

        self.assertEqual(payload["status"], "planned")
        self.assertEqual(payload["executed_step_count"], 0)
        self.assertIn("would_fail_if_executed", report)

    def test_execute_stops_on_required_failure_and_writes_logs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            log_dir = root / "logs"
            steps = [
                CloudFlowStep(
                    name="ok",
                    command="python -c \"print('hello')\"",
                    description="ok",
                ),
                CloudFlowStep(
                    name="fail",
                    command="python -c \"import sys; print('bad'); sys.exit(7)\"",
                    description="fail",
                ),
                CloudFlowStep(
                    name="skipped",
                    command="python -c \"print('skip')\"",
                    description="skipped",
                ),
                CloudFlowStep(
                    name="finalizer",
                    command="python -c \"print('final')\"",
                    description="finalizer",
                    required=False,
                    always_run=True,
                ),
            ]

            payload = run_cloud_official_flow(root=root, steps=steps, execute=True, log_dir=log_dir)

            self.assertEqual(payload["status"], "failed")
            self.assertEqual(payload["executed_step_count"], 3)
            self.assertEqual(payload["stopped_after"], "fail")
            self.assertEqual(payload["steps"][2]["status"], "skipped")
            self.assertEqual(payload["steps"][3]["status"], "complete")
            self.assertTrue((log_dir / "01_ok.stdout.log").exists())
            self.assertIn("hello", (log_dir / "01_ok.stdout.log").read_text(encoding="utf-8"))
            self.assertTrue((log_dir / "02_fail.stdout.log").exists())
            self.assertIn("final", (log_dir / "04_finalizer.stdout.log").read_text(encoding="utf-8"))
            self.assertTrue(should_generate_failure_diagnostics(payload))

    def test_failure_diagnostics_are_not_requested_for_plan_or_success(self) -> None:
        self.assertFalse(should_generate_failure_diagnostics({"execute": False, "status": "planned", "failed_required_count": 0}))
        self.assertFalse(should_generate_failure_diagnostics({"execute": True, "status": "complete", "failed_required_count": 0}))

    def test_post_flow_evidence_bundle_helper_runs_after_reports_exist(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_text(root / "outputs" / "reports" / "npu_cloud_official_flow.json", '{"status": "failed"}')
            write_text(root / "outputs" / "reports" / "npu_cloud_flow_diagnostics.md", "# diagnostics\n")
            evidence_dir = root / "return"
            module = load_flow_script_module()

            payload = module.maybe_build_post_flow_evidence_bundle(
                root=root,
                execute=True,
                skip=False,
                output_dir=evidence_dir,
                bundle_name="npu_cloud_evidence_bundle",
            )
            manifest = evidence_dir / "npu_cloud_evidence_bundle" / "EVIDENCE_MANIFEST.json"

            self.assertIsNotNone(payload)
            self.assertEqual(payload["status"], "complete")
            self.assertTrue(manifest.exists())
            self.assertTrue((evidence_dir / "npu_cloud_evidence_bundle.tar.gz").exists())


if __name__ == "__main__":
    unittest.main()
