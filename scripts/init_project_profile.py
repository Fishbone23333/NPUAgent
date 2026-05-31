from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from reporter.project_profile import (  # noqa: E402
    PROFILE_ENV_VARS,
    build_profile_from_env,
    load_profile,
    render_project_profile_validation,
    validate_project_profile,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Create the private data/project_profile.json from the example template and optional NPUAGENT_* "
            "environment variables, then generate a redacted validation report."
        )
    )
    parser.add_argument("--example", type=Path, default=ROOT / "data" / "project_profile.example.json")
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
    parser.add_argument("--overwrite", action="store_true", help="Overwrite an existing private profile file.")
    parser.add_argument("--strict", action="store_true", help="Return non-zero unless all required fields are valid.")
    return parser.parse_args()


def load_example(path: Path) -> dict[str, object]:
    if not path.exists():
        raise FileNotFoundError(f"Missing profile example: {path}")
    with path.open("r", encoding="utf-8-sig") as handle:
        payload = json.load(handle)
    if not isinstance(payload, dict):
        raise ValueError(f"Profile example must be a JSON object: {path}")
    return payload


def main() -> int:
    args = parse_args()
    if args.profile.exists() and not args.overwrite:
        print(
            f"Refusing to overwrite existing private profile: {args.profile}. "
            "Pass --overwrite after confirming it is safe.",
            file=sys.stderr,
        )
        return 2

    base_profile = load_example(args.example)
    profile, applied_fields = build_profile_from_env(base_profile=base_profile, env=dict(os.environ))
    args.profile.parent.mkdir(parents=True, exist_ok=True)
    args.profile.write_text(json.dumps(profile, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    validation = validate_project_profile(path=args.profile)
    validation["init_profile"] = {
        "profile_path": str(args.profile),
        "example_path": str(args.example),
        "applied_env_field_count": len(applied_fields),
        "applied_env_fields": applied_fields,
        "available_env_vars": PROFILE_ENV_VARS,
        "raw_values_included": False,
    }
    args.json_output.parent.mkdir(parents=True, exist_ok=True)
    args.report_output.parent.mkdir(parents=True, exist_ok=True)
    args.json_output.write_text(json.dumps(validation, ensure_ascii=False, indent=2), encoding="utf-8")
    args.report_output.write_text(render_project_profile_validation(validation), encoding="utf-8")

    print(f"profile={args.profile}")
    print(f"status={validation['status']}")
    print(f"ready_to_generate_application={validation['ready_to_generate_application']}")
    print(f"applied_env_field_count={len(applied_fields)}")
    print(f"raw_values_included={validation['raw_values_included']}")
    print(f"json={args.json_output}")
    print(f"report={args.report_output}")
    if args.strict and not validation["ready_to_generate_application"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
