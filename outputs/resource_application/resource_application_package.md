# Resource/API Application Package

- status: `needs_personal_info`
- ready_to_send: `False`
- technical_ready: `True`
- manual_required: `True`
- competition: CCF 开源创新大赛 MindSpore 赛道：基于 AI/Agent 的 NPU 算子自动生成
- project_title: 基于 RAG 与多 Agent 的昇腾 NPU 算子自动生成系统

## Resource Request

- NPU: 昇腾 NPU 云主机，需可运行 CANN、MindSpore/AKG、torch_npu 和官方 Benchmark runner
- Model API: OpenAI-compatible 模型 API，用于真实 LLM 候选生成、Prompt 消融和修复策略生成
- Duration: 初始 2 周，覆盖 P0 首跑、失败修复复测和复赛前性能实验

## Evidence Summary

- project_book_status: `technical_ready`
- project_book_submit_ready: `False`
- project_book_placeholder_count: 8
- p0_ready: `True`
- ready_team_count: 8/8
- cloud_handoff_status: `complete`
- cloud_handoff_archive: `D:\pyproject\NPUAgent\outputs\cloud_handoff\npu_cloud_handoff.tar.gz`
- cloud_handoff_sha256: `59018ae2f82b4c18279b9975f90a3b54c70892cbf427b68a938f3deadb884650`
- cloud_handoff_validation_status: `valid`
- cloud_handoff_validation_checked_count: 491
- development_final_gate_open_count: 4
- ai_asset_reference_count: 1446
- agent_trace_status: `complete`
- agent_trace_case_count: 13
- agent_trace_record_count: 52
- agent_trace_retrieved_asset_count: 440
- agent_trace_repair_record_count: 3
- ai_contribution_status: `ready_for_cloud_ablation`
- ai_contribution_local_ready: `True`
- ai_contribution_competition_metric_allowed: `False`
- candidate_judge_status: `complete`
- candidate_judge_evidence_level: `local_fixture_or_dry_run`
- candidate_judge_selected_correct_rate: 1.0
- candidate_judge_selected_fast_rate: 1.0
- candidate_judge_total_selected_weighted_score: 123.61099999999999
- candidate_judge_mean_selected_weighted_score: 61.805499999999995
- llm_readiness_status: `missing_env`
- llm_config_complete: `False`
- llm_backend_verified_for_competition: `False`
- benchmark_coverage_ready: `True`
- benchmark_template_covered_count: 13/13
- benchmark_repaired_coverage_ready: `True`
- benchmark_repaired_selected_count: 13/13
- benchmark_repaired_selected_source: `teams.generated_cases`

## Next Manual Steps

- Fill `team_name` before sending the email/application.
- Fill `contact_name` before sending the email/application.
- Fill `contact_email` before sending the email/application.
- Fill `affiliation` before sending the email/application.
- Fill `gitlink_repo` before sending the email/application.

> 申请包证明项目已具备上云验证准备；它不是比赛成绩。只有真实昇腾 NPU 官方 runner 输出才能作为正确性和性能证据。
