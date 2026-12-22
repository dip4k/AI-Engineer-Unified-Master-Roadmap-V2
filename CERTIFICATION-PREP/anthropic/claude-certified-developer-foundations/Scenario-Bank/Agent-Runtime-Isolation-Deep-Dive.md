# 🤖 Deep-Dive Scenario: Agent Runtime, Cloud Parity & Subagent Isolation (`CCDV-F v1.1`)

> 🔗 **Cross-Domain Synthesis:** Unifies `S01`–`S04` (`D1.1`, `D1.2`, `D1.3`) in [`Scenarios.md`](./Scenarios.md) into one end-to-end guide for choosing **workflows vs. agents**, **Managed Agents vs. self-hosted VPC harnesses**, **`ClaudeSDKClient` vs. `query()`**, and **subagent isolation**.

---

## 1. The Big Picture (In Plain English)

Teams building AI agents usually fail in one of two opposite ways:
- **🤖 Over-agentifying:** Forcing an expensive, unpredictable autonomous loop onto a fixed 4-step pipeline.
- **🧹 Context pollution:** Dumping 100,000 tokens of raw logs into one agent's memory until it forgets the goal and loops forever.

On `CCDV-F v1.1`, match **autonomy**, **cloud hosting boundaries**, and **context isolation** to the binding constraint of the use case.

**Everyday Analogy — A General Contractor vs. Crawling Under Every Sink Yourself:**
A general contractor (`orchestrator`) does not personally crawl under every sink with a flashlight to inspect every pipe. Instead, the contractor sends a specialist plumber (`read-only worker subagent`) into the crawlspace and asks for a 3-line summary (`"pipe leak at joint B"`). Keeping raw crawlspace clutter out of the main office prevents the contractor from forgetting the homeowner's original budget and timeline.

- **Domains Tested (`CCDV-F v1.1`):**
  - **Domain 1 (`17%`):** `D1.1` (Workflow vs. agent; Managed Agents vs. self-hosted Virtual Private Cloud (`VPC`)), `D1.2` (`ClaudeSDKClient` vs. `query()`, `HookMatcher`), `D1.3` (Subagent isolation, loop termination, `memory_20250818`, structured recovery errors)

### Top 3 `CCDV-F v1.1` Mistakes to Watch Out For
1. **Assuming `ZDR` satisfies cloud `VPC` data residency:** Zero Data Retention (`ZDR`) governs *how long* Anthropic retains data on its servers; it does **not** keep model inference inside a Google Cloud Vertex AI or air-gapped `VPC`.
2. **Deploying Claude Managed Agents on Vertex AI or Microsoft Foundry:** `managed-agents-2026-04-01` is supported on the **first-party (`1P`) Anthropic Application Programming Interface (`API`)** and **Amazon Bedrock (AgentCore Public Preview)**—it is **unavailable** on Google Vertex AI, Microsoft Foundry, and air-gapped custom `VPC`s.
3. **Fixing runaway agent loops with `max_turns=50` or a `1M`-token window:** Larger windows and more turns let the agent stuff even more noisy tool outputs into a polluted history, worsening attention drift and token cost.

---

## 2. Core Terminology & Study-Guide Anchor

For full `claude-agent-sdk` APIs, `HookMatcher` schemas, and cloud-provider capability matrices, see [D1 Study Guide](../Domain-Study-Guides/D1-Agents-and-Workflows.md), [D2 Study Guide](../Domain-Study-Guides/D2-Applications-and-Integration.md), and [Quick-Reference.md](../Cheat-Sheets/Quick-Reference.md). Focus on three scenario-critical distinctions:
- **Deterministic workflow vs. autonomous agent:** Use a Python workflow whenever steps are fixed at design time; reserve `claude-agent-sdk` loops for open-ended investigation.
- **`query()` vs. `ClaudeSDKClient`:** `query()` runs one-off stateless tasks; `ClaudeSDKClient` maintains multi-turn session state, custom `@tool` servers (`mcp__<server>__<tool>`), and deterministic `PreToolUse` hooks.
- **Worker subagent isolation:** Delegating noisy log or file searches to a subagent with empty initial memory `[]` returns only a concise summary to the orchestrator, preventing attention drift.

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
1. **Workflow vs. agent (`D1.1`):** Fixed sequences (`parse PDF -> check math -> insert DB`) belong in Python (`client.messages.create()` or `.parse()`), not an autonomous loop.
2. **Cloud residency (`D1.1`):** Vertex AI, Microsoft Foundry, and air-gapped `VPC` workloads require a **self-hosted** `claude-agent-sdk` harness; Managed Agents runs only on `1P` API and Bedrock AgentCore.
3. **SDK entrypoint & hooks (`D1.2`):** Use `ClaudeSDKClient` with `HookMatcher(..., on_failure="block")` for stateful sessions, `permission_mode="dontAsk"` for unattended runs, and `setting_sources=["user", "project", "local"]` whenever `CLAUDE.md` rules must load.
4. **Subagent isolation & bounded failures (`D1.3`):** Offload 10+ file reads to a read-only worker subagent, return structured recovery errors (`action` field) from tools, and enforce a repeated-call circuit breaker.

---

## 4. Scenario-Specific Deltas: Cloud Parity, Hooks & Recovery Isolation

Rather than duplicating full SDK reference tables (see [D1 Study Guide](../Domain-Study-Guides/D1-Agents-and-Workflows.md) and [D2 Study Guide](../Domain-Study-Guides/D2-Applications-and-Integration.md)), keep these high-frequency exam deltas in mind:
- **Cloud parity trap:** `1P`-only betas (Files API, Agent Skills, Programmatic Tool Calling, Managed Agents) are rejected with **`HTTP 400`** on Microsoft Foundry and are unavailable on Vertex AI.
- **SDK response parsing trap:** Never index `AssistantMessage.content[0].text` directly; with thinking enabled, `content[0]` is a `ThinkingBlock`. Filter by `isinstance(block, TextBlock)` and inspect `ResultMessage.is_error` at completion.
- **Repeated-failure circuit breaker (`D1.3`):** When a tool fails repeatedly on the same arguments, trip a Python counter and return a structured recovery instruction instead of letting the agent burn `max_turns`:

```python
import hashlib
from pathlib import Path
from typing import Any

FAILED_CALL_COUNTS: dict[str, int] = {}


def safe_read_log(path: str) -> dict[str, Any]:
    """Read a log tail with a repeated-call circuit breaker and structured recovery error."""
    call_key = hashlib.sha256(f"read_log:{path}".encode()).hexdigest()
    if FAILED_CALL_COUNTS.get(call_key, 0) >= 2:
        return {
            "error": "circuit_breaker_tripped",
            "action": "Stop retrying this path. Call list_logs_in_region or escalate.",
        }
    log_path = Path(path)
    if not log_path.exists():
        FAILED_CALL_COUNTS[call_key] = FAILED_CALL_COUNTS.get(call_key, 0) + 1
        return {
            "error": "file_not_found",
            "action": "Call list_logs_in_region(region='us-east-1') to find valid filenames.",
        }
    return {"path": path, "tail": log_path.read_text(encoding="utf-8")[-2000:]}
```

---

## 5. Cross-Domain Practice Questions

> 💡 For `S01` (workflow vs. agent), `S02` (GCP `VPC` vs. Managed Agents), `S03` (`PreToolUse` hooks), and `S04` (runaway log agent), practice directly in [`Scenarios.md`](./Scenarios.md). Below is a cross-domain synthesis question combining `D1.1`, `D1.2`, and `D1.3`.

### Q1. Self-Hosted Vertex AI Agent With `CLAUDE.md` Rules & `PreToolUse` Gates
A security team deploys an interactive multi-turn incident-triage agent inside a **Google Cloud Vertex AI `VPC`**. The agent must load project rules from `CLAUDE.md`, enforce a fail-closed `PreToolUse` hook blocking `git push`, and safely extract text from `AssistantMessage` when adaptive thinking is enabled. Which configuration is required?

- **A)** Deploy **Claude Managed Agents** (`managed-agents-2026-04-01`) with `query()` and read `AssistantMessage.content[0].text`.
- **B)** Self-host `ClaudeSDKClient` inside a GCP `VPC` container calling `AnthropicVertex`, pass `setting_sources=["user", "project", "local"]`, attach `HookMatcher(matcher="Bash", ..., on_failure="block")`, and filter `AssistantMessage.content` by `isinstance(block, TextBlock)`.
- **C)** Use the `1P` Anthropic API with `ZDR` enabled so GCP `VPC` residency is satisfied, and omit `setting_sources` so `CLAUDE.md` loads faster.
- **D)** Use `allowed_tools=["Bash"]` to block `git push` and raise `max_turns=50` to handle failed commands.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D1.1` (Cloud Residency), `D1.2` (`ClaudeSDKClient` & Hooks), & `D1.3` (Bounded Execution)
- **Why Correct (`B`):** Managed Agents is unavailable on Vertex AI, so a self-hosted `ClaudeSDKClient` inside the GCP `VPC` is required. Passing `setting_sources` loads `CLAUDE.md`, `HookMatcher(..., on_failure="block")` enforces deterministic fail-closed `PreToolUse` gating, and filtering by `TextBlock` avoids crashing on `ThinkingBlock` at `content[0]`.
- **Why Other Options Are Incorrect:**
  - **A is wrong:** Managed Agents cannot run on Vertex AI, `query()` is stateless, and indexing `content[0].text` fails when `ThinkingBlock` is first.
  - **C is wrong:** `ZDR` governs retention on Anthropic servers—not GCP `VPC` residency—and omitting `setting_sources` skips loading `CLAUDE.md`.
  - **D is wrong:** `allowed_tools` auto-approves tools rather than blocking specific arguments, and raising `max_turns` worsens runaway loops.
- **When to Pick Which (Exam Hint):** Self-host `ClaudeSDKClient` for Vertex AI / Foundry / air-gapped `VPC`s, always pass `setting_sources` for `CLAUDE.md`, use `HookMatcher(..., on_failure="block")` for deterministic gates, and filter `AssistantMessage.content` by block type.

</details>

---

## 6. Self-Check & Exam-Day Memory Hook

**Exam-Day Memory Hook:** *"Use a Python workflow for fixed steps, self-host `ClaudeSDKClient` on Vertex AI or Foundry (`ZDR` != `VPC` residency), pass `setting_sources` for `CLAUDE.md` with `on_failure="block"` hooks, isolate noisy log reads in a worker subagent, and pair structured recovery errors with a repeated-call circuit breaker."*
