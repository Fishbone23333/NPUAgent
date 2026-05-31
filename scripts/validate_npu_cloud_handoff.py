from __future__ import annotations

import argparse
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from runtime.cloud_handoff import validate_cloud_handoff


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate an NPU cloud handoff tarball before upload.")
    parser.add_argument(
        "archive",
        nargs="?",
        type=Path,
        default=ROOT / "outputs" / "cloud_handoff" / "npu_cloud_handoff.tar.gz",
    )
    parser.add_argument("--bundle-name", default="npu_cloud_handoff")
    parser.add_argument(
        "--json-output",
        type=Path,
        default=ROOT / "outputs" / "reports" / "npu_cloud_handoff_validation.json",
    )
    parser.add_argument(
        "--report-output",
        type=Path,
        default=ROOT / "outputs" / "reports" / "npu_cloud_handoff_validation.md",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    payload = validate_cloud_handoff(
        archive_path=args.archive,
        bundle_name=args.bundle_name,
        json_output=args.json_output,
        report_output=args.report_output,
    )
    print(f"status={payload['status']}")
    print(f"archive_sha256={payload['archive_sha256']}")
    print(f"member_count={payload['member_count']}")
    print(f"checked_file_count={payload['file_verification']['checked_file_count']}")
    print(f"missing_required={len(payload['missing_required_members'])}")
    print(f"forbidden_present={len(payload['forbidden_members_present'])}")
    print(f"json={args.json_output}")
    print(f"report={args.report_output}")
    return 0 if payload["status"] == "valid" else 1


if __name__ == "__main__":
    raise SystemExit(main())
