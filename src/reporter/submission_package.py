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
class SubmissionAuditItem:
    category: str
    requirement: str
    status: str
    evidence: str
    detail: str
    blocks_replay: bool = True
    blocks_final: bool = True

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def load_json_if_exists(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    with path.open("r", encoding="utf-8-sig") as handle:
        try:
            return json.load(handle)
        except json.JSONDecodeError:
            return None


def read_text_if_exists(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig") if path.exists() else ""


def rel_exists(root: Path, relative_path: str) -> bool:
    return (root / relative_path).exists()


def existing_count(root: Path, paths: list[str]) -> int:
    return sum(1 for path in paths if rel_exists(root, path))


def all_exist(root: Path, paths: list[str]) -> bool:
    return existing_count(root, paths) == len(paths)


def skill_count(root: Path) -> int:
    skills_dir = root / "skills"
    if not skills_dir.exists():
        return 0
    return sum(1 for path in skills_dir.rglob("SKILL.md") if path.is_file())


def prompt_count(root: Path) -> int:
    prompts_dir = root / "prompts"
    if not prompts_dir.exists():
        return 0
    return sum(1 for path in prompts_dir.rglob("*") if path.is_file() and path.suffix.lower() in {".md", ".txt"})


def validation_pass_count(stage_preflight: dict[str, Any] | None, prefix: str) -> int:
    if not stage_preflight:
        return 0
    return sum(
        1
        for command in stage_preflight.get("commands", [])
        if str(command.get("name", "")).startswith(prefix) and command.get("passed") is True
    )


def default_report_payloads(root: Path) -> dict[str, dict[str, Any] | None]:
    reports = root / "outputs" / "reports"
    return {
        "development_audit": load_json_if_exists(reports / "development_plan_audit.json"),
        "stage_preflight": load_json_if_exists(reports / "stage_a_preflight.json"),
        "benchmark_coverage": load_json_if_exists(reports / "benchmark_generation_coverage.json"),
        "benchmark_coverage_repaired": load_json_if_exists(reports / "benchmark_generation_coverage_repaired.json"),
        "agent_trace": load_json_if_exists(reports / "agent_trace.json"),
        "ai_asset_usage": load_json_if_exists(reports / "ai_asset_usage.json"),
        "ai_contribution": load_json_if_exists(reports / "ai_contribution.json"),
        "candidate_judge": load_json_if_exists(reports / "candidate_judge.json"),
        "npu_cloud_verification": load_json_if_exists(reports / "npu_cloud_result_verification.json"),
        "cloud_evidence_promotion": load_json_if_exists(reports / "cloud_evidence_promotion.json"),
        "cloud_handoff_validation": load_json_if_exists(reports / "npu_cloud_handoff_validation.json"),
        "project_book_audit": load_json_if_exists(reports / "project_book_audit.json"),
        "project_profile_validation": load_json_if_exists(reports / "project_profile_validation.json"),
        "resource_application": load_json_if_exists(
            root / "outputs" / "resource_application" / "resource_application_package.json"
        ),
    }


def build_submission_package_audit(
    *,
    root: Path,
    development_audit: dict[str, Any] | None = None,
    stage_preflight: dict[str, Any] | None = None,
    benchmark_coverage: dict[str, Any] | None = None,
    benchmark_coverage_repaired: dict[str, Any] | None = None,
    agent_trace: dict[str, Any] | None = None,
    ai_asset_usage: dict[str, Any] | None = None,
    ai_contribution: dict[str, Any] | None = None,
    candidate_judge: dict[str, Any] | None = None,
    npu_cloud_verification: dict[str, Any] | None = None,
    cloud_evidence_promotion: dict[str, Any] | None = None,
    cloud_handoff_validation: dict[str, Any] | None = None,
    project_book_audit: dict[str, Any] | None = None,
    project_profile_validation: dict[str, Any] | None = None,
    resource_application: dict[str, Any] | None = None,
) -> dict[str, Any]:
    defaults = default_report_payloads(root)
    development_audit = development_audit if development_audit is not None else defaults["development_audit"]
    stage_preflight = stage_preflight if stage_preflight is not None else defaults["stage_preflight"]
    benchmark_coverage = benchmark_coverage if benchmark_coverage is not None else defaults["benchmark_coverage"]
    benchmark_coverage_repaired = (
        benchmark_coverage_repaired
        if benchmark_coverage_repaired is not None
        else defaults["benchmark_coverage_repaired"]
    )
    agent_trace = agent_trace if agent_trace is not None else defaults["agent_trace"]
    ai_asset_usage = ai_asset_usage if ai_asset_usage is not None else defaults["ai_asset_usage"]
    ai_contribution = ai_contribution if ai_contribution is not None else defaults["ai_contribution"]
    candidate_judge = candidate_judge if candidate_judge is not None else defaults["candidate_judge"]
    npu_cloud_verification = (
        npu_cloud_verification if npu_cloud_verification is not None else defaults["npu_cloud_verification"]
    )
    cloud_evidence_promotion = (
        cloud_evidence_promotion
        if cloud_evidence_promotion is not None
        else defaults["cloud_evidence_promotion"]
    )
    cloud_handoff_validation = (
        cloud_handoff_validation
        if cloud_handoff_validation is not None
        else defaults["cloud_handoff_validation"]
    )
    project_book_audit = project_book_audit if project_book_audit is not None else defaults["project_book_audit"]
    project_profile_validation = (
        project_profile_validation
        if project_profile_validation is not None
        else defaults["project_profile_validation"]
    )
    resource_application = (
        resource_application if resource_application is not None else defaults["resource_application"]
    )

    items: list[SubmissionAuditItem] = []

    agent_files = [
        "src/agents/planner.py",
        "src/agents/retriever.py",
        "src/agents/coder.py",
        "src/agents/fixer.py",
        "src/agents/repair_generator.py",
    ]
    agent_file_count = existing_count(root, agent_files)
    items.append(
        SubmissionAuditItem(
            category="code",
            requirement="可运行 Agent 核心代码齐备",
            status=STATUS_COMPLETE if agent_file_count == len(agent_files) else STATUS_MISSING,
            evidence="src/agents/",
            detail=f"agent_file_count={agent_file_count}/{len(agent_files)}",
        )
    )

    benchmark_paths = [
        "data/benchmark_manifest.json",
        ".external/akg/akg_agents/benchmark/akg_kernels_bench_lite",
        "docs/benchmark_notes",
    ]
    benchmark_count = existing_count(root, benchmark_paths)
    items.append(
        SubmissionAuditItem(
            category="benchmark",
            requirement="官方 lite Benchmark manifest 与说明材料齐备",
            status=STATUS_COMPLETE if benchmark_count == len(benchmark_paths) else STATUS_MISSING,
            evidence="data/benchmark_manifest.json + .external/akg/... + docs/benchmark_notes/",
            detail=f"benchmark_artifacts={benchmark_count}/{len(benchmark_paths)}",
        )
    )

    prompts = prompt_count(root)
    skills = skill_count(root)
    items.append(
        SubmissionAuditItem(
            category="ai_assets",
            requirement="Prompt 与 SKILL.md 技能资产可提交",
            status=STATUS_COMPLETE if prompts > 0 and skills > 0 else STATUS_MISSING,
            evidence="prompts/ + skills/",
            detail=f"prompt_file_count={prompts} skill_file_count={skills}",
        )
    )

    base_packages = [f"outputs/submissions/rag_agent_cand{index}.tar.gz" for index in range(1, 5)]
    repaired_packages = [
        f"outputs/submissions/rag_agent_repaired_group_cand{index}.tar.gz" for index in range(1, 5)
    ]
    package_paths = base_packages + repaired_packages
    package_count = existing_count(root, package_paths)
    items.append(
        SubmissionAuditItem(
            category="submissions",
            requirement="Pass@4 base/repaired 候选组提交包齐备",
            status=STATUS_COMPLETE if package_count == len(package_paths) else STATUS_MISSING,
            evidence="outputs/submissions/rag_agent_cand*.tar.gz + rag_agent_repaired_group_cand*.tar.gz",
            detail=f"submission_package_count={package_count}/{len(package_paths)}",
        )
    )

    base_validation_count = validation_pass_count(stage_preflight, "validate:rag_agent_cand")
    repaired_validation_count = validation_pass_count(stage_preflight, "validate:rag_agent_repaired_group")
    preflight_passed = bool((stage_preflight or {}).get("passed"))
    base_coverage_ready = bool((benchmark_coverage or {}).get("coverage_ready"))
    repaired_coverage_ready = bool((benchmark_coverage_repaired or {}).get("coverage_ready"))
    static_gate_ready = preflight_passed and base_coverage_ready and repaired_coverage_ready and repaired_validation_count >= 4
    items.append(
        SubmissionAuditItem(
            category="submissions",
            requirement="候选提交包通过本地静态覆盖与静态校验门禁",
            status=STATUS_COMPLETE if static_gate_ready else (STATUS_PARTIAL if stage_preflight else STATUS_MISSING),
            evidence="outputs/reports/stage_a_preflight.json",
            detail=(
                f"preflight_passed={preflight_passed} "
                f"base_coverage_ready={base_coverage_ready} "
                f"repaired_coverage_ready={repaired_coverage_ready} "
                f"base_validation_count={base_validation_count} "
                f"repaired_validation_count={repaired_validation_count}"
            ),
        )
    )

    handoff_exists = rel_exists(root, "outputs/cloud_handoff/npu_cloud_handoff.tar.gz")
    handoff_valid = (cloud_handoff_validation or {}).get("status") == "valid"
    items.append(
        SubmissionAuditItem(
            category="cloud_handoff",
            requirement="NPU 云端交接包与上传前自检齐备",
            status=STATUS_COMPLETE if handoff_exists and handoff_valid else STATUS_PARTIAL,
            evidence="outputs/cloud_handoff/npu_cloud_handoff.tar.gz + outputs/reports/npu_cloud_handoff_validation.json",
            detail=(
                f"handoff_exists={handoff_exists} "
                f"handoff_validation_status={(cloud_handoff_validation or {}).get('status')}"
            ),
        )
    )

    required_reports = [
        "outputs/reports/development_plan_audit.json",
        "outputs/reports/stage_a_preflight.json",
        "outputs/reports/benchmark_generation_coverage.json",
        "outputs/reports/benchmark_generation_coverage_repaired.json",
        "outputs/reports/agent_trace.json",
        "outputs/reports/ai_asset_usage.json",
        "outputs/reports/ai_contribution.json",
        "outputs/reports/candidate_judge.json",
        "outputs/reports/npu_cloud_result_verification.json",
        "outputs/reports/cloud_evidence_promotion.json",
    ]
    report_count = existing_count(root, required_reports)
    report_payloads_ready = all(
        [
            bool((benchmark_coverage or {}).get("coverage_ready")),
            bool((benchmark_coverage_repaired or {}).get("coverage_ready")),
            (agent_trace or {}).get("status") == STATUS_COMPLETE,
            int((ai_asset_usage or {}).get("reference_count", 0) or 0) > 0,
            bool((ai_contribution or {}).get("local_process_evidence_ready")),
            (candidate_judge or {}).get("status") == STATUS_COMPLETE,
        ]
    )
    items.append(
        SubmissionAuditItem(
            category="reports",
            requirement="复赛验证与 AI 证据报告齐备",
            status=STATUS_COMPLETE
            if report_count == len(required_reports) and report_payloads_ready
            else (STATUS_PARTIAL if report_count > 0 else STATUS_MISSING),
            evidence="outputs/reports/*.json",
            detail=f"required_report_count={report_count}/{len(required_reports)} payloads_ready={report_payloads_ready}",
        )
    )

    docs = [
        "README.md",
        "docs/reproduction.md",
        "docs/npu_cloud_runbook.md",
        "docs/technical_design.md",
        "docs/demo_script.md",
        "docs/defense_qa.md",
        "docs/presentation/index.html",
    ]
    docs_count = existing_count(root, docs)
    items.append(
        SubmissionAuditItem(
            category="docs",
            requirement="README、复现说明、技术设计、Demo、PPT 与答辩问答齐备",
            status=STATUS_COMPLETE if docs_count == len(docs) else STATUS_MISSING,
            evidence="README.md + docs/",
            detail=f"doc_artifact_count={docs_count}/{len(docs)}",
        )
    )

    project_book_exists = rel_exists(root, "CCF开源创新大赛-MindSpore赛道项目书_初稿.docx") or rel_exists(
        root,
        "CCF开源创新大赛-MindSpore赛道项目书.docx",
    )
    project_book_technical_ready = bool((project_book_audit or {}).get("technical_content_ready"))
    items.append(
        SubmissionAuditItem(
            category="project_book",
            requirement="项目书技术内容覆盖赛题要求",
            status=STATUS_COMPLETE
            if project_book_exists and project_book_technical_ready
            else (STATUS_PARTIAL if project_book_exists else STATUS_MISSING),
            evidence="CCF开源创新大赛-MindSpore赛道项目书_初稿.docx + outputs/reports/project_book_audit.json",
            detail=(
                f"project_book_exists={project_book_exists} "
                f"technical_content_ready={project_book_technical_ready} "
                f"submit_ready={(project_book_audit or {}).get('submit_ready')} "
                f"placeholder_count={(project_book_audit or {}).get('placeholder_count')}"
            ),
        )
    )

    resource_package_exists = all_exist(
        root,
        [
            "outputs/resource_application/resource_application_package.json",
            "outputs/resource_application/resource_application_package.md",
            "outputs/resource_application/email_draft.md",
            "outputs/resource_application/submission_checklist.md",
        ],
    )
    resource_technical_ready = bool((resource_application or {}).get("technical_ready"))
    items.append(
        SubmissionAuditItem(
            category="resource_application",
            requirement="资源/API 申请包技术材料齐备",
            status=STATUS_COMPLETE
            if resource_package_exists and resource_technical_ready
            else (STATUS_PARTIAL if resource_package_exists else STATUS_MISSING),
            evidence="outputs/resource_application/",
            detail=(
                f"resource_package_exists={resource_package_exists} "
                f"technical_ready={resource_technical_ready} "
                f"manual_required={(resource_application or {}).get('manual_required')}"
            ),
        )
    )

    manual_ready = bool((project_book_audit or {}).get("submit_ready")) and not bool(
        (resource_application or {}).get("manual_required")
    ) and bool((project_profile_validation or {}).get("ready_to_generate_application"))
    items.append(
        SubmissionAuditItem(
            category="manual_fields",
            requirement="团队、联系人、邮箱、单位和 GitLink 仓库等人工字段已补齐",
            status=STATUS_COMPLETE if manual_ready else STATUS_PARTIAL,
            evidence="outputs/reports/project_profile_validation.json + outputs/resource_application/resource_application_package.json",
            detail=(
                f"project_book_submit_ready={(project_book_audit or {}).get('submit_ready')} "
                f"profile_status={(project_profile_validation or {}).get('status')} "
                f"resource_manual_required={(resource_application or {}).get('manual_required')} "
                f"manual_fields={(resource_application or {}).get('manual_field_names')}"
            ),
            blocks_replay=False,
            blocks_final=True,
        )
    )

    cloud_accepted = bool((npu_cloud_verification or {}).get("accepted_for_competition_metrics"))
    promotion_allowed = bool((cloud_evidence_promotion or {}).get("official_metric_allowed"))
    real_metric_ready = cloud_accepted and promotion_allowed
    items.append(
        SubmissionAuditItem(
            category="real_npu_evidence",
            requirement="真实昇腾 NPU 官方 runner 指标已验收并允许进入正式口径",
            status=STATUS_COMPLETE if real_metric_ready else STATUS_EXTERNAL_REQUIRED,
            evidence="outputs/reports/npu_cloud_result_verification.json + outputs/reports/cloud_evidence_promotion.json",
            detail=(
                f"accepted_for_competition_metrics={cloud_accepted} "
                f"official_metric_allowed={promotion_allowed} "
                f"verification_status={(npu_cloud_verification or {}).get('status')} "
                f"promotion_status={(cloud_evidence_promotion or {}).get('status')}"
            ),
            blocks_replay=False,
            blocks_final=True,
        )
    )

    promotion_status = (cloud_evidence_promotion or {}).get("status")
    safe_promotion_boundary = promotion_status in {"refused_weak_evidence", "dry_run_ready", "promoted"}
    development_gate_count = int((development_audit or {}).get("summary", {}).get("final_gate_open_count", 0) or 0)
    items.append(
        SubmissionAuditItem(
            category="evidence_boundary",
            requirement="报告中区分本地 fixture、弱证据与真实 NPU 正式指标",
            status=STATUS_COMPLETE if safe_promotion_boundary and npu_cloud_verification else STATUS_PARTIAL,
            evidence="outputs/reports/cloud_evidence_promotion.json + outputs/reports/development_plan_audit.json",
            detail=(
                f"promotion_status={promotion_status} "
                f"development_final_gate_open_count={development_gate_count} "
                f"verification_status={(npu_cloud_verification or {}).get('status')}"
            ),
        )
    )

    counts = Counter(item.status for item in items)
    replay_blockers = [item.to_dict() for item in items if item.blocks_replay and item.status != STATUS_COMPLETE]
    final_blockers = [item.to_dict() for item in items if item.blocks_final and item.status != STATUS_COMPLETE]
    external_items = [item.to_dict() for item in items if item.status == STATUS_EXTERNAL_REQUIRED]
    manual_items = [
        item.to_dict()
        for item in items
        if item.category == "manual_fields" and item.status != STATUS_COMPLETE
    ]
    replay_package_ready = not replay_blockers
    final_submission_ready = replay_package_ready and not final_blockers
    if final_submission_ready:
        status = "final_ready"
    elif replay_package_ready:
        status = "replay_ready_external_or_manual_pending"
    else:
        status = "incomplete"

    payload = {
        "status": status,
        "summary": {
            "item_count": len(items),
            "counts_by_status": dict(sorted(counts.items())),
            "replay_blocker_count": len(replay_blockers),
            "final_blocker_count": len(final_blockers),
            "external_required_count": len(external_items),
            "manual_required_count": len(manual_items),
            "replay_package_ready": replay_package_ready,
            "final_submission_ready": final_submission_ready,
        },
        "items": [item.to_dict() for item in items],
        "replay_blockers": replay_blockers,
        "final_blockers": final_blockers,
        "external_required_items": external_items,
        "manual_required_items": manual_items,
        "claim_boundary": (
            "This audit checks whether the replayable semifinal package is assembled. "
            "It does not convert local fixture, dry-run, or weak cloud evidence into official competition metrics."
        ),
    }
    return payload


def render_submission_package_markdown(payload: dict[str, Any]) -> str:
    summary = payload.get("summary", {})
    lines = [
        "# Submission Package Audit",
        "",
        "## Summary",
        "",
        f"- status: `{payload.get('status')}`",
        f"- item_count: {summary.get('item_count', 0)}",
        f"- counts_by_status: `{summary.get('counts_by_status', {})}`",
        f"- replay_package_ready: `{summary.get('replay_package_ready', False)}`",
        f"- final_submission_ready: `{summary.get('final_submission_ready', False)}`",
        f"- replay_blocker_count: {summary.get('replay_blocker_count', 0)}",
        f"- final_blocker_count: {summary.get('final_blocker_count', 0)}",
        f"- external_required_count: {summary.get('external_required_count', 0)}",
        f"- manual_required_count: {summary.get('manual_required_count', 0)}",
        "",
        "> Official correctness/performance claims require accepted real Ascend NPU runner evidence.",
        "",
        "## Items",
        "",
        "| category | requirement | status | replay | final | evidence | detail |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for item in payload.get("items", []):
        detail = str(item.get("detail", "")).replace("|", "\\|")
        lines.append(
            "| "
            f"`{item.get('category')}` | "
            f"{item.get('requirement')} | "
            f"`{item.get('status')}` | "
            f"`{item.get('blocks_replay')}` | "
            f"`{item.get('blocks_final')}` | "
            f"`{item.get('evidence')}` | "
            f"{detail} |"
        )

    lines.extend(["", "## Replay Blockers", ""])
    replay_blockers = payload.get("replay_blockers", [])
    if not replay_blockers:
        lines.append("- none")
    else:
        for blocker in replay_blockers:
            lines.append(f"- `{blocker.get('category')}` {blocker.get('requirement')}: {blocker.get('detail')}")

    lines.extend(["", "## Final Submission Blockers", ""])
    final_blockers = payload.get("final_blockers", [])
    if not final_blockers:
        lines.append("- none")
    else:
        for blocker in final_blockers:
            lines.append(f"- `{blocker.get('category')}` {blocker.get('requirement')}: {blocker.get('detail')}")

    lines.extend(["", f"> {payload.get('claim_boundary')}", ""])
    return "\n".join(lines)
