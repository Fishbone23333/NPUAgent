# Development Plan Audit

## Summary

- check_count: 35
- counts_by_status: `{'complete': 30, 'external_required': 4, 'partial': 1}`
- final_gate_open_count: 4
- can_mark_goal_complete: `False`

## Checks

| stage | requirement | status | evidence | detail |
| --- | --- | --- | --- | --- |
| A | 开发计划已对齐赛题评分、AKG-first、Pass@4 和真实 NPU 边界 | `complete` | `开发计划.md` | 检查关键术语：AKG/AIKG-first、Pass@4、NPU 真实验证。 |
| A | 阶段 A 本地门禁通过 | `complete` | `outputs/reports/stage_a_preflight.json` | passed=True |
| A | repaired candidate group 四个提交包通过官方静态校验 | `complete` | `outputs/reports/stage_a_preflight.json` | passed_validations=4 |
| A | AI 资产使用证据可自动生成 | `complete` | `outputs/reports/ai_asset_usage.json` | reference_count=1446 coverage=0.88 |
| A | 本地候选组 Pass@4 汇总链路可用 | `complete` | `outputs/reports/project_status_report.json` | available=True task_count=2 npu_verified=False |
| B | 官方 runner correctness 细节可导入并保留 | `complete` | `outputs/metrics/imported_runner_runner_report_sample.json` | team_name=rule_based_agent candidate_count=2 correctness_detail_count=2 |
| B/E | 官方 Benchmark 静态生成覆盖达到全量 lite 任务 | `complete` | `outputs/reports/benchmark_generation_coverage.json` | status=complete manifest_task_count=13 template_covered_count=13 candidate_group_selected_count=13 teams_ready=True |
| B/E | repaired candidate group 静态生成覆盖达到全量 lite 任务 | `complete` | `outputs/reports/benchmark_generation_coverage_repaired.json` | status=complete manifest_task_count=13 candidate_group_selected_count=13 selected_source=teams.generated_cases teams_ready=True |
| B | 真实模型/LLM 代码生成后端接入并有候选元数据证据 | `partial` | `outputs/candidates/rag_agent_candidates.json + outputs/candidates/llm_agent_candidates.json` | candidate_source_counts={'rule_based_strategy_template': 52} llm_source_counts={'llm_fixture': 1} non_rule_sources={'llm_fixture': 1} verified_llm_count=0 |
| B/F | Agent Trace / RAG 过程证据报告可生成 | `complete` | `outputs/reports/agent_trace.json` | status=complete case_count=13 record_count=52 retrieved_asset_count=440 repair_record_count=3 |
| B/F | AI 贡献/消融准备报告可生成 | `complete` | `outputs/reports/ai_contribution.json` | status=ready_for_cloud_ablation local_process_evidence_ready=True competition_metric_allowed=False |
| B/E/F | 候选 Judge/Profiler 排序报告可生成 | `complete` | `outputs/reports/candidate_judge.json` | status=complete evidence_level=local_fixture_or_dry_run selected_correct_rate=1.0 selected_fast_rate=1.0 |
| E/F | 官方 speedup/tier 加权评分摘要可生成 | `complete` | `outputs/metrics/rag_agent_candidate_group_summary.json` | aggregation=candidate_group_task_best score=123.611 max=200.0 tiers=['t1'] |
| F | 复赛提交包/重放审计可生成并覆盖官方提交物 | `complete` | `outputs/reports/submission_package_audit.json` | status=replay_ready_external_or_manual_pending replay_package_ready=True final_submission_ready=False replay_blocker_count=0 external_required_count=1 manual_required_count=1 |
| B | 模型 API readiness/smoke-test 报告可生成 | `complete` | `outputs/reports/llm_backend_readiness.json` | status=missing_env backend=openai-compatible config_complete=False smoke_passed=False backend_verified_for_competition=False |
| B | 真实 LLM 上线前的 codegen 请求包可生成 | `complete` | `outputs/llm_codegen_tasks/TASK_PACKAGE_MANIFEST.json` | status=complete request_count=52 selected_case_count=13 candidate_count_per_case=4 |
| C/E | Fixer 输出可回流到 CoderAgent 形成 LLM 修复请求 | `complete` | `outputs/candidates/llm_repair_candidates.json` | backend=fixture record_count=1 suggestion_count=1 verified_llm_repair_count=0 repair_has_request=True |
| B | NPU 云端交接包可生成并包含 checksum manifest | `complete` | `outputs/cloud_handoff/npu_cloud_handoff/HANDOFF_MANIFEST.json` | status=complete file_count=491 |
| B | NPU 云端交接包上传前自检通过 | `complete` | `outputs/reports/npu_cloud_handoff_validation.json` | status=valid checked_file_count=491 missing_required=0 forbidden_present=0 |
| B | 资源/API 申请包已生成并标注人工补齐字段 | `complete` | `outputs/resource_application/resource_application_package.json` | status=needs_personal_info technical_ready=True manual_required=True manual_fields=['team_name', 'contact_name', 'contact_email', 'affiliation', 'gitlink_repo'] |
| D | 私有 project_profile 校验报告可生成且不泄露原始联系人信息 | `complete` | `outputs/reports/project_profile_validation.json` | status=missing_profile ready_to_generate_application=False manual_required=True raw_values_included=False |
| B | 云端官方流程 plan-only 报告可生成 | `complete` | `outputs/reports/npu_cloud_official_flow.json` | status=planned step_count=13 execute=False |
| B/C | NPU 云端证据回传包可生成 | `complete` | `outputs/cloud_return/npu_cloud_evidence_bundle/EVIDENCE_MANIFEST.json` | status=complete file_count=275 accepted=False |
| B/C | NPU 云端证据回传包可安全导入并校验 SHA256 | `complete` | `outputs/imported_cloud_evidence/*/IMPORT_REPORT.json` | status=verified checked_file_count=239 |
| B/C | NPU 云端证据受控晋升工具已生成安全报告 | `complete` | `outputs/reports/cloud_evidence_promotion.json` | status=refused_weak_evidence official_metric_allowed=False planned_file_count=0 copied_file_count=0 |
| B/C | 云端结果验收包含 correctness/performance 字段完整性检查 | `complete` | `outputs/reports/npu_cloud_result_verification.json` | metric_quality_ready=True checked_case_count=8 correctness_metrics_complete=True performance_metrics_complete_for_correct=True |
| B/C | P0 候选组上云前本地就绪 | `complete` | `outputs/reports/p0_readiness.json` | ready=True ready_team_count=8 team_count=8 manifest_task_count=6 |
| B | 真实昇腾 NPU 官方 runner 已跑通 | `external_required` | `outputs/reports/npu_cloud_result_verification.json` | runner_device=cpu project_npu_verified=False candidate_group_npu_verified=False cloud_verification_status=weak_or_local_evidence |
| C | P0 任务具备真实 NPU correctness/Pass@4 证据 | `external_required` | `outputs/reports/npu_cloud_result_verification.json` | task_count=2 npu_verified=False |
| C | 真实 NPU 失败案例进入 failure case library | `external_required` | `data/failure_cases/index.json` | npu_verified_failure_cases=0 |
| E | 真实 NPU 性能指标 speedup_i / fast_p 可用于复赛报告 | `external_required` | `outputs/reports/npu_cloud_result_verification.json` | task_fast_1_0=0.5 task_fast_1_1=0.375 npu_verified=False |
| F | 复赛基础文档齐备 | `complete` | `README.md, docs/*.md` | docs_ready=True |
| D/F | 项目书和提交包具备可提交基础 | `complete` | `outputs/reports/project_book_audit.json + outputs/submissions/*.tar.gz` | technical_content_ready=True submit_ready=False placeholder_count=8 has_repaired_package=True |
| G | 答辩 PPT / Demo 脚本准备完成 | `complete` | `PPT/Demo artifact` | ppt_or_demo_detected=True |
| G | 答辩常见问题与证据边界文档准备完成 | `complete` | `docs/defense_qa.md` | defense_qa_detected=True |

## Open Final Gates

- `B` 真实昇腾 NPU 官方 runner 已跑通: runner_device=cpu project_npu_verified=False candidate_group_npu_verified=False cloud_verification_status=weak_or_local_evidence
- `C` P0 任务具备真实 NPU correctness/Pass@4 证据: task_count=2 npu_verified=False
- `C` 真实 NPU 失败案例进入 failure case library: npu_verified_failure_cases=0
- `E` 真实 NPU 性能指标 speedup_i / fast_p 可用于复赛报告: task_fast_1_0=0.5 task_fast_1_1=0.375 npu_verified=False

## Interpretation

本报告用于判断开发计划是否具备可证明证据。`external_required` 不是本地测试失败，而是说明该门槛必须通过真实昇腾 NPU/官方 runner 或外部交付物补齐。
