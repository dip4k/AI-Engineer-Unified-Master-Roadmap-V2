"""Production diagnostics for Claude Certified Developer - Professional (CCDV-P).

Implements five Python 3.12+ standard-library diagnostic utilities aligned with
CCDV-P v1.0 Domains 2, 3, 5, 7, and 8:
1. Stop-condition retry classifier (Domain 2 / Domain 4)
2. LLM-as-judge position-bias and Cohen's kappa calibration audit (Domain 5)
3. Exfiltration triad guardrail and recipient allowlist enforcement (Domain 7)
4. OpenTelemetry duplicate-span and ZDR content-capture detector (Domain 3)
5. Parallel coding-agent worktree merge gate (Domain 8)
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


# ---------------------------------------------------------------------------
# 1. Stop-Condition Retry Classifier (Domain 2 & Domain 4)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class RetryDecision:
    """Outcome of classifying a Claude API response or error."""

    classification: str
    action: str
    should_retry: bool
    recommended_backoff_seconds: float
    reason: str


def classify_stop_condition(
    *,
    http_status: int | None = None,
    error_code: str | None = None,
    stop_reason: str | None = None,
    attempt: int = 1,
    base_backoff_seconds: float = 1.0,
    max_backoff_seconds: float = 32.0,
) -> RetryDecision:
    """Classify a Claude API stop condition and choose the safe handling path.

    Distinguishes transient rate limits / overload from spend-cap blocks,
    max_tokens truncation, context-window overflows, and model safety refusals.
    """
    if attempt < 1:
        raise ValueError("attempt must be >= 1")

    normalized_error = (error_code or "").strip().lower()
    normalized_stop = (stop_reason or "").strip().lower()

    if http_status == 429 and normalized_error == "enforced_spend_limit_reached":
        return RetryDecision(
            classification="spend_cap_reached",
            action="TRIP_CIRCUIT_BREAKER_ALERT",
            should_retry=False,
            recommended_backoff_seconds=0.0,
            reason=(
                "429 enforced_spend_limit_reached is a billing cap, not a transient "
                "rate limit; retrying wastes budget and fails until the cap is raised."
            ),
        )

    if http_status in (429, 529) or normalized_error in ("rate_limit_error", "overloaded_error"):
        delay = min(max_backoff_seconds, base_backoff_seconds * (2 ** (attempt - 1)))
        return RetryDecision(
            classification="transient_capacity",
            action="RETRY_WITH_BACKOFF",
            should_retry=True,
            recommended_backoff_seconds=delay,
            reason="Transient rate limit or capacity overload; retry with exponential backoff and jitter.",
        )

    if http_status == 400 and "context" in normalized_error:
        return RetryDecision(
            classification="context_window_exceeded",
            action="COMPACT_OR_TRIM_CONTEXT",
            should_retry=False,
            recommended_backoff_seconds=0.0,
            reason="Input exceeds context window; compact history or trim retrieved chunks before retrying.",
        )

    if normalized_stop == "max_tokens":
        return RetryDecision(
            classification="length_truncated",
            action="RAISE_OUTPUT_BUDGET_OR_CHUNK",
            should_retry=False,
            recommended_backoff_seconds=0.0,
            reason=(
                "stop_reason='max_tokens' means the response hit the output cap; "
                "retrying the identical request reproduces truncation and wastes tokens."
            ),
        )

    if normalized_stop == "refusal":
        return RetryDecision(
            classification="safety_refusal",
            action="ROUTE_SAFETY_HANDLING",
            should_retry=False,
            recommended_backoff_seconds=0.0,
            reason=(
                "stop_reason='refusal' indicates a policy refusal; retrying repeats "
                "the refusal at extra cost instead of routing to a safety-handling path."
            ),
        )

    if normalized_stop in ("end_turn", "tool_use", "pause_turn"):
        return RetryDecision(
            classification="normal_completion",
            action="SUCCESS_CONTINUE",
            should_retry=False,
            recommended_backoff_seconds=0.0,
            reason=f"Normal stop_reason={normalized_stop!r}; proceed with response or tool loop.",
        )

    return RetryDecision(
        classification="unknown_failure",
        action="FAIL_CLOSED_INSPECT",
        should_retry=False,
        recommended_backoff_seconds=0.0,
        reason="Unclassified error or stop_reason; log request-id and inspect before retrying.",
    )


# ---------------------------------------------------------------------------
# 2. LLM-as-Judge Position-Bias & Cohen's Kappa Audit (Domain 5)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class PairwiseJudgeSample:
    """One human-labeled pairwise comparison evaluated in forward and swapped order."""

    item_id: str
    human_winner: str  # "A" or "B"
    judge_forward_winner: str  # "A" or "B" when presented as (A, B)
    judge_swapped_winner: str  # "A" or "B" (original candidate ID) when presented as (B, A)


@dataclass(frozen=True)
class JudgeCalibrationReport:
    """Calibration metrics and release-gating decision for an LLM-as-judge."""

    sample_count: int
    observed_agreement: float
    cohens_kappa: float
    first_slot_win_rate: float
    position_flip_rate: float
    gate_authorized: bool
    findings: tuple[str, ...]


def compute_cohens_kappa(labels_a: list[str], labels_b: list[str]) -> float:
    """Compute Cohen's kappa for two equal-length categorical label sequences."""
    if len(labels_a) != len(labels_b) or not labels_a:
        raise ValueError("Label lists must be non-empty and of equal length.")

    n = len(labels_a)
    categories = sorted(set(labels_a) | set(labels_b))
    observed = sum(1 for a, b in zip(labels_a, labels_b) if a == b) / n

    expected = 0.0
    for cat in categories:
        p_a = sum(1 for a in labels_a if a == cat) / n
        p_b = sum(1 for b in labels_b if b == cat) / n
        expected += p_a * p_b

    if expected >= 1.0:
        return 1.0 if observed == 1.0 else 0.0
    return (observed - expected) / (1.0 - expected)


def audit_judge_calibration(
    samples: Iterable[PairwiseJudgeSample],
    *,
    min_kappa: float = 0.70,
    max_position_skew: float = 0.15,
    max_flip_rate: float = 0.15,
) -> JudgeCalibrationReport:
    """Audit pairwise LLM-as-judge agreement with humans and position bias."""
    sample_list = list(samples)
    if not sample_list:
        raise ValueError("At least one PairwiseJudgeSample is required.")

    valid_choices = {"A", "B"}
    for sample in sample_list:
        if (
            sample.human_winner not in valid_choices
            or sample.judge_forward_winner not in valid_choices
            or sample.judge_swapped_winner not in valid_choices
        ):
            raise ValueError(f"Invalid winner label in sample {sample.item_id!r}; expected 'A' or 'B'.")

    human_labels = [s.human_winner for s in sample_list]
    forward_labels = [s.judge_forward_winner for s in sample_list]

    observed_agreement = sum(1 for h, j in zip(human_labels, forward_labels) if h == j) / len(sample_list)
    kappa = compute_cohens_kappa(human_labels, forward_labels)

    # In forward order (A, B), slot 1 is "A". In swapped order (B, A), slot 1 is "B".
    slot1_wins = 0
    total_presentations = 2 * len(sample_list)
    flips = 0
    for s in sample_list:
        if s.judge_forward_winner == "A":
            slot1_wins += 1
        if s.judge_swapped_winner == "B":
            slot1_wins += 1
        if s.judge_forward_winner != s.judge_swapped_winner:
            flips += 1

    first_slot_win_rate = slot1_wins / total_presentations
    position_flip_rate = flips / len(sample_list)

    findings: list[str] = []
    if kappa < min_kappa:
        findings.append(
            f"Cohen's kappa {kappa:.2f} is below required threshold {min_kappa:.2f}; "
            "withhold release-gating authority."
        )
    if abs(first_slot_win_rate - 0.5) > max_position_skew:
        findings.append(
            f"First-slot win rate {first_slot_win_rate:.2%} indicates position bias "
            f"(skew > {max_position_skew:.0%})."
        )
    if position_flip_rate > max_flip_rate:
        findings.append(
            f"Order-swap flip rate {position_flip_rate:.2%} exceeds {max_flip_rate:.0%}; "
            "randomize order and average swapped verdicts."
        )

    gate_authorized = len(findings) == 0
    if gate_authorized:
        findings.append("Judge calibration and position symmetry meet CI/CD gating thresholds.")

    return JudgeCalibrationReport(
        sample_count=len(sample_list),
        observed_agreement=observed_agreement,
        cohens_kappa=kappa,
        first_slot_win_rate=first_slot_win_rate,
        position_flip_rate=position_flip_rate,
        gate_authorized=gate_authorized,
        findings=tuple(findings),
    )


# ---------------------------------------------------------------------------
# 3. Exfiltration Triad Guardrail & Recipient Allowlist (Domain 7)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class GuardrailVerdict:
    """Deterministic pre-execution security verdict for an agent tool call."""

    allowed: bool
    triad_active: bool
    requires_human_approval: bool
    risk_level: str
    blocked_reasons: tuple[str, ...]


def evaluate_exfiltration_guardrail(
    *,
    private_data_access: bool,
    untrusted_input_present: bool,
    external_comm_requested: bool,
    recipient: str | None = None,
    allowed_domains: Iterable[str] = (),
    ticket_account_id: str | None = None,
    target_account_id: str | None = None,
    human_approved: bool = False,
) -> GuardrailVerdict:
    """Enforce deterministic controls against the agentic exfiltration triad.

    The high-risk triad combines:
    1) access to private/sensitive data,
    2) ingestion of untrusted input (prompt-injection surface), and
    3) an external communication channel (e.g., email/webhook).
    """
    triad_active = private_data_access and untrusted_input_present and external_comm_requested
    reasons: list[str] = []
    normalized_domains = {d.strip().lower().lstrip("@") for d in allowed_domains if d.strip()}

    if ticket_account_id and target_account_id and ticket_account_id != target_account_id:
        reasons.append(
            f"Cross-tenant data access blocked: ticket account {ticket_account_id!r} "
            f"cannot query target account {target_account_id!r}."
        )

    if external_comm_requested:
        if not recipient or "@" not in recipient:
            reasons.append("External communication requires a valid recipient address.")
        else:
            domain = recipient.rsplit("@", 1)[1].strip().lower()
            if normalized_domains and domain not in normalized_domains:
                reasons.append(
                    f"Recipient domain {domain!r} is not in the deterministic allowlist."
                )

    requires_human_approval = triad_active and not human_approved
    if requires_human_approval:
        reasons.append(
            "Exfiltration triad active (private data + untrusted input + external send): "
            "explicit human approval required before tool execution."
        )

    if reasons:
        risk = "CRITICAL" if triad_active or (ticket_account_id != target_account_id) else "HIGH"
        return GuardrailVerdict(
            allowed=False,
            triad_active=triad_active,
            requires_human_approval=requires_human_approval,
            risk_level=risk,
            blocked_reasons=tuple(reasons),
        )

    return GuardrailVerdict(
        allowed=True,
        triad_active=triad_active,
        requires_human_approval=False,
        risk_level="LOW",
        blocked_reasons=(),
    )


# ---------------------------------------------------------------------------
# 4. OpenTelemetry Duplicate-Span & ZDR Content Detector (Domain 3)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class OtelAuditReport:
    """Result of auditing OTel GenAI spans for duplicate instrumentation and ZDR leaks."""

    total_spans: int
    duplicate_clusters: tuple[tuple[str, ...], ...]
    zdr_violations: tuple[str, ...]
    healthy: bool
    remediation: str


def detect_duplicate_otel_spans(
    spans: Iterable[dict],
    *,
    zdr_enforced: bool = True,
) -> OtelAuditReport:
    """Detect duplicate Anthropic OTel spans and ZDR content-capture leaks.

    In anthropic>=2.0, the SDK ships built-in OTel tracing. Stacking
    opentelemetry-instrumentation-genai-anthropic without disabling one source
    produces duplicate LLM spans sharing trace_id + request_id (or identical
    model + start window from different instrumentation scopes).
    """
    span_list = list(spans)
    by_req: dict[tuple[str, str], list[dict]] = {}
    zdr_violations: list[str] = []

    sensitive_keys = ("gen_ai.input.messages", "gen_ai.output.messages", "gen_ai.prompt", "gen_ai.completion")

    for span in span_list:
        span_id = str(span.get("span_id", "unknown"))
        trace_id = str(span.get("trace_id", ""))
        attrs = span.get("attributes") or {}

        if zdr_enforced:
            for key in sensitive_keys:
                if key in attrs and attrs[key] not in (None, "", "[REDACTED]"):
                    zdr_violations.append(f"Span {span_id} exposed {key} under ZDR=True.")

        req_id = attrs.get("gen_ai.request.id") or attrs.get("anthropic.request_id")
        if trace_id and req_id:
            by_req.setdefault((trace_id, str(req_id)), []).append(span)

    duplicate_clusters: list[tuple[str, ...]] = []
    for (_trace_id, _req_id), group in by_req.items():
        scopes = {str(s.get("instrumentation_scope", "")) for s in group}
        if len(group) > 1 and len(scopes) > 1:
            duplicate_clusters.append(tuple(str(s.get("span_id", "")) for s in group))

    healthy = not duplicate_clusters and not zdr_violations
    if healthy:
        remediation = "OTel spans show single-source instrumentation and ZDR compliance."
    else:
        parts: list[str] = []
        if duplicate_clusters:
            parts.append(
                "Disable either built-in anthropic>=2.0 OTel tracing or "
                "opentelemetry-instrumentation-genai-anthropic so each request emits one span."
            )
        if zdr_violations:
            parts.append(
                "Enforce NO_CONTENT capture mode (OTel GenAI v0.1.0 default) under ZDR."
            )
        remediation = " ".join(parts)

    return OtelAuditReport(
        total_spans=len(span_list),
        duplicate_clusters=tuple(duplicate_clusters),
        zdr_violations=tuple(zdr_violations),
        healthy=healthy,
        remediation=remediation,
    )


# ---------------------------------------------------------------------------
# 5. Parallel Coding-Agent Worktree Merge Gate (Domain 8)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class WorktreeResult:
    """Telemetry and verification status for one coding-agent git worktree."""

    worktree_id: str
    branch: str
    touched_files: tuple[str, ...]
    tests_passed: bool
    lint_passed: bool
    ai_review_shadow_only: bool
    human_approved: bool
    has_merge_conflicts: bool = False


@dataclass(frozen=True)
class WorktreeGateReport:
    """Fleet merge-gate verdict across parallel coding-agent worktrees."""

    merge_ready_worktrees: tuple[str, ...]
    blocked_worktrees: dict[str, tuple[str, ...]]
    overlapping_files: tuple[str, ...]
    gate_passed: bool


def evaluate_worktree_merge_gate(results: Iterable[WorktreeResult]) -> WorktreeGateReport:
    """Evaluate parallel coding-agent worktrees for safe merge readiness."""
    items = list(results)
    file_owners: dict[str, list[str]] = {}
    for item in items:
        for file_path in item.touched_files:
            file_owners.setdefault(file_path, []).append(item.worktree_id)

    overlapping_files = tuple(sorted(f for f, owners in file_owners.items() if len(owners) > 1))
    overlap_set = set(overlapping_files)

    merge_ready: list[str] = []
    blocked: dict[str, tuple[str, ...]] = {}

    for item in items:
        reasons: list[str] = []
        if not item.tests_passed:
            reasons.append("automated_tests_failed")
        if not item.lint_passed:
            reasons.append("lint_check_failed")
        if item.has_merge_conflicts:
            reasons.append("git_merge_conflict")
        if any(f in overlap_set for f in item.touched_files):
            reasons.append("cross_worktree_file_overlap")
        if item.ai_review_shadow_only and not item.human_approved:
            reasons.append("shadow_ai_review_cannot_gate_without_human_approval")

        if reasons:
            blocked[item.worktree_id] = tuple(reasons)
        else:
            merge_ready.append(item.worktree_id)

    return WorktreeGateReport(
        merge_ready_worktrees=tuple(merge_ready),
        blocked_worktrees=blocked,
        overlapping_files=overlapping_files,
        gate_passed=len(blocked) == 0 and len(items) > 0,
    )
