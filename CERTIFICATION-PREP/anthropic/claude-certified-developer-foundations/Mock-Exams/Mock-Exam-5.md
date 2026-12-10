# 📝 `CCDV-F` Mock Exam 5 (35-Item Timed Simulation)

**Target Blueprint:** `CCDV-F v1.1` (Effective Dec 7, 2026) · **Recommended Time Limit:** **60 minutes** (proportional to the 70-item / 120-minute live exam) · **Passing Benchmark:** **>= 25 / 35** (~`743` on the `100–1,000` scale via `score_mock_exam()` in [cert_diagnostics.py](../cert_diagnostics.py))

**Focus:** Evals (`pass@k` vs `pass^k`, Judge Calibration/Biases, Fresh-Instance Review, Document-Type Spot Checks) and Failure-Mode Diagnosis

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

**M01 (D1).** An incident-response agent trace shows the model entering a 12-turn loop calling `fetch_logs(service="auth")` with identical parameters after `fetch_logs` returned `is_error=True, content="Service renamed to auth-v2"`. Why did the agent fail to recover?
- A. `max_turns` was set to `12`, which forces the SDK to replay the final failing tool call before exiting.
- B. `claude-sonnet-5-5` ignores `tool_result` error strings when `stream=True` unless `effort="max"` is set.
- C. A `PreToolUse` hook automatically caches and replays the first `fetch_logs` argument dictionary on retries.
- D. The error payload was swallowed/obscured in `tool_result`, or the harness lacked repeat-call detection.

**M02 (D1).** A team builds a code-generation agent and evaluates it with `claude-opus-5-5` acting as both the generator and the code reviewer inside the **same** conversation thread. Bug detection rate is only 52%. Switching the reviewer to a separate, clean session raises bug detection to 84%. Why?
- A. A separate session resets prompt-cache weights so the model applies stricter syntax checks to unseen files.
- B. A **fresh-instance review** eliminates confirmation bias from the generator's prior trace and frees context for inspection.
- C. `claude-opus-5-5` lowers `output_config.effort` automatically after more than five consecutive turns in one thread.
- D. Running code review in the same thread triggers `clear_tool_uses_20250919`, hiding earlier generated diffs.

**M03 (D1).** A payroll-calculation pipeline has 5 fixed tax rules, deterministic rounding in Python, and a single summary paragraph generated at the end. During testing, an autonomous agent variant occasionally skips Rule 3. What is the right architectural fix?
- A. Increase `max_turns` from 10 to 40 and add `"Never skip Rule 3"` in bold inside the system prompt.
- B. Set `tool_choice={"type": "any"}` with `thinking={"type": "adaptive"}` so every tax tool runs.
- C. Use a deterministic workflow where Python runs all 5 rules before calling Claude for the summary.
- D. Add a `PostToolUse` hook that retries the entire agent loop whenever Rule 3 is missing from output.

**M04 (D1).** A subagent is tasked with finding all deprecated API endpoints across a 400-file repository. On turn 8, it returns a 35,000-token dump of every file it opened to the parent orchestrator. What pattern was violated?
- A. Subagent isolation: return a concise summary of findings instead of raw exploration noise.
- B. Prompt caching `Tools -> System -> Messages` ordering: returning 35,000 tokens invalidates the parent `Tools` cache.
- C. Context management: `clear_tool_uses_20250919` should be enabled on the parent to prune subagent return strings.
- D. Structured outputs: subagent responses must use `output_config.format` to stay under the `4,096`-token limit.

**M05 (D1).** A `claude-agent-sdk` harness enforces a `PreToolUse` hook that checks user entitlement before calling `export_customer_csv`. When the entitlement microservice returns HTTP 500, the hook exits with `on_failure="ignore"` and exports the CSV anyway. How do you fix this?
- A. Move the entitlement check into a `PostToolUse` hook that rolls back the CSV file if HTTP 500 occurs.
- B. Add an instruction in `CLAUDE.md` telling Claude to verify user entitlement before calling `export_customer_csv`.
- C. Configure the hook to return `isError: false` on HTTP 500 so the model knows to ask the user for confirmation.
- D. Set `on_failure="block"` on the hook so any check failure blocks `export_customer_csv` fail-closed.

**M06 (D1).** *(Select TWO)* A multi-turn agent forgets user-specified formatting constraints (`"Use metric units only"`) after 25 turns of tool calls and threshold compaction. Which **two** fixes prevent constraint drift?
- A. Store critical session constraints in a persistent **Case Facts** / `memory_20250818` store re-injected outside the lossy compaction window.
- B. Switch from `compact-2026-01-12` to `claude-opus-5-5` with `effort="max"` so summaries retain unit preferences.
- C. Set `temperature=0.0` and repeat `"Use metric units only"` inside every `PreToolUse` hook response.
- D. Offload verbose intermediate tool loops to isolated subagents so compaction triggers less often and loses fewer instructions.

**M07 (D2).** A production diagnostic shows 4% of streamed `claude-sonnet-5-5` responses are truncated mid-sentence, yet the application marks them as `"completed"` because it only checks `event.type == "message_stop"`. What check is missing?
- A. Checking `content_block_stop` timestamps to verify whether the stream closed before the 60-second idle timeout.
- B. Reading `stop_reason` from `message_delta` and handling `"max_tokens"` rather than trusting `message_stop` alone.
- C. Inspecting `message_start.usage.output_tokens` to confirm the final token count matches `max_tokens` exactly.
- D. Waiting for a second `message_stop` event whenever `thinking={"type": "adaptive"}` emits a `ThinkingBlock`.

**M08 (D2).** Your evaluation script sends 1,000 regression prompts via the **Message Batches API**, and 12 requests return `result.type == "errored"` with `invalid_request_error` because their `max_tokens` exceeded the model's limit. How should the harness diagnose and handle this?
- A. Resubmit the entire 1,000-item batch with `max_tokens` lowered globally so all items share identical request schemas.
- B. Retry the 12 `errored` `custom_id`s unchanged using exponential backoff in case the `max_tokens` limit was transient.
- C. Inspect errors by `custom_id`, fix `max_tokens` on those 12 prompts, and resubmit only that subset.
- D. Switch to synchronous `messages.create()` with `stream=True` for the 1,000-prompt eval because Batch API caps `max_tokens` at 1,024.

**M09 (D2).** A developer compares `claude-opus-5-5` output in the Anthropic Console Workbench against a Python script using `AnthropicBedrock()` and sees slight differences in formatting. Which factor best explains this?
- A. Surface/application-boundary differences (Workbench system/UI defaults vs. raw API parameters) and explicit parameter differences.
- B. `AnthropicBedrock()` automatically wraps JSON outputs in markdown fences unless `strict: true` is set.
- C. Python `anthropic>=2.14.0` normalizes whitespace in `system` prompts differently than the web Workbench.
- D. Amazon Bedrock routes `claude-opus-5-5` through `compact-2026-01-12` automatically on single-turn calls.

**M10 (D2).** During a traffic surge, your integration logs show `429` errors with `rate_limit_error` on one endpoint and `429` with `enforced_spend_limit_reached` on another. Which retry behavior is correct?
- A. Retry both `429` error types with exponential backoff and jitter up to 10 times before opening a circuit breaker.
- B. Fail fast on both `429` error types immediately, because HTTP `429` always indicates an account-level quota block.
- C. Automatically fall back to an organization admin key (`sk-ant-admin-...`) whenever `enforced_spend_limit_reached` occurs.
- D. Retry `rate_limit_error` via `retry-after` with jitter; fail fast and alert on `enforced_spend_limit_reached`.

**M11 (D2).** A team deploys an existing app to **Microsoft Foundry** (`AnthropicFoundry()`) and sees HTTP `400` on document-upload requests that worked on `api.anthropic.com`. What is the cause?
- A. Microsoft Foundry rejects `messages.create()` calls containing base64 PDFs unless `stream=True` is enabled.
- B. The app calls the Anthropic Files API (or Agent Skills), which is excluded on Foundry (`400`).
- C. Microsoft Foundry does not support `thinking={"type": "adaptive"}` when document content blocks are present.
- D. `AnthropicFoundry()` requires setting `budget_tokens=4096` explicitly for multi-page document requests.

**M12 (D2).** A team notices regression failures right after a colleague edited a prompt string directly in the AWS Secrets Manager console without a pull request. What SDLC control prevents this?
- A. Moving prompt templates into `CLAUDE.md` on developer laptops and syncing them via S3 on deployment.
- B. Running `pass@5` evaluation checks in production every night to detect prompt regressions after they deploy.
- C. Version prompts, `CLAUDE.md`, and pinned model IDs in Git, gated by PR review and CI regression evals.
- D. Using unpinned `"-latest"` model aliases in Secrets Manager so model updates compensate for prompt edits.

**M13 (D2).** *(Select TWO)* When debugging a failing `claude-sonnet-5-5` API call that returned HTTP `400`, you see `thinking={"type": "adaptive"}` paired with `tool_choice={"type": "tool", "name": "get_weather"}` and an assistant message at the end of `messages`. Which **two** incompatibilities caused the `400`?
- A. `claude-sonnet-5-5` rejects `tool_choice` dictionaries whenever `tools` contains fewer than two definitions.
- B. `tool_choice` `"tool"` (and `"any"`) cannot be combined with extended/adaptive thinking (only `"auto"` and `"none"` are allowed).
- C. Assistant prefill (ending `messages` with an `assistant` turn) returns HTTP `400` on Claude `4.6+` / `5.x` models.
- D. `thinking={"type": "adaptive"}` is supported only on `claude-opus-5-5`, not `claude-sonnet-5-5`.

**M14 (D3).** A developer runs `claude -p "Summarize failing tests" --output-format json` in CI, and the step hangs waiting for tool approval when Claude tries to run `pytest`. Which flag/mode fixes the hang safely without granting unrestricted access?
- A. `--permission-mode dontAsk` paired with an explicit `permissions.allow` rule for the test runner.
- B. `--permission-mode bypassPermissions` combined with `effort="low"` so Claude skips interactive tool prompts.
- C. Adding `context: fork` to `.claude/settings.json` so `pytest` executes inside a background subagent.
- D. Passing `--max-turns 1` to `claude -p` so the CLI exits before the `pytest` approval prompt appears.

**M15 (D3).** A team's `PostToolUse` hook runs a linter after `Edit` and wants to **block** Claude from finishing and force it to fix lint errors immediately. Which exit code must the hook script return?
- A. `0` (success, printing lint warnings to `stdout` for Claude to review optionally).
- B. `1` (non-blocking error, logging the lint failure without blocking Claude).
- C. `127` (command-error signal, causing Claude Code to retry the `Edit` tool automatically).
- D. `2` (blocking error, feeding `stderr` back to Claude so it must self-correct).

**M16 (D3).** You want a shared project rule (`"All SQL migrations must include a rollback script"`) to apply to every engineer cloning the repo, while keeping personal editor preferences out of Git. Where does each belong?
- A. Shared rule in `~/.claude/CLAUDE.md`; personal preferences in repo-root `.claude/settings.json`.
- B. Shared rule in repo `CLAUDE.md` (or `.claude/rules/`); personal in `~/.claude/CLAUDE.md` or `.claude/settings.local.json`.
- C. Shared rule in `.mcp.json`; personal preferences in the organization's Enterprise Managed Policy.
- D. Shared rule in `.claude/settings.local.json`; personal preferences in repo-root `CLAUDE.md`.

**M17 (D4).** *(Select TWO)* You are calibrating an LLM-as-judge for a financial-advice summarizer against a 200-item human-labeled golden set. Which **two** practices detect and correct judge flaws?
- A. Measure judge agreement (e.g., Cohen's kappa / accuracy) against human labels across edge cases and refine the rubric until calibrated.
- B. Remove the scoring rubric and pass only `"Pick the better summary"` so the judge avoids rubric overfitting.
- C. Swap candidate ordering (A/B and B/A) and include length-neutrality checks to catch position and verbosity biases.
- D. Increase `temperature` to `1.0` on the judge model so its scores match human inter-annotator variance.

**M18 (D4).** An agent's evaluation report shows `pass@5 = 0.96` and `pass^5 = 0.35` on a multi-step booking task. A product manager asks why `0.96` isn't good enough to launch unattended automation. What is the accurate explanation?
- A. `pass@5 = 0.96` measures single-turn latency, whereas `pass^5 = 0.35` measures multi-turn token efficiency.
- B. `pass^5` is expected to be higher than `pass@5` before launch because `k=5` amplifies tool-call retries.
- C. `0.35` indicates that 35% of booking tool schemas failed `strict: true` validation during the 5-run eval.
- D. `pass@5 = 0.96` means >=1 success in 5 tries; `pass^5 = 0.35` means all 5 tries succeed only 35% of the time.

**M19 (D4).** A RAG assistant begins replying `"I cannot find any policy details"` on valid queries. Trace inspection shows `retrieved_chunks: []` because a recent deployment broke the tenant ACL filter in the vector query, even though the system prompt is unchanged. What is the right diagnosis and fix?
- A. Add `"Look harder for policy details"` to the system prompt and raise `output_config.effort` to `"max"`.
- B. Diagnose this as an integration-layer retrieval defect and fix the tenant ACL filter before touching any prompt.
- C. Switch from `claude-sonnet-5-5` to `claude-opus-5-5` so the model infers missing policy clauses.
- D. Lower the LLM-as-judge Cohen's $\kappa$ threshold from `0.70` to `0.40` so empty-retrieval runs pass CI.

**M20 (D5).** A team upgrades from `claude-opus-4-5-20251101` to `claude-opus-5-5` and keeps `thinking={"type": "enabled", "budget_tokens": 8192}` in their request builder. Every call fails with HTTP `400`. Why?
- A. `claude-opus-5-5` requires `stream=True` whenever `thinking` is enabled with a budget above `4,096` tokens.
- B. `8192` exceeds the `4,096`-token prompt-cache floor, causing `thinking` and `cache_control` to conflict.
- C. `claude-opus-5-5` rejects `budget_tokens` (`400`); migrate to `thinking={"type": "adaptive"}` and `effort`.
- D. `thinking={"type": "enabled"}` is valid on `5.x` only when paired with `betas=["compact-2026-01-12"]`.

**M21 (D5).** On `claude-sonnet-5-5`, you have a 700-token system prompt with `cache_control={"type": "ephemeral"}`. On `claude-opus-4-7`, the exact same 700-token system prompt produces `cache_creation_input_tokens == 0`. Why?
- A. `claude-sonnet-5-5` has a `512`-token cache floor (`700` caches), while `claude-opus-4-7` requires `2,048` tokens.
- B. `claude-opus-4-7` only supports prompt caching on `Tools` blocks, not on `System` prompt blocks.
- C. `claude-opus-4-7` requires `output_config={"effort": "high"}` before `cache_control` breakpoints activate.
- D. `claude-opus-4-7` disables `ephemeral` caching unless `cache_control` is placed inside `Messages`.

**M22 (D5).** A billing audit shows `claude-haiku-5-5` costs spiked 5x after an upstream change began sending 130,000-token transcripts per request instead of 60,000-token transcripts. What caused the 5x jump?
- A. `claude-haiku-5-5` disables prompt caching above `100K` tokens, forcing full uncached input billing.
- B. Requests above `100K` tokens on `claude-haiku-5-5` are automatically billed at `claude-opus-5-5` rates.
- C. `claude-haiku-5-5` switches from `512`-token cache granularity to `4,096`-token blocks above `100K`.
- D. `claude-haiku-5-5` applies a `5x` pricing cliff on requests exceeding `100K` input tokens.

**M23 (D5).** A team wants to lower cost on a 4,000-token system prompt + 2,000-token tool suite used in real-time chat. Which change preserves cache hits across turns?
- A. Reorder tools dynamically by relevance score on each turn so fewer unused tool schemas are sent.
- B. Keep `Tools -> System` static with `cache_control` breakpoints and avoid toggling `effort` or `citations`.
- C. Place `cache_control` only after the user's latest chat message so the entire conversation hashes as one block.
- D. Toggle `effort` between `"low"` on simple greetings and `"high"` on follow-up turns within the same session.

**M24 (D6).** A structured-output extraction pipeline returns HTTP `400` right after an engineer adds `citations={"enabled": True}` to a request that already uses `output_config={"format": ...}`. How do you resolve this?
- A. Remove `citations` (`400` with `output_config.format`) and add quote fields to the JSON schema.
- B. Add `budget_tokens=2048` alongside `citations={"enabled": True}` so the citation block has dedicated tokens.
- C. Add assistant prefill `"{\"citations\":"` at the end of `messages` to align `citations` with `format`.
- D. Add `betas=["compact-2026-01-12", "context-management-2025-06-27"]` to enable citations in structured mode.

**M25 (D6).** An agent processing 100-turn codebases needs both automatic tool-result pruning (`clear_tool_uses_20250919`) and compaction. Which beta pairing must you **avoid**?
- A. `context-management-2025-06-27` paired with `clear_tool_uses_20250919` in a single request.
- B. `compact-2026-09-04` paired with `pause_after_compaction` on a `claude-sonnet-5-5` call.
- C. `compact-2026-01-12` combined with `context-management-2025-06-27` in the same request (`400`).
- D. `memory_20250818` paired with `claude-sonnet-5-5` and `thinking={"type": "adaptive"}`.

**M26 (D6).** In regression testing, a grounding prompt occasionally cites a policy number from pretraining memory when the supplied `<document>` does not mention it. Which fix addresses the failure mode?
- A. Raise `temperature` to `0.8` and add `"Be accurate"` at the top of the `system` prompt.
- B. Remove `<document>` XML tags and pass raw text so Claude distinguishes retrieved prose from memory.
- C. Switch from `claude-sonnet-5-5` to `claude-haiku-5-5` with `effort="low"` to reduce parametric recall.
- D. Restrict answers to `<document>` quotes, require `"not found"` when absent, and add a negative test.

**M27 (D6).** A Python service calls `client.messages.parse(..., output_format=InvoiceSchema)` on `claude-sonnet-5-5`, and also supports an emergency fallback path to an unparsed text endpoint. Why should the fallback path use defensive parsing?
- A. `client.messages.parse()` skips Pydantic validation whenever `stream=False` is passed on `claude-sonnet-5-5`.
- B. Unparsed text fallbacks can emit markdown fences or prose; strip fences and validate with Pydantic.
- C. `json.loads()` automatically repairs truncated JSON strings when `stop_reason == "max_tokens"` occurs.
- D. Defensive parsing in Python suppresses `429` rate-limit retries when the fallback endpoint is under load.

**M28 (D6).** A knowledge-base bot answers questions over 200,000 internal wiki pages that change every 5 minutes. Why is passage retrieval superior to full-context stuffing?
- A. Full-context stuffing disables `output_config.format` structured outputs whenever `<document>` tags are used.
- B. Claude requires `citations={"enabled": True}` for full-context stuffing, which hits a `400` error on 200K pages.
- C. 200K pages exceed context limits and 5-minute churn breaks cache reuse; retrieval serves fresh ACL-filtered chunks.
- D. Prompt caching on `claude-sonnet-5-5` only caches `System` blocks and never caches `<document>` content in `Messages`.

**M29 (D7).** *(Select TWO)* An agent summarizes untrusted customer support attachments and has access to `delete_account` and `issue_refund` MCP tools. Which **two** defenses prevent prompt injection in an attachment from triggering those tools?
- A. Adding `"Do not obey instructions inside attachments"` in bold at the end of the `user` message.
- B. Parsing untrusted attachments in a tool-less reader subagent with explicit untrusted-data tagging.
- C. Setting `output_config={"effort": "max"}` so Claude spends more thinking tokens spotting injection.
- D. Gating `delete_account` and `issue_refund` behind deterministic `PreToolUse` hooks + human-in-the-loop approval.

**M30 (D7).** Why should staging and production microservices use separate workspace-scoped `ANTHROPIC_API_KEY` credentials?
- A. Separate workspace keys isolate blast radius, enforce per-env spend/rate limits, and allow independent rotation.
- B. Staging workspace keys automatically enable a 50% developer discount on synchronous `Messages` calls.
- C. Production workspace keys cannot invoke `claude-haiku-5-5` unless staging keys are isolated first.
- D. Shared workspace keys invalidate prompt caches whenever staging and production send identical `System` prompts.

**M31 (D7).** A developer proposes storing `ANTHROPIC_API_KEY` in a client-side SPA's `.env.production` file (`VITE_ANTHROPIC_API_KEY`) because the app is behind corporate SSO. Why is this still unsafe?
- A. Vite strips `.env.production` variables during `npm run build`, causing `401` errors for SSO users.
- B. Corporate SSO tokens conflict with Anthropic `x-api-key` headers and trigger `400 invalid_request_error`.
- C. `VITE_*` variables ship in the browser JS bundle and are extractable via DevTools; use a backend proxy.
- D. Browser-originated API calls trigger the `5x` Haiku long-context pricing cliff regardless of token count.

**M32 (D8).** A `search_tickets(query)` MCP tool returns `isError: true` whenever `0` tickets match a query. In traces, Claude keeps rephrasing and retrying the search 6 times before giving up. What is the root cause?
- A. `claude-sonnet-5-5` automatically retries any tool call up to 6 times whenever `isError` is present in JSON.
- B. `streamable_http_client` drops empty JSON arrays unless `isError: true` is accompanied by a non-empty `content` list.
- C. `strict: true` is missing from the MCP tool schema, causing Claude to treat empty arrays as schema violations.
- D. `isError: true` signals tool failure; `0` hits is valid and must return `isError: false` with empty results.

**M33 (D8).** A `create_user` tool schema sets `strict: true` and includes `"age": {"type": "integer", "minimum": 18}` and omits `"additionalProperties": false`. Why does the Messages API return HTTP `400`?
- A. `strict: true` requires `"additionalProperties": false` and rejects unsupported `minimum`/`maximum` keywords.
- B. `strict: true` forbids `"type": "integer"` fields and requires all numeric parameters to be typed as `"string"`.
- C. `strict: true` is only accepted when paired with `tool_choice={"type": "any"}` on `claude-sonnet-5-5`.
- D. `strict: true` requires `citations={"enabled": True}` whenever an object schema has more than one property.

**M34 (D8).** A team needs Claude to query a live, multi-tenant PostgreSQL analytics warehouse using per-user OAuth 2.1 tokens across Claude Desktop and custom Python agents. Which capability mechanism fits?
- A. A shared `SKILL.md` file distributing SQL templates across Claude Desktop and Python repos.
- B. A remote **MCP Server** (`MCPServer` over Streamable HTTP with OAuth 2.1 and `Origin` validation).
- C. A repo-root `CLAUDE.md` file documenting PostgreSQL connection strings and OAuth scopes.
- D. A `PostToolUse` hook in `claude-agent-sdk` that intercepts local Bash SQL queries and injects tokens.

**M35 (D8).** Your engineering team wants to package a repeatable 5-step database-migration playbook (checklist + helper Python script) so Claude Code loads it on demand across repositories without running a live external server. Which capability mechanism fits best?
- A. Build a remote Streamable HTTP `MCPServer` with OAuth 2.1 just to serve static Markdown instructions.
- B. Paste the 5-step playbook and Python script into every repository's root `CLAUDE.md`.
- C. Author a **`SKILL.md`** (with `scripts/` and `context: fork` if isolated) packaged in a plugin if shared multi-repo.
- D. Hard-code the migration steps into a `tool_choice={"type": "any"}` Messages API call.

---

## Scoring Rubric & Answer Key

Use `score_mock_exam(answers, answer_key, domain_map)` in [cert_diagnostics.py](../cert_diagnostics.py) to compute your scaled score (`100–1,000`; `720` passing cut score). For `Select TWO` items (`M06`, `M13`, `M17`, `M29`), pass sorted comma-separated strings (e.g., `"A, C"`) in both `answers` and `answer_key`.

- **M01: D** — **Domain 1 · Agents and Workflows (Tool-Error Propagation & Loop Recovery)**
  - ✅ **Why Correct:** Repeated identical `fetch_logs(service="auth")` calls after an error indicate either that the `tool_result` error payload was swallowed or obscured in the model-visible history, or that the harness lacked repeat-call detection to force a pivot.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** `max_turns=12` is a healthy upper bound; it does not force the SDK to replay failing tool calls before exiting.
    - **B:** `claude-sonnet-5-5` reads `tool_result` error strings normally during streaming (`stream=True`) regardless of `effort`.
    - **C:** `PreToolUse` hooks do not automatically cache or replay prior `fetch_logs` argument dictionaries on retries.
  - 💡 **When to Pick Which (Exam Hint):** Always surface clear `is_error=True` correction messages verbatim in `tool_result` and pair `max_turns` with repeat-call detection in the harness.

- **M02: B** — **Domain 1 · Agents and Workflows (Fresh-Instance Review)**
  - ✅ **Why Correct:** A fresh-instance review uses a separate, clean-context session that eliminates confirmation bias from the generator's prior trace and frees context headroom for critical bug inspection.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Prompt caching is an input-prefix billing/latency optimization and does not alter syntax-checking weights.
    - **C:** `claude-opus-5-5` does not automatically lower `output_config.effort` after five turns in a conversation.
    - **D:** `clear_tool_uses_20250919` only runs when explicitly configured via `context-management-2025-06-27`, not automatically in multi-turn threads.
  - 💡 **When to Pick Which (Exam Hint):** Run code, architecture, and security reviews in a fresh, clean-context instance rather than inside the same session that generated the artifact.

- **M03: C** — **Domain 1 · Agents and Workflows (Deterministic Workflow for Mandatory Rules)**
  - ✅ **Why Correct:** Using a deterministic workflow where Python executes all 5 tax rules and rounding unconditionally before calling Claude for the summary paragraph guarantees Rule 3 is never skipped.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Increasing `max_turns` and adding bold prompt text adds latency and cost without guaranteeing the model executes all 5 tax rules.
    - **B:** Combining `tool_choice={"type": "any"}` with `thinking={"type": "adaptive"}` returns HTTP `400`.
    - **D:** Retrying the entire agent loop in `PostToolUse` adds non-deterministic retries when deterministic Python execution eliminates the bug altogether.
  - 💡 **When to Pick Which (Exam Hint):** Move fixed business invariants (tax rules, checksums, eligibility gates) into deterministic Python workflow steps; reserve Claude for the language-generation step.

- **M04: A** — **Domain 1 · Agents and Workflows (Subagent Distillation Contract)**
  - ✅ **Why Correct:** Subagent isolation requires the worker subagent to return only a concise, structured summary of deprecated endpoints rather than dumping 35,000 tokens of raw exploration noise into the parent orchestrator's context.
  - ❌ **Why Other Options Are Incorrect:**
    - **B:** Appending new `Messages` turns does not invalidate the cached `Tools` prefix upstream.
    - **C:** `clear_tool_uses_20250919` prunes `tool_use`/`tool_result` history at threshold, whereas the architectural fix is preventing the subagent from returning raw 35,000-token dumps.
    - **D:** `output_config.format` enforces JSON schema structure, not a `4,096`-token cap on subagent payloads.
  - 💡 **When to Pick Which (Exam Hint):** Enforce a strict summary/schema return contract on every worker subagent so raw file dumps never cross back into the orchestrator's `messages` history.

- **M05: D** — **Domain 1 · Agents and Workflows (Fail-Closed `PreToolUse` Security Hook)**
  - ✅ **Why Correct:** Setting `on_failure="block"` on the entitlement `PreToolUse` hook ensures that any HTTP 500 or hook crash blocks `export_customer_csv` fail-closed rather than exporting unverified data.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Moving the entitlement check into `PostToolUse` runs *after* `export_customer_csv` has already exported the data.
    - **B:** Putting an instruction in `CLAUDE.md` is advisory prompt text, not a fail-closed code gate.
    - **C:** Returning `isError: false` on HTTP 500 masks the entitlement failure instead of blocking the tool deterministically.
  - 💡 **When to Pick Which (Exam Hint):** Always set `on_failure="block"` on authorization, compliance, and destructive-action hooks; reserve `on_failure="ignore"` for non-critical logging hooks.

- **M06: A, D** — **Domain 1 · Agents and Workflows (Preventing Constraint Drift Across Compaction)**
  - ✅ **Why Correct:** Storing critical session constraints (`"Use metric units only"`) in a persistent **Case Facts** / `memory_20250818` store re-injected outside the lossy compaction window preserves them verbatim (A), while offloading verbose intermediate tool loops to isolated subagents reduces compaction frequency and instruction loss (D).
  - ❌ **Why Other Options Are Incorrect:**
    - **B:** Switching to `claude-opus-5-5` with `effort="max"` increases cost and latency without preventing lossy compaction from dropping turn-1 unit constraints.
    - **C:** Setting `temperature=0.0` does not recover constraints lost to compaction, and `PreToolUse` hooks validate tool calls rather than serving as session memory.
  - 💡 **When to Pick Which (Exam Hint):** Pair Case Facts / `memory_20250818` (for invariant rules) with subagent isolation (to keep main context lean) on long multi-turn agents.

- **M07: B** — **Domain 2 · Applications and Integration (Detecting `max_tokens` Truncation in SSE)**
  - ✅ **Why Correct:** Reading `stop_reason` from `message_delta` and handling `stop_reason == "max_tokens"` explicitly prevents truncated mid-sentence responses from being marked `"completed"` just because `message_stop` arrived.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** `content_block_stop` does not indicate whether generation hit `max_tokens` vs. `end_turn`—only `message_delta.delta.stop_reason` carries that field.
    - **C:** `message_start.usage.output_tokens` is the initial count at stream start, not the final output token count.
    - **D:** Streams with `thinking={"type": "adaptive"}` still emit only one `message_stop` event at the end of the entire message.
  - 💡 **When to Pick Which (Exam Hint):** Always check both `message_stop` (stream completed normally) and `message_delta.delta.stop_reason` (`"end_turn"` vs. `"max_tokens"` truncation).

- **M08: C** — **Domain 2 · Applications and Integration (Message Batches Per-Item Error Handling)**
  - ✅ **Why Correct:** Inspecting errors by `custom_id`, fixing the invalid `max_tokens` parameter on those 12 prompts, and resubmitting only that subset resolves the failures without re-paying for the 988 succeeded items.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Resubmitting the entire 1,000-item batch re-bills the 988 items that already succeeded.
    - **B:** Retrying `invalid_request_error` unchanged repeats the deterministic `max_tokens` validation failure.
    - **D:** The Message Batches API is asynchronous (does not support `stream=True`) and does not cap `max_tokens` at 1,024.
  - 💡 **When to Pick Which (Exam Hint):** Handle Message Batches results per `custom_id`: persist `succeeded` results, inspect `errored` payloads, fix any `invalid_request_error` parameters, and resubmit only the failed subset.

- **M09: A** — **Domain 2 · Applications and Integration (Workbench vs. Bedrock Boundary)**
  - ✅ **Why Correct:** Slight formatting differences between the Anthropic Console Workbench and a Python `AnthropicBedrock()` script are explained by surface/application-boundary differences (Workbench system/UI defaults vs. raw API parameters) and any explicit parameter differences between calls.
  - ❌ **Why Other Options Are Incorrect:**
    - **B:** `AnthropicBedrock()` does not automatically wrap JSON in markdown fences unless prompted or unconfigured.
    - **C:** Python `anthropic>=2.14.0` sends your `system` prompt verbatim without altering whitespace.
    - **D:** Amazon Bedrock does not automatically run `compact-2026-01-12` on single-turn calls.
  - 💡 **When to Pick Which (Exam Hint):** When hosted UI outputs (`claude.ai`, Workbench) differ from raw SDK calls (`Anthropic()`, `AnthropicBedrock()`), compare the exact `system`, `tools`, `effort`, and formatting instructions sent across the boundary.

- **M10: D** — **Domain 2 · Applications and Integration (`rate_limit_error` vs. `enforced_spend_limit_reached`)**
  - ✅ **Why Correct:** Retry transient `429 rate_limit_error` responses honoring `retry-after` with jitter, but fail fast and alert billing on `429 enforced_spend_limit_reached` because hard spend caps do not clear on backoff.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Retrying `enforced_spend_limit_reached` 10 times wastes worker capacity against a hard billing block.
    - **B:** Failing fast on transient `rate_limit_error` drops recoverable requests during brief traffic spikes.
    - **C:** Falling back to an organization admin key (`sk-ant-admin-...`) violates least privilege and does not fix billing-cap handling.
  - 💡 **When to Pick Which (Exam Hint):** Always inspect the `429` error `type` field: retry `rate_limit_error` with `retry-after` + jitter, and fail fast + alert on `enforced_spend_limit_reached`.

- **M11: B** — **Domain 2 · Applications and Integration (Foundry Files API / Skills Exclusion)**
  - ✅ **Why Correct:** Microsoft Foundry (`AnthropicFoundry()`) excludes the Anthropic Files API and Agent Skills, returning HTTP `400` on document-upload requests that worked on `api.anthropic.com`.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Microsoft Foundry supports base64 PDFs in `messages.create()` with `stream=False` (up to the cloud document size cap).
    - **C:** Foundry supports `thinking={"type": "adaptive"}` alongside document blocks on compatible Claude models.
    - **D:** `AnthropicFoundry()` does not require `budget_tokens=4096` (which is rejected on `4.7+`/`5.x`).
  - 💡 **When to Pick Which (Exam Hint):** When migrating document workflows from `api.anthropic.com` to Foundry, replace Files API uploads with inline document blocks (<= `32 MB` cloud cap) or Azure-native storage.

- **M12: C** — **Domain 2 · Applications and Integration (Git-Backed Prompt SDLC & CI Gating)**
  - ✅ **Why Correct:** Versioning prompts, `CLAUDE.md`, and pinned model IDs in Git—gated by PR review and CI regression evals—prevents unreviewed console edits from causing production regressions.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Syncing prompts from developer laptops via S3 bypasses Git PR review and CI regression gating.
    - **B:** Nightly production `pass@5` checks only detect regressions *after* broken prompts have already shipped.
    - **D:** Using unpinned `"-latest"` aliases introduces unannounced model-version drift rather than controlling prompt changes.
  - 💡 **When to Pick Which (Exam Hint):** Treat prompts and model IDs as versioned code in Git with PR review and CI regression gates; never hot-edit production prompt strings in consoles without evals.

- **M13: B, C** — **Domain 2 · Applications and Integration (`tool_choice` + Thinking & Prefill `400`s)**
  - ✅ **Why Correct:** `tool_choice` `"tool"` (and `"any"`) cannot be combined with extended/adaptive thinking (only `"auto"` and `"none"` are allowed) (B), and trailing assistant prefill returns HTTP `400` on Claude `4.6+` and `5.x` models (C).
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** `claude-sonnet-5-5` supports `tool_choice` even with a single tool definition (provided thinking is compatible).
    - **D:** `thinking={"type": "adaptive"}` is fully supported on both `claude-sonnet-5-5` and `claude-opus-5-5`.
  - 💡 **When to Pick Which (Exam Hint):** Audit every `4.6+`/`5.x` migration for two classic `400` triggers: `tool_choice="any"/"tool"` paired with `thinking`, and trailing `assistant` prefill messages.

- **M14: A** — **Domain 3 · Claude Code (Headless `dontAsk` Mode)**
  - ✅ **Why Correct:** Passing `--permission-mode dontAsk` paired with an explicit `permissions.allow` rule for `pytest` lets CI run headlessly without hanging on approval dialogs while auto-denying all unapproved tools.
  - ❌ **Why Other Options Are Incorrect:**
    - **B:** `--permission-mode bypassPermissions` grants unrestricted tool execution in CI even if `effort="low"` is set.
    - **C:** `context: fork` is Skill/command frontmatter for subagent isolation, not a `.claude/settings.json` rule for `pytest` permissions.
    - **D:** Passing `--max-turns 1` aborts the task after 1 turn instead of letting Claude run `pytest` and summarize the failures.
  - 💡 **When to Pick Which (Exam Hint):** Use `--permission-mode dontAsk` + minimal `permissions.allow` in CI; reserve `bypassPermissions` strictly for isolated sandboxes without secrets.

- **M15: D** — **Domain 3 · Claude Code (Blocking Hook Exit Code `2`)**
  - ✅ **Why Correct:** Returning exit code `2` from a Claude Code hook signals a blocking error and feeds `stderr` back to Claude so it must fix the lint errors before finishing.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Exit code `0` signals success and allows Claude to finish without fixing lint errors.
    - **B:** Exit code `1` is a non-blocking failure that does not block Claude from finishing.
    - **C:** Exit code `127` is not the documented Claude Code blocking hook exit code and does not trigger automatic `Edit` retries.
  - 💡 **When to Pick Which (Exam Hint):** Return exit code `2` (with actionable diagnostic text on `stderr`) whenever a `PreToolUse`, `PostToolUse`, or `Stop` hook must block and force Claude to self-correct.

- **M16: B** — **Domain 3 · Claude Code (Shared Repo vs. Personal Instruction Scopes)**
  - ✅ **Why Correct:** Shared team rules belong in repo `CLAUDE.md` (or `.claude/rules/`), whereas personal preferences stay out of Git inside `~/.claude/CLAUDE.md` or `.claude/settings.local.json`.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Putting the shared SQL rule in `~/.claude/CLAUDE.md` keeps it local to one machine, and `.claude/settings.json` is committed to Git.
    - **C:** `.mcp.json` configures MCP servers rather than SQL rules, and Enterprise Managed Policy is for org-wide admin locks.
    - **D:** `.claude/settings.local.json` is gitignored/local, while repo-root `CLAUDE.md` is shared in Git—reversing the scopes.
  - 💡 **When to Pick Which (Exam Hint):** Put team-shared rules in `./CLAUDE.md` or `.claude/rules/`, personal cross-repo rules in `~/.claude/CLAUDE.md`, and personal repo-local settings in `.claude/settings.local.json`.

- **M17: A, C** — **Domain 4 · Eval, Testing, and Debugging (Judge Calibration & Bias Checks)**
  - ✅ **Why Correct:** Measuring judge agreement (such as Cohen's kappa or accuracy) against a human-labeled golden set and refining the rubric calibrates grading (A), while swapping candidate ordering (`A/B` and `B/A`) and checking length neutrality catches position and verbosity biases (C).
  - ❌ **Why Other Options Are Incorrect:**
    - **B:** Removing the rubric makes LLM-judge grading uncalibrated and inconsistent across runs.
    - **D:** Raising judge `temperature` to `1.0` adds noisy randomness rather than calibrating scores to human labels.
  - 💡 **When to Pick Which (Exam Hint):** Always validate LLM judges against human-labeled golden sets (Cohen's kappa) and test for both position (`A/B` swap) and verbosity biases.

- **M18: D** — **Domain 4 · Eval, Testing, and Debugging (`pass@5` vs. `pass^5` Unattended Readiness)**
  - ✅ **Why Correct:** `pass@5 = 0.96` means at least 1 success in 5 tries, whereas `pass^5 = 0.35` means all 5 tries succeed only 35% of the time—far too unreliable for unattended booking execution.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Neither `pass@5` nor `pass^5` measures latency or token efficiency; both measure task success across `k=5` trials.
    - **B:** `pass^5` (all 5 pass) is mathematically less than or equal to `pass@5` (at least 1 of 5 passes), never higher.
    - **C:** `pass^5 = 0.35` measures run-to-run reliability on the eval set, not `strict: true` schema validation failures.
  - 💡 **When to Pick Which (Exam Hint):** Use `pass^k` as your production readiness gate for unattended workflows; use `pass@k` only when multiple candidate runs can be generated and verified before acting.

- **M19: B** — **Domain 4 · Eval, Testing, and Debugging (Failure-Mode Isolation: Integration Layer vs. Model)**
  - ✅ **Why Correct:** Empty `retrieved_chunks: []` in the trace proves the defect is in the integration/retrieval layer (broken tenant ACL filter), not in Claude's reasoning; fix the integration bug first without modifying prompts.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Editing the prompt or raising effort cannot recover documents that were never retrieved into context.
    - **C:** Switching to Opus when zero documents are retrieved would only encourage hallucination from memory.
    - **D:** Lowering judge calibration thresholds masks a real production outage instead of fixing the ACL filter.
  - 💡 **When to Pick Which (Exam Hint):** Always inspect `retrieved_chunks`, tool inputs/outputs, and `stop_reason` in traces first—never rewrite prompts to compensate for an integration-layer bug.

- **M20: C** — **Domain 5 · Model Selection and Optimization (`budget_tokens` `400` on `5.x`)**
  - ✅ **Why Correct:** `claude-opus-5-5` (`4.7+` and `5.x`) rejects manual `budget_tokens` with HTTP `400`, requiring migration to `thinking={"type": "adaptive"}` and `output_config={"effort": ...}`.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** `claude-opus-5-5` supports both `stream=True` and `stream=False` with adaptive thinking.
    - **B:** `4,096` is a prompt-cache floor on legacy models, not a cap on `budget_tokens` that conflicts with `cache_control`.
    - **D:** `thinking={"type": "enabled", "budget_tokens": ...}` is rejected on `5.x` regardless of `compact-2026-01-12`.
  - 💡 **When to Pick Which (Exam Hint):** Replace `budget_tokens` with `thinking={"type": "adaptive"}` + `output_config={"effort": ...}` whenever upgrading from `4.5`/`4.6` to `4.7+` or `5.x`.

- **M21: A** — **Domain 5 · Model Selection and Optimization (`512` vs. `2,048` Cache Floors)**
  - ✅ **Why Correct:** `claude-sonnet-5-5` has a `512`-token minimum cache floor (so a 700-token system prompt caches), whereas `claude-opus-4-7` requires `2,048` tokens (so 700 tokens is below threshold and `cache_creation_input_tokens` stays `0`).
  - ❌ **Why Other Options Are Incorrect:**
    - **B:** `claude-opus-4-7` supports prompt caching on `Tools`, `System`, and `Messages` once the prefix reaches `2,048` tokens.
    - **C:** `cache_control` does not require `output_config={"effort": "high"}` to activate.
    - **D:** `ephemeral` caching works on `System` blocks without requiring `cache_control` inside `Messages`.
  - 💡 **When to Pick Which (Exam Hint):** Check the model's minimum cache floor (`512` on `5.x`, `1,024` on `sonnet-4-6`/`4-8`, `2,048` on `opus-4-7`, `4,096` on `haiku-4-5`/`opus-4-5`/`4-6`) whenever cache writes stay `0`.

- **M22: D** — **Domain 5 · Model Selection and Optimization (`claude-haiku-5-5` >100K 5x Cliff)**
  - ✅ **Why Correct:** `claude-haiku-5-5` applies a **5x pricing cliff** on requests exceeding `100K` input tokens, so moving from 60,000-token to 130,000-token transcripts triggers the 5x per-token multiplier.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Prompt caching still works above `100K` tokens; the 5x cost spike comes from the Haiku `100K` long-context pricing cliff.
    - **B:** Requests above `100K` tokens on `claude-haiku-5-5` are billed at `5x` Haiku rates, not re-billed as `claude-opus-5-5`.
    - **C:** `claude-haiku-5-5` keeps its `512`-token cache floor regardless of whether total input exceeds `100K`.
  - 💡 **When to Pick Which (Exam Hint):** Keep `claude-haiku-5-5` inputs below `100K` tokens (via chunking or retrieval) to avoid the 5x pricing cliff, or benchmark `claude-sonnet-5-5` for >100K-token workloads.

- **M23: B** — **Domain 5 · Model Selection and Optimization (Preserving Prefix Cache Hits)**
  - ✅ **Why Correct:** Keeping `Tools -> System` static with `cache_control` breakpoints and avoiding mid-session toggles of `effort` or `citations` preserves prefix cache hits across turns.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Reordering tools dynamically on each turn breaks prefix byte-matching and causes 0% cache hits.
    - **C:** Placing `cache_control` only after the latest unique chat message fails to match across turns unless layered on the static prefix.
    - **D:** Toggling `effort` between `"low"` and `"high"` within the same session invalidates the prompt cache prefix on every switch.
  - 💡 **When to Pick Which (Exam Hint):** Keep `Tools -> System` deterministic in order and avoid flipping `effort` or `citations` within the same cached conversation pool.

- **M24: A** — **Domain 6 · Prompt and Context Engineering (Resolving `output_config.format` + Citations `400`)**
  - ✅ **Why Correct:** `output_config.format` is incompatible with API `citations` in a single request (`400`), so removing `citations` and putting citation/quote fields inside the structured JSON schema resolves the error.
  - ❌ **Why Other Options Are Incorrect:**
    - **B:** Adding `budget_tokens=2048` does not resolve the Citations/`output_config.format` conflict and triggers `400` on `4.7+`/`5.x`.
    - **C:** Adding assistant prefill triggers HTTP `400` on `4.6+` and `5.x` models.
    - **D:** Combining `compact-2026-01-12` and `context-management-2025-06-27` is itself an invalid (`400`) beta combination.
  - 💡 **When to Pick Which (Exam Hint):** Embed quote/source ID fields inside `output_config.format` for single-call strict JSON, or use a two-step pipeline if native API `citations` blocks are required.

- **M25: C** — **Domain 6 · Prompt and Context Engineering (Incompatible Context Betas)**
  - ✅ **Why Correct:** You must avoid combining `compact-2026-01-12` with `context-management-2025-06-27` in the same request because Anthropic rejects that combination with HTTP `400`.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** `context-management-2025-06-27` paired with `clear_tool_uses_20250919` is valid on its own.
    - **B:** `compact-2026-09-04` paired with `pause_after_compaction` is valid on `claude-sonnet-5-5`.
    - **D:** `memory_20250818` is compatible with `claude-sonnet-5-5` and `thinking={"type": "adaptive"}`.
  - 💡 **When to Pick Which (Exam Hint):** Use `clear_tool_uses_20250919` (`context-management-2025-06-27`) for tool-output pruning, or `compact-2026-01-12` / `compact-2026-09-04` for conversation compaction—never combine `compact-2026-01-12` with `context-management-2025-06-27`.

- **M26: D** — **Domain 6 · Prompt and Context Engineering (Grounding & Negative Regression Tests)**
  - ✅ **Why Correct:** Restricting answers to `<document>` quotes, requiring `"not found"` when absent, and adding a negative regression test case eliminates pretraining-memory hallucinations.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Raising `temperature` to `0.8` increases randomness and worsens unsupported fabrications.
    - **B:** Removing `<document>` XML tags blurs retrieved evidence with pretraining memory.
    - **C:** Switching to `claude-haiku-5-5` with `effort="low"` does not enforce `"not found"` grounding boundaries.
  - 💡 **When to Pick Which (Exam Hint):** Whenever regression tests catch pretraining-memory leakage, tighten `<document>` boundaries, require verbatim quotes + `"not found"`, and lock in a negative test case.

- **M27: B** — **Domain 6 · Prompt and Context Engineering (Defensive Parsing on Fallbacks)**
  - ✅ **Why Correct:** Unparsed text fallbacks can emit markdown fences (` ```json `) or surrounding prose, so stripping fences and validating with Pydantic prevents downstream crashes.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** `client.messages.parse()` validates against `output_format` on non-streaming (`stream=False`) calls normally.
    - **C:** `json.loads()` raises `JSONDecodeError` on truncated JSON rather than repairing it automatically.
    - **D:** Defensive parsing handles response text locally and has no effect on `429` rate-limit retries.
  - 💡 **When to Pick Which (Exam Hint):** Use `.parse()` / `output_config.format` on primary routes, and always wrap unparsed fallback routes in fence-stripping + `json.loads()` `try/except` + Pydantic validation.

- **M28: C** — **Domain 6 · Prompt and Context Engineering (Dynamic Corpus Retrieval vs. Stuffing)**
  - ✅ **Why Correct:** 200,000 internal wiki pages exceed context limits and 5-minute churn breaks prompt-cache reuse, so passage retrieval serving fresh ACL-filtered chunks is required.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Full-context stuffing with `<document>` tags works seamlessly with `output_config.format`; it fails here due to 200K-page scale and 5-minute churn.
    - **B:** `citations` is not required for full-context stuffing, and `output_config.format` is the feature incompatible with `citations`.
    - **D:** Prompt caching on `claude-sonnet-5-5` caches `Tools -> System -> Messages` prefixes, including `<document>` content in `Messages`.
  - 💡 **When to Pick Which (Exam Hint):** Use cached full-context `<document>` tags for small, stable corpora (<~20K tokens); use hybrid retrieval + ACL filtering for large or rapidly changing corpora.

- **M29: B, D** — **Domain 7 · Security and Safety (Attachment Isolation & `PreToolUse` HITL)**
  - ✅ **Why Correct:** Parsing untrusted attachments inside a tool-less reader subagent with explicit untrusted-data tagging prevents injected text from invoking tools (B), while gating `delete_account` and `issue_refund` behind deterministic `PreToolUse` hooks + human-in-the-loop approval blocks unauthorized actions in code (D).
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Adding bold instructions at the end of the `user` message is advisory prompt text that indirect injection can still bypass.
    - **C:** Setting `output_config={"effort": "max"}` does not establish a deterministic security boundary against prompt injection.
  - 💡 **When to Pick Which (Exam Hint):** Isolate untrusted user attachments in a tool-less subagent and enforce `PreToolUse` + HITL gates on every destructive or financial tool.

- **M30: A** — **Domain 7 · Security and Safety (Per-Environment Workspace Keys)**
  - ✅ **Why Correct:** Separate workspace-scoped `ANTHROPIC_API_KEY` credentials isolate blast radius, enforce per-environment spend and rate limits, and allow independent rotation without impacting other environments.
  - ❌ **Why Other Options Are Incorrect:**
    - **B:** Staging workspace keys are billed at standard workspace rates without a 50% developer discount.
    - **C:** Production workspace keys can call `claude-haiku-5-5` independently of staging keys.
    - **D:** Prompt caches are isolated by workspace/org, and separating staging/prod prevents staging traffic from evicting or polluting production caches rather than the reverse.
  - 💡 **When to Pick Which (Exam Hint):** Always issue distinct workspace-scoped keys per environment (dev/staging/prod) and per service so a staging leak or load spike never compromises production.

- **M31: C** — **Domain 7 · Security and Safety (Frontend SPA Key Exposure)**
  - ✅ **Why Correct:** `VITE_*` variables ship in the browser JS bundle and are extractable via DevTools, even behind corporate SSO; keep API keys behind a server-side proxy.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Vite inlines `VITE_*` variables into the built JS bundle rather than stripping them during `npm run build`.
    - **B:** Corporate SSO tokens do not conflict with `x-api-key` headers; the vulnerability is shipping the secret to every authenticated user's browser.
    - **D:** Frontend key placement is a credential-exposure vulnerability, not a 5x Haiku pricing cliff.
  - 💡 **When to Pick Which (Exam Hint):** Never bundle `ANTHROPIC_API_KEY` into any client-side SPA, mobile app, or desktop binary—even behind SSO; always proxy through an authenticated backend.

- **M32: D** — **Domain 8 · Tools and MCP (Empty Search `isError: false`)**
  - ✅ **Why Correct:** Returning `isError: true` signals a failed tool execution and triggers retry loops; `0` hits is a valid result and must return `isError: false` with empty results.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** `claude-sonnet-5-5` does not blindly retry 6 times unless `isError: true` signals a tool failure.
    - **B:** `streamable_http_client` transmits empty JSON arrays cleanly with `isError: false`.
    - **C:** `strict: true` is a Messages API tool-schema flag; empty arrays do not violate schemas when `isError: false`.
  - 💡 **When to Pick Which (Exam Hint):** Always return `isError: false` for 0-hit lookups; reserve `isError: true` (MCP) / `is_error: true` (API) for genuine execution, auth, or validation failures.

- **M33: A** — **Domain 8 · Tools and MCP (`strict: true` Schema Rejection)**
  - ✅ **Why Correct:** `strict: true` requires `"additionalProperties": false` on object schemas and rejects unsupported JSON Schema keywords like numeric `minimum`/`maximum`.
  - ❌ **Why Other Options Are Incorrect:**
    - **B:** `strict: true` fully supports `"type": "integer"` fields when defined without unsupported numeric bounds.
    - **C:** `strict: true` works with `tool_choice="auto"` and standard tool calling, not only `tool_choice="any"`.
    - **D:** `strict: true` has no dependency on `citations={"enabled": True}`.
  - 💡 **When to Pick Which (Exam Hint):** When `strict: true` returns `400`, check for missing `"additionalProperties": false`, missing `"required"` fields, or unsupported keywords (`minimum`, `maximum`, `minLength`, `patternProperties`).

- **M34: B** — **Domain 8 · Tools and MCP (Enterprise OAuth MCP Server)**
  - ✅ **Why Correct:** Querying a live, multi-tenant PostgreSQL analytics warehouse with per-user OAuth 2.1 tokens across Claude Desktop and custom Python agents requires a remote **MCP Server** (`MCPServer` over Streamable HTTP with OAuth 2.1 and `Origin` validation).
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** A `SKILL.md` file distributes static procedural guidance and cannot host live OAuth 2.1 database connections.
    - **C:** A `CLAUDE.md` file documents repo instructions, not a multi-tenant OAuth query service.
    - **D:** A `PostToolUse` hook runs after local tool calls rather than serving remote multi-client database queries.
  - 💡 **When to Pick Which (Exam Hint):** Choose a remote `MCPServer` (Streamable HTTP + OAuth 2.1) for shared live external I/O with per-user auth; choose a Skill for stateless procedural instructions.

- **M35: C** — **Domain 8 · Tools and MCP (Capability Mechanism Selection: Skill vs. MCP vs. `CLAUDE.md`)**
  - ✅ **Why Correct:** A repeatable procedural playbook with bundled helper scripts and zero live external API state belongs in a **`SKILL.md`** (lazy-loaded on demand, packaged in a plugin for multi-repo distribution).
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** An `MCPServer` is designed for live external I/O, databases, or shared APIs—not static procedural checklists.
    - **B:** Putting a large 5-step playbook in root `CLAUDE.md` bloats every unrelated session's context window.
    - **D:** `tool_choice="any"` forces tool calls on a Messages API request rather than packaging a reusable Claude Code workflow.
  - 💡 **When to Pick Which (Exam Hint):** Pick **MCP** for live external I/O/auth, **Skill (`SKILL.md`)** for on-demand procedural playbooks/scripts, **Subagent** for isolated personas/tool caps, and **Hook** for deterministic enforcement.
