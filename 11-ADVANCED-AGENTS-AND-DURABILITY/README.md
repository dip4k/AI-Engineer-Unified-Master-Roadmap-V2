# M11 — Advanced Agents & Durability

- **Module ID:** `M11`
- **Tier:** `Advanced`
- **Prerequisites:** `M06` ([Agents & Orchestration](../06-AGENTS-AND-ORCHESTRATION/README.md)), `M08` ([AI Security & Governance](../08-AI-SECURITY-AND-GOVERNANCE/README.md)), `M09` ([Observability & SRE for AI Systems](../09-OBSERVABILITY-AND-SRE/README.md)), `M10` ([Cost, Latency & Scale Engineering](../10-COST-LATENCY-AND-SCALE/README.md)) (see [Prerequisite Map](../00-LEARNING-GUIDE/Prerequisite-Map.md))
- **Canonical Ownership Scope:** WAL-before-side-effect (`PENDING -> COMMITTED | COMPENSATED`), event-sourced deterministic replay (`temporalio` `1.37.0` / `1.35.0+`: `@workflow.defn`, `@activity.defn`, `workflow.now()`, `workflow.uuid4()`, Signals/Queries/Updates + `@<fn>.validator`), compensating Sagas, and multi-agent context isolation, shared-state contention & conflict synthesis (plus when multi-agent is NOT justified).
- **Default Stack:** Python 3.12+ (stdlib `unittest`, `dataclasses`, `enum`, `hashlib`, `json`, `importlib.util`; optional `temporalio>=1.35.0,<2`, `langgraph>=1.2.24,<2`, `anthropic>=2.14.0,<3`, `agent-framework`)
- **Source Ledger IDs:** `SRC-010`, `SRC-011`, `SRC-017`, `SRC-018`, `SRC-048`, `SRC-049`, `SRC-050`, `SRC-052`, `SRC-086`
- **Last Verified Date:** `2026-11-30`

---

## 1. Overview and motivation

### Why this matters
In our **Insurance Claims AI (`P6` Durable Claims Investigation & Saga Recovery)**, a long-running storm-damage claim investigation spans three specialist checks (Coverage, Fraud, Damage Assessment), reserves `$5,500` in the claims ledger, updates the claim status, and dispatches an **Automated Clearing House (ACH)** bank transfer payout. When a worker pod restarts mid-flight or the ACH gateway times out, naive agent orchestrators suffer four catastrophic production failures:

1. **Duplicate payouts on crash recovery:** A worker issues an external payout and crashes before writing its checkpoint. Without a **Write-Ahead Log (WAL)**—an intent record saved *before* calling the external API—the restarted worker re-runs the payout step and pays the claimant twice.
2. **Non-deterministic replay divergence:** Temporal tracks workflow progress in an **Event History**, an append-only log of every step, timer, and external result recorded so far. If a workflow calls `datetime.now()` or `uuid.uuid4()` directly inside `@workflow.defn`, a restarted worker generates a different timestamp or ID during replay, diverging from the saved log and halting with a `NonDeterminismError`.
3. **Uncompensated partial Sagas:** Step 1 updates the claim to `PAYOUT_PENDING`, Step 2 places a `$5,500` reserve hold, and Step 3 (`disburse_ach`) fails. Without a **Saga**—a pattern where each completed step registers an explicit "undo" (compensating) action to run in reverse order on failure—the claim stays permanently stuck with locked funds.
4. **Context rot and silent conflict averaging in multi-agent systems:** Passing raw `3,000`-token tool dumps between agents bloats context, and averaging `Coverage=APPROVE` with `Fraud=DENY` hides high-risk fraud instead of escalating to a human reviewer.

This module teaches you how to build crash-safe durable workflows, enforce deterministic replay invariants, unwind failed Sagas idempotently, and isolate multi-agent contexts—verified offline in [durable_agents.py](./durable_agents.py).

### Prerequisites
- **Completed `M06`, `M08`, `M09`, and `M10`:**
  - Single-agent bounded loops, 5 workflow patterns, and LangGraph `interrupt()`/`PostgresSaver` -> [M06 Agents & Orchestration](../06-AGENTS-AND-ORCHESTRATION/README.md).
  - Threat modeling, Least Agency, and **Zero Data Retention (ZDR)** boundaries -> [M08 AI Security & Governance](../08-AI-SECURITY-AND-GOVERNANCE/README.md).
  - **OpenTelemetry (OTel)** GenAI tracing, `429`/`529` error taxonomy, and burn-rate **Service Level Objectives (SLOs)** -> [M09 Observability & SRE](../09-OBSERVABILITY-AND-SRE/README.md).
  - Token-bucket reservation/settlement, Batch+Cache stacking, and cost engineering -> [M10 Cost, Latency & Scale](../10-COST-LATENCY-AND-SCALE/README.md).
  - CoALA memory & compaction mechanics -> [M03 Context Engineering](../03-CONTEXT-ENGINEERING/README.md).
- **Explicit Scope Boundaries (Deferred to Other Modules):**
  - Coding-agent fleets, `--worktree` isolation, and CI/CD PR automation -> [M12 Coding Agents & AI SDLC](../12-CODING-AGENTS-AND-AI-SDLC/README.md).

With those scope boundaries clear, the next section translates these four failure modes into concrete engineering skills you will verify offline.

---

## 2. Learning objectives

By the end of this module, you can:
1. **Explain** two-phase WAL-before-side-effect (`PENDING -> COMMITTED | COMPENSATED`), Temporal Event History deterministic replay, and Saga reverse compensation.
2. **Compare** Temporal Event History replay, LangGraph `PostgresSaver`, Microsoft Agent Framework Durable Task Extensions, and single-agent vs. isolated multi-agent topologies.
3. **Implement** an offline-reproducible Python 3.12+ `P6` engine ([durable_agents.py](./durable_agents.py)) with `WriteAheadLog`, `DeterministicWorkflowContext` + `verify_workflow_replay`, `SagaCoordinator`, and `IsolatedMultiAgentInvestigator`.
4. **Evaluate** context-window savings from isolated worker subagents (`condensed_summary` vs. raw tool dumps) and verify `100%` command determinism across Event History replays.
5. **Troubleshoot** `InFlightCrashDetectedError` (`PENDING` WAL entries), `NonDeterminismError` caused by `datetime.now()`/`uuid.uuid4()`/`random` inside workflows, partial Saga leaks, and multi-agent conflict deadlocks.
6. **Design & Justify** when to use isolated multi-agent Orchestrator-Workers versus a single bounded agent or deterministic workflow (`should_use_multi_agent`).

Before examining the formal state machines and replay logs, let's build an intuitive mental model for how crash-safe execution works.

---

## 3. Plain-language mental model

Think of durable agent execution like **an aircraft flight data recorder paired with an escrow closing attorney**:

1. **WAL-Before-Side-Effect is the escrow intent ledger:** Before wiring money, the attorney writes *"INTENT: Wire $5,500 for CLM-900 (PENDING)"* to a durable ledger. If the office loses power mid-wire, the next attorney sees `PENDING`, calls the bank to verify whether the wire actually landed (`reconcile_pending()`), and either marks `COMMITTED` or cancels cleanly—never wiring twice.
2. **Temporal Event History is the flight data recorder:** Every external action (`@activity.defn`) and its result are recorded in order. If the autopilot restarts, it replays the script from the top using the exact recorded clock (`workflow.now()`) and IDs (`workflow.uuid4()`), skipping already-completed external actions and resuming right where it crashed.
3. **A Saga is a reversible closing checklist:** If Step 3 (final disbursement) fails, the attorney walks backward through Steps 2 and 1 in reverse order, releasing the funds hold and reverting the claim status idempotently.
4. **Isolated Multi-Agent Workers are specialist appraisers in separate rooms:** The Fraud Specialist and Coverage Specialist inspect only their scoped evidence in separate rooms and hand the lead adjuster a 1-page memo—not 50 pages of raw background dumps. If their memos disagree, the lead adjuster escalates to a human rather than averaging `"Approve"` and `"Deny"`.

> **Where the analogy breaks:** Unlike physical paper ledgers, distributed LLM workflows can fail *between* an external API returning `200 OK` and your process recording `COMMITTED`. Every external mutation must therefore carry an `idempotency_key` that the downstream service or reconciliation probe can inspect.

Now let's trace the exact state transitions, replay sequences, and isolation rules that turn that mental model into crash-safe code.

---

## 4. Concepts and mechanics

### 4.1 WAL-Before-Side-Effect & Crash Recovery
A **Write-Ahead Log (WAL)** guarantees at-most-once side-effect execution across process crashes:
```text
1. begin_intent(idempotency_key, op, payload)
     ├── Key is COMMITTED / COMPENSATED ──▶ Short-circuit (return cached result; 0 side effects)
     ├── Key is PENDING                  ──▶ Crash detected! Call reconcile_pending(external_probe)
     └── Key is new                      ──▶ Persist PENDING *before* calling external API
2. Execute external side effect with idempotency_key
3. commit_intent(idempotency_key, result) ──▶ State becomes COMMITTED
```
- **Why `PENDING` before the call matters:** If the crash happens *after* the external call succeeds but *before* `commit_intent()`, the `PENDING` record forces explicit reconciliation (`reconcile_pending()`) instead of blind retry.
- **Payload hash guard:** Reusing an `idempotency_key` with a different payload hash raises `ValueError` immediately to prevent silent corruption.

Here is a worked WAL and replay trace for `payout:CLM-900` (`$5,500`) across an in-flight worker crash and recovery:

| Step / Event | `idempotency_key` | WAL State | Event History / Probe | Action Taken |
|---|---|---|---|---|
| `1. begin_intent` | `payout:CLM-900` | `None -> PENDING` | Persist intent + payload hash | Write WAL before calling bank API |
| `2. Crash mid-call` | `payout:CLM-900` | `PENDING` | Bank returned `200 OK`; worker OOM-killed | `commit_intent()` never ran |
| `3. Restart -> begin_intent` | `payout:CLM-900` | `PENDING` | Raises `InFlightCrashDetectedError` | Blocks blind duplicate payout |
| `4. reconcile_pending` | `payout:CLM-900` | `PENDING -> COMMITTED` | External probe confirms bank tx landed | Marks `COMMITTED` (0 duplicate calls) |
| `5. Replay begin_intent` | `payout:CLM-900` | `COMMITTED` | Cached result returned | Short-circuits immediately |

### 4.2 Event-Sourced Deterministic Replay
In Temporal's Python SDK, durable workflows separate decision logic from external side effects so a crashed worker can fast-forward safely back to where it stopped:
- **`@workflow.defn` / `@workflow.run` (Deterministic Orchestration):** Holds only deterministic control flow. When a worker restarts, Temporal replays the recorded **Event History** (the append-only log of past commands and results) from line 1. Whenever the code reaches an activity call that already has a matching `ACTIVITY_COMPLETED` event in history, Temporal skips calling the external service and immediately returns the saved result—advancing cleanly to the exact line where the crash occurred.
- **`@activity.defn` (Non-Deterministic I/O):** All Large Language Model (LLM) calls, database writes, HTTP requests, and file I/O live here, invoked via `workflow.execute_activity(..., start_to_close_timeout=...)`.

```mermaid
---
config:
  fontFamily: "Arial, sans-serif"
---
sequenceDiagram
  participant Worker as "Recovered Worker<br/>(@workflow.defn)"
  participant History as "Temporal Event<br/>History"
  participant Activity as "Activity Worker<br/>(@activity.defn)"
  Worker->>History: Replay from Event 1
  History-->>Worker: "ACTIVITY_COMPLETED (triage)<br/>-> cached result"
  Note over Worker: Skips external LLM call<br/>for triage_claim
  Worker->>History: "Request next command<br/>(disburse_ach)"
  History-->>Worker: "No completion event<br/>recorded yet"
  Worker->>Activity: "Execute disburse_ach<br/>(live side effect)"
  Activity-->>History: Record ACTIVITY_COMPLETED
```

**Deterministic Replay Invariant (Forbidden inside `@workflow.defn`):**
- Never call `datetime.now()`, `time.time()`, `random.*`, `uuid.uuid4()`, global mutable state, or direct network/DB I/O inside `@workflow.defn`—otherwise replay produces different commands than the saved history and raises `NonDeterminismError`.
- Always use `workflow.now()`, `workflow.uuid4()`, `workflow.random()`, and isolate I/O in `@activity.defn`.

**Workflow Interaction Primitives:**
- **`@workflow.query`:** Synchronous, read-only state inspection. Never mutates state or writes Event History.
- **`@workflow.signal`:** Asynchronous fire-and-forget message delivered into Event History (e.g., `human_approval_received`).
- **`@workflow.update` + `@<fn>.validator`:** Synchronous tracked mutation that returns a result to the caller. The `@<fn>.validator` runs **before** the update is written to Event History—rejecting invalid payloads (`UpdateValidationError`) cleanly without polluting history.

### 4.3 Compensating Sagas
Distributed workflows cannot hold multi-service **Atomicity, Consistency, Isolation, and Durability (ACID)** database locks—single all-or-nothing database transactions—across independent LLM APIs and bank payment gateways. A **Saga** achieves eventual consistency through explicit undo steps:
1. Immediately after each forward step `i` commits, push `(compensate_fn_i, forward_result_i)` onto a compensation stack.
2. If forward step `k` raises an error, iterate `reversed(compensations)` from `k-1` down to `1`.
3. Guard **every compensation** with its own WAL `idempotency_key` (`"{step_key}:compensate"`) so a crash during rollback never double-reverses a step.

```mermaid
---
config:
  fontFamily: "Arial, sans-serif"
  flowchart:
    htmlLabels: false
    padding: 16
---
flowchart TD
  S1["Step 1:\nupdate_claim_status"] -->|"Push compensate_1"| S2["Step 2:\nreserve_funds"]
  S2 -->|"Push compensate_2"| S3["Step 3:\ndisburse_ach"]
  S3 -->|"Failure"| C2["Undo Step 2:\nrelease_hold (WAL-keyed)"]
  C2 --> C1["Undo Step 1:\nrevert_status (WAL-keyed)"]
  C1 --> Done["Saga Status:\nCOMPENSATED"]
```

### 4.4 Multi-Agent Context Isolation, Conflict Synthesis & Cross-Boundary A2A
- **Context Isolation:** In the Orchestrator-Workers pattern, each specialist subagent (`Coverage`, `Fraud`, `Damage`) runs in a **separate context window** with scoped tools and receives only its relevant claim slice. Raw `2,000`–`3,500`-token tool dumps stay inside the worker; only a condensed `WorkerEvidence` summary (`~300`–`420` tokens, `> 80%` context savings) returns to the orchestrator.
- **Conflict Synthesis:** When workers disagree (e.g., `Coverage=APPROVE` vs. `Fraud=DENY`) or any worker flags `ESCALATE`, the orchestrator **must not** average scores or silently pick a winner—it routes to `HUMAN_ESCALATION` with `requires_human_approval=True`.
- **Cross-Boundary Multi-Agent Delegation (`A2A`):** When delegation crosses organizational, runtime, or vendor boundaries (rather than staying inside one Python process), use the **Agent2Agent (A2A) Protocol**—covered in [M05 Tools, API & MCP](../05-TOOLS-API-AND-MCP/README.md)—which standardizes `AgentCard` capability discovery and JSON-RPC / Server-Sent Events (SSE) task delegation across independent agents.
- **When NOT to Use Multi-Agent:**
  1. A single prompt or deterministic workflow (`if`/`else` + parallel tool calls) already solves the task.
  2. All steps require the **exact same shared mutable context** (splitting contexts introduces drift and synchronization overhead).
  3. Steps are **tightly coupled sequential dependencies** where each step needs full prior reasoning traces.

### 4.5 Durable Runtime Ecosystem Comparison
- **Temporal:** Event-sourced deterministic replay; excels at multi-day/month workflows, Signals/Updates, and cross-service Sagas, at the cost of strict `@workflow.defn` determinism rules.
- **LangGraph + `PostgresSaver`:** Graph-state checkpointing (`sync`/`async`/`exit` durability) with **Human-in-the-Loop (HITL)** pausing via `interrupt()` and resumption via `Command(resume=...)`. When a node calls `interrupt()`, LangGraph saves the graph state to Postgres and yields control to the caller; when the human supplies a response through `Command(resume=...)`, LangGraph reloads the checkpoint and **re-executes that interrupted node from its very first line**. Because of this node-level re-execution, any external side effect placed *before* `interrupt()` inside the same node will fire twice unless guarded by a WAL or `idempotency_key` ([M06](../06-AGENTS-AND-ORCHESTRATION/README.md)).
- **Microsoft Agent Framework + Durable Task Extensions:** Unifies Semantic Kernel and AutoGen with Azure Durable Task orchestration for polyglot Python/.NET enterprise teams.

With those durability mechanics in mind, let's look at a minimal Python trace before running the full `P6` verification suite.

---

## 5. Engineering patterns and implementation

### Recommended Python 3.12+ patterns
1. **WAL-Guarded Side Effects (`WriteAheadLog.execute_idempotent`):** Wrap every external mutation in `begin_intent()` -> side effect -> `commit_intent()`, and expose `reconcile_pending()` for crash recovery.
2. **Pre-History Update Validation (`DeterministicWorkflowContext.apply_update`):** Validate human-approval or payout-adjustment payloads *before* appending `UPDATE_ACCEPTED` to Event History so bad requests never cause replay bloat.
3. **Idempotent Reverse Sagas (`SagaCoordinator.run`):** Key both forward (`saga:{id}:{step}`) and compensation (`saga:{id}:{step}:compensate`) calls in the WAL.
4. **Explicit Multi-Agent Gate (`should_use_multi_agent`):** Require `requires_parallel_specialists=True` and `shared_mutable_context_required=False` and `is_tightly_coupled_sequential=False` before spawning isolated subagents.

### Minimal WAL + `@workflow.defn` trace snippet
Before inspecting the full `durable_agents.py` engine, here is how a minimal 12-line deterministic workflow pairs `workflow.now()` with `begin_intent()` to prevent duplicate payouts on replay:

```python
@workflow.defn
class ClaimPayoutWorkflow:
    @workflow.run
    async def run(self, claim_id: str, amount_usd: float) -> str:
        key = f"payout:{claim_id}:{workflow.uuid4()}"
        if wal.begin_intent(key, "disburse_ach", {"amount": amount_usd}) == "COMMITTED":
            return wal.cached_result(key)
        tx_id = await workflow.execute_activity(
            disburse_ach, args=[claim_id, amount_usd, workflow.now().isoformat()],
            start_to_close_timeout=timedelta(seconds=30),
        )
        wal.commit_intent(key, tx_id)
        return tx_id
```

### Worked example
The complete offline-reproducible `P6` engine lives in [durable_agents.py](./durable_agents.py) and its 9-test `unittest` suite lives in [tests/test_durable_agents.py](./tests/test_durable_agents.py).

Run the report and unit tests:
```powershell
python 11-ADVANCED-AGENTS-AND-DURABILITY/durable_agents.py
python -m unittest discover -s 11-ADVANCED-AGENTS-AND-DURABILITY/tests -v
```

Exact expected output from `durable_agents.py` (with `anthropic` installed and optional `temporalio`/`langgraph`/`agent_framework` absent):
```json
{
  "optional_sdks": {
    "temporalio": false,
    "langgraph": false,
    "anthropic": true,
    "agent_framework": false
  },
  "wal_idempotent_replay_short_circuited": true,
  "wal_crash_reconciled_state": "COMMITTED",
  "replay_deterministic_verified": true,
  "replay_nondeterminism_caught": true,
  "saga_status": "COMPENSATED",
  "saga_compensated_steps": [
    "reserve_funds",
    "update_claim_status"
  ],
  "saga_compensation_idempotent_on_retry": true,
  "multi_agent_conflict_detected": true,
  "multi_agent_final_decision": "HUMAN_ESCALATION",
  "multi_agent_context_savings_ratio": 0.8663,
  "single_agent_preferred_when_sequential": true
}
```

**What this output proves:** The WAL short-circuits duplicate replays and reconciles `PENDING` crashes to `COMMITTED`, deterministic replay passes while catching `datetime.now()`/`uuid.uuid4()` drift, the failed Saga unwinds `reserve_funds` then `update_claim_status` idempotently, and isolated specialists save `86.63%` of orchestrator context while escalating conflicts to a human.

With those invariants verified locally, let's compare when each durable runtime and agent topology fits production constraints.

---

## 6. Alternatives and trade-offs

### Decision guide

| Option | Best When | Avoid When | Cost & Latency | Reliability & Complexity | Security & Ops Impact |
|---|---|---|---|---|---|
| **WAL + Task Queue (Custom)** | Simple 2–3 step pipelines needing strict `idempotency_key` safety | Multi-day sleeps, complex fan-out, or Signals/Updates | Lowest infra cost; minimal overhead | Low–medium complexity; you own worker scheduling | Full control over Personally Identifiable Information (PII) & ZDR in your DB |
| **Temporal (`temporalio` `1.37.0`)** | Long-horizon Sagas, Signals/Queries/Updates, strict audit history | Short `< 5s` stateless calls or teams unwilling to enforce determinism | Temporal Cloud/cluster cost; sub-100ms replay | Highest durability; strict `@workflow.defn` rules | Sensitive args in Event History need Data Converter encryption |
| **LangGraph `PostgresSaver` (`1.2.24`)** | Stateful graph agents with `interrupt()` HITL and Python-native DX | Cross-service multi-day Sagas requiring native timers/Updates | Postgres storage cost; low checkpoint latency | High reliability; must guard side effects on node resume | Keep PII scrubbed in Postgres checkpointer |
| **Microsoft Agent Framework (`v1.0 GA`)** | Polyglot Python + .NET enterprise teams on Azure Durable Task | Non-Azure shops or lightweight single-process scripts | Azure Functions / Durable Task billing | High enterprise integration; newer ecosystem | Integrates with Entra ID & Azure RBAC |
| **Isolated Multi-Agent vs. Single Agent** | Parallel independent domains with noisy raw tool dumps (`> 2K` tokens each) | Shared mutable context, sequential chains, or simple prompts | `2x`–`4x` LLM calls; saves orchestrator context tokens | Higher coordination complexity; needs conflict synthesis | Narrow per-worker tool permissions (Least Agency, [M08](../08-AI-SECURITY-AND-GOVERNANCE/README.md)) |

Choosing the right runtime only protects you if you also guard against the operational failure modes that break durability in production.

---

## 7. Production and failure modes

### Production concerns & failure scenarios

1. **Double Payout After Crash Between External Call and Commit**
   - **Symptom:** Claimant receives two `$4,200` payouts after a worker OOM-kills.
   - **Evidence:** `WriteAheadLog` shows `PENDING` for `payout:CLM-900`, but retry code skipped reconciliation and issued a fresh `POST /payouts`.
   - **Root cause:** Side effect executed without `reconcile_pending()` probing the payment ledger for `idempotency_key="payout:CLM-900"`.
   - **Immediate remediation & permanent fix:** Enforce `begin_intent()` raising `InFlightCrashDetectedError` on `PENDING`, and always run `reconcile_pending()` before retrying.
   - **Regression test & monitoring:** `test_wal_pending_crash_detection_and_reconciliation`; alert on any WAL record stuck in `PENDING > 60s`.

2. **Temporal `NonDeterminismError` After Workflow Deployment**
   - **Symptom:** Running workflows stall with `NonDeterminismError` immediately after a code deploy or worker restart.
   - **Evidence:** `verify_workflow_replay` reports `expected activity 'triage_claim' (hash=a1b2...), got 'triage_claim' (hash=c3d4...)`.
   - **Root cause:** Developer used `datetime.now()` or `uuid.uuid4()` inside `@workflow.defn`, or changed activity branching without `workflow.patched()`.
   - **Immediate remediation & permanent fix:** Replace `datetime.now()`/`uuid.uuid4()`/`random` with `workflow.now()`/`workflow.uuid4()`/`workflow.random()` and run `verify_workflow_replay` in CI.
   - **Regression test & monitoring:** `test_deterministic_replay_passes_and_catches_drift`; alert on `temporal_workflow_task_replay_failure_total > 0`.

3. **Uncompensated Saga Leaves Phantom Ledger Holds**
   - **Symptom:** Failed ACH disbursements leave thousands of dollars in `HOLD` status indefinitely.
   - **Evidence:** `SagaOutcome` has `failed_step="disburse_ach"`, `compensated_steps=()`, or duplicate `release_hold` errors on retry.
   - **Root cause:** Forward steps lacked reverse compensation registration, or compensations were not WAL-idempotent.
   - **Immediate remediation & permanent fix:** Use `SagaCoordinator` to register `(compensate_fn, res)` immediately after each forward step and key compensations in `WriteAheadLog`.
   - **Regression test & monitoring:** `test_saga_reverse_compensation_and_idempotent_retry`; alert when `saga_status == "COMPENSATION_FAILED"`.

4. **Silent Conflict Averaging in Multi-Agent Triage**
   - **Symptom:** High-fraud claim (`fraud_score=0.85`) is auto-approved because Coverage and Damage workers voted `APPROVE`.
   - **Evidence:** `WorkerEvidence` shows `FRAUD_SPECIALIST=DENY` overridden by `2-to-1` majority vote.
   - **Root cause:** Orchestrator used naive majority voting instead of conflict synthesis.
   - **Immediate remediation & permanent fix:** Route any inter-worker disagreement or `ESCALATE` flag to `HUMAN_ESCALATION` with `requires_human_approval=True`.
   - **Regression test & monitoring:** `test_multi_agent_context_isolation_and_conflict_synthesis`; audit 100% of `APPROVE` decisions for zero unresolved worker conflicts.

### Common mistakes
- **Calling `datetime.now()` or `requests.post()` inside `@workflow.defn`:** Breaks deterministic replay on worker restart (`SRC-049`).
- **Validating `@workflow.update` payloads inside the update handler instead of `@<fn>.validator`:** Appends invalid updates into Event History permanently (`SRC-049`).
- **Spawning multi-agent swarms for sequential 3-step tasks:** Increases cost and latency while degrading shared-context accuracy (`SRC-017`).

The next section pins the exact SDK versions and compares durability, HITL, and VPC residency across Temporal, LangGraph, Claude Managed Agents, AWS Step Functions, and Microsoft Foundry.

---

## 8. Claude ecosystem and current platform specifics

- **Verification Status & Date:** Verified `2026-11-30`.
  - **Temporal Python SDK (`temporalio` `1.37.0` [1.35.0+], `GA`, `SRC-049`):** Supports Python 3.11+, `@workflow.defn`, `@activity.defn`, `workflow.now()`, `workflow.uuid4()`, Signals/Queries/Updates + `@<fn>.validator`, and Saga compensation.
  - **Claude Agent SDK (`claude-agent-sdk` `0.2.x`, `GA`, `SRC-018`):** Supports isolated subagent contexts, `PreToolUse` hooks (`on_failure="block"`), and `ClaudeSDKClient` multi-turn sessions.
  - **Claude Managed Agents (`managed-agents-2026-04-01`, `Public/Private Beta`, `SRC-018`):** Anthropic-managed durable cloud execution (`cma-server` Private Beta); check ZDR exclusions before sending regulated PII ([M08](../08-AI-SECURITY-AND-GOVERNANCE/README.md)).
  - **LangGraph (`1.2.24` GA) + `langgraph-checkpoint-postgres` (`3.2.1` GA, `SRC-048`):** Graph checkpointing with `interrupt()` + `Command(resume=...)`.
  - **Microsoft Agent Framework (`v1.0 GA`, `agent-framework`, `SRC-050`):** Unified Semantic Kernel + AutoGen with Durable Task Extensions.

### Durable Runtime & Cloud Parity Matrix

| Capability | Temporal (`temporalio` `1.37.0`) | LangGraph `PostgresSaver` (`1.2.24`) | Claude Managed Agents (`2026-04-01` Beta) | AWS Step Functions / Bedrock | Microsoft Foundry / Agent Framework (`v1.0 GA`) |
|---|---|---|---|---|---|
| **Durability Model** | Event-sourced deterministic replay | Graph-step state snapshots in Postgres | Anthropic-managed cloud session state | Managed state machine / JSON checkpoints | Azure Durable Task replay |
| **Determinism Requirement** | **Strict** inside `@workflow.defn` | None (node re-executes on resume) | Managed by runtime | None (Lambda/task boundaries) | Strict inside orchestrator function |
| **HITL / Async Signals** | `@workflow.signal` & `@workflow.update` + validator | `interrupt()` + `Command(resume=...)` | Session pause / tool approval hooks | Task token callback (`waitForTaskToken`) | External event wait (`wait_for_external_event`) |
| **Saga Compensation** | Native reverse stack in workflow + idempotent activities | Custom compensating edges / WAL | Custom tool-level rollback | `Catch` blocks with compensating states | Orchestrator `try/except` + compensating activities |
| **ZDR / VPC Residency** | Self-hosted VPC or Temporal Cloud + encrypted payloads | Full VPC residency in your Postgres | **Not ZDR-eligible** (Beta managed service) | AWS VPC / KMS | Azure VPC / Entra ID |

---

## 9. Hands-on exercises

### 9.1 Beginner warm-up
- **Setup & Goal:** Run `python 11-ADVANCED-AGENTS-AND-DURABILITY/durable_agents.py` and inspect the JSON output for WAL short-circuiting, crash reconciliation, replay verification, Saga compensation, and multi-agent conflict escalation.
- **Acceptance criteria & expected output:** CLI outputs the exact JSON structure shown in Section 5, and `python -m unittest discover -s 11-ADVANCED-AGENTS-AND-DURABILITY/tests -v` passes all 9 tests.

### 9.2 Core implementation exercise
- **Setup & Goal:** Add a `WalState` transition audit log (`history() -> list[tuple[int, str, WalState]]`) to `WriteAheadLog` in `durable_agents.py` and add a `signal_received` handler to `DeterministicWorkflowContext` that replays recorded `SIGNAL_RECEIVED` events deterministically.
- **Acceptance criteria, test instructions & solution rubric:**
  - **Pass:** All 9 existing tests + `>= 2` new tests pass via `python -m unittest discover -s 11-ADVANCED-AGENTS-AND-DURABILITY/tests -v`.
  - **Fail:** Signal state diverges between live run and replay.

### 9.3 Debugging or failure exercise
- **Broken artifact / failure symptom:** A developer modifies `claims_workflow` in `durable_agents.py` to call `datetime.now().isoformat()` inside an activity argument instead of `ctx.now()`, causing `verify_workflow_replay()` to fail in CI.
- **Diagnosis & fix rubric:** Reproduce the `NonDeterminismError` in a unit test, show the exact `command_hash` mismatch in `ReplayVerificationResult.divergence_error`, and fix it using `ctx.now()` / `ctx.uuid4()`.

### 9.4 Architecture decision exercise
- **Constraints & SLA:** Design the `P6` Claims Investigation & Payout architecture for `10,000` daily claims where: (1) fraud/coverage/damage checks take `45` seconds and need isolated tool permissions, (2) ACH payouts require `0%` double-spend across pod crashes, and (3) EU claims require strict VPC data residency.
- **Required ADR / trade-off rubric:** Write a 1-page Architecture Decision Record (ADR) justifying: (a) Temporal vs. LangGraph `PostgresSaver` for VPC durability, (b) `WriteAheadLog` + `reconcile_pending()` for ACH payouts, (c) `SagaCoordinator` for hold reversal, and (d) `IsolatedMultiAgentInvestigator` with `HUMAN_ESCALATION` on conflicts (and why sequential steps stay single-agent).

### 9.5 Stretch challenge
- **Extended production constraint:** Extend `SagaCoordinator` to handle a failure *during* compensation (e.g., `compensate_fn` fails once, records `WalState.FAILED`, and succeeds on retry without re-running already-`COMPENSATED` steps).
- **Validation criteria:** Add `>= 2` unit tests proving partial compensation recovery resumes cleanly and `unittest` passes with 0 failures.

### Completion gate
Verify all 7 criteria before marking `M11` complete:
1. Explain WAL-before-side-effect, Temporal Event History deterministic replay, Saga reverse compensation, and multi-agent context isolation.
2. Implement `durable_agents.py` in Python 3.12+ with `WriteAheadLog`, `DeterministicWorkflowContext`, `SagaCoordinator`, and `IsolatedMultiAgentInvestigator`.
3. Pass all `unittest` cases (`python -m unittest discover -s 11-ADVANCED-AGENTS-AND-DURABILITY/tests -v`).
4. Diagnose `PENDING` WAL crash states, `NonDeterminismError` replay drift, partial Saga leaks, and silent conflict averaging.
5. Complete the Exercise 9.4 ADR with explicit durability, ZDR/VPC, and multi-agent justification trade-offs.
6. Pass Section 12 closed-book Q&A and all 3 scenarios.
7. Integrate the `P6` Durable Claims Investigation & Saga Recovery engine into your `P6` deliverable.

---

## 10. Certification lens

### Developer certification lens (`CCDV-F` / `CCDV-P`)
- **WAL & Idempotency (`SRC-052`):** Persist `PENDING` *before* external calls; short-circuit `COMMITTED`; reconcile `PENDING` via external probe on crash recovery.
- **Temporal Replay & Validators (`SRC-049`):** Keep `@workflow.defn` 100% deterministic (`workflow.now()`, `workflow.uuid4()`, `workflow.random()`), isolate I/O in `@activity.defn`, and validate `@workflow.update` payloads in `@<fn>.validator` before Event History mutation.
- **Saga & Multi-Agent Isolation (`SRC-010`, `SRC-017`):** Unwind compensations in reverse order idempotently; pass condensed `WorkerEvidence` rather than raw tool dumps.

### Architect certification lens (`CCAR-P`)
- **Runtime Selection & Blast Radius (`SRC-048`, `SRC-049`, `SRC-050`):** Choose between Temporal Event History, LangGraph `PostgresSaver`, and Microsoft Agent Framework Durable Task based on workflow horizon, determinism discipline, and ZDR/VPC residency.
- **Justifying Multi-Agent (`SRC-017`):** Reject multi-agent topologies when single prompts, shared mutable contexts, or tightly coupled sequential steps suffice; enforce `HUMAN_ESCALATION` on specialist conflicts.

---

## 11. Summary and refresher

- **Key takeaways:**
  - **WAL-Before-Side-Effect (`SRC-052`):** Write `PENDING` before mutating external state; short-circuit `COMMITTED` on replay; reconcile `PENDING` on crash.
  - **Temporal Deterministic Replay (`SRC-049`):** `@workflow.defn` must never call `datetime.now()`, `uuid.uuid4()`, `random`, or direct I/O; use `workflow.now()`, `workflow.uuid4()`, and `@activity.defn`. Use `@<fn>.validator` for pre-history `@workflow.update` validation.
  - **Compensating Sagas:** Push compensations immediately after each forward commit and unwind `reversed(compensations)` idempotently on failure.
  - **Multi-Agent Isolation (`SRC-010`, `SRC-017`):** Isolate noisy tool dumps inside specialist contexts, return condensed evidence, escalate conflicts to humans, and avoid multi-agent for sequential/shared-context tasks.
- **Rules of thumb & decision checklist:**
  - [ ] Is every external mutation guarded by an `idempotency_key` and `PENDING -> COMMITTED` WAL?
  - [ ] Are `@workflow.defn` functions free of wall-clock time, OS randomness, and direct I/O?
  - [ ] Are Saga compensations executed in reverse order and themselves idempotent?
  - [ ] Does the task truly require parallel independent specialists before choosing multi-agent?
- **Common traps:** Retrying `PENDING` WAL entries without probing the external system; validating `@workflow.update` after writing Event History; averaging conflicting specialist votes.

### Resources
1. **Temporal Python SDK Documentation** — Temporal (`T1`, Checked `2026-11-30`): https://docs.temporal.io/ — `temporalio` `1.37.0` (`1.35.0+`), `@workflow.defn`, `@activity.defn`, deterministic replay, Signals/Queries/Updates, Saga compensation (`SRC-049`).
2. **Effective Context Engineering for AI Agents** — Anthropic (`T1`, Checked `2026-11-30`): https://www.anthropic.com/research/effective-context-engineering-for-ai-agents — Context rot, sub-agent context isolation (`SRC-010`).
3. **Building Effective Agents & Claude Agent SDK** — Anthropic (`T1`, Checked `2026-11-30`): https://www.anthropic.com/engineering/building-effective-agents & https://github.com/anthropics/claude-agent-sdk-python — Orchestrator-Workers, when NOT to use agents, `claude-agent-sdk` `0.2.x` (`SRC-017`, `SRC-018`).
4. **LangGraph OSS Python & PostgresSaver** — LangChain (`T1`, Checked `2026-11-30`): https://docs.langchain.com/oss/python/langgraph/ — `langgraph` `1.2.24`, `langgraph-checkpoint-postgres` `3.2.1`, `interrupt()` (`SRC-048`).
5. **Microsoft Agent Framework (`v1.0 GA`) & Cloud Architecture Patterns** — Microsoft (`T1`, Checked `2026-11-30`): https://learn.microsoft.com/en-us/agent-framework & https://learn.microsoft.com/en-us/azure/architecture/patterns/asynchronous-request-reply — Durable Task Extensions, Idempotent Consumer (`SRC-050`, `SRC-052`).
6. **Agent2Agent (A2A) Protocol Specification (`v1.0`)** — Linux Foundation / A2A (`T1`, Checked `2026-12-01`): https://a2a-protocol.org/latest/ — Cross-boundary `AgentCard` discovery and JSON-RPC/SSE multi-agent delegation (`SRC-086`).

---

## 12. Knowledge check and Q&A

### Questions

**Q1 (WAL-Before-Side-Effect — Objective 1):** Why must `WriteAheadLog.begin_intent()` persist `PENDING` *before* calling the external payout API (`SRC-052`)?
- A) So that if the worker crashes mid-call, recovery detects the in-flight `PENDING` record and runs `reconcile_pending()` instead of blindly double-paying
- B) To bypass `idempotency_key` checks on the external API
- C) To make `COMMITTED` records re-execute on every replay
- D) To disable payload hash verification

**Q2 (Temporal Deterministic Replay — Objective 1 & 5):** Which call is **forbidden** inside a Temporal `@workflow.defn` (`temporalio` `1.37.0`, `SRC-049`)?
- A) `workflow.now()`
- B) `workflow.uuid4()`
- C) `datetime.now()` or `uuid.uuid4()`
- D) `workflow.execute_activity(..., start_to_close_timeout=...)`

**Q3 (Temporal Updates & Validators — Objective 2):** What is the key advantage of `@<fn>.validator` on a Temporal `@workflow.update` handler (`SRC-049`)?
- A) It rejects invalid update payloads *before* they are written into Event History
- B) It bypasses deterministic replay checks
- C) It converts the update into a read-only `@workflow.query`
- D) It deletes prior `ACTIVITY_COMPLETED` events

**Q4 (Compensating Sagas — Objective 1 & 3):** In `SagaCoordinator`, steps `A` and `B` succeed, and step `C` fails. In what order and with what safety property must compensations run?
- A) `A` then `B`, without idempotency keys
- B) `B` then `A` (reverse order), with each compensation guarded by its own WAL `idempotency_key`
- C) Only `C` is compensated
- D) `A`, `B`, and `C` are re-run in parallel

**Q5 (Multi-Agent Context Isolation — Objective 4):** Why does `IsolatedMultiAgentInvestigator` have each specialist return a condensed `WorkerEvidence` summary (`~380` tokens) rather than raw `3,000`-token tool dumps (`SRC-010`)?
- A) To prevent context rot in the orchestrator while keeping noisy tool outputs isolated inside each worker's context window
- B) Because Python `dict` objects cannot exceed `1,000` tokens
- C) To force all workers to share the same mutable prompt
- D) To eliminate the need for conflict synthesis

**Q6 (When NOT to Use Multi-Agent — Objective 6):** Which scenario is a **strong signal NOT to use** a multi-agent architecture (`SRC-017`)?
- A) Independent parallel specialists (Coverage, Fraud, Damage) analyzing large separate evidence packets
- B) Tightly coupled sequential steps where every step needs the exact same shared mutable context
- C) Workflows requiring scoped per-role tool permissions
- D) Parallel document extraction across distinct claim attachments

**Q7 (Conflict Synthesis — Objective 3 & 5):** In `IsolatedMultiAgentInvestigator`, `Coverage` recommends `APPROVE`, `Damage` recommends `APPROVE`, and `Fraud` recommends `DENY`. What should `synthesize()` return?
- A) `APPROVE` by 2-to-1 majority vote
- B) `HUMAN_ESCALATION` with `requires_human_approval=True`
- C) `DENY` without recording the conflict
- D) Re-run `Coverage` until it agrees with `Fraud`

**Q8 (Temporal vs. LangGraph `PostgresSaver` — Objective 2):** How does crash/HITL resume differ between Temporal (`1.37.0`) and LangGraph `PostgresSaver` (`1.2.24`, `SRC-048`, `SRC-049`)?
- A) Temporal replays Event History deterministically from the start using cached activity results; LangGraph resumes from the saved graph checkpoint and re-executes the interrupted node from the top
- B) LangGraph requires `workflow.now()` and `workflow.uuid4()`
- C) Temporal has no support for async signals
- D) Both forbid database persistence

**Q9 (Idempotency Key Payload Mismatch — Objective 5):** What happens if a caller invokes `WriteAheadLog.begin_intent("payout:CLM-1", ...)` with `$500` and later reuses `"payout:CLM-1"` with `$900`?
- A) It silently overwrites `$500` with `$900`
- B) It raises `ValueError` because the `payload_hash` does not match the recorded intent
- C) It returns `COMMITTED` for `$900`
- D) It triggers `NonDeterminismError`

**Q10 (Telemetry & Replay Verification — Objective 4 & 5):** How can a team catch non-deterministic workflow bugs *before* deploying a new `@workflow.defn` version to production?
- A) Replay recorded production Event Histories against the new workflow code in CI using `verify_workflow_replay()`
- B) Disable `start_to_close_timeout` on all activities
- C) Replace all activities with `time.sleep()`
- D) Run `@workflow.query` inside `@activity.defn`

### Scenario practice

**Scenario 1 (Easy — Crash Recovery on `PENDING` WAL Entry):**
A claims payout worker writes `PENDING` for `idempotency_key="payout:CLM-901"`, calls the bank API, and crashes before `commit_intent()`. On restart, `begin_intent()` raises `InFlightCrashDetectedError`. Explain why retrying the payout blindly is dangerous and show how `reconcile_pending()` resolves both possible bank states.

**Scenario 2 (Medium — Temporal Replay Drift & Saga Unwind):**
After a deployment, a Temporal claims workflow throws `NonDeterminismError` during replay because a developer added `random.random()` inside `@workflow.defn` to sample audit flags, and a downstream ACH step fails after `update_claim_status` and `reserve_funds` already succeeded. Explain the two fixes using `DeterministicWorkflowContext` and `SagaCoordinator`.

**Scenario 3 (Hard — End-to-End `P6` Architecture & Multi-Agent Gate):**
Design the `P6` durability and investigation architecture for an insurer processing both: (a) simple 2-step sequential windshield claims (`$350` flat), and (b) complex `$25,000` storm-damage claims requiring Coverage, Fraud, and Damage checks, ACH payout, and strict EU VPC residency. Specify where multi-agent is rejected vs. used, how conflicts are synthesized, which durable runtime fits EU VPC residency, and how WAL + Sagas protect payouts.

---

### Answer key & distractor rationales

- **Q1: A.**
  - *Key evidence:* Writing `PENDING` before the external call ensures crashes leave an explicit in-flight marker so `reconcile_pending()` can probe the external system before retrying (`SRC-052`).
  - *Distractors:* B is false (the WAL complements external `idempotency_key` checks rather than bypassing them); C is false (`COMMITTED` records are already finalized and must be skipped on replay, never re-executed); D is false (the WAL preserves `payload_hash` verification to detect mismatched retries).
  - *Principle:* Always persist intent *before* mutating external state.

- **Q2: C.**
  - *Key evidence:* `datetime.now()` and `uuid.uuid4()` return different values on replay, violating Temporal's deterministic replay invariant (`SRC-049`).
  - *Distractors:* A is false (`workflow.now()` is deterministic); B is false (`workflow.uuid4()` is deterministic); D is false (`@activity.defn` isolates non-deterministic I/O).
  - *Principle:* Isolate non-determinism in `@activity.defn` and use `workflow.*` helpers in `@workflow.defn`.

- **Q3: A.**
  - *Key evidence:* `@<fn>.validator` executes pre-history so rejected updates never pollute Event History (`SRC-049`).
  - *Distractors:* B is false (validators do not bypass deterministic replay checks; they validate incoming update payloads pre-history); C is false (the update remains a state-mutating `@workflow.update` rather than converting into a read-only `@workflow.query`); D is false (Event History is append-only; validators never delete prior `ACTIVITY_COMPLETED` events).
  - *Principle:* Validate synchronous mutations before appending to an append-only event log.

- **Q4: B.**
  - *Key evidence:* Compensations unwind in reverse order (`B` then `A`) and must be idempotent via WAL keys in case compensation itself retries.
  - *Distractors:* A (wrong order, unsafe), C (leaves `A` and `B` dirty), and D (wrong semantics).
  - *Principle:* Reverse-order idempotent compensation restores consistency without distributed locks.

- **Q5: A.**
  - *Key evidence:* Isolating raw tool dumps in worker contexts and returning condensed `WorkerEvidence` prevents orchestrator context rot (`SRC-010`).
  - *Distractors:* B is false (Python `dict` objects have no `1,000`-token limit; the constraint is LLM context rot and token cost); C is false (workers run in isolated context windows rather than sharing a mutable prompt); D is false (returning condensed `WorkerEvidence` still requires conflict synthesis in the coordinator).
  - *Principle:* Keep noisy intermediate tool outputs out of the coordinator's context window.

- **Q6: B.**
  - *Key evidence:* Tightly coupled sequential steps sharing the exact same mutable context perform worse under split contexts (`SRC-017`).
  - *Distractors:* A is false (independent parallel specialists analyzing large separate packets are a strong fit for multi-agent); C is false (scoped per-role tool permissions are a valid reason to isolate specialists into subagents); D is false (parallel document extraction across distinct attachments benefits from parallel subagents).
  - *Principle:* Earn multi-agent complexity only when parallel specialization outweighs coordination overhead.

- **Q7: B.**
  - *Key evidence:* Conflicting specialist recommendations (`APPROVE` vs. `DENY`) must escalate to `HUMAN_ESCALATION` with `requires_human_approval=True`.
  - *Distractors:* A (hides fraud), C (discards coverage evidence), and D (loops arbitrarily).
  - *Principle:* Surface specialist disagreements to a human approval boundary rather than averaging them away.

- **Q8: A.**
  - *Key evidence:* Temporal replays Event History deterministically (`SRC-049`); LangGraph `PostgresSaver` resumes from graph checkpoints and re-executes the interrupted node from the top (`SRC-048`).
  - *Distractors:* B is false (`workflow.now()` and `workflow.uuid4()` are Temporal deterministic APIs, not LangGraph requirements); C is false (Temporal natively supports async `@workflow.signal` handlers); D is false (both rely on durable database persistence: Temporal Event History and LangGraph `PostgresSaver`).
  - *Principle:* Match side-effect guards to the runtime's exact replay/resume model.

- **Q9: B.**
  - *Key evidence:* `WriteAheadLog.begin_intent()` compares `payload_hash` and raises `ValueError` on mismatch.
  - *Distractors:* A (data corruption), C (wrong amount), and D (wrong error class).
  - *Principle:* Bind each `idempotency_key` to a cryptographic hash of its payload.

- **Q10: A.**
  - *Key evidence:* Replaying recorded Event Histories against candidate workflow code in CI (`verify_workflow_replay()`) catches non-determinism before production rollout (`SRC-049`).
  - *Distractors:* B is false (disabling `start_to_close_timeout` hides hung activities and does not detect replay non-determinism); C is false (replacing activities with `time.sleep()` removes real work and introduces blocking sleep); D is false (`@workflow.query` is a workflow read handler and cannot be run inside `@activity.defn` to test replay).
  - *Principle:* Treat Event History replay verification as a mandatory CI release gate.

#### Scenario Rubrics
- **Scenario 1:** Blindly retrying a `PENDING` payout risks double-paying if the bank processed the request right before the crash. `reconcile_pending()` probes the bank by `idempotency_key`: if applied, it transitions `PENDING -> COMMITTED` with the bank's `ledger_tx`; if not applied, it transitions `PENDING -> COMPENSATED` so a clean retry can proceed safely.
- **Scenario 2:** (1) Replace `random.random()` with `ctx.random_float()` (Temporal `workflow.random()`) so Event History commands stay identical on replay, verified by `verify_workflow_replay()`. (2) `SagaCoordinator` catches the ACH failure and unwinds `["reserve_funds", "update_claim_status"]` in reverse order, with each compensation keyed in `WriteAheadLog` (`saga:...:compensate`) so retries remain idempotent.
- **Scenario 3:** (1) `should_use_multi_agent()` rejects multi-agent for the sequential 2-step windshield claim (use a single deterministic workflow). (2) Complex `$25K` storm claims use `IsolatedMultiAgentInvestigator` (separate Coverage/Fraud/Damage contexts returning condensed `WorkerEvidence`) and route conflicts or `> $10K` payouts to `HUMAN_ESCALATION`. (3) Deploy self-hosted Temporal or LangGraph `PostgresSaver` inside the EU VPC (never Beta Managed Agents for strict EU ZDR/VPC). (4) Guard ACH payout with `WriteAheadLog` (`PENDING -> COMMITTED`) + `reconcile_pending()` and `SagaCoordinator` reverse compensations.
