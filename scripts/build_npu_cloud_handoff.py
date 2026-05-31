from __future__ import annotations

import argparse
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from runtime.cloud_handoff import build_cloud_handoff


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build a reproducible handoff bundle for Ascend NPU cloud runner validation."
    )
    parser.add_argument("--output-dir", type=Path, default=ROOT / "outputs" / "cloud_handoff")
    parser.add_argument("--bundle-name", default="npu_cloud_handoff")
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--no-archive", action="store_true", help="Only create the unpacked bundle directory.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    payload = build_cloud_handoff(
        source_root=ROOT,
        output_dir=args.output_dir,
        bundle_name=args.bundle_name,
        overwrite=args.overwrite,
        create_tarball=not args.no_archive,
    )

    print(f"status={payload['status']}")
    print(f"bundle_dir={payload['bundle_dir']}")
    print(f"file_count={payload['file_count']}")
    print(f"total_size_bytes={payload['total_size_bytes']}")
    if payload.get("archive_path"):
        print(f"archive={payload['archive_path']}")
        print(f"archive_sha256={payload.get('archive_sha256')}")
    if payload.get("missing"):
        print(f"missing={len(payload['missing'])}")
    return 0 if payload["status"] == "complete" else 1


if __name__ == "__main__":
    raise SystemExit(main())
