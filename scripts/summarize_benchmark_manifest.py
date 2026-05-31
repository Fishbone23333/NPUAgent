from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from benchmark.manifest import load_manifest


def main() -> int:
    manifest = load_manifest(ROOT / "data" / "benchmark_manifest.json")
    tasks_by_tier: dict[str, list[dict]] = defaultdict(list)
    for task in manifest["tasks"]:
        tasks_by_tier[task.get("tier", "unknown")].append(task)

    lines = [
        "# Benchmark Manifest Summary",
        "",
        f"- source: {manifest['source']}",
        f"- source_commit: {manifest.get('source_commit')}",
        f"- task_count: {len(manifest['tasks'])}",
        f"- status: {manifest['status']}",
        "",
    ]
    for tier in sorted(tasks_by_tier):
        lines.extend([f"## {tier}", ""])
        lines.extend(["| benchmark_id | op_type | dtype | forward_args |", "| --- | --- | --- | --- |"])
        for task in tasks_by_tier[tier]:
            args = ", ".join(task.get("forward_args", []))
            lines.append(
                f"| `{task['benchmark_id']}` | {task['op_type']} | {task['dtype']} | `{args}` |"
            )
        lines.append("")

    output = ROOT / "docs" / "benchmark_notes" / "manifest_summary.md"
    output.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

