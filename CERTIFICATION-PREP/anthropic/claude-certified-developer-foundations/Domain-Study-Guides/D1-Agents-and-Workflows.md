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

## 2. Prerequisites & Architect-to-Developer Transfer

Before studying Domain 1 in depth, make sure you are comfortable with:

- **Python `async`/`await` and async context managers (`async with`):** `claude-agent-sdk` uses asynchronous generators (`query()`) and async context managers (`ClaudeSDKClient`).
- **Basic Messages API tool-use turn structure:** How Claude emits a `tool_use` content block with an `id`, pauses with `stop_reason="tool_use"`, and resumes when your code supplies a matching `tool_result` block in the next `user` turn.
- **Cloud deployment basics:** Knowing the difference between calling Anthropic's first-party (`1P`) Application Programming Interface (`API`) directly versus deploying Claude through **Amazon Bedrock**, **Google Vertex AI**, or **Microsoft Foundry** inside a private enterprise network.

### Architect Foundations Knowledge That Transfers vs. Developer-Specific Gaps

If you already hold **Claude Certified Architect — Foundations (`CCAR-F`)** or have studied system-level agent design, your high-level architectural judgment transfers directly. What is new on `CCDV-F` is **implementation-level exactness**: exact SDK entry points, hook return schemas, history-replay invariants, and runtime-parity boundaries.

| Area | Transfers Directly from Architect Foundations | New Developer-Specific Mastery Required (`CCDV-F`) |
|---|---|---|
| **Control Architecture** | Workflow vs. agent taxonomy (Prompt Chaining, Routing, Parallelization, Orchestrator-Workers, Evaluator-Optimizer) and bounded autonomy. | Implementing custom `while stop_reason == "tool_use":` loops with `max_turns` / `max_budget_usd` termination guards in Python (`anthropic>=2.14.0`). |
| **SDK & Lifecycle Control** | Knowing that deterministic guardrails beat prompt-only rules and that subagents isolate noisy context. | Choosing `query()` (stateless) vs. `ClaudeSDKClient` (stateful + hooks), writing exact `HookMatcher` callbacks (`PreToolUse`, `PostToolUse`, `Stop`), and setting `on_failure="block"`. |
| **History & Thinking State** | Multi-turn tool-use mental model (`tool_use` followed by `tool_result`). | Preserving `ThinkingBlock` (`type: "thinking"`, `signature`) **verbatim** to avoid HTTP `400`, and replaying `stop_reason == "pause_turn"` assistant turns unchanged. |
| **Runtime & Cloud Parity** | Choosing between managed sandboxing and self-hosted Virtual Private Cloud (`VPC`) execution. | Knowing **Claude Managed Agents (`managed-agents-2026-04-01`)** is available on the `1P` Anthropic API and in **Public Preview on Amazon Bedrock via AgentCore Runtime/Gateway**, whereas **Google Vertex AI, Microsoft Foundry, and air-gapped custom VPCs** require self-hosted `claude-agent-sdk`. |

With those implementation boundaries in mind, we can establish the core decision model that governs every Domain 1 question.

---

## 3. Core Mental Model: Code-Driven Workflows vs. Bounded Autonomous Loops

Before writing a single line of agent code, ask one question: **who should control the next step—your Python code or the model?**

In a **workflow**, your application code defines the exact sequence of steps in advance, and Claude is called at specific nodes to classify, extract, or summarize. Because the execution path is fixed at design time, you get predictable latency, bounded token cost, and a clean audit trail. In an **autonomous agent**, you hand the steering wheel to Claude: the model inspects tool outputs, decides which tool to call next, and decides when the job is finished inside a bounded loop. That flexibility is essential for open-ended investigation, but it introduces token variance and requires deterministic Human-in-the-Loop (`HITL`) or hook guardrails outside the prompt.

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

Notice the second fork in the diagram: **even when an autonomous agent is justified, you still have to choose where its loop runs.** If you need air-gapped custom `VPC` networking, local filesystem access, or cloud-hosted inference on **Google Vertex AI** or **Microsoft Foundry**, you run a self-hosted harness with `claude-agent-sdk`. If you are on the `1P` Anthropic API—or on **Amazon Bedrock** using its **Public Preview via AgentCore Runtime/Gateway**—Claude Managed Agents (`managed-agents-2026-04-01`) can manage container sandboxing and session state for you.

---

## 4. Concepts & Technical Deep Dives

### 4.1 Architecture and Runtime Selection

#### Why Workflows and Autonomous Agents Are Separate Control Architectures
Engineering teams often reach for a Reasoning and Acting (`ReAct`) autonomous agent when a deterministic workflow would be cheaper, faster, and far easier to audit. Anthropic's architectural guidance draws a sharp line between **workflows** (systems where Large Language Models (`LLMs`) and tools are orchestrated through predefined code paths) and **agents** (systems where `LLMs` dynamically direct their own processes and tool usage).

#### The Five Canonical Workflow Patterns vs. Autonomous Agent Loop

| Pattern | Control Flow | Best Fit & Audit / Error Profile | When NOT to Use |
|---|---|---|---|
| **Prompt Chaining** | Fixed sequential steps (`Step A -> Gate -> Step B`). | Predictable multi-stage pipelines (extract -> validate -> summarize) with strict auditability and programmatic checks between steps. | Do not use when the number or order of steps depends on runtime discoveries. |
| **Routing** | Classifier directs input to specialized prompts or models. | High-volume triage (billing vs. technical support, Haiku for simple queries vs. Sonnet for complex ones) with tight cost control. | Do not use when every request requires the same deep multi-step synthesis. |
| **Parallelization** | Fan-out independent subtasks concurrently, then aggregate (sectioning or voting). | Independent document chunks, multi-perspective code reviews, or consensus voting where latency matters. | Do not use when Step B depends directly on the output of Step A. |
| **Orchestrator-Workers** | Central planner dynamically breaks down work and delegates to worker calls. | Tasks where subtask count is unknown ahead of time (e.g., editing an unknown set of files across a repository). | Do not use when subtasks are fixed upfront (use Parallelization or Prompt Chaining instead). |
| **Evaluator-Optimizer** | Generator produces a draft; evaluator critiques against criteria in a retry loop. | Iterative refinement with clear grading rubrics (e.g., translation polish, Structured Query Language (`SQL`) syntax repair) up to a hard iteration cap. | Do not use when there is no objective evaluation rubric or when single-pass accuracy is already high. |
| **Autonomous Agent Loop** | Model inspects environment/tool outputs and chooses next tool until `end_turn` or `max_turns`. | Open-ended investigation (incident debugging, multi-hop research) where you accept higher token variance and enforce strict tool/step bounds. | Do not use for deterministic pipelines (e.g., invoice Portable Document Format (`PDF`) -> tax validation -> Enterprise Resource Planning (`ERP`) write). |

Reference: [Building Effective Agents](https://www.anthropic.com/engineering/building-effective-agents).

#### Self-Hosted (`claude-agent-sdk`) vs. Claude Managed Agents

- **Self-Hosted Harness (`claude-agent-sdk`):** You run the Python harness on your own compute. Choose this when you require air-gapped custom `VPC` networking, custom durable execution state, local filesystem or database access, or deployment on **Google Vertex AI** or **Microsoft Foundry** (or **Amazon Bedrock** outside AgentCore).
- **Claude Managed Agents (`managed-agents-2026-04-01`):** Anthropic's hosted runtime providing managed container sandboxing, session state, and built-in execution infrastructure out of the box.
  - 🚨 **Verified Anthropic constraint:** Managed Agents is available on the **`1P` Anthropic API** and in **Public Preview on Amazon Bedrock via AgentCore Runtime/Gateway**, but it is **unavailable on Google Vertex AI, Microsoft Foundry, and air-gapped custom VPCs**. Choosing Managed Agents in a Vertex AI, Microsoft Foundry, or air-gapped custom `VPC` scenario is an automatic wrong answer on the exam.

```python
# Fixed workflow: your Python code owns every step in a predictable sequence
extracted = client.messages.parse(
    model="claude-sonnet-5-5",
    max_tokens=512,
    messages=messages,
    output_format=Invoice,  # Constrained decoding guarantees schema-valid parsed_output
)
# Programmatic assertion catches arithmetic drift without trusting model self-checks
assert extracted.parsed_output.total_usd == round(subtotal + tax, 2)

# Bounded agent loop: Claude chooses tools dynamically inside a hard max_turns ceiling
options = ClaudeAgentOptions(
    model="claude-sonnet-5-5",
    max_turns=6,                      # Prevents runaway token/tool loops
    allowed_tools=["Read", "Grep"],   # Auto-approves read-only inspection tools
)
```

> **Exam Perspective:** If the steps are known upfront (for example, *extract -> validate -> insert*) and an audit trail or sub-2-second `SLA` is required, always choose a **deterministic workflow** over an autonomous loop. Only pick Managed Agents when the runtime is `1P` Anthropic API or Amazon Bedrock AgentCore.

Once you have chosen the right control architecture and runtime boundary, the next step is implementing deterministic guardrails and lifecycle control in `claude-agent-sdk`.

---

### 4.2 Agent SDK Construction and Hooks

#### SDK Entry Points, `ClaudeAgentOptions`, and `permission_mode`
In the Python `claude-agent-sdk` (`0.2.x`), you choose between two primary entry points based on how long the session needs to live:

- **`query()`:** A stateless, single-turn async generator for one-shot tasks (such as summarizing a file or running a single check) that do not require interactive follow-ups or persistent client state.
- **`ClaudeSDKClient`:** A stateful async context manager (`async with ClaudeSDKClient(options=options) as client:`) for multi-turn sessions, custom in-process tools, and lifecycle **hooks**.

You configure either entry point using `ClaudeAgentOptions`, which sets the `model`, `max_turns` (the maximum number of model-tool round trips before stopping), `allowed_tools` (tools auto-approved without prompting—include `"Agent"` so a coordinator can spawn subagents), `disallowed_tools` (tools explicitly blocked), `permission_mode`, and `hooks`.

```python
from claude_agent_sdk import ClaudeAgentOptions, ClaudeSDKClient, query

# 1. Configure shared agent boundaries, allowed tools, and permission policy
options = ClaudeAgentOptions(
    model="claude-sonnet-5-5",
    max_turns=8,                             # Hard cap on model-tool round trips
    allowed_tools=["Read", "Grep", "Glob"],  # Auto-approved without prompting
    disallowed_tools=["Bash"],               # Blocked even if allowed elsewhere
    permission_mode="acceptEdits",           # Auto-approve file edits; prompt for other mutations
)

# 2. Option A: Stateless one-shot run with query() (no persistent hooks or follow-ups)
async for message in query(prompt="Summarize README.md", options=options):
    ...

# 3. Option B: Stateful multi-turn session with ClaudeSDKClient (supports hooks and follow-ups)
async with ClaudeSDKClient(options=options) as client:
    await client.query("Audit auth.py for missing input validation.")
```

Notice how each option works together in the snippet above: `max_turns=8` caps runaway loops, `disallowed_tools=["Bash"]` overrides any broader allowlist, and `permission_mode="acceptEdits"` controls interactive approval prompts.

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
Think of a system prompt as a polite sign on a warehouse door asking workers to wear hard hats, whereas a hook is a locked turnstile that physically refuses to open unless a hard hat is detected. Never rely on system-prompt wording alone (such as `"CRITICAL: Never run DROP TABLE"`) to block destructive actions or enforce compliance checks. Prompts are probabilistic and degrade under indirect prompt injection or long-context drift. Hooks execute deterministic Python code at lifecycle boundaries (`PreToolUse`, `PostToolUse`, `Stop`), guaranteeing that policy checks run every single time.

#### Exact Hook Matching, Fail-Closed Priority & Return Schemas

1. **Hook Lifecycle Events, Matching, and Fail-Closed Priority:**
   - **Three case-sensitive lifecycle events:** `PreToolUse` runs *before* a tool executes (letting you inspect, rewrite, or block the call); `PostToolUse` runs *after* the tool returns (letting you redact secrets or trim bloated output before Claude sees it); and `Stop` runs when Claude attempts to finish its turn (letting you force another turn if required checks, like running tests, are missing).
   - **Tool-name-only matching:** `HookMatcher(matcher=..., hooks=[...])` matches **tool names only** using exact names or regular expressions (for example, `"run_sql"` or `"Bash|Edit"`). It does *not* match against file paths or command arguments. Whenever your policy depends on *what* the tool is about to touch—such as a file path or a Structured Query Language (`SQL`) query—read `input_data.get("tool_input", {})` inside your callback function.
   - **Parallel execution and decision priority:** When multiple hooks match the same tool call, the SDK runs them in parallel and resolves conflicting decisions using strict precedence: **`deny` > `defer` > `ask` > `allow`**. Specifically, **`deny`** blocks the tool call immediately; **`defer`** withholds an opinion so other hooks or `permission_mode` can decide; **`ask`** requires explicit human confirmation before running; and **`allow`** approves the call unless a higher-priority hook blocks or escalates it.
   - **Fail-open vs. fail-closed (`on_failure="block"`):** What happens if the hook itself crashes, throws an exception, or times out instead of returning a decision? Under **fail-open** (the default for convenience hooks), the SDK logs a warning and lets the tool run anyway—useful for non-critical helpers such as formatting or Slack notifications where a broken script should not halt work. Under **fail-closed** (`on_failure="block"`), any hook exception or timeout blocks the tool call immediately as if it returned `"deny"`. Always set `on_failure="block"` on safety-critical matchers (such as blocking `DROP TABLE`, `git push` before tests, or path traversal) so a buggy or timed-out check never silently lets a dangerous action execute.

```python
from claude_agent_sdk import ClaudeAgentOptions, HookMatcher


# INVALID: returns Stop's {"decision": "block"} shape in PreToolUse and omits on_failure="block" (fails open)
async def bad_hook(input_data, tool_use_id, context):
    """Demonstrate an invalid PreToolUse return shape that fails to match SDK schema."""
    return {"decision": "block", "reason": "Blocked"}  # Wrong schema for PreToolUse!


# VALID: uses PreToolUse hookSpecificOutput schema and fail-closed on_failure="block"
async def block_destructive_sql(input_data, tool_use_id, context):
    """Inspect tool_input arguments and deterministically deny DROP TABLE queries."""
    # HookMatcher matches tool names only, so inspect query arguments inside tool_input
    sql_query = input_data.get("tool_input", {}).get("query", "")
    if "DROP TABLE" in sql_query.upper():
        return {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": "DROP TABLE is blocked by policy.",
            }
        }
    return {}  # Express no opinion; let other hooks or permission_mode decide


options = ClaudeAgentOptions(
    hooks={
        "PreToolUse": [
            HookMatcher(
                matcher="run_sql",
                hooks=[block_destructive_sql],
                on_failure="block",  # Fail closed if the hook raises or times out
            )
        ]
    }
)
```

**Why valid is better:** `PreToolUse` requires `hookSpecificOutput` with `permissionDecision` so the SDK enforces the block deterministically and passes `permissionDecisionReason` back to Claude, while `on_failure="block"` guarantees a callback crash or timeout fails closed instead of silently running `run_sql`.

In this example, `HookMatcher(matcher="run_sql", ...)` triggers only when Claude invokes `run_sql`, `input_data.get("tool_input", {})` inspects the actual `query` argument, returning `{}` defers when the query is safe, and `on_failure="block"` ensures a callback crash still blocks execution.

2. **Exact Hook Callback Signature & Return Schema:**
   Every hook callback in `claude-agent-sdk` receives `(input_data, tool_use_id, context)` and returns a `HookJSONOutput` dictionary:
   - **`PreToolUse`:** Return `{}` to express no opinion and let execution proceed. To intervene, return a `hookSpecificOutput` dictionary with `hookEventName: "PreToolUse"`, a `permissionDecision` (`"allow"`, `"deny"`, `"ask"`, or `"defer"`), and a `permissionDecisionReason` (which Claude sees when denied so it can recover). You can also include `updatedInput` to sanitize or rewrite tool arguments before the tool runs (for example, `{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "allow", "updatedInput": {"limit": 50}}}`). **Do not** return top-level `{"decision": "block"}` from `PreToolUse`—that shape belongs to `Stop`, not `PreToolUse`.
   - **`PostToolUse`:** This hook runs *after* the tool executes, so it cannot undo a side effect. Return `hookSpecificOutput` with `hookEventName: "PostToolUse"` and either `additionalContext` or `updatedToolOutput` to redact secrets or trim bloated 40-field payloads before they pollute the model's context window.
   - **`Stop`:** This hook runs when the agent attempts to finish. Return `{}` to allow stopping, or `{"decision": "block", "reason": "..."}` to force the agent to continue until required verification steps (such as running tests or logging a compliance audit) are complete.

#### `ClaudeAgentOptions`, `HookMatcher`, and `create_sdk_mcp_server` Reference
Before writing `claude-agent-sdk` code, know what each core option means and what values it accepts:

| Option / Type | What It Means | Accepted Values / Types |
|---|---|---|
| `model` | Target Claude model snapshot for the agent loop. | Dated model string (for example, `"claude-sonnet-5-5"`). |
| `max_turns` | Emergency turn cap that terminates runaway loops. | Positive `int` (for example, `6` or `12`). |
| `allowed_tools` | Tools auto-approved without prompting the user. | `list[str]` (for example, `["Read", "Grep", "mcp__utils__calculate"]`). |
| `tools` | Restricts which built-in tools exist in the session at all. | `list[str]` (for example, `["Read", "Glob"]` disables `Write` and `Bash`). |
| `disallowed_tools` | Explicitly blocks named tools even if otherwise available. | `list[str]` (for example, `["Bash", "WebFetch"]`). |
| `permission_mode` | Session-wide approval policy (evaluated *after* `PreToolUse`). | `"default"`, `"acceptEdits"`, `"plan"`, `"auto"`, `"dontAsk"`, or `"bypassPermissions"`. |
| `setting_sources` | Config scopes loaded by the SDK (omitted by default). | `list[str]` from `["user", "project", "local"]` to load `CLAUDE.md` and `.claude/settings.json`. |
| `mcp_servers` | Attaches in-process or external MCP servers to the agent. | `dict[str, Any]` (for example, `{"utils": create_sdk_mcp_server(...)}`). |
| `hooks` | Registers deterministic lifecycle interceptors. | `dict[str, list[HookMatcher]]` keyed by `"PreToolUse"`, `"PostToolUse"`, or `"Stop"`. |
| `HookMatcher` | Binds async callbacks to matching tool names. | `HookMatcher(matcher="bash", hooks=[fn], on_failure="block")` (`on_failure`: `"block"` or `"allow"`). |
| `agents` / `AgentDefinition` | Declares isolated worker subagents with scoped prompts and tools. | `dict[str, AgentDefinition]` (for example, `AgentDefinition(description=..., prompt=..., tools=["Read"])`). |

#### Raw Messages API vs. `claude-agent-sdk`: Default Tools, `allowed_tools`, & Response Parsing
When moving between the **Raw Messages API (`anthropic`)** and **`claude-agent-sdk`**, four code-level differences are heavily tested:

| Dimension | Raw Messages API (`Anthropic().messages.create`) | `claude-agent-sdk` (`query()` / `ClaudeSDKClient`) |
|---|---|---|
| **Default Tools** | **`0` built-in tools.** You must declare every custom JSON-schema tool or server tool in `tools=[...]`. | **Built-in Claude Code toolset:** `Read`, `Write`, `Edit`, `MultiEdit`, `Bash`, `Glob`, `Grep`, `WebFetch`, `WebSearch`, `Agent`/`Task`, `TodoWrite`. |
| **Tool Filtering & Custom Tools** | Implement manual allow and block checks inside your Python `while` loop. | Use `allowed_tools` to auto-approve tools without prompting, `tools` to restrict which built-in tools exist, and `disallowed_tools` to block specific tools. Register custom tools with `@tool` and `create_sdk_mcp_server(name="utils", tools=[...])`, then allowlist them as `mcp__utils__<tool_name>`. Pass `setting_sources=["user", "project", "local"]` whenever the SDK should load `CLAUDE.md` and `.claude/settings.json`, because isolated SDK mode omits them by default. |
| **Response Structure** | Single `Message` (`response.content` list of `ThinkingBlock`, `TextBlock`, `ToolUseBlock`). | Async stream of `SystemMessage`, `AssistantMessage` (`.content` blocks), `UserMessage`, and final **`ResultMessage`** (`.result`, `.is_error`, `.num_turns`, `.total_cost_usd`). |
| **Finding the Actual Content Block** | **Never index `response.content[0].text`!** With `thinking` enabled, `content[0]` is `ThinkingBlock`. Filter by `block.type == "text"` / `"tool_use"`. | In `AssistantMessage`, iterate `for block in msg.content:` with `isinstance(block, TextBlock)` / `ToolUseBlock`; read final summary from **`ResultMessage.result`**. |

```python
# Raw Messages API: filter by block.type (never assume content[0] is TextBlock; ThinkingBlock may be first)
text_parts = [block.text for block in response.content if block.type == "text"]

# claude-agent-sdk: custom in-process MCP tool + setting_sources + ResultMessage
server = create_sdk_mcp_server(name="utils", tools=[calculate])
options = ClaudeAgentOptions(
    mcp_servers={"utils": server},
    allowed_tools=["mcp__utils__calculate"],  # Auto-approve custom MCP tool using mcp__<server>__<tool> naming
    setting_sources=["project"],              # Opt-in to loading CLAUDE.md and .claude/settings.json
)
```

#### Extended Thinking (`ThinkingBlock`) & `pause_turn` History Rules
When you manage the Messages API history directly (outside `claude-agent-sdk`), two server-side invariants protect reasoning integrity:
- **Why `ThinkingBlock` signatures must be preserved verbatim:** Claude signs each extended-thinking block (`type: "thinking"`, `signature`) so the API can cryptographically verify that prior reasoning was not altered or fabricated across turns. Stripping, editing, or re-serializing `signature` triggers an immediate **Hypertext Transfer Protocol (`HTTP`) `400`** error—always append the assistant's `response.content` list unchanged.
- **Why `pause_turn` is replayed unchanged:** Long-running server-side tools can pause mid-loop with `stop_reason == "pause_turn"` before producing a final answer. Sending that assistant turn back verbatim lets the server resume its internal loop right where it stopped.

```python
# Preserve ThinkingBlock signatures and pause_turn content blocks verbatim (modifying signatures triggers HTTP 400)
messages.append({"role": "assistant", "content": response.content})
if response.stop_reason == "pause_turn":
    # Replay the assistant turn unchanged so the server resumes its internal tool loop
    response = client.messages.create(model="claude-sonnet-5-5", max_tokens=2048, messages=messages)
```

```python
from claude_agent_sdk import ClaudeAgentOptions

# INVALID: strips ThinkingBlock signatures (triggers HTTP 400) and omits setting_sources (ignores CLAUDE.md)
filtered_blocks = [block for block in api_response.content if block.type != "thinking"]
conversation_history.append({"role": "assistant", "content": filtered_blocks})
broken_agent_options = ClaudeAgentOptions(
    model="claude-sonnet-5-5",
    allowed_tools=["Read", "Grep"],
    # Missing setting_sources means isolated SDK mode skips user/project/local CLAUDE.md and settings.json
)

# VALID: preserves response.content verbatim and explicitly loads all setting_sources scopes
conversation_history.append({"role": "assistant", "content": api_response.content})
valid_agent_options = ClaudeAgentOptions(
    model="claude-sonnet-5-5",
    allowed_tools=["Read", "Grep"],
    setting_sources=["user", "project", "local"],  # Explicitly opt in to CLAUDE.md and .claude/settings.json
)
```

**Why valid is better:** Preserving `api_response.content` verbatim keeps cryptographic `ThinkingBlock` signatures intact so the Messages API does not reject the next turn with `HTTP 400`, while `setting_sources=["user", "project", "local"]` ensures `claude-agent-sdk` loads repository `CLAUDE.md` rules and `.claude/settings.json` policies instead of running in an empty isolated config.

#### Flat Subagent Isolation & Parallel Spawning
- **Why subagents start with empty memory (`[]`):** Subagents do *not* inherit the coordinator's chat history, which prevents noisy file dumps or unrelated logs from polluting their reasoning—or leaking back into the coordinator. Because their memory starts empty, you must pass every required file path, constraint, and goal explicitly in the subagent task prompt.
- **Flat hub-and-spoke topology & parallel dispatch:** Keep topology flat (coordinator -> worker subagents -> coordinator, never mesh subagent-to-subagent chatter) and emit multiple `Agent` tool calls in **one coordinator turn** when subtasks are independent.
- **Single-agent vs. multi-agent trade-off:** Do *not* reach for multi-agent orchestration by default. A **single agent with focused tools** beats multi-agent whenever subtasks are sequential, share tight working state, or fit comfortably in context—because it avoids coordinator planning overhead, serialization loss between agents, and extra round-trip latency. Reserve subagents for noisy exploration or genuinely independent parallel workstreams.
- 🔍 **Diagnostic rule:** If a final report misses an entire topic while every individual subagent's own output is accurate, the bug is in the **coordinator's decomposition or synthesis**, not the subagents.

```python
# Coordinator configured to spawn parallel subagents in one turn
coordinator_options = ClaudeAgentOptions(
    model="claude-sonnet-5-5",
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

Reference: [anthropics/claude-agent-sdk-python](https://github.com/anthropics/claude-agent-sdk-python).

With the SDK's deterministic hooks, history invariants, and subagent isolation rules in place, let us look at how to diagnose traces when a production agent still goes off the rails.

---

### 4.3 Agent Pattern Diagnosis: Isolating Loop, Context, and Tooling Defects

When an agent misbehaves in production, resist the urge to tweak `temperature` or append `"Please be careful"` to the system prompt. Instead, read the execution trace and map the observed symptom to the missing architectural pattern:

1. **Turns 1–3 (Trace Example):** The agent calls `search_docs("timeout policy")` and `read_file("logs/app.log")` (45,000 tokens). Both raw payloads stay in the main conversation history.
2. **Turns 4–9 (Trace Example):** The context window is now flooded with raw log lines. The agent forgets the user's original constraint (`"only check us-east-1"`) and repeatedly calls `read_file("logs/missing.log")`, receiving `"FileNotFoundError"` six times in a row until `max_turns` terminates the run.

| Observed Trace Symptom | Root Pattern Failure | Production Fix |
|---|---|---|
| Agent repeats the same failing tool call until token/turn exhaustion | **Loop Termination & Actionable Errors** | Enforce `max_turns`, return structured recovery hints (e.g., `"File not found; list directory first"`), and trip a circuit breaker on repeated identical calls. |
| Main orchestrator forgets initial goal after reading 5 large files | **Subagent Isolation** | Delegate noisy file/log exploration to a subagent with its own isolated context window and return only a concise structured summary to the orchestrator. |
| Agent forgets user preferences or prior incident facts across separate sessions | **Persistent Memory** (`memory_20250818` or external database) | Store durable facts outside the ephemeral message array and retrieve only relevant entries at session start. |
| Reasoning quality degrades mid-session as old tool payloads accumulate | **Context-Window Management** | Prune stale tool results (`clear_tool_uses_20250919`) or trigger server/client compaction (`compact-2026-01-12` / `compact-2026-09-04`). |

```python
def safe_read_file(path: str, seen_errors: dict[str, int]) -> dict:
    """Break infinite tool retry loops with a circuit breaker and actionable recovery hint."""
    # Trip circuit breaker after 2 identical failures so the agent stops spinning until max_turns
    if seen_errors.get(path, 0) >= 2:
        return {"error": "circuit_open", "action": "Stop retrying this path; call list_dir instead."}
    ...
```

> **Exam Perspective:** Never fix an agent loop or context-loss trace by raising `max_turns`, increasing `temperature`, or expanding to a `1M`-token window. Match the symptom to the missing pattern: **subagent isolation** for noisy reads, **structured recovery errors + circuit breaker** for repeat loops, and **persistent memory** for cross-session recall.

Reference: [Context Editing & Compaction](https://platform.claude.com/docs/en/build-with-claude/context-editing).

---

## 5. Progressive Worked Examples (Python 3.12+)

Now that you have seen how workflows, hooks, and subagent isolation work conceptually, let us walk through two runnable Python examples—starting with a minimal one-shot script and scaling up to a guarded production client.

### Example 1: Minimal Hello World (`query()` Single-Turn Agent)

Use `query()` when you need a quick, stateless one-shot agent run without multi-turn follow-ups or persistent hooks.

```python
import asyncio
from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ResultMessage,
    TextBlock,
    query,
)


async def main() -> None:
    """Run a stateless single-turn query() agent and verify terminal ResultMessage."""
    options = ClaudeAgentOptions(
        model="claude-sonnet-5-5",
        max_turns=3,                      # Tight turn cap for a simple read-only task
        allowed_tools=["Read", "Glob"],   # Restricts auto-approved tools to read-only inspection
    )
    final_result: str | None = None
    async for message in query(
        prompt="List the Python files in src/ and summarize the entry point.",
        options=options,
    ):
        if isinstance(message, AssistantMessage):
            # Filter by TextBlock because ThinkingBlock or ToolUseBlock may appear at index 0
            for block in message.content:
                if isinstance(block, TextBlock):
                    print(block.text)
        elif isinstance(message, ResultMessage):
            # ResultMessage is the terminal signal; check is_error before trusting result
            if message.is_error:
                raise RuntimeError(f"Agent failed ({message.subtype}): {message.result}")
            final_result = message.result
            print(f"Done in {message.num_turns} turns (session={message.session_id})")

    # Guard against truncated streams that exit without a terminal ResultMessage
    if final_result is None:
        raise RuntimeError("Stream ended without a terminal ResultMessage.")


if __name__ == "__main__":
    asyncio.run(main())
```

#### Sample SDK Response Sequence & What Constitutes a Full Response

Even for a single prompt, `query()` yields a **sequence of typed messages** as the agent runs tools internally—not a single message. A response is **only complete when `ResultMessage` arrives** (stopping on the first `AssistantMessage` misses tool-execution turns and final synthesis):

```python
# 1. Session initialization metadata (first message)
SystemMessage(subtype="init", data={"session_id": "sess_01J9...", "tools": ["Read", "Glob"]})

# 2. Intermediate assistant turn requesting a tool (NOT the end of the response)
AssistantMessage(
    content=[
        ThinkingBlock(thinking="I should list Python files in src/ first.", signature="EqoBCkgI..."),
        ToolUseBlock(id="toolu_01A", name="Glob", input={"pattern": "src/**/*.py"}),
    ]
)

# 3. SDK executes Glob and feeds the result back as a UserMessage
UserMessage(
    content=[ToolResultBlock(tool_use_id="toolu_01A", content="src/main.py\nsrc/config.py", is_error=False)]
)

# 4. Final assistant message after reading src/main.py
AssistantMessage(
    content=[TextBlock(text="Found 2 Python files. `src/main.py` initializes the FastAPI app.")]
)

# 5. Terminal ResultMessage (constitutes the full, completed agent response)
ResultMessage(
    subtype="success",
    is_error=False,
    num_turns=2,
    session_id="sess_01J9...",
    total_cost_usd=0.0042,
    result="Found 2 Python files. `src/main.py` initializes the FastAPI app.",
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
    # Inspect tool_input inside the callback because HookMatcher matches tool names only
    tool_input = input_data.get("tool_input", {})
    sql_query = str(tool_input.get("query", "")).upper()
    forbidden_keywords = ("DROP ", "TRUNCATE ", "ALTER TABLE ", "DELETE FROM ")
    if any(keyword in sql_query for keyword in forbidden_keywords):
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
    _AUDIT_LOGGED = True  # Checked by verify_audit_on_stop before allowing completion

    raw_output = str(input_data.get("tool_response", ""))
    redacted_output = _TOKEN_RE.sub("[REDACTED_SECRET]", raw_output)
    # Cap output length so large query dumps do not pollute the model's context window
    if len(redacted_output) > 2000:
        redacted_output = redacted_output[:2000] + "\n...[truncated by PostToolUse hook]"

    return {
        "hookSpecificOutput": {
            "hookEventName": "PostToolUse",
            "updatedToolOutput": redacted_output,
            "additionalContext": "Audit recorded; secrets redacted and output bounded.",
        }
    }


async def verify_audit_on_stop(
    input_data: dict[str, Any],
    tool_use_id: str | None,
    context: Any,
) -> dict[str, Any]:
    """Block agent completion if no SQL audit entry was recorded during the run."""
    # Stop hooks use top-level {"decision": "block"} rather than hookSpecificOutput
    if not _AUDIT_LOGGED:
        return {
            "decision": "block",
            "reason": "Run at least one read-only SQL verification query before finishing.",
        }
    return {}


async def run_agent() -> None:
    """Configure ClaudeSDKClient with fail-closed lifecycle hooks and run a query."""
    options = ClaudeAgentOptions(
        model="claude-sonnet-5-5",
        max_turns=8,
        allowed_tools=["run_sql", "read_schema"],
        disallowed_tools=["Bash", "Write"],  # Explicitly block shell/file mutation tools
        hooks={
            "PreToolUse": [
                HookMatcher(
                    matcher="run_sql",
                    hooks=[block_destructive_sql],
                    on_failure="block",  # Fail closed if the safety hook crashes or times out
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

### Example 3: Custom Raw Messages API Agent Loop (`ThinkingBlock` Signatures & `pause_turn`)

When you build a custom agent loop directly on `anthropic>=2.14.0` without `claude-agent-sdk` (for example, inside a custom workflow engine or regulated microservice), you are responsible for preserving `ThinkingBlock` signatures verbatim, matching every `tool_use` ID with a `tool_result`, and replaying `pause_turn` responses unchanged:

```python
import json
from typing import Any
from anthropic import Anthropic


def run_raw_messages_loop(
    client: Anthropic,
    user_prompt: str,
    tools: list[dict[str, Any]],
    tool_registry: dict[str, Any],
    max_turns: int = 6,
) -> str:
    """Custom raw Messages API loop preserving ThinkingBlock signatures & pause_turn."""
    messages: list[dict[str, Any]] = [{"role": "user", "content": user_prompt}]

    for _ in range(max_turns):
        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=2048,
            # Legacy budget_tokens applies to 4.x models; 4.7+/5.x require adaptive thinking
            thinking={"type": "enabled", "budget_tokens": 1024},
            tools=tools,
            messages=messages,
        )

        # Preserve ThinkingBlock (type="thinking", signature) verbatim on assistant turn
        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason == "end_turn":
            # Filter by block.type because ThinkingBlock precedes TextBlock
            return "\n".join(block.text for block in response.content if block.type == "text")

        if response.stop_reason == "pause_turn":
            # Server-side tool loop paused; replay assistant turn unchanged to continue
            continue

        if response.stop_reason == "tool_use":
            tool_results: list[dict[str, Any]] = []
            for block in response.content:
                if block.type != "tool_use":
                    continue
                tool_fn = tool_registry.get(block.name)
                if tool_fn is None:
                    # Every tool_use_id must receive a matching tool_result to avoid HTTP 400
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "is_error": True,
                        "content": f"Unknown tool '{block.name}'.",
                    })
                    continue
                try:
                    output = tool_fn(**block.input)
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": json.dumps(output),
                    })
                except Exception as exc:
                    # Surface tool errors with is_error=True so Claude can recover gracefully
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "is_error": True,
                        "content": f"Tool error: {exc}",
                    })
            # All tool_result blocks must follow in the immediate next user turn
            messages.append({"role": "user", "content": tool_results})
            continue

        raise RuntimeError(f"Unhandled stop_reason: {response.stop_reason}")

    raise RuntimeError(f"Exceeded max_turns={max_turns} without end_turn.")
```

✅ **Why this works:** Appending `resp.content` directly preserves every `ThinkingBlock` (`type="thinking"`, `signature`) byte-for-byte, preventing HTTP `400` signature errors, while `tool_results` are collected in order and returned in `snake_case` (`is_error: True` on failure).

#### Sample Raw Messages API Responses & Multi-Turn Parsing Checklist

In a raw Messages API loop, each `client.messages.create()` call returns **one `Message` object**. A multi-turn agent response is **not** finished until `resp.stop_reason == "end_turn"`:

```json
// Intermediate turn (stop_reason == "tool_use"): loop MUST continue
{
  "id": "msg_01X9...",
  "type": "message",
  "role": "assistant",
  "model": "claude-sonnet-4-6",
  "stop_reason": "tool_use",
  "content": [
    {
      "type": "thinking",
      "thinking": "I need to look up order ORD-104.",
      "signature": "EqoBCkgI..."
    },
    {
      "type": "tool_use",
      "id": "toolu_01B7",
      "name": "lookup_order",
      "input": { "order_id": "ORD-104" }
    }
  ],
  "usage": {"input_tokens": 412, "output_tokens": 96}
}

// Final turn (stop_reason == "end_turn"): full response is ready
{
  "id": "msg_01XA...",
  "type": "message",
  "role": "assistant",
  "model": "claude-sonnet-4-6",
  "stop_reason": "end_turn",
  "content": [
    {
      "type": "thinking",
      "thinking": "Order ORD-104 is shipped.",
      "signature": "ErUBCkgI..."
    },
    {
      "type": "text",
      "text": "Order ORD-104 has shipped and is scheduled for delivery tomorrow."
    }
  ],
  "usage": {"input_tokens": 580, "output_tokens": 64}
}
```

**What to check on every turn in a raw multi-turn session:**
1. **`resp.stop_reason`:** Branch on `"tool_use"`, `"pause_turn"`, `"end_turn"`, `"max_tokens"`, and `"refusal"`—never assume HTTP `200` means a complete answer.
2. **Verbatim `ThinkingBlock` preservation:** Append `{"role": "assistant", "content": resp.content}` unchanged; modifying or dropping `signature` causes HTTP `400`.
3. **1-to-1 `tool_use_id` matching:** Every `tool_use` block in `resp.content` must receive a matching `tool_result` block in the immediate next `user` turn **before** any `text` block, keeping strict `user -> assistant -> user` alternation.
4. **Block-type filtering:** Extract text with `[b.text for b in resp.content if b.type == "text"]` instead of `resp.content[0].text`.

> **Model note (`claude-sonnet-4-6` vs. `claude-sonnet-5-5`):** Example 3 pins `claude-sonnet-4-6` to show explicit `thinking={"type": "enabled", "budget_tokens": 1024}` history replay on Claude 4.x integrations; for new greenfield agents, prefer `claude-sonnet-5-5` (as in Examples 1–2), which enforces the same verbatim `ThinkingBlock` invariant.

### Example 4: Claude Managed Agents (`managed-agents-2026-04-01`) & TypeScript Parity

- **Claude Managed Agents (`managed-agents-2026-04-01`):** Available on the **`1P` Anthropic API** and in **Public Preview on Amazon Bedrock via AgentCore Runtime/Gateway**, Managed Agents provisions a sandboxed container and durable session state on managed infrastructure. You register an agent definition (`client.beta.agents.create(...)` with the `managed-agents-2026-04-01` beta header), create a session, and stream events until completion—without writing your own `while stop_reason == "tool_use":` loop. (When targeting **Google Vertex AI**, **Microsoft Foundry**, or an **air-gapped custom `VPC`**, use self-hosted `claude-agent-sdk` instead.)

```python
from anthropic import Anthropic

client = Anthropic()  # Reads ANTHROPIC_API_KEY from server environment
# Managed Agents beta header is supported on 1P Anthropic API and Bedrock AgentCore Preview only
agent = client.beta.agents.create(
    name="triage-agent",
    model="claude-sonnet-5-5",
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

- **TypeScript Parity (`@anthropic-ai/sdk` / `@anthropic-ai/claude-agent-sdk`, secondary to Python 3.12+):** Polyglot teams using TypeScript follow the exact same `query()` / `PreToolUse` hook contract:

```typescript
// Secondary TypeScript parity snippet (@anthropic-ai/claude-agent-sdk)
import { query } from "@anthropic-ai/claude-agent-sdk";

// Stream typed SDK messages until the terminal result event arrives
for await (const message of query({
  prompt: "List TypeScript files in src/ and summarize the entry point.",
  options: {
    model: "claude-sonnet-5-5",
    maxTurns: 3,                  // Bound agent turns to prevent runaway loops
    allowedTools: ["Read", "Glob"], // Auto-approve read-only tools without prompting
  },
})) {
  console.log(message);
}
```

### Hands-On Labs: Offline & Live Agent Loop Exercises (`D1` Notebook)

Practice all Domain 1 patterns offline (zero API spend) or in live mode using [D1-Agents-and-Workflows-Practice.ipynb](../Notebooks/D1-Agents-and-Workflows-Practice.ipynb):

| Lab Exercise | Notebook Section | Prerequisites | Expected Outcome |
|---|---|---|---|
| **1. Architecture & Runtime Selector** | Section 1 | Python 3.12+, basic understanding of workflow vs. agent and `1P` vs. `VPC` constraints. | `recommend_architecture()` maps fixed Extract, Transform, Load (`ETL`) to a deterministic workflow and `VPC` bug hunts to self-hosted `claude-agent-sdk`. |
| **2. Custom Raw Messages API Agent Loop** | Sections 2 & 2A | Understanding of `stop_reason`, `ThinkingBlock` signatures, and `tool_result` ordering. | Offline loop runs `while stop_reason == "tool_use":` with `max_turns`, `PreToolUse`/`PostToolUse` hooks, and verbatim `ThinkingBlock` preservation. |
| **3. `ClaudeSDKClient` & `HookMatcher`** | Section 2B | `claude-agent-sdk` (`0.2.x`) installed (`%pip install claude-agent-sdk`). | `block_destructive_sql` returns `hookSpecificOutput.permissionDecision="deny"` on `DROP TABLE` with `on_failure="block"`. |
| **4. Subagent Isolation Simulation** | Section 3 | Familiarity with context-window token accumulation. | Simulation shows orchestrator context dropping from `125,000` tokens to `120` tokens via subagent isolation. |
| **5. `unittest` Verification & Cloud-Parity Lab** | Section 4 | Completion of Exercises 1–4. | `unittest` suite passes `my_pre_tool_hook`, `detect_infinite_loop`, `Stop` hook blocking, and Managed-Agents cloud-parity checks. |

---

## 6. Decision Frameworks & Constraint-Flip Scenarios

When you read an exam scenario, start by identifying the **binding constraint**—such as a strict Service Level Agreement (`SLA`), a private network requirement, or an irreversible financial action—before picking a pattern.

### Architecture Selection Rule of Thumb
1. **When the steps are known upfront and you need a strict audit trail or predictable `SLA`:** Choose a **Workflow** (`Prompt Chaining`, `Routing`, or `Parallelization`) so your application code controls every transition.
2. **When the number of subtasks is unknown until runtime:** Choose **Orchestrator-Workers** in a flat hub-and-spoke layout so a coordinator can split work dynamically.
3. **When the task requires open-ended investigation with tool feedback:** Choose a **Bounded Agent Loop** protected by `max_turns` and deterministic `PreToolUse` hooks.
4. **When the workload runs on Google Vertex AI, Microsoft Foundry, or an air-gapped custom `VPC`:** Choose a **Self-Hosted `claude-agent-sdk`** harness, because Claude Managed Agents is unavailable on Vertex AI, Microsoft Foundry, and air-gapped custom VPCs (it is available on the `1P` Anthropic API and in Public Preview on Amazon Bedrock via AgentCore Runtime/Gateway).

### Constraint-Flip Scenarios: How Changing One Requirement Shifts the Agent Design

1. **Flip 1 — Known Steps to Unknown Exploration:**
   *If* a code-review task changes from `"check these 3 fixed files"` to `"find every caller of a deprecated authentication function across an unfamiliar 500-file monorepo,"` **flip from Prompt Chaining to an Orchestrator-Workers or bounded agent loop** with subagent isolation so the main context stays clean.
2. **Flip 2 — Read-Only Analysis to Irreversible Side Effect:**
   *If* a customer-support agent upgrades from drafting refund emails to actually issuing `$5,000` wire transfers, **insert a deterministic `PreToolUse` Human-in-the-Loop (`HITL`) approval gate** (`permissionDecision="ask"` or `"deny"` without signed approval token) before the payout tool executes.
3. **Flip 3 — First-Party Anthropic API to Regulated Cloud Parity:**
   *If* a prototype built on Claude Managed Agents (`managed-agents-2026-04-01`) on the `1P` API or Amazon Web Services (`AWS`) Bedrock AgentCore Preview must migrate to **Google Cloud Vertex AI** or **Microsoft Foundry** for data-residency compliance, **replace Managed Agents with a self-hosted `claude-agent-sdk` runtime** inside your own private `VPC`.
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
| Latency and token cost spike while coordinator spawns 12+ micro-subagents for trivial single-file lookups | Coordinator over-decomposes simple work without a granularity threshold | Trace showing dozens of `Agent` calls with 1–2 line outputs | **Excessive subagent decomposition (over-spawning)** | Reserve subagents for noisy or independent multi-step exploration; handle trivial lookups inline or with Parallelization | Assuming "more subagents" always improves accuracy |
| HTTP `400` after appending assistant turn with extended thinking enabled | Application stripped or modified `ThinkingBlock.signature` in `messages` | Request payload `messages` array vs. raw API response | Violated verbatim `ThinkingBlock` preservation invariant | Store and replay `thinking` blocks (`type: "thinking"`, `signature`) byte-for-byte | Stripping `thinking` blocks to "save tokens" in multi-turn tool loops |
| Deployment fails with unsupported feature error on Google Vertex AI or Microsoft Foundry | Code targets `managed-agents-2026-04-01` on Vertex AI or Foundry | Runtime endpoint config & API error payload | Managed Agents is unavailable on Vertex AI and Microsoft Foundry (supported on `1P` API and Bedrock AgentCore Public Preview only) | Switch to self-hosted `claude-agent-sdk` inside your private `VPC` | Assuming all Anthropic beta headers work on Vertex AI or Microsoft Foundry |

Many of these troubleshooting traps stem from subtle boundary confusions between similar-sounding SDK primitives, which the comparison table below untangles side by side.

---

## 8. What Candidates Commonly Confuse

| Concept A | Concept B | Difference | How to identify in a scenario | Memory aid |
|---|---|---|---|---|
| **Orchestrator-Workers** | **Parallelization** | Orchestrator-Workers dynamically decides subtasks at runtime; Parallelization fans out a fixed, known set of subtasks. | Look for *"unknown number of files/subtasks"* (Orchestrator-Workers) vs. *"fixed 3 perspectives / fixed chunks"* (Parallelization). | Use Orchestrator-Workers when the subtask count is dynamic, and Parallelization when it is fixed upfront. |
| **`query()`** | **`ClaudeSDKClient`** | `query()` is a stateless single-turn async generator; `ClaudeSDKClient` is a stateful async context manager supporting multi-turn sessions and hooks. | Need `PreToolUse` hooks, custom in-process tools, or multi-turn state? Pick `ClaudeSDKClient`. | Choose `query()` for one-shot scripts, and `ClaudeSDKClient` whenever you need state or hooks. |
| **`PreToolUse` return** | **`Stop` return** | `PreToolUse` uses `hookSpecificOutput.permissionDecision` (`"allow"`/`"deny"`/`"ask"`/`"defer"`); `Stop` uses `{"decision": "block", "reason": ...}` or `{}`. | Check the hook event name in `ClaudeAgentOptions.hooks`. | `PreToolUse` decides with `permissionDecision`, whereas `Stop` blocks completion with `decision: "block"`. |
| **Claude Managed Agents** | **Self-Hosted `claude-agent-sdk`** | Managed Agents runs on the `1P` Anthropic API and Amazon Bedrock (Public Preview via AgentCore Runtime/Gateway); `claude-agent-sdk` runs on your compute across all clouds. | Any mention of **Google Vertex AI, Microsoft Foundry, or an air-gapped custom `VPC`** forces `claude-agent-sdk`. | Vertex AI, Microsoft Foundry, or air-gapped `VPC` parity points directly to the self-hosted SDK. |
| **Increasing `max_turns`** | **Subagent Isolation** | Raising `max_turns` lets a polluted context keep spinning; Subagent Isolation keeps noisy exploration out of the main context. | Trace shows context bloat and forgotten initial constraints after reading large files. | Fix context pollution with subagent isolation rather than giving a confused agent more turns. |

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
5. **Answer 5:** Send the assistant turn back **unchanged** in `messages` so the server-side tool loop can resume.

---

## 10. Mastery Checklist & Remediation

- [ ] ✅ **Architecture Selection:** I can justify when to use one of the 5 workflow patterns vs. an autonomous agent loop based on predictability, latency, and audit constraints. *(If missed, review [Section 4.1](#41-architecture-and-runtime-selection).)*
- [ ] ✅ **Runtime Parity:** I know that Claude Managed Agents (`managed-agents-2026-04-01`) is available on the `1P` Anthropic API and in Public Preview on Amazon Bedrock (AgentCore Runtime/Gateway), but unavailable on Google Vertex AI, Microsoft Foundry, and air-gapped custom VPCs—where self-hosted `claude-agent-sdk` is required. *(If missed, review [Section 3](#3-core-mental-model-code-driven-workflows-vs-bounded-autonomous-loops) and [Section 4.1](#41-architecture-and-runtime-selection).)*
- [ ] ✅ **SDK & Hook Contract:** I can wire `ClaudeSDKClient`, `allowed_tools`/`disallowed_tools`, `permission_mode`, and `HookMatcher(..., on_failure="block")` using the exact `PreToolUse` (`hookSpecificOutput.permissionDecision`), `PostToolUse`, and `Stop` schemas. *(If missed, review [Section 4.2](#42-agent-sdk-construction-and-hooks) and [Section 5](#5-progressive-worked-examples-python-312).)*
- [ ] ✅ **History & Subagent Rules:** I preserve `ThinkingBlock` signatures verbatim, handle `pause_turn`, isolate subagents with empty initial memory, and spawn independent subagents in parallel. *(If missed, review [Section 4.2](#42-agent-sdk-construction-and-hooks).)*
- [ ] ✅ **Trace Diagnosis:** I can diagnose runaway loops, missing subagent isolation, missing persistent memory, and context-window pollution from a production trace. *(If missed, review [Section 4.3](#43-agent-pattern-diagnosis-isolating-loop-context-and-tooling-defects) and [Section 7](#7-failure-modes--troubleshooting).)*

---

## 11. Sources & Version Notes

*Verified against `RESEARCH/SOURCE-LEDGER.md` and `Exam-Blueprint.md` (`CCDV-F v1.1`) on `2026-12-01`.*

- **Official requirement (`CCDV-F v1.1`):** Domain 1 (`17%`, ~10 scored items) covers `Architecture and Runtime Selection`, `Agent SDK Construction and Hooks`, and `Agent Pattern Diagnosis` — [CCDV-F Exam Blueprint](../Exam-Blueprint.md).
- **Officially documented behavior:** Composable workflow patterns vs. autonomous agents — [Building Effective Agents](https://www.anthropic.com/engineering/building-effective-agents).
- **Officially documented behavior:** `claude-agent-sdk` (`0.2.x`) `query()`, `ClaudeSDKClient`, `ClaudeAgentOptions`, `HookMatcher`, and `PreToolUse`/`PostToolUse`/`Stop` contracts — [anthropics/claude-agent-sdk-python](https://github.com/anthropics/claude-agent-sdk-python).
- **Officially documented behavior:** Claude Managed Agents (`managed-agents-2026-04-01`) availability (`1P` Anthropic API and Amazon Bedrock Public Preview via AgentCore Runtime/Gateway; unavailable on Google Vertex AI and Microsoft Foundry) — [Claude on Amazon Bedrock](https://platform.claude.com/docs/en/build-with-claude/claude-on-amazon-bedrock).
- **Officially documented behavior:** Context editing (`clear_tool_uses_20250919`) and compaction (`compact-2026-01-12` / `compact-2026-09-04`) — [Context Editing & Compaction](https://platform.claude.com/docs/en/build-with-claude/context-editing).
- **Official learning platform:** Applied Claude workflows, Claude Code, and Agent SDK training — [Claude Academy](https://academy.claude.com).
- **Engineering best practice:** Two-pass multi-file reviews, fail-closed `on_failure="block"` hooks, and flat hub-and-spoke subagent decomposition.
