# 答辩 Demo 脚本

本文档用于复赛/决赛答辩时展示 NPUAgent 的端到端流程。演示时必须明确区分本地工程验证和真实昇腾 NPU 官方 runner 结果。

## 1. 开场说明

核心信息：

- 目标：基于 AKG/AIKG-first 路线，构建面向 `akg_kernels_bench_lite` 的算子自动生成 Agent。
- 方法：Planner、Retriever、Coder、Fixer、Reporter 组成闭环，每个任务生成 4 个官方 runner 可评测候选，用任务级 `Pass@4` 衡量正确性。
- 边界：本地 dry-run、fixture、静态校验只证明工程链路；比赛成绩必须来自真实昇腾 NPU 官方 runner JSON。

## 2. 本地门禁演示

命令：

```bash
python scripts/run_stage_a_preflight.py
```

讲解点：

- 单元测试、提交包静态校验、项目状态报告和 AI 资产使用报告会被串起来。
- 如果报告显示 `NPU 真实验证：未完成`，这是正确状态，不是失败。
- repaired candidate group 四个提交包通过静态校验后，才进入上云验证。

## 3. AI 资产与 RAG 证据

命令：

```bash
python scripts/generate_ai_asset_usage_report.py
```

讲解点：

- `outputs/reports/ai_asset_usage.md` 统计 Prompt、Skill、Benchmark notes、failure cases 在候选元数据中的引用。
- 该报告用于回答“AI 技术是否真实参与生成/修复”，不是只把 Prompt 当文档展示。
- 真实 NPU 失败案例导出后，会进入 `data/failure_cases/` 和 `docs/failure_cases/`，供 Fixer/Retriever 复用。

## 4. 云端交接包演示

命令：

```bash
python scripts/build_npu_cloud_handoff.py --overwrite
```

讲解点：

- `outputs/cloud_handoff/npu_cloud_handoff.tar.gz` 是上云材料包。
- `HANDOFF_MANIFEST.json` 给出随包文件、大小、SHA256、类别和云端命令。
- `CLOUD_COMMANDS.md` 给出官方 runner 的推荐执行顺序。
- 交接包只负责可复现移交，不代表真实正确性或性能成绩。

## 5. NPU 官方 runner 演示

云端命令：

```bash
python scripts/check_npu_environment.py --require-npu
python scripts/run_candidate_group_benchmark_iteration.py --team-prefix rag_agent --require-npu --dry-run-smoke
python scripts/run_candidate_group_benchmark_iteration.py --team-prefix rag_agent --require-npu
python scripts/verify_npu_cloud_results.py --team-prefix rag_agent --min-task-count 6
python scripts/export_failure_cases.py outputs/metrics/rag_agent_candidate_group_summary.json
python scripts/generate_candidate_group_repairs.py --failure-library data/failure_cases/index.json --base-team-prefix rag_agent --target-team-prefix rag_agent_repaired_group --package --validate --overwrite
python scripts/run_candidate_group_benchmark_iteration.py --team-prefix rag_agent_repaired_group --require-npu --dry-run-smoke
python scripts/run_candidate_group_benchmark_iteration.py --team-prefix rag_agent_repaired_group --require-npu
python scripts/generate_project_status_report.py
python scripts/audit_development_plan.py
```

讲解点：

- 第一轮 `rag_agent_cand1..4` 用于得到原始 `Pass@4` 和 `fast_p`。
- `verify_npu_cloud_results.py` 用于确认这些 JSON 是否能进入比赛指标；仅 `accepted_for_competition_metrics=true` 才能写入报告。
- 失败样例导出后进入修复库，再生成 `rag_agent_repaired_group_cand1..4`。
- 第二轮结果用于展示修复收益：正确率、错误类型分布、性能指标和典型案例。

## 6. 结果展示口径

展示顺序：

1. `outputs/reports/project_status_report.md`：全局状态、真实 NPU 边界、提交包状态。
2. `outputs/reports/*candidate_group_summary.md`：任务级 `Pass@1`、`Pass@4`、`fast_1.0/1.1/1.2`。
3. `docs/failure_cases/index.md`：真实失败案例与修复建议。
4. `outputs/reports/development_plan_audit.md`：距离最终交付还差哪些门槛。
5. `outputs/reports/npu_cloud_result_verification.md`：真实 NPU 证据是否被接受。

答辩提醒：

- 如果没有真实 NPU JSON，不展示 `speedup_i` 作为比赛结论。
- 如果只有 CPU fixture，必须说成“指标聚合链路验证”。
- 如果 repaired group 变好，要同时展示修复前后的 runner JSON 来源。
