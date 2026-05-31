from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from reporter.ai_contribution import (  # noqa: E402
    build_ai_contribution_report,
    load_json_if_exists,
    render_ai_contribution_markdown,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate AI contribution and ablation-readiness evidence.")
    parser.add_argument("--agent-trace", type=Path, default=ROOT / "outputs" / "reports" / "agent_trace.json")
    parser.add_argument("--ai-asset-usage", type=Path, default=ROOT / "outputs" / "reports" / "ai_asset_usage.json")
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
        "--llm-backend-readiness",
        type=Path,
        default=ROOT / "outputs" / "reports" / "llm_backend_readiness.json",
    )
    parser.add_argument(
        "--llm-repair-metadata",
        type=Path,
        default=ROOT / "outputs" / "candidates" / "llm_repair_candidates.json",
    )
    parser.add_argument(
        "--npu-cloud-verification",
        type=Path,
        default=ROOT / "outputs" / "reports" / "npu_cloud_result_verification.json",
    )
    parser.add_argument(
        "--candidate-group-summary",
        type=Path,
        default=ROOT / "outputs" / "metrics" / "rag_agent_candidate_group_summary.json",
    )
    parser.add_argument(
        "--json-output",
        type=Path,
        default=ROOT / "outputs" / "reports" / "ai_contribution.json",
    )
    parser.add_argument(
        "--report-output",
        type=Path,
        default=ROOT / "outputs" / "reports" / "ai_contribution.md",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    payload = build_ai_contribution_report(
        agent_trace=load_json_if_exists(args.agent_trace),
        ai_asset_usage=load_json_if_exists(args.ai_asset_usage),
        benchmark_coverage=load_json_if_exists(args.benchmark_coverage),
        benchmark_coverage_repaired=load_json_if_exists(args.benchmark_coverage_repaired),
        llm_backend_readiness=load_json_if_exists(args.llm_backend_readiness),
        llm_repair_metadata=load_json_if_exists(args.llm_repair_metadata),
        npu_cloud_verification=load_json_if_exists(args.npu_cloud_verification),
        candidate_group_summary=load_json_if_exists(args.candidate_group_summary),
    )
    args.json_output.parent.mkdir(parents=True, exist_ok=True)
    args.report_output.parent.mkdir(parents=True, exist_ok=True)
    args.json_output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    args.report_output.write_text(render_ai_contribution_markdown(payload), encoding="utf-8")
    print(f"status={payload['status']}")
    print(f"local_process_evidence_ready={payload['local_process_evidence_ready']}")
    print(f"competition_metric_allowed={payload['competition_metric_allowed']}")
    print(f"json={args.json_output}")
    print(f"report={args.report_output}")
    return 0 if payload["local_process_evidence_ready"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
