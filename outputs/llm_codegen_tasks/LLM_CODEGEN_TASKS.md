# LLM Codegen Task Package

## Summary

- status: `complete`
- request_count: 52
- selected_cases: `['t1_fused_silu_and_mul', 't1_gelu', 't1_matmul_basic', 't1_matmul_biasadd', 't1_sigmoid_scale_sum', 't1_softmax', 't2_add_rmsnorm_cast', 't2_add_rmsnorm_quant', 't2_moe_topk_softmax', 't2_rope', 't3_causal_conv1d', 't3_decode_mla', 't3_layernorm_gated']`
- missing_cases: `[]`
- candidate_count_per_case: 4
- retrieval_limit: 5

> A task package is request evidence, not model-output evidence.

## Requests

| request_id | case | tier | strategy | retrieved_assets |
| --- | --- | --- | --- | ---: |
| `t1_fused_silu_and_mul:correctness_first:1` | `t1_fused_silu_and_mul` | `t1` | `correctness_first` | 9 |
| `t1_fused_silu_and_mul:template_reuse:2` | `t1_fused_silu_and_mul` | `t1` | `template_reuse` | 9 |
| `t1_fused_silu_and_mul:shape_specialized:3` | `t1_fused_silu_and_mul` | `t1` | `shape_specialized` | 9 |
| `t1_fused_silu_and_mul:performance_oriented:4` | `t1_fused_silu_and_mul` | `t1` | `performance_oriented` | 9 |
| `t1_gelu:correctness_first:1` | `t1_gelu` | `t1` | `correctness_first` | 8 |
| `t1_gelu:template_reuse:2` | `t1_gelu` | `t1` | `template_reuse` | 8 |
| `t1_gelu:shape_specialized:3` | `t1_gelu` | `t1` | `shape_specialized` | 8 |
| `t1_gelu:performance_oriented:4` | `t1_gelu` | `t1` | `performance_oriented` | 8 |
| `t1_matmul_basic:correctness_first:1` | `t1_matmul_basic` | `t1` | `correctness_first` | 8 |
| `t1_matmul_basic:template_reuse:2` | `t1_matmul_basic` | `t1` | `template_reuse` | 8 |
| `t1_matmul_basic:shape_specialized:3` | `t1_matmul_basic` | `t1` | `shape_specialized` | 8 |
| `t1_matmul_basic:performance_oriented:4` | `t1_matmul_basic` | `t1` | `performance_oriented` | 8 |
| `t1_matmul_biasadd:correctness_first:1` | `t1_matmul_biasadd` | `t1` | `correctness_first` | 9 |
| `t1_matmul_biasadd:template_reuse:2` | `t1_matmul_biasadd` | `t1` | `template_reuse` | 9 |
| `t1_matmul_biasadd:shape_specialized:3` | `t1_matmul_biasadd` | `t1` | `shape_specialized` | 9 |
| `t1_matmul_biasadd:performance_oriented:4` | `t1_matmul_biasadd` | `t1` | `performance_oriented` | 9 |
| `t1_sigmoid_scale_sum:correctness_first:1` | `t1_sigmoid_scale_sum` | `t1` | `correctness_first` | 10 |
| `t1_sigmoid_scale_sum:template_reuse:2` | `t1_sigmoid_scale_sum` | `t1` | `template_reuse` | 10 |
| `t1_sigmoid_scale_sum:shape_specialized:3` | `t1_sigmoid_scale_sum` | `t1` | `shape_specialized` | 10 |
| `t1_sigmoid_scale_sum:performance_oriented:4` | `t1_sigmoid_scale_sum` | `t1` | `performance_oriented` | 10 |
| `t1_softmax:correctness_first:1` | `t1_softmax` | `t1` | `correctness_first` | 11 |
| `t1_softmax:template_reuse:2` | `t1_softmax` | `t1` | `template_reuse` | 11 |
| `t1_softmax:shape_specialized:3` | `t1_softmax` | `t1` | `shape_specialized` | 11 |
| `t1_softmax:performance_oriented:4` | `t1_softmax` | `t1` | `performance_oriented` | 11 |
| `t2_add_rmsnorm_cast:correctness_first:1` | `t2_add_rmsnorm_cast` | `t2` | `correctness_first` | 9 |
| `t2_add_rmsnorm_cast:template_reuse:2` | `t2_add_rmsnorm_cast` | `t2` | `template_reuse` | 9 |
| `t2_add_rmsnorm_cast:shape_specialized:3` | `t2_add_rmsnorm_cast` | `t2` | `shape_specialized` | 9 |
| `t2_add_rmsnorm_cast:performance_oriented:4` | `t2_add_rmsnorm_cast` | `t2` | `performance_oriented` | 9 |
| `t2_add_rmsnorm_quant:correctness_first:1` | `t2_add_rmsnorm_quant` | `t2` | `correctness_first` | 9 |
| `t2_add_rmsnorm_quant:template_reuse:2` | `t2_add_rmsnorm_quant` | `t2` | `template_reuse` | 9 |
| `t2_add_rmsnorm_quant:shape_specialized:3` | `t2_add_rmsnorm_quant` | `t2` | `shape_specialized` | 9 |
| `t2_add_rmsnorm_quant:performance_oriented:4` | `t2_add_rmsnorm_quant` | `t2` | `performance_oriented` | 9 |
| `t2_moe_topk_softmax:correctness_first:1` | `t2_moe_topk_softmax` | `t2` | `correctness_first` | 10 |
| `t2_moe_topk_softmax:template_reuse:2` | `t2_moe_topk_softmax` | `t2` | `template_reuse` | 10 |
| `t2_moe_topk_softmax:shape_specialized:3` | `t2_moe_topk_softmax` | `t2` | `shape_specialized` | 10 |
| `t2_moe_topk_softmax:performance_oriented:4` | `t2_moe_topk_softmax` | `t2` | `performance_oriented` | 10 |
| `t2_rope:correctness_first:1` | `t2_rope` | `t2` | `correctness_first` | 6 |
| `t2_rope:template_reuse:2` | `t2_rope` | `t2` | `template_reuse` | 6 |
| `t2_rope:shape_specialized:3` | `t2_rope` | `t2` | `shape_specialized` | 6 |
| `t2_rope:performance_oriented:4` | `t2_rope` | `t2` | `performance_oriented` | 6 |
| `t3_causal_conv1d:correctness_first:1` | `t3_causal_conv1d` | `t3` | `correctness_first` | 6 |
| `t3_causal_conv1d:template_reuse:2` | `t3_causal_conv1d` | `t3` | `template_reuse` | 6 |
| `t3_causal_conv1d:shape_specialized:3` | `t3_causal_conv1d` | `t3` | `shape_specialized` | 6 |
| `t3_causal_conv1d:performance_oriented:4` | `t3_causal_conv1d` | `t3` | `performance_oriented` | 6 |
| `t3_decode_mla:correctness_first:1` | `t3_decode_mla` | `t3` | `correctness_first` | 6 |
| `t3_decode_mla:template_reuse:2` | `t3_decode_mla` | `t3` | `template_reuse` | 6 |
| `t3_decode_mla:shape_specialized:3` | `t3_decode_mla` | `t3` | `shape_specialized` | 6 |
| `t3_decode_mla:performance_oriented:4` | `t3_decode_mla` | `t3` | `performance_oriented` | 6 |
| `t3_layernorm_gated:correctness_first:1` | `t3_layernorm_gated` | `t3` | `correctness_first` | 9 |
| `t3_layernorm_gated:template_reuse:2` | `t3_layernorm_gated` | `t3` | `template_reuse` | 9 |
| `t3_layernorm_gated:shape_specialized:3` | `t3_layernorm_gated` | `t3` | `shape_specialized` | 9 |
| `t3_layernorm_gated:performance_oriented:4` | `t3_layernorm_gated` | `t3` | `performance_oriented` | 9 |

> This package prepares auditable LLM code-generation requests. It is not real LLM evidence until responses are imported with backend_verified=true from a non-fixture provider.
