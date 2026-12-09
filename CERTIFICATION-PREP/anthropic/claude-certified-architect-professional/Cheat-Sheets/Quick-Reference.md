# CCAR-P Architect Quick-Reference Cheat Sheet

---

## 1. Deployment Surface Parity Matrix

| Capability / Constraint | Anthropic API | Amazon Bedrock | Google Vertex AI | Microsoft Foundry |
|---|---|---|---|---|
| **Processing Residency in Customer Cloud** | No (Zero-Data Retention covers retention only, not processing location) | Yes (AWS region) | Yes (GCP region) | Yes (Azure region) |
| **Feature Velocity** | Day-one GA/Beta | Marketplace lag | Marketplace lag | Marketplace lag |
| **Claude Managed Agents** | **Supported (GA)** | **Public Preview** *(AWS-hosted harness)* | **Unavailable** | **Unavailable** |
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
| **Reversible + Auditable** | Update contact address | **No pre-execution gate; record an audit log** | Can be rolled back cleanly from the audit trail |
| **Constrainable Output** | Send confirmation email | **Deterministic code constraint** | Restrict recipient to on-file address in code |
| **Irreversible / High Stakes** | Immediate billing charge, delete prod data | **Pre-execution HITL gate** | Cannot be undone; never rely on confidence score |

---

## 4. Exact Model, Cache & SDK Rules

- **Cache Token Minimum Floors:** `512` (`5.2`/`5.5` models), `1,024` (`sonnet-4-6`, `sonnet-4-8`, `sonnet-5`), `2,048` (`opus-4-7`), `4,096` (`opus-4-5`, `opus-4-6`, `haiku-4-5`). Always place static tools, system prompts, and Skills *before* dynamic user input (`Tools`, then `System`, then `Messages`).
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
| **`isError` (MCP) vs. `is_error` (API)** | MCP uses camelCase (`isError`), whereas the Messages API `tool_result` block uses snake_case (`is_error`). Returning zero search hits is a valid empty set (`isError: false`), not an error. |
| **`tool_choice` + Thinking (`400` Trap)** | When extended or adaptive thinking is active, **only `"auto"` or `"none"`** is valid (`"any"` or forced `{"type": "tool", ...}` returns `400`). Changing `tool_choice`, `effort`, or `citations` mid-session invalidates cached blocks. |
| **`.mcp.json` vs. `~/.claude.json`** | `.mcp.json` is project-scoped and shared via Git using `${ENV_VAR}` secret expansion, whereas `~/.claude.json` stores personal per-laptop configuration. |
| **`--allowedTools` vs. `--tools` (CLI)** | `--allowedTools` auto-approves matching tools without prompting, whereas `--tools` restricts which built-in tools exist in the session. |
| **`Glob` vs. `Grep` vs. `Edit` Fallback** | Use `Glob` to match file paths and `Grep` to search file text. Use `Edit` when you have a unique anchor string; if the match is not unique, expand the anchor context or fall back to `Read` followed by `Write` for the full file. |

---

## 6. High-Frequency Exam Traps & Red-Flag Distractors

1. **Zero-Data Retention Is Not Cloud Residency:** Enabling Zero-Data Retention (`ZDR`) on the first-party API governs payload retention only and never satisfies a cloud-boundary processing residency requirement.
2. **Timeouts Do Not Replace Idempotency:** Raising client timeouts or prompting Claude to "check first" never stops duplicate side effects during client retries. Enforce deterministic **idempotency keys** on the tool server, because `/v1/messages` does not support an `Idempotency-Key` header.
3. **Single-Trial Evaluations Hide Variance:** Running one trial per test case cannot separate a true configuration change from stochastic variance, so always run multiple paired trials.
4. **Confidence-Gated Human-in-the-Loop (`HITL`) Is Unsafe:** Model self-reported confidence is never a reliable gate for irreversible actions; route irreversible or high-stakes actions through deterministic pre-execution human approval.
5. **Silent Subagent Swallowing and Empty-List Timeouts:** Never return an empty list (`[]`) on an API timeout (which masquerades as zero results found), and never mark zero valid search hits as `isError: true`. Propagate typed failure states alongside explicit Coverage Notes.
6. **Conflicting Sources and the Second-LLM JSON Trap:** Never average conflicting figures (such as blending USD 1.2 billion and USD 1.4 billion into USD 1.3 billion); instead, present both figures side by side with their dates and source citations. Never add a second LLM call to convert prose into JSON; enforce `output_config.format` or `strict: true` on the first call.

---

## 7. Domain 6 & Domain 7 Quick Check

### Domain 6: Stakeholder Communication and Lifecycle Management (`7%`)

- **Reject Unsupportable `SLA`s:** Push back immediately on impossible guarantees (such as `"100% accuracy"` or `"zero hallucinations at 300 ms"`) and replace them with measurable targets covering retrieval recall, abstention rate, `p95` latency tiers, and `HITL` escalation thresholds.
- **Write Honest `ADR`s:** Every Architecture Decision Record (`ADR`) must state the binding constraint, rejected alternatives, explicit trade-offs, and honest **residual risk** without overstating certainty about probabilistic model behavior.
- **Complete Operational Handoff:** Before production cutover, verify that runbooks include escalation paths, rollback or fallback triggers, model deprecation schedules, quota and cache-hit alerts, and clear ownership boundaries.

### Domain 7: Developer Productivity and Operational Enablement (`8%`)

- **Plugins vs. Managed Settings:** Distribute proven team workflows (skills, hooks, subagents, commands, and `.mcp.json` with `${ENV_VAR}` expansion) as **versioned plugins** via a marketplace, while enforcing non-overridable security boundaries centrally through **managed settings**.
- **All Six Claude Code Permission Modes:** Know when to use `default` (prompts on first use), `acceptEdits` (auto-accepts file edits while prompting for commands), `plan` (read-only analysis and planning), `auto` (automated permission classifier), `dontAsk` (auto-denies any tool not explicitly listed in `allow` rules, ideal for unattended `CI` with `-p`), and `bypassPermissions` (skips all checks, safe only inside isolated ephemeral sandboxes).
- **Code Ownership and Fresh Review:** Preserve human accountability through mandatory human `PR` ownership, automated test and security gates, and **fresh-context reviewer instances** rather than same-chat self-review.
