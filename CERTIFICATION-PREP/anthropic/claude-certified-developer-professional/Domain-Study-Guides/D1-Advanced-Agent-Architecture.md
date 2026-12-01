# D1 — Advanced Agent Architecture and Orchestration (`17%`)

- **Exam Weight:** `17%` (~10 scored items)
- **Verified Named Skills (`v1.0`):** `Multi-Agent Orchestration` · `Durable Execution and State Management` · `Architecture Selection at Scale` · `Context and Memory Architecture`
- **Canonical Core Modules:** [M03 Context Engineering](../../../../03-CONTEXT-ENGINEERING/README.md) · [M05 Tools & MCP](../../../../05-TOOLS-API-AND-MCP/README.md) · [M06 Agents & Orchestration](../../../../06-AGENTS-AND-ORCHESTRATION/README.md) · [M10 Cost & Scale](../../../../10-COST-LATENCY-AND-SCALE/README.md) · [M11 Advanced Agents & Durability](../../../../11-ADVANCED-AGENTS-AND-DURABILITY/README.md)

---

## 1. Why This Domain Matters in Production

At Foundations level, a single prompt-tool loop handles most tasks. In production at scale, long-running agents crash mid-flight, accumulate hundreds of thousands of tokens in conversation history, blow past latency budgets when serializing tool calls, and fail silently when subagents overwrite shared state. Domain 1 tests whether you can design **isolated, resumable, cache-safe multi-agent architectures** and know when to simplify an agent back into a deterministic workflow.

---

## 2. Mental Model & Orchestration Mechanics

Think of a production multi-agent system like an operating system kernel managing worker processes. Each subagent gets its own isolated context window (address space), communicates with the supervisor through typed contracts rather than raw conversation dumps, and checkpoints its state to durable storage before every irreversible side effect.

```mermaid
flowchart TD
    U["User Request"] --> S["Supervisor Agent (Router + Policy)"]
    S -->|"Isolated Sub-task A"| W1["Worker 1 (Read-Only Research)"]
    S -->|"Isolated Sub-task B"| W2["Worker 2 (Code / Tool Execution)"]
    W1 -->|"Typed Result + Citations"| S
    W2 -->|"Typed Result + Diff"| S
    S -->|"Checkpointed State"| DB["Durable Store (WAL / Postgres / Temporal)"]
    S -->|"Irreversible Action"| H["Human-in-the-Loop (HITL) Approval Gate"]
```

### Key Architectural Mechanics
1. **Multi-Agent Orchestration:** Use a **supervisor/worker hierarchy** when tasks require central coordination and policy enforcement, and **parallel subagent dispatch** when subtasks are independent (such as researching three microservices simultaneously). Always enforce **context-isolation boundaries**: pass only the task specification and required identifiers to a worker, never the parent's full noisy history.
2. **Durable Execution and State Management:** Long-running agents must survive process restarts, network drops, and model version upgrades. Persist a deterministic checkpoint after each completed step (using a Write-Ahead Log (`WAL`), `LangGraph` `PostgresSaver`, or `Temporal` workflow history) and store `model_version` + `prompt_version` with each session so resumed runs do not mix incompatible reasoning formats.
3. **Architecture Selection at Scale:** A **workflow** (fixed directed graph of LLM calls and code) beats an open-ended **agent** whenever the step sequence is predictable, latency Service Level Objectives (`SLOs`) are tight, or auditability is mandatory. Evolve a workflow into an agent only when branching depth cannot be enumerated statically; conversely, compile stable, repetitive agent paths back into deterministic workflows.
4. **Context and Memory Architecture:** As sessions grow, raw transcripts cause context rot and rising input-token bills. Use **cache-safe instruction changes** (keep `Tools -> System -> Messages` prefixes immutable and append mid-session policy updates as new user/tool messages), keep large tool catalogs out of context via `tool_search` (`tool_search_tool_regex_20251119` or `_bm25_20251119`), and choose the right compaction mode:
   - `context-management-2025-06-27` (`clear_tool_uses_20250919`, `clear_thinking_20251015`) for surgical pruning.
   - `compact-2026-01-12` (threshold compaction) vs `compact-2026-09-04` (on-demand compaction). **Critical invariant:** threshold compaction (`compact-2026-01-12`) and context editing cannot be combined in the same request.
   - `memory_20250818` for persistent cross-session memory outside the active context window.

---

## 3. Python 3.12+ Implementation Pattern

Below is a clean `ClaudeSDKClient` pattern (`claude-agent-sdk`) demonstrating isolated multi-turn session querying with `await client.query(...)` and `async for msg in client.receive_response():`, plus a durable checkpoint wrapper that records the active model and step state.

```python
# PSEUDOCODE: Requires `pip install claude-agent-sdk` and valid ANTHROPIC_API_KEY
from dataclasses import dataclass, asdict
import json
from pathlib import Path
from claude_agent_sdk import ClaudeSDKClient, ClaudeAgentOptions


@dataclass
class SessionCheckpoint:
    session_id: str
    step_index: int
    model_id: str
    summary_state: dict


async def run_resumable_worker(prompt: str, checkpoint_path: Path) -> list[str]:
    """Run an isolated worker turn and persist a durable checkpoint."""
    options = ClaudeAgentOptions(
        model="claude-sonnet-5-5",
        max_turns=6,
    )
    collected: list[str] = []
    async with ClaudeSDKClient(options=options) as client:
        await client.query(prompt)
        async for msg in client.receive_response():
            collected.append(str(msg))

    ckpt = SessionCheckpoint(
        session_id="sess-101",
        step_index=1,
        model_id="claude-sonnet-5-5",
        summary_state={"messages_seen": len(collected)},
    )
    checkpoint_path.write_text(json.dumps(asdict(ckpt), indent=2), encoding="utf-8")
    return collected
```

---

## 4. Decision Rules & Common Production Failures

| Decision Dimension | Choose Option A | Choose Option B |
|---|---|---|
| **Control Flow** | **Deterministic Workflow** when steps are known, p95 latency is tight, and cost variance must stay low. | **Autonomous Agent** when tool paths depend dynamically on intermediate discoveries. |
| **Compaction** | **`compact-2026-09-04` (on-demand)** when your harness triggers compaction at explicit phase boundaries. | **`compact-2026-01-12` (threshold)** for automatic background compaction—never combine with `context-management-2025-06-27`. |
| **Tool Catalogs (>30 tools)** | **`tool_search` (regex/BM25)** + deferred loading to keep unused schemas out of the prompt cache prefix. | **Static tool list** only for small, stable toolsets (<15 tools) that fit cleanly in the cached prefix. |

### High-Yield Exam Traps
- **Mid-conversation system prompt edits:** Mutating the system prompt mid-session invalidates the entire prompt cache (`Tools -> System -> Messages`). Append state deltas as new messages instead.
- **Unbounded shared context:** Passing a supervisor's entire tool-call history into every worker causes quadratic token growth and cross-task confusion. Summarize and isolate.
- **Legacy `budget_tokens` on Claude 4.7+/5.x:** Passing `budget_tokens` returns HTTP `400`. Always use `thinking={"type": "adaptive"}` with `output_config={"effort": "medium"}` (or `"low"` / `"high"` / `"max"`).

---

## 5. Readiness Checklist

- [ ] Can design a supervisor/worker topology with explicit context-isolation boundaries and `HITL` gates.
- [ ] Know when to step down from an autonomous agent to a deterministic workflow using cost/reliability data.
- [ ] Can select between `compact-2026-01-12`, `compact-2026-09-04`, `context-management-2025-06-27`, and `memory_20250818` without violating API mutual-exclusion rules.
- [ ] Can explain how to apply mid-conversation instruction updates without busting the prompt cache.
