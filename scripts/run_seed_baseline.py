from __future__ import annotations

import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from benchmark.baseline import run_seed_baseline
from benchmark.manifest import load_manifest


def main() -> int:
    manifest = load_manifest(ROOT / "data" / "seed_benchmark_manifest.json")
    results = [run_seed_baseline(task) for task in manifest["tasks"]]

    output_dir = ROOT / "outputs" / "metrics"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "seed_baseline.json"
    output_path.write_text(
        json.dumps({"results": results}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print(f"Wrote seed baseline metrics: {output_path}")
    for item in results:
        print(
            f"{item['benchmark_id']}: latency_ms={item['latency_ms']:.6f}, "
            f"throughput={item['throughput']:.2f}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
