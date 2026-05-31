from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PLACEHOLDER_VALUES = {"", "待补充", "TODO", "TBD", "XX", "N/A"}


@dataclass(frozen=True)
class ChecklistItem:
    item: str
    status: str
    detail: str
    owner: str = "参赛者"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def load_json_if_exists(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    with path.open("r", encoding="utf-8-sig") as handle:
        return json.load(handle)


def is_placeholder(value: str | None) -> bool:
    if value is None:
        return True
    stripped = value.strip()
    return stripped in PLACEHOLDER_VALUES or "待补" in stripped or "____" in stripped


def command_lines(commands: list[dict[str, Any]]) -> list[str]:
    return [str(item.get("command", "")).strip() for item in commands if item.get("command")]


def count_status(checks: list[ChecklistItem], status: str) -> int:
    return sum(1 for item in checks if item.status == status)


def build_checklist(
    *,
    project_book_audit: dict[str, Any] | None,
    p0_readiness: dict[str, Any] | None,
    cloud_handoff: dict[str, Any] | None,
    development_audit: dict[str, Any] | None,
    ai_asset_usage: dict[str, Any] | None,
    llm_backend_readiness: dict[str, Any] | None,
    benchmark_coverage: dict[str, Any] | None,
    benchmark_coverage_repaired: dict[str, Any] | None,
    cloud_handoff_validation: dict[str, Any] | None,
    agent_trace: dict[str, Any] | None,
    ai_contribution: dict[str, Any] | None,
    candidate_judge: dict[str, Any] | None,
    manual_fields: dict[str, str],
) -> list[ChecklistItem]:
    project_book = project_book_audit or {}
    p0 = p0_readiness or {}
    handoff = cloud_handoff or {}
    audit = development_audit or {}
    asset_usage = ai_asset_usage or {}
    llm_readiness = llm_backend_readiness or {}
    coverage = benchmark_coverage or {}
    repaired_coverage = benchmark_coverage_repaired or {}
    handoff_validation = cloud_handoff_validation or {}
    trace = agent_trace or {}
    contribution = ai_contribution or {}
    judge = candidate_judge or {}

    checks = [
        ChecklistItem(
            item="项目书技术内容",
            status="pass" if project_book.get("technical_content_ready") else "missing",
            detail=(
                f"status={project_book.get('status')} "
                f"selected_path={project_book.get('selected_path')}"
            ),
            owner="Codex/参赛者",
        ),
        ChecklistItem(
            item="项目书个人/团队信息",
            status="pass" if project_book.get("submit_ready") else "manual_required",
            detail=f"placeholder_count={project_book.get('placeholder_count', 'unknown')}",
        ),
        ChecklistItem(
            item="P0候选组上云前就绪",
            status="pass" if p0.get("ready") else "missing",
            detail=(
                f"ready_team_count={p0.get('ready_team_count')} "
                f"team_count={p0.get('team_count')} "
                f"manifest_task_count={p0.get('manifest_task_count')}"
            ),
            owner="Codex",
        ),
        ChecklistItem(
            item="NPU云端交接包",
            status="pass" if handoff.get("status") == "complete" and handoff.get("archive_sha256") else "missing",
            detail=(
                f"status={handoff.get('status')} "
                f"archive_path={handoff.get('archive_path')} "
                f"sha256={handoff.get('archive_sha256')}"
            ),
            owner="Codex",
        ),
        ChecklistItem(
            item="NPU云端交接包上传前自检",
            status="pass" if handoff_validation.get("status") == "valid" else "missing",
            detail=(
                f"status={handoff_validation.get('status')} "
                f"checked_file_count={(handoff_validation.get('file_verification') or {}).get('checked_file_count')} "
                f"missing_required={len(handoff_validation.get('missing_required_members', []))} "
                f"forbidden_present={len(handoff_validation.get('forbidden_members_present', []))}"
            ),
            owner="Codex",
        ),
        ChecklistItem(
            item="开发计划审计",
            status="pass" if audit.get("summary") else "missing",
            detail=(
                f"counts_by_status={(audit.get('summary') or {}).get('counts_by_status')} "
                f"final_gate_open_count={(audit.get('summary') or {}).get('final_gate_open_count')}"
            ),
            owner="Codex",
        ),
        ChecklistItem(
            item="AI资产使用证据",
            status="pass" if int(asset_usage.get("reference_count", 0) or 0) > 0 else "missing",
            detail=(
                f"reference_count={asset_usage.get('reference_count')} "
                f"coverage={asset_usage.get('referenced_asset_index_rate')}"
            ),
            owner="Codex",
        ),
        ChecklistItem(
            item="Agent Trace/RAG过程证据",
            status="pass" if trace.get("status") == "complete" else "missing",
            detail=(
                f"status={trace.get('status')} "
                f"case_count={trace.get('case_count')} "
                f"record_count={trace.get('record_count')} "
                f"retrieved_asset_count={trace.get('retrieved_asset_count')} "
                f"repair_record_count={trace.get('repair_record_count')}"
            ),
            owner="Codex",
        ),
        ChecklistItem(
            item="AI贡献/消融准备报告",
            status="pass" if contribution.get("local_process_evidence_ready") else "missing",
            detail=(
                f"status={contribution.get('status')} "
                f"local_process_evidence_ready={contribution.get('local_process_evidence_ready')} "
                f"competition_metric_allowed={contribution.get('competition_metric_allowed')}"
            ),
            owner="Codex",
        ),
        ChecklistItem(
            item="候选Judge/Profiler排序报告",
            status="pass" if judge.get("status") == "complete" else "missing",
            detail=(
                f"status={judge.get('status')} "
                f"evidence_level={judge.get('evidence_level')} "
                f"selected_correct_rate={judge.get('selected_correct_rate')} "
                f"selected_fast_rate={judge.get('selected_fast_rate')}"
            ),
            owner="Codex",
        ),
        ChecklistItem(
            item="模型API readiness报告",
            status="pass" if llm_readiness.get("status") else "missing",
            detail=(
                f"status={llm_readiness.get('status')} "
                f"backend={llm_readiness.get('backend')} "
                f"config_complete={llm_readiness.get('config_complete')} "
                f"backend_verified_for_competition={llm_readiness.get('backend_verified_for_competition')}"
            ),
            owner="Codex",
        ),
        ChecklistItem(
            item="Benchmark静态生成覆盖",
            status="pass" if coverage.get("coverage_ready") else "missing",
            detail=(
                f"status={coverage.get('status')} "
                f"manifest_task_count={coverage.get('manifest_task_count')} "
                f"template_covered_count={coverage.get('template_covered_count')} "
                f"teams_ready={coverage.get('teams_ready')}"
            ),
            owner="Codex",
        ),
        ChecklistItem(
            item="Benchmark修复组静态生成覆盖",
            status="pass" if repaired_coverage.get("coverage_ready") else "missing",
            detail=(
                f"status={repaired_coverage.get('status')} "
                f"manifest_task_count={repaired_coverage.get('manifest_task_count')} "
                f"selected_count={repaired_coverage.get('candidate_group_selected_count')} "
                f"selected_source={repaired_coverage.get('candidate_group_selected_source')} "
                f"teams_ready={repaired_coverage.get('teams_ready')}"
            ),
            owner="Codex",
        ),
    ]

    for field_name, value in manual_fields.items():
        checks.append(
            ChecklistItem(
                item=f"人工填写字段:{field_name}",
                status="manual_required" if is_placeholder(value) else "pass",
                detail=value or "待补充",
            )
        )

    return checks


def build_resource_application_package(
    *,
    root: Path,
    project_book_audit: dict[str, Any] | None,
    p0_readiness: dict[str, Any] | None,
    cloud_handoff: dict[str, Any] | None,
    development_audit: dict[str, Any] | None,
    ai_asset_usage: dict[str, Any] | None,
    llm_backend_readiness: dict[str, Any] | None = None,
    benchmark_coverage: dict[str, Any] | None = None,
    benchmark_coverage_repaired: dict[str, Any] | None = None,
    cloud_handoff_validation: dict[str, Any] | None = None,
    agent_trace: dict[str, Any] | None = None,
    ai_contribution: dict[str, Any] | None = None,
    candidate_judge: dict[str, Any] | None = None,
    team_name: str = "待补充",
    contact_name: str = "待补充",
    contact_email: str = "待补充",
    affiliation: str = "待补充",
    gitlink_repo: str = "待补充",
    requested_npu: str = "昇腾 NPU 云主机，需可运行 CANN、MindSpore/AKG、torch_npu 和官方 Benchmark runner",
    requested_model_api: str = "OpenAI-compatible 模型 API，用于真实 LLM 候选生成、Prompt 消融和修复策略生成",
    requested_duration: str = "初始 2 周，覆盖 P0 首跑、失败修复复测和复赛前性能实验",
) -> dict[str, Any]:
    manual_fields = {
        "team_name": team_name,
        "contact_name": contact_name,
        "contact_email": contact_email,
        "affiliation": affiliation,
        "gitlink_repo": gitlink_repo,
    }
    checklist = build_checklist(
        project_book_audit=project_book_audit,
        p0_readiness=p0_readiness,
        cloud_handoff=cloud_handoff,
        development_audit=development_audit,
        ai_asset_usage=ai_asset_usage,
        llm_backend_readiness=llm_backend_readiness,
        benchmark_coverage=benchmark_coverage,
        benchmark_coverage_repaired=benchmark_coverage_repaired,
        cloud_handoff_validation=cloud_handoff_validation,
        agent_trace=agent_trace,
        ai_contribution=ai_contribution,
        candidate_judge=candidate_judge,
        manual_fields=manual_fields,
    )
    technical_ready = all(
        item.status == "pass"
        for item in checklist
        if item.owner in {"Codex", "Codex/参赛者"} and not item.item.startswith("项目书个人")
    ) and bool((project_book_audit or {}).get("technical_content_ready"))
    manual_required = any(item.status == "manual_required" for item in checklist)
    status = "ready_to_send" if technical_ready and not manual_required else "needs_personal_info"
    if not technical_ready:
        status = "needs_technical_work"

    cloud_commands = command_lines((cloud_handoff or {}).get("commands", []))
    project_book_path = (project_book_audit or {}).get("selected_path")
    attachments = [
        {
            "label": "项目书初稿",
            "path": project_book_path,
            "required": True,
            "exists": bool(project_book_path and Path(str(project_book_path)).exists()),
        },
        {
            "label": "NPU云端交接包",
            "path": (cloud_handoff or {}).get("archive_path"),
            "required": True,
            "exists": bool((cloud_handoff or {}).get("archive_path") and Path(str((cloud_handoff or {}).get("archive_path"))).exists()),
            "sha256": (cloud_handoff or {}).get("archive_sha256"),
        },
        {
            "label": "开发计划审计",
            "path": str(root / "outputs" / "reports" / "development_plan_audit.md"),
            "required": True,
            "exists": (root / "outputs" / "reports" / "development_plan_audit.md").exists(),
        },
        {
            "label": "NPU云端交接包上传前自检",
            "path": str(root / "outputs" / "reports" / "npu_cloud_handoff_validation.md"),
            "required": True,
            "exists": (root / "outputs" / "reports" / "npu_cloud_handoff_validation.md").exists(),
        },
        {
            "label": "P0 readiness报告",
            "path": str(root / "outputs" / "reports" / "p0_readiness.md"),
            "required": True,
            "exists": (root / "outputs" / "reports" / "p0_readiness.md").exists(),
        },
        {
            "label": "AI资产使用报告",
            "path": str(root / "outputs" / "reports" / "ai_asset_usage.md"),
            "required": False,
            "exists": (root / "outputs" / "reports" / "ai_asset_usage.md").exists(),
        },
        {
            "label": "Agent Trace/RAG过程证据报告",
            "path": str(root / "outputs" / "reports" / "agent_trace.md"),
            "required": False,
            "exists": (root / "outputs" / "reports" / "agent_trace.md").exists(),
        },
        {
            "label": "AI贡献/消融准备报告",
            "path": str(root / "outputs" / "reports" / "ai_contribution.md"),
            "required": False,
            "exists": (root / "outputs" / "reports" / "ai_contribution.md").exists(),
        },
        {
            "label": "候选Judge/Profiler排序报告",
            "path": str(root / "outputs" / "reports" / "candidate_judge.md"),
            "required": False,
            "exists": (root / "outputs" / "reports" / "candidate_judge.md").exists(),
        },
        {
            "label": "模型API readiness报告",
            "path": str(root / "outputs" / "reports" / "llm_backend_readiness.md"),
            "required": False,
            "exists": (root / "outputs" / "reports" / "llm_backend_readiness.md").exists(),
        },
        {
            "label": "Benchmark静态生成覆盖报告",
            "path": str(root / "outputs" / "reports" / "benchmark_generation_coverage.md"),
            "required": False,
            "exists": (root / "outputs" / "reports" / "benchmark_generation_coverage.md").exists(),
        },
        {
            "label": "Benchmark修复组静态生成覆盖报告",
            "path": str(root / "outputs" / "reports" / "benchmark_generation_coverage_repaired.md"),
            "required": False,
            "exists": (root / "outputs" / "reports" / "benchmark_generation_coverage_repaired.md").exists(),
        },
        {
            "label": "云端官方流程计划",
            "path": str(root / "outputs" / "reports" / "npu_cloud_official_flow.md"),
            "required": False,
            "exists": (root / "outputs" / "reports" / "npu_cloud_official_flow.md").exists(),
        },
        {
            "label": "云端证据回传包",
            "path": str(root / "outputs" / "cloud_return" / "npu_cloud_evidence_bundle.tar.gz"),
            "required": False,
            "exists": (root / "outputs" / "cloud_return" / "npu_cloud_evidence_bundle.tar.gz").exists(),
        },
    ]

    final_gates = [
        {
            "stage": item.get("stage"),
            "requirement": item.get("requirement"),
            "detail": item.get("detail"),
        }
        for item in (development_audit or {}).get("final_gates_open", [])
    ]

    return {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": status,
        "ready_to_send": status == "ready_to_send",
        "technical_ready": technical_ready,
        "manual_required": manual_required,
        "manual_field_names": [name for name, value in manual_fields.items() if is_placeholder(value)],
        "competition": "CCF 开源创新大赛 MindSpore 赛道：基于 AI/Agent 的 NPU 算子自动生成",
        "project_title": "基于 RAG 与多 Agent 的昇腾 NPU 算子自动生成系统",
        "team": manual_fields,
        "resource_request": {
            "npu": requested_npu,
            "model_api": requested_model_api,
            "duration": requested_duration,
            "reason": (
                "本地环境只能完成静态校验、CPU fixture 和工程闭环；赛题正确性、性能、Pass@4、speedup_i "
                "和 fast_p 必须在真实昇腾 NPU 官方 runner 上验证。"
            ),
        },
        "evidence_summary": {
            "project_book_status": (project_book_audit or {}).get("status"),
            "project_book_submit_ready": bool((project_book_audit or {}).get("submit_ready")),
            "project_book_placeholder_count": (project_book_audit or {}).get("placeholder_count"),
            "p0_ready": bool((p0_readiness or {}).get("ready")),
            "p0_task_ids": (p0_readiness or {}).get("p0_task_ids", []),
            "ready_team_count": (p0_readiness or {}).get("ready_team_count"),
            "team_count": (p0_readiness or {}).get("team_count"),
            "cloud_handoff_status": (cloud_handoff or {}).get("status"),
            "cloud_handoff_archive": (cloud_handoff or {}).get("archive_path"),
            "cloud_handoff_sha256": (cloud_handoff or {}).get("archive_sha256"),
            "cloud_handoff_validation_status": (cloud_handoff_validation or {}).get("status"),
            "cloud_handoff_validation_checked_count": ((cloud_handoff_validation or {}).get("file_verification") or {}).get("checked_file_count"),
            "development_final_gate_open_count": ((development_audit or {}).get("summary") or {}).get("final_gate_open_count"),
            "development_can_mark_goal_complete": ((development_audit or {}).get("summary") or {}).get("can_mark_goal_complete"),
            "ai_asset_reference_count": (ai_asset_usage or {}).get("reference_count"),
            "ai_asset_coverage": (ai_asset_usage or {}).get("referenced_asset_index_rate"),
            "agent_trace_status": (agent_trace or {}).get("status"),
            "agent_trace_case_count": (agent_trace or {}).get("case_count"),
            "agent_trace_record_count": (agent_trace or {}).get("record_count"),
            "agent_trace_retrieved_asset_count": (agent_trace or {}).get("retrieved_asset_count"),
            "agent_trace_repair_record_count": (agent_trace or {}).get("repair_record_count"),
            "ai_contribution_status": (ai_contribution or {}).get("status"),
            "ai_contribution_local_ready": (ai_contribution or {}).get("local_process_evidence_ready"),
            "ai_contribution_competition_metric_allowed": (ai_contribution or {}).get("competition_metric_allowed"),
            "candidate_judge_status": (candidate_judge or {}).get("status"),
            "candidate_judge_evidence_level": (candidate_judge or {}).get("evidence_level"),
            "candidate_judge_selected_correct_rate": (candidate_judge or {}).get("selected_correct_rate"),
            "candidate_judge_selected_fast_rate": (candidate_judge or {}).get("selected_fast_rate"),
            "candidate_judge_total_selected_weighted_score": (candidate_judge or {}).get("total_selected_weighted_score"),
            "candidate_judge_mean_selected_weighted_score": (candidate_judge or {}).get("mean_selected_weighted_score"),
            "llm_readiness_status": (llm_backend_readiness or {}).get("status"),
            "llm_config_complete": (llm_backend_readiness or {}).get("config_complete"),
            "llm_backend_verified_for_competition": (llm_backend_readiness or {}).get("backend_verified_for_competition"),
            "benchmark_coverage_ready": (benchmark_coverage or {}).get("coverage_ready"),
            "benchmark_template_covered_count": (benchmark_coverage or {}).get("template_covered_count"),
            "benchmark_manifest_task_count": (benchmark_coverage or {}).get("manifest_task_count"),
            "benchmark_repaired_coverage_ready": (benchmark_coverage_repaired or {}).get("coverage_ready"),
            "benchmark_repaired_selected_count": (benchmark_coverage_repaired or {}).get("candidate_group_selected_count"),
            "benchmark_repaired_selected_source": (benchmark_coverage_repaired or {}).get("candidate_group_selected_source"),
            "benchmark_repaired_manifest_task_count": (benchmark_coverage_repaired or {}).get("manifest_task_count"),
        },
        "open_final_gates": final_gates,
        "cloud_commands": cloud_commands,
        "attachments": attachments,
        "checklist": [item.to_dict() for item in checklist],
        "npu_score_boundary": (
            "申请包证明项目已具备上云验证准备；它不是比赛成绩。只有真实昇腾 NPU 官方 runner 输出才能作为正确性和性能证据。"
        ),
    }


def render_email_draft(payload: dict[str, Any]) -> str:
    team = payload.get("team", {})
    evidence = payload.get("evidence_summary", {})
    p0_tasks = evidence.get("p0_task_ids", [])
    commands = payload.get("cloud_commands", [])
    subject = "【资源申请】MindSpore赛道 NPU算子自动生成项目昇腾NPU云资源与模型API申请"
    lines = [
        f"# Email Draft",
        "",
        f"Subject: {subject}",
        "",
        "尊敬的赛事组老师：",
        "",
        "您好！我们拟参加 CCF 开源创新大赛 MindSpore 赛道“基于 AI/Agent 的 NPU 算子自动生成”赛题，项目名称为“基于 RAG 与多 Agent 的昇腾 NPU 算子自动生成系统”。",
        "",
        "为完成赛题要求中的真实正确性验证、性能验证和 Pass@4 指标统计，现申请昇腾 NPU 云资源及模型 API 资源。",
        "",
        "## 申请信息",
        "",
        f"- 团队名称：{team.get('team_name')}",
        f"- 联系人：{team.get('contact_name')}",
        f"- 联系邮箱：{team.get('contact_email')}",
        f"- 学校/单位：{team.get('affiliation')}",
        f"- 项目仓库：{team.get('gitlink_repo')}",
        "",
        "## 已完成准备",
        "",
        f"- 项目书技术内容状态：{evidence.get('project_book_status')}，待补个人/团队信息数量：{evidence.get('project_book_placeholder_count')}",
        f"- P0候选组上云前就绪：{evidence.get('p0_ready')}，队伍就绪数：{evidence.get('ready_team_count')}/{evidence.get('team_count')}",
        f"- P0任务：{', '.join(p0_tasks)}",
        f"- 云端交接包：{evidence.get('cloud_handoff_archive')}",
        f"- 交接包 SHA256：{evidence.get('cloud_handoff_sha256')}",
        f"- 交接包上传前自检：{evidence.get('cloud_handoff_validation_status')}，checked_file_count={evidence.get('cloud_handoff_validation_checked_count')}",
        f"- AI资产引用数：{evidence.get('ai_asset_reference_count')}，覆盖率：{evidence.get('ai_asset_coverage')}",
        f"- Agent Trace/RAG过程证据：{evidence.get('agent_trace_status')}，cases={evidence.get('agent_trace_case_count')}，records={evidence.get('agent_trace_record_count')}，retrieved_assets={evidence.get('agent_trace_retrieved_asset_count')}，repairs={evidence.get('agent_trace_repair_record_count')}",
        f"- AI贡献/消融准备：{evidence.get('ai_contribution_status')}，local_ready={evidence.get('ai_contribution_local_ready')}，competition_metric_allowed={evidence.get('ai_contribution_competition_metric_allowed')}",
        f"- 候选Judge/Profiler排序：{evidence.get('candidate_judge_status')}，evidence_level={evidence.get('candidate_judge_evidence_level')}，selected_correct_rate={evidence.get('candidate_judge_selected_correct_rate')}，selected_fast_rate={evidence.get('candidate_judge_selected_fast_rate')}，task_best_weighted_score={evidence.get('candidate_judge_total_selected_weighted_score')}",
        f"- 模型API readiness：{evidence.get('llm_readiness_status')}，config_complete={evidence.get('llm_config_complete')}，verified={evidence.get('llm_backend_verified_for_competition')}",
        f"- Benchmark静态生成覆盖：{evidence.get('benchmark_template_covered_count')}/{evidence.get('benchmark_manifest_task_count')}，coverage_ready={evidence.get('benchmark_coverage_ready')}",
        f"- Benchmark修复组静态生成覆盖：{evidence.get('benchmark_repaired_selected_count')}/{evidence.get('benchmark_repaired_manifest_task_count')}，coverage_ready={evidence.get('benchmark_repaired_coverage_ready')}，source={evidence.get('benchmark_repaired_selected_source')}",
        "",
        "## 资源用途",
        "",
        f"- NPU资源：{payload.get('resource_request', {}).get('npu')}",
        f"- 模型API：{payload.get('resource_request', {}).get('model_api')}",
        f"- 预计周期：{payload.get('resource_request', {}).get('duration')}",
        "",
        "## 计划运行命令",
        "",
    ]
    for command in commands[:10]:
        lines.append(f"- `{command}`")
    lines.extend(
        [
            "",
            "我们会严格区分本地 dry-run/CPU fixture 与真实 NPU runner 结果，只有真实昇腾 NPU 上产生的官方 runner JSON 会用于比赛正确性和性能指标。",
            "",
            "烦请协助开通资源。谢谢！",
            "",
            f"{team.get('contact_name')}",
            "",
        ]
    )
    return "\n".join(lines)


def render_submission_checklist(payload: dict[str, Any]) -> str:
    lines = [
        "# Resource/API Application Checklist",
        "",
        f"- status: `{payload.get('status')}`",
        f"- ready_to_send: `{payload.get('ready_to_send')}`",
        f"- technical_ready: `{payload.get('technical_ready')}`",
        f"- manual_required: `{payload.get('manual_required')}`",
        f"- manual_field_names: `{payload.get('manual_field_names', [])}`",
        "",
        "## Checklist",
        "",
        "| item | status | owner | detail |",
        "| --- | --- | --- | --- |",
    ]
    for item in payload.get("checklist", []):
        detail = str(item.get("detail", "")).replace("|", "\\|")
        lines.append(f"| {item.get('item')} | `{item.get('status')}` | {item.get('owner')} | {detail} |")

    lines.extend(["", "## Attachments", "", "| label | required | exists | path |", "| --- | --- | --- | --- |"])
    for attachment in payload.get("attachments", []):
        lines.append(
            f"| {attachment.get('label')} | {attachment.get('required')} | {attachment.get('exists')} | `{attachment.get('path')}` |"
        )

    lines.extend(["", "## Open Final Gates", ""])
    open_gates = payload.get("open_final_gates", [])
    if not open_gates:
        lines.append("- none")
    else:
        for gate in open_gates:
            lines.append(f"- `{gate.get('stage')}` {gate.get('requirement')}: {gate.get('detail')}")

    lines.extend(["", f"> {payload.get('npu_score_boundary')}", ""])
    return "\n".join(lines)


def render_application_summary(payload: dict[str, Any]) -> str:
    evidence = payload.get("evidence_summary", {})
    lines = [
        "# Resource/API Application Package",
        "",
        f"- status: `{payload.get('status')}`",
        f"- ready_to_send: `{payload.get('ready_to_send')}`",
        f"- technical_ready: `{payload.get('technical_ready')}`",
        f"- manual_required: `{payload.get('manual_required')}`",
        f"- competition: {payload.get('competition')}",
        f"- project_title: {payload.get('project_title')}",
        "",
        "## Resource Request",
        "",
        f"- NPU: {payload.get('resource_request', {}).get('npu')}",
        f"- Model API: {payload.get('resource_request', {}).get('model_api')}",
        f"- Duration: {payload.get('resource_request', {}).get('duration')}",
        "",
        "## Evidence Summary",
        "",
        f"- project_book_status: `{evidence.get('project_book_status')}`",
        f"- project_book_submit_ready: `{evidence.get('project_book_submit_ready')}`",
        f"- project_book_placeholder_count: {evidence.get('project_book_placeholder_count')}",
        f"- p0_ready: `{evidence.get('p0_ready')}`",
        f"- ready_team_count: {evidence.get('ready_team_count')}/{evidence.get('team_count')}",
        f"- cloud_handoff_status: `{evidence.get('cloud_handoff_status')}`",
        f"- cloud_handoff_archive: `{evidence.get('cloud_handoff_archive')}`",
        f"- cloud_handoff_sha256: `{evidence.get('cloud_handoff_sha256')}`",
        f"- cloud_handoff_validation_status: `{evidence.get('cloud_handoff_validation_status')}`",
        f"- cloud_handoff_validation_checked_count: {evidence.get('cloud_handoff_validation_checked_count')}",
        f"- development_final_gate_open_count: {evidence.get('development_final_gate_open_count')}",
        f"- ai_asset_reference_count: {evidence.get('ai_asset_reference_count')}",
        f"- agent_trace_status: `{evidence.get('agent_trace_status')}`",
        f"- agent_trace_case_count: {evidence.get('agent_trace_case_count')}",
        f"- agent_trace_record_count: {evidence.get('agent_trace_record_count')}",
        f"- agent_trace_retrieved_asset_count: {evidence.get('agent_trace_retrieved_asset_count')}",
        f"- agent_trace_repair_record_count: {evidence.get('agent_trace_repair_record_count')}",
        f"- ai_contribution_status: `{evidence.get('ai_contribution_status')}`",
        f"- ai_contribution_local_ready: `{evidence.get('ai_contribution_local_ready')}`",
        f"- ai_contribution_competition_metric_allowed: `{evidence.get('ai_contribution_competition_metric_allowed')}`",
        f"- candidate_judge_status: `{evidence.get('candidate_judge_status')}`",
        f"- candidate_judge_evidence_level: `{evidence.get('candidate_judge_evidence_level')}`",
        f"- candidate_judge_selected_correct_rate: {evidence.get('candidate_judge_selected_correct_rate')}",
        f"- candidate_judge_selected_fast_rate: {evidence.get('candidate_judge_selected_fast_rate')}",
        f"- candidate_judge_total_selected_weighted_score: {evidence.get('candidate_judge_total_selected_weighted_score')}",
        f"- candidate_judge_mean_selected_weighted_score: {evidence.get('candidate_judge_mean_selected_weighted_score')}",
        f"- llm_readiness_status: `{evidence.get('llm_readiness_status')}`",
        f"- llm_config_complete: `{evidence.get('llm_config_complete')}`",
        f"- llm_backend_verified_for_competition: `{evidence.get('llm_backend_verified_for_competition')}`",
        f"- benchmark_coverage_ready: `{evidence.get('benchmark_coverage_ready')}`",
        f"- benchmark_template_covered_count: {evidence.get('benchmark_template_covered_count')}/{evidence.get('benchmark_manifest_task_count')}",
        f"- benchmark_repaired_coverage_ready: `{evidence.get('benchmark_repaired_coverage_ready')}`",
        f"- benchmark_repaired_selected_count: {evidence.get('benchmark_repaired_selected_count')}/{evidence.get('benchmark_repaired_manifest_task_count')}",
        f"- benchmark_repaired_selected_source: `{evidence.get('benchmark_repaired_selected_source')}`",
        "",
        "## Next Manual Steps",
        "",
    ]
    manual_fields = payload.get("manual_field_names", [])
    if manual_fields:
        for field in manual_fields:
            lines.append(f"- Fill `{field}` before sending the email/application.")
    else:
        lines.append("- Manual fields are filled; perform a final human review before sending.")
    lines.extend(["", f"> {payload.get('npu_score_boundary')}", ""])
    return "\n".join(lines)
