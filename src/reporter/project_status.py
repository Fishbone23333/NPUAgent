from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

from benchmark.manifest import summarize_manifest
from validator.metrics import summarize_candidate_results


def load_json_if_exists(path: str | Path | None) -> dict[str, Any] | None:
    if path is None:
        return None
    json_path = Path(path)
    if not json_path.exists():
        return None
    with json_path.open("r", encoding="utf-8-sig") as handle:
        return json.load(handle)


def flatten_candidate_results(payload: dict[str, Any] | None) -> list[dict[str, Any]]:
    if not payload:
        return []
    if isinstance(payload.get("candidate_results"), list):
        return list(payload["candidate_results"])
    if isinstance(payload.get("results"), list):
        return list(payload["results"])
    task_results = payload.get("task_results")
    if isinstance(task_results, list):
        candidates: list[dict[str, Any]] = []
        for task in task_results:
            candidates.extend(task.get("results", []))
        return candidates
    return []


def summarize_candidate_payload(payload: dict[str, Any] | None) -> dict[str, Any]:
    candidates = flatten_candidate_results(payload)
    summary = summarize_candidate_results(candidates)
    candidate_count = len(candidates)
    compile_success_count = sum(1 for item in candidates if item.get("compile_success"))
    runtime_success_count = sum(1 for item in candidates if item.get("runtime_success"))
    correct_count = sum(1 for item in candidates if item.get("correct_i") is True)
    failure_counts = Counter(
        item.get("error_type") or item.get("failure_type") or "unknown_failure"
        for item in candidates
        if item.get("correct_i") is not True
    )
    return {
        **summary,
        "compile_success_rate": compile_success_count / candidate_count if candidate_count else 0.0,
        "runtime_success_rate": runtime_success_count / candidate_count if candidate_count else 0.0,
        "correct_count": correct_count,
        "failure_type_counts": dict(sorted(failure_counts.items())),
    }


def summarize_assets(asset_index: dict[str, Any] | None) -> dict[str, Any]:
    if not asset_index:
        return {"document_count": 0, "counts_by_type": {}, "sample_results": []}
    counts = Counter(item.get("asset_type", "unknown") for item in asset_index.get("documents", []))
    return {
        "document_count": asset_index.get("document_count", len(asset_index.get("documents", []))),
        "counts_by_type": dict(sorted(counts.items())),
        "sample_results": asset_index.get("sample_results", []),
    }


def summarize_submissions(submissions_dir: str | Path) -> dict[str, Any]:
    root = Path(submissions_dir)
    if not root.exists():
        return {"team_dirs": [], "packages": []}

    team_dirs: list[dict[str, Any]] = []
    for path in sorted(item for item in root.iterdir() if item.is_dir()):
        py_files = sorted(path.rglob("*.py"))
        meta = load_json_if_exists(path / "meta.json") or {}
        team_dirs.append(
            {
                "name": path.name,
                "case_files": len(py_files),
                "meta": meta,
            }
        )

    packages = [
        {
            "name": path.name,
            "size_bytes": path.stat().st_size,
        }
        for path in sorted(root.glob("*.tar.gz"))
    ]
    return {"team_dirs": team_dirs, "packages": packages}


def is_npu_runner_payload(payload: dict[str, Any] | None) -> bool:
    if not payload:
        return False
    device = str(payload.get("device") or "").lower()
    device_claims_npu = any(token in device for token in ("npu", "ascend", "910", "310"))
    explicit_evidence = bool(payload.get("npu_verified") or payload.get("accepted_for_competition_metrics"))
    return device_claims_npu and explicit_evidence


def build_project_status(
    *,
    manifest: dict[str, Any],
    dry_run_metrics: dict[str, Any] | None,
    runner_metrics: dict[str, Any] | None,
    fix_plan: dict[str, Any] | None,
    asset_index: dict[str, Any] | None,
    submissions_dir: str | Path,
    candidate_group_metrics: dict[str, Any] | None = None,
) -> dict[str, Any]:
    candidate_group = summarize_candidate_group_metrics(candidate_group_metrics)
    npu_verified = is_npu_runner_payload(runner_metrics) or bool(candidate_group.get("npu_verified"))
    return {
        "manifest": summarize_manifest(manifest),
        "dry_run": summarize_candidate_payload(dry_run_metrics),
        "runner": summarize_candidate_payload(runner_metrics),
        "runner_device": runner_metrics.get("device") if runner_metrics else None,
        "npu_verified": npu_verified,
        "candidate_group": candidate_group,
        "fix_plan": {
            "failed_count": (fix_plan or {}).get("failed_count", 0),
            "error_type_counts": (fix_plan or {}).get("error_type_counts", {}),
            "suggestion_count": len((fix_plan or {}).get("suggestions", [])),
        },
        "assets": summarize_assets(asset_index),
        "submissions": summarize_submissions(submissions_dir),
    }


def summarize_candidate_group_metrics(payload: dict[str, Any] | None) -> dict[str, Any]:
    if not payload:
        return {
            "available": False,
            "team_prefix": None,
            "task_count": 0,
            "candidate_count": 0,
            "task_pass_at_1": 0.0,
            "task_pass_at_4": 0.0,
            "task_fast_1_0": 0.0,
            "task_fast_1_1": 0.0,
            "task_fast_1_2": 0.0,
            "devices": [],
            "npu_verified": False,
        }
    return {
        "available": True,
        "team_prefix": payload.get("team_prefix"),
        "task_count": payload.get("task_count", 0),
        "candidate_count": payload.get("candidate_count", 0),
        "task_pass_at_1": payload.get("task_pass_at_1", 0.0),
        "task_pass_at_4": payload.get("task_pass_at_4", 0.0),
        "task_fast_1_0": payload.get("task_fast_1_0", 0.0),
        "task_fast_1_1": payload.get("task_fast_1_1", 0.0),
        "task_fast_1_2": payload.get("task_fast_1_2", 0.0),
        "devices": payload.get("devices", []),
        "npu_verified": bool(payload.get("npu_verified")),
    }


def format_rate(value: Any) -> str:
    try:
        return f"{float(value):.2f}"
    except (TypeError, ValueError):
        return "0.00"


def render_project_status_report(payload: dict[str, Any]) -> str:
    manifest = payload["manifest"]
    dry_run = payload["dry_run"]
    runner = payload["runner"]
    candidate_group = payload["candidate_group"]
    assets = payload["assets"]
    fix_plan = payload["fix_plan"]
    submissions = payload["submissions"]

    lines = [
        "# NPUAgent 阶段状态报告",
        "",
        "## 结论摘要",
        "",
        f"- Benchmark 任务数：{manifest['task_count']}，状态：`{manifest['status']}`。",
        f"- 本地 dry-run 候选数：{int(dry_run['candidate_count'])}，Pass@4：{format_rate(dry_run['pass_at_4'])}。",
        f"- Runner 导入候选数：{int(runner['candidate_count'])}，Pass@4：{format_rate(runner['pass_at_4'])}。",
        f"- 候选组任务数：{candidate_group['task_count']}，任务级 Pass@4：{format_rate(candidate_group['task_pass_at_4'])}。",
        f"- NPU 真实验证：{'已完成' if payload['npu_verified'] else '未完成'}。",
        f"- 资产索引文档数：{assets['document_count']}，提交包数：{len(submissions['packages'])}。",
        "",
        "> 注意：dry-run 只验证 Agent 工作流、指标计算和报告链路，不能作为比赛真实正确性或性能成绩。",
        "",
        "## Benchmark 覆盖",
        "",
        f"- schema_version: `{manifest['schema_version']}`",
        f"- task_count: {manifest['task_count']}",
        f"- counts_by_type: `{manifest['counts_by_type']}`",
        "",
        "## 本地候选闭环",
        "",
        f"- candidates: {int(dry_run['candidate_count'])}",
        f"- compile_success_rate: {format_rate(dry_run['compile_success_rate'])}",
        f"- runtime_success_rate: {format_rate(dry_run['runtime_success_rate'])}",
        f"- Pass@1: {format_rate(dry_run['pass_at_1'])}",
        f"- Pass@4: {format_rate(dry_run['pass_at_4'])}",
        f"- fast_1.0: {format_rate(dry_run['fast_1_0'])}",
        f"- fast_1.1: {format_rate(dry_run['fast_1_1'])}",
        f"- fast_1.2: {format_rate(dry_run['fast_1_2'])}",
        f"- failure_type_counts: `{dry_run['failure_type_counts']}`",
        "",
        "## Runner 导入状态",
        "",
        f"- device: `{payload.get('runner_device')}`",
        f"- candidates: {int(runner['candidate_count'])}",
        f"- correct_count: {runner['correct_count']}",
        f"- Pass@1: {format_rate(runner['pass_at_1'])}",
        f"- Pass@4: {format_rate(runner['pass_at_4'])}",
        f"- fast_1.0: {format_rate(runner['fast_1_0'])}",
        f"- fast_1.1: {format_rate(runner['fast_1_1'])}",
        f"- fast_1.2: {format_rate(runner['fast_1_2'])}",
        f"- failure_type_counts: `{runner['failure_type_counts']}`",
        "",
    ]

    if not payload["npu_verified"]:
        lines.extend(
            [
                "当前尚未发现真实昇腾 NPU runner 结果。后续必须在 MindSpore/AKG/Ascend 环境运行官方 Benchmark，才能确认 `correct_i`、`latency_ms`、`speedup_i` 和 `fast_p`。",
                "",
            ]
        )

    lines.extend(
        [
            "## 候选组 Pass@4 状态",
            "",
            f"- available: `{candidate_group['available']}`",
            f"- team_prefix: `{candidate_group['team_prefix']}`",
            f"- task_count: {candidate_group['task_count']}",
            f"- candidate_count: {candidate_group['candidate_count']}",
            f"- devices: `{candidate_group['devices']}`",
            f"- npu_verified: `{candidate_group['npu_verified']}`",
            f"- task Pass@1: {format_rate(candidate_group['task_pass_at_1'])}",
            f"- task Pass@4: {format_rate(candidate_group['task_pass_at_4'])}",
            f"- task fast_1.0: {format_rate(candidate_group['task_fast_1_0'])}",
            f"- task fast_1.1: {format_rate(candidate_group['task_fast_1_1'])}",
            f"- task fast_1.2: {format_rate(candidate_group['task_fast_1_2'])}",
            "",
        ]
    )

    lines.extend(
        [
            "## 自动修复状态",
            "",
            f"- failed_count: {fix_plan['failed_count']}",
            f"- suggestion_count: {fix_plan['suggestion_count']}",
            f"- error_type_counts: `{fix_plan['error_type_counts']}`",
            "",
            "## AI 资产状态",
            "",
            f"- document_count: {assets['document_count']}",
            f"- counts_by_type: `{assets['counts_by_type']}`",
            "",
            "## 提交包状态",
            "",
            "| team/package | type | detail |",
            "| --- | --- | --- |",
        ]
    )

    for item in submissions["team_dirs"]:
        lines.append(f"| `{item['name']}` | dir | case_files={item['case_files']} |")
    for item in submissions["packages"]:
        lines.append(f"| `{item['name']}` | tar.gz | size_bytes={item['size_bytes']} |")

    lines.extend(
        [
            "",
            "## 下一步行动",
            "",
            "1. 在昇腾 NPU 云资源上运行 `rag_agent_cand1..4` 候选组，导入真实 runner JSON。",
            "2. 用 `summarize_candidate_group_results.py` 汇总任务级 `Pass@4` 和 `fast_p`。",
            "3. 用 `analyze_failures.py` 分析真实失败样例，扩展 `skills/error_fix/SKILL.md`。",
            "4. 将修复计划重新生成提交包并通过官方静态校验。",
            "5. 将真实正确性、性能指标和典型案例写入复赛技术报告与答辩材料。",
            "",
        ]
    )
    return "\n".join(lines)
