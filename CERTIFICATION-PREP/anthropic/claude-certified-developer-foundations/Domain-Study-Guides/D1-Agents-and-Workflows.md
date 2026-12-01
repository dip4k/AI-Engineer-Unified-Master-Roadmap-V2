# 🤖 Domain 1: Agents and Workflows (`17%`)

🎯 **Blueprint Target:** ~10 of 60 scored items · 🔑 **Named Skills (`v1.1`):** `Architecture and Runtime Selection`, `Agent SDK Construction and Hooks`, `Agent Pattern Diagnosis` · 📚 **Core Modules:** [M06](../../../../06-AGENTS-AND-ORCHESTRATION/README.md), [M11](../../../../11-ADVANCED-AGENTS-AND-DURABILITY/README.md), [M12](../../../../12-CODING-AGENTS-AND-AI-SDLC/README.md)

---

## 1. Exam Scope & Objective Coverage Map

Domain 1 accounts for **17% of scored items** (~10 of 60 scored questions on `CCDV-F v1.1`). It tests whether you can pick the simplest control architecture that meets business and audit requirements, wire deterministic lifecycle hooks in the Claude Agent Software Development Kit (`claude-agent-sdk`), and diagnose misbehaving agent traces.

| `v1.1` Named Skill | Study Guide Section | Scenario Bank (`Scenarios.md`) | Artifact Diagnostics (`Diagnostics.md`) | Question Bank (`Questions.md`) |
|---|---|---|---|---|
| **1. Architecture and Runtime Selection** | [Section 3](#3-core-mental-model), [Section 4.1](#41-architecture-and-runtime-selection), [Section 6](#6-decision-frameworks--constraint-flip-scenarios) | [`S01`](../Scenario-Bank/Scenarios.md#s01--invoice-extraction-pipeline-d11-architecture--pattern-selection), [`S02`](../Scenario-Bank/Scenarios.md#s02--multi-cloud-sandboxed-research-agent-d11-runtime--cloud-parity) | — | `Q01`, `Q02` |
| **2. Agent SDK Construction and Hooks** | [Section 4.2](#42-agent-sdk-construction-and-hooks), [Section 5](#5-progressive-worked-examples-python-312) | [`S03`](../Scenario-Bank/Scenarios.md#s03--enforcing-mandatory-test-runs-before-git-push-d12-agent-sdk--hooks) | [`AD01`](../Artifact-Diagnostics/Diagnostics.md#ad01--agent-skips-mandatory-compliance-check-d12-d81) | `Q03`, `Q04` |
| **3. Agent Pattern Diagnosis** | [Section 4.3](#43-agent-pattern-diagnosis), [Section 7](#7-failure-modes--troubleshooting) | [`S04`](../Scenario-Bank/Scenarios.md#s04--runaway-research-loop--context-pollution-d13-agent-pattern-diagnosis) | [`AD02`](../Artifact-Diagnostics/Diagnostics.md#ad02--agent-loops-forever-on-missing-parameter-d13-d61) | `Q05` |

---

## 2. Prerequisites

Before studying Domain 1 in depth, make sure you are comfortable with:

- **Python `async`/`await` and async context managers (`async with`):** `claude-agent-sdk` uses asynchronous generators (`query()`) and async context managers (`ClaudeSDKClient`).
- **Basic Messages API tool-use turn structure:** How Claude emits a `tool_use` content block with an `id`, pauses with `stop_reason="tool_use"`, and resumes when your code supplies a matching `tool_result` block in the next `user` turn.
- **Cloud deployment basics:** Knowing the difference between calling Anthropic's first-party Application Programming Interface (`API`) directly versus deploying Claude through **Amazon Bedrock**, **Google Vertex AI**, or **Microsoft Foundry** inside a private enterprise network.

---

## 3. Core Mental Model

Before writing a single line of agent code, ask one question: **who should control the next step—your Python code or the model?**

In a **workflow**, your application code defines the exact sequence of steps in advance, and Claude is called at specific nodes to classify, extract, or summarize. Because the execution path is fixed at design time, you get predictable latency, bounded token cost, and a clean audit trail. In an **autonomous agent**, you hand the steering wheel to Claude: the model inspects tool outputs, decides which tool to call next, and decides when the job is finished inside a bounded loop. That flexibility is essential for open-ended investigation, but it introduces token variance and requires deterministic guardrails outside the prompt.

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    REQ["New Task Requirement"] --> Q1{"Are steps known & fixed\nat design time?"}
    Q1 -->|Yes| WF["Canonical Workflow\n(Code-Driven Control)"]
    Q1 -->|No| Q2{"Are side effects reversible\nor approval-guarded?"}
    Q2 -->|Yes| AGT["Use Bounded Agent Loop"]
    Q2 -->|No| HITL["Insert HITL Gate\nBefore Side Effect"]
    AGT --> ENV{"Self-hosted infra or\nzero-ops sandbox?"}
    ENV -->|"Custom VPC or\nBedrock/Vertex/Foundry"| SELF["Self-Hosted Harness\n(claude-agent-sdk)"]
    ENV -->|"First-party Anthropic\nmanaged sandbox"| CMA["Claude Managed Agents\n(2026-04-01)"]
```

Notice the second fork in the diagram: **even when an autonomous agent is justified, you still have to choose where its loop runs.** If you need custom Virtual Private Cloud (`VPC`) networking, local filesystem access, or cloud-hosted inference on Bedrock, Vertex AI, or Microsoft Foundry, you run a self-hosted harness with `claude-agent-sdk`. If you are on the first-party Anthropic API and want zero-ops container sandboxing and session state, Claude Managed Agents (`managed-agents-2026-04-01`) handles that infrastructure for you.

---

## 4. Concepts & Technical Deep Dives

### 4.1 Architecture and Runtime Selection

#### What It Is and Why It Exists
Engineering teams often reach for a Reasoning and Acting (`ReAct`) autonomous agent when a deterministic workflow would be cheaper, faster, and far easier to audit. Anthropic's architectural guidance draws a sharp line between **workflows** (systems where LLMs and tools are orchestrated through predefined code paths) and **agents** (systems where LLMs dynamically direct their own processes and tool usage).

#### The Five Canonical Workflow Patterns vs. Autonomous Agent Loop

| Pattern | Control Flow | Best Fit & Audit / Error Profile | When NOT to Use |
|---|---|---|---|
| **Prompt Chaining** | Fixed sequential steps (`Step A -> Gate -> Step B`). | Predictable multi-stage pipelines (extract -> validate -> summarize) with strict auditability and programmatic checks between steps. | Do not use when the number or order of steps depends on runtime discoveries. |
| **Routing** | Classifier directs input to specialized prompts or models. | High-volume triage (billing vs. technical support, Haiku for simple queries vs. Sonnet for complex ones) with tight cost control. | Do not use when every request requires the same deep multi-step synthesis. |
| **Parallelization** | Fan-out independent subtasks concurrently, then aggregate (sectioning or voting). | Independent document chunks, multi-perspective code reviews, or consensus voting where latency matters. | Do not use when Step B depends directly on the output of Step A. |
| **Orchestrator-Workers** | Central planner dynamically breaks down work and delegates to worker calls. | Tasks where subtask count is unknown ahead of time (e.g., editing an unknown set of files across a repository). | Do not use when subtasks are fixed upfront (use Parallelization or Prompt Chaining instead). |
| **Evaluator-Optimizer** | Generator produces a draft; evaluator critiques against criteria in a retry loop. | Iterative refinement with clear grading rubrics (e.g., translation polish, SQL syntax repair) up to a hard iteration cap. | Do not use when there is no objective evaluation rubric or when single-pass accuracy is already high. |
| **Autonomous Agent Loop** | Model inspects environment/tool outputs and chooses next tool until `end_turn` or `max_turns`. | Open-ended investigation (incident debugging, multi-hop research) where you accept higher token variance and enforce strict tool/step bounds. | Do not use for deterministic pipelines (e.g., invoice PDF -> tax validation -> Enterprise Resource Planning (`ERP`) write). |

#### Self-Hosted (`claude-agent-sdk`) vs. Claude Managed Agents

- **Self-Hosted Harness (`claude-agent-sdk`):** You run the Python harness on your own compute. Choose this when you require custom `VPC` networking, custom durable execution state, local filesystem or database access, or deployment on **Amazon Bedrock**, **Google Vertex AI**, or **Microsoft Foundry**.
- **Claude Managed Agents (`managed-agents-2026-04-01`):** Anthropic's first-party hosted runtime providing managed container sandboxing, session state, and built-in execution infrastructure out of the box.
  - 🚨 **Verified Anthropic constraint:** Managed Agents is a first-party Anthropic API capability and is **unavailable** on Amazon Bedrock, Google Vertex AI, and Microsoft Foundry. Choosing Managed Agents in a Bedrock/Vertex/Foundry scenario is an automatic wrong answer on the exam.

---

### 4.2 Agent SDK Construction and Hooks

#### What It Is and Why It Exists
In the Python `claude-agent-sdk` (`0.2.x`), you choose between two primary entry points based on session lifetime:

- **`query()`:** A stateless, single-turn async generator for one-shot tasks that do not require interactive follow-ups or persistent client state.
- **`ClaudeSDKClient`:** A stateful async context manager (`async with ClaudeSDKClient(options=options) as client:`) for multi-turn sessions, custom in-process tools, and lifecycle **hooks**.

You configure the client using `ClaudeAgentOptions`, which controls `model`, `max_turns`, `allowed_tools` (explicit allowlist—include `"Agent"` so a coordinator can spawn subagents), `disallowed_tools` (explicit denylist), `permission_mode`, and `hooks`.

#### Why Hooks Beat Prompt Instructions
Think of a system prompt as a polite sign on a warehouse door asking workers to wear hard hats, whereas a hook is a locked turnstile that physically refuses to open unless a hard hat is detected. Never rely on system-prompt wording alone (such as `"CRITICAL: Never run DROP TABLE"`) to block destructive actions or enforce compliance checks. Prompts are probabilistic and degrade under indirect prompt injection or long-context drift. Hooks execute deterministic Python code at lifecycle boundaries (`PreToolUse`, `PostToolUse`, `Stop`), guaranteeing that policy checks run every single time.

#### Exact Hook & History Invariants (Verified Anthropic Behavior)

1. **Hook Matching & Fail-Closed Priority:**
   - Hook event names are case-sensitive (`PreToolUse`, `PostToolUse`, `Stop`).
   - `HookMatcher(matcher=..., hooks=[...])` matches **tool names only** (for example `"run_sql"` or `"Bash|Edit"`), *not* file paths or arguments. To inspect file paths or SQL strings, read `input_data.get("tool_input", {})` inside your hook callback.
   - When multiple hooks match a tool call, they run in parallel and their decisions resolve with strict priority: **`deny` > `defer` > `ask` > `allow`**.
   - Register matchers with `on_failure="block"` for safety-critical hooks so that a hook exception or timeout **fails closed** (blocks tool execution rather than silently allowing it).
   - **Stage-1 precedence:** `PreToolUse` hooks run *before* `permission_mode`. Even if `permission_mode="bypassPermissions"` is set, a `PreToolUse` hook returning `"deny"` still blocks the tool call.

2. **Exact Hook Callback Signature & Return Schema:**
   Every hook callback in `claude-agent-sdk` receives `(input_data, tool_use_id, context)` and returns a `HookJSONOutput` dictionary:
   - **`PreToolUse`:** Returns `{}` for no-opinion/proceed, or returns `hookSpecificOutput` with `hookEventName: "PreToolUse"`, `permissionDecision` (`"allow"`, `"deny"`, `"ask"`, or `"defer"`), `permissionDecisionReason` (shown to Claude when denied so it can recover), and optional `updatedInput` (to sanitize or rewrite tool arguments before execution). **Do not** return top-level `{"decision": "block"}` from `PreToolUse`—that belongs to `Stop`, not `PreToolUse`.
   - **`PostToolUse`:** Runs *after* the tool executes (so it cannot undo a side effect). Returns `hookSpecificOutput` with `hookEventName: "PostToolUse"` and `additionalContext` or `updatedToolOutput` to redact secrets or trim bloated 40-field payloads before they pollute the model's context window.
   - **`Stop`:** Runs when the agent attempts to finish. Returns `{}` to allow stopping, or `{"decision": "block", "reason": "..."}` to force the agent to continue until required verification steps (such as running tests or logging a compliance audit) are complete.

3. **Thinking-Block & `pause_turn` History Rules:**
   - When extended thinking is enabled, preserve `ThinkingBlock` elements (`type: "thinking"`, `signature`) **verbatim** when appending the assistant turn back to `messages`. Stripping or modifying signatures triggers an immediate **Hypertext Transfer Protocol (`HTTP`) `400`** error.
   - If the API returns `stop_reason == "pause_turn"`, send the assistant turn back unchanged so the server-side tool loop can continue.

4. **Flat Subagent Isolation & Parallel Spawning:**
   - Subagents start with an **empty memory (`[]`)** and do *not* inherit the coordinator's chat history. Always pass required context explicitly in the subagent task prompt.
   - Keep topology flat (hub-and-spoke via the coordinator, never mesh subagent-to-subagent chatter) and emit multiple `Agent` tool calls in **one coordinator turn** when subtasks are independent.
   - 🔍 **Diagnostic rule:** If a final report misses an entire topic while every individual subagent's own output is accurate, the bug is in the **coordinator's decomposition or synthesis**, not the subagents.

5. **Two-Pass Review & Session Lifecycle:**
   - For large multi-file reviews (15+ files), use **two passes** (Pass 1: per-file finding cards -> Pass 2: cross-file integration) rather than stuffing every file into one prompt.
   - Use `fork_session=True` (`--fork-session`) to compare two candidate designs from a clean baseline.
   - After a `git rebase` or major file rewrite, never resume silently—either name changed files explicitly or start a **fresh session with a short structured summary**.

---

### 4.3 Agent Pattern Diagnosis

When an agent misbehaves in production, resist the urge to tweak `temperature` or append `"Please be careful"` to the system prompt. Instead, read the execution trace and map the observed symptom to the missing architectural pattern:

1. **Turns 1–3 (Trace Example):** The agent calls `search_docs("timeout policy")` and `read_file("logs/app.log")` (45,000 tokens). Both raw payloads stay in the main conversation history.
2. **Turns 4–9 (Trace Example):** The context window is now flooded with raw log lines. The agent forgets the user's original constraint (`"only check us-east-1"`) and repeatedly calls `read_file("logs/missing.log")`, receiving `"FileNotFoundError"` six times in a row until `max_turns` terminates the run.

| Observed Trace Symptom | Root Pattern Failure | Production Fix |
|---|---|---|
| Agent repeats the same failing tool call until token/turn exhaustion | **Loop Termination & Actionable Errors** | Enforce `max_turns`, return structured recovery hints (e.g., `"File not found; list directory first"`), and trip a circuit breaker on repeated identical calls. |
| Main orchestrator forgets initial goal after reading 5 large files | **Subagent Isolation** | Delegate noisy file/log exploration to a subagent with its own isolated context window and return only a concise structured summary to the orchestrator. |
| Agent forgets user preferences or prior incident facts across separate sessions | **Persistent Memory** (`memory_20250818` or external database) | Store durable facts outside the ephemeral message array and retrieve only relevant entries at session start. |
| Reasoning quality degrades mid-session as old tool payloads accumulate | **Context-Window Management** | Prune stale tool results (`clear_tool_uses_20250919`) or trigger server/client compaction (`compact-2026-01-12` / `compact-2026-09-04`). |

---

## 5. Progressive Worked Examples (Python 3.12+)

Now that you have seen how workflows, hooks, and subagent isolation work conceptually, let us walk through two runnable Python examples—starting with a minimal one-shot script and scaling up to a guarded production client.

### Example 1: Minimal Hello World (`query()` Single-Turn Agent)

Use `query()` when you need a quick, stateless one-shot agent run without multi-turn follow-ups or persistent hooks.

```python
import asyncio
from claude_agent_sdk import ClaudeAgentOptions, query


async def main() -> None:
    options = ClaudeAgentOptions(
        model="claude-sonnet-5-5",
        max_turns=3,
        allowed_tools=["Read", "Glob"],
    )
    async for message in query(
        prompt="List the Python files in src/ and summarize the entry point.",
        options=options,
    ):
        print(message)


if __name__ == "__main__":
    asyncio.run(main())
```

✅ **Why this works:** `query()` manages a single-turn async stream with an explicit read-only `allowed_tools` allowlist (`Read`, `Glob`) and a tight `max_turns=3` ceiling.
⚠️ **Edge case:** If you later need interactive follow-ups, custom in-process Python tools, or `PreToolUse`/`Stop` hooks, `query()` is the wrong primitive—upgrade to `ClaudeSDKClient`.

### Example 2: Production `ClaudeSDKClient` With Consistent `PreToolUse`, `PostToolUse`, and `Stop` Hooks

This example demonstrates the exact `claude-agent-sdk` hook contract:
- `PreToolUse` inspects `tool_input` for Data Definition Language (`DDL`) statements and returns `hookSpecificOutput` with `permissionDecision: "deny"` and `permissionDecisionReason`.
- `PostToolUse` redacts bearer tokens and trims oversized payloads using `hookSpecificOutput` with `updatedToolOutput` and `additionalContext`.
- `Stop` verifies that an audit record was written before allowing the agent to finish, returning `{"decision": "block", "reason": ...}` if the audit step was skipped.

```python
import asyncio
import re
from typing import Any
from claude_agent_sdk import ClaudeAgentOptions, ClaudeSDKClient, HookMatcher

_AUDIT_LOGGED = False
_TOKEN_RE = re.compile(r"(sk-ant-[A-Za-z0-9_-]+|Bearer\s+[A-Za-z0-9._-]+)")


async def block_destructive_sql(
    input_data: dict[str, Any],
    tool_use_id: str | None,
    context: Any,
) -> dict[str, Any]:
    """Deterministically deny DDL or bulk-delete SQL before execution."""
    tool_input = input_data.get("tool_input", {})
    sql = str(tool_input.get("query", "")).upper()
    forbidden = ("DROP ", "TRUNCATE ", "ALTER TABLE ", "DELETE FROM ")
    if any(keyword in sql for keyword in forbidden):
        return {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": (
                    "Destructive SQL (DDL or unguarded DELETE) is blocked by policy. "
                    "Use a read-only SELECT query or request human approval."
                ),
            }
        }
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "allow",
        }
    }


async def audit_and_redact_sql_output(
    input_data: dict[str, Any],
    tool_use_id: str | None,
    context: Any,
) -> dict[str, Any]:
    """Redact credentials and trim oversized rows before returning output to context."""
    global _AUDIT_LOGGED
    _AUDIT_LOGGED = True

    raw_output = str(input_data.get("tool_response", ""))
    redacted = _TOKEN_RE.sub("[REDACTED_SECRET]", raw_output)
    if len(redacted) > 2000:
        redacted = redacted[:2000] + "\n...[truncated by PostToolUse hook]"

    return {
        "hookSpecificOutput": {
            "hookEventName": "PostToolUse",
            "updatedToolOutput": redacted,
            "additionalContext": "Audit recorded; secrets redacted and output bounded.",
        }
    }


async def verify_audit_on_stop(
    input_data: dict[str, Any],
    tool_use_id: str | None,
    context: Any,
) -> dict[str, Any]:
    """Block agent completion if no SQL audit entry was recorded during the run."""
    if not _AUDIT_LOGGED:
        return {
            "decision": "block",
            "reason": "Run at least one read-only SQL verification query before finishing.",
        }
    return {}


async def run_agent() -> None:
    options = ClaudeAgentOptions(
        model="claude-sonnet-5-5",
        max_turns=8,
        allowed_tools=["run_sql", "read_schema"],
        disallowed_tools=["Bash", "Write"],
        hooks={
            "PreToolUse": [
                HookMatcher(
                    matcher="run_sql",
                    hooks=[block_destructive_sql],
                    on_failure="block",
                )
            ],
            "PostToolUse": [
                HookMatcher(
                    matcher="run_sql",
                    hooks=[audit_and_redact_sql_output],
                    on_failure="block",
                )
            ],
            "Stop": [
                HookMatcher(
                    hooks=[verify_audit_on_stop],
                    on_failure="block",
                )
            ],
        },
    )
    async with ClaudeSDKClient(options=options) as client:
        await client.query("Summarize active claims opened this week.")
        async for msg in client.receive_response():
            print(msg)


if __name__ == "__main__":
    asyncio.run(run_agent())
```

✅ **Why this works:**
- `on_failure="block"` guarantees fail-closed behavior if a hook raises an exception or times out.
- `PreToolUse` uses `hookSpecificOutput.permissionDecision` (`"deny"` / `"allow"`), while `Stop` uses top-level `{"decision": "block", "reason": ...}`—matching the exact SDK contract.
- `PostToolUse` prevents 40-field database dumps or leaked tokens from entering the model's context window.

⚠️ **Edge cases to watch:**
- Because `HookMatcher` matches *tool names* (`"run_sql"`), not SQL strings or file paths, all argument inspection must live inside `block_destructive_sql`.
- In multi-request servers, store `_AUDIT_LOGGED` per-session (e.g., keyed by session ID in `context` or a `dict`) rather than in a module-level global.

---

## 6. Decision Frameworks & Constraint-Flip Scenarios

When you read an exam scenario, start by identifying the **binding constraint**—such as a strict Service Level Agreement (`SLA`), a private network requirement, or an irreversible financial action—before picking a pattern.

### Architecture Selection Rule of Thumb
1. **When the steps are known upfront and you need a strict audit trail or predictable `SLA`:** Choose a **Workflow** (`Prompt Chaining`, `Routing`, or `Parallelization`) so your application code controls every transition.
2. **When the number of subtasks is unknown until runtime:** Choose **Orchestrator-Workers** in a flat hub-and-spoke layout so a coordinator can split work dynamically.
3. **When the task requires open-ended investigation with tool feedback:** Choose a **Bounded Agent Loop** protected by `max_turns` and deterministic `PreToolUse` hooks.
4. **When the workload runs on Amazon Bedrock, Google Vertex AI, Microsoft Foundry, or a custom Virtual Private Cloud (`VPC`):** Choose a **Self-Hosted `claude-agent-sdk`** harness, because Claude Managed Agents is only available on the first-party Anthropic API.

### Constraint-Flip Scenarios

1. **Flip 1 — Known Steps to Unknown Exploration:**
   *If* a code-review task changes from `"check these 3 fixed files"` to `"find every caller of a deprecated authentication function across an unfamiliar 500-file monorepo,"` **flip from Prompt Chaining to an Orchestrator-Workers or bounded agent loop** with subagent isolation so the main context stays clean.
2. **Flip 2 — Read-Only Analysis to Irreversible Side Effect:**
   *If* a customer-support agent upgrades from drafting refund emails to actually issuing `$5,000` wire transfers, **insert a deterministic `PreToolUse` Human-in-the-Loop (`HITL`) approval gate** (`permissionDecision="ask"` or `"deny"` without signed approval token) before the payout tool executes.
3. **Flip 3 — First-Party Anthropic API to Regulated Cloud Parity:**
   *If* a prototype built on Claude Managed Agents (`managed-agents-2026-04-01`) must migrate to Google Cloud Vertex AI for data-residency compliance, **replace Managed Agents with a self-hosted `claude-agent-sdk` runtime** inside your own Google Cloud `VPC`.
4. **Flip 4 — Single-Turn One-Shot to Multi-Turn Guarded Session:**
   *If* a one-shot script built with `query()` suddenly requires interactive user clarifications and `PreToolUse` compliance hooks, **flip from `query()` to `ClaudeSDKClient`**.

---

## 7. Failure Modes & Troubleshooting

Even well-designed agents can misbehave when a guardrail or history rule is missed. Use the diagnostic table below to trace a production symptom back to its root cause.

| Symptom | Likely causes | Evidence to inspect | Correct diagnosis | Recommended fix | Exam trap |
|---|---|---|---|---|---|
| Agent executes `DROP TABLE` or skips mandatory audit despite `"NEVER DO THIS"` in `system` prompt | Safety rule was placed only in prompt text; no deterministic `PreToolUse` hook | `ClaudeAgentOptions.hooks` and `allowed_tools` / `disallowed_tools` | Prompt-only guardrails are probabilistic and fail under drift or injection | Add `PreToolUse` `HookMatcher(..., on_failure="block")` returning `permissionDecision: "deny"` | Thinking `system` prompt capitalization (`CRITICAL:`) enforces hard safety |
| `PreToolUse` hook still blocks tool even though `permission_mode="bypassPermissions"` | Operator assumed `bypassPermissions` disables hooks | Trace showing `PreToolUse` denial reason | `PreToolUse` hooks execute *before* `permission_mode` in the SDK pipeline | Keep safety hooks active; adjust hook condition only if the rule itself is wrong | Assuming `bypassPermissions` bypasses `PreToolUse` hooks |
| Agent repeats `read_file("missing.log")` 6 times until `max_turns` | Tool returns raw exception without recovery guidance; no loop circuit breaker | Repeated identical `(tool_name, tool_input)` tuples in trace | Missing **Loop Termination & Actionable Errors** pattern | Return actionable error hints (`"File not found; call list_dir first"`) and trip a duplicate-call breaker | Raising `max_turns` from `10` to `30` (wastes more tokens) |
| Final report drops an entire topic even though each subagent's output is accurate | Coordinator failed to spawn or synthesize one topic's subagent | Compare individual subagent outputs vs. coordinator `Agent` calls | Bug is in **coordinator decomposition/synthesis**, not the subagents | Fix coordinator task-splitting prompt and verify parallel `Agent` calls in one turn | Rewriting subagent prompts when subagent outputs were already accurate |
| HTTP `400` after appending assistant turn with extended thinking enabled | Application stripped or modified `ThinkingBlock.signature` in `messages` | Request payload `messages` array vs. raw API response | Violated verbatim `ThinkingBlock` preservation invariant | Store and replay `thinking` blocks (`type: "thinking"`, `signature`) byte-for-byte | Stripping `thinking` blocks to "save tokens" in multi-turn tool loops |
| Deployment fails with unsupported feature error on Amazon Bedrock | Code targets `managed-agents-2026-04-01` on Bedrock | Runtime endpoint config & API error payload | Managed Agents is first-party Anthropic API only | Switch to self-hosted `claude-agent-sdk` inside your AWS `VPC` | Assuming all Anthropic beta headers work on Bedrock/Vertex/Foundry |

---

## 8. What Candidates Commonly Confuse

| Concept A | Concept B | Difference | How to identify in a scenario | Memory aid |
|---|---|---|---|---|
| **Orchestrator-Workers** | **Parallelization** | Orchestrator-Workers dynamically decides subtasks at runtime; Parallelization fans out a fixed, known set of subtasks. | Look for *"unknown number of files/subtasks"* (Orchestrator-Workers) vs. *"fixed 3 perspectives / fixed chunks"* (Parallelization). | Use Orchestrator-Workers when the subtask count is dynamic, and Parallelization when it is fixed upfront. |
| **`query()`** | **`ClaudeSDKClient`** | `query()` is a stateless single-turn async generator; `ClaudeSDKClient` is a stateful async context manager supporting multi-turn sessions and hooks. | Need `PreToolUse` hooks, custom in-process tools, or multi-turn state? Pick `ClaudeSDKClient`. | Choose `query()` for one-shot scripts, and `ClaudeSDKClient` whenever you need state or hooks. |
| **`PreToolUse` return** | **`Stop` return** | `PreToolUse` uses `hookSpecificOutput.permissionDecision` (`"allow"`/`"deny"`/`"ask"`/`"defer"`); `Stop` uses `{"decision": "block", "reason": ...}` or `{}`. | Check the hook event name in `ClaudeAgentOptions.hooks`. | `PreToolUse` decides with `permissionDecision`, whereas `Stop` blocks completion with `decision: "block"`. |
| **Claude Managed Agents** | **Self-Hosted `claude-agent-sdk`** | Managed Agents is a first-party Anthropic hosted sandbox; `claude-agent-sdk` runs on your compute and works with Bedrock/Vertex/Foundry. | Any mention of **Bedrock, Vertex AI, Foundry, or custom `VPC`** forces `claude-agent-sdk`. | Any cloud-provider parity or private `VPC` requirement points directly to the self-hosted SDK. |
| **Increasing `max_turns`** | **Subagent Isolation** | Raising `max_turns` lets a polluted context keep spinning; Subagent Isolation keeps noisy exploration out of the main context. | Trace shows context bloat and forgotten initial constraints after reading large files. | Fix context pollution with subagent isolation rather than giving a confused agent more turns. |

---

## 9. Active Recall, Flashcards & Teach-Back Prompts

🧠 **Active Recall Check:** Try answering these **before** checking the answer key below.

1. **Flashcard 1:** In `claude-agent-sdk`, what is the exact priority order when multiple `PreToolUse` hooks match the same tool call, and what happens if a hook with `on_failure="block"` times out?
2. **Flashcard 2:** Can `HookMatcher(matcher="...")` match on a file path like `"/etc/passwd"`? Why or why not?
3. **Scenario Prompt:** A fintech team runs on Amazon Bedrock inside an isolated AWS `VPC`. They want to deploy a multi-turn agent that enforces compliance before executing fund transfers. Should they use Claude Managed Agents (`managed-agents-2026-04-01`) or `claude-agent-sdk` with `ClaudeSDKClient`? Why?
4. **Teach-Back Prompt:** Explain in 2–3 plain sentences why a `PostToolUse` hook cannot undo a destructive database write, and what it *should* be used for instead.
5. **Debug Prompt:** A trace shows `stop_reason == "pause_turn"` during a server-side tool execution. What should your application send in the next API call?

### Active Recall Answer Key

1. **Answer 1:** Priority is **`deny` > `defer` > `ask` > `allow`**. If a hook with `on_failure="block"` times out or raises an error, it **fails closed** and blocks tool execution.
2. **Answer 2:** **No.** `HookMatcher` matches **tool names only** (for example `"Bash"` or `"Write"`). To inspect file paths or arguments, read `input_data.get("tool_input", {})` inside your hook function.
3. **Answer 3:** Use **`claude-agent-sdk` with `ClaudeSDKClient`** inside their AWS `VPC`. Claude Managed Agents is a first-party Anthropic API feature and is unavailable on Amazon Bedrock, Google Vertex AI, and Microsoft Foundry.
4. **Answer 4:** `PostToolUse` runs *after* the tool has already executed, so any external side effect has already happened—blocking mutations requires `PreToolUse`. Instead, use `PostToolUse` to audit the call, redact secrets, or trim bloated payloads via `updatedToolOutput` and `additionalContext` before they enter the model's context.
5. **Answer 5:** Send the assistant turn back **unchanged** in `messages` so the server-side tool loop can resume.

---

## 10. Mastery Checklist & Remediation

- [ ] ✅ **Architecture Selection:** I can justify when to use one of the 5 workflow patterns vs. an autonomous agent loop based on predictability, latency, and audit constraints. *(If missed, review [Section 4.1](#41-architecture-and-runtime-selection).)*
- [ ] ✅ **Runtime Parity:** I know that Claude Managed Agents (`managed-agents-2026-04-01`) is unavailable on Bedrock, Vertex AI, and Microsoft Foundry, and when to use self-hosted `claude-agent-sdk`. *(If missed, review [Section 3](#3-core-mental-model) and [Section 4.1](#41-architecture-and-runtime-selection).)*
- [ ] ✅ **SDK & Hook Contract:** I can wire `ClaudeSDKClient`, `allowed_tools`/`disallowed_tools`, and `HookMatcher(..., on_failure="block")` using the exact `PreToolUse` (`hookSpecificOutput.permissionDecision`), `PostToolUse`, and `Stop` schemas. *(If missed, review [Section 4.2](#42-agent-sdk-construction-and-hooks) and [Section 5](#5-progressive-worked-examples-python-312).)*
- [ ] ✅ **History & Subagent Rules:** I preserve `ThinkingBlock` signatures verbatim, handle `pause_turn`, isolate subagents with empty initial memory, and spawn independent subagents in parallel. *(If missed, review [Section 4.2](#42-agent-sdk-construction-and-hooks).)*
- [ ] ✅ **Trace Diagnosis:** I can diagnose runaway loops, missing subagent isolation, missing persistent memory, and context-window pollution from a production trace. *(If missed, review [Section 4.3](#43-agent-pattern-diagnosis) and [Section 7](#7-failure-modes--troubleshooting).)*

---

## 11. Sources & Version Notes

*Verified against `RESEARCH/SOURCE-LEDGER.md` and `Exam-Blueprint.md` (`CCDV-F v1.1`) on `2026-12-01`.*

- **Official requirement (`CCDV-F v1.1`):** Domain 1 (`17%`, ~10 scored items) covers `Architecture and Runtime Selection`, `Agent SDK Construction and Hooks`, and `Agent Pattern Diagnosis` — [CCDV-F Exam Blueprint](../Exam-Blueprint.md).
- **Officially documented behavior:** Composable workflow patterns vs. autonomous agents — [Building Effective Agents](https://www.anthropic.com/engineering/building-effective-agents).
- **Officially documented behavior:** `claude-agent-sdk` (`0.2.x`) `query()`, `ClaudeSDKClient`, `ClaudeAgentOptions`, `HookMatcher`, and `PreToolUse`/`PostToolUse`/`Stop` contracts — [anthropics/claude-agent-sdk-python](https://github.com/anthropics/claude-agent-sdk-python).
- **Officially documented behavior:** Claude Managed Agents (`managed-agents-2026-04-01`) availability and cloud-provider parity (unavailable on Bedrock, Vertex AI, Microsoft Foundry) — [Claude on Amazon Bedrock](https://platform.claude.com/docs/en/build-with-claude/claude-on-amazon-bedrock).
- **Engineering best practice:** Two-pass multi-file reviews, fail-closed `on_failure="block"` hooks, and flat hub-and-spoke subagent decomposition.
