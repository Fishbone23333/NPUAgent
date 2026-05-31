from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class FixSuggestion:
    benchmark_id: str
    candidate_id: str
    error_type: str
    severity: str
    summary: str
    likely_causes: list[str]
    actions: list[str]
    regression_tests: list[str]
    prompt_hint: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class FixerAgent:
    """Rule-based first pass for turning failed candidate results into repair plans."""

    def suggest(self, result: dict[str, Any], task: dict[str, Any] | None = None) -> FixSuggestion:
        benchmark_id = result.get("benchmark_id", "unknown")
        candidate_id = result.get("candidate_id", "unknown")
        error_type = classify_error(result)
        op_name = (task or {}).get("op_name") or benchmark_id
        op_type = (task or {}).get("op_type") or "unknown"

        if error_type == "no_fix_needed":
            return FixSuggestion(
                benchmark_id=benchmark_id,
                candidate_id=candidate_id,
                error_type=error_type,
                severity="none",
                summary="Candidate is already correct; no repair is needed.",
                likely_causes=[],
                actions=["Keep this candidate as a passing reference for future regressions."],
                regression_tests=["Re-run the original Benchmark case after any generator change."],
                prompt_hint="Preserve this implementation as a known-good example.",
            )

        if error_type == "missing_dependency":
            return FixSuggestion(
                benchmark_id=benchmark_id,
                candidate_id=candidate_id,
                error_type=error_type,
                severity="environment",
                summary="Correctness could not run because a required runtime dependency is missing.",
                likely_causes=["Local environment does not provide torch, torch_npu, CANN, or NPU runtime."],
                actions=[
                    "Run this case inside the configured MindSpore/AKG/Ascend environment.",
                    "Record Python, torch, torch_npu, CANN and device versions in the report.",
                    "Do not classify the candidate as wrong until the dependency issue is resolved.",
                ],
                regression_tests=["Re-run single case correctness with --require-torch in the target environment."],
                prompt_hint="Treat missing dependencies as an environment issue, not a code repair target.",
            )

        if error_type == "wrong_result":
            return self._wrong_result_fix(result, op_name=op_name, op_type=op_type)

        if error_type in {"runtime_fail", "runner_error"}:
            return FixSuggestion(
                benchmark_id=benchmark_id,
                candidate_id=candidate_id,
                error_type=error_type,
                severity="high",
                summary="Candidate failed during runner execution.",
                likely_causes=[
                    "ModelNew signature does not match get_init_inputs or get_inputs.",
                    "Forward path uses an unsupported API on the selected backend.",
                    "Tensor shape, device, or dtype handling is inconsistent with the reference.",
                ],
                actions=[
                    "Check that ModelNew.__init__ accepts exactly the same init args as Model.",
                    "Check that ModelNew.forward accepts exactly the same forward args as Model.forward.",
                    "Replace backend-specific APIs with conservative PyTorch equivalents before optimizing.",
                    "Add a minimal single-case reproduction before retrying the full runner.",
                ],
                regression_tests=[
                    "Run validate_submission.py.",
                    f"Run single-case correctness for {benchmark_id}.",
                ],
                prompt_hint="Repair the runtime failure first; prefer a conservative, reference-equivalent implementation.",
            )

        if error_type == "performance_regression":
            return FixSuggestion(
                benchmark_id=benchmark_id,
                candidate_id=candidate_id,
                error_type=error_type,
                severity="medium",
                summary="Candidate is correct but slower than the baseline.",
                likely_causes=[
                    "Implementation materializes unnecessary intermediate tensors.",
                    "Fusion opportunity was missed.",
                    "Memory layout or reduction pattern is inefficient.",
                ],
                actions=[
                    "Keep the candidate as correctness baseline.",
                    "Generate a second candidate that reduces intermediate allocations.",
                    "Prefer fused backend APIs or AKG templates when available.",
                    "Measure speedup only after correctness remains true.",
                ],
                regression_tests=[
                    "Re-run correctness before performance.",
                    "Compare latency with the same warmup, iterations and input shapes.",
                ],
                prompt_hint="Optimize only after preserving exact reference semantics.",
            )

        return FixSuggestion(
            benchmark_id=benchmark_id,
            candidate_id=candidate_id,
            error_type=error_type,
            severity="unknown",
            summary="Failure needs manual inspection or a stronger LLM repair pass.",
            likely_causes=["The current rule set does not recognize this failure mode."],
            actions=["Inspect error logs and add a new rule if the pattern repeats."],
            regression_tests=[f"Re-run the failing Benchmark case: {benchmark_id}."],
            prompt_hint="Explain the failure from logs, then propose a minimal code change.",
        )

    def _wrong_result_fix(self, result: dict[str, Any], *, op_name: str, op_type: str) -> FixSuggestion:
        benchmark_id = result.get("benchmark_id", "unknown")
        candidate_id = result.get("candidate_id", "unknown")
        actions = [
            "Compare output shape against the reference before checking values.",
            "Check dtype conversion and accumulation dtype.",
            "Create a small deterministic input for manual verification.",
        ]
        likely_causes = [
            "Shape, axis, broadcast, or keepdims semantics do not match the reference.",
            "Numerical formula differs from the reference implementation.",
        ]

        if "softmax" in op_name or op_type == "softmax":
            likely_causes.append("Softmax dimension or numerical stabilization differs from the reference.")
            actions.extend(
                [
                    "Use the same dim argument as the reference Model.",
                    "Use a numerically stable softmax formulation or torch.softmax first.",
                ]
            )
        elif "gelu" in op_name:
            likely_causes.append("GELU approximation mode may differ from torch.nn.functional.gelu.")
            actions.append("Use torch.nn.functional.gelu without changing approximate mode before optimizing.")
        elif "rmsnorm" in op_name or op_type == "normalization":
            likely_causes.append("epsilon, rsqrt, gamma application or cast order may differ.")
            actions.append("Verify add -> variance -> rsqrt -> scale -> cast order exactly.")

        correctness_details = result.get("correctness_details") or {}
        if isinstance(correctness_details, dict):
            if correctness_details.get("output_count_match") is False:
                likely_causes.append("Output arity differs from the reference implementation.")
                actions.append("Return the same number of tensors as the reference Model.forward.")
            if correctness_details.get("shape_match") is False or (
                correctness_details.get("expected_shapes") and correctness_details.get("actual_shapes")
                and correctness_details.get("expected_shapes") != correctness_details.get("actual_shapes")
            ):
                likely_causes.append("Output shape differs from the reference implementation.")
                actions.append("Align reshape, squeeze/unsqueeze, broadcast and reduction axes with the reference.")
            if correctness_details.get("dtype_match") is False or (
                correctness_details.get("expected_dtypes") and correctness_details.get("actual_dtypes")
                and correctness_details.get("expected_dtypes") != correctness_details.get("actual_dtypes")
            ):
                likely_causes.append("Output dtype or cast order differs from the reference implementation.")
                actions.append("Preserve the reference dtype and cast order before applying performance optimizations.")

        return FixSuggestion(
            benchmark_id=benchmark_id,
            candidate_id=candidate_id,
            error_type="wrong_result",
            severity="high",
            summary="Candidate ran but did not match the reference output.",
            likely_causes=likely_causes,
            actions=actions,
            regression_tests=[
                "Add one tiny deterministic tensor case.",
                "Add one real Benchmark shape case.",
                "Track max_abs_error and max_rel_error after repair.",
            ],
            prompt_hint=(
                f"Repair {benchmark_id} by preserving reference semantics for {op_name}; "
                "do not optimize until correctness passes."
            ),
        )


def classify_error(result: dict[str, Any]) -> str:
    if result.get("correct_i") is True:
        speedup = result.get("speedup_i")
        if speedup is not None and speedup < 1.0:
            return "performance_regression"
        return "no_fix_needed"

    explicit = result.get("error_type")
    if explicit:
        return str(explicit)

    if result.get("compile_success") is False:
        return "compile_fail"
    if result.get("runtime_success") is False:
        return "runtime_fail"

    error = str(result.get("error") or "").lower()
    if "no module named" in error or "modulenotfounderror" in error:
        return "missing_dependency"
    if "shape" in error:
        return "wrong_result"
    if "numeric" in error or "mismatch" in error or "max_abs" in error:
        return "wrong_result"
    return "unknown_failure"


def build_fix_plan(candidate_results: list[dict[str, Any]], tasks_by_id: dict[str, dict[str, Any]] | None = None) -> dict:
    fixer = FixerAgent()
    tasks_by_id = tasks_by_id or {}
    suggestions = [
        fixer.suggest(result, tasks_by_id.get(result.get("benchmark_id", ""))).to_dict()
        for result in candidate_results
        if result.get("correct_i") is not True
    ]
    grouped: dict[str, int] = {}
    for suggestion in suggestions:
        error_type = suggestion["error_type"]
        grouped[error_type] = grouped.get(error_type, 0) + 1
    return {
        "failed_count": len(suggestions),
        "error_type_counts": grouped,
        "suggestions": suggestions,
    }
