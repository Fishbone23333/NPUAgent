from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from reporter.submission_package import (  # noqa: E402
    build_submission_package_audit,
    render_submission_package_markdown,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Audit semifinal/final replay deliverables against competition submission requirements."
    )
    parser.add_argument("--json-output", type=Path, default=ROOT / "outputs" / "reports" / "submission_package_audit.json")
    parser.add_argument("--report-output", type=Path, default=ROOT / "outputs" / "reports" / "submission_package_audit.md")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    payload = build_submission_package_audit(root=ROOT)
    args.json_output.parent.mkdir(parents=True, exist_ok=True)
    args.report_output.parent.mkdir(parents=True, exist_ok=True)
    args.json_output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    args.report_output.write_text(render_submission_package_markdown(payload), encoding="utf-8")

    summary = payload["summary"]
    print(f"status={payload['status']}")
    print(f"replay_package_ready={summary['replay_package_ready']}")
    print(f"final_submission_ready={summary['final_submission_ready']}")
    print(f"replay_blocker_count={summary['replay_blocker_count']}")
    print(f"final_blocker_count={summary['final_blocker_count']}")
    print(f"json={args.json_output}")
    print(f"report={args.report_output}")
    return 0 if summary["replay_package_ready"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
