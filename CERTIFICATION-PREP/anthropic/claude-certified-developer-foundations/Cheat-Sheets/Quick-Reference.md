# ⚡ `CCDV-F` Quick-Reference Cheat Sheet (`v1.1`)

> 🎯 **How to Use This Sheet:** Keep this reference open while working through practice labs and `Mock-Exam-1` through `Mock-Exam-8` to verify syntax, thresholds, and core patterns. For side-by-side distractor traps and HTTP error elimination, use [Exam-Distractors-and-Lookalikes.md](./Exam-Distractors-and-Lookalikes.md). For the full printable guide, use [CCDV-F-Complete-Exam-Refresher.md](../Refreshers/CCDV-F-Complete-Exam-Refresher.md).

---

## 📋 1. Exam Logistics & Domain Weights (`v1.1`, Effective Dec 7, 2026)

- 📝 **Format & Passing Score:** The exam consists of **70 scenario-based items** (**60** scored items and **10** unscored pretest items) over **120 minutes**, which gives you roughly `1.7` minutes per question. You need a scaled score of **`720`** on a `100–1,000` scale to pass. Registration costs **`$125 USD`**, and certification remains valid for **12 months** with a free Partner Academy renewal assessment.
- 📊 **Domain Weights (Top 4 Domains Account for `64%` of the Exam):**
  - 🌐 **D2 Applications and Integration (`20%`)**, 🤖 **D1 Agents and Workflows (`17%`)**, ✍️ **D6 Prompt and Context Engineering (`15%`)**, and 💰 **D5 Model Selection and Optimization (`12%`)**.
  - 🧪 **D4 Eval, Testing, and Debugging (`10%`)**, 🛠️ **D8 Tools and MCP (`10%`)**, 💻 **D3 Claude Code (`8%`)**, and 🔒 **D7 Security and Safety (`8%`)**.

---

## 🤖 2. Agents, Workflows & Agent SDK (`D1` — `17%`)

| Topic | ✅ Correct `v1.1` Pattern | ❌ Common Exam Trap |
|---|---|---|
| **Workflow vs. Agent** | Choose a deterministic **Workflow** (`Prompt Chaining`, `Routing`, or `Parallelization`) when the steps are fixed and auditable. Reserve **Orchestrator-Workers** or a **Bounded Agent** (capped with `max_turns`) for open-ended investigations where the step count cannot be known in advance. | Teams mistakenly deploy an autonomous multi-agent swarm for a fixed 3-step pipeline, or split one small `4,000`-token contract across six tightly coupled subagents. |
| **SDK Entry Points & Telemetry** | Use **`query()`** for stateless one-shot tasks, and use **`ClaudeSDKClient`** (with `ClaudeAgentOptions` and `permission_mode`) when you need multi-turn state, custom tools, or hooks. Always consume `AssistantMessage` blocks until the final **`ResultMessage`**, which reports `.result`, `.is_error`, and `.num_turns`. | Developers sometimes pick `query()` when `PreToolUse` hooks are required, or try to read final run telemetry from `AssistantMessage` instead of waiting for `ResultMessage`. |
| **SDK Tools & `setting_sources`** | The Agent SDK includes built-in Claude Code tools (`Read`, `Write`, `Edit`, `Bash`, `Glob`, `Grep`, `Agent`). Use `allowed_tools` to auto-approve tools, `tools` to restrict which tools exist, and `disallowed_tools` to block specific tools. Register custom tools with `@tool` and `create_sdk_mcp_server()` (named `mcp__<server>__<tool>`), and include **`"project"`** in **`setting_sources`** (such as `["user", "project"]`) because passing `["user"]` alone replaces the defaults and ignores `./CLAUDE.md` and `.claude/settings.json`. | Passing `setting_sources=["user"]` causes the SDK to ignore repository `CLAUDE.md` files and hooks, and developers also confuse the SDK with the Raw Messages API (which has zero built-in tools). |
| **Deterministic Hooks** | Use **`PreToolUse`** hooks to intercept tool calls before execution by returning a `permissionDecision` (`"deny"`, `"defer"`, `"ask"`, or `"allow"`, where conflicts resolve as `deny > defer > ask > allow`). Always set **`on_failure="block"`** and catch exceptions explicitly so safety checks **fail closed** if a hook crashes or times out. Use **`PostToolUse`** (`additionalContext`) to feed post-edit check results back to Claude, and use **`Stop`** (`{"decision": "block"}`) to require missing final checks before finishing. | Relying on `"CRITICAL: NEVER..."` in the system prompt leaves enforcement probabilistic, letting a hook exception fail open allows forbidden calls to run, and returning `{"decision": "block"}` from `PreToolUse` uses the wrong schema. |
| **Subagent Isolation & Resumption** | Subagents start with **empty memory (`[]`)**, so keep the topology flat (hub-and-spoke), pass agreed facts explicitly in the handoff prompt, and spawn independent `Agent` calls in a single turn. When a follow-up question needs detail from a long document a subagent already read, **resume that subagent by its `agent ID`** instead of re-reading from scratch. | Letting 30k-token log searches pollute the orchestrator's context degrades reasoning, while spawning a fresh subagent forces it to re-read a 300-page document it already inspected. |
| **History, Loops & Compaction** | Preserve **`ThinkingBlock` (`signature`) verbatim**, replay `pause_turn` assistant turns unchanged, and terminate custom loops when **`stop_reason != "tool_use"`** (treating `"end_turn"` as finished). Place standing rules in project-root `CLAUDE.md` (which reloads after a **`compact_boundary`** event) and back hard bans with a hook or deny rule. | Stripping `thinking` blocks triggers `HTTP 400`, polling for a magic string like `TASK COMPLETE` can spin for 400 turns, and placing permanent rules only in turn-1 prompts risks losing them during compaction. |
| **Runtime Parity & Sandboxes** | Use **self-hosted `claude-agent-sdk`** on Google Vertex AI, Microsoft Foundry, or air-gapped Virtual Private Clouds (`VPCs`). On the First-Party (`1P`) Anthropic API, you can use **Claude Managed Agents** (`managed-agents-2026-04-01`)—choosing a **self-hosted sandbox** when Anthropic should manage the loop while tools and network egress stay inside your private network. | Choosing **Claude Managed Agents** on **Vertex AI** or **Microsoft Foundry** fails because it is unsupported there, and choosing the default cloud sandbox fails when tools must reach private-network repositories. |

---

## 🌐 3. Messages API, Streaming, Vision & Resilience (`D2` — `20%`)

| Topic | ✅ Correct `v1.1` Pattern | ❌ Common Exam Trap |
|---|---|---|
| **Adaptive Thinking (`4.7+` / `5.x`)** | Enable **`thinking={"type": "adaptive"}`** and steer reasoning depth with **`output_config={"effort": "low" \| "medium" \| "high" \| "xhigh" \| "max"}`**. | Passing manual `budget_tokens` causes an immediate `HTTP 400` error on `4.7+` and `5.x` models. |
| **Structured Output & `tool_result` Layout** | Use **`output_config={"format": ...}`** on `.create()`, or **`output_format=PydanticModel`** on `.parse()` and `.stream()`. When returning parallel tool outputs, place **all** `tool_result` blocks in **one** `user` message immediately after the `assistant` turn, **before** any `text` block. | Combining `output_config.format` with **Citations** returns `HTTP 400`, using assistant prefill on `4.6+` returns `HTTP 400`, and splitting parallel `tool_result` blocks across two `user` messages also fails with `HTTP 400`. |
| **Streaming (`SSE`) & Tool Deltas** | Use **`AsyncAnthropic`** (`async with client.messages.stream(...)`) in asynchronous services so network calls do not block the event loop. Consume the Server-Sent Events (`SSE`) stream until **`message_stop`** arrives, and read the final **`stop_reason`** from **`message_delta`**. Even if the initial HTTP status was `200`, treat any mid-stream `event: error` as a failed request and discard the partial text. When tool arguments arrive as streamed JSON fragments (`partial_json` inside `input_json_delta` events), collect the fragments separately for each block `index` and parse the complete JSON string only after **`content_block_stop`** signals that the block has finished. | Exiting the stream loop on `content_block_stop` cuts off text after a thinking block, saving partial drafts after an SSE `error` corrupts output, and calling `json.loads()` on every `input_json_delta` risks dispatching truncated tool arguments. |
| **Retries & Error Semantics** | Retry transient **`429 rate_limit_error`** (waiting for `Retry-After`), **`5xx`**, **`529 overloaded_error`**, and timeouts using **exponential backoff with jitter**. Switch long report generations to `stream=True` or the Batch API to prevent client read timeouts. | Retrying **`400`**, **`401`/`403`**, **`stop_reason == "refusal"`**, or **`429 enforced_spend_limit_reached`** wastes quota because none of those failures resolve on retry. |
| **Vision & Files API** | Pre-resize images to **`<= 1568px`** on the long edge (or **`2576px`** for `4.7+`/`5.x` high-resolution modes), because images above `2000px` in multi-image requests or `8000px` on any edge return `HTTP 400`. When reading small handwritten details in large photos, crop to the region of interest and place the **image before the question text**. On the `1P` API, use the **Files API (`500 MB`)** with `document` blocks for PDF and plain text, convert `.docx` files to text or PDF before uploading, and pass `.csv` files in a **`container_upload`** block with code execution to compute exact totals; Bedrock and Vertex AI cap inline payloads at **`32 MB`**. | Sending uncropped `6000x4000` photos makes small corner handwriting illegible after downscaling, passing raw `.docx` or `.csv` files in `document` blocks triggers `HTTP 400`, and calling the **Files API** on **Microsoft Foundry** fails with `HTTP 400`. |
| **Application Boundary & CI Plugins** | The Raw Messages API is **stateless** (unlike `claude.ai` Projects or Claude Code), so your backend owns conversation history, Personally Identifiable Information (`PII`) scrubbing, and loading `CLAUDE.md` rules into `system`. On fresh Continuous Integration (`CI`) runners, run `claude plugin install` because `.claude/settings.json` alone only declares plugins. | Assuming `claude.ai` instructions or `CLAUDE.md` apply automatically to `/v1/messages` causes services to ignore team conventions, and skipping `claude plugin install` causes fresh CI jobs to fail on missing skills. |
| **Message Batches API** | Use the Batch API for a **`50%` cost discount** and a **`24h` Service Level Agreement (`SLA`)**, supporting up to **`100k` requests or `256 MB`** with **`29d` retention** (excluded from Zero Data Retention (`ZDR`)). Always correlate outputs by **`custom_id`**, resubmitting `expired` or `errored` items and fixing `invalid` items first. | Using the Batch API violates strict **`ZDR` or Health Insurance Portability and Accountability Act (`HIPAA`)** rules, pairing results by line position scrambles outputs, and re-running the entire batch wastes money on partial failures. |

---

## 💰 4. Model Selection, Cost & Prompt Caching (`D5` — `12%`)

- 🧱 **Cache Prefix Order:** Prompt caching hashes an exact byte-for-byte prefix in the fixed order **`Tools -> System -> Messages`** (with up to **4 breakpoints**). Use a **rolling breakpoint** (or top-level automatic caching) in long multi-turn conversations so growing history hits the cache instead of re-billing every turn from scratch.
- 📏 **Minimum Token Floors:** Prompt caching silently skips activation when the prefix up to a breakpoint is shorter than the model's minimum floor: **`512`** tokens for `5.2` and `5.5` models, **`1,024`** tokens for `sonnet-4-6`, `4-8`, and `sonnet-5`, **`2,048`** tokens for `opus-4-7`, and **`4,096`** tokens for `opus-4-5`, `4-6`, and `haiku-4-5`.
- 💵 **Pricing, `TTL` & Cliffs:** A `5`-minute (`5m`) cache write costs **`1.25x`** base input and a `1`-hour (`1h`) write costs **`2.0x`**, while a cache read costs **`0.05x`** (`sonnet-5-5` / `opus-5-5`) or **`0.1x`** (`haiku-5-5` / `4.x`). Steady traffic that refreshes the cache within its Time To Live (`TTL`) yields roughly **`90%` prefix savings** (one write at `1.25x` followed by `999` reads at `0.1x`). Switch to **`1h` TTL** when tool calls take **6–9 minutes** between turns, because a `5m` cache expires before every next turn. Watch for **`claude-haiku-5-5`'s `5x` input price cliff above `100K` tokens**.
- 🧠 **`max_tokens` & Output-Dominated Cost:** The `max_tokens` parameter caps **thinking tokens and visible text together**. When a response ends with `stop_reason == "max_tokens"` and only one or two sentences of visible text, internal thinking tokens consumed the budget. Because output tokens cost **3x–5x** as much as input tokens, when `output_tokens` dominate spend (for example, `2,800` output tokens vs. `1,200` input tokens means output drives roughly `92%` of total cost), lower `output_config.effort` and remove prose using `output_config.format`.
- 📌 **Model Lifecycle & Sampling:** Pin dated snapshots in production (**`claude-sonnet-4-5-20250929`** retired `2026-11-30`; **`claude-opus-4-5-20251101`** retires `2027-01-22`), evaluate regressions **per segment** rather than relying only on aggregate averages, and never pass **`temperature`**, **`top_p`**, or **`top_k`** (they return `HTTP 400` on `4.7+`/`5.x`, extended thinking, and API version **`2026-10-21`**).

---

## ✍️ 5. Context Engineering, Grounding & Evals (`D6` `15%` & `D4` `10%`)

- 🧹 **Pruning vs. Compaction vs. Fresh Session:** Use **`clear_tool_uses_20250919`** to prune stale tool outputs, and pair it with **`compact-2026-09-04`** (on-demand compaction)—never combine `compact-2026-01-12` (threshold compaction) with `context-management-2025-06-27` (`HTTP 400`). For plain-dialogue 200-turn sessions with few tool calls, use compaction with custom instructions to preserve early decisions; when switching to an unrelated task after repeated compactions, start a **fresh session (`/clear`)**.
- 📚 **Full-Context vs. Hybrid `RAG`:** For a stable corpus that fits comfortably in context (**`<= 80K–100K` tokens**), place the full corpus behind a `cache_control` breakpoint. For huge (`> 100K` to millions of tokens) or hourly-changing corpora, use **Hybrid Retrieval-Augmented Generation (`RAG`)**—combining Best Matching 25 (`BM25`) keyword search, vector search, and reranking—against a continuously updated index.
- 🏷️ **Prompt Revision, Structured Outputs & Grounding (`D6.2`–`D6.4`):**
  - Replace over-emphatic legacy instructions (`"CRITICAL: MUST ALWAYS"`) with calm, conditional guidance so newer models do not over-trigger tools on greetings.
  - Wrap untrusted sources in escaped XML tags (`<document id="...">`), require **`"not found"`** abstention when evidence is absent, and present conflicting figures side-by-side rather than averaging them. Citations return **1-indexed page numbers** for PDFs (`start_page_number`) and **0-indexed character offsets** for plain text (`start_char_index`).
  - Always check **`stop_reason`** (`max_tokens` or `refusal`) before calling `json.loads()`, and validate **business rules in Python code** after parsing because structured outputs do not enforce JSON Schema range keywords like `minimum: 1` or future-date rules. For legacy endpoints that cannot use structured outputs, extract the JSON object from Markdown fences, validate it against your schema, and run one bounded retry with the error message before falling back.
- 📊 **`pass@k` vs. `pass^k`:** **`pass@k`** ($1 - (1-p)^k$) measures whether at least `1` of `k` trials succeeds (useful when a human picks the winner), whereas **`pass^k`** ($p^k$) measures whether **all `k`** trials succeed (required for automated production workflows).
- 🎯 **Metrics & Layer Isolation (`D4`):** Optimize **Precision** when false positives are costly (such as blocking valid refunds), **Recall** when false negatives are dangerous (such as missed fraud tickets), and **F1** for balanced trade-offs. When debugging traces, **isolate integration-layer bugs first** (empty retrieval `[]`, comma-unsafe parsers turning `"1,250.00"` into `1.0`, or omitted tools on turn 2) before editing prompts; when outputs vary on borderline inputs, clarify overlapping label definitions.
- ⚖️ **LLM-as-Judge & Stratified Audits:** Always run fast **Tier 1 deterministic `unittest`** property checks first, and never rely on character-exact string equality for sampled text. Before giving an LLM-as-judge gating authority, calibrate it against a **held-out** set of human labels (`Cohen's κ >= 0.7`) rather than only the examples you used to tune the rubric. Even when overall accuracy reaches `98%`, maintain **5–10% stratified human audits** so **Simpson's Paradox** cannot hide failures on rare segments.

---

## 🔒 6. Security & Guardrails (`D7` — `8%`)

- 🛡️ **Indirect Prompt Injection & `HITL`:** Treat emails, web pages, database notes, and Model Context Protocol (`MCP`) outputs as **untrusted data**: return fetched pages inside `tool_result` (never in `system`) and wrap untrusted text in `html.escape()` XML delimiters. Parse untrusted inputs inside a **tool-less quarantine subagent** (`tools=[]`), remove any unnecessary write tools (least privilege), and gate high-risk mutations with Human-in-the-Loop (`HITL`) approval (`"ask"` or `"defer"` paired with an out-of-band token) alongside backend Role-Based Access Control (`RBAC`).
- ⚙️ **Permission Evaluation Order (`bypassPermissions` vs. `PreToolUse`):** In the Agent SDK, permission checks run in a fixed five-step order: first **`PreToolUse` hooks**, then **`deny` and `ask` rules**, then **`permission_mode`**, then **`allow` rules**, and finally **`can_use_tool`**. Because `bypassPermissions` approves calls *before* `can_use_tool` is consulted, any invariant that must always hold (such as blocking `git push` to `main` or non-`SELECT` SQL) belongs in a **fail-closed `PreToolUse` hook** (`on_failure="block"`).
- 🧱 **Network, Path & Sandbox Defense:** Enforce **domain allowlists** inside `fetch_url` in code so injected prompts cannot exfiltrate data via query strings, and reject Server-Side Request Forgery (`SSRF`) targets such as private IPs and `169.254.169.254` metadata endpoints. Canonicalize file paths (`Path.resolve()`) against `../` traversal, isolate bash execution with `srt` sandboxing, and defend against jailbreaks by layering a lightweight classifier, clear `system` boundaries, and monitoring for repeated attempts.
- 🔑 **API Key Hygiene:** Never embed `ANTHROPIC_API_KEY` in browser Single-Page Applications (`SPAs`) or mobile binaries. Route client traffic through an authenticated **server-side backend proxy** holding per-environment **workspace-scoped keys** (`dev`, `staging`, and `prod`, reserving Admin keys strictly for org management). On iOS and macOS only, Apple `App Attest` can issue short-lived app-attested tokens without shipping a key, though it identifies the app rather than the user.

---

## 🛠️ 7. Tools & MCP (`mcp>=2.3.0`, `D8` — `10%`)

- 🔌 **MCP Python SDK v2:** Import **`from mcp.server import MCPServer`** (renamed from `FastMCP`), **`Client(transport)`**, and **`streamable_http_client`** (renamed from `streamablehttp_client`). Test servers locally with **MCP Inspector** (`npx @modelcontextprotocol/inspector`), and treat **`ToolAnnotations`** (`readOnlyHint`, `destructiveHint`) as **untrusted advisory hints** rather than a security lock.
- 🎛️ **Three MCP Primitives (Who Controls Each):** **Tools** are actions called by the model (`place_order`), **Resources** are read-only data attached by the host app (`catalog://schema`), and **Prompts** are templates invoked by the human user from a menu.
- 🧭 **Capability Mechanism Selection:** Choose a **Skill (`SKILL.md`)** for a team-maintained multi-step procedure with no external I/O, a **Built-in Tool** (`web_search`) for vendor-hosted public capabilities, a **Custom Client Tool** for single-app logic inside your private network, and an **MCP Server** for shared external I/O across multiple clients. Use `stdio` transport for local single-user tools, and deploy shared remote servers over **Streamable HTTP** secured with **OAuth 2.1** (`RFC 9728`, `8707`, and `9207`) and **`Origin` header validation**.
- 🔧 **Tool Catalog Scale & Recovery:** Enforce irreversible thresholds (such as refunds over `$200`) in **tool or hook code**, not descriptions. Return **`is_error: true`** with an actionable format hint (`"Expected YYYY-MM-DD"`) on validation failures, and **`is_error: false`** on valid `0`-hit searches. When `50–140+` MCP tools bloat tokens and cause duplicate confusion, **consolidate overlapping tools, prefix names with their service**, and enable **`tool_search`** with `defer_loading: true`.

---

## 💻 8. Claude Code (`D3` — `8%`)

- 🌐 **Five Surfaces & Config Precedence:** Claude Code runs across the **Command-Line Interface (`CLI`)**, **desktop app**, **Integrated Development Environment (`IDE`)**, **web (`claude.ai/code`)**, and **mobile**. Cloud sessions start from a fresh repository clone and **do not read local `~/.claude/`**. Permission settings resolve by strict override—from Enterprise Managed Policy down to CLI flags, `.claude/settings.local.json`, `.claude/settings.json`, and `~/.claude/settings.json`—and **`deny` rules always override `ask` and `allow` rules**, whereas `CLAUDE.md` files concatenate across levels.
- 🛡️ **Permission Modes & Shared CI:** Use **`plan`** for read-only exploration, and **`dontAsk`** with explicit allow rules for unattended CI (on untrusted CI folders, pass allow rules via `--allowedTools` or user/managed settings rather than repo `settings.json`). Reserve **`bypassPermissions`** strictly for isolated containers. On shared CI checkouts, capture `session_id` from `--output-format json` and pass **`--resume <session_id>`** instead of `--continue`.
- 🧩 **Extension Mechanisms:**
  - **Path-Scoped Rules (`.claude/rules/*.md`):** Use `paths:` YAML globs (such as `paths: ["**/*.test.ts"]`) so one file auto-loads across all matching monorepo packages only when relevant.
  - **Skills (`SKILL.md`):** Use `context: fork` to run noisy procedures in an isolated subagent, and set **`disable-model-invocation: true`** on side-effecting workflows (such as production releases) so engineers trigger them manually via slash command.
  - **Plugins & MCP Config:** Bundle skills, subagents, hooks, and `.mcp.json` (using `${ENV_VAR}` placeholders so secrets are never committed to Git) into a versioned **Plugin** (`.claude-plugin/plugin.json`) distributed via a marketplace. Remember to run `claude plugin install` in fresh CI runners, and keep personal MCP servers in `~/.claude.json`.

> 🎯 **Look-Alike Pairs, HTTP Error Matrix & Red-Flag Distractors:** See [Exam-Distractors-and-Lookalikes.md](./Exam-Distractors-and-Lookalikes.md) for side-by-side distractor elimination tables.

---

## 💻 9. High-Yield Code, Response & CLI Patterns (`D1`–`D8`)

### A. Messages API Response, `SSE` Terminal Check & Token Accounting (`D2`, `D5`)
```python
# Non-streaming: branch on stop_reason and filter blocks by type (never content[0].text)
if response.stop_reason == "tool_use":
    tool_calls = [block for block in response.content if block.type == "tool_use"]
elif response.stop_reason == "end_turn":
    reply_text = "".join(block.text for block in response.content if block.type == "text")

# Pre-flight token count (zero inference cost) & full usage accounting
preflight_tokens = client.messages.count_tokens(model="claude-haiku-5-5", messages=messages).input_tokens
total_input_tokens = (
    response.usage.input_tokens
    + (response.usage.cache_creation_input_tokens or 0)
    + (response.usage.cache_read_input_tokens or 0)
)
# tool_choice modes: "auto" | "none" | "any" | {"type": "tool", "name": "..."}
# (with thinking enabled, ONLY "auto" or "none" is valid; add "disable_parallel_tool_use": True for <=1 call/turn)
```
- **What constitutes a full response:** In non-streaming calls, verify `HTTP 200` and `stop_reason == "end_turn"`; in streaming calls, consume events until **`message_stop`** without a mid-stream `event: error` while reading `stop_reason` from **`message_delta`** (and buffering `input_json_delta` per block `index` until `content_block_stop`).
- **`429` error body check:** Retry `error.type == "rate_limit_error"` with jittered backoff, and **never** retry `"enforced_spend_limit_reached"`.

### B. `claude-agent-sdk` Stream, Subagent & Hook Return Shapes (`D1`, `D7`)
```python
# Full response = terminal ResultMessage (do not stop on first AssistantMessage)
# Subtypes: "success" | "error_max_turns" | "error_max_budget_usd" | "error_during_execution"
async for message in client.receive_response():
    if isinstance(message, AssistantMessage):
        text_blocks = [block.text for block in message.content if isinstance(block, TextBlock)]
    elif isinstance(message, ResultMessage):
        assert not message.is_error and message.subtype == "success", message.result

# Tool-less quarantine subagent vs. PreToolUse/Stop hook return shapes:
quarantine = AgentDefinition(description="...", prompt="...", tools=[])
# PreToolUse (use on_failure="block" on HookMatcher):
{
    "hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": "...",
    }
}
# Stop:
{
    "decision": "block",
    "reason": "Run unit tests before finishing.",
}
```

### C. Claude Code Session, MCP & Headless `CI` Commands (`D3`)
```bash
claude -c                                    # Continue most recent session in current directory
claude -r [id|name|path]                     # Resume via picker (no arg), session ID, /rename name, or .jsonl path (--from-pr for PRs)
claude -r "auth-refactor" --fork-session     # Branch resumed session into new ID without mutating original
claude -w feature-oauth                      # Isolated Git worktree for parallel editing
claude mcp add --scope project orders -- uv run orders_mcp.py   # Writes ./.mcp.json (--scope user/local writes ~/.claude.json)
claude -p "Audit diff" --bare --tools "Read,Grep" --allowedTools "Read,Grep" --permission-mode dontAsk --output-format json
claude -p "Stream audit" --permission-mode dontAsk --output-format stream-json --verbose  # --verbose required with -p + stream-json
# JSON output fields to check: {"type":"result","subtype":"success","is_error":false,"session_id":"..."}
```
- **Interactive commands:** Use `/clear` when starting a new unrelated task, `/compact` to summarize the same long task, `/rename <name>` to name a session for `--resume`, and `/context`, `/cost`, `/permissions`, or `/mcp` to inspect runtime state.

### D. MCP `CallToolResult`, `tool_search` & Context Betas (`D6`, `D8`)
```python
# MCP CallToolResult (camelCase isError) vs. Messages API tool_result (snake_case is_error); 0 hits = false
{
    "isError": False,
    "content": [{"type": "text", "text": "{\"count\": 0, \"orders\": []}"}],
}
{
    "type": "tool_result",
    "tool_use_id": "toolu_01N8",
    "is_error": False,
    "content": "{\"count\": 0}",
}

# Large tool catalog (45+ tools): defer specialist schemas & keep >= 1 core tool non-deferred
tools = [
    {"type": "tool_search_tool_bm25_20251119", "name": "tool_search_tool_bm25"},
    core_tool,
    {**spec_tool, "defer_loading": True},
]
# Test local MCP server interactively: npx @modelcontextprotocol/inspector
```
