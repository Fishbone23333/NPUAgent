from __future__ import annotations

from typing import Any


def make_sample_inputs(task: dict[str, Any]) -> dict[str, Any]:
    op_name = task["op_name"]
    if op_name == "add":
        return {"x": [1.0, -2.0, 0.5, 4.0], "y": [3.0, 5.0, -0.5, 2.0]}
    if op_name == "broadcast_add":
        return {
            "x": [[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]],
            "bias": [0.5, -1.0, 2.0],
        }
    if op_name == "reduce_sum":
        return {"x": [[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]]}
    raise NotImplementedError(f"No seed reference input for op: {op_name}")


def execute_reference(task: dict[str, Any], inputs: dict[str, Any]) -> Any:
    op_name = task["op_name"]
    if op_name == "add":
        return [left + right for left, right in zip(inputs["x"], inputs["y"])]
    if op_name == "broadcast_add":
        bias = inputs["bias"]
        return [[value + bias[index] for index, value in enumerate(row)] for row in inputs["x"]]
    if op_name == "reduce_sum":
        return [sum(row) for row in inputs["x"]]
    raise NotImplementedError(f"No seed reference implementation for op: {op_name}")

