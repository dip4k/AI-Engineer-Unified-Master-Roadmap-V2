# CCAR-P Architect Quick-Reference Cheat Sheet

Use this sheet as a plain-English field guide for your exam prep. Every table separates the **core architectural idea** from the **exact platform rules** so you can scan and remember them quickly without wading through dense jargon.

---

## 1. Where Should Claude Run? (Deployment Surface Comparison)

Think of this choice as a trade-off between **where your data is processed** and **how fast you get new Anthropic features**:

| Capability or Constraint | Anthropic API | Amazon Bedrock | Google Vertex AI | Microsoft Foundry |
|---|---|---|---|---|
| **Keeps Processing Inside Your Cloud Account** | No (Zero-Data Retention stops logging, not location) | Yes (inside your AWS region) | Yes (inside your Google Cloud region) | Yes (inside your Azure region) |
| **Speed of New Feature Releases** | Day-one access | Arrives after cloud rollout | Arrives after cloud rollout | Arrives after cloud rollout |
| **Claude Managed Agents (Hosted Loop)** | **Supported (General Availability)** | **Public Preview** *(AWS-hosted)* | **Not available** | **Not available** |
| **Dynamic Filtering** | Supported | Supported (where rolled out) | Supported (where rolled out) | **Blocked (HTTP `400`)** |
| **Agent Skills** | Supported | Supported (where rolled out) | Supported (where rolled out) | **Blocked (HTTP `400`)** |
| **Programmatic Tool Calling** | Supported | Supported (where rolled out) | Supported (where rolled out) | **Blocked (HTTP `400`)** |
| **Files API** | Supported | Use Amazon S3 instead | Use Google Cloud Storage instead | **Blocked (HTTP `400`)** |
| **Who Runs the Agent Loop** | Anthropic or your own code | Your own code (`Agent SDK`) | Your own code (`Agent SDK`) | Your own code (`Agent SDK`) |

---

## 2. How Should Claude Fetch Knowledge? (Retrieval Selection)

Pick the simplest way to get facts into Claude that still fits your document size and speed target:

| Dimension | Put Everything in the Prompt | Pre-Built Search Pipeline (`RAG`) | Agentic Search with Tools |
|---|---|---|---|
| **Best Document Size** | Fits comfortably (`<= 60%` of the context window) | Large knowledge bases (`1M+` tokens) | Live codebases, APIs, or multi-step investigations |
| **How Often Docs Change** | Rarely (static manuals or policies) | Periodically (daily or hourly indexing) | Constantly (real-time data) |
| **Speed Profile** | Fast to moderate when cached | **Fastest and most predictable** | Slowest (takes multiple turns) |
| **Key Setup Rule** | Put static docs *before* the cache breakpoint | Combine keyword + vector search, Contextual Retrieval, and an "I don't know" fallback | Set a step limit (`max_steps`) and return partial notes if a step fails |

---

## 3. When Should a Human Approve an Action? (Reversibility Guide)

Do not ask a human to approve every click, and never trust a model's confidence score for high-stakes actions. Decide based on **whether the action can be undone**:

| Action Type | Everyday Example | Where the Check Belongs | Plain-English Reason |
|---|---|---|---|
| **Read-Only** | Looking up an account or reading a ticket | **No human approval** | Nothing changes, so pausing wastes human time. |
| **Easy to Undo** | Updating a customer's contact address | **No pause; write an audit log** | If something goes wrong, you can roll it back cleanly. |
| **Easy to Lock Down in Code** | Sending a confirmation email | **Code rule, not human review** | Have your app pull the verified email on file instead of letting Claude pick one. |
| **Hard or Impossible to Undo** | Charging a card or deleting production data | **Pause for human approval first** | Once executed, it cannot be undone, even if Claude sounds 99% sure. |

---

## 4. Exact Platform Rules to Remember

Instead of memorizing everything in one breath, group the exact API and Claude Code rules into four simple buckets:

### A. Prompt Caching Rules
- **Put unchanging content first:** Always order your request as **Tools**, then **System Prompt**, then **User Messages**. If a user ID or timestamp appears at the very top, caching fails completely.
- **Keep session settings steady:** Changing `tool_choice`, reasoning `effort`, or `citations` mid-conversation breaks the cache for later turns.
- **Meet the minimum prefix size** (if your static prefix is shorter, caching is silently skipped):
  - **`512` tokens:** Claude `5.2` and `5.5` models
  - **`1,024` tokens:** `claude-sonnet-4-6`, `claude-sonnet-4-8`, and `claude-sonnet-5`
  - **`2,048` tokens:** `claude-opus-4-7`
  - **`4,096` tokens:** `claude-opus-4-5`, `claude-opus-4-6`, and `claude-haiku-4-5`

### B. Reasoning, Formatting & Long Sessions
- **Adaptive thinking on `4.7+` and `5.x`:** Use `thinking={"type": "adaptive"}` paired with `output_config={"effort": ...}`. Sending the older `budget_tokens` parameter returns an HTTP `400` error.
- **Structured JSON without prefill:** Starting an assistant message with `"{"` returns HTTP `400` on Claude `4.6+` and `5.x`. Use `output_config={"format": ...}` or `.parse()` instead.
- **Do not mix Structured Outputs and Citations:** Turning both on in the same API call is unsupported.
- **Long-running session compaction:** Use `compact-2026-01-12` for automatic threshold-based compaction (note that it cannot be combined with `context-management-2025-06-27`), or `compact-2026-09-04` to compact on demand. Always pin exact IDs, dates, and dollar amounts outside summaries so they are never rounded away.

### C. Connecting Tools Safely (`MCP` & Python)
- **Modern Python `MCP` (`mcp>=2.0.0`):** Use `MCPServer` (from `mcp.server`) and `streamable_http_client`.
- **Where config files live:** Put shared team tool configs in `.mcp.json` (using `${ENV_VAR}` placeholders instead of hardcoded secrets) and personal laptop overrides in `~/.claude.json`.

### D. Claude Code in Teams & Automation
- **Unattended `CI` pipelines:** Run with **`dontAsk`** plus an explicit allowlist of safe tools. Save `bypassPermissions` strictly for isolated, disposable sandboxes with zero production secrets.
- **Noisy skills & code review:** Add `context: fork` in `SKILL.md` so noisy test or log output stays out of the main chat, and always send AI-written code to a **fresh reviewer session** rather than asking the same chat to review its own work.

---

## 5. Look-Alike Pairs That Trip Candidates Up

| Look-Alike Pair | How They Actually Differ in Plain English |
|---|---|
| **`isError` (`MCP`) vs. `is_error` (Messages API)** | `MCP` tool servers use camelCase `isError`, while the Messages API uses snake_case `is_error`. Also remember: finding **zero matching records** is a normal empty result (`isError: false`), not an error. |
| **`tool_choice` with Thinking Enabled** | When extended or adaptive thinking is turned on, `tool_choice` can only be `"auto"` or `"none"`. Forcing `"any"` or a specific tool returns HTTP `400`. |
| **`.mcp.json` vs. `~/.claude.json`** | `.mcp.json` is checked into Git for the whole team (with `${ENV_VAR}` secrets), while `~/.claude.json` holds your personal settings on your own laptop. |
| **`--allowedTools` vs. `--tools` (CLI)** | `--allowedTools` auto-approves matching tools without prompting you, while `--tools` controls which built-in tools are available in the session at all. |
| **`Glob` vs. `Grep` vs. `Edit` Fallback** | Use `Glob` to find file names, `Grep` to search text inside files, and `Edit` when you have a unique anchor string. If the match is not unique, add more surrounding context or fall back to `Read` + `Write`. |

---

## 6. Six High-Frequency Exam Traps

1. **Zero-Data Retention is not cloud residency:** Turning on Zero-Data Retention (`ZDR`) on the Anthropic API means Anthropic does not store your data afterward—it does *not* keep processing inside your AWS, Google Cloud, or Azure account.
2. **Longer timeouts do not prevent duplicate payments:** If a network retry happens after a payment tool already ran, only a unique **idempotency key** on the tool server stops a double charge. (The `/v1/messages` endpoint does not accept `Idempotency-Key`.)
3. **One test run is not enough:** Because model outputs vary slightly from run to run, comparing two prompts with a single trial per test case hides random noise. Always run multiple paired trials.
4. **Never gate irreversible actions on model confidence:** A model can sound very confident while being wrong. Always put a deterministic human approval step in front of irreversible actions.
5. **Do not hide timeouts behind empty lists:** Returning `[]` when a database times out looks like "no results found." Return a clear error object (`isError: true`) so the orchestrator knows something broke.
6. **Never average conflicting facts or add a second LLM just to format JSON:** If two sources disagree (like `$1.2B` vs. `$1.4B`), show both with their dates and citations rather than inventing `$1.3B`. And enforce JSON schemas on the *first* model call using `output_config.format`.

---

## 7. Quick Check for Domains 6 & 7

### Domain 6: Stakeholder Communication & Lifecycle (`7%`)
- **Push back on impossible promises:** Replace `"100% accuracy"` or `"zero hallucinations in 300 ms"` with measurable goals like golden-set groundedness (`>= 98%`), clear "I don't know" rules, and realistic response-time targets.
- **Write honest Architecture Decision Records (`ADR`s):** Name the binding constraint, what you gave up, and what risks still remain—never claim a system prompt eliminates security risk completely.
- **Complete the operations handoff:** Before launch, give the on-call team exact pinned model IDs, retirement dates, fallback triggers, quota alerts, and clear ownership for every external tool server.

### Domain 7: Developer Productivity & Enablement (`8%`)
- **Plugins for sharing, Managed Settings for safety:** Share proven workflows across teams as **versioned plugins** in an internal marketplace, and lock down security rules centrally with **managed settings**.
- **Know all six Claude Code permission modes:** `default` (asks first), `acceptEdits` (auto-approves file edits, asks for commands), `plan` (read-only), `auto` (policy classifier checks safety), `dontAsk` (denies anything not pre-approved—best for `CI`), and `bypassPermissions` (skips all checks—isolated sandboxes only).
- **Keep humans accountable for code:** Require human Pull Request (`PR`) ownership, automated test gates, and fresh-context code review.
