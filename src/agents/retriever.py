from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from agents.planner import OperatorPlan
from retrieval.asset_index import AssetDocument, build_asset_index, search_assets


@dataclass(frozen=True)
class RetrievedContext:
    query: str
    results: list[dict[str, Any]]


class RetrieverAgent:
    """Retrieves reusable prompts, skills and notes for one operator task."""

    def __init__(self, root: str | Path, documents: list[AssetDocument] | None = None):
        self.root = Path(root)
        self.documents = documents if documents is not None else build_asset_index(self.root)
        self.documents_by_path = {document.path: document for document in self.documents}

    def build_query(self, task: dict[str, Any], plan: OperatorPlan) -> str:
        parts = [
            task["benchmark_id"],
            task["op_name"],
            task["op_type"],
            task.get("dtype", ""),
            " ".join(plan.generation_hints),
            " ".join(plan.validation_hints),
            " ".join(plan.performance_hints),
            task.get("doc") or "",
            "prompt skill correctness performance",
        ]
        return " ".join(str(part) for part in parts if part)

    def retrieve(self, task: dict[str, Any], plan: OperatorPlan, limit: int = 5) -> RetrievedContext:
        query = self.build_query(task, plan)
        results = search_assets(self.documents, query, limit=limit)
        return RetrievedContext(query=query, results=self.with_required_assets(task, results))

    def with_required_assets(self, task: dict[str, Any], results: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Add deterministic Prompt/Skill/failure assets that should not lose to keyword ranking."""
        merged = [item for item in results if self.is_relevant_search_result(task, item)]
        seen = {item.get("path") for item in merged}
        for path, reason in self.required_asset_paths(task):
            if path in seen:
                continue
            document = self.documents_by_path.get(path)
            if document is None:
                continue
            merged.append(
                {
                    "score": 0,
                    "asset_id": document.asset_id,
                    "asset_type": document.asset_type,
                    "path": document.path,
                    "title": document.title,
                    "reason": reason,
                }
            )
            seen.add(path)
        return merged

    def is_relevant_search_result(self, task: dict[str, Any], result: dict[str, Any]) -> bool:
        path = str(result.get("path") or "")
        if not path.startswith("docs/failure_cases/"):
            return True
        return self.failure_case_matches_task(task, path, str(result.get("title") or ""))

    def failure_case_matches_task(self, task: dict[str, Any], path: str, title: str) -> bool:
        op_name = str(task.get("op_name", "")).lower()
        benchmark_id = str(task.get("benchmark_id", "")).lower()
        searchable = f"{path} {title}".lower()
        return bool((benchmark_id and benchmark_id in searchable) or (op_name and op_name in searchable))

    def required_asset_paths(self, task: dict[str, Any]) -> list[tuple[str, str]]:
        op_name = str(task.get("op_name", "")).lower()
        op_type = str(task.get("op_type", "")).lower()
        benchmark_id = str(task.get("benchmark_id", "")).lower()

        paths: list[tuple[str, str]] = [
            ("prompts/planner/base.md", "multi_agent_prompt_contract"),
            ("prompts/coder/akg_candidate.md", "multi_agent_prompt_contract"),
            ("prompts/fixer/error_repair.md", "repair_loop_prompt_contract"),
            ("prompts/reporter/report.md", "reporting_prompt_contract"),
            ("skills/performance/SKILL.md", "competition_performance_metrics"),
            ("skills/error_fix/SKILL.md", "repair_loop_skill"),
        ]

        if op_type in {"activation", "softmax"} or any(token in op_name for token in ("gelu", "silu", "sigmoid")):
            paths.append(("skills/base_ops/SKILL.md", "elementwise_or_activation_skill"))
        if "bias" in op_name or "broadcast" in op_name:
            paths.append(("skills/broadcast_ops/SKILL.md", "broadcast_or_bias_skill"))
        if op_type in {"softmax", "normalization"} or any(token in op_name for token in ("softmax", "sum", "norm")):
            paths.append(("skills/reduction_ops/SKILL.md", "reduction_or_softmax_skill"))

        for document in self.documents:
            if not document.path.startswith("docs/failure_cases/"):
                continue
            if self.failure_case_matches_task(task, document.path, document.title):
                paths.append((document.path, "matching_failure_case"))

        deduped: list[tuple[str, str]] = []
        seen = set()
        for path, reason in paths:
            if path in seen:
                continue
            deduped.append((path, reason))
            seen.add(path)
        return deduped
