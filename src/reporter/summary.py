from __future__ import annotations

from validator.metrics import summarize_candidate_results


def render_markdown_summary(benchmark_id: str, results: list[dict]) -> str:
    summary = summarize_candidate_results(results)
    return "\n".join(
        [
            f"# Benchmark Summary: {benchmark_id}",
            "",
            f"- candidate_count: {int(summary['candidate_count'])}",
            f"- Pass@1: {summary['pass_at_1']:.2f}",
            f"- Pass@4: {summary['pass_at_4']:.2f}",
            f"- fast_1.0: {summary['fast_1_0']:.2f}",
            f"- fast_1.1: {summary['fast_1_1']:.2f}",
            f"- fast_1.2: {summary['fast_1_2']:.2f}",
            f"- mean_correct_latency_ms: {summary['mean_correct_latency_ms']:.4f}",
        ]
    )

