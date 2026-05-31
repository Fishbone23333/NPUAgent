# NPU 云环境运行手册

本文档用于阶段 C：在昇腾 NPU 云资源上运行官方 Benchmark，获得真实 correctness/performance 结果，并把结果导回本项目闭环。

## 0. 使用云端交接包

本地先生成交接包：

```bash
python scripts/build_npu_cloud_handoff.py --overwrite
python scripts/validate_npu_cloud_handoff.py
```

将以下文件复制到昇腾 NPU 云环境：

```text
outputs/cloud_handoff/npu_cloud_handoff.tar.gz
```

在云端解压并进入目录：

```bash
tar -xzf npu_cloud_handoff.tar.gz
cd npu_cloud_handoff
```

交接包内包含：

- `HANDOFF_MANIFEST.json`：随包文件、大小、SHA256、类别和云端命令。
- `HANDOFF_REPORT.md`：交接包摘要和缺失文件检查。
- `CLOUD_COMMANDS.md`：推荐执行顺序。
- `outputs/submissions/`：候选组目录和 `tar.gz` 提交包。
- `.external/akg/akg_agents/benchmark/akg_kernels_bench_lite/`：官方 lite Benchmark 与 runner/validator。

注意：交接包只是上云运输和复现资产，不能作为比赛正确性或性能成绩。只有在真实昇腾 NPU 环境中运行官方 runner 后产生的 JSON，才能进入 `Pass@4`、`speedup_i`、`fast_p` 报告。

本地可用 `data/project_profile.json` 保存团队/联系人信息来生成资源申请包；该文件不会进入云端交接包，避免把个人信息随运行资产上传。

上传前请确认 `outputs/reports/npu_cloud_handoff_validation.json` 中 `status=valid`、`missing_required_members=[]` 且 `forbidden_members_present=[]`。

## 0.1 推荐一键流程

云端解压后，建议先生成命令计划：

```bash
python scripts/run_npu_cloud_official_flow.py --plan-only
```

该命令只写出计划，不会运行 NPU runner。预期输出：

- `outputs/reports/npu_cloud_official_flow.json`
- `outputs/reports/npu_cloud_official_flow.md`

确认计划无误且当前环境已经是昇腾 NPU 云主机后，再执行：

```bash
python scripts/run_npu_cloud_official_flow.py --execute
```

该流程会顺序执行：

- `check_npu_environment`
- `audit_p0_readiness`
- `rag_agent` smoke test
- `rag_agent` official runner
- `process_npu_cloud_return --team-prefix rag_agent`
- `generate_candidate_group_repairs`
- `rag_agent_repaired_group` smoke test
- `rag_agent_repaired_group` official runner
- `process_npu_cloud_return --team-prefix rag_agent_repaired_group`，并将 repaired failure library 写到独立路径，避免覆盖 base group 的真实失败案例
- `audit_development_plan`
- `build_npu_cloud_evidence_bundle`，并在最终 flow 报告和诊断报告写入后自动重建一次证据回传包

每一步的 stdout/stderr 会写入 `outputs/cloud_flow_logs/`。如果某个必需步骤失败，默认停止在失败步骤，便于回传日志定位；如需继续收集后续错误，可加 `--continue-on-failure`。

失败后建议立刻生成诊断报告：

```bash
python scripts/diagnose_cloud_flow.py
```

该脚本会读取 `outputs/reports/npu_cloud_official_flow.json` 和 `outputs/cloud_flow_logs/`，输出：

- `outputs/reports/npu_cloud_flow_diagnostics.json`
- `outputs/reports/npu_cloud_flow_diagnostics.md`

诊断报告会标出第一个失败步骤、stdout/stderr 尾部、常见原因分类和下一步动作，并会被证据回传包自动收集。

最后阶段会生成：

- `outputs/cloud_return/npu_cloud_evidence_bundle/`
- `outputs/cloud_return/npu_cloud_evidence_bundle.tar.gz`
- `outputs/cloud_return/npu_cloud_evidence_bundle/EVIDENCE_MANIFEST.json`
- `outputs/cloud_return/npu_cloud_evidence_bundle/EVIDENCE_REPORT.md`

说明：`--execute` 会在主流程报告和失败诊断报告写入后自动重建一次证据回传包，确保回传包包含最新 `outputs/reports/npu_cloud_official_flow.*` 和 `outputs/reports/npu_cloud_flow_diagnostics.*`。如果你在云端手动修改或补充了报告，也可以再次运行 `python scripts/build_npu_cloud_evidence_bundle.py --overwrite` 手动刷新。

注意：`--execute` 只能在真实昇腾 NPU 云主机上使用。本地或 CPU 环境执行失败是预期结果，不能作为比赛成绩。

## 1. 运行前检查

在云环境中进入项目根目录后，先记录环境信息：

```bash
python scripts/check_npu_environment.py --require-npu
```

再确认 P0 候选组提交包完整：

```bash
python scripts/audit_p0_readiness.py
```

该脚本会生成：

- `outputs/reports/p0_readiness.json`
- `outputs/reports/p0_readiness.md`

只有当 `ready=true` 时，才建议继续运行候选组官方 runner。该检查只证明本地提交包完整，不代表真实 NPU correctness/performance。

同时在报告中记录：

- NPU 型号。
- CANN 版本。
- MindSpore 版本。
- AKG/AIKG 仓库 commit。
- Python、torch、torch_npu 版本。
- `akg_kernels_bench_lite` Benchmark commit。

如果 `torch_npu` 或 `torch.npu.is_available()` 不可用，本轮不能作为真实 NPU 结果，只能记录为 `missing_dependency` 或环境问题。

该脚本会生成：

- `outputs/reports/npu_environment.json`
- `outputs/reports/npu_environment.md`

## 2. 静态校验提交包

先确认提交包结构正确：

```bash
python .external/akg/akg_agents/benchmark/akg_kernels_bench_lite/tools/validate_submission.py \
  outputs/submissions/rag_agent_repaired_iter.tar.gz \
  --bench-dir .external/akg/akg_agents/benchmark/akg_kernels_bench_lite
```

预期输出包含：

```text
[OK] 验证通过
```

## 3. 准备 runner 输入目录

官方 `run_bench.py` 接收队伍目录，而不是直接接收压缩包。可以从现有目录直接跑，也可以先从压缩包解出一份隔离目录：

```bash
mkdir -p outputs/submissions_for_runner
tar -xzf outputs/submissions/rag_agent_repaired_iter.tar.gz -C outputs/submissions_for_runner
```

确认目录形态：

```text
outputs/submissions_for_runner/
└── rag_agent_repaired_iter/
    ├── meta.json
    └── t1/
        ├── gelu.py
        └── ...
```

## 4. 运行官方 Benchmark

推荐优先使用项目编排脚本，它会自动完成环境记录、官方 runner、结果导入、失败分析和项目状态报告更新。

首轮建议先用较小迭代数快速打通：

```bash
python scripts/run_npu_benchmark_iteration.py \
  --team rag_agent_repaired_iter \
  --submissions-dir outputs/submissions_for_runner \
  --require-npu \
  --dry-run-smoke
```

Smoke test 通过后，再运行正式参数：

```bash
python scripts/run_npu_benchmark_iteration.py \
  --team rag_agent_repaired_iter \
  --submissions-dir outputs/submissions_for_runner \
  --require-npu \
  --warmup 10 \
  --iterations 100 \
  --num-trials 3
```

预期生成：

```text
outputs/npu_runner_results/rag_agent_repaired_iter.json
```

如需手工运行官方 runner，可使用：

```bash
python .external/akg/akg_agents/benchmark/akg_kernels_bench_lite/tools/run_bench.py \
  outputs/submissions_for_runner \
  --team rag_agent_repaired_iter \
  --bench-dir .external/akg/akg_agents/benchmark/akg_kernels_bench_lite \
  --output outputs/npu_runner_results \
  --warmup 10 \
  --iterations 100 \
  --num-trials 3
```

## 4.1 运行 4 候选组

比赛重点指标是 `Pass@4`。本项目会把 4 个候选展开为 4 个官方 runner 可识别的队伍：

```bash
python scripts/generate_candidate_group_submissions.py \
  --team-prefix rag_agent \
  --package \
  --validate
```

生成：

```text
outputs/submissions/rag_agent_cand1/
outputs/submissions/rag_agent_cand2/
outputs/submissions/rag_agent_cand3/
outputs/submissions/rag_agent_cand4/
outputs/submissions/rag_agent_cand1.tar.gz
outputs/submissions/rag_agent_cand2.tar.gz
outputs/submissions/rag_agent_cand3.tar.gz
outputs/submissions/rag_agent_cand4.tar.gz
```

在云端推荐一键运行候选组：

```bash
python scripts/run_candidate_group_benchmark_iteration.py \
  --team-prefix rag_agent \
  --require-npu \
  --dry-run-smoke

python scripts/run_candidate_group_benchmark_iteration.py \
  --team-prefix rag_agent \
  --require-npu
```

如果已经获得模型 API 资源，可在云端生成真实 LLM 候选元数据作为 AI 技术深度证据。先检查 readiness：

```bash
python scripts/check_llm_backend.py
```

未配置时会输出 `status=missing_env`，这只是资源状态，不是失败。配置 API 后再执行 smoke test：

```bash
export NPUAGENT_LLM_BASE_URL="https://your-compatible-endpoint/v1"
export NPUAGENT_LLM_API_KEY="your-api-key"
export NPUAGENT_LLM_MODEL="your-code-model"
python scripts/check_llm_backend.py --smoke-test
python scripts/generate_llm_candidate_metadata.py \
  --backend openai-compatible \
  --case t1_gelu \
  --candidate-count 1
```

注意：只有输出中的 `backend_verified=true` 且候选 `llm_metadata.provider` 不是 `fixture`，才会被 `audit_development_plan.py` 计为真实模型/LLM 代码生成证据。不要把本地 `fixture` 后端写成真实 AI 生成效果。

如需逐个调试，也可以手动运行：

```bash
python scripts/run_npu_benchmark_iteration.py --team rag_agent_cand1 --require-npu --dry-run-smoke
python scripts/run_npu_benchmark_iteration.py --team rag_agent_cand2 --require-npu --dry-run-smoke
python scripts/run_npu_benchmark_iteration.py --team rag_agent_cand3 --require-npu --dry-run-smoke
python scripts/run_npu_benchmark_iteration.py --team rag_agent_cand4 --require-npu --dry-run-smoke

python scripts/run_npu_benchmark_iteration.py --team rag_agent_cand1 --require-npu
python scripts/run_npu_benchmark_iteration.py --team rag_agent_cand2 --require-npu
python scripts/run_npu_benchmark_iteration.py --team rag_agent_cand3 --require-npu
python scripts/run_npu_benchmark_iteration.py --team rag_agent_cand4 --require-npu
```

合并四个队伍的 runner JSON，得到任务级 `Pass@4`：

```bash
python scripts/summarize_candidate_group_results.py \
  --runner-dir outputs/npu_runner_results \
  --team-prefix rag_agent
```

如果使用 `run_candidate_group_benchmark_iteration.py`，上述汇总会自动执行。

导出失败案例库：

```bash
python scripts/export_failure_cases.py outputs/metrics/rag_agent_candidate_group_summary.json
python scripts/build_asset_index.py
```

输出：

- `data/failure_cases/index.json`
- `docs/failure_cases/index.md`
- `docs/failure_cases/*.md`

这些失败卡片会进入 RAG 资产索引，供后续 Coder/Fixer 检索。

输出：

- `outputs/metrics/rag_agent_candidate_group_summary.json`
- `outputs/reports/rag_agent_candidate_group_summary.md`

## 4.2 运行修复后的 4 候选组

当 `rag_agent_cand1..4` 已经产生真实 runner 结果并导出失败案例后，推荐生成 repaired group，并再次运行官方 Benchmark。这样可以直接对比修复前后的任务级 `Pass@4` 和 `fast_p`。

生成修复候选组：

```bash
python scripts/generate_candidate_group_repairs.py \
  --failure-library data/failure_cases/index.json \
  --base-team-prefix rag_agent \
  --target-team-prefix rag_agent_repaired_group \
  --package \
  --validate \
  --overwrite
```

先跑 smoke test：

```bash
python scripts/run_candidate_group_benchmark_iteration.py \
  --team-prefix rag_agent_repaired_group \
  --require-npu \
  --dry-run-smoke
```

再跑正式评测：

```bash
python scripts/run_candidate_group_benchmark_iteration.py \
  --team-prefix rag_agent_repaired_group \
  --require-npu
```

预期输出：

- `outputs/metrics/rag_agent_repaired_group_candidate_group_summary.json`
- `outputs/reports/rag_agent_repaired_group_candidate_group_summary.md`
- `outputs/metrics/rag_agent_repaired_group_candidate_group_iteration.json`

注意：如果 repaired group 的 runner JSON 不是在真实昇腾 NPU 环境产生，报告仍必须标记为非真实 NPU 验证，不能写入比赛成绩。

## 4.3 验收云端结果证据

候选组正式运行后，先用验收脚本判断这些 JSON 是否可以进入比赛指标：

```bash
python scripts/verify_npu_cloud_results.py \
  --team-prefix rag_agent \
  --runner-dir outputs/npu_runner_results \
  --environment outputs/reports/npu_environment.json \
  --min-task-count 6
```

预期输出：

- `outputs/reports/npu_cloud_result_verification.json`
- `outputs/reports/npu_cloud_result_verification.md`

只有当 `accepted_for_competition_metrics=true` 时，才允许把对应 `Pass@4`、`speedup_i`、`fast_p` 写入项目书、复赛报告或答辩 PPT。该脚本会同时检查：

- 环境报告中 `ready_for_official_runner=true`。
- `torch_npu` 可用且 NPU 设备数大于 0。
- `rag_agent_cand1..4` 四个官方 runner JSON 都存在。
- 候选组结果设备都是真实 NPU/Ascend。
- 候选组没有缺失队伍，任务数量达到当前 P0 门槛。
- 每个 case 至少保留 `correct_i`、`max_abs_error`、`max_rel_error`。
- 每个正确候选至少保留 `latency_ms`、`baseline_latency_ms`、`speedup_i`，否则不能作为性能指标进入复赛报告。

如果希望一键完成“汇总 -> 验收 -> 失败案例导出 -> 项目状态刷新”，使用：

```bash
python scripts/process_npu_cloud_return.py \
  --team-prefix rag_agent \
  --runner-dir outputs/npu_runner_results \
  --environment outputs/reports/npu_environment.json \
  --min-task-count 6
```

该命令会生成或刷新：

- `outputs/metrics/rag_agent_candidate_group_summary.json`
- `outputs/reports/rag_agent_candidate_group_summary.md`
- `outputs/reports/npu_cloud_result_verification.json`
- `outputs/reports/npu_cloud_result_verification.md`
- `data/failure_cases/index.json`
- `docs/failure_cases/index.md`
- `outputs/reports/project_status_report.json`
- `outputs/reports/project_status_report.md`
- `outputs/reports/npu_cloud_return_processing.md`

## 5. 导入真实 runner 结果

如果使用 `scripts/run_npu_benchmark_iteration.py`，本节和第 6/7 节已自动执行。

将官方结果转为本项目统一指标格式：

```bash
python scripts/import_runner_results.py \
  outputs/npu_runner_results/rag_agent_repaired_iter.json \
  --metrics-output outputs/metrics/npu_rag_agent_repaired_iter.json \
  --report-output outputs/reports/npu_rag_agent_repaired_iter.md
```

导入后检查：

- `candidate_results[*].correct_i`
- `candidate_results[*].latency_ms`
- `candidate_results[*].baseline_latency_ms`
- `candidate_results[*].speedup_i`
- `summary.pass_at_4`
- `summary.fast_1_0`
- `summary.fast_1_1`
- `summary.fast_1_2`

## 6. 失败分析与修复迭代

如果存在失败 case，先生成修复计划：

```bash
python scripts/analyze_failures.py \
  outputs/metrics/npu_rag_agent_repaired_iter.json \
  --output outputs/fixes/npu_rag_agent_repaired_iter_fix_plan.json \
  --report outputs/fixes/npu_rag_agent_repaired_iter_fix_plan.md
```

再运行一键修复迭代：

```bash
python scripts/run_repair_iteration.py \
  outputs/metrics/npu_rag_agent_repaired_iter.json \
  --base-team rag_agent_repaired_iter \
  --team rag_agent_repaired_iter2
```

如果目标队伍目录已存在，确认是本轮要覆盖的产物后再加：

```bash
--overwrite
```

## 7. 更新项目阶段报告

导入真实 runner 结果和修复计划后，生成最新项目状态报告：

```bash
python scripts/generate_project_status_report.py \
  --runner-metrics outputs/metrics/npu_rag_agent_repaired_iter.json \
  --fix-plan outputs/fixes/npu_rag_agent_repaired_iter_fix_plan.json \
  --report-output outputs/reports/project_status_report.md
```

如果报告中 `NPU 真实验证` 仍显示未完成，需要检查 runner JSON 的 `device` 字段是否包含 `npu`、`ascend`、`910` 或 `310` 等标识。

## 8. 回传文件清单

每次云端运行后，推荐优先生成证据回传包：

```bash
python scripts/build_npu_cloud_evidence_bundle.py --overwrite
```

回传：

```text
outputs/cloud_return/npu_cloud_evidence_bundle.tar.gz
```

该压缩包会收集 runner JSON、云端流程日志、环境报告、验证报告、候选组指标、failure cases、修复证据和 repaired submission。它是传输资产，不能把弱证据变成比赛成绩；仍以 `npu_cloud_result_verification.md` 中的 `accepted_for_competition_metrics=true` 为准。

本地收到压缩包后，先安全导入：

```powershell
python scripts/import_npu_cloud_evidence_bundle.py outputs\cloud_return\npu_cloud_evidence_bundle.tar.gz --overwrite
```

导入结果会写到：

```text
outputs/imported_cloud_evidence/npu_cloud_evidence_bundle/IMPORT_REPORT.json
outputs/imported_cloud_evidence/npu_cloud_evidence_bundle/IMPORT_REPORT.md
```

导入脚本会检查 tar 成员路径，拒绝链接文件和路径穿越，并校验 `EVIDENCE_MANIFEST.json` 中每个文件的 SHA256。它只导入到隔离目录，不会覆盖当前项目文件。

如果需要手工回传散文件，至少包括：

- `outputs/npu_runner_results/*.json`
- `outputs/cloud_flow_logs/*.log`
- `outputs/metrics/npu_*.json`
- `outputs/reports/npu_*.md`
- `outputs/fixes/npu_*_fix_plan.json`
- `outputs/fixes/npu_*_fix_plan.md`
- `outputs/reports/npu_environment.json`
- `outputs/reports/npu_environment.md`
- `outputs/reports/project_status_report.md`
- 新生成的 `outputs/submissions/*.tar.gz`

这些文件是后续计算 `Pass@4`、`speedup_i`、`fast_p`、修复收益和答辩指标图的证据来源。
