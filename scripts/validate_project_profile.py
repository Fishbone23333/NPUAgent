from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from reporter.project_profile import render_project_profile_validation, validate_project_profile


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate private project profile fields before generating the resource application package."
    )
    parser.add_argument("--profile", type=Path, default=ROOT / "data" / "project_profile.json")
    parser.add_argument(
        "--json-output",
        type=Path,
        default=ROOT / "outputs" / "reports" / "project_profile_validation.json",
    )
    parser.add_argument(
        "--report-output",
        type=Path,
        default=ROOT / "outputs" / "reports" / "project_profile_validation.md",
    )
    parser.add_argument("--strict", action="store_true", help="Return non-zero unless the profile is ready.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    payload = validate_project_profile(path=args.profile)

    args.json_output.parent.mkdir(parents=True, exist_ok=True)
    args.report_output.parent.mkdir(parents=True, exist_ok=True)
    args.json_output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    args.report_output.write_text(render_project_profile_validation(payload), encoding="utf-8")

    print(f"status={payload['status']}")
    print(f"profile_exists={payload['profile_exists']}")
    print(f"ready_to_generate_application={payload['ready_to_generate_application']}")
    print(f"raw_values_included={payload['raw_values_included']}")
    print(f"json={args.json_output}")
    print(f"report={args.report_output}")
    if args.strict and not payload["ready_to_generate_application"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
