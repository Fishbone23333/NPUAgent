from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from benchmark.runner_results import import_runner_report, render_import_summary


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Import official Benchmark Lite runner JSON.")
    parser.add_argument("runner_json", type=Path)
    parser.add_argument("--metrics-output", type=Path, default=None)
    parser.add_argument("--report-output", type=Path, default=None)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    payload = import_runner_report(args.runner_json)
    stem = args.runner_json.stem
    metrics_output = args.metrics_output or ROOT / "outputs" / "metrics" / f"imported_runner_{stem}.json"
    report_output = args.report_output or ROOT / "outputs" / "reports" / f"imported_runner_{stem}.md"

    metrics_output.parent.mkdir(parents=True, exist_ok=True)
    report_output.parent.mkdir(parents=True, exist_ok=True)
    metrics_output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    report_output.write_text(render_import_summary(payload), encoding="utf-8")

    print(f"Wrote imported metrics: {metrics_output}")
    print(f"Wrote imported report: {report_output}")
    print(f"candidates={int(payload['summary']['candidate_count'])} Pass@4={payload['summary']['pass_at_4']:.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

