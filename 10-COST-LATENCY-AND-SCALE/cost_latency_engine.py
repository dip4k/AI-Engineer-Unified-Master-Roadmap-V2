"""P5 Cost/Latency Optimizer & Token-Bucket Limiter (Module M10).

Offline-reproducible Python 3.12+ reference implementation covering:
- Claude 5.5 pricing & Haiku 5.5 >100K 5x prompt-length cliff (SRC-003, SRC-009)
- Prompt caching + Batch API (0.5x) multiplicative cost stacking (SRC-021)
- Cache-aware ITPM calculation & cold-start spike estimation (SRC-020)
- Token-bucket reservation + post-call settlement with refund & USD tracking
- Tenant-safe semantic cache (hard tenant_id filter, cosine threshold, entity & TTL guards)
- FrugalGPT / RouteLLM-style cascade model router (SRC-060)
- TTFT / TPOT latency percentile benchmark reporter (SRC-033)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
import importlib.util
import json
import math
import time
from typing import Iterable, Sequence
import uuid


def optional_sdk_status() -> dict[str, bool]:
    """Probe optional live SDKs without failing in offline environments."""
    status: dict[str, bool] = {}
    for pkg in ("anthropic",):
        try:
            status[pkg] = importlib.util.find_spec(pkg) is not None
        except ModuleNotFoundError:
            status[pkg] = False
    return status


class ModelId(StrEnum):
    """Supported Claude 5.5 models for M10 cost & routing calculations."""

    HAIKU_5_5 = "claude-haiku-5-5"
    SONNET_5_5 = "claude-sonnet-5-5"
    OPUS_5_5 = "claude-opus-5-5"


class CacheTTL(StrEnum):
    """Prompt cache TTL tiers on Anthropic API."""

    NONE = "none"
    FIVE_MIN = "5m"
    ONE_HOUR = "1h"


@dataclass(frozen=True)
class PricingTier:
    """Per-1M-token USD pricing for a Claude model tier."""

    input_per_mtok: float
    output_per_mtok: float
    cache_write_5m_per_mtok: float
    cache_write_1h_per_mtok: float
    cache_read_per_mtok: float


HAIKU_5_5_STANDARD = PricingTier(
    input_per_mtok=0.10,
    output_per_mtok=0.50,
    cache_write_5m_per_mtok=0.125,
    cache_write_1h_per_mtok=0.20,
    cache_read_per_mtok=0.01,
)

HAIKU_5_5_OVER_100K = PricingTier(
    input_per_mtok=0.50,
    output_per_mtok=2.50,
    cache_write_5m_per_mtok=0.625,
    cache_write_1h_per_mtok=1.00,
    cache_read_per_mtok=0.05,
)

SONNET_5_5_PRICING = PricingTier(
    input_per_mtok=2.00,
    output_per_mtok=10.00,
    cache_write_5m_per_mtok=2.50,
    cache_write_1h_per_mtok=4.00,
    cache_read_per_mtok=0.10,
)

OPUS_5_5_PRICING = PricingTier(
    input_per_mtok=4.00,
    output_per_mtok=20.00,
    cache_write_5m_per_mtok=5.00,
    cache_write_1h_per_mtok=8.00,
    cache_read_per_mtok=0.20,
)

HAIKU_PROMPT_CLIFF_TOKENS = 100_000
BATCH_API_DISCOUNT = 0.5
BATCH_MAX_REQUESTS = 100_000
BATCH_MAX_BYTES = 256 * 1024 * 1024


@dataclass(frozen=True)
class TokenUsage:
    """Token counts from an Anthropic API response usage block."""

    input_tokens: int
    output_tokens: int
    cache_creation_input_tokens: int = 0
    cache_read_input_tokens: int = 0
    cache_ttl: CacheTTL = CacheTTL.FIVE_MIN

    def __post_init__(self) -> None:
        for name in (
            "input_tokens",
            "output_tokens",
            "cache_creation_input_tokens",
            "cache_read_input_tokens",
        ):
            if getattr(self, name) < 0:
                raise ValueError(f"{name} must be non-negative")

    @property
    def total_prompt_tokens(self) -> int:
        return (
            self.input_tokens
            + self.cache_creation_input_tokens
            + self.cache_read_input_tokens
        )

    @property
    def cache_aware_itpm_tokens(self) -> int:
        """Cache-read tokens are excluded from ITPM on current Claude models."""
        return self.input_tokens + self.cache_creation_input_tokens


@dataclass(frozen=True)
class CostBreakdown:
    """Exact USD cost breakdown and ITPM accounting for one request."""

    model: ModelId
    total_prompt_tokens: int
    haiku_cliff_triggered: bool
    is_batch: bool
    input_cost_usd: float
    cache_write_cost_usd: float
    cache_read_cost_usd: float
    output_cost_usd: float
    total_cost_usd: float
    cache_aware_itpm_tokens: int


def _select_pricing_tier(
    model: ModelId, total_prompt_tokens: int
) -> tuple[PricingTier, bool]:
    if model == ModelId.HAIKU_5_5:
        if total_prompt_tokens > HAIKU_PROMPT_CLIFF_TOKENS:
            return HAIKU_5_5_OVER_100K, True
        return HAIKU_5_5_STANDARD, False
    if model == ModelId.SONNET_5_5:
        return SONNET_5_5_PRICING, False
    if model == ModelId.OPUS_5_5:
        return OPUS_5_5_PRICING, False
    raise ValueError(f"Unsupported model: {model}")


def calculate_claude_cost(
    model: ModelId,
    usage: TokenUsage,
    *,
    is_batch: bool = False,
    fast_mode: bool = False,
    us_only: bool = False,
) -> CostBreakdown:
    """Calculate exact USD cost with Haiku 100K cliff and Batch + Cache stacking."""
    tier, cliff_triggered = _select_pricing_tier(model, usage.total_prompt_tokens)
    multiplier = BATCH_API_DISCOUNT if is_batch else 1.0
    if model == ModelId.OPUS_5_5 and fast_mode:
        multiplier *= 2.0
    if us_only:
        multiplier *= 1.1

    write_rate = (
        tier.cache_write_1h_per_mtok
        if usage.cache_ttl == CacheTTL.ONE_HOUR
        else tier.cache_write_5m_per_mtok
    )

    input_cost = (usage.input_tokens / 1_000_000) * tier.input_per_mtok * multiplier
    cache_write_cost = (
        (usage.cache_creation_input_tokens / 1_000_000) * write_rate * multiplier
    )
    cache_read_cost = (
        (usage.cache_read_input_tokens / 1_000_000)
        * tier.cache_read_per_mtok
        * multiplier
    )
    output_cost = (usage.output_tokens / 1_000_000) * tier.output_per_mtok * multiplier
    total_cost = input_cost + cache_write_cost + cache_read_cost + output_cost

    return CostBreakdown(
        model=model,
        total_prompt_tokens=usage.total_prompt_tokens,
        haiku_cliff_triggered=cliff_triggered,
        is_batch=is_batch,
        input_cost_usd=round(input_cost, 8),
        cache_write_cost_usd=round(cache_write_cost, 8),
        cache_read_cost_usd=round(cache_read_cost, 8),
        output_cost_usd=round(output_cost, 8),
        total_cost_usd=round(total_cost, 8),
        cache_aware_itpm_tokens=usage.cache_aware_itpm_tokens,
    )


def estimate_cold_start_itpm_spike(
    requests_per_min: int,
    uncached_tokens_per_req: int,
    cached_prefix_tokens: int,
    warm_cache_hit_rate: float = 0.90,
) -> dict[str, float]:
    """Quantify ITPM jump when a cache TTL expires or cold start occurs."""
    if not 0.0 <= warm_cache_hit_rate <= 1.0:
        raise ValueError("warm_cache_hit_rate must be between 0.0 and 1.0")
    warm_itpm = requests_per_min * (
        uncached_tokens_per_req + (1.0 - warm_cache_hit_rate) * cached_prefix_tokens
    )
    cold_itpm = requests_per_min * (uncached_tokens_per_req + cached_prefix_tokens)
    spike_ratio = cold_itpm / warm_itpm if warm_itpm > 0 else float("inf")
    return {
        "warm_itpm": round(warm_itpm, 2),
        "cold_itpm": round(cold_itpm, 2),
        "spike_multiplier": round(spike_ratio, 2),
    }


@dataclass(frozen=True)
class BatchValidationResult:
    """Validation result for a Message Batches API submission."""

    valid: bool
    recommended_cache_ttl: CacheTTL
    warnings: tuple[str, ...]
    errors: tuple[str, ...]


def validate_batch_submission(
    request_count: int,
    payload_bytes: int,
    expected_queue_wait_minutes: float,
    *,
    is_zdr_required: bool = False,
) -> BatchValidationResult:
    """Validate Batch API limits (100K req / 256 MB), ZDR, and cache TTL."""
    errors: list[str] = []
    warnings: list[str] = []
    if request_count <= 0 or request_count > BATCH_MAX_REQUESTS:
        errors.append(
            f"request_count={request_count} outside [1, {BATCH_MAX_REQUESTS}]"
        )
    if payload_bytes <= 0 or payload_bytes > BATCH_MAX_BYTES:
        errors.append(f"payload_bytes={payload_bytes} exceeds 256 MB limit")
    if is_zdr_required:
        errors.append("Batch API retains results for 29 days and is ZDR-ineligible")

    recommended_ttl = (
        CacheTTL.ONE_HOUR if expected_queue_wait_minutes > 5.0 else CacheTTL.FIVE_MIN
    )
    if expected_queue_wait_minutes > 5.0:
        warnings.append(
            "Queue wait > 5 min; use 1h cache TTL (best-effort 30%-98% batch hit rate)"
        )
    return BatchValidationResult(
        valid=len(errors) == 0,
        recommended_cache_ttl=recommended_ttl,
        warnings=tuple(warnings),
        errors=tuple(errors),
    )


@dataclass(frozen=True)
class ReservationResult:
    """Outcome of a pre-call token-bucket reservation."""

    allowed: bool
    http_status: int
    reservation_id: str | None
    reserved_tokens: int
    retry_after_seconds: float
    available_tokens_after: float


@dataclass(frozen=True)
class SettlementResult:
    """Outcome of post-call token-bucket settlement and USD spend tracking."""

    reservation_id: str
    actual_tokens_charged: int
    refunded_tokens: int
    cost_usd: float
    total_usd_spend: float
    available_tokens_after: float


@dataclass
class _PendingReservation:
    reserved_tokens: int
    created_at: float


class TokenBucketRateLimiter:
    """Token-bucket limiter supporting pre-call reserve() and post-call settle()."""

    def __init__(self, tokens_per_minute: int, *, start_time: float | None = None) -> None:
        if tokens_per_minute <= 0:
            raise ValueError("tokens_per_minute must be positive")
        self.capacity = float(tokens_per_minute)
        self.refill_rate_per_sec = self.capacity / 60.0
        self.available_tokens = float(tokens_per_minute)
        self.last_refill_ts = time.monotonic() if start_time is None else start_time
        self.total_usd_spend = 0.0
        self.rejected_429_count = 0
        self._pending: dict[str, _PendingReservation] = {}

    def _refill(self, now: float) -> None:
        elapsed = max(0.0, now - self.last_refill_ts)
        self.available_tokens = min(
            self.capacity, self.available_tokens + elapsed * self.refill_rate_per_sec
        )
        self.last_refill_ts = now

    def reserve(
        self,
        estimated_input_tokens: int,
        max_tokens: int,
        *,
        now: float | None = None,
    ) -> ReservationResult:
        """Reserve estimated_input_tokens + max_tokens before calling the LLM."""
        if estimated_input_tokens < 0 or max_tokens < 0:
            raise ValueError("Token counts must be non-negative")
        ts = time.monotonic() if now is None else now
        self._refill(ts)

        needed = estimated_input_tokens + max_tokens
        if needed > self.capacity:
            self.rejected_429_count += 1
            return ReservationResult(
                allowed=False,
                http_status=429,
                reservation_id=None,
                reserved_tokens=0,
                retry_after_seconds=round(needed / self.refill_rate_per_sec, 3),
                available_tokens_after=round(self.available_tokens, 3),
            )

        if self.available_tokens < needed:
            self.rejected_429_count += 1
            deficit = needed - self.available_tokens
            retry_after = deficit / self.refill_rate_per_sec
            return ReservationResult(
                allowed=False,
                http_status=429,
                reservation_id=None,
                reserved_tokens=0,
                retry_after_seconds=round(retry_after, 3),
                available_tokens_after=round(self.available_tokens, 3),
            )

        self.available_tokens -= needed
        res_id = f"res_{uuid.uuid4().hex[:12]}"
        self._pending[res_id] = _PendingReservation(reserved_tokens=needed, created_at=ts)
        return ReservationResult(
            allowed=True,
            http_status=200,
            reservation_id=res_id,
            reserved_tokens=needed,
            retry_after_seconds=0.0,
            available_tokens_after=round(self.available_tokens, 3),
        )

    def settle(
        self,
        reservation_id: str,
        model: ModelId,
        usage: TokenUsage,
        *,
        is_batch: bool = False,
        now: float | None = None,
    ) -> SettlementResult:
        """Settle actual token usage, refund unused reservation, and track USD spend."""
        if reservation_id not in self._pending:
            raise KeyError(f"Unknown or already settled reservation_id: {reservation_id}")
        ts = time.monotonic() if now is None else now
        self._refill(ts)

        pending = self._pending.pop(reservation_id)
        # Cache-read tokens do not consume ITPM; charge uncached + cache_write + output
        actual_charged = usage.cache_aware_itpm_tokens + usage.output_tokens
        refunded = max(0, pending.reserved_tokens - actual_charged)
        self.available_tokens = min(self.capacity, self.available_tokens + refunded)

        cost = calculate_claude_cost(model, usage, is_batch=is_batch)
        self.total_usd_spend = round(self.total_usd_spend + cost.total_cost_usd, 8)

        return SettlementResult(
            reservation_id=reservation_id,
            actual_tokens_charged=actual_charged,
            refunded_tokens=refunded,
            cost_usd=cost.total_cost_usd,
            total_usd_spend=self.total_usd_spend,
            available_tokens_after=round(self.available_tokens, 3),
        )


def _cosine_similarity(a: Sequence[float], b: Sequence[float]) -> float:
    if len(a) != len(b) or not a:
        raise ValueError("Embeddings must be non-empty and of equal dimension")
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


@dataclass(frozen=True)
class SemanticCacheEntry:
    """Tenant-scoped semantic cache record."""

    tenant_id: str
    query_text: str
    embedding: tuple[float, ...]
    response: str
    entities: frozenset[str]
    created_at: float
    ttl_seconds: float


@dataclass(frozen=True)
class SemanticCacheHit:
    """Matched semantic cache hit with similarity metadata."""

    tenant_id: str
    query_text: str
    response: str
    similarity: float


class TenantSafeSemanticCache:
    """Semantic cache with hard tenant_id isolation, TTL expiry, and entity guards."""

    def __init__(self) -> None:
        self._store: dict[str, list[SemanticCacheEntry]] = {}

    def put(
        self,
        tenant_id: str,
        query_text: str,
        embedding: Sequence[float],
        response: str,
        *,
        entities: Iterable[str] = (),
        ttl_seconds: float = 300.0,
        now: float | None = None,
    ) -> None:
        if not tenant_id:
            raise ValueError("tenant_id is required for cache isolation")
        ts = time.monotonic() if now is None else now
        entry = SemanticCacheEntry(
            tenant_id=tenant_id,
            query_text=query_text,
            embedding=tuple(float(x) for x in embedding),
            response=response,
            entities=frozenset(entities),
            created_at=ts,
            ttl_seconds=ttl_seconds,
        )
        self._store.setdefault(tenant_id, []).append(entry)

    def lookup(
        self,
        tenant_id: str,
        query_embedding: Sequence[float],
        *,
        required_entities: Iterable[str] = (),
        similarity_threshold: float = 0.92,
        now: float | None = None,
    ) -> SemanticCacheHit | None:
        """Hard-filter by tenant_id BEFORE similarity search, then check TTL and entities."""
        if not tenant_id:
            raise ValueError("tenant_id is required for cache isolation")
        ts = time.monotonic() if now is None else now
        req_entities = frozenset(required_entities)

        tenant_entries = self._store.get(tenant_id, [])
        best_hit: SemanticCacheHit | None = None
        best_sim = -1.0

        for entry in tenant_entries:
            if ts - entry.created_at > entry.ttl_seconds:
                continue
            if req_entities and entry.entities != req_entities:
                continue
            sim = _cosine_similarity(query_embedding, entry.embedding)
            if sim >= similarity_threshold and sim > best_sim:
                best_sim = sim
                best_hit = SemanticCacheHit(
                    tenant_id=tenant_id,
                    query_text=entry.query_text,
                    response=entry.response,
                    similarity=round(sim, 6),
                )
        return best_hit

    def invalidate_tenant(self, tenant_id: str) -> int:
        removed = len(self._store.get(tenant_id, []))
        self._store.pop(tenant_id, None)
        return removed


class RouteTier(StrEnum):
    """Cascade routing tiers (FrugalGPT / RouteLLM pattern)."""

    DETERMINISTIC = "deterministic"
    HAIKU_5_5 = ModelId.HAIKU_5_5.value
    SONNET_5_5 = ModelId.SONNET_5_5.value
    OPUS_5_5 = ModelId.OPUS_5_5.value


@dataclass(frozen=True)
class RouteDecision:
    """Routing outcome with escalation trace."""

    selected_tier: RouteTier
    cascade_path: tuple[RouteTier, ...]
    reason: str


class CascadeModelRouter:
    """Deterministic -> Haiku 5.5 -> Sonnet 5.5 -> Opus 5.5 cascade router."""

    def __init__(
        self,
        *,
        haiku_confidence_threshold: float = 0.85,
        sonnet_confidence_threshold: float = 0.80,
    ) -> None:
        self.haiku_confidence_threshold = haiku_confidence_threshold
        self.sonnet_confidence_threshold = sonnet_confidence_threshold

    def route(
        self,
        *,
        is_deterministic: bool,
        complexity_score: float,
        prompt_tokens: int,
        confidence_scores: dict[str, float] | None = None,
    ) -> RouteDecision:
        """Route request along the cost-optimal cascade."""
        if is_deterministic:
            return RouteDecision(
                selected_tier=RouteTier.DETERMINISTIC,
                cascade_path=(RouteTier.DETERMINISTIC,),
                reason="Matched deterministic rule/lookup; zero LLM cost",
            )

        scores = confidence_scores or {}
        path: list[RouteTier] = []

        # Guard against Haiku >100K 5x price cliff when complexity is already moderate
        if prompt_tokens <= HAIKU_PROMPT_CLIFF_TOKENS or complexity_score < 0.25:
            path.append(RouteTier.HAIKU_5_5)
            haiku_conf = scores.get(ModelId.HAIKU_5_5.value, 1.0 - complexity_score)
            if haiku_conf >= self.haiku_confidence_threshold:
                return RouteDecision(
                    selected_tier=RouteTier.HAIKU_5_5,
                    cascade_path=tuple(path),
                    reason=f"Haiku confidence {haiku_conf:.2f} >= {self.haiku_confidence_threshold:.2f}",
                )

        path.append(RouteTier.SONNET_5_5)
        sonnet_conf = scores.get(
            ModelId.SONNET_5_5.value, max(0.0, 1.0 - complexity_score * 0.65)
        )
        if sonnet_conf >= self.sonnet_confidence_threshold:
            return RouteDecision(
                selected_tier=RouteTier.SONNET_5_5,
                cascade_path=tuple(path),
                reason=f"Sonnet confidence {sonnet_conf:.2f} >= {self.sonnet_confidence_threshold:.2f}",
            )

        path.append(RouteTier.OPUS_5_5)
        return RouteDecision(
            selected_tier=RouteTier.OPUS_5_5,
            cascade_path=tuple(path),
            reason=f"Escalated to Opus (Sonnet confidence {sonnet_conf:.2f} < {self.sonnet_confidence_threshold:.2f})",
        )


def _percentile(sorted_values: Sequence[float], pct: float) -> float:
    if not sorted_values:
        raise ValueError("samples must not be empty")
    idx = (len(sorted_values) - 1) * (pct / 100.0)
    lo = math.floor(idx)
    hi = math.ceil(idx)
    if lo == hi:
        return sorted_values[lo]
    weight = idx - lo
    return sorted_values[lo] * (1.0 - weight) + sorted_values[hi] * weight


@dataclass(frozen=True)
class LatencyReport:
    """TTFT (prefill-bound) and TPOT (memory-bandwidth-bound) percentile report."""

    ttft_p50_ms: float
    ttft_p95_ms: float
    ttft_p99_ms: float
    tpot_p50_ms: float
    tpot_p95_ms: float
    tpot_p99_ms: float
    estimated_e2e_p95_ms: float
    decode_tokens_per_sec_p50: float


def compute_latency_summary(
    ttft_ms_samples: Sequence[float],
    tpot_ms_samples: Sequence[float],
    *,
    output_tokens_per_req: int = 200,
) -> LatencyReport:
    """Compute p50/p95/p99 TTFT and TPOT plus estimated end-to-end latency."""
    s_ttft = sorted(float(x) for x in ttft_ms_samples)
    s_tpot = sorted(float(x) for x in tpot_ms_samples)
    ttft_p50 = round(_percentile(s_ttft, 50), 2)
    ttft_p95 = round(_percentile(s_ttft, 95), 2)
    ttft_p99 = round(_percentile(s_ttft, 99), 2)
    tpot_p50 = round(_percentile(s_tpot, 50), 2)
    tpot_p95 = round(_percentile(s_tpot, 95), 2)
    tpot_p99 = round(_percentile(s_tpot, 99), 2)
    e2e_p95 = round(ttft_p95 + tpot_p95 * output_tokens_per_req, 2)
    tok_per_sec = round(1000.0 / tpot_p50, 2) if tpot_p50 > 0 else 0.0
    return LatencyReport(
        ttft_p50_ms=ttft_p50,
        ttft_p95_ms=ttft_p95,
        ttft_p99_ms=ttft_p99,
        tpot_p50_ms=tpot_p50,
        tpot_p95_ms=tpot_p95,
        tpot_p99_ms=tpot_p99,
        estimated_e2e_p95_ms=e2e_p95,
        decode_tokens_per_sec_p50=tok_per_sec,
    )


def run_p5_cost_latency_report() -> dict[str, object]:
    """Run the offline P5 Insurance Claims AI Cost/Latency simulation."""
    haiku_under = calculate_claude_cost(
        ModelId.HAIKU_5_5,
        TokenUsage(input_tokens=2_000, output_tokens=500, cache_read_input_tokens=90_000),
        is_batch=True,
    )
    haiku_over_cliff = calculate_claude_cost(
        ModelId.HAIKU_5_5,
        TokenUsage(input_tokens=11_000, output_tokens=500, cache_read_input_tokens=90_000),
        is_batch=False,
    )
    sonnet_batch_cached = calculate_claude_cost(
        ModelId.SONNET_5_5,
        TokenUsage(
            input_tokens=1_000,
            output_tokens=400,
            cache_creation_input_tokens=2_000,
            cache_read_input_tokens=50_000,
            cache_ttl=CacheTTL.ONE_HOUR,
        ),
        is_batch=True,
    )

    limiter = TokenBucketRateLimiter(tokens_per_minute=20_000, start_time=0.0)
    res_ok = limiter.reserve(estimated_input_tokens=12_000, max_tokens=4_000, now=0.0)
    settle_ok = limiter.settle(
        res_ok.reservation_id or "",
        ModelId.SONNET_5_5,
        TokenUsage(input_tokens=2_000, output_tokens=600, cache_read_input_tokens=10_000),
        now=1.0,
    )
    res_429 = limiter.reserve(estimated_input_tokens=19_000, max_tokens=2_000, now=1.0)

    cache = TenantSafeSemanticCache()
    cache.put(
        "tenant_acme",
        "Check status of claim CLM-100",
        [0.99, 0.14],
        "CLM-100 is approved",
        entities=["CLM-100"],
        ttl_seconds=300.0,
        now=10.0,
    )
    hit_same_tenant = cache.lookup(
        "tenant_acme", [0.99, 0.15], required_entities=["CLM-100"], now=20.0
    )
    hit_cross_tenant = cache.lookup(
        "tenant_globex", [0.99, 0.15], required_entities=["CLM-100"], now=20.0
    )
    hit_wrong_entity = cache.lookup(
        "tenant_acme", [0.99, 0.15], required_entities=["CLM-200"], now=20.0
    )

    router = CascadeModelRouter()
    route_fraud = router.route(
        is_deterministic=False,
        complexity_score=0.92,
        prompt_tokens=15_000,
        confidence_scores={"claude-haiku-5-5": 0.40, "claude-sonnet-5-5": 0.65},
    )

    latency = compute_latency_summary(
        ttft_ms_samples=[180.0, 210.0, 240.0, 310.0, 520.0],
        tpot_ms_samples=[14.0, 15.0, 16.0, 19.0, 28.0],
        output_tokens_per_req=200,
    )

    return {
        "optional_sdks": optional_sdk_status(),
        "haiku_under_100k_batch_usd": haiku_under.total_cost_usd,
        "haiku_over_100k_cliff_triggered": haiku_over_cliff.haiku_cliff_triggered,
        "haiku_over_100k_usd": haiku_over_cliff.total_cost_usd,
        "sonnet_batch_1h_cached_usd": sonnet_batch_cached.total_cost_usd,
        "cache_aware_itpm_tokens": sonnet_batch_cached.cache_aware_itpm_tokens,
        "itpm_cold_start_spike": estimate_cold_start_itpm_spike(100, 500, 10_000, 0.90),
        "token_bucket_refunded": settle_ok.refunded_tokens,
        "token_bucket_429_blocked": not res_429.allowed and res_429.http_status == 429,
        "semantic_cache_same_tenant_hit": hit_same_tenant is not None,
        "semantic_cache_cross_tenant_blocked": hit_cross_tenant is None,
        "semantic_cache_wrong_entity_blocked": hit_wrong_entity is None,
        "cascade_fraud_route": [t.value for t in route_fraud.cascade_path],
        "latency_e2e_p95_ms": latency.estimated_e2e_p95_ms,
        "decode_tok_per_sec_p50": latency.decode_tokens_per_sec_p50,
    }


if __name__ == "__main__":
    print(json.dumps(run_p5_cost_latency_report(), indent=2))
