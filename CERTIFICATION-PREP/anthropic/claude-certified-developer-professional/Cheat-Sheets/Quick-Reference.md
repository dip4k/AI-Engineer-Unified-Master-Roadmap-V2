# ⚡ `CCDV-P` Quick-Reference Cheat Sheet

Printable summary of the highest-yield **Claude Certified Developer – Professional (`CCDV-P v1.0`)** production rules, formulas, API invariants, cloud-parity constraints, and diagnostic tables. For look-alike traps and red-flag phrases, pair this page with [Exam-Distractors-and-Lookalikes.md](./Exam-Distractors-and-Lookalikes.md).

---

## 1. Stop-Condition & Retry Decision Table (`D2`, `D4`)

Never wrap all Claude failures in a single retry loop. Classify the exact HTTP error code, error type, or `stop_reason` before deciding whether to retry:

| Signal | Classification | Retry? | Correct Production Action |
|---|---|---|---|
| `429 rate_limit_error` / `529 overloaded_error` | Transient Capacity | **Yes** | Apply exponential backoff with full jitter, consider cross-region fallback, and log `request-id`. |
| Mid-stream SSE `overloaded_error` (`529`) after `HTTP 200` | Stream-Level Transient | **Yes** | Inspect the terminal SSE event (`message_stop`) before parsing; discard partial output and retry with backoff. |
| `429 enforced_spend_limit_reached` | Hard Billing Cap | **No** | Trip a circuit breaker immediately and alert the billing owner, because retrying wastes budget until the cap rises. |
| `stop_reason == "max_tokens"` | Output Truncation | **No** | Increase `max_tokens` or chunk the generation task, because an identical retry reproduces truncation. |
| `stop_reason == "refusal"` | Safety Refusal | **No** | Route to a policy-compliant fallback or human queue and log the refusal cohort without blind retries. |
| `stop_reason == "pause_turn"` | Server-Side Tool Pause | **Continue** | Append the assistant turn's content unchanged and send the next request so the server tool loop can complete. |
| `HTTP 400` context length exceeded | Context Overflow | **No** | Compact (`compact-2026-09-04`) or prune older tool outputs before sending a smaller payload. |
| `HTTP 404 not_found_error` | Retired Model ID | **No** | Migrate to a pinned active `5.x` model snapshot after passing your golden-set regression suite. |

---

## 2. Claude API, Caching & Cloud-Parity Matrix (`D1`, `D2`, `D6`)

### Essential Parameter Invariants
- **Adaptive Thinking & Effort (`4.7+` / `5.x`):** Use `thinking={"type": "adaptive"}` paired with `output_config={"effort": "low" | "medium" | "high" | "max"}`. Passing `budget_tokens`, `temperature`, `top_p`, or `top_k` returns **`HTTP 400`**.
- **Assistant Prefill:** Removed on `4.6+` and `5.x` (returns **`HTTP 400`**). Replace trailing assistant prefills with strict structured outputs.
- **Structured Outputs vs. Citations:** Use `output_config={"format": ...}` on `.create()`, or `output_format=PydanticModel` on `.parse()` / `.stream()` (reading `.parsed_output`). Never combine structured outputs with the Citations API in one request (`HTTP 400`); split into a two-step cite-then-extract pipeline.
- **Compaction vs. Context Editing:** Never combine `compact-2026-01-12` (threshold compaction) with `context-management-2025-06-27` (`clear_tool_uses_20250919`). Use `compact-2026-09-04` for on-demand compaction alongside tool pruning.
- **Case Facts Pinning:** Keep exact identifiers and amounts (such as `order_id` and `$149.99`) pinned outside rolling compaction summaries so `$149.99` is never rounded to `~$150`.
- **Idempotency:** `POST /v1/messages` does **not** support an `Idempotency-Key` header. Deduplicate mutating business calls inside your tool gateway.

### Prompt-Caching Token Floors & Cost Multipliers
Anthropic evaluates prompt-cache prefixes strictly in **`Tools -> System -> Messages`** order. A single character change earlier in that prefix invalidates everything after it.

| Model Family | Minimum Cacheable Prefix | Read Cost Multiplier | Special Pricing Rule |
|---|---:|---:|---|
| **Claude `5.2` / `5.5` (Opus/Sonnet/Haiku)** | **`512` tokens** | `0.05x` (Sonnet/Opus 5.5), `0.1x` (Haiku 5.5) | **Haiku 5.5 cliff:** crossing `100K` input tokens triggers a **`5x`** input price jump. |
| **Claude `sonnet-4-6` / `4.8` / `sonnet-5`** | **`1,024` tokens** | `0.1x` | Keep `output_config.effort` constant across turns to avoid busting cache blocks. |
| **Claude `opus-4-7`** | **`2,048` tokens** | `0.1x` | Use `5m` write (`1.25x`) by default; only pick `1h` write (`2.0x`) after verifying stable hit rates. |
| **Claude `opus-4-5` / `4-6` / `haiku-4-5`** | **`4,096` tokens** | `0.1x` | Batch API gives a `50%` discount (`24h` window, `29d` retention, **no `ZDR`**). |

### Cloud-Platform Feature Parity (`SRC-013`)

| Capability | Anthropic `1P` API | Amazon Bedrock | Google Vertex AI | Microsoft Foundry |
|---|---|---|---|---|
| **Messages API + Prompt Caching** | Supported | Supported | Supported | Supported |
| **Claude Managed Agents (`managed-agents-2026-04-01`)** | **GA** | **Public Preview** (AgentCore) | **Unavailable** | **Unavailable** |
| **Files API** | Supported | Limited | Limited | **`HTTP 400`** |
| **Agent Skills / Dynamic Filtering / PTC** | Supported | Varies by route | Varies by route | **`HTTP 400`** |

*(Model Retirement Watchlist: `claude-sonnet-4-5-20250929` retired `2026-11-30`; `claude-opus-4-5-20251101` retires `2027-01-22`.)*

---

## 3. Observability, `ZDR` & Evaluation Formulas (`D3`, `D5`)

### Telemetry & Zero Data Retention (`ZDR`)
- **OTel Duplicate-Span Trap:** `anthropic>=2.14.0` ships built-in OpenTelemetry (`OTel`) tracing by default. Disable either built-in tracing or `opentelemetry-instrumentation-genai-anthropic` so you do not emit duplicate spans.
- **`ZDR` Telemetry Profile:** Set OTel GenAI `v0.1.0` to **`NO_CONTENT`** mode so `gen_ai.input.messages` and `gen_ai.output.messages` are never exported. Retain `gen_ai.request.id`, token and cache counts, latency, and `stop_reason`.
- **Multi-Window SLO Burn Rates:** Compare a fast window (such as 5 minutes) and a slow window (such as 1 hour) against your Service Level Objective (`SLO`) error budget so alerts page only on sustained degradation rather than momentary spikes.

### Core Evaluation Formulas
| Metric | Formula | When to Use |
|---|---|---|
| **`pass@k`** | $1 - (1 - p)^k$ | Use when **at least one** of `k` attempts needs to succeed (such as human-selected drafts). |
| **`pass^k`** | $p^k$ | Use when **every single one** of `k` attempts must succeed (such as unattended automation). |
| **Cohen's Kappa (`κ`)** | $(P_o - P_e) / (1 - P_e)$ | Measures judge-to-human agreement corrected for chance. Require **`κ >= 0.70`** before enabling CI merge or release gating. |
| **Position Bias Check** | Compare win rate in slot 1 vs. slot 2 | Randomize and swap `(A, B)` and `(B, A)` pairs; withhold gating if `first_slot_win_rate` drifts significantly from `0.50`. |

- **Ragas (`>=0.4.0`) API Pattern:** Import from `ragas.metrics.collections`, wrap the judge with `llm_factory`, and call `await scorer.ascore(...)` reading `.value`.

---

## 4. Security Triad, Remote MCP & Fleet Operations (`D7`, `D8`)

### The Exfiltration Triad (Deterministic Defense Required)
Whenever an agent combines all three legs below, **system-prompt instructions are never sufficient**:
1. **Private Data Access** (Customer Relationship Management (`CRM`), internal docs, secrets)
2. **Untrusted Input** (emails, tickets, web pages, external repositories)
3. **External Communication** (sending email, outbound HTTP, posting to public channels)

Break at least one leg deterministically outside the model using **recipient allowlisting**, **tenant-scoped retrieval**, **Human-in-the-Loop (`HITL`) approval gates**, or a **tool-less quarantine subagent** (`allowed_tools=[]`).

### Security Frameworks & Remote MCP (`mcp>=2.0.0`)
- **Frameworks to Recognize:** Open Worldwide Application Security Project (`OWASP`) Top 10 for Large Language Model (`LLM`) Applications (`2026-08-04`: `LLM03:2026`, `LLM06:2026`, `LLM08:2026`), OWASP Agentic (`ASI01`–`ASI10`, `2025-12-09`), OWASP MCP (`MCP01`–`MCP10:2025`), and National Institute of Standards and Technology (`NIST`) AI Risk Management Framework (`GOVERN` / `MAP` / `MEASURE` / `MANAGE`).
- **MCP v2 Imports & Security:** Use `from mcp.server import MCPServer` (replaces `FastMCP`) and `streamable_http_client` (replaces `streamablehttp_client`). Secure remote servers with **OAuth 2.1 (`RFC 8707` / `RFC 9207`)**, **`Origin` header validation**, and **tool-schema hash pinning**.
- **Error Key Casing:** MCP uses camelCase (`isError`), whereas Messages API `tool_result` blocks use snake_case (`is_error`). Return `isError: false` for a valid search with `0` hits; return `isError: true` only for real failures or timeouts.

### Coding-Agent Fleet & Governance
- **Parallel Isolation:** Run each parallel coding agent inside its own **`git --worktree`** and block merges on cross-worktree file overlaps or failing tests.
- **Shadow-Mode Review:** Introduce AI code review in **shadow mode** first, calibrate precision and recall against human reviewers, and graduate to merge gating only after meeting quality targets.
- **Fresh Reviewer Context:** Send diffs and failing tests to a **fresh reviewer instance** rather than asking the generating chat to inspect its own work.
- **Config Precedence & Sharing:** Enterprise **`managed-settings.json`** overrides project and user settings (`deny > ask > allow`) and governs MCP allowlists. Commit team MCP servers in **`.mcp.json`** with `${ENV_VAR}` expansion, keep personal servers in **`~/.claude.json`**, and mark noisy log-analysis skills with **`context: fork`** in `SKILL.md`.
- **CLI Flag Pair:** `--allowedTools` skips approval prompts for matching tools, whereas `--tools` restricts which built-in tools exist in the session at all.
- **File Tools:** `Glob` searches file paths, `Grep` searches file contents, and `Edit` requires a unique anchor (expand the anchor if ambiguous, or fall back to `Read` + `Write`).
