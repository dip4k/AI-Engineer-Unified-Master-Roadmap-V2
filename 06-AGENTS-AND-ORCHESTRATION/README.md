# M06 — Agents & Orchestration

- **Module ID:** `M06`
- **Tier:** `Core`
- **Prerequisites:** `M03` ([Context Engineering](../03-CONTEXT-ENGINEERING/README.md)), `M04` ([RAG & Knowledge Systems](../04-RAG-AND-KNOWLEDGE-SYSTEMS/README.md)), `M05` ([Tools, APIs & MCP](../05-TOOLS-API-AND-MCP/README.md))
- **Canonical Ownership Scope:** Deterministic composable workflows vs. bounded single-agent loops (`SRC-017`), 5 workflow patterns (Prompt Chaining, Routing, Parallelization, Orchestrator-Workers, Evaluator-Optimizer), state machines, dynamic Human-in-the-Loop (`interrupt()` / `Command(resume=...)` and node re-execution invariants, `SRC-048`), step/time/token/loop budgets, adaptive thinking `tool_choice` constraints (`SRC-004`), and runtime selection across `claude-agent-sdk` (`0.2.x`, `SRC-018`), Claude Managed Agents (`managed-agents-2026-04-01`, `SRC-018`, `SRC-013`), `langgraph` (`1.2.24` + `langgraph-checkpoint-postgres` `3.2.1`, `SRC-048`), plus a brief polyglot note on Microsoft Agent Framework (`v1.0 GA`, `SRC-050`).
- **Default Stack:** Python 3.12+ (`claude-agent-sdk>=0.2.0`, `langgraph>=1.2.24,<2`, `langgraph-checkpoint-postgres>=3.2.1,<4`, stdlib `unittest`, `dataclasses`, `concurrent.futures`, `hashlib`, `json`, `time`)
- **Source Ledger IDs:** `SRC-004`, `SRC-010`, `SRC-013`, `SRC-017`, `SRC-018`, `SRC-048`, `SRC-050`, `SRC-081`, `SRC-088`, `SRC-093`, `SRC-094`
- **Last Verified Date:** `2026-11-30`

---

## 1. Overview and motivation

### Why this matters
In our **Insurance Claims AI (`P3` Claims Triage Workflow & Bounded Agent with HITL Approval)**, an adjuster assistant must classify incoming claims, verify policy coverage, check fraud signals, draft reserve recommendations, and pause for human sign-off before releasing payouts. Teams that reach straight for an open-ended autonomous agent loop for every step suffer four predictable production failures:

1. **Unnecessary cost, latency, and variance:** Running an autonomous multi-turn agent loop for a deterministic 3-step triage pipeline burns 4x–10x more tokens and introduces non-deterministic routing errors where simple Python control flow (`if`/`else` + parallel calls) is faster, cheaper, and 100% reproducible.
2. **Runaway loops & silent budget exhaustion:** Without hard `max_steps`, `max_tokens`, wall-clock caps, and action-fingerprint loop detection, a confused agent retries the same `lookup_claim` call until the API spend cap triggers.
3. **Bypassed permission guardrails:** Engineers who enable `permission_mode="bypassPermissions"` in `claude-agent-sdk` sometimes assume *no* checks run—or conversely, forget that `PreToolUse` hooks still execute and can block tools (`on_failure="block"`), or misconfigure `tool_choice="any"` alongside adaptive thinking (`400` error).
4. **Duplicate side effects on HITL resume:** In LangGraph, calling `Command(resume=...)` after an `interrupt()` **re-executes the interrupted node from the start**. Any unguarded database write or audit event placed *before* `interrupt()` runs twice!

This module teaches you how to earn agent complexity deliberately, implement deterministic workflows and bounded agent loops, enforce `claude-agent-sdk` permission precedence, and build crash-safe HITL checkpoints in [claims_orchestrator.py](./claims_orchestrator.py). Next, we set out the specific engineering outcomes you will achieve.

### Prerequisites
- **Completed `M03`, `M04`, and `M05`:**
  - Prompt caching, context rot, and compaction -> [M03 Context Engineering](../03-CONTEXT-ENGINEERING/README.md).
  - RAG & grounded citations -> [M04 RAG & Knowledge Systems](../04-RAG-AND-KNOWLEDGE-SYSTEMS/README.md).
  - SSE streaming, MCP `2026-07-28`, and application-level idempotency -> [M05 Tools, APIs & MCP](../05-TOOLS-API-AND-MCP/README.md).
- **Explicit Scope Boundaries (Deferred to Downstream Modules):**
  - `pass@k` / `pass^k` metrics & eval harnesses -> [M07 Evaluation Engineering](../07-EVALUATION-ENGINEERING/README.md).
  - Full threat models & OWASP Agentic `ASI01`–`ASI10` -> [M08 AI Security & Governance](../08-AI-SECURITY-AND-GOVERNANCE/README.md).
  - OpenTelemetry GenAI tracing & SLOs -> [M09 Observability & SRE](../09-OBSERVABILITY-AND-SRE/README.md).
  - WAL-before-side-effect, Temporal `1.35.0` event-sourced replay, Sagas & multi-agent isolation -> [M11 Advanced Agents & Durability](../11-ADVANCED-AGENTS-AND-DURABILITY/README.md).
  - Coding-agent fleets & `--worktree` -> [M12 Coding Agents & AI SDLC](../12-CODING-AGENTS-AND-AI-SDLC/README.md).

---

## 2. Learning objectives

By the end of this module, you can:
1. **Explain** the architectural boundary between composable workflows and autonomous agents, the 5 workflow patterns, and LangGraph's `interrupt()` node re-execution invariant.
2. **Compare** deterministic Python workflows, `claude-agent-sdk`, Claude Managed Agents, `langgraph` + `PostgresSaver`, and Microsoft Agent Framework under latency, durability, and cloud-parity constraints.
3. **Implement** a Python 3.12+ orchestrator ([claims_orchestrator.py](./claims_orchestrator.py)) featuring `ClaimsTriageWorkflow` (Routing + Parallelization + Chaining), `PermissionEvaluator`, `BoundedClaimsAgent` (step/token/time/loop budgets), and `HITLInterruptManager`.
4. **Evaluate** when an agent loop has earned its complexity versus when a deterministic workflow or Evaluator-Optimizer loop suffices, and validate adaptive-thinking `tool_choice` constraints (`"auto"` / `"none"` only).
5. **Troubleshoot** infinite tool-call loops, unexpected `PreToolUse` hook denials under `bypassPermissions`, adaptive-thinking `400` rejections, and duplicate pre-`interrupt()` side effects on `Command(resume=...)`.
6. **Design & Justify** a `P3` Claims Triage & HITL Approval architecture across Anthropic Direct API, Bedrock, Vertex AI, and Microsoft Foundry.

Before diving into Python state machines and SDK hooks, let us build a plain-language mental model comparing a triage checklist, a diagnostician, and a surgical consent pause.

---

## 3. Plain-language mental model

Think of orchestration as running an **emergency-room triage desk vs. a specialist diagnostician**:

1. **Composable Workflow (The Triage Checklist):** When a patient arrives with a sprained ankle, the nurse follows a fixed checklist: *route* to minor injuries, run *parallel* vitals + X-ray, check a *gate* (no fracture -> discharge summary). Every step is known in advance, fast, and auditable.
2. **Bounded Single-Agent Loop (The Diagnostician):** When symptoms are ambiguous, a doctor inspects a chart, orders a lab test, reads the result, and decides *whether* to order another test—stopping immediately if the diagnosis is clear, the 6-step appointment limit is reached, or they notice they are ordering the exact same blood panel twice.
3. **Dynamic HITL `interrupt()` (The Surgical Consent Pause):** Before administering a high-risk medication, the system freezes the chart (`PostgresSaver` checkpoint for `thread_id`) and waits for a human signature (`Command(resume=...)`). When the signature arrives, the nurse **re-reads the chart from the top of that step**—which is why any prep work done earlier in that step must be idempotent so the patient isn't prepped twice.

> **Where the analogy breaks:** Unlike a human nurse who naturally remembers "I already drew blood 10 minutes ago," a LangGraph node re-executing after `Command(resume=...)` has **no** implicit memory of local side effects executed before `interrupt()`—your code must guard pre-`interrupt()` side effects explicitly.

With that mental model in mind, let us examine each orchestration mechanism in detail—starting with the 5 composable workflow patterns and when to step up to a bounded agent loop.

---

## 4. Concepts and mechanics

### 4.1 Earn Complexity: Composable Workflows vs. Autonomous Agents
Anthropic's *Building Effective Agents* draws a sharp boundary:
- **Workflows** orchestrate LLMs and tools through **predefined code paths**. Use them when subtasks and control flow are predictable.
- **Agents** let the LLM **dynamically direct its own tool calls and loop termination** based on intermediate observations. Use them only when the number or sequence of steps cannot be hardcoded.

The **5 composable workflow patterns**:
1. **Prompt Chaining:** Decompose a task into sequential steps where each step's output feeds the next, separated by deterministic **gates** (e.g., `extract_claim_facts` -> `completeness_gate` -> `compute_reserve`).
```mermaid
---
config:
  fontFamily: "Arial, sans-serif"
  flowchart:
    htmlLabels: false
    padding: 16
---
flowchart TD
    IN["Claim Input"] --> S1["LLM: Extract Facts"]
    S1 --> G{"Completeness Gate"}
    G -->|Pass| S2["LLM: Compute Reserve"]
    S2 --> OUT["Triage Result"]
```
2. **Routing:** Classify an input and direct it to a specialized downstream handler (e.g., `auto_glass` <= `$1,500` -> `fast_track`; fraud indicators -> `siu_escalation`).
```mermaid
---
config:
  fontFamily: "Arial, sans-serif"
  flowchart:
    htmlLabels: false
    padding: 16
---
flowchart TD
    IN["Claim Input"] --> R{"LLM Router"}
    R -->|auto_glass| FT["Fast-Track Handler"]
    R -->|standard| SA["Adjuster Handler"]
    R -->|fraud_flag| SIU["SIU Escalation"]
```
3. **Parallelization (Sectioning & Voting):**
   - *Sectioning:* Run independent subtasks concurrently (e.g., policy coverage check + prior claims history + document sufficiency) and aggregate results.
   - *Voting:* Run the same check multiple times (or across prompts) to reach a threshold decision on high-stakes classifications.
```mermaid
---
config:
  fontFamily: "Arial, sans-serif"
  flowchart:
    htmlLabels: false
    padding: 16
---
flowchart TD
    IN["Claim Input"] --> P1["Coverage Check"]
    IN --> P2["Prior Claims History"]
    IN --> P3["Doc Sufficiency"]
    P1 --> AGG["Aggregate Results"]
    P2 --> AGG
    P3 --> AGG
```
4. **Orchestrator-Workers:** A central orchestrator dynamically breaks down an open-ended task, delegates subtasks to worker calls, and synthesizes their outputs (used when subtasks aren't known upfront, unlike fixed Sectioning).
```mermaid
---
config:
  fontFamily: "Arial, sans-serif"
  flowchart:
    htmlLabels: false
    padding: 16
---
flowchart TD
    IN["Open-Ended Claim"] --> ORC["Orchestrator LLM"]
    ORC --> W1["Worker 1"]
    ORC --> W2["Worker 2"]
    W1 --> SYN["Synthesize Final\nReport"]
    W2 --> SYN
```
5. **Evaluator-Optimizer:** One step generates a candidate output and a second step critiques it against explicit criteria in a **bounded** loop (`max_iterations`) until accepted.
```mermaid
---
config:
  fontFamily: "Arial, sans-serif"
  flowchart:
    htmlLabels: false
    padding: 16
---
flowchart TD
    IN["Claim Summary"] --> GEN["Generator LLM"]
    GEN --> EVAL{"Evaluator LLM"}
    EVAL -->|"Reject\n(iter < max)"| GEN
    EVAL -->|"Accept"| OUT["Approved Summary"]
```

#### Workflow vs. Agent Trace Comparison (`CLM-3001`: `$680` Windshield Crack)

| Metric / Trace Step | Composable Workflow (`ClaimsTriageWorkflow`) | Unbounded Autonomous Agent |
|---|---|---|
| **Control Flow** | Fixed: Route -> Parallel (3 checks) -> Gate -> Reserve | Dynamic LLM decides each tool call turn-by-turn |
| **LLM Calls / Turns** | `1` classify call + deterministic Python | `5–8` reasoning + tool-result turns |
| **Latency & Token Cost** | `~420ms` (`1x` baseline tokens) | `2.8s–5.5s` (`4x–10x` tokens) |
| **Failure Mode** | Halts deterministically at `completeness_gate` | May loop on `lookup_claim` or invent extra steps |

*(Source: `SRC-017`.)*

### 4.2 Bounded Single-Agent Loops & Adaptive Thinking Constraints
Before adding production guardrails, notice that every agent is fundamentally just a `while` loop feeding tool observations back to the model until it stops proposing tools:

```python
# Minimal 10-line agent loop (unbounded — for intuition only)
history = [{"role": "user", "content": "Investigate claim CLM-3001"}]
while True:
    reply = call_llm(history)
    if not reply.tool_calls:
        print(reply.text)
        break
    for call in reply.tool_calls:
        obs = execute_tool(call.name, call.args)
        history.append({"role": "tool", "content": obs})
```

In production, that `while True:` loop is dangerous because a confused model or slow API can spin forever. Every production agent loop therefore wraps that core loop in **four hard bounds**:

```text
input ─▶ [budget check: steps, tokens, wall_time] ─▶ LLM proposes action
              │                                            │
              ▼ (exceeded)                                 ▼
         Stop cleanly                            [loop check: SHA-256(tool, args)]
                                                           │
                                                           ▼ (ok)
                                                 [PermissionEvaluator] ─▶ execute tool ─▶ append observation ─┘
```

1. **Step budget (`max_steps` / `max_turns`):** Caps total reasoning-and-tool iterations.
2. **Token budget (`max_tokens`):** Tracks cumulative input + output tokens across turns so long tool outputs don't silently exhaust spend or trigger context rot.
3. **Wall-clock budget (`max_wall_seconds`):** Prevents slow upstream tools from hanging synchronous callers.
4. **Action-fingerprint loop detection:** Computes `SHA-256(tool_name, canonical_sorted_args)` on every tool call; if the identical fingerprint repeats beyond `max_repeated_fingerprints`, the loop terminates with `StopReason.LOOP_DETECTED`.

- **Adaptive Thinking + `tool_choice` Constraint:** When adaptive thinking (`thinking={"type": "adaptive"}`) is enabled in an agent loop, the Messages API supports **only** `tool_choice="auto"` or `tool_choice="none"`. Passing forced `tool_choice={"type": "tool", ...}` or `"any"` raises a `400` error.

*(Sources: `SRC-004`, `SRC-010`.)*

### 4.3 `claude-agent-sdk` & Permission Evaluation Order
The official Python `claude-agent-sdk` provides two execution surfaces:
- **`query()`:** Stateless one-shot async generator for single-turn or self-contained tasks.
- **`ClaudeSDKClient`:** Stateful multi-turn client used as an async context manager:
  ```python
  # PSEUDOCODE: requires live `claude-agent-sdk>=0.2.0` and ANTHROPIC_API_KEY
  async with ClaudeSDKClient(options=options) as client:
      await client.query("Triage claim CLM-3001")
      async for msg in client.receive_response():
          process(msg)
  ```
- **`ClaudeAgentOptions`:** Configures `system_prompt`, `max_turns`, `allowed_tools`, `permission_mode`, `can_use_tool`, and `hooks`.
- **Fixed 6-Stage Permission Evaluation Order:** Every tool invocation is evaluated in strict sequence:
  1. **`PreToolUse` hooks** (`on_failure="block"`; **hook denials apply even when `permission_mode="bypassPermissions"`**)
  2. **Deny rules**
  3. **Ask rules**
  4. **`permission_mode`** (`default`, `acceptEdits`, `plan`, `bypassPermissions`)
  5. **Allow rules**
  6. **`can_use_tool` callback**

*(Source: `SRC-018`; see Section 8 for pinned SDK versions.)*

### 4.4 Claude Managed Agents
Claude Managed Agents separates orchestration into a **4-part model**:
1. **Agent:** Model configuration, system prompt, and tool definitions.
2. **Environment:** Isolated cloud sandbox where tools/code execute.
3. **Session:** Persistent, append-only event log of the agent run.
4. **Events:** Real-time Server-Sent Events (SSE) stream of tool calls, thoughts, and outputs.

*(Sources: `SRC-013`, `SRC-018`; see Section 8 for cloud parity and beta status.)*

### 4.5 LangGraph State Machines & Dynamic HITL
LangGraph Python models orchestration as a typed `StateGraph` backed by durable checkpointing (`PostgresSaver`):
- **Checkpointer setup:** `PostgresSaver` requires `checkpointer.setup()` (with `autocommit=True` on the Postgres connection) and a `thread_id` in `{"configurable": {"thread_id": "..."}}`.
- **Dynamic HITL (`interrupt()` + `Command(resume=...)`):** Calling `interrupt({...})` inside a node suspends graph execution and persists the checkpoint. Resuming with `graph.invoke(Command(resume=payload), config)` **re-executes the interrupted node from the very start**, and on that second pass `interrupt(...)` returns `payload` instead of suspending.
- **Critical Idempotency Invariant:** Because the interrupted node re-executes from line 1 on resume, **any side effect before `interrupt()`** (writing to a ledger, sending an email, reserving funds) **will run again** unless guarded by an idempotency key or moved to a separate prior node.

```mermaid
---
config:
  fontFamily: "Arial, sans-serif"
---
sequenceDiagram
    participant Caller
    participant Graph as "LangGraph StateGraph"
    participant Node as "approval_node"
    participant PG as "PostgresSaver<br/>(thread_id)"

    Caller->>Graph: "invoke(state, thread_id)"
    Graph->>Node: "Execute from line 1"
    Node->>Node: "IdempotentSideEffectGuard<br/>.run_once()"
    Node->>Graph: "interrupt(payload)"
    Graph->>PG: "Save checkpoint (paused)"
    Graph-->>Caller: "Return interrupted state"

    Caller->>Graph: "invoke(Command(resume),<br/>thread_id)"
    Graph->>PG: "Load checkpoint"
    Graph->>Node: "Re-execute node from line 1"
    Node->>Node: "Guard skips duplicate<br/>pre-interrupt write"
    Node->>Node: "interrupt() returns<br/>decision immediately"
    Node-->>Graph: "Return approved state"
    Graph->>PG: "Save final checkpoint"
    Graph-->>Caller: "Return completed state"
```

```python
# PSEUDOCODE: requires live `langgraph>=1.2.24` and `langgraph-checkpoint-postgres>=3.2.1`
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.types import interrupt, Command

class ClaimState(TypedDict):
    claim_id: str
    reserve_usd: float
    approved: bool

def approval_node(state: ClaimState) -> dict:
    # Guard any pre-interrupt side effect with an idempotency key (runs twice on resume!)
    decision = interrupt({"claim_id": state["claim_id"], "reserve_usd": state["reserve_usd"]})
    return {"approved": bool(decision["approved"])}

builder = StateGraph(ClaimState)
builder.add_node("approval", approval_node)
builder.add_edge(START, "approval")
builder.add_edge("approval", END)
graph = builder.compile(checkpointer=postgres_saver)  # checkpointer.setup() with autocommit=True

config = {"configurable": {"thread_id": "clm-3001"}}
paused = graph.invoke({"claim_id": "CLM-3001", "reserve_usd": 4500.0, "approved": False}, config)
resumed = graph.invoke(Command(resume={"approved": True}), config)
```

*(Source: `SRC-048`.)*

With the workflow patterns, 4-budget agent bounds, 6-stage permission precedence, and LangGraph HITL re-execution invariant clear, let us run our offline `P3` orchestrator and inspect its trace output.

---

## 5. Engineering patterns and implementation

### Recommended Python 3.12+ patterns
1. **Model Workflows with Typed Dataclasses & Explicit Gates:** Use `ClaimsTriageWorkflow` with `ThreadPoolExecutor` for Parallelization (Sectioning) and explicit boolean gates in Prompt Chaining so missing documents halt before reserve calculation.
2. **Guard Optional Live SDKs Cleanly:** Guard `import claude_agent_sdk` and `import langgraph` in `try/except ImportError` blocks so unit tests and CI pre-flight checks run deterministically offline.
3. **Enforce Idempotency Before `interrupt()`:** Wrap any pre-`interrupt()` operation in `IdempotentSideEffectGuard.run_once(effect_key, fn)` (or place side effects in an upstream node) so `Command(resume=...)` never duplicates mutations.
4. **Validate Adaptive Thinking + `tool_choice` at Construction Time:** Reject `tool_choice not in ("auto", "none")` when `adaptive_thinking=True` before sending any API request.

### Worked example
The complete offline-reproducible `P3` orchestrator lives in [claims_orchestrator.py](./claims_orchestrator.py) with 14 unit tests in [tests/test_claims_orchestrator.py](./tests/test_claims_orchestrator.py). Key components:
- `ClaimsTriageWorkflow`: Deterministic Routing (`FAST_TRACK` / `STANDARD_ADJUSTER` / `SIU_ESCALATION`), Parallelization (coverage + history + documents), and Chaining gate.
- `run_evaluator_optimizer`: Bounded Evaluator-Optimizer refinement loop.
- `PermissionEvaluator`: Enforces the exact 6-stage `claude-agent-sdk` permission order (`PreToolUse` -> Deny -> Ask -> `permission_mode` -> Allow -> `can_use_tool`).
- `BoundedClaimsAgent`: Enforces `max_steps`, `max_tokens`, `max_wall_seconds`, `max_repeated_fingerprints`, and adaptive-thinking `tool_choice` rules.
- `HITLInterruptManager` + `IdempotentSideEffectGuard`: Simulates `interrupt()` / `Command(resume=...)` node re-execution with single-execution side-effect protection.

Run the syntax check, unit tests, and demo locally:
```powershell
python -m py_compile 06-AGENTS-AND-ORCHESTRATION/claims_orchestrator.py 06-AGENTS-AND-ORCHESTRATION/tests/test_claims_orchestrator.py
python -m unittest discover -s 06-AGENTS-AND-ORCHESTRATION/tests -v
python 06-AGENTS-AND-ORCHESTRATION/claims_orchestrator.py
```

Observed output:
```text
Ran 14 tests in 0.003s

OK
1. Deterministic ClaimsTriageWorkflow:
   lane=fast_track gate_passed=True reserve=$680.00
2. PermissionEvaluator (bypassPermissions + PreToolUse hook):
   decision=deny stage=PreToolUseHook
3. BoundedClaimsAgent loop detection:
   stop_reason=action_loop_detected steps=2
4. HITL interrupt() + Command(resume=...) node re-execution:
   ckpt1_interrupted=True ckpt2_interrupted=False node_runs=2 side_effect_runs=1
```

**What this output proves:** First, `decision=deny stage=PreToolUseHook` confirms that Stage 1 safety hooks still block unauthorized actions even under `bypassPermissions`. Second, `node_runs=2 side_effect_runs=1` proves that resuming an interrupted LangGraph node re-executes it from line 1, while `IdempotentSideEffectGuard` prevents the pre-interrupt ledger write from running twice.

With the offline orchestrator verified, the decision table below helps you choose between deterministic workflows, `claude-agent-sdk`, Managed Agents, LangGraph, and Microsoft Agent Framework.

---

## 6. Alternatives and trade-offs

### Decision guide

| Option | Best When | Avoid When | Cost & Latency | Reliability & Complexity | Security & Ops Impact |
|---|---|---|---|---|---|
| **Deterministic Workflow (Python + Chaining/Routing/Parallel)** | Steps and branching rules are known upfront (`P3` triage) | Open-ended research with unpredictable tool sequences | Lowest token cost & lowest latency | Highest determinism; trivial to unit test | Full code-level control; zero prompt-driven routing drift |
| **`claude-agent-sdk` (`0.2.x`, `query()` / `ClaudeSDKClient`)** | Bounded coding/triage agent needing local hooks, `PreToolUse` gates, & `can_use_tool` | Multi-day durable HITL pauses across server restarts | Medium; scales with `max_turns` & tool outputs | High within single process; needs external store for multi-day state | Strongest local hook pipeline (`PreToolUse` beats `bypassPermissions`) |
| **Claude Managed Agents (`managed-agents-2026-04-01`)** | Need hosted sandbox Environment + persistent Session event log + SSE Events | Deploying natively on Bedrock, Vertex AI, or Microsoft Foundry | Managed service overhead; zero self-hosted sandbox ops | High for hosted sessions; Beta status (`2026-04-01`) | Anthropic-managed AWS/GCP; Private Beta `cma-server` for other clouds |
| **`langgraph` (`1.2.24` + `PostgresSaver` `3.2.1`)** | Stateful graph workflows with dynamic `interrupt()` / `Command(resume=...)` HITL | Simple 2-step linear scripts where graph boilerplate is overkill | Low overhead; Postgres checkpoint I/O per superstep | Very high durability per `thread_id`; must handle node re-execution | Requires Postgres `setup()` (`autocommit=True`) & idempotent pre-interrupt nodes |
| **Microsoft Agent Framework (`v1.0 GA`, `SRC-050`)** | Polyglot `.NET` + Python Azure enterprise teams unifying Semantic Kernel + AutoGen | Pure Anthropic-first Python stacks without Azure Durable Task needs | Comparable to LangGraph; Azure hosting costs | GA (`Apr 2026`); Durable Task extension for long runs | Native Azure/Foundry enterprise RBAC integration |

---

## 7. Production and failure modes

### Production concerns & failure scenarios

1. **Duplicate Payout/Audit Side Effects on HITL `Command(resume=...)`**
   - **Symptom:** Every time an adjuster approves a claim via `Command(resume=...)`, the pre-approval audit record or reserve hold is written twice.
   - **Evidence:** `node_runs == 2` in execution traces for a single `thread_id`, and two identical ledger rows appear in Postgres.
   - **Root cause:** LangGraph re-executes the interrupted node from the start upon `Command(resume=...)`, and the side effect was placed before `interrupt()` without an idempotency guard.
   - **Immediate remediation & permanent fix:** Move side effects into a preceding node or wrap them in `IdempotentSideEffectGuard.run_once(effect_key, fn)`.
   - **Regression test & monitoring:** `TestHITLInterruptManager.test_interrupt_and_resume_reexecutes_node_with_idempotent_guard`; alert on duplicate `effect_key` writes.

2. **`PreToolUse` Hook Denials Under `bypassPermissions`**
   - **Symptom:** An agent configured with `permission_mode="bypassPermissions"` still fails tool calls with permission denied.
   - **Evidence:** Trace shows `stage="PreToolUseHook"`, `decision="deny"`, `on_failure="block"`.
   - **Root cause:** Operators assumed `bypassPermissions` skips all checks, forgetting that Stage 1 (`PreToolUse` hooks) executes *before* Stage 4 (`permission_mode`).
   - **Immediate remediation & permanent fix:** Inspect `PreToolUse` hook rules; keep safety hooks active for high-risk mutations (`amount_usd > 5000`) and log the exact `stage` in `PermissionDecision`.
   - **Regression test & monitoring:** `TestPermissionEvaluator.test_pre_tool_use_hook_blocks_even_under_bypass_permissions`; alert on unexpected hook-block spikes.

3. **Runaway Infinite Tool-Call Loop**
   - **Symptom:** Agent burns through `max_turns` or token quota calling `lookup_claim({"claim_id": "CLM-201"})` repeatedly.
   - **Evidence:** Identical `canonical_fingerprint` appears on consecutive steps in `TraceEvent` logs.
   - **Root cause:** No action-fingerprint loop detector or token cap was configured on the agent loop.
   - **Immediate remediation & permanent fix:** Enforce `max_repeated_fingerprints`, `max_steps`, and `max_tokens` in `BoundedClaimsAgent`, terminating with `StopReason.LOOP_DETECTED`.
   - **Regression test & monitoring:** `TestBoundedClaimsAgent.test_stops_on_repeated_action_fingerprint_loop`; alert on `stop_reason == "action_loop_detected"`.

4. **`400 Bad Request` Combining Adaptive Thinking with Forced `tool_choice`**
   - **Symptom:** Agent initialization or first turn fails with HTTP `400` when adaptive thinking is turned on.
   - **Evidence:** Request payload contains `thinking={"type": "adaptive"}` alongside `tool_choice="any"` or `{"type": "tool", ...}`.
   - **Root cause:** Adaptive thinking only supports `tool_choice="auto"` or `"none"`.
   - **Immediate remediation & permanent fix:** Validate `tool_choice in ("auto", "none")` at agent construction time (`BoundedClaimsAgent.__init__`).
   - **Regression test & monitoring:** `TestBoundedClaimsAgent.test_adaptive_thinking_rejects_forced_tool_choice`; alert on any spike in HTTP `400 invalid_request_error` from agent endpoints.

### Common mistakes
- Using an autonomous agent loop for deterministic triage where Routing + Parallelization + Prompt Chaining is faster and cheaper.
- Forgetting `autocommit=True` when running `PostgresSaver.setup()` in LangGraph.
- Assuming Claude Managed Agents runs natively on Amazon Bedrock, Google-managed Vertex AI, or Microsoft Foundry.

With the primary failure modes diagnosed, the next section pins exact SDK versions, multi-provider agent parity (`openai-agents`, Google ADK, Computer Use), and cloud runtime availability as of `2026-11-30`.

---

## 8. Claude ecosystem and current platform specifics

- **Verification Status & Date (`2026-11-30`):**
  - `claude-agent-sdk` (`0.2.x` PyPI, `GA`, `SRC-018`): `query()` stateless async generator, `ClaudeSDKClient` (`async with` + `await client.query()` + `receive_response()`), `ClaudeAgentOptions`, `on_failure="block"` in `v0.2.177+`, fixed 6-stage permission evaluation order.
  - Claude Managed Agents (`managed-agents-2026-04-01`, `Public/Private Beta`, `SRC-018`, `SRC-013`): 4-part model (Agent, Environment, Session, Events).
  - `langgraph` (`1.2.24`, `GA`) & `langgraph-checkpoint-postgres` (`3.2.1`, `GA`, `SRC-048`): `StateGraph`, `PostgresSaver`, `interrupt()` / `Command(resume=...)`.
  - Microsoft Agent Framework (`v1.0 GA` Apr 2026, `SRC-050`): Unifies Semantic Kernel + AutoGen (`agent-framework` / `agent-framework-core` in Python + .NET).
  - Adaptive thinking (`SRC-004`, `GA`): `tool_choice` restricted to `"auto"` or `"none"`.

### Multi-Provider Agent SDK Parity & Computer Use (`SRC-081`, `SRC-088`, `SRC-093`, `SRC-094`)
- **OpenAI Agents SDK (`openai-agents` `v0.26.0`, `SRC-081`):** Python-first `Agent` and `Runner.run(...)` abstractions providing built-in multi-agent handoffs, input/output guardrails, and run tracing.
- **Google ADK & A2A Interoperability (`RemoteA2aAgent` / `to_a2a()`, `SRC-088`):** Google's Agent Development Kit (ADK) exposes local agents as A2A `v1.0` services via `to_a2a()` and delegates to remote peer agents via `RemoteA2aAgent`.
- **Computer Use Action Loops (`SRC-093`, `SRC-094`):** When a legacy insurance portal lacks an API, both Anthropic (`computer_toolset`: `screenshot`, `left_click`, `type`, `zoom`, GA `2026-08-20`, `SRC-093`) and OpenAI (`computer_call` / `computer_call_output` via Responses & Agents APIs, GA `2026-09-29`, `SRC-094`) operate in a bounded **screenshot -> action -> screenshot** loop inside an isolated sandbox, requiring strict step budgets and human confirmation before clicking mutating UI actions.

### Cloud Parity & Runtime Matrix (`SRC-013`, `SRC-018`, `SRC-048`, `SRC-050`)

| Runtime / Capability | Anthropic Direct / Claude Platform | Amazon Bedrock | Google Vertex AI (Google-managed) | Microsoft Foundry |
|---|---|---|---|---|
| **Claude Managed Agents (`managed-agents-2026-04-01`)** | **Available** (Claude API, Claude Platform on AWS, Anthropic-managed GCP) (`SRC-018`) | **Unavailable natively** (Private Beta self-hosted `cma-server` can route inference, `SRC-013`) | **Unavailable natively** (Private Beta self-hosted `cma-server` can route inference, `SRC-013`) | **Unavailable natively** (Private Beta self-hosted `cma-server` can route inference, `SRC-013`) |
| **`claude-agent-sdk` (`0.2.x`)** | `GA` (native Claude API) (`SRC-018`) | Supported via Bedrock model provider config | Supported via Vertex provider config | Supported via Foundry endpoint config (subject to Foundry API parity, `SRC-013`) |
| **LangGraph (`1.2.24`) + `PostgresSaver` (`3.2.1`)** | `GA` (model-agnostic Python orchestration, `SRC-048`) | `GA` | `GA` | `GA` |
| **Microsoft Agent Framework (`v1.0 GA`)** | Supported via custom/Anthropic client | Supported | Supported | **Native** Azure / Foundry integration (`SRC-050`) |

---

## 9. Hands-on exercises

### 9.1 Beginner warm-up
- **Setup & Goal:** Run `python 06-AGENTS-AND-ORCHESTRATION/claims_orchestrator.py` and inspect all four output blocks.
- **Acceptance criteria & expected output:** Confirm `lane=fast_track gate_passed=True reserve=$680.00`, `decision=deny stage=PreToolUseHook`, `stop_reason=action_loop_detected steps=2`, and `node_runs=2 side_effect_runs=1`.

### 9.2 Core implementation exercise
- **Setup & Goal:** Add a `max_reserve_auto_approve_usd` threshold check inside `ClaimsTriageWorkflow.run()` in [claims_orchestrator.py](./claims_orchestrator.py) that routes any `STANDARD_ADJUSTER` claim above `$10,000` into a `"pending_supervisor_review"` gate status.
- **Acceptance criteria, test instructions & solution rubric:** Add `>= 2` tests in [tests/test_claims_orchestrator.py](./tests/test_claims_orchestrator.py) verifying claims `<= $10,000` pass and claims `> $10,000` halt at the gate.
  - **Pass:** All 14 existing tests + `>= 2` new tests pass via `python -m unittest discover -s 06-AGENTS-AND-ORCHESTRATION/tests -v`.
  - **Partial:** Gate logic works, but `TraceEvent` is not recorded or untested.
  - **Fail:** Existing tests break or `unittest` fails.

### 9.3 Debugging or failure exercise
- **Broken artifact / failure symptom:** A staging `P3` HITL node writes a duplicate ledger row every time an adjuster clicks "Approve" (`Command(resume=...)`), and a separate agent throws `400` on startup with `thinking={"type": "adaptive"}` and `tool_choice="any"`.
- **Diagnosis & fix rubric:** Wrap the pre-`interrupt()` write in `IdempotentSideEffectGuard.run_once()` (verified by `node_runs == 2, execution_count == 1`), and change `tool_choice` to `"auto"` (verified by `BoundedClaimsAgent` validation).

### 9.4 Architecture decision exercise
- **Constraints & SLA:** Design the `P3` Claims Triage & HITL Approval orchestrator for 50,000 claims/day: 80% are simple `auto_glass` / `property_storm` triage (`< 1.5s` p95), 15% require bounded multi-tool investigation, and 5% require multi-day human adjuster approval stored across pod restarts on Google-managed Vertex AI.
- **Required ADR / trade-off rubric:** Write a 1-page ADR justifying: (a) why 80% use `ClaimsTriageWorkflow` (Routing + Parallelization + Chaining), (b) why 15% use `BoundedClaimsAgent` with step/token/fingerprint budgets, (c) why 5% multi-day HITL uses `langgraph` (`1.2.24`) + `PostgresSaver` (`3.2.1`) rather than in-memory `ClaudeSDKClient`, and (d) why Claude Managed Agents is *not* selected natively on Google-managed Vertex AI (`SRC-013`, `SRC-018`).

### 9.5 Stretch challenge
- **Extended production constraint:** Extend `BoundedClaimsAgent` in [claims_orchestrator.py](./claims_orchestrator.py) to support an `Orchestrator-Workers` fan-out step (`ThreadPoolExecutor`) that aggregates 3 worker assessments before emitting `final_answer`, while still honoring `max_tokens`.
- **Validation criteria:** All 14 existing tests plus `>= 2` new tests pass offline via `python -m unittest discover -s 06-AGENTS-AND-ORCHESTRATION/tests -v`.

### Completion gate
Verify all 7 criteria before marking `M06` complete:
1. Explain the 5 composable workflow patterns vs. bounded agent loops (`SRC-017`) and LangGraph `interrupt()` re-execution (`SRC-048`).
2. Implement `ClaimsTriageWorkflow`, `PermissionEvaluator`, `BoundedClaimsAgent`, and `HITLInterruptManager` in Python 3.12+ ([claims_orchestrator.py](./claims_orchestrator.py)).
3. Pass all `unittest` cases (`python -m unittest discover -s 06-AGENTS-AND-ORCHESTRATION/tests -v`).
4. Diagnose `PreToolUse` hook blocks under `bypassPermissions`, loop-detection stops, adaptive-thinking `tool_choice` errors, and duplicate pre-`interrupt()` side effects.
5. Complete the Exercise 9.4 ADR with explicit cost, latency, durability, and cloud-parity trade-offs.
6. Pass Section 12 closed-book Q&A and all 3 scenarios.
7. Integrate `ClaimsTriageWorkflow` + `HITLInterruptManager` into your `P3` deliverable.

---

## 10. Certification lens

### Developer certification lens (`CCDV-F` / `CCDV-P`)
- **`claude-agent-sdk` (`0.2.x`, `SRC-018`):** Know `query()` vs. `ClaudeSDKClient`, `ClaudeAgentOptions`, and the exact 6-stage permission evaluation order (`PreToolUse` hooks with `on_failure="block"` -> Deny -> Ask -> `permission_mode` -> Allow -> `can_use_tool`)—especially that `PreToolUse` hooks still block under `bypassPermissions`.
- **LangGraph HITL & Adaptive Thinking (`SRC-004`, `SRC-048`):** Know that `Command(resume=...)` re-executes the interrupted node from the start (requiring idempotent pre-`interrupt()` side effects), `PostgresSaver.setup()` requires `autocommit=True`, and adaptive thinking restricts `tool_choice` to `"auto"` or `"none"`.

### Architect certification lens (`CCAR-P`)
- **Earn Complexity & Runtime Selection (`SRC-017`, `SRC-018`, `SRC-048`, `SRC-050`):** Justify deterministic workflows over autonomous agents for predictable pipelines; choose between `claude-agent-sdk`, Claude Managed Agents (4-part model), LangGraph + Postgres, and Microsoft Agent Framework (`v1.0 GA`) for polyglot `.NET`/Azure enterprises.
- **Cloud Parity (`SRC-013`, `SRC-018`):** Reject architectures assuming Claude Managed Agents (`managed-agents-2026-04-01`) runs natively on Bedrock, Google-managed Vertex AI, or Microsoft Foundry without Private Beta self-hosted `cma-server`.

---

## 11. Summary and refresher

- **Key takeaways:**
  - **Earn complexity (`SRC-017`):** Use the 5 composable workflow patterns (Prompt Chaining, Routing, Parallelization, Orchestrator-Workers, Evaluator-Optimizer) before reaching for an open-ended agent loop.
  - **Bound every agent loop:** Enforce `max_steps`, `max_tokens`, `max_wall_seconds`, and SHA-256 action-fingerprint loop detection; keep `tool_choice` as `"auto"` or `"none"` with adaptive thinking (`SRC-004`).
  - **Permission precedence (`SRC-018`):** `PreToolUse` hooks (`on_failure="block"`) run *first* and still block even when `permission_mode="bypassPermissions"`.
  - **LangGraph HITL invariant (`SRC-048`):** `Command(resume=...)` re-executes the interrupted node from the start—guard or isolate all pre-`interrupt()` side effects.
  - **Cloud parity (`SRC-013`, `SRC-018`):** Claude Managed Agents (`managed-agents-2026-04-01`) is available on Claude API, Google Cloud (Anthropic-managed), and Claude Platform on AWS, and unavailable natively on Bedrock, Google-managed Vertex AI, and Microsoft Foundry.
- **Rules of thumb & decision checklist:**
  - [ ] Can this task be solved with Routing + Parallelization + Prompt Chaining instead of an agent loop?
  - [ ] Does the agent loop enforce `max_steps`, `max_tokens`, wall-clock cap, and fingerprint loop detection?
  - [ ] Are `PreToolUse` hooks and `tool_choice in ("auto", "none")` (for adaptive thinking) validated?
  - [ ] Are all side effects before `interrupt()` idempotent across node re-execution?
  - [ ] Does the chosen runtime match target cloud parity (Managed Agents vs. Bedrock/Vertex/Foundry)?
- **Common traps:** Putting unguarded DB writes before `interrupt()`; assuming `bypassPermissions` skips `PreToolUse` hooks; forcing `tool_choice="any"` with adaptive thinking; assuming Managed Agents is native on Bedrock/Vertex/Foundry.

### Resources
1. **Building Effective Agents** — Anthropic (`T1`, Checked `2026-11-30`): https://www.anthropic.com/engineering/building-effective-agents — Composable workflows vs. autonomous agents (`SRC-017`).
2. **Claude Agent SDK Python (`0.2.x`) & Managed Agents (`2026-04-01`)** — Anthropic (`T1`, Checked `2026-11-30`, Agent SDK `GA` / Managed Agents `Beta`): https://github.com/anthropics/claude-agent-sdk-python — `query()`, `ClaudeSDKClient`, permission order, 4-part Managed Agents model (`SRC-018`).
3. **Cloud Parity (Bedrock / Vertex / Foundry)** — Anthropic (`T1`, Checked `2026-11-30`, `GA`): https://platform.claude.com/docs/en/build-with-claude/claude-on-amazon-bedrock — Managed Agents cloud availability & `cma-server` (`SRC-013`).
4. **Adaptive Thinking & Effort** — Anthropic (`T1`, Checked `2026-11-30`, `GA`): https://platform.claude.com/docs/en/build-with-claude/thinking — `tool_choice` `"auto"`/`"none"` constraint (`SRC-004`).
5. **Effective Context Engineering for AI Agents** — Anthropic (`T1`, Checked `2026-11-30`): https://www.anthropic.com/research/effective-context-engineering-for-ai-agents — Attention budgets & context rot (`SRC-010`).
6. **LangGraph Python (`1.2.24`) & `langgraph-checkpoint-postgres` (`3.2.1`)** — LangChain (`T1`, Checked `2026-11-30`, `GA`): https://docs.langchain.com/oss/python/langgraph/ — `StateGraph`, `PostgresSaver`, `interrupt()`, `Command(resume=...)` (`SRC-048`).
7. **Microsoft Agent Framework (`v1.0 GA`)** — Microsoft (`T1`, Checked `2026-11-30`, `GA Apr 2026`): https://learn.microsoft.com/en-us/agent-framework — Unified Semantic Kernel + AutoGen polyglot option (`SRC-050`).
8. **OpenAI Agents SDK (`openai-agents` `v0.26.0`)** — OpenAI (`T1`, Checked `2026-12-01`, `v0.26.0`): https://github.com/openai/openai-agents-python — `Agent`, `Runner`, handoffs, guardrails (`SRC-081`).
9. **Google ADK A2A Interoperability** — Google (`T1`, Checked `2026-12-01`, `Active`): https://google.github.io/adk-docs/a2a/quickstart-consuming/ — `to_a2a()` & `RemoteA2aAgent` (`SRC-088`).
10. **Computer Use Tool Loops** — Anthropic / OpenAI (`T1`, Checked `2026-12-01`, `GA`): https://docs.anthropic.com/en/docs/build-with-claude/tool-use/computer-use-tool & https://platform.openai.com/docs/guides/tools-computer-use — `computer_toolset` & `computer_call` (`SRC-093`, `SRC-094`).

---

## 12. Knowledge check and Q&A

### Questions

**Q1 (Workflows vs. Agents — Objective 1 & 4):** Your claims triage pipeline always runs three fixed steps: classify claim type, fetch coverage + history in parallel, and compute a reserve if documents are attached. Which architecture best fits (`SRC-017`)?
- A) An unbounded autonomous agent loop with `max_turns=50`
- B) A deterministic composable workflow combining Routing, Parallelization (Sectioning), and Prompt Chaining with a gate
- C) A multi-agent debate swarm
- D) Forcing `tool_choice="any"` with adaptive thinking

**Q2 (`claude-agent-sdk` Execution Surfaces — Objective 2):** In `claude-agent-sdk` (`0.2.x`), how do `query()` and `ClaudeSDKClient` differ (`SRC-018`)?
- A) `query()` is a stateless one-shot async generator; `ClaudeSDKClient` is an async context manager supporting multi-turn `.query()` + `.receive_response()`
- B) `query()` requires Postgres; `ClaudeSDKClient` is synchronous-only
- C) `ClaudeSDKClient` disables all hooks
- D) Both are deprecated in `0.2.x`

**Q3 (Permission Evaluation Order — Objective 3 & 5):** You set `permission_mode="bypassPermissions"` in `claude-agent-sdk`, but a `PreToolUse` hook returns `allow=False` (`on_failure="block"`). What happens (`SRC-018`)?
- A) `bypassPermissions` overrides the hook and executes the tool
- B) The tool is blocked because `PreToolUse` hooks are evaluated first, before `permission_mode`
- C) The `can_use_tool` callback overrides the hook
- D) The SDK silently retries 10 times

**Q4 (LangGraph HITL Re-Execution — Objective 1 & 5):** In LangGraph (`1.2.24`), a node writes a row to a ledger, calls `interrupt({...})`, and later resumes via `Command(resume=...)`. What happens if the ledger write has no idempotency guard (`SRC-048`)?
- A) Execution resumes on the line immediately after `interrupt()`, so the write runs once
- B) Resuming re-executes the interrupted node from the start, causing the ledger write to execute a second time
- C) `PostgresSaver` automatically rolls back all external HTTP/DB calls
- D) `Command(resume=...)` skips the node entirely

**Q5 (Adaptive Thinking & `tool_choice` — Objective 4 & 5):** Which `tool_choice` values are valid when `thinking={"type": "adaptive"}` is enabled in an agent loop (`SRC-004`)?
- A) `"auto"` and `"none"` only
- B) `"any"` and `"tool"` only
- C) `"required"` and `"forced"`
- D) Any string value is accepted

**Q6 (Loop Detection — Objective 3 & 5):** Why does `BoundedClaimsAgent` hash `(tool_name, canonical_sorted_args)` into an action fingerprint?
- A) To encrypt tool outputs at rest
- B) To detect when the agent is stuck calling the exact same tool with identical arguments repeatedly and terminate cleanly
- C) To replace `PostgresSaver` checkpointing
- D) To bypass `PreToolUse` hooks

**Q7 (Claude Managed Agents Cloud Parity — Objective 2 & 6):** Where is Claude Managed Agents (`managed-agents-2026-04-01`) **unavailable natively** (`SRC-013`, `SRC-018`)?
- A) Anthropic Claude API
- B) Claude Platform on AWS
- C) Amazon Bedrock, Google-managed Vertex AI, and Microsoft Foundry (without Private Beta self-hosted `cma-server`)
- D) Anthropic-managed Google Cloud

**Q8 (Claude Managed Agents 4-Part Model — Objective 1):** What are the four core primitives of Claude Managed Agents (`SRC-018`)?
- A) Prompt, Vector, Index, Grader
- B) Agent, Environment, Session, Events
- C) Thread, Mutex, Socket, Pipe
- D) Workflow, Activity, Saga, Timer

**Q9 (LangGraph `PostgresSaver` Setup — Objective 3):** What is required when initializing `PostgresSaver` (`langgraph-checkpoint-postgres` `3.2.1`) for durable HITL (`SRC-048`)?
- A) `checkpointer.setup()` with `autocommit=True` and passing `{"configurable": {"thread_id": ...}}` on invoke
- B) Sticky `Mcp-Session-Id` headers
- C) `permission_mode="bypassPermissions"`
- D) Disabling `thread_id`

**Q10 (Microsoft Agent Framework — Objective 2):** What is Microsoft Agent Framework (`v1.0 GA`, Apr 2026, `SRC-050`)?
- A) A replacement for Python `unittest`
- B) Microsoft's unified `GA` framework combining Semantic Kernel and AutoGen (Python `agent-framework` + .NET)
- C) An Anthropic-only SSE parser
- D) A deprecated `mcp` v1.x wrapper

### Scenario practice

**Scenario 1 (Easy — Runaway Loop & Adaptive Thinking `400`):**
An engineer deploys a `P3` claims agent with `thinking={"type": "adaptive"}`, `tool_choice="any"`, and no `max_repeated_fingerprints` limit. On startup it throws `400`; after switching `tool_choice` to `"auto"`, a malformed claim causes it to call `lookup_claim` 40 times in a row. Identify both root causes and the exact fixes in `claims_orchestrator.py`.

**Scenario 2 (Medium — Duplicate Side Effect on HITL Resume & Hook Block):**
During staging tests: (1) an adjuster approves a claim via `Command(resume={"approved": True})`, and two identical `reserve_hold` records appear in Postgres; (2) a test runner using `permission_mode="bypassPermissions"` still gets `PermissionDecision(decision="deny", stage="PreToolUseHook")`. Explain both behaviors and how to resolve them cleanly.

**Scenario 3 (Hard — Multi-Cloud `P3` Claims Architecture):**
An insurance enterprise runs on Microsoft Foundry and Google-managed Vertex AI. They want: (a) `< 1.5s` triage for 80% of claims, (b) bounded multi-step investigation for 15%, (c) 72-hour durable HITL approval for 5%, and (d) `.NET` interoperability for one legacy billing team. Design the architecture using `ClaimsTriageWorkflow`, `BoundedClaimsAgent`, `langgraph` + `PostgresSaver`, and note where Claude Managed Agents and Microsoft Agent Framework (`v1.0 GA`) fit or do not fit.

---

### Answer key & distractor rationales

- **Q1: B.**
  - *Key evidence:* Fixed, predictable steps should use composable workflows (Routing + Parallelization + Chaining with gates) rather than an autonomous loop (`SRC-017`).
  - *Distractors:* A and C add unnecessary cost, latency, and variance; D triggers a `400` with adaptive thinking (`SRC-004`).
  - *Principle:* Earn complexity—use workflows when control flow is known upfront.

- **Q2: A.**
  - *Key evidence:* `claude-agent-sdk` `0.2.x` provides stateless `query()` and stateful async-context `ClaudeSDKClient` (`SRC-018`).
  - *Distractors:* B is false (`query()` is stateless and does not require Postgres, and `ClaudeSDKClient` is an async context manager rather than synchronous-only); C is false (`ClaudeSDKClient` supports `hooks` via `ClaudeAgentOptions`, including `PreToolUse` hooks); D is false (both `query()` and `ClaudeSDKClient` are active GA primitives in `claude-agent-sdk` `0.2.x`).
  - *Principle:* Match one-shot vs. multi-turn session needs to the SDK primitive.

- **Q3: B.**
  - *Key evidence:* `claude-agent-sdk` evaluates `PreToolUse` hooks first; hook denials apply even in `bypassPermissions` (`SRC-018`).
  - *Distractors:* A and C invert the fixed 6-stage order; D fabricates retry behavior.
  - *Principle:* `PreToolUse` hooks are the highest-precedence safety boundary.

- **Q4: B.**
  - *Key evidence:* LangGraph `Command(resume=...)` re-executes the interrupted node from the start (`SRC-048`).
  - *Distractors:* A assumes mid-function continuation; C is false (`PostgresSaver` cannot roll back external HTTP/DB side effects); D is false (`Command(resume=...)` re-enters the interrupted node rather than skipping it).
  - *Principle:* Guard or isolate all pre-`interrupt()` side effects for idempotency.

- **Q5: A.**
  - *Key evidence:* Adaptive thinking supports only `tool_choice="auto"` or `"none"` (`SRC-004`).
  - *Distractors:* B is false (forced tool selection like `"any"` or `{"type": "tool", ...}` returns `400` under adaptive thinking); C is false (`"required"` and `"forced"` are not valid Anthropic Messages `tool_choice` values); D is false (passing anything other than `"auto"` or `"none"` with adaptive thinking raises a `400` error).
  - *Principle:* Validate thinking/tool-choice compatibility before API calls.

- **Q6: B.**
  - *Key evidence:* Hashing `(tool_name, canonical_sorted_args)` detects repeated no-progress tool calls so `BoundedClaimsAgent` halts with `StopReason.LOOP_DETECTED`.
  - *Distractors:* A is false (SHA-256 action fingerprints are one-way hashes for loop detection, not encryption); C is false (`PostgresSaver` persists graph state across turns/restarts, whereas fingerprints only detect repeated in-loop calls); D is false (fingerprints never bypass `PreToolUse` hooks, which remain Stage 1 of permission evaluation).
  - *Principle:* Every agent loop needs deterministic loop-detection bounds.

- **Q7: C.**
  - *Key evidence:* Managed Agents (`managed-agents-2026-04-01`) is unavailable natively on Bedrock, Google-managed Vertex AI, and Microsoft Foundry (`SRC-013`, `SRC-018`).
  - *Distractors:* A, B, and D are supported Managed Agents surfaces.
  - *Principle:* Never assume Managed Agents parity on hyperscaler-managed endpoints.

- **Q8: B.**
  - *Key evidence:* Managed Agents uses the 4-part model: Agent, Environment, Session, Events (`SRC-018`).
  - *Distractors:* A is false (Prompt, Vector, Index, and Grader belong to RAG/evaluation pipelines, not Managed Agents primitives); C is false (Thread, Mutex, Socket, and Pipe are OS/IPC primitives, not Managed Agents API resources); D is false (Workflow, Activity, Saga, and Timer are durable execution/Temporal concepts, not the 4-part Managed Agents model).
  - *Principle:* Separate agent definition, sandbox environment, session log, and SSE event stream.

- **Q9: A.**
  - *Key evidence:* `PostgresSaver` (`3.2.1`) requires `checkpointer.setup()` (`autocommit=True`) and `thread_id` in `configurable` (`SRC-048`).
  - *Distractors:* B and C belong to legacy MCP and `claude-agent-sdk`; D breaks per-thread checkpointing.
  - *Principle:* Durable graph state requires explicit `thread_id` keying and schema setup.

- **Q10: B.**
  - *Key evidence:* Microsoft Agent Framework (`v1.0 GA`, Apr 2026) unifies Semantic Kernel and AutoGen across Python and .NET (`SRC-050`).
  - *Distractors:* A is false (Microsoft Agent Framework is an agent orchestration SDK, not a replacement for Python `unittest`); C is false (it is a multi-model orchestration framework, not an Anthropic-only SSE parser); D is false (it unifies Semantic Kernel and AutoGen at `v1.0 GA`, not a deprecated `mcp` v1.x wrapper).
  - *Principle:* Recognize polyglot enterprise frameworks alongside Python-first stacks.

#### Scenario Rubrics
- **Scenario 1:** (1) Adaptive thinking rejects `tool_choice="any"` (`400`, `SRC-004`); fix by enforcing `tool_choice in ("auto", "none")` in `BoundedClaimsAgent`. (2) Missing fingerprint loop detection allowed 40 identical calls; fix by setting `max_repeated_fingerprints=2` + `max_steps` + `max_tokens`.
- **Scenario 2:** (1) `Command(resume=...)` re-executed the node from line 1 (`SRC-048`), duplicating `reserve_hold`; fix with `IdempotentSideEffectGuard.run_once()` or moving the hold to an upstream node. (2) `PreToolUse` hooks run before `bypassPermissions` (`SRC-018`); inspect the hook condition if the denial is unintended, or keep it if enforcing a hard safety cap.
- **Scenario 3:** (a) Route 80% through `ClaimsTriageWorkflow` (deterministic Routing + Parallelization + Chaining) for `< 1.5s` p95; (b) route 15% through `BoundedClaimsAgent` with step/token/fingerprint budgets; (c) route 5% 72-hour HITL through `langgraph` (`1.2.24`) + `PostgresSaver` (`3.2.1`) with idempotent pre-`interrupt()` guards; (d) exclude native Claude Managed Agents on Foundry/Google-managed Vertex AI (`SRC-013`, `SRC-018`), and note Microsoft Agent Framework (`v1.0 GA`, `SRC-050`) as the polyglot `.NET` integration option for the legacy billing team.
