# Candidate Pipeline Dry Run

This report validates the workflow wiring before AKG/NPU execution is connected.

- tasks: 13
- candidates: 52
- Pass@1: 0.00
- Pass@4: 1.00
- fast_1.0: 0.25
- fast_1.1: 0.00
- fast_1.2: 0.00

## Per Task

### t1_fused_silu_and_mul

- tier: t1
- op_type: activation
- Pass@1: 0.00
- Pass@4: 1.00
- fast_1.0: 0.25

### t1_gelu

- tier: t1
- op_type: activation
- Pass@1: 0.00
- Pass@4: 1.00
- fast_1.0: 0.25

### t1_matmul_basic

- tier: t1
- op_type: matmul
- Pass@1: 0.00
- Pass@4: 1.00
- fast_1.0: 0.25

### t1_matmul_biasadd

- tier: t1
- op_type: matmul
- Pass@1: 0.00
- Pass@4: 1.00
- fast_1.0: 0.25

### t1_sigmoid_scale_sum

- tier: t1
- op_type: activation
- Pass@1: 0.00
- Pass@4: 1.00
- fast_1.0: 0.25

### t1_softmax

- tier: t1
- op_type: softmax
- Pass@1: 0.00
- Pass@4: 1.00
- fast_1.0: 0.25

### t2_add_rmsnorm_cast

- tier: t2
- op_type: normalization
- Pass@1: 0.00
- Pass@4: 1.00
- fast_1.0: 0.25

### t2_add_rmsnorm_quant

- tier: t2
- op_type: normalization
- Pass@1: 0.00
- Pass@4: 1.00
- fast_1.0: 0.25

### t2_moe_topk_softmax

- tier: t2
- op_type: softmax
- Pass@1: 0.00
- Pass@4: 1.00
- fast_1.0: 0.25

### t2_rope

- tier: t2
- op_type: position_embedding
- Pass@1: 0.00
- Pass@4: 1.00
- fast_1.0: 0.25

### t3_causal_conv1d

- tier: t3
- op_type: convolution
- Pass@1: 0.00
- Pass@4: 1.00
- fast_1.0: 0.25

### t3_decode_mla

- tier: t3
- op_type: attention
- Pass@1: 0.00
- Pass@4: 1.00
- fast_1.0: 0.25

### t3_layernorm_gated

- tier: t3
- op_type: normalization
- Pass@1: 0.00
- Pass@4: 1.00
- fast_1.0: 0.25
