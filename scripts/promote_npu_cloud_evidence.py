from __future__ import annotations

import argparse
import sys
from glob import glob
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from runtime.cloud_evidence_promotion import promote_cloud_evidence


def newest_import_report() -> Path:
    matches = [
        Path(path)
        for path in glob(str(ROOT / "outputs" / "imported_cloud_evidence" / "*" / "IMPORT_REPORT.json"))
    ]
    if not matches:
        raise FileNotFoundError("No IMPORT_REPORT.json found under outputs/imported_cloud_evidence.")
    return max(matches, key=lambda path: path.stat().st_mtime)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Dry-run or apply promotion from verified imported NPU cloud evidence into formal metric paths."
    )
    parser.add_argument(
        "--import-report",
        type=Path,
        default=None,
        help="Path to IMPORT_REPORT.json. Defaults to newest outputs/imported_cloud_evidence/*/IMPORT_REPORT.json.",
    )
    parser.add_argument("--target-root", type=Path, default=ROOT)
    parser.add_argument("--apply", action="store_true", help="Apply file copies. Default is dry-run only.")
    parser.add_argument(
        "--allow-weak-evidence",
        action="store_true",
        help="Allow weak evidence promotion for demo paths only; official_metric_allowed remains false.",
    )
    parser.add_argument("--overwrite", action="store_true", help="Allow applying over existing files.")
    parser.add_argument(
        "--manifest-output",
        type=Path,
        default=ROOT / "outputs" / "reports" / "cloud_evidence_promotion.json",
    )
    parser.add_argument(
        "--report-output",
        type=Path,
        default=ROOT / "outputs" / "reports" / "cloud_evidence_promotion.md",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    import_report = args.import_report or newest_import_report()
    payload = promote_cloud_evidence(
        import_report_path=import_report,
        target_root=args.target_root,
        dry_run=not args.apply,
        allow_weak_evidence=args.allow_weak_evidence,
        overwrite=args.overwrite,
        manifest_output=args.manifest_output,
        report_output=args.report_output,
    )
    print(f"status={payload['status']}")
    print(f"dry_run={payload['dry_run']}")
    print(f"official_metric_allowed={payload['official_metric_allowed']}")
    print(f"evidence_level={payload['evidence_level']}")
    print(f"planned_file_count={payload['planned_file_count']}")
    print(f"copied_file_count={payload['copied_file_count']}")
    print(f"ignored_file_count={payload['ignored_file_count']}")
    print(f"unsafe_file_count={payload['unsafe_file_count']}")
    print(f"manifest={payload.get('promotion_manifest_path')}")
    print(f"report={payload.get('promotion_report_path')}")
    safe_statuses = {"dry_run_ready", "promoted", "dry_run_weak_evidence", "promoted_weak_evidence_demo", "refused_weak_evidence"}
    return 0 if payload["status"] in safe_statuses else 1


if __name__ == "__main__":
    raise SystemExit(main())
