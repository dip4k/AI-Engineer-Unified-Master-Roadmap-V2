# `CCDV-F` Quick-Reference Cheat Sheet (`v1.1`)

## 1. Exam Logistics (`v1.1`, Effective Dec 7, 2026)
- **70 items** (60 scored, 10 unscored) · **120 min** · **720** passing scaled score (`100–1,000`) · **`$125 USD`** · **12-month** validity (free Partner Academy renewal).
- **Domain Weights:** D2 Applications & Integration **20%** | D1 Agents & Workflows **17%** | D6 Prompt & Context **15%** | D5 Model Selection & Opt **12%** | D4 Eval/Test/Debug **10%** | D8 Tools & MCP **10%** | D3 Claude Code **8%** | D7 Security & Safety **8%**.

---

## 2. Python SDK (`anthropic>=2.14.0`) & Model Rules
| Topic | Correct `v1.1` Pattern | Common Trap (`400` / Bug) |
|---|---|---|
| **Adaptive Thinking (`4.7+` / `5.x`)** | `thinking={"type": "adaptive"}` + `output_config={"effort": "low"\|"medium"\|"high"\|"max"}` | Passing `budget_tokens` (`400` on `4.7+`/`5.x`) |
| **Structured Output** | `output_config={"format": ...}` on `.create()` or `output_format=PydanticModel` on `.parse()`/`.stream()` | Combining `output_config.format` with Citations (`400`); assistant prefill on `4.6+` (`400`) |
| **Streaming SSE** | Terminal event = `message_stop`; read `stop_reason` from `message_delta` | Breaking on `content_block_stop` |
| **Retries** | Retry transient `429`, `529`, timeouts with backoff + jitter | Retrying `400`, `401/403`, or `429 enforced_spend_limit_reached` |
| **Batch API** | `50%` cost discount, 24h SLA, 100k req / 256 MB, 29d retention (no ZDR) | Synchronous parallel calls for overnight bulk jobs |
| **Model Lifecycle** | Pin exact IDs; `claude-sonnet-4-5-20250929` retired `2026-11-30`; `opus-4-5` retires `2027-01-22` | Unpinned aliases in regulated pipelines |

---

## 3. Prompt Caching Floors & Order
- **Prefix Order:** `Tools -> System -> Messages` (exact byte-for-byte match up to `cache_control`).
- **Minimum Token Floors:** **`512`** (`5.2` / `5.5`) · **`1,024`** (`sonnet-4-6`/`4-8`/`sonnet-5`) · **`2,048`** (`opus-4-7`) · **`4,096`** (`opus-4-5`/`opus-4-6`/`haiku-4-5`).
- **Rule:** Place breakpoints after static/periodic blocks, **never** after per-request user queries.

---

## 4. Context Management & Cloud Parity
- **Context Pruning vs. Compaction:** `clear_tool_uses_20250919` (prune old tool outputs); `compact-2026-01-12` (threshold) vs. `compact-2026-09-04` (on-demand). **Cannot combine** threshold compaction + context editing.
- **Cloud Parity:** **Microsoft Foundry** rejects Files API, Agent Skills, dynamic filtering, and programmatic tool calling (`400`). **Claude Managed Agents** is unavailable on Bedrock, Vertex AI, and Foundry.

---

## 5. Tools, MCP (`mcp>=2.3.0`) & Claude Code
- **MCP Python SDK v2:** `from mcp.server import MCPServer` (renamed from `FastMCP`) and `streamable_http_client` (renamed from `streamablehttp_client`).
- **Mechanism Choice:** **Skill** = portable procedural playbook (`SKILL.md`, no external I/O) | **Built-in Tool** = standard vendor-hosted capability | **Custom Tool** = single-app external logic | **MCP Server** = shared external I/O across multiple apps.
- **Claude Code Precedence:** Enterprise Managed Policy > `.claude/settings.local.json` > `.claude/settings.json` & `./CLAUDE.md` (<200 lines + `@import`) > `~/.claude/settings.json` & `~/.claude/CLAUDE.md`.
- **Hooks & Skills:** Deterministic enforcement (`PreToolUse` exit code `2` + `stderr` / `on_failure="block"`). Use **`context: fork`** in `SKILL.md` so noisy 30k-token log skills run in an isolated subagent sandbox; use **`.claude/rules/*.md`** with `paths:` globs for file-specific rules.
- **Team vs. Personal MCP Config:** Commit shared MCP servers in **`.mcp.json`** with `${ENV_VAR}` expansion; keep personal servers in **`~/.claude.json`**.

---

## 6. Look-Alike Pairs & Red-Flag Elimination Filters

| Look-Alike Pair | Exact Difference |
|---|---|
| **`isError` (MCP) vs. `is_error` (API)** | MCP uses camelCase (`isError`); Messages API `tool_result` uses snake_case (`is_error`). **0 search hits = `isError: false` (valid empty set), NOT an error.** |
| **`Glob` vs. `Grep` vs. `Edit` Fallback** | `Glob` = file paths; `Grep` = text inside files; `Edit` requires unique anchor -> expand anchor -> `Read` + `Write` full file. |
| **`--allowedTools` vs. `--tools` (CLI)** | `--allowedTools` auto-approves without prompting; `--tools` restricts which built-in tools exist. |
| **`tool_choice`: `auto` / `any` / `tool`** | With extended thinking active, **only `auto` or `none`** is valid (`any` or forced `tool` returns `400`). |
| **Fresh Reviewer vs. Same-Chat Review** | Never ask the same chat to review/fix its own code (confirmation bias); send final code + failed tests to a **fresh instance**. |

**Cross Out Immediately (Red-Flag Distractors):**
1. *"Write `CRITICAL: NEVER DO X` in bold in the prompt"* to enforce security/compliance (use deterministic `PreToolUse` hooks / app code).
2. *"Use a 2nd LLM call to convert prose to JSON"* or *"Set `temperature: 0` to force JSON"* (force schema on 1st call via `output_config.format` / `tool_use` `strict: true`).
3. *"Train an ML classifier to route tools"* or *"Merge `get_customer` and `lookup_order`"* (fix tool descriptions with formats, examples, and negative boundaries first).
4. *"Return `[]` when an API times out"* or *"Mark 0 search results as `isError: true`"* (timeouts need an error flag + coverage note; 0 hits = valid empty set).
5. *"Use Batch API `custom_id` to trigger live CRM lookups"* or *"Re-run all 50K batch items on 20 failures"* (pre-fetch CRM data; `custom_id` is a label; re-run only failed `custom_id`s).
