# 错误修复技能

错误分类：

- `compile_fail_syntax`
- `compile_fail_dsl`
- `compile_fail_schedule`
- `compile_fail_backend`
- `runtime_fail`
- `wrong_result`
- `performance_regression`
- `missing_dependency`

修复顺序：

1. 先判断错误是否来自语法或 API。
2. 再判断 shape、dtype、axis、broadcast 是否与任务不一致。
3. 对数值错误新增最小复现输入。
4. 对性能问题先确认候选已经正确。
5. 每次修复只改变一个主要因素，便于回归分析。

沉淀要求：

- 每个修复案例都记录错误日志摘要。
- 每个修复案例都记录修复前后指标。
- 高频错误需要转为规则或 Prompt 约束。

当前规则化能力：

- `FixerAgent` 可以识别 `missing_dependency`、`wrong_result`、`runtime_fail`、`runner_error`、`performance_regression` 等失败。
- `analyze_failures.py` 可以读取官方 runner 导入结果，生成 JSON 修复计划和 Markdown 修复报告。
- 对 softmax 类错误，优先检查 dim、shape、数值稳定性和 dtype。
- 对环境缺失类错误，不应把候选判定为错误，应记录为环境问题并在目标环境复测。


