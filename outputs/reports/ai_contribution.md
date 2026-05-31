# AI Contribution And Ablation Readiness

## Summary

- status: `ready_for_cloud_ablation`
- local_process_evidence_ready: `True`
- competition_metric_allowed: `False`
- llm_backend_verified_for_competition: `False`
- llm_repair_prompt_flow_ready: `True`

> This report supports AI-depth scoring. It does not convert local fixture/static evidence into competition metrics.

## Process Metrics

- case_count: 13
- generation_record_count: 52
- retrieved_asset_count: 440
- asset_reference_count: 1446
- unique_asset_count: 14
- asset_index_coverage: 0.88
- repair_record_count: 3
- failure_case_count: 3
- npu_verified_failure_case_count: 0
- llm_repair_record_count: 1
- verified_llm_repair_count: 0
- base_coverage_ready: `True`
- repaired_coverage_ready: `True`

## Claim Readiness

- can_claim_ai_process_trace: `True`
- can_claim_skill_asset_usage: `True`
- can_claim_real_llm_codegen: `False`
- can_claim_fixer_to_coder_repair_flow: `True`
- can_claim_real_correctness_improvement: `False`
- can_claim_real_performance_improvement: `False`
- can_claim_real_repair_success: `False`

## Local Metric Boundary

- available: `True`
- devices: `['cpu']`
- npu_verified: `False`
- evidence_level: `local_fixture_or_dry_run`
- task_count: 2
- candidate_count: 8
- task_pass_at_4: 1.0
- task_fast_1_0: 0.5

## Ablation Matrix

| variant | evidence_level | claim_ready | current_evidence | next_required_evidence |
| --- | --- | --- | --- | --- |
| `template_only_generation` | `L0_static` | `False` | coverage_ready=True cases=13 strategies_per_case=4 | 真实 NPU runner JSON 证明 correctness/performance。 |
| `rag_augmented_generation` | `L1_process` | `False` | agent_trace=complete records=52 retrieved_assets=440 asset_references=1446 | 在真实 NPU 结果上对比 RAG 前后 Pass@4、错误类型和 fast_p。 |
| `repair_augmented_generation` | `L1_process` | `False` | repaired_coverage_ready=True repairs=3 npu_verified_failures=0 | 真实 NPU 失败日志、修复后复测 JSON 和 promotion manifest。 |
| `fixer_to_coder_repair_loop` | `L1_process` | `False` | record_count=1 verified_llm_repair_count=0 | 配置真实模型 API 并导回非 fixture 的 repair responses。 |
| `real_llm_codegen` | `external_required` | `False` | status=missing_env config_complete=False backend_verified=False | 配置模型 API 后运行 smoke test 和 openai-compatible candidate metadata 生成。 |
| `npu_verified_agent_loop` | `external_required` | `False` | status=weak_or_local_evidence accepted=False | 在云端执行官方 flow，回传 evidence bundle，并经受控晋升。 |

## Next Required Evidence

- 配置模型 API 并运行 python scripts/check_llm_backend.py --smoke-test。
- 在真实昇腾 NPU 云主机运行 python scripts/run_npu_cloud_official_flow.py --execute。
- 回传并导入 outputs/cloud_return/npu_cloud_evidence_bundle.tar.gz。
- 通过 promotion dry-run/正式晋升后，重新生成本报告用于复赛答辩。

> This report quantifies AI process evidence and ablation readiness. Local fixture/static evidence must not be presented as competition correctness or performance before accepted real Ascend NPU runner evidence exists.
