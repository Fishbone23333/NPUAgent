from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
DEFAULT_PROFILE = ROOT / "data" / "project_profile.json"
sys.path.insert(0, str(SRC))

from reporter.resource_application import (
    build_resource_application_package,
    is_placeholder,
    load_json_if_exists,
    render_application_summary,
    render_email_draft,
    render_submission_checklist,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate an NPU cloud/model API resource application package.")
    parser.add_argument(
        "--profile",
        type=Path,
        default=DEFAULT_PROFILE,
        help="Optional JSON profile with team/contact/repository/resource fields. Defaults to data/project_profile.json if present.",
    )
    parser.add_argument("--team-name", default="待补充")
    parser.add_argument("--contact-name", default="待补充")
    parser.add_argument("--contact-email", default="待补充")
    parser.add_argument("--affiliation", default="待补充")
    parser.add_argument("--gitlink-repo", default="待补充")
    parser.add_argument("--requested-npu", default=None)
    parser.add_argument("--requested-model-api", default=None)
    parser.add_argument("--requested-duration", default=None)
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
        "--cloud-handoff",
        type=Path,
        default=ROOT / "outputs" / "cloud_handoff" / "npu_cloud_handoff" / "HANDOFF_MANIFEST.json",
    )
    parser.add_argument(
        "--development-audit",
        type=Path,
        default=ROOT / "outputs" / "reports" / "development_plan_audit.json",
    )
    parser.add_argument(
        "--ai-asset-usage",
        type=Path,
        default=ROOT / "outputs" / "reports" / "ai_asset_usage.json",
    )
    parser.add_argument(
        "--llm-backend-readiness",
        type=Path,
        default=ROOT / "outputs" / "reports" / "llm_backend_readiness.json",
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
    parser.add_argument("--output-dir", type=Path, default=ROOT / "outputs" / "resource_application")
    return parser.parse_args()


def profile_or_arg(profile: dict[str, object], args: argparse.Namespace, name: str, fallback: str) -> str:
    raw_value = getattr(args, name)
    value = "" if raw_value is None else str(raw_value).strip()
    if not is_placeholder(value):
        return value
    profile_value = profile.get(name)
    if profile_value is not None and not is_placeholder(str(profile_value)):
        return str(profile_value).strip()
    return fallback


def main() -> int:
    args = parse_args()
    profile = load_json_if_exists(args.profile) if args.profile and args.profile.exists() else {}
    payload = build_resource_application_package(
        root=ROOT,
        project_book_audit=load_json_if_exists(args.project_book_audit),
        p0_readiness=load_json_if_exists(args.p0_readiness),
        cloud_handoff=load_json_if_exists(args.cloud_handoff),
        development_audit=load_json_if_exists(args.development_audit),
        ai_asset_usage=load_json_if_exists(args.ai_asset_usage),
        llm_backend_readiness=load_json_if_exists(args.llm_backend_readiness),
        benchmark_coverage=load_json_if_exists(args.benchmark_coverage),
        benchmark_coverage_repaired=load_json_if_exists(args.benchmark_coverage_repaired),
        cloud_handoff_validation=load_json_if_exists(args.cloud_handoff_validation),
        agent_trace=load_json_if_exists(args.agent_trace),
        ai_contribution=load_json_if_exists(args.ai_contribution),
        candidate_judge=load_json_if_exists(args.candidate_judge),
        team_name=profile_or_arg(profile or {}, args, "team_name", "待补充"),
        contact_name=profile_or_arg(profile or {}, args, "contact_name", "待补充"),
        contact_email=profile_or_arg(profile or {}, args, "contact_email", "待补充"),
        affiliation=profile_or_arg(profile or {}, args, "affiliation", "待补充"),
        gitlink_repo=profile_or_arg(profile or {}, args, "gitlink_repo", "待补充"),
        requested_npu=profile_or_arg(
            profile or {},
            args,
            "requested_npu",
            "昇腾 NPU 云主机，需可运行 CANN、MindSpore/AKG、torch_npu 和官方 Benchmark runner",
        ),
        requested_model_api=profile_or_arg(
            profile or {},
            args,
            "requested_model_api",
            "OpenAI-compatible 模型 API，用于真实 LLM 候选生成、Prompt 消融和修复策略生成",
        ),
        requested_duration=profile_or_arg(
            profile or {},
            args,
            "requested_duration",
            "初始 2 周，覆盖 P0 首跑、失败修复复测和复赛前性能实验",
        ),
    )

    args.output_dir.mkdir(parents=True, exist_ok=True)
    json_output = args.output_dir / "resource_application_package.json"
    summary_output = args.output_dir / "resource_application_package.md"
    email_output = args.output_dir / "email_draft.md"
    checklist_output = args.output_dir / "submission_checklist.md"

    json_output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    summary_output.write_text(render_application_summary(payload), encoding="utf-8")
    email_output.write_text(render_email_draft(payload), encoding="utf-8")
    checklist_output.write_text(render_submission_checklist(payload), encoding="utf-8")

    print(f"status={payload['status']}")
    print(f"ready_to_send={payload['ready_to_send']}")
    print(f"technical_ready={payload['technical_ready']}")
    print(f"manual_required={payload['manual_required']}")
    print(f"json={json_output}")
    print(f"summary={summary_output}")
    print(f"email={email_output}")
    print(f"checklist={checklist_output}")
    return 0 if payload["technical_ready"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
