"""Runnable Python 3.12+ architecture simulators for CCAR-P cross-domain drills."""

from __future__ import annotations

import re
from dataclasses import dataclass

from cert_diagnostics import CACHE_TOKEN_FLOORS


@dataclass(frozen=True)
class CacheSimulationResult:
    """Result of simulating prompt-cache eligibility and daily relative token units."""

    cache_eligible: bool
    reason: str
    effective_daily_input_units: float


def simulate_prompt_cache_economics(
    *,
    model: str,
    static_prefix_tokens: int,
    dynamic_suffix_tokens: int,
    dynamic_before_breakpoint: bool,
    calls_per_day: int,
    read_multiplier: float = 0.05,
) -> CacheSimulationResult:
    """Simulate whether prompt caching activates and compute daily relative input units."""
    normalized = re.sub(r"_\d{8}$", "", model.removeprefix("claude-").replace("-", "_"))
    floor = CACHE_TOKEN_FLOORS.get(normalized, 1024)
    if dynamic_before_breakpoint:
        total = float((static_prefix_tokens + dynamic_suffix_tokens) * calls_per_day)
        return CacheSimulationResult(
            cache_eligible=False,
            reason="Dynamic tokens precede static prefix; prefix match fails at token 0.",
            effective_daily_input_units=total,
        )
    if static_prefix_tokens < floor:
        total = float((static_prefix_tokens + dynamic_suffix_tokens) * calls_per_day)
        return CacheSimulationResult(
            cache_eligible=False,
            reason=f"Static prefix ({static_prefix_tokens}) is below {model} floor ({floor}).",
            effective_daily_input_units=total,
        )

    # First call writes the cache (1.25x); remaining calls read the static prefix (0.05x/0.1x).
    write_units = static_prefix_tokens * 1.25
    read_units = static_prefix_tokens * read_multiplier * max(0, calls_per_day - 1)
    dynamic_units = dynamic_suffix_tokens * calls_per_day
    return CacheSimulationResult(
        cache_eligible=True,
        reason=f"Cache active: prefix ({static_prefix_tokens}) meets {model} floor ({floor}).",
        effective_daily_input_units=write_units + read_units + dynamic_units,
    )


def classify_trace_root_cause(
    *,
    required_evidence_retrieved: bool,
    tool_returned_valid_data: bool,
    followed_prompt_and_schema: bool,
    claims_grounded_in_context: bool,
) -> str:
    """Isolate root cause from production trace signals in strict diagnostic order."""
    if not required_evidence_retrieved:
        return "retrieval_failure"
    if not tool_returned_valid_data:
        return "tool_or_subagent_error"
    if not followed_prompt_and_schema:
        return "prompt_failure"
    if not claims_grounded_in_context:
        return "hallucination"
    return "model_mismatch"


def compute_reliability_metrics(single_trial_prob: float, trials: int) -> tuple[float, float]:
    """Return (pass_at_k, pass_power_k) for a given single-trial success probability."""
    if not 0.0 <= single_trial_prob <= 1.0:
        raise ValueError("single_trial_prob must be between 0.0 and 1.0")
    if trials < 1:
        raise ValueError("trials must be >= 1")
    pass_at_k = 1.0 - (1.0 - single_trial_prob) ** trials
    pass_power_k = single_trial_prob ** trials
    return round(pass_at_k, 4), round(pass_power_k, 4)
