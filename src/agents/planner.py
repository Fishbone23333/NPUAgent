from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class OperatorPlan:
    benchmark_id: str
    op_name: str
    op_type: str
    dtype: str
    input_shapes: list[Any]
    output_shape: Any
    generation_hints: list[str]
    validation_hints: list[str]
    performance_hints: list[str]


class PlannerAgent:
    """Deterministic first-pass planner for Benchmark tasks."""

    def plan(self, task: dict[str, Any]) -> OperatorPlan:
        op_type = task["op_type"]
        generation_hints = ["Generate a conservative correctness-first candidate."]
        validation_hints = ["Compare against the reference implementation with tolerance."]
        performance_hints = ["Measure only candidates that passed correctness checks."]

        if op_type == "broadcast":
            generation_hints.append("Apply right-aligned broadcasting semantics.")
            validation_hints.append("Include shapes with singleton dimensions.")
            performance_hints.append("Avoid materializing broadcast inputs when possible.")
        elif op_type == "reduction":
            generation_hints.append("Make reduction axes and keepdims behavior explicit.")
            validation_hints.append("Test first-axis and last-axis reductions.")
            performance_hints.append("Prefer memory-contiguous reduction patterns.")
        elif op_type == "elementwise":
            generation_hints.append("Keep output dtype aligned with input dtype.")
            validation_hints.append("Include zero, negative and random inputs.")
            performance_hints.append("Fuse simple arithmetic where the backend allows it.")

        return OperatorPlan(
            benchmark_id=task["benchmark_id"],
            op_name=task["op_name"],
            op_type=op_type,
            dtype=task["dtype"],
            input_shapes=[item.get("shape") for item in task["input_spec"]],
            output_shape=task["output_spec"].get("shape"),
            generation_hints=generation_hints,
            validation_hints=validation_hints,
            performance_hints=performance_hints,
        )

