from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

from agents.rule_based_templates import render_repair_model


@dataclass(frozen=True)
class RepairCandidate:
    benchmark_id: str
    source_candidate_id: str
    repair_candidate_id: str
    error_type: str
    source: str
    code: str | None
    prompt_hint: str
    actions: list[str]
    regression_tests: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class RepairGenerator:
    """Creates repair candidates from FixerAgent suggestions."""

    def generate(self, suggestion: dict[str, Any]) -> RepairCandidate:
        benchmark_id = suggestion["benchmark_id"]
        error_type = suggestion["error_type"]
        code = None
        source = "repair_metadata_only"
        try:
            code = render_repair_model(benchmark_id, error_type)
            source = "rule_based_repair_template"
        except KeyError:
            pass

        return RepairCandidate(
            benchmark_id=benchmark_id,
            source_candidate_id=suggestion["candidate_id"],
            repair_candidate_id=f"{suggestion['candidate_id']}_repair_1",
            error_type=error_type,
            source=source,
            code=code,
            prompt_hint=suggestion["prompt_hint"],
            actions=list(suggestion["actions"]),
            regression_tests=list(suggestion["regression_tests"]),
        )

