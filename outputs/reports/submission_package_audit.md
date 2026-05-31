# Submission Package Audit

## Summary

- status: `replay_ready_external_or_manual_pending`
- item_count: 13
- counts_by_status: `{'complete': 11, 'external_required': 1, 'partial': 1}`
- replay_package_ready: `True`
- final_submission_ready: `False`
- replay_blocker_count: 0
- final_blocker_count: 2
- external_required_count: 1
- manual_required_count: 1

> Official correctness/performance claims require accepted real Ascend NPU runner evidence.

## Items

| category | requirement | status | replay | final | evidence | detail |
| --- | --- | --- | --- | --- | --- | --- |
| `code` | 可运行 Agent 核心代码齐备 | `complete` | `True` | `True` | `src/agents/` | agent_file_count=5/5 |
| `benchmark` | 官方 lite Benchmark manifest 与说明材料齐备 | `complete` | `True` | `True` | `data/benchmark_manifest.json + .external/akg/... + docs/benchmark_notes/` | benchmark_artifacts=3/3 |
| `ai_assets` | Prompt 与 SKILL.md 技能资产可提交 | `complete` | `True` | `True` | `prompts/ + skills/` | prompt_file_count=4 skill_file_count=5 |
| `submissions` | Pass@4 base/repaired 候选组提交包齐备 | `complete` | `True` | `True` | `outputs/submissions/rag_agent_cand*.tar.gz + rag_agent_repaired_group_cand*.tar.gz` | submission_package_count=8/8 |
| `submissions` | 候选提交包通过本地静态覆盖与静态校验门禁 | `complete` | `True` | `True` | `outputs/reports/stage_a_preflight.json` | preflight_passed=True base_coverage_ready=True repaired_coverage_ready=True base_validation_count=0 repaired_validation_count=4 |
| `cloud_handoff` | NPU 云端交接包与上传前自检齐备 | `complete` | `True` | `True` | `outputs/cloud_handoff/npu_cloud_handoff.tar.gz + outputs/reports/npu_cloud_handoff_validation.json` | handoff_exists=True handoff_validation_status=valid |
| `reports` | 复赛验证与 AI 证据报告齐备 | `complete` | `True` | `True` | `outputs/reports/*.json` | required_report_count=10/10 payloads_ready=True |
| `docs` | README、复现说明、技术设计、Demo、PPT 与答辩问答齐备 | `complete` | `True` | `True` | `README.md + docs/` | doc_artifact_count=7/7 |
| `project_book` | 项目书技术内容覆盖赛题要求 | `complete` | `True` | `True` | `CCF开源创新大赛-MindSpore赛道项目书_初稿.docx + outputs/reports/project_book_audit.json` | project_book_exists=True technical_content_ready=True submit_ready=False placeholder_count=8 |
| `resource_application` | 资源/API 申请包技术材料齐备 | `complete` | `True` | `True` | `outputs/resource_application/` | resource_package_exists=True technical_ready=True manual_required=True |
| `manual_fields` | 团队、联系人、邮箱、单位和 GitLink 仓库等人工字段已补齐 | `partial` | `False` | `True` | `outputs/reports/project_profile_validation.json + outputs/resource_application/resource_application_package.json` | project_book_submit_ready=False profile_status=missing_profile resource_manual_required=True manual_fields=['team_name', 'contact_name', 'contact_email', 'affiliation', 'gitlink_repo'] |
| `real_npu_evidence` | 真实昇腾 NPU 官方 runner 指标已验收并允许进入正式口径 | `external_required` | `False` | `True` | `outputs/reports/npu_cloud_result_verification.json + outputs/reports/cloud_evidence_promotion.json` | accepted_for_competition_metrics=False official_metric_allowed=False verification_status=weak_or_local_evidence promotion_status=refused_weak_evidence |
| `evidence_boundary` | 报告中区分本地 fixture、弱证据与真实 NPU 正式指标 | `complete` | `True` | `True` | `outputs/reports/cloud_evidence_promotion.json + outputs/reports/development_plan_audit.json` | promotion_status=refused_weak_evidence development_final_gate_open_count=4 verification_status=weak_or_local_evidence |

## Replay Blockers

- none

## Final Submission Blockers

- `manual_fields` 团队、联系人、邮箱、单位和 GitLink 仓库等人工字段已补齐: project_book_submit_ready=False profile_status=missing_profile resource_manual_required=True manual_fields=['team_name', 'contact_name', 'contact_email', 'affiliation', 'gitlink_repo']
- `real_npu_evidence` 真实昇腾 NPU 官方 runner 指标已验收并允许进入正式口径: accepted_for_competition_metrics=False official_metric_allowed=False verification_status=weak_or_local_evidence promotion_status=refused_weak_evidence

> This audit checks whether the replayable semifinal package is assembled. It does not convert local fixture, dry-run, or weak cloud evidence into official competition metrics.
