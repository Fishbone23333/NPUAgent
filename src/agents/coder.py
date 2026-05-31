from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from agents.llm_backend import LLMBackend, build_candidate_prompt, build_repair_prompt, extract_python_code
from agents.planner import OperatorPlan
from agents.rule_based_templates import render_strategy_model


@dataclass(frozen=True)
class CandidateDraft:
    candidate_id: str
    strategy: str
    notes: list[str]
    source: str = "metadata_only"
    code: str | None = None
    retrieval_context: list[dict[str, Any]] | None = None
    llm_metadata: dict[str, Any] | None = None


class CoderAgent:
    """Creates candidate metadata before AKG code generation is wired in."""

    def draft_candidates(self, plan: OperatorPlan, count: int = 4) -> list[CandidateDraft]:
        strategies = [
            "correctness_first",
            "template_reuse",
            "shape_specialized",
            "performance_oriented",
        ]
        drafts: list[CandidateDraft] = []
        for index in range(count):
            strategy = strategies[index % len(strategies)]
            drafts.append(
                CandidateDraft(
                    candidate_id=f"{plan.benchmark_id}_cand_{index + 1}",
                    strategy=strategy,
                    notes=[
                        f"op={plan.op_name}",
                        f"type={plan.op_type}",
                        f"dtype={plan.dtype}",
                    ],
                )
            )
        return drafts

    def generate_with_context(
        self,
        plan: OperatorPlan,
        retrieved_context: list[dict[str, Any]],
        *,
        count: int = 4,
    ) -> list[CandidateDraft]:
        drafts = self.draft_candidates(plan, count=count)
        generated: list[CandidateDraft] = []
        for index, draft in enumerate(drafts):
            code = None
            source = "metadata_only"
            notes = list(draft.notes)
            try:
                code = render_strategy_model(plan.benchmark_id, draft.strategy)
                source = "rule_based_strategy_template"
                notes.append(f"candidate uses deterministic {draft.strategy} strategy template")
            except KeyError:
                notes.append("no strategy template is available for this benchmark")

            generated.append(
                CandidateDraft(
                    candidate_id=draft.candidate_id,
                    strategy=draft.strategy,
                    notes=notes,
                    source=source,
                    code=code,
                    retrieval_context=retrieved_context,
                )
            )
        return generated

    def generate_with_llm(
        self,
        plan: OperatorPlan,
        task: dict[str, Any],
        retrieved_context: list[dict[str, Any]],
        backend: LLMBackend,
        *,
        count: int = 4,
    ) -> list[CandidateDraft]:
        drafts = self.draft_candidates(plan, count=count)
        generated: list[CandidateDraft] = []
        for draft in drafts:
            request = build_candidate_prompt(
                plan=plan,
                task=task,
                retrieved_context=retrieved_context,
                strategy=draft.strategy,
            )
            response = backend.generate(request)
            code = extract_python_code(response.text)
            notes = list(draft.notes)
            notes.append(f"llm_provider={response.provider}")
            notes.append(f"llm_model={response.model}")
            if response.backend_verified:
                notes.append("llm backend verified by configured provider")
            else:
                notes.append("llm backend is fixture/unverified; do not count as real AI evidence")
            if code is None:
                notes.append("llm response did not contain a valid ModelNew/forward code block")

            generated.append(
                CandidateDraft(
                    candidate_id=draft.candidate_id,
                    strategy=draft.strategy,
                    notes=notes,
                    source=f"llm_{response.provider}",
                    code=code,
                    retrieval_context=retrieved_context,
                    llm_metadata={
                        "provider": response.provider,
                        "model": response.model,
                        "backend_verified": response.backend_verified,
                        "latency_ms": response.latency_ms,
                        "response_metadata": response.metadata,
                        "request": request.to_dict(),
                    },
                )
            )
        return generated

    def generate_repair_with_llm(
        self,
        suggestion: dict[str, Any],
        task: dict[str, Any],
        retrieved_context: list[dict[str, Any]],
        backend: LLMBackend,
        *,
        original_code: str | None = None,
    ) -> CandidateDraft:
        request = build_repair_prompt(
            task=task,
            suggestion=suggestion,
            retrieved_context=retrieved_context,
            original_code=original_code,
        )
        response = backend.generate(request)
        code = extract_python_code(response.text)
        benchmark_id = str(suggestion.get("benchmark_id") or task.get("benchmark_id") or "unknown")
        candidate_id = str(suggestion.get("candidate_id") or "unknown")
        notes = [
            f"op={task.get('op_name') or benchmark_id}",
            f"type={task.get('op_type') or 'unknown'}",
            f"dtype={task.get('dtype') or 'unknown'}",
            f"repair_error_type={suggestion.get('error_type') or 'unknown'}",
            f"llm_provider={response.provider}",
            f"llm_model={response.model}",
        ]
        if response.backend_verified:
            notes.append("llm repair backend verified by configured provider")
        else:
            notes.append("llm repair backend is fixture/unverified; do not count as real AI evidence")
        if code is None:
            notes.append("llm repair response did not contain a valid ModelNew/forward code block")

        return CandidateDraft(
            candidate_id=f"{candidate_id}_llm_repair_1",
            strategy=f"repair_{suggestion.get('error_type') or 'unknown'}",
            notes=notes,
            source=f"llm_repair_{response.provider}",
            code=code,
            retrieval_context=retrieved_context,
            llm_metadata={
                "provider": response.provider,
                "model": response.model,
                "backend_verified": response.backend_verified,
                "latency_ms": response.latency_ms,
                "response_metadata": response.metadata,
                "request": request.to_dict(),
                "repair_source": {
                    "benchmark_id": benchmark_id,
                    "source_candidate_id": candidate_id,
                    "error_type": suggestion.get("error_type"),
                    "severity": suggestion.get("severity"),
                },
            },
        )
