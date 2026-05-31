# Benchmark Manifest Summary

- source: https://atomgit.com/mindspore/akg/tree/br_agents/akg_agents/benchmark/akg_kernels_bench_lite
- source_commit: f93d3d83538775e3f8f48578b0cd22b99cd788f3
- task_count: 13
- status: real_benchmark_synced_static_scan

## t1

| benchmark_id | op_type | dtype | forward_args |
| --- | --- | --- | --- |
| `t1_fused_silu_and_mul` | activation | float32 | `combined` |
| `t1_gelu` | activation | float32 | `input_tensor` |
| `t1_matmul_basic` | matmul | bfloat16 | `a, b` |
| `t1_matmul_biasadd` | matmul | float16 | `a, b, bias` |
| `t1_sigmoid_scale_sum` | activation | float32 | `x, bias` |
| `t1_softmax` | softmax | float32 | `input_tensor` |

## t2

| benchmark_id | op_type | dtype | forward_args |
| --- | --- | --- | --- |
| `t2_add_rmsnorm_cast` | normalization | float16 | `x, residual, gamma` |
| `t2_add_rmsnorm_quant` | normalization | float32 | `x, residual, gamma, scale, zero_point` |
| `t2_moe_topk_softmax` | softmax | float32 | `gating_logits` |
| `t2_rope` | position_embedding | float16 | `x, cos, sin` |

## t3

| benchmark_id | op_type | dtype | forward_args |
| --- | --- | --- | --- |
| `t3_causal_conv1d` | convolution | float16 | `x, conv_state, weight, bias, conv_state_indices` |
| `t3_decode_mla` | attention | float32 | `q, k_nope_buffer, k_rope_buffer, v_buffer, seq_lens, block_table` |
| `t3_layernorm_gated` | normalization | float16 | `x, weight, z` |
