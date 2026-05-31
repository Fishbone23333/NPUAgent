from __future__ import annotations

from math import isfinite
from statistics import mean
from typing import Iterable, Sequence


def speedup(baseline_latency_ms: float | None, generated_latency_ms: float | None) -> float | None:
    if baseline_latency_ms is None or generated_latency_ms is None:
        return None
    if baseline_latency_ms <= 0 or generated_latency_ms <= 0:
        return None
    return baseline_latency_ms / generated_latency_ms


def pass_at_n(correct_flags: Sequence[bool], n: int) -> float:
    if n <= 0:
        raise ValueError("n must be positive.")
    if not correct_flags:
        return 0.0
    return 1.0 if any(correct_flags[:n]) else 0.0


def fast_p(results: Iterable[dict], p: float) -> float:
    result_list = list(results)
    if not result_list:
        return 0.0
    passed = 0
    for item in result_list:
        correct = bool(item.get("correct_i"))
        item_speedup = item.get("speedup_i")
        if correct and item_speedup is not None and isfinite(item_speedup) and item_speedup > p:
            passed += 1
    return passed / len(result_list)


def summarize_candidate_results(results: Sequence[dict]) -> dict[str, float]:
    correct_flags = [bool(item.get("correct_i")) for item in results]
    latencies = [
        float(item["latency_ms"])
        for item in results
        if item.get("correct_i") and item.get("latency_ms") is not None
    ]
    return {
        "candidate_count": float(len(results)),
        "pass_at_1": pass_at_n(correct_flags, 1),
        "pass_at_4": pass_at_n(correct_flags, 4),
        "fast_1_0": fast_p(results, 1.0),
        "fast_1_1": fast_p(results, 1.1),
        "fast_1_2": fast_p(results, 1.2),
        "mean_correct_latency_ms": mean(latencies) if latencies else 0.0,
    }


def compare_numeric_sequences(
    actual: Sequence[float],
    expected: Sequence[float],
    *,
    atol: float = 1e-5,
    rtol: float = 1e-5,
) -> dict[str, float | bool]:
    if len(actual) != len(expected):
        return {
            "correct_i": False,
            "max_abs_error": float("inf"),
            "max_rel_error": float("inf"),
        }

    max_abs = 0.0
    max_rel = 0.0
    correct = True
    for actual_value, expected_value in zip(actual, expected):
        abs_error = abs(actual_value - expected_value)
        rel_error = abs_error / max(abs(expected_value), 1e-12)
        max_abs = max(max_abs, abs_error)
        max_rel = max(max_rel, rel_error)
        if abs_error > atol + rtol * abs(expected_value):
            correct = False

    return {
        "correct_i": correct,
        "max_abs_error": max_abs,
        "max_rel_error": max_rel,
    }

