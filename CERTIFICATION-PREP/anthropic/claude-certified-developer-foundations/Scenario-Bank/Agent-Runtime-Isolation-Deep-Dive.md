# 🤖 Deep-Dive Scenario: Agent Runtime, Cloud Parity & Subagent Isolation (`CCDV-F v1.1`)

> 🔗 **Cross-Domain Synthesis:** Unifies `S01`–`S04` (`D1.1`, `D1.2`, `D1.3`) in [`Scenarios.md`](./Scenarios.md) into one end-to-end guide for choosing **workflows vs. agents**, **Managed Agents vs. self-hosted VPC harnesses**, **`ClaudeSDKClient` vs. `query()`**, and **subagent isolation** with complete Python 3.12+ examples.

---

## 1. The Big Picture (In Plain English)

Teams building AI agents usually fail in one of two opposite ways: either they force an expensive, unpredictable autonomous loop onto a fixed 4-step pipeline, or they dump 100,000 tokens of raw log files into a single agent's memory until it forgets the user's original goal and repeats the same failing tool call forever. On `CCDV-F v1.1`, you are tested on matching **autonomy**, **cloud hosting boundaries**, and **context isolation** to the binding constraint of the use case.

**Everyday Analogy — A General Contractor vs. Crawling Under Every Sink Yourself:**
A general contractor (`orchestrator`) does not personally crawl under every sink with a flashlight to inspect every pipe. Instead, the contractor sends a specialist plumber (`read-only worker subagent`) into the crawlspace and asks for a 3-line summary (`"pipe leak at joint B"`). Keeping raw crawlspace clutter out of the main office prevents the contractor from forgetting the homeowner's original budget and timeline.

- **Domains Tested (`CCDV-F v1.1`):**
  - **Domain 1 (`17%`):** `D1.1` (Workflow vs. agent; Managed Agents vs. self-hosted Virtual Private Cloud (`VPC`)), `D1.2` (`ClaudeSDKClient` vs. `query()`, `HookMatcher`), `D1.3` (Subagent isolation, loop termination, `memory_20250818`, structured recovery errors)

### Top 3 `CCDV-F v1.1` Mistakes to Watch Out For
1. **Assuming `ZDR` satisfies cloud `VPC` data residency:** Zero Data Retention (`ZDR`) governs *how long* Anthropic retains data on its servers; it does **not** keep model inference inside a Google Cloud Vertex AI or air-gapped `VPC`.
2. **Deploying Claude Managed Agents on Vertex AI or Microsoft Foundry:** `managed-agents-2026-04-01` is supported on the **first-party (`1P`) Anthropic Application Programming Interface (`API`)** and **Amazon Bedrock (AgentCore Public Preview)**—it is **unavailable** on Google Vertex AI, Microsoft Foundry, and air-gapped custom `VPC`s.
3. **Fixing runaway agent loops with `max_turns=50` or a `1M`-token window:** Larger windows and more turns let the agent stuff even more noisy tool outputs into a polluted history, worsening attention drift and token cost.

---

## 2. Key Terms Explained Simply (Focused on Real Use Cases)

| Term | Plain-English Meaning | Why It Matters in Production |
|---|---|---|
| **Deterministic Workflow** | A fixed sequence of steps (`extract -> validate -> insert`) controlled by your Python code, where Claude is called at specific steps. | Faster, cheaper, and predictable when every request follows the same path; never use an autonomous loop when steps are known upfront. |
| **Autonomous Agent** | A dynamic loop where Claude decides which tools to call, inspects results, and chooses the next step until the goal is met. | Essential for open-ended tasks like incident triage or multi-file debugging, where the number of steps depends on what is discovered. |
| **Claude Managed Agents** | Anthropic's zero-operations hosted sandbox (`managed-agents-2026-04-01`) available on the `1P` API and Amazon Bedrock AgentCore Preview. | Eliminates container and sandbox maintenance, but cannot be used when compliance mandates Vertex AI, Microsoft Foundry, or an air-gapped `VPC`. |
| **`query()` vs. `ClaudeSDKClient`** | Two entrypoints in `claude-agent-sdk`: `query()` is a stateless one-shot async generator; `ClaudeSDKClient` is a stateful multi-turn client. | Use `query()` for single-turn scripts; use `ClaudeSDKClient` when you need multi-turn memory, custom tools, and `PreToolUse` / `PostToolUse` hooks. |
| **`HookMatcher` (`on_failure="block"`)** | A deterministic Python guard attached to `ClaudeSDKClient` that inspects tool calls before or after execution. | Stops dangerous actions (like `git push --force`) deterministically in code rather than hoping a prompt instruction is obeyed. |
| **Subagent Isolation** | Delegating noisy file reads or log searches to a separate worker agent that starts with empty memory `[]` and returns only a short summary. | Prevents 100K tokens of raw search output from drowning out the orchestrator's original instructions (**context rot**). |
| **Structured Recovery Error** | Returning a machine-readable JSON error with a clear `action` hint (for example, `"Call list_dir instead"`) instead of a vague `"File not found"`. | Stops an agent from blindly retrying the exact same broken tool call until `max_turns` kills the run. |
| **`memory_20250818`** | Anthropic's persistent Memory tool for storing facts *across* separate sessions. | Use it for cross-session preferences or project notes—not as a substitute for subagent isolation within a single noisy session. |

---

## 3. How the System Works (Runtime & Isolation Flow)

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    Task["New AI Task"] --> Steps{"Are steps fixed\nat design time?"}
    Steps -->|"Yes"| WF["Deterministic Workflow\n(Python owns flow)"]
    Steps -->|"No (Dynamic)"| Host{"Requires Vertex AI,\nFoundry, or Air-Gap?"}
    Host -->|"Yes"| Self["Self-Hosted Harness\n(claude-agent-sdk in VPC)"]
    Host -->|"No (1P or Bedrock)"| Managed["Claude Managed Agents\n(Zero-ops sandbox)"]
    Self --> Noisy{"Reads huge logs\nor 10+ files?"}
    Managed --> Noisy
    Noisy -->|"Yes"| Sub["Worker Subagent\n(Isolated Context +\nConcise Summary)"]
    Noisy -->|"No"| Loop["Bounded ClaudeSDKClient\n(max_turns + recovery err)"]
```

### Step-by-Step Walkthrough of the Architecture Decision
1. **Check if the task is a workflow or an agent (`D1.1`):** If every request runs the same steps (`parse PDF -> check math -> save to database`), write a Python workflow with `client.messages.create()` or `.parse()`. Reserve agents for open-ended investigation.
2. **Check the cloud residency constraint (`D1.1`):** If legal or security requires inference inside Google Vertex AI, Microsoft Foundry, or an air-gapped `VPC`, you must self-host `claude-agent-sdk` inside your own container. Managed Agents is only for `1P` API and Bedrock AgentCore.
3. **Pick the SDK entrypoint (`D1.2`):** Use `query()` for one-off tasks; use `ClaudeSDKClient` for multi-turn sessions, custom `@tool` servers, and `PreToolUse` hooks.
4. **Isolate noisy reads (`D1.3`):** Never let the main orchestrator read 14 log files directly. Spawn a read-only worker subagent so only a 200-token summary enters the main conversation.
5. **Bound failures (`D1.3`):** Set `max_turns`, return structured recovery errors from tools, and add a repeated-call circuit breaker.

---

## 4. Usage Flow 1: Choosing Workflow vs. Agent & Cloud Parity (`D1.1`)

**Use Case:** Compare a deterministic Python workflow (for predictable invoice extraction) against a self-hosted `ClaudeSDKClient` inside a GCP `VPC` (for dynamic incident triage).

### Cloud Runtime & Capability Matrix

| Platform | Managed Agents (`managed-agents-2026-04-01`) | Files API / Agent Skills / Programmatic Tool Calling | Best Fit |
|---|---|---|---|
| **1P Anthropic API** | Supported | Supported | Zero-ops managed sandboxing (`ZDR` optional) |
| **Amazon Bedrock** | Public Preview (AgentCore) | Check Bedrock parity | AWS-native AgentCore deployments |
| **Google Vertex AI** | **Unavailable** | Standard Vertex parity | **Self-hosted** `claude-agent-sdk` inside GCP `VPC` |
| **Microsoft Foundry** | **Unavailable** | Rejected with **`HTTP 400`** | **Self-hosted** harness without `1P`-only betas |

### Raw Messages API vs. `claude-agent-sdk` (Tools, Parsing & Permissions)

| Dimension | Raw Messages API (`Anthropic().messages.create`) | `claude-agent-sdk` (`query()` / `ClaudeSDKClient`) |
|---|---|---|
| **Default Tools** | **`0` built-in tools.** Declare every custom JSON-schema tool or server tool in `tools=[...]`. | **Built-in Claude Code toolset:** `Read`, `Write`, `Edit`, `MultiEdit`, `Bash`, `Glob`, `Grep`, `WebFetch`, `WebSearch`, `Agent`/`Task`, `TodoWrite`. |
| **Tool Filtering** | Implement manual allow and block checks inside your Python `while` loop. | Use `allowed_tools` to auto-approve tools without prompting, `tools` to restrict which built-in tools exist, and `disallowed_tools` to block specific tools. Configure `permission_mode` (`dontAsk`, etc.), register custom tools with `@tool` and `create_sdk_mcp_server()` (referenced as **`mcp__<server>__<tool>`**), and pass **`setting_sources=["user","project","local"]`** whenever the SDK should load `CLAUDE.md`. |
| **Response Parsing** | Single `Message` (`response.content`). **Never index `content[0].text`**—with `thinking` enabled, `content[0]` is `ThinkingBlock` (preserve `.thinking` + `.signature` verbatim!). Filter by `block.type`. | Async stream of `SystemMessage`, `AssistantMessage` (iterate `.content` with `isinstance(block, TextBlock)` / `ToolUseBlock`), and final **`ResultMessage`** (`.result`, `.is_error`, `.num_turns`, `.total_cost_usd`). |

---

## 5. Usage Flow 2: `ClaudeSDKClient` with Hooks & `ResultMessage` (`D1.2`)

**Use Case:** An incident-triage agent needs multi-turn state, a deterministic `PreToolUse` hook that blocks destructive `Bash` commands (`on_failure="block"`), and safe parsing of `AssistantMessage` and `ResultMessage`.

### Step-by-Step Python 3.12+ Implementation

```python
import asyncio
from typing import Any
from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ClaudeSDKClient,
    HookMatcher,
    ResultMessage,
    TextBlock,
)


async def block_unsafe_bash(hook_input: dict[str, Any], _tool_use_id: str | None, _ctx: Any) -> dict[str, Any]:
    """Deterministically block destructive shell commands before execution."""
    cmd = str(hook_input.get("tool_input", {}).get("command", ""))
    if "rm -rf" in cmd or "git push" in cmd:
        return {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": "Destructive shell commands are blocked in triage mode.",
            }
        }
    return {}


async def run_triage_session(prompt: str) -> str:
    """Run a bounded, hook-guarded ClaudeSDKClient session."""
    options = ClaudeAgentOptions(
        max_turns=8,
        tools=["Read", "Glob", "Grep", "Bash", "Agent"],
        allowed_tools=["Read", "Glob", "Grep"],
        permission_mode="dontAsk",
        setting_sources=["project"],
        hooks={
            "PreToolUse": [
                HookMatcher(matcher="Bash", hooks=[block_unsafe_bash], on_failure="block")
            ]
        },
    )

    final_result = ""
    async with ClaudeSDKClient(options=options) as client:
        await client.query(prompt)
        async for msg in client.receive_response():
            if isinstance(msg, AssistantMessage):
                # Always filter by block type because ThinkingBlock may appear at index 0.
                texts = [b.text for b in msg.content if isinstance(b, TextBlock)]
                if texts:
                    print("Intermediate update:", "".join(texts))
            elif isinstance(msg, ResultMessage):
                # ResultMessage is the terminal record for the run.
                if msg.is_error:
                    raise RuntimeError(f"Agent failed after {msg.num_turns} turns: {msg.result}")
                final_result = msg.result or ""
    return final_result
```

**Sample `ResultMessage` yielded at completion:**
```python
ResultMessage(
    subtype="success",
    is_error=False,
    num_turns=3,
    session_id="sess_01J9...",
    result="Timeout traced to us-east-1 DB pool exhaustion.",
)
```

---

## 6. Usage Flow 3: Subagent Isolation & Recovery Errors (`D1.3`)

**Use Case:** An incident agent previously read 14 log files (`112K` tokens) into its main `messages` array, forgot the user's `"us-east-1"` filter by turn 16, and called `read_file("logs/missing.log")` six times in a row.

### Step-by-Step Fix
1. **Isolate noisy log reads in a read-only subagent:** The orchestrator delegates log inspection to a worker subagent that starts with empty memory `[]`, scans the 14 files in its own context window, and returns a 200-token structured summary.
2. **Return structured recovery errors from tools:** Instead of returning `"Error: file not found"`, tell the agent *why* it failed and *what tool to call next*.
3. **Enforce a repeated-call circuit breaker:** Track `(tool_name, args_hash)` in Python; if the agent repeats the exact same failing call twice, return a circuit-breaker message forcing escalation or a different approach.

```python
import hashlib
import json
from pathlib import Path
from typing import Any

FAILED_CALL_COUNTS: dict[str, int] = {}


def safe_read_log(path: str) -> dict[str, Any]:
    """Read a log file with a repeated-call circuit breaker and structured recovery error."""
    call_key = hashlib.sha256(f"read_log:{path}".encode()).hexdigest()
    if FAILED_CALL_COUNTS.get(call_key, 0) >= 2:
        return {
            "error": "circuit_breaker_tripped",
            "path": path,
            "action": "Stop retrying this path. Ask the user or call list_logs_in_region.",
        }

    target = Path(path)
    if not target.exists():
        FAILED_CALL_COUNTS[call_key] = FAILED_CALL_COUNTS.get(call_key, 0) + 1
        return {
            "error": "file_not_found",
            "path": path,
            "action": "Call list_logs_in_region(region='us-east-1') to discover valid filenames.",
        }

    return {"path": path, "tail": target.read_text(encoding="utf-8")[-2000:]}
```

---

## 7. Decision Tree: Spotting the Exam Trap Fast

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    Q{"What runtime bug\nappears in the stem?"} -->|"Fixed 4-step pipeline\nwrapped in ReAct loop"| D1["D1.1: Replace agent with\ndeterministic Python workflow"]
    Q -->|"Managed Agents requested\non Vertex AI or Foundry"| D2["D1.1: Self-host harness in\nVPC (Managed unavailable)"]
    Q -->|"Team claims ZDR satisfies\nGCP VPC residency"| D3["D1.1: ZDR is retention,\nnot VPC residency"]
    Q -->|"Agent reads 14 logs,\nforgets original filter"| D4["D1.3: Delegate log reads to\nread-only worker subagent"]
    Q -->|"Agent repeats missing\nfile read 6 times"| D5["D1.3: Structured recovery\nerror + circuit breaker"]
```

---

## 8. Practice Questions (Try Before Peeking!)

### Q1. GCP `VPC` Residency vs. Managed Agents
A healthcare team requires all inference to stay inside their **Google Cloud Vertex AI (`AnthropicVertex`)** private `VPC`. The platform lead wants **Claude Managed Agents** (`managed-agents-2026-04-01`) for zero-ops container sandboxing. What should you recommend?

- **A)** Enable Claude Managed Agents and route it through Private Service Connect to Vertex AI.
- **B)** Switch to the first-party Anthropic API with `ZDR` enabled and mark GCP `VPC` residency as satisfied.
- **C)** Deploy a **self-hosted agent harness** (`claude-agent-sdk` / `LangGraph`) inside a GCP `VPC` container calling `AnthropicVertex`.
- **D)** Deploy Claude Managed Agents on Microsoft Foundry instead.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D1.1` (Architecture and Runtime Selection)
- **Why Correct (`C`):** Managed Agents is unavailable on Google Vertex AI, Microsoft Foundry, and air-gapped `VPC`s. A self-hosted harness inside your GCP `VPC` calling `AnthropicVertex` satisfies the binding `VPC` residency constraint.
- **Why Other Options Are Incorrect:**
  - **A is wrong:** Managed Agents cannot run on Vertex AI.
  - **B is wrong:** `ZDR` controls retention duration on Anthropic servers, not GCP `VPC` residency.
  - **D is wrong:** Managed Agents is also unavailable on Microsoft Foundry.
- **When to Pick Which (Exam Hint):** Choose a **self-hosted harness** for Vertex AI, Foundry, or air-gapped `VPC`s, and reserve **Managed Agents** for the `1P` API or Bedrock AgentCore.

</details>

---

### Q2. Fixing a Runaway Log-Triage Agent
An incident agent reads 14 log files (`112K` tokens) into its main `messages` array, forgets the user's `"us-east-1"` filter by turn 16, and calls `read_file("logs/missing.log")` six times until `max_turns=22` kills it. What fixes the root cause?

- **A)** Raise `max_turns` to `50` and switch to a `1M`-token context window.
- **B)** Delegate log reading to a **read-only worker subagent** returning a concise summary, return a **structured recovery error** (`"Call list_dir instead"`), and add a repeated-call circuit breaker.
- **C)** Raise `temperature=0.8` so the agent guesses different filenames.
- **D)** Switch from `ClaudeSDKClient` to stateless `query()`.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D1.3` (Agent Pattern Diagnosis)
- **Why Correct (`B`):** Subagent isolation keeps raw logs out of the orchestrator's context, while structured recovery errors and a circuit breaker stop blind retries.
- **Why Other Options Are Incorrect:**
  - **A is wrong:** More turns and a larger window worsen context pollution and cost.
  - **C is wrong:** Higher temperature adds randomness (and `temperature` returns `HTTP 400` on `4.7+`/`5.x`).
  - **D is wrong:** `query()` drops multi-turn state and hooks without fixing context pollution.
- **When to Pick Which (Exam Hint):** Use **subagent isolation** when noisy file or log exploration causes constraint drift, and add a **structured recovery error plus circuit breaker** for repeated failing tool calls.

</details>

---

### Q3. Choosing `query()` vs. `ClaudeSDKClient` With `PreToolUse` Hooks
A team needs an interactive multi-turn coding assistant that enforces a deterministic `PreToolUse` hook blocking `git push` (`on_failure="block"`) and loads project rules from `CLAUDE.md`. Which SDK configuration is required?

- **A)** Call stateless `query()` without `setting_sources` and put the `git push` ban inside the prompt.
- **B)** Use `ClaudeSDKClient` with `HookMatcher(matcher="Bash", ..., on_failure="block")` and `setting_sources=["user", "project", "local"]`.
- **C)** Index `AssistantMessage.content[0].text` directly without checking block types.
- **D)** Use `allowed_tools=["Bash"]` to block `git push`.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D1.2` (Claude Agent SDK & Deterministic Hooks)
- **Why Correct (`B`):** `ClaudeSDKClient` supports multi-turn state and deterministic `HookMatcher` hooks (`on_failure="block"`), and `setting_sources` must be passed explicitly whenever the SDK should load `CLAUDE.md`.
- **Why Other Options Are Incorrect:**
  - **A is wrong:** Prompt-only bans are probabilistic, and omitting `setting_sources` skips `CLAUDE.md`.
  - **C is wrong:** With thinking enabled, `content[0]` is a `ThinkingBlock`, not a `TextBlock`.
  - **D is wrong:** `allowed_tools` auto-approves tools rather than blocking specific arguments.
- **When to Pick Which (Exam Hint):** Use `ClaudeSDKClient` + `HookMatcher` for stateful sessions with deterministic gates, and always pass `setting_sources` when `CLAUDE.md` is needed.

</details>

---

## 9. Self-Check & Exam-Day Memory Hook

- [ ] I choose a deterministic Python workflow over an agent whenever steps are fixed at design time.
- [ ] I know Managed Agents works on `1P` API and Bedrock AgentCore (Preview), **not** Vertex AI, Foundry, or air-gapped `VPC`s.
- [ ] I use `ClaudeSDKClient` + `HookMatcher` (`on_failure="block"`) for multi-turn stateful agents and pass `setting_sources` to load `CLAUDE.md`.
- [ ] I fix context pollution with **subagent isolation** and repeated tool failures with **structured recovery errors** plus a circuit breaker.

**Exam-Day Memory Hook:** *"Use a workflow when steps are fixed, self-host on Vertex AI or Microsoft Foundry, isolate noisy log reads in a subagent, and remember that `ZDR` does not satisfy `VPC` residency."*
