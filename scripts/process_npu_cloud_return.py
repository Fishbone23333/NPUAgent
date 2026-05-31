from __future__ import annotations

import argparse
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from runtime.cloud_return import process_cloud_return


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Process returned Ascend NPU runner results into summaries, verification, failures and project status."
    )
    parser.add_argument("--team-prefix", default="rag_agent")
    parser.add_argument("--candidate-count", type=int, default=4)
    parser.add_argument("--min-task-count", type=int, default=6)
    parser.add_argument("--manifest", type=Path, default=ROOT / "data" / "benchmark_manifest.json")
    parser.add_argument("--runner-dir", type=Path, default=ROOT / "outputs" / "npu_runner_results")
    parser.add_argument("--environment", type=Path, default=ROOT / "outputs" / "reports" / "npu_environment.json")
    parser.add_argument(
        "--group-metrics-output",
        type=Path,
        default=None,
    )
    parser.add_argument(
        "--group-report-output",
        type=Path,
        default=None,
    )
    parser.add_argument(
        "--verification-json-output",
        type=Path,
        default=ROOT / "outputs" / "reports" / "npu_cloud_result_verification.json",
    )
    parser.add_argument(
        "--verification-report-output",
        type=Path,
        default=ROOT / "outputs" / "reports" / "npu_cloud_result_verification.md",
    )
    parser.add_argument("--failure-json-dir", type=Path, default=ROOT / "data" / "failure_cases")
    parser.add_argument("--failure-docs-dir", type=Path, default=ROOT / "docs" / "failure_cases")
    parser.add_argument("--failure-library-output", type=Path, default=ROOT / "data" / "failure_cases" / "index.json")
    parser.add_argument("--failure-report-output", type=Path, default=ROOT / "docs" / "failure_cases" / "index.md")
    parser.add_argument("--project-status-json", type=Path, default=ROOT / "outputs" / "reports" / "project_status_report.json")
    parser.add_argument("--project-status-report", type=Path, default=ROOT / "outputs" / "reports" / "project_status_report.md")
    parser.add_argument(
        "--return-json-output",
        type=Path,
        default=ROOT / "outputs" / "reports" / "npu_cloud_return_processing.json",
    )
    parser.add_argument(
        "--return-report-output",
        type=Path,
        default=ROOT / "outputs" / "reports" / "npu_cloud_return_processing.md",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    group_metrics_output = args.group_metrics_output or ROOT / "outputs" / "metrics" / f"{args.team_prefix}_candidate_group_summary.json"
    group_report_output = args.group_report_output or ROOT / "outputs" / "reports" / f"{args.team_prefix}_candidate_group_summary.md"
    payload = process_cloud_return(
        root=ROOT,
        manifest_path=args.manifest,
        runner_dir=args.runner_dir,
        environment_path=args.environment,
        team_prefix=args.team_prefix,
        candidate_count=args.candidate_count,
        min_task_count=args.min_task_count,
        group_metrics_output=group_metrics_output,
        group_report_output=group_report_output,
        verification_json_output=args.verification_json_output,
        verification_report_output=args.verification_report_output,
        failure_json_dir=args.failure_json_dir,
        failure_docs_dir=args.failure_docs_dir,
        failure_library_output=args.failure_library_output,
        failure_report_output=args.failure_report_output,
        project_status_json=args.project_status_json,
        project_status_report=args.project_status_report,
        return_json_output=args.return_json_output,
        return_report_output=args.return_report_output,
    )

    print(f"status={payload['status']}")
    print(f"accepted_for_competition_metrics={payload['verification']['accepted_for_competition_metrics']}")
    print(f"task_count={payload['group_summary']['task_count']}")
    print(f"failure_case_count={payload['failure_library']['case_count']}")
    print(f"report={args.return_report_output}")
    return 0 if payload["verification"]["accepted_for_competition_metrics"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
