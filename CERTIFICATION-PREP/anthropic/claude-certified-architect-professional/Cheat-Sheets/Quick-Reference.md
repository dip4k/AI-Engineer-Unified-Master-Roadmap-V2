# CCAR-P Architect Quick-Reference Cheat Sheet

---

## 1. Deployment Surface Parity Matrix

| Capability / Constraint | Anthropic API | Amazon Bedrock | Google Vertex AI | Microsoft Foundry |
|---|---|---|---|---|
| **Processing Residency in Customer Cloud** | No (`ZDR` = retention only) | Yes (AWS region) | Yes (GCP region) | Yes (Azure region) |
| **Feature Velocity** | Day-one GA/Beta | Marketplace lag | Marketplace lag | Marketplace lag |
| **Claude Managed Agents** | **Supported** | **Unavailable** | **Unavailable** | **Unavailable** |
| **Dynamic Filtering** | Supported | Supported (where rolled out) | Supported (where rolled out) | **HTTP `400` Excluded** |
| **Agent Skills** | Supported | Supported (where rolled out) | Supported (where rolled out) | **HTTP `400` Excluded** |
| **Programmatic Tool Calling (`PTC`)** | Supported | Supported (where rolled out) | Supported (where rolled out) | **HTTP `400` Excluded** |
| **Files API** | Supported | N/A (use S3) | N/A (use GCS) | **HTTP `400` Excluded** |
| **Session State & Loop Hosting** | Managed or Self-Hosted | Self-Hosted (`Agent SDK` / loop) | Self-Hosted (`Agent SDK` / loop) | Self-Hosted (`Agent SDK` / loop) |

---

## 2. Retrieval Architecture Matrix

| Dimension | Full-Corpus Context | Pre-Built RAG Pipeline | Agentic Search with Tools |
|---|---|---|---|
| **Best Corpus Size** | Fits `<= 60%` of context window | `1M+` tokens / enterprise knowledge base | Dynamic repos, live APIs, multi-hop |
| **Update Frequency** | Static / infrequent | Periodic indexing (daily/hourly) | Real-time / continuously mutating |
| **Latency Profile** | Low-to-moderate (with prompt caching) | **Lowest predictable `p95`** | Highest (multi-turn tool loops) |
| **Must-Have Config** | Static corpus before cache breakpoint | **Contextual Retrieval** + hybrid + abstention | `max_steps` cap + partial-evidence fallback |

---

## 3. HITL Reversibility Gate Matrix

| Action Category | Example | Gate Placement | Why |
|---|---|---|---|
| **Read-Only** | Lookup account, read ticket | **No gate** | Zero side effects; gating wastes human time |
| **Reversible + Auditable** | Update contact address | **No pre-gate; audit log** | Can be rolled back cleanly from audit trail |
| **Constrainable Output** | Send confirmation email | **Deterministic code constraint** | Restrict recipient to on-file address in code |
| **Irreversible / High Stakes** | Immediate billing charge, delete prod data | **Pre-execution HITL gate** | Cannot be undone; never rely on confidence score |

---

## 4. Exact Model, Cache & SDK Rules

- **Cache Token Minimum Floors:** `512` (`5.2`/`5.5` models), `1,024` (`sonnet-4-6`, `sonnet-4-8`, `sonnet-5`), `2,048` (`opus-4-7`), `4,096` (`opus-4-5`, `opus-4-6`, `haiku-4-5`). Always place static tools, system prompts, and Skills *before* dynamic user input (`Tools -> System -> Messages`).
- **Claude `4.7+` / `5.x` Thinking:** Use `thinking={"type": "adaptive"}` + `output_config={"effort": ...}`; `budget_tokens` returns `400`.
- **Assistant Prefill:** Returns `400` on `4.6+`; use `output_config={"format": ...}` or `.parse()`.
- **Structured Outputs + Citations:** Incompatible on the same request.
- **Compaction:** `compact-2026-01-12` (threshold—incompatible with `context-management-2025-06-27`) vs. `compact-2026-09-04` (on-demand). Pin exact **Case Facts** outside compaction summaries.
- **MCP Python (`mcp>=2.0.0`):** `MCPServer` (`from mcp.server import MCPServer`) and `streamable_http_client`. Team MCP configs go in `.mcp.json` (`${ENV_VAR}` expansion); personal in `~/.claude.json`.
- **Claude Code CI Permission Mode & Skills:** Use `dontAsk` with explicit allowlists (`bypassPermissions` strictly for isolated sandboxes). Use `context: fork` in `SKILL.md` for noisy log/test skills, and send code to a **fresh reviewer instance** rather than same-chat self-review.

---

## 5. Look-Alike Pairs & Red-Flag Elimination Filters

| Look-Alike Pair | Exact Difference |
|---|---|
| **`isError` (MCP) vs. `is_error` (API)** | MCP uses camelCase (`isError`); Messages API `tool_result` uses snake_case (`is_error`). **0 search hits = `isError: false` (valid empty set), NOT an error.** |
| **`tool_choice` + Thinking (`400` Trap)** | When extended thinking is active, **only `"auto"` or `"none"`** is valid (`"any"` or forced `{"type": "tool", ...}` returns `400`). Changing `tool_choice`, `effort`, or `citations` mid-session invalidates cached blocks. |
| **`.mcp.json` vs. `~/.claude.json`** | Project-scoped shared via Git (`${ENV_VAR}` secrets) vs. personal per-laptop config. |
| **`--allowedTools` vs. `--tools` (CLI)** | `--allowedTools` skips approval prompts; `--tools` restricts which built-in tools exist. |
| **`Glob` vs. `Grep` vs. `Edit` Fallback** | `Glob` = paths; `Grep` = file text; `Edit` requires unique anchor -> expand anchor -> `Read` + `Write` full file. |

---

## 6. High-Frequency Exam Traps & Red-Flag Distractors

1. **ZDR != Residency:** Zero-Data Retention never satisfies a cloud-boundary processing residency requirement.
2. **Timeouts != Idempotency:** Raising timeouts or prompting Claude to "check first" never stops duplicate side effects on client retries—use **idempotency keys** on the tool server (`/v1/messages` does not support `Idempotency-Key`).
3. **Single-Trial Eval:** One run per test case cannot separate config effect from stochastic variance—use multiple paired trials.
4. **Confidence-Gated HITL:** Model self-reported confidence is never a valid gate for irreversible actions.
5. **Silent Subagent Swallowing & Empty-List Timeout Trap:** Never return `[]` on API timeout (pretends 0 results found) and never mark 0 valid search hits as `isError: true`. Propagate typed failure states + Coverage Notes.
6. **Conflicting Sources & 2nd-LLM JSON Trap:** Never average conflicting numbers (`$1.2B` & `$1.4B` -> `$1.3B`)—show both side-by-side with dates/citations. Never add a 2nd LLM to convert prose to JSON—enforce `output_config.format` / `strict: true` on the 1st call.
