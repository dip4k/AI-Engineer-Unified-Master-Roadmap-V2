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
- **Claude Code Precedence:** Enterprise Managed Policy > `.claude/settings.local.json` > `.claude/settings.json` & `./CLAUDE.md` > `~/.claude/settings.json` & `~/.claude/CLAUDE.md`.
- **Hooks:** Deterministic enforcement (`PreToolUse` exit code `2` / `on_failure="block"`).
