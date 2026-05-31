# NPUAgent 阶段状态报告

## 结论摘要

- Benchmark 任务数：13，状态：`real_benchmark_synced_static_scan`。
- 本地 dry-run 候选数：52，Pass@4：1.00。
- Runner 导入候选数：1，Pass@4：1.00。
- 候选组任务数：0，任务级 Pass@4：0.00。
- NPU 真实验证：未完成。
- 资产索引文档数：16，提交包数：13。

> 注意：dry-run 只验证 Agent 工作流、指标计算和报告链路，不能作为比赛真实正确性或性能成绩。

## Benchmark 覆盖

- schema_version: `0.2`
- task_count: 13
- counts_by_type: `{'activation': 3, 'matmul': 2, 'softmax': 2, 'normalization': 3, 'position_embedding': 1, 'convolution': 1, 'attention': 1}`

## 本地候选闭环

- candidates: 52
- compile_success_rate: 1.00
- runtime_success_rate: 1.00
- Pass@1: 0.00
- Pass@4: 1.00
- fast_1.0: 0.25
- fast_1.1: 0.00
- fast_1.2: 0.00
- failure_type_counts: `{'dry_run_wrong_result': 26}`

## Runner 导入状态

- device: `npu`
- candidates: 1
- correct_count: 1
- Pass@1: 1.00
- Pass@4: 1.00
- fast_1.0: 0.00
- fast_1.1: 0.00
- fast_1.2: 0.00
- failure_type_counts: `{}`

当前尚未发现真实昇腾 NPU runner 结果。后续必须在 MindSpore/AKG/Ascend 环境运行官方 Benchmark，才能确认 `correct_i`、`latency_ms`、`speedup_i` 和 `fast_p`。

## 候选组 Pass@4 状态

- available: `False`
- team_prefix: `None`
- task_count: 0
- candidate_count: 0
- devices: `[]`
- npu_verified: `False`
- task Pass@1: 0.00
- task Pass@4: 0.00
- task fast_1.0: 0.00
- task fast_1.1: 0.00
- task fast_1.2: 0.00

## 自动修复状态

- failed_count: 0
- suggestion_count: 0
- error_type_counts: `{}`

## AI 资产状态

- document_count: 16
- counts_by_type: `{'doc': 7, 'prompt': 4, 'skill': 5}`

## 提交包状态

| team/package | type | detail |
| --- | --- | --- |
| `baseline_copy` | dir | case_files=13 |
| `rag_agent` | dir | case_files=13 |
| `rag_agent_cand1` | dir | case_files=13 |
| `rag_agent_cand2` | dir | case_files=13 |
| `rag_agent_cand3` | dir | case_files=13 |
| `rag_agent_cand4` | dir | case_files=13 |
| `rag_agent_repaired` | dir | case_files=6 |
| `rag_agent_repaired_group_cand1` | dir | case_files=13 |
| `rag_agent_repaired_group_cand2` | dir | case_files=13 |
| `rag_agent_repaired_group_cand3` | dir | case_files=13 |
| `rag_agent_repaired_group_cand4` | dir | case_files=13 |
| `rag_agent_repaired_iter` | dir | case_files=6 |
| `rule_based_agent` | dir | case_files=6 |
| `baseline_copy.tar.gz` | tar.gz | size_bytes=5868 |
| `rag_agent.tar.gz` | tar.gz | size_bytes=2696 |
| `rag_agent_cand1.tar.gz` | tar.gz | size_bytes=2744 |
| `rag_agent_cand2.tar.gz` | tar.gz | size_bytes=2641 |
| `rag_agent_cand3.tar.gz` | tar.gz | size_bytes=2670 |
| `rag_agent_cand4.tar.gz` | tar.gz | size_bytes=2692 |
| `rag_agent_repaired.tar.gz` | tar.gz | size_bytes=1047 |
| `rag_agent_repaired_group_cand1.tar.gz` | tar.gz | size_bytes=2915 |
| `rag_agent_repaired_group_cand2.tar.gz` | tar.gz | size_bytes=2729 |
| `rag_agent_repaired_group_cand3.tar.gz` | tar.gz | size_bytes=2811 |
| `rag_agent_repaired_group_cand4.tar.gz` | tar.gz | size_bytes=2871 |
| `rag_agent_repaired_iter.tar.gz` | tar.gz | size_bytes=1045 |
| `rule_based_agent.tar.gz` | tar.gz | size_bytes=970 |

## 下一步行动

1. 在昇腾 NPU 云资源上运行 `rag_agent_cand1..4` 候选组，导入真实 runner JSON。
2. 用 `summarize_candidate_group_results.py` 汇总任务级 `Pass@4` 和 `fast_p`。
3. 用 `analyze_failures.py` 分析真实失败样例，扩展 `skills/error_fix/SKILL.md`。
4. 将修复计划重新生成提交包并通过官方静态校验。
5. 将真实正确性、性能指标和典型案例写入复赛技术报告与答辩材料。
