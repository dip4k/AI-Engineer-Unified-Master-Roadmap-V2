# 🤖 Deep-Dive Scenario: Agent Runtime, Cloud Parity & Subagent Isolation (`CCDV-F v1.1`)

> 🔗 **Cross-Domain Synthesis:** Unifies `S01`–`S04` (`D1.1`, `D1.2`, `D1.3`) into one clear decision framework for choosing **workflows vs. agents**, **Managed Agents vs. self-hosted VPC harnesses**, **`ClaudeSDKClient` vs. `query()`**, and **subagent isolation**.

---

## 1. The Big Picture (In Plain English)

Teams building agents fail in two opposite ways: either they force a rigid loop onto a fixed 4-step workflow, or they dump 100,000 tokens of raw logs into a single agent's memory until it forgets the user's goal and loops forever. On `CCDV-F v1.1`, you must match **autonomy**, **cloud hosting**, and **context boundaries** to the binding constraint.

**Everyday Analogy — A General Contractor vs. Reading Every Blueprint Yourself:**
A general contractor (`orchestrator`) does not personally crawl under every sink with a flashlight. They send a plumber (`read-only worker subagent`) into the crawlspace and ask for a 3-line summary (`"pipe leak at joint B"`). Keeping raw crawlspace clutter out of the main office prevents the contractor from forgetting the homeowner's original budget.

- **Domains Tested (`CCDV-F v1.1`):**
  - **Domain 1 (`17%`):** `D1.1` (Workflow vs. agent; Managed Agents vs. self-hosted VPC), `D1.2` (`ClaudeSDKClient` vs. `query()`, `HookMatcher`), `D1.3` (Subagent isolation, loop termination, `memory_20250818`, structured recovery errors)

### Top 3 `CCDV-F v1.1` Mistakes to Watch Out For
1. **Assuming `ZDR` satisfies cloud VPC data residency:** Zero Data Retention (`ZDR`) governs *retention duration* on Anthropic's servers; it does **not** keep inference inside a Google Cloud Vertex AI or air-gapped VPC.
2. **Deploying Claude Managed Agents on Vertex AI or Microsoft Foundry:** `managed-agents-2026-04-01` is supported on the **first-party (`1P`) Anthropic API** and **Amazon Bedrock (AgentCore Public Preview)**—it is **unavailable** on Google Vertex AI, Microsoft Foundry, and air-gapped custom VPCs.
3. **Fixing runaway loops with `max_turns=50` or a `1M` context window:** Bigger windows and more turns let the agent stuff even more noisy tool outputs into a polluted history, worsening drift and cost.

---

## 2. How the System Works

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

---

## 3. Core Design Rules (Why Naive Fixes Fail)

1. **Workflows beat agents whenever the step sequence is known:**
   If every request follows `extract -> validate -> insert`, Python should own the control flow. An autonomous ReAct loop adds token variance, higher tail latency, and non-deterministic tool ordering.
2. **Match SDK entrypoints to session needs (`D1.2`):**
   Use stateless **`query()`** for single-turn one-off tasks. Use **`ClaudeSDKClient`** when you need multi-turn state, custom tool orchestration, and deterministic **`PreToolUse` / `PostToolUse` / `Stop` hooks**:
   ```python
   from claude_agent_sdk import ClaudeAgentOptions, ClaudeSDKClient, HookMatcher

   options = ClaudeAgentOptions(
       max_turns=8,
       hooks={"PreToolUse": [HookMatcher(matcher="bash", hooks=[block_unsafe_push], on_failure="block")]},
   )
   async with ClaudeSDKClient(options=options) as client:
       await client.query("Investigate us-east-1 timeout using read-only log_worker.")
       async for msg in client.receive_response():
           if isinstance(msg, AssistantMessage):
               # Filter by block type (ThinkingBlock may appear at index 0)
               texts = [b.text for b in msg.content if isinstance(b, TextBlock)]
           elif isinstance(msg, ResultMessage):
               # Terminal message constitutes the full response
               assert not msg.is_error, msg.result
   ```
   ```python
   # Sample ResultMessage yielded at completion (do not stop on first AssistantMessage):
   ResultMessage(subtype="success", is_error=False, num_turns=3, session_id="sess_01J9...", result="Timeout traced to us-east-1 DB pool.")
   ```
3. **Isolate noisy exploration in worker subagents (`D1.3`):**
   When an incident-triage agent reads 14 log files (`~112K` tokens) into its main `messages` array, attention on the user's original filter (`"us-east-1 only"`) collapses. Delegate file/log reading to a **read-only subagent** that returns a 200-token structured summary.
4. **Stop repeated failing tool calls at the tool boundary:**
   If `read_file("missing.log")` fails repeatedly, return a **structured recovery error** instead of a generic string, enforce a repeated-call circuit breaker, and cap `max_turns`. Use **`memory_20250818`** (or an external DB) only for cross-session persistence:
   ```python
   return {"error": "file_not_found", "path": path, "action": "Call list_dir instead of retrying this path."}
   ```

### Cloud Runtime & Capability Matrix (`D1.1`)

| Platform | Managed Agents (`managed-agents-2026-04-01`) | Files API / Agent Skills / Programmatic Tool Calling | Best Fit |
|---|---|---|---|
| **1P Anthropic API** | Supported | Supported | Zero-ops managed sandboxing (`ZDR` optional) |
| **Amazon Bedrock** | Public Preview (AgentCore) | Check Bedrock parity | AWS-native AgentCore deployments |
| **Google Vertex AI** | **Unavailable** | Standard Vertex parity | **Self-hosted** `claude-agent-sdk` inside GCP VPC |
| **Microsoft Foundry** | **Unavailable** | Rejected with **`400`** | **Self-hosted** harness without 1P-only betas |

### Raw Messages API vs. `claude-agent-sdk` (Tools, Parsing & Permissions)

| Dimension | Raw Messages API (`Anthropic().messages.create`) | `claude-agent-sdk` (`query()` / `ClaudeSDKClient`) |
|---|---|---|
| **Default Tools** | **`0` built-in tools.** Declare every custom JSON-schema tool or server tool in `tools=[...]`. | **Built-in Claude Code toolset:** `Read`, `Write`, `Edit`, `MultiEdit`, `Bash`, `Glob`, `Grep`, `WebFetch`, `WebSearch`, `Agent`/`Task`, `TodoWrite`. |
| **Tool Filtering** | Implement manual allow and block checks inside your Python `while` loop. | Use `allowed_tools` to auto-approve tools without prompting, `tools` to restrict which built-in tools exist, and `disallowed_tools` to block specific tools. Configure `permission_mode` (`dontAsk`, etc.), register custom tools with `@tool` and `create_sdk_mcp_server()` (referenced as **`mcp__<server>__<tool>`**), and pass **`setting_sources=["user","project","local"]`** whenever the SDK should load `CLAUDE.md`. |
| **Response Parsing** | Single `Message` (`response.content`). **Never index `content[0].text`**—with `thinking` enabled, `content[0]` is `ThinkingBlock` (preserve `.thinking` + `.signature` verbatim!). Filter by `block.type`. | Async stream of `SystemMessage`, `AssistantMessage` (iterate `.content` with `isinstance(block, TextBlock)` / `ToolUseBlock`), and final **`ResultMessage`** (`.result`, `.is_error`, `.num_turns`, `.total_cost_usd`). |

---

## 4. Practice Questions (Try Before Peeking!)

### Q1. GCP VPC Residency vs. Managed Agents
A healthcare team requires all inference to stay inside their **Google Cloud Vertex AI (`AnthropicVertex`)** private VPC. The platform lead wants **Claude Managed Agents** (`managed-agents-2026-04-01`) for zero-ops container sandboxing. What should you recommend?

- **A)** Enable Claude Managed Agents and route it through Private Service Connect to Vertex AI.
- **B)** Switch to the first-party Anthropic API with `ZDR` enabled and mark GCP VPC residency as satisfied.
- **C)** Deploy a **self-hosted agent harness** (`claude-agent-sdk` / `LangGraph`) inside a GCP VPC container calling `AnthropicVertex`.
- **D)** Deploy Claude Managed Agents on Microsoft Foundry instead.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D1.1` (Architecture and Runtime Selection)
- **Why Correct (`C`):** Managed Agents is unavailable on Google Vertex AI, Microsoft Foundry, and air-gapped VPCs. A self-hosted harness inside your GCP VPC calling `AnthropicVertex` satisfies the binding VPC residency constraint.
- **Why Other Options Are Incorrect:**
  - **A is wrong:** Managed Agents cannot run on Vertex AI.
  - **B is wrong:** `ZDR` controls retention duration, not GCP VPC residency.
  - **D is wrong:** Managed Agents is also unavailable on Microsoft Foundry.
- **When to Pick Which (Exam Hint):** Choose a **self-hosted harness** for Vertex AI, Foundry, or air-gapped VPCs, and reserve **Managed Agents** for the `1P` API or Bedrock AgentCore.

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
  - **C is wrong:** Higher temperature adds randomness (and `temperature` returns `400` on `4.7+`/`5.x`).
  - **D is wrong:** `query()` drops multi-turn state and hooks.
- **When to Pick Which (Exam Hint):** Use **subagent isolation** when noisy file or log exploration causes constraint drift, and add a **structured recovery error plus circuit breaker** for repeated failing tool calls.

</details>

---

## 5. Self-Check & Exam-Day Memory Hook

- [ ] I choose a deterministic Python workflow over an agent whenever steps are fixed at design time.
- [ ] I know Managed Agents works on `1P` API and Bedrock AgentCore (Preview), **not** Vertex AI, Foundry, or air-gapped VPCs.
- [ ] I fix context pollution with **subagent isolation** and repeated tool failures with **structured recovery errors**.

**Exam-Day Memory Hook:** *"Use a workflow when steps are fixed, self-host on Vertex AI or Microsoft Foundry, isolate noisy log reads in a subagent, and remember that `ZDR` does not satisfy VPC residency."*
