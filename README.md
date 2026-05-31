# NPUAgent

基于 RAG 与多 Agent 的昇腾 NPU 算子自动生成系统，面向 CCF 开源创新大赛 MindSpore 赛道“基于 AI/Agent 的 NPU 算子自动生成”赛题。

当前仓库先按 `开发计划.md` 推进阶段 0 和阶段 1 的前置工作：建立 Benchmark 任务清单、统一任务/结果格式、Agent 工作流骨架、`Pass@N` 与 `fast_p` 指标计算、技术方案文档和可复用 AI 辅助资产。

当前本地工程闭环已扩展到：RAG 资产索引、规则候选生成、失败分析、修复提交包生成、一键修复迭代和项目状态报告。真实 correctness/performance 仍需要在昇腾 NPU 环境中运行官方 runner 后确认。

## 项目目标

- 使用 AKG/AIKG 或兼容开源方案，从 Benchmark 问题描述自动生成可执行算子候选。
- 每个算子任务默认生成 4 个候选，用于统计 `Pass@4`。
- 在 NPU 环境中与标准实现进行正确性比对，记录 `correct_i` 和误差。
- 对正确候选进行性能评测，计算 `speedup_i` 和 `fast_p`。
- 沉淀 `SKILL.md`、Prompt 模板、错误修复规则、技术方案和复现文档。

## 目录结构

```text
NPUAgent/
├─ data/                  # Benchmark manifest、schema、样例数据
├─ docs/                  # 技术方案、复现说明、Benchmark 记录、报告和演示材料
│  ├─ presentation/       # 单文件网页 PPT，用于复赛/答辩项目介绍
│  └─ defense_qa.md       # 复赛/决赛答辩常见问题与证据边界
├─ prompts/               # Planner/Coder/Fixer/Reporter 等 Prompt 模板
├─ scripts/               # 本地检查、项目辅助脚本
├─ skills/                # 可复用技能库
├─ src/                   # Agent、Benchmark、验证、性能和工具代码
├─ tests/                 # 本地单元测试
├─ 开发计划.md
└─ README.md
```

## 当前可运行检查

阶段 A 上云前推荐先跑一键本地门禁：

```powershell
python scripts/run_stage_a_preflight.py
```

该命令会运行单元测试、校验 `rag_agent_repaired_group_cand1..4.tar.gz`、重新生成项目状态报告，并检查 CPU fixture 没有被误标为真实 NPU 结果。输出：

- `outputs/reports/stage_a_preflight.json`
- `outputs/reports/stage_a_preflight.md`

AI 资产使用证据报告可单独生成：

```powershell
python scripts/generate_llm_candidate_metadata.py --backend fixture --case t1_gelu --candidate-count 1
python scripts/generate_ai_asset_usage_report.py
```

输出：

- `outputs/reports/ai_asset_usage.json`
- `outputs/reports/ai_asset_usage.md`

该报告会统计 Prompt、Skill、Benchmark notes 和 failure cases 在候选元数据中的引用次数、覆盖任务、覆盖候选和未使用资产，用于支撑赛题中的 AI 技术应用深度与 AI 辅助技能资产评分。

AI 贡献与消融准备报告可用：

```powershell
python scripts/generate_agent_trace_report.py
python scripts/generate_ai_contribution_report.py
```

输出：

- `outputs/reports/ai_contribution.json`
- `outputs/reports/ai_contribution.md`

该报告会把 Agent Trace、资产使用、base/repaired 覆盖、Fixer->Coder 修复回流、LLM readiness 和当前 runner 证据汇总为“模板生成、RAG 注入、修复增强、Fixer->Coder repair prompt、真实 LLM、真实 NPU 闭环”的消融矩阵。当前本地状态应为 `ready_for_cloud_ablation`，表示 AI 过程证据已可支撑上云消融实验，但还不能作为真实 correctness/performance 结论。

候选 Judge/Profiler 排序报告可用：

```powershell
python scripts/generate_candidate_judge_report.py
```

输出：

- `outputs/reports/candidate_judge.json`
- `outputs/reports/candidate_judge.md`

该报告会按正确性、运行/编译状态、`speedup_i`、得分和 latency 对候选组排序，解释每个任务当前推荐候选和下一步动作。当前本地报告的 `evidence_level` 应为 `local_fixture_or_dry_run`；只有真实 NPU 验收通过后，才可把排序结论作为正式性能/正确性口径。

Benchmark 静态生成覆盖报告可用：

```powershell
python scripts/generate_benchmark_coverage_report.py
```

输出：

- `outputs/reports/benchmark_generation_coverage.json`
- `outputs/reports/benchmark_generation_coverage.md`

该报告证明当前 `rag_agent_cand1..4` 已覆盖官方 lite Benchmark 的 13 个 case，并通过静态提交包校验。它只证明生成/打包覆盖，不替代真实 NPU correctness/performance。

候选组汇总报告会同时输出 `Pass@4`、`fast_p` 和官方公式对齐的 task-best 加权分：

```powershell
python scripts/summarize_candidate_group_results.py --runner-dir tests\fixtures\candidate_group_runner_reports
```

输出：

- `outputs/metrics/rag_agent_candidate_group_summary.json`
- `outputs/reports/rag_agent_candidate_group_summary.md`

其中 `official_score_summary` 会按 `speedup -> official_raw_score -> tier_weight -> weighted_score` 汇总 t1/t2/t3 分层结果。本地示例显式使用 fixture runner 目录；云端真实评测时应改用 `outputs\npu_runner_results`。脚本默认拒绝空 runner 目录，避免把已有汇总覆盖成 `task_count=0`；真实比赛分数必须等待 accepted real Ascend NPU runner evidence。

真实 LLM 后端已预留 OpenAI-compatible 接口。当前可先检查模型 API readiness：

```powershell
python scripts/check_llm_backend.py
```

输出：

- `outputs/reports/llm_backend_readiness.json`
- `outputs/reports/llm_backend_readiness.md`

未配置模型 API 时，该报告会显示 `status=missing_env`，这只是资源缺失提示，不会被当成真实 LLM 证据。获得模型 API 资源后，可配置并执行 smoke test：

```powershell
$env:NPUAGENT_LLM_BASE_URL="https://your-compatible-endpoint/v1"
$env:NPUAGENT_LLM_API_KEY="your-api-key"
$env:NPUAGENT_LLM_MODEL="your-code-model"
python scripts/check_llm_backend.py --smoke-test
python scripts/build_llm_codegen_task_package.py
python scripts/generate_llm_candidate_metadata.py --backend openai-compatible --case t1_gelu --candidate-count 1
python scripts/generate_llm_repair_metadata.py --backend openai-compatible
```

如果模型 API 暂时不便直接连入本仓库，也可以先导出离线 codegen 请求包，把 `outputs/llm_codegen_tasks/llm_codegen_requests.jsonl` 交给外部模型流程，再导回响应：

```powershell
python scripts/build_llm_codegen_task_package.py
python scripts/import_llm_codegen_responses.py --responses outputs\llm_codegen_tasks\llm_codegen_responses.jsonl
```

输出：

- `outputs/llm_codegen_tasks/llm_codegen_requests.jsonl`
- `outputs/llm_codegen_tasks/TASK_PACKAGE_MANIFEST.json`
- `outputs/llm_codegen_tasks/LLM_CODEGEN_TASKS.md`
- `outputs/reports/llm_codegen_response_import.md`

修复链路也可以把 Fixer 的结构化建议回流到 CoderAgent：

```powershell
python scripts/generate_llm_repair_metadata.py --backend fixture
```

输出：

- `outputs/candidates/llm_repair_candidates.json`

注意：`fixture` 后端和人工 mock 响应只用于本地流程测试，开发审计不会把它计为真实 LLM 证据。只有 `llm_metadata.backend_verified=true` 且 provider 不是 `fixture` 的候选，才会推进“真实模型/LLM 代码生成后端”审计项。`build_llm_codegen_task_package.py` 只证明 13 个 lite Benchmark 的 52 条模型请求已准备好，不证明模型已真实生成可用算子；`generate_llm_repair_metadata.py` 证明 Fixer 输出能进入 CoderAgent 的修复请求，不证明修复候选已通过真实 NPU。

开发计划完成度审计可用：

```powershell
python scripts/audit_project_book.py
python scripts/audit_submission_package.py
python scripts/audit_development_plan.py
```

输出：

- `outputs/reports/submission_package_audit.json`
- `outputs/reports/submission_package_audit.md`
- `outputs/reports/development_plan_audit.json`
- `outputs/reports/development_plan_audit.md`

`submission_package_audit` 会按复赛提交物检查可运行 Agent 代码、Benchmark manifest、base/repaired `Pass@4` 提交包、云端交接包、验证报告、技术/复现/云端文档、Demo/PPT/答辩问答、项目书和资源申请包。当前本地目标是 `replay_package_ready=True`；`final_submission_ready=False` 时，阻塞项必须清楚落在人工信息或真实 NPU 指标上。

`development_plan_audit` 会把 `开发计划.md` 中的阶段门槛映射到当前证据，并明确哪些 final gates 仍需要真实昇腾 NPU 官方 runner 或外部答辩材料补齐。

复赛/答辩项目介绍网页 PPT 位于：

- `docs/presentation/index.html`
- `docs/defense_qa.md`

`docs/presentation/index.html` 是单文件横向翻页 deck，覆盖赛题背景、系统架构、候选组 `Pass@4`、AI 证据、证据边界、当前审计状态和近期上云路线。`docs/defense_qa.md` 汇总 AKG-first 取舍、`Pass@4` 口径、AI 贡献、正确性/性能验证、云端证据晋升等高频问答。两份材料中的 correctness/performance 表述都保持证据等级边界：本地 fixture 只作为工程链路证据，真实比赛指标仍等待昇腾 NPU 官方 runner。

项目书审计会输出：

- `outputs/reports/project_book_audit.json`
- `outputs/reports/project_book_audit.md`

它会读取项目书 docx，检查技术内容是否覆盖赛题要求，并单独提示团队/个人信息占位符是否仍需人工补齐。

如需按当前工程状态重新生成项目书初稿，可运行：

```powershell
# 需要 python-docx；本地缺依赖时可使用 Codex workspace bundled Python
python scripts/fill_project_book.py
python scripts/audit_project_book.py
```

`fill_project_book.py` 会把项目书技术内容更新到 AKG/AIKG-first、13 个 lite Benchmark、四候选 `Pass@4`、真实 NPU 证据边界、云端交接包和受控晋升口径；团队/联系人等人工字段仍保留占位符，除非你已在私有 `data/project_profile.json` 中填写。

资源/API 申请包可用：

```powershell
python scripts/generate_resource_application_package.py
```

输出：

- `outputs/resource_application/resource_application_package.json`
- `outputs/resource_application/resource_application_package.md`
- `outputs/resource_application/email_draft.md`
- `outputs/resource_application/submission_checklist.md`

该申请包会汇总项目书审计、P0 readiness、NPU 云端交接包、开发计划审计和 AI 资产使用证据，生成资源申请邮件草稿和提交检查清单。它会保留团队名称、联系人、邮箱、单位和仓库地址等人工字段，不会替参赛者臆造个人信息。

如需一次性补齐人工字段，可复制本地私有 profile 模板后再生成：

```powershell
# 方式一：从环境变量生成私有 profile，避免把个人信息写进命令历史之外的共享文件
$env:NPUAGENT_TEAM_NAME="你的团队名"
$env:NPUAGENT_CONTACT_NAME="你的联系人"
$env:NPUAGENT_CONTACT_EMAIL="you@example.com"
$env:NPUAGENT_AFFILIATION="你的学校或单位"
$env:NPUAGENT_GITLINK_REPO="https://www.gitlink.org.cn/owner/repo"
python scripts/init_project_profile.py --overwrite --strict

# 方式二：手动复制并编辑
Copy-Item data\project_profile.example.json data\project_profile.json
python scripts/validate_project_profile.py
python scripts/generate_resource_application_package.py
```

`init_project_profile.py` 会从 `data/project_profile.example.json` 和 `NPUAGENT_*` 环境变量生成本地私有 profile，并立即生成脱敏校验报告。`validate_project_profile.py` 会检查邮箱和 GitLink 仓库格式；报告不会写入完整联系人原文。`data/project_profile.json` 已被 `.gitignore` 和云端交接包排除，适合保存本地个人/团队信息；`data/project_profile.example.json` 只保留可提交的占位模板。申请包也会纳入 base/repaired 两组 Benchmark 静态覆盖证据。

NPU 云端交接包可用：

```powershell
python scripts/build_npu_cloud_handoff.py --overwrite
python scripts/validate_npu_cloud_handoff.py
```

输出：

- `outputs/cloud_handoff/npu_cloud_handoff/`
- `outputs/cloud_handoff/npu_cloud_handoff.tar.gz`
- `outputs/cloud_handoff/npu_cloud_handoff/HANDOFF_MANIFEST.json`
- `outputs/cloud_handoff/npu_cloud_handoff/CLOUD_COMMANDS.md`
- `outputs/reports/npu_cloud_handoff_validation.json`
- `outputs/reports/npu_cloud_handoff_validation.md`

该交接包会集中收纳候选提交包、官方 lite Benchmark、关键脚本、`SKILL.md`/Prompts、阶段报告、metrics 和 SHA256 清单，方便复制到昇腾 NPU 云环境执行。它只是上云运输与复现资产，本身不代表真实 NPU correctness/performance。

上传前自检会重新读取 tar.gz、校验 manifest 中的文件 SHA、检查关键云端命令/提交包是否齐全，并确认私有 `data/project_profile.json` 没有进入交接包。

云端官方流程可先生成计划，再在真实 NPU 云主机执行：

```powershell
python scripts/run_npu_cloud_official_flow.py --plan-only
python scripts/run_npu_cloud_official_flow.py --execute
```

`--plan-only` 只输出命令计划和报告，不会运行 NPU runner。`--execute` 会顺序执行环境检查、P0 readiness、base group smoke/full、云端回传处理、修复组生成、repaired group smoke/full 和开发计划审计，并把每一步 stdout/stderr 写入 `outputs/cloud_flow_logs/`。

如果云端流程失败，可先生成诊断报告：

```powershell
python scripts/diagnose_cloud_flow.py
```

输出：

- `outputs/reports/npu_cloud_flow_diagnostics.json`
- `outputs/reports/npu_cloud_flow_diagnostics.md`

诊断报告会定位第一个失败步骤、截取 stdout/stderr 尾部、识别常见环境/依赖/runner 问题，并给出下一步动作。该报告会随云端证据回传包一起带回本地。

云端运行完成或失败后，`run_npu_cloud_official_flow.py --execute` 会在最终 flow 报告和诊断报告写入后自动重建证据回传包，确保回传包包含最新 `npu_cloud_official_flow.*` 和 `npu_cloud_flow_diagnostics.*`。如需手动刷新，可再次运行：

```powershell
python scripts/build_npu_cloud_evidence_bundle.py --overwrite
```

输出：

- `outputs/cloud_return/npu_cloud_evidence_bundle/`
- `outputs/cloud_return/npu_cloud_evidence_bundle.tar.gz`
- `outputs/cloud_return/npu_cloud_evidence_bundle/EVIDENCE_MANIFEST.json`
- `outputs/cloud_return/npu_cloud_evidence_bundle/EVIDENCE_REPORT.md`

该回传包用于把 runner JSON、云端日志、报告、failure cases 和修复产物带回本地继续分析。它仍只是运输资产，不能替代真实 NPU 验收报告。

拿到云端回传包后，本地先安全导入并校验：

```powershell
python scripts/import_npu_cloud_evidence_bundle.py outputs\cloud_return\npu_cloud_evidence_bundle.tar.gz --overwrite
```

输出：

- `outputs/imported_cloud_evidence/npu_cloud_evidence_bundle/IMPORT_REPORT.json`
- `outputs/imported_cloud_evidence/npu_cloud_evidence_bundle/IMPORT_REPORT.md`

导入工具只解包到隔离目录，不会覆盖当前项目报告；它会校验 `EVIDENCE_MANIFEST.json` 中每个文件的 SHA256。

证据导入后，先执行受控晋升 dry-run：

```powershell
python scripts/promote_npu_cloud_evidence.py
```

输出：

- `outputs/reports/cloud_evidence_promotion.json`
- `outputs/reports/cloud_evidence_promotion.md`

该工具默认不会复制文件。若回传包仍是本地 fixture 或弱证据，会输出 `refused_weak_evidence` 并保持 `official_metric_allowed=false`；只有真实 NPU 验收报告中 `accepted_for_competition_metrics=true` 时，才允许使用 `--apply --overwrite` 将白名单路径晋升为正式 correctness/performance 指标。

当前阶段不依赖昇腾 NPU 或 AKG 环境即可运行基础一致性检查：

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
python scripts/audit_p0_readiness.py
python scripts/verify_npu_cloud_results.py --team-prefix rag_agent --runner-dir tests\fixtures\candidate_group_runner_reports --environment outputs\reports\npu_environment.json --min-task-count 1
python scripts/process_npu_cloud_return.py --team-prefix rag_agent --runner-dir tests\fixtures\candidate_group_runner_reports --environment outputs\reports\npu_environment.json --min-task-count 1
python scripts/export_failure_cases.py outputs\metrics\rag_agent_candidate_group_summary.json
python scripts/generate_project_status_report.py
python scripts/generate_ai_asset_usage_report.py
python scripts/generate_benchmark_coverage_report.py
python scripts/check_llm_backend.py
python scripts/build_llm_codegen_task_package.py
python scripts/generate_llm_repair_metadata.py --backend fixture
python scripts/audit_project_book.py
python scripts/generate_resource_application_package.py
python scripts/run_npu_cloud_official_flow.py --plan-only
python scripts/build_npu_cloud_evidence_bundle.py --overwrite
python scripts/import_npu_cloud_evidence_bundle.py outputs\cloud_return\npu_cloud_evidence_bundle.tar.gz --overwrite
python scripts/promote_npu_cloud_evidence.py
python scripts/audit_submission_package.py
python scripts/audit_development_plan.py
python scripts/build_npu_cloud_handoff.py --overwrite
python scripts/run_stage_a_preflight.py
python scripts/create_baseline_submission.py
python scripts/package_submission.py
python -m unittest discover -s tests
python .external\akg\akg_agents\benchmark\akg_kernels_bench_lite\tools\validate_submission.py outputs\submissions\baseline_copy.tar.gz --bench-dir .external\akg\akg_agents\benchmark\akg_kernels_bench_lite
```

这些检查会验证：

- `data/benchmark_manifest.json` 格式是否完整。
- 真实 `akg_kernels_bench_lite` Benchmark 任务是否能被静态扫描。
- Benchmark 摘要是否能输出到 `docs/benchmark_notes/manifest_summary.md`。
- 首批种子 Benchmark 任务是否能作为本地基线样例被加载。
- `Pass@N`、`speedup_i`、`fast_p` 指标计算是否符合赛题定义。
- 种子 Benchmark 是否具备可运行的标准实现和本地基线记录。
- 真实 Benchmark 是否能走完 Planner、4 候选草案、指标汇总和报告输出。
- 是否能生成首批非复制版 `rule_based_agent` 的 `ModelNew` 候选。
- 是否能将 4 个候选展开为 `rag_agent_cand1` 到 `rag_agent_cand4` 四个官方 runner 可评测队伍。
- 单 case correctness 脚本是否能在当前环境落盘结果；无 `torch` 时会明确标记为跳过。
- 是否能生成符合官方 runner 目录约定的 `ModelNew` baseline submission。
- 是否能把 submission 目录打包成官方校验工具接受的 `tar.gz` 结构。
- 是否能从 runner/imported metrics 一键生成修复提交包并通过官方静态校验。
- 是否能检查 NPU/torch_npu 环境，并在云端一键编排官方 runner、结果导入和失败分析。
- 是否能一键编排 `rag_agent_cand1..4` 候选组并汇总任务级 `Pass@4`。
- 是否能对回传的云端 runner JSON 做证据验收，防止 CPU fixture 或弱证据进入比赛指标。
- 是否能一键处理云端回传结果，自动刷新候选组 summary、验收报告、失败案例库和项目状态。
- 是否能通过可配置 LLM 后端生成候选元数据，并在审计中区分真实 provider 与 fixture 后端。
- 是否能把 Fixer 输出回流到 CoderAgent，形成带 RAG 上下文和修复动作的 LLM repair prompt。
- 是否能把失败候选导出为 `data/failure_cases/` 和 `docs/failure_cases/`，并进入 RAG 资产索引。
- 是否能生成阶段状态报告，清晰区分 dry-run、静态校验和真实 NPU runner 结果。
- 是否能生成 NPU 云端交接包，包含可追溯 checksum manifest 和云端执行命令。
- 是否能审计项目书技术内容，并提示提交前必须补齐的个人/团队信息占位符。
- 是否能生成资源/API 申请包，汇总上云理由、P0 就绪证据、交接包 SHA256、邮件草稿和人工补齐清单。
- 是否能生成 AI 贡献/消融准备报告，明确哪些 AI 贡献已有过程证据、哪些还需要真实 NPU 或模型 API。
- 是否能生成候选 Judge/Profiler 排序报告，解释每个任务推荐候选和性能/正确性取舍。
- 是否能生成云端官方流程 plan-only 报告，避免真实 NPU 首跑时遗漏命令或日志。
- 是否能生成 NPU 云端证据回传包，用于带回 runner JSON、日志、报告、failure cases 和修复产物。
- 是否能安全导入云端证据回传包并校验 SHA256，且不直接覆盖当前工作区。
- 是否能审计 P0 候选组上云前就绪状态，确认 8 个候选队伍都包含 6 个 P0 case 和完整 tar.gz。
- 是否能审计复赛提交包，确认重放交付物齐备，同时把人工字段和真实 NPU 指标保留为明确阻塞项。

## 后续阶段

下一步按 `开发计划.md` 推进：

1. 补齐 `outputs/resource_application/email_draft.md` 和项目书中的团队/联系人/仓库信息，申请昇腾 NPU 云资源和模型 API。
2. 将 `outputs/cloud_handoff/npu_cloud_handoff.tar.gz` 放到昇腾 NPU 云资源并解压。
3. 在云端先运行 `python scripts/run_npu_cloud_official_flow.py --plan-only` 检查命令计划，再运行 `python scripts/run_npu_cloud_official_flow.py --execute`。
4. 回传 `outputs/cloud_return/npu_cloud_evidence_bundle.tar.gz`，或在失败时至少回传 `outputs/cloud_flow_logs/` 与已生成 runner JSON。
5. 如需逐步排错，再按 `docs/npu_cloud_runbook.md` 和 `CLOUD_COMMANDS.md` 手动运行官方 `run_bench.py`。
6. 用真实失败日志驱动 Fixer/RepairGenerator 迭代。
7. 将真实指标写入项目状态报告、复赛技术报告和答辩材料。
