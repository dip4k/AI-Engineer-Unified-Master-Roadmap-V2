"""P3 Claims Triage Workflow & Bounded Agent with HITL Approval (Module M06).

Offline-reproducible Python 3.12+ reference implementation demonstrating:
1. Composable deterministic workflows (Routing, Parallelization, Prompt Chaining,
   and bounded Evaluator-Optimizer) per SRC-017.
2. Claude Agent SDK (0.2.x) fixed permission evaluation order including
   PreToolUse hook enforcement under `bypassPermissions` (SRC-018).
3. Bounded single-agent loop with step, token, wall-clock, and action-fingerprint
   loop-detection budgets plus adaptive-thinking `tool_choice` validation (SRC-004).
4. LangGraph-style dynamic HITL `interrupt()` / `Command(resume=...)` checkpointing
   with node re-execution from start and pre-interrupt side-effect idempotency (SRC-048).

Optional live SDK imports (`claude_agent_sdk`, `langgraph`) are cleanly guarded so
all logic and unit tests execute deterministically with Python stdlib alone.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from enum import Enum
import hashlib
import json
import time
from typing import Any, Callable
import uuid

# Guarded optional live SDK imports (never required for offline execution/tests).
try:  # pragma: no cover - optional live integration
    import claude_agent_sdk  # type: ignore[import-not-found]

    HAS_CLAUDE_AGENT_SDK = True
except ImportError:
    claude_agent_sdk = None
    HAS_CLAUDE_AGENT_SDK = False

try:  # pragma: no cover - optional live integration
    import langgraph  # type: ignore[import-not-found]

    HAS_LANGGRAPH = True
except ImportError:
    langgraph = None
    HAS_LANGGRAPH = False


# ---------------------------------------------------------------------------
# Shared Data Models & Traceability
# ---------------------------------------------------------------------------


class TriageLane(str, Enum):
    """Deterministic routing lanes for insurance claims."""

    FAST_TRACK = "fast_track"
    STANDARD_ADJUSTER = "standard_adjuster"
    SIU_ESCALATION = "siu_escalation"


class StopReason(str, Enum):
    """Explicit termination reasons for bounded agent loops."""

    COMPLETED = "completed"
    MAX_STEPS = "max_steps_exceeded"
    MAX_TOKENS = "max_tokens_exceeded"
    MAX_WALL_TIME = "max_wall_time_exceeded"
    LOOP_DETECTED = "action_loop_detected"
    PERMISSION_DENIED = "permission_denied"
    HITL_ASK = "hitl_approval_required"


@dataclass(frozen=True)
class ClaimSubmission:
    """Normalized insurance claim input."""

    claim_id: str
    claim_type: str  # e.g., "auto_glass", "property_storm", "bodily_injury"
    estimated_amount_usd: float
    policy_active: bool
    prior_claims_12m: int
    narrative: str
    documents_attached: tuple[str, ...] = ()


@dataclass(frozen=True)
class TraceEvent:
    """Structured execution trace entry for workflow and agent auditing."""

    step: int
    component: str
    action: str
    status: str
    detail: dict[str, Any] = field(default_factory=dict)


def canonical_fingerprint(name: str, payload: dict[str, Any]) -> str:
    """Return a deterministic SHA-256 fingerprint for loop and idempotency checks."""
    encoded = json.dumps(
        {"name": name, "payload": payload},
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()[:16]


# ---------------------------------------------------------------------------
# 1. Deterministic Composable Workflow (Routing + Parallelization + Chaining)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class WorkflowResult:
    """Output of the deterministic ClaimsTriageWorkflow."""

    claim_id: str
    lane: TriageLane
    gate_passed: bool
    gate_reason: str
    parallel_checks: dict[str, Any]
    recommended_reserve_usd: float
    summary: str
    trace: tuple[TraceEvent, ...]


class ClaimsTriageWorkflow:
    """Deterministic workflow combining Routing, Parallelization, and Chaining.

    Follows SRC-017 ("earn complexity"): use predefined code paths when the
    triage steps are known ahead of time rather than an open-ended agent loop.
    """

    def __init__(self, fast_track_limit_usd: float = 1500.0) -> None:
        self.fast_track_limit_usd = fast_track_limit_usd

    def route_claim(self, claim: ClaimSubmission) -> TriageLane:
        """Pattern 1 — Routing: deterministic lane classification."""
        lowered = claim.narrative.lower()
        fraud_keywords = ("staged", "duplicate invoice", "backdated", "contradictory")
        if any(kw in lowered for kw in fraud_keywords) or claim.prior_claims_12m >= 4:
            return TriageLane.SIU_ESCALATION
        if (
            claim.claim_type == "auto_glass"
            and claim.policy_active
            and claim.estimated_amount_usd <= self.fast_track_limit_usd
            and claim.prior_claims_12m <= 1
        ):
            return TriageLane.FAST_TRACK
        return TriageLane.STANDARD_ADJUSTER

    def run_parallel_checks(self, claim: ClaimSubmission) -> dict[str, Any]:
        """Pattern 2 — Parallelization (Sectioning): independent read-only checks."""

        def check_coverage() -> dict[str, Any]:
            return {
                "coverage_ok": claim.policy_active,
                "reason": "active_policy" if claim.policy_active else "lapsed_policy",
            }

        def check_prior_history() -> dict[str, Any]:
            return {
                "prior_claims_12m": claim.prior_claims_12m,
                "high_frequency_flag": claim.prior_claims_12m >= 3,
            }

        def check_document_sufficiency() -> dict[str, Any]:
            has_docs = len(claim.documents_attached) > 0
            return {
                "has_supporting_docs": has_docs,
                "doc_count": len(claim.documents_attached),
            }

        with ThreadPoolExecutor(max_workers=3) as pool:
            cov_f = pool.submit(check_coverage)
            hist_f = pool.submit(check_prior_history)
            doc_f = pool.submit(check_document_sufficiency)
            return {
                "coverage": cov_f.result(),
                "history": hist_f.result(),
                "documents": doc_f.result(),
            }

    def run(self, claim: ClaimSubmission) -> WorkflowResult:
        """Pattern 3 — Prompt Chaining with deterministic validation gate."""
        trace: list[TraceEvent] = []

        # Step 1: Route
        lane = self.route_claim(claim)
        trace.append(
            TraceEvent(
                step=1,
                component="ClaimsTriageWorkflow",
                action="route_claim",
                status="ok",
                detail={"lane": lane.value},
            )
        )

        # Step 2: Parallel Sectioning Checks
        checks = self.run_parallel_checks(claim)
        trace.append(
            TraceEvent(
                step=2,
                component="ClaimsTriageWorkflow",
                action="run_parallel_checks",
                status="ok",
                detail=checks,
            )
        )

        # Step 3: Deterministic Gate before reserve calculation
        if not claim.policy_active:
            trace.append(
                TraceEvent(
                    step=3,
                    component="ClaimsTriageWorkflow",
                    action="completeness_gate",
                    status="halted",
                    detail={"reason": "Policy is inactive"},
                )
            )
            return WorkflowResult(
                claim_id=claim.claim_id,
                lane=lane,
                gate_passed=False,
                gate_reason="Policy is inactive; route to coverage denial review.",
                parallel_checks=checks,
                recommended_reserve_usd=0.0,
                summary=f"Claim {claim.claim_id} halted at coverage gate.",
                trace=tuple(trace),
            )

        if lane != TriageLane.FAST_TRACK and not checks["documents"]["has_supporting_docs"]:
            trace.append(
                TraceEvent(
                    step=3,
                    component="ClaimsTriageWorkflow",
                    action="completeness_gate",
                    status="halted",
                    detail={"reason": "Missing supporting documents"},
                )
            )
            return WorkflowResult(
                claim_id=claim.claim_id,
                lane=lane,
                gate_passed=False,
                gate_reason="Missing supporting documents for non-fast-track claim.",
                parallel_checks=checks,
                recommended_reserve_usd=0.0,
                summary=f"Claim {claim.claim_id} awaiting supporting documentation.",
                trace=tuple(trace),
            )

        trace.append(
            TraceEvent(
                step=3,
                component="ClaimsTriageWorkflow",
                action="completeness_gate",
                status="passed",
                detail={"lane": lane.value},
            )
        )

        # Step 4: Reserve Estimation & Summary
        multiplier = 1.15 if lane == TriageLane.SIU_ESCALATION else 1.0
        reserve = round(claim.estimated_amount_usd * multiplier, 2)
        summary = (
            f"Claim {claim.claim_id} routed to {lane.value}; "
            f"recommended reserve ${reserve:.2f}."
        )
        trace.append(
            TraceEvent(
                step=4,
                component="ClaimsTriageWorkflow",
                action="compute_reserve",
                status="ok",
                detail={"recommended_reserve_usd": reserve},
            )
        )
        return WorkflowResult(
            claim_id=claim.claim_id,
            lane=lane,
            gate_passed=True,
            gate_reason="All triage gates passed.",
            parallel_checks=checks,
            recommended_reserve_usd=reserve,
            summary=summary,
            trace=tuple(trace),
        )


# ---------------------------------------------------------------------------
# 2. Evaluator-Optimizer Bounded Refiner (Pattern 5 of SRC-017)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class RefinementResult:
    """Result of a bounded Evaluator-Optimizer loop."""

    accepted: bool
    iterations: int
    draft: str
    feedback_history: tuple[str, ...]


def run_evaluator_optimizer(
    initial_draft: str,
    generator: Callable[[str, str], str],
    evaluator: Callable[[str], tuple[bool, str]],
    max_iterations: int = 3,
) -> RefinementResult:
    """Run a bounded Evaluator-Optimizer loop until accepted or max_iterations."""
    if max_iterations < 1:
        raise ValueError("max_iterations must be >= 1")
    draft = initial_draft
    history: list[str] = []
    for idx in range(1, max_iterations + 1):
        passed, feedback = evaluator(draft)
        history.append(feedback)
        if passed:
            return RefinementResult(
                accepted=True,
                iterations=idx,
                draft=draft,
                feedback_history=tuple(history),
            )
        if idx < max_iterations:
            draft = generator(draft, feedback)
    return RefinementResult(
        accepted=False,
        iterations=max_iterations,
        draft=draft,
        feedback_history=tuple(history),
    )


# ---------------------------------------------------------------------------
# 3. Claude Agent SDK (0.2.x) Fixed Permission Evaluation Order (SRC-018)
# ---------------------------------------------------------------------------


class PermissionMode(str, Enum):
    """Supported permission modes mirroring claude-agent-sdk."""

    DEFAULT = "default"
    ACCEPT_EDITS = "acceptEdits"
    PLAN = "plan"
    BYPASS_PERMISSIONS = "bypassPermissions"


@dataclass(frozen=True)
class HookResult:
    """Result returned by a PreToolUse hook."""

    allow: bool
    reason: str = ""
    on_failure: str = "block"  # v0.2.177+ supports on_failure="block"


@dataclass(frozen=True)
class PermissionDecision:
    """Outcome of the fixed 6-stage permission evaluation pipeline."""

    decision: str  # "allow" | "deny" | "ask"
    stage: str
    reason: str


PreToolUseHook = Callable[[str, dict[str, Any]], HookResult]
CanUseToolCallback = Callable[[str, dict[str, Any]], PermissionDecision]


class PermissionEvaluator:
    """Enforces claude-agent-sdk's fixed permission evaluation order (SRC-018):

    1. PreToolUse hooks (denials apply even under `bypassPermissions`)
    2. Deny rules
    3. Ask rules
    4. permission_mode (`bypassPermissions` allows here if not blocked above)
    5. Allow rules
    6. can_use_tool callback
    """

    def __init__(
        self,
        *,
        permission_mode: PermissionMode = PermissionMode.DEFAULT,
        pre_tool_use_hooks: tuple[PreToolUseHook, ...] = (),
        deny_tools: frozenset[str] = frozenset(),
        ask_tools: frozenset[str] = frozenset(),
        allow_tools: frozenset[str] = frozenset(),
        can_use_tool: CanUseToolCallback | None = None,
    ) -> None:
        self.permission_mode = permission_mode
        self.pre_tool_use_hooks = pre_tool_use_hooks
        self.deny_tools = deny_tools
        self.ask_tools = ask_tools
        self.allow_tools = allow_tools
        self.can_use_tool = can_use_tool

    def evaluate(self, tool_name: str, tool_input: dict[str, Any]) -> PermissionDecision:
        """Evaluate tool execution against all 6 stages in strict order."""
        # Stage 1: PreToolUse hooks (apply even in bypassPermissions!)
        for hook in self.pre_tool_use_hooks:
            try:
                res = hook(tool_name, tool_input)
            except Exception as exc:  # noqa: BLE001 - hook failure safety
                return PermissionDecision(
                    decision="deny",
                    stage="PreToolUseHook",
                    reason=f"Hook raised error with on_failure='block': {exc}",
                )
            if not res.allow:
                return PermissionDecision(
                    decision="deny" if res.on_failure == "block" else "ask",
                    stage="PreToolUseHook",
                    reason=res.reason or "Blocked by PreToolUse hook",
                )

        # Stage 2: Deny rules
        if tool_name in self.deny_tools:
            return PermissionDecision(
                decision="deny",
                stage="DenyRule",
                reason=f"Tool '{tool_name}' is in deny_tools.",
            )

        # Stage 3: Ask rules
        if tool_name in self.ask_tools:
            return PermissionDecision(
                decision="ask",
                stage="AskRule",
                reason=f"Tool '{tool_name}' requires user/adjuster approval.",
            )

        # Stage 4: permission_mode
        if self.permission_mode == PermissionMode.BYPASS_PERMISSIONS:
            return PermissionDecision(
                decision="allow",
                stage="PermissionMode",
                reason="Allowed by bypassPermissions after hooks/deny/ask.",
            )
        if self.permission_mode == PermissionMode.PLAN:
            return PermissionDecision(
                decision="deny",
                stage="PermissionMode",
                reason="Tool execution disabled in plan mode.",
            )

        # Stage 5: Allow rules
        if tool_name in self.allow_tools:
            return PermissionDecision(
                decision="allow",
                stage="AllowRule",
                reason=f"Tool '{tool_name}' is explicitly allowlisted.",
            )

        # Stage 6: can_use_tool callback
        if self.can_use_tool is not None:
            return self.can_use_tool(tool_name, tool_input)

        return PermissionDecision(
            decision="ask",
            stage="DefaultFallback",
            reason=f"No rule matched '{tool_name}'; defaulting to ask.",
        )


# ---------------------------------------------------------------------------
# 4. Bounded Single-Agent Loop (Budgets + Loop Detection + Adaptive Thinking)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class AgentStepAction:
    """Simulated or model-proposed step in the bounded agent loop."""

    kind: str  # "tool_call" | "final_answer"
    tool_name: str = ""
    tool_input: dict[str, Any] = field(default_factory=dict)
    answer: str = ""
    tokens_used: int = 0


@dataclass(frozen=True)
class AgentRunResult:
    """Result of a BoundedClaimsAgent run with full trace."""

    stop_reason: StopReason
    steps_executed: int
    total_tokens: int
    final_answer: str
    trace: tuple[TraceEvent, ...]


class BoundedClaimsAgent:
    """Bounded single-agent loop with step, token, time, and loop-detection limits."""

    def __init__(
        self,
        *,
        permission_evaluator: PermissionEvaluator,
        tool_registry: dict[str, Callable[[dict[str, Any]], dict[str, Any]]],
        max_steps: int = 6,
        max_tokens: int = 8000,
        max_wall_seconds: float = 15.0,
        max_repeated_fingerprints: int = 2,
        adaptive_thinking: bool = True,
        tool_choice: str = "auto",
    ) -> None:
        if max_steps < 1:
            raise ValueError("max_steps must be >= 1")
        if max_tokens < 1:
            raise ValueError("max_tokens must be >= 1")
        if adaptive_thinking and tool_choice not in ("auto", "none"):
            raise ValueError(
                "When adaptive_thinking=True, tool_choice must be 'auto' or 'none' (SRC-004)."
            )
        self.permission_evaluator = permission_evaluator
        self.tool_registry = tool_registry
        self.max_steps = max_steps
        self.max_tokens = max_tokens
        self.max_wall_seconds = max_wall_seconds
        self.max_repeated_fingerprints = max_repeated_fingerprints
        self.adaptive_thinking = adaptive_thinking
        self.tool_choice = tool_choice

    def run(
        self,
        claim_id: str,
        planner: Callable[[int, list[dict[str, Any]]], AgentStepAction],
    ) -> AgentRunResult:
        """Execute bounded loop until final_answer or budget/guardrail termination."""
        started = time.monotonic()
        total_tokens = 0
        observations: list[dict[str, Any]] = []
        trace: list[TraceEvent] = []
        fingerprint_counts: dict[str, int] = {}

        for step in range(1, self.max_steps + 1):
            if (time.monotonic() - started) > self.max_wall_seconds:
                trace.append(
                    TraceEvent(
                        step=step,
                        component="BoundedClaimsAgent",
                        action="wall_clock_check",
                        status="stopped",
                        detail={"reason": StopReason.MAX_WALL_TIME.value},
                    )
                )
                return AgentRunResult(
                    stop_reason=StopReason.MAX_WALL_TIME,
                    steps_executed=step - 1,
                    total_tokens=total_tokens,
                    final_answer="",
                    trace=tuple(trace),
                )

            action = planner(step, observations)
            total_tokens += action.tokens_used
            if total_tokens > self.max_tokens:
                trace.append(
                    TraceEvent(
                        step=step,
                        component="BoundedClaimsAgent",
                        action="token_budget_check",
                        status="stopped",
                        detail={"total_tokens": total_tokens, "max_tokens": self.max_tokens},
                    )
                )
                return AgentRunResult(
                    stop_reason=StopReason.MAX_TOKENS,
                    steps_executed=step,
                    total_tokens=total_tokens,
                    final_answer="",
                    trace=tuple(trace),
                )

            if action.kind == "final_answer":
                trace.append(
                    TraceEvent(
                        step=step,
                        component="BoundedClaimsAgent",
                        action="final_answer",
                        status="completed",
                        detail={"claim_id": claim_id, "tokens_used": action.tokens_used},
                    )
                )
                return AgentRunResult(
                    stop_reason=StopReason.COMPLETED,
                    steps_executed=step,
                    total_tokens=total_tokens,
                    final_answer=action.answer,
                    trace=tuple(trace),
                )

            # Action-fingerprint loop detection
            fp = canonical_fingerprint(action.tool_name, action.tool_input)
            fingerprint_counts[fp] = fingerprint_counts.get(fp, 0) + 1
            if fingerprint_counts[fp] > self.max_repeated_fingerprints:
                trace.append(
                    TraceEvent(
                        step=step,
                        component="BoundedClaimsAgent",
                        action=action.tool_name,
                        status="loop_detected",
                        detail={"fingerprint": fp, "count": fingerprint_counts[fp]},
                    )
                )
                return AgentRunResult(
                    stop_reason=StopReason.LOOP_DETECTED,
                    steps_executed=step,
                    total_tokens=total_tokens,
                    final_answer="",
                    trace=tuple(trace),
                )

            # Permission evaluation
            perm = self.permission_evaluator.evaluate(action.tool_name, action.tool_input)
            if perm.decision == "deny":
                trace.append(
                    TraceEvent(
                        step=step,
                        component="PermissionEvaluator",
                        action=action.tool_name,
                        status="denied",
                        detail={"stage": perm.stage, "reason": perm.reason},
                    )
                )
                return AgentRunResult(
                    stop_reason=StopReason.PERMISSION_DENIED,
                    steps_executed=step,
                    total_tokens=total_tokens,
                    final_answer="",
                    trace=tuple(trace),
                )
            if perm.decision == "ask":
                trace.append(
                    TraceEvent(
                        step=step,
                        component="PermissionEvaluator",
                        action=action.tool_name,
                        status="ask",
                        detail={"stage": perm.stage, "reason": perm.reason},
                    )
                )
                return AgentRunResult(
                    stop_reason=StopReason.HITL_ASK,
                    steps_executed=step,
                    total_tokens=total_tokens,
                    final_answer="",
                    trace=tuple(trace),
                )

            if action.tool_name not in self.tool_registry:
                observations.append({"error": f"Unknown tool '{action.tool_name}'"})
                trace.append(
                    TraceEvent(
                        step=step,
                        component="BoundedClaimsAgent",
                        action=action.tool_name,
                        status="tool_error",
                        detail={"error": "unknown_tool"},
                    )
                )
                continue

            output = self.tool_registry[action.tool_name](action.tool_input)
            observations.append({"tool": action.tool_name, "output": output})
            trace.append(
                TraceEvent(
                    step=step,
                    component="BoundedClaimsAgent",
                    action=action.tool_name,
                    status="ok",
                    detail={"fingerprint": fp, "permission_stage": perm.stage},
                )
            )

        return AgentRunResult(
            stop_reason=StopReason.MAX_STEPS,
            steps_executed=self.max_steps,
            total_tokens=total_tokens,
            final_answer="",
            trace=tuple(trace),
        )


# ---------------------------------------------------------------------------
# 5. LangGraph-style Dynamic HITL interrupt() / Command(resume=...) (SRC-048)
# ---------------------------------------------------------------------------


class GraphInterrupt(Exception):
    """Raised internally when a node calls interrupt() without a resume payload."""

    def __init__(self, thread_id: str, node_name: str, payload: dict[str, Any]) -> None:
        super().__init__(f"Interrupted at {node_name} for thread {thread_id}")
        self.thread_id = thread_id
        self.node_name = node_name
        self.payload = payload


@dataclass(frozen=True)
class Command:
    """Mirrors LangGraph's Command(resume=...) payload."""

    resume: Any


@dataclass
class CheckpointRecord:
    """Simulated PostgresSaver checkpoint state keyed by thread_id."""

    thread_id: str
    node_name: str
    state: dict[str, Any]
    interrupted: bool = False
    interrupt_payload: dict[str, Any] | None = None


class IdempotentSideEffectGuard:
    """Ensures pre-interrupt() side effects execute once across node re-execution.

    Critical LangGraph invariant (SRC-048): resuming from interrupt() re-executes
    the interrupted node from the start. Any side effect before interrupt() must
    be guarded by a deterministic key so it is not duplicated on resume.
    """

    def __init__(self) -> None:
        self._executed: dict[str, Any] = {}
        self.execution_count: int = 0

    def run_once(self, effect_key: str, fn: Callable[[], Any]) -> Any:
        if effect_key in self._executed:
            return self._executed[effect_key]
        self.execution_count += 1
        result = fn()
        self._executed[effect_key] = result
        return result


class HITLInterruptManager:
    """Simulates LangGraph interrupt() + Command(resume=...) node re-execution."""

    def __init__(self) -> None:
        self._checkpoints: dict[str, CheckpointRecord] = {}
        self._active_resume_value: Any = None
        self._has_active_resume: bool = False

    def interrupt(self, thread_id: str, node_name: str, payload: dict[str, Any]) -> Any:
        """Suspend execution on first pass; return resume value on re-execution."""
        if self._has_active_resume:
            val = self._active_resume_value
            self._has_active_resume = False
            self._active_resume_value = None
            return val
        raise GraphInterrupt(thread_id=thread_id, node_name=node_name, payload=payload)

    def invoke(
        self,
        thread_id: str,
        node_name: str,
        node_fn: Callable[[dict[str, Any], "HITLInterruptManager"], dict[str, Any]],
        input_or_command: dict[str, Any] | Command,
    ) -> CheckpointRecord:
        """Run or resume a node for `thread_id` (mirrors `config={'configurable': {'thread_id': ...}}`)."""
        if isinstance(input_or_command, Command):
            existing = self._checkpoints.get(thread_id)
            if existing is None or not existing.interrupted:
                raise KeyError(f"No interrupted checkpoint found for thread_id='{thread_id}'")
            state = dict(existing.state)
            self._active_resume_value = input_or_command.resume
            self._has_active_resume = True
        else:
            state = dict(input_or_command)
            self._active_resume_value = None
            self._has_active_resume = False

        try:
            # Critical invariant: on resume, node_fn re-executes from the start!
            updated_state = node_fn(state, self)
        except GraphInterrupt as exc:
            ckpt = CheckpointRecord(
                thread_id=thread_id,
                node_name=exc.node_name,
                state=state,
                interrupted=True,
                interrupt_payload=exc.payload,
            )
            self._checkpoints[thread_id] = ckpt
            return ckpt

        ckpt = CheckpointRecord(
            thread_id=thread_id,
            node_name=node_name,
            state=updated_state,
            interrupted=False,
            interrupt_payload=None,
        )
        self._checkpoints[thread_id] = ckpt
        return ckpt


# ---------------------------------------------------------------------------
# Demo Entrypoint
# ---------------------------------------------------------------------------


def main() -> None:
    """Run offline-reproducible P3 workflow, permission, agent, and HITL demos."""
    claim = ClaimSubmission(
        claim_id="CLM-3001",
        claim_type="auto_glass",
        estimated_amount_usd=680.0,
        policy_active=True,
        prior_claims_12m=0,
        narrative="Front windshield cracked by highway gravel.",
        documents_attached=("photo_1.jpg",),
    )
    workflow = ClaimsTriageWorkflow()
    wf_res = workflow.run(claim)
    print("1. Deterministic ClaimsTriageWorkflow:")
    print(f"   lane={wf_res.lane.value} gate_passed={wf_res.gate_passed} reserve=${wf_res.recommended_reserve_usd:.2f}")

    # PermissionEvaluator: PreToolUse hook blocks even under bypassPermissions
    def block_unverified_payout(tool_name: str, tool_input: dict[str, Any]) -> HookResult:
        if tool_name == "approve_claim_payout" and float(tool_input.get("amount_usd", 0)) > 5000:
            return HookResult(allow=False, reason="Payout > $5000 blocked by PreToolUse hook", on_failure="block")
        return HookResult(allow=True)

    evaluator = PermissionEvaluator(
        permission_mode=PermissionMode.BYPASS_PERMISSIONS,
        pre_tool_use_hooks=(block_unverified_payout,),
    )
    perm_res = evaluator.evaluate("approve_claim_payout", {"claim_id": "CLM-3001", "amount_usd": 7500})
    print("2. PermissionEvaluator (bypassPermissions + PreToolUse hook):")
    print(f"   decision={perm_res.decision} stage={perm_res.stage}")

    # BoundedClaimsAgent: loop detection
    agent = BoundedClaimsAgent(
        permission_evaluator=PermissionEvaluator(allow_tools=frozenset({"lookup_claim"})),
        tool_registry={"lookup_claim": lambda inp: {"status": "open", "claim_id": inp["claim_id"]}},
        max_steps=6,
        max_repeated_fingerprints=1,
    )
    loop_res = agent.run(
        "CLM-3001",
        lambda step, _obs: AgentStepAction(
            kind="tool_call",
            tool_name="lookup_claim",
            tool_input={"claim_id": "CLM-3001"},
            tokens_used=120,
        ),
    )
    print("3. BoundedClaimsAgent loop detection:")
    print(f"   stop_reason={loop_res.stop_reason.value} steps={loop_res.steps_executed}")

    # HITLInterruptManager: interrupt() + Command(resume=...) with node re-execution
    hitl = HITLInterruptManager()
    guard = IdempotentSideEffectGuard()
    node_runs = 0

    def payout_approval_node(state: dict[str, Any], mgr: HITLInterruptManager) -> dict[str, Any]:
        nonlocal node_runs
        node_runs += 1
        # Pre-interrupt side effect guarded against re-execution!
        guard.run_once(
            f"audit:{state['claim_id']}",
            lambda: {"logged": True, "claim_id": state["claim_id"]},
        )
        decision = mgr.interrupt(
            thread_id="thread-clm-3001",
            node_name="payout_approval",
            payload={"claim_id": state["claim_id"], "amount_usd": state["amount_usd"]},
        )
        return {**state, "approved": bool(decision.get("approved")), "approver": decision.get("approver")}

    ckpt1 = hitl.invoke("thread-clm-3001", "payout_approval", payout_approval_node, {"claim_id": "CLM-3001", "amount_usd": 680.0})
    ckpt2 = hitl.invoke("thread-clm-3001", "payout_approval", payout_approval_node, Command(resume={"approved": True, "approver": "ADJ-42"}))
    print("4. HITL interrupt() + Command(resume=...) node re-execution:")
    print(
        f"   ckpt1_interrupted={ckpt1.interrupted} ckpt2_interrupted={ckpt2.interrupted} "
        f"node_runs={node_runs} side_effect_runs={guard.execution_count}"
    )


if __name__ == "__main__":
    main()
