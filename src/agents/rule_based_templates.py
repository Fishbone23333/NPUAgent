from __future__ import annotations

from textwrap import dedent


TEMPLATES: dict[str, str] = {
    "t1_fused_silu_and_mul": """
        import torch
        import torch.nn as nn


        class ModelNew(nn.Module):
            def __init__(self):
                super(ModelNew, self).__init__()

            def forward(self, combined):
                hidden = combined.shape[-1] // 2
                x = combined[..., :hidden]
                y = combined[..., hidden:]
                return torch.nn.functional.silu(x) * y
        """,
    "t1_gelu": """
        import torch
        import torch.nn as nn


        class ModelNew(nn.Module):
            def __init__(self):
                super(ModelNew, self).__init__()

            def forward(self, input_tensor):
                return torch.nn.functional.gelu(input_tensor)
        """,
    "t1_matmul_basic": """
        import torch
        import torch.nn as nn


        class ModelNew(nn.Module):
            def __init__(self):
                super(ModelNew, self).__init__()

            def forward(self, a, b):
                return torch.matmul(a, b)
        """,
    "t1_matmul_biasadd": """
        import torch
        import torch.nn as nn


        class ModelNew(nn.Module):
            def __init__(self):
                super(ModelNew, self).__init__()

            def forward(self, a, b, bias):
                return torch.matmul(a, b) + bias
        """,
    "t1_sigmoid_scale_sum": """
        import torch


        class ModelNew(torch.nn.Module):
            def __init__(self):
                super(ModelNew, self).__init__()

            def forward(self, x, bias):
                t1 = x * 2.0
                t2 = t1 + bias
                t3 = torch.sigmoid(t2)
                return torch.sum(t3, dim=-1, keepdim=True)
        """,
    "t1_softmax": """
        import torch
        import torch.nn as nn


        class ModelNew(nn.Module):
            def __init__(self, dim=-1):
                super(ModelNew, self).__init__()
                self.dim = dim

            def forward(self, input_tensor):
                return torch.softmax(input_tensor, dim=self.dim)
        """,
    "t2_add_rmsnorm_cast": """
        import torch
        import torch.nn as nn


        class ModelNew(nn.Module):
            def __init__(self, epsilon=1e-6, target_dtype=torch.float16):
                super(ModelNew, self).__init__()
                self.epsilon = epsilon
                self.target_dtype = target_dtype

            def forward(self, x, residual, gamma):
                x_added = x + residual
                variance = x_added.pow(2).mean(dim=-1, keepdim=True)
                normalized = x_added * torch.rsqrt(variance + self.epsilon)
                return (normalized * gamma).to(self.target_dtype)
        """,
    "t2_add_rmsnorm_quant": """
        import torch
        import torch.nn as nn


        class ModelNew(nn.Module):
            def __init__(self, epsilon=1e-6):
                super(ModelNew, self).__init__()
                self.epsilon = epsilon

            def forward(self, x, residual, gamma, scale, zero_point):
                x_added = x + residual
                rstd = torch.rsqrt(x_added.pow(2).mean(dim=-1, keepdim=True) + self.epsilon)
                output = (x_added * rstd) * gamma
                return torch.round(output / scale + zero_point).clamp(-128, 127).to(torch.int8)
        """,
    "t2_moe_topk_softmax": """
        import torch
        import torch.nn as nn


        class ModelNew(nn.Module):
            def __init__(self, top_k=2):
                super(ModelNew, self).__init__()
                self.top_k = top_k

            def forward(self, gating_logits):
                gating_probs = torch.nn.functional.softmax(gating_logits, dim=-1)
                top_k_probs, top_k_indices = torch.topk(gating_probs, self.top_k, dim=-1)
                top_k_probs = top_k_probs / torch.sum(top_k_probs, dim=-1, keepdim=True)
                return top_k_probs, top_k_indices
        """,
    "t2_rope": """
        import torch
        import torch.nn as nn

        try:
            import torch_npu
        except Exception:
            torch_npu = None


        class ModelNew(nn.Module):
            def __init__(self):
                super(ModelNew, self).__init__()

            def forward(self, x, cos, sin):
                if torch_npu is not None and hasattr(torch_npu, "npu_rotary_mul"):
                    return torch_npu.npu_rotary_mul(x, cos, sin)
                x1, x2 = torch.chunk(x, 2, dim=-1)
                rotated = torch.cat((-x2, x1), dim=-1)
                return cos * x + sin * rotated
        """,
    "t3_causal_conv1d": """
        import torch
        import torch.nn as nn
        import torch.nn.functional as F


        class ModelNew(nn.Module):
            def __init__(self, activation="silu"):
                super(ModelNew, self).__init__()
                self.activation = activation

            def forward(self, x, conv_state, weight, bias, conv_state_indices):
                width = weight.shape[1]
                x_3d = x.unsqueeze(-1)
                x_padded = torch.cat([conv_state, x_3d], dim=-1).to(weight.dtype)
                out = F.conv1d(x_padded, weight.unsqueeze(1), bias, padding=0, groups=x.shape[1])
                out = out.squeeze(-1)
                if self.activation == "silu":
                    out = F.silu(out)
                conv_state.copy_(x_padded[:, :, -(width - 1):])
                return out.to(x.dtype)
        """,
    "t3_decode_mla": """
        import torch
        import torch.nn as nn


        class ModelNew(nn.Module):
            def __init__(self, sm_scale, page_size):
                super(ModelNew, self).__init__()
                self.sm_scale = sm_scale
                self.page_size = page_size

            def forward(self, q, k_nope_buffer, k_rope_buffer, v_buffer, seq_lens, block_table):
                batch = q.shape[0]
                num_q_heads = q.shape[1]
                qk_nope_dim = k_nope_buffer.shape[-1]
                qk_rope_dim = k_rope_buffer.shape[-1]
                num_kv_heads = k_nope_buffer.shape[2]
                v_dim = v_buffer.shape[-1]
                outputs = []
                for index in range(batch):
                    kv_len = int(seq_lens[index].item())
                    q_i = q[index:index + 1]
                    q_nope = q_i[:, :, :qk_nope_dim]
                    q_rope = q_i[:, :, qk_nope_dim:qk_nope_dim + qk_rope_dim]
                    num_blocks = (kv_len + self.page_size - 1) // self.page_size
                    block_ids = block_table[index, :num_blocks]
                    k_nope = k_nope_buffer[block_ids].reshape(-1, num_kv_heads, qk_nope_dim)[:kv_len]
                    k_rope = k_rope_buffer[block_ids].reshape(-1, num_kv_heads, qk_rope_dim)[:kv_len]
                    v = v_buffer[block_ids].reshape(-1, num_kv_heads, v_dim)[:kv_len]
                    if num_q_heads != num_kv_heads:
                        rep_factor = num_q_heads // num_kv_heads
                        k_nope = torch.repeat_interleave(k_nope, rep_factor, dim=1)
                        k_rope = torch.repeat_interleave(k_rope, rep_factor, dim=1)
                        v = torch.repeat_interleave(v, rep_factor, dim=1)
                    qk_nope = torch.einsum("qhd,khd->hqk", q_nope, k_nope).float()
                    qk_rope = torch.einsum("qhd,khd->hqk", q_rope, k_rope).float()
                    score = torch.softmax((qk_nope + qk_rope) * self.sm_scale, dim=-1).to(v.dtype)
                    outputs.append(torch.einsum("hqk,khd->qhd", score, v))
                return torch.cat(outputs, dim=0)
        """,
    "t3_layernorm_gated": """
        import torch
        import torch.nn as nn


        class ModelNew(nn.Module):
            def __init__(self, eps=1e-6, norm_before_gate=True, is_rms_norm=True):
                super(ModelNew, self).__init__()
                self.eps = eps
                self.norm_before_gate = norm_before_gate
                self.is_rms_norm = is_rms_norm

            def forward(self, x, weight, z=None):
                if self.is_rms_norm:
                    variance = x.pow(2).mean(dim=-1, keepdim=True)
                    x_normed = x * torch.rsqrt(variance + self.eps) * weight
                else:
                    mean = x.mean(dim=-1, keepdim=True)
                    variance = x.var(dim=-1, keepdim=True, unbiased=False)
                    x_normed = (x - mean) * torch.rsqrt(variance + self.eps) * weight
                if z is None:
                    return x_normed
                gate = torch.sigmoid(z)
                if self.norm_before_gate:
                    return x_normed * gate
                x_gated = x * gate
                variance = x_gated.pow(2).mean(dim=-1, keepdim=True)
                return x_gated * torch.rsqrt(variance + self.eps) * weight
        """,
}

STRATEGY_TEMPLATES: dict[str, dict[str, str]] = {
    "t1_fused_silu_and_mul": {
        "correctness_first": TEMPLATES["t1_fused_silu_and_mul"],
        "template_reuse": """
            import torch
            import torch.nn as nn


            class ModelNew(nn.Module):
                def __init__(self):
                    super(ModelNew, self).__init__()

                def forward(self, combined):
                    x, y = torch.chunk(combined, 2, dim=-1)
                    return torch.nn.functional.silu(x) * y
            """,
        "shape_specialized": """
            import torch
            import torch.nn as nn


            class ModelNew(nn.Module):
                def __init__(self):
                    super(ModelNew, self).__init__()

                def forward(self, combined):
                    x = combined[..., :4096]
                    y = combined[..., 4096:]
                    return x * torch.sigmoid(x) * y
            """,
        "performance_oriented": """
            import torch
            import torch.nn as nn

            try:
                import torch_npu
            except Exception:
                torch_npu = None


            class ModelNew(nn.Module):
                def __init__(self):
                    super(ModelNew, self).__init__()

                def forward(self, combined):
                    if torch_npu is not None and hasattr(torch_npu, "npu_swiglu"):
                        return torch_npu.npu_swiglu(combined, dim=-1)
                    x, y = torch.chunk(combined, 2, dim=-1)
                    return torch.nn.functional.silu(x) * y
            """,
    },
    "t1_gelu": {
        "correctness_first": TEMPLATES["t1_gelu"],
        "template_reuse": """
            import torch
            import torch.nn as nn


            class ModelNew(nn.Module):
                def __init__(self):
                    super(ModelNew, self).__init__()

                def forward(self, input_tensor):
                    return 0.5 * input_tensor * (1.0 + torch.erf(input_tensor / 1.4142135623730951))
            """,
        "shape_specialized": """
            import torch
            import torch.nn as nn


            class ModelNew(nn.Module):
                def __init__(self):
                    super(ModelNew, self).__init__()

                def forward(self, input_tensor):
                    return input_tensor * 0.5 * (1.0 + torch.erf(input_tensor * 0.7071067811865476))
            """,
        "performance_oriented": """
            import torch
            import torch.nn as nn


            class ModelNew(nn.Module):
                def __init__(self):
                    super(ModelNew, self).__init__()

                def forward(self, input_tensor):
                    return torch.nn.functional.gelu(input_tensor, approximate="none")
            """,
    },
    "t1_matmul_basic": {
        "correctness_first": TEMPLATES["t1_matmul_basic"],
        "template_reuse": """
            import torch
            import torch.nn as nn


            class ModelNew(nn.Module):
                def __init__(self):
                    super(ModelNew, self).__init__()

                def forward(self, a, b):
                    return a @ b
            """,
        "shape_specialized": """
            import torch
            import torch.nn as nn


            class ModelNew(nn.Module):
                def __init__(self):
                    super(ModelNew, self).__init__()

                def forward(self, a, b):
                    return torch.mm(a, b)
            """,
        "performance_oriented": TEMPLATES["t1_matmul_basic"],
    },
    "t1_matmul_biasadd": {
        "correctness_first": TEMPLATES["t1_matmul_biasadd"],
        "template_reuse": """
            import torch
            import torch.nn as nn


            class ModelNew(nn.Module):
                def __init__(self):
                    super(ModelNew, self).__init__()

                def forward(self, a, b, bias):
                    out = a @ b
                    return out + bias
            """,
        "shape_specialized": """
            import torch
            import torch.nn as nn


            class ModelNew(nn.Module):
                def __init__(self):
                    super(ModelNew, self).__init__()

                def forward(self, a, b, bias):
                    return torch.add(torch.matmul(a, b), bias)
            """,
        "performance_oriented": """
            import torch
            import torch.nn as nn


            class ModelNew(nn.Module):
                def __init__(self):
                    super(ModelNew, self).__init__()

                def forward(self, a, b, bias):
                    return torch.matmul(a, b).add(bias)
            """,
    },
    "t1_sigmoid_scale_sum": {
        "correctness_first": TEMPLATES["t1_sigmoid_scale_sum"],
        "template_reuse": """
            import torch
            import torch.nn as nn


            class ModelNew(nn.Module):
                def __init__(self):
                    super(ModelNew, self).__init__()

                def forward(self, x, bias):
                    return torch.sigmoid(x * 2.0 + bias).sum(dim=-1, keepdim=True)
            """,
        "shape_specialized": """
            import torch
            import torch.nn as nn


            class ModelNew(nn.Module):
                def __init__(self):
                    super(ModelNew, self).__init__()

                def forward(self, x, bias):
                    scaled = torch.add(x, x)
                    return torch.sum(torch.sigmoid(scaled + bias), dim=-1, keepdim=True)
            """,
        "performance_oriented": """
            import torch
            import torch.nn as nn


            class ModelNew(nn.Module):
                def __init__(self):
                    super(ModelNew, self).__init__()

                def forward(self, x, bias):
                    z = x.mul(2.0).add(bias)
                    return z.sigmoid().sum(dim=-1, keepdim=True)
            """,
    },
    "t1_softmax": {
        "correctness_first": TEMPLATES["t1_softmax"],
        "template_reuse": """
            import torch
            import torch.nn as nn


            class ModelNew(nn.Module):
                def __init__(self, dim=-1):
                    super(ModelNew, self).__init__()
                    self.dim = dim

                def forward(self, input_tensor):
                    return torch.nn.functional.softmax(input_tensor, dim=self.dim)
            """,
        "shape_specialized": """
            import torch
            import torch.nn as nn


            class ModelNew(nn.Module):
                def __init__(self, dim=-1):
                    super(ModelNew, self).__init__()
                    self.dim = dim

                def forward(self, input_tensor):
                    shifted = input_tensor - input_tensor.max(dim=self.dim, keepdim=True).values
                    exp_value = torch.exp(shifted)
                    return exp_value / exp_value.sum(dim=self.dim, keepdim=True)
            """,
        "performance_oriented": """
            import torch
            import torch.nn as nn


            class ModelNew(nn.Module):
                def __init__(self, dim=-1):
                    super(ModelNew, self).__init__()
                    self.dim = dim

                def forward(self, input_tensor):
                    return input_tensor.softmax(dim=self.dim)
            """,
    },
    "t2_add_rmsnorm_cast": {
        "correctness_first": TEMPLATES["t2_add_rmsnorm_cast"],
        "template_reuse": TEMPLATES["t2_add_rmsnorm_cast"],
        "shape_specialized": """
            import torch
            import torch.nn as nn


            class ModelNew(nn.Module):
                def __init__(self, epsilon=1e-6, target_dtype=torch.float16):
                    super(ModelNew, self).__init__()
                    self.epsilon = epsilon
                    self.target_dtype = target_dtype

                def forward(self, x, residual, gamma):
                    x_added = torch.add(x, residual)
                    rstd = torch.rsqrt(torch.mean(x_added * x_added, dim=-1, keepdim=True) + self.epsilon)
                    return (x_added * rstd * gamma).to(self.target_dtype)
            """,
        "performance_oriented": """
            import torch
            import torch.nn as nn


            class ModelNew(nn.Module):
                def __init__(self, epsilon=1e-6, target_dtype=torch.float16):
                    super(ModelNew, self).__init__()
                    self.epsilon = epsilon
                    self.target_dtype = target_dtype

                def forward(self, x, residual, gamma):
                    y = x.add(residual)
                    return y.mul(torch.rsqrt(y.pow(2).mean(dim=-1, keepdim=True).add(self.epsilon))).mul(gamma).to(self.target_dtype)
            """,
    },
    "t2_add_rmsnorm_quant": {
        "correctness_first": TEMPLATES["t2_add_rmsnorm_quant"],
        "template_reuse": TEMPLATES["t2_add_rmsnorm_quant"],
        "shape_specialized": """
            import torch
            import torch.nn as nn


            class ModelNew(nn.Module):
                def __init__(self, epsilon=1e-6):
                    super(ModelNew, self).__init__()
                    self.epsilon = epsilon

                def forward(self, x, residual, gamma, scale, zero_point):
                    y = x + residual
                    y = y * torch.rsqrt(torch.mean(y * y, dim=-1, keepdim=True) + self.epsilon) * gamma
                    return torch.clamp(torch.round(y / scale + zero_point), -128, 127).to(torch.int8)
            """,
        "performance_oriented": """
            import torch
            import torch.nn as nn


            class ModelNew(nn.Module):
                def __init__(self, epsilon=1e-6):
                    super(ModelNew, self).__init__()
                    self.epsilon = epsilon

                def forward(self, x, residual, gamma, scale, zero_point):
                    y = x.add(residual)
                    y = y.mul(torch.rsqrt(y.pow(2).mean(dim=-1, keepdim=True).add(self.epsilon))).mul(gamma)
                    return y.div(scale).add(zero_point).round().clamp(-128, 127).to(torch.int8)
            """,
    },
    "t2_moe_topk_softmax": {
        "correctness_first": TEMPLATES["t2_moe_topk_softmax"],
        "template_reuse": """
            import torch
            import torch.nn as nn


            class ModelNew(nn.Module):
                def __init__(self, top_k=2):
                    super(ModelNew, self).__init__()
                    self.top_k = top_k

                def forward(self, gating_logits):
                    probs = gating_logits.softmax(dim=-1)
                    values, indices = torch.topk(probs, k=self.top_k, dim=-1)
                    return values / values.sum(dim=-1, keepdim=True), indices
            """,
        "shape_specialized": """
            import torch
            import torch.nn as nn


            class ModelNew(nn.Module):
                def __init__(self, top_k=2):
                    super(ModelNew, self).__init__()
                    self.top_k = top_k

                def forward(self, gating_logits):
                    shifted = gating_logits - gating_logits.max(dim=-1, keepdim=True).values
                    probs = torch.exp(shifted)
                    probs = probs / probs.sum(dim=-1, keepdim=True)
                    values, indices = torch.topk(probs, self.top_k, dim=-1)
                    return values / values.sum(dim=-1, keepdim=True), indices
            """,
        "performance_oriented": TEMPLATES["t2_moe_topk_softmax"],
    },
    "t2_rope": {
        "correctness_first": TEMPLATES["t2_rope"],
        "template_reuse": """
            import torch
            import torch.nn as nn


            class ModelNew(nn.Module):
                def __init__(self):
                    super(ModelNew, self).__init__()

                def forward(self, x, cos, sin):
                    x1, x2 = torch.chunk(x, 2, dim=-1)
                    return cos * x + sin * torch.cat((-x2, x1), dim=-1)
            """,
        "shape_specialized": """
            import torch
            import torch.nn as nn


            class ModelNew(nn.Module):
                def __init__(self):
                    super(ModelNew, self).__init__()

                def forward(self, x, cos, sin):
                    half = x.shape[-1] // 2
                    rotated = torch.cat((-x[..., half:], x[..., :half]), dim=-1)
                    return x * cos + rotated * sin
            """,
        "performance_oriented": TEMPLATES["t2_rope"],
    },
    "t3_causal_conv1d": {
        "correctness_first": TEMPLATES["t3_causal_conv1d"],
        "template_reuse": TEMPLATES["t3_causal_conv1d"],
        "shape_specialized": """
            import torch
            import torch.nn as nn
            import torch.nn.functional as F


            class ModelNew(nn.Module):
                def __init__(self, activation="silu"):
                    super(ModelNew, self).__init__()
                    self.activation = activation

                def forward(self, x, conv_state, weight, bias, conv_state_indices):
                    x_padded = torch.cat([conv_state, x.unsqueeze(-1)], dim=-1).to(weight.dtype)
                    out = F.conv1d(x_padded, weight.unsqueeze(1), bias, groups=x.shape[1]).squeeze(-1)
                    conv_state.copy_(x_padded[:, :, -(weight.shape[1] - 1):])
                    return F.silu(out).to(x.dtype) if self.activation == "silu" else out.to(x.dtype)
            """,
        "performance_oriented": TEMPLATES["t3_causal_conv1d"],
    },
    "t3_decode_mla": {
        "correctness_first": TEMPLATES["t3_decode_mla"],
        "template_reuse": TEMPLATES["t3_decode_mla"],
        "shape_specialized": TEMPLATES["t3_decode_mla"],
        "performance_oriented": TEMPLATES["t3_decode_mla"],
    },
    "t3_layernorm_gated": {
        "correctness_first": TEMPLATES["t3_layernorm_gated"],
        "template_reuse": TEMPLATES["t3_layernorm_gated"],
        "shape_specialized": """
            import torch
            import torch.nn as nn


            class ModelNew(nn.Module):
                def __init__(self, eps=1e-6, norm_before_gate=True, is_rms_norm=True):
                    super(ModelNew, self).__init__()
                    self.eps = eps
                    self.norm_before_gate = norm_before_gate
                    self.is_rms_norm = is_rms_norm

                def forward(self, x, weight, z=None):
                    if self.is_rms_norm:
                        centered = x
                        variance = centered.pow(2).mean(dim=-1, keepdim=True)
                    else:
                        centered = x - x.mean(dim=-1, keepdim=True)
                        variance = centered.pow(2).mean(dim=-1, keepdim=True)
                    normalized = centered * torch.rsqrt(variance + self.eps) * weight
                    if z is None:
                        return normalized
                    gate = torch.sigmoid(z)
                    return normalized * gate if self.norm_before_gate else (x * gate) * torch.rsqrt((x * gate).pow(2).mean(dim=-1, keepdim=True) + self.eps) * weight
            """,
        "performance_oriented": TEMPLATES["t3_layernorm_gated"],
    },
}


REPAIR_TEMPLATES: dict[str, dict[str, str]] = {
    "t1_softmax": {
        "wrong_result": """
            import torch
            import torch.nn as nn


            class ModelNew(nn.Module):
                def __init__(self, dim=-1):
                    super(ModelNew, self).__init__()
                    self.dim = dim

                def forward(self, input_tensor):
                    shifted = input_tensor - torch.max(input_tensor, dim=self.dim, keepdim=True).values
                    numerator = torch.exp(shifted)
                    denominator = torch.sum(numerator, dim=self.dim, keepdim=True)
                    return numerator / denominator
            """,
    }
}


def supported_benchmark_ids() -> list[str]:
    return sorted(TEMPLATES)


def render_rule_based_model(benchmark_id: str) -> str:
    if benchmark_id not in TEMPLATES:
        raise KeyError(f"No rule-based template for {benchmark_id}")
    return dedent(TEMPLATES[benchmark_id]).strip() + "\n"


def render_strategy_model(benchmark_id: str, strategy: str) -> str:
    try:
        template = STRATEGY_TEMPLATES[benchmark_id][strategy]
    except KeyError as exc:
        raise KeyError(f"No strategy template for {benchmark_id} / {strategy}") from exc
    return dedent(template).strip() + "\n"


def supported_strategy_keys() -> list[tuple[str, str]]:
    return sorted((benchmark_id, strategy) for benchmark_id, rules in STRATEGY_TEMPLATES.items() for strategy in rules)


def render_repair_model(benchmark_id: str, error_type: str) -> str:
    try:
        template = REPAIR_TEMPLATES[benchmark_id][error_type]
    except KeyError as exc:
        raise KeyError(f"No repair template for {benchmark_id} / {error_type}") from exc
    return dedent(template).strip() + "\n"


def supported_repair_keys() -> list[tuple[str, str]]:
    return sorted((benchmark_id, error_type) for benchmark_id, rules in REPAIR_TEMPLATES.items() for error_type in rules)
