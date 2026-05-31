# 复现说明

## 1. 本地基础检查

阶段 A 推荐先运行一键本地预检：

```powershell
python scripts/run_stage_a_preflight.py
```

预期结果：

- `stage_a_preflight=pass`
- `outputs/reports/stage_a_preflight.json`
- `outputs/reports/stage_a_preflight.md`

该预检会自动运行单元测试、校验 repaired candidate group 提交包、生成项目状态报告，并确认当前 CPU fixture 或 dry-run 没有被误标为真实 NPU 成绩。

如需单独复现 AI 资产使用证据：

```powershell
python scripts/generate_llm_candidate_metadata.py --backend fixture --case t1_gelu --candidate-count 1
python scripts/generate_ai_asset_usage_report.py
```

预期输出：

- `outputs/reports/ai_asset_usage.json`
- `outputs/reports/ai_asset_usage.md`

报告会统计 Prompt、Skill、Benchmark notes 和 failure cases 在候选元数据中的引用次数、覆盖任务和未使用资产。当前报告是 AI/RAG/Skill 使用证据，不替代真实 NPU correctness/performance。

真实 LLM 后端使用 OpenAI-compatible 环境变量。未拿到模型 API 前，先生成 readiness 报告：

```powershell
python scripts/check_llm_backend.py
```

该命令不会发起真实模型请求，只检查环境变量并写出：

- `outputs/reports/llm_backend_readiness.json`
- `outputs/reports/llm_backend_readiness.md`

拿到模型 API 后，再配置环境变量并执行 smoke test 和候选元数据生成：

```powershell
$env:NPUAGENT_LLM_BASE_URL="https://your-compatible-endpoint/v1"
$env:NPUAGENT_LLM_API_KEY="your-api-key"
$env:NPUAGENT_LLM_MODEL="your-code-model"
python scripts/check_llm_backend.py --smoke-test
python scripts/generate_llm_candidate_metadata.py --backend openai-compatible --case t1_gelu --candidate-count 1
```

`fixture` 只用于本地连通性测试，不会被开发审计计为真实 LLM 证据。

如需审计当前项目距离 `开发计划.md` 的完成度：

```powershell
python scripts/audit_project_book.py
python scripts/audit_development_plan.py
```

预期输出：

- `outputs/reports/development_plan_audit.json`
- `outputs/reports/development_plan_audit.md`

该审计会明确区分本地已完成证据、部分完成项、缺失项，以及必须依赖真实昇腾 NPU 官方 runner 的 `external_required` 门槛。

项目书审计输出：

- `outputs/reports/project_book_audit.json`
- `outputs/reports/project_book_audit.md`

若 `technical_content_ready=true` 且 `submit_ready=false`，表示技术方案内容已覆盖赛题要求，但团队名称、队长姓名、联系方式等个人信息仍需提交前人工补齐。

如需按当前工程状态重新生成项目书初稿，可运行：

```powershell
# 需要 python-docx；本地缺依赖时可使用 Codex workspace bundled Python
python scripts/fill_project_book.py
python scripts/audit_project_book.py
```

脚本会把项目书技术内容更新到 AKG/AIKG-first、13 个 lite Benchmark、四候选 `Pass@4`、真实 NPU 证据边界、云端交接包和受控晋升口径；团队/联系人等人工字段仍需参赛者人工确认。

如需生成昇腾 NPU 云资源和模型 API 申请材料：

```powershell
python scripts/generate_resource_application_package.py
```

预期输出：

- `outputs/resource_application/resource_application_package.json`
- `outputs/resource_application/resource_application_package.md`
- `outputs/resource_application/email_draft.md`
- `outputs/resource_application/submission_checklist.md`

默认输出会保留团队名称、联系人、邮箱、单位和项目仓库等人工字段。若状态为 `needs_personal_info`，表示技术证据已具备，但这些个人/团队信息仍需参赛者提交前补齐。

推荐使用本地私有 profile 补齐人工字段：

```powershell
Copy-Item data\project_profile.example.json data\project_profile.json
# 编辑 data\project_profile.json
python scripts/validate_project_profile.py
python scripts/generate_resource_application_package.py
```

`validate_project_profile.py` 会生成 `outputs/reports/project_profile_validation.json/md`，只记录字段状态和脱敏预览，不写入完整联系人原文。`data/project_profile.json` 不会提交到仓库，也不会进入云端交接包；申请包会同时汇总 base/repaired 两组 Benchmark 静态覆盖报告，方便说明上云前候选组已完整准备。

如需把当前本地材料移交到昇腾 NPU 云环境，先生成交接包：

```powershell
python scripts/build_npu_cloud_handoff.py --overwrite
python scripts/validate_npu_cloud_handoff.py
```

预期输出：

- `outputs/cloud_handoff/npu_cloud_handoff/`
- `outputs/cloud_handoff/npu_cloud_handoff.tar.gz`
- `outputs/cloud_handoff/npu_cloud_handoff/HANDOFF_MANIFEST.json`
- `outputs/cloud_handoff/npu_cloud_handoff/CLOUD_COMMANDS.md`
- `outputs/reports/npu_cloud_handoff_validation.json`
- `outputs/reports/npu_cloud_handoff_validation.md`

`HANDOFF_MANIFEST.json` 包含每个随包文件的大小、SHA256、类别和云端执行命令。该交接包只证明上云材料完整，不替代真实 NPU runner 结果。

上传前自检会验证压缩包 SHA、manifest 文件校验、关键文件存在性和私有 profile 排除状态。只有 `status=valid` 时才建议上传云端。

如需在云端执行前检查完整命令计划：

```powershell
python scripts/run_npu_cloud_official_flow.py --plan-only
```

预期输出：

- `outputs/reports/npu_cloud_official_flow.json`
- `outputs/reports/npu_cloud_official_flow.md`

`--plan-only` 不会运行真实 NPU runner。拿到昇腾 NPU 云资源并确认环境后，可在云端执行：

```bash
python scripts/run_npu_cloud_official_flow.py --execute
```

该命令会按顺序运行环境检查、P0 readiness、base group smoke/full、云端回传处理、修复候选生成、repaired group smoke/full 和开发计划审计，并将每步日志写入 `outputs/cloud_flow_logs/`。

云端运行完成或失败后，可单独生成证据回传包：

```powershell
python scripts/build_npu_cloud_evidence_bundle.py --overwrite
```

预期输出：

- `outputs/cloud_return/npu_cloud_evidence_bundle/`
- `outputs/cloud_return/npu_cloud_evidence_bundle.tar.gz`
- `outputs/cloud_return/npu_cloud_evidence_bundle/EVIDENCE_MANIFEST.json`
- `outputs/cloud_return/npu_cloud_evidence_bundle/EVIDENCE_REPORT.md`

该回传包用于把 runner JSON、云端日志、验证报告、failure cases、修复产物和项目状态报告带回本地继续处理。它不会把 CPU fixture 或弱证据升级为比赛成绩。

如果云端官方流程失败，建议先生成诊断报告：

```powershell
python scripts/diagnose_cloud_flow.py
```

该命令会生成 `outputs/reports/npu_cloud_flow_diagnostics.json` 和 `outputs/reports/npu_cloud_flow_diagnostics.md`，用于快速定位第一个失败步骤和常见环境/依赖/runner 问题。

本地拿到回传包后，先导入到隔离目录并校验 SHA256：

```powershell
python scripts/import_npu_cloud_evidence_bundle.py outputs\cloud_return\npu_cloud_evidence_bundle.tar.gz --overwrite
```

预期输出：

- `outputs/imported_cloud_evidence/npu_cloud_evidence_bundle/IMPORT_REPORT.json`
- `outputs/imported_cloud_evidence/npu_cloud_evidence_bundle/IMPORT_REPORT.md`

导入工具会拒绝路径穿越和链接文件，并校验 `EVIDENCE_MANIFEST.json` 中每个文件的 SHA256；它不会把回传内容直接覆盖到当前项目目录。

阶段 0 的检查不需要 NPU 环境：

```powershell
python scripts/check_stage0.py
python scripts/sync_benchmark_manifest.py
python scripts/summarize_benchmark_manifest.py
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
python scripts/process_npu_cloud_return.py --team-prefix rag_agent --runner-dir tests\fixtures\candidate_group_runner_reports --environment outputs\reports\npu_environment.json --min-task-count 1
python scripts/export_failure_cases.py outputs\metrics\rag_agent_candidate_group_summary.json
python scripts/generate_project_status_report.py
python scripts/generate_ai_asset_usage_report.py
python scripts/audit_project_book.py
python scripts/generate_resource_application_package.py
python scripts/run_npu_cloud_official_flow.py --plan-only
python scripts/build_npu_cloud_evidence_bundle.py --overwrite
python scripts/import_npu_cloud_evidence_bundle.py outputs\cloud_return\npu_cloud_evidence_bundle.tar.gz --overwrite
python scripts/audit_development_plan.py
python scripts/build_npu_cloud_handoff.py --overwrite
python scripts/run_stage_a_preflight.py
python scripts/create_baseline_submission.py
python scripts/package_submission.py
python -m unittest discover -s tests
python .external\akg\akg_agents\benchmark\akg_kernels_bench_lite\tools\validate_submission.py outputs\submissions\baseline_copy.tar.gz --bench-dir .external\akg\akg_agents\benchmark\akg_kernels_bench_lite
```

预期结果：

- Benchmark manifest 可以被加载。
- 种子任务数量大于 0。
- `Pass@N`、`speedup_i`、`fast_p` 指标计算通过测试。
- 真实 Benchmark 可以完成干跑版候选流水线并输出报告。
- baseline submission 可以通过官方静态校验。
- 4 候选可以展开为 4 个官方 runner 队伍目录与 tar.gz 包，用于真实 `Pass@4` 评测。
- 修复迭代脚本可以从 runner/imported metrics 生成修复提交包，并通过官方静态校验。
- NPU 环境检查脚本可以输出当前 Python/torch/torch_npu/MindSpore/AKG 状态。
- NPU Benchmark 编排脚本可以在云端串联环境记录、官方 runner、结果导入、失败分析和阶段报告。
- 候选组 Benchmark 编排脚本可以串联 4 个候选队伍并汇总任务级 `Pass@4`。
- 失败案例导出脚本可以把失败候选沉淀为 JSON 和 Markdown 经验卡，并进入 RAG 资产索引。
- 项目状态报告可以汇总 Benchmark、候选、Runner、修复、资产和提交包状态。
- NPU 云端交接包可以把候选提交包、官方 lite Benchmark、关键脚本、文档、报告和 checksum manifest 集中输出。
- 项目书审计可以检查 docx 是否覆盖技术方案、AKG/Benchmark、AI Agent、正确性/性能、技能资产和计划安排。
- 资源/API 申请包可以生成邮件草稿、附件清单、P0 就绪摘要和人工补齐清单。
- 云端官方流程脚本可以生成 plan-only 报告，并在真实 NPU 云主机上用 `--execute` 顺序运行首跑和修复复测流程。
- NPU 云端证据回传包可以收集 runner JSON、云端日志、报告、failure cases 和修复产物，便于本地继续分析。
- NPU 云端证据回传包导入脚本可以安全解包到隔离目录并校验 SHA256。
- P0 readiness 审计可以检查 `rag_agent_cand1..4` 与 `rag_agent_repaired_group_cand1..4` 是否都覆盖 6 个 P0 case、`ModelNew` 和 tar.gz 包。
- 云端回传处理脚本可以从 runner JSON 自动刷新候选组 summary、NPU 证据验收、失败案例库和项目状态报告。

## 2. Benchmark 同步

赛题 Benchmark 地址：

```text
https://atomgit.com/mindspore/akg/tree/br_agents/akg_agents/benchmark/akg_kernels_bench_lite
```

同步真实 Benchmark 后，需要更新：

- `data/benchmark_manifest.json`
- `docs/benchmark_notes/`
- 每个任务的 `problem_path`
- 每个任务的 `reference_impl`
- 每个任务的 `baseline_cmd`
- 每个任务的 `baseline_latency_ms`

## 3. NPU/AKG 环境

阶段 1 之后需要在昇腾 NPU 环境中运行。环境信息需要记录到最终报告：

- CANN 版本
- MindSpore 版本
- AKG/AIKG 仓库 commit
- Python 版本
- NPU 型号
- 驱动和运行时版本

详细云端执行步骤见 `docs/npu_cloud_runbook.md`。

如果使用交接包，先在云端解压：

```bash
tar -xzf npu_cloud_handoff.tar.gz
cd npu_cloud_handoff
```

云端推荐入口：

```powershell
python scripts\run_npu_cloud_official_flow.py --plan-only
python scripts\run_npu_cloud_official_flow.py --execute
```

如果需要逐步调试，也可以手动运行：

```powershell
python scripts\check_npu_environment.py --require-npu
python scripts\run_npu_benchmark_iteration.py --team rag_agent_repaired_iter --require-npu --dry-run-smoke
python scripts\run_npu_benchmark_iteration.py --team rag_agent_repaired_iter --require-npu
```

候选组 `Pass@4` 推荐入口：

```powershell
python scripts\generate_candidate_group_submissions.py --team-prefix rag_agent --package --validate
python scripts\run_candidate_group_benchmark_iteration.py --team-prefix rag_agent --require-npu --dry-run-smoke
python scripts\run_candidate_group_benchmark_iteration.py --team-prefix rag_agent --require-npu
python scripts\verify_npu_cloud_results.py --team-prefix rag_agent --min-task-count 6
python scripts\export_failure_cases.py outputs\metrics\rag_agent_candidate_group_summary.json
python scripts\build_asset_index.py
```

`verify_npu_cloud_results.py` 是真实结果的门禁：如果当前只是 CPU fixture、dry-run、缺少 `torch_npu` 的本地环境，脚本会输出非 accepted 状态，并且这些指标不能写成比赛成绩。

## 4. 基线评测

每个 Benchmark 任务需要先记录标准实现或基线实现：

```text
benchmark_id
reference_impl
baseline_cmd
baseline_latency_ms
baseline_output_path
```

只有完成基线评测后，才能计算生成候选的 `speedup_i` 和 `fast_p`。

## 5. 阶段报告

本地或云端每完成一轮迭代后，运行：

```powershell
python scripts/generate_project_status_report.py
```

默认输出：

- `outputs/reports/project_status_report.json`
- `outputs/reports/project_status_report.md`

如果已经获得真实 NPU runner 结果，使用：

```powershell
python scripts/generate_project_status_report.py --runner-metrics outputs\metrics\npu_rag_agent_repaired_iter.json --fix-plan outputs\fixes\npu_rag_agent_repaired_iter_fix_plan.json
```
