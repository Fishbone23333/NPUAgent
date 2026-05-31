from __future__ import annotations

import json
import shlex
import subprocess
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class CloudFlowStep:
    name: str
    command: str
    description: str
    required: bool = True
    always_run: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def default_official_flow_steps(*, include_optional_llm: bool = False, include_repaired: bool = True) -> list[CloudFlowStep]:
    steps = [
        CloudFlowStep(
            name="check_npu_environment",
            command="python scripts/check_npu_environment.py --require-npu",
            description="Record and gate the real Ascend NPU runtime before any official runner execution.",
        ),
        CloudFlowStep(
            name="audit_p0_readiness",
            command="python scripts/audit_p0_readiness.py",
            description="Verify P0 candidate group directories and tar.gz packages before spending cloud time.",
        ),
        CloudFlowStep(
            name="base_group_smoke",
            command="python scripts/run_candidate_group_benchmark_iteration.py --team-prefix rag_agent --require-npu --dry-run-smoke",
            description="Run a minimal smoke test for rag_agent_cand1..4 on the official runner path.",
        ),
    ]
    if include_optional_llm:
        steps.append(
            CloudFlowStep(
                name="check_real_llm_backend",
                command="python scripts/check_llm_backend.py --smoke-test",
                description="Verify the configured model API before generating real LLM candidate evidence.",
                required=False,
            )
        )
        steps.append(
            CloudFlowStep(
                name="generate_real_llm_metadata",
                command="python scripts/generate_llm_candidate_metadata.py --backend openai-compatible --case t1_gelu --candidate-count 1",
                description="Generate one real LLM candidate metadata record after model API environment variables are set.",
                required=False,
            )
        )
    steps.extend(
        [
            CloudFlowStep(
                name="base_group_official",
                command="python scripts/run_candidate_group_benchmark_iteration.py --team-prefix rag_agent --require-npu",
                description="Run the base four-candidate group and produce task-level Pass@4/fast_p evidence.",
            ),
            CloudFlowStep(
                name="process_base_cloud_return",
                command="python scripts/process_npu_cloud_return.py --team-prefix rag_agent --min-task-count 6",
                description="Import base runner JSON, verify evidence strength, export failures, and refresh status.",
            ),
            CloudFlowStep(
                name="generate_repairs",
                command=(
                    "python scripts/generate_candidate_group_repairs.py "
                    "--failure-library data/failure_cases/index.json "
                    "--base-team-prefix rag_agent "
                    "--target-team-prefix rag_agent_repaired_group "
                    "--package --validate --overwrite"
                ),
                description="Regenerate repaired candidate groups from the real failure library.",
            ),
        ]
    )
    if include_repaired:
        steps.extend(
            [
                CloudFlowStep(
                    name="repaired_group_smoke",
                    command="python scripts/run_candidate_group_benchmark_iteration.py --team-prefix rag_agent_repaired_group --require-npu --dry-run-smoke",
                    description="Smoke test repaired candidates before a full repaired-group benchmark.",
                ),
                CloudFlowStep(
                    name="repaired_group_official",
                    command="python scripts/run_candidate_group_benchmark_iteration.py --team-prefix rag_agent_repaired_group --require-npu",
                    description="Run repaired group official iteration for before/after comparison.",
                ),
                CloudFlowStep(
                    name="process_repaired_cloud_return",
                    command=(
                        "python scripts/process_npu_cloud_return.py "
                        "--team-prefix rag_agent_repaired_group "
                        "--min-task-count 6 "
                        "--failure-json-dir data/failure_cases_repaired "
                        "--failure-docs-dir docs/failure_cases_repaired "
                        "--failure-library-output data/failure_cases/repaired_index.json "
                        "--failure-report-output docs/failure_cases/repaired_index.md "
                        "--return-json-output outputs/reports/npu_cloud_return_processing_repaired.json "
                        "--return-report-output outputs/reports/npu_cloud_return_processing_repaired.md"
                    ),
                    description=(
                        "Import repaired runner JSON and refresh verification/status with repaired evidence while "
                        "preserving base-group real failure cases for the skill library."
                    ),
                ),
            ]
        )
    steps.append(
        CloudFlowStep(
            name="audit_development_plan",
            command="python scripts/audit_development_plan.py",
            description="Re-open development audit and list any remaining final gates.",
        )
    )
    steps.append(
        CloudFlowStep(
            name="build_cloud_evidence_bundle",
            command="python scripts/build_npu_cloud_evidence_bundle.py --overwrite",
            description="Package runner JSON, reports, logs, failure cases and repaired submissions for return to the local workspace.",
            required=False,
            always_run=True,
        )
    )
    return steps


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def run_step(*, root: Path, step: CloudFlowStep, log_dir: Path, index: int) -> dict[str, Any]:
    started_at = utc_now()
    safe_name = f"{index:02d}_{step.name}"
    stdout_path = log_dir / f"{safe_name}.stdout.log"
    stderr_path = log_dir / f"{safe_name}.stderr.log"
    args = shlex.split(step.command)
    completed = subprocess.run(args, cwd=root, capture_output=True, text=True)
    stdout_path.parent.mkdir(parents=True, exist_ok=True)
    stdout_path.write_text(completed.stdout, encoding="utf-8")
    stderr_path.write_text(completed.stderr, encoding="utf-8")
    return {
        **step.to_dict(),
        "index": index,
        "status": "complete" if completed.returncode == 0 else "failed",
        "returncode": completed.returncode,
        "started_at_utc": started_at,
        "ended_at_utc": utc_now(),
        "stdout_path": str(stdout_path),
        "stderr_path": str(stderr_path),
    }


def build_plan_result(step: CloudFlowStep, *, index: int) -> dict[str, Any]:
    return {
        **step.to_dict(),
        "index": index,
        "status": "planned",
        "returncode": None,
        "stdout_path": None,
        "stderr_path": None,
    }


def build_skipped_result(step: CloudFlowStep, *, index: int, reason: str) -> dict[str, Any]:
    return {
        **step.to_dict(),
        "index": index,
        "status": "skipped",
        "returncode": None,
        "stdout_path": None,
        "stderr_path": None,
        "skip_reason": reason,
    }


def run_cloud_official_flow(
    *,
    root: Path,
    steps: list[CloudFlowStep] | None = None,
    execute: bool = False,
    stop_on_failure: bool = True,
    log_dir: Path | None = None,
) -> dict[str, Any]:
    root = root.resolve()
    active_steps = steps or default_official_flow_steps()
    active_log_dir = (log_dir or root / "outputs" / "cloud_flow_logs").resolve()
    results: list[dict[str, Any]] = []
    stopped_after: str | None = None
    stop_reason: str | None = None

    for index, step in enumerate(active_steps, start=1):
        if not execute:
            results.append(build_plan_result(step, index=index))
            continue
        if stopped_after and stop_on_failure and not step.always_run:
            results.append(
                build_skipped_result(
                    step,
                    index=index,
                    reason=f"Stopped after required failure: {stopped_after}",
                )
            )
            continue
        result = run_step(root=root, step=step, log_dir=active_log_dir, index=index)
        results.append(result)
        if step.required and result["returncode"] != 0 and stop_on_failure and not stopped_after:
            stopped_after = step.name
            stop_reason = f"Required step failed with returncode {result['returncode']}"

    failed_required = [
        item
        for item in results
        if item.get("required") is True and item.get("status") == "failed"
    ]
    status = "planned" if not execute else ("complete" if not failed_required else "failed")
    return {
        "status": status,
        "execute": execute,
        "stop_on_failure": stop_on_failure,
        "stopped_after": stopped_after,
        "stop_reason": stop_reason,
        "created_at_utc": utc_now(),
        "root": str(root),
        "log_dir": str(active_log_dir),
        "step_count": len(active_steps),
        "executed_step_count": sum(1 for item in results if item.get("status") not in {"planned", "skipped"}),
        "failed_required_count": len(failed_required),
        "steps": results,
        "npu_score_boundary": (
            "This flow only produces competition evidence when executed on a real Ascend NPU and the verification "
            "report accepts the runner JSON. A plan-only or failed local run is not a score."
        ),
    }


def render_cloud_flow_report(payload: dict[str, Any]) -> str:
    lines = [
        "# NPU Cloud Official Flow",
        "",
        f"- status: `{payload.get('status')}`",
        f"- execute: `{payload.get('execute')}`",
        f"- step_count: {payload.get('step_count')}",
        f"- executed_step_count: {payload.get('executed_step_count')}",
        f"- failed_required_count: {payload.get('failed_required_count')}",
        f"- stopped_after: `{payload.get('stopped_after')}`",
        f"- stop_reason: `{payload.get('stop_reason')}`",
        f"- log_dir: `{payload.get('log_dir')}`",
        "",
        "> Plan-only output is a reproducibility aid, not competition evidence.",
        "",
        "## Steps",
        "",
        "| # | name | required | status | returncode | command | logs |",
        "| ---: | --- | --- | --- | ---: | --- | --- |",
    ]
    for item in payload.get("steps", []):
        stdout_path = item.get("stdout_path")
        stderr_path = item.get("stderr_path")
        logs = ""
        if stdout_path or stderr_path:
            logs = f"`{stdout_path}` / `{stderr_path}`"
        command = str(item.get("command", "")).replace("|", "\\|")
        lines.append(
            "| "
            f"{item.get('index')} | "
            f"`{item.get('name')}` | "
            f"{item.get('required')} | "
            f"`{item.get('status')}` | "
            f"{item.get('returncode')} | "
            f"`{command}` | "
            f"{logs} |"
        )
    lines.extend(["", f"> {payload.get('npu_score_boundary')}", ""])
    return "\n".join(lines)


def should_generate_failure_diagnostics(payload: dict[str, Any]) -> bool:
    return bool(payload.get("execute")) and payload.get("status") == "failed" and int(payload.get("failed_required_count", 0) or 0) > 0
