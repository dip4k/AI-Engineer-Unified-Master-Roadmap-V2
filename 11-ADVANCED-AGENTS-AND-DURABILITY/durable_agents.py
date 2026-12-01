"""Offline-reproducible P6 Durable WAL, Deterministic Replay, Saga & Multi-Agent Engine.

Implements Module M11 core mechanisms in Python 3.12+ stdlib with optional SDK detection
for `temporalio>=1.35.0,<2`, `langgraph>=1.2.24,<2`, `anthropic>=2.14.0,<3`, and `agent_framework`.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Callable


class WalState(StrEnum):
    PENDING = "PENDING"
    COMMITTED = "COMMITTED"
    COMPENSATED = "COMPENSATED"
    FAILED = "FAILED"


class InFlightCrashDetectedError(RuntimeError):
    """Raised when a PENDING WAL entry is encountered during recovery without reconciliation."""


class NonDeterminismError(RuntimeError):
    """Raised when workflow replay diverges from recorded Event History commands."""


class UpdateValidationError(ValueError):
    """Raised by a Temporal-style @<fn>.validator before mutating Event History."""


@dataclass
class WalRecord:
    idempotency_key: str
    operation: str
    payload_hash: str
    state: WalState = WalState.PENDING
    result: Any = None
    error: str | None = None
    attempt_count: int = 1
    created_at_step: int = 0
    updated_at_step: int = 0


def _stable_hash(payload: Any) -> str:
    encoded = json.dumps(payload, sort_keys=True, default=str).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()[:16]


class WriteAheadLog:
    """Two-phase intent log (PENDING -> COMMITTED | COMPENSATED) keyed by idempotency_key."""

    def __init__(self) -> None:
        self._records: dict[str, WalRecord] = {}
        self._step_counter: int = 0

    def get(self, idempotency_key: str) -> WalRecord | None:
        return self._records.get(idempotency_key)

    def begin_intent(
        self,
        idempotency_key: str,
        operation: str,
        payload: Any,
    ) -> tuple[WalRecord, bool]:
        """Record intent BEFORE external side effect.

        Returns (record, should_execute).
        - COMMITTED or COMPENSATED -> short-circuits (should_execute=False).
        - PENDING -> raises InFlightCrashDetectedError to force explicit reconciliation.
        - New key -> writes PENDING and returns (record, True).
        """
        payload_hash = _stable_hash(payload)
        existing = self._records.get(idempotency_key)
        if existing is not None:
            if existing.payload_hash != payload_hash:
                raise ValueError(
                    f"Idempotency key '{idempotency_key}' reused with different payload hash"
                )
            if existing.state in (WalState.COMMITTED, WalState.COMPENSATED):
                return existing, False
            if existing.state == WalState.PENDING:
                raise InFlightCrashDetectedError(
                    f"WAL entry '{idempotency_key}' ({operation}) is PENDING; "
                    "reconcile with external system before retrying."
                )
            # FAILED entries may be retried cleanly
            self._step_counter += 1
            existing.state = WalState.PENDING
            existing.attempt_count += 1
            existing.updated_at_step = self._step_counter
            return existing, True

        self._step_counter += 1
        record = WalRecord(
            idempotency_key=idempotency_key,
            operation=operation,
            payload_hash=payload_hash,
            state=WalState.PENDING,
            attempt_count=1,
            created_at_step=self._step_counter,
            updated_at_step=self._step_counter,
        )
        self._records[idempotency_key] = record
        return record, True

    def commit_intent(self, idempotency_key: str, result: Any) -> WalRecord:
        record = self._records[idempotency_key]
        self._step_counter += 1
        record.state = WalState.COMMITTED
        record.result = result
        record.error = None
        record.updated_at_step = self._step_counter
        return record

    def fail_intent(self, idempotency_key: str, error: str) -> WalRecord:
        record = self._records[idempotency_key]
        self._step_counter += 1
        record.state = WalState.FAILED
        record.error = error
        record.updated_at_step = self._step_counter
        return record

    def compensate_intent(self, idempotency_key: str, compensation_result: Any) -> WalRecord:
        record = self._records[idempotency_key]
        self._step_counter += 1
        record.state = WalState.COMPENSATED
        record.result = compensation_result
        record.updated_at_step = self._step_counter
        return record

    def reconcile_pending(
        self,
        idempotency_key: str,
        external_probe: Callable[[str], tuple[bool, Any]],
    ) -> WalRecord:
        """Probe external system for an in-flight PENDING entry after a crash.

        external_probe(idempotency_key) -> (was_applied_externally, external_result).
        """
        record = self._records[idempotency_key]
        if record.state != WalState.PENDING:
            return record
        was_applied, ext_result = external_probe(idempotency_key)
        if was_applied:
            return self.commit_intent(idempotency_key, ext_result)
        return self.compensate_intent(idempotency_key, {"reconciled": "not_applied"})

    def execute_idempotent(
        self,
        idempotency_key: str,
        operation: str,
        payload: Any,
        fn: Callable[[Any], Any],
    ) -> tuple[Any, bool]:
        """Execute fn(payload) guarded by WAL-before-side-effect.

        Returns (result, replayed_from_wal).
        """
        record, should_execute = self.begin_intent(idempotency_key, operation, payload)
        if not should_execute:
            return record.result, True
        try:
            result = fn(payload)
        except Exception as exc:
            self.fail_intent(idempotency_key, str(exc))
            raise
        self.commit_intent(idempotency_key, result)
        return result, False


# ---------------------------------------------------------------------------
# Deterministic Replay Engine (Temporal Event History Model, SRC-049)
# ---------------------------------------------------------------------------


class HistoryEventType(StrEnum):
    WORKFLOW_STARTED = "WORKFLOW_STARTED"
    ACTIVITY_SCHEDULED = "ACTIVITY_SCHEDULED"
    ACTIVITY_COMPLETED = "ACTIVITY_COMPLETED"
    SIGNAL_RECEIVED = "SIGNAL_RECEIVED"
    UPDATE_ACCEPTED = "UPDATE_ACCEPTED"
    WORKFLOW_COMPLETED = "WORKFLOW_COMPLETED"


@dataclass(frozen=True)
class HistoryEvent:
    event_id: int
    event_type: HistoryEventType
    name: str
    payload: Any
    command_hash: str = ""


@dataclass(frozen=True)
class WorkflowCommand:
    seq: int
    command_type: str
    target: str
    args_hash: str


@dataclass(frozen=True)
class ReplayVerificationResult:
    is_deterministic: bool
    replayed_commands: tuple[WorkflowCommand, ...]
    output: Any = None
    divergence_error: str | None = None


class DeterministicWorkflowContext:
    """Deterministic workflow execution & Event History replay sandbox.

    Mirrors Temporal's @workflow.defn invariants (SRC-049):
    - workflow.now() derives from recorded workflow clock, never wall-clock time.
    - workflow.uuid4() derives deterministically from workflow seed + counter.
    - workflow.execute_activity() isolates I/O and returns cached HistoryEvent results on replay.
    - Update validators run pre-history and reject invalid mutations without polluting history.
    """

    def __init__(
        self,
        workflow_id: str,
        *,
        base_epoch_seconds: int = 1_764_500_000,
        activity_handlers: dict[str, Callable[[Any], Any]] | None = None,
        recorded_history: list[HistoryEvent] | None = None,
    ) -> None:
        self.workflow_id = workflow_id
        self._base_epoch_seconds = base_epoch_seconds
        self._logical_tick = 0
        self._uuid_counter = 0
        self._rand_counter = 0
        self._activity_handlers = activity_handlers or {}
        self._recorded_history = recorded_history
        self._is_replaying = recorded_history is not None
        self._history_log: list[HistoryEvent] = [] if recorded_history is None else list(recorded_history)
        self._commands: list[WorkflowCommand] = []
        self._signals: list[tuple[str, Any]] = []
        self._state: dict[str, Any] = {"status": "INIT", "approved": False}

        # Index recorded ACTIVITY_SCHEDULED / ACTIVITY_COMPLETED by sequence
        self._recorded_activities: list[tuple[HistoryEvent, HistoryEvent]] = []
        if recorded_history is not None:
            scheduled_by_name: list[HistoryEvent] = [
                e for e in recorded_history if e.event_type == HistoryEventType.ACTIVITY_SCHEDULED
            ]
            completed_by_name: list[HistoryEvent] = [
                e for e in recorded_history if e.event_type == HistoryEventType.ACTIVITY_COMPLETED
            ]
            self._recorded_activities = list(zip(scheduled_by_name, completed_by_name))

    def now(self) -> int:
        """Deterministic workflow timestamp (replaces datetime.now() / time.time())."""
        self._logical_tick += 1
        return self._base_epoch_seconds + self._logical_tick

    def uuid4(self, purpose: str = "id") -> str:
        """Deterministic UUIDv4-formatted token (replaces uuid.uuid4())."""
        self._uuid_counter += 1
        digest = hashlib.sha256(
            f"{self.workflow_id}:{self._uuid_counter}:{purpose}".encode("utf-8")
        ).hexdigest()
        return f"{digest[:8]}-{digest[8:12]}-4{digest[13:16]}-a{digest[17:20]}-{digest[20:32]}"

    def random_float(self) -> float:
        """Deterministic PRNG in [0.0, 1.0) (replaces random.random())."""
        self._rand_counter += 1
        digest = hashlib.sha256(
            f"{self.workflow_id}:rand:{self._rand_counter}".encode("utf-8")
        ).hexdigest()
        return int(digest[:8], 16) / 0x1_0000_0000

    def execute_activity(
        self,
        activity_name: str,
        arg: Any,
        *,
        start_to_close_timeout_s: int = 30,
    ) -> Any:
        """Execute an @activity.defn or return its recorded result during replay."""
        seq = len(self._commands)
        args_hash = _stable_hash({"arg": arg, "timeout": start_to_close_timeout_s})
        cmd = WorkflowCommand(
            seq=seq,
            command_type="ScheduleActivityTask",
            target=activity_name,
            args_hash=args_hash,
        )
        self._commands.append(cmd)

        if self._is_replaying:
            if seq >= len(self._recorded_activities):
                raise NonDeterminismError(
                    f"Replay emitted extra activity '{activity_name}' at seq={seq} "
                    f"not present in Event History (len={len(self._recorded_activities)})."
                )
            sched_ev, comp_ev = self._recorded_activities[seq]
            if sched_ev.name != activity_name or sched_ev.command_hash != args_hash:
                raise NonDeterminismError(
                    f"Non-deterministic replay at seq={seq}: expected activity '{sched_ev.name}' "
                    f"(hash={sched_ev.command_hash}), got '{activity_name}' (hash={args_hash})."
                )
            return comp_ev.payload

        handler = self._activity_handlers.get(activity_name)
        if handler is None:
            raise KeyError(f"No @activity.defn registered for '{activity_name}'")
        result = handler(arg)
        self._history_log.append(
            HistoryEvent(
                event_id=len(self._history_log) + 1,
                event_type=HistoryEventType.ACTIVITY_SCHEDULED,
                name=activity_name,
                payload=arg,
                command_hash=args_hash,
            )
        )
        self._history_log.append(
            HistoryEvent(
                event_id=len(self._history_log) + 1,
                event_type=HistoryEventType.ACTIVITY_COMPLETED,
                name=activity_name,
                payload=result,
                command_hash=args_hash,
            )
        )
        return result

    def send_signal(self, signal_name: str, payload: Any) -> None:
        self._signals.append((signal_name, payload))
        if not self._is_replaying:
            self._history_log.append(
                HistoryEvent(
                    event_id=len(self._history_log) + 1,
                    event_type=HistoryEventType.SIGNAL_RECEIVED,
                    name=signal_name,
                    payload=payload,
                )
            )

    def query_state(self) -> dict[str, Any]:
        """Read-only @workflow.query view."""
        return dict(self._state)

    def apply_update(
        self,
        update_name: str,
        payload: dict[str, Any],
        validator: Callable[[dict[str, Any]], None],
    ) -> dict[str, Any]:
        """Synchronous @workflow.update with @<fn>.validator pre-history guard."""
        validator(payload)
        self._state.update(payload)
        if not self._is_replaying:
            self._history_log.append(
                HistoryEvent(
                    event_id=len(self._history_log) + 1,
                    event_type=HistoryEventType.UPDATE_ACCEPTED,
                    name=update_name,
                    payload=payload,
                )
            )
        return dict(self._state)

    @property
    def history(self) -> list[HistoryEvent]:
        return list(self._history_log)

    @property
    def commands(self) -> tuple[WorkflowCommand, ...]:
        return tuple(self._commands)


def verify_workflow_replay(
    workflow_fn: Callable[[DeterministicWorkflowContext, Any], Any],
    workflow_id: str,
    initial_input: Any,
    recorded_history: list[HistoryEvent],
) -> ReplayVerificationResult:
    """Replay workflow_fn against recorded_history and assert 100% deterministic commands."""
    replay_ctx = DeterministicWorkflowContext(
        workflow_id=workflow_id,
        recorded_history=recorded_history,
    )
    try:
        output = workflow_fn(replay_ctx, initial_input)
    except NonDeterminismError as exc:
        return ReplayVerificationResult(
            is_deterministic=False,
            replayed_commands=replay_ctx.commands,
            divergence_error=str(exc),
        )
    if len(replay_ctx.commands) != len(replay_ctx._recorded_activities):
        return ReplayVerificationResult(
            is_deterministic=False,
            replayed_commands=replay_ctx.commands,
            divergence_error=(
                f"Replay emitted {len(replay_ctx.commands)} commands, "
                f"expected {len(replay_ctx._recorded_activities)}."
            ),
        )
    return ReplayVerificationResult(
        is_deterministic=True,
        replayed_commands=replay_ctx.commands,
        output=output,
    )


# ---------------------------------------------------------------------------
# Compensating Saga Coordinator (Forward + Reverse Idempotent Unwind)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class SagaStep:
    step_name: str
    idempotency_key: str
    forward_fn: Callable[[dict[str, Any]], dict[str, Any]]
    compensate_fn: Callable[[dict[str, Any]], dict[str, Any]]
    payload: dict[str, Any]


@dataclass(frozen=True)
class SagaOutcome:
    status: str
    completed_steps: tuple[str, ...]
    compensated_steps: tuple[str, ...]
    results: dict[str, Any]
    failed_step: str | None = None
    error: str | None = None


class SagaCoordinator:
    """Executes forward Saga steps and unwinds compensations in reverse order via WAL."""

    def __init__(self, wal: WriteAheadLog | None = None) -> None:
        self.wal = wal or WriteAheadLog()

    def run(self, steps: list[SagaStep]) -> SagaOutcome:
        completed_steps: list[str] = []
        compensations: list[tuple[str, str, Callable[[dict[str, Any]], dict[str, Any]], dict[str, Any]]] = []
        results: dict[str, Any] = {}

        for step in steps:
            try:
                res, _ = self.wal.execute_idempotent(
                    idempotency_key=step.idempotency_key,
                    operation=f"forward:{step.step_name}",
                    payload=step.payload,
                    fn=step.forward_fn,
                )
                completed_steps.append(step.step_name)
                results[step.step_name] = res
                compensations.append(
                    (
                        step.step_name,
                        f"{step.idempotency_key}:compensate",
                        step.compensate_fn,
                        res,
                    )
                )
            except Exception as exc:
                compensated_steps: list[str] = []
                for comp_name, comp_key, comp_fn, comp_payload in reversed(compensations):
                    comp_res, _ = self.wal.execute_idempotent(
                        idempotency_key=comp_key,
                        operation=f"compensate:{comp_name}",
                        payload=comp_payload,
                        fn=comp_fn,
                    )
                    results[f"{comp_name}:compensated"] = comp_res
                    compensated_steps.append(comp_name)
                return SagaOutcome(
                    status="COMPENSATED",
                    completed_steps=tuple(completed_steps),
                    compensated_steps=tuple(compensated_steps),
                    results=results,
                    failed_step=step.step_name,
                    error=str(exc),
                )

        return SagaOutcome(
            status="COMMITTED",
            completed_steps=tuple(completed_steps),
            compensated_steps=(),
            results=results,
        )


# ---------------------------------------------------------------------------
# Multi-Agent Context Isolation & Conflict Synthesis (SRC-010, SRC-017, SRC-018)
# ---------------------------------------------------------------------------


class SpecialistRole(StrEnum):
    COVERAGE_SPECIALIST = "coverage_specialist"
    FRAUD_SPECIALIST = "fraud_specialist"
    DAMAGE_ASSESSOR = "damage_assessor"


@dataclass(frozen=True)
class WorkerEvidence:
    role: SpecialistRole
    claim_id: str
    recommendation: str  # "APPROVE" | "DENY" | "ESCALATE"
    confidence: float
    condensed_summary: str
    cited_facts: tuple[str, ...]
    context_tokens_used: int
    raw_tool_dump_tokens: int


@dataclass(frozen=True)
class ConflictResolution:
    claim_id: str
    has_conflict: bool
    conflicting_roles: tuple[SpecialistRole, ...]
    final_decision: str  # "APPROVE" | "DENY" | "HUMAN_ESCALATION"
    requires_human_approval: bool
    rationale: str
    evidence_list: tuple[WorkerEvidence, ...]
    context_savings_ratio: float


def should_use_multi_agent(
    *,
    requires_parallel_specialists: bool,
    shared_mutable_context_required: bool,
    is_tightly_coupled_sequential: bool,
    single_prompt_sufficient: bool,
) -> tuple[bool, str]:
    """Decision gate encoding when multi-agent is justified vs. harmful."""
    if single_prompt_sufficient:
        return False, "Single prompt or deterministic workflow suffices; avoid multi-agent overhead."
    if shared_mutable_context_required:
        return False, "All steps require the exact same shared context; isolation adds drift."
    if is_tightly_coupled_sequential:
        return False, "Tightly coupled sequential dependencies perform worse under split contexts."
    if requires_parallel_specialists:
        return True, "Independent specialist domains benefit from isolated contexts and synthesis."
    return False, "Default to single bounded agent loop unless parallel specialization is required."


class IsolatedMultiAgentInvestigator:
    """Orchestrator-Workers pattern with strict context isolation and conflict synthesis."""

    def __init__(self, high_value_threshold_usd: float = 10_000.0) -> None:
        self.high_value_threshold_usd = high_value_threshold_usd

    def run_isolated_worker(
        self,
        role: SpecialistRole,
        claim_packet: dict[str, Any],
    ) -> WorkerEvidence:
        """Execute a specialist worker seeing ONLY its scoped slice of the claim packet."""
        claim_id = str(claim_packet["claim_id"])
        if role == SpecialistRole.COVERAGE_SPECIALIST:
            policy_active = bool(claim_packet.get("policy_active", True))
            covered_peril = str(claim_packet.get("peril", "hail")) in {"hail", "wind", "fire"}
            rec = "APPROVE" if (policy_active and covered_peril) else "DENY"
            summary = f"Policy active={policy_active}, peril={claim_packet.get('peril')} -> {rec}."
            return WorkerEvidence(
                role=role,
                claim_id=claim_id,
                recommendation=rec,
                confidence=0.92,
                condensed_summary=summary,
                cited_facts=(f"policy_active={policy_active}", f"peril={claim_packet.get('peril')}"),
                context_tokens_used=420,
                raw_tool_dump_tokens=2_800,
            )

        if role == SpecialistRole.FRAUD_SPECIALIST:
            fraud_score = float(claim_packet.get("fraud_score", 0.1))
            if fraud_score >= 0.75:
                rec = "DENY"
            elif fraud_score >= 0.45:
                rec = "ESCALATE"
            else:
                rec = "APPROVE"
            summary = f"Fraud score={fraud_score:.2f} -> {rec}."
            return WorkerEvidence(
                role=role,
                claim_id=claim_id,
                recommendation=rec,
                confidence=0.88,
                condensed_summary=summary,
                cited_facts=(f"fraud_score={fraud_score:.2f}",),
                context_tokens_used=380,
                raw_tool_dump_tokens=3_400,
            )

        estimate_usd = float(claim_packet.get("estimate_usd", 2_500.0))
        rec = "ESCALATE" if estimate_usd > self.high_value_threshold_usd else "APPROVE"
        summary = f"Estimate=${estimate_usd:,.2f} (threshold=${self.high_value_threshold_usd:,.2f}) -> {rec}."
        return WorkerEvidence(
            role=role,
            claim_id=claim_id,
            recommendation=rec,
            confidence=0.90,
            condensed_summary=summary,
            cited_facts=(f"estimate_usd={estimate_usd:.2f}",),
            context_tokens_used=310,
            raw_tool_dump_tokens=2_100,
        )

    def synthesize(
        self,
        claim_packet: dict[str, Any],
        evidence_list: list[WorkerEvidence],
    ) -> ConflictResolution:
        """Synthesize isolated worker evidence and escalate on conflict or high value."""
        claim_id = str(claim_packet["claim_id"])
        recommendations = {ev.recommendation for ev in evidence_list}
        has_conflict = len(recommendations) > 1 or "ESCALATE" in recommendations

        conflicting_roles: tuple[SpecialistRole, ...] = ()
        if len(recommendations) > 1:
            conflicting_roles = tuple(ev.role for ev in evidence_list)

        total_raw = sum(ev.raw_tool_dump_tokens for ev in evidence_list)
        total_condensed = sum(ev.context_tokens_used for ev in evidence_list)
        savings_ratio = round(1.0 - (total_condensed / total_raw), 4) if total_raw > 0 else 0.0

        if has_conflict:
            return ConflictResolution(
                claim_id=claim_id,
                has_conflict=True,
                conflicting_roles=conflicting_roles,
                final_decision="HUMAN_ESCALATION",
                requires_human_approval=True,
                rationale=(
                    "Isolated specialists disagree or flagged escalation: "
                    + "; ".join(f"{ev.role.value}={ev.recommendation}" for ev in evidence_list)
                ),
                evidence_list=tuple(evidence_list),
                context_savings_ratio=savings_ratio,
            )

        unanimous = next(iter(recommendations))
        return ConflictResolution(
            claim_id=claim_id,
            has_conflict=False,
            conflicting_roles=(),
            final_decision=unanimous,
            requires_human_approval=False,
            rationale=f"Unanimous specialist recommendation: {unanimous}.",
            evidence_list=tuple(evidence_list),
            context_savings_ratio=savings_ratio,
        )

    def investigate_claim(self, claim_packet: dict[str, Any]) -> ConflictResolution:
        evidence = [
            self.run_isolated_worker(role, claim_packet)
            for role in (
                SpecialistRole.COVERAGE_SPECIALIST,
                SpecialistRole.FRAUD_SPECIALIST,
                SpecialistRole.DAMAGE_ASSESSOR,
            )
        ]
        return self.synthesize(claim_packet, evidence)


# ---------------------------------------------------------------------------
# Optional SDK Detection & P6 Demonstration Report
# ---------------------------------------------------------------------------


def optional_sdk_status() -> dict[str, bool]:
    return {
        "temporalio": importlib.util.find_spec("temporalio") is not None,
        "langgraph": importlib.util.find_spec("langgraph") is not None,
        "anthropic": importlib.util.find_spec("anthropic") is not None,
        "agent_framework": importlib.util.find_spec("agent_framework") is not None,
    }


def run_p6_claims_durability_report() -> dict[str, Any]:
    """Run an offline end-to-end P6 durability, replay, Saga & multi-agent report."""
    # 1. WAL idempotency & crash reconciliation
    wal = WriteAheadLog()
    side_effect_calls = 0

    def reserve_payout(payload: dict[str, Any]) -> dict[str, Any]:
        nonlocal side_effect_calls
        side_effect_calls += 1
        return {"ledger_tx": f"TX-{payload['claim_id']}", "amount_usd": payload["amount_usd"]}

    _, replayed_first = wal.execute_idempotent(
        "payout:CLM-900", "reserve_payout", {"claim_id": "CLM-900", "amount_usd": 4200}, reserve_payout
    )
    _, replayed_second = wal.execute_idempotent(
        "payout:CLM-900", "reserve_payout", {"claim_id": "CLM-900", "amount_usd": 4200}, reserve_payout
    )

    crash_wal = WriteAheadLog()
    crash_wal.begin_intent("payout:CLM-901", "reserve_payout", {"claim_id": "CLM-901"})
    reconciled = crash_wal.reconcile_pending(
        "payout:CLM-901",
        lambda key: (True, {"ledger_tx": f"RECONCILED-{key}"}),
    )

    # 2. Deterministic Replay Engine
    def claims_workflow(ctx: DeterministicWorkflowContext, claim_id: str) -> dict[str, Any]:
        ts = ctx.now()
        run_id = ctx.uuid4("run")
        triage = ctx.execute_activity("triage_claim", {"claim_id": claim_id, "ts": ts})
        return {"run_id": run_id, "triage": triage}

    live_ctx = DeterministicWorkflowContext(
        "wf-CLM-900",
        activity_handlers={"triage_claim": lambda arg: {"claim_id": arg["claim_id"], "tier": "fast"}},
    )
    claims_workflow(live_ctx, "CLM-900")
    good_replay = verify_workflow_replay(claims_workflow, "wf-CLM-900", "CLM-900", live_ctx.history)

    bad_counter = 0

    def buggy_nondeterministic_workflow(ctx: DeterministicWorkflowContext, claim_id: str) -> dict[str, Any]:
        nonlocal bad_counter
        bad_counter += 1
        # Simulates non-deterministic wall clock / random drift on replay
        return ctx.execute_activity("triage_claim", {"claim_id": claim_id, "ts": bad_counter})

    bad_live = DeterministicWorkflowContext(
        "wf-BAD",
        activity_handlers={"triage_claim": lambda arg: {"ok": True}},
    )
    buggy_nondeterministic_workflow(bad_live, "CLM-900")
    bad_replay = verify_workflow_replay(
        buggy_nondeterministic_workflow, "wf-BAD", "CLM-900", bad_live.history
    )

    # 3. Compensating Saga
    saga_wal = WriteAheadLog()
    saga = SagaCoordinator(saga_wal)
    comp_calls: list[str] = []

    def fail_settlement(_: dict[str, Any]) -> dict[str, Any]:
        raise RuntimeError("ACH gateway timeout")

    steps = [
        SagaStep(
            step_name="update_claim_status",
            idempotency_key="saga:CLM-902:status",
            forward_fn=lambda p: {"status": "PAYOUT_PENDING", "claim_id": p["claim_id"]},
            compensate_fn=lambda p: (comp_calls.append("revert_status"), {"reverted": p["claim_id"]})[1],
            payload={"claim_id": "CLM-902"},
        ),
        SagaStep(
            step_name="reserve_funds",
            idempotency_key="saga:CLM-902:reserve",
            forward_fn=lambda p: {"hold_id": "HOLD-77", "amount": p["amount"]},
            compensate_fn=lambda p: (comp_calls.append("release_hold"), {"released": p["hold_id"]})[1],
            payload={"amount": 5500},
        ),
        SagaStep(
            step_name="disburse_ach",
            idempotency_key="saga:CLM-902:ach",
            forward_fn=fail_settlement,
            compensate_fn=lambda p: {"noop": True},
            payload={"amount": 5500},
        ),
    ]
    saga_outcome = saga.run(steps)
    # Re-run compensation key to prove idempotency on retry
    _, comp_replayed = saga_wal.execute_idempotent(
        "saga:CLM-902:reserve:compensate",
        "compensate:reserve_funds",
        {"hold_id": "HOLD-77", "amount": 5500},
        lambda p: (comp_calls.append("release_hold"), {"released": p["hold_id"]})[1],
    )

    # 4. Multi-Agent Context Isolation & Conflict Synthesis
    investigator = IsolatedMultiAgentInvestigator()
    resolution = investigator.investigate_claim(
        {
            "claim_id": "CLM-903",
            "policy_active": True,
            "peril": "hail",
            "fraud_score": 0.82,
            "estimate_usd": 6_400.0,
        }
    )
    use_ma_seq, _ = should_use_multi_agent(
        requires_parallel_specialists=False,
        shared_mutable_context_required=False,
        is_tightly_coupled_sequential=True,
        single_prompt_sufficient=False,
    )

    return {
        "optional_sdks": optional_sdk_status(),
        "wal_idempotent_replay_short_circuited": (not replayed_first) and replayed_second and side_effect_calls == 1,
        "wal_crash_reconciled_state": reconciled.state.value,
        "replay_deterministic_verified": good_replay.is_deterministic,
        "replay_nondeterminism_caught": not bad_replay.is_deterministic,
        "saga_status": saga_outcome.status,
        "saga_compensated_steps": list(saga_outcome.compensated_steps),
        "saga_compensation_idempotent_on_retry": comp_replayed and len(comp_calls) == 2,
        "multi_agent_conflict_detected": resolution.has_conflict,
        "multi_agent_final_decision": resolution.final_decision,
        "multi_agent_context_savings_ratio": resolution.context_savings_ratio,
        "single_agent_preferred_when_sequential": not use_ma_seq,
    }


if __name__ == "__main__":
    print(json.dumps(run_p6_claims_durability_report(), indent=2))
