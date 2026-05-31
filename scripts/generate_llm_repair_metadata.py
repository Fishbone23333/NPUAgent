from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from agents.coder import CoderAgent  # noqa: E402
from agents.llm_backend import make_llm_backend  # noqa: E402
from agents.planner import PlannerAgent  # noqa: E402
from agents.retriever import RetrieverAgent  # noqa: E402
from benchmark.manifest import load_manifest  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Feed FixerAgent suggestions back into CoderAgent through an LLM backend.")
    parser.add_argument(
        "--fix-plan",
        type=Path,
        default=ROOT / "outputs" / "fixes" / "imported_runner_runner_report_sample_fix_plan.json",
    )
    parser.add_argument("--manifest", type=Path, default=ROOT / "data" / "benchmark_manifest.json")
    parser.add_argument("--backend", default="fixture", choices=["fixture", "openai-compatible"])
    parser.add_argument("--team", default="llm_repair_agent")
    parser.add_argument("--retrieval-limit", type=int, default=5)
    parser.add_argument("--write-submission", action="store_true")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "outputs" / "submissions")
    parser.add_argument(
        "--metadata-output",
        type=Path,
        default=ROOT / "outputs" / "candidates" / "llm_repair_candidates.json",
    )
    return parser.parse_args()


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8-sig") as handle:
        return json.load(handle)


def write_submission_file(team_dir: Path, task: dict[str, Any], code: str) -> Path:
    target_path = team_dir / task["tier"] / f"{task['op_name']}.py"
    target_path.parent.mkdir(parents=True, exist_ok=True)
    target_path.write_text(code, encoding="utf-8")
    return target_path


def main() -> int:
    args = parse_args()
    fix_plan = load_json(args.fix_plan)
    manifest = load_manifest(args.manifest)
    task_by_id = {task["benchmark_id"]: task for task in manifest["tasks"]}
    planner = PlannerAgent()
    retriever = RetrieverAgent(ROOT)
    coder = CoderAgent()
    backend = make_llm_backend(args.backend)

    team_dir = args.output_dir / args.team
    if args.write_submission:
        team_dir.mkdir(parents=True, exist_ok=True)

    records = []
    written_files = []
    for suggestion in fix_plan.get("suggestions", []):
        benchmark_id = str(suggestion.get("benchmark_id") or "")
        task = task_by_id.get(benchmark_id)
        if task is None:
            records.append({"benchmark_id": benchmark_id, "status": "missing_task", "suggestion": suggestion})
            continue
        plan = planner.plan(task)
        context = retriever.retrieve(task, plan, limit=args.retrieval_limit)
        repair = coder.generate_repair_with_llm(
            suggestion,
            task,
            context.results,
            backend,
        )
        written_file = None
        if args.write_submission and repair.code:
            path = write_submission_file(team_dir, task, repair.code)
            written_file = str(path.relative_to(ROOT))
            written_files.append(written_file)
        records.append(
            {
                "benchmark_id": benchmark_id,
                "task": {
                    "op_name": task["op_name"],
                    "op_type": task["op_type"],
                    "tier": task["tier"],
                    "dtype": task["dtype"],
                },
                "plan": asdict(plan),
                "retrieval": asdict(context),
                "suggestion": suggestion,
                "repair_candidate": asdict(repair),
                "written_file": written_file,
            }
        )

    if args.write_submission:
        meta = {
            "team_name": args.team,
            "description": "LLM repair generated submission. Real AI evidence only when backend_verified=true.",
            "backend": args.backend,
            "generated_cases": [record["benchmark_id"] for record in records if record.get("written_file")],
        }
        (team_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    verified_count = 0
    for record in records:
        metadata = ((record.get("repair_candidate") or {}).get("llm_metadata") or {})
        if metadata.get("backend_verified") and metadata.get("provider") != "fixture":
            verified_count += 1

    payload = {
        "team": args.team,
        "backend": args.backend,
        "backend_verified": bool(getattr(backend, "backend_verified", False)),
        "model": getattr(backend, "model", None),
        "fix_plan": str(args.fix_plan),
        "suggestion_count": len(fix_plan.get("suggestions", [])),
        "record_count": len(records),
        "written_files": written_files,
        "verified_llm_repair_count": verified_count,
        "records": records,
        "evidence_boundary": (
            "This proves Fixer suggestions can flow back into CoderAgent. It is real LLM repair evidence only when "
            "repair_candidate.llm_metadata.backend_verified=true and provider is not fixture."
        ),
    }
    args.metadata_output.parent.mkdir(parents=True, exist_ok=True)
    args.metadata_output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"backend={args.backend} backend_verified={payload['backend_verified']}")
    print(f"Wrote LLM repair metadata: {args.metadata_output}")
    print(f"records={len(records)} written_files={len(written_files)} verified_llm_repair_count={verified_count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
