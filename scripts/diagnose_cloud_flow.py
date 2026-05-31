from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from runtime.cloud_flow_diagnostics import diagnose_cloud_flow, render_cloud_flow_diagnostics


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Diagnose a failed NPU cloud official flow from saved logs.")
    parser.add_argument(
        "--flow-report",
        type=Path,
        default=ROOT / "outputs" / "reports" / "npu_cloud_official_flow.json",
    )
    parser.add_argument(
        "--json-output",
        type=Path,
        default=ROOT / "outputs" / "reports" / "npu_cloud_flow_diagnostics.json",
    )
    parser.add_argument(
        "--report-output",
        type=Path,
        default=ROOT / "outputs" / "reports" / "npu_cloud_flow_diagnostics.md",
    )
    parser.add_argument("--max-chars", type=int, default=4000)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    payload = diagnose_cloud_flow(
        root=ROOT,
        flow_report=args.flow_report,
        max_chars=args.max_chars,
    )
    args.json_output.parent.mkdir(parents=True, exist_ok=True)
    args.report_output.parent.mkdir(parents=True, exist_ok=True)
    args.json_output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    args.report_output.write_text(render_cloud_flow_diagnostics(payload), encoding="utf-8")
    print(f"status={payload['status']}")
    print(f"flow_status={payload['flow_status']}")
    print(f"failed_required={payload['failed_required_count']}")
    print(f"failed_steps={payload['failed_step_count']}")
    print(f"json={args.json_output}")
    print(f"report={args.report_output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
