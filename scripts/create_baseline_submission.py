from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from benchmark.manifest import load_manifest


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create a ModelNew baseline submission from reference cases.")
    parser.add_argument("--manifest", type=Path, default=ROOT / "data" / "benchmark_manifest.json")
    parser.add_argument("--team", default="baseline_copy")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "outputs" / "submissions")
    return parser.parse_args()


def convert_model_to_model_new(source: str) -> str:
    converted, count = re.subn(r"class\s+Model\s*\(", "class ModelNew(", source, count=1)
    if count != 1:
        raise ValueError("Could not find exactly one `class Model(` declaration.")
    converted = converted.replace("super(Model, self)", "super(ModelNew, self)")
    header = [
        "# Auto-generated baseline submission.",
        "# It mirrors the reference Model as ModelNew to validate runner wiring.",
        "",
    ]
    return "\n".join(header) + converted


def main() -> int:
    args = parse_args()
    manifest = load_manifest(args.manifest)
    team_dir = args.output_dir / args.team

    created = 0
    for task in manifest["tasks"]:
        problem_path = task["problem_path"]
        if not problem_path:
            continue
        source_path = ROOT / problem_path
        target_path = team_dir / task["tier"] / f"{task['op_name']}.py"
        target_path.parent.mkdir(parents=True, exist_ok=True)
        source = source_path.read_text(encoding="utf-8")
        target_path.write_text(convert_model_to_model_new(source), encoding="utf-8")
        created += 1

    print(f"Wrote {created} baseline submission files to {team_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
