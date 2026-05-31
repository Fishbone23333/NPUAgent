# 技术方案设计

## 1. 背景与目标

本项目面向昇腾 NPU 场景下的算子自动生成任务，目标是在社区 Benchmark 上完成从问题描述到可执行算子候选的自动生成，并输出正确性、性能和可复现性验证结果。

项目采用 AKG/AIKG 作为主线方案，结合 RAG、结构化 Prompt、多 Agent 工作流和自动验证脚本，形成“生成-验证-修复-评测-沉淀”的闭环。

## 2. 赛题要求对齐

| 赛题要求 | 技术方案 |
| --- | --- |
| 算子生成 | `Planner Agent` 解析任务，`Coder Agent` 基于 AKG/DSL 模板生成候选实现 |
| 正确性验证 | `Validator Agent` 运行候选并与标准实现比对，统计 `Pass@N` |
| 性能验证 | `Profiler Agent` 统计延迟、吞吐量、`speedup_i` 和 `fast_p` |
| AI 方案设计 | 文档化模型调用、RAG、Agent 工作流、Prompt、验证和修复策略 |
| AI 辅助资产 | 沉淀 `skills/`、`prompts/`、错误修复规则和算子开发指南 |

## 3. Agent 工作流

```text
Benchmark Task
  -> Planner Agent
  -> Retriever Agent
  -> Coder Agent
  -> Compiler/Runner
  -> Validator Agent
  -> Profiler Agent
  -> Fixer Agent
  -> Judge/Reporter Agent
```

### Planner Agent

输入 Benchmark 任务，输出结构化算子计划，包括算子类型、数学语义、shape 约束、dtype、broadcast/reduction 规则和候选生成策略。

### Retriever Agent

从 AKG 样例、Benchmark 样例、历史成功候选、错误修复案例和技能文档中检索上下文，供生成和修复阶段使用。

### Coder Agent

根据 Planner 输出、检索上下文和 Prompt 模板生成多个候选实现。默认每个任务生成 4 个候选，用于 `Pass@4`。

当前实现已将候选从“元数据中的 4 个草案”升级为“官方 runner 可评测的 4 个队伍”。`scripts/generate_candidate_group_submissions.py` 会生成 `rag_agent_cand1` 到 `rag_agent_cand4`，每个队伍包含同一批 Benchmark case 的第 N 个候选实现。NPU 环境运行四个队伍后，`scripts/summarize_candidate_group_results.py` 会按 `benchmark_id` 聚合候选结果，计算任务级 `Pass@1`、`Pass@4`、`fast_1.0/1.1/1.2`。云端可直接使用 `scripts/run_candidate_group_benchmark_iteration.py` 一键完成四队伍 runner、导入和汇总。

### Validator Agent

负责候选编译状态、运行状态、结果比对和误差统计。正确性是性能统计的前置条件。

### Profiler Agent

对正确候选进行多轮性能测试，记录执行时间、吞吐量和相对基线加速比。

### Fixer Agent

根据编译错误、运行错误、数值错误或性能退化原因，选择规则修复、Prompt 修复或重新生成。

当前 `FixerAgent` 使用规则优先策略，先将失败候选归类为 `missing_dependency`、`wrong_result`、`runtime_fail`、`runner_error`、`performance_regression` 等错误类型，再输出 likely causes、actions、regression tests 和 prompt hint。后续可把 prompt hint 直接接入 LLM 修复。

当前 `RepairGenerator` 可以读取 Fixer 输出，为已支持错误类型生成修复候选代码，并写回新的 submission 目录。示例：`t1_softmax/wrong_result` 会生成显式稳定版 softmax 候选。

### Reporter Agent

汇总候选结果，生成正确性报告、性能报告、失败分析和技能库更新建议。

## 4. 指标定义

### 正确性

- `correct_i`：候选 `i` 是否通过数值比对。
- `Pass@1`：第一个候选是否正确。
- `Pass@4`：四个候选中是否至少一个正确。

### 性能

- `speedup_i = baseline_latency_ms / generated_latency_ms`
- `fast_p = 1 / N * sum(1(correct_i and speedup_i > p))`

项目默认统计 `fast_1.0`、`fast_1.1`、`fast_1.2`。

## 5. Benchmark 与 Runner 接入

当前通过 `scripts/sync_benchmark_manifest.py` 静态扫描真实 `akg_kernels_bench_lite`，生成 `data/benchmark_manifest.json`，覆盖 `t1/t2/t3` 共 13 个任务。

提交与评测链路分为三层：

- `scripts/generate_rule_based_submission.py`：生成首批非复制版 `ModelNew` 候选。
- `scripts/generate_candidate_group_submissions.py`：将 4 个候选展开为 4 个官方 runner 队伍，用于真实 `Pass@4`。
- `scripts/package_submission.py`：将 submission 目录打包为官方校验工具接受的 `tar.gz`。
- `scripts/import_runner_results.py`：导入官方 `tools/run_bench.py` 输出的 JSON，并转换为统一 `candidate_results`。
- `scripts/summarize_candidate_group_results.py`：合并 `rag_agent_cand1..4` 的 runner JSON，输出任务级 `Pass@4` 和 `fast_p`。
- `scripts/run_candidate_group_benchmark_iteration.py`：一键运行或导入候选组 runner 结果，并自动生成候选组汇总报告。
- `scripts/export_failure_cases.py`：从 runner 或候选组指标导出失败案例库，生成 JSON 与 Markdown 经验卡。
- `scripts/analyze_failures.py`：读取 `candidate_results` 或官方 runner JSON，生成结构化修复计划和 Markdown 报告。
- `scripts/generate_repair_submission.py`：根据修复计划生成 repaired submission 和修复候选元数据。

## 6. RAG 设计

检索数据分为五类：

- AKG/AIKG 官方示例与 Benchmark 代码。
- 历史成功候选。
- 历史失败候选和修复记录。
- 算子族技能文档。
- 性能优化经验卡片。

当前轻量实现：

- `scripts/build_asset_index.py` 会把 `prompts/`、`skills/`、`docs/benchmark_notes/` 编成 `data/asset_index.json`。
- 失败候选会通过 `scripts/export_failure_cases.py` 写入 `docs/failure_cases/`，并进入同一个资产索引。
- `scripts/retrieve_task_context.py --case t1_gelu` 会基于 Benchmark 任务字段生成查询，并输出相关 Prompt、Skill 和 case note。
- `RetrieverAgent` 已接入生成链路，可根据 `OperatorPlan` 检索相关上下文。
- `CoderAgent` 会把检索上下文写入候选元数据，并为已支持 case 生成首个规则模板候选。
- 当前检索采用关键词匹配，后续可替换为向量检索或混合检索，不影响上层 Coder/Fixer 接口。

## 7. 当前实现阶段

当前仓库处于阶段 0 到阶段 4 的基础建设期：

- 已建立开发计划和项目骨架。
- 已同步真实 `akg_kernels_bench_lite` Benchmark manifest。
- 已实现本地指标计算与 manifest 校验。
- 已生成首批 `rule_based_agent` 的 t1 `ModelNew` 候选，并通过官方 submission 静态校验。
- 已实现官方 runner JSON 导入器，可将真实评测结果转成统一 `candidate_results` 和 `Pass@N/fast_p` 汇总。
- 已实现轻量 Prompt/Skill 资产检索，并已接入 `Planner + Retriever + Coder` 生成链路。
- 已生成 `rag_agent` submission 和候选元数据，并通过官方 submission 静态校验。
- 已生成 `rag_agent_cand1..4` 候选组提交包，并通过官方 submission 静态校验。
- 已实现规则版 `FixerAgent` 和失败分析脚本，可从 runner 结果生成修复计划。
- 已实现规则版 `RepairGenerator`，可从修复计划生成 `rag_agent_repaired` submission，并通过官方静态校验。
- 当前本地缺少 `torch`，真实 correctness/performance 需要在 NPU/AKG 环境中执行。
- 下一步需要在目标环境中跑通 `t1_gelu` 的 correctness 和性能基线。

