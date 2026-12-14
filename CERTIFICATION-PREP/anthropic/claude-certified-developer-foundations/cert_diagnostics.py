"""Diagnostic and validation utilities for Claude Certified Developer - Foundations (CCDV-F).

Pure Python 3.12+ standard library implementations of core Foundations exam mechanics:
1. Streaming Messages API event parser (`message_delta` stop_reason + `message_stop` terminal event).
2. Layered prompt-cache breakpoint validator (`Tools -> System -> Messages` + model token floors).
3. Capability mechanism selector (`built_in_tool` vs `custom_tool` vs `skill` vs `mcp_server`).
4. Adaptive thinking, effort, and prefill compatibility guard for Claude 4.6+ / 5.x models.
5. Weighted CCDV-F mock exam scorer (`100-1,000` scaled score, `720` passing cut score).
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date
from typing import Any


CACHE_TOKEN_FLOORS: dict[str, int] = {
    "claude-fable-5-2": 512,
    "claude-opus-5-5": 512,
    "claude-sonnet-5-5": 512,
    "claude-haiku-5-5": 512,
    "claude-sonnet-4-6": 1024,
    "claude-sonnet-4-8": 1024,
    "claude-sonnet-5": 1024,
    "claude-opus-4-7": 2048,
    "claude-opus-4-5": 4096,
    "claude-opus-4-6": 4096,
    "claude-haiku-4-5": 4096,
}

RETIRED_MODELS: dict[str, str] = {
    "claude-sonnet-4-5-20250929": "2026-11-30",
    "claude-sonnet-4-5": "2026-11-30",
}

VALID_EFFORT_LEVELS = frozenset({"low", "medium", "high", "xhigh", "max"})


@dataclass(frozen=True)
class StreamResult:
    """Result of parsing an Anthropic Messages API SSE event sequence."""

    text: str
    stop_reason: str | None
    is_complete: bool
    is_truncated: bool
    error_type: str | None = None
    block_count: int = 0


def parse_sse_stream(events: list[dict[str, Any]]) -> StreamResult:
    """Parse Messages API streaming events without stopping prematurely on content_block_stop.

    Treats `message_stop` as the terminal event and reads `stop_reason` from `message_delta`.
    """
    text_parts: list[str] = []
    stop_reason: str | None = None
    saw_message_stop = False
    error_type: str | None = None
    block_count = 0

    for event in events:
        event_type = event.get("type")
        if event_type == "content_block_start":
            block_count += 1
        elif event_type == "content_block_delta":
            delta = event.get("delta", {})
            if delta.get("type") == "text_delta":
                text_parts.append(str(delta.get("text", "")))
        elif event_type == "message_delta":
            delta = event.get("delta", {})
            if "stop_reason" in delta:
                stop_reason = delta["stop_reason"]
        elif event_type == "message_stop":
            saw_message_stop = True
        elif event_type == "error":
            err = event.get("error", {})
            error_type = str(err.get("type", "unknown_error"))

    is_complete = saw_message_stop and error_type is None
    is_truncated = stop_reason == "max_tokens"
    return StreamResult(
        text="".join(text_parts),
        stop_reason=stop_reason,
        is_complete=is_complete,
        is_truncated=is_truncated,
        error_type=error_type,
        block_count=block_count,
    )


@dataclass(frozen=True)
class CacheBlock:
    """Represents a logical prompt segment with optional cache_control breakpoint."""

    section: str  # "tools", "system", or "messages"
    name: str
    token_count: int
    change_cadence: str  # "static", "periodic", or "per_request"
    has_breakpoint: bool = False


@dataclass(frozen=True)
class CacheValidationResult:
    """Validation outcome for layered prompt-caching configuration."""

    valid: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    effective_cached_tokens: int = 0


_SECTION_ORDER = {"tools": 0, "system": 1, "messages": 2}


def validate_cache_breakpoints(
    blocks: list[CacheBlock], model: str
) -> CacheValidationResult:
    """Validate prefix ordering, change-cadence placement, and model token floors."""
    errors: list[str] = []
    warnings: list[str] = []

    if model not in CACHE_TOKEN_FLOORS:
        errors.append(f"Unknown model for cache floor lookup: {model}")
        return CacheValidationResult(valid=False, errors=errors)

    floor = CACHE_TOKEN_FLOORS[model]
    last_section_rank = -1
    cumulative_tokens = 0
    effective_cached_tokens = 0
    breakpoint_count = 0

    for block in blocks:
        rank = _SECTION_ORDER.get(block.section, -1)
        if rank == -1:
            errors.append(f"Invalid section '{block.section}' on block '{block.name}'.")
            continue
        if rank < last_section_rank:
            errors.append(
                f"Section order violation: '{block.section}' appears after a later section "
                "(must follow Tools -> System -> Messages)."
            )
        last_section_rank = rank
        cumulative_tokens += block.token_count

        if block.has_breakpoint:
            breakpoint_count += 1
            if block.change_cadence == "per_request":
                warnings.append(
                    f"Breakpoint on per-request block '{block.name}' produces near-zero cache reads."
                )
            elif cumulative_tokens < floor:
                warnings.append(
                    f"Breakpoint at '{block.name}' has {cumulative_tokens} cumulative tokens, "
                    f"below {model} minimum floor of {floor}."
                )
            else:
                effective_cached_tokens = cumulative_tokens

    if breakpoint_count > 4:
        errors.append(f"Too many cache breakpoints ({breakpoint_count}); maximum is 4.")

    return CacheValidationResult(
        valid=len(errors) == 0,
        errors=errors,
        warnings=warnings,
        effective_cached_tokens=effective_cached_tokens,
    )


@dataclass(frozen=True)
class CapabilityRequirement:
    """Decision inputs for selecting a Claude capability extension mechanism."""

    needs_external_io: bool
    reused_across_apps: bool
    is_procedural_playbook: bool
    is_vendor_hosted_standard: bool
    owned_by_single_app: bool = False


@dataclass(frozen=True)
class CapabilityRecommendation:
    """Recommended mechanism and rationale."""

    mechanism: str  # "built_in_tool", "custom_tool", "skill", "mcp_server"
    rationale: str


def select_capability_mechanism(req: CapabilityRequirement) -> CapabilityRecommendation:
    """Choose among built-in tools, custom tools, Skills, and MCP servers."""
    if req.is_procedural_playbook and not req.needs_external_io:
        return CapabilityRecommendation(
            mechanism="skill",
            rationale=(
                "Portable, version-controlled procedural instructions (SKILL.md) with no "
                "external I/O service belong in a Skill."
            ),
        )
    if req.is_vendor_hosted_standard and not req.reused_across_apps:
        return CapabilityRecommendation(
            mechanism="built_in_tool",
            rationale=(
                "Standard Anthropic-provided capabilities (e.g., web search, bash/editor) "
                "should use built-in tools rather than custom wrappers."
            ),
        )
    if req.needs_external_io and req.reused_across_apps and not req.owned_by_single_app:
        return CapabilityRecommendation(
            mechanism="mcp_server",
            rationale=(
                "External APIs or data sources shared across multiple Claude applications "
                "and maintained independently should be exposed via an MCPServer."
            ),
        )
    return CapabilityRecommendation(
        mechanism="custom_tool",
        rationale=(
            "App-specific business logic or external calls owned by a single application "
            "fit a custom Messages API tool definition."
        ),
    )


@dataclass(frozen=True)
class ThinkingValidationResult:
    """Validation result for thinking, effort, and message role compatibility."""

    valid: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def validate_thinking_config(
    model: str,
    thinking: dict[str, Any] | None = None,
    output_config: dict[str, Any] | None = None,
    has_assistant_prefill: bool = False,
) -> ThinkingValidationResult:
    """Validate Claude 4.6+ / 5.x thinking, effort, retirement, and prefill rules."""
    errors: list[str] = []
    warnings: list[str] = []

    if model in RETIRED_MODELS:
        errors.append(
            f"Model '{model}' retired on {RETIRED_MODELS[model]}; migrate to an active 5.x or 4.6+ model."
        )

    is_47_or_5x = any(tag in model for tag in ("4-7", "4-8", "-5-", "sonnet-5"))
    is_46_plus = is_47_or_5x or "4-6" in model

    if has_assistant_prefill and is_46_plus:
        errors.append(
            f"Assistant prefill returns HTTP 400 on '{model}' (4.6+); use structured outputs or system instructions."
        )

    if thinking is not None:
        if "budget_tokens" in thinking and is_47_or_5x:
            errors.append(
                f"'{model}' rejects manual 'budget_tokens' (HTTP 400); use thinking={{'type': 'adaptive'}} "
                "with output_config={{'effort': ...}}."
            )
        elif "budget_tokens" in thinking and "4-6" in model:
            warnings.append(
                "Claude 4.6 supports budget_tokens transitionally, but adaptive thinking + effort is preferred."
            )
        if thinking.get("type") not in (None, "adaptive", "enabled", "disabled"):
            errors.append(f"Unsupported thinking type: {thinking.get('type')!r}.")

    if output_config is not None and "effort" in output_config:
        effort = output_config["effort"]
        if effort not in VALID_EFFORT_LEVELS:
            errors.append(
                f"Invalid effort level {effort!r}; expected one of {sorted(VALID_EFFORT_LEVELS)}."
            )

    return ThinkingValidationResult(
        valid=len(errors) == 0, errors=errors, warnings=warnings
    )


@dataclass(frozen=True)
class ExamScoreReport:
    """CCDV-F mock exam score report with scaled score and per-domain breakdown."""

    correct_count: int
    total_count: int
    percent_correct: float
    scaled_score: int
    passed: bool
    domain_breakdown: dict[str, float]


def score_mock_exam(
    answers: dict[str, str],
    answer_key: dict[str, str],
    domain_map: dict[str, str],
) -> ExamScoreReport:
    """Score a CCDV-F mock exam on the 100-1,000 scale (720 passing cut score)."""
    if not answer_key:
        raise ValueError("answer_key cannot be empty.")

    total = len(answer_key)
    correct = 0
    domain_totals: dict[str, int] = {}
    domain_correct: dict[str, int] = {}

    for q_id, expected in answer_key.items():
        domain = domain_map.get(q_id, "Unknown")
        domain_totals[domain] = domain_totals.get(domain, 0) + 1
        if answers.get(q_id) == expected:
            correct += 1
            domain_correct[domain] = domain_correct.get(domain, 0) + 1

    ratio = correct / total
    # Linear calibration where 70% maps to ~730 (above 720 cut score) on 100-1,000 scale
    scaled = round(100 + ratio * 900)
    breakdown = {
        dom: round((domain_correct.get(dom, 0) / cnt) * 100, 1)
        for dom, cnt in sorted(domain_totals.items())
    }
    return ExamScoreReport(
        correct_count=correct,
        total_count=total,
        percent_correct=round(ratio * 100, 1),
        scaled_score=scaled,
        passed=scaled >= 720,
        domain_breakdown=breakdown,
    )


@dataclass
class ToolInputStreamAccumulator:
    """Accumulates streamed tool_use JSON fragments by block index until content_block_stop."""

    _buffers: dict[int, list[str]] = field(default_factory=dict)
    _tool_names: dict[int, str] = field(default_factory=dict)
    completed_calls: list[dict[str, Any]] = field(default_factory=list)

    def handle_event(self, event: dict[str, Any]) -> None:
        """Buffer partial_json fragments per block index and parse only on content_block_stop."""
        etype = event.get("type")
        idx = event.get("index")
        if etype == "content_block_start":
            block = event.get("content_block", {})
            if block.get("type") == "tool_use" and isinstance(idx, int):
                self._buffers[idx] = []
                self._tool_names[idx] = str(block.get("name", ""))
        elif etype == "content_block_delta" and isinstance(idx, int):
            delta = event.get("delta", {})
            if delta.get("type") == "input_json_delta" and idx in self._buffers:
                self._buffers[idx].append(str(delta.get("partial_json", "")))
        elif etype == "content_block_stop" and isinstance(idx, int):
            if idx in self._buffers:
                raw_json = "".join(self._buffers.pop(idx))
                name = self._tool_names.pop(idx)
                parsed = json.loads(raw_json) if raw_json else {}
                self.completed_calls.append({"index": idx, "name": name, "input": parsed})


def build_tool_result_message(
    results: list[tuple[str, str, bool]],
    trailing_note: str | None = None,
) -> dict[str, Any]:
    """Build a valid single user message with all tool_result blocks before any text."""
    content: list[dict[str, Any]] = [
        {
            "type": "tool_result",
            "tool_use_id": tool_use_id,
            "content": payload,
            "is_error": is_error,
        }
        for tool_use_id, payload, is_error in results
    ]
    if trailing_note:
        content.append({"type": "text", "text": trailing_note})
    return {"role": "user", "content": content}


def validate_order_business_rules(order: dict[str, Any], today: date) -> list[str]:
    """Enforce semantic rules that structured-output schemas (e.g., minimum) do not guarantee."""
    errors: list[str] = []
    qty = order.get("quantity")
    if not isinstance(qty, int) or isinstance(qty, bool) or qty < 1:
        errors.append(f"quantity must be >= 1, got {qty!r}")

    raw_date = order.get("delivery_date")
    try:
        parsed_date = date.fromisoformat(str(raw_date))
        if parsed_date <= today:
            errors.append(f"delivery_date {parsed_date} must be after {today}")
    except ValueError:
        errors.append(f"invalid ISO delivery_date: {raw_date!r}")
    return errors


def reconcile_batch_results(
    requests_by_id: dict[str, dict[str, Any]],
    batch_results: list[dict[str, Any]],
) -> dict[str, list[str]]:
    """Match batch outputs by custom_id and classify succeeded, retryable, and invalid items."""
    report: dict[str, list[str]] = {
        "succeeded": [],
        "retry_unchanged": [],
        "fix_before_retry": [],
    }
    seen_ids: set[str] = set()

    for item in batch_results:
        cid = str(item.get("custom_id", ""))
        seen_ids.add(cid)
        result_type = item.get("result", {}).get("type")
        if result_type == "succeeded":
            report["succeeded"].append(cid)
        elif result_type in {"errored", "expired"}:
            err_type = item.get("result", {}).get("error", {}).get("type", "")
            if err_type == "invalid_request_error":
                report["fix_before_retry"].append(cid)
            else:
                report["retry_unchanged"].append(cid)

    for missing_id in sorted(set(requests_by_id) - seen_ids):
        report["retry_unchanged"].append(missing_id)
    return report


def fail_closed_pre_tool_hook(
    tool_name: str,
    tool_input: dict[str, Any],
    policy_check: Callable[[str, dict[str, Any]], bool],
) -> dict[str, Any]:
    """Enforce deterministic fail-closed PreToolUse gating even if policy_check raises."""
    try:
        allowed = policy_check(tool_name, tool_input)
        decision = "allow" if allowed else "deny"
        reason = "Policy approved." if allowed else "Blocked by policy service."
    except Exception as exc:
        decision = "deny"
        reason = f"Fail-closed denial after policy check error: {type(exc).__name__}"

    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": decision,
            "permissionDecisionReason": reason,
        }
    }


def estimate_cache_savings_ratio(
    requests_per_window: int,
    write_multiplier: float = 1.25,
    read_multiplier: float = 0.10,
) -> float:
    """Return fractional cost reduction for a static prefix refreshed within cache TTL."""
    if requests_per_window <= 0:
        return 0.0
    cached_cost = write_multiplier + (requests_per_window - 1) * read_multiplier
    uncached_cost = float(requests_per_window)
    return 1.0 - (cached_cost / uncached_cost)


def output_cost_share(
    avg_input_tokens: int,
    avg_output_tokens: int,
    output_to_input_price_ratio: float = 5.0,
) -> float:
    """Return the fraction of total request cost driven by output (including thinking) tokens."""
    weighted_output = avg_output_tokens * output_to_input_price_ratio
    total = avg_input_tokens + weighted_output
    return (weighted_output / total) if total > 0 else 0.0
