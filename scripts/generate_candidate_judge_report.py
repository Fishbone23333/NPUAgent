from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from reporter.candidate_judge import (  # noqa: E402
    build_candidate_judge_report,
    load_json_if_exists,
    render_candidate_judge_markdown,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Rank candidate-group outputs and explain Judge/Profiler choices.")
    parser.add_argument(
        "--candidate-group-summary",
        type=Path,
        default=ROOT / "outputs" / "metrics" / "rag_agent_candidate_group_summary.json",
    )
    parser.add_argument(
        "--npu-cloud-verification",
        type=Path,
        default=ROOT / "outputs" / "reports" / "npu_cloud_result_verification.json",
    )
    parser.add_argument(
        "--json-output",
        type=Path,
        default=ROOT / "outputs" / "reports" / "candidate_judge.json",
    )
    parser.add_argument(
        "--report-output",
        type=Path,
        default=ROOT / "outputs" / "reports" / "candidate_judge.md",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    payload = build_candidate_judge_report(
        candidate_group_summary=load_json_if_exists(args.candidate_group_summary),
        npu_cloud_verification=load_json_if_exists(args.npu_cloud_verification),
    )
    args.json_output.parent.mkdir(parents=True, exist_ok=True)
    args.report_output.parent.mkdir(parents=True, exist_ok=True)
    args.json_output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    args.report_output.write_text(render_candidate_judge_markdown(payload), encoding="utf-8")
    print(f"status={payload['status']}")
    print(f"evidence_level={payload['evidence_level']}")
    print(f"selected_correct_rate={payload['selected_correct_rate']:.2f}")
    print(f"selected_fast_rate={payload['selected_fast_rate']:.2f}")
    print(f"json={args.json_output}")
    print(f"report={args.report_output}")
    return 0 if payload["status"] == "complete" else 1


if __name__ == "__main__":
    raise SystemExit(main())
