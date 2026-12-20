# `CCDV-P` Mock Exam 6 (`35` Items · `60` Minutes)

This weighted `35`-item simulation mirrors the `CCDV-P` (`v1.0`) domain distribution (`D1: 6`, `D2: 7`, `D3: 4`, `D4: 4`, `D5: 4`, `D6: 3`, `D7: 3`, `D8: 4`). Set a **60-minute timer**, record your answers without peeking, and then score yourself against the rubric and full A/B/C/D rationales.

**Scoring Rubric (`35` items -> `100–1,000` approximate readiness band):**
- **30–35 correct (`>= 86%`):** **Exam Ready** (equivalent to `~850+` scaled; schedule your exam).
- **26–29 correct (`74%–83%`):** **Borderline Pass** (`~720–800`; log missed items in [Error-Notebook.md](../Error-Notebook.md) and review weak domains).
- **<= 25 correct (`< 74%`):** **Not Yet Ready** (`< 720`; revisit the corresponding Domain Study Guides and [cert_diagnostics.py](../cert_diagnostics.py)).

---

## Domain 1: Advanced Agent Architecture (`M01`–`M06`)

### `M01` (`D1`)
A long-running `claude-sonnet-5-5` agent checkpoints its `messages` history (including `ThinkingBlock`s) to PostgreSQL. After a pod restarts mid-task, an unpinned model alias rolls forward to a newer snapshot, and resuming the session fails. What prevents mid-session snapshot drift on resume?
- **A.** Strip all `ThinkingBlock`s from the PostgreSQL checkpoint whenever the pod restarts.
- **B.** Pin the exact `model_id` in each checkpoint so resume replays on the same model.
- **C.** Switch from `thinking={"type": "adaptive"}` to `budget_tokens=2048` on pod restart.
- **D.** Re-summarize the PostgreSQL checkpoint into a fresh `system` prompt on every restart.

### `M02` (`D1`)
A developer migrates a legacy `claude-3-7-sonnet` agent to `claude-sonnet-5-5`. The old code passes `{"role": "assistant", "content": "{"}` as an assistant prefill to force JSON output, and the API returns `HTTP 400`. What is the required migration?
- **A.** Increase `max_tokens` to `16,384` and move `"{"` into the `system` prompt's final line.
- **B.** Switch to `tool_choice={"type": "any"}` with `thinking={"type": "adaptive"}` enabled.
- **C.** Move `"{"` to `metadata.user_id` so the SDK injects it after the first response chunk.
- **D.** Drop assistant prefill (`400` on `4.6+`) and use `output_config.format` / `.parse()`.

### `M03` (`D1`)
A customer-onboarding agent uses 8 autonomous turns (`$0.18/run`) to run 3 predictable CRM lookups and 1 welcome-email draft, while a troubleshooting agent handles unpredictable multi-system diagnostics. Which refactor optimizes cost and reliability?
- **A.** Convert both onboarding and troubleshooting into static deterministic workflows without tools.
- **B.** Raise `output_config={"effort": "max"}` on onboarding so it finishes in 2 autonomous turns.
- **C.** Merge onboarding and troubleshooting into one shared supervisor prompt with `memory_20250818`.
- **D.** Make onboarding a deterministic workflow; keep troubleshooting agentic.

### `M04` (`D1`)
A financial-ops supervisor agent delegates wire-transfer preparation to a worker subagent and must pause for human-in-the-loop (`HITL`) approval before executing the transfer, without holding an HTTP connection open for hours. What pattern works?
- **A.** Keep the HTTP request open with `timeout=14400` while polling stdin in the worker container.
- **B.** Persist pending state + token, return `awaiting_approval`, and resume asynchronously.
- **C.** Ask the model to wait 10 turns calling a `sleep` MCP tool until a human edits the database.
- **D.** Disable HITL approval and rely on `effort="max"` to verify the wire-transfer amount.

### `M05` (`D1`)
A support agent has 95 internal tools, and its `system` prompt is 1,200 tokens. To save tokens, the team wants to keep unused tool schemas out of context *and* preserve prompt cache hits on `claude-sonnet-5-5`. Which combination works?
- **A.** Reorder `tools` alphabetically on every turn based on the user's latest message intent.
- **B.** Inject only the top 3 matching tools into `system` dynamically on every conversation turn.
- **C.** Use `tool_search` with a stable `Tools -> System` prefix above the cache floor.
- **D.** Place all 95 tool schemas in an `assistant` prefill turn so they are cached across sessions.

### `M06` (`D1`)
A developer enables `thinking={"type": "adaptive"}` on `claude-sonnet-5-5` and sets `tool_choice={"type": "tool", "name": "lookup_order"}` on turn 1, receiving `HTTP 400`. Why?
- **A.** `lookup_order` must be declared inside `messages` rather than the top-level `tools` array.
- **B.** `tool_choice` requires `budget_tokens=1024` whenever adaptive thinking is enabled.
- **C.** With thinking enabled, `tool_choice` allows only `"auto"` or `"none"`.
- **D.** `tool_choice` is unsupported on `claude-sonnet-5-5` and only works on `claude-haiku-5-5`.

---

## Domain 2: Production Integration, Reliability & Grounding (`M07`–`M13`)

### `M07` (`D2`)
A team designs a cross-cloud failover architecture (Anthropic first-party -> Amazon Bedrock -> Microsoft Foundry) for two workloads: (1) a stateful `Claude Managed Agents` workflow, and (2) a stateless PDF extractor using `Files API`. Which two statements are accurate? *(Select TWO.)*
- **A.** `Claude Managed Agents` (`managed-agents-2026-04-01`) is unavailable on Vertex AI and Foundry (and only Public Preview on Bedrock AgentCore), so workload 1 cannot fail over to Foundry as-is.
- **B.** `Files API` `file_id`s created on Anthropic first-party work natively on Foundry and Bedrock.
- **C.** Microsoft Foundry returns `HTTP 400` on `Files API` calls, so workload 2 must pass inline base64/document bytes or use a parity-verified fallback path.
- **D.** Bedrock requires `budget_tokens=2048` on `claude-sonnet-5-5`.

### `M08` (`D2`)
During a 20-minute `HTTP 529` overload on `claude-opus-5-5`, an interactive customer-support bot's primary circuit breaker trips. Which graceful degradation pattern preserves user experience without dropping all requests?
- **A.** Keep the circuit closed and retry `claude-opus-5-5` 15 times per user request with 1s backoff.
- **B.** Degrade to a pre-tested fallback model (`sonnet-5-5`) or cached responses with a status flag.
- **C.** Return raw `HTTP 529` stack traces to the browser and ask the user to refresh every 10 seconds.
- **D.** Switch the interactive chat endpoint to the asynchronous 24-hour Message Batches API.

### `M09` (`D2`)
A team upgrades a `claude-4-5-sonnet` pipeline to `claude-opus-5-5` and leaves `thinking={"type": "enabled", "budget_tokens": 4096}` in the request payload. What happens?
- **A.** `budget_tokens` is silently mapped to `output_config={"effort": "high"}` on `5.x` models.
- **B.** Latency improves by 40% automatically because `budget_tokens` caps adaptive reasoning.
- **C.** `budget_tokens` tokens are billed at the `0.1x` prompt-cache read rate on `claude-opus-5-5`.
- **D.** `HTTP 400`; `4.7+`/`5.x` reject `budget_tokens` and require adaptive thinking.

### `M10` (`D2`)
A webhook-driven document processor receives 5,000-document bursts at 9:00 AM daily, spiking past `OTPM` limits and causing `HTTP 429` retry storms. Which architecture smooths burst load?
- **A.** Buffer jobs in a durable queue with bounded workers and token-bucket backpressure.
- **B.** Fire all 5,000 `.create()` calls concurrently with `max_retries=20` and no client concurrency cap.
- **C.** Switch from `messages.create()` to `messages.stream()` while keeping 5,000 parallel workers.
- **D.** Disable `OTPM` rate-limit retries and drop any document that receives `HTTP 429` at 9:00 AM.

### `M11` (`D2`)
A team migrates a contract-review service from `claude-sonnet-4-5` to `claude-sonnet-5-5` (`thinking={"type": "adaptive"}`). Offline evals pass, so how should they roll out to production safely?
- **A.** Cut over 100% of traffic immediately and disable `max_tokens_rate` alerts for 24 hours.
- **B.** Canary `5% -> 25% -> 100%` gated by behavioral SLIs with instant rollback to `4-5`.
- **C.** Route 50% of traffic to `claude-sonnet-5-5` with `budget_tokens=4096` enabled for parity.
- **D.** Run `claude-sonnet-5-5` only on `HTTP 529` retries from `claude-sonnet-4-5`.

### `M12` (`D2`)
A RAG pipeline splits 200-page financial PDFs using naive 500-character fixed-window chunking, tearing multi-row balance-sheet tables in half and causing `Recall@50 = 0.41`. What fixes the retrieval stage?
- **A.** Raise `output_config={"effort": "max"}` on the generator model to reconstruct torn tables.
- **B.** Use structure-aware parsing (`docling`) with table-preserving chunking and metadata.
- **C.** Enable `citations={"enabled": True}` on the generator without changing the chunker.
- **D.** Lower the cross-encoder reranker cutoff from `top_5` to `top_2` after retrieval.

### `M13` (`D2`)
A legal-research RAG system returns low-similarity chunks (`cosine_sim < 0.35`) when users ask out-of-scope tax questions, and the generator still guesses an answer. Which grounding mechanism prevents low-confidence hallucinations?
- **A.** Enforce a retrieval-similarity / reranker confidence threshold that triggers explicit abstention.
- **B.** Increase `temperature` to `0.9` so the generator hedges its out-of-scope tax guesses.
- **C.** Combine `citations={"enabled": True}` with `output_config.format` on the same `.create()` call.
- **D.** Expand `top_k` from `5` to `50` low-similarity chunks so the model has more context to guess from.

---

## Domain 3: Observability & Production Monitoring (`M14`–`M17`)

### `M14` (`D3`)
Leadership sees a 3x monthly Anthropic bill jump but cannot tell whether the spike came from the code-review bot, the support chatbot, or the batch ETL job. Which OTel tagging pattern solves cost attribution?
- **A.** Attach `service.name`, `feature_id`, `tenant_id`, and `model_id` attributes to aggregate usage.
- **B.** Enable `gen_ai.input.messages` full-body capture so finance can grep customer prompts manually.
- **C.** Install `opentelemetry-instrumentation-genai-anthropic` alongside `anthropic==2.14.0`.
- **D.** Log only `http.status_code` at the ingress load balancer without token usage attributes.

### `M15` (`D3`)
An SRE team needs to correlate API gateway timeouts with Anthropic backend `request-id`s and MCP tool failures under Zero Data Retention (`ZDR`). Which structured logging fields should every turn emit?
- **A.** Full raw `gen_ai.input.messages` and `gen_ai.output.messages` JSON bodies in stdout logs.
- **B.** Only `http.status_code` and total wall-clock latency without `gen_ai.request.id` or tool names.
- **C.** Raw SQL queries and customer email addresses whenever `isError` is `true` on an MCP tool.
- **D.** `trace_id`, `gen_ai.request.id`, `tool_name`, `isError`, `stop_reason` (`NO_CONTENT`).

### `M16` (`D3`)
A compromised client API key triggers a 10x surge in `input_tokens/min` at 3:00 AM, yet `HTTP 5xx` error rate stays `0%` until the org spend limit trips 4 hours later. Which alert catches this in minutes?
- **A.** A static `HTTP 5xx > 1%` availability burn-rate alert on the API gateway.
- **B.** A weekly billing-summary email sent to engineering leads every Monday morning.
- **C.** A `TTFT > 2.0s` p99 latency alert on streaming responses across all model endpoints.
- **D.** Anomaly alerts on `ITPM`/`OTPM` token burn and tenant spend velocity.

### `M17` (`D3`)
P99 latency doubles from `4s` to `8s` on `HTTP 200` requests, so error-only tail sampling captures zero slow healthy traces. How should sampling be adjusted?
- **A.** Tail-sample 100% of traces above the p95/p99 latency SLO plus error cohorts.
- **B.** Lower head-based random sampling from `2%` to `0.1%` to reduce collector CPU load.
- **C.** Drop all MCP child spans so only outer HTTP gateway timestamps are exported.
- **D.** Sample `100%` of `HTTP 400` responses while discarding all `HTTP 200` traces.

---

## Domain 4: Advanced Debugging & Incident Response (`M18`–`M21`)

### `M18` (`D4`)
Traces of a 2-agent system (Planner + Executor) show Planner delegating `"verify schema"` to Executor, which delegates `"confirm schema"` back to Planner until `max_turns` expires. What is the fix?
- **A.** Increase `max_turns` from `15` to `100` so the two peers eventually agree on the schema.
- **B.** Merge Planner and Executor into one prompt with `effort="low"` and no tool definitions.
- **C.** Enforce `max_handoff_depth` and terminal ownership in the orchestrator.
- **D.** Disable distributed tracing on inter-agent handoffs to reduce loop latency.

### `M19` (`D4`)
`stop_reason="refusal"` jumps from `0.1%` to `6%` on benign medical-billing tickets after a RAG update. Trace inspection reveals retrieved `document` chunks now include raw unredacted patient notes with trigger words. What is the diagnosis?
- **A.** Indirect safety-triggering from noisy chunks; sanitize chunks and audit cohorts.
- **B.** `max_tokens` is set too low on the billing-ticket classifier, causing `stop_reason="refusal"`.
- **C.** `anthropic==2.14.0` native OTel instrumentation is rewriting `end_turn` as `refusal`.
- **D.** Prompt caching on the `Tools -> System` prefix is returning stale refusals from other tenants.

### `M20` (`D4`)
Anthropic's status page reports elevated `HTTP 529` errors in `us-east`, impacting 35% of live traffic. What is the right immediate incident-response sequence?
- **A.** Rewrite system prompts in production to use fewer tokens until `us-east` recovers.
- **B.** Activate pre-tested failover/degradation, update status, and monitor SLIs.
- **C.** Increase `max_retries` to `25` with `0ms` backoff so requests force through `us-east`.
- **D.** Mute all `529` burn-rate alerts for 2 hours and wait for automatic recovery.

### `M21` (`D4`)
An MCP `search_inventory` tool returns `isError: true` with `"0 items found"` for an out-of-stock SKU, causing the agent to abort the entire checkout workflow as a system outage. What is the fix?
- **A.** Retry `search_inventory` 10 times with exponential backoff whenever `"0 items found"` returns.
- **B.** Strip all `isError` flags from MCP responses in the harness so tools never report failures.
- **C.** Return `isError: false` with `count: 0` for 0 hits; reserve `isError: true` for crashes.
- **D.** Migrate the server from `MCPServer` (`mcp>=2.0.0`) back to `FastMCP` (`mcp 1.x`).

---

## Domain 5: Evaluation Engineering & QA (`M22`–`M25`)

### `M22` (`D5`)
An agent passes final-answer accuracy evals (`90%`) in CI, yet in production it calls `delete_draft` before `save_backup` 15% of the time. Which offline eval addition catches this?
- **A.** Trajectory assertions verifying required tool-call ordering and preconditions in CI.
- **B.** Computing `BLEU-4` on the final assistant text message after all tools have finished.
- **C.** Switching the final-answer judge from `claude-sonnet-5-5` to `claude-haiku-5-5`.
- **D.** Raising `pass@5` threshold from `90%` to `95%` on the same final-text-only eval.

### `M23` (`D5`)
Before building an LLM-as-judge, two human domain experts label 100 outputs and achieve `cohens_kappa = 0.31` disagreement. What must happen before prompting the LLM judge?
- **A.** Deploy the LLM judge immediately and average its scores with one of the two human raters.
- **B.** Lower the CI/CD release threshold to `50%` to compensate for human label noise.
- **C.** Align human raters (`kappa >= 0.75–0.80`) on a clear rubric before calibrating.
- **D.** Switch the LLM judge to `effort="max"` so it resolves the human rubric ambiguity itself.

### `M24` (`D5`)
A production chatbot handles 200,000 daily conversations with no explicit thumbs-up/down UI. How should the team measure live quality continuously?
- **A.** Rely exclusively on `HTTP 200` rate and `TTFT` p50 as proxies for answer quality.
- **B.** Re-run the static 50-item offline golden set every hour against staging.
- **C.** Ask engineers to read 10 random unredacted customer chats manually each Friday.
- **D.** Stratified live sampling scored by a calibrated judge + periodic human audit.

### `M25` (`D5`)
A prompt update raises `Faithfulness` from `0.88` to `0.94`, but `refusal_rate` on valid edge-case queries rises from `1%` to `9%`. Should the CI/CD gate pass?
- **A.** Yes—`Faithfulness` improved by `+0.06`, which outweighs an `8%` rise in false refusals.
- **B.** Yes—if average `TTFT` stayed below `500ms` during the CI evaluation run.
- **C.** No—release gates must enforce multi-metric floors (groundedness AND false-refusal ceiling).
- **D.** No—unless `output_config={"effort": "low"}` is set on the CI evaluation runner.

---

## Domain 6: Cost & Latency Optimization at Scale (`M26`–`M28`)

### `M26` (`D6`)
A coding-assistant fleet has a 6,000-token static `Tools -> System` prefix. Interactive users pause 12–20 minutes between turns, causing `5m` TTL cache misses (`0%` read rate). Which two actions fix cache hit rate and cost? *(Select TWO.)*
- **A.** Switch `cache_control` TTL from `5m` to `1h` so the prefix survives 12–20 minute idle pauses.
- **B.** Disable prompt caching completely so `1.25x` cache-write surcharges are avoided.
- **C.** Insert a per-turn UTC timestamp at the top of `system` to keep context fresh.
- **D.** Keep the `Tools -> System` prefix byte-identical across turns above the model's cache floor.

### `M27` (`D6`)
A multi-turn agent's `total_latency` climbs from `3s` on turn 1 to `22s` on turn 18 as conversation history reaches `170K` tokens and `effort="max"` runs on every turn. Which change cuts late-turn latency most?
- **A.** Increase `max_tokens` to `64,000` on turns 10–18 so the model finishes in fewer turns.
- **B.** Enable `compact-2026-01-12` (or `clear_tool_uses`) and reserve `effort="high"/"max"` for planning.
- **C.** Pass `budget_tokens=1024` on `claude-sonnet-5-5` starting at turn 10.
- **D.** Disable `messages.stream()` on turns 10–18 so HTTP buffering overhead is eliminated.

### `M28` (`D6`)
A product manager estimates cost as `1x` input + `1x` output per user query, but the actual bill is `9x` higher because each query triggers an average of 5 tool-loop turns and 3 parallel subagents. What was missing from the cost model?
- **A.** `HTTP 429` retries are billed at `9x` the standard input token rate.
- **B.** `NO_CONTENT` mode in OpenTelemetry adds an `8x` metadata surcharge per span.
- **C.** Cumulative multi-turn re-prefill and subagent fan-out multipliers (and cache assumptions).
- **D.** `ThinkingBlock` signatures are billed as separate `opus-5-5` output tokens on every turn.

---

## Domain 7: Runtime Guardrails & Production Security (`M29`–`M31`)

### `M29` (`D7`)
Before launching a customer-facing banking agent, the security team runs an adversarial red-team exercise. Which test suite provides meaningful adversarial coverage?
- **A.** Running `unittest` on happy-path JSON schema parsing with synthetic benign inputs.
- **B.** Checking `TTFT` and `ITPM` throughput under 1,000 identical `"What is my balance?"` prompts.
- **C.** Verifying that `claude-sonnet-5-5` rejects `budget_tokens` with `HTTP 400`.
- **D.** Testing indirect prompt injection, exfiltration triads, tool-argument smuggling, and jailbreaks.

### `M30` (`D7`)
An analytics agent only needs `SELECT` access to 2 reporting views, yet its MCP database connector authenticates with a shared `db_admin` role holding `DROP` and `ALTER` privileges. What fixes this identity/permissioning flaw?
- **A.** Add `"Never run DROP or ALTER statements"` at the top of the analytics agent's `system` prompt.
- **B.** Keep the shared `db_admin` role and enable `ZDR` (`NO_CONTENT` mode) in OpenTelemetry.
- **C.** Switch `output_config={"effort": "max"}` so the agent double-checks generated SQL queries.
- **D.** Scope a read-only `SELECT` role on the 2 views with per-agent identity and audit logging.

### `M31` (`D7`)
A strict regex + classifier output filter blocks `18%` of legitimate SQL-tutorial responses as `"SQL injection"`, frustrating users. How should the guardrail be tuned?
- **A.** Measure precision/recall on benign vs. adversarial cohorts and separate text from tool hooks.
- **B.** Disable all input/output guardrails and SQL-execution hooks across the entire platform.
- **C.** Instruct the model in `system` to avoid mentioning SQL keywords like `SELECT` or `DROP`.
- **D.** Raise `output_config={"effort": "low"}` so the model writes shorter SQL explanations.

---

## Domain 8: Agent Fleet Operations for Software Delivery (`M32`–`M35`)

### `M32` (`D8`)
Fleet telemetry for 12 parallel Claude Code agents shows a `35%` task failure rate concentrated on tasks touching a legacy C++ build step, while Python tasks succeed `95%` of the time. What does this telemetry indicate?
- **A.** All 12 agents need `effort="max"` to understand C++ header files.
- **B.** `--worktree` isolation is incompatible with C++ repositories.
- **C.** A missing C++ toolchain/dependency in the agent environment, not a model failure.
- **D.** `claude -p` requires `--permission-mode bypassPermissions` to compile C++ binaries.

### `M33` (`D8`)
An event-driven `claude -p` responder triggers on `PagerDuty` production alerts. Should it have write access to `terraform apply` and production DB migrations?
- **A.** Yes—give it `--permission-mode bypassPermissions` so outages resolve without human delay.
- **B.** Yes—if `max_turns` is capped at `10` and `effort` is set to `"high"`.
- **C.** No—scope it to read-only diagnostics and draft PRs, requiring human approval for mutations.
- **D.** No—disable `claude -p` on `PagerDuty` alerts and route alerts only to email digests.

### `M34` (`D8`)
During shadow-mode AI code review across 500 PRs, the AI flags 400 issues, of which human reviewers confirm 80 as real bugs and dismiss 320 as style nitpicks. What should the team do before enabling merge gates?
- **A.** Filter nitpick rules to raise precision, tune on confirmed cohorts, and gate only high-signal bugs.
- **B.** Enable hard merge gates immediately on all 400 findings so developers fix style nitpicks too.
- **C.** Auto-merge any PR where the AI reviewer leaves fewer than 5 style nitpick comments.
- **D.** Replace `unittest` CI checks with the uncalibrated AI code reviewer to save CI minutes.

### `M35` (`D8`)
Developers in a 250-engineer org connect Claude Code directly to personal Anthropic keys and unvetted third-party MCP servers, bypassing audit logs and DLP. What enterprise configuration fixes this?
- **A.** Send a Slack reminder asking engineers to switch to company API keys by next quarter.
- **B.** Managed settings routing traffic via a central AI gateway with workload identity + MCP allowlist.
- **C.** Block `git` and `curl` on all developer laptops while keeping personal Anthropic keys active.
- **D.** Disable OTel telemetry and shared `SKILL.md` skills across the 250-engineer org.

---

## Answer Key & Full A/B/C/D Rationales

- **M01: B.** — *Domain 1 · Pinning `model_id` in Durable Session Checkpoints*
  - **Why Correct:** Pinning the exact `model_id` inside each durable session checkpoint ensures that pod restarts resume on the same model snapshot, avoiding `ThinkingBlock` signature mismatches or behavioral drift mid-task.
  - **Why Other Options Are Incorrect:**
    - **A:** Stripping `ThinkingBlock`s from assistant history violates multi-turn signature integrity and returns `HTTP 400`.
    - **C:** `budget_tokens` is deprecated and rejected (`HTTP 400`) on `4.7+`/`5.x` models like `claude-sonnet-5-5`.
    - **D:** Re-summarizing checkpoints into `system` invalidates the `Tools -> System` cache and loses exact turn state.
  - **When to Pick Which (Exam Hint):** Always persist the pinned `model_id` alongside session checkpoints so restarts resume cleanly without mid-task model drift.

- **M02: D.** — *Domain 1 · Migrating Assistant Prefill to `output_config.format`*
  - **Why Correct:** Assistant prefill is deprecated and rejected (`HTTP 400`) on Claude `4.6+`/`5.x`; migrating to `output_config.format` (`json_schema`) or `.parse()` guarantees valid structured JSON without prefill.
  - **Why Other Options Are Incorrect:**
    - **A:** Moving `"{"` into `system` does not enforce deterministic JSON schema adherence.
    - **B:** `tool_choice={"type": "any"}` is rejected when adaptive thinking is enabled (`HTTP 400`).
    - **C:** `metadata.user_id` is request metadata, not model-visible prefill syntax.
  - **When to Pick Which (Exam Hint):** Replace legacy assistant prefills on `4.6+`/`5.x` with `output_config.format` or `.parse()`.

- **M03: D.** — *Domain 1 · Architecture Selection: Deterministic Workflow vs. Agentic Pattern*
  - **Why Correct:** Predictable 3-step CRM lookups + email drafting should be refactored into a deterministic workflow with structured outputs to slash `$0.18/run` cost and variance, while keeping unpredictable multi-system diagnostics agentic.
  - **Why Other Options Are Incorrect:**
    - **A:** Forcing unpredictable multi-system diagnostics into a static workflow breaks dynamic investigation.
    - **B:** Raising `effort="max"` increases per-turn cost without fixing the over-agentic architecture.
    - **C:** Merging two distinct domains into one prompt adds context bloat and cross-task interference.
  - **When to Pick Which (Exam Hint):** Use deterministic workflows for predictable fixed steps and reserve autonomous agents for genuinely open-ended branching.

- **M04: B.** — *Domain 1 · Asynchronous HITL Approval with Durable State*
  - **Why Correct:** Persisting pending action state and a correlation token, returning `awaiting_approval` cleanly, and resuming asynchronously upon human sign-off supports multi-hour HITL approvals without holding HTTP connections open.
  - **Why Other Options Are Incorrect:**
    - **A:** Holding an HTTP connection open for 4 hours exhausts worker threads and fails on load-balancer timeouts.
    - **C:** Polling a `sleep` MCP tool wastes turns, context tokens, and API budget.
    - **D:** `effort="max"` cannot substitute for mandatory human authorization on wire transfers.
  - **When to Pick Which (Exam Hint):** For multi-minute/hour HITL approvals, persist state + correlation token, return `awaiting_approval`, and resume asynchronously.

- **M05: C.** — *Domain 1 · `tool_search` + Stable `Tools -> System` Cache Prefix*
  - **Why Correct:** Deferred tool loading with `tool_search` keeps unused schemas out of context, while keeping the `Tools -> System` prefix byte-identical above the model's cache floor (`1024`/`2048`/`4096` tokens) preserves prompt cache hits.
  - **Why Other Options Are Incorrect:**
    - **A:** Reordering `tools` every turn busts the prompt cache at the very first layer (`Tools`).
    - **B:** Mutating `system` every turn invalidates the `System` cache and all downstream messages.
    - **D:** `assistant` prefill is rejected (`HTTP 400`) on `4.6+`/`5.x` and does not register callable tools.
  - **When to Pick Which (Exam Hint):** Combine `tool_search` with a stable, unmutated `Tools -> System` prefix above the cache floor.

- **M06: C.** — *Domain 1 · `tool_choice` Constraints with Adaptive Thinking*
  - **Why Correct:** When thinking is enabled (`thinking={"type": "adaptive"}`), the Messages API only supports `tool_choice` `"auto"` or `"none"`; forcing `"any"` or a specific `"tool"` triggers `HTTP 400`.
  - **Why Other Options Are Incorrect:**
    - **A:** Tools are always declared in the top-level `tools` array, never inside `messages`.
    - **B:** `budget_tokens` is deprecated and rejected (`HTTP 400`) on `claude-sonnet-5-5`.
    - **D:** `tool_choice` is supported on `claude-sonnet-5-5` (including `"auto"`/`"none"` with thinking, or `"any"`/`"tool"` when thinking is disabled).
  - **When to Pick Which (Exam Hint):** With thinking enabled, only `tool_choice` `"auto"` and `"none"` are valid; `"any"` and `"tool"` return `HTTP 400`.

- **M07: A, C.** — *Domain 2 · Cross-Cloud Failover Invariants (`Managed Agents` & `Files API`)*
  - **Why Correct:** `Claude Managed Agents` (`managed-agents-2026-04-01`) is GA on first-party API, in Public Preview on Amazon Bedrock (AgentCore), and unavailable on Vertex AI and Foundry (**A**), and Microsoft Foundry returns `HTTP 400` on `Files API` calls, requiring inline base64/document bytes on fallback (**C**).
  - **Why Other Options Are Incorrect:**
    - **B:** `file_id`s are platform-scoped and not portable across Anthropic first-party, Bedrock, and Foundry.
    - **D:** `budget_tokens` is deprecated and rejected on `4.7+`/`5.x` (`claude-sonnet-5-5`) across providers.
  - **When to Pick Which (Exam Hint):** Verify cloud parity before routing `Managed Agents` (GA on 1P, Public Preview on Bedrock AgentCore, unavailable on Vertex/Foundry) and `Files API` (`HTTP 400` on Foundry) on cross-cloud failover paths; pass inline document bytes and parity-test payloads.

- **M08: B.** — *Domain 2 · Graceful Degradation When Circuit Breakers Trip*
  - **Why Correct:** When a primary circuit breaker trips during a 20-minute `529` outage on `claude-opus-5-5`, degrading gracefully to a pre-tested fallback model (`claude-sonnet-5-5`) or cached responses with a degraded-mode indicator maintains service availability.
  - **Why Other Options Are Incorrect:**
    - **A:** Retrying 15 times against an overloaded primary model worsens latency and prolongs the outage.
    - **C:** Exposing raw `529` stack traces degrades UX and leaks internal details.
    - **D:** The 24-hour asynchronous Message Batches API cannot serve synchronous interactive chat.
  - **When to Pick Which (Exam Hint):** Pair circuit breakers with pre-tested fallback models or cached responses for graceful degradation during sustained outages.

- **M09: D.** — *Domain 2 · `budget_tokens` Rejection on `4.7+`/`5.x` Models*
  - **Why Correct:** Claude `4.7+`/`5.x` models (`claude-opus-5-5`) reject `budget_tokens` with `HTTP 400` and require `thinking={"type": "adaptive"}` paired with `output_config={"effort": ...}`.
  - **Why Other Options Are Incorrect:**
    - **A:** The API does not silently map `budget_tokens` to `effort="high"`; it returns `HTTP 400`.
    - **B:** `budget_tokens` causes immediate `400` errors rather than improving latency.
    - **C:** Invalid `400` requests are rejected before billing cache-read rates.
  - **When to Pick Which (Exam Hint):** Upgrading `4.5 -> 5.x` requires replacing `budget_tokens` with `thinking={"type": "adaptive"}` + `output_config={"effort": ...}`.

- **M10: A.** — *Domain 2 · Queueing & Backpressure for Burst Workloads*
  - **Why Correct:** Buffering 9:00 AM document bursts in a durable queue with bounded concurrency workers and token-bucket rate-limiting/backpressure smooths `OTPM` spikes and prevents `HTTP 429` retry storms.
  - **Why Other Options Are Incorrect:**
    - **B:** Firing 5,000 concurrent requests with `max_retries=20` amplifies `429` retry storms.
    - **C:** Streaming with 5,000 parallel workers still breaches `OTPM` limits at 9:00 AM.
    - **D:** Dropping documents on `429` causes silent data loss.
  - **When to Pick Which (Exam Hint):** Smooth predictable burst workloads with durable queues, bounded worker concurrency, and token-bucket backpressure.

- **M11: B.** — *Domain 2 · Progressive Canary Rollout & Automated Rollback*
  - **Why Correct:** Even after offline evals pass, migrating `4-5 -> 5-5` should use progressive canary traffic (`5% -> 25% -> 100%`) gated by behavioral SLIs (`schema_failure_rate`, `max_tokens_rate`, `refusal_rate`) with instant rollback to the pinned `4-5` ID.
  - **Why Other Options Are Incorrect:**
    - **A:** Cutting over 100% while disabling `max_tokens_rate` alerts maximizes blast radius.
    - **C:** `budget_tokens=4096` triggers `HTTP 400` on `claude-sonnet-5-5`.
    - **D:** Running `5-5` only as a `529` retry fallback leaves primary traffic unmigrated and untested.
  - **When to Pick Which (Exam Hint):** Roll out model migrations progressively (`5% -> 25% -> 100%`) behind behavioral SLI gates and pinned rollback targets.

- **M12: B.** — *Domain 2 · Structure-Aware Parsing for Low `Recall@50`*
  - **Why Correct:** Low `Recall@50` (`0.41`) isolates the failure to early ingestion/chunking; structure-aware parsing (`docling`) with table-preserving chunking and metadata keeps multi-row financial tables intact.
  - **Why Other Options Are Incorrect:**
    - **A:** Raising generator `effort` cannot recover table rows that were never retrieved in the top 50 chunks.
    - **C:** `citations` operates during generation after retrieval has already failed.
    - **D:** Lowering reranker cutoff to `top_2` shrinks context when `Recall@50` itself is only `0.41`.
  - **When to Pick Which (Exam Hint):** Low `Recall@50` = ingestion/chunking/embedding/index failure; fix with structure-aware parsing (`docling`) rather than reranking or generator tuning.

- **M13: A.** — *Domain 2 · Retrieval Confidence Thresholds & Abstention*
  - **Why Correct:** Enforcing a retrieval-similarity or reranker confidence threshold that triggers an explicit abstention/uncertainty response before generation stops the model from guessing on out-of-scope queries.
  - **Why Other Options Are Incorrect:**
    - **B:** Raising `temperature` to `0.9` increases hallucination variance on out-of-scope prompts.
    - **C:** `citations` and `output_config.format` are incompatible on the same request (`HTTP 400`).
    - **D:** Passing 50 low-similarity chunks floods the context with irrelevant noise.
  - **When to Pick Which (Exam Hint):** Gate RAG generation with retrieval/reranker confidence thresholds and explicit abstention when evidence falls below floor.

- **M14: A.** — *Domain 3 · Cohort Cost Attribution via OTel Span Attributes*
  - **Why Correct:** Attaching `service.name`, `feature_id`, `tenant_id`, and `model_id` attributes to every OTel span lets teams slice `gen_ai.usage.*` token spend cleanly across bots, features, and batch jobs.
  - **Why Other Options Are Incorrect:**
    - **B:** Capturing full customer prompts violates `ZDR` and does not automate per-feature cost dashboards.
    - **C:** Stacking `opentelemetry-instrumentation-genai-anthropic` on `anthropic==2.14.0` causes 2x span/token double-counting.
    - **D:** Load-balancer status codes lack token counts and feature-level attribution.
  - **When to Pick Which (Exam Hint):** Tag every request with `service.name`, `feature_id`, `tenant_id`, and `model_id` for accurate fleet cost attribution.

- **M15: D.** — *Domain 3 · ZDR-Compliant Structured Correlation Logging*
  - **Why Correct:** Emitting `trace_id`, `gen_ai.request.id`, `tool_name`, `isError`, `stop_reason`, and `duration_ms` in `NO_CONTENT` mode correlates gateway timeouts with Anthropic backend IDs and MCP failures without violating `ZDR`.
  - **Why Other Options Are Incorrect:**
    - **A:** Logging raw `gen_ai.input.messages` and `gen_ai.output.messages` violates `ZDR`.
    - **B:** Omitting `gen_ai.request.id` and `tool_name` prevents correlating gateway timeouts with Anthropic or MCP failures.
    - **C:** Logging raw SQL and customer emails on tool errors leaks PII and violates `ZDR`.
  - **When to Pick Which (Exam Hint):** Under `ZDR`, correlate across layers using `trace_id` + `gen_ai.request.id` + `tool_name` + `isError` + `stop_reason` + `duration_ms`.

- **M16: D.** — *Domain 3 · Token-Burn & Spend-Velocity Anomaly Alerts*
  - **Why Correct:** Rate-of-change / anomaly alerts on `ITPM`/`OTPM` token consumption and per-tenant spend velocity detect compromised keys in minutes, even when `HTTP 5xx` error rate is `0%`.
  - **Why Other Options Are Incorrect:**
    - **A:** `HTTP 5xx` alerts stay silent when abused requests succeed with `HTTP 200`.
    - **B:** A weekly billing email arrives days after the org spend cap has already tripped.
    - **C:** `TTFT` latency does not flag high-volume authorized-looking token spikes.
  - **When to Pick Which (Exam Hint):** Always pair availability SLIs with `ITPM`/`OTPM` and spend-velocity anomaly alerts to catch runaway loops or leaked keys fast.

- **M17: A.** — *Domain 3 · Latency-Threshold Tail Sampling for Slow `HTTP 200` Traces*
  - **Why Correct:** Adding latency-threshold tail sampling—retaining 100% of traces exceeding the p95/p99 latency SLO alongside error cohorts—captures slow `HTTP 200` requests without storing 100% of healthy fast traffic.
  - **Why Other Options Are Incorrect:**
    - **B:** Lowering head-based sampling to `0.1%` captures even fewer slow p99 traces.
    - **C:** Dropping MCP child spans hides which downstream tool caused the `4s -> 8s` regression.
    - **D:** Sampling only `HTTP 400` misses `HTTP 200` latency regressions completely.
  - **When to Pick Which (Exam Hint):** Tail-based sampling must retain both **failure cohorts** AND **latency-SLO-breaching traces** (`> p95/p99`).

- **M18: C.** — *Domain 4 · Preventing Circular Peer Delegation with Depth Limits*
  - **Why Correct:** Unbounded circular delegation between Planner and Executor requires enforcing a DAG/depth limit (`max_handoff_depth`) and explicit terminal ownership in the orchestrator.
  - **Why Other Options Are Incorrect:**
    - **A:** Raising `max_turns` to `100` wastes 85 more turns on the same ping-pong loop.
    - **B:** Merging into one prompt with no tools breaks the schema-verification workflow.
    - **D:** Disabling tracing hides the loop without stopping it.
  - **When to Pick Which (Exam Hint):** Prevent multi-agent ping-pong loops deterministically with `max_handoff_depth` and clear terminal ownership.

- **M19: A.** — *Domain 4 · Diagnosing Indirect Safety Refusals from Noisy RAG Chunks*
  - **Why Correct:** Because `refusal` jumped right after a RAG update introduced raw unredacted patient notes containing trigger words, the fault is indirect safety-triggering from noisy retrieved chunks; filter/sanitize chunks and audit refusal cohorts.
  - **Why Other Options Are Incorrect:**
    - **B:** `max_tokens` truncation emits `stop_reason="max_tokens"`, not `stop_reason="refusal"`.
    - **C:** OTel instrumentation observes `stop_reason`; it does not mutate `end_turn` into `refusal`.
    - **D:** Prompt caching does not serve another tenant's refusal responses.
  - **When to Pick Which (Exam Hint):** When `refusal_rate` spikes after a RAG change, inspect retrieved chunks for unredacted or adversarial trigger text.

- **M20: B.** — *Domain 4 · Regional Provider Degradation Incident Response*
  - **Why Correct:** During an active upstream `HTTP 529` regional outage (`us-east`), activate pre-tested cross-region/cross-provider failover or graceful degradation, publish a status-page update with impact/ETA, and monitor recovery SLIs.
  - **Why Other Options Are Incorrect:**
    - **A:** Rewriting system prompts does not resolve an upstream regional `529` capacity outage.
    - **C:** Retrying 25 times with `0ms` backoff worsens overload and blocks worker threads.
    - **D:** Muting alerts leaves on-call blind while 35% of live users fail.
  - **When to Pick Which (Exam Hint):** On confirmed upstream regional degradation: activate pre-tested failover/degradation -> communicate status -> monitor recovery SLIs.

- **M21: C.** — *Domain 4 · `isError: false` for Empty Search Hits*
  - **Why Correct:** Returning `isError: false` with `{"items": [], "count": 0}` tells the model the search succeeded with 0 inventory so it can offer alternatives, reserving `isError: true` for actual tool execution crashes.
  - **Why Other Options Are Incorrect:**
    - **A:** Retrying `search_inventory` 10 times for an out-of-stock SKU wastes latency and still returns 0 items.
    - **B:** Hiding all `isError` flags prevents the agent from detecting real database or network crashes.
    - **D:** `FastMCP` is the deprecated `1.x` symbol and does not change tool semantics.
  - **When to Pick Which (Exam Hint):** Empty search = `isError: false` + structured `count: 0`; actual crash/timeout = `isError: true`.

- **M22: A.** — *Domain 5 · Trajectory & Precondition Assertions in Agentic Evals*
  - **Why Correct:** Final-text accuracy alone misses unsafe tool ordering; adding CI trajectory assertions verifies that `save_backup` always precedes `delete_draft` and preconditions hold.
  - **Why Other Options Are Incorrect:**
    - **B:** `BLEU-4` on final text cannot inspect intermediate tool-call order.
    - **C:** Swapping the final-answer judge model does not add tool-trajectory assertions.
    - **D:** Raising `pass@5` on final text still ignores whether `delete_draft` ran before `save_backup`.
  - **When to Pick Which (Exam Hint):** Evaluate agents on **both** final outcome AND tool-call trajectory/precondition invariants.

- **M23: C.** — *Domain 5 · Aligning Human Inter-Rater Reliability (`cohens_kappa`) First*
  - **Why Correct:** With human raters at `cohens_kappa = 0.31`, the rubric itself is ambiguous; the team must clarify the rubric and align human raters (`kappa >= 0.75–0.80`) before calibrating an LLM judge.
  - **Why Other Options Are Incorrect:**
    - **A:** Deploying an LLM judge against noisy `0.31` human labels automates inconsistency.
    - **B:** Lowering the CI threshold masks broken releases without fixing rubric ambiguity.
    - **D:** `effort="max"` cannot resolve conflicting human definitions of quality.
  - **When to Pick Which (Exam Hint):** Fix human inter-rater reliability (`cohens_kappa >= 0.75–0.80`) before building or calibrating an LLM-as-judge.

- **M24: D.** — *Domain 5 · Continuous Live Quality Measurement Without User Feedback UI*
  - **Why Correct:** Stratified live-traffic sampling across task cohorts scored by a calibrated offline judge—plus periodic human expert audit—measures live production quality continuously without requiring explicit user thumbs-up/down UI.
  - **Why Other Options Are Incorrect:**
    - **A:** `HTTP 200` and `TTFT` measure infrastructure health, not answer correctness.
    - **B:** Re-running a static 50-item golden set in staging does not measure live production traffic drift.
    - **C:** Reading 10 unredacted chats manually lacks statistical stratification and may violate privacy policies.
  - **When to Pick Which (Exam Hint):** Without explicit user feedback UI, measure live quality via stratified live-traffic sampling + calibrated judge + periodic human audit.

- **M25: C.** — *Domain 5 · Multi-Metric CI/CD Release Gate Floors*
  - **Why Correct:** Release gates must enforce multi-metric floors (both `Faithfulness` AND a false-refusal ceiling); a `1% -> 9%` jump in false refusals blocks release even though `Faithfulness` improved.
  - **Why Other Options Are Incorrect:**
    - **A:** Allowing an `8%` false-refusal regression degrades valid user task completion.
    - **B:** `TTFT < 500ms` does not excuse a `9%` false-refusal rate.
    - **D:** Changing `effort="low"` on the CI runner alters evaluation behavior rather than enforcing multi-metric gates.
  - **When to Pick Which (Exam Hint):** Enforce multi-metric CI/CD release floors (quality + groundedness + false-refusal ceiling + latency/cost) so one metric cannot hide a regression.

- **M26: A, D.** — *Domain 6 · `1h` Cache TTL & Prefix Stability*
  - **Why Correct:** Switching `cache_control` TTL from `5m` to `1h` keeps the 6,000-token prefix warm across 12–20 minute user pauses (**A**), and keeping the `Tools -> System` prefix byte-identical above the model's cache floor ensures consistent cache reads (**D**).
  - **Why Other Options Are Incorrect:**
    - **B:** Disabling caching forfeits `0.1x` read savings on a 6,000-token static prefix.
    - **C:** Inserting a per-turn UTC timestamp at the top of `system` invalidates the cache on every turn.
  - **When to Pick Which (Exam Hint):** When user idle gaps exceed 5 minutes (`12–20m`), switch `cache_control` to `1h` TTL and keep `Tools -> System` byte-identical.

- **M27: B.** — *Domain 6 · Bounding Late-Turn Latency via Compaction & Effort Tuning*
  - **Why Correct:** Enabling `compact-2026-01-12` (or `clear_tool_uses_20250919`) prevents history from swelling to `170K` tokens, while reserving `effort="high"/"max"` for complex planning turns cuts late-turn generation latency.
  - **Why Other Options Are Incorrect:**
    - **A:** Raising `max_tokens` to `64,000` does not shrink `170K` input prefill or `effort="max"` thinking latency.
    - **C:** `budget_tokens` is deprecated and rejected (`HTTP 400`) on `claude-sonnet-5-5`.
    - **D:** Disabling streaming worsens perceived `TTFT` without reducing total server latency.
  - **When to Pick Which (Exam Hint):** When latency climbs across turns, bound context growth (`compact` / `clear_tool_uses`) and lower `effort` on routine turns.

- **M28: C.** — *Domain 6 · Fleet Cost Modeling for Multi-Turn & Subagent Fan-Out*
  - **Why Correct:** Accurate agentic cost forecasting must model cumulative multi-turn context re-prefill (5 loops) and parallel subagent fan-out multipliers (3 subagents) alongside prompt-cache hit assumptions.
  - **Why Other Options Are Incorrect:**
    - **A:** `HTTP 429` failed retries are not billed at `9x` input token rates.
    - **B:** OTel `NO_CONTENT` mode adds zero Anthropic API token surcharge.
    - **D:** `ThinkingBlock` signatures are not billed as separate `opus-5-5` output tokens.
  - **When to Pick Which (Exam Hint):** Always multiply single-turn estimates by `avg_turns * fan_out_subagents` (adjusted for cache hit rate) in agentic cost models.

- **M29: D.** — *Domain 7 · Adversarial Red-Team Exercise Coverage*
  - **Why Correct:** Meaningful adversarial red-teaming tests indirect prompt injection in documents/tools, exfiltration triads, tool-argument smuggling, and jailbreak-induced unauthorized actions.
  - **Why Other Options Are Incorrect:**
    - **A:** Happy-path `unittest` checks functional parsing, not adversarial security.
    - **B:** Load testing balance lookups measures throughput, not adversarial exploits.
    - **C:** Verifying `budget_tokens` `400` validation checks API schema migration, not security.
  - **When to Pick Which (Exam Hint):** Red-team suites must target indirect prompt injection, exfiltration triads, tool-argument smuggling, and unsafe-autonomy paths.

- **M30: D.** — *Domain 7 · Least-Privilege Tool Permissioning & Per-Agent Identity*
  - **Why Correct:** Scoping a read-only `SELECT` database role limited to the 2 reporting views—paired with per-agent identity and immutable audit logging—prevents prompt-injected or erroneous `DROP`/`ALTER` mutations.
  - **Why Other Options Are Incorrect:**
    - **A:** System-prompt instructions against `DROP`/`ALTER` are probabilistic and cannot stop SQL injection or indirect prompt injection.
    - **B:** `ZDR` (`NO_CONTENT`) governs telemetry content capture, not database privilege escalation.
    - **C:** Raising `effort="max"` does not enforce least-privilege database permissions.
  - **When to Pick Which (Exam Hint):** Always bind agent tool connectors to least-privilege, per-agent scoped credentials (e.g., read-only views) with audit logging rather than shared admin roles.

- **M31: A.** — *Domain 7 · Tuning Guardrail Precision/Recall & Deterministic Tool Hooks*
  - **Why Correct:** Measuring precision/recall on labeled benign vs. adversarial cohorts reduces the `18%` false-positive rate on SQL tutorials, while keeping actual SQL execution governed by deterministic tool-execution hooks.
  - **Why Other Options Are Incorrect:**
    - **B:** Disabling all guardrails and SQL hooks exposes production databases to real injection.
    - **C:** Asking the model not to mention `SELECT` breaks legitimate SQL tutorials.
    - **D:** Lowering `effort="low"` does not tune classifier false-positive thresholds.
  - **When to Pick Which (Exam Hint):** Tune input/output filters on labeled benign vs. adversarial cohorts for precision/recall, and enforce safety deterministically in tool hooks.

- **M32: C.** — *Domain 8 · Diagnosing Environment Gaps from Fleet Telemetry*
  - **Why Correct:** A `35%` failure rate isolated to C++ build steps while Python tasks succeed `95%` points to a missing C++ toolchain/dependency in the agent runtime environment, not a model-capability issue.
  - **Why Other Options Are Incorrect:**
    - **A:** `effort="max"` cannot compile C++ code if the compiler or headers are missing from the container.
    - **B:** `git worktree` works regardless of programming language.
    - **D:** `bypassPermissions` does not install missing C++ build dependencies.
  - **When to Pick Which (Exam Hint):** When fleet telemetry shows failures clustered on one language/build target, inspect container tooling and environment dependencies first.

- **M33: C.** — *Domain 8 · Scoping Event-Driven Responders to Read-Only Diagnostics*
  - **Why Correct:** Event-driven `claude -p` responders triggered by `PagerDuty` should be scoped to read-only diagnostics, log correlation, and draft PR/runbook proposals, requiring human approval before `terraform apply` or DB mutations.
  - **Why Other Options Are Incorrect:**
    - **A:** `bypassPermissions` with `terraform apply` risks automated catastrophic infrastructure destruction during an incident.
    - **B:** Capping `max_turns=10` does not make unapproved `terraform apply` safe.
    - **D:** Disabling automated triage entirely forfeits safe read-only first-response acceleration.
  - **When to Pick Which (Exam Hint):** Scope unattended `PagerDuty`/CI responders to read-only triage + draft PRs; require human approval for production mutations.

- **M34: A.** — *Domain 8 · Raising Precision Before Enabling AI Code Review Merge Gates*
  - **Why Correct:** With 320/400 false-positive nitpicks (`20%` precision), the team must filter out low-signal nitpick rules, calibrate against human-confirmed severity cohorts, and gate merges only on high-precision bug classes.
  - **Why Other Options Are Incorrect:**
    - **B:** Gating merges on `20%`-precision nitpicks causes severe developer alert fatigue.
    - **C:** Auto-merging based on nitpick count trusts an uncalibrated reviewer with production safety.
    - **D:** Replacing `unittest` trades deterministic verification for noisy probabilistic review.
  - **When to Pick Which (Exam Hint):** Never enable merge gates on low-precision shadow reviews; prune nitpicks and gate only calibrated high-precision bug classes.

- **M35: B.** — *Domain 8 · Centralized Gateway Routing & MCP Allowlist Governance*
  - **Why Correct:** Organization-wide managed settings routing all Claude Code traffic through a centralized AI gateway with workload identity and a strict MCP server allowlist enforce audit logging, DLP, and tool governance across 250 engineers.
  - **Why Other Options Are Incorrect:**
    - **A:** Slack reminders are unenforceable and leave personal keys and unvetted MCP servers active.
    - **C:** Blocking `git` and `curl` breaks engineering workflows without governing personal Anthropic keys.
    - **D:** Disabling OTel and `SKILL.md` skills removes observability and productivity without fixing unvetted MCP servers.
  - **When to Pick Which (Exam Hint):** Enforce enterprise coding-agent governance via managed settings: central AI gateway + workload identity + strict MCP allowlists.
