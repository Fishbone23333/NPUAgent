from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from runtime.cloud_flow import (
    default_official_flow_steps,
    render_cloud_flow_report,
    run_cloud_official_flow,
    should_generate_failure_diagnostics,
    write_json,
    write_text,
)
from runtime.cloud_flow_diagnostics import diagnose_cloud_flow, render_cloud_flow_diagnostics  # noqa: E402
from runtime.cloud_evidence_bundle import build_cloud_evidence_bundle  # noqa: E402


def maybe_build_post_flow_evidence_bundle(
    *,
    root: Path,
    execute: bool,
    skip: bool,
    output_dir: Path,
    bundle_name: str,
) -> dict[str, object] | None:
    if not execute or skip:
        return None
    return build_cloud_evidence_bundle(
        source_root=root,
        output_dir=output_dir,
        bundle_name=bundle_name,
        overwrite=True,
        create_tarball=True,
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Plan or execute the official Ascend NPU cloud benchmark flow.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--execute", action="store_true", help="Actually run cloud commands. Use only on the NPU cloud host.")
    mode.add_argument("--plan-only", action="store_true", help="Only write the command plan. This is the default.")
    parser.add_argument("--include-optional-llm", action="store_true")
    parser.add_argument("--skip-repaired", action="store_true")
    parser.add_argument("--continue-on-failure", action="store_true")
    parser.add_argument("--log-dir", type=Path, default=ROOT / "outputs" / "cloud_flow_logs")
    parser.add_argument("--json-output", type=Path, default=ROOT / "outputs" / "reports" / "npu_cloud_official_flow.json")
    parser.add_argument("--report-output", type=Path, default=ROOT / "outputs" / "reports" / "npu_cloud_official_flow.md")
    parser.add_argument("--skip-diagnostics", action="store_true", help="Do not auto-generate diagnostics after a failed execute run.")
    parser.add_argument(
        "--diagnostics-json-output",
        type=Path,
        default=ROOT / "outputs" / "reports" / "npu_cloud_flow_diagnostics.json",
    )
    parser.add_argument(
        "--diagnostics-report-output",
        type=Path,
        default=ROOT / "outputs" / "reports" / "npu_cloud_flow_diagnostics.md",
    )
    parser.add_argument(
        "--skip-post-evidence-bundle",
        action="store_true",
        help="Do not rebuild the cloud evidence bundle after final flow reports are written.",
    )
    parser.add_argument("--post-evidence-output-dir", type=Path, default=ROOT / "outputs" / "cloud_return")
    parser.add_argument("--post-evidence-bundle-name", default="npu_cloud_evidence_bundle")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    execute = bool(args.execute)
    steps = default_official_flow_steps(
        include_optional_llm=args.include_optional_llm,
        include_repaired=not args.skip_repaired,
    )
    payload = run_cloud_official_flow(
        root=ROOT,
        steps=steps,
        execute=execute,
        stop_on_failure=not args.continue_on_failure,
        log_dir=args.log_dir,
    )
    write_json(args.json_output, payload)
    write_text(args.report_output, render_cloud_flow_report(payload))

    diagnostics_payload = None
    if should_generate_failure_diagnostics(payload) and not args.skip_diagnostics:
        diagnostics_payload = diagnose_cloud_flow(root=ROOT, flow_report=args.json_output)
        write_json(args.diagnostics_json_output, diagnostics_payload)
        write_text(args.diagnostics_report_output, render_cloud_flow_diagnostics(diagnostics_payload))

    post_evidence_payload = maybe_build_post_flow_evidence_bundle(
        root=ROOT,
        execute=execute,
        skip=args.skip_post_evidence_bundle,
        output_dir=args.post_evidence_output_dir,
        bundle_name=args.post_evidence_bundle_name,
    )

    print(f"status={payload['status']}")
    print(f"execute={payload['execute']}")
    print(f"steps={payload['step_count']}")
    print(f"executed_steps={payload['executed_step_count']}")
    print(f"failed_required={payload['failed_required_count']}")
    print(f"json={args.json_output}")
    print(f"report={args.report_output}")
    if diagnostics_payload is not None:
        print(f"diagnostics_status={diagnostics_payload['status']}")
        print(f"diagnostics_json={args.diagnostics_json_output}")
        print(f"diagnostics_report={args.diagnostics_report_output}")
    if post_evidence_payload is not None:
        print(f"post_evidence_status={post_evidence_payload['status']}")
        print(f"post_evidence_archive={post_evidence_payload.get('archive_path')}")
        print(f"post_evidence_sha256={post_evidence_payload.get('archive_sha256')}")
    if not execute:
        return 0
    evidence_ok = post_evidence_payload is None or post_evidence_payload.get("status") == "complete"
    return 0 if payload["status"] == "complete" and evidence_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
