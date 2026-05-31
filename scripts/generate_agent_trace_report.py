from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from reporter.agent_trace import (
    build_agent_trace_report,
    load_json_if_exists,
    render_agent_trace_markdown,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate Agent trace/RAG evidence for defense and AI-depth scoring.")
    parser.add_argument(
        "--candidate-group-metadata",
        type=Path,
        default=ROOT / "outputs" / "candidates" / "rag_agent_candidate_group.json",
    )
    parser.add_argument(
        "--repair-metadata",
        type=Path,
        default=ROOT / "outputs" / "candidates" / "rag_agent_repaired_group_candidates.json",
    )
    parser.add_argument(
        "--failure-library",
        type=Path,
        default=ROOT / "data" / "failure_cases" / "index.json",
    )
    parser.add_argument("--max-examples", type=int, default=5)
    parser.add_argument(
        "--json-output",
        type=Path,
        default=ROOT / "outputs" / "reports" / "agent_trace.json",
    )
    parser.add_argument(
        "--report-output",
        type=Path,
        default=ROOT / "outputs" / "reports" / "agent_trace.md",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    payload = build_agent_trace_report(
        candidate_group_metadata=load_json_if_exists(args.candidate_group_metadata),
        repair_metadata=load_json_if_exists(args.repair_metadata),
        failure_library=load_json_if_exists(args.failure_library),
        max_examples=args.max_examples,
    )
    args.json_output.parent.mkdir(parents=True, exist_ok=True)
    args.report_output.parent.mkdir(parents=True, exist_ok=True)
    args.json_output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    args.report_output.write_text(render_agent_trace_markdown(payload), encoding="utf-8")
    print(f"status={payload['status']}")
    print(f"case_count={payload['case_count']}")
    print(f"record_count={payload['record_count']}")
    print(f"retrieved_asset_count={payload['retrieved_asset_count']}")
    print(f"repair_record_count={payload['repair_record_count']}")
    print(f"json={args.json_output}")
    print(f"report={args.report_output}")
    return 0 if payload["status"] == "complete" else 1


if __name__ == "__main__":
    raise SystemExit(main())
