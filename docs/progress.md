# 项目进度记录

更新时间：2026-05-31

## 当前状态

项目已从文档计划进入工程实现阶段。当前完成了阶段 0 的核心产物，并推进到阶段 1/2 的基础流水线：真实 Benchmark 已同步为 manifest，种子任务可做本地基线评测，真实 Benchmark 可完成 Planner、4 候选草案、指标汇总和报告干跑。

最新补充：

- 已根据赛题要求重写 `开发计划.md`，按 30% 算子生成质量、30% AI 技术应用深度、20% AI 辅助技能资产、10% 方案呈现与答辩重新组织开发路线。
- 已在开发计划中明确 AKG/AIKG-first（AKG-AGENT 对齐）、候选组 `Pass@4`、真实昇腾 NPU 官方 runner 验证边界、P0/P1/P2 Benchmark 优先级和 2026-07-10/2026-08-06/2026-08-10 倒排里程碑。
- 已重新运行 `python -m unittest discover -s tests`，当前 130 个测试通过。
- 已对 `rag_agent_repaired_group_cand1..4.tar.gz` 逐个运行官方 `validate_submission.py`，4 个 repaired group 提交包均通过静态校验。
- 已重新生成 `outputs/reports/project_status_report.md`，当前报告明确标记 `NPU 真实验证：未完成`，并区分 CPU fixture 候选组结果和后续真实 NPU runner 结果。
- 已新增阶段 A 本地预检脚本 `scripts/run_stage_a_preflight.py`，自动运行单元测试、repaired group 静态校验、项目状态报告生成和 NPU 口径检查。
- 已新增 AI 资产使用统计模块 `src/reporter/asset_usage.py` 和脚本 `scripts/generate_ai_asset_usage_report.py`，自动统计 Prompt/Skill/Benchmark notes/failure cases 在候选元数据中的引用情况。
- 已新增 NPU 云端交接包模块 `src/runtime/cloud_handoff.py` 和脚本 `scripts/build_npu_cloud_handoff.py`，可生成 `outputs/cloud_handoff/npu_cloud_handoff.tar.gz`、`HANDOFF_MANIFEST.json`、`CLOUD_COMMANDS.md` 和 SHA256 清单。
- 已新增云端结果验收模块 `src/runtime/cloud_results.py` 和脚本 `scripts/verify_npu_cloud_results.py`，要求环境报告、4 候选 runner JSON、NPU 设备标识、任务数量和缺队伍检查同时通过后，才接受为比赛指标证据。
- 已新增项目书审计模块 `src/reporter/project_book_audit.py` 和脚本 `scripts/audit_project_book.py`，可读取 docx 并检查项目书技术内容、赛题关键词和个人信息占位符。
- 已升级项目书填充脚本 `scripts/fill_project_book.py`：支持动态路径和私有 `data/project_profile.json`，项目书技术内容已对齐 AKG/AIKG-first、13 个 lite Benchmark、四候选 `Pass@4`、真实 NPU 证据边界、云端交接包和受控晋升口径；当前项目书审计 `technical_content_ready=True`、`submit_ready=False`，人工占位符降至 8 个。
- 已新增可插拔 LLM 后端 `src/agents/llm_backend.py`，支持本地 `fixture` 和真实 `openai-compatible` API；`CoderAgent` 已支持 `generate_with_llm` 并记录 `llm_metadata.backend_verified`。
- 已新增模型 API readiness 模块 `src/runtime/llm_readiness.py` 和脚本 `scripts/check_llm_backend.py`，未配置 API 时输出 `missing_env`，配置后可用 `--smoke-test` 生成真实模型后端证据。
- 已将规则/策略模板从 6 个 P0/T1 case 扩展到官方 lite Benchmark 全部 13 个 case，重新生成 `rag_agent` 与 `rag_agent_cand1..4`，4 个候选队伍均包含 13 个 case 并通过官方静态校验。
- 已新增 P0 候选组就绪审计 `src/runtime/p0_readiness.py` 和 `scripts/audit_p0_readiness.py`，检查 8 个候选队伍是否覆盖 6 个 P0 case、`ModelNew`/`forward` 和完整 tar.gz。
- 已新增云端回传处理模块 `src/runtime/cloud_return.py` 和脚本 `scripts/process_npu_cloud_return.py`，可把 runner JSON 自动转成候选组 summary、证据验收、失败案例库和项目状态报告。
- 已新增资源/API 申请包生成器 `src/reporter/resource_application.py` 和脚本 `scripts/generate_resource_application_package.py`，可生成资源申请摘要、邮件草稿、提交检查清单，并保留团队/联系人/仓库等人工字段；当前支持本地私有 `data/project_profile.json` 自动填充人工字段，并把 base/repaired Benchmark 静态覆盖同时纳入申请证据。
- 已新增私有项目 profile 初始化与校验链路：`src/reporter/project_profile.py`、`scripts/init_project_profile.py` 和 `scripts/validate_project_profile.py`，可从 `NPUAGENT_*` 环境变量生成本地私有 `data/project_profile.json`，检查团队名、联系人、邮箱、单位和 GitLink 仓库字段，并生成不含原始联系人信息的脱敏校验报告。
- 已新增云端官方流程编排器 `src/runtime/cloud_flow.py` 和脚本 `scripts/run_npu_cloud_official_flow.py`，支持 `--plan-only` 生成命令计划，支持 `--execute` 在真实 NPU 云主机顺序运行首跑、回传处理、修复组生成和复测，并保存逐步日志；执行失败后会自动生成 `outputs/reports/npu_cloud_flow_diagnostics.json/md`，用于回传和排错。
- 已新增 NPU 云端证据回传包生成器 `src/runtime/cloud_evidence_bundle.py` 和脚本 `scripts/build_npu_cloud_evidence_bundle.py`，用于打包 runner JSON、云端日志、报告、failure cases、修复证据和 repaired submission；`scripts/run_npu_cloud_official_flow.py --execute` 会在最终 flow 报告和诊断报告写入后自动重建回传包，避免回传旧流程报告。
- 已新增 NPU 云端证据回传包导入脚本 `scripts/import_npu_cloud_evidence_bundle.py`，可安全解包到隔离目录、拒绝路径穿越/链接文件并校验 SHA256。
- 已新增 NPU 云端证据受控晋升模块 `src/runtime/cloud_evidence_promotion.py` 和脚本 `scripts/promote_npu_cloud_evidence.py`，默认 dry-run，弱证据默认输出 `refused_weak_evidence`，只有 `accepted_for_competition_metrics=true` 的真实 NPU 证据才可晋升到正式指标路径。
- 已新增答辩 Demo 脚本 `docs/demo_script.md`，覆盖本地门禁、AI 资产证据、云端交接包、NPU runner、修复闭环和结果展示口径。
- 已新增复赛/答辩项目介绍网页 PPT `docs/presentation/index.html`，采用瑞士国际主义风格，覆盖赛题背景、系统架构、候选组 `Pass@4`、AI 证据、证据边界、开发审计状态和近期上云路线；当前 PPT 明确标注真实 NPU 证据仍未完成。
- 已新增答辩常见问题文档 `docs/defense_qa.md`，覆盖 AKG-first 取舍、`Pass@4` 统计、AI 贡献量化、正确性/性能口径、云端证据晋升、真实 NPU 缺口和评委高频追问。
- 已增强官方 runner 结果导入链路：`src/benchmark/runner_results.py` 会保留 nested correctness、输出数量/shape/dtype、`atol/rtol`、`max_abs_diff/max_rel_diff` 等细节，失败案例库和 `FixerAgent` 会使用这些字段生成更具体的修复建议。
- 已增强云端结果验收：`src/runtime/cloud_results.py` 会检查 runner 回传是否包含 correctness 字段和正确候选性能字段；即使设备是真实 Ascend，缺少 `max_abs_error/max_rel_error` 或 `latency_ms/baseline_latency_ms/speedup_i` 也不能进入正式比赛指标。
- 已增强 `RetrieverAgent`：关键词检索之外会按算子类型补入必要 Prompt、性能 Skill、错误修复 Skill、broadcast/reduction/base op Skill，并只允许匹配当前任务的 failure case 进入上下文。
- 已重新生成 `outputs/candidates/rag_agent_candidates.json`、`outputs/candidates/rag_agent_candidate_group.json` 与 `outputs/candidates/llm_agent_candidates.json`，AI 资产使用报告当前统计到 1446 次资产引用，资产索引覆盖率 0.88。
- 已新增 Benchmark 静态生成覆盖模块 `src/reporter/benchmark_coverage.py` 和脚本 `scripts/generate_benchmark_coverage_report.py`，当前 base/repaired 覆盖报告均显示 `template_covered_count=13`、`manifest_task_count=13`、`coverage_ready=True`；repaired coverage 通过 `teams.generated_cases` 兼容修复组元数据。
- 已新增 Agent Trace/RAG 过程证据模块 `src/reporter/agent_trace.py` 和脚本 `scripts/generate_agent_trace_report.py`，当前报告为 `status=complete`，覆盖 13 个 case、52 条候选记录、440 次检索资产引用和 3 条修复记录。
- 已新增 AI 贡献/消融准备报告模块 `src/reporter/ai_contribution.py` 和脚本 `scripts/generate_ai_contribution_report.py`，当前报告为 `status=ready_for_cloud_ablation`、`local_process_evidence_ready=True`、`competition_metric_allowed=False`，并纳入 `llm_repair_prompt_flow_ready=True` 的 Fixer->Coder 修复回流证据，用于资源申请和后续复赛答辩消融矩阵。
- 已新增候选 Judge/Profiler 排序报告模块 `src/reporter/candidate_judge.py` 和脚本 `scripts/generate_candidate_judge_report.py`，当前报告为 `status=complete`、`evidence_level=local_fixture_or_dry_run`、`selected_correct_rate=1.00`、`selected_fast_rate=1.00`，用于候选推荐和性能/正确性取舍解释。
- 已将官方性能评分公式落入 `src/validator/scoring.py` 和候选组汇总：当前 `outputs/metrics/rag_agent_candidate_group_summary.json` 会生成 `official_score_summary`，按 `speedup -> official_raw_score -> tier_weight -> weighted_score` 汇总 task-best 分数和 t1/t2/t3 分层结果；该分数在真实 NPU 验证前仍只作为工程排序和答辩结构预演。
- 已新增开发计划完成度审计模块 `src/reporter/development_audit.py` 和脚本 `scripts/audit_development_plan.py`，当前报告会纳入云端证据 promotion 安全报告、模型 API readiness、LLM codegen 请求包、Fixer->Coder 修复回流、base/repaired Benchmark 静态覆盖、runner correctness 细节保留、云端结果字段完整性、私有 project profile 脱敏校验、Agent Trace/RAG 过程证据、AI 贡献/消融准备报告、候选 Judge/Profiler 排序报告、官方 speedup/tier 加权评分摘要、复赛提交包审计和答辩常见问题文档；最新审计为 35 项检查、30 项完成、1 项部分完成、4 项需要真实 NPU 外部证据，`can_mark_goal_complete=False`。
- 已新增 `data/project_profile.example.json`；真实 `data/project_profile.json` 被 `.gitignore` 和云端 handoff 排除，避免把联系人信息提交或上传到云端交接包。
- 已加固云端 handoff 排除规则：`outputs/reports/tmp_*` 临时报告不会进入 `npu_cloud_handoff.tar.gz`，降低本地临时校验文件被误上传的风险。
- 已新增云端交接包上传前自检能力：`scripts/validate_npu_cloud_handoff.py` 会校验 tar.gz 内 manifest、文件 SHA、关键成员和私有 profile 排除状态；当前 `outputs/reports/npu_cloud_handoff_validation.json` 为 `status=valid`。
- 已新增云端流程失败诊断能力：`scripts/diagnose_cloud_flow.py` 会读取 `npu_cloud_official_flow.json` 和 `outputs/cloud_flow_logs/`，生成第一个失败步骤、日志尾部、常见原因和下一步动作；诊断报告会随云端证据回传包收集。
- 已新增复赛提交包/重放审计模块 `src/reporter/submission_package.py` 和脚本 `scripts/audit_submission_package.py`，用于按赛题复赛提交物检查 Agent 代码、Benchmark、base/repaired `Pass@4` 提交包、云端交接包、报告、文档、项目书、资源申请包和证据边界；当前 `replay_package_ready=True`、`final_submission_ready=False`。
- 已将复赛提交包审计接入 `scripts/audit_development_plan.py`；最新开发计划审计为 35 项检查、30 项完成、1 项部分完成、4 项需要真实 NPU 外部证据，`can_mark_goal_complete=False`。
- 已新增 LLM codegen 请求包模块 `src/agents/llm_codegen_tasks.py`，以及 `scripts/build_llm_codegen_task_package.py`、`scripts/import_llm_codegen_responses.py`；当前已生成 `outputs/llm_codegen_tasks/llm_codegen_requests.jsonl`，覆盖 13 个 lite Benchmark、每题 4 条策略请求、共 52 条，便于模型 API 到位后批量生成并导入真实候选证据。
- 已新增 Fixer->Coder 修复回流能力：`CoderAgent.generate_repair_with_llm` 和 `scripts/generate_llm_repair_metadata.py` 会把 Fixer 修复建议、RAG 上下文、回归测试和可选原始代码组织成 LLM repair prompt；当前已生成 `outputs/candidates/llm_repair_candidates.json`，用于证明修复建议可进入 Coder 生成链路。
- 已加固候选组汇总脚本 `scripts/summarize_candidate_group_results.py`：默认拒绝空 runner 目录或缺失候选队伍，避免把已有 `Pass@4`/性能汇总覆盖成 `task_count=0`；只有显式 `--allow-empty` 才允许写入空 dry-run summary。
- 已新增 `src/runtime/stage_preflight.py`、`tests/test_stage_preflight.py`、`tests/test_asset_usage_report.py`、`tests/test_benchmark_coverage.py`、`tests/test_development_audit.py`、`tests/test_cloud_handoff.py`、`tests/test_cloud_results.py`、`tests/test_project_book_audit.py`、`tests/test_fill_project_book.py`、`tests/test_project_status_report.py`、`tests/test_rule_based_templates.py`、`tests/test_llm_backend.py`、`tests/test_llm_readiness.py`、`tests/test_llm_codegen_tasks.py`、`tests/test_p0_readiness.py`、`tests/test_cloud_return.py`、`tests/test_resource_application.py`、`tests/test_cloud_flow.py`、`tests/test_cloud_flow_diagnostics.py`、`tests/test_cloud_evidence_bundle.py`、`tests/test_cloud_evidence_promotion.py`、`tests/test_agent_trace_report.py`、`tests/test_ai_contribution_report.py`、`tests/test_candidate_judge_report.py` 和 `tests/test_submission_package_audit.py`，当前完整单元测试增加到 130 个并通过。
- 已生成 `outputs/reports/stage_a_preflight.json` 和 `outputs/reports/stage_a_preflight.md`，当前 `stage_a_preflight=pass`。
- 已生成 `outputs/reports/ai_asset_usage.json` 和 `outputs/reports/ai_asset_usage.md`。
- 已生成 `outputs/reports/development_plan_audit.json` 和 `outputs/reports/development_plan_audit.md`。
- 已按赛题要求重构 `开发计划.md`，加入 AKG/AIKG-first（AKG-AGENT 对齐）、评分项映射、倒排计划和风险应对。
- 已升级 Planner/Coder/Fixer/Reporter Prompt 模板，补充 `Pass@4`、`speedup_i`、`fast_p`、失败分类和环境边界要求。
- 已重建 `data/asset_index.json`。
- 已新增项目状态报告生成器 `scripts/generate_project_status_report.py`。
- 已生成 `outputs/reports/project_status_report.md`，明确标记当前 NPU 真实验证未完成。
- 已新增一键修复迭代脚本 `scripts/run_repair_iteration.py`。
- 已生成 `outputs/submissions/rag_agent_repaired_iter.tar.gz`，并通过官方静态校验。
- 已新增 NPU 云环境运行手册 `docs/npu_cloud_runbook.md`。
- 已新增 NPU 环境探测脚本 `scripts/check_npu_environment.py`。
- 已新增云端 Benchmark 编排脚本 `scripts/run_npu_benchmark_iteration.py`。
- 已生成 `outputs/reports/npu_environment.md`，当前本机环境明确缺少 `torch`、`torch_npu`、MindSpore 和 AKG。
- 已新增候选组提交脚本 `scripts/generate_candidate_group_submissions.py`，生成 `rag_agent_cand1..4`。
- 已新增候选组结果汇总脚本 `scripts/summarize_candidate_group_results.py`，用于任务级 `Pass@4`。
- 已新增候选组 Benchmark 编排脚本 `scripts/run_candidate_group_benchmark_iteration.py`。
- 已生成 `outputs/submissions/rag_agent_cand1.tar.gz` 到 `rag_agent_cand4.tar.gz`，并全部通过官方静态校验。
- 已新增失败案例导出脚本 `scripts/export_failure_cases.py`。
- 已生成 `data/failure_cases/` 与 `docs/failure_cases/`，当前沉淀 3 个 `t1_softmax/wrong_result` 失败卡片。
- 已将 `docs/failure_cases/` 接入 RAG 资产索引，当前 `data/asset_index.json` 包含 16 个文档。

## 阶段 0：赛题对齐与 Benchmark 准备

状态：已完成初版。

已完成：

- 创建项目 README。
- 创建技术方案设计草稿 `docs/technical_design.md`。
- 创建复现说明 `docs/reproduction.md`。
- 创建 Benchmark 记录目录 `docs/benchmark_notes/`。
- 创建真实 Benchmark manifest `data/benchmark_manifest.json`。
- 保留本地种子任务 manifest `data/seed_benchmark_manifest.json`。
- 创建 Benchmark manifest schema 和候选结果 schema。
- 创建 Prompt 模板初版。
- 创建技能库初版。
- 创建本地阶段检查脚本 `scripts/check_stage0.py`。
- 创建最小 Agent 骨架：`PlannerAgent`、`CoderAgent`。
- 创建指标计算工具：`Pass@N`、`speedup_i`、`fast_p`。

## 阶段 1：标准实现与基线评测复现

状态：已启动。

已完成：

- 使用 sparse clone 同步 AKG `br_agents` 分支中的 `akg_kernels_bench_lite`。
- 创建真实 Benchmark 同步脚本 `scripts/sync_benchmark_manifest.py`。
- 静态扫描得到 13 个真实 Benchmark 任务，包含 `t1/t2/t3`。
- 为种子任务创建本地标准实现。
- 创建种子基线评测脚本 `scripts/run_seed_baseline.py`。
- 生成本地基线结果 `outputs/metrics/seed_baseline.json`。
- 创建 baseline submission 生成脚本 `scripts/create_baseline_submission.py`。
- 生成参考复制版 `ModelNew` 目录，用于校验官方 runner 的提交目录结构。
- 创建 submission 打包脚本 `scripts/package_submission.py`。
- 生成 `outputs/submissions/baseline_copy.tar.gz`。
- 通过官方 `validate_submission.py` 静态校验。

未完成：

- 在昇腾 NPU/AKG 环境中运行真实标准实现。
- 记录真实 `baseline_latency_ms`。
- 建立真实基线输出文件和日志路径。
- 在真实环境中运行 baseline submission 的 correctness/performance。

## 阶段 2/3：多候选生成与指标汇总

状态：已启动干跑版，并生成首批规则候选。

已完成：

- 创建候选流水线脚本 `scripts/run_candidate_pipeline.py`。
- 对 13 个真实 Benchmark 任务生成 52 个候选草案。
- 输出候选干跑指标 `outputs/metrics/candidate_dry_run.json`。
- 输出候选干跑报告 `outputs/reports/candidate_dry_run.md`。
- 增加 pipeline 单元测试。
- 创建规则模板生成器 `scripts/generate_rule_based_submission.py`。
- 为 t1 的 6 个真实 case 生成非复制版 `ModelNew` 候选。
- 生成 `outputs/submissions/rule_based_agent.tar.gz`。
- 通过官方 `validate_submission.py` 静态校验。
- 创建单 case correctness 脚本 `scripts/run_single_case_correctness.py`。
- 当前本地缺少 `torch`，`t1_gelu` correctness 结果已明确落盘为 `skipped_missing_torch`。
- 创建官方 runner 结果导入脚本 `scripts/import_runner_results.py`。
- runner JSON fixture 可以导入为统一 `candidate_results`，并生成 `Pass@N/fast_p` 汇总报告。
- 创建候选组提交脚本 `scripts/generate_candidate_group_submissions.py`。
- 将 t1 的 6 个真实 case 展开为 `rag_agent_cand1`、`rag_agent_cand2`、`rag_agent_cand3`、`rag_agent_cand4` 四个官方 runner 队伍。
- 4 个候选队伍均已打包并通过官方 `validate_submission.py` 静态校验。
- 创建候选组结果汇总模块 `src/benchmark/candidate_groups.py` 和脚本 `scripts/summarize_candidate_group_results.py`，可合并 4 个 runner JSON 统计任务级 `Pass@4`。
- 创建候选组级编排脚本 `scripts/run_candidate_group_benchmark_iteration.py`，可顺序运行或导入 `rag_agent_cand1..4` 并自动生成候选组汇总。
- 创建失败案例导出模块 `src/benchmark/failure_cases.py` 和脚本 `scripts/export_failure_cases.py`，可将失败候选转为结构化 JSON 和 Markdown 经验卡。

未完成：

- 接入真实 LLM/AKG 代码生成。
- 在本机执行真实 `ModelNew` correctness；需要 `torch`/NPU 环境。
- 调用官方 runner 做真实 correctness/performance/full 评测。

## 阶段 4：RAG 与技能库接入

状态：已接入轻量检索版生成链路。

已完成：

- 创建资产索引模块 `src/retrieval/asset_index.py`。
- 创建资产索引脚本 `scripts/build_asset_index.py`。
- 将 `prompts/`、`skills/` 和 `docs/benchmark_notes/` 编入 `data/asset_index.json`。
- 将 Prompt 模板升级为比赛版，覆盖 Planner、Coder、Fixer、Reporter 的输入输出协议和指标约束。
- 创建任务上下文检索脚本 `scripts/retrieve_task_context.py`。
- 已为 `t1_gelu` 生成检索上下文 `outputs/retrieval/t1_gelu_context.json`。
- 创建 `RetrieverAgent`，可基于 `OperatorPlan` 和 Benchmark 任务检索相关 Prompt/Skill/case note。
- 扩展 `CoderAgent`，候选元数据会记录检索上下文、生成策略、模板来源和候选代码。
- 创建 `scripts/generate_agent_submission.py`，串起 Planner、Retriever、Coder 生成 `rag_agent`。
- 生成 `outputs/candidates/rag_agent_candidates.json`，记录 6 个 t1 case 的计划、检索结果和 4 候选元数据。
- 生成 `outputs/submissions/rag_agent.tar.gz`，并通过官方 `validate_submission.py` 静态校验。

未完成：

- 接入向量检索或更强的 RAG 排序。
- 将检索结果自动注入真实 LLM Coder/Fixer。
- 记录 RAG 前后 `Pass@4` 对比实验。

## 阶段 5：自动修复闭环

状态：已形成规则版闭环。

已完成：

- 创建 `FixerAgent`，可将失败候选转成结构化修复建议。
- 支持 `missing_dependency`、`wrong_result`、`runtime_fail`、`runner_error`、`performance_regression` 等错误类型。
- 创建失败分析脚本 `scripts/analyze_failures.py`。
- 已使用 runner fixture 生成修复计划 `outputs/fixes/imported_runner_runner_report_sample_fix_plan.json`。
- 已生成 Markdown 修复报告 `outputs/fixes/imported_runner_runner_report_sample_fix_plan.md`。
- 已把错误修复能力写入 `skills/error_fix/SKILL.md`，可被后续 RAG 检索。
- 创建修复候选生成器 `src/agents/repair_generator.py`。
- 创建修复 submission 生成脚本 `scripts/generate_repair_submission.py`。
- 已从 fixture 修复计划生成 `outputs/submissions/rag_agent_repaired/`。
- 已生成 `outputs/candidates/rag_agent_repaired_candidates.json`。
- 已生成 `outputs/submissions/rag_agent_repaired.tar.gz`，并通过官方 `validate_submission.py` 静态校验。
- 创建一键修复迭代脚本 `scripts/run_repair_iteration.py`，串联 runner/imported metrics、FixerAgent、RepairGenerator、submission 打包和官方静态校验。
- 已使用 runner fixture 生成 `outputs/submissions/rag_agent_repaired_iter.tar.gz`，并通过官方 `validate_submission.py` 静态校验。
- 已新增 `CoderAgent.generate_repair_with_llm`，可将 Fixer 建议、RAG 上下文和可选原始候选代码组织成 LLM repair prompt。
- 已新增 `scripts/generate_llm_repair_metadata.py`，当前 fixture 后端已生成 `outputs/candidates/llm_repair_candidates.json`，用于验证 Fixer 输出可回流到 CoderAgent；该结果不会被计为真实 LLM 或真实 NPU 修复收益。

## 阶段 6/报告闭环：项目状态报告

状态：已完成本地阶段版本。

已完成：

- 创建 `src/reporter/project_status.py`。
- 创建 `scripts/generate_project_status_report.py`。
- 报告可汇总 Benchmark manifest、dry-run metrics、runner 导入结果、fix plan、asset index 和 submission 状态。
- 报告会明确区分 dry-run、本地静态校验和真实 NPU runner 结果。
- 当前报告输出为 `outputs/reports/project_status_report.md`。

## 阶段 C 准备：NPU 云端评测编排

状态：已完成本地可验证版本。

已完成：

- 创建 `src/runtime/env_probe.py`，可探测 Python、torch、torch_npu、MindSpore、AKG 和 NPU 可用性。
- 创建 `scripts/check_npu_environment.py`，输出 `outputs/reports/npu_environment.json` 和 `outputs/reports/npu_environment.md`。
- 创建 `scripts/run_npu_benchmark_iteration.py`，云端可一键执行环境记录、官方 runner、结果导入、失败分析和项目状态报告更新。
- 本地已用 runner fixture 验证 `--skip-run --runner-json` 路径，输出 `outputs/metrics/npu_rag_agent_repaired_iter.json` 和 `outputs/fixes/npu_rag_agent_repaired_iter_fix_plan.json`。
- 创建 `scripts/build_npu_cloud_handoff.py`，可把候选提交包、官方 lite Benchmark、关键脚本、报告、Prompt/Skill 和 checksum manifest 打为云端交接包。
- 创建 `scripts/validate_npu_cloud_handoff.py`，用于上传前检查 handoff tar.gz 完整性、关键文件和隐私排除状态。
- 创建 `scripts/verify_npu_cloud_results.py`，可判断云端回传结果是否达到 `accepted_for_competition_metrics`，避免仅凭 `device=npu` 的弱证据误写比赛成绩。
- 创建 `scripts/audit_project_book.py`，当前项目书 `_初稿.docx` 技术内容审计通过，仍有 8 个团队/个人信息占位符需要提交前补齐。
- 创建 `scripts/generate_llm_candidate_metadata.py`，当前本地已用 `fixture` 后端生成 `outputs/candidates/llm_agent_candidates.json`，用于验证元数据链路；该结果不会被计为真实 LLM 证据。
- 创建 `scripts/audit_p0_readiness.py`，用于在上云前确认 P0 候选组目录和提交包完整。
- 创建 `scripts/process_npu_cloud_return.py`，用于真实 runner 回传后的 summary、验收、failure case 和 project status 刷新。
- 创建 `scripts/generate_resource_application_package.py`，用于在申请资源前汇总项目书、P0 readiness、云端交接包、开发计划审计和 AI 资产证据。
- 创建 `scripts/run_npu_cloud_official_flow.py`，用于云端 `plan-only` 和真实 NPU `execute` 首跑/修复复测流程。
- 创建 `scripts/diagnose_cloud_flow.py`，用于在云端流程失败后生成自动诊断报告。
- 创建 `scripts/build_npu_cloud_evidence_bundle.py`，用于在云端运行后生成可回传的证据压缩包。
- 创建 `scripts/import_npu_cloud_evidence_bundle.py`，用于本地安全导入和校验云端回传证据包。
- 当前资源申请包输出为 `outputs/resource_application/`，状态为 `needs_personal_info`，说明技术证据已具备但团队/联系人/仓库信息仍需参赛者人工补齐。
- 当前云端证据回传包输出为 `outputs/cloud_return/npu_cloud_evidence_bundle.tar.gz`，本地版本仅为弱证据运输包，真实比赛证据仍需云端 NPU runner。
- 当前交接包输出为 `outputs/cloud_handoff/npu_cloud_handoff.tar.gz`，manifest 状态为 `complete`，随包文件数以 `HANDOFF_MANIFEST.json` 为准。
- 当前本地环境检测结果为 `ready_for_official_runner=False`，符合无 NPU/torch 的预期。

未完成：

- 使用真实 NPU runner 失败日志验证修复闭环收益。

## 本地验证结果

已通过：

```powershell
python scripts/sync_benchmark_manifest.py
python scripts/summarize_benchmark_manifest.py
python scripts/check_stage0.py
python scripts/run_seed_baseline.py
python scripts/run_candidate_pipeline.py
python scripts/generate_rule_based_submission.py
python scripts/run_single_case_correctness.py --case t1_gelu --team rule_based_agent
python scripts/import_runner_results.py tests\fixtures\runner_report_sample.json
python scripts/analyze_failures.py outputs\metrics\imported_runner_runner_report_sample.json
python scripts/generate_repair_submission.py outputs\fixes\imported_runner_runner_report_sample_fix_plan.json
python scripts/build_asset_index.py
python scripts/retrieve_task_context.py --case t1_gelu
python scripts/generate_agent_submission.py
python scripts/generate_candidate_group_submissions.py --team-prefix rag_agent --package --validate
python scripts/run_repair_iteration.py outputs\metrics\imported_runner_runner_report_sample.json --team rag_agent_repaired_iter
python scripts/check_npu_environment.py
python scripts/run_npu_benchmark_iteration.py --skip-run --runner-json tests\fixtures\runner_report_sample.json --team rag_agent_repaired_iter
python scripts/run_candidate_group_benchmark_iteration.py --skip-run --runner-json-dir tests\fixtures\candidate_group_runner_reports --team-prefix rag_agent
python scripts/generate_llm_candidate_metadata.py --backend fixture --case t1_gelu --candidate-count 1
python scripts/build_llm_codegen_task_package.py
python scripts/generate_llm_repair_metadata.py --backend fixture
python scripts/audit_p0_readiness.py
python scripts/verify_npu_cloud_results.py --team-prefix rag_agent --runner-dir tests\fixtures\candidate_group_runner_reports --environment outputs\reports\npu_environment.json --min-task-count 1
python scripts/process_npu_cloud_return.py --team-prefix rag_agent --runner-dir tests\fixtures\candidate_group_runner_reports --environment outputs\reports\npu_environment.json --min-task-count 1
python scripts/export_failure_cases.py outputs\metrics\rag_agent_candidate_group_summary.json
python scripts/build_asset_index.py
python scripts/generate_project_status_report.py
python scripts/generate_ai_asset_usage_report.py
python scripts/audit_project_book.py
python scripts/generate_resource_application_package.py
python scripts/run_npu_cloud_official_flow.py --plan-only
python scripts/build_npu_cloud_evidence_bundle.py --overwrite
python scripts/import_npu_cloud_evidence_bundle.py outputs\cloud_return\npu_cloud_evidence_bundle.tar.gz --overwrite
python scripts/audit_submission_package.py
python scripts/audit_development_plan.py
python scripts/build_npu_cloud_handoff.py --overwrite
python scripts/run_stage_a_preflight.py
python scripts/create_baseline_submission.py
python scripts/package_submission.py
python scripts/package_submission.py --team rule_based_agent --output outputs\submissions\rule_based_agent.tar.gz
python scripts/package_submission.py --team rag_agent --output outputs\submissions\rag_agent.tar.gz
python scripts/package_submission.py --team rag_agent_repaired --output outputs\submissions\rag_agent_repaired.tar.gz
python -m unittest discover -s tests
python .external\akg\akg_agents\benchmark\akg_kernels_bench_lite\tools\validate_submission.py outputs\submissions\baseline_copy.tar.gz --bench-dir .external\akg\akg_agents\benchmark\akg_kernels_bench_lite
python .external\akg\akg_agents\benchmark\akg_kernels_bench_lite\tools\validate_submission.py outputs\submissions\rule_based_agent.tar.gz --bench-dir .external\akg\akg_agents\benchmark\akg_kernels_bench_lite
python .external\akg\akg_agents\benchmark\akg_kernels_bench_lite\tools\validate_submission.py outputs\submissions\rag_agent.tar.gz --bench-dir .external\akg\akg_agents\benchmark\akg_kernels_bench_lite
python .external\akg\akg_agents\benchmark\akg_kernels_bench_lite\tools\validate_submission.py outputs\submissions\rag_agent_repaired.tar.gz --bench-dir .external\akg\akg_agents\benchmark\akg_kernels_bench_lite
python .external\akg\akg_agents\benchmark\akg_kernels_bench_lite\tools\validate_submission.py outputs\submissions\rag_agent_repaired_iter.tar.gz --bench-dir .external\akg\akg_agents\benchmark\akg_kernels_bench_lite
python .external\akg\akg_agents\benchmark\akg_kernels_bench_lite\tools\validate_submission.py outputs\submissions\rag_agent_cand1.tar.gz --bench-dir .external\akg\akg_agents\benchmark\akg_kernels_bench_lite
python .external\akg\akg_agents\benchmark\akg_kernels_bench_lite\tools\validate_submission.py outputs\submissions\rag_agent_cand2.tar.gz --bench-dir .external\akg\akg_agents\benchmark\akg_kernels_bench_lite
python .external\akg\akg_agents\benchmark\akg_kernels_bench_lite\tools\validate_submission.py outputs\submissions\rag_agent_cand3.tar.gz --bench-dir .external\akg\akg_agents\benchmark\akg_kernels_bench_lite
python .external\akg\akg_agents\benchmark\akg_kernels_bench_lite\tools\validate_submission.py outputs\submissions\rag_agent_cand4.tar.gz --bench-dir .external\akg\akg_agents\benchmark\akg_kernels_bench_lite
```

当前单元测试：

- 130 个测试通过。

## 下一步

优先推进阶段 B/C 的真实 NPU 官方 runner：

1. 补齐 `outputs/resource_application/email_draft.md` 与项目书中的团队/联系人/仓库信息，申请昇腾 NPU 云资源和模型 API。
2. 将 `outputs/cloud_handoff/npu_cloud_handoff.tar.gz` 上传到昇腾 NPU 云环境并解压。
3. 先运行 `python scripts/run_npu_cloud_official_flow.py --plan-only` 检查命令计划。
4. 在真实昇腾 NPU 云主机运行 `python scripts/run_npu_cloud_official_flow.py --execute`，自动完成环境检查、P0 readiness、base group 首跑、回传处理、修复组生成、复测、失败诊断和证据包生成。
5. 回传 `outputs/cloud_return/npu_cloud_evidence_bundle.tar.gz`；如一键流程失败，至少回传 `outputs/cloud_flow_logs/`、runner JSON、环境报告和 `outputs/reports/npu_cloud_flow_diagnostics.md`。
6. 本地导入回传包后运行 `python scripts/promote_npu_cloud_evidence.py` 做 promotion dry-run，确认弱证据被拒绝或真实证据具备 `official_metric_allowed=true`。
7. 如已获得模型 API 资源，配置 `NPUAGENT_LLM_BASE_URL`、`NPUAGENT_LLM_API_KEY`、`NPUAGENT_LLM_MODEL`，先运行 `python scripts/check_llm_backend.py --smoke-test`，再运行 `generate_llm_candidate_metadata.py --backend openai-compatible`。
8. 检查 `npu_cloud_result_verification.md` 中 `accepted_for_competition_metrics=true`。
9. 只有 promotion manifest 显示 `official_metric_allowed=true` 后，才将真实指标写入项目状态报告、项目书、复赛技术报告和答辩材料。


