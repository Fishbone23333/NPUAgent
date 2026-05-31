# t1_gelu Case Note

## 基本信息

- benchmark_id: `t1_gelu`
- tier: `t1`
- op_type: `activation`
- dtype: `float32`
- input: `input_tensor`
- input shape: `[32, 512, 1024]`
- reference: `.external/akg/akg_agents/benchmark/akg_kernels_bench_lite/t1/gelu.py`

## 参考语义

参考实现调用：

```python
torch.nn.functional.gelu(input_tensor)
```

数学语义为 GELU 激活函数：

```text
output = 0.5 * x * (1 + erf(x / sqrt(2)))
```

## 当前候选

已生成 `rule_based_agent` 的 `ModelNew`：

```python
class ModelNew(nn.Module):
    def __init__(self):
        super(ModelNew, self).__init__()

    def forward(self, input_tensor):
        return torch.nn.functional.gelu(input_tensor)
```

该候选不是从参考文件复制得到，而是由 `src/agents/rule_based_templates.py` 中的模板生成。

## 当前验证状态

已完成：

- 生成 submission 文件：`outputs/submissions/rule_based_agent/t1/gelu.py`
- 打包：`outputs/submissions/rule_based_agent.tar.gz`
- 官方静态校验：通过

未完成：

- 本地缺少 `torch`，暂不能执行真实 correctness。
- 需要在 NPU/AKG 环境中运行官方 runner，获得真实 correctness、latency、speedup 和 score。

## 后续优化方向

- 首先用该 PyTorch 等价实现跑通官方 correctness。
- 然后尝试 AKG/DSL 或 NPU fused 实现。
- 对比 `torch.nn.functional.gelu` 与生成 kernel 的性能差异。
- 将真实运行结果写入 `outputs/metrics/` 并更新 `fast_p`。

