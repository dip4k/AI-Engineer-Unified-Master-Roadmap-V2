#!/usr/bin/env python3
"""M01 Model Benchmark & Selection Harness (P0 Bridge).

Evaluates deterministic baselines vs. Claude 5.x/4.x models on an Insurance Claims
triage workload. Runs offline by default using Python 3.12+ stdlib only via
MockModelRunner, and supports optional live API benchmarking via lazy-imported
`anthropic>=2.14.0` when `--live` and `ANTHROPIC_API_KEY` are supplied.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import random
import statistics
import sys
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Protocol

VALID_EFFORTS = ("low", "medium", "high", "xhigh", "max")
VALID_ROUTES = (
    "auto_deny_rule",
    "fast_track_haiku",
    "standard_sonnet",
    "complex_escalation",
)


@dataclass(frozen=True)
class ModelSpec:
    """Verified model capability, pricing, and lifecycle metadata (SRC-001..SRC-004)."""

    model_id: str
    family_tier: str
    lifecycle_status: str  # Active | Legacy | Deprecated | Retired
    retirement_date: str | None
    input_cost_per_mtok: float
    output_cost_per_mtok: float
    long_context_threshold_tokens: int | None = None
    long_input_cost_per_mtok: float | None = None
    long_output_cost_per_mtok: float | None = None
    context_window: int = 1_000_000
    max_output_tokens: int = 128_000
    supports_adaptive_thinking: bool = True
    supports_legacy_budget_tokens: bool = False
    default_effort: str | None = "medium"


MODEL_CATALOG: dict[str, ModelSpec] = {
    "claude-fable-5-2": ModelSpec(
        model_id="claude-fable-5-2",
        family_tier="frontier-reasoning",
        lifecycle_status="Active",
        retirement_date=None,
        input_cost_per_mtok=8.00,
        output_cost_per_mtok=40.00,
        supports_adaptive_thinking=True,
        supports_legacy_budget_tokens=False,
        default_effort="high",
    ),
    "claude-opus-5-5": ModelSpec(
        model_id="claude-opus-5-5",
        family_tier="flagship",
        lifecycle_status="Active",
        retirement_date=None,
        input_cost_per_mtok=4.00,
        output_cost_per_mtok=20.00,
        supports_adaptive_thinking=True,
        supports_legacy_budget_tokens=False,
        default_effort="medium",
    ),
    "claude-sonnet-5-5": ModelSpec(
        model_id="claude-sonnet-5-5",
        family_tier="balanced",
        lifecycle_status="Active",
        retirement_date=None,
        input_cost_per_mtok=2.00,
        output_cost_per_mtok=10.00,
        supports_adaptive_thinking=True,
        supports_legacy_budget_tokens=False,
        default_effort="medium",
    ),
    "claude-haiku-5-5": ModelSpec(
        model_id="claude-haiku-5-5",
        family_tier="fast",
        lifecycle_status="Active",
        retirement_date=None,
        input_cost_per_mtok=0.10,
        output_cost_per_mtok=0.50,
        long_context_threshold_tokens=100_000,
        long_input_cost_per_mtok=0.50,
        long_output_cost_per_mtok=2.50,
        supports_adaptive_thinking=True,
        supports_legacy_budget_tokens=False,
        default_effort="medium",
    ),
    "claude-opus-4-5-20251101": ModelSpec(
        model_id="claude-opus-4-5-20251101",
        family_tier="legacy-flagship",
        lifecycle_status="Deprecated",
        retirement_date="2027-01-22",
        input_cost_per_mtok=5.00,
        output_cost_per_mtok=25.00,
        context_window=200_000,
        max_output_tokens=64_000,
        supports_adaptive_thinking=False,
        supports_legacy_budget_tokens=True,
        default_effort=None,
    ),
    "claude-sonnet-4-5-20250929": ModelSpec(
        model_id="claude-sonnet-4-5-20250929",
        family_tier="retired",
        lifecycle_status="Retired",
        retirement_date="2026-11-30",
        input_cost_per_mtok=3.00,
        output_cost_per_mtok=15.00,
        context_window=200_000,
        max_output_tokens=64_000,
        supports_adaptive_thinking=False,
        supports_legacy_budget_tokens=True,
        default_effort=None,
    ),
}


@dataclass(frozen=True)
class ClaimCase:
    """Representative Insurance Claims triage case."""

    case_id: str
    claim_text: str
    claim_amount_usd: float
    policy_active: bool
    complexity: str  # "deterministic" | "routine" | "ambiguous" | "complex"
    expected_route: str
    expected_severity: str
    prompt_tokens_override: int | None = None


DEFAULT_CLAIMS_DATASET: tuple[ClaimCase, ...] = (
    ClaimCase(
        case_id="CLM-101",
        claim_text=(
            "Auto windshield crack reported 2026-11-18. Policy status shows "
            "lapsed effective 2026-10-01 with zero grace-period extension."
        ),
        claim_amount_usd=650.0,
        policy_active=False,
        complexity="deterministic",
        expected_route="auto_deny_rule",
        expected_severity="low",
    ),
    ClaimCase(
        case_id="CLM-102",
        claim_text=(
            "Minor parking-lot bumper scuff, single-vehicle, police report attached, "
            "repair quote $920 within standard $1,500 collision fast-track band."
        ),
        claim_amount_usd=920.0,
        policy_active=True,
        complexity="routine",
        expected_route="fast_track_haiku",
        expected_severity="low",
    ),
    ClaimCase(
        case_id="CLM-103",
        claim_text=(
            "Residential pipe leak caused kitchen drywall damage ($3,400). "
            "Plumber notes gradual corrosion vs. sudden burst; endorsement B-12 applies."
        ),
        claim_amount_usd=3_400.0,
        policy_active=True,
        complexity="ambiguous",
        expected_route="standard_sonnet",
        expected_severity="medium",
    ),
    ClaimCase(
        case_id="CLM-104",
        claim_text=(
            "Commercial fleet multi-vehicle highway incident ($48,500). Conflicting "
            "driver statements, subrogation notice, and cargo exclusion clause."
        ),
        claim_amount_usd=48_500.0,
        policy_active=True,
        complexity="complex",
        expected_route="complex_escalation",
        expected_severity="high",
    ),
    ClaimCase(
        case_id="CLM-105",
        claim_text=(
            "Hail dent claim on active comprehensive policy ($1,180), verified "
            "NOAA storm event match at garaging ZIP code."
        ),
        claim_amount_usd=1_180.0,
        policy_active=True,
        complexity="routine",
        expected_route="fast_track_haiku",
        expected_severity="low",
    ),
    ClaimCase(
        case_id="CLM-106",
        claim_text=(
            "Low-dollar ($1,350) medical-payments claim where claimant notes "
            "pre-existing shoulder surgery and rideshare commercial use."
        ),
        claim_amount_usd=1_350.0,
        policy_active=True,
        complexity="complex",
        expected_route="complex_escalation",
        expected_severity="high",
    ),
    ClaimCase(
        case_id="CLM-107",
        claim_text=(
            "Water heater burst ($4,200) with unambiguous licensed-plumber invoice, "
            "no exclusions triggered, standard deductible verified."
        ),
        claim_amount_usd=4_200.0,
        policy_active=True,
        complexity="ambiguous",
        expected_route="standard_sonnet",
        expected_severity="medium",
    ),
    ClaimCase(
        case_id="CLM-108",
        claim_text=(
            "Large commercial property binder review (115K-token policy schedule) "
            "for disputed business-interruption waiting period ($120,000)."
        ),
        claim_amount_usd=120_000.0,
        policy_active=True,
        complexity="complex",
        expected_route="complex_escalation",
        expected_severity="high",
        prompt_tokens_override=115_000,
    ),
)


def estimate_kv_cache_bytes(
    layers: int,
    kv_heads: int,
    head_dim: int,
    seq_len: int,
    batch_size: int = 1,
    dtype_bytes: int = 2,
) -> int:
    """Calculate KV-cache VRAM bytes: 2 * layers * kv_heads * head_dim * seq_len * batch * bytes."""
    if min(layers, kv_heads, head_dim, seq_len, batch_size, dtype_bytes) <= 0:
        raise ValueError("All KV-cache dimensions must be positive integers.")
    return 2 * layers * kv_heads * head_dim * seq_len * batch_size * dtype_bytes


def bytes_to_gib(num_bytes: int) -> float:
    """Convert raw byte count into binary gibibytes (GiB)."""
    return num_bytes / (1024**3)


def estimate_subword_tokens(text: str, extra_overhead_tokens: int = 120) -> int:
    """Approximate subword token count (~1.35 tokens per whitespace word + framing)."""
    word_count = len(text.split())
    return max(1, math.ceil(word_count * 1.35) + extra_overhead_tokens)


def estimate_request_cost_usd(
    spec: ModelSpec,
    input_tokens: int,
    output_tokens: int,
) -> float:
    """Calculate USD cost, enforcing Haiku 5.5's >100K prompt-length price cliff (SRC-003)."""
    if input_tokens < 0 or output_tokens < 0:
        raise ValueError("Token counts cannot be negative.")

    in_rate = spec.input_cost_per_mtok
    out_rate = spec.output_cost_per_mtok
    if (
        spec.long_context_threshold_tokens is not None
        and input_tokens > spec.long_context_threshold_tokens
        and spec.long_input_cost_per_mtok is not None
        and spec.long_output_cost_per_mtok is not None
    ):
        in_rate = spec.long_input_cost_per_mtok
        out_rate = spec.long_output_cost_per_mtok

    return (input_tokens / 1_000_000) * in_rate + (output_tokens / 1_000_000) * out_rate


def validate_thinking_config(
    spec: ModelSpec,
    thinking_type: str,
    effort: str | None = None,
    budget_tokens: int | None = None,
) -> list[str]:
    """Validate model lifecycle and adaptive thinking rules (SRC-002, SRC-004).

    Returns a list of non-fatal warnings (e.g., Deprecated status) or raises
    ValueError for rejected configurations (Retired model or budget_tokens on 5.x).
    """
    warnings: list[str] = []
    if spec.lifecycle_status == "Retired":
        raise ValueError(
            f"Model '{spec.model_id}' is Retired (retired {spec.retirement_date}); "
            "requests will fail in production."
        )
    if spec.lifecycle_status == "Deprecated":
        warnings.append(
            f"Model '{spec.model_id}' is Deprecated and retires {spec.retirement_date}; "
            "migrate to an Active 5.x tier."
        )

    if budget_tokens is not None and not spec.supports_legacy_budget_tokens:
        raise ValueError(
            f"400 Bad Request: '{spec.model_id}' rejects legacy 'budget_tokens'; "
            "use thinking={'type': 'adaptive'} with output_config={'effort': ...}."
        )

    if thinking_type == "adaptive" and not spec.supports_adaptive_thinking:
        raise ValueError(
            f"400 Bad Request: '{spec.model_id}' does not support adaptive thinking."
        )

    if effort is not None and effort not in VALID_EFFORTS:
        raise ValueError(
            f"Invalid effort {effort!r}; expected one of {VALID_EFFORTS}."
        )

    return warnings


def compute_brier_score(prob_label_pairs: list[tuple[float, int]]) -> float:
    """Compute Brier score mean((p - y)^2); lower indicates better calibration."""
    if not prob_label_pairs:
        raise ValueError("Cannot compute Brier score on empty predictions.")
    return sum((p - y) ** 2 for p, y in prob_label_pairs) / len(prob_label_pairs)


class DeterministicRuleBaseline:
    """Zero-LLM rule baseline per Google Rules of ML #1 (SRC-028)."""

    def predict(self, case: ClaimCase) -> tuple[str, str, float]:
        """Return (route, severity, calibrated_confidence)."""
        if not case.policy_active:
            return ("auto_deny_rule", "low", 0.99)
        if case.claim_amount_usd <= 1_500.0 and "subrogation" not in case.claim_text.lower():
            return ("fast_track_haiku", "low", 0.78)
        if case.claim_amount_usd >= 25_000.0:
            return ("complex_escalation", "high", 0.72)
        return ("standard_sonnet", "medium", 0.55)


@dataclass(frozen=True)
class RunResult:
    """Single trial execution record for one model on one claim case."""

    case_id: str
    trial: int
    model_id: str
    effort: str
    predicted_route: str
    predicted_severity: str
    confidence: float
    valid_schema: bool
    accurate: bool
    input_tokens: int
    output_tokens: int
    ttft_ms: float
    tpot_ms: float
    total_latency_ms: float
    cost_usd: float
    error: str | None = None


class ModelRunner(Protocol):
    """Structural interface satisfied by both MockModelRunner and AnthropicModelRunner."""

    def run_case(
        self,
        case: ClaimCase,
        spec: ModelSpec,
        effort: str,
        trial: int,
    ) -> RunResult:
        """Execute a single case and return measured latency, tokens, cost, and accuracy."""


class MockModelRunner:
    """Offline deterministic simulator modeling token counts, TTFT/TPOT, and accuracy."""

    # Empirical profile tables keyed by model_id for uniform simulation behavior
    _PROFILES: dict[str, dict[str, Any]] = {
        "claude-fable-5-2": {
            "ttft_base_ms": 520.0,
            "ttft_per_1k_in_ms": 9.5,
            "tpot_ms": 22.0,
            "base_out_tokens": 170,
            "accuracy_by_complexity": {
                "deterministic": 0.99,
                "routine": 0.98,
                "ambiguous": 0.96,
                "complex": 0.96,
            },
        },
        "claude-opus-5-5": {
            "ttft_base_ms": 430.0,
            "ttft_per_1k_in_ms": 8.0,
            "tpot_ms": 18.0,
            "base_out_tokens": 150,
            "accuracy_by_complexity": {
                "deterministic": 0.99,
                "routine": 0.98,
                "ambiguous": 0.95,
                "complex": 0.94,
            },
        },
        "claude-sonnet-5-5": {
            "ttft_base_ms": 290.0,
            "ttft_per_1k_in_ms": 5.5,
            "tpot_ms": 11.5,
            "base_out_tokens": 135,
            "accuracy_by_complexity": {
                "deterministic": 0.99,
                "routine": 0.97,
                "ambiguous": 0.92,
                "complex": 0.87,
            },
        },
        "claude-haiku-5-5": {
            "ttft_base_ms": 150.0,
            "ttft_per_1k_in_ms": 3.0,
            "tpot_ms": 5.5,
            "base_out_tokens": 110,
            "accuracy_by_complexity": {
                "deterministic": 0.98,
                "routine": 0.94,
                "ambiguous": 0.70,
                "complex": 0.55,
            },
        },
    }

    _EFFORT_MULTIPLIERS: dict[str, tuple[float, float]] = {
        "low": (0.75, -0.05),
        "medium": (1.00, 0.00),
        "high": (1.45, 0.03),
        "xhigh": (1.85, 0.04),
        "max": (2.25, 0.05),
    }

    def __init__(self, seed: int = 42) -> None:
        self._seed = seed

    def run_case(
        self,
        case: ClaimCase,
        spec: ModelSpec,
        effort: str,
        trial: int,
    ) -> RunResult:
        validate_thinking_config(spec, thinking_type="adaptive", effort=effort)
        profile = self._PROFILES.get(spec.model_id, self._PROFILES["claude-sonnet-5-5"])
        effort_token_mult, effort_acc_delta = self._EFFORT_MULTIPLIERS[effort]

        rng = random.Random(f"{self._seed}:{spec.model_id}:{effort}:{case.case_id}:{trial}")

        input_tokens = (
            case.prompt_tokens_override
            if case.prompt_tokens_override is not None
            else estimate_subword_tokens(case.claim_text, extra_overhead_tokens=180)
        )
        raw_out = int(profile["base_out_tokens"] * effort_token_mult + rng.randint(-12, 18))
        output_tokens = max(40, raw_out)

        ttft_ms = (
            profile["ttft_base_ms"]
            + (input_tokens / 1000.0) * profile["ttft_per_1k_in_ms"]
            + rng.uniform(-15.0, 25.0)
        )
        tpot_ms = max(2.0, profile["tpot_ms"] + rng.uniform(-0.8, 1.4))
        total_latency_ms = ttft_ms + (output_tokens * tpot_ms)

        base_p = profile["accuracy_by_complexity"][case.complexity]
        success_prob = min(0.99, max(0.35, base_p + effort_acc_delta))
        is_accurate = rng.random() <= success_prob
        valid_schema = rng.random() <= 0.995

        if is_accurate:
            predicted_route = case.expected_route
            predicted_severity = case.expected_severity
            confidence = round(min(0.98, max(0.60, success_prob + rng.uniform(-0.04, 0.03))), 3)
        else:
            fallback_routes = [r for r in VALID_ROUTES if r != case.expected_route]
            predicted_route = rng.choice(fallback_routes)
            predicted_severity = "medium" if case.expected_severity != "medium" else "low"
            confidence = round(rng.uniform(0.42, 0.68), 3)

        cost_usd = estimate_request_cost_usd(spec, input_tokens, output_tokens)
        return RunResult(
            case_id=case.case_id,
            trial=trial,
            model_id=spec.model_id,
            effort=effort,
            predicted_route=predicted_route,
            predicted_severity=predicted_severity,
            confidence=confidence,
            valid_schema=valid_schema,
            accurate=is_accurate and valid_schema,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            ttft_ms=round(ttft_ms, 2),
            tpot_ms=round(tpot_ms, 2),
            total_latency_ms=round(total_latency_ms, 2),
            cost_usd=round(cost_usd, 6),
        )


class AnthropicModelRunner:
    """Optional live Anthropic SDK runner (lazy import; requires ANTHROPIC_API_KEY)."""

    def __init__(self, timeout_s: float = 30.0, max_retries: int = 2) -> None:
        api_key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
        if not api_key:
            raise RuntimeError(
                "ANTHROPIC_API_KEY is not set. Run offline (without --live) or export ANTHROPIC_API_KEY."
            )
        try:
            import anthropic  # Lazy import so offline stdlib verification never fails
        except ImportError as exc:
            raise RuntimeError(
                "The 'anthropic>=2.14.0' package is not installed in this environment."
            ) from exc

        self._anthropic = anthropic
        self._client = anthropic.Anthropic(
            api_key=api_key,
            timeout=timeout_s,
            max_retries=max_retries,
        )

    def run_case(
        self,
        case: ClaimCase,
        spec: ModelSpec,
        effort: str,
        trial: int,
    ) -> RunResult:
        validate_thinking_config(spec, thinking_type="adaptive", effort=effort)
        system_prompt = (
            "Classify the insurance claim into JSON with keys: "
            "route (one of auto_deny_rule, fast_track_haiku, standard_sonnet, complex_escalation), "
            "severity (low, medium, high), confidence (float 0..1)."
        )
        user_prompt = (
            f"Claim ID: {case.case_id}\n"
            f"Policy Active: {case.policy_active}\n"
            f"Amount USD: {case.claim_amount_usd:.2f}\n"
            f"Details: {case.claim_text}"
        )

        start = time.perf_counter()
        first_token_at: float | None = None
        try:
            with self._client.messages.stream(
                model=spec.model_id,
                max_tokens=2048,
                system=system_prompt,
                messages=[{"role": "user", "content": user_prompt}],
                thinking={"type": "adaptive"},
                output_config={"effort": effort},
            ) as stream:
                for event in stream:
                    if first_token_at is None and getattr(event, "type", "") == "content_block_delta":
                        first_token_at = time.perf_counter()
                final_msg = stream.get_final_message()
        except Exception as exc:
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            return RunResult(
                case_id=case.case_id,
                trial=trial,
                model_id=spec.model_id,
                effort=effort,
                predicted_route="error",
                predicted_severity="error",
                confidence=0.0,
                valid_schema=False,
                accurate=False,
                input_tokens=0,
                output_tokens=0,
                ttft_ms=round(elapsed_ms, 2),
                tpot_ms=0.0,
                total_latency_ms=round(elapsed_ms, 2),
                cost_usd=0.0,
                error=f"{type(exc).__name__}: {exc}",
            )

        end = time.perf_counter()
        total_ms = (end - start) * 1000.0
        ttft_ms = ((first_token_at - start) * 1000.0) if first_token_at else total_ms
        in_tok = int(getattr(final_msg.usage, "input_tokens", 0))
        out_tok = int(getattr(final_msg.usage, "output_tokens", 0))
        tpot_ms = ((total_ms - ttft_ms) / max(1, out_tok - 1)) if out_tok > 1 else 0.0

        text_parts = [
            block.text for block in final_msg.content if getattr(block, "type", "") == "text"
        ]
        raw_text = "".join(text_parts).strip()
        if raw_text.startswith("```"):
            lines = raw_text.splitlines()
            if lines and lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            raw_text = "\n".join(lines).strip()
        try:
            parsed = json.loads(raw_text)
            route = str(parsed["route"])
            severity = str(parsed["severity"])
            confidence = float(parsed["confidence"])
            valid_schema = route in VALID_ROUTES and 0.0 <= confidence <= 1.0
        except (ValueError, KeyError, TypeError):
            route = "invalid_json"
            severity = "unknown"
            confidence = 0.0
            valid_schema = False

        accurate = valid_schema and route == case.expected_route
        cost_usd = estimate_request_cost_usd(spec, in_tok, out_tok)
        return RunResult(
            case_id=case.case_id,
            trial=trial,
            model_id=spec.model_id,
            effort=effort,
            predicted_route=route,
            predicted_severity=severity,
            confidence=round(confidence, 3),
            valid_schema=valid_schema,
            accurate=accurate,
            input_tokens=in_tok,
            output_tokens=out_tok,
            ttft_ms=round(ttft_ms, 2),
            tpot_ms=round(tpot_ms, 2),
            total_latency_ms=round(total_ms, 2),
            cost_usd=round(cost_usd, 6),
        )


@dataclass(frozen=True)
class ModelBenchmarkSummary:
    """Aggregated performance, cost, reliability, and lift metrics for one model config."""

    model_id: str
    effort: str
    lifecycle_status: str
    trials_per_case: int
    total_runs: int
    accuracy: float
    baseline_accuracy: float
    lift_over_baseline: float
    schema_pass_rate: float
    brier_score: float
    pass_all_trials_rate: float
    mean_ttft_ms: float
    mean_tpot_ms: float
    p50_latency_ms: float
    p95_latency_ms: float
    total_cost_usd: float
    cost_per_1k_requests_usd: float
    warnings: list[str] = field(default_factory=list)


def _percentile(values: list[float], pct: float) -> float:
    """Compute linear-interpolated percentile without external dependencies."""
    if not values:
        return 0.0
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    rank = (len(ordered) - 1) * pct
    low = math.floor(rank)
    high = math.ceil(rank)
    if low == high:
        return ordered[low]
    return ordered[low] + (ordered[high] - ordered[low]) * (rank - low)


def summarize_results(
    spec: ModelSpec,
    effort: str,
    runs: list[RunResult],
    baseline_accuracy: float,
    trials: int,
    warnings: list[str],
) -> ModelBenchmarkSummary:
    """Aggregate individual RunResult records into decision metrics."""
    n = len(runs)
    accuracy = sum(1 for r in runs if r.accurate) / n
    schema_pass = sum(1 for r in runs if r.valid_schema) / n
    brier = compute_brier_score([(r.confidence, int(r.accurate)) for r in runs])

    # Consistency across repeated trials (analogous to pass^k per case)
    by_case: dict[str, list[bool]] = {}
    for r in runs:
        by_case.setdefault(r.case_id, []).append(r.accurate)
    consistent_cases = sum(1 for outcomes in by_case.values() if all(outcomes))
    pass_all_rate = consistent_cases / len(by_case)

    latencies = [r.total_latency_ms for r in runs]
    total_cost = sum(r.cost_usd for r in runs)

    return ModelBenchmarkSummary(
        model_id=spec.model_id,
        effort=effort,
        lifecycle_status=spec.lifecycle_status,
        trials_per_case=trials,
        total_runs=n,
        accuracy=round(accuracy, 4),
        baseline_accuracy=round(baseline_accuracy, 4),
        lift_over_baseline=round(accuracy - baseline_accuracy, 4),
        schema_pass_rate=round(schema_pass, 4),
        brier_score=round(brier, 4),
        pass_all_trials_rate=round(pass_all_rate, 4),
        mean_ttft_ms=round(statistics.fmean(r.ttft_ms for r in runs), 2),
        mean_tpot_ms=round(statistics.fmean(r.tpot_ms for r in runs), 2),
        p50_latency_ms=round(_percentile(latencies, 0.50), 2),
        p95_latency_ms=round(_percentile(latencies, 0.95), 2),
        total_cost_usd=round(total_cost, 6),
        cost_per_1k_requests_usd=round((total_cost / n) * 1000.0, 4),
        warnings=warnings,
    )


def run_benchmark(
    model_ids: list[str],
    effort: str = "medium",
    trials: int = 3,
    runner: ModelRunner | None = None,
    dataset: tuple[ClaimCase, ...] = DEFAULT_CLAIMS_DATASET,
) -> dict[str, Any]:
    """Execute deterministic baseline + candidate model benchmark across trials."""
    if trials < 1:
        raise ValueError("trials must be >= 1")

    active_runner = runner if runner is not None else MockModelRunner(seed=42)
    baseline = DeterministicRuleBaseline()

    baseline_hits = 0
    baseline_pairs: list[tuple[float, int]] = []
    for case in dataset:
        pred_route, _, conf = baseline.predict(case)
        hit = int(pred_route == case.expected_route)
        baseline_hits += hit
        baseline_pairs.append((conf, hit))

    baseline_accuracy = baseline_hits / len(dataset)
    baseline_brier = compute_brier_score(baseline_pairs)

    summaries: list[ModelBenchmarkSummary] = []
    raw_runs: list[RunResult] = []

    for model_id in model_ids:
        if model_id not in MODEL_CATALOG:
            raise ValueError(f"Unknown model_id {model_id!r}; available: {sorted(MODEL_CATALOG)}")
        spec = MODEL_CATALOG[model_id]
        warnings = validate_thinking_config(spec, thinking_type="adaptive", effort=effort)

        model_runs: list[RunResult] = []
        for trial in range(1, trials + 1):
            for case in dataset:
                res = active_runner.run_case(case=case, spec=spec, effort=effort, trial=trial)
                model_runs.append(res)
                raw_runs.append(res)

        summaries.append(
            summarize_results(
                spec=spec,
                effort=effort,
                runs=model_runs,
                baseline_accuracy=baseline_accuracy,
                trials=trials,
                warnings=warnings,
            )
        )

    # Recommend balanced production choice: Active models meeting >= 0.90 accuracy
    # and >= 0.80 trial consistency at lowest cost_per_1k_requests_usd.
    eligible = [
        s
        for s in summaries
        if s.lifecycle_status == "Active"
        and s.accuracy >= 0.90
        and s.pass_all_trials_rate >= 0.80
    ]
    if eligible:
        recommended = min(eligible, key=lambda s: (s.cost_per_1k_requests_usd, s.p95_latency_ms))
    else:
        recommended = max(summaries, key=lambda s: (s.accuracy, -s.cost_per_1k_requests_usd))

    return {
        "workload": "insurance_claims_triage_p0",
        "dataset_size": len(dataset),
        "trials": trials,
        "effort": effort,
        "baseline": {
            "name": "DeterministicRuleBaseline",
            "accuracy": round(baseline_accuracy, 4),
            "brier_score": round(baseline_brier, 4),
            "cost_per_1k_requests_usd": 0.0,
        },
        "summaries": [asdict(s) for s in summaries],
        "recommended_primary_model": recommended.model_id,
        "runs": [asdict(r) for r in raw_runs],
    }


def render_selection_memo(report: dict[str, Any]) -> str:
    """Render a P0 Model Selection Decision Memo in Markdown from benchmark metrics."""
    base = report["baseline"]
    lines = [
        "# Model Benchmark & Selection Decision Memo (`P0`)",
        "",
        f"- **Workload:** `{report['workload']}` ({report['dataset_size']} cases x {report['trials']} trials)",
        f"- **Adaptive Thinking Effort:** `{report['effort']}`",
        f"- **Baseline (`{base['name']}`):** Accuracy `{base['accuracy']:.1%}`, Brier `{base['brier_score']:.4f}`, Cost `$0.00 / 1k`",
        f"- **Recommended Primary Model:** `{report['recommended_primary_model']}`",
        "",
        "## Benchmark Comparison Table",
        "",
        "| Model ID | Status | Accuracy | Lift vs. Baseline | Pass-All Rate | Brier | Mean TTFT (ms) | P95 Latency (ms) | Cost / 1k Req |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for s in report["summaries"]:
        lines.append(
            f"| `{s['model_id']}` | {s['lifecycle_status']} | {s['accuracy']:.1%} | "
            f"{s['lift_over_baseline']:+.1%} | {s['pass_all_trials_rate']:.1%} | "
            f"{s['brier_score']:.4f} | {s['mean_ttft_ms']:.1f} | {s['p95_latency_ms']:.1f} | "
            f"${s['cost_per_1k_requests_usd']:.4f} |"
        )

    lines.extend(
        [
            "",
            "## Routing & Cost Architecture Recommendation",
            "",
            "1. **Tier 0 (Deterministic Rules First):** Keep lapsed-policy checks (`policy_active=False`) in deterministic Python rules before spending any tokens (`SRC-028`).",
            "2. **Tier 1 (Routine High-Volume Triage):** Route short, standard claims (`<= 100K` tokens) to `claude-haiku-5-5` only when verified against golden sets; enforce a hard `100K` input-token guard to avoid Haiku's 5x price cliff (`$0.10 -> $0.50 / MTok`, `SRC-003`).",
            f"3. **Tier 2 (Primary Balanced Workhorse):** Use `{report['recommended_primary_model']}` as the default workhorse where accuracy (`>= 90%`) and multi-trial consistency outperform fast-tier models on nuanced claims.",
            "4. **Tier 3 (Complex Escalation):** Escalate multi-party disputes or `>100K` commercial binders to `claude-opus-5-5` (or `claude-fable-5-2` for deep reasoning) with human claims-adjuster sign-off.",
        ]
    )
    return "\n".join(lines) + "\n"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run M01/P0 AI/ML baseline & Claude model selection benchmark."
    )
    parser.add_argument(
        "--models",
        nargs="+",
        default=["claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5"],
        help="Model IDs from MODEL_CATALOG to benchmark.",
    )
    parser.add_argument(
        "--effort",
        choices=VALID_EFFORTS,
        default="medium",
        help="Adaptive thinking effort level (default: medium).",
    )
    parser.add_argument("--trials", type=int, default=3, help="Trials per case.")
    parser.add_argument("--seed", type=int, default=42, help="Offline simulator seed.")
    parser.add_argument(
        "--live",
        action="store_true",
        help="Use live Anthropic API (requires ANTHROPIC_API_KEY and anthropic>=2.14.0).",
    )
    parser.add_argument("--timeout", type=float, default=30.0, help="Live API timeout seconds.")
    parser.add_argument("--max-retries", type=int, default=2, help="Live SDK max_retries.")
    parser.add_argument("--json", action="store_true", help="Print JSON summary to stdout.")
    parser.add_argument("--json-out", type=Path, help="Optional path to write JSON report.")
    parser.add_argument("--memo-out", type=Path, help="Optional path to write Markdown memo.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    runner: ModelRunner = (
        AnthropicModelRunner(timeout_s=args.timeout, max_retries=args.max_retries)
        if args.live
        else MockModelRunner(seed=args.seed)
    )
    report = run_benchmark(
        model_ids=args.models,
        effort=args.effort,
        trials=args.trials,
        runner=runner,
    )
    memo = render_selection_memo(report)

    if args.json_out is not None:
        args.json_out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    if args.memo_out is not None:
        args.memo_out.write_text(memo, encoding="utf-8")

    if args.json:
        compact = {k: v for k, v in report.items() if k != "runs"}
        print(json.dumps(compact, indent=2))
    else:
        print(memo)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
