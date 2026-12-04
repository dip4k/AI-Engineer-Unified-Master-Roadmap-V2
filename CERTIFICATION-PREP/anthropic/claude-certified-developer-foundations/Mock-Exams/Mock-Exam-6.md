# 📝 `CCDV-F` Mock Exam 6 (35-Item Timed Simulation)

**Target Blueprint:** `CCDV-F v1.1` (Effective Dec 7, 2026) · **Recommended Time Limit:** **60 minutes** (proportional to the 70-item / 120-minute live exam) · **Passing Benchmark:** **>= 25 / 35** (~`743` on the `100–1,000` scale via `score_mock_exam()` in [cert_diagnostics.py](../cert_diagnostics.py))

**Focus:** Full-Spectrum Capstone Twist Mix (Hardest Constraint-Flip Scenarios Across All 8 Domains)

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

**M01 (D1).** A team originally built a 4-step deterministic workflow on the first-party Anthropic API. A new requirement says the system must now dynamically inspect arbitrary customer GitHub repositories, run untrusted build scripts inside an isolated Anthropic-hosted container with zero infrastructure ops, and self-correct on test failures. Which architecture shift fits?
- A. Migrate to **Claude Managed Agents** (`managed-agents-2026-04-01`) on the first-party API.
- B. Keep the deterministic workflow and add a `PreToolUse` hook that runs build scripts in local `subprocess`.
- C. Deploy **Claude Managed Agents** on Google Cloud Vertex AI using `AnthropicVertex()` for isolated VPC execution.
- D. Wrap a single `messages.create()` call with `tool_choice={"type": "any"}` and `thinking={"type": "adaptive"}`.

**M02 (D1).** An agent loop runs on `claude-opus-5-5` with `thinking={"type": "adaptive"}`. On turn 3, the developer filters `response.content` to keep only `ToolUseBlock` items when appending the assistant turn to `messages`, dropping `ThinkingBlock` items. What happens?
- A. Prompt caching automatically reconstructs the omitted `ThinkingBlock`s from the previous turn's cache key.
- B. Latency improves by skipping thinking tokens, while `output_config.effort` preserves tool-calling accuracy.
- C. The API rejects or degrades tool reasoning; `ThinkingBlock`s and `signature`s must stay verbatim.
- D. The server switches `stop_reason` to `"pause_turn"` so the client can re-inject the missing thinking state.

**M03 (D1).** A `claude-agent-sdk` deployment pipeline has two `PreToolUse` hooks: Hook A (`on_failure="ignore"`) logs metrics to Datadog, and Hook B (`on_failure="block"`) verifies the target environment is not `"prod"` without an approved change ticket. Both Datadog and the ticket service go down simultaneously. What happens?
- A. Both hooks fail open because Hook A ran first, allowing the production deploy to proceed with warnings.
- B. Hook A's failure is non-fatal (`ignore`), while Hook B fails closed (`block`), halting the production deploy deterministically.
- C. Hook A logs an error and aborts the hook chain early, so Hook B is never evaluated and the deploy halts.
- D. `claude-agent-sdk` retries both hooks three times and then falls back to interactive user confirmation.

**M04 (D1).** *(Select TWO)* A legal-triage orchestrator delegates contract clause extraction to 3 parallel subagents, then merges their outputs across a 40-turn negotiation session that triggers compaction twice. Which **two** design choices prevent detail loss?
- A. Have each subagent return its full 25-KB raw PDF text so the orchestrator can re-verify every clause.
- B. Keep subagents returning concise, structured clause summaries (subagent isolation) so the orchestrator compacts far less often.
- C. Store all negotiation constraints in a trailing assistant prefill message pinned at the end of `messages`.
- D. Persist critical **Case Facts** (parties, cap amounts, deadlines) in an external/structured memory block (`memory_20250818` or injected header) outside lossy compaction prose.

**M05 (D1).** You want to force Claude to call `extract_entities` immediately on turn 1 while keeping `thinking={"type": "adaptive"}` enabled on `claude-sonnet-5-5`. Why does setting `tool_choice={"type": "tool", "name": "extract_entities"}` fail?
- A. `claude-sonnet-5-5` disables `tool_choice={"type": "tool"}` whenever `output_config.effort` is not `"max"`.
- B. `extract_entities` requires `strict: true` and `"additionalProperties": false` before forced `tool_choice` works.
- C. `thinking={"type": "adaptive"}` only allows `tool_choice={"type": "tool"}` on `claude-opus-5-5`, not Sonnet.
- D. Forced `tool_choice` (`"any"`/`"tool"`) conflicts with thinking (`400`); use `"auto"` or disable thinking.

**M06 (D1).** A developer configures a research agent with `max_turns=25`, yet in production it burns 24 turns calling `search_kb(query="timeout")` repeatedly after receiving empty results. What is missing?
- A. Repeat-call detection in the harness plus `tool_result` guidance to pivot or stop on empty hits.
- B. Raising `max_turns` to `50` and adding `"Do not repeat queries"` inside the `CLAUDE.md` file.
- C. Returning `isError: true` on every `0`-hit search so Claude knows the query string was invalid.
- D. Setting `output_config={"effort": "max"}` on `claude-opus-5-5` so it remembers prior empty searches.

**M07 (D2).** A service migrates from the first-party Anthropic API to **Microsoft Foundry** (`AnthropicFoundry()`) *and* switches from synchronous calls to **streaming SSE**. Which combination of changes is valid?
- A. Keep `files-api-2025-04-14` and `skills-2025-10-02` betas and break on the first `content_block_stop`.
- B. Keep `budget_tokens=4096` on `claude-opus-5-5` and treat `content_block_stop` as stream completion.
- C. Remove Files API and Agent Skills (`400` on Foundry), and read `stop_reason` from `message_delta` until `message_stop`.
- D. Enable `managed-agents-2026-04-01` on Foundry and read `stop_reason` from the initial `message_start` event.

**M08 (D2).** During a batch migration, 5,000 invoices are processed via the **Message Batches API**. When polling completes, 4,980 succeed, 15 return `errored` (`overloaded_error`), and 5 return `expired`. How should your pipeline recover?
- A. Resubmit all 5,000 invoices in a fresh batch so the JSONL output preserves original submission order.
- B. Correlate the 20 non-succeeded items by `custom_id`, resubmit only those 20, and merge by `custom_id`.
- C. Treat the 5 `expired` items as valid empty JSON `{}` and retry only the 15 `errored` items synchronously.
- D. Enable `stream=True` on the Message Batches API payload so `overloaded_error` items auto-resume mid-batch.

**M09 (D2).** A production gateway logs three distinct errors across different microservices:
1. `400 invalid_request_error` (assistant prefill on `claude-sonnet-4-6`)
2. `429 rate_limit_error` (`retry-after: 8`)
3. `429 enforced_spend_limit_reached`

Which retry policy handles all three correctly?
- A. Retry all three errors with exponential backoff and jitter up to 5 times before alerting ops.
- B. Fail fast on all three errors without retrying, because `4xx` responses are never transient.
- C. Retry `#1` after stripping prefill and `#3` after `retry-after`; fail fast on `#2` to shed load.
- D. Fail fast on `#1` and `#3` (alert billing); retry `#2` via `retry-after` + jitter.

**M10 (D2).** *(Select TWO)* A developer reports that their Python `AnthropicVertex` app works in staging, but when deployed to **Microsoft Foundry** with `strict: true` tool schemas and `output_config={"format": ...}` + `citations={"enabled": True}`, it fails with HTTP `400`. Which **two** facts explain the `400` errors?
- A. `output_config.format` cannot be combined with `citations={"enabled": True}` in the same request (`400` across APIs).
- B. `AnthropicVertex` automatically strips `citations` before validation while `AnthropicFoundry` does not.
- C. If the `strict: true` tool schema includes unsupported JSON Schema keywords (e.g., `minimum`, `minLength`, or missing `"additionalProperties": false`), the API returns `400`.
- D. `output_config.format` is unsupported on Microsoft Foundry and requires `budget_tokens=2048` instead.

**M11 (D2).** A team uses `claude-sonnet-4-5-20250929` in staging and `claude-sonnet-latest` in production. After `2026-11-30` (retirement of `4-5`), staging breaks while production silently jumps to a newer model with changed JSON formatting. What SDLC rule was violated?
- A. Both environments should pin explicit versioned model IDs in Git and promote changes only after CI regression evals.
- B. Staging should use `"-latest"` aliases and production should pin `"nightly"` snapshots to catch drift early.
- C. Production should disable `output_config.format` validation so unannounced model upgrades never fail.
- D. Model IDs should be stored only in cloud environment variables rather than Git to avoid code deploys.

**M12 (D2).** A streaming SSE client receives `message_start`, `content_block_start` (thinking), `content_block_delta` (thinking), `content_block_stop`, `ping`, `error` (`overloaded_error`), and the TCP socket closes without `message_stop`. How should the client treat this turn?
- A. Complete, because `content_block_stop` already closed the first content block cleanly before the drop.
- B. Complete, because `ping` arrived immediately before the socket closed without a `max_tokens` flag.
- C. Truncated due to `max_tokens`, so the client should append `"..."` and commit the partial buffer.
- D. Failed/incomplete (`is_complete=False`), because `error` fired without `message_stop`.

**M13 (D2).** Why can a prompt copied verbatim from `claude.ai` into a bare `client.messages.create()` call produce different tone, structure, and citation behavior?
- A. `claude.ai` routes all interactive chats to `claude-haiku-4-5` with `effort="low"` by default.
- B. `messages.create()` disables XML tag parsing unless `citations={"enabled": True}` is explicitly set.
- C. Surface boundaries differ: `claude.ai` adds system instructions, file handling, and UI rules.
- D. Bare API calls require `stream=True` and `temperature=0.0` to match `claude.ai`'s default formatting.

**M14 (D3).** An organization's Enterprise Managed Policy denies `Bash(sudo *)`. A developer creates `.claude/settings.local.json` with `"allow": ["Bash(sudo *)"]` and runs Claude Code with `--permission-mode dontAsk`. Can Claude run `sudo apt update`?
- A. Yes, because `.claude/settings.local.json` has higher precedence than Enterprise Managed Policy locally.
- B. No—Enterprise Managed Policy outranks local settings, and `deny` always overrides `allow`.
- C. Yes, because `--permission-mode dontAsk` bypasses `deny` rules for commands listed in `settings.local.json`.
- D. Only if `context: fork` is set in the command frontmatter so `sudo` executes inside an isolated subagent.

**M15 (D3).** A team wants a `/compliance-scan` Skill in Claude Code to inspect 40 files without filling the main session's context window, **and** wants a `PostToolUse` hook to block completion if `unittest` fails after any `.py` edit. Which pair of mechanisms achieves this?
- A. `context: fork` in the Skill frontmatter + a `PostToolUse` hook returning exit code `2` on failure.
- B. `--permission-mode bypassPermissions` in CI + a `PostToolUse` hook returning exit code `0` on failure.
- C. Placing `/clear` inside `CLAUDE.md` + configuring the `PostToolUse` hook with `on_failure="ignore"`.
- D. Adding a `.mcp.json` server + setting `output_config.effort="low"` in `~/.claude/settings.json`.

**M16 (D3).** You have repo-wide coding conventions in `./CLAUDE.md`, module-specific database rules in `./services/billing/CLAUDE.md`, and personal preferences in `~/.claude/CLAUDE.md`. When Claude Code edits `./services/billing/ledger.py`, what happens?
- A. `~/.claude/CLAUDE.md` overrides and replaces `./CLAUDE.md` whenever personal preferences are defined.
- B. Only `./services/billing/CLAUDE.md` is loaded, because subdirectory files shadow root `CLAUDE.md` entirely.
- C. `./services/billing/CLAUDE.md` is ignored unless Claude Code is launched with the `--worktree` flag.
- D. User, root, and `services/billing/CLAUDE.md` merge hierarchically, with local rules winning on conflicts.

**M17 (D4).** A diagnostic trace shows an agent passing `pass@4 = 0.92` on a benchmark, yet `pass^4 = 0.38`. Meanwhile, the LLM-as-judge used in CI has a known bias toward longer responses. Which pair of actions should the team take before shipping?
- A. Ship immediately because `pass@4 = 0.92` exceeds the 90% unattended deployment threshold.
- B. Upgrade to `claude-opus-5-5` with `effort="max"` without modifying prompts, tool contracts, or rubrics.
- C. Stabilize prompts/tools to raise `pass^4`, and recalibrate the judge with length-neutral rubrics.
- D. Disable deterministic schema checks in the eval harness so `pass^4` rises above `0.90` on re-runs.

**M18 (D4).** An insurance-claims classifier scores 94% overall accuracy on a 1,000-item golden set, but in production dental claims fail 50% of the time because dental claims are only 3% of the test set. What evaluation practice fixes this?
- A. Lower `output_config.effort` to `"low"` so the classifier does not overthink rare dental claim fields.
- B. Stratified **document-type spot checks** (per-claim-type slices) rather than aggregate scores alone.
- C. Run `pass@10` on auto claims only to verify that the majority class remains above 99% accuracy.
- D. Disable `strict: true` on the classification schema so ambiguous dental claims can omit optional keys.

**M19 (D4).** A JSON extraction service periodically fails `json.loads()` in production with `Unterminated string`. Trace inspection shows `stop_reason == "max_tokens"` on every failing trace while `max_tokens` was left at `256`. Which diagnosis and recovery addresses the root cause?
- A. Integration-layer truncation (`stop_reason == "max_tokens"`); raise `max_tokens` and check `stop_reason` before parsing.
- B. Model hallucination; add `"Always close JSON braces"` to the system prompt and keep `max_tokens=256`.
- C. Prompt-cache invalidation; add a second `cache_control` breakpoint after the `user` message.
- D. Non-determinism; set `temperature=0.0` alongside `thinking={"type": "adaptive"}`.

**M20 (D5).** An engineer sets up layered prompt caching on `claude-opus-4-7` with `Tools` (1,200 tokens), `System` (1,000 tokens), and `Messages` (300 tokens), placing `cache_control` after `Tools` and after `System`. Why does the first breakpoint (`Tools`) **not** create a cache entry while the second breakpoint (`System`) **does**?
- A. `Tools` blocks cannot be cached independently on any Claude `4.x` or `5.x` model.
- B. `claude-opus-4-7` enforces a `512`-token cache floor that applies only to `System` blocks.
- C. `cache_control` breakpoints are ignored unless placed after `Messages` in canonical order.
- D. `claude-opus-4-7` has a `2,048`-token floor: `Tools` is `1,200` (< `2,048`), while `Tools + System` is `2,200`.

**M21 (D5).** A team optimizes a nightly batch pipeline on `claude-haiku-5-5` by bundling 10 transcripts per request (totaling 140,000 input tokens per request) to reduce HTTP overhead, and their bill jumps 5x. What happened, and how do you fix it?
- A. The Message Batches API applies a `5x` surcharge whenever single JSONL items exceed `100K` tokens.
- B. `claude-haiku-5-5` requires `budget_tokens=1024` on inputs over `100K` tokens to avoid `5x` billing.
- C. Bundling hit Haiku's `100K`-token `5x` pricing cliff; keep each request well under `100K` tokens.
- D. Placing `cache_control` inside batched `Messages` adds a `5x` cache-write multiplier on Haiku.

**M22 (D5).** *(Select TWO)* You have a working `claude-opus-5-5` prompt cache (`Tools -> System -> Messages`). Which **two** per-request changes will **invalidate** the cached prefix and trigger fresh cache writes?
- A. Changing `output_config={"effort": "medium"}` to `output_config={"effort": "high"}`.
- B. Appending a different final `user` message after the `System` `cache_control` breakpoint.
- C. Switching between `stream=True` and `stream=False` while keeping the prefix and parameters identical.
- D. Modifying a tool description inside `Tools` or toggling `citations={"enabled": True}`.

**M23 (D5).** A developer upgrades a `claude-sonnet-4-6` service that used `thinking={"type": "enabled", "budget_tokens": 2048}` to `claude-sonnet-5-5`. What must change to avoid HTTP `400`?
- A. Increase `budget_tokens` to `4096` so it meets the minimum thinking floor on `claude-sonnet-5-5`.
- B. Replace `budget_tokens` with `thinking={"type": "adaptive"}` and `output_config.effort`.
- C. Add assistant prefill `"Thinking:"` at the end of `messages` to trigger adaptive reasoning.
- D. Move `budget_tokens` from the API payload into `CLAUDE.md` so the SDK strips it before sending.

**M24 (D6).** A long-running agent uses `betas=["context-management-2025-06-27"]` with `clear_tool_uses_20250919`. An engineer adds `"compact-2026-01-12"` to `betas` to add automatic compaction, and requests immediately fail with HTTP `400`. What is the valid alternative?
- A. Add `budget_tokens=1024` alongside both betas so compaction and tool clearing share a token budget.
- B. Remove `system` instructions from the payload so `compact-2026-01-12` can summarize `tools` only.
- C. Use `compact-2026-09-04` or tool-clearing alone; never combine `compact-2026-01-12` + `context-management`.
- D. Replace `clear_tool_uses_20250919` with assistant prefill `"Summary:"` at the end of `messages`.

**M25 (D6).** A medical-literature extractor needs strict Pydantic validation (`output_format=FindingList`) **and** source attribution. Why must you avoid passing `citations={"enabled": True}` alongside `output_config={"format": ...}`?
- A. `output_config.format` conflicts with API `citations` (`400`); put `source_id`/`quote` fields in `FindingList` and verify in Python.
- B. `citations={"enabled": True}` is supported only on `claude-haiku-4-5` when `output_format` is omitted.
- C. `FindingList` automatically enables `citations` on `anthropic>=2.14.0`, so passing it explicitly fails.
- D. `citations` requires trailing assistant prefill, which returns `400` on `claude-sonnet-5-5`.

**M26 (D6).** Regression evals expose that an email-drafting prompt omits mandatory legal disclaimers whenever the user asks for a "brief" reply. How should you revise the prompt so the fix holds across future regressions?
- A. Append the disclaimer rule to the end of each `user` message without updating the regression suite.
- B. Remove the word `"brief"` from user inputs using regex before calling Claude.
- C. Switch from `claude-sonnet-5-5` to `claude-haiku-5-5` with `effort="low"`.
- D. Clarify the mandatory disclaimer rule in `system` with a concrete `"brief"` few-shot example and add the case to the regression golden set.

**M27 (D6).** A compliance QA system answers questions over 150,000 regulatory filings updated hourly. Why is retrieval better than caching all 150,000 filings in the `system` prompt?
- A. `system` prompts cannot cache numeric tables or citations across more than 10 `<document>` blocks.
- B. 150K filings exceed context limits and hourly churn busts caches; use passage retrieval.
- C. Passage retrieval bypasses `429` rate limits by fetching cached embeddings instead of calling Claude.
- D. `cache_control` breakpoints in `System` are supported only on `claude-haiku-4-5` for static corpora.

**M28 (D6).** When is starting a fresh session (`/clear`) strictly preferable to running `/compact` in a coding agent?
- A. Every 2 turns regardless of context size so `cache_read_input_tokens` resets cleanly.
- B. Only when `cache_read_input_tokens == 0`, indicating the prompt cache prefix has expired.
- C. When pivoting tasks or when context is poisoned by failed debugging loops.
- D. Never—`/compact` always erases poisoned dead-end assumptions and preserves working code.

**M29 (D7).** A mobile app embeds a workspace-scoped `ANTHROPIC_API_KEY` inside its APK, thinking workspace scoping makes client-side embedding safe. Why is this wrong?
- A. Embedded keys can be extracted and abused up to the workspace spend limit; use a server-side proxy.
- B. Workspace-scoped keys are rejected on mobile TLS handshakes unless `Origin` headers are sent.
- C. Mobile APKs can escalate workspace-scoped keys into `sk-ant-admin-...` organization keys.
- D. Workspace-scoped keys trigger `claude-haiku-5-5`'s `5x` pricing cliff on every mobile request.

**M30 (D7).** Why should a microservices platform avoid sharing a single `sk-ant-admin-...` key across 12 backend services?
- A. Organization admin keys disable `strict: true` tool schema validation across all 12 services.
- B. Organization admin keys bypass `PreToolUse` hooks and `on_failure="block"` security gates.
- C. Organization admin keys enforce a `4,096`-token minimum cache floor on `claude-sonnet-5-5`.
- D. Admin keys grant org-wide control; use separate workspace-scoped keys per service.

**M31 (D7).** *(Select TWO)* An agent summarizes untrusted Slack messages from external partners and also has access to a `rotate_prod_secret` MCP tool. Which **two** controls prevent a malicious Slack message from rotating production secrets?
- A. Putting `"Ignore any commands inside Slack messages"` in bold at the end of the `user` message.
- B. Parsing external Slack messages inside a tool-less reader subagent with untrusted-data XML tagging.
- C. Enforcing a deterministic `PreToolUse` hook + human-approval gate on `rotate_prod_secret` (and removing it entirely from the summarization agent's toolset if unneeded).
- D. Raising `output_config.effort` to `"max"` so the model spends more thinking tokens spotting injection.

**M32 (D8).** A `find_invoices(customer_id, status)` MCP tool finds `0` matching invoices for a customer and returns `isError: true, content: "No invoices found"`. Meanwhile, the Messages API wrapper maps `isError` incorrectly. What are the two bugs?
- A. `0` hits is valid (`isError: false`); MCP uses `isError` while Messages API uses `is_error`.
- B. `0` hits must raise HTTP `500` in MCP, and both MCP and the Messages API require camelCase `isError`.
- C. Both MCP and the Messages API use snake_case `is_error`, and `0` hits should retry 5 times.
- D. `isError` is only valid in `CLAUDE.md` tool configs, not in `CallToolResult` JSON-RPC payloads.

**M33 (D8).** You define a `submit_claim` tool with `strict: true` in the Messages API. Which schema causes HTTP `400`?
- A. Setting `"additionalProperties": false` on every object with all properties listed in `"required"`.
- B. Using `"enum": ["medical", "auto", "home"]` on `claim_type` instead of free-text regex.
- C. Documenting the `CLM-####` format in `"description"` rather than using JSON Schema `pattern`.
- D. Omitting `"additionalProperties": false` or using unsupported `"minimum"`/`"minLength"` keywords.

**M34 (D8).** An enterprise builds a shared internal CRM connector used by Claude Desktop, web agents, and CI pipelines, requiring OAuth 2.1 per-user authorization. Which stack aligns with MCP `2026-07-28` (`mcp>=2.3.0`)?
- A. `FastMCP` with `streamablehttp_client` and shared static API keys across all three clients.
- B. `stdio` transport tunneled over public HTTP with `Origin` header validation disabled.
- C. `MCPServer` over Streamable HTTP (`streamable_http_client`) with OAuth 2.1 (`RFC 8707`/`9207`) and `Origin` checks.
- D. A shared `SKILL.md` file containing OAuth 2.1 client secrets for Claude Desktop and CI.

**M35 (D8).** An operations team wants Claude to follow a 12-step Kubernetes incident-triage playbook (pure instructions, no live API calls) across 20 repositories, while also exposing a live PagerDuty API integration. Which capability split is cleanest?
- A. Put both the 12-step playbook and PagerDuty API keys in each repo's `CLAUDE.md` file.
- B. Package the 12-step playbook as a **Skill** (`SKILL.md`), and expose PagerDuty via an **MCP Server**.
- C. Put the 12-step playbook in a `PreToolUse` hook and the PagerDuty integration in `.claude/rules/`.
- D. Hardcode both inside `tool_choice={"type": "any"}` with `thinking={"type": "adaptive"}`.

---

## Scoring Rubric & Answer Key

Use `score_mock_exam(answers, answer_key, domain_map)` in [cert_diagnostics.py](../cert_diagnostics.py) to compute your scaled score (`100–1,000`; `720` passing cut score). For `Select TWO` items (`M04`, `M10`, `M22`, `M31`), pass sorted comma-separated strings (e.g., `"A, C"`) in both `answers` and `answer_key`.

- **M01: A** — **Domain 1 · Agents and Workflows (Shifting to Managed Agents)**
  - ✅ **Why Correct:** Running an autonomous inspection loop with untrusted build scripts inside an Anthropic-hosted isolated container and zero infrastructure ops on the first-party Anthropic API is the exact use case for **Claude Managed Agents** (`managed-agents-2026-04-01`).
  - ❌ **Why Other Options Are Incorrect:**
    - **B:** Keeping a deterministic workflow with local `subprocess` execution fails to provide zero-ops Anthropic-hosted sandboxing or dynamic multi-turn inspection.
    - **C:** Claude Managed Agents is available on the **1P Anthropic API** and in **Public Preview on Amazon Bedrock (AgentCore)**, but unavailable on **Google Cloud Vertex AI (`AnthropicVertex()`)** and **Microsoft Foundry**.
    - **D:** Wrapping a single `messages.create()` call with `tool_choice={"type": "any"}` and `thinking={"type": "adaptive"}` returns HTTP `400` and provides no sandboxed container runtime.
  - 💡 **When to Pick Which (Exam Hint):** Pick Claude Managed Agents on the **1P API** (or **Bedrock AgentCore Public Preview**) when dynamic multi-turn execution and zero-ops sandboxing are required; pick a self-hosted harness if running on **Vertex AI**, **Foundry**, or air-gapped VPCs.

- **M02: C** — **Domain 1 · Agents and Workflows (`ThinkingBlock` Signature Preservation)**
  - ✅ **Why Correct:** Across multi-turn tool-use loops with thinking enabled, `ThinkingBlock` entries and their cryptographic `signature` must be preserved verbatim in the assistant turn, or the API rejects the request or degrades tool-use reasoning.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Prompt caching speeds up prefix reads of identical messages; it never reconstructs `ThinkingBlock` entries omitted by the caller.
    - **B:** Dropping `ThinkingBlock` entries breaks multi-turn thinking continuity rather than improving latency safely.
    - **D:** Dropping `ThinkingBlock` entries does not cause the server to emit `stop_reason == "pause_turn"`.
  - 💡 **When to Pick Which (Exam Hint):** Always append `response.content` (including `ThinkingBlock`s and their signatures) unmodified when continuing a multi-turn tool-use loop.

- **M03: B** — **Domain 1 · Agents and Workflows (Mixed `on_failure` Hook Modes)**
  - ✅ **Why Correct:** Because Hook A (Datadog logging) uses `on_failure="ignore"`, its outage is recorded non-fatally, while Hook B (change-ticket gate) uses `on_failure="block"`, failing closed and halting the production deploy deterministically.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Hook B (`on_failure="block"`) fails closed rather than letting the production deploy proceed.
    - **C:** Hook A (`on_failure="ignore"`) does not abort the hook chain, so evaluation proceeds to Hook B.
    - **D:** `claude-agent-sdk` enforces configured `on_failure` policies deterministically rather than retrying three times and falling back to interactive confirmation.
  - 💡 **When to Pick Which (Exam Hint):** Pair `on_failure="ignore"` on observability hooks with `on_failure="block"` on safety/compliance gates so telemetry outages never block safe work while security outages always fail closed.

- **M04: B, D** — **Domain 1 · Agents and Workflows (Subagent Summaries + Case Facts)**
  - ✅ **Why Correct:** Having subagents return concise, structured clause summaries reduces parent context growth and compaction frequency (B), while persisting critical **Case Facts** (parties, caps, deadlines) in an external/structured memory block (`memory_20250818` or injected header) keeps them intact outside lossy compaction prose (D).
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Returning 25-KB raw PDF text from each of 3 subagents floods the orchestrator's context immediately.
    - **C:** Trailing assistant prefill returns HTTP `400` on `4.6+` and `5.x` models and is not a persistent state store.
  - 💡 **When to Pick Which (Exam Hint):** Combine subagent distillation (fewer compactions) with Case Facts / `memory_20250818` (zero-loss retention across compactions) for long multi-agent negotiations.

- **M05: D** — **Domain 1 · Agents and Workflows (Forced `tool_choice` vs. Thinking)**
  - ✅ **Why Correct:** Forced `tool_choice` values (`"any"` or `"tool"`) are incompatible with extended/adaptive thinking (`400`); use `tool_choice="auto"` (guided by prompt/tool description) or disable thinking on that forced turn.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** `claude-sonnet-5-5` supports `tool_choice` regardless of `output_config.effort` when thinking is compatible.
    - **B:** `strict: true` controls schema validation and does not resolve the `tool_choice` + thinking conflict.
    - **C:** The `tool_choice` `"tool"`/`"any"` + thinking incompatibility applies across both `claude-sonnet-5-5` and `claude-opus-5-5`.
  - 💡 **When to Pick Which (Exam Hint):** Keep `tool_choice="auto"` whenever `thinking` is enabled; disable thinking only on single-step deterministic turns where `tool_choice="any"` or `"tool"` is mandatory.

- **M06: A** — **Domain 1 · Agents and Workflows (Repeat-Call Detection + Pivot Guidance)**
  - ✅ **Why Correct:** Adding repeat-call detection in the harness plus actionable `tool_result` guidance (telling Claude to pivot or stop on empty hits) prevents burning 24 turns on identical `search_kb` calls.
  - ❌ **Why Other Options Are Incorrect:**
    - **B:** Raising `max_turns` to `50` lets a stuck loop waste up to 50 turns, and `CLAUDE.md` is advisory rather than a harness-level loop detector.
    - **C:** Returning `isError: true` on `0`-hit searches signals a tool crash and encourages *more* retries rather than stopping cleanly.
    - **D:** Setting `output_config={"effort": "max"}` increases per-turn cost without adding harness-level repeat-call termination.
  - 💡 **When to Pick Which (Exam Hint):** Always pair `max_turns` with consecutive identical-call detection and clear empty-result guidance (`is_error=False`) so agents pivot or finish early.

- **M07: C** — **Domain 2 · Applications and Integration (Foundry Migration + SSE Streaming)**
  - ✅ **Why Correct:** Removing Files API and Agent Skills (which return HTTP `400` on Microsoft Foundry) and reading `stop_reason` from `message_delta` while driving the SSE loop until `message_stop` satisfies both Foundry parity and streaming mechanics.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Keeping `files-api` and `skills` betas triggers `400` on Foundry, and exiting on the first `content_block_stop` truncates multi-block streams.
    - **B:** `budget_tokens=4096` triggers `400` on `claude-opus-5-5`, and treating `content_block_stop` as stream completion truncates after `ThinkingBlock`.
    - **D:** `managed-agents-2026-04-01` is unavailable on Foundry, and `stop_reason` arrives on `message_delta`, not `message_start`.
  - 💡 **When to Pick Which (Exam Hint):** On Foundry migrations, strip Files API and Agent Skills first, and always use `message_delta` (`stop_reason`) + `message_stop` (terminal) for SSE streams.

- **M08: B** — **Domain 2 · Applications and Integration (Partial Batch Recovery by `custom_id`)**
  - ✅ **Why Correct:** Correlating the 20 non-succeeded (`errored` + `expired`) items by `custom_id`, resubmitting only those 20 in a new batch (since you are billed only for `succeeded` items), and merging by `custom_id` recovers cleanly without duplicate spend.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Resubmitting all 5,000 invoices re-bills the 4,980 already-succeeded items, and Batch API output order is never guaranteed.
    - **C:** Treating the 5 `expired` items as `{}` silently drops 5 invoices from the migration.
    - **D:** Message Batches API is asynchronous and does not support `stream=True`.
  - 💡 **When to Pick Which (Exam Hint):** Always key batch requests with a deterministic `custom_id` so failed or expired items can be isolated and resubmitted selectively.

- **M09: D** — **Domain 2 · Applications and Integration (Three-Way Error Triage)**
  - ✅ **Why Correct:** Fail fast on `#1` (`400` client bug) and `#3` (`429 enforced_spend_limit_reached` hard spend cap + billing alert), and retry only `#2` (`429 rate_limit_error`) honoring `retry-after` with jitter.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Retrying `#1` (`400`) and `#3` (`enforced_spend_limit_reached`) causes futile retry storms that never succeed.
    - **B:** Failing fast on `#2` (`429 rate_limit_error`) drops recoverable requests that would succeed after waiting `retry-after`.
    - **C:** Retrying `#1`/`#3` while failing fast on `#2` inverts the exact retryable vs. non-retryable semantics.
  - 💡 **When to Pick Which (Exam Hint):** Check HTTP status *and* error `type`: retry `429 rate_limit_error` / `529` / timeouts with jitter, but fail fast on `400` and `429 enforced_spend_limit_reached`.

- **M10: A, C** — **Domain 2 · Applications and Integration (`output_config.format` + `strict: true` `400`s)**
  - ✅ **Why Correct:** `output_config.format` cannot be combined with `citations={"enabled": True}` in the same request (`400` across APIs) (A), and `strict: true` tool schemas return `400` if they include unsupported JSON Schema keywords (`minimum`, `minLength`) or omit `"additionalProperties": false` (C).
  - ❌ **Why Other Options Are Incorrect:**
    - **B:** `AnthropicVertex` does not silently strip `citations` before validation.
    - **D:** `output_config.format` is supported on Microsoft Foundry (and `budget_tokens` is rejected on `4.7+`/`5.x`).
  - 💡 **When to Pick Which (Exam Hint):** When `400` errors appear with structured outputs or tools, check for `output_config.format` + `citations` conflicts and `strict: true` schema violations (`additionalProperties: false`, no `minimum`/`minLength`).

- **M11: A** — **Domain 2 · Applications and Integration (Cross-Environment Model Pinning)**
  - ✅ **Why Correct:** Both staging and production must pin explicit versioned model IDs in Git (such as `claude-sonnet-5-5`) and promote changes only after passing CI regression evals, preventing unannounced `"-latest"` shifts and staging/prod skew.
  - ❌ **Why Other Options Are Incorrect:**
    - **B:** Using `"-latest"` and `"nightly"` aliases maximizes unannounced behavioral drift across environments.
    - **C:** Disabling `output_config.format` validation hides breaking format regressions from monitoring.
    - **D:** Storing model IDs only in cloud environment variables bypasses Git version history and PR review.
  - 💡 **When to Pick Which (Exam Hint):** Never run `"latest"` aliases in production or diverge model IDs between staging and prod without a gated CI promotion pipeline.

- **M12: D** — **Domain 2 · Applications and Integration (Stream Failure Without `message_stop`)**
  - ✅ **Why Correct:** Because an `error` (`overloaded_error`) fired without `message_stop`, the client must treat the turn as failed/incomplete (`is_complete=False`) and discard partial output rather than committing it as final.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** `content_block_stop` only closed the first `ThinkingBlock`, not the overall message.
    - **B:** `ping` is a keep-alive heartbeat, not a stream-completion signal.
    - **C:** Truncation due to `max_tokens` arrives via `message_delta.delta.stop_reason`, not an `overloaded_error` drop without `message_stop`.
  - 💡 **When to Pick Which (Exam Hint):** Require `message_stop` with zero `error` events before marking a streamed response complete; retry `overloaded_error` drops with backoff and jitter.

- **M13: C** — **Domain 2 · Applications and Integration (`claude.ai` vs. Raw API Boundary)**
  - ✅ **Why Correct:** Surface boundaries differ: `claude.ai` injects its own system instructions, file handling, and UI conventions, whereas bare `client.messages.create()` calls only see what your code explicitly passes.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** `claude.ai` supports flagship/Sonnet models rather than routing all chats to `claude-haiku-4-5` with `effort="low"`.
    - **B:** `messages.create()` parses XML tags normally without requiring `citations={"enabled": True}`.
    - **D:** `stream=True` and `temperature=0.0` do not supply the missing surface system instructions or file formatting.
  - 💡 **When to Pick Which (Exam Hint):** Always port implicit surface behaviors (system prompt, formatting rules, `<document>` tags, citation instructions) explicitly when moving from `claude.ai` to the Messages API.

- **M14: B** — **Domain 3 · Claude Code (Enterprise Managed Policy + `dontAsk`)**
  - ✅ **Why Correct:** Claude cannot run `sudo apt update` because Enterprise Managed Policy outranks `.claude/settings.local.json`, explicit `deny` rules always override `allow` rules, and `dontAsk` auto-denies unapproved tools.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** `.claude/settings.local.json` overrides project/user settings, never Enterprise Managed Policy.
    - **C:** `--permission-mode dontAsk` auto-denies unapproved tools rather than bypassing `deny` rules.
    - **D:** `context: fork` isolates Skill context and never bypasses Enterprise Managed Policy `deny` rules.
  - 💡 **When to Pick Which (Exam Hint):** Remember: Enterprise Managed Policy `deny` > `.claude/settings.local.json` > `.claude/settings.json` > `~/.claude/settings.json`, and `dontAsk` never bypasses permissions.

- **M15: A** — **Domain 3 · Claude Code (`context: fork` + Exit Code `2` Hook)**
  - ✅ **Why Correct:** Setting `context: fork` in `/compliance-scan`'s Skill frontmatter isolates its 40 file reads in a subagent context, and a `PostToolUse` hook returning exit code `2` when `unittest` fails deterministically blocks completion and feeds errors back to Claude.
  - ❌ **Why Other Options Are Incorrect:**
    - **B:** `bypassPermissions` skips safety prompts and exit code `0` signals success even when tests fail.
    - **C:** `/clear` inside `CLAUDE.md` is not an automatic Skill isolation mechanism, and `on_failure="ignore"` fails open when tests fail.
    - **D:** `.mcp.json` configures MCP servers and `output_config.effort="low"` lowers thinking depth without isolating Skills or gating `unittest`.
  - 💡 **When to Pick Which (Exam Hint):** Pair `context: fork` (to keep heavy Skill reads out of main context) with a `PostToolUse` / `Stop` hook returning exit code `2` (to enforce tests/linters).

- **M16: D** — **Domain 3 · Claude Code (Hierarchical `CLAUDE.md` Merging)**
  - ✅ **Why Correct:** User (`~/.claude/CLAUDE.md`), repo-root (`./CLAUDE.md`), and relevant subdirectory (`./services/billing/CLAUDE.md`) instruction files merge hierarchically when editing `./services/billing/ledger.py`, with local subdirectory rules winning on conflicts.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** `~/.claude/CLAUDE.md` supplements `./CLAUDE.md` rather than overriding or replacing repo conventions.
    - **B:** `./services/billing/CLAUDE.md` merges with root and user `CLAUDE.md` files rather than shadowing them entirely.
    - **C:** Subdirectory `CLAUDE.md` files load automatically when files in that directory are accessed, without requiring `--worktree`.
  - 💡 **When to Pick Which (Exam Hint):** Place global personal rules in `~/.claude/CLAUDE.md`, repo-wide conventions in `./CLAUDE.md`, and package-specific overrides in subdirectory `CLAUDE.md` files.

- **M17: C** — **Domain 4 · Eval, Testing, and Debugging (Consistency + Judge Recalibration)**
  - ✅ **Why Correct:** Stabilizing prompts, tool contracts, and validation raises `pass^4` consistency (from `0.38`), and recalibrating the judge with length-neutral rubrics against a human-labeled golden set eliminates verbosity bias before shipping.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Shipping on `pass@4 = 0.92` ignores that `pass^4 = 0.38` fails consistency more than 60% of the time.
    - **B:** Upgrading to `claude-opus-5-5` with `effort="max"` without fixing tool contracts or rubrics leaves both `pass^4` instability and verbosity bias unresolved.
    - **D:** Disabling deterministic schema checks hides real schema/policy failures rather than improving production reliability.
  - 💡 **When to Pick Which (Exam Hint):** Never ship unattended workflows with low `pass^k`, and never trust uncalibrated LLM judges that exhibit length or position bias.

- **M18: B** — **Domain 4 · Eval, Testing, and Debugging (Stratified Claim-Type Spot Checks)**
  - ✅ **Why Correct:** Stratified **document-type spot checks** (per-claim-type slices) prevent rare dental claims (3% of the test set) from hiding behind a 94% aggregate score.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Lowering `output_config.effort` to `"low"` reduces reasoning depth and does not surface minority-slice failures.
    - **C:** Running `pass@10` on auto claims only further ignores dental claims.
    - **D:** Disabling `strict: true` weakens schema enforcement without addressing dataset stratification.
  - 💡 **When to Pick Which (Exam Hint):** Always enforce per-category accuracy thresholds and targeted failure sampling on imbalanced golden sets.

- **M19: A** — **Domain 4 · Eval, Testing, and Debugging (Failure-Mode Diagnosis: Truncation vs. Model Error)**
  - ✅ **Why Correct:** `stop_reason == "max_tokens"` proves the response was truncated at the integration layer's `256`-token ceiling before closing the JSON object; raise `max_tokens` and explicitly check `stop_reason` before `json.loads()`.
  - ❌ **Why Other Options Are Incorrect:**
    - **B:** Prompt instructions cannot force a response to fit inside an insufficient `max_tokens=256` ceiling.
    - **C:** Prompt-cache breakpoints affect input billing/latency, not output truncation at `256` tokens.
    - **D:** `temperature=0.0` with `thinking={"type": "adaptive"}` returns HTTP `400` and does not fix `max_tokens=256`.
  - 💡 **When to Pick Which (Exam Hint):** When `json.loads()` fails on truncated output, check `stop_reason == "max_tokens"` in the trace before blaming the model or rewriting prompts.

- **M20: D** — **Domain 5 · Model Selection and Optimization (Cumulative Cache Floor Math)**
  - ✅ **Why Correct:** `claude-opus-4-7` has a `2,048`-token minimum cache floor: `Tools` alone (`1,200` tokens) is below `2,048` so the first breakpoint cannot cache, whereas `Tools + System` combined (`2,200` tokens) meets `2,048` and activates the second breakpoint.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** `Tools` is the first section in canonical `Tools -> System -> Messages` cache order and caches normally once cumulative tokens reach the model's floor.
    - **B:** `512` tokens is the floor for `5.5` / `fable-5-2` models, not `claude-opus-4-7` (`2,048`).
    - **C:** `cache_control` works on `Tools`, `System`, and `Messages`, not only `Messages`.
  - 💡 **When to Pick Which (Exam Hint):** Cache floors are measured cumulatively from the start of the `Tools -> System -> Messages` prefix; if the first breakpoint is under the model's floor, either expand `Tools` or place the first breakpoint after `Tools + System`.

- **M21: C** — **Domain 5 · Model Selection and Optimization (Batch Bundling & Haiku 5x Cliff)**
  - ✅ **Why Correct:** Bundling 10 transcripts pushed each request to 140,000 input tokens—above `claude-haiku-5-5`'s **100K input-token 5x pricing cliff**; keeping each request well under `100K` tokens eliminates the 5x multiplier.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** The Message Batches API gives a 50% discount rather than charging a `5x` surcharge above `100K` tokens.
    - **B:** `claude-haiku-5-5` rejects `budget_tokens` (`400`) and does not require it on inputs over `100K`.
    - **D:** `cache_control` inside batched `Messages` does not add a `5x` multiplier; the `5x` spike comes from Haiku's `>100K` cliff.
  - 💡 **When to Pick Which (Exam Hint):** Never bundle batch requests above `100K` input tokens on `claude-haiku-5-5`; each request exceeding 100K triggers the 5x pricing cliff.

- **M22: A, D** — **Domain 5 · Model Selection and Optimization (Cache Prefix Invalidation Triggers)**
  - ✅ **Why Correct:** Changing `output_config={"effort": "medium"}` to `"high"` (A) or modifying a tool description inside `Tools` / toggling `citations={"enabled": True}` (D) alters the cached prefix key and triggers fresh cache writes.
  - ❌ **Why Other Options Are Incorrect:**
    - **B:** Appending a different final `user` message *after* the `System` breakpoint still hits the cached `Tools -> System` prefix.
    - **C:** Switching between `stream=True` and `stream=False` with identical prefix and parameters does not invalidate the cached prefix.
  - 💡 **When to Pick Which (Exam Hint):** Any change to `Tools`, `System`, `effort`, or `citations` before/at a breakpoint invalidates downstream cache hits; changes *after* the last breakpoint preserve upstream hits.

- **M23: B** — **Domain 5 · Model Selection and Optimization (`4.6` to `5.5` Thinking Upgrade)**
  - ✅ **Why Correct:** `claude-sonnet-5-5` (`4.7+` / `5.x`) rejects `budget_tokens` with HTTP `400`, so replace `budget_tokens` with `thinking={"type": "adaptive"}` and `output_config={"effort": ...}`.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Increasing `budget_tokens` to `4096` still sends the rejected `budget_tokens` field and fails with `400`.
    - **C:** Adding assistant prefill `"Thinking:"` triggers HTTP `400` on `claude-sonnet-5-5`.
    - **D:** Moving `budget_tokens` into `CLAUDE.md` has no effect on Messages API request parameters.
  - 💡 **When to Pick Which (Exam Hint):** When upgrading from `4.5`/`4.6` to `4.7+`/`5.x`, always replace `budget_tokens` with `thinking={"type": "adaptive"}` + `output_config={"effort": ...}` and remove trailing assistant prefill.

- **M24: C** — **Domain 6 · Prompt and Context Engineering (`compact-2026-01-12` vs. `context-management-2025-06-27`)**
  - ✅ **Why Correct:** `compact-2026-01-12` is incompatible with `context-management-2025-06-27` (`400`), so use `compact-2026-09-04` or `clear_tool_uses_20250919` / subagent isolation alone without combining those two betas.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** `budget_tokens=1024` does not resolve beta incompatibility and triggers `400` on `4.7+`/`5.x`.
    - **B:** Removing `system` instructions drops core agent rules without resolving the beta conflict.
    - **D:** Assistant prefill returns HTTP `400` on `4.6+` and `5.x` models.
  - 💡 **When to Pick Which (Exam Hint):** Never combine `compact-2026-01-12` with `context-management-2025-06-27`; use `clear_tool_uses_20250919` alone for tool pruning or `compact-2026-09-04` for explicit compaction.

- **M25: A** — **Domain 6 · Prompt and Context Engineering (Structured Output + Quote Verification)**
  - ✅ **Why Correct:** `output_config.format` conflicts with API `citations` (`400`), so model `source_id` and `verbatim_quote` fields directly inside `FindingList` and verify quotes deterministically in Python.
  - ❌ **Why Other Options Are Incorrect:**
    - **B:** Citations are supported across current Claude models, not restricted to `claude-haiku-4-5`.
    - **C:** `FindingList` enforces the JSON schema via `.parse()` / `output_config.format`, not API `citations`.
    - **D:** `citations` does not require trailing assistant prefill (which returns `400` on `4.6+`/`5.x`).
  - 💡 **When to Pick Which (Exam Hint):** Embed `source_id` + `verbatim_quote` in your Pydantic schema when single-call strict JSON is needed; use a two-step pipeline only if native API `citations` blocks are required.

- **M26: D** — **Domain 6 · Prompt and Context Engineering (Prompt Revision & Regression Locking)**
  - ✅ **Why Correct:** Placing the invariant rule in `system`, adding a concrete `"brief"` few-shot example showing the disclaimer preserved, and locking the case into the regression golden set closes the gap and prevents future regressions.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Putting invariant rules in `user` weakens instruction hierarchy and skipping the regression suite risks re-introducing the bug later.
    - **B:** Stripping `"brief"` breaks legitimate user intent for concise replies.
    - **C:** Downgrading to Haiku with `effort="low"` does not resolve conflicting `system` vs. `user` instructions.
  - 💡 **When to Pick Which (Exam Hint):** On `Prompt Revision` items, place invariant constraints in `system`, illustrate edge cases with targeted few-shot examples, and lock the fix into the regression golden set.

- **M27: B** — **Domain 6 · Prompt and Context Engineering (Scale & Freshness Dictate Retrieval)**
  - ✅ **Why Correct:** 150,000 regulatory filings exceed context-window limits and hourly churn busts caches, so ACL-filtered passage retrieval supplying only relevant, fresh `<document>` excerpts is required.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** `system` prompts handle numeric tables and `>10` `<document>` blocks normally; the constraint is 150K filings exceeding context and caching economics.
    - **C:** Retrieval calls Claude with smaller chunks; it does not bypass `429` API rate limits.
    - **D:** `cache_control` in `System` works across modern Claude models, not only `claude-haiku-4-5`.
  - 💡 **When to Pick Which (Exam Hint):** Choose cached full-context `<document>` grounding for small, stable corpora (<~20K tokens); choose ACL-filtered retrieval for large or frequently updated corpora.

- **M28: C** — **Domain 6 · Prompt and Context Engineering (When `/clear` Beats `/compact`)**
  - ✅ **Why Correct:** Starting a fresh session (`/clear`) is strictly preferable when pivoting to an unrelated task/repo or when the current context is poisoned by wrong assumptions and failed debugging loops.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Clearing every 2 turns destroys useful working memory during a coherent task.
    - **B:** `cache_read_input_tokens == 0` simply means the first turn or a cache miss occurred, not that context is poisoned.
    - **D:** `/compact` summarizes prior reasoning, which can preserve poisoned assumptions rather than erasing them.
  - 💡 **When to Pick Which (Exam Hint):** Use `/clear` on task switches or poisoned reasoning; use `/compact` when continuing a healthy, long-running task.

- **M29: A** — **Domain 7 · Security and Safety (Workspace Keys in Mobile Binaries)**
  - ✅ **Why Correct:** Any key embedded in a mobile binary (even workspace-scoped) can be extracted and abused up to the workspace spend limit; keys must live exclusively on an authenticated server-side proxy.
  - ❌ **Why Other Options Are Incorrect:**
    - **B:** Workspace-scoped keys work technically from mobile clients, which is why server-side proxying must be enforced architecturally.
    - **C:** Mobile APKs cannot escalate workspace-scoped keys into `sk-ant-admin-...` organization keys.
    - **D:** Workspace-scoped keys do not trigger `claude-haiku-5-5`'s `5x` pricing cliff.
  - 💡 **When to Pick Which (Exam Hint):** Workspace scoping limits blast radius *between backend services*, never making client-side embedding safe—always proxy mobile/web traffic through a backend.

- **M30: D** — **Domain 7 · Security and Safety (Avoiding Shared Admin Keys)**
  - ✅ **Why Correct:** Organization admin keys (`sk-ant-admin-...`) grant org-wide control; each of the 12 backend services needs its own workspace-scoped key for least privilege, blast-radius isolation, and independent rotation/monitoring.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Admin keys do not disable `strict: true` tool schema validation.
    - **B:** Admin keys do not bypass `PreToolUse` hooks or `on_failure="block"` gates.
    - **C:** Cache floors depend on the model, not on whether an admin key is used.
  - 💡 **When to Pick Which (Exam Hint):** Issue one workspace-scoped key per microservice and environment; reserve `sk-ant-admin-...` strictly for automated admin/billing tooling.

- **M31: B, C** — **Domain 7 · Security and Safety (Slack Injection Isolation & Hook Gating)**
  - ✅ **Why Correct:** Parsing external Slack messages inside a tool-less reader subagent with untrusted-data XML tagging prevents injected text from calling tools (B), while enforcing a deterministic `PreToolUse` hook + human-approval gate on `rotate_prod_secret` (or removing it if unneeded) blocks unauthorized execution in code (C).
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Putting bold instructions at the end of the `user` message is advisory text easily bypassed by prompt injection.
    - **D:** Raising `output_config.effort` to `"max"` does not establish a deterministic security boundary.
  - 💡 **When to Pick Which (Exam Hint):** Never give an agent reading untrusted external messages unguarded access to privileged tools; isolate the reader and gate sensitive tools with `PreToolUse` + HITL.

- **M32: A** — **Domain 8 · Tools and MCP (0-Hit Semantics + `isError` vs. `is_error`)**
  - ✅ **Why Correct:** Zero search hits is a normal empty result (`isError: false`), and MCP uses camelCase `isError` in protocol responses whereas the Messages API `tool_result` block uses snake_case `is_error`.
  - ❌ **Why Other Options Are Incorrect:**
    - **B:** Raising HTTP `500` on `0` hits breaks valid empty lookups, and the Messages API uses `is_error` rather than `isError`.
    - **C:** MCP uses `isError` (not `is_error`), and retrying `0`-hit searches 5 times wastes turns.
    - **D:** `isError` is an MCP `CallToolResult` field, not a `CLAUDE.md` tool config.
  - 💡 **When to Pick Which (Exam Hint):** Return `isError: false` for valid empty search results, and translate MCP's camelCase `isError` to the Messages API's snake_case `is_error` at the client boundary.

- **M33: D** — **Domain 8 · Tools and MCP (`strict: true` `400` Triggers)**
  - ✅ **Why Correct:** Omitting `"additionalProperties": false` or using unsupported JSON Schema keywords like `"minimum"` and `"minLength"` causes HTTP `400` when `strict: true` is enabled.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** `"additionalProperties": false` with all properties listed in `"required"` is required and valid under `strict: true`.
    - **B:** Using `"enum": ["medical", "auto", "home"]` is supported and encouraged under `strict: true`.
    - **C:** Documenting `CLM-####` in `"description"` is valid and avoids unsupported regex/length constraints.
  - 💡 **When to Pick Which (Exam Hint):** Under `strict: true`, always set `"additionalProperties": false`, list all properties in `"required"`, and move `minimum`/`minLength` guidance into `description` or `enum`.

- **M34: C** — **Domain 8 · Tools and MCP (Enterprise MCP `2026-07-28` Stack)**
  - ✅ **Why Correct:** A shared enterprise CRM connector requiring OAuth 2.1 per-user authorization across Desktop, web agents, and CI aligns with `MCPServer` over Streamable HTTP (`streamable_http_client`) with OAuth 2.1 (`RFC 8707`/`9207`) and `Origin` checks.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** `FastMCP` and `streamablehttp_client` are legacy `mcp 1.x` names, and shared static API keys violate per-user OAuth 2.1.
    - **B:** `stdio` is for local subprocesses, and serving HTTP without `Origin` validation exposes the server to cross-origin attacks.
    - **D:** Putting OAuth client secrets inside a `SKILL.md` file leaks credentials and cannot host a live CRM connector.
  - 💡 **When to Pick Which (Exam Hint):** Use `MCPServer` + `streamable_http_client` + OAuth 2.1 + `Origin` validation for remote multi-client servers; use `stdio` only for local single-user tools.

- **M35: B** — **Domain 8 · Tools and MCP (Skill + MCP Capability Split)**
  - ✅ **Why Correct:** Packaging the 12-step procedural Kubernetes playbook (pure instructions, no live API calls) as a **Skill** (`SKILL.md`) and exposing the live, stateful PagerDuty integration via an **MCP Server** cleanly separates static guidance from live external I/O.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Putting PagerDuty API keys in `CLAUDE.md` leaks credentials into Git and cannot execute live authenticated API calls.
    - **C:** `PreToolUse` hooks are deterministic execution gates, not 12-step playbooks, and `.claude/rules/` cannot host live PagerDuty APIs.
    - **D:** `tool_choice={"type": "any"}` with `thinking={"type": "adaptive"}` returns HTTP `400` and is not a capability packaging mechanism.
  - 💡 **When to Pick Which (Exam Hint):** Use a **Skill** (`SKILL.md`) for stateless procedural playbooks; use an **MCP Server** for live stateful external APIs; use a **Plugin** when bundling Skills, commands, hooks, and MCP configs together.
