from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from glob import glob


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from reporter.development_audit import (
    build_development_audit,
    load_json_if_exists,
    read_text_if_exists,
    render_development_audit_report,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Audit current project evidence against 开发计划.md.")
    parser.add_argument("--development-plan", type=Path, default=ROOT / "开发计划.md")
    parser.add_argument("--project-status", type=Path, default=ROOT / "outputs" / "reports" / "project_status_report.json")
    parser.add_argument("--stage-preflight", type=Path, default=ROOT / "outputs" / "reports" / "stage_a_preflight.json")
    parser.add_argument("--ai-asset-usage", type=Path, default=ROOT / "outputs" / "reports" / "ai_asset_usage.json")
    parser.add_argument("--failure-library", type=Path, default=ROOT / "data" / "failure_cases" / "index.json")
    parser.add_argument("--candidate-metadata", type=Path, default=ROOT / "outputs" / "candidates" / "rag_agent_candidates.json")
    parser.add_argument(
        "--llm-candidate-metadata",
        type=Path,
        default=ROOT / "outputs" / "candidates" / "llm_agent_candidates.json",
    )
    parser.add_argument(
        "--cloud-handoff",
        type=Path,
        default=ROOT / "outputs" / "cloud_handoff" / "npu_cloud_handoff" / "HANDOFF_MANIFEST.json",
    )
    parser.add_argument(
        "--npu-cloud-verification",
        type=Path,
        default=ROOT / "outputs" / "reports" / "npu_cloud_result_verification.json",
    )
    parser.add_argument(
        "--project-book-audit",
        type=Path,
        default=ROOT / "outputs" / "reports" / "project_book_audit.json",
    )
    parser.add_argument(
        "--p0-readiness",
        type=Path,
        default=ROOT / "outputs" / "reports" / "p0_readiness.json",
    )
    parser.add_argument(
        "--resource-application",
        type=Path,
        default=ROOT / "outputs" / "resource_application" / "resource_application_package.json",
    )
    parser.add_argument(
        "--cloud-official-flow",
        type=Path,
        default=ROOT / "outputs" / "reports" / "npu_cloud_official_flow.json",
    )
    parser.add_argument(
        "--cloud-evidence-bundle",
        type=Path,
        default=ROOT / "outputs" / "cloud_return" / "npu_cloud_evidence_bundle" / "EVIDENCE_MANIFEST.json",
    )
    parser.add_argument(
        "--imported-cloud-evidence",
        type=Path,
        default=None,
        help="Optional IMPORT_REPORT.json. Defaults to the newest report under outputs/imported_cloud_evidence.",
    )
    parser.add_argument(
        "--cloud-evidence-promotion",
        type=Path,
        default=ROOT / "outputs" / "reports" / "cloud_evidence_promotion.json",
    )
    parser.add_argument(
        "--llm-backend-readiness",
        type=Path,
        default=ROOT / "outputs" / "reports" / "llm_backend_readiness.json",
    )
    parser.add_argument(
        "--llm-codegen-task-package",
        type=Path,
        default=ROOT / "outputs" / "llm_codegen_tasks" / "TASK_PACKAGE_MANIFEST.json",
    )
    parser.add_argument(
        "--llm-repair-metadata",
        type=Path,
        default=ROOT / "outputs" / "candidates" / "llm_repair_candidates.json",
    )
    parser.add_argument(
        "--benchmark-coverage",
        type=Path,
        default=ROOT / "outputs" / "reports" / "benchmark_generation_coverage.json",
    )
    parser.add_argument(
        "--benchmark-coverage-repaired",
        type=Path,
        default=ROOT / "outputs" / "reports" / "benchmark_generation_coverage_repaired.json",
    )
    parser.add_argument(
        "--cloud-handoff-validation",
        type=Path,
        default=ROOT / "outputs" / "reports" / "npu_cloud_handoff_validation.json",
    )
    parser.add_argument(
        "--agent-trace",
        type=Path,
        default=ROOT / "outputs" / "reports" / "agent_trace.json",
    )
    parser.add_argument(
        "--ai-contribution",
        type=Path,
        default=ROOT / "outputs" / "reports" / "ai_contribution.json",
    )
    parser.add_argument(
        "--candidate-judge",
        type=Path,
        default=ROOT / "outputs" / "reports" / "candidate_judge.json",
    )
    parser.add_argument(
        "--candidate-group-summary",
        type=Path,
        default=ROOT / "outputs" / "metrics" / "rag_agent_candidate_group_summary.json",
    )
    parser.add_argument(
        "--runner-import-metrics",
        type=Path,
        default=ROOT / "outputs" / "metrics" / "imported_runner_runner_report_sample.json",
    )
    parser.add_argument(
        "--project-profile-validation",
        type=Path,
        default=ROOT / "outputs" / "reports" / "project_profile_validation.json",
    )
    parser.add_argument(
        "--submission-package-audit",
        type=Path,
        default=ROOT / "outputs" / "reports" / "submission_package_audit.json",
    )
    parser.add_argument("--json-output", type=Path, default=ROOT / "outputs" / "reports" / "development_plan_audit.json")
    parser.add_argument("--report-output", type=Path, default=ROOT / "outputs" / "reports" / "development_plan_audit.md")
    return parser.parse_args()


def newest_import_report() -> Path:
    matches = [
        Path(path)
        for path in glob(str(ROOT / "outputs" / "imported_cloud_evidence" / "*" / "IMPORT_REPORT.json"))
    ]
    if not matches:
        return ROOT / "outputs" / "imported_cloud_evidence" / "missing" / "IMPORT_REPORT.json"
    return max(matches, key=lambda path: path.stat().st_mtime)


def main() -> int:
    args = parse_args()
    payload = build_development_audit(
        root=ROOT,
        development_plan_text=read_text_if_exists(args.development_plan),
        project_status=load_json_if_exists(args.project_status),
        stage_preflight=load_json_if_exists(args.stage_preflight),
        ai_asset_usage=load_json_if_exists(args.ai_asset_usage),
        failure_library=load_json_if_exists(args.failure_library),
        candidate_metadata=load_json_if_exists(args.candidate_metadata),
        llm_candidate_metadata=load_json_if_exists(args.llm_candidate_metadata),
        cloud_handoff=load_json_if_exists(args.cloud_handoff),
        npu_cloud_verification=load_json_if_exists(args.npu_cloud_verification),
        project_book_audit=load_json_if_exists(args.project_book_audit),
        p0_readiness=load_json_if_exists(args.p0_readiness),
        resource_application=load_json_if_exists(args.resource_application),
        cloud_official_flow=load_json_if_exists(args.cloud_official_flow),
        cloud_evidence_bundle=load_json_if_exists(args.cloud_evidence_bundle),
        imported_cloud_evidence=load_json_if_exists(args.imported_cloud_evidence or newest_import_report()),
        cloud_evidence_promotion=load_json_if_exists(args.cloud_evidence_promotion),
        llm_backend_readiness=load_json_if_exists(args.llm_backend_readiness),
        llm_codegen_task_package=load_json_if_exists(args.llm_codegen_task_package),
        llm_repair_metadata=load_json_if_exists(args.llm_repair_metadata),
        benchmark_coverage=load_json_if_exists(args.benchmark_coverage),
        benchmark_coverage_repaired=load_json_if_exists(args.benchmark_coverage_repaired),
        cloud_handoff_validation=load_json_if_exists(args.cloud_handoff_validation),
        agent_trace=load_json_if_exists(args.agent_trace),
        ai_contribution=load_json_if_exists(args.ai_contribution),
        candidate_judge=load_json_if_exists(args.candidate_judge),
        candidate_group_summary=load_json_if_exists(args.candidate_group_summary),
        runner_import_metrics=load_json_if_exists(args.runner_import_metrics),
        project_profile_validation=load_json_if_exists(args.project_profile_validation),
        submission_package_audit=load_json_if_exists(args.submission_package_audit),
    )

    args.json_output.parent.mkdir(parents=True, exist_ok=True)
    args.report_output.parent.mkdir(parents=True, exist_ok=True)
    args.json_output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    args.report_output.write_text(render_development_audit_report(payload), encoding="utf-8")

    summary = payload["summary"]
    print(f"Wrote development plan audit JSON: {args.json_output}")
    print(f"Wrote development plan audit report: {args.report_output}")
    print(
        "development_audit "
        f"final_gate_open_count={summary['final_gate_open_count']} "
        f"can_mark_goal_complete={summary['can_mark_goal_complete']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
