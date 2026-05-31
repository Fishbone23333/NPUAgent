from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from benchmark.failure_cases import (
    build_failure_library,
    extract_failure_cases,
    load_failure_source,
    render_failure_case_markdown,
    render_failure_library_report,
)
from benchmark.manifest import load_manifest


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Export failed candidate results as reusable failure-case cards.")
    parser.add_argument("input_json", type=Path)
    parser.add_argument("--manifest", type=Path, default=ROOT / "data" / "benchmark_manifest.json")
    parser.add_argument("--json-dir", type=Path, default=ROOT / "data" / "failure_cases")
    parser.add_argument("--docs-dir", type=Path, default=ROOT / "docs" / "failure_cases")
    parser.add_argument("--library-output", type=Path, default=ROOT / "data" / "failure_cases" / "index.json")
    parser.add_argument("--report-output", type=Path, default=ROOT / "docs" / "failure_cases" / "index.md")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    manifest = load_manifest(args.manifest)
    tasks_by_id = {task["benchmark_id"]: task for task in manifest["tasks"]}
    payload = load_failure_source(args.input_json)
    cases = extract_failure_cases(payload, tasks_by_id=tasks_by_id, source_path=args.input_json)
    library = build_failure_library(cases)

    args.json_dir.mkdir(parents=True, exist_ok=True)
    args.docs_dir.mkdir(parents=True, exist_ok=True)
    for case in cases:
        (args.json_dir / f"{case['case_id']}.json").write_text(
            json.dumps(case, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        (args.docs_dir / f"{case['case_id']}.md").write_text(
            render_failure_case_markdown(case),
            encoding="utf-8",
        )

    args.library_output.parent.mkdir(parents=True, exist_ok=True)
    args.report_output.parent.mkdir(parents=True, exist_ok=True)
    args.library_output.write_text(json.dumps(library, ensure_ascii=False, indent=2), encoding="utf-8")
    args.report_output.write_text(render_failure_library_report(library), encoding="utf-8")

    print(f"Wrote failure library: {args.library_output}")
    print(f"Wrote failure report: {args.report_output}")
    print(f"case_count={library['case_count']} npu_verified_count={library['npu_verified_count']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
