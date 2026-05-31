from __future__ import annotations

from statistics import mean
from time import perf_counter
from typing import Any

from benchmark.reference import execute_reference, make_sample_inputs


def run_seed_baseline(task: dict[str, Any], repeats: int = 20) -> dict[str, Any]:
    if repeats <= 0:
        raise ValueError("repeats must be positive.")

    inputs = make_sample_inputs(task)
    durations_ms: list[float] = []
    output = None
    for _ in range(repeats):
        start = perf_counter()
        output = execute_reference(task, inputs)
        durations_ms.append((perf_counter() - start) * 1000)

    avg_latency = mean(durations_ms)
    return {
        "benchmark_id": task["benchmark_id"],
        "op_name": task["op_name"],
        "backend": "python_seed_reference",
        "repeats": repeats,
        "latency_ms": avg_latency,
        "throughput": 1000.0 / avg_latency if avg_latency > 0 else None,
        "output_preview": output,
    }

