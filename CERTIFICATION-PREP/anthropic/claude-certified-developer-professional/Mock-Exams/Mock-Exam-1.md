# `CCDV-P` Mock Exam 1 (`35` Items · `60` Minutes)

This weighted `35`-item simulation mirrors the `CCDV-P` (`v1.0`) domain distribution (`D1: 6`, `D2: 7`, `D3: 4`, `D4: 3`, `D5: 4`, `D6: 3`, `D7: 4`, `D8: 4`). Set a **60-minute timer**, record your answers without peeking, and then score yourself against the rubric and full A/B/C/D rationales.

**Scoring Rubric (`35` items -> `100–1,000` approximate readiness band):**
- **30–35 correct (`>= 86%`):** **Exam Ready** (equivalent to `~850+` scaled; schedule your exam).
- **26–29 correct (`74%–83%`):** **Borderline Pass** (`~720–800`; log missed items in [Error-Notebook.md](../Error-Notebook.md) and review weak domains).
- **<= 25 correct (`< 74%`):** **Not Yet Ready** (`< 720`; revisit the corresponding Domain Study Guides and [cert_diagnostics.py](../cert_diagnostics.py)).

---

## Domain 1: Advanced Agent Architecture (`M01`–`M06`)

### `M01` (`D1`)
A financial-research supervisor dispatches 3 parallel subagents via `ClaudeSDKClient`. One subagent hangs for 10 minutes, and the supervisor's retry restarts all 3 subagents from scratch, duplicating API spend. What is the best architectural fix?
- **A.** Increase `max_turns` and `max_retries` on the supervisor so it tolerates slow subagent tool loops.
- **B.** Pass the supervisor's full message history to every subagent so they can coordinate without re-querying.
- **C.** Checkpoint each subagent's typed output durably so retries re-run only the failed subagent.
- **D.** Switch from `ClaudeSDKClient` to synchronous `requests.post` calls with a 900-second HTTP timeout.

### `M02` (`D1`)
An agent session exceeds 180,000 tokens. The team enables `compact-2026-01-12` (threshold compaction) AND `context-management-2025-06-27` (`clear_tool_uses_20250919`) on the same `.create()` request, and the API rejects the call. Why?
- **A.** Context compaction is only supported on `claude-haiku-4-5` and cannot be used on `5.x` flagship models.
- **B.** `clear_tool_uses_20250919` requires `thinking={"type": "enabled", "budget_tokens": 2048}` to be set explicitly.
- **C.** Threshold compaction requires disabling `tools` on the turn where server-side summarization runs.
- **D.** `compact-2026-01-12` and `context-management-2025-06-27` cannot be combined on one call.

### `M03` (`D1`)
An enterprise compliance workflow has 5 fixed steps (extract -> validate -> lookup -> score -> format) with zero branching. The team currently runs it as an open-ended 10-turn autonomous agent, causing 8% step-skipping errors. What is the best architecture change?
- **A.** Add `output_config={"effort": "max"}` to the autonomous agent so it verifies step ordering before responding.
- **B.** Refactor into a deterministic workflow with structured outputs (`output_config.format` / `.parse()`).
- **C.** Spawn 5 parallel specialist subagents and run a pairwise LLM-as-judge to vote on the final compliance output.
- **D.** Enable `memory_20250818` on the agent so it recalls the 5-step compliance sequence across sessions.

### `M04` (`D1`)
A support agent must keep 120 CRM/ERP tool definitions available without consuming 40,000 tokens on every turn. Which pattern solves this?
- **A.** Inline all 120 JSON schemas into a compressed YAML block inside the first `user` message on each turn.
- **B.** Concatenate all 120 schemas into a single `mega_tool` with 80 optional fields and a `tool_type` enum.
- **C.** Disable native tool calling and instruct Claude to emit Python code blocks parsed via regex at runtime.
- **D.** Use `tool_search` (`tool_search_tool_regex_20251119` or `_bm25_20251119`) with deferred tool loading.

### `M05` (`D1`)
Midway through a 30-turn coding session, the harness needs to inject a newly discovered project constraint without invalidating the prompt cache. Where should the constraint be placed?
- **A.** Prepend it to the top of the `system` prompt with a `cache_control` breakpoint immediately after it.
- **B.** Reorder the `tools` array alphabetically and insert the constraint into the first tool description.
- **C.** Append it as a new user/tool turn in `messages` so the `Tools -> System` prefix stays immutable.
- **D.** Pass it in `metadata.user_id` as a structured JSON tag so the API injects it out-of-band.

### `M06` (`D1`)
A long-running agent needs to remember user formatting preferences across *separate* sessions days apart, without keeping old transcripts in the active context window. Which capability fits?
- **A.** Cross-session memory (`memory_20250818` or an external episodic/semantic memory store).
- **B.** Raising `max_tokens` to `128,000` and enabling `compact-2026-01-12` on every session.
- **C.** Setting `temperature=0.0` with `output_config={"effort": "high"}` across all formatting turns.
- **D.** Increasing `max_retries` to `5` and persisting the raw `request-id` in the client session cookie.

---

## Domain 2: Production Integration, Reliability & Grounding (`M07`–`M13`)

### `M07` (`D2`)
A service routes `429`s, `max_tokens` stops, and `refusal` stops through a single exponential-backoff retry loop, causing a 3x cost spike. Which fix addresses the root cause?
- **A.** Branch on stop condition: retry `429`/`529` with backoff, chunk on `max_tokens`, route `refusal` to safety.
- **B.** Increase `max_retries` from `3` to `6` and add full jitter so transient `429` bursts spread evenly.
- **C.** Permanently route all traffic to `claude-opus-5-5` with `effort="medium"` to reduce `max_tokens` stops.
- **D.** Remove all retry logic for `429` and `529` errors and fail fast to the caller on the first error.

### `M08` (`D2`)
A high-volume service hits `HTTP 429` with `error_code="enforced_spend_limit_reached"`. How should the integration react?
- **A.** Retry after 30 seconds with an `Idempotency-Key` header and exponential backoff up to 5 attempts.
- **B.** Fail over immediately to `claude-haiku-5-5` on the same capped Anthropic organization account.
- **C.** Reduce `max_tokens` to `64` and disable adaptive thinking so each request consumes fewer tokens.
- **D.** Trip a circuit breaker immediately without retrying and alert the billing owner.

### `M09` (`D2`)
A team plans a cross-cloud failover from Anthropic's first-party API to Amazon Bedrock and Microsoft Foundry. Their primary app relies on `Claude Managed Agents` (`managed-agents-2026-04-01`) and `Files API`. Which statement is true?
- **A.** Both features work identically on Bedrock and Foundry with zero changes if `anthropic-version` is pinned.
- **B.** Only `Files API` fails on Bedrock and Foundry; `Claude Managed Agents` works across all cloud providers.
- **C.** `Claude Managed Agents` is unavailable on Vertex/Foundry (Public Preview on Bedrock AgentCore) and Foundry rejects `Files API`; adapt or route by parity.
- **D.** `Claude Managed Agents` requires `budget_tokens` on Microsoft Foundry instead of `adaptive` thinking.

### `M10` (`D2`)
A nightly batch job evaluates 80,000 support transcripts (each 8,000 tokens) against a 2,000-token rubric. Latency SLA is 12 hours. Which integration pattern minimizes cost and avoids `ITPM` throttling?
- **A.** Send 80,000 concurrent realtime `.create()` requests across 50 async workers with `max_retries=8`.
- **B.** Use the **Message Batches API** (`50%` discount, 24h window) with **prompt caching** on the 2,000-token prefix.
- **C.** Split each 8,000-token transcript into 8 smaller realtime calls so each request stays under `ITPM` burst limits.
- **D.** Run `messages.stream()` sequentially in a single worker thread with a 2-second sleep between transcripts.

### `M11` (`D2`)
A Python team migrates a remote MCP server from `mcp 1.x` to `mcp>=2.0.0` (`2026-07-28` spec). Which two API/security updates are required? *(Select TWO.)*
- **A.** Replace `FastMCP` with `MCPServer` (`from mcp.server import MCPServer`) and `streamablehttp_client` with `streamable_http_client`.
- **B.** Enable `SEP-2577` Sampling, Roots, and Logging as mandatory core primitives on every server startup.
- **C.** Enforce OAuth 2.1 + Resource Indicators (`RFC 8707`/`9207`) and `Origin` header validation on remote HTTP endpoints.
- **D.** Disable TLS certificate verification on internal VPC MCP endpoints to reduce streamable HTTP handshake latency.

### `M12` (`D2`)
A RAG pipeline uses `docling` for PDF parsing, hybrid BM25 + dense vector search with `RRF`, and a cross-encoder reranker. Evaluation shows `Recall@50 = 0.94` but `Recall@5 = 0.52`. Which stage is failing?
- **A.** PDF parsing and table extraction (`docling` dropped section boundaries during ingestion).
- **B.** Reranking / fusion stage (relevant chunks are in top 50 but ranked out of top 5).
- **C.** Anthropic `output_config.effort` setting during the final answer-generation turn.
- **D.** Prompt caching `5m` vs. `1h` TTL expiration between consecutive retrieval queries.

### `M13` (`D2`)
A team calls `messages.create()` with both `output_config={"format": ...}` and `citations={"enabled": True}` and receives a `400` error. Why?
- **A.** Citations API requires `thinking={"type": "enabled", "budget_tokens": 2048}` to emit document spans.
- **B.** Citations API requires `temperature=1.0` and at least 3 `user` turns before enabling `format`.
- **C.** Citations API is incompatible with `output_config.format` structured outputs on the same call.
- **D.** `output_config.format` is deprecated in `anthropic>=2.14.0` in favor of `assistant` prefill.

---

## Domain 3: Observability & Production Monitoring (`M14`–`M17`)

### `M14` (`D3`)
An SRE enables `opentelemetry-instrumentation-genai-anthropic` in a Python service running `anthropic==2.14.0`. Dashboards suddenly show double token counts per request. Why?
- **A.** `claude-sonnet-5-5` bills input tokens twice whenever `cache_control` is present in `system`.
- **B.** `anthropic>=2.0` ships built-in OTel tracing, creating duplicate spans when stacked with the contrib package.
- **C.** Adaptive thinking emits a separate nested billing span for internal reasoning tokens on every turn.
- **D.** Prompt caching doubles reported `input_tokens` by summing `cache_read` and `input_tokens` twice.

### `M15` (`D3`)
Under Zero Data Retention (`ZDR`), which OTel GenAI `v0.1.0` configuration is compliant while preserving SRE debuggability?
- **A.** Capture `gen_ai.input.messages` in plaintext in the OTel collector and enforce a 24-hour TTL purge.
- **B.** Disable OpenTelemetry tracing completely and rely solely on load-balancer HTTP status code counters.
- **C.** Log raw prompts only on cache misses (`cache_read_input_tokens == 0`) for debugging prefix drift.
- **D.** Use `NO_CONTENT` mode while recording `gen_ai.request.id`, token/cache counts, `stop_reason`, and tool latency.

### `M16` (`D3`)
Which alerting rule best catches both a sudden outage and a slow 6-hour `refusal_rate` drift without noisy false pages?
- **A.** Static 1-minute `error_rate > 2%` alert on HTTP `5xx` responses across all model endpoints.
- **B.** Weekly automated email digest summarizing `HTTP 500` counts and p95 latency across services.
- **C.** Multi-window SLO burn-rate alerts (`14.4x` / `6x`) tracking availability and behavioral SLIs (`refusal_rate`, `max_tokens_rate`).
- **D.** Paging on-call immediately whenever `TTFT > 200ms` on any single streaming request.

### `M17` (`D3`)
At 5 million requests/day, storing 100% of traces is too expensive, but 1% random sampling misses a bug affecting 0.3% of multi-turn tool calls. What should the team implement?
- **A.** Tail-based sampling: retain 100% of errors, refusals, and multi-turn loops; sample 1–2% healthy traffic.
- **B.** Reduce head-based random sampling from 1% to 0.5% to cut trace storage costs in half.
- **C.** Drop all span attributes except `trace_id` and `http.status_code` while keeping 100% of root spans.
- **D.** Enable full trace export only in staging and disable distributed tracing in production.

---

## Domain 4: Advanced Debugging & Incident Response (`M18`–`M20`)

### `M18` (`D4`)
A streaming client receives `HTTP 200 OK`, reads half a JSON object, and crashes on `event: error` (`overloaded_error`, `529`). What is the immediate code fix?
- **A.** Ignore SSE `error` events whenever the initial HTTP status was `200 OK` and increase socket read buffers.
- **B.** Parse SSE errors and `stop_reason`, log `request-id`, and retry `529` with backoff.
- **C.** Switch tool output formatting from JSON to XML tags so partial payloads remain parseable by regex.
- **D.** Disable `messages.stream()` in production and fail fast on `529` without retrying overloaded requests.

### `M19` (`D4`)
Trace evidence shows a RAG agent's `top_5` chunks contain the exact answer, the MCP tool returned valid user permissions, yet the model outputs "I cannot find that information." Where is the fault?
- **A.** Document chunking and embedding stage (section headers were stripped before indexing).
- **B.** Vector database network firewall (egress rules truncated the retrieved `top_5` context).
- **C.** Generation / grounding stage (add a grounding check and regression eval).
- **D.** OpenTelemetry collector exporter (span serialization altered the `tool_result` payload).

### `M20` (`D4`)
A new model snapshot causes a 12% spike in `max_tokens` truncations in production. What is the first step in incident response?
- **A.** Spend 2 hours tuning system prompts directly in production until `max_tokens` stops drop.
- **B.** Enable an automatic retry loop whenever `stop_reason="max_tokens"` occurs on user requests.
- **C.** Silence the `max_tokens` burn-rate alert while raising `max_tokens` across all endpoints.
- **D.** Roll back to the previous pinned `model_id`, then add failing traces to CI/CD evals and postmortem.

---

## Domain 5: Evaluation Engineering & QA (`M21`–`M24`)

### `M21` (`D5`)
A pairwise LLM-as-judge agrees with humans 52% of the time and selects candidate 1 in 86% of pairs. What must happen first?
- **A.** Withhold CI/CD gating, swap pair order, and recalibrate Cohen's kappa against human labels.
- **B.** Switch to absolute 1–5 rubric scoring while keeping the CI/CD release gate enabled for all PRs.
- **C.** Lower the pairwise pass threshold from 80% to 55% so judge variance does not block deployments.
- **D.** Upgrade the candidate model to `claude-opus-5-5` without modifying the judge prompt or rubric.

### `M22` (`D5`)
Using `ragas>=0.4.0`, how should a Python 3.12+ eval script compute faithfulness/groundedness?
- **A.** Call legacy `ragas.evaluate()` with `v0.1` metric singletons and synchronous `pandas` DataFrames.
- **B.** `ragas.metrics.collections` with `llm_factory` and `await scorer.ascore(...)`.
- **C.** Compute `BLEU-4` and `ROUGE-L` n-gram overlap scores between the source PDF and the user prompt.
- **D.** Count the number of `tools` invoked per turn and correlate it with average response token length.

### `M23` (`D5`)
An agent passes `pass@5 = 98%` in CI, yet fails 25% of single-shot production runs. Which metric was missing from the CI gate?
- **A.** Median `TTFT` (`p50`) measured across 50 concurrent streaming requests in staging.
- **B.** `cache_creation_input_tokens` ratio across the system prompt and tool definitions.
- **C.** `pass^k` (consistency requiring all `k` trials to succeed).
- **D.** `BLEU-4` n-gram overlap against reference customer-support transcripts.

### `M24` (`D5`)
A golden set has scored 100% for 5 months while user complaints grow. What is the root cause?
- **A.** Too many human raters calibrated the golden set, removing ambiguous edge cases from the rubric.
- **B.** `cohens_kappa` exceeded `0.90` on the judge, causing over-fitting to easy baseline prompts.
- **C.** Streaming is enabled in production while the offline CI harness uses synchronous `.create()`.
- **D.** Suite **saturation** and **coverage gaps**; add production failure cohorts and keep the set as a floor.

---

## Domain 6: Cost & Latency Optimization at Scale (`M25`–`M27`)

### `M25` (`D6`)
A `claude-haiku-5-5` pipeline averages 105,000 input tokens per call with 0% cache hits. Which two actions cut cost most? *(Select TWO.)*
- **A.** Switch from `claude-haiku-5-5` to `claude-opus-5-5` with `effort="max"` so fewer retries occur.
- **B.** Trim or chunk inputs to `<= 100,000` tokens to avoid Haiku 5.5's `>100K` pricing tier cliff.
- **C.** Disable prompt caching to eliminate `1.25x`/`2x` cache-write surcharges on dynamic prompts.
- **D.** Keep a static `Tools -> System` prefix (`>= 512` tokens) to achieve `0.1x` cache reads.

### `M26` (`D6`)
An interactive app has `TTFT = 0.4s` (streaming) but `total_latency = 9.5s` due to 3 sequential tool round-trips and `effort="high"` on every turn. How do you cut total latency?
- **A.** Run independent tools in parallel and set `output_config={"effort": "low"}` on simple turns.
- **B.** Disable response streaming so the client receives one buffered JSON payload without SSE frames.
- **C.** Pass `budget_tokens=512` on `claude-sonnet-5-5` to cap adaptive thinking tokens per turn.
- **D.** Increase `max_tokens` to `128,000` and enable `compact-2026-01-12` on every turn.

### `M27` (`D6`)
One enterprise tenant runs a runaway loop, threatening to hit the org's shared Anthropic spend limit. Which control prevents cross-tenant outage?
- **A.** Per-tenant budget enforcement with soft alerts and hard per-tenant circuit breakers.
- **B.** Increasing the organization-wide `max_retries` and adding 60-second exponential backoff.
- **C.** Disabling OpenTelemetry token metrics so tenant usage does not trigger billing webhooks.
- **D.** Routing all enterprise tenants to `claude-opus-5-5` with `effort="max"` to finish loops faster.

---

## Domain 7: Runtime Guardrails & Production Security (`M28`–`M31`)

### `M28` (`D7`)
An agent reads external emails (untrusted), queries internal HR data (private), and can call an external webhook (egress). A crafted email triggers a webhook call with HR data. Which control closes the exploit?
- **A.** Adding an explicit rule in the system prompt instructing Claude to ignore directives inside emails.
- **B.** Setting `temperature=0.0` and `output_config={"effort": "low"}` on all email-reading turns.
- **C.** Enabling `ZDR` on OpenTelemetry logs and stripping email attachment metadata before inference.
- **D.** URL/recipient allowlisting, least-privilege HR scoping, and mandatory `HITL` approval on egress.

### `M29` (`D7`)
Which OWASP Top 10 for LLM Applications (`2026-08-04`) entry specifically addresses unintended exposure of hidden system/context state?
- **A.** `LLM01:2023` Legacy Prompting (unstructured system-prompt delimiter injection).
- **B.** `ASI00` Static Keys (hardcoded provider credentials in repository `.env` files).
- **C.** `LLM08:2026` Hidden Context Exposure.
- **D.** `MCP99` Unencrypted YAML (plaintext MCP server manifests on local developer workstations).

### `M30` (`D7`)
A team wants to eliminate shared static `ANTHROPIC_API_KEY` secrets across 20 agent services. What should they adopt?
- **A.** Copy the shared `ANTHROPIC_API_KEY` into 20 separate service-specific `.env` files with monthly rotation.
- **B.** Workload identity federation (OIDC/IAM tokens) with least privilege and immutable audit logs.
- **C.** Store encrypted API keys inside git commits decrypted at container startup with a shared passphrase.
- **D.** Serve the shared organization key through an internal MCP resource gated by a bearer token.

### `M31` (`D7`)
An agent needs to run untrusted Python snippets and fetch web pages. How should the execution environment be designed?
- **A.** Run in an isolated sandbox with egress allowlists and no host-credential or metadata access.
- **B.** Execute `eval()` inside the API gateway process wrapped in a Python `try/except` timeout block.
- **C.** Grant the agent `root` SSH access to staging DBs while blocking production IP ranges in `system`.
- **D.** Rely on `output_config={"effort": "low"}` and a system-prompt allowlist to prevent unsafe Python code.

---

## Domain 8: Agent Fleet Operations for Software Delivery (`M32`–`M35`)

### `M32` (`D8`)
Five parallel coding agents need to implement 5 independent modules in the same repo. How do you prevent git collisions?
- **A.** Run all 5 agents in one shared directory with a 5-second sleep between `git commit` calls.
- **B.** Disable `git` commits until Friday and let all 5 agents write directly to a shared NFS mount.
- **C.** Configure all 5 agents on the same `main` branch and resolve conflicts via `git push --force`.
- **D.** Run each agent in an isolated `git worktree` (`--worktree`) with merge gates.

### `M33` (`D8`)
A team introduces AI code review to handle high PR volume. What is the safest rollout path?
- **A.** Enable AI code review as a hard merge blocker on day one and remove human review for all PRs.
- **B.** Replace all unit and integration tests with AI code review to cut CI pipeline time in half.
- **C.** Deploy in **shadow mode**, calibrate precision/recall vs. humans, and keep oversight on risky diffs.
- **D.** Auto-merge any PR that receives zero AI review comments and escalate only syntax errors.

### `M34` (`D8`)
An unattended `claude -p` CI/CD incident-responder runs on failing builds. Which guardrails are essential?
- **A.** Bounded `max_turns` and cost caps, checkpoints, and escalation when verification fails.
- **B.** Unlimited `max_turns` and direct auto-deploy to production whenever the agent reports confidence.
- **C.** Disabling OpenTelemetry logs and audit trails so incident-responder runs execute with lower latency.
- **D.** Running the CI container as `root` with write access to organization billing and MCP settings.

### `M35` (`D8`)
An enterprise rolls out Claude Code across 300 engineers and wants consistent MCP allowlists, gateway routing, telemetry, and safe shared `SKILL.md` skills. What should they configure?
- **A.** Ask engineers to copy-paste standardized `.env` and `mcp.json` files from an internal wiki.
- **B.** Org-wide **managed settings** (MCP allowlists, gateway/OTel routing, and Skills review bar).
- **C.** Allow any unverified public MCP server by default while relying on local developer discretion.
- **D.** Disable all shared `SKILL.md` files and OTel telemetry across developer workstations.

---

## Answer Key & Full A/B/C/D Rationales

- **M01: C.** — *Domain 1 · Durable Per-Worker Checkpointing*
  - **Why Correct:** Checkpointing each subagent's typed output durably upon completion lets the supervisor resume and re-run only the single hung subagent instead of repeating work from scratch. This isolates failures and eliminates duplicate API spend across healthy workers.
  - **Why Other Options Are Incorrect:**
    - **A:** Increasing `max_turns` and `max_retries` on the supervisor only allows more orchestration iterations and does not prevent restarting all 3 subagents after a failure.
    - **B:** Passing the supervisor's full message list to every subagent increases token bloat and causes cross-domain context bleed.
    - **D:** Switching from `ClaudeSDKClient` to synchronous `requests.post` calls removes SDK streaming/retry ergonomics without providing durable state.
  - **When to Pick Which (Exam Hint):** Choose durable per-worker checkpoints whenever one slow or failed parallel subagent forces expensive full-fleet restarts; use simple in-memory retries only for fast, idempotent single-turn calls.

- **M02: D.** — *Domain 1 · Compaction vs. Context Editing Mutual Exclusion*
  - **Why Correct:** Anthropic's threshold compaction (`compact-2026-01-12`) and context editing (`context-management-2025-06-27`, such as `clear_tool_uses_20250919`) are mutually exclusive and cannot be combined on the same `.create()` request. Sending both triggers an immediate API rejection.
  - **Why Other Options Are Incorrect:**
    - **A:** Context compaction is not restricted to `claude-haiku-4-5`; it is supported on current-generation Claude models.
    - **B:** `clear_tool_uses_20250919` does not require `budget_tokens=2048`, and `budget_tokens` itself is rejected on `4.7+`/`5.x` models.
    - **C:** Context compaction is specifically designed for long tool-using agent loops and does not require disabling `tools`.
  - **When to Pick Which (Exam Hint):** Choose `compact-2026-01-12` when you want automatic threshold summarization of long sessions, or `context-management-2025-06-27` when you want fine-grained tool-result/thinking clearing—never both together.

- **M03: B.** — *Domain 1 · Workflow-First Refactoring with Structured Outputs*
  - **Why Correct:** Because the 5-step compliance process has fixed order and zero branching, refactoring it into a deterministic code-orchestrated workflow eliminates the 8% step-skipping errors. Pairing each step with structured outputs (`output_config.format` / `.parse()`) guarantees schema-valid handoffs.
  - **Why Other Options Are Incorrect:**
    - **A:** Setting `effort="max"` increases reasoning tokens and latency but still leaves step ordering probabilistic.
    - **C:** Spawning 5 parallel subagents with a pairwise judge multiplies cost by 5x+ without enforcing a deterministic sequential pipeline.
    - **D:** Adding `memory_20250818` provides cross-session persistence, not deterministic step-order control flow.
  - **When to Pick Which (Exam Hint):** Choose a deterministic workflow + structured outputs whenever steps are fixed and branch-free; reserve autonomous multi-turn agents for genuinely open-ended planning tasks.

- **M04: D.** — *Domain 1 · Deferred Tool Loading with `tool_search`*
  - **Why Correct:** Using `tool_search` (`tool_search_tool_regex_20251119` or `_bm25_20251119`) with deferred tool loading keeps the 120 CRM/ERP schemas out of the active prompt until needed, preventing 40,000-token overhead on every turn while preserving full tool availability.
  - **Why Other Options Are Incorrect:**
    - **A:** Inlining 120 JSON schemas into compressed YAML inside the first `user` message still consumes huge context and bypasses native tool-use schema caching.
    - **B:** Merging 120 tools into one `mega_tool` with 80 optional fields degrades tool-argument accuracy and creates brittle validation logic.
    - **C:** Disabling tool calling and parsing Python blocks via regex is fragile and loses structured tool-use guarantees.
  - **When to Pick Which (Exam Hint):** Choose `tool_search` with deferred loading whenever an agent exposes dozens or hundreds of tools; keep tools eagerly loaded only when the catalog is small (under ~15–20 tools).

- **M05: C.** — *Domain 1 · Prompt Cache Prefix Immutability*
  - **Why Correct:** Prompt caching hashes prefixes in `Tools -> System -> Messages` order, so keeping `Tools` and `System` immutable and appending the newly discovered constraint as a new user/tool turn in `messages` preserves all prior cache hits.
  - **Why Other Options Are Incorrect:**
    - **A:** Prepending the constraint to the `system` prompt changes the prefix before `messages`, invalidating the entire cached prefix.
    - **B:** Reordering the `tools` array changes the very first segment of `Tools -> System -> Messages`, busting the entire cache.
    - **D:** `metadata.user_id` is request tracking metadata and is not injected into the model's prompt context.
  - **When to Pick Which (Exam Hint):** Choose appending dynamic mid-session updates as new `messages` turns whenever you must preserve prompt-cache hits; update `system` only between independent sessions or when cache invalidation is acceptable.

- **M06: A.** — *Domain 1 · Cross-Session Persistent Memory*
  - **Why Correct:** Persistent cross-session memory (`memory_20250818` or an external episodic/semantic memory store) stores distilled user formatting preferences outside the active transcript and retrieves only relevant facts in future sessions days later.
  - **Why Other Options Are Incorrect:**
    - **B:** Raising `max_tokens` and enabling `compact-2026-01-12` only extends a single session and does not persist state across separate sessions days apart.
    - **C:** Setting `temperature=0.0` with `effort="high"` makes sampling more deterministic within a call but provides zero cross-session persistence.
    - **D:** Increasing `max_retries` and persisting `request-id` only tracks failed HTTP calls and does not store user preferences across days.
  - **When to Pick Which (Exam Hint):** Choose `memory_20250818` or an external episodic/semantic store for preferences across separate sessions; choose compaction or context editing only for extending a single active session.

- **M07: A.** — *Domain 2 · Stop-Condition-Aware Retry Branching*
  - **Why Correct:** Branching on the exact stop condition ensures only transient `429`/`529` errors are retried with exponential backoff, while `max_tokens` stops trigger a higher output budget or chunking and `refusal` stops route to safety handling. This stops wasteful retries that caused the 3x cost spike.
  - **Why Other Options Are Incorrect:**
    - **B:** Increasing `max_retries` from `3` to `6` amplifies wasted spend by retrying `max_tokens` and `refusal` responses even more times.
    - **C:** Routing all traffic to `claude-opus-5-5` dramatically increases per-token cost without fixing the broken retry logic.
    - **D:** Removing all retry logic drops legitimate recovery for transient `429` rate limits and `529` overload events.
  - **When to Pick Which (Exam Hint):** Always branch retry handlers on `stop_reason` and HTTP status: retry `429`/`529` (except spend caps), adjust `max_tokens`/chunk on `max_tokens`, and never blindly retry `refusal`.

- **M08: D.** — *Domain 2 · Hard Spend-Cap Circuit Breaking*
  - **Why Correct:** `HTTP 429` with `error_code="enforced_spend_limit_reached"` signals a hard account billing limit rather than transient rate-limit congestion. Tripping a circuit breaker immediately without retrying and alerting the billing owner prevents futile retry storms.
  - **Why Other Options Are Incorrect:**
    - **A:** Retrying after 30 seconds with `Idempotency-Key` fails because `/v1/messages` does not support `Idempotency-Key` and the spend cap remains closed until raised.
    - **B:** Failing over to `claude-haiku-5-5` on the same capped account still hits the same organization spend limit.
    - **C:** Reducing `max_tokens` to `64` and disabling adaptive thinking does not bypass an account-level spend limit block.
  - **When to Pick Which (Exam Hint):** Choose an immediate circuit breaker + billing alert for `enforced_spend_limit_reached`; use exponential backoff with jitter only for standard `RPM`/`ITPM`/`OTPM` `429`s and `529`s.

- **M09: C.** — *Domain 2 · Cross-Cloud Feature Parity Constraints*
  - **Why Correct:** `Claude Managed Agents` (`managed-agents-2026-04-01`) is GA on Anthropic's first-party API, in Public Preview on Amazon Bedrock (AgentCore), and unavailable on Vertex AI and Microsoft Foundry, while Foundry returns `HTTP 400` on the `Files API`. Cross-cloud failover therefore requires architectural adaptation or parity-verified routing.
  - **Why Other Options Are Incorrect:**
    - **A:** Neither feature works unchanged on Bedrock and Foundry, so zero-change failover will fail immediately.
    - **B:** Managed Agents is unavailable on Vertex AI and Microsoft Foundry (and only Public Preview on Bedrock AgentCore), so it does not work across all cloud providers.
    - **D:** Managed Agents is unavailable on Foundry altogether, and `budget_tokens` is a deprecated pre-`4.7` thinking parameter.
  - **When to Pick Which (Exam Hint):** Choose architectural adaptation or parity-verified endpoints whenever failing over to Bedrock/Vertex/Foundry from features with partial or first-party-only cloud parity (`Managed Agents`, `Files API`, `Agent Skills`, programmatic tool calling).

- **M10: B.** — *Domain 2 · Message Batches API + Prompt Caching*
  - **Why Correct:** With a 12-hour latency SLA, moving the 80,000 transcript evaluations to the Message Batches API captures a 50% cost discount within a 24-hour window while avoiding realtime `ITPM` limits. Stacking prompt caching on the shared 2,000-token rubric prefix further slashes input token cost.
  - **Why Other Options Are Incorrect:**
    - **A:** Sending 80,000 concurrent realtime `.create()` requests immediately exhausts `ITPM` quotas and pays full realtime pricing.
    - **C:** Splitting each transcript into 8 realtime calls multiplies request volume and repeats the 2,000-token rubric 8x, worsening `ITPM` throttling.
    - **D:** Running `messages.stream()` sequentially in a single thread forfeits the 50% batch discount and risks missing the 12-hour SLA.
  - **When to Pick Which (Exam Hint):** Choose Message Batches API + prompt caching for high-volume offline evaluations with >=12–24h tolerance; choose realtime concurrency with rate-limit smoothing only for interactive SLAs.

- **M11: A, C.** — *Domain 2 · `mcp>=2.0.0` (`2026-07-28`) Migration Requirements*
  - **Why Correct:** `mcp>=2.0.0` renames `FastMCP` to `MCPServer` (`from mcp.server import MCPServer`) and `streamablehttp_client` to `streamable_http_client`. On the security side, the `2026-07-28` specification mandates OAuth 2.1 with Resource Indicators (`RFC 8707`/`9207`) and `Origin` header validation on remote HTTP endpoints.
  - **Why Other Options Are Incorrect:**
    - **B:** `SEP-2577` deprecated Sampling, Roots, and Logging as mandatory core primitives rather than requiring them on startup.
    - **D:** Disabling TLS certificate verification on internal MCP servers violates transport security best practices and OAuth 2.1 requirements.
  - **When to Pick Which (Exam Hint):** Choose `MCPServer` + `streamable_http_client` + OAuth 2.1 (`RFC 8707`/`9207`) + `Origin` validation for `mcp>=2.0.0` upgrades; reserve `FastMCP`/`streamablehttp_client` references only for legacy `1.x` codebases.

- **M12: B.** — *Domain 2 · Isolating Retrieval Reranking Bottlenecks*
  - **Why Correct:** A high `Recall@50` of `0.94` proves that `docling` PDF parsing, chunking, and initial candidate retrieval succeeded in capturing the right chunks. The sharp drop to `Recall@5 = 0.52` isolates the failure to the fusion (`RRF`) or cross-encoder reranking stage that ranks relevant chunks out of the top 5.
  - **Why Other Options Are Incorrect:**
    - **A:** `docling` PDF parsing cannot be the primary failure because 94% of relevant evidence already appears in the top 50 chunks.
    - **C:** `output_config.effort` controls model reasoning during generation and has no effect on `Recall@5`.
    - **D:** Prompt caching `5m` vs. `1h` TTL affects token billing and latency, not vector/reranker ranking accuracy.
  - **When to Pick Which (Exam Hint):** Choose reranking/fusion tuning when `Recall@50` is high (`>0.90`) but `Recall@5` is low; choose parsing/chunking/embedding fixes only when `Recall@50` itself is low.

- **M13: C.** — *Domain 2 · Citations API vs. `output_config.format` Incompatibility*
  - **Why Correct:** Anthropic's Citations API cannot be combined with `output_config.format` structured outputs on the same `messages.create()` call, causing the API to return `HTTP 400`. Teams needing both must separate citation extraction from strict JSON formatting.
  - **Why Other Options Are Incorrect:**
    - **A:** Citations API does not require `budget_tokens`, and `budget_tokens` itself returns `400` on `4.7+`/`5.x` models.
    - **B:** Citations API does not require `temperature=1.0` or multiple `user` turns.
    - **D:** `output_config.format` is the current supported structured-output parameter in `anthropic>=2.14.0`, and `assistant` prefill is rejected on `4.6+`.
  - **When to Pick Which (Exam Hint):** Choose two-pass orchestration (or `.parse()` without Citations) whenever an app needs both strict `output_config.format` JSON and Anthropic Citations API spans.

- **M14: B.** — *Domain 3 · Built-In OTel vs. Contrib Double-Instrumentation*
  - **Why Correct:** `anthropic>=2.0` ships built-in OpenTelemetry tracing enabled by default. Stacking `opentelemetry-instrumentation-genai-anthropic` on top of `anthropic==2.14.0` instruments every call twice, emitting duplicate spans and doubling reported token counts.
  - **Why Other Options Are Incorrect:**
    - **A:** `claude-sonnet-5-5` does not bill input tokens twice when `cache_control` is present.
    - **C:** Adaptive thinking is recorded within the single request's usage metrics rather than emitting a separate billing span.
    - **D:** Prompt caching reports `cache_read_input_tokens` and `cache_creation_input_tokens` separately without duplicating `input_tokens`.
  - **When to Pick Which (Exam Hint):** Choose the SDK's built-in OTel instrumentation alone on `anthropic>=2.0`; remove `opentelemetry-instrumentation-genai-anthropic` whenever dashboards show 2x spans/tokens with identical `request-id`s.

- **M15: D.** — *Domain 3 · ZDR-Compliant Telemetry (`NO_CONTENT`)*
  - **Why Correct:** OTel GenAI `v0.1.0` `NO_CONTENT` mode omits prompt and completion bodies to maintain strict `ZDR` compliance while still exporting `gen_ai.request.id`, token/cache counts, `stop_reason`, and tool latency for SRE debugging.
  - **Why Other Options Are Incorrect:**
    - **A:** Capturing `gen_ai.input.messages` in plaintext violates `ZDR` regardless of a 24-hour TTL purge.
    - **B:** Disabling OTel completely blinds SREs to latency spikes, token burn, and `stop_reason` regressions.
    - **C:** Logging raw prompts on cache misses (`cache_read_input_tokens == 0`) still leaks sensitive prompt bodies under `ZDR`.
  - **When to Pick Which (Exam Hint):** Choose `NO_CONTENT` mode with metadata/counters (`request-id`, tokens, `stop_reason`, latency) under `ZDR`; log message bodies only in non-`ZDR` environments with explicit PII scrubbing.

- **M16: C.** — *Domain 3 · Multi-Window SLO Burn-Rate Alerting*
  - **Why Correct:** Multi-window SLO burn-rate alerts (`14.4x` fast burn for acute outages and `6x` slow burn for gradual degradation) suppress noisy 1-minute spikes while catching sustained 6-hour drifts. Tracking behavioral SLIs (`refusal_rate`, `max_tokens_rate`) alongside availability ensures quality regressions trigger pages too.
  - **Why Other Options Are Incorrect:**
    - **A:** A static 1-minute `error_rate > 2%` alert pages on brief traffic blips and misses slow `HTTP 200` `refusal_rate` drift.
    - **B:** A weekly email digest of `HTTP 500` counts is far too slow for production incident response and misses behavioral drift.
    - **D:** Paging on a single request's `TTFT > 200ms` creates extreme alert fatigue from normal network variance.
  - **When to Pick Which (Exam Hint):** Choose multi-window burn-rate alerts (`14.4x` / `6x`) on availability + behavioral SLIs for production LLM services; reserve single-event static alerts for hard security violations.

- **M17: A.** — *Domain 3 · Tail-Based and Failure-Cohort Sampling*
  - **Why Correct:** Tail-based / failure-cohort sampling decides storage after the trace finishes, keeping 100% of errors, refusals, and multi-turn loops while sampling only 1–2% of healthy traffic. This captures the rare 0.3% tool-call bug without paying for 5 million full traces per day.
  - **Why Other Options Are Incorrect:**
    - **B:** Reducing head-based random sampling to 0.5% captures even fewer occurrences of a 0.3% bug.
    - **C:** Dropping all span attributes except `trace_id` and status code removes the tool, model, and error context needed to debug the bug.
    - **D:** Enabling full trace export only in staging misses production-only data, traffic, and tool-failure patterns.
  - **When to Pick Which (Exam Hint):** Choose tail-based / failure-cohort sampling at high volume whenever rare failures (`<1%`) must be debugged; choose head-based sampling only for rough baseline latency/volume estimation.

- **M18: B.** — *Domain 4 · Handling Mid-Stream SSE `529` Errors*
  - **Why Correct:** An `HTTP 200 OK` on a streaming response only indicates that the SSE stream started; mid-stream `overloaded_error` (`529`) events arrive as `event: error` frames. The client must inspect SSE error events and `stop_reason` before parsing JSON, log `request-id`, and retry `529` with exponential backoff.
  - **Why Other Options Are Incorrect:**
    - **A:** Ignoring SSE `error` events when HTTP status was `200 OK` leaves the downstream parser crashing on truncated half-written JSON.
    - **C:** Switching from JSON to XML tags does not prevent mid-stream `529` truncation errors.
    - **D:** Disabling `messages.stream()` and failing fast on `529` degrades `TTFT` and drops recoverable transient overload requests.
  - **When to Pick Which (Exam Hint):** Always check SSE `event: error` frames and terminal `stop_reason` before treating a stream as complete; retry `529` with backoff and log `request-id` for support escalation.

- **M19: C.** — *Domain 4 · Isolating Generation/Grounding Faults in RAG*
  - **Why Correct:** Because `top_5` chunks already contain the exact answer and the MCP tool returned valid permissions, retrieval and tool execution succeeded. The fault lies in the generation/grounding prompt or model behavior, which requires a grounding fix and a regression eval.
  - **Why Other Options Are Incorrect:**
    - **A:** Chunking and embedding succeeded because the exact answer was retrieved into `top_5`.
    - **B:** A vector DB network firewall issue would block retrieval entirely rather than returning the exact answer in `top_5`.
    - **D:** The OTel collector exporter observes telemetry and does not alter the model's `tool_result` payload.
  - **When to Pick Which (Exam Hint):** Choose generation/grounding fixes when `top_5` contains the answer yet the model refuses or hallucinates; choose retrieval/chunking fixes only when the answer is absent from `top_K`.

- **M20: D.** — *Domain 4 · Post-Deploy Snapshot Rollback Sequence*
  - **Why Correct:** Rolling back to the previous pinned `model_id` immediately restores production SLOs and stops the 12% truncation spike. Once traffic is healthy, capturing failing traces into CI/CD regression evals and running a postmortem prevents the regression from recurring.
  - **Why Other Options Are Incorrect:**
    - **A:** Spending 2 hours tuning system prompts in production prolongs user-facing truncation outages.
    - **B:** Blindly retrying `stop_reason="max_tokens"` repeats the same truncation and wastes tokens.
    - **C:** Silencing the `max_tokens` burn-rate alert hides an active customer-facing regression.
  - **When to Pick Which (Exam Hint):** Always roll back a newly deployed `model_id` or prompt version first to restore SLOs, then build CI/CD regression evals from the failing traces before re-attempting the upgrade.

- **M21: A.** — *Domain 5 · Calibrating Position-Biased LLM Judges*
  - **Why Correct:** Selecting candidate 1 in 86% of pairs with only 52% human agreement demonstrates severe position bias and poor calibration. The team must withhold CI/CD gating authority, randomize/swap pair presentation order, and re-calibrate Cohen's kappa against human labels before trusting the judge.
  - **Why Other Options Are Incorrect:**
    - **B:** Keeping an uncalibrated gate enabled while switching to absolute scoring still lets an unvalidated judge block or pass releases.
    - **C:** Lowering the pass threshold from 80% to 55% masks low quality rather than fixing the biased judge.
    - **D:** Upgrading the candidate model to `claude-opus-5-5` without fixing the judge leaves evaluation signal broken.
  - **When to Pick Which (Exam Hint):** Never grant CI/CD gating authority to an LLM judge until `(A, B)`/`(B, A)` swap bias is eliminated and Cohen's kappa meets your human-alignment threshold.

- **M22: B.** — *Domain 5 · Modern `ragas>=0.4.0` Async Evaluation API*
  - **Why Correct:** In `ragas>=0.4.0`, evaluation uses `ragas.metrics.collections` with `llm_factory` and async scoring via `await scorer.ascore(...)`, reading the numeric score from `.value`.
  - **Why Other Options Are Incorrect:**
    - **A:** Calling legacy `ragas.evaluate()` with `v0.1` metric singletons uses deprecated patterns superseded by `ragas>=0.4.0` collections.
    - **C:** `BLEU-4` and `ROUGE-L` measure surface n-gram overlap, not faithfulness/groundedness against retrieved context.
    - **D:** Counting the number of `tools` in a request has no relationship to RAG faithfulness.
  - **When to Pick Which (Exam Hint):** Choose `ragas.metrics.collections` + `llm_factory` + `await scorer.ascore(...)` (`.value`) for `ragas>=0.4.0` Python 3.12+ evals; avoid legacy `v0.1` singleton imports.

- **M23: C.** — *Domain 5 · `pass^k` Consistency vs. `pass@k` Capability*
  - **Why Correct:** `pass@5 = 98%` only shows that at least 1 of 5 attempts succeeded, which hides single-shot flakiness. Adding `pass^k` measures whether *all `k`* trials succeed consistently, directly catching the 25% single-shot production failure rate.
  - **Why Other Options Are Incorrect:**
    - **A:** Median `TTFT` (`p50`) measures streaming latency, not multi-turn task-completion reliability.
    - **B:** `cache_creation_input_tokens` tracks prompt-cache write volume, not agent success consistency.
    - **D:** `BLEU-4` measures n-gram text overlap, not end-to-end tool-using agent reliability.
  - **When to Pick Which (Exam Hint):** Choose `pass^k` in CI gates for production agents that must succeed on every user run; use `pass@k` only for exploratory capability or best-of-`k` selection workflows.

- **M24: D.** — *Domain 5 · Golden-Set Saturation and Coverage Gaps*
  - **Why Correct:** A 100% score for 5 months alongside rising user complaints indicates golden-set saturation and coverage gaps against drifting production inputs. Keeping the existing set as a regression floor while adding fresh production failure cohorts restores meaningful eval signal.
  - **Why Other Options Are Incorrect:**
    - **A:** Having more human raters improves label reliability and does not cause a saturated golden set to miss new defects.
    - **B:** High `cohens_kappa` indicates strong judge-to-human agreement, not eval saturation.
    - **C:** Enabling streaming in production does not explain why a static offline eval set scores 100% while users hit bugs.
  - **When to Pick Which (Exam Hint):** Choose expanding evals with production failure cohorts (while retaining the golden set as a regression floor) whenever static CI scores stay near 100% while user defects climb.

- **M25: B, D.** — *Domain 6 · Haiku 5.5 >100K Tier Cliff and Cache Prefix*
  - **Why Correct:** Trimming or chunking inputs to `<= 100,000` tokens avoids Haiku 5.5's steep `>100K` pricing tier cliff. Maintaining a static `Tools -> System` prefix (`>= 512` tokens) enables `0.1x` prompt-cache read pricing, delivering compounded input cost reductions.
  - **Why Other Options Are Incorrect:**
    - **A:** Switching to `claude-opus-5-5` with `effort="max"` drastically increases both per-token cost and latency.
    - **C:** Disabling prompt caching guarantees 100% full-price input tokens on every call.
  - **When to Pick Which (Exam Hint):** For Haiku 5.5 cost spikes, always check two levers together: keep inputs `<= 100K` to avoid the tier cliff, and keep a static `>= 512`-token prefix for `0.1x` cache reads.

- **M26: A.** — *Domain 6 · Parallel Tool Calls and Low-Effort Simple Turns*
  - **Why Correct:** Running the 3 independent tool calls in parallel collapses 3 sequential round-trips into 1, and lowering `output_config={"effort": "low"}` on simple routing/formatting turns trims unnecessary thinking-token generation time. Together, they directly reduce `total_latency`.
  - **Why Other Options Are Incorrect:**
    - **B:** Disabling response streaming worsens `TTFT` from `0.4s` to `9.5s` without speeding up total completion time.
    - **C:** Passing `budget_tokens=512` on `claude-sonnet-5-5` fails with HTTP `400` because `4.7+`/`5.x` models require `thinking={"type": "adaptive"}` + `output_config={"effort": ...}`.
    - **D:** Increasing `max_tokens` to `128,000` and enabling compaction does not parallelize tools or reduce thinking time.
  - **When to Pick Which (Exam Hint):** Choose parallel tool execution + `effort="low"` on simple turns when `TTFT` is fast (`0.4s`) but `total_latency` is high; optimize prompt-cache hits or routing when `TTFT` itself is slow.

- **M27: A.** — *Domain 6 · Per-Tenant Budget Circuit Breakers*
  - **Why Correct:** Per-tenant token/budget enforcement with soft alerts and hard per-tenant circuit breakers isolates a runaway tenant loop before it can exhaust the organization's shared Anthropic spend limit.
  - **Why Other Options Are Incorrect:**
    - **B:** Increasing the org-wide `max_retries` worsens spend during a runaway loop and accelerates hitting the org cap.
    - **C:** Disabling OTel token metrics removes visibility into which tenant is burning tokens.
    - **D:** Routing all tenants to `claude-opus-5-5` with `effort="max"` increases org-wide spend even faster.
  - **When to Pick Which (Exam Hint):** Choose per-tenant budget tracking + soft alerts + hard circuit breakers whenever multiple tenants share one provider spend limit or quota.

- **M28: D.** — *Domain 7 · Defending the Lethal Exfiltration Triad*
  - **Why Correct:** Because the agent has untrusted email input, private HR data access, and an external webhook sink, deterministic controls outside the model—recipient/URL allowlisting, least-privilege HR scoping, and mandatory human approval before external egress—are required to close the exploit.
  - **Why Other Options Are Incorrect:**
    - **A:** Adding a rule in the system prompt to ignore directives inside emails is probabilistic and routinely bypassed by crafted indirect prompt injection.
    - **B:** Setting `temperature=0.0` and `effort="low"` does not stop injected instructions from triggering tool calls.
    - **C:** Enabling `ZDR` on logs and stripping attachment metadata protects telemetry privacy, not runtime webhook data exfiltration.
  - **When to Pick Which (Exam Hint):** Always close the lethal triad (untrusted input + sensitive data + external egress) with deterministic out-of-model controls (allowlists, least privilege, `HITL` gates), never prompt instructions alone.

- **M29: C.** — *Domain 7 · OWASP LLM Top 10 (`2026-08-04`) Context Exposure*
  - **Why Correct:** `LLM08:2026` Hidden Context Exposure in the OWASP Top 10 for LLM Applications (`2026-08-04`) specifically covers unintended leakage of hidden system prompts, injected context, or internal state.
  - **Why Other Options Are Incorrect:**
    - **A:** `LLM01:2023` Legacy Prompting is not the `2026-08-04` entry for hidden context exposure (`LLM01` covers Prompt Injection).
    - **B:** `ASI00` Static Keys is not a valid OWASP Top 10 (`2026-08-04`) entry for hidden context exposure.
    - **D:** `MCP99` Unencrypted YAML is a fabricated identifier, not an OWASP LLM Top 10 entry.
  - **When to Pick Which (Exam Hint):** Associate `LLM08:2026` with unintended exposure of hidden system/context state in OWASP LLM (`2026-08-04`), distinct from `MCP01`–`MCP10:2025` for MCP-specific risks.

- **M30: B.** — *Domain 7 · Workload Identity Federation for Secret Elimination*
  - **Why Correct:** Workload identity federation issues short-lived OIDC/IAM tokens per service with least-privilege permissions and immutable security audit logs, eliminating shared static `ANTHROPIC_API_KEY` secrets across all 20 agent services.
  - **Why Other Options Are Incorrect:**
    - **A:** Copying the same static key into 20 `.env` files still leaves a static secret and manual rotation burden.
    - **C:** Storing encrypted keys inside git commits with a shared passphrase exposes secrets to anyone with repo and passphrase access.
    - **D:** Serving the shared key via an MCP resource exposes a static secret across services and into model-accessible context.
  - **When to Pick Which (Exam Hint):** Choose workload identity federation (OIDC/IAM short-lived tokens) + least privilege + immutable audit logs for multi-service production fleets; avoid static shared keys outside local dev.

- **M31: A.** — *Domain 7 · Sandboxed Execution with Egress Allowlists*
  - **Why Correct:** Running untrusted Python snippets and web fetches inside an isolated sandbox/container with strict egress allowlists and zero access to host credentials or cloud metadata endpoints prevents lateral movement and secret theft.
  - **Why Other Options Are Incorrect:**
    - **B:** Executing `eval()` directly in the API gateway process gives untrusted code full access to the host environment and secrets.
    - **C:** Granting `root` SSH access to staging DBs while relying on `system` prompt IP blocks violates least privilege.
    - **D:** `output_config={"effort": "low"}` and system-prompt allowlists do not sandbox untrusted code execution.
  - **When to Pick Which (Exam Hint):** Always isolate untrusted code execution and web fetching in ephemeral sandboxes/containers with egress allowlists and no metadata/host-credential access.

- **M32: D.** — *Domain 8 · Git Worktree Isolation for Parallel Agents*
  - **Why Correct:** Dispatching each of the 5 parallel coding agents in an isolated `git worktree` (`--worktree`) with disjoint file scope prevents `.git` index lock contention and overwrites, while a pre-merge file-overlap and test gate ensures clean integration.
  - **Why Other Options Are Incorrect:**
    - **A:** Running all 5 agents in one shared directory causes git lock errors and competing file edits.
    - **B:** Disabling `git` commits until Friday on a shared NFS mount sacrifices version control, rollback, and incremental verification.
    - **C:** Letting each agent force-push to `main` overwrites peer work and breaks repository history.
  - **When to Pick Which (Exam Hint):** Choose `--worktree` isolation + disjoint file scopes + pre-merge overlap/test gates for parallel coding fleets; use a single working tree only for sequential single-agent tasks.

- **M33: C.** — *Domain 8 · Shadow-Mode Calibration for AI Code Review*
  - **Why Correct:** Running AI code review in shadow mode first calibrates its precision and recall against human reviewers without disrupting velocity, and keeping human oversight for high-risk diffs ensures safety before enabling merge gating.
  - **Why Other Options Are Incorrect:**
    - **A:** Making an uncalibrated AI reviewer a hard merge blocker on day one creates noisy false-positive PR blocks.
    - **B:** Replacing all unit and integration tests with AI review trades deterministic verification for probabilistic review.
    - **D:** Auto-merging any PR with 0 AI comments trusts an uncalibrated reviewer with production deployments.
  - **When to Pick Which (Exam Hint):** Always deploy AI code review in shadow mode first to calibrate precision/recall against humans, and keep human sign-off on high-risk diffs even after gating is enabled.

- **M34: A.** — *Domain 8 · Guardrails for Unattended `claude -p` CI/CD Agents*
  - **Why Correct:** Unattended `claude -p` incident responders must be bounded by `max_turns` and cost caps, persist checkpointed state, and emit structured notifications/escalations when verification fails rather than looping or mutating production unchecked.
  - **Why Other Options Are Incorrect:**
    - **B:** Unlimited `max_turns` and direct auto-deploy without tests risk runaway spend and broken production pushes.
    - **C:** Disabling OTel logs removes auditability and makes debugging unattended failures impossible.
    - **D:** Running as `root` with write access to billing and MCP settings violates least privilege and creates severe blast radius.
  - **When to Pick Which (Exam Hint):** For any unattended `claude -p` pipeline, always enforce `max_turns`, cost caps, checkpoints, and human escalation on verification failure; never grant unbounded turns or direct production deploy without tests.

- **M35: B.** — *Domain 8 · Organization-Wide Managed Settings and Policies*
  - **Why Correct:** Organization-wide managed settings and policies enforce consistent MCP allowlists, centralized telemetry and gateway routing, and a security/quality review bar for shared `SKILL.md` skills across all 300 engineers.
  - **Why Other Options Are Incorrect:**
    - **A:** Copy-pasting `.env` and `mcp.json` files from a wiki leaks credentials and creates configuration drift.
    - **C:** Allowing any unverified public MCP server by default exposes the enterprise to tool-poisoning and data exfiltration risks.
    - **D:** Disabling all shared Skills and telemetry removes productivity tooling and blinds operational monitoring.
  - **When to Pick Which (Exam Hint):** Choose organization-wide managed settings (MCP allowlists, gateway/OTel enforcement, Skills review bar) for enterprise-wide governance; use local user configs only for isolated personal sandboxes.
