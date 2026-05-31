# 基础逐元素算子生成技能

适用算子：

- `add`
- `sub`
- `mul`
- `div`
- `relu`
- `silu`
- `gelu`
- `sigmoid`

生成要点：

- 输入和输出 shape 通常一致。
- 第一版候选优先保证逐元素语义正确。
- dtype 优先保持与输入一致。
- `div` 需要考虑除零和数值稳定性。
- 激活函数需要确认近似公式和标准实现是否一致。

验证要点：

- 覆盖固定小 shape、随机 shape 和真实 Benchmark shape。
- 输入中包含 0、负数、极大值和极小值。
- 与标准实现比较 `max_abs_error` 和 `max_rel_error`。

