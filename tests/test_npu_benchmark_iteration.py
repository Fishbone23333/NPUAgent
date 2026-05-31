from __future__ import annotations

import argparse
import tempfile
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from scripts.run_npu_benchmark_iteration import build_run_bench_command, run_npu_benchmark_iteration


def make_args(temp_root: Path) -> argparse.Namespace:
    return argparse.Namespace(
        team="rag_agent_repaired_iter",
        manifest=ROOT / "data" / "benchmark_manifest.json",
        submissions_dir=ROOT / "outputs" / "submissions",
        bench_dir=ROOT / ".external" / "akg" / "akg_agents" / "benchmark" / "akg_kernels_bench_lite",
        runner_script=None,
        runner_output_dir=temp_root / "runner_results",
        runner_json=ROOT / "tests" / "fixtures" / "runner_report_sample.json",
        skip_run=True,
        require_npu=False,
        rtol=1e-2,
        atol=1e-2,
        warmup=10,
        iterations=100,
        num_trials=3,
        timeout=300,
        dry_run_smoke=True,
        env_json_output=temp_root / "reports" / "npu_environment.json",
        env_report_output=temp_root / "reports" / "npu_environment.md",
        metrics_output=temp_root / "metrics" / "npu_rag_agent_repaired_iter.json",
        runner_report_output=temp_root / "reports" / "npu_rag_agent_repaired_iter.md",
        fix_plan_output=temp_root / "fixes" / "npu_rag_agent_repaired_iter_fix_plan.json",
        fix_report_output=temp_root / "fixes" / "npu_rag_agent_repaired_iter_fix_plan.md",
        asset_index=ROOT / "data" / "asset_index.json",
        project_status_json=temp_root / "reports" / "project_status_report.json",
        project_status_report=temp_root / "reports" / "project_status_report.md",
    )


class NpuBenchmarkIterationTest(unittest.TestCase):
    def test_build_run_bench_command_uses_smoke_parameters(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            args = make_args(Path(temp_dir))
            command = build_run_bench_command(args)

        self.assertIn("--warmup", command)
        self.assertIn("--iterations", command)
        self.assertIn("--num-trials", command)
        self.assertEqual(command[command.index("--warmup") + 1], "1")
        self.assertEqual(command[command.index("--iterations") + 1], "1")
        self.assertEqual(command[command.index("--num-trials") + 1], "1")

    def test_run_iteration_imports_existing_runner_json(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            args = make_args(Path(temp_dir))
            payload = run_npu_benchmark_iteration(args)

            self.assertEqual(payload["status"], "complete")
            self.assertFalse(payload["npu_verified"])
            self.assertTrue(args.metrics_output.exists())
            self.assertTrue(args.fix_plan_output.exists())
            self.assertTrue(args.project_status_report.exists())
            report = args.project_status_report.read_text(encoding="utf-8")
            self.assertIn("NPU 真实验证：未完成", report)


if __name__ == "__main__":
    unittest.main()
