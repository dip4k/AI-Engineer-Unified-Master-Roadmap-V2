# 🤖 Domain 1: Agents and Workflows (`17%`)

🎯 **Blueprint Target:** ~10 of 60 scored items · 🔑 **Named Skills (`v1.1`):** `Architecture and Runtime Selection`, `Agent SDK Construction and Hooks`, `Agent Pattern Diagnosis` · 📚 **Core Modules:** [M06](../../../../06-AGENTS-AND-ORCHESTRATION/README.md), [M11](../../../../11-ADVANCED-AGENTS-AND-DURABILITY/README.md), [M12](../../../../12-CODING-AGENTS-AND-AI-SDLC/README.md)

---

## 1. Exam Scope & Objective Coverage Map

Domain 1 accounts for **17% of scored items** (~10 of 60 scored questions on Claude Certified Developer — Foundations (`CCDV-F v1.1`)). It tests whether you can pick the simplest control architecture that meets business and audit requirements, wire deterministic lifecycle hooks in the Claude Agent Software Development Kit (`claude-agent-sdk`), and diagnose misbehaving agent traces.

| `v1.1` Named Skill | Study Guide Section | Scenario Bank (`Scenarios.md`) | Artifact Diagnostics (`Diagnostics.md`) | Question Bank (`Questions.md`) |
|---|---|---|---|---|
| **1. Architecture and Runtime Selection** | [Section 3](#3-core-mental-model-code-driven-workflows-vs-bounded-autonomous-loops), [Section 4.1](#41-architecture-and-runtime-selection), [Section 6](#6-decision-frameworks--constraint-flip-scenarios) | [`S01`](../Scenario-Bank/Scenarios.md#s01--invoice-extraction-pipeline-d11-architecture--pattern-selection), [`S02`](../Scenario-Bank/Scenarios.md#s02--multi-cloud-sandboxed-research-agent-d11-runtime--cloud-parity) | — | `Q01`, `Q02` |
| **2. Agent SDK Construction and Hooks** | [Section 4.2](#42-agent-sdk-construction-and-hooks), [Section 5](#5-progressive-worked-examples-python-312) | [`S03`](../Scenario-Bank/Scenarios.md#s03--enforcing-mandatory-test-runs-before-git-push-d12-agent-sdk--hooks) | [`AD01`](../Artifact-Diagnostics/Diagnostics.md#ad01--agent-skips-mandatory-compliance-check-d12-d81) | `Q03`, `Q04` |
| **3. Agent Pattern Diagnosis** | [Section 4.3](#43-agent-pattern-diagnosis-isolating-loop-context-and-tooling-defects), [Section 7](#7-failure-modes--troubleshooting) | [`S04`](../Scenario-Bank/Scenarios.md#s04--runaway-research-loop--context-pollution-d13-agent-pattern-diagnosis) | [`AD02`](../Artifact-Diagnostics/Diagnostics.md#ad02--agent-loops-forever-on-missing-parameter-d13-d61) | `Q05` |

Before diving into those three skills, verify that your Python async fundamentals and cloud deployment mental model match what `CCDV-F` expects.

---

## 2. Prerequisites & Exam Focus

Before starting Domain 1, make sure you know Python `async`/`await` (`async with`) and basic Messages API `tool_use` and `tool_result` turns, because every Agent SDK loop is built on asynchronous streaming and strict turn-pairing invariants. You should also understand how Anthropic's first-party (`1P`) API differs from **Amazon Bedrock**, **Google Vertex AI**, and **Microsoft Foundry**, since runtime availability depends on your cloud boundary. Unlike high-level architecture exams, `CCDV-F` tests **exact code-level invariants**: `query()` versus `ClaudeSDKClient` session lifetimes, `HookMatcher` return schemas with `on_failure="block"` for fail-closed enforcement, verbatim `ThinkingBlock` signature replay to prevent `HTTP 400` errors, and Managed Agents cloud-parity limits.

---

## 3. Core Mental Model: Code-Driven Workflows vs. Bounded Autonomous Loops

Before writing a single line of agent code, ask one question: **who should control the next step—your Python code or the model?**

| Control Model | Who Decides the Next Step? | Key Strengths | Key Trade-Offs |
|---|---|---|---|
| **⚙️ Workflow** | **Your Python code** defines the fixed sequence of steps at design time, and Claude runs at specific nodes to classify, extract, or summarize. | It delivers predictable latency, bounded token cost, and a clean audit trail. | It is too rigid for open-ended tasks where steps depend on runtime discoveries. |
| **🤖 Autonomous Agent** | **Claude** inspects tool outputs, picks the next tool, and decides when it is done inside a bounded loop. | It is essential for open-ended investigation and multi-hop problem solving. | It has higher token variance and requires deterministic Human-in-the-Loop (`HITL`) or hook guardrails outside the prompt. |

Every autonomous agent runs the same **5-step loop**, driven by the API's `stop_reason` field:
1. **Observe:** Your harness sends the user goal, tool definitions, and conversation history to Claude.
2. **Reason:** Claude evaluates what it knows so far and decides whether it needs more information or can answer directly.
3. **Act:** If Claude needs a tool, it emits a `tool_use` block and pauses with `stop_reason="tool_use"`.
4. **Receive results:** Your Python harness executes the requested tool (after any `PreToolUse` checks) and appends a matching `tool_result` block in the next `user` turn.
5. **Continue:** The loop repeats until Claude finishes with `stop_reason="end_turn"` or your harness hits a safety ceiling such as `max_turns`.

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
    AGT --> ENV{"Self-hosted infra or\nmanaged sandbox?"}
    ENV -->|"Custom VPC or\nVertex AI / Foundry"| SELF["Self-Hosted Harness\n(claude-agent-sdk)"]
    ENV -->|"1P Anthropic API or\nBedrock AgentCore"| CMA["Claude Managed Agents\n(2026-04-01)"]
```

> **🧭 Second Fork — Where Does the Agent Loop Run?**
> Choose between **Self-Hosted (`claude-agent-sdk`)** and **Claude Managed Agents (`managed-agents-2026-04-01`)** based on your cloud and networking boundary. See [Section 4.1](#41-architecture-and-runtime-selection) for the exact cloud-parity rule comparing the `1P` Anthropic API and Amazon Bedrock Preview against Google Vertex AI, Microsoft Foundry, and air-gapped Virtual Private Clouds (`VPCs`).

---

## 4. Concepts & Technical Deep Dives

### 4.1 Architecture and Runtime Selection

#### Why Workflows and Autonomous Agents Are Separate Control Architectures
Engineering teams often reach for a Reasoning and Acting (`ReAct`) autonomous agent when a deterministic workflow would be cheaper, faster, and far easier to audit. Anthropic draws a sharp line between **workflows** and **agents**. In workflows, predefined code paths orchestrate Large Language Models (`LLMs`) and tools. In agents, `LLMs` dynamically direct their own processes and tool usage.

#### The Five Canonical Workflow Patterns vs. Autonomous Agent Loop

| Pattern | Control Flow | Best Fit & Audit / Error Profile | When NOT to Use |
|---|---|---|---|
| **Prompt Chaining** | Your code executes fixed sequential steps (`Step A -> Gate -> Step B`). | It fits predictable multi-stage pipelines (extract -> validate -> summarize) that need strict auditability and programmatic checks between steps. | Do not use it when the number or order of steps depends on runtime discoveries. |
| **Routing** | A classifier directs each input to specialized prompts or models. | It fits high-volume triage (such as billing versus technical support, or Haiku for simple queries versus Sonnet for complex ones) with tight cost control. | Do not use it when every request requires the same deep multi-step synthesis. |
| **Parallelization** | Your code fans out independent subtasks concurrently and aggregates the results via sectioning or voting. | It fits independent document chunks, multi-perspective code reviews, or consensus voting where latency matters. | Do not use it when Step B depends directly on the output of Step A. |
| **Orchestrator-Workers** | A central planner dynamically breaks down work and delegates tasks to worker calls. | It fits tasks where the subtask count is unknown ahead of time, such as editing an unknown set of files across a repository. | Do not use it when subtasks are fixed upfront; use Parallelization or Prompt Chaining instead. |
| **Evaluator-Optimizer** | A generator produces a draft, and an evaluator critiques it against criteria in a retry loop. | It fits iterative refinement with clear grading rubrics—such as translation polish or Structured Query Language (`SQL`) syntax repair—up to a hard iteration cap. | Do not use it when there is no objective evaluation rubric or when single-pass accuracy is already high. |
| **Autonomous Agent Loop** | The model inspects environment or tool outputs and chooses the next tool until `end_turn` or `max_turns`. | It fits open-ended investigation (such as incident debugging or multi-hop research) where you accept higher token variance and enforce strict tool and step bounds. | Do not use it for deterministic pipelines such as invoice Portable Document Format (`PDF`) extraction, tax validation, and Enterprise Resource Planning (`ERP`) writes. |

For further reading, see [Building Effective Agents](https://www.anthropic.com/engineering/building-effective-agents) and the runnable 10-pattern suite in [Core Agent Types, Patterns & Architectures (`Agent-Patterns/`)](../Agent-Patterns/README.md).

#### Self-Hosted (`claude-agent-sdk`) vs. Claude Managed Agents

- **Self-Hosted Harness (`claude-agent-sdk`):** You run the Python harness on your own compute. Choose this option when you require air-gapped custom `VPC` networking, custom durable execution state, local filesystem or database access, or deployment on **Google Vertex AI**, **Microsoft Foundry**, or **Amazon Bedrock** outside AgentCore.
- **Claude Managed Agents (`managed-agents-2026-04-01`):** Anthropic's hosted runtime provides managed container sandboxing, durable session state, and built-in execution infrastructure out of the box, which removes the need to maintain your own agent loop.
  - **Cloud sandbox vs. self-hosted sandbox:** By default, Managed Agents executes tools in an Anthropic-managed cloud sandbox. Suppose a small team wants to avoid building an agent loop, yet its tools must reach a private source repository or artifact store inside a corporate network. Use **Claude Managed Agents with a self-hosted sandbox environment**. Anthropic runs the loop, while tool execution, files, and network egress stay inside your infrastructure.
  - 🚨 **Verified Anthropic constraint:** Managed Agents is available on the **`1P` Anthropic API** and in **Public Preview on Amazon Bedrock via AgentCore Runtime/Gateway**. It is **unavailable on Google Vertex AI, Microsoft Foundry, and air-gapped custom VPCs**. Choosing Managed Agents in a Vertex AI, Microsoft Foundry, or air-gapped custom `VPC` scenario is an automatic wrong answer on the exam.

```python
# Fixed workflow: your Python code owns every step in a predictable sequence
extracted = client.messages.parse(
    model="claude-haiku-5-5",
    max_tokens=512,
    messages=messages,
    output_format=Invoice,  # Constrained decoding guarantees schema-valid parsed_output
)
# Programmatic assertion catches arithmetic drift without trusting model self-checks
assert extracted.parsed_output.total_usd == round(subtotal + tax, 2)

# Bounded agent loop: Claude chooses tools dynamically inside a hard max_turns ceiling
options = ClaudeAgentOptions(
    model="claude-haiku-5-5",
    max_turns=6,                      # Prevents runaway token/tool loops
    allowed_tools=["Read", "Grep"],   # Auto-approves read-only inspection tools
)
```

> **Exam Perspective:** If the steps are known upfront (for example, extract, validate, and insert) and an audit trail or sub-2-second Service-Level Agreement (`SLA`) is required, always choose a **deterministic workflow** over an autonomous loop. Only pick Managed Agents when the runtime is the `1P` Anthropic API or Amazon Bedrock AgentCore.

Once you have chosen the right control architecture and runtime boundary, the next step is implementing deterministic guardrails and lifecycle control in `claude-agent-sdk`.

---

### 4.2 Agent SDK Construction and Hooks

#### SDK Entry Points, `ClaudeAgentOptions`, and `permission_mode`
In the Python `claude-agent-sdk` (`0.2.x`), choose your entry point by session lifetime:

- **`query()`:** This function is a stateless, single-turn async generator designed for one-shot tasks (such as summarizing a file) where you do not need interactive follow-ups or persistent lifecycle hooks. It streams messages until completion and exits without retaining session state.
- **`ClaudeSDKClient`:** This class is a stateful async context manager (`async with ClaudeSDKClient(options=options) as client:`) that preserves conversation history across multiple turns. Use it whenever your agent requires interactive follow-ups, custom in-process tools, or deterministic lifecycle **hooks**.

```python
from claude_agent_sdk import ClaudeAgentOptions, ClaudeSDKClient, query

options = ClaudeAgentOptions(
    model="claude-haiku-5-5",
    max_turns=8,
    allowed_tools=["Read", "Grep", "Glob"],
    disallowed_tools=["Bash"],        # Always overrides allowed_tools
    permission_mode="acceptEdits",
)

# Option A: stateless one-shot run | Option B: stateful multi-turn session
async for msg in query(prompt="Summarize README.md", options=options): ...
async with ClaudeSDKClient(options=options) as client:
    await client.query("Audit auth.py for missing input validation.")
```

Before any tool executes, the SDK evaluates **Stage-1 tool filtering and `PreToolUse` hooks** before checking `permission_mode`:
- **`allowed_tools` / `disallowed_tools` (Stage-1 surface control):** Restricts which tools Claude can auto-approve or invoke. If a tool appears in both lists, `disallowed_tools` always wins.
- **`permission_mode` options:**
  - `"default"`: Prompts a human for approval on sensitive or mutating actions while allowing safe read-only operations per policy.
  - `"acceptEdits"`: Auto-approves file edits (`Edit` and `Write`) while still prompting for shell commands or external side effects.
  - `"plan"`: Restricts the agent to read-only analysis and planning without mutating files or running destructive commands.
  - `"auto"`: Uses automated policy evaluation to approve low-risk actions and escalate risky ones.
  - `"dontAsk"`: Denies any action that would otherwise require an interactive prompt, which prevents headless Continuous Integration (`CI`) jobs from hanging.
  - `"bypassPermissions"`: Skips interactive permission prompts inside trusted sandboxes. **Stage-1 `PreToolUse` hooks still run first**, so a `PreToolUse` `"deny"` decision still blocks execution.

#### Why Hooks Beat Prompt Instructions
> **🪖 Analogy — Polite Sign vs. Locked Turnstile**
> - **System Prompt (Polite Sign):** Wording like `"CRITICAL: Never run DROP TABLE"` asks workers to wear hard hats. It is **probabilistic** and degrades under indirect prompt injection or long-context drift.
> - **Lifecycle Hook (Locked Turnstile):** Deterministic Python code runs at `PreToolUse`, `PostToolUse`, and `Stop`. Policy checks execute **every single time**, so the turnstile refuses to open without compliance.

#### Exact Hook Matching, Fail-Closed Priority & Return Schemas

1. **Hook Lifecycle Events, Matching, and Fail-Closed Priority:**
   - **Three case-sensitive lifecycle events:** `PreToolUse` runs *before* a tool executes, so you can inspect, rewrite, or block the call. `PostToolUse` runs *after* the tool returns, letting you redact secrets or trim bloated output before Claude sees it. `Stop` runs when Claude tries to finish its turn, letting you force another turn if required checks such as running tests are missing.
   - **Tool-name-only matching:** `HookMatcher(matcher=..., hooks=[...])` matches **tool names only** using exact names or regular expressions (for example, `"run_sql"` or `"Bash|Edit"`). It does *not* match against file paths or command arguments. Whenever your policy depends on *what* the tool is about to touch—such as a file path or a Structured Query Language (`SQL`) query—read `input_data.get("tool_input", {})` inside your callback function.
   - **Parallel execution and decision priority:** When multiple hooks match the same tool call, the SDK runs them in parallel and resolves conflicting decisions using strict precedence: **`deny` > `defer` > `ask` > `allow`**. Specifically, **`deny`** blocks the tool call immediately, while **`defer`** lets other hooks or `permission_mode` decide. **`ask`** requires explicit human confirmation before running. **`allow`** approves the call unless a higher-priority hook blocks or escalates it.
   - **Fail-open vs. fail-closed (`on_failure="block"`):** What happens if the hook itself crashes, throws an exception, or times out instead of returning a decision? Under **fail-open** (the default for convenience hooks), the SDK logs a warning and lets the tool run anyway. That suits non-critical helpers like formatting or Slack notifications, where a broken script should not halt work. Under **fail-closed** (`on_failure="block"`), any hook exception or timeout blocks the tool call immediately as if it returned `"deny"`. Always set `on_failure="block"` on safety-critical matchers (such as blocking `DROP TABLE`, `git push` before tests, or path traversal) so a buggy or timed-out check never silently lets a dangerous action execute.

```python
# INVALID: Stop's {"decision": "block"} shape in PreToolUse (wrong schema) + missing on_failure="block" (fails open)
return {"decision": "block", "reason": "Blocked"}

# VALID: PreToolUse hookSpecificOutput schema + fail-closed on_failure="block"
HookMatcher(matcher="run_sql", hooks=[block_destructive_sql], on_failure="block")
# Inside block_destructive_sql(input_data, tool_use_id, context):
return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": "DROP TABLE blocked."}}
# Stop hooks, by contrast, use top-level {"decision": "block", "reason": "Run tests first."}
```

See [Example 2](#example-2-production-claudesdkclient-with-consistent-pretooluse-posttooluse-and-stop-hooks) for the full runnable `block_destructive_sql`, `PostToolUse`, and `Stop` implementation.

2. **Exact Hook Callback Signature & Return Schema:**
   Every hook callback in `claude-agent-sdk` receives `(input_data, tool_use_id, context)` and returns a `HookJSONOutput` dictionary:
   - **`PreToolUse`:** Return `{}` to express no opinion and let execution proceed. To intervene, return a `hookSpecificOutput` dictionary with `hookEventName: "PreToolUse"`, a `permissionDecision` (`"allow"`, `"deny"`, `"ask"`, or `"defer"`), and a `permissionDecisionReason` (which Claude sees when denied so it can recover). You can also include `updatedInput` to sanitize or rewrite tool arguments before the tool runs (for example, `{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "allow", "updatedInput": {"limit": 50}}}`). **Do not** return top-level `{"decision": "block"}` from `PreToolUse`—that shape belongs to `Stop`, not `PreToolUse`.
   - **`PostToolUse`:** This hook runs *after* the tool executes, so it cannot undo a side effect. Return `hookSpecificOutput` with `hookEventName: "PostToolUse"` and either `additionalContext` or `updatedToolOutput` to redact secrets or trim bloated 40-field payloads before they pollute the model's context window.
   - **`Stop`:** This hook runs when the agent attempts to finish. Return `{}` to allow stopping, or `{"decision": "block", "reason": "..."}` to force the agent to continue until required verification steps (such as running tests or logging a compliance audit) are complete.

#### `ClaudeAgentOptions`, `HookMatcher`, and `create_sdk_mcp_server` Reference
Before writing `claude-agent-sdk` code, know what each core option means and what values it accepts:

- **`model`:** This option specifies the target Claude model snapshot for the agent loop, accepting a dated model string such as `"claude-sonnet-5-5"` so behavior stays consistent across runs.
- **`max_turns`:** This option sets an emergency turn cap that terminates runaway loops, accepting a positive `int` such as `6` or `12` to bound token spend.
- **`allowed_tools`:** Lists tools that are auto-approved without prompting the user, accepting a `list[str]` such as `["Read", "Grep", "mcp__utils__calculate"]`.
- **`tools`:** Restricts which built-in tools exist in the session at all, accepting a `list[str]` (for example, `["Read", "Glob"]` disables `Write` and `Bash`).
- **`disallowed_tools`:** Explicitly blocks named tools even if they are otherwise available, accepting a `list[str]` such as `["Bash", "WebFetch"]`.
- **`permission_mode`:** Defines the session-wide approval policy (evaluated *after* `PreToolUse`), accepting `"default"`, `"acceptEdits"`, `"plan"`, `"auto"`, `"dontAsk"`, or `"bypassPermissions"`.
- **`setting_sources`:** Controls which configuration scopes are loaded by the SDK (omitted by default; passing an explicit list replaces the defaults). It accepts a `list[str]` from `["user", "project", "local"]`, and you must include `"project"` or `CLAUDE.md` and `.claude/settings.json` are ignored (see [Domain 3: Claude Code](./D3-Claude-Code.md)).
- **`mcp_servers`:** Attaches in-process or external Model Context Protocol (`MCP`) servers to the agent, accepting a `dict[str, Any]` such as `{"utils": create_sdk_mcp_server(...)}`.
- **`hooks`:** Registers deterministic lifecycle interceptors, accepting a `dict[str, list[HookMatcher]]` keyed by `"PreToolUse"`, `"PostToolUse"`, or `"Stop"`.
- **`HookMatcher`:** Binds async callbacks to matching tool names using `HookMatcher(matcher="bash", hooks=[fn], on_failure="block")`, where `on_failure` accepts `"block"` or `"allow"`.
- **`agents` / `AgentDefinition`:** Declares isolated worker subagents with scoped prompts and tools, accepting a `dict[str, AgentDefinition]` such as `AgentDefinition(description=..., prompt=..., tools=["Read"])`.

#### Raw Messages API vs. `claude-agent-sdk` & Wire-History Rules
When choosing between the **Raw Messages API (`anthropic`)** and **`claude-agent-sdk`**, note these core differences:
- **Tools & Config:** The Raw Messages API provides `0` built-in tools (you run your own `while stop_reason == "tool_use":` loop and tool dispatch), whereas `claude-agent-sdk` includes built-in Claude Code tools (`Read`, `Write`, `Edit`, `Bash`, `Glob`, `Grep`, `Agent`) plus in-process MCP servers (`create_sdk_mcp_server`, allowlisted as `mcp__<server>__<tool>`). Pass `setting_sources=["user", "project", "local"]` whenever the SDK should load `CLAUDE.md` and `.claude/settings.json`.
- **Response Parsing:** `claude-agent-sdk` yields an async stream ending in **`ResultMessage`** (`.result`, `.is_error`, `.num_turns`, `.total_cost_usd`). In both APIs, never index `content[0].text` because `ThinkingBlock` often appears first—filter by `block.type == "text"` or `isinstance(block, TextBlock)`.
- **Wire-History Invariants:** In a raw Messages API loop, always append `response.content` unchanged so `ThinkingBlock` signatures and `pause_turn` turns replay verbatim (altering signatures triggers `HTTP 400`). See [Domain 2: Applications and Integration](./D2-Applications-and-Integration.md) for the complete Messages API wire contract.

#### Flat Subagent Isolation & Parallel Spawning
- **Why subagents start with empty memory (`[]`):** Subagents do *not* inherit the coordinator's chat history, which prevents noisy file dumps or unrelated logs from polluting their reasoning—or leaking back into the coordinator. Because their memory starts empty, you must pass every required file path, constraint, and goal explicitly in the subagent task prompt.
- **Flat hub-and-spoke topology & parallel dispatch:** Keep topology flat (coordinator -> worker subagents -> coordinator, never mesh subagent-to-subagent chatter) and emit multiple `Agent` tool calls in **one coordinator turn** when subtasks are independent.
- **Single-agent vs. multi-agent trade-off:** Do *not* reach for multi-agent orchestration by default. A **single agent with focused tools** beats multi-agent whenever subtasks are sequential, share tight working state, or fit easily in context (such as a single 4,000-token contract). Splitting tightly coupled steps across six subagents multiplies token cost and latency. It also introduces cross-section contradictions from handoffs. Reserve subagents for noisy exploration or genuinely independent parallel workstreams.
- **Resuming a subagent by `agent ID`:** Each fresh subagent invocation starts with empty memory and returns only its final message to the parent. Suppose a follow-up question targets detail the subagent already read, such as item 14 of a 300-page data-room index. **Resume the original subagent by its `agent ID`** within the same session. It keeps its earlier history instead of re-reading all 300 pages.
- **Surviving `compact_boundary` events:** In long-running Agent SDK sessions, automatic compaction replaces older messages with a summary at a `compact_boundary` stream event, which can drop a standing rule placed only in the first user prompt. Put persistent repository rules in project-root `CLAUDE.md` (which reloads after compaction when `setting_sources` includes `"project"`) and back critical prohibitions with a `PreToolUse` hook or deny rule (see [Domain 3: Claude Code](./D3-Claude-Code.md) for `CLAUDE.md` and `settings.json` precedence).
- 🔍 **Diagnostic rule:** If a final report misses an entire topic while every individual subagent's own output is accurate, the bug is in the **coordinator's decomposition or synthesis**, not the subagents.

```python
# Coordinator configured to spawn parallel subagents in one turn
coordinator_options = ClaudeAgentOptions(
    model="claude-haiku-5-5",
    max_turns=6,                      # Caps coordinator planning/synthesis rounds
    allowed_tools=["Read", "Agent"],  # "Agent" enables subagent delegation
    permission_mode="dontAsk",        # Auto-denies unapproved tools so unattended runs never hang
)
# Prompt instructs the coordinator to emit independent Agent calls in parallel:
# "Spawn two parallel Agent subagents: (1) audit auth.py, (2) audit billing.py, then synthesize."
```

#### Two-Pass Multi-File Review & Session Lifecycle
- **Why two-pass review beats single-prompt stuffing:** For large multi-file reviews (15+ files), stuffing every file into one prompt degrades attention across the middle of the context. Run **Pass 1** (per-file finding cards in isolated contexts) followed by **Pass 2** (cross-file integration over the concise cards).
- **Why `fork_session=True` (`--fork-session`) exists:** Forking creates a clean branch from an existing session checkpoint so you can A/B test two candidate designs or prompts without mutating the original baseline history.
- **Why `git rebase` breaks resumed sessions:** A resumed session caches prior line numbers, commit hashes, and file-structure assumptions in its conversation history. After a `git rebase` or major file rewrite, never resume silently—either name changed files explicitly or start a **fresh session with a short structured summary**.

For the full SDK source code and API reference, see [anthropics/claude-agent-sdk-python](https://github.com/anthropics/claude-agent-sdk-python).

With the SDK's deterministic hooks, history invariants, and subagent isolation rules in place, let us look at how to diagnose traces when a production agent still goes off the rails.

---

### 4.3 Agent Pattern Diagnosis: Isolating Loop, Context, and Tooling Defects

When an agent misbehaves in production, resist the urge to tweak `temperature` or append `"Please be careful"` to the system prompt. Instead, read the execution trace and map the observed symptom to the missing architectural pattern:

1. **Turns 1–3 (Trace Example):** The agent calls `search_docs("timeout policy")` and `read_file("logs/app.log")` (45,000 tokens). Both raw payloads stay in the main conversation history.
2. **Turns 4–9 (Trace Example):** The context window is now flooded with raw log lines. The agent forgets the user's original constraint (`"only check us-east-1"`) and repeatedly calls `read_file("logs/missing.log")`, receiving `"FileNotFoundError"` six times in a row until `max_turns` terminates the run.

- **Agent repeats the same failing tool call until token or turn exhaustion:** This indicates a missing **Loop Termination & Actionable Errors** pattern. Enforce `max_turns`, return structured recovery hints (such as `"File not found; list directory first"`), and trip a circuit breaker on repeated identical calls.
- **Custom harness sends `"Please continue"` for 400 turns after `stop_reason: end_turn`:** This indicates a **Loop Termination (Magic-Phrase Anti-Pattern)** failure. Continue a custom Messages API loop *only* while `stop_reason == "tool_use"`, treat `end_turn` as finished instead of polling for a magic string like `TASK COMPLETE`, and enforce a turn cap.
- **Main orchestrator forgets its initial goal after reading five large files:** This indicates missing **Subagent Isolation**. Delegate noisy file or log exploration to a subagent with its own isolated context window, and return only a concise structured summary to the orchestrator.
- **Agent forgets user preferences or prior incident facts across separate sessions:** This indicates missing **Persistent Memory** (`memory_20250818` or an external database). Store durable facts outside the ephemeral message array and retrieve only relevant entries at session start.
- **Reasoning quality degrades mid-session as old tool payloads accumulate:** This indicates missing **Context-Window Management**. Prune stale tool results (`clear_tool_uses_20250919`) or trigger server or client compaction (`compact-2026-01-12` / `compact-2026-09-04`); see [Domain 6: Prompt and Context Engineering](./D6-Prompt-and-Context-Engineering.md).

```python
def safe_read_file(path: str, seen_errors: dict[str, int]) -> dict:
    """Break infinite tool retry loops with a circuit breaker and actionable recovery hint."""
    # Trip circuit breaker after 2 identical failures so the agent stops spinning until max_turns
    if seen_errors.get(path, 0) >= 2:
        return {"error": "circuit_open", "action": "Stop retrying this path; call list_dir instead."}
    ...
```

> **Exam Perspective:** Never fix an agent loop or context-loss trace by raising `max_turns`, increasing `temperature`, or expanding to a `1M`-token window. Match the symptom to the missing pattern: **subagent isolation** for noisy reads, **structured recovery errors + circuit breaker** for repeat loops, and **persistent memory** for cross-session recall.

For full configuration details on context pruning and compaction, see [Context Editing & Compaction](https://platform.claude.com/docs/en/build-with-claude/context-editing).

---

## 5. Progressive Worked Examples (Python 3.12+)

Now that you have seen how workflows, hooks, and subagent isolation work conceptually, let us walk through two runnable Python examples—starting with a minimal one-shot script and scaling up to a guarded production client.

### Example 1: Minimal Hello World (`query()` Single-Turn Agent)

Use `query()` when you need a quick, stateless one-shot agent run without multi-turn follow-ups or persistent hooks.

```python
import asyncio
from claude_agent_sdk import AssistantMessage, ClaudeAgentOptions, ResultMessage, TextBlock, query

async def main() -> None:
    options = ClaudeAgentOptions(
        model="claude-haiku-5-5",
        max_turns=3,
        allowed_tools=["Read", "Glob"],
        setting_sources=["project"],  # Opt-in to CLAUDE.md and .claude/settings.json
    )
    final_result: str | None = None
    async for msg in query(prompt="List Python files in src/ and summarize the entry point.", options=options):
        if isinstance(msg, AssistantMessage):
            for block in msg.content:
                if isinstance(block, TextBlock):
                    print(block.text)
        elif isinstance(msg, ResultMessage):
            if msg.is_error:
                raise RuntimeError(f"Agent failed ({msg.subtype}): {msg.result}")
            final_result = msg.result
            print(f"Done in {msg.num_turns} turns (session={msg.session_id})")
    if final_result is None:
        raise RuntimeError("Stream ended without a terminal ResultMessage.")

if __name__ == "__main__":
    asyncio.run(main())
```

#### Sample SDK Response Sequence & What Constitutes a Full Response

Even for a single prompt, `query()` yields a **sequence of typed messages** as the agent runs tools internally—not a single message. A response is **only complete when `ResultMessage` arrives** (stopping on the first `AssistantMessage` misses tool-execution turns and final synthesis):

```python
# 1. Session init
SystemMessage(subtype="init", data={"session_id": "sess_01J9...", "tools": ["Read", "Glob"]})
# 2. Intermediate assistant turn requesting a tool (NOT the end of the response)
AssistantMessage(content=[
    ThinkingBlock(thinking="List Python files in src/ first.", signature="EqoBCkgI..."),
    ToolUseBlock(id="toolu_01A", name="Glob", input={"pattern": "src/**/*.py"}),
])
# 3. SDK executes Glob and feeds the result back as a UserMessage
UserMessage(content=[
    ToolResultBlock(tool_use_id="toolu_01A", content="src/main.py\nsrc/config.py", is_error=False)
])
# 4. Final assistant message after reading src/main.py
AssistantMessage(content=[TextBlock(text="Found 2 Python files. `src/main.py` initializes FastAPI.")])
# 5. Terminal ResultMessage (constitutes the full, completed agent response)
ResultMessage(
    subtype="success", is_error=False, num_turns=2, session_id="sess_01J9...",
    total_cost_usd=0.0042, result="Found 2 Python files. `src/main.py` initializes FastAPI.",
)
```

**What to check when parsing or running a multi-turn `claude-agent-sdk` session:**
- **Wait for `ResultMessage`:** Treat `AssistantMessage` turns as intermediate progress; only `ResultMessage` confirms the loop finished and reports `is_error`, `subtype` (`"success"`, `"error_max_turns"`, `"error_max_budget_usd"`, `"error_during_execution"`), `num_turns`, `total_cost_usd`, and `session_id`.
- **Filter blocks by class (`isinstance`):** Inside `AssistantMessage.content`, always check `isinstance(block, TextBlock)` or `isinstance(block, ToolUseBlock)` because `ThinkingBlock` often appears at index `0`.
- **Save `session_id` for multi-turn resume/fork:** Capture `message.session_id` from `ResultMessage` (or `SystemMessage`) when you plan to continue with `ClaudeSDKClient` or `ClaudeAgentOptions(resume=session_id, fork_session=True)`.
- **Quarantine untrusted reads with `AgentDefinition(tools=[])`:** Pass `agents={"reader": AgentDefinition(description="...", prompt="...", tools=[])}` in `ClaudeAgentOptions` when a subagent must summarize untrusted inputs with zero callable tools.

✅ **Why this works:** `query()` manages a single-turn async stream with an explicit read-only `allowed_tools` allowlist (`Read`, `Glob`) and a tight `max_turns=3` ceiling.
⚠️ **Edge case:** If you later need interactive follow-ups, custom in-process Python tools, or `PreToolUse`/`Stop` hooks, `query()` is the wrong primitive—upgrade to `ClaudeSDKClient`.

### Example 2: Production `ClaudeSDKClient` With Consistent `PreToolUse`, `PostToolUse`, and `Stop` Hooks

This example demonstrates the exact `claude-agent-sdk` hook contract:
- `PreToolUse` inspects `tool_input` for Data Definition Language (`DDL`) statements and returns `hookSpecificOutput` with `permissionDecision: "deny"` and `permissionDecisionReason`.
- `PostToolUse` redacts bearer tokens and trims oversized payloads using `hookSpecificOutput` with `updatedToolOutput` and `additionalContext`.
- `Stop` verifies that an audit record was written before allowing the agent to finish, returning `{"decision": "block", "reason": ...}` if the audit step was skipped.

```python
import asyncio, re
from typing import Any
from claude_agent_sdk import ClaudeAgentOptions, ClaudeSDKClient, HookMatcher

_AUDIT_LOGGED = False
_TOKEN_RE = re.compile(r"(sk-ant-[A-Za-z0-9_-]+|Bearer\s+[A-Za-z0-9._-]+)")

async def block_destructive_sql(input_data: dict[str, Any], tool_use_id: str | None, context: Any) -> dict[str, Any]:
    """Deterministically deny DDL or bulk-delete SQL before execution."""
    sql_query = str(input_data.get("tool_input", {}).get("query", "")).upper()
    if any(kw in sql_query for kw in ("DROP ", "TRUNCATE ", "ALTER TABLE ", "DELETE FROM ")):
        return {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": "Destructive SQL is blocked; use SELECT or request approval.",
            }
        }
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "allow"}}

async def audit_and_redact_sql_output(input_data: dict[str, Any], tool_use_id: str | None, context: Any) -> dict[str, Any]:
    """Redact credentials and bound oversized query dumps before returning to context."""
    global _AUDIT_LOGGED
    _AUDIT_LOGGED = True
    redacted = _TOKEN_RE.sub("[REDACTED_SECRET]", str(input_data.get("tool_response", "")))
    if len(redacted) > 2000:
        redacted = redacted[:2000] + "\n...[truncated by PostToolUse hook]"
    return {
        "hookSpecificOutput": {
            "hookEventName": "PostToolUse",
            "updatedToolOutput": redacted,
            "additionalContext": "Audit recorded; secrets redacted and output bounded.",
        }
    }

async def verify_audit_on_stop(input_data: dict[str, Any], tool_use_id: str | None, context: Any) -> dict[str, Any]:
    """Block completion with Stop's top-level schema if no SQL audit ran."""
    if not _AUDIT_LOGGED:
        return {"decision": "block", "reason": "Run at least one read-only SQL verification query first."}
    return {}

async def run_agent() -> None:
    options = ClaudeAgentOptions(
        model="claude-haiku-5-5",
        max_turns=8,
        allowed_tools=["run_sql", "read_schema"],
        disallowed_tools=["Bash", "Write"],
        hooks={
            "PreToolUse": [HookMatcher(matcher="run_sql", hooks=[block_destructive_sql], on_failure="block")],
            "PostToolUse": [HookMatcher(matcher="run_sql", hooks=[audit_and_redact_sql_output], on_failure="block")],
            "Stop": [HookMatcher(hooks=[verify_audit_on_stop], on_failure="block")],
        },
    )
    async with ClaudeSDKClient(options=options) as client:
        await client.query("Summarize active claims opened this week.")
        async for message in client.receive_response():
            print(message)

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

### Example 3: Custom Raw Messages API Agent Loop (`while stop_reason == "tool_use"`)

When building a custom agent loop directly on `anthropic>=2.14.0` without `claude-agent-sdk`, drive the loop on `response.stop_reason`, append `response.content` unchanged, and return a `tool_result` for every `tool_use` ID:

```python
import json
from typing import Any
from anthropic import Anthropic

def run_raw_messages_loop(
    client: Anthropic, user_prompt: str, tools: list[dict[str, Any]],
    tool_registry: dict[str, Any], max_turns: int = 6,
) -> str:
    """Custom Messages API agent loop driven by stop_reason."""
    messages: list[dict[str, Any]] = [{"role": "user", "content": user_prompt}]
    for _ in range(max_turns):
        response = client.messages.create(
            model="claude-haiku-5-5", max_tokens=2048,
            thinking={"type": "adaptive"}, output_config={"effort": "medium"},
            tools=tools, messages=messages,
        )
        messages.append({"role": "assistant", "content": response.content})  # Preserve ThinkingBlock signatures
        if response.stop_reason == "end_turn":
            return "\n".join(b.text for b in response.content if b.type == "text")
        if response.stop_reason == "pause_turn":
            continue  # Replay assistant turn unchanged to resume server-side tool loop
        if response.stop_reason == "tool_use":
            tool_results = []
            for block in response.content:
                if block.type != "tool_use":
                    continue
                try:
                    out = tool_registry[block.name](**block.input)
                    tool_results.append({"type": "tool_result", "tool_use_id": block.id, "content": json.dumps(out)})
                except Exception as exc:
                    tool_results.append({"type": "tool_result", "tool_use_id": block.id, "is_error": True, "content": str(exc)})
            messages.append({"role": "user", "content": tool_results})
            continue
        raise RuntimeError(f"Unhandled stop_reason: {response.stop_reason}")
    raise RuntimeError(f"Exceeded max_turns={max_turns} without end_turn.")
```

#### Sample Raw Messages API Loop Trace

In a raw Messages API loop, each `client.messages.create()` call returns one `Message`, and the loop continues until `stop_reason == "end_turn"`:

```json
// Turn 1 (stop_reason == "tool_use"): execute tool and append tool_result
{
  "id": "msg_01X9...", "role": "assistant", "stop_reason": "tool_use",
  "content": [
    {"type": "thinking", "thinking": "Look up order ORD-104.", "signature": "EqoBCkgI..."},
    {"type": "tool_use", "id": "toolu_01B7", "name": "lookup_order", "input": {"order_id": "ORD-104"}}
  ]
}
// Turn 2 (stop_reason == "end_turn"): agent loop is complete
{
  "id": "msg_01XA...", "role": "assistant", "stop_reason": "end_turn",
  "content": [
    {"type": "thinking", "thinking": "Order ORD-104 is shipped.", "signature": "ErUBCkgI..."},
    {"type": "text", "text": "Order ORD-104 has shipped and arrives tomorrow."}
  ]
}
```

Drive your loop on `response.stop_reason` by executing tools on `"tool_use"`, replaying the assistant turn unchanged on `"pause_turn"`, and extracting `"text"` blocks on `"end_turn"`. For full Messages API wire rules (`ThinkingBlock` signatures, 1-to-1 `tool_use_id` matching, and `block.type` filtering), see [Domain 2: Applications and Integration](./D2-Applications-and-Integration.md).

### Example 4: Claude Managed Agents (`managed-agents-2026-04-01`) & TypeScript Parity

- **Claude Managed Agents (`managed-agents-2026-04-01`):** Available on the **`1P` Anthropic API** and in **Public Preview on Amazon Bedrock via AgentCore Runtime/Gateway**, Managed Agents provisions a sandboxed container and durable session state on managed infrastructure. You register an agent definition (`client.beta.agents.create(...)` with the `managed-agents-2026-04-01` beta header), create a session, and stream events until completion—without writing your own `while stop_reason == "tool_use":` loop. (When targeting **Google Vertex AI**, **Microsoft Foundry**, or an **air-gapped custom `VPC`**, use self-hosted `claude-agent-sdk` instead.)

```python
from anthropic import Anthropic

client = Anthropic()  # Reads ANTHROPIC_API_KEY from server environment
# Managed Agents beta header is supported on 1P Anthropic API and Bedrock AgentCore Preview only
agent = client.beta.agents.create(
    name="triage-agent",
    model="claude-haiku-5-5",
    system="Investigate logs and summarize root causes concisely.",
    betas=["managed-agents-2026-04-01"],
)
# Provision a managed container environment for isolated tool execution
environment = client.beta.environments.create(
    name="triage-env",
    betas=["managed-agents-2026-04-01"],
)
# Create a durable server-managed session (no custom while stop_reason == "tool_use" loop needed)
session = client.beta.sessions.create(
    agent=agent.id,
    environment_id=environment.id,
    betas=["managed-agents-2026-04-01"],
)
print(f"Created Managed Agents session: {session.id}")
```

<details>
<summary>TypeScript Parity (<code>@anthropic-ai/claude-agent-sdk</code>, secondary to Python 3.12+)</summary>

```typescript
// Secondary TypeScript parity snippet (@anthropic-ai/claude-agent-sdk)
import { query } from "@anthropic-ai/claude-agent-sdk";

// Stream typed SDK messages until the terminal result event arrives
for await (const message of query({
  prompt: "List TypeScript files in src/ and summarize the entry point.",
  options: {
    model: "claude-haiku-5-5",
    maxTurns: 3,                  // Bound agent turns to prevent runaway loops
    allowedTools: ["Read", "Glob"], // Auto-approve read-only tools without prompting
  },
})) {
  console.log(message);
}
```

</details>

### Hands-On Labs: Offline & Live Agent Loop Exercises (`D1` Notebook)

Practice all Domain 1 patterns offline (zero API spend) or in live mode using [D1-Agents-and-Workflows-Practice.ipynb](../Notebooks/D1-Agents-and-Workflows-Practice.ipynb):

- **1. Architecture & Runtime Selector (Section 1):** Requires Python 3.12+ and a basic understanding of workflows versus agents as well as `1P` versus `VPC` constraints. When complete, `recommend_architecture()` maps fixed Extract, Transform, Load (`ETL`) pipelines to a deterministic workflow and `VPC` bug hunts to self-hosted `claude-agent-sdk`.
- **2. Custom Raw Messages API Agent Loop (Sections 2 & 2A):** Requires an understanding of `stop_reason`, `ThinkingBlock` signatures, and `tool_result` ordering. When complete, the offline loop runs `while stop_reason == "tool_use":` with `max_turns`, `PreToolUse`/`PostToolUse` hooks, and verbatim `ThinkingBlock` preservation.
- **3. `ClaudeSDKClient` & `HookMatcher` (Section 2B):** Requires `claude-agent-sdk` (`0.2.x`) installed (`%pip install claude-agent-sdk`). When complete, `block_destructive_sql` returns `hookSpecificOutput.permissionDecision="deny"` on `DROP TABLE` with `on_failure="block"`.
- **4. Subagent Isolation Simulation (Section 3):** Requires familiarity with context-window token accumulation. When complete, the simulation shows orchestrator context dropping from `125,000` tokens to `120` tokens via subagent isolation.
- **5. `unittest` Verification & Cloud-Parity Lab (Section 4):** Requires completion of Exercises 1–4. When complete, the `unittest` suite passes `my_pre_tool_hook`, `detect_infinite_loop`, `Stop` hook blocking, and Managed-Agents cloud-parity checks.

---

## 6. Decision Frameworks & Constraint-Flip Scenarios

On an exam scenario, spot the **binding constraint** first, because one requirement usually eliminates several tempting architectures. Choose a Workflow when strict `SLA` targets or auditability matter most, and choose Orchestrator-Workers when the subtask count is unknown ahead of time. Pick a Bounded Agent Loop for open-ended tool exploration, and choose self-hosted `claude-agent-sdk` whenever the deployment targets Vertex AI, Foundry, or an air-gapped `VPC`. Notice how changing one constraint flips the answer:

### Constraint-Flip Scenarios: How Changing One Requirement Shifts the Agent Design

1. **Flip 1 — Known Steps to Unknown Exploration:**
   *If* a code-review task shifts from `"check these 3 fixed files"` to `"find every caller of a deprecated authentication function across an unfamiliar 500-file monorepo,"` change your pattern. **Flip from Prompt Chaining to an Orchestrator-Workers or bounded agent loop** with subagent isolation to keep the main context clean.
2. **Flip 2 — Read-Only Analysis to Irreversible Side Effect:**
   *If* a customer-support agent shifts from drafting refund emails to issuing `$5,000` wire transfers, add a hard safeguard. **Insert a deterministic `PreToolUse` Human-in-the-Loop (`HITL`) approval gate** (`permissionDecision="ask"` or `"deny"` without a signed approval token) before the payout tool executes.
3. **Flip 3 — First-Party Anthropic API to Regulated Cloud Parity:**
   If a Claude Managed Agents prototype moves from the `1P` API or Bedrock AgentCore Preview to **Google Vertex AI**, **Microsoft Foundry**, or an **air-gapped `VPC`**, **switch to self-hosted `claude-agent-sdk`** per the [Section 4.1](#41-architecture-and-runtime-selection) parity rule.
4. **Flip 4 — First-Prompt Rule Drops After `compact_boundary`:**
   Suppose a two-hour refactoring session respects a `/legacy` exclusion in turn 1, then edits `/legacy` right after a `compact_boundary` message. **Move standing rules into project-root `CLAUDE.md`**, which reloads after compaction. Enforce hard blocks with a deny rule or `PreToolUse` hook.
5. **Flip 5 — Single-Turn One-Shot to Multi-Turn Guarded Session:**
   *If* a one-shot script built with `query()` suddenly requires interactive user clarifications and `PreToolUse` compliance hooks, **flip from `query()` to `ClaudeSDKClient`**.

---

## 7. Failure Modes & Troubleshooting

Even well-designed agents can misbehave when a guardrail or history rule is missed. Use the diagnostic checklist below to trace a production symptom back to its root cause.

- **Agent executes `DROP TABLE` or skips a mandatory audit despite `"NEVER DO THIS"` in the `system` prompt:**
  - *Likely cause:* The safety rule was placed only in prompt text, with no deterministic `PreToolUse` hook.
  - *Evidence to inspect:* Check `ClaudeAgentOptions.hooks` along with `allowed_tools` and `disallowed_tools`.
  - *Correct diagnosis:* Prompt-only guardrails are probabilistic and fail under drift or prompt injection.
  - *Recommended fix:* Add a `PreToolUse` `HookMatcher(..., on_failure="block")` that returns `permissionDecision: "deny"`.
  - *Exam trap:* Do not assume that `system` prompt capitalization (such as `CRITICAL:`) enforces hard safety, because prompt instructions remain probabilistic.
- **`PreToolUse` hook still blocks a tool even though `permission_mode="bypassPermissions"` is set:**
  - *Likely cause:* The operator assumed `bypassPermissions` disables hooks.
  - *Evidence to inspect:* Check the execution trace showing the `PreToolUse` denial reason.
  - *Correct diagnosis:* `PreToolUse` hooks execute *before* `permission_mode` in the SDK pipeline.
  - *Recommended fix:* Keep safety hooks active, and adjust the hook condition only if the rule itself is wrong.
  - *Exam trap:* Do not assume that `bypassPermissions` bypasses `PreToolUse` hooks, because Stage-1 hooks still run before `permission_mode` is evaluated.
- **Agent repeats `read_file("missing.log")` six times until `max_turns` terminates the run:**
  - *Likely cause:* The tool returns a raw exception without recovery guidance, and there is no loop circuit breaker.
  - *Evidence to inspect:* Look for repeated identical `(tool_name, tool_input)` tuples in the execution trace.
  - *Correct diagnosis:* The harness is missing the **Loop Termination & Actionable Errors** pattern.
  - *Recommended fix:* Return actionable error hints (such as `"File not found; call list_dir first"`) and trip a duplicate-call circuit breaker.
  - *Exam trap:* Do not raise `max_turns` from `10` to `30` to fix a retry loop, because doing so only burns more tokens without resolving the missing recovery path.
- **Final report drops an entire topic even though each subagent's output is accurate:**
  - *Likely cause:* The coordinator failed to spawn or synthesize one topic's subagent.
  - *Evidence to inspect:* Compare the individual subagent outputs against the coordinator's `Agent` calls.
  - *Correct diagnosis:* The bug is in **coordinator decomposition or synthesis**, not in the subagents.
  - *Recommended fix:* Fix the coordinator's task-splitting prompt and verify that parallel `Agent` calls are emitted in one turn.
  - *Exam trap:* Do not rewrite subagent prompts when the individual subagent outputs were already accurate, because the missing synthesis belongs to the coordinator.
- **Latency and token cost spike while the coordinator spawns 12 or more micro-subagents for trivial single-file lookups:**
  - *Likely cause:* The coordinator over-decomposes simple work without a granularity threshold.
  - *Evidence to inspect:* Look at the trace showing dozens of `Agent` calls with one- or two-line outputs.
  - *Correct diagnosis:* The system suffers from **excessive subagent decomposition (over-spawning)**.
  - *Recommended fix:* Reserve subagents for noisy or independent multi-step exploration, and handle trivial lookups inline or with Parallelization.
  - *Exam trap:* Do not assume that spawning more subagents always improves accuracy, because excessive decomposition inflates latency and token cost on simple lookups.
- **HTTP `400` occurs after appending an assistant turn with extended thinking enabled:**
  - *Likely cause:* The application stripped or modified `ThinkingBlock.signature` in `messages`.
  - *Evidence to inspect:* Compare the request payload `messages` array against the raw API response.
  - *Correct diagnosis:* The application violated the verbatim `ThinkingBlock` preservation invariant.
  - *Recommended fix:* Store and replay `thinking` blocks (`type: "thinking"`, `signature`) byte-for-byte.
  - *Exam trap:* Do not strip `thinking` blocks to "save tokens" in multi-turn tool loops, because altering or omitting their signatures violates the API replay contract.
- **Deployment fails with an unsupported feature error on Google Vertex AI or Microsoft Foundry:**
  - *Likely cause:* The code targets `managed-agents-2026-04-01` on Vertex AI or Foundry.
  - *Evidence to inspect:* Inspect the runtime endpoint configuration and the API error payload.
  - *Correct diagnosis:* Managed Agents is unavailable on Vertex AI and Microsoft Foundry; it is supported only on the `1P` API and in Bedrock AgentCore Public Preview.
  - *Recommended fix:* Switch to self-hosted `claude-agent-sdk` inside your private `VPC`.
  - *Exam trap:* Do not assume that all Anthropic beta headers work on Google Vertex AI or Microsoft Foundry; always verify cloud parity first.

Many of these troubleshooting traps stem from subtle boundary confusions between similar-sounding SDK primitives, which the comparison table below untangles side by side.

---

## 8. What Candidates Commonly Confuse

| Concept A | Concept B | Difference | How to identify in a scenario | Memory aid |
|---|---|---|---|---|
| **Orchestrator-Workers** | **Parallelization** | Orchestrator-Workers dynamically decides subtasks at runtime; Parallelization fans out a fixed, known set of subtasks. | Look for *"unknown number of files/subtasks"* (Orchestrator-Workers) vs. *"fixed 3 perspectives / fixed chunks"* (Parallelization). | Use Orchestrator-Workers when the subtask count is dynamic, and Parallelization when it is fixed upfront. |
| **`query()`** | **`ClaudeSDKClient`** | `query()` is a stateless single-turn async generator; `ClaudeSDKClient` is a stateful async context manager supporting multi-turn sessions and hooks. | If the scenario requires `PreToolUse` hooks, custom in-process tools, or multi-turn state, pick `ClaudeSDKClient`. | Choose `query()` for one-shot scripts, and `ClaudeSDKClient` whenever you need state or hooks. |
| **`PreToolUse` return** | **`Stop` return** | `PreToolUse` uses `hookSpecificOutput.permissionDecision` (`"allow"`/`"deny"`/`"ask"`/`"defer"`); `Stop` uses `{"decision": "block", "reason": ...}` or `{}`. | Check the hook event name in `ClaudeAgentOptions.hooks`. | `PreToolUse` decides with `permissionDecision`, whereas `Stop` blocks completion with `decision: "block"`. |

For additional Domain 1 look-alike pairs (such as Managed Agents vs. self-hosted `claude-agent-sdk` and increasing `max_turns` vs. Subagent Isolation), see [Exam Distractors and Look-Alikes](../Cheat-Sheets/Exam-Distractors-and-Lookalikes.md#domain-1-agents--workflows-17).

---

## 9. Active Recall, Flashcards & Teach-Back Prompts

🧠 **Active Recall Check:** Try answering these **before** checking the answer key below.

1. **Flashcard 1:** In `claude-agent-sdk`, what is the exact priority order when multiple `PreToolUse` hooks match the same tool call, and what happens if a hook with `on_failure="block"` times out?
2. **Flashcard 2:** Can `HookMatcher(matcher="...")` match on a file path like `"/etc/passwd"`? Why or why not?
3. **Scenario Prompt:** A healthcare team runs on **Google Vertex AI** inside an isolated Google Cloud `VPC`. They want to deploy a multi-turn agent that enforces compliance before executing patient-record updates. Should they use Claude Managed Agents (`managed-agents-2026-04-01`) or `claude-agent-sdk` with `ClaudeSDKClient`? Why?
4. **Teach-Back Prompt:** Explain in 2–3 plain sentences why a `PostToolUse` hook cannot undo a destructive database write, and what it *should* be used for instead.
5. **Debug Prompt:** A trace shows `stop_reason == "pause_turn"` during a server-side tool execution. What should your application send in the next API call?

### Active Recall Answer Key

1. **Answer 1:** Priority is **`deny` > `defer` > `ask` > `allow`**. If a hook with `on_failure="block"` times out or raises an error, it **fails closed** and blocks tool execution.
2. **Answer 2:** **No.** `HookMatcher` matches **tool names only** (for example `"Bash"` or `"Write"`). To inspect file paths or arguments, read `input_data.get("tool_input", {})` inside your hook function.
3. **Answer 3:** Use **`claude-agent-sdk` with `ClaudeSDKClient`** inside their Google Cloud `VPC`. Claude Managed Agents is unavailable on Google Vertex AI and Microsoft Foundry (it is available only on the `1P` Anthropic API and in Public Preview on Amazon Bedrock via AgentCore Runtime/Gateway).
4. **Answer 4:** `PostToolUse` runs *after* the tool has already executed, so any external side effect has already happened—blocking mutations requires `PreToolUse`. Instead, use `PostToolUse` to audit the call, redact secrets, or trim bloated payloads via `updatedToolOutput` and `additionalContext` before they enter the model's context.
5. **Answer 5:** Send the assistant turn back **unchanged** in `messages` so the server-side tool loop can resume from its exact state. Altering or dropping the assistant turn breaks continuation and can trigger an `HTTP 400` validation error.

---

## 10. Mastery Checklist & Remediation

- [ ] ✅ **Architecture Selection:** I can justify when to use one of the 5 workflow patterns vs. an autonomous agent loop based on predictability, latency, and audit constraints. *(If missed, review [Section 4.1](#41-architecture-and-runtime-selection).)*
- [ ] ✅ **Runtime Parity:** I know Claude Managed Agents (`managed-agents-2026-04-01`) runs on the `1P` Anthropic API and Amazon Bedrock Public Preview (AgentCore Runtime/Gateway). It is unavailable on Google Vertex AI, Microsoft Foundry, and air-gapped custom VPCs, which require self-hosted `claude-agent-sdk`. *(If missed, review [Section 3](#3-core-mental-model-code-driven-workflows-vs-bounded-autonomous-loops) and [Section 4.1](#41-architecture-and-runtime-selection).)*
- [ ] ✅ **SDK & Hook Contract:** I can wire `ClaudeSDKClient`, `allowed_tools`/`disallowed_tools`, `permission_mode`, and `HookMatcher(..., on_failure="block")` using the exact `PreToolUse` (`hookSpecificOutput.permissionDecision`), `PostToolUse`, and `Stop` schemas. *(If missed, review [Section 4.2](#42-agent-sdk-construction-and-hooks) and [Section 5](#5-progressive-worked-examples-python-312).)*
- [ ] ✅ **History & Subagent Rules:** I preserve `ThinkingBlock` signatures verbatim, handle `pause_turn`, isolate subagents with empty initial memory, and spawn independent subagents in parallel. *(If missed, review [Section 4.2](#42-agent-sdk-construction-and-hooks).)*
- [ ] ✅ **Trace Diagnosis:** I can diagnose runaway loops, missing subagent isolation, missing persistent memory, and context-window pollution from a production trace. *(If missed, review [Section 4.3](#43-agent-pattern-diagnosis-isolating-loop-context-and-tooling-defects) and [Section 7](#7-failure-modes--troubleshooting).)*

---

## 11. Sources & Version Notes

*Verified against `RESEARCH/SOURCE-LEDGER.md` and `Exam-Blueprint.md` (`CCDV-F v1.1`) on `2026-12-01`.*

- **Official requirement (`CCDV-F v1.1`):** Domain 1 (`17%`, ~10 scored items) covers `Architecture and Runtime Selection`, `Agent SDK Construction and Hooks`, and `Agent Pattern Diagnosis`; see the [CCDV-F Exam Blueprint](../Exam-Blueprint.md).
- **Officially documented behavior:** Anthropic distinguishes composable workflow patterns from autonomous agents in [Building Effective Agents](https://www.anthropic.com/engineering/building-effective-agents).
- **Officially documented behavior:** The `claude-agent-sdk` (`0.2.x`) package defines `query()`, `ClaudeSDKClient`, `ClaudeAgentOptions`, `HookMatcher`, and the `PreToolUse`, `PostToolUse`, and `Stop` hook contracts in [anthropics/claude-agent-sdk-python](https://github.com/anthropics/claude-agent-sdk-python).
- **Officially documented behavior:** Claude Managed Agents (`managed-agents-2026-04-01`) is available on the `1P` Anthropic API and in Amazon Bedrock Public Preview via AgentCore Runtime/Gateway, and is unavailable on Google Vertex AI and Microsoft Foundry; see [Claude on Amazon Bedrock](https://platform.claude.com/docs/en/build-with-claude/claude-on-amazon-bedrock).
- **Officially documented behavior:** Server-side context editing (`clear_tool_uses_20250919`) and compaction (`compact-2026-01-12` and `compact-2026-09-04`) are documented in [Context Editing & Compaction](https://platform.claude.com/docs/en/build-with-claude/context-editing).
- **Official learning platform:** Applied Claude workflows, Claude Code, and Agent SDK training are available on [Claude Academy](https://academy.claude.com).
- **Engineering best practice:** Production agent systems rely on two-pass multi-file reviews, fail-closed `on_failure="block"` hooks, and flat hub-and-spoke subagent decomposition.
