# ⚡ `CCDV-F` Quick-Reference Cheat Sheet (`v1.1`)

> 🎯 **How to Use This Sheet:** Keep this open during practice labs and `Mock-Exam-1`..`6` reviews. **Highlighted terms** (`bold` + `code`) mark exact `CCDV-F v1.1` exam discriminators.

---

## 📋 1. Exam Logistics & Domain Weights (`v1.1`, Effective Dec 7, 2026)
- 📝 **Format:** **70 items** (`60` scored + `10` unscored pretest) · **⏱️ 120 minutes** (~1.7 min/item) · **🎯 Passing Score:** **`720`** on a `100–1,000` scale · **💵 Fee:** **`$125 USD`** · **🔄 Validity:** **12 months** (free Partner Academy renewal).
- 📊 **Domain Weights (Top 4 = `64%`):**
  - 🌐 **D2 Applications & Integration (`20%`)** | 🤖 **D1 Agents & Workflows (`17%`)** | ✍️ **D6 Prompt & Context (`15%`)** | 💰 **D5 Model Selection & Opt (`12%`)**
  - 🧪 **D4 Eval, Testing & Debug (`10%`)** | 🛠️ **D8 Tools & MCP (`10%`)** | 💻 **D3 Claude Code (`8%`)** | 🔒 **D7 Security & Safety (`8%`)**

---

## 🤖 2. Agents, Workflows & Agent SDK (`D1` — `17%`)
| Topic | ✅ Correct `v1.1` Pattern | ❌ Common Exam Trap |
|---|---|---|
| **Workflow vs. Agent** | Fixed, known steps → **Workflow** (`Prompt Chaining`, `Routing`, `Parallelization`). Unknown step count → **Orchestrator-Workers** or **Bounded Agent** (`max_turns`). | Using an autonomous multi-agent swarm for a fixed 3-step invoice pipeline. |
| **SDK Entry Points & Response Parsing** | Use **`query()`** for one-shot stateless runs, and use **`ClaudeSDKClient`** (`ClaudeAgentOptions`, `permission_mode`) when you need multi-turn state, custom tools, or hooks. The stream yields `AssistantMessage` (`TextBlock` / `ToolUseBlock`) followed by a final **`ResultMessage`** containing `.result`, `.is_error`, and `.num_turns`. | Using `query()` when `PreToolUse` hooks are needed, or reading final telemetry from `AssistantMessage` instead of `ResultMessage`. |
| **SDK Tools & Config Loading** | The SDK includes built-in Claude Code tools (`Read`, `Write`, `Edit`, `Bash`, `Glob`, `Grep`, `Agent`, etc.). Use `allowed_tools` to auto-approve, `tools` to restrict available tools, and `disallowed_tools` to block them. Register custom tools with `@tool` + `create_sdk_mcp_server()` (named **`mcp__<server>__<tool>`**), and pass **`setting_sources=["user","project","local"]`** to load `CLAUDE.md`. | Assuming `claude-agent-sdk` loads `CLAUDE.md` without `setting_sources`, or assuming the Raw Messages API has built-in tools (`0` by default). |
| **Deterministic Hooks** | **`PreToolUse`** (`permissionDecision`: `"deny"`/`"defer"`/`"ask"`/`"allow"`, priority **`deny > defer > ask > allow`**) with **`on_failure="block"`**. **`Stop`** uses `{"decision": "block"}`. | Relying on `"CRITICAL: NEVER..."` in the system prompt, or returning `decision: "block"` from `PreToolUse`. |
| **Subagent Isolation** | Subagents start with **empty memory (`[]`)**; keep topology flat (hub-and-spoke) and spawn independent `Agent` calls in **one turn**. | Letting 30k-token log searches pollute the orchestrator's context window. |
| **History Invariants** | Preserve **`ThinkingBlock` (`signature`) verbatim**; replay `pause_turn` assistant turn unchanged. | Stripping `thinking` blocks to "save tokens" (triggers **HTTP `400`**). |
| **Runtime Parity** | **Self-hosted `claude-agent-sdk`** for Bedrock, Vertex AI, Microsoft Foundry, or custom VPC (**Claude Managed Agents** is 1P API GA, **Bedrock Public Preview via AgentCore**). | Picking **Claude Managed Agents** (`managed-agents-2026-04-01`) on **Vertex AI** or **Microsoft Foundry** (unsupported!). |

---

## 🌐 3. Messages API, Streaming, Vision & Resilience (`D2` — `20%`)
| Topic | ✅ Correct `v1.1` Pattern | ❌ Common Exam Trap |
|---|---|---|
| **Adaptive Thinking (`4.7+` / `5.x`)** | **`thinking={"type": "adaptive"}`** + **`output_config={"effort": "low"\|"medium"\|"high"\|"max"}`**. | Passing `budget_tokens` (`400` on `4.7+`/`5.x`). |
| **Structured Output** | **`output_config={"format": ...}`** on `.create()`, or **`output_format=PydanticModel`** on `.parse()`/`.stream()`. | Combining `output_config.format` with **Citations** (`400`), or using **assistant prefill** on `4.6+` (`400`). |
| **Streaming SSE** | Use **`AsyncAnthropic`** (`async with client.messages.stream(...)`) for concurrent I/O; terminal event = **`message_stop`**; read **`stop_reason`** from **`message_delta`** (`end_turn`, `tool_use`, `max_tokens`, `refusal`). | Breaking out of the stream loop on **`content_block_stop`**. |
| **Retries & Errors** | Retry transient **`429`**, **`5xx`**, **`529`**, and timeouts with **exponential backoff + jitter**. | Retrying **`400`**, **`401`/`403`**, or **`429 enforced_spend_limit_reached`**. |
| **Vision & Files API** | Pre-resize images to **`<= 1568px`** long edge (**`2576px`** for `4.7+`/`5.x` high-res; **`>2000px`** multi-image or **`8000px`** = `400`). Use **Files API (`500 MB`)** on 1P API; **`32 MB`** payload cap on Bedrock/Vertex. | Sending `4000px+` screenshots or calling **Files API** on **Microsoft Foundry** (`400`). |
| **Application Boundary (`D2.2`)** | Raw Messages API is **stateless** (unlike `claude.ai` Projects or Claude Code): your backend owns history, PII scrubbing, and what crosses the boundary. | Assuming `claude.ai` memory/instructions persist automatically on `/v1/messages`. |
| **Batch API** | **`50%` discount**, **`24h` SLA**, **`100k` req / `256 MB`**, **`29d` retention** (**no `ZDR`**). Re-submit **only failed `custom_id`s**. | Using Batch API for strict **`ZDR` / HIPAA**, or re-running all 50k items on partial failure. |

---

## 💰 4. Model Selection & Prompt Caching (`D5` — `12%`)
- 🧱 **Cache Prefix Order:** Must be **`Tools -> System -> Messages`** (exact byte-for-byte match up to `cache_control`, max **4 breakpoints**).
- 📏 **Minimum Token Floors:** **`512`** (`5.2` / `5.5`) · **`1,024`** (`sonnet-4-6` / `4-8` / `sonnet-5`) · **`2,048`** (`opus-4-7`) · **`4,096`** (`opus-4-5` / `opus-4-6` / `haiku-4-5`).
- 💵 **Pricing & Cliffs:** `5m` cache write = **`1.25x`** (`1h` = `2.0x`), read = **`0.05x`** (`sonnet-5-5`/`opus-5-5`) or **`0.1x`** (`haiku-5-5`/`4.x`). **`claude-haiku-5-5`** hits a **`5x` input price cliff above `100K` tokens**!
- 📌 **Model Lifecycle:** Pin dated snapshots in production (**`claude-sonnet-4-5-20250929`** retired `2026-11-30`; **`claude-opus-4-5-20251101`** retires `2027-01-22`). Always gate upgrades on golden evals.
- 🎛️ **Sampling Parameters:** Passing **`temperature`**, **`top_p`**, or **`top_k`** returns **HTTP `400`** on **`4.7+`/`5.x`** or when **extended thinking** is active.

---

## ✍️ 5. Context Engineering, Grounding & Evals (`D6` `15%` & `D4` `10%`)
- 🧹 **Pruning vs. Compaction:** **`clear_tool_uses_20250919`** prunes stale tool outputs; **`compact-2026-01-12`** (threshold) is **incompatible** with `context-management-2025-06-27`, so use **`compact-2026-09-04`** (on-demand) when pairing with pruning.
- 📚 **Full-Context vs. RAG:** Static corpus **`<= 80K–100K` tokens** → **Full-Context + Prompt Caching**. Large or live-updating corpus → **Hybrid RAG (`BM25` + Vector + Rerank)**.
- 🏷️ **Grounding, Prompt Revision & Defensive Parsing (`D6.2`–`D6.4`):** Revise failing prompts using regression evals + realistic edge-case **few-shot** examples (not tidy synthetic ones). Wrap sources in **`<document id="...">`**, require **`"not found"`** abstention, present conflicting figures **side-by-side** (never average!), and wrap free-text fallbacks in **defensive fence-stripping + Pydantic validation**. Citations: PDF pages are **1-indexed** (`start_page_number`), while plain-text char offsets are **0-indexed** (`start_char_index`).
- 📊 **`pass@k` vs. `pass^k`:** **`pass@k`** ($1 - (1-p)^k$) = at least 1 of `k` succeeds (human picks winner). **`pass^k`** ($p^k$) = all `k` succeed (automated customer workflow).
- 🎯 **Metrics & Grading:** Optimize **Precision** when false positives are costly (e.g., auto-refunds), **Recall** when false negatives are dangerous (e.g., safety/fraud), and **F1** for balanced tradeoffs. Grade **Outcome** (final DB/file state) over **Transcript** (exact tool-call path) when multiple valid paths exist.
- ⚖️ **LLM-as-Judge & Stratified Audits:** Run **Tier 1 deterministic `unittest`** checks first, calibrate judges against human labels (**Cohen's `κ >= 0.7`**; swap A/B order for position bias), and keep **5–10% stratified audits** even at `98%` overall accuracy (**Simpson's Paradox**).

---

## 🔒 6. Security & Guardrails (`D7` — `8%`)
- 🛡️ **Indirect Prompt Injection & HITL:** Treat emails, PDFs, web pages, and MCP outputs as **untrusted data** (`<untrusted_document>` escaped with **`html.escape()` XML boundaries**), parse in a **tool-less quarantine subagent** (`allowed_tools=[]`), and enforce **`PreToolUse` hooks** (**`on_failure="block"`** fail-closed) + **backend `RBAC`**. Gate high-risk writes with **`HITL` (`"ask"`/`"defer"` + out-of-band approval token)**.
- 🧱 **Network, Path & Sandbox Defense:** Validate URLs/paths against **`SSRF`** (block private IPs/metadata endpoints) and **`../` path traversal**; isolate untrusted bash/code execution with **`srt` sandboxing**, and apply **PII redaction** before logs or prompts.
- 🔑 **API Key Hygiene:** Never embed `ANTHROPIC_API_KEY` in SPAs or mobile apps (**use a server-side proxy**). Use **workspace-scoped keys** separated by `dev`/`staging`/`prod`—reserve **Admin keys** strictly for org management.

---

## 🛠️ 7. Tools, MCP (`mcp>=2.3.0`) & Claude Code (`D8` `10%` & `D3` `8%`)
- 🔌 **MCP Python SDK v2:** **`from mcp.server import MCPServer`** (renamed from `FastMCP`), high-level **`Client(transport)`** (`list_tools()`, `call_tool()`), and **`streamable_http_client`** (renamed from `streamablehttp_client`). Test locally with **MCP Inspector** (`npx @modelcontextprotocol/inspector`). **`ToolAnnotations`** (`readOnlyHint`, `destructiveHint`) are **untrusted advisory hints**—never a security boundary.
- 🎛️ **3 MCP Primitives:** **Tools** (model-controlled actions) · **Resources** (app-controlled read-only data) · **Prompts** (user-controlled templates).
- 🧭 **Mechanism Selection:** **Skill** (`SKILL.md`) = portable playbook (no external I/O) · **Built-in Tool** = vendor standard · **Custom Tool** = single-app logic · **MCP Server** = shared external I/O (`stdio` local, **Streamable HTTP + OAuth 2.1 (`RFC 9728` / `8707` / `9207`) + `Origin` check** remote).
- 💻 **Claude Code Surfaces & Precedence:** **5 surfaces** (`CLI`, `desktop`, `IDE`, `web`, `mobile`). Precedence: Enterprise Managed Policy > CLI Flags > `.claude/settings.local.json` > `.claude/settings.json` & `./CLAUDE.md` > `~/.claude/settings.json` & `~/.claude/CLAUDE.md` (**`settings.json` strict override, deny always wins; `CLAUDE.md` concatenates all levels**).
- ⚙️ **Modes, Plugins & `tool_search`:** **`dontAsk`** (CI allowlist) vs. **`bypassPermissions`** (sandbox only); **`--allowedTools`** (auto-approve) vs. **`--tools`** (restrict built-ins); **`--json-schema`** (headless structured JSON); **`--fork-session`** (branch resumed session); **`/clear`** (new task) vs. **`/compact`** (same task); **`.claude/rules/*.md`** (`paths:` globs); **`SKILL.md` (`context: fork`)**; **Plugin (`.claude-plugin/plugin.json`)** for multi-repo distribution; **`tool_search`** when tool catalogs exceed `45+` tools; **`.mcp.json`** (`${ENV_VAR}`) vs. **`~/.claude.json`** (personal).

> 🎯 **Confusing Look-Alikes & Traps:** See [Exam-Distractors-and-Lookalikes.md](./Exam-Distractors-and-Lookalikes.md) for side-by-side distractor elimination tables.

---

## 🚨 8. Look-Alike Pairs & Red-Flag Elimination Filters

| 🔍 Look-Alike Pair | 🎯 Exact Difference |
|---|---|
| **`isError` (MCP) vs. `is_error` (API)** | MCP uses camelCase (`isError`); Messages API `tool_result` uses snake_case (`is_error`). **0 search hits = `isError: false` (valid empty set), NOT an error.** |
| **`Glob` vs. `Grep` vs. `Edit` Fallback** | `Glob` = file paths; `Grep` = text inside files; `Edit` requires unique anchor → expand anchor → `Read` + `Write` full file. |
| **`--allowedTools` vs. `--tools` (CLI)** | `--allowedTools` auto-approves without prompting; `--tools` restricts which built-in tools exist. |
| **`tool_choice`: `auto` / `any` / `tool`** | With extended thinking active, **only `auto` or `none`** is valid (`any` or forced `tool` returns `400`). Add **`disable_parallel_tool_use: True`** inside `tool_choice` to force at most 1 tool call per turn. |
| **Fresh Reviewer vs. Same-Chat Review** | Never ask the same chat to review/fix its own code (confirmation bias); send final code + failed tests to a **fresh instance**. |

> [!CAUTION]
> **Cross Out Immediately (Red-Flag Distractors):**
> 1. ❌ *"Write `CRITICAL: NEVER DO X` in bold in the prompt"* to enforce security/compliance → Use deterministic **`PreToolUse` hooks** / app code.
> 2. ❌ *"Use a 2nd LLM call to convert prose to JSON"* or *"Set `temperature: 0` to force JSON"* → Enforce schema on the 1st call via **`output_config.format`** / `strict: true`.
> 3. ❌ *"Train an ML classifier to route tools"* or *"Merge `get_customer` and `lookup_order`"* → Fix **tool descriptions + formats + examples** first.
> 4. ❌ *"Return `[]` when an API times out"* or *"Mark 0 search results as `isError: true`"* → Timeouts need **`isError: true`**; 0 hits = **`isError: false`**.
> 5. ❌ *"Use Batch API `custom_id` for live CRM lookups"* or *"Re-run all 50K items on 20 failures"* → Pre-fetch data; re-submit **only failed `custom_id`s**.

---

## 💻 9. High-Yield Code, Response & CLI Patterns (`D1`–`D8`)

### A. Messages API Response, `SSE` Terminal Check & Token Accounting (`D2`, `D5`)
```python
# Non-streaming: branch on stop_reason and filter blocks by type (never content[0].text)
if response.stop_reason == "tool_use":
    calls = [b for b in response.content if b.type == "tool_use"]
elif response.stop_reason == "end_turn":
    text = "".join(b.text for b in response.content if b.type == "text")

# Pre-flight token count (zero inference cost) & full usage accounting
pre_tokens = client.messages.count_tokens(model="claude-sonnet-5-5", messages=messages).input_tokens
total_in = (
    response.usage.input_tokens
    + (response.usage.cache_creation_input_tokens or 0)
    + (response.usage.cache_read_input_tokens or 0)
)
# tool_choice modes: "auto" | "none" | "any" | {"type": "tool", "name": "..."}
# (with thinking enabled, ONLY "auto" or "none" is valid; add "disable_parallel_tool_use": True for <=1 call/turn)
```
- **What constitutes a full response:** HTTP `200` + `stop_reason == "end_turn"` (non-streaming), or reaching **`message_stop`** without a mid-stream `event: error` while capturing `stop_reason` from **`message_delta`** (streaming).
- **`429` error body check:** Retry `error.type == "rate_limit_error"` with jitter; **never** retry `"enforced_spend_limit_reached"`.

### B. `claude-agent-sdk` Stream, Subagent & Hook Return Shapes (`D1`, `D7`)
```python
# Full response = terminal ResultMessage (do not stop on first AssistantMessage)
# Subtypes: "success" | "error_max_turns" | "error_max_budget_usd" | "error_during_execution"
async for msg in client.receive_response():
    if isinstance(msg, AssistantMessage):
        texts = [b.text for b in msg.content if isinstance(b, TextBlock)]
    elif isinstance(msg, ResultMessage):
        assert not msg.is_error and msg.subtype == "success", msg.result

# Tool-less quarantine subagent vs. PreToolUse/Stop hook return shapes:
quarantine = AgentDefinition(description="...", prompt="...", tools=[])
# PreToolUse (use on_failure="block" on HookMatcher):
{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": "..."}}
# Stop:
{"decision": "block", "reason": "Run unit tests before finishing."}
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
- **Interactive commands:** `/clear` (new unrelated task) · `/compact` (summarize same long task) · `/rename <name>` · `/context`, `/cost`, `/permissions`, `/mcp`.

### D. MCP `CallToolResult`, `tool_search` & Context Betas (`D6`, `D8`)
```python
# MCP CallToolResult (camelCase isError) vs. Messages API tool_result (snake_case is_error); 0 hits = false
{"isError": False, "content": [{"type": "text", "text": "{\"count\": 0, \"orders\": []}"}]}
{"type": "tool_result", "tool_use_id": "toolu_01N8", "is_error": False, "content": "{\"count\": 0}"}

# Large tool catalog (45+ tools): defer specialist schemas & keep >= 1 core tool non-deferred
tools = [{"type": "tool_search_tool_bm25_20251119", "name": "tool_search_tool_bm25"}, core_tool, {**spec_tool, "defer_loading": True}]
# Test local MCP server interactively: npx @modelcontextprotocol/inspector
```
