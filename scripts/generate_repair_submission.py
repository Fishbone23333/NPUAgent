from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from agents.repair_generator import RepairGenerator
from benchmark.manifest import load_manifest


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate a repaired submission from a fix plan.")
    parser.add_argument("fix_plan", type=Path)
    parser.add_argument("--base-team", default="rag_agent")
    parser.add_argument("--team", default="rag_agent_repaired")
    parser.add_argument("--manifest", type=Path, default=ROOT / "data" / "benchmark_manifest.json")
    parser.add_argument("--submissions-dir", type=Path, default=ROOT / "outputs" / "submissions")
    parser.add_argument("--metadata-output", type=Path, default=ROOT / "outputs" / "candidates" / "rag_agent_repaired_candidates.json")
    return parser.parse_args()


def copy_base_submission(base_dir: Path, target_dir: Path) -> None:
    if target_dir.exists():
        shutil.rmtree(target_dir)
    if base_dir.exists():
        shutil.copytree(base_dir, target_dir)
    else:
        target_dir.mkdir(parents=True)


def main() -> int:
    args = parse_args()
    manifest = load_manifest(args.manifest)
    task_by_id = {task["benchmark_id"]: task for task in manifest["tasks"]}
    plan = json.loads(args.fix_plan.read_text(encoding="utf-8-sig"))
    base_dir = args.submissions_dir / args.base_team
    target_dir = args.submissions_dir / args.team
    copy_base_submission(base_dir, target_dir)

    generator = RepairGenerator()
    records = []
    written_files = []
    for suggestion in plan.get("suggestions", []):
        benchmark_id = suggestion["benchmark_id"]
        task = task_by_id.get(benchmark_id)
        repair = generator.generate(suggestion)
        if task and repair.code:
            target_path = target_dir / task["tier"] / f"{task['op_name']}.py"
            target_path.parent.mkdir(parents=True, exist_ok=True)
            target_path.write_text(repair.code, encoding="utf-8")
            written_files.append(str(target_path.relative_to(ROOT)))
        records.append(repair.to_dict())

    meta = {
        "team_name": args.team,
        "description": "Repaired submission generated from FixerAgent fix plan.",
        "base_team": args.base_team,
        "fix_plan": str(args.fix_plan),
    }
    (target_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    args.metadata_output.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "team": args.team,
        "base_team": args.base_team,
        "fix_plan": str(args.fix_plan),
        "written_files": written_files,
        "repairs": records,
    }
    args.metadata_output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Wrote repaired submission dir: {target_dir}")
    print(f"Wrote repair metadata: {args.metadata_output}")
    print(f"repair_files={len(written_files)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

