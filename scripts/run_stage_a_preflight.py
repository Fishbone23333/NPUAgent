from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from reporter.project_status import load_json_if_exists
from runtime.stage_preflight import (
    CommandRecord,
    GateRecord,
    build_preflight_payload,
    evaluate_package_presence,
    evaluate_project_status,
    expected_package_paths,
    render_preflight_markdown,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run Stage A local preflight checks before NPU cloud validation.")
    parser.add_argument("--team-prefix", default="rag_agent_repaired_group")
    parser.add_argument("--candidate-count", type=int, default=4)
    parser.add_argument("--submissions-dir", type=Path, default=ROOT / "outputs" / "submissions")
    parser.add_argument(
        "--validate-script",
        type=Path,
        default=ROOT
        / ".external"
        / "akg"
        / "akg_agents"
        / "benchmark"
        / "akg_kernels_bench_lite"
        / "tools"
        / "validate_submission.py",
    )
    parser.add_argument(
        "--bench-dir",
        type=Path,
        default=ROOT / ".external" / "akg" / "akg_agents" / "benchmark" / "akg_kernels_bench_lite",
    )
    parser.add_argument("--status-metrics", type=Path, default=ROOT / "outputs" / "reports" / "project_status_report.json")
    parser.add_argument("--status-report", type=Path, default=ROOT / "outputs" / "reports" / "project_status_report.md")
    parser.add_argument("--json-output", type=Path, default=ROOT / "outputs" / "reports" / "stage_a_preflight.json")
    parser.add_argument("--md-output", type=Path, default=ROOT / "outputs" / "reports" / "stage_a_preflight.md")
    parser.add_argument("--skip-tests", action="store_true")
    parser.add_argument("--skip-validation", action="store_true")
    parser.add_argument("--skip-report", action="store_true")
    return parser.parse_args()


def run_command(name: str, command: list[str]) -> CommandRecord:
    completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=False)
    return CommandRecord(
        name=name,
        command=command,
        returncode=completed.returncode,
        stdout=completed.stdout,
        stderr=completed.stderr,
    )


def skipped_command(name: str, command: list[str]) -> CommandRecord:
    return CommandRecord(name=name, command=command, returncode=None, skipped=True)


def validate_package_commands(args: argparse.Namespace) -> list[CommandRecord]:
    records: list[CommandRecord] = []
    for package in expected_package_paths(args.submissions_dir, args.team_prefix, args.candidate_count):
        command = [
            sys.executable,
            str(args.validate_script),
            str(package),
            "--bench-dir",
            str(args.bench_dir),
        ]
        if args.skip_validation:
            records.append(skipped_command(f"validate:{package.name}", command))
        else:
            records.append(run_command(f"validate:{package.name}", command))
    return records


def main() -> int:
    args = parse_args()
    commands: list[CommandRecord] = []

    test_command = [sys.executable, "-m", "unittest", "discover", "-s", "tests"]
    commands.append(skipped_command("unit_tests", test_command) if args.skip_tests else run_command("unit_tests", test_command))

    commands.extend(validate_package_commands(args))

    report_command = [sys.executable, str(ROOT / "scripts" / "generate_project_status_report.py")]
    commands.append(
        skipped_command("project_status_report", report_command)
        if args.skip_report
        else run_command("project_status_report", report_command)
    )
    asset_usage_command = [sys.executable, str(ROOT / "scripts" / "generate_ai_asset_usage_report.py")]
    commands.append(
        skipped_command("ai_asset_usage_report", asset_usage_command)
        if args.skip_report
        else run_command("ai_asset_usage_report", asset_usage_command)
    )
    llm_readiness_command = [sys.executable, str(ROOT / "scripts" / "check_llm_backend.py")]
    commands.append(
        skipped_command("llm_backend_readiness", llm_readiness_command)
        if args.skip_report
        else run_command("llm_backend_readiness", llm_readiness_command)
    )
    coverage_command = [sys.executable, str(ROOT / "scripts" / "generate_benchmark_coverage_report.py")]
    commands.append(
        skipped_command("benchmark_generation_coverage", coverage_command)
        if args.skip_report
        else run_command("benchmark_generation_coverage", coverage_command)
    )

    status_payload = load_json_if_exists(args.status_metrics)
    report_text = args.status_report.read_text(encoding="utf-8") if args.status_report.exists() else ""
    gates = []
    gates.extend(evaluate_package_presence(expected_package_paths(args.submissions_dir, args.team_prefix, args.candidate_count)))
    gates.extend(evaluate_project_status(status_payload, report_text=report_text))
    asset_usage_payload = load_json_if_exists(ROOT / "outputs" / "reports" / "ai_asset_usage.json")
    gates.append(
        GateRecord(
            "ai_asset_usage_report_available",
            bool(asset_usage_payload) and int(asset_usage_payload.get("reference_count", 0)) > 0,
            f"reference_count={(asset_usage_payload or {}).get('reference_count', 0)}",
        )
    )
    llm_readiness_payload = load_json_if_exists(ROOT / "outputs" / "reports" / "llm_backend_readiness.json")
    gates.append(
        GateRecord(
            "llm_backend_readiness_report_available",
            bool(llm_readiness_payload) and bool(llm_readiness_payload.get("status")),
            (
                f"status={(llm_readiness_payload or {}).get('status')} "
                f"backend_verified_for_competition="
                f"{(llm_readiness_payload or {}).get('backend_verified_for_competition')}"
            ),
        )
    )
    coverage_payload = load_json_if_exists(ROOT / "outputs" / "reports" / "benchmark_generation_coverage.json")
    gates.append(
        GateRecord(
            "benchmark_generation_coverage_ready",
            bool(coverage_payload) and bool(coverage_payload.get("coverage_ready")),
            (
                f"manifest_task_count={(coverage_payload or {}).get('manifest_task_count')} "
                f"template_covered_count={(coverage_payload or {}).get('template_covered_count')} "
                f"teams_ready={(coverage_payload or {}).get('teams_ready')}"
            ),
        )
    )

    payload = build_preflight_payload(
        commands=commands,
        gates=gates,
        team_prefix=args.team_prefix,
        candidate_count=args.candidate_count,
    )

    args.json_output.parent.mkdir(parents=True, exist_ok=True)
    args.md_output.parent.mkdir(parents=True, exist_ok=True)
    args.json_output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    args.md_output.write_text(render_preflight_markdown(payload), encoding="utf-8")

    print(f"Wrote Stage A preflight JSON: {args.json_output}")
    print(f"Wrote Stage A preflight report: {args.md_output}")
    print(f"stage_a_preflight={'pass' if payload['passed'] else 'fail'}")
    return 0 if payload["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
