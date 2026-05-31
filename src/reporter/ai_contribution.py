from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_json_if_exists(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    with path.open("r", encoding="utf-8-sig") as handle:
        return json.load(handle)


def as_bool(value: Any) -> bool:
    return bool(value)


def local_metric_summary(candidate_group_summary: dict[str, Any] | None) -> dict[str, Any]:
    payload = candidate_group_summary or {}
    return {
        "available": bool(payload),
        "team_prefix": payload.get("team_prefix"),
        "devices": payload.get("devices", []),
        "npu_verified": bool(payload.get("npu_verified")),
        "task_count": payload.get("task_count", 0),
        "candidate_count": payload.get("candidate_count", 0),
        "task_pass_at_1": payload.get("task_pass_at_1"),
        "task_pass_at_4": payload.get("task_pass_at_4"),
        "task_fast_1_0": payload.get("task_fast_1_0"),
        "task_fast_1_1": payload.get("task_fast_1_1"),
        "evidence_level": "real_npu" if payload.get("npu_verified") else "local_fixture_or_dry_run",
    }


def build_ablation_matrix(
    *,
    agent_trace: dict[str, Any],
    ai_asset_usage: dict[str, Any],
    benchmark_coverage: dict[str, Any],
    benchmark_coverage_repaired: dict[str, Any],
    llm_backend_readiness: dict[str, Any],
    llm_repair_metadata: dict[str, Any],
    npu_cloud_verification: dict[str, Any],
) -> list[dict[str, Any]]:
    accepted = bool(npu_cloud_verification.get("accepted_for_competition_metrics"))
    llm_verified = bool(llm_backend_readiness.get("backend_verified_for_competition"))
    llm_repair_count = int(llm_repair_metadata.get("record_count", 0) or 0)
    llm_repair_verified = int(llm_repair_metadata.get("verified_llm_repair_count", 0) or 0)
    return [
        {
            "variant": "template_only_generation",
            "purpose": "用规则/模板保证 4 候选队伍形态、官方静态校验和 lite Benchmark 覆盖。",
            "current_evidence": (
                f"coverage_ready={benchmark_coverage.get('coverage_ready')} "
                f"cases={benchmark_coverage.get('manifest_task_count')} "
                f"strategies_per_case=4"
            ),
            "evidence_level": "L0_static",
            "competition_claim_ready": False,
            "next_required_evidence": "真实 NPU runner JSON 证明 correctness/performance。",
        },
        {
            "variant": "rag_augmented_generation",
            "purpose": "用 Prompt/Skill/Benchmark notes/failure cases 约束候选生成，证明 AI 过程可追溯。",
            "current_evidence": (
                f"agent_trace={agent_trace.get('status')} "
                f"records={agent_trace.get('record_count')} "
                f"retrieved_assets={agent_trace.get('retrieved_asset_count')} "
                f"asset_references={ai_asset_usage.get('reference_count')}"
            ),
            "evidence_level": "L1_process",
            "competition_claim_ready": False,
            "next_required_evidence": "在真实 NPU 结果上对比 RAG 前后 Pass@4、错误类型和 fast_p。",
        },
        {
            "variant": "repair_augmented_generation",
            "purpose": "将失败案例转成修复规则和 repaired candidate group，形成验证-修复闭环。",
            "current_evidence": (
                f"repaired_coverage_ready={benchmark_coverage_repaired.get('coverage_ready')} "
                f"repairs={agent_trace.get('repair_record_count')} "
                f"npu_verified_failures={agent_trace.get('npu_verified_failure_case_count')}"
            ),
            "evidence_level": "L1_process",
            "competition_claim_ready": accepted and int(agent_trace.get("npu_verified_failure_case_count", 0) or 0) > 0,
            "next_required_evidence": "真实 NPU 失败日志、修复后复测 JSON 和 promotion manifest。",
        },
        {
            "variant": "fixer_to_coder_repair_loop",
            "purpose": "把 Fixer 的结构化建议回流到 CoderAgent，生成可审计的 LLM repair prompt。",
            "current_evidence": (
                f"record_count={llm_repair_count} "
                f"verified_llm_repair_count={llm_repair_verified}"
            ),
            "evidence_level": "L1_process" if llm_repair_count > 0 else "missing",
            "competition_claim_ready": llm_repair_verified > 0,
            "next_required_evidence": "配置真实模型 API 并导回非 fixture 的 repair responses。",
        },
        {
            "variant": "real_llm_codegen",
            "purpose": "证明模型 API 真实参与候选或修复策略生成，而不是 fixture 或手工模板。",
            "current_evidence": (
                f"status={llm_backend_readiness.get('status')} "
                f"config_complete={llm_backend_readiness.get('config_complete')} "
                f"backend_verified={llm_verified}"
            ),
            "evidence_level": "external_required" if not llm_verified else "L2_model_api_verified",
            "competition_claim_ready": llm_verified,
            "next_required_evidence": "配置模型 API 后运行 smoke test 和 openai-compatible candidate metadata 生成。",
        },
        {
            "variant": "npu_verified_agent_loop",
            "purpose": "用真实昇腾 NPU 官方 runner 证明生成质量、修复收益和性能指标。",
            "current_evidence": (
                f"status={npu_cloud_verification.get('status')} "
                f"accepted={accepted}"
            ),
            "evidence_level": "external_required" if not accepted else "L3_real_npu_runner",
            "competition_claim_ready": accepted,
            "next_required_evidence": "在云端执行官方 flow，回传 evidence bundle，并经受控晋升。",
        },
    ]


def build_ai_contribution_report(
    *,
    agent_trace: dict[str, Any] | None,
    ai_asset_usage: dict[str, Any] | None,
    benchmark_coverage: dict[str, Any] | None,
    benchmark_coverage_repaired: dict[str, Any] | None,
    llm_backend_readiness: dict[str, Any] | None = None,
    llm_repair_metadata: dict[str, Any] | None = None,
    npu_cloud_verification: dict[str, Any] | None = None,
    candidate_group_summary: dict[str, Any] | None = None,
) -> dict[str, Any]:
    trace = agent_trace or {}
    asset_usage = ai_asset_usage or {}
    coverage = benchmark_coverage or {}
    repaired_coverage = benchmark_coverage_repaired or {}
    llm_readiness = llm_backend_readiness or {}
    llm_repair = llm_repair_metadata or {}
    cloud_verification = npu_cloud_verification or {}
    metric_summary = local_metric_summary(candidate_group_summary)

    local_process_ready = (
        trace.get("status") == "complete"
        and int(trace.get("record_count", 0) or 0) > 0
        and int(asset_usage.get("reference_count", 0) or 0) > 0
        and bool(coverage.get("coverage_ready"))
        and bool(repaired_coverage.get("coverage_ready"))
    )
    competition_metric_allowed = bool(cloud_verification.get("accepted_for_competition_metrics"))
    llm_verified = bool(llm_readiness.get("backend_verified_for_competition"))
    status = "competition_evidence_ready" if competition_metric_allowed else (
        "ready_for_cloud_ablation" if local_process_ready else "partial"
    )

    return {
        "status": status,
        "local_process_evidence_ready": local_process_ready,
        "competition_metric_allowed": competition_metric_allowed,
        "llm_backend_verified_for_competition": llm_verified,
        "llm_repair_prompt_flow_ready": int(llm_repair.get("record_count", 0) or 0) > 0,
        "scoring_alignment": {
            "ai_technology_depth_30pct": {
                "ready": local_process_ready,
                "evidence": [
                    "outputs/reports/agent_trace.json",
                    "outputs/reports/ai_asset_usage.json",
                    "outputs/reports/benchmark_generation_coverage.json",
                    "outputs/reports/benchmark_generation_coverage_repaired.json",
                ],
                "remaining": [
                    "真实 NPU 上的 RAG/修复前后指标对比",
                    "真实模型 API smoke test 和非 fixture LLM 候选",
                ],
            },
            "ai_skill_assets_20pct": {
                "ready": int(asset_usage.get("reference_count", 0) or 0) > 0,
                "asset_reference_count": asset_usage.get("reference_count", 0),
                "asset_index_coverage": asset_usage.get("referenced_asset_index_rate", 0.0),
                "remaining": ["真实 NPU failure/performance cases 回灌到 Skill Library"],
            },
        },
        "process_metrics": {
            "case_count": trace.get("case_count", 0),
            "generation_record_count": trace.get("record_count", 0),
            "retrieved_asset_count": trace.get("retrieved_asset_count", 0),
            "asset_reference_count": asset_usage.get("reference_count", 0),
            "unique_asset_count": asset_usage.get("unique_asset_count", 0),
            "asset_index_coverage": asset_usage.get("referenced_asset_index_rate", 0.0),
            "repair_record_count": trace.get("repair_record_count", 0),
            "failure_case_count": trace.get("failure_case_count", 0),
            "npu_verified_failure_case_count": trace.get("npu_verified_failure_case_count", 0),
            "llm_repair_record_count": llm_repair.get("record_count", 0),
            "verified_llm_repair_count": llm_repair.get("verified_llm_repair_count", 0),
            "base_coverage_ready": coverage.get("coverage_ready"),
            "repaired_coverage_ready": repaired_coverage.get("coverage_ready"),
            "base_manifest_task_count": coverage.get("manifest_task_count", 0),
            "repaired_manifest_task_count": repaired_coverage.get("manifest_task_count", 0),
        },
        "local_metric_summary": metric_summary,
        "claim_readiness": {
            "can_claim_ai_process_trace": local_process_ready,
            "can_claim_skill_asset_usage": int(asset_usage.get("reference_count", 0) or 0) > 0,
            "can_claim_real_llm_codegen": llm_verified,
            "can_claim_fixer_to_coder_repair_flow": int(llm_repair.get("record_count", 0) or 0) > 0,
            "can_claim_real_correctness_improvement": competition_metric_allowed,
            "can_claim_real_performance_improvement": competition_metric_allowed,
            "can_claim_real_repair_success": competition_metric_allowed
            and int(trace.get("npu_verified_failure_case_count", 0) or 0) > 0,
        },
        "ablation_matrix": build_ablation_matrix(
            agent_trace=trace,
            ai_asset_usage=asset_usage,
            benchmark_coverage=coverage,
            benchmark_coverage_repaired=repaired_coverage,
            llm_backend_readiness=llm_readiness,
            llm_repair_metadata=llm_repair,
            npu_cloud_verification=cloud_verification,
        ),
        "next_required_evidence": [
            "配置模型 API 并运行 python scripts/check_llm_backend.py --smoke-test。",
            "在真实昇腾 NPU 云主机运行 python scripts/run_npu_cloud_official_flow.py --execute。",
            "回传并导入 outputs/cloud_return/npu_cloud_evidence_bundle.tar.gz。",
            "通过 promotion dry-run/正式晋升后，重新生成本报告用于复赛答辩。",
        ],
        "evidence_boundary": (
            "This report quantifies AI process evidence and ablation readiness. Local fixture/static evidence must not be "
            "presented as competition correctness or performance before accepted real Ascend NPU runner evidence exists."
        ),
    }


def render_ai_contribution_markdown(payload: dict[str, Any]) -> str:
    process = payload.get("process_metrics", {})
    claims = payload.get("claim_readiness", {})
    local_metrics = payload.get("local_metric_summary", {})
    lines = [
        "# AI Contribution And Ablation Readiness",
        "",
        "## Summary",
        "",
        f"- status: `{payload.get('status')}`",
        f"- local_process_evidence_ready: `{payload.get('local_process_evidence_ready')}`",
        f"- competition_metric_allowed: `{payload.get('competition_metric_allowed')}`",
        f"- llm_backend_verified_for_competition: `{payload.get('llm_backend_verified_for_competition')}`",
        f"- llm_repair_prompt_flow_ready: `{payload.get('llm_repair_prompt_flow_ready')}`",
        "",
        "> This report supports AI-depth scoring. It does not convert local fixture/static evidence into competition metrics.",
        "",
        "## Process Metrics",
        "",
        f"- case_count: {process.get('case_count')}",
        f"- generation_record_count: {process.get('generation_record_count')}",
        f"- retrieved_asset_count: {process.get('retrieved_asset_count')}",
        f"- asset_reference_count: {process.get('asset_reference_count')}",
        f"- unique_asset_count: {process.get('unique_asset_count')}",
        f"- asset_index_coverage: {float(process.get('asset_index_coverage') or 0.0):.2f}",
        f"- repair_record_count: {process.get('repair_record_count')}",
        f"- failure_case_count: {process.get('failure_case_count')}",
        f"- npu_verified_failure_case_count: {process.get('npu_verified_failure_case_count')}",
        f"- llm_repair_record_count: {process.get('llm_repair_record_count')}",
        f"- verified_llm_repair_count: {process.get('verified_llm_repair_count')}",
        f"- base_coverage_ready: `{process.get('base_coverage_ready')}`",
        f"- repaired_coverage_ready: `{process.get('repaired_coverage_ready')}`",
        "",
        "## Claim Readiness",
        "",
    ]
    for key, value in claims.items():
        lines.append(f"- {key}: `{value}`")

    lines.extend(
        [
            "",
            "## Local Metric Boundary",
            "",
            f"- available: `{local_metrics.get('available')}`",
            f"- devices: `{local_metrics.get('devices')}`",
            f"- npu_verified: `{local_metrics.get('npu_verified')}`",
            f"- evidence_level: `{local_metrics.get('evidence_level')}`",
            f"- task_count: {local_metrics.get('task_count')}",
            f"- candidate_count: {local_metrics.get('candidate_count')}",
            f"- task_pass_at_4: {local_metrics.get('task_pass_at_4')}",
            f"- task_fast_1_0: {local_metrics.get('task_fast_1_0')}",
            "",
            "## Ablation Matrix",
            "",
            "| variant | evidence_level | claim_ready | current_evidence | next_required_evidence |",
            "| --- | --- | --- | --- | --- |",
        ]
    )
    for item in payload.get("ablation_matrix", []):
        current = str(item.get("current_evidence", "")).replace("|", "\\|")
        next_required = str(item.get("next_required_evidence", "")).replace("|", "\\|")
        lines.append(
            "| "
            f"`{item.get('variant')}` | "
            f"`{item.get('evidence_level')}` | "
            f"`{item.get('competition_claim_ready')}` | "
            f"{current} | "
            f"{next_required} |"
        )

    lines.extend(["", "## Next Required Evidence", ""])
    for item in payload.get("next_required_evidence", []):
        lines.append(f"- {item}")

    lines.extend(["", f"> {payload.get('evidence_boundary')}", ""])
    return "\n".join(lines)
