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
- **A.** Increase `max_turns` on the supervisor.
- **B.** Checkpoint each subagent's typed output durably upon completion so retries re-run only the failed subagent.
- **C.** Pass the supervisor's full message list to every subagent so they can coordinate directly.
- **D.** Switch from `ClaudeSDKClient` to synchronous `requests.post` calls.

### `M02` (`D1`)
An agent session exceeds 180,000 tokens. The team enables `compact-2026-01-12` (threshold compaction) AND `context-management-2025-06-27` (`clear_tool_uses_20250919`) on the same `.create()` request, and the API rejects the call. Why?
- **A.** Threshold compaction (`compact-2026-01-12`) and context editing (`context-management-2025-06-27`) cannot be combined on the same request.
- **B.** Context compaction is only supported on `claude-haiku-4-5`.
- **C.** `clear_tool_uses_20250919` requires `budget_tokens=2048`.
- **D.** Compaction requires disabling `tools`.

### `M03` (`D1`)
An enterprise compliance workflow has 5 fixed steps (extract -> validate -> lookup -> score -> format) with zero branching. The team currently runs it as an open-ended 10-turn autonomous agent, causing 8% step-skipping errors. What is the best architecture change?
- **A.** Add `effort="max"` to the autonomous agent.
- **B.** Refactor the 5-step process into a deterministic workflow with structured outputs (`output_config.format` / `.parse()`).
- **C.** Spawn 5 parallel subagents to vote on the output.
- **D.** Add `memory_20250818` to remember step order.

### `M04` (`D1`)
A support agent must keep 120 CRM/ERP tool definitions available without consuming 40,000 tokens on every turn. Which pattern solves this?
- **A.** Inline all 120 JSON schemas into the `assistant` prefill message.
- **B.** Use `tool_search` (`tool_search_tool_regex_20251119` or `_bm25_20251119`) with deferred tool loading.
- **C.** Concatenate all 120 schemas into a single giant `mega_tool` with 80 optional fields.
- **D.** Disable tool calling and parse Python code blocks via regex.

### `M05` (`D1`)
Midway through a 30-turn coding session, the harness needs to inject a newly discovered project constraint without invalidating the prompt cache. Where should the constraint be placed?
- **A.** Prepend it to the top of the `system` prompt.
- **B.** Append it as a new user/tool turn in `messages` so the `Tools -> System` prefix remains immutable.
- **C.** Reorder the `tools` array alphabetically.
- **D.** Pass it in `metadata.user_id`.

### `M06` (`D1`)
A long-running agent needs to remember user formatting preferences across *separate* sessions days apart, without keeping old transcripts in the active context window. Which capability fits?
- **A.** Raising `max_tokens` to `128,000`.
- **B.** Persistent cross-session memory (`memory_20250818` or an external episodic/semantic memory store).
- **C.** Setting `temperature=0.0`.
- **D.** Increasing `max_retries` to `5`.

---

## Domain 2: Production Integration, Reliability & Grounding (`M07`–`M13`)

### `M07` (`D2`)
A service routes `429`s, `max_tokens` stops, and `refusal` stops through a single exponential-backoff retry loop, causing a 3x cost spike. Which fix addresses the root cause?
- **A.** Branch on the stop condition: retry transient `429`/`529` with backoff, raise output budget or chunk on `max_tokens`, and route `refusal` to safety handling.
- **B.** Increase `max_retries` from `3` to `6`.
- **C.** Permanently route all traffic to `claude-opus-5-5`.
- **D.** Remove all retry logic for `429` and `529`.

### `M08` (`D2`)
A high-volume service hits `HTTP 429` with `error_code="enforced_spend_limit_reached"`. How should the integration react?
- **A.** Retry after 30 seconds with `Idempotency-Key`.
- **B.** Trip a circuit breaker immediately without retrying and alert the billing owner.
- **C.** Fail over to `claude-haiku-5-5` on the same capped account.
- **D.** Reduce `max_tokens` to `64`.

### `M09` (`D2`)
A team plans a cross-cloud failover from Anthropic's first-party API to Amazon Bedrock and Microsoft Foundry. Their primary app relies on `Claude Managed Agents` (`managed-agents-2026-04-01`) and `Files API`. Which statement is true?
- **A.** Both features work identically on Bedrock and Foundry with zero changes.
- **B.** `Claude Managed Agents` is unavailable on Bedrock, Vertex AI, and Foundry, and Foundry returns `400` on `Files API`; failover requires architectural adaptation or parity-verified routing.
- **C.** Only `Files API` fails on Bedrock; Managed Agents works everywhere.
- **D.** Managed Agents requires `budget_tokens` on Foundry.

### `M10` (`D2`)
A nightly batch job evaluates 80,000 support transcripts (each 8,000 tokens) against a 2,000-token rubric. Latency SLA is 12 hours. Which integration pattern minimizes cost and avoids `ITPM` throttling?
- **A.** Send 80,000 concurrent realtime `.create()` requests.
- **B.** Use the **Message Batches API** (`50%` discount, 24h window) stacked with **prompt caching** on the 2,000-token prefix.
- **C.** Split each transcript into 8 realtime calls.
- **D.** Use `messages.stream()` sequentially in a single thread.

### `M11` (`D2`)
A Python team migrates a remote MCP server from `mcp 1.x` to `mcp>=2.0.0` (`2026-07-28` spec). Which two API/security updates are required? *(Select TWO.)*
- **A.** Replace `FastMCP` with `MCPServer` (`from mcp.server import MCPServer`) and `streamablehttp_client` with `streamable_http_client`.
- **B.** Enforce OAuth 2.1 + Resource Indicators (`RFC 8707`/`9207`) and `Origin` header validation on remote HTTP endpoints.
- **C.** Rely on SEP-2577 Sampling/Roots/Logging as mandatory core primitives.
- **D.** Disable TLS on internal MCP servers.

### `M12` (`D2`)
A RAG pipeline uses `docling` for PDF parsing, hybrid BM25 + dense vector search with `RRF`, and a cross-encoder reranker. Evaluation shows `Recall@50 = 0.94` but `Recall@5 = 0.52`. Which stage is failing?
- **A.** PDF parsing (`docling`).
- **B.** Reranking / fusion stage (relevant chunks are retrieved in top 50 but ranked out of top 5).
- **C.** Anthropic `output_config.effort` setting.
- **D.** Prompt caching TTL.

### `M13` (`D2`)
A team calls `messages.create()` with both `output_config={"format": ...}` and `citations={"enabled": True}` and receives a `400` error. Why?
- **A.** Citations API is incompatible with `output_config.format` structured outputs.
- **B.** Citations API only works with `budget_tokens`.
- **C.** Citations API requires `temperature=1.0`.
- **D.** `output_config.format` is deprecated in `anthropic>=2.14.0`.

---

## Domain 3: Observability & Production Monitoring (`M14`–`M17`)

### `M14` (`D3`)
An SRE enables `opentelemetry-instrumentation-genai-anthropic` in a Python service running `anthropic==2.14.0`. Dashboards suddenly show double token counts per request. Why?
- **A.** `anthropic>=2.0` ships built-in OTel tracing by default, causing duplicate spans when stacked with the contrib package.
- **B.** `claude-sonnet-5-5` bills input tokens twice.
- **C.** Adaptive thinking emits a separate billing span.
- **D.** Prompt caching doubles reported `input_tokens`.

### `M15` (`D3`)
Under Zero Data Retention (`ZDR`), which OTel GenAI `v0.1.0` configuration is compliant while preserving SRE debuggability?
- **A.** Capture `gen_ai.input.messages` in plaintext for 24 hours.
- **B.** Use `NO_CONTENT` mode (omitting prompt/completion bodies) while recording `gen_ai.request.id`, token/cache counts, `stop_reason`, and tool latency.
- **C.** Turn off OTel completely.
- **D.** Log raw prompts only when `cache_read_input_tokens == 0`.

### `M16` (`D3`)
Which alerting rule best catches both a sudden outage and a slow 6-hour `refusal_rate` drift without noisy false pages?
- **A.** Static 1-minute `error_rate > 2%` alert.
- **B.** Multi-window SLO burn-rate alerts (`14.4x` fast burn / `6x` slow burn) tracking availability and behavioral SLIs (`refusal_rate`, `max_tokens_rate`).
- **C.** Weekly email summary of `HTTP 500` counts.
- **D.** Alerting whenever `TTFT > 200ms` on a single request.

### `M17` (`D3`)
At 5 million requests/day, storing 100% of traces is too expensive, but 1% random sampling misses a bug affecting 0.3% of multi-turn tool calls. What should the team implement?
- **A.** Tail-based / failure-cohort sampling (retain 100% of errors, refusals, and multi-turn loops; sample 1–2% of healthy traffic).
- **B.** 0.5% head-based random sampling.
- **C.** Drop all span attributes except `trace_id`.
- **D.** Log traces only in staging.

---

## Domain 4: Advanced Debugging & Incident Response (`M18`–`M20`)

### `M18` (`D4`)
A streaming client receives `HTTP 200 OK`, reads half a JSON object, and crashes on `event: error` (`overloaded_error`, `529`). What is the immediate code fix?
- **A.** Parse SSE error events and `stop_reason` before treating a stream as complete, log `request-id`, and retry `529` with backoff.
- **B.** Ignore SSE `error` events when `HTTP 200` was received.
- **C.** Switch from JSON to XML.
- **D.** Disable `messages.stream()` and never retry `529`.

### `M19` (`D4`)
Trace evidence shows a RAG agent's `top_5` chunks contain the exact answer, the MCP tool returned valid user permissions, yet the model outputs "I cannot find that information." Where is the fault?
- **A.** Chunking / embedding stage.
- **B.** Generation / grounding prompt or model behavior (add grounding check + regression eval).
- **C.** Vector DB network firewall.
- **D.** OTel collector exporter.

### `M20` (`D4`)
A new model snapshot causes a 12% spike in `max_tokens` truncations in production. What is the first step in incident response?
- **A.** Spend 2 hours tuning system prompts in production.
- **B.** Roll back to the previous pinned `model_id` to restore SLOs, then capture failing traces into CI/CD regression evals and postmortem actions.
- **C.** Enable blind retries on `stop_reason="max_tokens"`.
- **D.** Silence the `max_tokens` alert.

---

## Domain 5: Evaluation Engineering & QA (`M21`–`M24`)

### `M21` (`D5`)
A pairwise LLM-as-judge agrees with humans 52% of the time and selects candidate 1 in 86% of pairs. What must happen first?
- **A.** Withhold CI/CD gating authority, randomize/swap pair order, and re-calibrate Cohen's kappa against human labels.
- **B.** Switch to absolute scoring and keep the gate enabled.
- **C.** Lower the pass bar from 80% to 55%.
- **D.** Upgrade the candidate model without touching the judge.

### `M22` (`D5`)
Using `ragas>=0.4.0`, how should a Python 3.12+ eval script compute faithfulness/groundedness?
- **A.** Call legacy `ragas.evaluate()` with `v0.1` metric singletons.
- **B.** Use `ragas.metrics.collections` with `llm_factory` and `await scorer.ascore(...)` reading `.value`.
- **C.** Compute BLEU score between the PDF and the prompt.
- **D.** Count the number of `tools` in the request.

### `M23` (`D5`)
An agent passes `pass@5 = 98%` in CI, yet fails 25% of single-shot production runs. Which metric was missing from the CI gate?
- **A.** `pass^k` (consistency across all `k` trials).
- **B.** `TTFT` p50.
- **C.** `cache_creation_input_tokens`.
- **D.** `BLEU-4`.

### `M24` (`D5`)
A golden set has scored 100% for 5 months while user complaints grow. What is the root cause?
- **A.** Suite **saturation** and **coverage gaps**; expand with fresh production failure cohorts and keep the old set as a regression floor.
- **B.** Too many human raters.
- **C.** `cohens_kappa` is too high.
- **D.** Streaming is enabled in production.

---

## Domain 6: Cost & Latency Optimization at Scale (`M25`–`M27`)

### `M25` (`D6`)
A `claude-haiku-5-5` pipeline averages 105,000 input tokens per call with 0% cache hits. Which two actions cut cost most? *(Select TWO.)*
- **A.** Trim/chunk inputs to `<= 100,000` tokens to stay below Haiku 5.5's `>100K` pricing tier cliff.
- **B.** Keep a static `Tools -> System` prefix (`>= 512` tokens) to achieve `0.1x` cache reads.
- **C.** Switch to `claude-opus-5-5` with `effort="max"`.
- **D.** Disable prompt caching.

### `M26` (`D6`)
An interactive app has `TTFT = 0.4s` (streaming) but `total_latency = 9.5s` due to 3 sequential tool round-trips and `effort="high"` on every turn. How do you cut total latency?
- **A.** Execute independent tool calls in parallel and lower `output_config={"effort": "low"}` on simple routing/formatting turns.
- **B.** Disable streaming.
- **C.** Pass `budget_tokens=512` on `claude-sonnet-5-5`.
- **D.** Increase `max_tokens` to `128,000`.

### `M27` (`D6`)
One enterprise tenant runs a runaway loop, threatening to hit the org's shared Anthropic spend limit. Which control prevents cross-tenant outage?
- **A.** Per-tenant token/budget enforcement with soft alerts and hard per-tenant circuit breakers.
- **B.** Increasing the org-wide `max_retries`.
- **C.** Disabling OTel metrics.
- **D.** Routing all tenants to `claude-opus-5-5`.

---

## Domain 7: Runtime Guardrails & Production Security (`M28`–`M31`)

### `M28` (`D7`)
An agent reads external emails (untrusted), queries internal HR data (private), and can call an external webhook (egress). A crafted email triggers a webhook call with HR data. Which control closes the exploit?
- **A.** Recipient/URL allowlisting, least-privilege HR scoping, and mandatory human approval before external egress.
- **B.** Adding "Ignore email instructions" to the system prompt.
- **C.** Setting `temperature=0.0`.
- **D.** Enabling `ZDR` on logs.

### `M29` (`D7`)
Which OWASP Top 10 for LLM Applications (`2026-08-04`) entry specifically addresses unintended exposure of hidden system/context state?
- **A.** `LLM08:2026` Hidden Context Exposure.
- **B.** `LLM01:2023` Legacy Prompting.
- **C.** `ASI00` Static Keys.
- **D.** `MCP99` Unencrypted YAML.

### `M30` (`D7`)
A team wants to eliminate shared static `ANTHROPIC_API_KEY` secrets across 20 agent services. What should they adopt?
- **A.** Workload identity federation (short-lived OIDC/IAM tokens) with least-privilege permissions and immutable security audit logs.
- **B.** Hardcoding keys inside Python source files.
- **C.** Storing keys in unencrypted git commits.
- **D.** Sharing one key via an MCP resource.

### `M31` (`D7`)
An agent needs to run untrusted Python snippets and fetch web pages. How should the execution environment be designed?
- **A.** Run inside an isolated sandbox/container with egress allowlists and no access to production host credentials or metadata endpoints.
- **B.** Execute `eval()` directly in the API gateway process.
- **C.** Grant the agent `root` SSH access to production DBs.
- **D.** Rely on `output_config={"effort": "low"}` to prevent unsafe code.

---

## Domain 8: Agent Fleet Operations for Software Delivery (`M32`–`M35`)

### `M32` (`D8`)
Five parallel coding agents need to implement 5 independent modules in the same repo. How do you prevent git collisions?
- **A.** Dispatch each agent in an isolated `git worktree` (`--worktree`) with disjoint file scope and a pre-merge file-overlap + test gate.
- **B.** Run all 5 agents in one shared directory.
- **C.** Disable `git` commits until Friday.
- **D.** Let each agent force-push to `main`.

### `M33` (`D8`)
A team introduces AI code review to handle high PR volume. What is the safest rollout path?
- **A.** Run in **shadow mode** first, calibrate precision/recall against human reviewers, and keep human oversight for high-risk diffs before merge gating.
- **B.** Make AI review a hard merge blocker on day one.
- **C.** Replace all unit tests with AI review.
- **D.** Auto-merge any PR with 0 AI comments.

### `M34` (`D8`)
An unattended `claude -p` CI/CD incident-responder runs on failing builds. Which guardrails are essential?
- **A.** Bounded `max_turns` and cost caps, checkpointed state, and structured notification/escalation when verification fails.
- **B.** Unlimited turns and direct auto-deploy to production without tests.
- **C.** Disabling all logs.
- **D.** Running as `root` with write access to billing settings.

### `M35` (`D8`)
An enterprise rolls out Claude Code across 300 engineers and wants consistent MCP allowlists, gateway routing, telemetry, and safe shared `SKILL.md` skills. What should they configure?
- **A.** Organization-wide **managed settings and policies** enforcing MCP allowlists, centralized telemetry/gateway routing, and a security/quality review bar for shared Skills.
- **B.** Ask engineers to copy-paste personal `.env` files in Slack.
- **C.** Allow any unverified public MCP server by default.
- **D.** Disable all Skills and telemetry.

---

## Answer Key & Full A/B/C/D Rationales

- **M01: B.** (**A** fails: more turns don't prevent full-fleet restarts; **B** is correct: durable per-worker checkpoints isolate retries; **C** fails: sharing full history causes context bleed; **D** fails: raw `requests` lacks durable state.)
- **M02: A.** (**A** is correct: `compact-2026-01-12` and `context-management-2025-06-27` cannot be combined; **B/C/D** are false.)
- **M03: B.** (**A** fails: higher effort doesn't guarantee fixed step order; **B** is correct: deterministic workflow + structured outputs; **C** fails: adds 5x cost for a linear flow; **D** fails: memory doesn't enforce control flow.)
- **M04: B.** (**A** fails: `4.6+` rejects assistant prefill with `400`; **B** is correct: `tool_search` keeps unused schemas out of context; **C/D** fail: brittle and error-prone.)
- **M05: B.** (**A/C** fail: mutating `Tools -> System` busts the prompt cache; **B** is correct: append deltas as new messages; **D** fails: `metadata` is not prompt context.)
- **M06: B.** (**A/C/D** fail: none persist state across separate sessions; **B** is correct: `memory_20250818` or external memory store.)
- **M07: A.** (**A** is correct: branch on stop condition; **B/C** fail: amplify cost; **D** fails: drops legitimate `429`/`529` recovery.)
- **M08: B.** (**A/C/D** fail: `enforced_spend_limit_reached` is a billing cap, not transient; **B** is correct: trip circuit breaker and alert billing.)
- **M09: B.** (**A/C/D** fail: Managed Agents is unavailable on Bedrock/Vertex/Foundry, and Foundry returns `400` on Files API; **B** is correct.)
- **M10: B.** (**A/C/D** fail: realtime calls hit `ITPM` and miss the 50% batch discount; **B** is correct: Message Batches API + prompt caching.)
- **M11: A, B.** (**A** is correct: `mcp>=2.0.0` renames `FastMCP` -> `MCPServer` and `streamablehttp_client` -> `streamable_http_client`; **B** is correct: `2026-07-28` requires OAuth 2.1 + RFC 8707/9207 + `Origin` checks; **C** fails: SEP-2577 deprecated those; **D** fails: insecure.)
- **M12: B.** (**A/C/D** fail: `Recall@50 = 0.94` proves parsing/ingestion succeeded; **B** is correct: drop from `0.94` to `0.52` at `top_5` is a ranking/reranking issue.)
- **M13: A.** (**A** is correct: Citations API is incompatible with `output_config.format`; **B/C/D** are false.)
- **M14: A.** (**A** is correct: `anthropic>=2.0` has built-in OTel tracing; **B/C/D** are false.)
- **M15: B.** (**A/D** fail: logging message bodies violates `ZDR`; **B** is correct: `NO_CONTENT` + `request-id`/tokens/`stop_reason`; **C** fails: blinds SREs.)
- **M16: B.** (**A/C/D** fail: static 1m thresholds page on noise and miss slow drift; **B** is correct: `14.4x`/`6x` multi-window burn-rate alerts on SLOs + behavioral SLIs.)
- **M17: A.** (**A** is correct: tail-based/failure-cohort sampling captures 100% of failures cheaply; **B/C/D** fail: miss rare failures or lose debug data.)
- **M18: A.** (**A** is correct: inspect SSE error frames/`stop_reason`, log `request-id`, retry `529`; **B/C/D** fail: leave truncated JSON or drop recovery.)
- **M19: B.** (**A/C/D** fail: `top_5` and MCP already succeeded; **B** is correct: generation/grounding fault.)
- **M20: B.** (**A/C/D** fail: live surgery prolongs outage, retrying `max_tokens` repeats truncation; **B** is correct: roll back first, then add evals + postmortem.)
- **M21: A.** (**A** is correct: withhold gating authority, randomize/swap order, re-calibrate kappa; **B/C/D** fail: keep an uncalibrated gate.)
- **M22: B.** (**A** fails: legacy `v0.1` API; **B** is correct: `ragas.metrics.collections` + `llm_factory` + `await scorer.ascore(...)` -> `.value`; **C/D** fail.)
- **M23: A.** (**A** is correct: `pass^k` measures all-`k` consistency; **B/C/D** do not measure multi-run reliability.)
- **M24: A.** (**A** is correct: 100% pass rate with growing defects indicates golden-set saturation and coverage gaps; **B/C/D** do not explain a stale eval suite.)
- **M25: A, B.** (**A** is correct: `<= 100K` avoids Haiku 5.5's `>100K` tier cliff; **B** is correct: `>= 512` token static prefix gives `0.1x` cache reads; **C/D** increase cost.)
- **M26: A.** (**A** is correct: parallel tool execution + `effort="low"` on simple turns cut total latency; **B/C/D** fail: `budget_tokens` returns `400` on `5.x`.)
- **M27: A.** (**A** is correct: per-tenant budget enforcement + circuit breakers isolate noisy neighbors; **B/C/D** fail.)
- **M28: A.** (**A** is correct: deterministic allowlist + least-privilege + human approval closes the exfiltration triad; **B/C/D** fail: prompts and `ZDR` are not runtime egress controls.)
- **M29: A.** (**A** is correct: `LLM08:2026` Hidden Context Exposure in OWASP LLM `2026-08-04`; **B/C/D** are incorrect.)
- **M30: A.** (**A** is correct: workload identity federation + least-privilege + audit logs; **B/C/D** leak static secrets.)
- **M31: A.** (**A** is correct: isolated sandbox with egress allowlists and no host credentials; **B/C/D** expose production.)
- **M32: A.** (**A** is correct: `--worktree` isolation + disjoint scope + overlap/test gate; **B/C/D** cause collisions.)
- **M33: A.** (**A** is correct: shadow mode -> calibration -> human oversight; **B/C/D** fail.)
- **M34: A.** (**A** is correct: bounded turns/cost, checkpoints, escalation; **B/C/D** are unsafe.)
- **M35: A.** (**A** is correct: org-wide managed settings, MCP allowlists, gateway/telemetry, Skills review bar; **B/C/D** fail.)
