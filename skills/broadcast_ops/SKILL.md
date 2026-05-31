# 广播算子生成技能

适用算子：

- `broadcast_add`
- `broadcast_mul`
- `bias_add`
- `matmul_biasadd`

生成要点：

- 明确 broadcast 维度从右向左对齐。
- 输出 shape 是输入 shape 的广播结果。
- bias 类输入需要确认是最后一维广播还是指定 axis 广播。

常见错误：

- axis 理解错误。
- shape 对齐方向错误。
- 输出 shape 与标准实现不一致。

验证要点：

- 使用二维、三维和含 1 维度的样例。
- 增加不能广播的负例，用于 Planner 检查。

