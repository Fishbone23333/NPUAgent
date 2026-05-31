from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from runtime.env_probe import probe_runtime_environment, render_environment_report


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Probe Python, torch_npu and Ascend NPU runtime readiness.")
    parser.add_argument("--json-output", type=Path, default=ROOT / "outputs" / "reports" / "npu_environment.json")
    parser.add_argument("--report-output", type=Path, default=ROOT / "outputs" / "reports" / "npu_environment.md")
    parser.add_argument("--require-npu", action="store_true", help="Return non-zero when NPU runner readiness is false.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    payload = probe_runtime_environment()
    args.json_output.parent.mkdir(parents=True, exist_ok=True)
    args.report_output.parent.mkdir(parents=True, exist_ok=True)
    args.json_output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    args.report_output.write_text(render_environment_report(payload), encoding="utf-8")

    print(f"Wrote environment JSON: {args.json_output}")
    print(f"Wrote environment report: {args.report_output}")
    print(f"ready_for_official_runner={payload['ready_for_official_runner']}")
    if args.require_npu and not payload["ready_for_official_runner"]:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
