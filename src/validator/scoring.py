from __future__ import annotations

from math import isfinite
from typing import Any


TIER_WEIGHTS = {
    "t1": 1.0,
    "t2": 1.5,
    "t3": 2.0,
    "t4": 2.5,
    "t5": 3.0,
}


def get_tier_weight(tier: str) -> float:
    return TIER_WEIGHTS.get(tier, 1.0)


def numeric(value: Any) -> float | None:
    if value is None:
        return None
    try:
        converted = float(value)
    except (TypeError, ValueError):
        return None
    return converted if isfinite(converted) else None


def compute_case_score(speedup_value: float | None, *, correct: bool) -> float:
    speedup_number = numeric(speedup_value)
    if not correct or speedup_number is None or speedup_number <= 0:
        return 0.0
    if speedup_number < 1.0:
        return 60.0 * speedup_number
    bonus = min(speedup_number - 1.0, 4.0) / 4.0 * 40.0
    return 60.0 + bonus


def compute_weighted_score(tier: str, speedup_value: float | None, *, correct: bool) -> float:
    return compute_case_score(speedup_value, correct=correct) * get_tier_weight(tier)


def compute_score_breakdown(tier: str | None, speedup_value: float | None, *, correct: bool) -> dict[str, float | str]:
    normalized_tier = tier or "t1"
    tier_weight = get_tier_weight(normalized_tier)
    raw_score = round(compute_case_score(speedup_value, correct=correct), 4)
    weighted_score = round(raw_score * tier_weight, 4)
    return {
        "tier": normalized_tier,
        "tier_weight": tier_weight,
        "official_raw_score": raw_score,
        "official_weighted_score": weighted_score,
    }


def enrich_candidate_score(candidate: dict[str, Any]) -> dict[str, Any]:
    enriched = dict(candidate)
    speedup_value = numeric(enriched.get("speedup_i", enriched.get("speedup")))
    correct = bool(enriched.get("correct_i", enriched.get("correctness")))
    breakdown = compute_score_breakdown(str(enriched.get("tier") or "t1"), speedup_value, correct=correct)
    enriched.update(breakdown)
    enriched["score"] = breakdown["official_raw_score"]
    enriched["weighted_score"] = breakdown["official_weighted_score"]
    return enriched
