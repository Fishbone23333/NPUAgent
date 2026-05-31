from __future__ import annotations

import argparse
import json
import tarfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Package a submission directory as tar.gz.")
    parser.add_argument("--team", default="baseline_copy")
    parser.add_argument("--submissions-dir", type=Path, default=ROOT / "outputs" / "submissions")
    parser.add_argument("--output", type=Path, default=ROOT / "outputs" / "submissions" / "baseline_copy.tar.gz")
    return parser.parse_args()


def ensure_meta(team_dir: Path, team_name: str) -> None:
    meta_path = team_dir / "meta.json"
    if meta_path.exists():
        return
    meta = {
        "team_name": team_name,
        "description": "Auto-generated baseline copy submission for runner wiring validation.",
    }
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")


def package_submission(team_dir: Path, output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(output, "w:gz") as archive:
        archive.add(team_dir, arcname=team_dir.name)


def main() -> int:
    args = parse_args()
    team_dir = args.submissions_dir / args.team
    if not team_dir.exists():
        raise FileNotFoundError(f"Submission team directory not found: {team_dir}")

    ensure_meta(team_dir, args.team)
    package_submission(team_dir, args.output)
    print(f"Wrote submission package: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

