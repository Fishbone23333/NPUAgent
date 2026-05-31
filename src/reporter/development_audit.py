from __future__ import annotations

import json
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


STATUS_COMPLETE = "complete"
STATUS_PARTIAL = "partial"
STATUS_MISSING = "missing"
STATUS_EXTERNAL_REQUIRED = "external_required"


@dataclass(frozen=True)
class AuditCheck:
    stage: str
    requirement: str
    status: str
    evidence: str
    detail: str
    final_gate: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def load_json_if_exists(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    with path.open("r", encoding="utf-8-sig") as handle:
        return json.load(handle)


def read_text_if_exists(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig") if path.exists() else ""


def has_all_text(text: str, needles: list[str]) -> bool:
    return all(needle in text for needle in needles)


def check_path(root: Path, path: str) -> bool:
    return (root / path).exists()


def package_exists(root: Path, name: str) -> bool:
    return (root / "outputs" / "submissions" / name).exists()


def has_ppt_or_demo_artifact(root: Path) -> bool:
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        name = path.name.lower()
        suffix = path.suffix.lower()
        path_parts = {part.lower() for part in path.relative_to(root).parts}
        if suffix in {".ppt", ".pptx", ".html"} and "ppt" in name:
            return True
        if suffix == ".html" and {"docs", "presentation"}.issubset(path_parts):
            return True
        if suffix in {".md", ".txt"} and ("demo" in name or "答辩" in name):
            return True
    return False


def has_defense_qa_artifact(root: Path) -> bool:
    path = root / "docs" / "defense_qa.md"
    if not path.exists():
        return False
    text = read_text_if_exists(path)
    return has_all_text(text, ["证据边界", "AKG/AIKG-first", "Pass@4"])


def validation_pass_count(stage_preflight: dict[str, Any] | None, prefix: str) -> int:
    if not stage_preflight:
        return 0
    return sum(
        1
        for command in stage_preflight.get("commands", [])
        if str(command.get("name", "")).startswith(prefix) and command.get("passed") is True
    )


def candidate_source_counts(payload: dict[str, Any] | None) -> dict[str, int]:
    counter: Counter[str] = Counter()

    def walk(obj: Any) -> None:
        if isinstance(obj, dict):
            if obj.get("candidate_id") and obj.get("source"):
                counter[str(obj["source"])] += 1
            for value in obj.values():
                walk(value)
        elif isinstance(obj, list):
            for item in obj:
                walk(item)

    walk(payload or {})
    return dict(sorted(counter.items()))


def verified_llm_candidate_count(*payloads: dict[str, Any] | None) -> int:
    count = 0

    def walk(obj: Any) -> None:
        nonlocal count
        if isinstance(obj, dict):
            llm_metadata = obj.get("llm_metadata")
            if isinstance(llm_metadata, dict):
                provider = str(llm_metadata.get("provider") or "")
                if llm_metadata.get("backend_verified") is True and provider and provider != "fixture":
                    count += 1
            for value in obj.values():
                walk(value)
        elif isinstance(obj, list):
            for item in obj:
                walk(item)

    for payload in payloads:
        walk(payload or {})
    return count


def runner_correctness_detail_count(payload: dict[str, Any] | None) -> int:
    if not payload:
        return 0
    count = 0
    for item in payload.get("candidate_results", []):
        details = item.get("correctness_details")
        if isinstance(details, dict) and ("max_abs_diff" in details or "max_rel_diff" in details):
            count += 1
    return count


def build_development_audit(
    *,
    root: Path,
    development_plan_text: str,
    project_status: dict[str, Any] | None,
    stage_preflight: dict[str, Any] | None,
    ai_asset_usage: dict[str, Any] | None,
    failure_library: dict[str, Any] | None,
    candidate_metadata: dict[str, Any] | None,
    cloud_handoff: dict[str, Any] | None = None,
    npu_cloud_verification: dict[str, Any] | None = None,
    project_book_audit: dict[str, Any] | None = None,
    llm_candidate_metadata: dict[str, Any] | None = None,
    p0_readiness: dict[str, Any] | None = None,
    resource_application: dict[str, Any] | None = None,
    cloud_official_flow: dict[str, Any] | None = None,
    cloud_evidence_bundle: dict[str, Any] | None = None,
    imported_cloud_evidence: dict[str, Any] | None = None,
    cloud_evidence_promotion: dict[str, Any] | None = None,
    llm_backend_readiness: dict[str, Any] | None = None,
    llm_codegen_task_package: dict[str, Any] | None = None,
    llm_repair_metadata: dict[str, Any] | None = None,
    benchmark_coverage: dict[str, Any] | None = None,
    benchmark_coverage_repaired: dict[str, Any] | None = None,
    cloud_handoff_validation: dict[str, Any] | None = None,
    agent_trace: dict[str, Any] | None = None,
    ai_contribution: dict[str, Any] | None = None,
    candidate_judge: dict[str, Any] | None = None,
    candidate_group_summary: dict[str, Any] | None = None,
    runner_import_metrics: dict[str, Any] | None = None,
    project_profile_validation: dict[str, Any] | None = None,
    submission_package_audit: dict[str, Any] | None = None,
) -> dict[str, Any]:
    checks: list[AuditCheck] = []

    checks.append(
        AuditCheck(
            stage="A",
            requirement="开发计划已对齐赛题评分、AKG-first、Pass@4 和真实 NPU 边界",
            status=STATUS_COMPLETE
            if has_all_text(development_plan_text, ["AKG/AIKG-first", "Pass@4", "NPU 真实验证"])
            else STATUS_MISSING,
            evidence="开发计划.md",
            detail="检查关键术语：AKG/AIKG-first、Pass@4、NPU 真实验证。",
        )
    )

    checks.append(
        AuditCheck(
            stage="A",
            requirement="阶段 A 本地门禁通过",
            status=STATUS_COMPLETE if (stage_preflight or {}).get("passed") is True else STATUS_MISSING,
            evidence="outputs/reports/stage_a_preflight.json",
            detail=f"passed={(stage_preflight or {}).get('passed')}",
        )
    )

    checks.append(
        AuditCheck(
            stage="A",
            requirement="repaired candidate group 四个提交包通过官方静态校验",
            status=STATUS_COMPLETE if validation_pass_count(stage_preflight, "validate:rag_agent_repaired_group") >= 4 else STATUS_PARTIAL,
            evidence="outputs/reports/stage_a_preflight.json",
            detail=f"passed_validations={validation_pass_count(stage_preflight, 'validate:rag_agent_repaired_group')}",
        )
    )

    checks.append(
        AuditCheck(
            stage="A",
            requirement="AI 资产使用证据可自动生成",
            status=STATUS_COMPLETE
            if (ai_asset_usage or {}).get("reference_count", 0) > 0
            and (ai_asset_usage or {}).get("referenced_asset_index_rate", 0.0) >= 0.8
            else STATUS_PARTIAL,
            evidence="outputs/reports/ai_asset_usage.json",
            detail=(
                f"reference_count={(ai_asset_usage or {}).get('reference_count', 0)} "
                f"coverage={(ai_asset_usage or {}).get('referenced_asset_index_rate', 0.0):.2f}"
            ),
        )
    )

    candidate_group = (project_status or {}).get("candidate_group", {})
    checks.append(
        AuditCheck(
            stage="A",
            requirement="本地候选组 Pass@4 汇总链路可用",
            status=STATUS_COMPLETE if candidate_group.get("available") and not candidate_group.get("npu_verified") else STATUS_PARTIAL,
            evidence="outputs/reports/project_status_report.json",
            detail=(
                f"available={candidate_group.get('available')} "
                f"task_count={candidate_group.get('task_count')} "
                f"npu_verified={candidate_group.get('npu_verified')}"
            ),
        )
    )

    correctness_detail_count = runner_correctness_detail_count(runner_import_metrics)
    checks.append(
        AuditCheck(
            stage="B",
            requirement="官方 runner correctness 细节可导入并保留",
            status=STATUS_COMPLETE
            if correctness_detail_count > 0
            else (STATUS_PARTIAL if runner_import_metrics else STATUS_MISSING),
            evidence="outputs/metrics/imported_runner_runner_report_sample.json",
            detail=(
                f"team_name={(runner_import_metrics or {}).get('team_name')} "
                f"candidate_count={len((runner_import_metrics or {}).get('candidate_results', []))} "
                f"correctness_detail_count={correctness_detail_count}"
            ),
        )
    )

    coverage_ready = bool((benchmark_coverage or {}).get("coverage_ready"))
    checks.append(
        AuditCheck(
            stage="B/E",
            requirement="官方 Benchmark 静态生成覆盖达到全量 lite 任务",
            status=STATUS_COMPLETE
            if coverage_ready
            else (STATUS_PARTIAL if benchmark_coverage else STATUS_MISSING),
            evidence="outputs/reports/benchmark_generation_coverage.json",
            detail=(
                f"status={(benchmark_coverage or {}).get('status')} "
                f"manifest_task_count={(benchmark_coverage or {}).get('manifest_task_count')} "
                f"template_covered_count={(benchmark_coverage or {}).get('template_covered_count')} "
                f"candidate_group_selected_count={(benchmark_coverage or {}).get('candidate_group_selected_count')} "
                f"teams_ready={(benchmark_coverage or {}).get('teams_ready')}"
            ),
        )
    )

    repaired_coverage_ready = bool((benchmark_coverage_repaired or {}).get("coverage_ready"))
    checks.append(
        AuditCheck(
            stage="B/E",
            requirement="repaired candidate group 静态生成覆盖达到全量 lite 任务",
            status=STATUS_COMPLETE
            if repaired_coverage_ready
            else (STATUS_PARTIAL if benchmark_coverage_repaired else STATUS_MISSING),
            evidence="outputs/reports/benchmark_generation_coverage_repaired.json",
            detail=(
                f"status={(benchmark_coverage_repaired or {}).get('status')} "
                f"manifest_task_count={(benchmark_coverage_repaired or {}).get('manifest_task_count')} "
                f"candidate_group_selected_count={(benchmark_coverage_repaired or {}).get('candidate_group_selected_count')} "
                f"selected_source={(benchmark_coverage_repaired or {}).get('candidate_group_selected_source')} "
                f"teams_ready={(benchmark_coverage_repaired or {}).get('teams_ready')}"
            ),
        )
    )

    source_counts = candidate_source_counts(candidate_metadata)
    llm_source_counts = candidate_source_counts(llm_candidate_metadata)
    non_rule_sources = {
        source: count
        for source, count in {**source_counts, **llm_source_counts}.items()
        if source not in {"rule_based_strategy_template", "metadata_only"}
    }
    verified_llm_count = verified_llm_candidate_count(candidate_metadata, llm_candidate_metadata)
    checks.append(
        AuditCheck(
            stage="B",
            requirement="真实模型/LLM 代码生成后端接入并有候选元数据证据",
            status=STATUS_COMPLETE if verified_llm_count > 0 else STATUS_PARTIAL,
            evidence="outputs/candidates/rag_agent_candidates.json + outputs/candidates/llm_agent_candidates.json",
            detail=(
                f"candidate_source_counts={source_counts} "
                f"llm_source_counts={llm_source_counts} "
                f"non_rule_sources={non_rule_sources} "
                f"verified_llm_count={verified_llm_count}"
            ),
        )
    )

    agent_trace_status = (agent_trace or {}).get("status")
    checks.append(
        AuditCheck(
            stage="B/F",
            requirement="Agent Trace / RAG 过程证据报告可生成",
            status=STATUS_COMPLETE
            if agent_trace_status == STATUS_COMPLETE
            else (STATUS_PARTIAL if agent_trace_status else STATUS_MISSING),
            evidence="outputs/reports/agent_trace.json",
            detail=(
                f"status={agent_trace_status} "
                f"case_count={(agent_trace or {}).get('case_count')} "
                f"record_count={(agent_trace or {}).get('record_count')} "
                f"retrieved_asset_count={(agent_trace or {}).get('retrieved_asset_count')} "
                f"repair_record_count={(agent_trace or {}).get('repair_record_count')}"
            ),
        )
    )

    ai_contribution_status = (ai_contribution or {}).get("status")
    checks.append(
        AuditCheck(
            stage="B/F",
            requirement="AI 贡献/消融准备报告可生成",
            status=STATUS_COMPLETE
            if (ai_contribution or {}).get("local_process_evidence_ready")
            else (STATUS_PARTIAL if ai_contribution_status else STATUS_MISSING),
            evidence="outputs/reports/ai_contribution.json",
            detail=(
                f"status={ai_contribution_status} "
                f"local_process_evidence_ready={(ai_contribution or {}).get('local_process_evidence_ready')} "
                f"competition_metric_allowed={(ai_contribution or {}).get('competition_metric_allowed')}"
            ),
        )
    )

    candidate_judge_status = (candidate_judge or {}).get("status")
    checks.append(
        AuditCheck(
            stage="B/E/F",
            requirement="候选 Judge/Profiler 排序报告可生成",
            status=STATUS_COMPLETE
            if candidate_judge_status == STATUS_COMPLETE
            else (STATUS_PARTIAL if candidate_judge_status else STATUS_MISSING),
            evidence="outputs/reports/candidate_judge.json",
            detail=(
                f"status={candidate_judge_status} "
                f"evidence_level={(candidate_judge or {}).get('evidence_level')} "
                f"selected_correct_rate={(candidate_judge or {}).get('selected_correct_rate')} "
                f"selected_fast_rate={(candidate_judge or {}).get('selected_fast_rate')}"
            ),
        )
    )

    official_score_summary = (
        (candidate_group_summary or {}).get("official_score_summary")
        or (candidate_judge or {}).get("official_score_summary")
        or {}
    )
    official_score_ready = bool(official_score_summary.get("tiers")) and (
        float(official_score_summary.get("max_possible_weighted_score") or 0.0) > 0.0
    )
    checks.append(
        AuditCheck(
            stage="E/F",
            requirement="官方 speedup/tier 加权评分摘要可生成",
            status=STATUS_COMPLETE
            if official_score_ready
            else (STATUS_PARTIAL if candidate_group_summary else STATUS_MISSING),
            evidence="outputs/metrics/rag_agent_candidate_group_summary.json",
            detail=(
                f"aggregation={official_score_summary.get('aggregation')} "
                f"score={official_score_summary.get('total_task_best_weighted_score')} "
                f"max={official_score_summary.get('max_possible_weighted_score')} "
                f"tiers={list((official_score_summary.get('tiers') or {}).keys())}"
            ),
        )
    )

    submission_summary = (submission_package_audit or {}).get("summary", {})
    submission_replay_ready = bool(submission_summary.get("replay_package_ready"))
    checks.append(
        AuditCheck(
            stage="F",
            requirement="复赛提交包/重放审计可生成并覆盖官方提交物",
            status=STATUS_COMPLETE
            if submission_replay_ready
            else (STATUS_PARTIAL if submission_package_audit else STATUS_MISSING),
            evidence="outputs/reports/submission_package_audit.json",
            detail=(
                f"status={(submission_package_audit or {}).get('status')} "
                f"replay_package_ready={submission_replay_ready} "
                f"final_submission_ready={submission_summary.get('final_submission_ready')} "
                f"replay_blocker_count={submission_summary.get('replay_blocker_count')} "
                f"external_required_count={submission_summary.get('external_required_count')} "
                f"manual_required_count={submission_summary.get('manual_required_count')}"
            ),
        )
    )

    llm_readiness_status = (llm_backend_readiness or {}).get("status")
    llm_readiness_known = llm_readiness_status in {
        "fixture_ready",
        "missing_env",
        "configured_not_verified",
        "verified",
        "smoke_failed",
    }
    checks.append(
        AuditCheck(
            stage="B",
            requirement="模型 API readiness/smoke-test 报告可生成",
            status=STATUS_COMPLETE if llm_readiness_known else STATUS_MISSING,
            evidence="outputs/reports/llm_backend_readiness.json",
            detail=(
                f"status={llm_readiness_status} "
                f"backend={(llm_backend_readiness or {}).get('backend')} "
                f"config_complete={(llm_backend_readiness or {}).get('config_complete')} "
                f"smoke_passed={(llm_backend_readiness or {}).get('smoke_passed')} "
                f"backend_verified_for_competition={(llm_backend_readiness or {}).get('backend_verified_for_competition')}"
            ),
        )
    )

    llm_task_request_count = int((llm_codegen_task_package or {}).get("request_count", 0) or 0)
    llm_task_status = (llm_codegen_task_package or {}).get("status")
    checks.append(
        AuditCheck(
            stage="B",
            requirement="真实 LLM 上线前的 codegen 请求包可生成",
            status=STATUS_COMPLETE
            if llm_task_status == STATUS_COMPLETE and llm_task_request_count >= 52
            else (STATUS_PARTIAL if llm_codegen_task_package else STATUS_MISSING),
            evidence="outputs/llm_codegen_tasks/TASK_PACKAGE_MANIFEST.json",
            detail=(
                f"status={llm_task_status} "
                f"request_count={llm_task_request_count} "
                f"selected_case_count={len((llm_codegen_task_package or {}).get('selected_cases', []))} "
                f"candidate_count_per_case={(llm_codegen_task_package or {}).get('candidate_count_per_case')}"
            ),
        )
    )

    repair_record_count = int((llm_repair_metadata or {}).get("record_count", 0) or 0)
    repair_suggestion_count = int((llm_repair_metadata or {}).get("suggestion_count", 0) or 0)
    repair_records = (llm_repair_metadata or {}).get("records", [])
    repair_has_request = any(
        (((record.get("repair_candidate") or {}).get("llm_metadata") or {}).get("request"))
        for record in repair_records
        if isinstance(record, dict)
    )
    checks.append(
        AuditCheck(
            stage="C/E",
            requirement="Fixer 输出可回流到 CoderAgent 形成 LLM 修复请求",
            status=STATUS_COMPLETE
            if repair_record_count > 0 and repair_suggestion_count > 0 and repair_has_request
            else (STATUS_PARTIAL if llm_repair_metadata else STATUS_MISSING),
            evidence="outputs/candidates/llm_repair_candidates.json",
            detail=(
                f"backend={(llm_repair_metadata or {}).get('backend')} "
                f"record_count={repair_record_count} "
                f"suggestion_count={repair_suggestion_count} "
                f"verified_llm_repair_count={(llm_repair_metadata or {}).get('verified_llm_repair_count')} "
                f"repair_has_request={repair_has_request}"
            ),
        )
    )

    cloud_handoff_status = (cloud_handoff or {}).get("status")
    cloud_handoff_file_count = int((cloud_handoff or {}).get("file_count", 0) or 0)
    checks.append(
        AuditCheck(
            stage="B",
            requirement="NPU 云端交接包可生成并包含 checksum manifest",
            status=STATUS_COMPLETE if cloud_handoff_status == STATUS_COMPLETE and cloud_handoff_file_count > 0 else STATUS_PARTIAL,
            evidence="outputs/cloud_handoff/npu_cloud_handoff/HANDOFF_MANIFEST.json",
            detail=f"status={cloud_handoff_status} file_count={cloud_handoff_file_count}",
        )
    )

    handoff_validation_status = (cloud_handoff_validation or {}).get("status")
    checks.append(
        AuditCheck(
            stage="B",
            requirement="NPU 云端交接包上传前自检通过",
            status=STATUS_COMPLETE
            if handoff_validation_status == "valid"
            else (STATUS_PARTIAL if handoff_validation_status else STATUS_MISSING),
            evidence="outputs/reports/npu_cloud_handoff_validation.json",
            detail=(
                f"status={handoff_validation_status} "
                f"checked_file_count={(cloud_handoff_validation or {}).get('file_verification', {}).get('checked_file_count')} "
                f"missing_required={len((cloud_handoff_validation or {}).get('missing_required_members', []))} "
                f"forbidden_present={len((cloud_handoff_validation or {}).get('forbidden_members_present', []))}"
            ),
        )
    )

    resource_application_status = (resource_application or {}).get("status")
    resource_application_technical_ready = bool((resource_application or {}).get("technical_ready"))
    resource_application_manual_required = bool((resource_application or {}).get("manual_required"))
    checks.append(
        AuditCheck(
            stage="B",
            requirement="资源/API 申请包已生成并标注人工补齐字段",
            status=STATUS_COMPLETE
            if resource_application_technical_ready
            else (STATUS_PARTIAL if resource_application_status else STATUS_MISSING),
            evidence="outputs/resource_application/resource_application_package.json",
            detail=(
                f"status={resource_application_status} "
                f"technical_ready={resource_application_technical_ready} "
                f"manual_required={resource_application_manual_required} "
                f"manual_fields={(resource_application or {}).get('manual_field_names')}"
            ),
        )
    )

    profile_validation_status = (project_profile_validation or {}).get("status")
    profile_report_safe = (project_profile_validation or {}).get("raw_values_included") is False
    profile_validation_known = profile_validation_status in {
        "missing_profile",
        "needs_personal_info",
        "invalid",
        "ready_to_generate_application",
    }
    checks.append(
        AuditCheck(
            stage="D",
            requirement="私有 project_profile 校验报告可生成且不泄露原始联系人信息",
            status=STATUS_COMPLETE
            if profile_validation_known and profile_report_safe
            else (STATUS_PARTIAL if project_profile_validation else STATUS_MISSING),
            evidence="outputs/reports/project_profile_validation.json",
            detail=(
                f"status={profile_validation_status} "
                f"ready_to_generate_application={(project_profile_validation or {}).get('ready_to_generate_application')} "
                f"manual_required={(project_profile_validation or {}).get('manual_required')} "
                f"raw_values_included={(project_profile_validation or {}).get('raw_values_included')}"
            ),
        )
    )

    cloud_flow_status = (cloud_official_flow or {}).get("status")
    cloud_flow_step_count = int((cloud_official_flow or {}).get("step_count", 0) or 0)
    checks.append(
        AuditCheck(
            stage="B",
            requirement="云端官方流程 plan-only 报告可生成",
            status=STATUS_COMPLETE
            if cloud_flow_status in {"planned", "complete"} and cloud_flow_step_count >= 8
            else (STATUS_PARTIAL if cloud_flow_status else STATUS_MISSING),
            evidence="outputs/reports/npu_cloud_official_flow.json",
            detail=(
                f"status={cloud_flow_status} "
                f"step_count={cloud_flow_step_count} "
                f"execute={(cloud_official_flow or {}).get('execute')}"
            ),
        )
    )

    evidence_bundle_status = (cloud_evidence_bundle or {}).get("status")
    evidence_bundle_file_count = int((cloud_evidence_bundle or {}).get("file_count", 0) or 0)
    checks.append(
        AuditCheck(
            stage="B/C",
            requirement="NPU 云端证据回传包可生成",
            status=STATUS_COMPLETE
            if evidence_bundle_status == STATUS_COMPLETE and evidence_bundle_file_count > 0
            else (STATUS_PARTIAL if evidence_bundle_status else STATUS_MISSING),
            evidence="outputs/cloud_return/npu_cloud_evidence_bundle/EVIDENCE_MANIFEST.json",
            detail=(
                f"status={evidence_bundle_status} "
                f"file_count={evidence_bundle_file_count} "
                f"accepted={(cloud_evidence_bundle or {}).get('evidence_summary', {}).get('accepted_for_competition_metrics')}"
            ),
        )
    )

    imported_evidence_status = (imported_cloud_evidence or {}).get("status")
    imported_checked_count = int(
        ((imported_cloud_evidence or {}).get("file_verification") or {}).get("checked_file_count", 0) or 0
    )
    checks.append(
        AuditCheck(
            stage="B/C",
            requirement="NPU 云端证据回传包可安全导入并校验 SHA256",
            status=STATUS_COMPLETE
            if imported_evidence_status == "verified" and imported_checked_count > 0
            else (STATUS_PARTIAL if imported_evidence_status else STATUS_MISSING),
            evidence="outputs/imported_cloud_evidence/*/IMPORT_REPORT.json",
            detail=f"status={imported_evidence_status} checked_file_count={imported_checked_count}",
        )
    )

    promotion_status = (cloud_evidence_promotion or {}).get("status")
    promotion_official_allowed = bool((cloud_evidence_promotion or {}).get("official_metric_allowed"))
    promotion_safe_refusal = promotion_status == "refused_weak_evidence" and not promotion_official_allowed
    promotion_formal_ready = promotion_status in {"dry_run_ready", "promoted"} and promotion_official_allowed
    checks.append(
        AuditCheck(
            stage="B/C",
            requirement="NPU 云端证据受控晋升工具已生成安全报告",
            status=STATUS_COMPLETE
            if promotion_safe_refusal or promotion_formal_ready
            else (STATUS_PARTIAL if promotion_status else STATUS_MISSING),
            evidence="outputs/reports/cloud_evidence_promotion.json",
            detail=(
                f"status={promotion_status} "
                f"official_metric_allowed={promotion_official_allowed} "
                f"planned_file_count={(cloud_evidence_promotion or {}).get('planned_file_count')} "
                f"copied_file_count={(cloud_evidence_promotion or {}).get('copied_file_count')}"
            ),
        )
    )

    metric_quality = (npu_cloud_verification or {}).get("metric_quality") or {}
    metric_quality_ready = {
        "checked_case_count",
        "correctness_metrics_complete",
        "performance_metrics_complete_for_correct",
        "missing_correctness_count",
        "missing_performance_count",
    }.issubset(metric_quality.keys())
    checks.append(
        AuditCheck(
            stage="B/C",
            requirement="云端结果验收包含 correctness/performance 字段完整性检查",
            status=STATUS_COMPLETE
            if metric_quality_ready
            else (STATUS_PARTIAL if npu_cloud_verification else STATUS_MISSING),
            evidence="outputs/reports/npu_cloud_result_verification.json",
            detail=(
                f"metric_quality_ready={metric_quality_ready} "
                f"checked_case_count={metric_quality.get('checked_case_count')} "
                f"correctness_metrics_complete={metric_quality.get('correctness_metrics_complete')} "
                f"performance_metrics_complete_for_correct={metric_quality.get('performance_metrics_complete_for_correct')}"
            ),
        )
    )

    checks.append(
        AuditCheck(
            stage="B/C",
            requirement="P0 候选组上云前本地就绪",
            status=STATUS_COMPLETE if (p0_readiness or {}).get("ready") is True else STATUS_PARTIAL,
            evidence="outputs/reports/p0_readiness.json",
            detail=(
                f"ready={(p0_readiness or {}).get('ready')} "
                f"ready_team_count={(p0_readiness or {}).get('ready_team_count')} "
                f"team_count={(p0_readiness or {}).get('team_count')} "
                f"manifest_task_count={(p0_readiness or {}).get('manifest_task_count')}"
            ),
        )
    )

    cloud_accepted = bool((npu_cloud_verification or {}).get("accepted_for_competition_metrics"))
    verification_summary = (npu_cloud_verification or {}).get("summary", {})
    npu_verified = cloud_accepted
    checks.append(
        AuditCheck(
            stage="B",
            requirement="真实昇腾 NPU 官方 runner 已跑通",
            status=STATUS_COMPLETE if npu_verified else STATUS_EXTERNAL_REQUIRED,
            evidence="outputs/reports/npu_cloud_result_verification.json",
            detail=(
                f"runner_device={(project_status or {}).get('runner_device')} "
                f"project_npu_verified={(project_status or {}).get('npu_verified')} "
                f"candidate_group_npu_verified={candidate_group.get('npu_verified')} "
                f"cloud_verification_status={(npu_cloud_verification or {}).get('status')}"
            ),
            final_gate=True,
        )
    )

    verified_task_count = int(verification_summary.get("task_count") or 0)
    verified_fast_1_0 = float(verification_summary.get("task_fast_1_0") or 0.0)
    verified_fast_1_1 = float(verification_summary.get("task_fast_1_1") or 0.0)

    checks.append(
        AuditCheck(
            stage="C",
            requirement="P0 任务具备真实 NPU correctness/Pass@4 证据",
            status=STATUS_COMPLETE if npu_verified and verified_task_count >= 6 else STATUS_EXTERNAL_REQUIRED,
            evidence="outputs/reports/npu_cloud_result_verification.json",
            detail=f"task_count={verified_task_count} npu_verified={cloud_accepted}",
            final_gate=True,
        )
    )

    real_failure_count = int((failure_library or {}).get("npu_verified_count", 0))
    checks.append(
        AuditCheck(
            stage="C",
            requirement="真实 NPU 失败案例进入 failure case library",
            status=STATUS_COMPLETE if real_failure_count > 0 else STATUS_EXTERNAL_REQUIRED,
            evidence="data/failure_cases/index.json",
            detail=f"npu_verified_failure_cases={real_failure_count}",
            final_gate=True,
        )
    )

    checks.append(
        AuditCheck(
            stage="E",
            requirement="真实 NPU 性能指标 speedup_i / fast_p 可用于复赛报告",
            status=STATUS_COMPLETE if npu_verified and verified_fast_1_0 > 0 else STATUS_EXTERNAL_REQUIRED,
            evidence="outputs/reports/npu_cloud_result_verification.json",
            detail=(
                f"task_fast_1_0={verified_fast_1_0} "
                f"task_fast_1_1={verified_fast_1_1} "
                f"npu_verified={cloud_accepted}"
            ),
            final_gate=True,
        )
    )

    docs_ready = all(
        check_path(root, path)
        for path in [
            "README.md",
            "docs/technical_design.md",
            "docs/reproduction.md",
            "docs/npu_cloud_runbook.md",
            "docs/progress.md",
        ]
    )
    checks.append(
        AuditCheck(
            stage="F",
            requirement="复赛基础文档齐备",
            status=STATUS_COMPLETE if docs_ready else STATUS_PARTIAL,
            evidence="README.md, docs/*.md",
            detail=f"docs_ready={docs_ready}",
        )
    )

    project_book_technical_ready = bool((project_book_audit or {}).get("technical_content_ready"))
    project_book_submit_ready = bool((project_book_audit or {}).get("submit_ready"))
    project_book_exists = (
        (root / "CCF开源创新大赛-MindSpore赛道项目书_初稿.docx").exists()
        or (root / "CCF开源创新大赛-MindSpore赛道项目书.docx").exists()
    )
    has_repaired_package = package_exists(root, "rag_agent_repaired_group_cand1.tar.gz")
    checks.append(
        AuditCheck(
            stage="D/F",
            requirement="项目书和提交包具备可提交基础",
            status=STATUS_COMPLETE
            if project_book_technical_ready and has_repaired_package
            else (STATUS_PARTIAL if project_book_exists and has_repaired_package else STATUS_MISSING),
            evidence="outputs/reports/project_book_audit.json + outputs/submissions/*.tar.gz",
            detail=(
                f"technical_content_ready={project_book_technical_ready} "
                f"submit_ready={project_book_submit_ready} "
                f"placeholder_count={(project_book_audit or {}).get('placeholder_count')} "
                f"has_repaired_package={has_repaired_package}"
            ),
        )
    )

    ppt_exists = has_ppt_or_demo_artifact(root)
    checks.append(
        AuditCheck(
            stage="G",
            requirement="答辩 PPT / Demo 脚本准备完成",
            status=STATUS_COMPLETE if ppt_exists else STATUS_MISSING,
            evidence="PPT/Demo artifact",
            detail=f"ppt_or_demo_detected={ppt_exists}",
        )
    )

    defense_qa_exists = has_defense_qa_artifact(root)
    checks.append(
        AuditCheck(
            stage="G",
            requirement="答辩常见问题与证据边界文档准备完成",
            status=STATUS_COMPLETE if defense_qa_exists else STATUS_MISSING,
            evidence="docs/defense_qa.md",
            detail=f"defense_qa_detected={defense_qa_exists}",
        )
    )

    counts = Counter(check.status for check in checks)
    final_gates_open = [check.to_dict() for check in checks if check.final_gate and check.status != STATUS_COMPLETE]
    payload = {
        "summary": {
            "check_count": len(checks),
            "counts_by_status": dict(sorted(counts.items())),
            "final_gate_open_count": len(final_gates_open),
            "can_mark_goal_complete": len(final_gates_open) == 0
            and not any(check.status in {STATUS_MISSING, STATUS_EXTERNAL_REQUIRED} for check in checks),
        },
        "checks": [check.to_dict() for check in checks],
        "final_gates_open": final_gates_open,
    }
    return payload


def render_development_audit_report(payload: dict[str, Any]) -> str:
    summary = payload.get("summary", {})
    lines = [
        "# Development Plan Audit",
        "",
        "## Summary",
        "",
        f"- check_count: {summary.get('check_count', 0)}",
        f"- counts_by_status: `{summary.get('counts_by_status', {})}`",
        f"- final_gate_open_count: {summary.get('final_gate_open_count', 0)}",
        f"- can_mark_goal_complete: `{summary.get('can_mark_goal_complete', False)}`",
        "",
        "## Checks",
        "",
        "| stage | requirement | status | evidence | detail |",
        "| --- | --- | --- | --- | --- |",
    ]
    for check in payload.get("checks", []):
        detail = str(check.get("detail", "")).replace("|", "\\|")
        lines.append(
            "| "
            f"{check.get('stage')} | "
            f"{check.get('requirement')} | "
            f"`{check.get('status')}` | "
            f"`{check.get('evidence')}` | "
            f"{detail} |"
        )

    lines.extend(["", "## Open Final Gates", ""])
    open_gates = payload.get("final_gates_open", [])
    if not open_gates:
        lines.append("- none")
    else:
        for gate in open_gates:
            lines.append(f"- `{gate.get('stage')}` {gate.get('requirement')}: {gate.get('detail')}")

    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "本报告用于判断开发计划是否具备可证明证据。`external_required` 不是本地测试失败，而是说明该门槛必须通过真实昇腾 NPU/官方 runner 或外部交付物补齐。",
            "",
        ]
    )
    return "\n".join(lines)
