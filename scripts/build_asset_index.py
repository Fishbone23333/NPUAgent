from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from retrieval.asset_index import build_asset_index, search_assets


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build a simple prompt/skill/doc retrieval index.")
    parser.add_argument("--output", type=Path, default=ROOT / "data" / "asset_index.json")
    parser.add_argument("--query", default="gelu activation correctness performance")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    documents = build_asset_index(ROOT)
    payload = {
        "document_count": len(documents),
        "documents": [doc.to_dict() for doc in documents],
        "sample_query": args.query,
        "sample_results": search_assets(documents, args.query),
    }

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote asset index: {args.output}")
    print(f"documents={len(documents)}")
    for result in payload["sample_results"]:
        print(f"{result['score']:>2} {result['asset_type']} {result['path']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

