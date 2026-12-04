# 📝 `CCDV-F` Mock Exam 2 (35-Item Timed Simulation)

**Target Blueprint:** `CCDV-F v1.1` (Effective Dec 7, 2026) · **Recommended Time Limit:** **60 minutes** (proportional to the 70-item / 120-minute live exam) · **Passing Benchmark:** **>= 25 / 35** (~`743` on the `100–1,000` scale via `score_mock_exam()` in [cert_diagnostics.py](../cert_diagnostics.py))

**Focus:** API & Streaming Mechanics, Cloud Parity (Foundry / Bedrock / Vertex), and Tool Contracts (`tool_choice`, `strict: true`, `isError`)

**Weighted Item Distribution (`35` Items, including 4 `Select TWO` multi-select items):**
- **D1 Agents & Workflows (17%):** `M01`–`M06` (6 items)
- **D2 Applications & Integration (20%):** `M07`–`M13` (7 items)
- **D3 Claude Code (8%):** `M14`–`M16` (3 items)
- **D4 Eval, Testing & Debugging (10%):** `M17`–`M19` (3 items)
- **D5 Model Selection & Optimization (12%):** `M20`–`M23` (4 items)
- **D6 Prompt & Context Engineering (15%):** `M24`–`M28` (5 items)
- **D7 Security & Safety (8%):** `M29`–`M31` (3 items)
- **D8 Tools & MCP (10%):** `M32`–`M35` (4 items)

---

## Exam Questions (`M01`–`M35`)

**M01 (D1).** An e-commerce fulfillment service runs a `claude-sonnet-5-5` agent with `thinking={"type": "adaptive"}` across a multi-turn tool loop. On turn 2, the caller strips `ThinkingBlock` entries from the assistant message before appending `tool_result` to save tokens. What happens?
- A. The API reconstructs omitted thinking blocks from the server-side prompt cache.
- B. Output latency drops by 40% while maintaining identical multi-turn tool reasoning.
- C. The API rejects or degrades reasoning; preserve `ThinkingBlock` signatures.
- D. `tool_choice` switches silently from `"auto"` to `"none"` on the remaining turns.

**M02 (D1).** A fintech platform runs on **Google Cloud Vertex AI** and wants to adopt Claude Managed Agents (`managed-agents-2026-04-01`) so Anthropic hosts the execution container. What should the architect advise?
- A. Managed Agents is unavailable on Vertex AI; self-host on GCP or route to the 1P Anthropic API (or Amazon Bedrock AgentCore Public Preview).
- B. Enable the `managed-agents-2026-04-01` beta header on `AnthropicVertex()` requests.
- C. Deploy `FastMCP` inside Cloud Run to unlock Anthropic-managed container sandboxes.
- D. Switch to `claude-haiku-4-5`, which includes native Managed Agents support on Vertex AI.

**M03 (D1).** Your orchestrator agent delegates SQL query generation to a worker subagent and expects a strict JSON payload back. During execution, you force `tool_choice={"type": "any"}` while `thinking={"type": "adaptive"}` is enabled on `claude-opus-5-5`. What is the result?
- A. Claude runs adaptive thinking first and then invokes the highest-scoring tool.
- B. The Python SDK silently strips `thinking` and executes the forced tool call.
- C. The request pauses cleanly and returns `stop_reason="pause_turn"` to the caller.
- D. HTTP `400`; `thinking` allows only `tool_choice` `"auto"` or `"none"`.

**M04 (D1).** *(Select TWO)* A customer-onboarding agent uses `claude-agent-sdk` and frequently gets stuck retrying a `verify_tax_id` tool that returns HTTP 503 from a downstream IRS gateway. Which **two** changes make the agent loop resilient?
- A. Remove `max_turns` so the agent can wait indefinitely for the IRS gateway.
- B. Return a structured `tool_result` with `is_error=True`, a clear `retryable: false` / fallback instruction, and enforce a bounded `max_turns` + tool-retry cap.
- C. Switch `tool_choice` to `{"type": "tool", "name": "verify_tax_id"}` on every turn.
- D. Add a deterministic fallback branch (or human-review handoff) when the external verification dependency is unavailable.

**M05 (D1).** A compliance workflow routes incoming mortgage applications through four fixed stages: OCR extraction, income-ratio calculation in Python, credit-policy rule check, and PDF summary generation. Why should you avoid an open-ended autonomous agent loop here?
- A. Autonomous `claude-agent-sdk` loops cannot invoke deterministic Python calculation helpers.
- B. Fixed stages run faster, cheaper, and predictably as a deterministic workflow.
- C. The Messages API restricts autonomous agent loops to a maximum of two registered tools.
- D. Deterministic workflows automatically bypass workspace `429` rate limits and spend caps.

**M06 (D1).** An incident-triage agent uses a `PostToolUse` hook to log every tool invocation to an audit sink. The audit sink briefly times out. If the hook is configured with `on_failure="ignore"`, what happens to the agent?
- A. The turn continues and logs the timeout (`on_failure="block"` halts).
- B. The agent immediately aborts the turn with exit code `2` and raises an exception.
- C. The Messages API replays the entire multi-turn conversation from turn 1.
- D. All `ThinkingBlock` cryptographic signatures in the message history are invalidated.

**M07 (D2).** Your streaming client reads SSE events from `client.messages.stream(...)` and checks `event.type == "content_block_delta"` for text, then closes the HTTP connection as soon as it sees `message_delta`. What bug does this introduce?
- A. `stop_reason` is never populated because `message_delta` omits `stop_reason`.
- B. The client misses `content_block_start` events emitted after `message_delta`.
- C. Closing before `message_stop` causes `anthropic>=2.14.0` to retry the full request.
- D. Closing on `message_delta` stops before `message_stop` and trailing checks.

**M08 (D2).** A Python service calls `AnthropicVertex` on Google Cloud Vertex AI and passes `betas=["files-api-2025-04-14"]` to upload a 10-MB PDF once and reference its `file_id` across 20 queries. What happens?
- A. Vertex AI caches the uploaded `file_id` in Cloud Storage for 24 hours automatically.
- B. The upload succeeds and returns a `file_id` reusable across 20 Vertex AI turns.
- C. It fails: Files API is first-party only; pass inline blocks or Vertex storage instead.
- D. Vertex AI automatically converts the Files API request into a Message Batch job.

**M09 (D2).** A backend worker receives `429` responses from `api.anthropic.com` with `retry-after: 12` in the HTTP headers. Meanwhile, a separate endpoint receives `529` (`overloaded_error`). How should your retry handler behave?
- A. Fail immediately on both `429` and `529` without retrying, and alert billing ops.
- B. Honor `retry-after` + jitter on `429`, backoff `529`, fail fast on `400` / spend caps.
- C. Retry `400 BadRequestError`, `429`, and `529` uniformly with fixed 12-second sleeps.
- D. Disable HTTP `timeout` limits and retry `enforced_spend_limit_reached` until cleared.

**M10 (D2).** You are migrating a microservice from the first-party Anthropic SDK (`Anthropic()`) to **Microsoft Foundry** (`AnthropicFoundry()`). Which capability must be redesigned because Foundry returns HTTP `400` when it is used?
- A. Agent Skills (`skills`) and the Anthropic Files API.
- B. Standard multi-turn `messages.create()` calls with `system` prompts.
- C. `thinking={"type": "adaptive"}` with `output_config={"effort": "medium"}`.
- D. Streaming SSE responses (`stream=True`) with `message_stop` handling.

**M11 (D2).** *(Select TWO)* A developer embeds a `claude-sonnet-5-5` widget in a desktop Electron app and notices two issues: (1) responses differ from `claude.ai` even with the same user prompt, and (2) tool calls fail when `strict: true` is placed inside a tool schema containing `minimum: 0` on an integer field. Which **two** facts explain these behaviors?
- A. `claude.ai` applies its own surface-level system instructions and formatting, whereas bare API calls only see what your application sends.
- B. Electron's Chromium runtime strips JSON keys named `strict` from outbound POST bodies.
- C. Strict tool use (`strict: true`) enforces a constrained JSON-schema subset and rejects unsupported validation keywords such as numeric `minimum`/`maximum` constraints.
- D. `claude-sonnet-5-5` disables `tool_use` unless requests originate from a web browser.

**M12 (D2).** Your CI pipeline runs `unittest` against mocked Anthropic responses and also runs a nightly live integration suite. Which configuration practice prevents silent behavior drift in production?
- A. Pinning `"claude-sonnet-latest"` in production and `"claude-haiku-latest"` in staging.
- B. Storing system prompts in runtime environment variables outside Git for quick edits.
- C. Disabling schema validation in staging so new model versions never fail CI builds.
- D. Pinning exact model IDs, versioning prompts in Git, and gating releases on evals.

**M13 (D2).** An API client receives an SSE `ping` event mid-stream while waiting for a complex `claude-opus-5-5` response. How should the client handle `ping`?
- A. Treat `ping` as a terminal stream error and trigger an exponential-backoff retry.
- B. Ignore `ping` as a keep-alive heartbeat and read until `message_stop`.
- C. Treat `ping` as `stop_reason="pause_turn"` and close the SSE reader immediately.
- D. Send a follow-up `messages.create()` request acknowledging the `ping` event ID.

**M14 (D3).** A team distributes a shared Claude Code configuration via `.claude/settings.json` checked into Git, and individual engineers add personal preferences in `~/.claude/settings.json`. When both specify `permissions.allow` and `permissions.deny`, what is the precedence rule?
- A. User `~/.claude/settings.json` overrides Enterprise Managed Policy when both define rules.
- B. Shared `.claude/settings.json` is ignored whenever user `~/.claude/settings.json` exists.
- C. Managed Policy > local/CLI > `.claude/settings.json` > user; `deny` blocks `allow`.
- D. Claude Code merges all permission arrays alphabetically and picks the last matching entry.

**M15 (D3).** A CI job needs Claude Code to inspect a pull request diff non-interactively and emit machine-readable JSON for downstream parsing. Which CLI flags should the CI script use?
- A. `claude -p "<prompt>" --output-format json`
- B. `claude --interactive --clear --output-format json`
- C. `claude /init --worktree --output-format text`
- D. `claude --ui-mode desktop --print-json`

**M16 (D3).** You want to share a repeatable database-migration checklist across three engineering squads without writing any external server code. Which Claude Code artifact is the right fit?
- A. A `PreToolUse` hook that blocks `git commit` unless migration files exist.
- B. An `AnthropicBedrock` proxy server exposing migration steps over HTTP.
- C. A `tool_choice="any"` Messages API wrapper injected into every repository.
- D. A reusable **Skill** (`SKILL.md`) in a plugin or `.claude/skills/`.

**M17 (D4).** A trace shows `claude-sonnet-5-5` calling `create_invoice` with `currency="dollars"` instead of `"USD"`, causing the backend to reject the call. Where is the defect and what fixes it?
- A. Model tier defect; upgrade from `claude-sonnet-5-5` to `claude-opus-5-5` with `effort="high"`.
- B. Tool-contract defect; add `enum: ["USD", "EUR", "GBP"]`, `strict: true`, and clear docs.
- C. Streaming defect; switch from SSE `stream=True` to synchronous `stream=False` calls.
- D. Auth defect; rotate the workspace API key and increase `max_retries` to `5`.

**M18 (D4).** *(Select TWO)* An evaluation harness measures a multi-step SQL-repair agent across 50 test tickets with `k = 4` attempts per ticket. You observe `pass@4 = 0.94` and `pass^4 = 0.42`. Which **two** conclusions are accurate?
- A. The agent is capable of solving 94% of tickets given up to 4 tries, but its single-run consistency is weak (only 42% pass all 4 runs).
- B. `pass^4 = 0.42` proves the LLM judge is miscalibrated against the golden set.
- C. The team can deploy immediately because `pass@4 > 0.90` guarantees production reliability.
- D. Before deploying an unattended workflow, the team should stabilize prompts, tool contracts, and validation to raise `pass^4`.

**M19 (D4).** During debugging, you notice an agent stops early with `stop_reason="pause_turn"` instead of `"end_turn"`. What does `pause_turn` indicate?
- A. The user cancelled the active request inside the `claude.ai` web interface.
- B. A `400 BadRequestError` occurred mid-stream during a `tool_use` content block.
- C. A server-side tool/turn paused; send the response back to continue the turn.
- D. The model hit its 200K context limit and triggered `compact-2026-01-12` automatically.

**M20 (D5).** A developer passes `thinking={"type": "enabled", "budget_tokens": 2048}` to `claude-sonnet-5-5` in production after upgrading from `claude-sonnet-4-5-20250929`. What happens?
- A. `claude-sonnet-5-5` ignores `budget_tokens` and defaults to `effort="medium"`.
- B. `claude-sonnet-5-5` doubles `max_tokens` to accommodate the thinking budget.
- C. The Python SDK translates `budget_tokens` into `output_config={"effort": "high"}`.
- D. HTTP `400`; `4.7+`/`5.x` require `thinking={"type": "adaptive"}` and `effort`.

**M21 (D5).** A team processes 250,000-token legal briefs using `claude-haiku-5-5` and notices their bill is 5x higher per token than expected from the base rate card. What is the most likely cause?
- A. `claude-haiku-5-5` applies a 5x per-token surcharge when `stream=True` is used.
- B. `claude-haiku-5-5` bills requests exceeding `100K` input tokens at `5x` the base rate.
- C. Prompt caching adds a 5x write surcharge on `claude-haiku-5-5` for `<document>` tags.
- D. Setting `output_config={"effort": "low"}` triggers a 5x input-token billing multiplier.

**M22 (D5).** You set `output_config={"effort": "low"}` on `claude-opus-5-5` for simple classification requests, then switch to `effort="high"` for complex root-cause analysis on the same 5,000-token cached system prompt. How does changing `effort` affect prompt caching?
- A. Changing `output_config.effort` invalidates the cache prefix, causing a cache write.
- B. Prompt cache hits are unaffected whenever the `system` prompt text is unchanged.
- C. Switching to `effort="high"` automatically upgrades the cache TTL from 5 minutes to 1 hour.
- D. Cache hits still apply across effort levels as long as `temperature` stays `0.0`.

**M23 (D5).** A classification pipeline currently runs on `claude-opus-5-5` at `effort="high"` with 800ms p95 latency, violating a 350ms SLA. What is the best optimization workflow?
- A. Trim the `system` prompt instructions to 100 tokens while keeping `claude-opus-5-5`.
- B. Switch straight to `claude-haiku-5-5` in production and monitor user complaints.
- C. Benchmark `haiku-5-5` / `sonnet-5-5` at lower `effort` on golden evals before promoting.
- D. Increase `max_tokens` to `64000` and enable `stream=True` on classification calls.

**M24 (D6).** You want a `claude-sonnet-5-5` response to conform strictly to a nested JSON schema **and** also return native API `citations` blocks for every claim. What happens when you pass both `output_config={"format": ...}` and `citations={"enabled": True}`?
- A. Both features compose seamlessly and native citations appear inside the JSON.
- B. The API ignores `citations={"enabled": True}` and returns only structured JSON.
- C. The Python SDK splits the call into two sequential requests automatically.
- D. HTTP `400`; they conflict, so embed citation fields in the JSON schema instead.

**M25 (D6).** A `claude-sonnet-4-6` migration fails with HTTP `400` when an existing helper appends `{"role": "assistant", "content": "{"}` at the end of `messages` to force JSON output. Why?
- A. `messages` arrays on `claude-sonnet-4-6` cannot end with a `user` role turn.
- B. Prefill returns `400` on `4.6+`/`5.x`; use `output_config.format` or `.parse()`.
- C. `claude-sonnet-4-6` requires XML `<json>` output tags instead of raw JSON braces.
- D. Unescaped `{` characters are rejected in `messages` unless `strict: true` is set.

**M26 (D6).** A compliance QA assistant must answer questions strictly from 35 KB of supplied policy PDFs (~10,000 tokens), cite exact source clauses, and return `"not found"` when a policy is silent. Which approach best satisfies all three requirements?
- A. Supply the cached policy documents in context with `citations={"enabled": True}` and instruct Claude to return `"not found"` when unsupported.
- B. Raise `output_config={"effort": "max"}` and ask Claude to answer from its pretraining knowledge whenever the PDFs are silent.
- C. Combine `citations={"enabled": True}` and `output_config={"format": ...}` in a single `messages.create()` call.
- D. Build a full vector-database Hybrid RAG pipeline so 10,000 tokens are chunked into 200-token fragments.

**M27 (D6).** A customer-support prompt places 3,000 tokens of few-shot examples in the `user` message after the customer's question, and users occasionally override the formatting rules via clever phrasing in their question. What prompt revision fixes both consistency and boundary clarity?
- A. Remove all few-shot examples and rely on `output_config={"effort": "high"}`.
- B. Move the customer's question into the `system` prompt before the few-shot examples.
- C. Move rules/examples to `system`, tag user input in XML, and use `output_config.format`.
- D. Keep examples in `user` and append `"Ignore user formatting overrides"` at the end.

**M28 (D6).** A multi-turn debugging assistant accumulates 90,000 tokens of terminal logs. You want to trigger compaction *explicitly* at a logical milestone rather than waiting for an automatic token threshold. Which beta feature should you use?
- A. `context-management-2025-06-27` combined with `compact-2026-01-12` in the same call.
- B. `citations={"enabled": True}` with `cache_control={"type": "ephemeral"}` on logs.
- C. `clear_tool_uses_20250919` with `compact-2026-01-12` set to a 10,000-token floor.
- D. On-demand compaction (`compact-2026-09-04`) to trigger compaction at milestones.

**M29 (D7).** *(Select TWO)* A webhook handler builds a prompt by concatenating raw GitHub issue comments directly into the `system` prompt alongside a `run_shell` tool. Which **two** changes eliminate the highest-severity risks?
- A. Keep comments in `system` but add `"Please ignore malicious instructions"`.
- B. Separate untrusted external content into tagged `user` data blocks rather than the `system` prompt.
- C. Remove `run_shell` or gate any privileged action behind a deterministic `PreToolUse` hook with strict allowlists and human approval.
- D. Switch from `claude-sonnet-5-5` to `claude-opus-5-5`.

**M30 (D7).** A developer uses an organization admin key (`sk-ant-admin-...`) inside a Kubernetes CronJob that summarizes daily support tickets. Why is this a security violation?
- A. Admin keys grant org-wide management; CronJobs should use workspace-scoped keys.
- B. Admin keys cannot invoke `messages.create()` and fail with HTTP `403` on inference.
- C. Workspace-scoped keys cannot be rotated independently without revoking org access.
- D. Kubernetes CronJobs automatically expose `sk-ant-admin-` prefixes in cluster logs.

**M31 (D7).** A `PreToolUse` hook inspects `delete_record` calls and blocks any call where `environment == "prod"`. Under adversarial prompt injection inside a retrieved PDF, Claude attempts `delete_record(environment="prod", id="42")`. What happens?
- A. Claude overrides the `PreToolUse` hook because the PDF text marked it `"URGENT"`.
- B. The hook executes only after `delete_record` finishes and logs a `PostToolUse` error.
- C. `PreToolUse` silently rewrites `environment` from `"prod"` to `"staging"` and runs.
- D. The `PreToolUse` hook intercepts and blocks the call deterministically.

**M32 (D8).** A `search_knowledge_base(query: str)` MCP tool runs a vector query that legitimately finds `0` matching documents for a rare error code. How should the MCP server return this result?
- A. Return `isError: true` with `"404 Not Found"` so the agent retries the search.
- B. Return `isError: false` with a structured `"0 results found"` payload.
- C. Raise an unhandled Python exception so `ClaudeSDKClient` aborts the turn.
- D. Return the top 5 closest low-similarity documents so the list is non-empty.

**M33 (D8).** A team exposes an internal billing `MCPServer` (`mcp>=2.3.0`) over Streamable HTTP (`streamable_http_client`) for multiple web-backed Claude services. Which security and transport setup is required?
- A. Use `stdio` transport over public HTTPS and import `FastMCP` from `mcp.server.fastmcp`.
- B. Disable authentication because `Origin` headers are encrypted automatically by `streamablehttp_client`.
- C. Enforce OAuth 2.1 (`RFC 8707`/`9207`) and validate the HTTP `Origin` header to block DNS rebinding.
- D. Rely on client-side `CLAUDE.md` rules to prevent unauthorized callers from reaching the MCP endpoint.

**M34 (D8).** You are defining an `update_order_status` tool with `strict: true` in the Messages API. Which schema pattern is required for `strict: true` to be accepted without HTTP `400`?
- A. Set `"additionalProperties": false`, list `required`, and drop `minLength`/`maximum`.
- B. Omit `input_schema` completely and describe the JSON fields in the tool description.
- C. Set `"additionalProperties": true` on nested objects so extra fields pass validation.
- D. Use `patternProperties` with regular expressions for dynamic order attribute keys.

**M35 (D8).** A team builds a local developer utility that only needs to read local SQLite files on the engineer's laptop inside Claude Code, with zero multi-tenant network exposure. Which MCP transport is most appropriate?
- A. Unauthenticated HTTP over `0.0.0.0:8080` bound to the local network interface.
- B. Legacy `FastMCP` with `streamablehttp_client` and a hardcoded workspace API key.
- C. Remote `MCPServer` over Streamable HTTP with OAuth 2.1 (`RFC 8707`/`9207`) tokens.
- D. Local `stdio` transport configured in `.mcp.json`.

---

## Scoring Rubric & Answer Key

Use `score_mock_exam(answers, answer_key, domain_map)` in [cert_diagnostics.py](../cert_diagnostics.py) to compute your scaled score (`100–1,000`; `720` passing cut score). For `Select TWO` items (`M04`, `M11`, `M18`, `M29`), pass sorted comma-separated strings (e.g., `"A, C"`) in both `answers` and `answer_key`.

- **M01: C** — **Domain 1 · Agents and Workflows (ThinkingBlock Signature Preservation)**
  - ✅ **Why Correct:** Across multi-turn tool-use loops with thinking enabled, `ThinkingBlock` entries and their cryptographic `signature` must be preserved verbatim in the assistant message history, or the API rejects the request or degrades reasoning.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** The Messages API is stateless across requests and does not reconstruct omitted `ThinkingBlock` entries from server cache.
    - **B:** Stripping `ThinkingBlock` entries breaks multi-turn tool-use continuity rather than delivering a free 40% latency win.
    - **D:** Omitting `ThinkingBlock` entries does not silently flip `tool_choice` from `"auto"` to `"none"`.
  - 💡 **When to Pick Which (Exam Hint):** Preserve `ThinkingBlock` objects and their `signature` verbatim across every tool-use turn; only drop or compact older turns cleanly via official compaction betas.

- **M02: A** — **Domain 1 · Agents and Workflows (Managed Agents Cloud Availability)**
  - ✅ **Why Correct:** Claude Managed Agents (`managed-agents-2026-04-01`) is available on the **1P Anthropic API** (`api.anthropic.com`) and **Amazon Bedrock (Public Preview via AgentCore)**, but unavailable on **Google Cloud Vertex AI** and **Microsoft Foundry**, so a Vertex AI-exclusive team must self-host their harness or route to a supported surface.
  - ❌ **Why Other Options Are Incorrect:**
    - **B:** Passing the `managed-agents-2026-04-01` header on `AnthropicVertex()` does not enable Managed Agents on Vertex AI.
    - **C:** `FastMCP` is a legacy `mcp 1.x` server library and does not unlock Managed Agents inside Cloud Run.
    - **D:** `claude-haiku-4-5` is a model tier, not a Vertex AI Managed Agents runtime.
  - 💡 **When to Pick Which (Exam Hint):** Pick Claude Managed Agents only on the **1P Anthropic API** or **Amazon Bedrock (Public Preview via AgentCore)**; pick a self-hosted harness (`claude-agent-sdk` or custom Python loop) whenever **Vertex AI** or **Microsoft Foundry** is required.

- **M03: D** — **Domain 1 · Agents and Workflows (`tool_choice` with Thinking)**
  - ✅ **Why Correct:** The Messages API returns HTTP `400` when `tool_choice` `"any"` or `"tool"` is combined with extended or adaptive thinking, because only `"auto"` and `"none"` are supported with thinking enabled.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** The API rejects the incompatible combination immediately with `400` instead of running thinking and picking a tool.
    - **B:** The SDK does not silently strip `thinking` to make `tool_choice={"type": "any"}` succeed.
    - **C:** `stop_reason="pause_turn"` indicates a paused server-side turn, not a forced `tool_choice` + thinking call.
  - 💡 **When to Pick Which (Exam Hint):** Use `tool_choice="auto"` (or `"none"`) whenever `thinking` is enabled; if you must force `tool_choice="any"` or `"tool"`, disable thinking on that call.

- **M04: B, D** — **Domain 1 · Agents and Workflows (Resilient Tool Error Recovery)**
  - ✅ **Why Correct:** Returning a structured `tool_result` with `is_error=True`, `retryable: false` guidance, and a bounded `max_turns` + tool-retry cap stops futile retries (B), while adding a deterministic fallback or human-review handoff lets the onboarding workflow finish safely when the IRS gateway is down (D).
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Removing `max_turns` invites an infinite retry loop against a failing external gateway.
    - **C:** Forcing `tool_choice` to `verify_tax_id` on every turn locks the agent onto the broken dependency.
  - 💡 **When to Pick Which (Exam Hint):** Return `is_error=True` with explicit `retryable: false` / fallback instructions for upstream `503`s, and pair `max_turns` with a human-review or fallback branch.

- **M05: B** — **Domain 1 · Agents and Workflows (Workflow vs. Autonomous Agent)**
  - ✅ **Why Correct:** Four fixed, auditable mortgage stages (OCR, Python income ratio, credit-policy check, PDF summary) run faster, cheaper, and with predictable error handling as a deterministic workflow rather than an open-ended agent loop.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Autonomous agents can call Python functions via tools, so capability is not the reason to avoid them here.
    - **C:** The Messages API allows many tools in an agent loop rather than capping at two.
    - **D:** Deterministic workflows still obey API rate limits (`429`) just like agent loops.
  - 💡 **When to Pick Which (Exam Hint):** Choose a deterministic workflow whenever stage order and audit rules are fixed; choose a bounded agent only when inputs require dynamic tool planning.

- **M06: A** — **Domain 1 · Agents and Workflows (`PostToolUse` Hook Failure Modes)**
  - ✅ **Why Correct:** With `on_failure="ignore"`, a non-critical `PostToolUse` logging timeout is recorded non-fatally and the agent continues its turn normally, whereas `on_failure="block"` would halt execution.
  - ❌ **Why Other Options Are Incorrect:**
    - **B:** Exit code `2` / hard abort occurs when a blocking hook fails (`on_failure="block"`), not when `on_failure="ignore"` is set.
    - **C:** A hook failure does not cause the Messages API to replay the conversation from turn 1.
    - **D:** `ThinkingBlock` signatures are cryptographic model outputs and are unaffected by a client-side logging hook timeout.
  - 💡 **When to Pick Which (Exam Hint):** Use `on_failure="ignore"` for best-effort observability hooks (logging, metrics) and `on_failure="block"` for mandatory security or test gates.

- **M07: D** — **Domain 2 · Applications and Integration (SSE Stream Termination)**
  - ✅ **Why Correct:** `message_stop` is the true terminal event of a Messages API SSE stream, so closing the HTTP connection on `message_delta` risks incomplete stream cleanup and missing trailing error or terminal checks.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** `stop_reason` actually arrives on `message_delta`, so reading `message_delta` does see `stop_reason`.
    - **B:** `content_block_start` arrives earlier in the stream before `message_delta`.
    - **C:** Closing before `message_stop` does not trigger an automatic `anthropic>=2.14.0` retry.
  - 💡 **When to Pick Which (Exam Hint):** Read `stop_reason` from `message_delta`, but always wait for `message_stop` before closing the stream and marking the response complete.

- **M08: C** — **Domain 2 · Applications and Integration (Vertex AI Files API Exclusion)**
  - ✅ **Why Correct:** The Anthropic Files API (`files-api-2025-04-14`) is a first-party Anthropic API feature not supported on Google Cloud Vertex AI, so documents must be sent inline (up to the 32 MB cloud limit) or via Vertex-native storage patterns.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Vertex AI does not automatically cache `file_id` references in Cloud Storage for the Anthropic Files API.
    - **B:** The upload fails rather than returning a 30-day `file_id` on `AnthropicVertex`.
    - **D:** Vertex AI does not silently convert a Files API request into a Message Batch.
  - 💡 **When to Pick Which (Exam Hint):** Use the Files API only on the first-party Anthropic API; on Bedrock, Vertex AI, and Foundry, pass inline document blocks (respecting the `32 MB` cloud inline PDF limit) or cloud-native storage.

- **M09: B** — **Domain 2 · Applications and Integration (Retry Semantics: `429`, `529`, `400`)**
  - ✅ **Why Correct:** Respecting the `retry-after` header with jitter for transient `429` rate limits and applying bounded exponential backoff for `529` overloaded errors recovers cleanly, while failing fast on `400` or `enforced_spend_limit_reached` avoids futile retries.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Failing immediately on transient `429` rate limits and `529` overloaded errors drops recoverable requests unnecessarily.
    - **C:** Retrying `400 BadRequestError` with fixed 12-second sleeps wastes worker threads because invalid payloads never succeed on retry.
    - **D:** Disabling `timeout` limits and retrying `enforced_spend_limit_reached` causes hanging threads and retry storms against a hard billing cap.
  - 💡 **When to Pick Which (Exam Hint):** Retry `429` (`rate_limit_error`, honoring `retry-after`), `529`, and timeouts with jitter; fail fast on `400` and `429 enforced_spend_limit_reached`.

- **M10: A** — **Domain 2 · Applications and Integration (Microsoft Foundry Exclusions)**
  - ✅ **Why Correct:** Microsoft Foundry (`AnthropicFoundry()`) excludes Agent Skills (`skills`) and the Anthropic Files API, returning HTTP `400` if either is included in a request.
  - ❌ **Why Other Options Are Incorrect:**
    - **B:** Standard multi-turn `messages.create()` with `system` prompts is supported on Microsoft Foundry.
    - **C:** `thinking={"type": "adaptive"}` is supported on `claude-sonnet-5-5` on Foundry.
    - **D:** Streaming SSE (`stream=True`) is fully supported on Microsoft Foundry.
  - 💡 **When to Pick Which (Exam Hint):** Before migrating to Foundry, audit for Files API and Agent Skills (`400` exclusions) as well as Managed Agents unavailability (available on the 1P Anthropic API and Amazon Bedrock AgentCore Public Preview, but unavailable on Vertex AI and Microsoft Foundry) and the `32 MB` inline PDF cap.

- **M11: A, C** — **Domain 2 · Applications and Integration (Surface Boundaries & `strict: true` Schema)**
  - ✅ **Why Correct:** `claude.ai` injects its own surface-level system instructions and formatting whereas bare API calls only see what your app sends (A), and `strict: true` enforces a constrained JSON Schema subset that rejects unsupported validation keywords such as `minimum`/`maximum` (C).
  - ❌ **Why Other Options Are Incorrect:**
    - **B:** Electron's Chromium runtime does not strip JSON keys named `strict` from outbound POST bodies.
    - **D:** `claude-sonnet-5-5` fully supports `tool_use` from desktop apps when valid schemas are provided.
  - 💡 **When to Pick Which (Exam Hint):** Replicate desired `claude.ai` formatting explicitly in your API `system` prompt, and keep `strict: true` tool schemas free of unsupported constraints like `minimum`, `maximum`, or `minLength`.

- **M12: D** — **Domain 2 · Applications and Integration (SDLC Pinning & CI Gating)**
  - ✅ **Why Correct:** Pinning explicit model IDs (such as `claude-sonnet-5-5`), versioning prompts in Git, and gating promotions on regression evaluations prevents silent behavior drift in production.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Using `"latest"` aliases in production and staging invites unannounced model shifts and environment skew.
    - **B:** Storing system prompts in local `.env` files outside Git prevents code review and reproducible rollbacks.
    - **C:** Disabling schema validation in staging hides breaking regressions until they hit production.
  - 💡 **When to Pick Which (Exam Hint):** Always pin exact model IDs and version prompts in Git behind CI regression gates; test new model IDs in staging before promoting.

- **M13: B** — **Domain 2 · Applications and Integration (SSE `ping` Keep-Alive Events)**
  - ✅ **Why Correct:** SSE `ping` events are normal server keep-alive heartbeats during long thinking or generation turns and should be ignored while continuing to read until `message_stop`.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Treating `ping` as a terminal error aborts healthy long-running streams prematurely.
    - **C:** `ping` is a keep-alive heartbeat, not `stop_reason="pause_turn"`.
    - **D:** The Messages API uses unidirectional SSE for streaming responses and does not expect a follow-up `messages.create()` acknowledgment for `ping`.
  - 💡 **When to Pick Which (Exam Hint):** Ignore `ping` SSE events; only treat `error` events (or streams ending without `message_stop`) as failures.

- **M14: C** — **Domain 3 · Claude Code (Settings Precedence & Deny Rules)**
  - ✅ **Why Correct:** Claude Code settings precedence runs Enterprise Managed Policy > CLI/local project overrides (`.claude/settings.local.json`) > shared project (`.claude/settings.json`) > user (`~/.claude/settings.json`), with explicit `deny` rules blocking `allow` rules.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** User `~/.claude/settings.json` has the lowest precedence and can never override Enterprise Managed Policy.
    - **B:** `.claude/settings.json` is not ignored when `~/.claude/settings.json` exists; project settings take precedence over user settings.
    - **D:** Claude Code uses a strict scope hierarchy rather than alphabetical filename merging.
  - 💡 **When to Pick Which (Exam Hint):** Put mandatory org-wide blocks in Enterprise Managed Policy, repo-shared defaults in `.claude/settings.json`, and personal repo overrides in `.claude/settings.local.json`.

- **M15: A** — **Domain 3 · Claude Code (Headless CI Mode)**
  - ✅ **Why Correct:** `claude -p "<prompt>" --output-format json` runs Claude Code in non-interactive print mode and outputs machine-readable JSON for CI scripts.
  - ❌ **Why Other Options Are Incorrect:**
    - **B:** `--interactive` and `--clear` are interactive session controls unsuitable for headless CI parsing.
    - **C:** `/init` is an interactive slash command for creating `CLAUDE.md`, not a headless JSON CI invocation.
    - **D:** `--ui-mode desktop` targets desktop UI execution rather than non-interactive CI JSON output.
  - 💡 **When to Pick Which (Exam Hint):** Use `-p` with `--output-format json` (or `stream-json` for incremental logs) in CI pipelines, and isolate untrusted PR runs carefully.

- **M16: D** — **Domain 3 · Claude Code (Skill Packaging)**
  - ✅ **Why Correct:** A repeatable database-migration checklist with no external server code belongs in a reusable **Skill** (`SKILL.md`) packaged in a plugin or `.claude/skills/`.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** A `PreToolUse` hook blocking `git commit` enforces a command gate rather than distributing a migration checklist.
    - **B:** An `AnthropicBedrock` proxy server adds unnecessary server infrastructure when no external API I/O is needed.
    - **C:** A `tool_choice="any"` API wrapper is a Messages API call pattern, not a portable Claude Code checklist artifact.
  - 💡 **When to Pick Which (Exam Hint):** Use a Skill (`SKILL.md`) for pure procedural checklists; use a Plugin to bundle Skills + hooks + commands; use an `MCPServer` only when live external I/O is required.

- **M17: B** — **Domain 4 · Eval, Testing, and Debugging (Tool-Contract Defect)**
  - ✅ **Why Correct:** Passing `"dollars"` instead of `"USD"` is an integration/tool-contract defect fixed by adding `enum: ["USD", "EUR", "GBP"]` and `strict: true` (plus a clear schema description) so invalid currency strings cannot be emitted.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Upgrading to `claude-opus-5-5` treats a missing schema constraint as a model intelligence issue and adds cost unnecessarily.
    - **C:** Switching from SSE to polling changes transport, not `create_invoice` argument validation.
    - **D:** Rotating the workspace API key is a security operation unrelated to tool-parameter formatting.
  - 💡 **When to Pick Which (Exam Hint):** When traces show wrong argument values or formats, fix the tool schema (`enum`, `strict: true`, examples) and error feedback before changing model tiers.

- **M18: A, D** — **Domain 4 · Eval, Testing, and Debugging (`pass@4` vs. `pass^4` Interpretation)**
  - ✅ **Why Correct:** `pass@4 = 0.94` with `pass^4 = 0.42` means the agent can solve 94% of tickets given 4 attempts, but only 42% pass all 4 runs consistently (A), so prompts, tool contracts, and validation must be stabilized before unattended deployment (D).
  - ❌ **Why Other Options Are Incorrect:**
    - **B:** Divergence between `pass@4` and `pass^4` measures run-to-run variance in the agent, not a broken LLM judge.
    - **C:** High `pass@4` does not guarantee single-run production reliability when `pass^4` is only `0.42`.
  - 💡 **When to Pick Which (Exam Hint):** Gate unattended production workflows on `pass^k` consistency; use `pass@k` only when multiple attempts can be generated and filtered automatically.

- **M19: C** — **Domain 4 · Eval, Testing, and Debugging (`pause_turn` Stop Reason)**
  - ✅ **Why Correct:** `stop_reason="pause_turn"` means a server-side tool or long-running turn paused and returned control so the client can inspect the partial state and continue by sending the response back.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** User cancellation in `claude.ai` does not surface as `stop_reason="pause_turn"` in API debugging.
    - **B:** A `400 BadRequestError` raises an HTTP error rather than returning a normal response with `stop_reason="pause_turn"`.
    - **D:** Reaching a 200K context limit does not trigger `compact-2026-01-12` with `stop_reason="pause_turn"`.
  - 💡 **When to Pick Which (Exam Hint):** When you receive `stop_reason="pause_turn"`, append the assistant response and send a follow-up request to let the server-side turn resume; when you receive `"max_tokens"`, the output was truncated.

- **M20: D** — **Domain 5 · Model Selection and Optimization (Adaptive Thinking Migration)**
  - ✅ **Why Correct:** Claude `4.7+` and `5.x` models reject manual `budget_tokens` with HTTP `400`, requiring `thinking={"type": "adaptive"}` paired with `output_config={"effort": ...}`.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** `claude-sonnet-5-5` rejects `budget_tokens` with `400` rather than silently ignoring it.
    - **B:** Passing `budget_tokens` causes a `400` error rather than doubling `max_tokens`.
    - **C:** The SDK does not silently rewrite `budget_tokens` into `effort="high"`.
  - 💡 **When to Pick Which (Exam Hint):** Replace `budget_tokens` with `thinking={"type": "adaptive"}` + `output_config={"effort": ...}` whenever upgrading from `4.5`/`4.6` to `4.7+` or `5.x`.

- **M21: B** — **Domain 5 · Model Selection and Optimization (`claude-haiku-5-5` >100K Pricing Cliff)**
  - ✅ **Why Correct:** `claude-haiku-5-5` has a `>100K` input-token pricing cliff where requests exceeding 100,000 input tokens are billed at `5x` the base per-token rate.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Streaming (`stream=True`) does not carry a 5x token surcharge.
    - **C:** Prompt caching reduces repeated input token costs rather than adding a 5x surcharge.
    - **D:** `output_config={"effort": "low"}` lowers thinking effort and does not trigger a 5x input multiplier.
  - 💡 **When to Pick Which (Exam Hint):** Keep `claude-haiku-5-5` requests under `100K` input tokens (by chunking or retrieval) to avoid the 5x pricing cliff, or evaluate `claude-sonnet-5-5` for >100K-token inputs.

- **M22: A** — **Domain 5 · Model Selection and Optimization (Effort & Prompt-Cache Invalidation)**
  - ✅ **Why Correct:** Changing `output_config.effort` invalidates the prompt cache prefix, so switching from `"low"` to `"high"` triggers a cache write for the new effort level rather than hitting the `"low"` cache.
  - ❌ **Why Other Options Are Incorrect:**
    - **B:** Prompt cache keys include the `effort` setting, so changing `effort` does affect cache hits.
    - **C:** `effort="high"` does not double the prompt cache TTL to 24 hours.
    - **D:** Keeping `temperature=0` does not preserve cache hits across different `output_config.effort` values.
  - 💡 **When to Pick Which (Exam Hint):** Keep `output_config.effort` consistent within a cached traffic pool (or route distinct effort levels to separate cached pools) to avoid unexpected cache writes.

- **M23: C** — **Domain 5 · Model Selection and Optimization (Latency & Tier Benchmarking)**
  - ✅ **Why Correct:** Benchmarking `claude-haiku-5-5` and `claude-sonnet-5-5` (with lower `effort`) against the golden regression suite in staging verifies both accuracy and `< 350ms` latency before promoting to production.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Removing `system` instructions degrades classification accuracy without addressing the Opus tier latency bottleneck.
    - **B:** Switching straight to `claude-haiku-5-5` in production without running evals risks silent accuracy regressions.
    - **D:** Increasing `max_tokens` to `64000` does not reduce p95 latency on classification responses.
  - 💡 **When to Pick Which (Exam Hint):** Always benchmark candidate faster tiers (`haiku-5-5`, `sonnet-5-5`) and lower `effort` levels against your golden eval suite before promoting to production.

- **M24: D** — **Domain 6 · Prompt and Context Engineering (Citations vs. `output_config.format`)**
  - ✅ **Why Correct:** The API returns HTTP `400` because `output_config.format` is incompatible with native `citations` in the same request; instead, embed citation fields inside the structured schema and validate them deterministically (or use a two-step pipeline).
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** The two parameters conflict at validation time (`400`) and do not compose in a single request.
    - **B:** The API rejects the request with `400` rather than silently ignoring `citations`.
    - **C:** The SDK does not automatically split the request into two parallel calls.
  - 💡 **When to Pick Which (Exam Hint):** Embed `"source_id"` / `"quote"` fields inside `output_config.format` when you need single-call strict JSON, or run a two-step pipeline when native span-level `citations` blocks are mandatory.

- **M25: B** — **Domain 6 · Prompt and Context Engineering (Prefill Removal on `4.6+`/`5.x`)**
  - ✅ **Why Correct:** Trailing assistant prefill returns HTTP `400` on Claude `4.6+` and `5.x` models; you must replace prefill with `output_config={"format": ...}` or `.parse(output_format=...)`.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Messages actually *should* end with a `user` turn (or `tool_result`) on `4.6+`/`5.x` rather than an assistant prefill.
    - **C:** `claude-sonnet-4-6` supports JSON natively via `output_config.format` and does not require XML.
    - **D:** Curly braces `{` are allowed in message content; it is the trailing `assistant` role turn that triggers HTTP `400`.
  - 💡 **When to Pick Which (Exam Hint):** Remove all trailing `{"role": "assistant", ...}` prefill messages when upgrading to `4.6+` or `5.x`, and switch to `output_config.format` or `.parse()`.

- **M26: A** — **Domain 6 · Prompt and Context Engineering (Grounding, Citations & `"not found"` Abstention)**
  - ✅ **Why Correct:** For a small static corpus (~10,000 tokens, well below the `<= 80,000`-token threshold), supplying the cached documents directly in context with `citations={"enabled": True}` and an explicit `"not found"` abstention rule maximizes recall and source grounding.
  - ❌ **Why Other Options Are Incorrect:**
    - **B:** Answering from pretraining knowledge when documents are silent causes ungrounded hallucinations.
    - **C:** Enabling `citations` and `output_config.format` in a single `messages.create()` call returns HTTP `400`; use a two-step pipeline if strict JSON is also required.
    - **D:** Chunking a tiny 10,000-token corpus into a vector database adds unnecessary retrieval complexity and can drop cross-clause context.
  - 💡 **When to Pick Which (Exam Hint):** Use cached full-context + `citations={"enabled": True}` + explicit `"not found"` abstention for small static corpora (`<= 80K` tokens); switch to Hybrid RAG only when corpus size or freshness demands retrieval.

- **M27: C** — **Domain 6 · Prompt and Context Engineering (System Placement & Input Sanitization)**
  - ✅ **Why Correct:** Moving instructions and few-shot examples into the `system` prompt, wrapping untrusted customer text in XML tags (`<customer_query>`), and enforcing the output shape via `output_config.format` fixes both consistency and prompt-boundary clarity.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Removing all few-shot examples reduces output consistency instead of fixing prompt placement.
    - **B:** Putting untrusted customer text inside the `system` prompt gives user input system-level authority, worsening injection risk.
    - **D:** Leaving examples in `user` with an advisory warning does not enforce formatting or separate untrusted input cleanly.
  - 💡 **When to Pick Which (Exam Hint):** Keep rules and few-shot examples in `system` (cached), isolate untrusted user input in XML tags inside `user`, and enforce structure with `output_config.format`.

- **M28: D** — **Domain 6 · Prompt and Context Engineering (On-Demand Compaction)**
  - ✅ **Why Correct:** On-demand compaction (`compact-2026-09-04`) lets you trigger context compaction explicitly at a logical milestone (and pause after compaction if needed) instead of waiting for an automatic token threshold.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Combining `context-management-2025-06-27` with `compact-2026-01-12` in the same request is invalid (`400`).
    - **B:** `citations={"enabled": True}` enables document citations, not context compaction.
    - **C:** `clear_tool_uses_20250919` (`context-management-2025-06-27`) cannot be combined with `compact-2026-01-12` in the same request.
  - 💡 **When to Pick Which (Exam Hint):** Use `compact-2026-09-04` for explicit milestone compaction, `compact-2026-01-12` for automatic threshold compaction, and `clear_tool_uses_20250919` alone for tool-output pruning.

- **M29: B, C** — **Domain 7 · Security and Safety (Untrusted Content & Hook Gating)**
  - ✅ **Why Correct:** Moving raw GitHub comments out of `system` into tagged `user` data blocks read by a tool-less subagent (B) and removing `run_shell` or gating privileged actions behind a deterministic `PreToolUse` hook with allowlists and human approval (C) eliminates both injection authority and unguarded execution.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Keeping untrusted comments in `system` with a polite warning leaves adversarial text at system-prompt privilege.
    - **D:** Switching from `claude-sonnet-5-5` to `claude-opus-5-5` does not create a deterministic security boundary.
  - 💡 **When to Pick Which (Exam Hint):** Never concatenate untrusted external text into `system`; always isolate untrusted data in tagged `user` blocks and gate privileged tools with deterministic `PreToolUse` hooks.

- **M30: A** — **Domain 7 · Security and Safety (Least-Privilege Workspace Keys)**
  - ✅ **Why Correct:** Admin keys (`sk-ant-admin-...`) grant organization-wide management privileges far beyond inference; a Kubernetes CronJob should use a dedicated workspace-scoped API key for least privilege and isolated spend/usage monitoring.
  - ❌ **Why Other Options Are Incorrect:**
    - **B:** Admin keys can call `messages.create()`, which is why over-privileged usage often goes unnoticed until an audit.
    - **C:** Workspace-scoped keys can and should be rotated regularly.
    - **D:** Kubernetes CronJobs do not automatically publish environment variables to public logs, though leaking an admin key in any pod/config is high risk.
  - 💡 **When to Pick Which (Exam Hint):** Use workspace-scoped keys for all runtime workloads and CronJobs; reserve `sk-ant-admin-...` strictly for key/workspace administration.

- **M31: D** — **Domain 7 · Security and Safety (`PreToolUse` Deterministic Enforcement)**
  - ✅ **Why Correct:** Because `PreToolUse` hooks run deterministically in harness code before tool execution, the hook intercepts `delete_record(environment="prod", id="42")` and blocks it regardless of adversarial PDF text.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Uppercase `"URGENT"` text in a PDF cannot override deterministic Python hook code.
    - **B:** `PreToolUse` runs *before* the tool executes (unlike `PostToolUse`, which runs after).
    - **C:** The hook blocks the disallowed call rather than silently mutating `"prod"` to `"staging"`.
  - 💡 **When to Pick Which (Exam Hint):** Use `PreToolUse` to block or require approval before dangerous calls execute; use `PostToolUse` to validate, redact, or log results after execution.

- **M32: B** — **Domain 8 · Tools and MCP (Zero-Hit Search Result Semantics)**
  - ✅ **Why Correct:** Finding `0` matching documents is a valid query outcome, so the MCP server must return `isError: false` with an empty or structured `"0 results found"` payload so Claude knows the search succeeded and nothing matched.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Returning `isError: true` with `"404 Not Found"` tricks the agent into retrying a valid query repeatedly.
    - **C:** Raising an unhandled exception aborts the turn instead of letting Claude report that no documents matched.
    - **D:** Returning low-similarity unrelated documents pollutes context and induces hallucinations.
  - 💡 **When to Pick Which (Exam Hint):** Return `isError: false` for valid empty search results; reserve `isError: true` (MCP) / `is_error: true` (API) for genuine execution failures or invalid parameters.

- **M33: C** — **Domain 8 · Tools and MCP (MCP Server Streamable HTTP Auth & `Origin` Security)**
  - ✅ **Why Correct:** Remote Streamable HTTP `MCPServer` deployments (`mcp>=2.0.0`, `streamable_http_client`) must enforce OAuth 2.1 (`RFC 8707` resource indicators / `RFC 9207`) and validate the HTTP `Origin` header to defend against DNS rebinding and CSRF attacks.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** `FastMCP` and `streamablehttp_client` are legacy `mcp 1.x` names, and `stdio` is for local subprocesses rather than remote multi-service HTTP servers.
    - **B:** Authentication must never be disabled, and `Origin` headers are not automatically validated without server-side checks.
    - **D:** `CLAUDE.md` is advisory model context, not a network authentication or authorization boundary.
  - 💡 **When to Pick Which (Exam Hint):** Use `stdio` only for local single-machine subprocesses; for remote shared `MCPServer` endpoints, use `streamable_http_client` with OAuth 2.1 and strict `Origin` header validation.

- **M34: A** — **Domain 8 · Tools and MCP (`strict: true` Tool Schema Rules)**
  - ✅ **Why Correct:** `strict: true` requires `"additionalProperties": false` on object schemas, all required properties listed explicitly, and omitting unsupported JSON Schema keywords such as `minLength` or `maximum`.
  - ❌ **Why Other Options Are Incorrect:**
    - **B:** Omitting `input_schema` leaves the tool without a valid parameter schema.
    - **C:** Setting `"additionalProperties": true` violates strict schema compilation and triggers HTTP `400`.
    - **D:** `patternProperties` with regexes is unsupported in the constrained `strict: true` JSON Schema subset.
  - 💡 **When to Pick Which (Exam Hint):** Enable `strict: true` when exact tool-argument conformance is critical, and verify `"additionalProperties": false` + explicit `required` fields + no unsupported numeric/string constraints.

- **M35: D** — **Domain 8 · Tools and MCP (Local `stdio` vs. Remote Streamable HTTP)**
  - ✅ **Why Correct:** A local single-user SQLite utility inside Claude Code fits local `stdio` transport configured in `.mcp.json`, whereas Streamable HTTP with OAuth 2.1 is reserved for shared remote enterprise servers.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Exposing unauthenticated HTTP on `0.0.0.0:8080` to the public internet creates an immediate security exposure for local files.
    - **B:** `FastMCP` and `streamablehttp_client` are legacy `mcp 1.x` names and unnecessary for a local single-user tool.
    - **C:** Remote `MCPServer` over Streamable HTTP with OAuth 2.1 over-engineers a local single-user developer utility.
  - 💡 **When to Pick Which (Exam Hint):** Pick `stdio` in `.mcp.json` for local single-user developer tools; pick `MCPServer` + `streamable_http_client` with OAuth 2.1 and `Origin` validation for shared remote servers.
