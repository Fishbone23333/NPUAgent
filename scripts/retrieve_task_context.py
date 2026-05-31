from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from benchmark.manifest import load_manifest
from retrieval.asset_index import build_asset_index, search_assets


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Retrieve prompt/skill context for one Benchmark task.")
    parser.add_argument("--case", default="t1_gelu")
    parser.add_argument("--manifest", type=Path, default=ROOT / "data" / "benchmark_manifest.json")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "outputs" / "retrieval")
    parser.add_argument("--limit", type=int, default=5)
    return parser.parse_args()


def build_query(task: dict) -> str:
    parts = [
        task["benchmark_id"],
        task["op_name"],
        task["op_type"],
        task.get("dtype", ""),
        "correctness performance prompt skill",
        task.get("doc") or "",
    ]
    return " ".join(str(part) for part in parts if part)


def main() -> int:
    args = parse_args()
    manifest = load_manifest(args.manifest)
    task_by_id = {task["benchmark_id"]: task for task in manifest["tasks"]}
    if args.case not in task_by_id:
        raise KeyError(f"Unknown benchmark id: {args.case}")

    task = task_by_id[args.case]
    documents = build_asset_index(ROOT)
    query = build_query(task)
    results = search_assets(documents, query, limit=args.limit)

    payload = {
        "benchmark_id": args.case,
        "query": query,
        "results": results,
    }
    args.output_dir.mkdir(parents=True, exist_ok=True)
    output_path = args.output_dir / f"{args.case}_context.json"
    output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Wrote retrieval context: {output_path}")
    for result in results:
        print(f"{result['score']:>2} {result['asset_type']} {result['path']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

