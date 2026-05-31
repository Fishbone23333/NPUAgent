from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from agents.llm_codegen_tasks import (  # noqa: E402
    REQUESTS_FILE,
    import_llm_codegen_responses,
    jsonl_records,
    render_llm_response_import_report,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Import JSONL LLM codegen responses into candidate metadata and optional submission files."
    )
    parser.add_argument(
        "--task-requests",
        type=Path,
        default=ROOT / "outputs" / "llm_codegen_tasks" / REQUESTS_FILE,
    )
    parser.add_argument("--responses", type=Path, required=True)
    parser.add_argument("--team", default="llm_agent_imported")
    parser.add_argument("--write-submission", action="store_true")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "outputs" / "submissions")
    parser.add_argument(
        "--metadata-output",
        type=Path,
        default=ROOT / "outputs" / "candidates" / "llm_agent_candidates.json",
    )
    parser.add_argument(
        "--report-output",
        type=Path,
        default=ROOT / "outputs" / "reports" / "llm_codegen_response_import.md",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    task_records = jsonl_records(args.task_requests)
    response_records = jsonl_records(args.responses)
    payload = import_llm_codegen_responses(
        task_records=task_records,
        response_records=response_records,
        team=args.team,
        output_dir=args.output_dir if args.write_submission else None,
    )
    args.metadata_output.parent.mkdir(parents=True, exist_ok=True)
    args.report_output.parent.mkdir(parents=True, exist_ok=True)
    args.metadata_output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    args.report_output.write_text(render_llm_response_import_report(payload), encoding="utf-8")
    print(f"status={payload['status']}")
    print(f"matched_response_count={payload['matched_response_count']}")
    print(f"verified_llm_candidate_count={payload['verified_llm_candidate_count']}")
    print(f"metadata={args.metadata_output}")
    print(f"report={args.report_output}")
    return 0 if payload["status"] == "complete" else 1


if __name__ == "__main__":
    raise SystemExit(main())
