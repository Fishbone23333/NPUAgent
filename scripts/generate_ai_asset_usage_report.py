from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from reporter.asset_usage import load_json, render_asset_usage_report, summarize_asset_usage
from reporter.project_status import load_json_if_exists


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate AI Prompt/Skill/RAG asset usage evidence report.")
    parser.add_argument(
        "--candidate-metadata",
        type=Path,
        nargs="*",
        default=[
            ROOT / "outputs" / "candidates" / "rag_agent_candidates.json",
            ROOT / "outputs" / "candidates" / "rag_agent_candidate_group.json",
            ROOT / "outputs" / "candidates" / "llm_agent_candidates.json",
        ],
    )
    parser.add_argument("--asset-index", type=Path, default=ROOT / "data" / "asset_index.json")
    parser.add_argument("--failure-library", type=Path, default=ROOT / "data" / "failure_cases" / "index.json")
    parser.add_argument(
        "--repair-metadata",
        type=Path,
        default=ROOT / "outputs" / "candidates" / "rag_agent_repaired_group_candidates.json",
    )
    parser.add_argument("--json-output", type=Path, default=ROOT / "outputs" / "reports" / "ai_asset_usage.json")
    parser.add_argument("--report-output", type=Path, default=ROOT / "outputs" / "reports" / "ai_asset_usage.md")
    return parser.parse_args()


def relative_or_absolute(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def load_candidate_payloads(paths: list[Path]) -> list[tuple[str, dict]]:
    payloads = []
    for path in paths:
        if not path.exists():
            continue
        payloads.append((relative_or_absolute(path), load_json(path)))
    return payloads


def main() -> int:
    args = parse_args()
    candidate_payloads = load_candidate_payloads(args.candidate_metadata)
    payload = summarize_asset_usage(
        candidate_payloads=candidate_payloads,
        asset_index=load_json_if_exists(args.asset_index),
        failure_library=load_json_if_exists(args.failure_library),
        repair_metadata=load_json_if_exists(args.repair_metadata),
    )

    args.json_output.parent.mkdir(parents=True, exist_ok=True)
    args.report_output.parent.mkdir(parents=True, exist_ok=True)
    args.json_output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    args.report_output.write_text(render_asset_usage_report(payload), encoding="utf-8")

    print(f"Wrote AI asset usage JSON: {args.json_output}")
    print(f"Wrote AI asset usage report: {args.report_output}")
    print(
        "asset_references="
        f"{payload['reference_count']} unique_assets={payload['unique_asset_count']} "
        f"asset_index_coverage={payload['referenced_asset_index_rate']:.2f}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
