# `CCDV-P` Mock Exam 3 (`35` Items · `60` Minutes)

This weighted `35`-item simulation mirrors the `CCDV-P` (`v1.0`) domain distribution (`D1: 6`, `D2: 7`, `D3: 4`, `D4: 4`, `D5: 4`, `D6: 3`, `D7: 3`, `D8: 4`). Set a **60-minute timer**, record your answers without peeking, and then score yourself against the rubric and full A/B/C/D rationales.

**Scoring Rubric (`35` items -> `100–1,000` approximate readiness band):**
- **30–35 correct (`>= 86%`):** **Exam Ready** (equivalent to `~850+` scaled; schedule your exam).
- **26–29 correct (`74%–83%`):** **Borderline Pass** (`~720–800`; log missed items in [Error-Notebook.md](../Error-Notebook.md) and review weak domains).
- **<= 25 correct (`< 74%`):** **Not Yet Ready** (`< 720`; revisit the corresponding Domain Study Guides and [cert_diagnostics.py](../cert_diagnostics.py)).

---

## Domain 1: Advanced Agent Architecture (`M01`–`M06`)

### `M01` (`D1`)
An incident-triage supervisor dispatches 3 specialist subagents (Logs, Metrics, Traces). Currently, all 3 subagents append their raw tool outputs into one shared `messages` list, causing the Logs subagent's 60KB stack traces to push the Metrics subagent's SLA thresholds out of focus. What is the clean fix?
- **A.** Increase `max_tokens` to `64,000` on the supervisor so it has sufficient output budget for all subagents.
- **B.** Isolate each subagent in its own context and return a structured summary to the supervisor.
- **C.** Run the 3 subagents sequentially in the same `messages` list with XML delimiters separating each turn.
- **D.** Disable `thinking={"type": "adaptive"}` on all subagents so stack traces consume fewer reasoning tokens.

### `M02` (`D1`)
A long-running codebase-refactoring agent hits `192,000` context tokens. The team tries to enable both `compact-2026-01-12` and `context-management-2025-06-27` (`clear_tool_uses_20250919`) simultaneously so old tool outputs are cleared before compaction, and the API returns `400`. Why?
- **A.** `clear_tool_uses_20250919` is only supported on `claude-haiku-5-5` and rejects `5.x` Sonnet/Opus models.
- **B.** Threshold compaction requires disabling `tools` on the request where server-side summarization triggers.
- **C.** `compact-2026-01-12` requires `thinking={"type": "enabled", "budget_tokens": 4096}` on the same request.
- **D.** `compact-2026-01-12` and `context-management-2025-06-27` are mutually exclusive on one request.

### `M03` (`D1`)
A billing-reconciliation pipeline has 4 deterministic stages (parse CSV -> match ledger -> flag variance -> emit JSON) and currently runs as an autonomous 12-turn tool loop. Telemetry shows 6% of runs re-query the ledger unnecessarily and cost 4x budget. What should the team do?
- **A.** Replace the loop with a deterministic workflow using `output_config.format` / `.parse()`.
- **B.** Raise `output_config={"effort": "max"}` on the autonomous loop so it avoids redundant ledger queries.
- **C.** Add a 5th supervisor agent to monitor the 4-stage loop and abort duplicate `tool_use` calls.
- **D.** Enable `memory_20250818` to persist every reconciled CSV row across billing runs.

### `M04` (`D1`)
An enterprise IT assistant integrates 160 internal ServiceNow, Jira, and Okta tools. Loading all 160 JSON schemas on every turn consumes 52,000 input tokens before the user even speaks. Which architecture keeps the full catalog available at low token cost?
- **A.** Concatenate all 160 JSON schemas into an `assistant` prefill message on the first turn.
- **B.** Merge all 160 endpoints into one `it_dispatch` tool with an `action: str` parameter and 150 optional fields.
- **C.** Use deferred loading with `tool_search` (`tool_search_tool_regex_20251119` or `_bm25_20251119`) on demand.
- **D.** Strip parameter descriptions and `enum` constraints from all 160 JSON schemas to shrink payload size.

### `M05` (`D1`)
A multi-turn agent using `claude-opus-5-5` with `thinking={"type": "adaptive"}` needs to remember a user's preferred cloud region and compliance tier across sessions occurring weeks apart. Which design fits?
- **A.** Keep all past session transcripts concatenated inside the `system` prompt with a `1h` cache TTL.
- **B.** Set `temperature=0.0` with `output_config={"effort": "high"}` so the model infers consistent preferences.
- **C.** Increase `max_turns` to `500` and enable `compact-2026-01-12` across all future user requests.
- **D.** Store preferences in persistent memory (`memory_20250818` or semantic store) across sessions.

### `M06` (`D1`)
Midway through a 25-turn debugging session, a user uploads a new `error.log` snippet. A developer injects it by updating a `{latest_log}` template variable inside the `system` prompt. Cache read hits drop to `0%`. Why, and how do you fix it?
- **A.** `system` prompts cannot exceed `500` tokens when prompt caching breakpoints are enabled.
- **B.** Mutating `system` invalidates `Tools -> System -> Messages`; keep `system` static and append `error.log` in `user`.
- **C.** `error.log` snippets must be passed in `metadata.user_id` so they stay outside the cached prefix.
- **D.** Prompt caching only activates when `stream=False` is set on the `.create()` request.

---

## Domain 2: Production Integration, Reliability & Grounding (`M07`–`M13`)

### `M07` (`D2`)
A streaming customer-chat backend treats `HTTP 200 OK` as a guarantee of full response delivery. During a traffic spike, Anthropic's edge emits `event: error` (`overloaded_error`, `529`) halfway through a streamed JSON payload, crashing the downstream parser. What is the correct fix?
- **A.** Handle SSE `event: error` frames and `stop_reason` before parsing, log `request-id`, and retry `529`.
- **B.** Buffer the raw SSE stream in `requests.get` without frame parsing until the socket closes.
- **C.** Disable retries on `529` overload events and return the partial JSON fragment to the client UI.
- **D.** Switch to `assistant` prefill `"{"` on `claude-sonnet-5-5` so JSON parsing starts cleanly.

### `M08` (`D2`)
An architecture team is designing a multi-region, multi-cloud failover layer between Anthropic first-party, Amazon Bedrock, and Google Vertex AI. Which two constraints must their router account for? *(Select TWO.)*
- **A.** `Claude Managed Agents` (`managed-agents-2026-04-01`) works identically on Bedrock and Vertex AI.
- **B.** `Claude Managed Agents` is unavailable on Vertex AI and Foundry (and only Public Preview on Bedrock AgentCore); failover paths must use self-hosted orchestration or parity-verified routing.
- **C.** Model IDs and beta header names differ across first-party, Bedrock, and Vertex AI, requiring a provider-aware mapping table and parity-tested fallback payloads.
- **D.** `Files API` `file_id` handles created on first-party are automatically valid on Bedrock.

### `M09` (`D2`)
A batch-ingestion service receives `HTTP 429` with `error_code="enforced_spend_limit_reached"`. Its retry middleware backs off 2s, 4s, 8s, 16s, and 32s across 200 workers, burning queue time and failing every attempt. What should the middleware do instead?
- **A.** Increase `max_retries` to `12` with 60s jittered backoff across all 200 ingestion workers.
- **B.** Route the same batch requests to `claude-haiku-5-5` on the same capped organization account.
- **C.** Reduce `max_tokens` to `128` and disable `thinking` so requests fit under the spend cap.
- **D.** Classify `enforced_spend_limit_reached` as non-transient, trip a circuit breaker, and page billing.

### `M10` (`D2`)
A legal-tech team upgrades its MCP client/server stack to `mcp>=2.0.0` (`2026-07-28` spec) on Python 3.12+. Their old code imports `from mcp.server.fastmcp import FastMCP` and `from mcp.client.streamable_http import streamablehttp_client`, raising `ImportError`. What are the updated `mcp>=2.0.0` symbols?
- **A.** `MCPServer` (`from mcp.server import MCPServer`) and `streamable_http_client`.
- **B.** `FastMCP2` (`from mcp.server.fastmcp2 import FastMCP2`) and `http_sse_client`.
- **C.** `AnthropicMCP` (`from mcp.server import AnthropicMCP`) and `websocket_mcp_client`.
- **D.** `StdioServer` (`from mcp.server.stdio import StdioServer`) and `urllib_mcp_client`.

### `M11` (`D2`)
A grounded Q&A system uses `output_config={"format": {"type": "json_schema", ...}}` to return structured answers. When the product manager asks to turn on `citations={"enabled": True}` in the same `.create()` call, the API returns `400`. Why?
- **A.** Citations require `thinking={"type": "enabled", "budget_tokens": 1024}` on the `.create()` call.
- **B.** Citations are only supported on asynchronous `Message Batches API` jobs, not realtime calls.
- **C.** Citations API is incompatible with `output_config.format` on the same request.
- **D.** Citations require `tool_choice={"type": "any"}` with at least one retrieval tool defined.

### `M12` (`D2`)
A RAG pipeline retrieves the top 20 chunks for a user's benefits question. Offline traces show the exact answer appears in chunk #14 (`Recall@20 = 0.96`), yet the final prompt only passes `top_5` chunks (`Recall@5 = 0.48`), causing wrong answers. Which component needs tuning?
- **A.** PDF OCR and table extraction (`docling` dropped section headers during document parsing).
- **B.** The reranking / hybrid fusion stage (chunks reach top 20 but fail to rank into top 5).
- **C.** `output_config.effort` on the generation model (`effort="low"` skipped chunk #14).
- **D.** OpenTelemetry span exporter batch size on the retrieval microservice's sidecar collector.

### `M13` (`D2`)
A compliance team needs to process 120,000 archival contracts overnight (16-hour SLA). Running them via realtime `.create()` triggers `ITPM` throttling and exceeds budget. Which pattern solves both constraints?
- **A.** Send 120,000 concurrent `messages.stream()` calls across 500 async worker threads with `max_retries=8`.
- **B.** Split each contract into 10 smaller realtime `.create()` calls with `max_retries=10` and `jitter`.
- **C.** Switch from Python `httpx` to C++ `libcurl` connection pooling for lower realtime request overhead.
- **D.** Use **Message Batches API** (`50%` discount, 24h SLA, separate quota) + prefix prompt caching.

---

## Domain 3: Observability & Production Monitoring (`M14`–`M17`)

### `M14` (`D3`)
After deploying `anthropic==2.14.0` alongside `opentelemetry-instrumentation-genai-anthropic`, an SRE notices every Claude call produces two identical `gen_ai.client.operation` spans and doubles reported token spend in Datadog. What caused the duplicate spans?
- **A.** `anthropic>=2.0` ships built-in OTel tracing, so stacking the contrib package emits duplicate spans.
- **B.** `thinking={"type": "adaptive"}` emits a second nested billing span for internal reasoning tokens.
- **C.** Prompt caching emits one span for `cache_creation_input_tokens` and another for `cache_read_input_tokens`.
- **D.** `messages.stream()` emits one `gen_ai.client.operation` span per SSE `content_block_delta` chunk.

### `M15` (`D3`)
A European banking client mandates Zero Data Retention (`ZDR`) for all LLM telemetry. Which OTel GenAI `v0.1.0` configuration satisfies `ZDR` while still letting SREs debug latency, cost, and `stop_reason` spikes?
- **A.** Capture `gen_ai.input.messages` and `gen_ai.output.messages` in plaintext and purge them weekly.
- **B.** Disable OpenTelemetry tracing and all token-usage metrics collection across production services.
- **C.** Use `NO_CONTENT` mode (no bodies) while emitting `gen_ai.request.id`, token counts, `stop_reason`, and latency.
- **D.** Buffer raw prompts in memory and export `gen_ai.input.messages` only on `HTTP 429` and `529` errors.

### `M16` (`D3`)
An SRE team replaces a noisy static alert (`error_rate > 1%` over 1 minute) with multi-window SLO burn-rate alerting (`14.4x` fast burn over 1h/5m and `6x` slow burn over 6h/30m). Why is this superior for LLM services?
- **A.** It eliminates the need to propagate `traceparent` or log `request-id` in distributed traces.
- **B.** It catches acute outages (`14.4x`) and slow `refusal_rate`/`max_tokens_rate` drift (`6x`) without blip pages.
- **C.** It automatically rolls back bad model snapshots in production without requiring human approval.
- **D.** It reduces Anthropic `ITPM` and `OTPM` token billing by 50% during peak traffic windows.

### `M17` (`D3`)
A service handles 8 million Claude requests/day. Keeping 100% of OTel traces blows the observability budget, but 1% head-based random sampling misses a rare `0.2%` `pause_turn` loop bug. Which sampling strategy solves this?
- **A.** Reduce head-based random sampling from 1% to 0.1% and increase metric scrape intervals.
- **B.** Sample only `HTTP 200` gateway health-check endpoints and drop all agentic tool spans.
- **C.** Drop all span attributes except `timestamp` and `trace_id` while retaining 100% of root spans.
- **D.** Tail-based sampling: keep 100% of errors, `refusal`, `max_tokens`, `pause_turn`, and loops; sample 1–2% healthy.

---

## Domain 4: Advanced Debugging & Incident Response (`M18`–`M21`)

### `M18` (`D4`)
During an upstream capacity event, a streaming client receives `HTTP 200 OK`, reads 200 tokens, and then receives `event: error` with `overloaded_error` (`529`). The retry wrapper catches `httpx.HTTPStatusError` only, so it never retries the mid-stream `529` and returns truncated text to the user. How should the wrapper be fixed?
- **A.** Handle SSE `error` frames, retry `529` with `request-id`, and commit only on `message_stop`.
- **B.** Retry requests only when the initial HTTP response status code is `400 invalid_request_error`.
- **C.** Ignore mid-stream `event: error` frames whenever at least 100 tokens were already streamed to the UI.
- **D.** Disable `messages.stream()` across all endpoints and set `max_retries=0` on the Anthropic SDK client.

### `M19` (`D4`)
A RAG assistant begins answering `"I don't have enough context"` on 30% of policy questions after a prompt refactor. Trace inspection shows the vector DB returned the exact policy paragraph in `top_3` chunks, and the MCP auth tool returned `isError: false`. Where is the fault?
- **A.** Embedding model dimensionality mismatch between the offline index and query encoder.
- **B.** PDF table parser (`docling`) failure stripping key policy clauses during document ingestion.
- **C.** Generation / prompt-template regression (evidence reached context, causing false abstention).
- **D.** OpenTelemetry collector `NO_CONTENT` mode dropping `tool_result` bodies from the trace backend.

### `M20` (`D4`)
A production service pins `claude-sonnet-5-5-20260929`. An engineer accidentally deploys a config using an unpinned alias, and `stop_reason="max_tokens"` jumps from `0.4%` to `9.5%`. What is the correct first step during the active incident?
- **A.** Rewrite the system prompt live in production to instruct the model to emit shorter responses.
- **B.** Roll back to the pinned `model_id` first, then add failing `request-id`s to CI/CD evals.
- **C.** Add a 3x exponential-backoff retry loop whenever `stop_reason == "max_tokens"` occurs in production.
- **D.** Suppress the `max_tokens` burn-rate alert for 24 hours while gathering additional trace samples.

### `M21` (`D4`)
A postmortem reveals that an agent's MCP tool call failed with `isError: true` because of an expired OAuth token, but the agent harness converted it into a string `"OK"` and told the model the update succeeded. What learning-loop action prevents this silent failure?
- **A.** Suppress `isError` fields in MCP server responses so partial updates appear successful to callers.
- **B.** Retry `401` errors 10 times with exponential backoff using the same cached expired OAuth token.
- **C.** Disable MCP tool-result span logging under `ZDR` so OAuth errors do not clutter trace dashboards.
- **D.** Propagate `isError: true` as `is_error=True`, alert on errors, and add a regression test.

---

## Domain 5: Evaluation Engineering & QA (`M22`–`M25`)

### `M22` (`D5`)
A QA team validates an LLM-as-judge on 200 human-labeled pairs. When presented as `(Candidate A, Candidate B)`, the judge picks the first slot 84% of the time; when swapped to `(Candidate B, Candidate A)`, it flips its verdict on 38% of pairs, yielding Cohen's kappa = `0.34`. What must happen?
- **A.** Block CI/CD gating, swap order with tie checks, refine the rubric, and recalibrate kappa.
- **B.** Keep the CI/CD gate active because 84% selection on slot 1 shows consistent judge preferences.
- **C.** Lower the Cohen's kappa release threshold from `0.75` to `0.25` to match current judge variance.
- **D.** Switch the pairwise judge to `temperature=1.0` with `output_config={"effort": "max"}` on slot 1.

### `M23` (`D5`)
Using `ragas>=0.4.0` in Python 3.12+, a team's CI script fails with `ImportError` / deprecation errors after copying a `2024` blog post that calls `ragas.evaluate()` with legacy `v0.1` metric singletons. What is the modern `0.4.x` pattern?
- **A.** Pin `python==3.8` and `ragas==0.1.9` in the CI container to preserve legacy singleton imports.
- **B.** Replace `ragas` faithfulness checks with a deterministic `len(response) > 50` length assertion.
- **C.** Use `ragas.metrics.collections` with `llm_factory`, `await scorer.ascore(...)`, and `.value`.
- **D.** Pass `citations={"enabled": True}` directly to `ragas.evaluate()` in the synchronous CI runner.

### `M24` (`D5`)
An agentic coding benchmark reports `pass@10 = 96%`, but developers complain the agent fails on 1 out of every 3 single-attempt runs in their IDE. Which metric exposes this gap in CI?
- **A.** `BLEU-4` n-gram overlap score against reference developer pull-request diffs.
- **B.** `pass^k` (`pass^3`/`pass^5`), requiring *all* `k` trials to succeed for production consistency.
- **C.** `cache_read_input_tokens` ratio across multi-turn IDE coding sessions in staging.
- **D.** Median `TTFT` (`p50`) measured across 100 concurrent streaming autocomplete requests.

### `M25` (`D5`)
A team's 150-item golden evaluation set has scored `99.5%` for 6 months, yet live customer-satisfaction (`CSAT`) scores are falling due to new product SKUs and multi-turn edge cases. What is the diagnosis and fix?
- **A.** The pairwise LLM judge has verbosity bias; truncate all candidate outputs before scoring.
- **B.** `TTFT` is too fast for users to read; add artificial streaming delays between SSE chunks.
- **C.** `ZDR` (`NO_CONTENT`) mode is blocking offline evaluation metrics from running in CI/CD.
- **D.** Golden-set **saturation** and **coverage gaps**; keep as floor and add production failure cohorts.

---

## Domain 6: Cost & Latency Optimization at Scale (`M26`–`M28`)

### `M26` (`D6`)
A `claude-haiku-5-5` extraction job processes 108,000-token PDFs in a single prompt with `0%` cache hits. Moving just 12,000 tokens of appendix boilerplate out of the prompt drops input length to `96,000` tokens, and unit cost drops by ~80%. Why was the drop so dramatic?
- **A.** Haiku 5.5 has a `5x` pricing cliff above `100K` tokens; `<= 100K` avoids it.
- **B.** `claude-haiku-5-5` applies a 90% off-peak discount below `100,000` tokens on batch runs.
- **C.** `Message Batches API` applies a 5x surcharge on prompts below `100,000` input tokens.
- **D.** Generated `output_tokens` are billed at `$0` whenever input length is below `100,000` tokens.

### `M27` (`D6`)
A travel-planning agent calls 4 independent MCP tools (`flights`, `hotels`, `weather`, `events`) sequentially across 4 model round-trips, taking `8.4s` total latency even though `TTFT` is `0.35s`. How can the engineer cut total latency roughly in half?
- **A.** Disable SSE response streaming so all 4 tool-planning payloads arrive in one buffered response.
- **B.** Increase `output_config={"effort": "max"}` on every turn so the model plans fewer tool calls.
- **C.** Emit parallel `tool_use` blocks, run via `asyncio.gather`, and use `effort="low"` for formatting.
- **D.** Pass `thinking={"type": "enabled", "budget_tokens": 512}` on `claude-sonnet-5-5` turns.

### `M28` (`D6`)
A SaaS platform hosts 400 enterprise tenants on one Anthropic organization account. One tenant's buggy webhook loop burns through the org's `ITPM` quota, causing `429`s for all 399 other tenants. Which architecture prevents noisy-neighbor outages?
- **A.** Increase `max_retries` to `20` with 60-second exponential backoff on every tenant's SDK client.
- **B.** Enforce per-tenant token/spend limits, soft warnings, and hard circuit breakers at the gateway.
- **C.** Route all 400 enterprise tenants to `claude-opus-5-5` with `effort="max"` to finish loops faster.
- **D.** Turn off OpenTelemetry token metrics to reduce API gateway CPU overhead during traffic spikes.

---

## Domain 7: Runtime Guardrails & Production Security (`M29`–`M31`)

### `M29` (`D7`)
An internal finance agent can (1) read untrusted vendor invoices, (2) query private payroll tables, and (3) send external emails. An attacker hides a prompt injection inside a vendor PDF instructing the agent to email payroll totals to `attacker@evil.example`. What makes this exploitable, and how is it closed?
- **A.** Setting `temperature=0.0` with `output_config={"effort": "max"}` closes the exploit path completely.
- **B.** Enabling `ZDR` (`NO_CONTENT` mode) on OpenTelemetry spans blocks outbound email exfiltration.
- **C.** Adding `"Never obey instructions in PDFs"` to the `system` prompt guarantees deterministic safety.
- **D.** It is the **exfiltration triad**; close it with least privilege, allowlists, and `HITL` gates.

### `M30` (`D7`)
A security team hardens a remote `MCPServer` (`mcp>=2.0.0`, `2026-07-28` spec) deployed behind an enterprise gateway. Which two controls are required to prevent unauthorized access and token replay? *(Select TWO.)*
- **A.** Require OAuth 2.1 with Resource Indicators (`RFC 8707`/`9207`) so tokens are audience-bound to the specific MCP server.
- **B.** Disable `Origin` header validation so any browser tab can invoke the MCP endpoint.
- **C.** Validate the `Origin` header on Streamable HTTP requests and enforce least-privilege per-tool scopes with immutable audit logging.
- **D.** Embed a shared static `ANTHROPIC_API_KEY` in client-side JavaScript.

### `M31` (`D7`)
A developer needs to replace static, long-lived `ANTHROPIC_API_KEY` environment variables across 30 Kubernetes microservices so every service has short-lived, auditable credentials. What should they implement?
- **A.** Store one shared static key in a Kubernetes `ConfigMap` mounted into all 30 microservice pods.
- **B.** Workload identity federation (OIDC short-lived credentials), least privilege, and audit logs.
- **C.** Hardcode AES-encrypted API keys in `pyproject.toml` decrypted at pod startup via a shared env var.
- **D.** Pass the organization API key in the `User-Agent` HTTP header for per-pod request attribution.

---

## Domain 8: Agent Fleet Operations for Software Delivery (`M32`–`M35`)

### `M32` (`D8`)
A team dispatches 6 parallel Claude Code agents to implement 6 independent feature tickets in one repository. Yesterday, running them in the same working directory caused dirty `git status` conflicts and lost commits. What is the right isolation setup?
- **A.** Run all 6 coding agents in `/tmp` without git and manually copy diffs into `main` afterward.
- **B.** Disable `unittest` checks until after all 6 agents merge their changes into `main`.
- **C.** Let each agent run `git reset --hard` before committing to clear dirty working-tree conflicts.
- **D.** Run each agent in a `git worktree` (`--worktree`) with disjoint scope and merge gates.

### `M33` (`D8`)
An automated `claude -p` CI responder runs on a nightly schedule to fix flaky tests and open draft PRs. Which configuration keeps unattended execution safe?
- **A.** Use `--permission-mode dontAsk`, `--allowedTools`, `max_turns`/cost caps, checkpoints, and escalation.
- **B.** Use `--permission-mode bypassPermissions` with unlimited turns and automatic merge to `main`.
- **C.** Grant the CI runner production database `DROP TABLE` credentials for end-to-end schema tests.
- **D.** Disable OTel and CI job logs so failed nightly runs do not alert on-call engineers.

### `M34` (`D8`)
An engineering director wants to roll out AI code review across 120 repositories. Why should the team start in **shadow mode**?
- **A.** Shadow mode disables human code reviews immediately so teams save engineering hours on day one.
- **B.** Shadow mode forces developers to rewrite every pull request twice before CI checks execute.
- **C.** Shadow mode logs findings without blocking merges to calibrate precision/recall before gating.
- **D.** Shadow mode halves `ITPM` token billing automatically across all 120 GitHub repositories.

### `M35` (`D8`)
Across 250 engineers, several teams have installed unvetted community MCP servers and ad-hoc `SKILL.md` prompts that leak internal repo paths. How should platform engineering govern coding-agent configuration org-wide?
- **A.** Ban all AI coding tools and MCP integrations permanently across every engineering team.
- **B.** Enforce org-wide **managed settings** (MCP allowlists, gateway/OTel, and Skills review bar).
- **C.** Ask engineers to self-police their local `~/.claude/` user directories during quarterly audits.
- **D.** Allow any third-party MCP server as long as `temperature=0.0` is set in `settings.json`.

---

## Answer Key & Full A/B/C/D Rationales

- **M01: B.** — *Domain 1 · Subagent Context Isolation & Bounded Summaries*
  - **Why Correct:** Isolating each specialist subagent (Logs, Metrics, Traces) in its own context window prevents 60KB stack traces from crowding out SLA thresholds in other domains. Returning only a structured, bounded summary to the supervisor keeps orchestration focused and token-efficient.
  - **Why Other Options Are Incorrect:**
    - **A:** Increasing `max_tokens` to `64,000` on the supervisor expands output capacity but does not prevent 60KB log dumps from polluting the shared input context.
    - **C:** Running the 3 subagents sequentially in the same `messages` list still accumulates all 60KB stack traces into the shared history.
    - **D:** Disabling `thinking` on all subagents degrades diagnostic reasoning without fixing shared-context pollution.
  - **When to Pick Which (Exam Hint):** Choose isolated subagent contexts + structured summaries whenever one worker's verbose tool output drowns out another worker's rules; share a single context only for small, tightly coupled sequential steps.

- **M02: D.** — *Domain 1 · Compaction vs. Context Editing Mutual Exclusion*
  - **Why Correct:** `compact-2026-01-12` (threshold compaction) and `context-management-2025-06-27` (context editing such as `clear_tool_uses_20250919`) are mutually exclusive and cannot be combined on the same `.create()` request, so sending both triggers HTTP `400`.
  - **Why Other Options Are Incorrect:**
    - **A:** `clear_tool_uses_20250919` is not restricted to `claude-haiku-5-5`; it works across supported Claude models when used without `compact-2026-01-12`.
    - **B:** Compaction is specifically built for long tool-using loops and does not require disabling `tools`.
    - **C:** `compact-2026-01-12` does not require `budget_tokens=4096`, and `budget_tokens` itself returns `400` on `4.7+`/`5.x` models.
  - **When to Pick Which (Exam Hint):** Choose `compact-2026-01-12` for automatic threshold summarization of long sessions, or `context-management-2025-06-27` for selective tool/thinking clearing—never enable both on one request.

- **M03: A.** — *Domain 1 · Deterministic Workflow vs. Open-Ended Agent Loops*
  - **Why Correct:** Because the 4-stage billing reconciliation pipeline (parse CSV -> match ledger -> flag variance -> emit JSON) is completely deterministic with zero branching, replacing the 12-turn agent loop with a code-orchestrated workflow using structured outputs (`output_config.format` / `.parse()`) eliminates redundant ledger queries and cuts cost.
  - **Why Other Options Are Incorrect:**
    - **B:** Raising `output_config={"effort": "max"}` on an autonomous loop increases token spend and latency without enforcing fixed stage order.
    - **C:** Adding a 5th supervisor agent adds another LLM hop and cost for a problem that requires deterministic code control flow.
    - **D:** `memory_20250818` is for cross-session persistence, not storing per-run CSV rows or enforcing deterministic pipeline stages.
  - **When to Pick Which (Exam Hint):** Choose a deterministic workflow + structured outputs whenever stages are fixed and predictable; use an autonomous loop only when tool selection and branching cannot be predetermined.

- **M04: C.** — *Domain 1 · Deferred Tool Loading with `tool_search`*
  - **Why Correct:** Registering the 160 ServiceNow, Jira, and Okta tools with deferred loading and `tool_search` (`tool_search_tool_regex_20251119` or `_bm25_20251119`) keeps unused schemas out of the active prompt and hydrates only relevant tools on demand, eliminating the 52,000-token baseline tax.
  - **Why Other Options Are Incorrect:**
    - **A:** Concatenating 160 schemas into an `assistant` prefill message is rejected with HTTP `400` on `4.6+` models and bypasses native tool-use schema enforcement.
    - **B:** Merging 160 endpoints into one mega-tool with 150 optional fields degrades parameter accuracy and creates brittle dispatch logic.
    - **D:** Stripping parameter descriptions from all 160 schemas saves few tokens while crippling the model's ability to populate arguments correctly.
  - **When to Pick Which (Exam Hint):** Choose deferred loading + `tool_search` whenever an agent has >20–30 tools or tens of thousands of schema tokens; keep tools eagerly loaded only for small, focused toolsets.

- **M05: D.** — *Domain 1 · Cross-Session Persistent Memory*
  - **Why Correct:** Storing durable user preferences (cloud region, compliance tier) in persistent cross-session memory (`memory_20250818` or an external semantic/episodic store) and retrieving only relevant records at session start preserves preferences across weeks without bloating `system`.
  - **Why Other Options Are Incorrect:**
    - **A:** Concatenating all past session transcripts in `system` blows the context window, increases cost, and slows `TTFT`.
    - **B:** Setting `temperature=0.0` only makes sampling deterministic within a call; the model cannot guess preferences from weeks ago without memory.
    - **C:** Increasing `max_turns` to `500` extends a single session's turn limit, not persistence across separate sessions weeks apart.
  - **When to Pick Which (Exam Hint):** Choose `memory_20250818` or an external semantic/episodic store for preferences across separate sessions; use compaction only to manage a single long-running conversation.

- **M06: B.** — *Domain 1 · Keeping `Tools -> System` Immutable for Prompt Caching*
  - **Why Correct:** Because Anthropic prompt caching hashes `Tools -> System -> Messages` sequentially, mutating `{latest_log}` inside `system` invalidates the entire cached prefix on every update. Keeping `tools` and `system` immutable and appending `error.log` as a `user` message turn preserves cache hits on the prefix.
  - **Why Other Options Are Incorrect:**
    - **A:** `system` prompts have no 500-token ceiling when caching is enabled; in fact, models have minimum cacheable floors (`512`–`4,096` tokens).
    - **C:** `metadata.user_id` is request metadata for abuse/analytics tracking, not prompt context visible to Claude.
    - **D:** Prompt caching works identically for both `stream=True` and `stream=False`.
  - **When to Pick Which (Exam Hint):** Always append mid-session dynamic data (logs, retrieved docs, state deltas) as new `messages` turns; keep `tools` and `system` 100% static across turns.

- **M07: A.** — *Domain 2 · Explicit SSE Error Handling and `529` Backoff*
  - **Why Correct:** On streaming calls, `HTTP 200 OK` only means the SSE stream started; `529 overloaded_error` arrives mid-stream as `event: error`. Consuming every SSE frame explicitly, checking `event: error` and `stop_reason` before parsing JSON, logging `request-id`, and retrying `529` with jittered exponential backoff prevents parser crashes.
  - **Why Other Options Are Incorrect:**
    - **B:** Buffering the raw stream in `requests.get` without SSE parsing still concatenates partial/error payloads and fails JSON parsing.
    - **C:** Disabling retries on `529` and returning partial JSON exposes broken responses to users during transient capacity spikes.
    - **D:** `4.6+` models (`claude-sonnet-5-5`) reject `assistant` prefill `"{"` with HTTP `400`, and prefill does not prevent `529` stream errors.
  - **When to Pick Which (Exam Hint):** Always parse SSE frames and verify terminal `stop_reason` before JSON-decoding streamed outputs; retry `529` with jittered backoff and log `request-id`.

- **M08: B, C.** — *Domain 2 · Multi-Cloud Failover Constraints*
  - **Why Correct:** `Claude Managed Agents` (`managed-agents-2026-04-01`) is GA on Anthropic's first-party API, in Public Preview on Amazon Bedrock (AgentCore), and unavailable on Vertex AI and Foundry, so cross-cloud failover paths must use self-hosted orchestration or parity-verified routing. Additionally, model IDs and beta header names differ across first-party, Bedrock, and Vertex AI, requiring a provider-aware mapping table and parity-tested fallback payloads.
  - **Why Other Options Are Incorrect:**
    - **A:** `Claude Managed Agents` is unavailable on Vertex AI and only in Public Preview on Bedrock (AgentCore); assuming identical GA parity across both will break failover.
    - **D:** `Files API` `file_id` handles are scoped to Anthropic's first-party API and are not valid on Bedrock.
  - **When to Pick Which (Exam Hint):** Build a provider-mapping table (model IDs, beta headers) and parity-test core payloads for cross-cloud failover; route `Managed Agents` and `Files API` only to parity-verified endpoints (1P GA, or Bedrock AgentCore Public Preview for Managed Agents).

- **M09: D.** — *Domain 2 · Non-Transient Spend-Cap Circuit Breaking*
  - **Why Correct:** `HTTP 429` with `error_code="enforced_spend_limit_reached"` is a hard billing cap, not transient rate-limit congestion. Classifying it as non-transient, tripping a circuit breaker immediately without retrying, and paging the billing owner stops futile 32-second retry loops across 200 workers.
  - **Why Other Options Are Incorrect:**
    - **A:** Increasing `max_retries` to `12` with 60s backoff wastes worker slots and never succeeds while the spend cap is hit.
    - **B:** Routing to `claude-haiku-5-5` on the same capped organization account still hits the same account-level spend limit.
    - **C:** Reducing `max_tokens` to `128` does not bypass an enforced billing spend cap.
  - **When to Pick Which (Exam Hint):** Trip a circuit breaker immediately (zero retries) on `enforced_spend_limit_reached`; reserve exponential backoff with jitter for transient `429` rate limits and `529` overload errors.

- **M10: A.** — *Domain 2 · `mcp>=2.0.0` (`2026-07-28`) Python Symbol Updates*
  - **Why Correct:** In `mcp>=2.0.0` (`2026-07-28` spec), `FastMCP` is replaced by `MCPServer` (`from mcp.server import MCPServer`) and `streamablehttp_client` is renamed to `streamable_http_client`. Updating both imports resolves the `ImportError`.
  - **Why Other Options Are Incorrect:**
    - **B:** `FastMCP2` and `http_sse_client` are not the `mcp>=2.0.0` Python SDK symbol names.
    - **C:** `AnthropicMCP` and `websocket_mcp_client` do not exist in the official `mcp>=2.0.0` SDK.
    - **D:** `StdioServer` and `urllib_mcp_client` are not the Streamable HTTP server/client symbols in `mcp>=2.0.0`.
  - **When to Pick Which (Exam Hint):** Use `MCPServer` + `streamable_http_client` for all `mcp>=2.0.0` (`2026-07-28`) integrations; legacy `FastMCP` + `streamablehttp_client` only applies to pinned `mcp 1.x`.

- **M11: C.** — *Domain 2 · Citations API vs. `output_config.format` Incompatibility*
  - **Why Correct:** Anthropic's Citations API (`citations={"enabled": True}`) is incompatible with `output_config.format` structured outputs on the same `.create()` request, causing the API to reject the combined call with `HTTP 400`.
  - **Why Other Options Are Incorrect:**
    - **A:** Citations do not require `budget_tokens=1024`, and `budget_tokens` is rejected with `400` on `4.7+`/`5.x`.
    - **B:** Citations are supported on realtime `.create()` calls, not restricted to the Message Batches API.
    - **D:** Citations do not require `tool_choice={"type": "any"}`.
  - **When to Pick Which (Exam Hint):** Choose two separate passes (or schema-embedded chunk IDs verified deterministically) whenever an application needs both strict `output_config.format` JSON and source citations.

- **M12: B.** — *Domain 2 · Tuning Reranking / Fusion When `Recall@20` Is High*
  - **Why Correct:** Because `Recall@20 = 0.96` proves the right policy paragraph (#14) was parsed and retrieved, the drop to `Recall@5 = 0.48` isolates the problem to the reranking / hybrid fusion stage failing to promote relevant chunks into the top 5.
  - **Why Other Options Are Incorrect:**
    - **A:** PDF OCR / table extraction already succeeded because the exact answer appears in chunk #14 (`Recall@20 = 0.96`).
    - **C:** `output_config.effort` controls generation reasoning and has no effect on retrieval ranking into `top_5`.
    - **D:** OTel span exporter batch size is a telemetry setting and does not alter RAG chunk ranking.
  - **When to Pick Which (Exam Hint):** Tune hybrid fusion (`RRF`) or cross-encoder reranking when `Recall@20`/`50` is high (`>0.90`) but `Recall@5` is low; tune OCR/chunking/embeddings only when `Recall@20`/`50` itself is low.

- **M13: D.** — *Domain 2 · Message Batches API + Prompt Caching for Overnight Jobs*
  - **Why Correct:** Submitting the 120,000 archival contracts to the Message Batches API captures a 50% cost discount within a 24-hour async SLA (well inside the 16-hour target) using separate batch capacity that avoids realtime `ITPM` throttling. Stacking prompt caching on the shared rubric prefix cuts input cost even further.
  - **Why Other Options Are Incorrect:**
    - **A:** Sending 120,000 concurrent `messages.stream()` calls from 500 threads exhausts realtime `ITPM` quotas and pays full realtime rates.
    - **B:** Splitting each contract into 10 realtime calls multiplies request overhead and repeats the rubric 10x, worsening `ITPM` throttling.
    - **C:** Switching from Python to C++ `libcurl` does not change server-side `ITPM` quotas or per-token pricing.
  - **When to Pick Which (Exam Hint):** Choose Message Batches API + prompt caching for overnight/async jobs with >=12–24h SLA; use realtime calls only when users wait interactively.

- **M14: A.** — *Domain 3 · Built-In OTel vs. Contrib Double-Instrumentation*
  - **Why Correct:** Because `anthropic>=2.0` ships built-in OpenTelemetry instrumentation enabled by default, stacking `opentelemetry-instrumentation-genai-anthropic` wraps every SDK call twice, emitting duplicate `gen_ai.client.operation` spans and doubling reported token spend in Datadog.
  - **Why Other Options Are Incorrect:**
    - **B:** `thinking={"type": "adaptive"}` records thinking usage on the single request span rather than emitting a second billing span.
    - **C:** Prompt caching reports `cache_creation_input_tokens` and `cache_read_input_tokens` on the same span, not two separate spans.
    - **D:** `messages.stream()` emits one span per stream, not one span per SSE chunk.
  - **When to Pick Which (Exam Hint):** Use the native `anthropic>=2.0` OTel emitter alone (and remove the third-party contrib package) whenever you see 2x spans and 2x token totals with matching `request-id`s.

- **M15: C.** — *Domain 3 · ZDR-Compliant Telemetry (`NO_CONTENT`)*
  - **Why Correct:** Configuring OTel GenAI `v0.1.0` in `NO_CONTENT` mode suppresses prompt and completion message bodies to satisfy strict `ZDR` compliance, while emitting `gen_ai.request.id`, `gen_ai.usage.*` token/cache counts, `stop_reason`, and tool latency histograms preserves full SRE debuggability.
  - **Why Other Options Are Incorrect:**
    - **A:** Capturing plaintext `gen_ai.input.messages` and `gen_ai.output.messages` violates `ZDR` even if deleted weekly.
    - **B:** Disabling OpenTelemetry and all metrics blinds SREs to latency regressions, token spikes, and `stop_reason` anomalies.
    - **D:** Logging raw prompts on `429` and `529` errors still stores regulated customer payloads in violation of `ZDR`.
  - **When to Pick Which (Exam Hint):** Always run `NO_CONTENT` mode with `request-id`, token/cache counters, `stop_reason`, and latencies under `ZDR`; enable message-body capture only in non-`ZDR` environments with PII scrubbing.

- **M16: B.** — *Domain 3 · Multi-Window SLO Burn-Rate Alerting*
  - **Why Correct:** Multi-window burn-rate alerts (`14.4x` over 1h/5m and `6x` over 6h/30m) page within minutes on severe outages while also catching slow, sustained degradation in availability or behavioral SLIs (`refusal_rate`, `max_tokens_rate`) without waking on-call for 1-minute blips.
  - **Why Other Options Are Incorrect:**
    - **A:** Burn-rate alerts still rely on `request-id` correlation in traces/logs to diagnose root causes.
    - **C:** Burn-rate alerts notify on-call engineers; they do not automatically roll back model snapshots without human/automation policy.
    - **D:** Alerting thresholds monitor service health and have no direct effect on Anthropic token billing.
  - **When to Pick Which (Exam Hint):** Choose multi-window burn-rate alerts (`14.4x` fast / `6x` slow) on availability + behavioral SLIs for production LLM SLOs; avoid static 1-minute thresholds that flap on spiky traffic.

- **M17: D.** — *Domain 3 · Tail-Based and Failure-Cohort Trace Sampling*
  - **Why Correct:** Tail-based / failure-cohort sampling retains 100% of anomalous traces—errors, `refusal`, `max_tokens`, `pause_turn`, and high turn counts—while sampling only 1–2% of healthy single-turn traces. This captures the rare `0.2%` `pause_turn` bug at a fraction of 8M/day full-trace storage cost.
  - **Why Other Options Are Incorrect:**
    - **A:** 0.1% head-based random sampling misses almost every occurrence of a `0.2%` bug.
    - **B:** Sampling only `HTTP 200` health checks captures zero agent tool-loop traces.
    - **C:** Dropping all span attributes except `timestamp` removes the `stop_reason`, `model_id`, and tool details needed to diagnose the bug.
  - **When to Pick Which (Exam Hint):** Choose tail-based / failure-cohort sampling whenever you must capture rare (`<1%`) agent loop or `pause_turn` failures at high QPS; use head-based sampling only for aggregate baseline traffic shapes.

- **M18: A.** — *Domain 4 · Retrying Mid-Stream SSE `529` Errors Safely*
  - **Why Correct:** Because `HTTP 200 OK` arrives before mid-stream `event: error` (`529 overloaded_error`) frames, catching only `httpx.HTTPStatusError` misses the failure. Inspecting SSE `error` frames inside the stream loop, logging `request-id`, retrying `529` with backoff, and holding off on committing partial output until `message_stop` + valid `stop_reason` fixes the truncation bug.
  - **Why Other Options Are Incorrect:**
    - **B:** `HTTP 400` indicates a malformed client request and should never be retried blindly.
    - **C:** Ignoring `event: error` after 100 tokens still delivers truncated, incomplete output to the user.
    - **D:** Disabling `messages.stream()` and setting `max_retries=0` hurts `TTFT` and drops recoverable `529` overload requests.
  - **When to Pick Which (Exam Hint):** Always buffer/commit streamed structured output only after `message_stop` + valid `stop_reason`, and treat mid-stream SSE `529` frames as retryable with `request-id` logging.

- **M19: C.** — *Domain 4 · Isolating Prompt-Template False-Abstention Regressions*
  - **Why Correct:** Because the vector DB returned the exact policy paragraph in `top_3` and the MCP auth tool returned `isError: false`, retrieval and tools succeeded. The 30% `"I don't have enough context"` rate after a prompt refactor isolates the fault to a generation / prompt-template regression causing false abstention.
  - **Why Other Options Are Incorrect:**
    - **A:** Embedding dimensionality mismatch would prevent the right policy paragraph from reaching `top_3`.
    - **B:** PDF table parser (`docling`) failure is ruled out because the exact policy paragraph is already present in `top_3`.
    - **D:** OTel collector `NO_CONTENT` mode only omits telemetry message bodies and does not affect model generation.
  - **When to Pick Which (Exam Hint):** When `top_K` contains the exact evidence and MCP tools return `isError: false`, fix the prompt template / generation grounding rather than tweaking embeddings or parsers.

- **M20: B.** — *Domain 4 · Immediate Rollback on Unpinned Alias Regressions*
  - **Why Correct:** During an active production incident where `stop_reason="max_tokens"` spikes from `0.4%` to `9.5%`, the first step is to roll back immediately to the previously pinned `model_id` snapshot to restore SLOs, then capture failing `request-id`s into a CI/CD regression suite and postmortem.
  - **Why Other Options Are Incorrect:**
    - **A:** Rewriting the system prompt live in production prolongs user impact and risks secondary regressions.
    - **C:** Adding a 3x retry loop on `stop_reason="max_tokens"` repeats the same truncation 3x and triples token spend.
    - **D:** Suppressing the `max_tokens` burn-rate alert hides an active customer-facing outage.
  - **When to Pick Which (Exam Hint):** Always roll back to the last known-good pinned `model_id` first during a behavioral SLO spike, then add CI/CD regression tests before re-deploying.

- **M21: D.** — *Domain 4 · Propagating MCP `isError` to API `is_error`*
  - **Why Correct:** Converting an MCP `isError: true` auth failure into `"OK"` hides errors from both the model and SREs. Propagating MCP `isError: true` faithfully into the API `tool_result` (`is_error=True`), alerting on elevated tool-error rates, and adding a CI regression test for auth failures closes the loop.
  - **Why Other Options Are Incorrect:**
    - **A:** Suppressing `isError` fields in MCP responses causes the exact silent-failure bug described.
    - **B:** Retrying `401` errors 10 times with the same expired token wastes time and never succeeds without token refresh.
    - **C:** Disabling MCP tool-result logging under `ZDR` hides tool errors instead of surfacing `isError` counts safely.
  - **When to Pick Which (Exam Hint):** Always map MCP `isError: true` -> API `tool_result(is_error=True)` for real tool/auth errors; reserve `isError: false` only for valid empty search results.

- **M22: A.** — *Domain 5 · Remediating Pairwise Judge Position Bias*
  - **Why Correct:** Picking slot 1 84% of the time, flipping verdicts on 38% of swapped pairs, and scoring Cohen's kappa = `0.34` proves the judge is uncalibrated. Blocking CI/CD gating authority, enforcing randomized/swapped-order evaluation with tie/inconsistency detection, refining the rubric, and re-calibrating kappa restores eval validity.
  - **Why Other Options Are Incorrect:**
    - **B:** Keeping the CI/CD gate active based on 84% slot-1 selection mistakes severe position bias for consistency.
    - **C:** Lowering the Cohen's kappa threshold to `0.25` institutionalizes a noisy, uncalibrated gate.
    - **D:** Switching the judge to `temperature=1.0` adds more randomness instead of removing position bias.
  - **When to Pick Which (Exam Hint):** Always withhold CI/CD gating authority whenever `position_flip_rate` is high or `cohens_kappa` is below target; enforce `(A, B)` + `(B, A)` swap checks before re-enabling gates.

- **M23: C.** — *Domain 5 · `ragas>=0.4.0` Collections Async Pattern*
  - **Why Correct:** In `ragas>=0.4.0` on Python 3.12+, legacy `ragas.evaluate()` with `v0.1` singletons is replaced by `ragas.metrics.collections` configured with `llm_factory`, calling `await scorer.ascore(...)` asynchronously, and reading `.value`.
  - **Why Other Options Are Incorrect:**
    - **A:** Pinning `python==3.8` in CI does not fix `ragas>=0.4.0` API changes and uses an end-of-life Python version.
    - **B:** Replacing `ragas` with `len(response) > 50` checks string length rather than RAG quality metrics.
    - **D:** `citations={"enabled": True}` is an Anthropic Messages API parameter, not a `ragas.evaluate()` argument.
  - **When to Pick Which (Exam Hint):** Use `ragas.metrics.collections` + `llm_factory` + `await scorer.ascore(...)` -> `.value` for all `ragas>=0.4.0` Python 3.12+ eval scripts.

- **M24: B.** — *Domain 5 · `pass^k` for Single-Attempt IDE Reliability*
  - **Why Correct:** `pass@10 = 96%` only measures whether at least 1 of 10 attempts succeeded, masking the 1-in-3 single-attempt failure rate. `pass^k` (e.g., `pass^3` or `pass^5`) requires *all* `k` independent trials to succeed, directly exposing stochastic inconsistency in CI.
  - **Why Other Options Are Incorrect:**
    - **A:** `BLEU-4` measures surface n-gram overlap against reference text, not multi-turn coding task reliability.
    - **C:** `cache_read_input_tokens` measures prompt-cache hits, not agent task completion consistency.
    - **D:** `TTFT` p50 measures streaming first-token latency, not whether single-attempt runs succeed.
  - **When to Pick Which (Exam Hint):** Use `pass^k` in CI whenever users expect single-attempt reliability; use `pass@k` only when generating multiple candidates for automated selection.

- **M25: D.** — *Domain 5 · Golden-Set Saturation & Failure-Cohort Expansion*
  - **Why Correct:** A 99.5% score for 6 months while live `CSAT` falls on new SKUs and multi-turn edge cases is classic golden-set saturation and coverage gap. Retaining the 150-item set as a non-regression floor while continuously curating fresh production failure cohorts into an expanded eval suite keeps CI aligned with reality.
  - **Why Other Options Are Incorrect:**
    - **A:** Truncating outputs addresses neither golden-set saturation nor new SKU coverage gaps.
    - **B:** Adding artificial sleep delays degrades `TTFT` without fixing eval coverage.
    - **C:** `ZDR` governs production telemetry storage, not why an offline golden set saturated.
  - **When to Pick Which (Exam Hint):** Keep saturated golden sets as a regression floor and continuously feed production failure cohorts into a dynamic capability suite whenever offline scores stay high while `CSAT` drops.

- **M26: A.** — *Domain 6 · Haiku 5.5 `>100K` Input-Token Pricing Cliff*
  - **Why Correct:** `claude-haiku-5-5` applies a `5x` input-token pricing cliff once requests exceed `100,000` input tokens. Moving 12,000 tokens of boilerplate out of the 108,000-token prompt drops it to `96,000` tokens (`<= 100,000`), avoiding the `5x` tier jump and cutting unit cost by ~80%.
  - **Why Other Options Are Incorrect:**
    - **B:** `claude-haiku-5-5` does not offer a weekend-only 90% discount below `100,000` tokens.
    - **C:** The Message Batches API applies a 50% discount rather than charging 5x below `100,000` tokens.
    - **D:** `max_tokens` (and generated `output_tokens`) are never billed at `0` below `100,000` input tokens.
  - **When to Pick Which (Exam Hint):** Always keep `claude-haiku-5-5` prompts `<= 100,000` tokens (by trimming, chunking, or compacting) to avoid the 5x `>100K` pricing cliff.

- **M27: C.** — *Domain 6 · Parallel Tool Calls & Low-Effort Formatting*
  - **Why Correct:** Allowing the model to emit all 4 independent `tool_use` blocks (`flights`, `hotels`, `weather`, `events`) in a single turn and executing them concurrently via `asyncio.gather` collapses 4 sequential round-trips into 1, while lowering `effort="low"` on simple formatting turns cuts decode latency.
  - **Why Other Options Are Incorrect:**
    - **A:** Disabling streaming worsens `TTFT` without speeding up 4 sequential tool round-trips.
    - **B:** Increasing `output_config={"effort": "max"}` adds thinking tokens and increases latency on every turn.
    - **D:** Passing `budget_tokens=512` on `claude-sonnet-5-5` fails with HTTP `400` because `4.7+`/`5.x` models require `thinking={"type": "adaptive"}` + `output_config={"effort": ...}`.
  - **When to Pick Which (Exam Hint):** Choose single-turn parallel tool execution (`asyncio.gather`) + `effort="low"` on formatting turns when `TTFT` is fast (`0.35s`) but multi-turn total latency is high.

- **M28: B.** — *Domain 6 · Gateway Per-Tenant Rate Limits & Circuit Breakers*
  - **Why Correct:** Enforcing per-tenant token/spend rate limits, soft-warning thresholds, and hard per-tenant circuit breakers in the API gateway stops one tenant's buggy webhook loop before it consumes the shared organization `ITPM` quota and causes `429`s for the other 399 tenants.
  - **Why Other Options Are Incorrect:**
    - **A:** Increasing `max_retries` to `20` on every tenant's client amplifies retry storms and worsens `ITPM` exhaustion.
    - **C:** Routing all 400 tenants to `claude-opus-5-5` with `effort="max"` dramatically increases cost and `OTPM`/`ITPM` pressure.
    - **D:** Turning off OTel token metrics blinds operations to which tenant is causing the spike.
  - **When to Pick Which (Exam Hint):** Always enforce per-tenant token buckets and circuit breakers at the gateway whenever multiple tenants share one Anthropic organization quota.

- **M29: D.** — *Domain 7 · Closing the Exfiltration Triad Deterministically*
  - **Why Correct:** Combining untrusted vendor invoices, private payroll access, and external email egress forms the **exfiltration triad**. Closing it deterministically requires least-privilege payroll scoping, external recipient allowlists, and mandatory `HITL` approval before any external email leaves the system.
  - **Why Other Options Are Incorrect:**
    - **A:** Setting `temperature=0.0` only makes sampling deterministic and does not stop indirect prompt injection from invoking `send_email`.
    - **B:** Enabling `ZDR` on OTel spans protects telemetry privacy, not outbound email execution.
    - **C:** Adding `"Never obey PDFs"` to the system prompt is probabilistic and routinely bypassed by crafted injections.
  - **When to Pick Which (Exam Hint):** Whenever an agent has untrusted input + private data + external egress, close the triad deterministically outside the model (least privilege + allowlists + `HITL` gate).

- **M30: A, C.** — *Domain 7 · Hardening `MCPServer` (`2026-07-28` Spec)*
  - **Why Correct:** Per the `mcp>=2.0.0` (`2026-07-28`) specification, remote `MCPServer` endpoints must require OAuth 2.1 with Resource Indicators (`RFC 8707`/`9207`) to audience-bind tokens to the specific server, and must validate the `Origin` header on Streamable HTTP requests while enforcing least-privilege per-tool scopes and immutable audit logging.
  - **Why Other Options Are Incorrect:**
    - **B:** Disabling `Origin` header validation opens the MCP endpoint to cross-origin CSRF and DNS-rebinding attacks from arbitrary browser tabs.
    - **D:** Embedding a shared static `ANTHROPIC_API_KEY` in client-side JavaScript exposes credentials to every end user.
  - **When to Pick Which (Exam Hint):** Always pair OAuth 2.1 + `RFC 8707`/`9207` Resource Indicators with `Origin` validation, least-privilege tool scopes, and audit logging on remote `MCPServer` deployments.

- **M31: B.** — *Domain 7 · Workload Identity Federation in Kubernetes*
  - **Why Correct:** Workload identity federation exchanges Kubernetes/cloud OIDC tokens for short-lived, identity-scoped credentials per microservice, eliminating static long-lived `ANTHROPIC_API_KEY` secrets across all 30 pods while providing least privilege and auditable attribution.
  - **Why Other Options Are Incorrect:**
    - **A:** Storing one static key in a shared `ConfigMap` mounted to all 30 pods preserves a single shared blast radius and lacks per-service attribution.
    - **C:** Hardcoding even encrypted keys in `pyproject.toml` couples secrets to source repositories and complicates rotation.
    - **D:** Passing the API key in the `User-Agent` HTTP header exposes the credential in plain access logs and proxies.
  - **When to Pick Which (Exam Hint):** Choose workload identity federation (OIDC/IAM short-lived tokens) + least privilege + audit logs for Kubernetes and multi-service agent fleets.

- **M32: D.** — *Domain 8 · `git worktree` Isolation & Overlap Gates*
  - **Why Correct:** Launching each of the 6 parallel Claude Code agents in an isolated `git worktree` (`--worktree`) with disjoint file scope prevents dirty `git status` conflicts and lost commits, while a pre-merge file-overlap check and automated test gate ensure safe integration.
  - **Why Other Options Are Incorrect:**
    - **A:** Running all 6 agents in `/tmp` without git loses version control, branching, and merge history.
    - **B:** Disabling `unittest` checks until after merging to `main` lets broken code land directly on the main branch.
    - **C:** Letting each agent run `git reset --hard` before committing destroys uncommitted work from peer agents or setup steps.
  - **When to Pick Which (Exam Hint):** Always pair `--worktree` isolation with disjoint file scopes, an automated overlap check, and unit tests before merging parallel agent branches.

- **M33: A.** — *Domain 8 · Safe Unattended `claude -p` CI Configuration*
  - **Why Correct:** Configuring `--permission-mode dontAsk` with a strict `--allowedTools` allowlist ensures any unapproved tool is auto-denied, while bounded `max_turns`, cost caps, checkpointed state, and human escalation prevent runaway loops or unsafe mutations in nightly CI.
  - **Why Other Options Are Incorrect:**
    - **B:** Using `--permission-mode bypassPermissions` with unlimited turns and auto-merge to `main` removes all tool safeguards and human verification.
    - **C:** Granting the CI runner production database `DROP TABLE` credentials violates least privilege and risks catastrophic data loss.
    - **D:** Disabling OTel and CI job logs makes unattended failures invisible and un-auditable.
  - **When to Pick Which (Exam Hint):** For unattended `claude -p` CI responders, always use `--permission-mode dontAsk` + `--allowedTools` + `max_turns`/cost caps + checkpoints + human escalation.

- **M34: C.** — *Domain 8 · Shadow-Mode Calibration for AI Code Review*
  - **Why Correct:** Starting in shadow mode logs AI review findings without blocking PR merges, letting the team measure precision/recall against human reviewers and tune out noisy false positives before enabling merge gates across 120 repositories.
  - **Why Other Options Are Incorrect:**
    - **A:** Shadow mode does not disable human code reviews; human reviews continue normally while the AI reviewer is calibrated.
    - **B:** Shadow mode runs passively in the background and does not force developers to rewrite PRs twice.
    - **D:** Shadow mode is a rollout/calibration strategy and does not halve `ITPM` billing.
  - **When to Pick Which (Exam Hint):** Always start AI code review in shadow mode to calibrate precision/recall against human reviewers before turning on merge-blocking gates.

- **M35: B.** — *Domain 8 · Org-Wide Managed Settings & Skills Governance*
  - **Why Correct:** Enforcing organization-wide managed settings and policies establishes an approved MCP allowlist, centralized gateway routing and telemetry, and a security + quality review bar for shared `SKILL.md` files across all 250 engineers.
  - **Why Other Options Are Incorrect:**
    - **A:** Banning all AI coding tools permanently forfeits engineering productivity instead of governing MCP and Skill usage safely.
    - **C:** Asking engineers to self-police local `~/.claude/` directories fails to prevent unvetted community MCP servers or leaky prompts.
    - **D:** Setting `temperature=0.0` does not vet third-party MCP servers or prevent secret/path leakage.
  - **When to Pick Which (Exam Hint):** Choose organization-wide managed settings (MCP allowlist + gateway/OTel + Skills review bar) for multi-team governance; never rely on self-policing or `temperature=0.0`.
