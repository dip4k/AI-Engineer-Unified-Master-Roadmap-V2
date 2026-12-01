# `CCDV-P` Quick-Reference Cheat Sheet

Printable single-page summary of the highest-yield `CCDV-P` production rules, API invariants, and diagnostic tables.

---

## 1. Stop-Condition & Retry Decision Table (Domains 2 & 4)

| Signal | Classification | Retry? | Correct Action |
|---|---|---|---|
| `429 rate_limit_error` / `529 overloaded_error` (or mid-stream SSE `529`) | Transient Capacity | **Yes** | Exponential backoff + jitter / cross-region fallback; log `request-id` |
| `429 enforced_spend_limit_reached` | Billing Spend Cap | **No** | Trip circuit breaker, alert billing owner; retrying wastes budget |
| `stop_reason == "max_tokens"` | Length Truncation | **No** | Raise `max_tokens` or chunk output; identical retry reproduces truncation |
| `stop_reason == "refusal"` | Safety Refusal | **No** | Route to safety-handling path; retrying repeats refusal at extra cost |
| `400` context length exceeded | Context Overflow | **No** | Compact (`compact-2026-09-04`) or trim context before retrying |

---

## 2. Claude API & Cloud Parity Invariants (Domains 1, 2, 6)

- **Thinking & Effort (`4.7+`/`5.x`):** Use `thinking={"type": "adaptive"}` + `output_config={"effort": "low"|"medium"|"high"|"max"}`. Passing `budget_tokens` returns **`400`**.
- **Assistant Prefill:** Removed on `4.6+` (returns **`400`**).
- **Structured Outputs:** `output_config={"format": ...}` is GA on `.create()`; `output_format=PydanticModel` is active on `.parse()`/`.stream()` (`.parsed_output`). **Incompatible with Citations API.**
- **Prompt Caching (`Tools -> System -> Messages`):** Four exact minimums: `512` (`5.2`/`5.5`), `1,024` (`sonnet-4-6`/`4.8`/`sonnet-5`), `2,048` (`opus-4-7`), `4,096` (`opus-4-5`/`4-6`/`haiku-4-5`). Read cost: `0.1x` (Haiku 5.5/4.x) or `0.05x` (Sonnet 5.5/Opus 5.5). Haiku 5.5 has a `<=100K` vs `>100K` pricing tier cliff.
- **Compaction vs. Context Editing:** Never combine `compact-2026-01-12` (threshold) with `context-management-2025-06-27` (`clear_tool_uses_20250919`). Use `compact-2026-09-04` for on-demand compaction.
- **Cloud Parity:** **Microsoft Foundry** returns `400` on dynamic filtering, Agent Skills, programmatic tool calling, and Files API. **Claude Managed Agents** is unavailable on Bedrock, Vertex AI, and Foundry.
- **Model Retirements:** `claude-sonnet-4-5-20250929` retired `2026-11-30`; `claude-opus-4-5-20251101` retires `2027-01-22`.

---

## 3. OTel, ZDR & Judge Calibration (Domains 3 & 5)

- **OTel Duplicate-Span Trap:** `anthropic>=2.14.0` ships built-in OTel tracing by default. Disable either built-in tracing or `opentelemetry-instrumentation-genai-anthropic` to avoid duplicate spans.
- **ZDR Telemetry:** Keep OTel GenAI `v0.1.0` `NO_CONTENT` mode (no `gen_ai.input.messages`/`output.messages`); retain `gen_ai.request.id`, token/cache counts, and `stop_reason`.
- **LLM-as-Judge Calibration:** Pairwise judges with position bias (`first_slot_win_rate` skewed from `0.50`) or low **Cohen's kappa** (`< 0.70`) must have gating authority **withheld** until order is randomized/swapped and agreement is re-verified against human labels.
- **Ragas & Agent Metrics:** `ragas>=0.4.0` uses `ragas.metrics.collections` + `llm_factory` + `await scorer.ascore(...)` -> `.value`. Track `pass^k` (consistency across all `k` runs) alongside `pass@k`.

---

## 4. Security Triad & Fleet Operations (Domains 7 & 8)

- **Exfiltration Triad:** `Private Data Access` + `Untrusted Input` + `External Communication` = **deterministic controls required outside the model** (recipient allowlisting, tenant scoping, human approval gate). System-prompt warnings are never an enforceable boundary.
- **Frameworks:** OWASP LLM `2026-08-04` (`LLM03:2026`, `LLM06:2026`, `LLM08:2026`), OWASP Agentic `ASI01`–`ASI10` (`2025-12-09`), OWASP MCP `MCP01`–`MCP10:2025`, NIST AI RMF (`GOVERN/MAP/MEASURE/MANAGE`).
- **MCP `2026-07-28` (`mcp>=2.0.0`):** `FastMCP` -> `MCPServer` (`from mcp.server import MCPServer`); `streamablehttp_client` -> `streamable_http_client`; OAuth 2.1 + `RFC 8707`/`9207` + `Origin` validation + tool-schema hash pinning.
- **Coding Fleet & Worktrees:** Isolate parallel agents via `--worktree`, block cross-worktree file overlaps before merge, start AI code review in **shadow mode** before gating, and enforce org-wide managed settings + MCP allowlists. Use **`context: fork`** in `SKILL.md` for noisy log skills, commit team MCP servers in **`.mcp.json`** with `${ENV_VAR}` expansion (personal in `~/.claude.json`), and send code to a **fresh reviewer instance** rather than asking the same chat to review its own bugs.

---

## 5. Look-Alike Pairs & Red-Flag Elimination Filters

| Look-Alike Pair | Exact Difference |
|---|---|
| **`isError` (MCP) vs. `is_error` (API)** | MCP uses camelCase (`isError`); Messages API `tool_result` uses snake_case (`is_error`). **0 search hits = `isError: false` (valid empty set), NOT an error.** |
| **`tool_choice` + Thinking (`400` Trap)** | When extended thinking is active, **only `"auto"` or `"none"`** is valid (`"any"` or forced `{"type": "tool", ...}` returns `400`). Changing `tool_choice`, `effort`, or `citations` mid-session invalidates cached blocks. |
| **`Case Facts` vs. Rolling Compaction** | Pin exact IDs/amounts (`order_id`, `$149.99`) at the top outside compaction summaries so `$149.99` isn't rounded to `~$150`. |
| **`--allowedTools` vs. `--tools` (CLI)** | `--allowedTools` skips approval prompts; `--tools` restricts which built-in tools exist. |
| **`Glob` vs. `Grep` vs. `Edit` Fallback** | `Glob` = paths; `Grep` = file text; `Edit` requires unique anchor -> expand anchor -> `Read` + `Write` full file. |

**Cross Out Immediately (Red-Flag Distractors):**
1. *"Use `Idempotency-Key` on `POST /v1/messages`"* (`/v1/messages` does not support `Idempotency-Key`; deduplicate side effects in the tool gateway).
2. *"Combine `compact-2026-01-12` + `context-management-2025-06-27`"* or *"Combine `output_config.format` + `Citations`"* (both combinations return `400`).
3. *"Use a 2nd LLM call to convert prose to JSON"* or *"Ask Claude for a confidence score `< 85%` to filter hallucinations"* (force schema on 1st call with `output_config.format`/`strict: true`; audit `5–10%` random samples by document type).
4. *"Average conflicting source numbers (`$1.2B` & `$1.4B` -> `$1.3B`)"* or *"Return `[]` on API timeout"* (show conflicting sources side-by-side with dates/citations; timeouts need `isError: true` + Coverage Note).
5. *"Re-run all 50K Batch API items on 20 failures"* (re-run **only failed `custom_id`s**; `custom_id` is a tracking label, not a live tool trigger).
