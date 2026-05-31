# 性能评测与优化技能

性能指标：

- `latency_ms`
- `throughput`
- `baseline_latency_ms`
- `speedup_i`
- `fast_p`

评测要求：

- 只对 `correct_i = true` 的候选计算有效性能指标。
- 每个候选进行多轮运行，记录均值和分位数。
- 与标准实现或基线实现使用同一输入规模。

优化方向：

- 减少不必要的中间张量。
- 优先复用相似算子的成熟模板。
- 对 broadcast 和 reduction 关注访存模式。
- 对高频算子沉淀专用 Prompt 和模板。

