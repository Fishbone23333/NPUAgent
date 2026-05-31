from __future__ import annotations

import json
from pathlib import Path
from typing import Any


PATTERN_HINTS: list[tuple[str, str, str]] = [
    ("torch_npu", "missing_torch_npu", "Install or activate the Ascend torch_npu environment before running the official runner."),
    ("No module named 'torch'", "missing_torch", "Install/activate the PyTorch environment expected by the official Benchmark runner."),
    ("No module named 'mindspore'", "missing_mindspore", "Install/activate MindSpore and AKG dependencies on the cloud host."),
    ("NPU is required", "missing_npu", "Confirm this command is running on the Ascend NPU cloud host, not a CPU login/build node."),
    ("not available", "runtime_not_available", "Check CANN, driver, torch_npu and device visibility in the environment report."),
    ("validate_submission", "submission_validation", "Inspect candidate package structure and rerun the static validator for the failed team."),
    ("wrong_result", "wrong_result", "Promote this into a failure case and regenerate repaired candidate groups."),
    ("timeout", "timeout", "Reduce smoke/full benchmark scope first, then inspect the slow candidate or environment load."),
]


def load_json_if_exists(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    with path.open("r", encoding="utf-8-sig") as handle:
        return json.load(handle)


def read_tail(path: Path | None, *, max_chars: int = 4000) -> str:
    if path is None or not path.exists():
        return ""
    text = path.read_text(encoding="utf-8", errors="replace")
    return text[-max_chars:]


def classify_failure(text: str) -> list[dict[str, str]]:
    lowered = text.lower()
    hints: list[dict[str, str]] = []
    seen: set[str] = set()
    for pattern, category, action in PATTERN_HINTS:
        if pattern.lower() in lowered and category not in seen:
            seen.add(category)
            hints.append({"category": category, "matched": pattern, "suggested_action": action})
    if not hints and text.strip():
        hints.append(
            {
                "category": "unclassified",
                "matched": "log_present",
                "suggested_action": "Open the stdout/stderr tails in this report and inspect the first traceback or runner error.",
            }
        )
    return hints


def build_step_diagnostic(step: dict[str, Any], *, root: Path, max_chars: int) -> dict[str, Any]:
    stdout_path = Path(str(step.get("stdout_path"))) if step.get("stdout_path") else None
    stderr_path = Path(str(step.get("stderr_path"))) if step.get("stderr_path") else None
    if stdout_path and not stdout_path.is_absolute():
        stdout_path = root / stdout_path
    if stderr_path and not stderr_path.is_absolute():
        stderr_path = root / stderr_path
    stdout_tail = read_tail(stdout_path, max_chars=max_chars)
    stderr_tail = read_tail(stderr_path, max_chars=max_chars)
    combined = "\n".join([stdout_tail, stderr_tail])
    return {
        "name": step.get("name"),
        "index": step.get("index"),
        "required": step.get("required"),
        "status": step.get("status"),
        "returncode": step.get("returncode"),
        "command": step.get("command"),
        "stdout_path": str(stdout_path) if stdout_path else None,
        "stderr_path": str(stderr_path) if stderr_path else None,
        "stdout_tail": stdout_tail,
        "stderr_tail": stderr_tail,
        "hints": classify_failure(combined),
    }


def diagnose_cloud_flow(
    *,
    root: Path,
    flow_report: Path,
    max_chars: int = 4000,
) -> dict[str, Any]:
    root = root.resolve()
    flow = load_json_if_exists(flow_report) or {}
    steps = flow.get("steps", [])
    failed_steps = [step for step in steps if step.get("status") == "failed"]
    failed_required = [step for step in failed_steps if step.get("required") is True]
    skipped_steps = [step for step in steps if step.get("status") == "skipped"]
    first_failed = failed_required[0] if failed_required else (failed_steps[0] if failed_steps else None)
    first_failed_diag = (
        build_step_diagnostic(first_failed, root=root, max_chars=max_chars)
        if first_failed
        else None
    )
    failed_step_diagnostics = [
        build_step_diagnostic(step, root=root, max_chars=max_chars)
        for step in failed_steps
    ]
    next_actions = build_next_actions(flow, first_failed_diag)
    status = "no_flow_report" if not flow else ("action_required" if failed_steps else "no_failed_steps")
    return {
        "status": status,
        "flow_report": str(flow_report),
        "flow_status": flow.get("status"),
        "execute": flow.get("execute"),
        "stopped_after": flow.get("stopped_after"),
        "stop_reason": flow.get("stop_reason"),
        "step_count": flow.get("step_count"),
        "executed_step_count": flow.get("executed_step_count"),
        "failed_required_count": len(failed_required),
        "failed_step_count": len(failed_steps),
        "skipped_step_count": len(skipped_steps),
        "first_failed_step": first_failed_diag,
        "failed_steps": failed_step_diagnostics,
        "skipped_steps": [
            {
                "name": step.get("name"),
                "index": step.get("index"),
                "skip_reason": step.get("skip_reason"),
            }
            for step in skipped_steps
        ],
        "next_actions": next_actions,
        "npu_score_boundary": (
            "Diagnostics summarize cloud-flow logs only. They do not make local or weak evidence valid for competition metrics."
        ),
    }


def build_next_actions(flow: dict[str, Any], first_failed_diag: dict[str, Any] | None) -> list[str]:
    if not flow:
        return [
            "Run `python scripts/run_npu_cloud_official_flow.py --plan-only` or `--execute` before diagnosing.",
        ]
    if not first_failed_diag:
        return [
            "No failed step was detected. If this was a real NPU run, build and return `outputs/cloud_return/npu_cloud_evidence_bundle.tar.gz`.",
        ]
    actions = [hint["suggested_action"] for hint in first_failed_diag.get("hints", [])]
    actions.extend(
        [
            "Return `outputs/cloud_flow_logs/`, `outputs/reports/npu_environment.*`, and any runner JSON if you need local triage.",
            "After fixing the issue, rerun `python scripts/run_npu_cloud_official_flow.py --execute` on the real NPU host.",
        ]
    )
    return actions


def render_cloud_flow_diagnostics(payload: dict[str, Any]) -> str:
    lines = [
        "# NPU Cloud Flow Diagnostics",
        "",
        f"- status: `{payload.get('status')}`",
        f"- flow_status: `{payload.get('flow_status')}`",
        f"- execute: `{payload.get('execute')}`",
        f"- failed_required_count: {payload.get('failed_required_count')}",
        f"- failed_step_count: {payload.get('failed_step_count')}",
        f"- skipped_step_count: {payload.get('skipped_step_count')}",
        f"- stopped_after: `{payload.get('stopped_after')}`",
        f"- stop_reason: `{payload.get('stop_reason')}`",
        "",
        "> This is a triage report, not competition evidence.",
        "",
    ]
    first = payload.get("first_failed_step")
    if first:
        lines.extend(
            [
                "## First Failed Step",
                "",
                f"- name: `{first.get('name')}`",
                f"- index: {first.get('index')}",
                f"- required: `{first.get('required')}`",
                f"- returncode: {first.get('returncode')}",
                f"- command: `{first.get('command')}`",
                f"- stdout: `{first.get('stdout_path')}`",
                f"- stderr: `{first.get('stderr_path')}`",
                "",
                "### Hints",
                "",
            ]
        )
        hints = first.get("hints", [])
        if hints:
            for hint in hints:
                lines.append(f"- `{hint.get('category')}` matched `{hint.get('matched')}`: {hint.get('suggested_action')}")
        else:
            lines.append("- none")
        lines.extend(["", "### Stdout Tail", "", "```text", first.get("stdout_tail") or "", "```", "", "### Stderr Tail", "", "```text", first.get("stderr_tail") or "", "```", ""])
    else:
        lines.extend(["## First Failed Step", "", "- none", ""])

    lines.extend(["## Skipped Steps", ""])
    skipped = payload.get("skipped_steps", [])
    if skipped:
        for step in skipped:
            lines.append(f"- `{step.get('name')}`: {step.get('skip_reason')}")
    else:
        lines.append("- none")

    lines.extend(["", "## Next Actions", ""])
    for action in payload.get("next_actions", []):
        lines.append(f"- {action}")
    lines.extend(["", f"> {payload.get('npu_score_boundary')}", ""])
    return "\n".join(lines)
