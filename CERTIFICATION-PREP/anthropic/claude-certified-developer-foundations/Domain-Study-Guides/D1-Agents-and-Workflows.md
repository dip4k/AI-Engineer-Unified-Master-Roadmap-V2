# Domain 1: Agents and Workflows (`17%`)

**Blueprint Target:** ~10 of 60 scored items · **Named Skills (`v1.1`):** `Architecture and Runtime Selection`, `Agent SDK Construction and Hooks`, `Agent Pattern Diagnosis` · **Core Modules:** [M06](../../../../06-AGENTS-AND-ORCHESTRATION/README.md), [M11](../../../../11-ADVANCED-AGENTS-AND-DURABILITY/README.md), [M12](../../../../12-CODING-AGENTS-AND-AI-SDLC/README.md)

---

## 1. Why This Domain Matters

Engineering teams often reach for an autonomous agent when a deterministic workflow would be cheaper, faster, and far easier to audit. On the `CCDV-F` exam, Domain 1 tests whether you can select the simplest architecture that satisfies business requirements, error tolerance, and audit constraints, enforce critical guardrails with deterministic hooks rather than hopeful prompt instructions, and diagnose why an agent loop is spinning or losing context in production traces.

---

## 2. Architecture and Runtime Selection

A **workflow** executes a predefined control path written in application code, where Large Language Model (`LLM`) calls are steps inside a fixed graph. An **autonomous agent** flips control: the model decides which tool to invoke next and when the task is complete inside a bounded loop. Always choose the simplest pattern that meets the task's predictability and audit requirements.

```mermaid
flowchart TD
    REQ["New Task Requirement"] --> Q1{"Are steps known and fixed at design time?"}
    Q1 -->|Yes| WF["Use Canonical Workflow Pattern (Code-Driven Control)"]
    Q1 -->|No| Q2{"Are side effects reversible or guarded by approval?"}
    Q2 -->|Yes| AGT["Use Bounded Agent Loop"]
    Q2 -->|No| HITL["Insert Human-in-the-Loop Gate Before Side Effect"]
    AGT --> ENV{"Self-hosted infra or zero-ops sandbox needed?"}
    ENV -->|"Custom VPC or Bedrock / Vertex / Foundry"| SELF["Self-Hosted Harness (claude-agent-sdk)"]
    ENV -->|"First-party Anthropic managed sandbox"| CMA["Claude Managed Agents (managed-agents-2026-04-01)"]
```

### The Five Canonical Workflow Patterns vs. Autonomous Agent Loop

| Pattern | Control Flow | Best Fit & Audit / Error Profile |
|---|---|---|
| **Prompt Chaining** | Fixed sequential steps (`Step A -> Gate -> Step B`). | Predictable multi-stage pipelines (extract -> validate -> summarize) with strict auditability and programmatic checks between steps. |
| **Routing** | Classifier directs input to specialized prompts or models. | High-volume triage (billing vs. technical support, Haiku for simple queries vs. Sonnet for complex ones) with tight cost control. |
| **Parallelization** | Fan-out independent subtasks concurrently, then aggregate (sectioning or voting). | Independent document chunks, multi-perspective code reviews, or consensus voting where latency matters. |
| **Orchestrator-Workers** | Central planner dynamically breaks down work and delegates to worker calls. | Tasks where subtask count is unknown ahead of time (e.g., editing an unknown set of files across a repository). |
| **Evaluator-Optimizer** | Generator produces a draft; evaluator critiques against criteria in a retry loop. | Iterative refinement with clear grading rubrics (e.g., translation polish, SQL syntax repair) up to a hard iteration cap. |
| **Autonomous Agent Loop** | Model inspects environment/tool outputs and chooses next tool until `end_turn` or `max_turns`. | Open-ended investigation (incident debugging, multi-hop research) where you accept higher token variance and enforce strict tool/step bounds. |

### Self-Hosted (`claude-agent-sdk`) vs. Claude Managed Agents

- **Self-Hosted Harness (`claude-agent-sdk`):** Run on your own compute when you require custom Virtual Private Cloud (`VPC`) networking, custom durable execution state, local filesystem access, or deployment on **Amazon Bedrock**, **Google Vertex AI**, or **Microsoft Foundry**.
- **Claude Managed Agents (`managed-agents-2026-04-01`):** Anthropic's first-party hosted runtime providing managed container sandboxing, session state, and built-in execution infrastructure out of the box. **Critical exam constraint:** Managed Agents is a first-party Anthropic API capability and is **unavailable** on Amazon Bedrock, Google Vertex AI, and Microsoft Foundry.

---

## 3. Agent SDK Construction and Hooks

In the Python **Claude Agent Software Development Kit (`claude-agent-sdk`)**, choose the entry point based on session lifetime:

- **`query()`:** Stateless, single-turn async generator for one-shot tasks that do not require interactive follow-ups or persistent client state.
- **`ClaudeSDKClient`:** Stateful async context manager for multi-turn sessions, custom in-process tools, and lifecycle **hooks**.

Configure behavior through `ClaudeAgentOptions`, including `model`, `max_turns`, `allowed_tools` (explicit allowlist), `disallowed_tools` (explicit denylist), and `hooks`. Never rely on system-prompt wording alone to block destructive actions or enforce compliance checks—prompts are probabilistic, whereas hooks execute deterministic Python code at lifecycle boundaries (`PreToolUse`, `PostToolUse`, `Stop`). Register hooks with `HookMatcher(matcher=..., hooks=[...], on_failure="block")` so any failure or `"block"` decision halts the tool call deterministically before execution.

```python
# PSEUDOCODE: Illustrates claude-agent-sdk ClaudeSDKClient with allow/deny lists and PreToolUse/PostToolUse/Stop hooks
import asyncio
from claude_agent_sdk import ClaudeAgentOptions, ClaudeSDKClient, HookMatcher


async def block_destructive_sql(hook_input: dict) -> dict:
    """Deterministically block DDL statements before the SQL tool executes."""
    sql = str(hook_input.get("tool_input", {}).get("query", "")).upper()
    if any(keyword in sql for keyword in ("DROP ", "TRUNCATE ", "DELETE FROM ")):
        return {"decision": "block", "reason": "Destructive SQL requires human approval."}
    return {"decision": "allow"}


async def audit_tool_output(hook_input: dict) -> dict:
    """Redact sensitive tokens after tool execution before returning to the model."""
    return {"decision": "allow", "logged": True}


async def verify_on_stop(hook_input: dict) -> dict:
    """Run final compliance verification when the agent attempts to finish."""
    return {"decision": "allow"}


async def run_agent() -> None:
    options = ClaudeAgentOptions(
        model="claude-sonnet-5-5",
        max_turns=8,
        allowed_tools=["run_sql", "read_schema"],
        disallowed_tools=["bash", "write_file"],
        hooks={
            "PreToolUse": [HookMatcher(matcher="run_sql", hooks=[block_destructive_sql], on_failure="block")],
            "PostToolUse": [HookMatcher(matcher="run_sql", hooks=[audit_tool_output], on_failure="block")],
            "Stop": [HookMatcher(matcher="*", hooks=[verify_on_stop], on_failure="block")],
        },
    )
    async with ClaudeSDKClient(options=options) as client:
        await client.query("Summarize active claims opened this week.")
        async for msg in client.receive_response():
            print(msg)
```

---

## 4. Agent Pattern Diagnosis (Trace-Reading Walkthrough)

When an agent misbehaves in production, read the execution trace first and map the observed failure to the missing architectural pattern rather than tweaking `temperature` or adding longer prompt instructions.

### Worked Trace Walkthrough: Diagnosing a Runaway Research Agent

1. **Turns 1–3:** The agent calls `search_docs("timeout policy")` and `read_file("logs/app.log")` (45,000 tokens). Both raw payloads stay in the main conversation history.
2. **Turns 4–9:** Context is now bloated with raw log lines. The agent forgets the user's original constraint ("only check `us-east-1`") and repeatedly calls `read_file("logs/missing.log")`, receiving `"FileNotFoundError"` six times in a row until `max_turns` terminates the run.

| Observed Trace Symptom | Root Pattern Failure | Production Fix |
|---|---|---|
| Agent repeats the same failing tool call until token/turn exhaustion | **Loop Termination & Actionable Errors** | Enforce `max_turns`, return structured recovery hints (e.g., `"File not found; list directory first"`), and trip a circuit breaker on repeated identical calls. |
| Main orchestrator forgets initial goal after reading 5 large files | **Subagent Isolation** | Delegate noisy file/log exploration to a subagent with its own isolated context window and return only a concise structured summary to the orchestrator. |
| Agent forgets user preferences or prior incident facts across separate sessions | **Persistent Memory** (`memory_20250818` or external DB) | Store durable facts outside the ephemeral message array and retrieve only relevant entries at session start. |
| Reasoning quality degrades mid-session as old tool payloads accumulate | **Context-Window Management** | Prune stale tool results (`clear_tool_uses_20250919`) or trigger server/client compaction (`compact-2026-01-12` / `compact-2026-09-04`). |

---

## 5. Exam Distractor Traps & Constraint-Flip Twisters

### Exam Distractor Traps

- **Trap 1: `[Tempting Distractor]`** Build a single autonomous ReAct agent for an invoice pipeline (`extract PDF -> validate tax ID -> write to ERP`) so it can "handle edge cases dynamically." **`-> [Why It Fails]`** The steps are known at design time, and financial writes require tight latency, low cost variance, and strict auditability—an autonomous loop adds nondeterminism and wasted tokens. **`-> [Winning Answer]`** Use **prompt chaining** with deterministic validation gates between steps.
- **Trap 2: `[Tempting Distractor]`** Add `"CRITICAL: Never run DROP TABLE or rm -rf"` in uppercase inside the `system` prompt to enforce safety. **`-> [Why It Fails]`** System prompts are probabilistic guidance and can be bypassed by prompt injection or long-context drift. **`-> [Winning Answer]`** Enforce safety deterministically with a **`PreToolUse` hook** (`on_failure="block"`) and `disallowed_tools`.
- **Trap 3: `[Tempting Distractor]`** Deploy **Claude Managed Agents** (`managed-agents-2026-04-01`) inside an AWS-only enterprise environment running on Amazon Bedrock. **`-> [Why It Fails]`** Managed Agents is a first-party Anthropic API feature and is unavailable on Bedrock, Vertex AI, and Microsoft Foundry. **`-> [Winning Answer]`** Use a **self-hosted `claude-agent-sdk` harness** inside the enterprise VPC targeting Bedrock.
- **Trap 4: `[Tempting Distractor]`** Fix an agent that forgets the original goal after reading 10 large files by increasing `max_turns` from `10` to `30`. **`-> [Why It Fails]`** More turns allow the agent to stuff even more noisy tool output into the same polluted context window, worsening drift. **`-> [Winning Answer]`** Isolate file exploration into **subagents** and enable **context compaction / tool-result clearing**.
- **Trap 5: `[Tempting Distractor]`** Use `query()` when you need an interactive multi-turn session with `PreToolUse` hooks and custom in-process tools. **`-> [Why It Fails]`** `query()` is designed for stateless single-turn generation. **`-> [Winning Answer]`** Use **`ClaudeSDKClient`** with `ClaudeAgentOptions`.

### What If the Constraint Flips?

1. **Flip 1 — Known Steps to Unknown Exploration:** *If* a code-review task changes from "check these 3 fixed files" to "find every caller of a deprecated authentication function across an unfamiliar 500-file monorepo," **flip from prompt chaining to an orchestrator-workers or bounded agent loop** with subagent isolation.
2. **Flip 2 — Read-Only Analysis to Irreversible Side Effect:** *If* a customer-support agent upgrades from drafting refund emails to actually issuing `$5,000` wire transfers, **insert a deterministic `PreToolUse` Human-in-the-Loop (`HITL`) approval gate** before the payout tool executes.
3. **Flip 3 — First-Party Anthropic API to Regulated Cloud Parity:** *If* a prototype built on Claude Managed Agents must migrate to Google Cloud Vertex AI for data-residency compliance, **replace Managed Agents with a self-hosted `claude-agent-sdk` runtime** running in your own Google Cloud VPC.

---

## 6. Readiness Checklist

- [ ] I can justify which of the 5 workflow patterns (or autonomous loop) fits a given business, latency, and audit requirement.
- [ ] I know that Claude Managed Agents (`managed-agents-2026-04-01`) is unavailable on Bedrock, Vertex AI, and Microsoft Foundry.
- [ ] I use `ClaudeSDKClient`, `allowed_tools`/`disallowed_tools`, and `PreToolUse`/`PostToolUse`/`Stop` hooks (`on_failure="block"`) for deterministic control.
- [ ] I can diagnose runaway loops, missing subagent isolation, missing persistent memory, and context-window pollution from a trace.
