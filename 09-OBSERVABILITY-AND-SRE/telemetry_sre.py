"""Offline-reproducible P5 Observability & SRE Telemetry/Resilience Suite (Module M09).

Implements core observability and reliability controls for the Insurance Claims AI
running example:
1. OpenTelemetry GenAI v0.1.0 Span Builder (NO_CONTENT default) & Duplicate-Span
   Conflict Detector (anthropic>=1.14 / 2.x native OTel vs. external instrumentor)
2. OTel Collector-style PII Scrubber (transform OTTL delete_key/replace_pattern +
   redaction allowed_keys/blocked_values)
3. Anthropic Error & Rate-Limit Classifier (429 spend-cap vs. 429 quota vs.
   mid-stream SSE 529 overloaded_error) with request-id correlation
4. Google SRE Multi-Window Burn-Rate SLO Evaluator (14.4x 1h/5m & 6x 6h/30m)
5. Fleet-Wide RetryBudgetManager + Full-Jitter Backoff Simulator (preventing
   retry storms alongside tenacity-style per-call limits)
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from enum import StrEnum
import importlib.util
import json
import random
import re
from typing import Any, Mapping


def _has_module(name: str) -> bool:
    """Safely check if a module or dotted submodule is installed."""
    try:
        return importlib.util.find_spec(name) is not None
    except ModuleNotFoundError:
        return False


def optional_sdk_status() -> dict[str, bool]:
    """Check optional live SDK availability without importing at module load."""
    return {
        "anthropic": _has_module("anthropic"),
        "opentelemetry": _has_module("opentelemetry"),
        "opentelemetry_genai_anthropic": _has_module(
            "opentelemetry.instrumentation.genai.anthropic"
        ),
        "tenacity": _has_module("tenacity"),
    }


# ---------------------------------------------------------------------------
# 1. OpenTelemetry GenAI v0.1.0 Span Builder & Duplicate-Span Detector
# ---------------------------------------------------------------------------


class GenAIOperation(StrEnum):
    """Canonical gen_ai.operation.name values (OTel GenAI v0.1.0)."""

    CHAT = "chat"
    EMBEDDINGS = "embeddings"
    EXECUTE_TOOL = "execute_tool"
    RETRIEVAL = "retrieval"
    INVOKE_AGENT = "invoke_agent"
    CREATE_AGENT = "create_agent"


class GenAIProvider(StrEnum):
    """Canonical gen_ai.provider.name values (OTel GenAI v0.1.0)."""

    ANTHROPIC = "anthropic"
    AWS_BEDROCK = "aws.bedrock"
    GCP_VERTEX_AI = "gcp.vertex_ai"


class ContentCaptureMode(StrEnum):
    """OTel GenAI content capture modes (NO_CONTENT is the safe default)."""

    NO_CONTENT = "NO_CONTENT"
    SPAN_AND_EVENT = "SPAN_AND_EVENT"


def resolve_content_capture_mode(
    env: Mapping[str, str] | None = None,
) -> ContentCaptureMode:
    """Resolve content capture mode from environment flags, defaulting to NO_CONTENT."""
    source = env if env is not None else {}
    for key in (
        "OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT",
        "OTEL_INSTRUMENTATION_GENAI_CAPTURE_CONTENT",
    ):
        val = str(source.get(key, "")).strip().lower()
        if val in {"1", "true", "yes", "span_and_event", "on"}:
            return ContentCaptureMode.SPAN_AND_EVENT
    return ContentCaptureMode.NO_CONTENT


@dataclass(frozen=True)
class GenAISpanRecord:
    """Typed representation of an OTel GenAI v0.1.0 span and paired metrics."""

    span_id: str
    trace_id: str
    name: str
    attributes: dict[str, Any]
    metrics: dict[str, float]
    events: tuple[dict[str, Any], ...] = ()
    capture_mode: ContentCaptureMode = ContentCaptureMode.NO_CONTENT


class GenAISpanBuilder:
    """Builds OTel semantic-conventions-genai v0.1.0 spans with NO_CONTENT default."""

    def build_span(
        self,
        *,
        trace_id: str,
        span_id: str,
        operation: GenAIOperation,
        provider: GenAIProvider,
        model: str,
        uncached_input_tokens: int,
        cache_read_input_tokens: int = 0,
        cache_creation_input_tokens: int = 0,
        multimodal_input_tokens: int = 0,
        output_tokens: int = 0,
        duration_seconds: float = 0.0,
        request_id: str = "req_unknown",
        response_id: str = "msg_unknown",
        claim_id: str | None = None,
        prompt_text: str | None = None,
        completion_text: str | None = None,
        env: Mapping[str, str] | None = None,
    ) -> GenAISpanRecord:
        capture_mode = resolve_content_capture_mode(env)
        # Per OTel GenAI v0.1.0, gen_ai.usage.input_tokens includes cached + multimodal.
        total_input_tokens = (
            uncached_input_tokens
            + cache_read_input_tokens
            + cache_creation_input_tokens
            + multimodal_input_tokens
        )
        attributes: dict[str, Any] = {
            "gen_ai.operation.name": operation.value,
            "gen_ai.provider.name": provider.value,
            "gen_ai.request.model": model,
            "gen_ai.usage.input_tokens": total_input_tokens,
            "gen_ai.usage.output_tokens": output_tokens,
            "gen_ai.usage.cache_read.input_tokens": cache_read_input_tokens,
            "gen_ai.usage.cache_creation.input_tokens": cache_creation_input_tokens,
            "gen_ai.response.id": response_id,
            "anthropic.request_id": request_id,
        }
        if claim_id is not None:
            attributes["claim.id"] = claim_id

        events: list[dict[str, Any]] = []
        if capture_mode == ContentCaptureMode.SPAN_AND_EVENT:
            if prompt_text is not None:
                events.append({"name": "gen_ai.user.message", "content": prompt_text})
            if completion_text is not None:
                events.append({"name": "gen_ai.choice", "content": completion_text})

        metrics = {
            "gen_ai.client.token.usage": float(total_input_tokens + output_tokens),
            "gen_ai.client.operation.duration": round(float(duration_seconds), 6),
        }
        return GenAISpanRecord(
            span_id=span_id,
            trace_id=trace_id,
            name=f"{operation.value} {model}",
            attributes=attributes,
            metrics=metrics,
            events=tuple(events),
            capture_mode=capture_mode,
        )


@dataclass(frozen=True)
class DuplicateSpanConflictReport:
    """Result of checking for native anthropic OTel vs. external instrumentor conflict."""

    duplicate_spans_detected: bool
    double_counted_metrics: bool
    severity: str
    reason: str
    recommended_fix: str


def _parse_major_minor(version_str: str) -> tuple[int, int]:
    cleaned = version_str.strip().lstrip("v")
    parts = cleaned.split(".")
    major = int(re.match(r"\d+", parts[0]).group(0)) if parts and re.match(r"\d+", parts[0]) else 0
    minor = int(re.match(r"\d+", parts[1]).group(0)) if len(parts) > 1 and re.match(r"\d+", parts[1]) else 0
    return major, minor


def detect_duplicate_span_conflict(
    *,
    anthropic_sdk_version: str,
    global_tracer_provider_registered: bool,
    genai_anthropic_instrumentor_enabled: bool,
    anthropic_open_telemetry_env: str | None = None,
) -> DuplicateSpanConflictReport:
    """Detect the anthropic>=1.14/2.x native OTel + external instrumentor duplicate-span trap."""
    major_minor = _parse_major_minor(anthropic_sdk_version)
    native_otel_capable = major_minor >= (1, 14)
    native_disabled_via_env = (
        anthropic_open_telemetry_env is not None
        and anthropic_open_telemetry_env.strip().lower() == "false"
    )

    if (
        native_otel_capable
        and global_tracer_provider_registered
        and genai_anthropic_instrumentor_enabled
        and not native_disabled_via_env
    ):
        return DuplicateSpanConflictReport(
            duplicate_spans_detected=True,
            double_counted_metrics=True,
            severity="CRITICAL",
            reason=(
                f"anthropic=={anthropic_sdk_version} emits native OTel spans when a global "
                "TracerProvider is registered; stacking opentelemetry-instrumentation-genai-anthropic "
                "creates duplicate spans and double-counts gen_ai.client.token.usage."
            ),
            recommended_fix=(
                "Remove AnthropicInstrumentor().instrument() to prefer native SDK telemetry, "
                "or set ANTHROPIC_OPEN_TELEMETRY=false before Anthropic client initialization."
            ),
        )

    return DuplicateSpanConflictReport(
        duplicate_spans_detected=False,
        double_counted_metrics=False,
        severity="OK",
        reason="Single active OTel instrumentation path verified.",
        recommended_fix="No change required.",
    )


# ---------------------------------------------------------------------------
# 2. OTel Collector-Style PII Scrubber (transform + redaction processors)
# ---------------------------------------------------------------------------

_DEFAULT_DELETE_KEYS: frozenset[str] = frozenset(
    {
        "gen_ai.prompt",
        "gen_ai.completion",
        "gen_ai.input.messages",
        "gen_ai.output.messages",
        "http.request.header.x_api_key",
        "http.request.header.authorization",
        "claim.raw_pdf_text",
    }
)

_DEFAULT_ALLOWED_KEYS: frozenset[str] = frozenset(
    {
        "gen_ai.operation.name",
        "gen_ai.provider.name",
        "gen_ai.request.model",
        "gen_ai.usage.input_tokens",
        "gen_ai.usage.output_tokens",
        "gen_ai.usage.cache_read.input_tokens",
        "gen_ai.usage.cache_creation.input_tokens",
        "gen_ai.response.id",
        "anthropic.request_id",
        "claim.id",
        "claim.jurisdiction",
        "service.name",
        "error.type",
        "http.response.status_code",
    }
)

_SCRUB_PATTERNS: tuple[tuple[str, re.Pattern[str], str], ...] = (
    ("ssn", re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "[REDACTED_SSN]"),
    ("anthropic_key", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{8,}\b"), "[REDACTED_API_KEY]"),
    ("bearer_token", re.compile(r"Bearer\s+[A-Za-z0-9._-]{8,}", re.I), "Bearer [REDACTED_TOKEN]"),
    ("email", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[REDACTED_EMAIL]"),
)


@dataclass(frozen=True)
class ScrubResult:
    """Audit output of Collector-style transform + redaction scrubbing."""

    scrubbed_attributes: dict[str, Any]
    deleted_keys: tuple[str, ...]
    masked_keys: tuple[str, ...]
    dropped_unallowed_keys: tuple[str, ...]


class CollectorTelemetryScrubber:
    """Simulates OTel Collector transform (OTTL) + redaction (fail-closed) processors."""

    def __init__(
        self,
        delete_keys: frozenset[str] = _DEFAULT_DELETE_KEYS,
        allowed_keys: frozenset[str] = _DEFAULT_ALLOWED_KEYS,
    ) -> None:
        self.delete_keys = delete_keys
        self.allowed_keys = allowed_keys

    def scrub(self, attributes: Mapping[str, Any]) -> ScrubResult:
        deleted: list[str] = []
        masked: list[str] = []
        dropped: list[str] = []
        after_transform: dict[str, Any] = {}

        # Stage 1: transform processor (OTTL delete_key + replace_pattern, error_mode: ignore)
        for key, value in attributes.items():
            if key in self.delete_keys:
                deleted.append(key)
                continue
            if isinstance(value, str):
                new_val = value
                for _, pattern, replacement in _SCRUB_PATTERNS:
                    new_val = pattern.sub(replacement, new_val)
                if new_val != value:
                    masked.append(key)
                after_transform[key] = new_val
            else:
                # error_mode: ignore — non-string attributes pass through safely
                after_transform[key] = value

        # Stage 2: redaction processor (allowed_keys fail-closed + blocked_values check)
        final_attrs: dict[str, Any] = {}
        for key, value in after_transform.items():
            if key not in self.allowed_keys:
                dropped.append(key)
                continue
            if isinstance(value, (str, list, tuple, dict)):
                final_attrs[key] = self._scrub_value(key, value, masked)
            else:
                final_attrs[key] = value

        return ScrubResult(
            scrubbed_attributes=final_attrs,
            deleted_keys=tuple(sorted(deleted)),
            masked_keys=tuple(sorted(masked)),
            dropped_unallowed_keys=tuple(sorted(dropped)),
        )

    def _scrub_value(self, key: str, value: Any, masked: list[str]) -> Any:
        if isinstance(value, str):
            checked = value
            for _, pattern, replacement in _SCRUB_PATTERNS:
                checked = pattern.sub(replacement, checked)
            if checked != value and key not in masked:
                masked.append(key)
            return checked
        if isinstance(value, list):
            return [self._scrub_value(key, item, masked) for item in value]
        if isinstance(value, tuple):
            return tuple(self._scrub_value(key, item, masked) for item in value)
        if isinstance(value, dict):
            return {k: self._scrub_value(key, v, masked) for k, v in value.items()}
        return value


# ---------------------------------------------------------------------------
# 3. Anthropic Error & Rate-Limit Classifier (429 spend-cap vs quota vs 529/SSE)
# ---------------------------------------------------------------------------


class FailureKind(StrEnum):
    """Canonical Anthropic / LLM failure categories for SRE runbooks."""

    QUOTA_RATE_LIMIT = "429_quota_rate_limit"
    SPEND_CAP_EXHAUSTED = "429_spend_cap_exhausted"
    MID_STREAM_SSE_OVERLOAD = "mid_stream_sse_529_overloaded"
    HTTP_529_OVERLOAD = "529_overloaded"
    CLIENT_VALIDATION_400 = "400_invalid_request"
    TRANSIENT_5XX = "5xx_transient"


class RecoveryAction(StrEnum):
    """Deterministic recovery action mapped from FailureKind."""

    RETRY_WITH_RETRY_AFTER = "retry_with_retry_after"
    FAIL_FAST_PAGE_OPS = "fail_fast_page_ops"
    RETRY_WITH_FULL_JITTER_OR_FALLBACK = "retry_with_full_jitter_or_fallback"
    FAIL_FAST_FIX_PAYLOAD = "fail_fast_fix_payload"


@dataclass(frozen=True)
class ErrorClassification:
    """Structured error classification with request-id correlation."""

    kind: FailureKind
    retryable: bool
    action: RecoveryAction
    retry_after_seconds: float | None
    request_id: str
    error_type: str
    page_ops: bool
    rationale: str


def _extract_request_id(headers: Mapping[str, str] | None) -> str:
    if not headers:
        return "req_missing"
    for k, v in headers.items():
        if k.lower() in {"request-id", "x-request-id"} and str(v).strip():
            return str(v).strip()
    return "req_missing"


def _extract_retry_after(headers: Mapping[str, str] | None) -> float | None:
    if not headers:
        return None
    for k, v in headers.items():
        if k.lower() == "retry-after":
            try:
                parsed = float(str(v).strip())
                return parsed if parsed >= 0 else None
            except ValueError:
                return None
    return None


def classify_api_failure(
    *,
    http_status: int,
    error_type: str,
    headers: Mapping[str, str] | None = None,
    mid_stream_sse: bool = False,
    sse_event_type: str | None = None,
) -> ErrorClassification:
    """Classify 429 spend-cap vs. 429 quota vs. 529/mid-stream SSE overload."""
    req_id = _extract_request_id(headers)
    retry_after = _extract_retry_after(headers)
    norm_type = error_type.strip().lower()

    if http_status == 200 and mid_stream_sse and (
        norm_type == "overloaded_error" or (sse_event_type or "").lower() == "error"
    ):
        return ErrorClassification(
            kind=FailureKind.MID_STREAM_SSE_OVERLOAD,
            retryable=True,
            action=RecoveryAction.RETRY_WITH_FULL_JITTER_OR_FALLBACK,
            retry_after_seconds=retry_after,
            request_id=req_id,
            error_type=error_type,
            page_ops=False,
            rationale=(
                "Mid-stream SSE error arrived after HTTP 200 OK; discard partial "
                "stream, log request-id, and retry with full jitter or fallback model."
            ),
        )

    if http_status == 429:
        if norm_type == "enforced_spend_limit_reached" or (
            norm_type != "rate_limit_error" and retry_after is None
        ):
            return ErrorClassification(
                kind=FailureKind.SPEND_CAP_EXHAUSTED,
                retryable=False,
                action=RecoveryAction.FAIL_FAST_PAGE_OPS,
                retry_after_seconds=None,
                request_id=req_id,
                error_type=error_type,
                page_ops=True,
                rationale=(
                    "429 enforced_spend_limit_reached (no retry-after): organization "
                    "spend cap hit. Do NOT retry; fail fast and page ops."
                ),
            )
        return ErrorClassification(
            kind=FailureKind.QUOTA_RATE_LIMIT,
            retryable=True,
            action=RecoveryAction.RETRY_WITH_RETRY_AFTER,
            retry_after_seconds=retry_after,
            request_id=req_id,
            error_type=error_type,
            page_ops=False,
            rationale=(
                f"429 rate_limit_error with retry-after={retry_after}s; honor "
                "retry-after + jitter within fleet retry budget."
            ),
        )

    if http_status == 529:
        return ErrorClassification(
            kind=FailureKind.HTTP_529_OVERLOAD,
            retryable=True,
            action=RecoveryAction.RETRY_WITH_FULL_JITTER_OR_FALLBACK,
            retry_after_seconds=retry_after,
            request_id=req_id,
            error_type=error_type,
            page_ops=False,
            rationale="529 overloaded_error; retry with full-jitter backoff or route to fallback.",
        )

    if http_status in {400, 401, 403, 404, 422}:
        return ErrorClassification(
            kind=FailureKind.CLIENT_VALIDATION_400,
            retryable=False,
            action=RecoveryAction.FAIL_FAST_FIX_PAYLOAD,
            retry_after_seconds=None,
            request_id=req_id,
            error_type=error_type,
            page_ops=False,
            rationale=f"HTTP {http_status} client/schema error; non-retryable.",
        )

    return ErrorClassification(
        kind=FailureKind.TRANSIENT_5XX,
        retryable=True,
        action=RecoveryAction.RETRY_WITH_FULL_JITTER_OR_FALLBACK,
        retry_after_seconds=retry_after,
        request_id=req_id,
        error_type=error_type,
        page_ops=False,
        rationale=f"HTTP {http_status} transient server error; retry with full jitter.",
    )


# ---------------------------------------------------------------------------
# 4. Google SRE Multi-Window Burn-Rate SLO Evaluator (14.4x & 6x)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class SLOBurnWindow:
    """Multi-window burn-rate alerting rule (Google SRE Workbook)."""

    name: str
    long_window_key: str
    short_window_key: str
    burn_rate_threshold: float
    budget_consumed_pct: float
    severity: str


DEFAULT_BURN_WINDOWS: tuple[SLOBurnWindow, ...] = (
    SLOBurnWindow(
        name="fast_burn_14_4x_1h_5m",
        long_window_key="1h",
        short_window_key="5m",
        burn_rate_threshold=14.4,
        budget_consumed_pct=2.0,
        severity="PAGE",
    ),
    SLOBurnWindow(
        name="slow_burn_6x_6h_30m",
        long_window_key="6h",
        short_window_key="30m",
        burn_rate_threshold=6.0,
        budget_consumed_pct=5.0,
        severity="PAGE",
    ),
)


@dataclass(frozen=True)
class BurnRateEvaluation:
    """Outcome of evaluating multi-window burn-rate SLO rules."""

    slo_target: float
    error_budget: float
    window_burn_rates: dict[str, float]
    triggered_alerts: tuple[str, ...]
    highest_severity: str
    page_required: bool


class MultiWindowBurnRateEvaluator:
    """Evaluates Google SRE 14.4x (1h/5m) and 6x (6h/30m) burn-rate rules."""

    def __init__(
        self,
        rules: tuple[SLOBurnWindow, ...] = DEFAULT_BURN_WINDOWS,
    ) -> None:
        self.rules = rules

    def evaluate(
        self,
        *,
        slo_target: float,
        window_counts: Mapping[str, tuple[int, int]],
    ) -> BurnRateEvaluation:
        """Evaluate burn rates where window_counts[key] = (errors, total_requests)."""
        if not (0.0 < slo_target < 1.0):
            raise ValueError("slo_target must be strictly between 0.0 and 1.0")
        error_budget = 1.0 - slo_target

        burn_rates: dict[str, float] = {}
        for key, (errors, total) in window_counts.items():
            if total <= 0:
                burn_rates[key] = 0.0
            else:
                error_rate = errors / total
                burn_rates[key] = round(error_rate / error_budget, 4)

        triggered: list[str] = []
        highest_severity = "OK"
        for rule in self.rules:
            long_rate = burn_rates.get(rule.long_window_key, 0.0)
            short_rate = burn_rates.get(rule.short_window_key, 0.0)
            # Both long AND short windows must breach threshold to avoid stale-tail paging.
            if long_rate >= rule.burn_rate_threshold and short_rate >= rule.burn_rate_threshold:
                triggered.append(rule.name)
                if rule.severity == "PAGE":
                    highest_severity = "PAGE"
                elif highest_severity == "OK":
                    highest_severity = rule.severity

        return BurnRateEvaluation(
            slo_target=slo_target,
            error_budget=round(error_budget, 8),
            window_burn_rates=burn_rates,
            triggered_alerts=tuple(triggered),
            highest_severity=highest_severity,
            page_required=highest_severity == "PAGE",
        )


# ---------------------------------------------------------------------------
# 5. Fleet-Wide RetryBudgetManager + Full-Jitter Backoff Simulator
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class RetryBudgetConfig:
    """Configuration combining per-call limits with a fleet-wide retry ratio cap."""

    max_retry_ratio: float = 0.10
    min_concurrency_allowance: int = 2
    window_size: int = 100
    max_attempts: int = 3
    base_delay_seconds: float = 0.5
    max_delay_seconds: float = 8.0


@dataclass(frozen=True)
class RetryDecision:
    """Decision returned before executing a retry attempt."""

    allowed: bool
    attempt: int
    backoff_seconds: float
    current_retry_ratio: float
    reason: str


def full_jitter_backoff(
    attempt: int,
    *,
    base_delay_seconds: float = 0.5,
    max_delay_seconds: float = 8.0,
    rng: random.Random | None = None,
) -> float:
    """AWS Builders' Library Full Jitter (matches tenacity wait_random_exponential)."""
    generator = rng if rng is not None else random.Random(42)
    exp_cap = min(max_delay_seconds, base_delay_seconds * (2 ** max(0, attempt - 1)))
    return round(generator.uniform(0.0, exp_cap), 4)


class RetryBudgetManager:
    """Enforces a fleet-wide retry ratio cap so retries cannot cause cascading storms.

    tenacity provides per-call stop_after_attempt / wait_random_exponential, but has
    no built-in global ratio-based retry budget. This manager fills that gap.
    """

    def __init__(
        self,
        config: RetryBudgetConfig | None = None,
        rng: random.Random | None = None,
    ) -> None:
        self.config = config or RetryBudgetConfig()
        self._rng = rng or random.Random(42)
        # Stores True for retry requests, False for primary requests
        self._history: deque[bool] = deque(maxlen=self.config.window_size)

    def record_primary_request(self) -> None:
        """Record an initial (non-retry) request into the sliding window."""
        self._history.append(False)

    @property
    def current_retry_ratio(self) -> float:
        if not self._history:
            return 0.0
        retries = sum(1 for is_retry in self._history if is_retry)
        return round(retries / len(self._history), 4)

    def request_retry(
        self,
        *,
        attempt: int,
        classification: ErrorClassification,
    ) -> RetryDecision:
        """Decide whether a retry is allowed under error semantics, attempt cap, and budget."""
        ratio = self.current_retry_ratio
        if not classification.retryable:
            return RetryDecision(
                allowed=False,
                attempt=attempt,
                backoff_seconds=0.0,
                current_retry_ratio=ratio,
                reason=f"Non-retryable failure: {classification.kind.value}",
            )

        if attempt > self.config.max_attempts:
            return RetryDecision(
                allowed=False,
                attempt=attempt,
                backoff_seconds=0.0,
                current_retry_ratio=ratio,
                reason=f"Exceeded per-call max_attempts={self.config.max_attempts}",
            )

        retries_in_window = sum(1 for is_retry in self._history if is_retry)
        primaries_in_window = len(self._history) - retries_in_window
        allowed_retries = max(
            self.config.min_concurrency_allowance,
            int(primaries_in_window * self.config.max_retry_ratio),
        )
        if retries_in_window >= allowed_retries:
            return RetryDecision(
                allowed=False,
                attempt=attempt,
                backoff_seconds=0.0,
                current_retry_ratio=ratio,
                reason=(
                    f"Fleet retry budget exhausted ({retries_in_window}/{allowed_retries} "
                    f"retries in window; ratio={ratio:.2%})."
                ),
            )

        self._history.append(True)
        jitter = full_jitter_backoff(
            attempt,
            base_delay_seconds=self.config.base_delay_seconds,
            max_delay_seconds=self.config.max_delay_seconds,
            rng=self._rng,
        )
        delay = (
            max(classification.retry_after_seconds, jitter)
            if classification.retry_after_seconds is not None
            else jitter
        )
        return RetryDecision(
            allowed=True,
            attempt=attempt,
            backoff_seconds=round(delay, 4),
            current_retry_ratio=self.current_retry_ratio,
            reason="Retry approved within per-call and fleet-wide retry budget.",
        )


# ---------------------------------------------------------------------------
# 6. End-to-End P5 Observability & Incident Drill
# ---------------------------------------------------------------------------


def run_p5_incident_drill() -> dict[str, Any]:
    """Run deterministic P5 Insurance Claims AI observability & resilience drill."""
    span_builder = GenAISpanBuilder()
    span = span_builder.build_span(
        trace_id="4bf92f3577b34da6a3ce929d0e0e4736",
        span_id="00f067aa0ba902b7",
        operation=GenAIOperation.CHAT,
        provider=GenAIProvider.ANTHROPIC,
        model="claude-sonnet-4-6",
        uncached_input_tokens=420,
        cache_read_input_tokens=1800,
        multimodal_input_tokens=280,
        output_tokens=195,
        duration_seconds=1.24,
        request_id="req_019a7f3c",
        response_id="msg_01XyZ",
        claim_id="CLM-90412",
        prompt_text="Claimant John Doe SSN 123-45-6789",
    )

    conflict = detect_duplicate_span_conflict(
        anthropic_sdk_version="2.14.0",
        global_tracer_provider_registered=True,
        genai_anthropic_instrumentor_enabled=True,
    )

    scrubber = CollectorTelemetryScrubber()
    scrub_result = scrubber.scrub(
        {
            **span.attributes,
            "gen_ai.prompt": "SSN 123-45-6789",
            "claim.notes": "Contact john.doe@example.com; key sk-ant-secret123456",
            "custom.debug_blob": "drop-me",
        }
    )

    spend_cap_err = classify_api_failure(
        http_status=429,
        error_type="enforced_spend_limit_reached",
        headers={"request-id": "req_spend_01"},
    )
    sse_529_err = classify_api_failure(
        http_status=200,
        error_type="overloaded_error",
        headers={"request-id": "req_sse_529"},
        mid_stream_sse=True,
        sse_event_type="error",
    )

    burn_eval = MultiWindowBurnRateEvaluator().evaluate(
        slo_target=0.999,
        window_counts={
            "1h": (160, 10000),   # 1.6% error -> 16.0x burn rate (>= 14.4x)
            "5m": (18, 1000),     # 1.8% error -> 18.0x burn rate (>= 14.4x)
            "6h": (120, 60000),   # 0.2% error -> 2.0x burn rate
            "30m": (20, 5000),    # 0.4% error -> 4.0x burn rate
        },
    )

    budget = RetryBudgetManager(rng=random.Random(7))
    for _ in range(20):
        budget.record_primary_request()
    retry_spend = budget.request_retry(attempt=1, classification=spend_cap_err)
    retry_sse = budget.request_retry(attempt=1, classification=sse_529_err)

    return {
        "optional_sdks": optional_sdk_status(),
        "span_capture_mode": span.capture_mode.value,
        "span_input_tokens": span.attributes["gen_ai.usage.input_tokens"],
        "duplicate_span_conflict": conflict.duplicate_spans_detected,
        "scrub_deleted_keys": scrub_result.deleted_keys,
        "scrub_dropped_keys": scrub_result.dropped_unallowed_keys,
        "spend_cap_retryable": spend_cap_err.retryable,
        "sse_529_action": sse_529_err.action.value,
        "burn_rate_alerts": burn_eval.triggered_alerts,
        "retry_spend_allowed": retry_spend.allowed,
        "retry_sse_allowed": retry_sse.allowed,
        "retry_sse_backoff_seconds": retry_sse.backoff_seconds,
    }


if __name__ == "__main__":
    print(json.dumps(run_p5_incident_drill(), indent=2))
