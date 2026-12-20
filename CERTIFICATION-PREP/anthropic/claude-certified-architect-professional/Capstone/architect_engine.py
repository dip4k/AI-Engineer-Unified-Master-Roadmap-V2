"""End-to-end CCAR-P Enterprise Architecture Capstone Engine (Python 3.12+ stdlib)."""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

CCAR_ROOT = Path(__file__).resolve().parents[1]
SCENARIOS_DIR = CCAR_ROOT / "Architecture-Scenarios"
for path in (str(CCAR_ROOT), str(SCENARIOS_DIR)):
    if path not in sys.path:
        sys.path.insert(0, path)

from architecture_sim import (  # noqa: E402
    compute_reliability_metrics,
    simulate_prompt_cache_economics,
)
from cert_diagnostics import (  # noqa: E402
    DeploymentConstraints,
    IdempotentToolExecutor,
    WorkflowStep,
    evaluate_hitl_gate,
    solve_deployment_architecture,
)

SSN_RE = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")


def validate_claude_payload(payload: dict[str, Any]) -> list[str]:
    """Validate D2 invariants on a Claude 4.7+/5.x API request payload."""
    errors: list[str] = []
    thinking = payload.get("thinking", {})
    if isinstance(thinking, dict) and "budget_tokens" in thinking:
        errors.append("HTTP 400 risk: budget_tokens is rejected on Claude 4.7+/5.x; use adaptive + effort.")

    messages = payload.get("messages", [])
    if messages and isinstance(messages[-1], dict) and messages[-1].get("role") == "assistant":
        errors.append("HTTP 400 risk: assistant prefill is rejected on Claude 4.6+/5.x.")

    output_config = payload.get("output_config", {})
    has_format = isinstance(output_config, dict) and "format" in output_config
    has_citations = bool(payload.get("citations"))
    if has_format and has_citations:
        errors.append("Incompatible features: output_config.format cannot be combined with Citations.")

    tool_choice = payload.get("tool_choice")
    if isinstance(thinking, dict) and thinking.get("type") in {"adaptive", "enabled"}:
        if isinstance(tool_choice, dict) and tool_choice.get("type") not in {"auto", "none", None}:
            errors.append("HTTP 400 risk: tool_choice with thinking only permits 'auto' or 'none'.")

    betas = set(payload.get("betas", []) or [])
    if "compact-2026-01-12" in betas and "context-management-2025-06-27" in betas:
        errors.append(
            "HTTP 400 risk: compact-2026-01-12 cannot be combined with context-management-2025-06-27."
        )
    return errors


def verify_oauth_audience(token_audience: str, expected_server_audience: str) -> bool:
    """Enforce RFC 8707 OAuth 2.1 resource/audience binding on MCP tool servers."""
    if not token_audience or not expected_server_audience:
        return False
    return token_audience == expected_server_audience


def redact_pii_pre_inference(text: str) -> str:
    """Deterministically mask SSNs before sending user text to an LLM endpoint."""
    return SSN_RE.sub("[REDACTED-SSN]", text)


def validate_adr_completeness(adr_text: str) -> list[str]:
    """Validate D6 ADR completeness: binding constraints, trade-offs, and honest residual risk."""
    issues: list[str] = []
    lower = adr_text.lower()
    for required in ("binding constraint", "trade-off", "residual risk"):
        if required not in lower:
            issues.append(f"Missing required ADR section: {required}.")
    if any(
        phrase in lower
        for phrase in (
            "100% immune",
            "zero prompt injection",
            "eliminates prompt injection",
            "guarantees no prompt injection",
        )
    ):
        issues.append("Overstated certainty: probabilistic prompts never guarantee 100% immunity.")
    return issues


def validate_ci_policy(permission_mode: str, allowed_tools: tuple[str, ...], shared_runner: bool) -> list[str]:
    """Validate D7 CI runner safety posture."""
    issues: list[str] = []
    if permission_mode == "bypassPermissions" and shared_runner:
        issues.append("Unsafe CI policy: bypassPermissions is forbidden on shared runners.")
    if permission_mode == "dontAsk" and not allowed_tools:
        issues.append("Broken CI policy: dontAsk with empty allowed_tools blocks all tools.")
    return issues


@dataclass(frozen=True)
class EnterpriseArchitectureAudit:
    """Consolidated 7-domain audit result for a proposed Claude system."""

    surface: str
    runtime: str
    cache_eligible: bool
    pass_power_k: float
    blocking_issues: tuple[str, ...]


def run_enterprise_audit(
    *,
    constraints: DeploymentConstraints,
    payload: dict[str, Any],
    static_prefix_tokens: int,
    dynamic_before_breakpoint: bool,
    single_trial_prob: float,
    trials: int,
    adr_text: str,
    ci_mode: str,
    ci_allowed_tools: tuple[str, ...],
) -> EnterpriseArchitectureAudit:
    """Run an end-to-end 7-domain CCAR-P architecture audit."""
    rec = solve_deployment_architecture(constraints)
    issues: list[str] = list(rec.warnings)
    issues.extend(validate_claude_payload(payload))

    cache_res = simulate_prompt_cache_economics(
        model=str(payload.get("model", "claude-sonnet-5-5")),
        static_prefix_tokens=static_prefix_tokens,
        dynamic_suffix_tokens=500,
        dynamic_before_breakpoint=dynamic_before_breakpoint,
        calls_per_day=1000,
    )
    if not cache_res.cache_eligible:
        issues.append(cache_res.reason)

    _, pass_pow_k = compute_reliability_metrics(single_trial_prob, trials)
    issues.extend(validate_adr_completeness(adr_text))
    issues.extend(validate_ci_policy(ci_mode, ci_allowed_tools, shared_runner=True))

    return EnterpriseArchitectureAudit(
        surface=rec.surface,
        runtime=rec.runtime,
        cache_eligible=cache_res.cache_eligible,
        pass_power_k=pass_pow_k,
        blocking_issues=tuple(issues),
    )


def run_capstone_workflow_demo() -> dict[str, Any]:
    """Execute a safe end-to-end claims triage + HITL + idempotency demo."""
    sanitized = redact_pii_pre_inference("Claimant SSN 123-45-6789 requests $25,000 wire.")
    gate = evaluate_hitl_gate(WorkflowStep(name="wire_payout", reversibility="irreversible_high_stakes"))
    executor = IdempotentToolExecutor()
    receipt_1 = executor.execute(
        "claim-991",
        lambda: {"status": "queued_for_hitl", "requires_approval": gate.requires_pre_execution_approval},
    )
    receipt_2 = executor.execute("claim-991", lambda: {"status": "duplicate_should_not_run"})
    return {
        "sanitized_input": sanitized,
        "gate": gate,
        "receipt_1": receipt_1,
        "receipt_2": receipt_2,
    }
