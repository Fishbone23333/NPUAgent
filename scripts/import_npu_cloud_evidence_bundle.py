from __future__ import annotations

import argparse
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from runtime.cloud_evidence_bundle import import_cloud_evidence_bundle


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Safely import and verify an NPU cloud evidence return bundle.")
    parser.add_argument("archive", type=Path, help="Path to npu_cloud_evidence_bundle.tar.gz")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "outputs" / "imported_cloud_evidence")
    parser.add_argument("--overwrite", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    payload = import_cloud_evidence_bundle(
        archive_path=args.archive,
        output_dir=args.output_dir,
        overwrite=args.overwrite,
    )
    print(f"status={payload['status']}")
    print(f"archive_sha256={payload['archive_sha256']}")
    print(f"import_dir={payload['import_dir']}")
    print(f"bundle_dir={payload['bundle_dir']}")
    print(f"checked_file_count={payload['file_verification']['checked_file_count']}")
    print(f"verification_passed={payload['file_verification']['passed']}")
    print(f"report={payload['import_report']}")
    return 0 if payload["status"] == "verified" else 1


if __name__ == "__main__":
    raise SystemExit(main())

