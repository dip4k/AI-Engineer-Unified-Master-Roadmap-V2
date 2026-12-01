# D1 — Advanced Agent Architecture and Orchestration (`17%`)

- **Exam Weight:** `17%` (~10 scored items of 60 scored items)
- **Verified Named Skills (`v1.0`):** `Multi-Agent Orchestration` · `Durable Execution and State Management` · `Architecture Selection at Scale` · `Context and Memory Architecture`
- **Canonical Core Modules:** [M03 Context Engineering](../../../../03-CONTEXT-ENGINEERING/README.md) · [M05 Tools & MCP](../../../../05-TOOLS-API-AND-MCP/README.md) · [M06 Agents & Orchestration](../../../../06-AGENTS-AND-ORCHESTRATION/README.md) · [M10 Cost & Scale](../../../../10-COST-LATENCY-AND-SCALE/README.md) · [M11 Advanced Agents & Durability](../../../../11-ADVANCED-AGENTS-AND-DURABILITY/README.md)

---

## 1. Exam Scope & Objective Coverage Map

Domain 1 tests whether you can design **isolated, resumable, cache-safe multi-agent architectures** and know when to simplify an autonomous agent back into a deterministic workflow. At Foundations level, a single prompt-tool loop handles most tasks. In production at scale, long-running agents crash mid-flight, accumulate hundreds of thousands of tokens in conversation history, blow past latency budgets when serializing tool calls, and fail silently when subagents overwrite shared state.

| Verified Named Skill (`CCDV-P v1.0`) | Guide Section | Scenarios | Diagnostics | Questions |
|---|---|---|---|---|
| **1. Multi-Agent Orchestration** | [§4.1 Multi-Agent Orchestration](#41-multi-agent-orchestration) | [Scenario Bank](../Scenario-Bank/Scenarios.md) | [Artifact Diagnostics](../Artifact-Diagnostics/Diagnostics.md) | [Question Bank](../Question-Bank/Questions.md) |
| **2. Durable Execution and State Management** | [§4.2 Durable Execution and State Management](#42-durable-execution-and-state-management) | [Scenario Bank](../Scenario-Bank/Scenarios.md) | [Artifact Diagnostics](../Artifact-Diagnostics/Diagnostics.md) | [Question Bank](../Question-Bank/Questions.md) |
| **3. Architecture Selection at Scale** | [§4.3 Architecture Selection at Scale](#43-architecture-selection-at-scale) | [Scenario Bank](../Scenario-Bank/Scenarios.md) | [Artifact Diagnostics](../Artifact-Diagnostics/Diagnostics.md) | [Question Bank](../Question-Bank/Questions.md) |
| **4. Context and Memory Architecture** | [§4.4 Context and Memory Architecture](#44-context-and-memory-architecture) | [Scenario Bank](../Scenario-Bank/Scenarios.md) | [Artifact Diagnostics](../Artifact-Diagnostics/Diagnostics.md) | [Question Bank](../Question-Bank/Questions.md) |

---

## 2. Prerequisites

Before tackling Domain 1 at the Professional level, make sure you are comfortable with:

- **Single-Agent Tool Loops:** How Claude's Messages Application Programming Interface (`API`) alternates between `tool_use` and `tool_result` blocks until `stop_reason == "end_turn"`.
- **Prompt Caching Basics:** Why the Anthropic prompt cache hashes prefixes strictly in `Tools -> System -> Messages` order, and how cache breakpoints work ([M03 Context Engineering](../../../../03-CONTEXT-ENGINEERING/README.md)).
- **Asynchronous Python (`asyncio`):** Basic familiarity with `async def`, `await`, and `asyncio.gather` for concurrent I/O and subagent dispatch.
- **Software Development Kit (`SDK`) Fundamentals:** Comfort reading Python `anthropic>=2.14.0` and `claude-agent-sdk` (`ClaudeSDKClient`, `ClaudeAgentOptions`) patterns ([M06 Agents & Orchestration](../../../../06-AGENTS-AND-ORCHESTRATION/README.md)).

---

## 3. Core Mental Model

Think of a production multi-agent system like an **operating system kernel managing worker processes**. The supervisor agent acts as the kernel scheduler and policy enforcer; each worker subagent runs in its own isolated context window (its own virtual address space) so one worker's noisy tool outputs never pollute another worker's reasoning. Workers communicate with the supervisor through **typed contracts** (structured schemas and explicit citations) rather than raw transcript dumps, and the harness writes a **durable checkpoint** to persistent storage before and after every irreversible side effect.

```mermaid
---
config:
  fontFamily: "Arial, sans-serif"
  flowchart:
    htmlLabels: false
    padding: 16
---
flowchart TD
    U["User Request"] --> S["Supervisor Agent\n(Router + Policy)"]
    S -->|"Isolated Sub-task A"| W1["Worker 1\n(Read-Only Research)"]
    S -->|"Isolated Sub-task B"| W2["Worker 2\n(Code / Tool Exec)"]
    W1 -->|"Typed Result +\nCitations"| S
    W2 -->|"Typed Result + Diff"| S
    S -->|"Checkpointed State"| DB["Durable Store\n(WAL / PG / Temporal)"]
    S -->|"Irreversible Action"| H["HITL Approval Gate"]
```

Why does this mental model prevent most production failures? Because it forces three non-negotiable boundaries:

1. **Isolation over shared memory:** Subagents start with an empty message history (`[]`). Anything they need must be passed explicitly in their task specification.
2. **Durability over in-memory loops:** Long-running executions assume the process *will* be killed or upgraded mid-run, so state is persisted at every step boundary.
3. **Determinism where possible:** Open-ended reasoning is reserved for genuine ambiguity; repeatable paths and safety gates live in deterministic code and SDK hooks.

---

## 4. Concepts & Technical Deep Dives

### 4.1 Multi-Agent Orchestration

**What it is & why it exists:** Multi-agent orchestration coordinates multiple specialized Claude invocations to solve tasks that exceed a single context window, require parallel execution, or demand strict privilege separation (for example, separating a read-only research worker from a write-capable code-execution worker).

**Mechanism & verified Anthropic behavior:**
- **Hub-and-Spoke Supervisor/Worker Hierarchy:** A central coordinator decomposes the user request into discrete subtasks, dispatches workers, and synthesizes their outputs. Avoid peer-to-peer mesh chatter where workers message each other freely; mesh topologies create exponential token growth, circular delegation loops, and untraceable state.
- **Parallel Subagent Dispatch:** When subtasks are independent (such as reviewing five unrelated pull request modules or querying three separate data sources), the coordinator issues multiple `Agent` tool calls in a single turn. In the Python `claude-agent-sdk`, ensure `"Agent"` is included in `allowed_tools` (snake_case in Python `ClaudeAgentOptions`) so the coordinator is permitted to spawn subagents.
- **Context-Isolation Boundaries:** Subagents start with an **empty memory (`[]`)** and do *not* inherit the parent coordinator's conversation history or prior tool results. You must pass the task specification, explicit facts (such as record IDs, dates, and constraints), and the expected output schema in the delegation prompt.
- **Two-Pass Analysis for Large Workloads:** When reviewing 15+ files or large document sets, stuffing everything into a single turn causes attention degradation ("lost in the middle"). Run **Pass 1** with parallel workers producing compact, per-file finding cards, then run **Pass 2** in the coordinator to synthesize cross-file dependencies and conflicts.
- **Human-in-the-Loop (`HITL`) Approval Flows:** Any irreversible external action (such as sending customer emails, executing database mutations, or deploying infrastructure) must pause at an explicit approval gate before execution, presenting the exact proposed action and arguments to a human operator.

**When to use vs. when NOT to use:**
- **Use multi-agent orchestration** when subtasks are genuinely independent (parallel speedup), when context exceeds a comfortable single-turn attention budget, or when least-privilege tool isolation is required.
- **Do NOT use multi-agent orchestration** for sequential, tightly coupled steps where each step needs the full nuance of the previous step, or when a single agent with `tool_search` and clean context editing finishes within latency and quality targets.

**Trade-offs & failure diagnosis:** Adding subagents trades higher coordination overhead and extra input tokens (repeating system instructions per worker) for parallelism and cleaner attention. A classic diagnostic clue: if every worker's individual output is accurate, yet the final synthesized report omits a required topic, the bug is in the **coordinator's task decomposition or synthesis prompt**, not in the workers.

---

### 4.2 Durable Execution and State Management

**What it is & why it exists:** Long-running agents frequently span minutes or hours, wait on human approvals, or run across container restarts and model releases. Durable execution guarantees that an interrupted workflow can resume cleanly from the last completed step without re-billing earlier steps or duplicating side effects.

**Mechanism & verified Anthropic behavior:**
- **Deterministic Step Checkpointing:** Persist state after each completed step using a Write-Ahead Log (`WAL`), `LangGraph` `PostgresSaver`, or `Temporal` workflow history. Store both the logical step index and an idempotency key for every side-effecting tool call so a restarted worker never charges a credit card or opens a duplicate ticket twice.
- **Version Pinning in Checkpoints:** Always store `model_version` and `prompt_version` inside each checkpoint record. If a platform upgrade deploys a new model snapshot while a workflow is paused, resuming with the old reasoning trace on a new model can break assumptions or API validation.
- **Preserving `ThinkingBlock` Signatures Verbatim:** On Claude models with extended or adaptive thinking, assistant turns may contain `ThinkingBlock` objects with cryptographic `signature` fields. When replaying or resuming multi-turn message histories, you must preserve `ThinkingBlock` blocks and their signatures **verbatim**—modifying or stripping them triggers **HTTP `400 Bad Request`**.
- **Handling `stop_reason == "pause_turn"`:** Long-running server-side tool loops (such as extended web or code operations) can return `stop_reason == "pause_turn"`. Your harness must handle this by echoing the assistant turn back unchanged in the next request so the model can continue seamlessly.
- **Safe Session Resumption vs. Branching:** Never silently `--resume` a coding or repository session after a major `git rebase` or external file rewrite, because the agent's mental model of line numbers and file contents is now stale. Instead, extract a structured summary of completed work into a fresh session (explicitly naming changed files) or branch cleanly using `fork_session=True` (`--fork-session` in the Command Line Interface (`CLI`)).

**When to use vs. when NOT to use:**
- **Use durable checkpointing** for any multi-step workflow exceeding a few seconds, any flow with `HITL` pauses, or any workflow that triggers external mutations.
- **Do NOT add heavy distributed workflow engines (like `Temporal`)** for stateless, single-turn request-response endpoints where a simple client retry suffices.

---

### 4.3 Architecture Selection at Scale

**What it is & why it exists:** Teams often over-build autonomous agents for problems that are actually deterministic pipelines, or conversely, try to maintain brittle regex/branching scripts for open-ended research tasks. Architecture selection at scale means using production cost, latency, and reliability telemetry to choose—and continuously evolve—between workflows and agents, and enforcing runtime invariants with deterministic hooks.

**Mechanism & verified Anthropic behavior:**
- **Workflows vs. Autonomous Agents:**
  - A **deterministic workflow** is a fixed directed graph of code and Large Language Model (`LLM`) calls (for example: extract fields -> validate schema -> classify -> route). It delivers predictable p95 latency, tight cost variance, and straightforward auditability.
  - An **autonomous agent** lets the model choose which tools to call and how many iterations to take. It is justified only when the branching depth or tool sequence cannot be enumerated statically.
  - **Evolution in both directions:** Start with a workflow; promote to an agent only where telemetry proves static branching fails. Conversely, if production logs show that 90%+ of an autonomous agent's runs follow the exact same 4-step tool sequence, **compile that dominant path back into a deterministic workflow** and route only genuine edge cases to the bounded agent.
- **Deterministic Runtime Enforcement via SDK Hooks:** Never rely solely on system prompt instructions ("please do not edit `.env`") for safety or formatting invariants. Use `claude-agent-sdk` hooks:
  - Hook **matchers match tool names only** (for example, `"Bash"` or `"Write"`). To inspect file paths or arguments, your hook callback inspects `tool_input` at runtime.
  - Multiple matching hooks execute in **parallel**, and their decisions resolve with strict priority: **`deny` > `defer` > `ask` > `allow`**.
  - `PreToolUse` hook timeouts **fail closed** (blocking the tool call rather than letting it slip through).
  - `PostToolUse` hooks can return `additionalContext` or `updatedToolOutput` to normalize, redact, or trim oversized tool outputs before they enter the model's context window.

**Trade-offs:** Deterministic workflows and strict `PreToolUse` hooks sacrifice a small amount of flexibility in exchange for bounded tail latency, lower token spend, and guaranteed policy compliance.

---

### 4.4 Context and Memory Architecture

**What it is & why it exists:** As agent conversations grow, raw transcripts cause **context rot** (model attention degrades as irrelevant tool outputs accumulate) and linear-to-quadratic input-token cost growth. Context and memory architecture keeps the active context window small, accurate, and prompt-cache friendly.

**Mechanism & verified Anthropic behavior:**
- **Cache-Safe Instruction Changes Mid-Conversation:** Anthropic's prompt cache hashes prefixes strictly in **`Tools -> System -> Messages`** order, and caches are invalidated if you alter `effort`, `citations`, or `tool_choice` settings mid-session. Therefore, never mutate the `system` prompt mid-conversation to inject new user preferences or dynamic state—doing so busts the entire cache prefix. Instead, keep `Tools` and `System` immutable and append policy updates or state deltas as new **user or tool messages** at the tail of `Messages`.
- **Pinning Exact Case Facts:** Rolling summarization can subtly corrupt exact identifiers (rounding `$149.99` to `~$150` or dropping an account UUID). Pin critical **Case Facts** (IDs, exact dollar amounts, policy deadlines) in a dedicated structured block outside the rolling summary so compaction never alters them.
- **Keeping Large Tool Catalogs Out of Context (`tool_search`):** Loading 50+ tool JSON schemas into every turn wastes thousands of tokens and degrades tool-selection accuracy. Use `tool_search` (`tool_search_tool_regex_20251119` or `tool_search_tool_bm25_20251119`) with deferred tool loading so Claude discovers and loads only the specific tool schemas needed for the current step.
- **Choosing the Right Context Control Mechanism:**
  - `context-management-2025-06-27` (`clear_tool_uses_20250919`, `clear_thinking_20251015`): Surgical, deterministic pruning of old tool results or thinking blocks while keeping recent turns intact.
  - `compact-2026-01-12` (threshold compaction): Automatically summarizes older conversation turns once token usage crosses a configured threshold.
  - `compact-2026-09-04` (on-demand compaction): Lets your harness trigger compaction explicitly at logical phase boundaries (such as after finishing research and before drafting).
  - **Critical Mutual-Exclusion Invariant:** Threshold compaction (`compact-2026-01-12`) and context editing (`context-management-2025-06-27`) **cannot be combined in the same API request**—doing so returns **HTTP `400`**. Choose one strategy, or trigger on-demand compaction (`compact-2026-09-04`) at phase boundaries.
  - **Persistent Cross-Session Memory (`memory_20250818`):** Stores durable facts, user preferences, and learned procedures outside the active context window across separate sessions, retrieved just-in-time rather than stuffed into every system prompt.

---

## 5. Progressive Worked Examples (Python 3.12+)

### Example 1 (Minimal): Isolated Subagent Dispatch with `allowed_tools`

This minimal example shows how a coordinator in `claude-agent-sdk` enables subagent dispatch using Python snake_case `allowed_tools` and delegates a self-contained task to an isolated worker.

```python
import asyncio
from claude_agent_sdk import ClaudeAgentOptions, ClaudeSDKClient


async def run_isolated_worker(task_spec: str) -> list[str]:
    """Run a single isolated worker turn using snake_case allowed_tools."""
    options = ClaudeAgentOptions(
        model="claude-sonnet-5-5",
        # Python SDK uses snake_case `allowed_tools` (not TypeScript camelCase).
        allowed_tools=["Agent", "Read", "Grep"],
        max_turns=4,
    )
    outputs: list[str] = []
    async with ClaudeSDKClient(options=options) as client:
        await client.query(
            "You are a read-only code reviewer. Inspect auth.py for hardcoded secrets "
            f"and return JSON with keys file, line, severity.\nTask: {task_spec}"
        )
        async for msg in client.receive_response():
            outputs.append(str(msg))
    return outputs


if __name__ == "__main__":
    # Run in an async event loop: asyncio.run(run_isolated_worker("Audit auth.py"))
    print("Isolated worker configured with allowed_tools=['Agent', 'Read', 'Grep'].")
```

**Why this works & edge cases:** Using Python snake_case `allowed_tools` (not TypeScript camelCase) ensures the SDK serializes tool permissions correctly. Because subagents start with an empty `[]` history, passing `"Audit auth.py"` with explicit output keys guarantees the worker has everything it needs without inheriting noisy parent turns. Edge case: if `max_turns` is too small for a multi-file search, the worker stops before returning JSON—always validate the final schema in the coordinator.

### Example 2 (Production): Resumable Checkpoint Harness with Case-Fact Pinning & Subagent Isolation

This production-oriented Python 3.12+ harness (runnable with stdlib alone) demonstrates:
1. Durable step-by-step checkpointing to disk with `model_version` and `prompt_version` pinning.
2. Context isolation between parallel workers (each worker receives only its typed `WorkerTask`, never the supervisor's full transcript).
3. Exact **Case Facts** pinned separately from rolling summaries so compaction never rounds identifiers or amounts.

```python
from __future__ import annotations

import asyncio
from dataclasses import asdict, dataclass, field
import json
from pathlib import Path
from typing import Callable, Awaitable


@dataclass(frozen=True)
class CaseFacts:
    """Exact facts pinned outside rolling compaction summaries."""

    ticket_id: str
    account_id: str
    exact_refund_usd: str  # Kept as exact string, never rounded to ~$150


@dataclass(frozen=True)
class WorkerTask:
    """Isolated contract passed to a subagent (starts with empty history [])."""

    worker_name: str
    objective: str
    case_facts: CaseFacts


@dataclass
class DurableCheckpoint:
    """Persisted state enabling crash-safe resumption across restarts."""

    session_id: str
    model_version: str
    prompt_version: str
    completed_steps: dict[str, dict] = field(default_factory=dict)
    rolling_summary: str = ""

    def save(self, path: Path) -> None:
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(asdict(self), indent=2), encoding="utf-8")
        tmp.replace(path)  # Atomic rename prevents half-written checkpoints on crash

    @classmethod
    def load_or_create(
        cls, path: Path, session_id: str, model_version: str, prompt_version: str
    ) -> DurableCheckpoint:
        if not path.exists():
            return cls(
                session_id=session_id,
                model_version=model_version,
                prompt_version=prompt_version,
            )
        data = json.loads(path.read_text(encoding="utf-8"))
        # Guard against silently resuming an incompatible model/prompt checkpoint
        if data["model_version"] != model_version or data["prompt_version"] != prompt_version:
            raise RuntimeError(
                f"Checkpoint version mismatch: stored=({data['model_version']}, {data['prompt_version']}), "
                f"active=({model_version}, {prompt_version}). Fork or migrate state explicitly."
            )
        return cls(**data)


async def run_resumable_orchestration(
    tasks: list[WorkerTask],
    checkpoint_path: Path,
    worker_fn: Callable[[WorkerTask], Awaitable[dict]],
    *,
    session_id: str = "sess-prod-42",
    model_version: str = "claude-sonnet-5-5",
    prompt_version: str = "v2.4",
) -> dict[str, dict]:
    """Execute independent workers in parallel, skipping steps already checkpointed."""
    ckpt = DurableCheckpoint.load_or_create(
        checkpoint_path, session_id, model_version, prompt_version
    )

    pending = [t for t in tasks if t.worker_name not in ckpt.completed_steps]
    if pending:
        # Parallel dispatch for independent subtasks; each receives only its WorkerTask
        results = await asyncio.gather(*(worker_fn(t) for t in pending), return_exceptions=True)
        for task, result in zip(pending, results, strict=True):
            if isinstance(result, Exception):
                # Save progress achieved by sibling workers before raising
                ckpt.save(checkpoint_path)
                raise RuntimeError(f"Worker {task.worker_name!r} failed: {result}") from result
            ckpt.completed_steps[task.worker_name] = result
            ckpt.save(checkpoint_path)

    return ckpt.completed_steps


# --- Runnable verification ---
async def _demo() -> None:
    import tempfile

    facts = CaseFacts(ticket_id="TKT-9081", account_id="ACCT-77", exact_refund_usd="149.99")
    tasks = [
        WorkerTask("policy_check", "Verify 30-day refund eligibility", facts),
        WorkerTask("ledger_check", "Verify original charge amount", facts),
    ]

    async def mock_worker(task: WorkerTask) -> dict:
        await asyncio.sleep(0.01)
        return {"worker": task.worker_name, "ticket": task.case_facts.ticket_id, "status": "ok"}

    with tempfile.TemporaryDirectory() as tmpdir:
        ckpt_file = Path(tmpdir) / "ckpt.json"
        out = await run_resumable_orchestration(tasks, ckpt_file, mock_worker)
        print("Completed steps:", sorted(out.keys()))


if __name__ == "__main__":
    asyncio.run(_demo())
```

**Why this works & edge cases:**
- **Atomic writes (`tmp.replace(path)`):** If the process crashes mid-write, the previous valid checkpoint remains intact rather than corrupting JSON.
- **Partial failure preservation:** If worker #2 fails while worker #1 succeeds, worker #1's result is saved before the exception propagates, so the next retry resumes from worker #2 without re-billing worker #1.
- **Version mismatch guard:** Refusing to silently resume across `model_version` or `prompt_version` boundaries prevents subtle reasoning-format mismatches (such as legacy `budget_tokens` vs. adaptive thinking on Claude `4.7+`/`5.x`).

---

## 6. Decision Frameworks & Constraint-Flip Scenarios

| Decision Dimension | Choose Option A | Choose Option B |
|---|---|---|
| **Control Flow** | **Deterministic Workflow** when steps are known, p95 latency is tight, and cost variance must stay low. | **Autonomous Agent** when tool paths depend dynamically on intermediate discoveries. |
| **Compaction** | **`compact-2026-09-04` (on-demand)** when your harness triggers compaction at explicit phase boundaries. | **`compact-2026-01-12` (threshold)** for automatic background compaction—never combine with `context-management-2025-06-27`. |
| **Tool Catalogs (`>30` tools)** | **`tool_search` (regex or BM25)** + deferred loading to keep unused schemas out of the prompt cache prefix. | **Static tool list** only for small, stable toolsets (`<15` tools) that fit cleanly in the cached prefix. |
| **Subagent Topology** | **Flat Hub-and-Spoke** supervisor/worker hierarchy with typed schemas. | **Single Agent** when steps are sequential and require full shared nuance. (Never use mesh chatter.) |

### Constraint-Flip Scenarios

1. **Flip 1 — Predictable Path Discovery:** *Initial design:* You built an open-ended autonomous agent for customer onboarding. *Constraint flip:* Production traces show 92% of runs execute the exact same 4-step sequence (`lookup_crm -> verify_kyc -> provision_seat -> send_welcome`), while latency and token costs vary 4x. **Decision:** Compile the 4-step common path into a **deterministic workflow** and route only genuine exceptions (the remaining 8%) to a bounded agent.
2. **Flip 2 — Mid-Run Timeout on Parallel Subagents:** *Initial design:* A supervisor dispatches 4 parallel workers via `asyncio.gather` and holds all state in memory. *Constraint flip:* Worker #3 times out at minute 18, killing the container and forcing all 4 workers to re-run from scratch. **Decision:** Persist **durable step checkpoints** (`WAL`, `PostgresSaver`, or `Temporal`) after each worker completes so retries resume from worker #3 without re-billing workers #1 and #2.
3. **Flip 3 — Mid-Session Policy Update Under Tight Cache SLO:** *Initial design:* Your harness prepends newly retrieved user preferences into the `system` prompt on turn 6. *Constraint flip:* Cache hit rate collapses from 88% to 12% and input costs triple. **Decision:** Freeze `Tools` and `System` as an immutable prefix, and inject mid-session preference deltas as a new **user or tool message** at the end of `Messages`.
4. **Flip 4 — Large Codebase Review Attention Collapse:** *Initial design:* A single agent turn loads 18 modified files (95K tokens) to produce a security review. *Constraint flip:* The model misses critical vulnerabilities in files 9–14. **Decision:** Switch to a **two-pass parallel fan-out**: Pass 1 dispatches isolated workers to produce compact per-file finding cards; Pass 2 synthesizes cross-file findings in the coordinator.

---

## 7. Failure Modes & Troubleshooting

| Symptom | Likely causes | Evidence to inspect | Correct diagnosis | Recommended fix | Exam trap |
|---|---|---|---|---|---|
| **HTTP `400` on session resume** | Stripped `ThinkingBlock` signatures, combined `compact-2026-01-12` + `context-management-2025-06-27`, or sent `budget_tokens` to Claude `4.7+`/`5.x` | Request payload JSON, `model_id`, beta headers, error message | API contract violation during replay or compaction setup | Preserve `ThinkingBlock` verbatim; never combine threshold compaction with context editing; use `thinking={"type": "adaptive"}` + `output_config={"effort": ...}` | Blaming model nondeterminism instead of inspecting the serialized request payload |
| **Synthesized report omits a topic** | Coordinator task decomposition missed the topic, or synthesis prompt dropped worker output | Individual worker outputs vs. coordinator input/output spans | Coordinator decomposition or aggregation bug (workers are healthy) | Fix the coordinator's task-decomposition prompt and enforce a schema checklist in synthesis | Re-tuning worker prompts when worker outputs already contain the missing facts |
| **Prompt cache hit rate drops to ~0% mid-session** | Mutating `system` prompt, toggling `effort`/`citations`/`tool_choice`, or inserting tools mid-conversation | `cache_creation_input_tokens` vs. `cache_read_input_tokens` per turn | Prefix hash invalidation in `Tools -> System -> Messages` | Keep `Tools`, `System`, and `effort`/`tool_choice` fixed; append updates as new user/tool messages | Assuming prompt caching only depends on the `Messages` array |
| **Worker subagent hallucinates missing context** | Subagent was assumed to inherit parent conversation history | Subagent's initial `messages` array in trace | Context-isolation boundary misunderstood (subagents start with `[]`) | Explicitly pass required IDs, Case Facts, and task spec in the delegation prompt | Passing the entire 40K-token parent transcript instead of minimal typed facts |
| **Compaction rounds exact numbers (`$149.99` -> `~$150`)** | Financial/ID fields stored only inside rolling narrative summary | Pre- vs. post-compaction message state | Lossy summarization of exact entities | Pin exact **Case Facts** in a structured, non-summarized block outside rolling compaction | Increasing compaction frequency instead of separating structured facts |

---

## 8. What Candidates Commonly Confuse

| Concept A | Concept B | Difference | How to identify in a scenario | Memory aid |
|---|---|---|---|---|
| **`compact-2026-01-12` (Threshold Compaction)** | **`context-management-2025-06-27` (Context Editing)** | Threshold compaction summarizes old turns automatically at a token limit; context editing surgically clears specific tool/thinking blocks. **Cannot be combined in one request.** | Scenario asks how to fix an HTTP `400` when both are enabled, or asks for surgical tool-result pruning. | **"Threshold compacts; Editing clears; Never mix them."** |
| **Workflow** | **Autonomous Agent** | Workflow has a fixed, code-defined control graph; Agent lets the model choose tool paths dynamically. | Scenario mentions 90%+ identical tool sequences or strict p95 latency/auditability. | **"Known path = Workflow; Unknown path = Agent."** |
| **Subagent Isolation** | **Shared Transcript Passing** | Isolated subagents start with `[]` and receive only typed inputs; shared transcripts copy the full parent history. | Scenario describes quadratic token bills or cross-domain confusion across workers. | **"Subagents get a clean desk (`[]`), not the boss's filing cabinet."** |
| **Hook `PreToolUse` Timeout** | **Hook `PostToolUse`** | `PreToolUse` runs before execution and **fails closed** on timeout (`deny > defer > ask > allow`); `PostToolUse` normalizes/redacts tool output after execution. | Scenario asks what happens if a security hook hangs, or how to trim noisy tool output. | **"Pre = Gatekeeper (fails closed); Post = Editor."** |

---

## 9. Active Recall, Flashcards & Teach-Back Prompts

*Answer every question from memory before checking the Answer Key below.*

1. **Active Recall — Cache Invalidation:** Your agent's `system` prompt is 4,000 tokens and cached. On turn 5, the user says "Always reply in French," and your harness appends that rule to the `system` prompt. What happens to the prompt cache on turn 5, and what is the correct fix?
2. **Active Recall — Hook Priority:** Three `PreToolUse` hooks match the `"Bash"` tool and run in parallel. Hook A returns `allow`, Hook B returns `ask`, and Hook C times out after 5 seconds. What is the final verdict?
3. **Active Recall — Compaction Incompatibility:** A team enables `compact-2026-01-12` and `clear_tool_uses_20250919` together and starts seeing HTTP `400` errors. Why, and what are their two valid fixes?
4. **Teach-Back Prompt:** Explain to a junior engineer—using the OS kernel/process analogy—why a subagent should never receive the supervisor's raw 40K-token history, and what happens if you forget to pass an explicit `ticket_id` to the subagent.
5. **Flashcard — `pause_turn`:** When Claude returns `stop_reason == "pause_turn"`, what must the harness do on the next API call?

### Active Recall Answer Key

1. **Cache Invalidation:** Mutating `system` invalidates the entire `Tools -> System -> Messages` cache prefix, forcing a full cache write (`cache_creation_input_tokens`) at `1.25x`–`2x` cost. **Fix:** Keep `System` immutable and append `"User preference: reply in French"` as a new user/tool message at the end of `Messages`.
2. **Hook Priority:** The tool call is **blocked (denied)**. Matching hooks run in parallel with priority `deny > defer > ask > allow`, and `PreToolUse` timeouts **fail closed**.
3. **Compaction Incompatibility:** Threshold compaction (`compact-2026-01-12`) and context editing (`context-management-2025-06-27`) are mutually exclusive in a single request. **Fixes:** (a) Use only one of them, or (b) switch to on-demand compaction (`compact-2026-09-04`) triggered explicitly at phase boundaries.
4. **Teach-Back:** Each subagent is like an OS worker process with its own isolated address space (`messages=[]`). Passing 40K tokens of unrelated parent chatter causes context rot and quadratic billing; conversely, because the worker starts with `[]`, omitting `ticket_id` leaves the worker blind—you must pass a minimal, typed task contract.
5. **`pause_turn`:** Echo the assistant turn back **unchanged** in the next request so the server-side loop can continue.

---

## 10. Mastery Checklist & Remediation

- [ ] Can design a flat hub-and-spoke supervisor/worker topology with `allowed_tools=["Agent", ...]` and strict context isolation (`[]`) → *If unsure, review [§4.1](#41-multi-agent-orchestration) and [§5 Example 1](#example-1-minimal-isolated-subagent-dispatch-with-allowed_tools).*
- [ ] Can implement durable step checkpointing with `model_version`/`prompt_version` guards, verbatim `ThinkingBlock` preservation, and `pause_turn` handling → *If unsure, review [§4.2](#42-durable-execution-and-state-management) and [§5 Example 2](#example-2-production-resumable-checkpoint-harness-with-case-fact-pinning--subagent-isolation).*
- [ ] Know when to compile a repetitive autonomous agent path back into a deterministic workflow and how `PreToolUse`/`PostToolUse` hook precedence works → *If unsure, review [§4.3](#43-architecture-selection-at-scale) and [§6](#6-decision-frameworks--constraint-flip-scenarios).*
- [ ] Can select between `compact-2026-01-12`, `compact-2026-09-04`, `context-management-2025-06-27`, `memory_20250818`, and `tool_search` while keeping `Tools -> System -> Messages` cache-safe → *If unsure, review [§4.4](#44-context-and-memory-architecture) and [§8](#8-what-candidates-commonly-confuse).*

---

## 11. Sources & Version Notes

*Verified against `RESEARCH/SOURCE-LEDGER.md` on `2026-12-01`.*

- **Official requirement (`CCDV-P v1.0`):** Domain 1 weight (`17%`) and four named skills verified in `Claude_Certified_Developer-Professional_Exam_Guide.pdf` (pp. 4–5).
- **Officially documented behavior:** Effective context engineering, subagent isolation, and workflow-vs-agent patterns — [Building Effective Agents](https://www.anthropic.com/engineering/building-effective-agents) and [Effective Context Engineering for AI Agents](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents).
- **Officially documented behavior:** Context editing (`context-management-2025-06-27`), compaction (`compact-2026-01-12`, `compact-2026-09-04`), and memory tool (`memory_20250818`) — [Context Editing Docs](https://platform.claude.com/docs/en/build-with-claude/context-editing).
- **Officially documented behavior:** Prompt caching prefix rules (`Tools -> System -> Messages`) and adaptive thinking (`4.7+`/`5.x` reject `budget_tokens`) — [Prompt Caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) and [Thinking / Effort](https://platform.claude.com/docs/en/build-with-claude/thinking).
- **Engineering best practice:** `claude-agent-sdk` (`0.2.x`) Python `allowed_tools` snake_case convention and atomic WAL/Postgres/Temporal checkpointing — [claude-agent-sdk-python](https://github.com/anthropics/claude-agent-sdk-python) and [Temporal Docs](https://docs.temporal.io/).
