# 归约算子生成技能

适用算子：

- `reduce_sum`
- `reduce_max`
- `reduce_mean`
- `sigmoid_scale_sum`
- `softmax`

生成要点：

- 必须明确 reduction axis。
- 必须明确是否 `keepdims`。
- `reduce_mean` 需要确认除数和 dtype 行为。
- `softmax` 需要关注数值稳定性，通常应沿指定维度减去最大值。

常见错误：

- axis 顺序错误。
- 输出 shape 少维或多维。
- `keepdims` 与标准实现不一致。
- 浮点误差容差设置过严。

验证要点：

- 覆盖首维、末维和多维归约。
- 包含小 shape，便于人工核对。

