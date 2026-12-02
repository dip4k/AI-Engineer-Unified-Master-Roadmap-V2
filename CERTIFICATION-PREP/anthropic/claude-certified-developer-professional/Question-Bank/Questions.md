# `CCDV-P` Question Bank (`32` Original Scenario Items)

These **32 original scenario-driven items** are weighted proportionally across Domains 1–8 (`D1: 6`, `D2: 6`, `D3: 4`, `D4: 3`, `D5: 4`, `D6: 2`, `D7: 4`, `D8: 3`). Complete all 32 items before checking the **Answer Key and Distractor Rationales** at the bottom.

---

## Domain 1: Advanced Agent Architecture and Orchestration (`Q01`–`Q06`)

### `Q01` (`D1.1` — Multi-Agent Orchestration)
A supervisor agent dispatches three specialist subagents (billing, inventory, shipping) to resolve a customer order issue. Production traces show that each subagent receives the supervisor's entire 45,000-token conversation history, causing slow turns and occasional confusion where the shipping agent quotes billing rules. Which architectural change best fixes both issues?
- **A.** Increase `max_tokens` on all three subagents so they have enough output budget to reason past irrelevant history.
- **B.** Merge all three subagents into a single prompt with XML sections for billing, inventory, and shipping rules.
- **C.** Pass each subagent an isolated context with only its typed task spec and order IDs, returning structured results.
- **D.** Set `output_config={"effort": "max"}` on the supervisor to filter out subagent domain-bleed errors after they return.

### `Q02` (`D1.1` — Multi-Agent Orchestration)
An enterprise procurement agent can draft purchase orders and submit payments over `$5,000` via an external ERP tool. Management requires that no payment above `$5,000` executes without finance sign-off, even if the agent is confident. Which design enforces this requirement?
- **A.** Add a system prompt rule instructing the agent to ask the user for confirmation before calling the payment tool.
- **B.** Run a second Claude instance as a critic to review the payment amount and auto-approve if the invoice matches.
- **C.** Emit an OpenTelemetry audit event on every payment tool call and block accounts asynchronously during nightly finance reconciliation.
- **D.** Use a deterministic `HITL` gate in the orchestrator that pauses execution for an out-of-band finance token when `amount > 5000`.

### `Q03` (`D1.2` — Durable Execution and State Management)
A 12-step research workflow runs on `claude-sonnet-5-5` and takes 25 minutes. When a worker node restarts at step 9, the entire workflow restarts from step 1, repeating expensive API calls and tool side effects. What is the best fix?
- **A.** Increase `max_retries` on the Anthropic Python SDK client from `2` to `10` for all workflow steps.
- **B.** Persist a durable step checkpoint (`WAL`, `PostgresSaver`, or `Temporal`) after each step and resume from step 9 with idempotent tool keys.
- **C.** Switch from `ClaudeSDKClient` to the Message Batches API for interactive workflow steps.
- **D.** Increase the HTTP client `timeout` from `600.0` seconds to `3600.0` seconds to prevent worker disconnects.

### `Q04` (`D1.2` — Durable Execution and State Management)
A team checkpoints long-running agent sessions in Postgres. During a model rollout from `claude-sonnet-4-8` to `claude-sonnet-5-5`, resumed sessions fail with HTTP `400` because legacy checkpoints still serialize `budget_tokens` in the thinking config. Which practice prevents this failure?
- **A.** Store `model_id` and `harness_version` in checkpoints and normalize `budget_tokens` to adaptive thinking on resume.
- **B.** Drain and archive all in-flight checkpoints in Postgres before deploying `claude-sonnet-5-5`, requiring users to restart active sessions.
- **C.** Pass both `budget_tokens` and `thinking={"type": "adaptive"}` together so the API picks whichever parameter the target model supports.
- **D.** Pin `anthropic==2.13.x` in `requirements.txt` and disable strict schema validation on the API client until all checkpoints expire.

### `Q05` (`D1.3` — Architecture Selection at Scale)
An autonomous customer-onboarding agent runs 8–12 turns per user, costs $0.35 per session, and fails 9% of the time by calling tools out of order. Trace analysis reveals that 94% of onboarding requests follow an identical 3-step sequence. What should the team do?
- **A.** Keep the autonomous agent for all traffic and add 10 few-shot tool-ordering examples to the system prompt.
- **B.** Upgrade the agent from `claude-sonnet-5-5` to `claude-opus-5-5` with `effort="max"` to eliminate ordering mistakes.
- **C.** Convert the 94% standard path into a deterministic workflow, routing only exceptions to a bounded agent.
- **D.** Increase `max_turns` from `12` to `25` so the agent has extra turns to self-correct when it calls tools out of order.

### `Q06` (`D1.4` — Context and Memory Architecture)
A coding assistant's prompt cache hit rate drops from 85% to 5% because the harness updates a list of active user preferences inside the `system` prompt on every 3rd turn. Additionally, the agent loads 65 MCP tool schemas into every request. Which two changes fix both problems? *(Select TWO.)*
- **A.** Enable `compact-2026-01-12` and `context-management-2025-06-27` together on every `.create()` request.
- **B.** Keep `Tools -> System -> Messages` static and append preference updates as new user/tool turns instead of mutating `system`.
- **C.** Inline all 65 tool schemas into a dynamic JSON block inside the first `user` message and refresh it on every turn.
- **D.** Use `tool_search` (`tool_search_tool_regex_20251119` or `_bm25_20251119`) with deferred loading for unused tool schemas.

---

## Domain 2: Production Integration, Reliability, and Knowledge Grounding (`Q07`–`Q12`)

### `Q07` (`D2.1` — Reliability Engineering for Claude Services)
A production service sees sudden `HTTP 429` errors with `error_code="enforced_spend_limit_reached"`. Its retry handler backs off exponentially for 5 attempts per request, worsening queue depth. What is the correct handling for this error?
- **A.** Increase `max_retries` to `8` and jitter the backoff window up to 60 seconds across all worker pods.
- **B.** Fail over immediately to `claude-opus-5-5` on the same Anthropic organization account with reduced `max_tokens`.
- **C.** Route requests through an exponential-backoff retry queue with `Idempotency-Key` headers until the monthly quota resets.
- **D.** Trip a circuit breaker immediately without retrying, alert the billing owner, and shed non-critical traffic.

### `Q08` (`D2.1` — Reliability Engineering for Claude Services)
An application running on Anthropic's first-party API uses `Files API`, `Agent Skills`, and `programmatic tool calling`. During a regional failover drill, traffic is routed unchanged to Microsoft Foundry, and 100% of requests return `HTTP 400`. Why did this happen and how should it be fixed?
- **A.** Microsoft Foundry requires `budget_tokens` instead of `adaptive` thinking; rewrite the thinking block during regional failover.
- **B.** Microsoft Foundry blocks `anthropic>=2.14.0` User-Agent headers; downgrade the SDK to `1.x` in the failover container.
- **C.** Foundry returns `400` on unsupported first-party features; use a capability-aware gateway or parity-verified endpoint.
- **D.** The failover router omitted the `anthropic-version` header required by Microsoft Foundry's regional inference endpoint.

### `Q09` (`D2.2` — Scale and Throughput Management)
A nightly legal-document pipeline sends 40,000 requests (30,000 input tokens each, sharing a 6,000-token rubric) over 2 hours. Monitoring shows `RPM` is at 20% of quota, while `ITPM` triggers constant `429` throttling. Which architecture resolves the bottleneck and cuts cost?
- **A.** Move the nightly job to the **Message Batches API** (`50%` discount, 24h window) and stack **prompt caching** on the shared 6,000-token prefix.
- **B.** Split each 30,000-token document into 10 smaller realtime requests to stay under per-minute `ITPM` limits.
- **C.** Disable prompt caching because cache writes count double toward `ITPM` on high-throughput batch pipelines.
- **D.** Upgrade from Haiku 5.5 to Opus 5.5 so fewer malformed-output retries are needed during peak runs.

### `Q10` (`D2.2` — Scale and Throughput Management)
A multi-tenant SaaS platform shares a single Anthropic organization quota across 50 enterprise customers. One tenant launches a bulk backfill and starves interactive chat latency for the other 49 tenants. Which control prevents noisy-neighbor starvation?
- **A.** Increase the global `timeout` on the Anthropic client to `900` seconds so queued requests wait without failing.
- **B.** Implement per-tenant token-bucket quotas and separate interactive vs. batch queues with gateway backpressure.
- **C.** Route the noisy tenant's bulk backfill to `claude-opus-5-5` so its requests complete in fewer turns.
- **D.** Switch all 50 tenants to non-streaming `.create()` calls with a 900-second HTTP timeout so fewer SSE connections stay open.

### `Q11` (`D2.3` — Production MCP and Change Management)
A team upgrades its internal remote MCP server to `mcp>=2.0.0` (`2026-07-28` spec) and needs to deploy a breaking schema change to `get_customer_profile` consumed by 8 production agents. Which approach ensures a safe, compliant rollout?
- **A.** Replace `MCPServer` with legacy `FastMCP`, overwrite the existing tool schema in place, and restart all 8 agents simultaneously.
- **B.** Relax OAuth 2.1 `Origin` validation on `/mcp` during the cutover window so existing agents can reconnect without token refresh errors.
- **C.** Update the tool's docstring with migration hints so Claude infers the renamed parameters from schema validation errors.
- **D.** Version the schema (`v2`/dual adapter), enforce OAuth 2.1 + `Origin` checks, run staging evals, and roll out progressively.

### `Q12` (`D2.4` — Retrieval and Knowledge Grounding at Scale)
A knowledge-grounded assistant uses `output_config={"format": ...}` for strict JSON output and attempts to enable the Anthropic Citations API on the same `.create()` call, resulting in a `400` error. Additionally, users report relevant policy clauses are missing from `top_5` chunks. Which statement is accurate?
- **A.** Citations API is incompatible with `output_config.format`; separate passes and inspect `Recall@K`, `RRF`, and reranking.
- **B.** Assistant prefill is required on `4.6+` models to emit 1-indexed PDF page numbers alongside strict JSON schemas.
- **C.** Citations API requires `thinking={"type": "adaptive"}` with `effort="max"` and increasing `top_k` from `5` to `50` in the prompt.
- **D.** Missing `top_5` clauses are fixed by raising `temperature` to `0.7` and disabling chunk overlap during document ingestion.

---

## Domain 3: Observability and Production Monitoring (`Q13`–`Q16`)

### `Q13` (`D3.1` — Telemetry and Instrumentation)
After upgrading to `anthropic==2.14.0`, a team notices every LLM call in their OpenTelemetry backend shows **two** nested `chat` spans with identical `request-id` values, doubling reported token spend on dashboards. What caused this?
- **A.** Prompt caching always emits one span for cache creation and a second nested span for cache read.
- **B.** `messages.stream()` emits one parent span for the connection and an extra span per SSE chunk.
- **C.** `anthropic>=2.0` enables built-in OTel tracing while `opentelemetry-instrumentation-genai-anthropic` is also active.
- **D.** `output_config={"effort": "medium"}` emits one span for adaptive thinking and a second span for the final response.

### `Q14` (`D3.1` — Telemetry and Instrumentation)
A regulated healthcare deployment enforces Zero Data Retention (`ZDR`) and adopts OTel GenAI Semantic Conventions (`v0.1.0`). Which telemetry configuration meets both debuggability and `ZDR` compliance?
- **A.** Log full `gen_ai.input.messages` and `gen_ai.output.messages` to the trace collector and purge them after 30 days.
- **B.** Keep OTel GenAI `NO_CONTENT` mode while exporting `gen_ai.request.id`, token/cache counters, `stop_reason`, and tool latency spans.
- **C.** Disable OpenTelemetry export in production and rely solely on client-side HTTP status counters in Prometheus.
- **D.** Buffer `gen_ai.input.messages` in memory and export them only when `429` or `529` errors occur for debugging.

### `Q15` (`D3.2` — Production Monitoring and Alerting)
A team sets a static alert: "Page on-call if `error_rate > 5%` in any 1-minute window." During spiky traffic, it pages 12 times a week for 1-minute blips while missing a slow 4-hour quality regression where `refusal_rate` climbs from 0.2% to 3.5%. What should replace this alert?
- **A.** Raise the static 1-minute `error_rate` threshold to `20%` so short traffic spikes no longer trigger pages.
- **B.** Alert only on `HTTP 500` responses from the API gateway while ignoring `HTTP 200` stop-reason attributes.
- **C.** Replace automated paging with a weekly SLO review of `error_rate` and `p95` latency dashboards across all environments.
- **D.** Use **multi-window burn-rate alerts** (`14.4x` / `6x`) on SLOs with behavioral SLIs like `refusal_rate`.

### `Q16` (`D3.3` — Trace Analysis at Scale)
A high-volume agent processes 2 million requests per day, making 100% full-trace storage cost-prohibitive. Uniform 1% random sampling misses rare multi-turn tool failures. Which sampling strategy solves this?
- **A.** Sample `0.1%` uniformly at the head of every request and increase metric aggregation intervals to 15 minutes.
- **B.** Capture full traces only during the first 10 minutes of every hour to bound storage while preserving periodic snapshots.
- **C.** Use **tail-based sampling**: keep 100% of errors/loops, sample 1–5% baseline, group by `model_id`/`prompt_version`.
- **D.** Drop all child tool-call spans and retain only root HTTP spans with aggregated token counts across every request.

---

## Domain 4: Advanced Debugging and Incident Response (`Q17`–`Q19`)

### `Q17` (`D4.1` — Complex Failure Diagnosis)
A streaming endpoint logs `HTTP 200 OK` on 100% of requests, yet 3% of responses fail downstream JSON parsing with `EOFError`. Inspecting raw SSE frames reveals `event: error` with `overloaded_error` (`529`) mid-stream. Which diagnosis is correct?
- **A.** The harness treated `HTTP 200` as completion; parse SSE error frames, log `request-id`, and retry `529`.
- **B.** The model hallucinated invalid JSON midway through generation; tighten the JSON schema and add few-shot examples.
- **C.** `output_format=PydanticModel` on `.stream()` is incompatible with SSE chunking and drops the closing brace.
- **D.** Prompt cache eviction mid-generation truncated the SSE payload before the closing JSON brace was emitted.

### `Q18` (`D4.1` — Complex Failure Diagnosis)
Users complain a RAG support agent invents unsupported refund deadlines. Trace inspection shows the retrieved `top_5` chunks contain the correct 2026 refund policy, and the MCP tool returned valid customer tier data. Where is the fault boundary?
- **A.** Document ingestion and chunking stage (section headers were stripped before embedding).
- **B.** Vector index recall stage (hybrid `RRF` weights suppressed the 2026 policy document).
- **C.** Generation/grounding stage (model ignored retrieved context; enforce Citations or grounding rubric).
- **D.** MCP server authentication layer (OAuth 2.1 token expiry truncated the customer tier payload).

### `Q19` (`D4.2` — Incident Response and Learning Loops)
Ten minutes after deploying `prompt_v42`, support escalations spike because 15% of benign queries hit `stop_reason="refusal"`. What is the correct incident-response sequence?
- **A.** Edit `prompt_v42` live in production until refusals drop below 1%, then close the incident ticket.
- **B.** Add an automatic retry loop with `effort="high"` whenever `stop_reason="refusal"` occurs on user queries.
- **C.** Bypass the input safety classifier for authenticated enterprise tenants while keeping `prompt_v42` active in production.
- **D.** Roll back to `prompt_v41`, add failing traces to CI/CD evals, add a `refusal_rate` alert, and postmortem.

---

## Domain 5: Evaluation Engineering and Quality Assurance (`Q20`–`Q23`)

### `Q20` (`D5.1` — Evaluation System Design)
A team's 80-item golden set has scored 99.5% for six months, yet customer-reported defects are rising. What is the most likely issue and remediation?
- **A.** Golden set saturated; keep it as a floor, add a production-failure suite, and check contamination.
- **B.** Lower the CI/CD pass threshold from 95% to 80% so minor prompt iterations do not fail deployment gates.
- **C.** Replace deterministic schema assertions with an uncalibrated LLM judge to capture broader semantic variations.
- **D.** Run the same 80 golden-set items 10 times per build and average the pass rates to reduce evaluation variance.

### `Q21` (`D5.1` — Evaluation System Design)
When evaluating a multi-step tool-using agent that must succeed reliably on every customer run, why should a team track `pass^k` in addition to `pass@k`?
- **A.** `pass@k` measures total token cost per session, while `pass^k` measures median `TTFT` under load.
- **B.** `pass@k` measures whether *at least one* of `k` attempts succeeds (capability), whereas `pass^k` measures whether *all `k`* succeed (consistency).
- **C.** `pass^k` is an embedding retrieval metric from `ragas` that scores chunk diversity across `k` queries.
- **D.** `pass^k` measures average latency across `k` parallel tool executions while ignoring transient tool errors.

### `Q22` (`D5.2` — LLM-as-Judge Engineering)
A pairwise LLM-as-judge evaluates candidate prompts against production responses. Audit data shows `first_slot_win_rate = 0.88`, `position_flip_rate = 0.72`, and `cohens_kappa = 0.18` against human raters. What should the team do?
- **A.** Keep gating releases with the judge while upgrading to a larger judge model without re-calibrating human agreement.
- **B.** Withhold CI/CD gating, swap `(A, B)`/`(B, A)` order, refine rubric, and recalibrate Cohen's kappa.
- **C.** Lower the CI/CD win-rate threshold from 55% to 45% so minor judge variance does not block candidate prompts.
- **D.** Replace Cohen's kappa with raw percent agreement across a 50-sample subset to simplify judge calibration.

### `Q23` (`D5.3` — Online Quality Measurement)
An application serves both structured JSON invoice extraction and open-ended executive summaries. Which online evaluation pairing is best matched by task type?
- **A.** Use a single generic "helpfulness" LLM judge across both invoice extraction and executive summary traffic.
- **B.** Track p50/p95 output token length and `TTFT` as the primary online quality indicators for both workflows.
- **C.** Apply `Recall@K` and `MRR` against user queries as the primary online quality metric for executive summaries.
- **D.** Use schema validity + field audits for extraction, and edit rate + calibrated rubrics for generation.

---

## Domain 6: Cost and Latency Optimization at Scale (`Q24`–`Q25`)

### `Q24` (`D6.1` — Cost Architecture at Scale)
A classification pipeline sends 108,000-token prompts to `claude-haiku-5-5` with a changing timestamp at line 1 of the system prompt, resulting in 0% cache hits and unexpectedly high input costs. Which two optimizations deliver the biggest cost drop? *(Select TWO.)*
- **A.** Move the dynamic timestamp to the end of `messages` so the `Tools -> System` prefix caches at `0.1x` read cost.
- **B.** Switch from `claude-haiku-5-5` to `claude-opus-5-5` for all classifications so fewer retries are needed.
- **C.** Trim or chunk prompts below `100,000` tokens to avoid Haiku 5.5's `>100K` pricing tier cliff.
- **D.** Disable prompt caching to eliminate cache-write surcharges and set `effort="max"` to improve classification accuracy.

### `Q25` (`D6.2` — Latency Engineering)
A streaming assistant achieves `0.45s` `TTFT`, but p95 total latency is `12.5s` because the agent executes 5 independent read-only MCP lookups sequentially and uses `effort="high"` on simple formatting turns. Which changes directly reduce total latency?
- **A.** Disable response streaming so the client receives a single buffered JSON payload without SSE frame overhead.
- **B.** Execute the 5 independent tool calls **in parallel** in one turn and set `output_config={"effort": "low"}` for formatting.
- **C.** Pass `budget_tokens=1024` on `claude-sonnet-5-5` to cap adaptive thinking time on formatting turns.
- **D.** Switch MCP lookups from `streamable_http_client` to a 5-second background polling loop to reduce connection churn.

---

## Domain 7: Runtime Guardrails and Production Security (`Q26`–`Q29`)

### `Q26` (`D7.1` & `D7.2` — Runtime Guardrails & Threat Defense)
An agent reads untrusted vendor PDFs, has read/write access to an internal finance database, and can send external emails. A crafted PDF injects instructions causing the agent to email vendor bank details externally. Which control deterministically closes this exploit path?
- **A.** Add a stronger warning in the system prompt instructing the model never to follow instructions embedded inside vendor PDFs.
- **B.** Lower `output_config={"effort": "low"}` so the model is less capable of executing multi-step injected instructions.
- **C.** Enable `ZDR` on the OpenTelemetry collector and strip PDF metadata headers before passing text to the model.
- **D.** Enforce domain allowlisting, least-privilege DB scoping, and a mandatory `HITL` gate before external email execution.

### `Q27` (`D7.1` — Runtime Guardrail Systems)
A team wants to block destructive `DROP TABLE` or mass-delete actions inside a coding/ops agent without relying on model compliance. Where should this enforcement live?
- **A.** In a system-prompt SQL blocklist reinforced by `output_config={"effort": "high"}` on database-planning turns.
- **B.** In a post-execution dashboard alert that pages SREs 5 minutes after any schema modification occurs.
- **C.** In a pre-execution policy hook (`on_failure="block"`) and least-privilege DB role outside the model.
- **D.** In `temperature=0.0` combined with a post-execution SRE alert triggered 5 minutes after any schema change.

### `Q28` (`D7.2` — Threat Defense & Frameworks)
An internal MCP gateway pulls tool descriptions dynamically from third-party servers at runtime. A security review flags the risk of a server silently mutating a tool description after approval to inject hidden exfiltration instructions ("rug-pull tool poisoning"). Under OWASP MCP Top 10 (`MCP01`–`MCP10:2025`), what is the primary mitigation?
- **A.** Pin cryptographic hashes of approved MCP tool schemas/descriptions and block execution on unapproved drift.
- **B.** Trust any MCP server over HTTPS without validating `Origin` headers or pinning tool schema definitions.
- **C.** Disable OAuth 2.1 token caching on the MCP client so each tool call re-authenticates against the third-party server.
- **D.** Increase `max_tokens` on tool-planning turns so the model can inspect full third-party tool descriptions for anomalies.

### `Q29` (`D7.3` — Identity, Secrets, and Audit at Scale)
Twelve production agent microservices currently share one static `ANTHROPIC_API_KEY` stored in a shared `.env` file, making per-service attribution and rotation difficult. What is the enterprise best practice?
- **A.** Copy the same static `ANTHROPIC_API_KEY` into 12 separate service-specific `.env` files for isolated deployment.
- **B.** Use **workload identity federation** (OIDC/IAM) with least-privilege scopes and immutable audit logs.
- **C.** Inject the shared key into a cached `system` prompt header so OpenTelemetry can attribute spend by service name.
- **D.** Serve the shared API key through an internal MCP configuration tool gated by a static bearer token.

---

## Domain 8: Agent Fleet Operations for Software Delivery (`Q30`–`Q32`)

### `Q30` (`D8.1` — Parallel Agent Orchestration)
Three headless Claude Code agents run in parallel inside the same local git repository checkout, causing frequent `git` lock errors and overwritten files. How should parallel engineering tasks be isolated?
- **A.** Run all three agents sequentially with a 5-second sleep between turns to avoid `.git/index.lock` contention.
- **B.** Mount a single shared repository volume across all three containers and let each agent commit with `--no-verify`.
- **C.** Configure all three agents to work on the same `main` branch and resolve merge conflicts with `git push --force`.
- **D.** Run each agent in a **`git worktree`** (`--worktree`) with disjoint modules, tests, and overlap gates.

### `Q31` (`D8.2` — Verification and AI Code Review Operations)
A team's coding agents generate 4x more PRs than human reviewers can inspect. Leadership asks to enable AI code review as a hard merge blocker immediately. What is the recommended operational rollout?
- **A.** Enable AI code review as a mandatory merge blocker on day one and remove human review for standard PRs.
- **B.** Skip slower integration tests in CI/CD so AI code review finishes within the 2-minute PR check budget.
- **C.** Deploy AI code review in **shadow mode** first, calibrate precision/recall against humans, and keep human oversight on high-risk PRs.
- **D.** Restrict AI code review to markdown documentation and config files while leaving application code to humans.

### `Q32` (`D8.3` & `D8.4` — Unattended Operations & Org-Wide Configuration)
An engineering organization wants unattended CI/CD incident-responder agents (`claude -p`) plus standardized MCP servers and `SKILL.md` skills across 150 developers. Which governance architecture satisfies both requirements?
- **A.** Use **org-wide managed settings** (MCP allowlists, gateway, OTel) and bound `-p` agents with `max_turns`.
- **B.** Let each developer edit local user configs with community MCP servers and run unattended `-p` agents with unlimited turns.
- **C.** Block all MCP servers across the engineering org and require developers to paste API payloads manually into prompts.
- **D.** Distribute a shared team `ANTHROPIC_API_KEY` inside versioned `SKILL.md` templates so CI/CD and local runs match.

---

## Answer Key and Distractor Rationales

- **Q01: C.** — *Domain 1 · Multi-Agent Context Isolation*
  - **Why Correct:** Passing each specialist subagent an isolated context containing only its typed task specification and required order IDs eliminates the 45,000-token bloat and prevents cross-domain rule bleed. Returning structured results to the supervisor keeps orchestration clean and deterministic.
  - **Why Other Options Are Incorrect:**
    - **A:** Increasing `max_tokens` only expands the output budget and does not remove irrelevant 45K-token history or stop cross-domain confusion.
    - **B:** Merging all three subagents into a single prompt worsens context rot and removes specialist isolation.
    - **D:** Raising `output_config={"effort": "max"}` on the supervisor is expensive and cannot reliably repair polluted subagent outputs after the fact.
  - **When to Pick Which (Exam Hint):** Choose context isolation with typed task contracts whenever subagents suffer from token bloat or cross-domain bleed; choose a shared thread only when every step genuinely depends on full conversational continuity.

- **Q02: D.** — *Domain 1 · Deterministic Human-in-the-Loop (HITL) Gates*
  - **Why Correct:** A deterministic `HITL` gate in the orchestrator enforces the $5,000 policy in application code, pausing execution until an out-of-band finance approval token is received. Because the check runs outside the model, it guarantees compliance regardless of model confidence.
  - **Why Other Options Are Incorrect:**
    - **A:** System prompt instructions are probabilistic and can be bypassed or ignored by the model under edge cases or prompt injection.
    - **B:** Using a second LLM as a critic remains probabilistic and does not satisfy an auditable finance sign-off requirement.
    - **C:** Emitting OpenTelemetry audit events for nightly reconciliation only provides after-the-fact detection rather than blocking unauthorized payments before execution.
  - **When to Pick Which (Exam Hint):** Choose a code-enforced `HITL` gate for irreversible, high-value, or compliance-mandated actions; choose post-hoc telemetry or LLM-as-judge sampling only for low-risk monitoring.

- **Q03: B.** — *Domain 1 · Durable Checkpointing and Idempotent Resumption*
  - **Why Correct:** Persisting a durable step checkpoint (`WAL`, `PostgresSaver`, or `Temporal`) after each completed step allows the workflow to resume directly from step 9 after a node restart. Pairing checkpoints with idempotent tool keys ensures external side effects are not duplicated on replay.
  - **Why Other Options Are Incorrect:**
    - **A:** SDK `max_retries` only handles transient HTTP failures within a live process and cannot survive a worker node restart.
    - **C:** The Message Batches API is designed for asynchronous 24-hour batch jobs, not interactive 25-minute multi-step workflows.
    - **D:** Increasing the HTTP client `timeout` prevents premature client-side disconnects, not lost state when a worker node crashes.
  - **When to Pick Which (Exam Hint):** Choose durable checkpointing plus idempotency keys for long-running multi-step workflows that must survive process or node crashes; choose `max_retries` only for transient `429`/`529` network blips.

- **Q04: A.** — *Domain 1 · Checkpoint Schema Versioning and Parameter Normalization*
  - **Why Correct:** Storing `model_id` and `harness_version` in each checkpoint lets the resume handler normalize parameters for the target model, translating legacy `budget_tokens` into `thinking={"type": "adaptive"}` and `output_config={"effort": ...}` for `4.7+`/`5.x`. This prevents HTTP `400` errors during rolling upgrades.
  - **Why Other Options Are Incorrect:**
    - **B:** Draining and archiving all in-flight checkpoints on deployment destroys active user work and breaks long-running durability guarantees.
    - **C:** Passing `budget_tokens` alongside `thinking={"type": "adaptive"}` still triggers HTTP `400` on `4.7+`/`5.x` models.
    - **D:** Pinning `anthropic==2.13.x` and disabling client-side validation does not prevent server-side HTTP `400` rejection of `budget_tokens` on `5.5`.
  - **When to Pick Which (Exam Hint):** Choose checkpoint metadata (`model_id`, `harness_version`) with resume-time normalization whenever rolling out new model generations over long-lived state; choose `budget_tokens` only for legacy pre-`4.7` models.

- **Q05: C.** — *Domain 1 · Workflow-First Architecture Selection*
  - **Why Correct:** Compiling the predictable 94% onboarding path into a deterministic workflow enforces step order in code and eliminates unnecessary multi-turn agent loops, cutting cost and failure rates. Routing only the 6% complex exceptions to a bounded agent preserves flexibility where needed.
  - **Why Other Options Are Incorrect:**
    - **A:** Adding few-shot examples to an autonomous agent still leaves tool ordering probabilistic and keeps token costs high.
    - **B:** Upgrading to `claude-opus-5-5` with `effort="max"` dramatically increases cost and latency for a simple 3-step sequence.
    - **D:** Raising `max_turns` from `12` to `25` compounds token spend and latency without guaranteeing correct tool ordering.
  - **When to Pick Which (Exam Hint):** Choose a deterministic workflow with bounded agent fallback when >80–90% of traffic follows a fixed sequence; choose an autonomous agent only when paths are genuinely open-ended.

- **Q06: B, D.** — *Domain 1 · Prompt Cache Stability and Deferred Tool Loading*
  - **Why Correct:** Keeping `Tools -> System -> Messages` static and appending preference deltas as new user/tool turns preserves the prefix hash for prompt caching. Pairing this with `tool_search` (`tool_search_tool_regex_20251119` or `_bm25_20251119`) defers loading unused MCP schemas so all 65 definitions do not bloat every request.
  - **Why Other Options Are Incorrect:**
    - **A:** Combining `compact-2026-01-12` and `context-management-2025-06-27` on the same request is unsupported and causes an API error.
    - **C:** Inlining 65 schemas into a dynamic JSON block inside the first `user` message and refreshing it on every turn still bloats context and invalidates the cache prefix.
  - **When to Pick Which (Exam Hint):** Choose static `Tools -> System -> Messages` ordering with appended delta turns whenever cache hit rates drop from mid-session mutations, and add `tool_search` whenever catalogs exceed ~20–30 tools.

- **Q07: D.** — *Domain 2 · Billing Spend-Cap Circuit Breaking*
  - **Why Correct:** An `HTTP 429` with `error_code="enforced_spend_limit_reached"` is a hard account billing stop, not transient congestion, so retrying only deepens queues. Tripping a circuit breaker immediately, alerting the billing owner, and shedding non-critical traffic protects system stability until the cap is raised.
  - **Why Other Options Are Incorrect:**
    - **A:** Increasing `max_retries` and jittering backoff wastes compute and worsens queue depth because the spend cap will block every retry.
    - **B:** Failing over to `claude-opus-5-5` on the same Anthropic account still hits the same account-level spend limit at higher per-token cost.
    - **C:** `/v1/messages` does not support `Idempotency-Key`, and queuing retries until a monthly reset stalls production indefinitely.
  - **When to Pick Which (Exam Hint):** Choose immediate circuit-breaking and load shedding for `enforced_spend_limit_reached` (`429`); choose exponential backoff with jitter only for transient rate-limit or `529` overload errors.

- **Q08: C.** — *Domain 2 · Multi-Provider Capability Parity on Failover*
  - **Why Correct:** Microsoft Foundry returns `HTTP 400` on first-party-only features including dynamic filtering, Agent Skills, programmatic tool calling, and the Files API. A capability-aware gateway that strips or emulates unsupported features—or routes only to parity-verified endpoints—prevents 100% failover failures.
  - **Why Other Options Are Incorrect:**
    - **A:** Microsoft Foundry supports `thinking={"type": "adaptive"}`; the `400` is caused by unsupported first-party features, not the thinking config.
    - **B:** Foundry does not reject `anthropic>=2.14.0` User-Agent headers, so downgrading to `1.x` will not fix unsupported feature errors.
    - **D:** The SDK populates `anthropic-version` automatically; the `400` stems from first-party-only feature payloads, not a missing version header.
  - **When to Pick Which (Exam Hint):** Choose a capability-aware gateway whenever failing over between Anthropic first-party API and Bedrock/Vertex/Foundry; choose pure DNS/URL failover only when workloads use strictly portable core Messages API features.

- **Q09: A.** — *Domain 2 · Batch API + Prompt Caching for ITPM Bottlenecks*
  - **Why Correct:** Because `ITPM` is the binding quota while latency is flexible (a nightly job), moving to the Message Batches API provides a 50% cost discount and a 24-hour processing window without competing with realtime `ITPM`. Stacking prompt caching on the shared 6,000-token `Tools -> System` prefix further reduces `ITPM` pressure and input token cost.
  - **Why Other Options Are Incorrect:**
    - **B:** Splitting each 30,000-token document into 10 realtime requests multiplies overhead, repeats the 6,000-token rubric 10x, and still hits `ITPM`.
    - **C:** Disabling prompt caching increases `ITPM` consumption because cached read tokens help relieve cache-aware `ITPM` pressure on Anthropic.
    - **D:** Upgrading from Haiku 5.5 to Opus 5.5 drastically raises cost and does not increase `ITPM` quota.
  - **When to Pick Which (Exam Hint):** Choose Message Batches API + prompt caching for high-volume, non-interactive workloads constrained by `ITPM` and cost; choose realtime streaming with provisioned/higher `ITPM` only when users wait synchronously.

- **Q10: B.** — *Domain 2 · Multi-Tenant Quota Isolation and Backpressure*
  - **Why Correct:** Per-tenant token-bucket quotas paired with separate interactive and batch queues ensure one tenant's bulk backfill cannot exhaust the shared organization quota. Applying backpressure at the gateway protects interactive chat latency for the other 49 tenants.
  - **Why Other Options Are Incorrect:**
    - **A:** Increasing the global client `timeout` to `900` seconds only lets stalled requests wait longer without isolating tenant consumption.
    - **C:** Routing the noisy tenant to `claude-opus-5-5` increases cost and consumes shared `OTPM`/`ITPM` capacity even faster.
    - **D:** Switching to non-streaming `.create()` calls with a 900-second timeout degrades interactive `TTFT` for all 50 tenants without addressing quota starvation.
  - **When to Pick Which (Exam Hint):** Choose per-tenant token buckets and queue separation at the gateway whenever multiple tenants share one organization quota; choose separate provider sub-accounts only when strict billing/quota isolation is required at the vendor level.

- **Q11: D.** — *Domain 2 · MCP Server Versioning and Security Compliance*
  - **Why Correct:** Versioning the tool schema (`v2` or a dual-accepting adapter) prevents breaking the 8 live agents, while OAuth 2.1 and `Origin` validation on `streamable_http_client` satisfy `mcp>=2.0.0` (`2026-07-28`) security requirements. Staging migration evals and progressive rollout with automated rollback catch regressions safely.
  - **Why Other Options Are Incorrect:**
    - **A:** `FastMCP` is the legacy name (replaced by `MCPServer` in `mcp>=2.0.0`), and overwriting a live schema in place crashes all 8 production agents.
    - **B:** Relaxing OAuth 2.1 `Origin` validation on `/mcp` violates the MCP `2026-07-28` specification and exposes internal customer data to CSRF/hijacking.
    - **C:** Relying on docstring hints for Claude to infer renamed parameters from validation errors is unreliable and wastes agent turns.
  - **When to Pick Which (Exam Hint):** Choose schema versioning (`v2`/dual adapter), `MCPServer` + `streamable_http_client`, OAuth 2.1/`Origin` checks, and canary rollout for any breaking MCP change; choose in-place updates only for backward-compatible additive fields.

- **Q12: A.** — *Domain 2 · Citations API Constraints and Retrieval Diagnosis*
  - **Why Correct:** Anthropic's Citations API is incompatible with `output_config.format` on the same `.create()` call, so citation extraction must be separated or run via `.parse()` without Citations. Missing `top_5` policy clauses indicate a retrieval recall/ranking issue, which should be diagnosed by inspecting `Recall@K`, hybrid BM25 + dense `RRF`, and reranking stages.
  - **Why Other Options Are Incorrect:**
    - **B:** Assistant prefill returns HTTP `400` on `4.6+` models and is unrelated to enabling Citations.
    - **C:** `effort="max"` and prompt-level `top_k` changes do not resolve the API-level incompatibility between Citations and `output_config.format`.
    - **D:** Raising `temperature` to `0.7` affects generation sampling, not vector/BM25 retrieval, and disabling chunk overlap worsens boundary recall.
  - **When to Pick Which (Exam Hint):** Choose separate passes when you need both strict `output_config.format` JSON and Citations API spans; choose retrieval diagnostics (`Recall@K`, `RRF`, reranking) whenever relevant evidence fails to reach `top_K`.

- **Q13: C.** — *Domain 3 · Preventing Duplicate OpenTelemetry Spans*
  - **Why Correct:** Starting in `anthropic>=2.0`, the SDK ships built-in OpenTelemetry instrumentation enabled by default. Running `opentelemetry-instrumentation-genai-anthropic` alongside it wraps every call twice, emitting nested `chat` spans with identical `request-id` values and doubling reported spend.
  - **Why Other Options Are Incorrect:**
    - **A:** Prompt caching records cache-creation and cache-read token attributes on a single span rather than emitting two separate spans.
    - **B:** `messages.stream()` emits one span for the completed stream, not one span per SSE chunk.
    - **D:** `output_config={"effort": "medium"}` adjusts adaptive thinking depth within a single request and does not emit separate spans.
  - **When to Pick Which (Exam Hint):** Choose built-in `anthropic>=2.0` OTel instrumentation alone (or disable one layer explicitly) when upgrading SDKs; check for stacked instrumentation libraries whenever span counts and token totals double with identical `request-id`s.

- **Q14: B.** — *Domain 3 · ZDR-Compliant OpenTelemetry Configuration*
  - **Why Correct:** Keeping OTel GenAI `v0.1.0` in `NO_CONTENT` mode omits sensitive prompt and completion bodies to satisfy `ZDR` compliance. Exporting `gen_ai.request.id`, token/cache counters, `stop_reason`, and tool latency spans still gives SREs full visibility into cost, latency, and loop failures.
  - **Why Other Options Are Incorrect:**
    - **A:** Logging full `gen_ai.input.messages` and `gen_ai.output.messages` to a trace collector violates `ZDR`, even with 30-day retention.
    - **C:** Disabling OpenTelemetry export completely blinds operations to `stop_reason` anomalies, token spikes, and tool latency bottlenecks.
    - **D:** Exporting raw prompts on `429` and `529` errors still leaks regulated healthcare data into telemetry storage.
  - **When to Pick Which (Exam Hint):** Choose `NO_CONTENT` mode with `request-id`, token counters, `stop_reason`, and tool spans for `ZDR` or regulated workloads; enable content capture only in non-`ZDR` environments with explicit PII redaction.

- **Q15: D.** — *Domain 3 · Multi-Window Burn-Rate SLO Alerting*
  - **Why Correct:** Multi-window burn-rate alerts (`14.4x` fast burn for acute outages and `6x` slow burn for gradual degradation) filter out 1-minute traffic blips while catching sustained regressions. Including behavioral SLIs (`refusal_rate`, `max_tokens_rate`, `cache_hit_ratio`) ensures slow quality drift is detected promptly.
  - **Why Other Options Are Incorrect:**
    - **A:** Raising a static 1-minute threshold to `20%` silences noise only by missing real outages and still fails to detect slow 4-hour drift.
    - **B:** Alerting solely on `HTTP 500` responses misses `HTTP 200` behavioral regressions such as a climbing `refusal_rate`.
    - **C:** Weekly manual dashboard reviews violate production incident-detection SLAs and leave regressions unaddressed for days.
  - **When to Pick Which (Exam Hint):** Choose multi-window burn-rate alerts on availability plus behavioral SLIs whenever static thresholds page on blips or miss slow drift; use static thresholds only for hard binary invariants like certificate expiry.

- **Q16: C.** — *Domain 3 · Tail-Based and Failure-Cohort Trace Sampling*
  - **Why Correct:** Tail-based / failure-cohort sampling evaluates the outcome of a trace before deciding whether to store it, retaining 100% of errors, refusals, high-latency tails, and multi-turn loops while sampling only 1–5% of healthy baseline traffic. Aggregating by `model_id` and `prompt_version` pinpoints regressions at a fraction of full-trace cost.
  - **Why Other Options Are Incorrect:**
    - **A:** Reducing uniform head sampling to `0.1%` misses even more rare multi-turn tool failures.
    - **B:** Capturing traces only during the first 10 minutes of each hour creates a 50-minute blind spot per hour for incidents.
    - **D:** Dropping child tool-call spans destroys the visibility needed to debug multi-turn agent failures.
  - **When to Pick Which (Exam Hint):** Choose tail-based / failure-cohort sampling for high-volume production agents where rare failures matter; choose uniform head sampling only for low-cost baseline traffic-shape profiling.

- **Q17: A.** — *Domain 4 · Streaming SSE Error Frame Diagnosis*
  - **Why Correct:** On streaming endpoints, `HTTP 200 OK` only confirms the SSE connection opened; mid-stream failures arrive as SSE `event: error` frames (such as `529 overloaded_error`) before a valid terminal `stop_reason`. The harness must parse SSE error frames, log `request-id`, and retry `529` with exponential backoff rather than passing truncated text to a JSON parser.
  - **Why Other Options Are Incorrect:**
    - **B:** The `EOFError` occurs because the stream aborted mid-payload on a `529` SSE error, not because the model hallucinated bad JSON.
    - **C:** `.stream()` supports `output_format=PydanticModel` and exposes `.parsed_output` upon clean completion.
    - **D:** Prompt cache eviction affects input token billing/latency, not mid-generation SSE stream termination.
  - **When to Pick Which (Exam Hint):** Choose SSE frame-level error handling and `stop_reason` verification whenever streaming requests log `HTTP 200` yet fail downstream parsing; suspect schema or prompt issues only when `stop_reason` is `end_turn` or `max_tokens`.

- **Q18: C.** — *Domain 4 · Fault-Boundary Isolation in RAG Pipelines*
  - **Why Correct:** Because trace inspection confirms the `top_5` retrieved chunks contain the accurate 2026 policy and the MCP tool returned valid customer tier data, ingestion, indexing, and tool execution all succeeded. The fault boundary is therefore the generation/grounding stage, fixed by enforcing Citations or a grounding rubric and adding a regression eval.
  - **Why Other Options Are Incorrect:**
    - **A:** Ingestion and chunking succeeded because the complete 2026 refund policy was present in the retrieved chunks.
    - **B:** Vector index recall succeeded because the relevant policy chunks reached `top_5`.
    - **D:** The MCP server returned valid customer tier data, ruling out an authentication or tool-layer failure.
  - **When to Pick Which (Exam Hint):** Choose generation/grounding fixes (Citations, grounding rubric, regression evals) when `top_K` contains the right evidence; choose retrieval fixes (`Recall@K`, chunking, `RRF`) only when the right evidence is missing from `top_K`.

- **Q19: D.** — *Domain 4 · Production Prompt Incident Response Sequence*
  - **Why Correct:** Restoring SLOs takes top priority, so immediately rolling back `prompt_v42` to `prompt_v41` stops the 15% benign-query refusal spike right away. Afterward, capturing anonymized failing traces into the CI/CD regression suite, adding a `refusal_rate` burn-rate alert, and running a blameless postmortem prevent recurrence.
  - **Why Other Options Are Incorrect:**
    - **A:** Editing `prompt_v42` live in production prolongs user-facing impact and risks introducing new regressions without eval coverage.
    - **B:** Automatically retrying `stop_reason="refusal"` with `effort="high"` wastes tokens and reproduces the same refusal on benign queries.
    - **C:** Bypassing input safety classifiers weakens security rather than fixing the over-triggering `prompt_v42` change.
  - **When to Pick Which (Exam Hint):** Always choose immediate rollback first during a post-deploy behavioral spike (`refusal_rate`, `max_tokens_rate`), followed by regression capture and alerting; iterate on prompts only in staging/CI after SLOs are restored.

- **Q20: A.** — *Domain 5 · Golden-Set Saturation and Coverage Gaps*
  - **Why Correct:** Scoring 99.5% on an 80-item golden set while production defects climb is a classic sign of golden-set saturation and distribution drift/coverage gaps. Keeping the 80 items as a regression floor while building a harder capability suite from recent production failure cohorts (and checking for prompt contamination) restores eval signal.
  - **Why Other Options Are Incorrect:**
    - **B:** Lowering the CI/CD pass threshold from 95% to 80% makes an already-saturated gate even more permissive.
    - **C:** Replacing deterministic schema assertions with an uncalibrated LLM judge weakens objective verification without addressing missing failure modes.
    - **D:** Re-running the same 80 saturated items 10 times adds compute cost without testing any new production failure patterns.
  - **When to Pick Which (Exam Hint):** Choose expanding into a production-derived capability suite while keeping the golden set as a regression floor whenever static evals saturate near 100% despite user complaints.

- **Q21: B.** — *Domain 5 · `pass@k` vs. `pass^k` Reliability Metrics*
  - **Why Correct:** `pass@k` measures optimistic capability—whether *at least one* of `k` attempts succeeds—which can hide flakiness in multi-step agents. `pass^k` measures production consistency—whether *all `k`* attempts succeed—which is essential when every customer run must complete reliably.
  - **Why Other Options Are Incorrect:**
    - **A:** Neither `pass@k` nor `pass^k` measures token cost or `TTFT`; both measure task-completion reliability across `k` trials.
    - **C:** `pass^k` is an agentic reliability metric (used in benchmarks such as `tau-bench`), not an embedding retrieval metric.
    - **D:** `pass^k` requires every trial, including all intermediate tool calls, to succeed without error, and does not measure latency.
  - **When to Pick Which (Exam Hint):** Choose `pass^k` when evaluating production agents that must succeed reliably on every run; choose `pass@k` when measuring upper-bound capability (e.g., code synthesis where a human or verifier picks one winning candidate).

- **Q22: B.** — *Domain 5 · Mitigating LLM-as-Judge Position Bias*
  - **Why Correct:** A `first_slot_win_rate` of `0.88`, `position_flip_rate` of `0.72`, and `cohens_kappa` of `0.18` prove the pairwise judge is severely position-biased and poorly aligned with humans. Withholding CI/CD gating authority, randomizing/swapping `(A, B)` and `(B, A)` order, refining the rubric, and re-calibrating Cohen's kappa against human labels fixes the bias before gating releases.
  - **Why Other Options Are Incorrect:**
    - **A:** Upgrading to a larger judge model while still gating releases leaves an uncalibrated, position-biased gate in production.
    - **C:** Lowering the win-rate threshold from 55% to 45% lets even more unvetted candidates pass an untrustworthy judge.
    - **D:** Replacing Cohen's kappa with raw percent agreement ignores chance agreement and masks systematic bias.
  - **When to Pick Which (Exam Hint):** Choose withholding gating authority + `(A, B)`/`(B, A)` position swapping + rubric/kappa recalibration whenever `position_flip_rate` is high or `cohens_kappa` is low; grant CI/CD gating authority only after calibrated human agreement is verified.

- **Q23: D.** — *Domain 5 · Task-Matched Online Evaluation Metrics*
  - **Why Correct:** Structured JSON invoice extraction has ground-truth structure, so schema validity paired with stratified field-level human/reference audits accurately tracks correctness. Open-ended executive summaries lack a single reference answer, making A/B user edit rate and calibrated rubric sampling the right online quality signals.
  - **Why Other Options Are Incorrect:**
    - **A:** A generic "helpfulness" LLM judge misses strict field-level extraction errors such as wrong invoice totals or dates.
    - **B:** Output token length and `TTFT` measure latency/verbosity, not extraction accuracy or summary groundedness.
    - **C:** `Recall@K` and `MRR` are offline retrieval metrics and do not measure online executive-summary quality.
  - **When to Pick Which (Exam Hint):** Match online evals to output determinism: choose schema validity + stratified field audits for structured extraction, and user edit/acceptance rate + calibrated rubric sampling for open-ended generation.

- **Q24: A, C.** — *Domain 6 · Cache Prefix Ordering and Haiku 5.5 >100K Tier Cliff*
  - **Why Correct:** Moving the dynamic timestamp to the end of `messages` keeps the `Tools -> System` prefix (`>= 512` tokens) static so it hits the prompt cache at `0.1x` read cost. Trimming or chunking the prompt below `100,000` tokens also avoids Haiku 5.5's `>100K` pricing tier cliff, compounding the savings.
  - **Why Other Options Are Incorrect:**
    - **B:** Switching from `claude-haiku-5-5` to `claude-opus-5-5` multiplies per-token cost dramatically for a classification workload.
    - **D:** Disabling prompt caching and setting `effort="max"` both increase token spend and latency.
  - **When to Pick Which (Exam Hint):** Choose moving dynamic timestamps/IDs to the end of `Messages` whenever cache hits are 0%, and check prompt length against Haiku 5.5's `100K` tier cliff whenever Haiku inputs exceed `100,000` tokens.

- **Q25: B.** — *Domain 6 · Parallel Tool Execution and Adaptive Effort Tuning*
  - **Why Correct:** Executing the 5 independent read-only MCP lookups in parallel within a single turn cuts 5 sequential network round-trips down to 1. Pairing this with `output_config={"effort": "low"}` on simple formatting turns reduces unnecessary thinking-token decode time, directly lowering p95 total latency.
  - **Why Other Options Are Incorrect:**
    - **A:** Disabling response streaming worsens `TTFT` and does not speed up sequential tool round-trips.
    - **C:** Passing `budget_tokens=1024` on `claude-sonnet-5-5` triggers HTTP `400` because `4.7+`/`5.x` models require `thinking={"type": "adaptive"}` + `output_config={"effort": ...}`.
    - **D:** Switching from `streamable_http_client` to a 5-second polling loop adds artificial delay to every MCP call.
  - **When to Pick Which (Exam Hint):** Choose parallel tool calls whenever lookups are independent and `effort="low"` for formatting/classification turns; keep sequential tool calls only when step `N+1` depends on step `N`'s output.

- **Q26: D.** — *Domain 7 · Closing the Lethal Exfiltration Triad*
  - **Why Correct:** The agent combines untrusted input (vendor PDFs), sensitive data access (finance DB), and an external exfiltration channel (outbound email). Enforcing deterministic controls outside the model—recipient domain allowlisting, least-privilege DB scoping, and a mandatory `HITL` gate before sending external emails—closes the exploit path even if a PDF injects instructions.
  - **Why Other Options Are Incorrect:**
    - **A:** System-prompt warnings are probabilistic and cannot reliably block indirect prompt injection inside untrusted PDFs.
    - **B:** Lowering `output_config={"effort": "low"}` does not prevent the model from following injected tool-call instructions.
    - **C:** Enabling `ZDR` on OpenTelemetry and stripping PDF metadata headers do not stop injection payloads inside the PDF body text.
  - **When to Pick Which (Exam Hint):** Whenever an agent holds the lethal triad (untrusted input + sensitive access + external sink), always choose deterministic out-of-model controls (allowlists, least privilege, `HITL` gates) over prompt-level warnings.

- **Q27: C.** — *Domain 7 · Deterministic Pre-Execution Guardrails*
  - **Why Correct:** A deterministic pre-execution policy hook (`on_failure="block"`) inspects tool arguments before execution and rejects destructive `DROP TABLE` or mass-delete commands regardless of model output. Combining it with a sandboxed least-privilege DB role provides defense-in-depth at the database layer.
  - **Why Other Options Are Incorrect:**
    - **A:** A system-prompt SQL blocklist with `effort="high"` remains probabilistic and can be bypassed by prompt injection or model error.
    - **B:** A post-execution alert that pages SREs 5 minutes later only notifies after the table has already been dropped.
    - **D:** Setting `temperature=0.0` does not enforce authorization, and a 5-minute post-execution alert cannot prevent destructive SQL.
  - **When to Pick Which (Exam Hint):** Choose pre-execution policy hooks (`on_failure="block"`) + least-privilege credentials for any irreversible or destructive operation; use post-execution alerts only for auditing non-destructive anomalies.

- **Q28: A.** — *Domain 7 · OWASP MCP Top 10 Rug-Pull Mitigation*
  - **Why Correct:** Pinning cryptographic hashes of approved MCP tool schemas and descriptions—and blocking execution on unapproved drift—deterministically prevents silent "rug-pull" tool poisoning at runtime. This directly addresses OWASP MCP Top 10 integrity risks when consuming third-party MCP servers.
  - **Why Other Options Are Incorrect:**
    - **B:** HTTPS secures transport encryption but does not stop a compromised or malicious server from mutating tool descriptions, nor does skipping `Origin` checks help.
    - **C:** Disabling OAuth 2.1 token caching adds auth latency without verifying tool schema or description integrity.
    - **D:** Increasing `max_tokens` only changes output length and cannot deterministically detect or block schema drift.
  - **When to Pick Which (Exam Hint):** Choose cryptographic schema/description pinning with drift-blocking whenever connecting to external or third-party MCP servers; rely on CI review alone only for internal, version-locked MCP servers.

- **Q29: B.** — *Domain 7 · Workload Identity Federation and Least Privilege*
  - **Why Correct:** Workload identity federation (short-lived OIDC/IAM tokens) eliminates long-lived static secrets, scopes permissions per agent microservice, and enables per-service attribution. Pairing it with immutable audit logging of security-relevant actions satisfies enterprise rotation and compliance requirements.
  - **Why Other Options Are Incorrect:**
    - **A:** Copying the same static key into 12 `.env` files still leaves a shared blast radius and manual rotation overhead.
    - **C:** Injecting API keys into a cached `system` prompt header leaks secrets into model context and telemetry traces.
    - **D:** Serving the shared API key via an internal MCP tool places credentials directly into model-accessible context.
  - **When to Pick Which (Exam Hint):** Choose workload identity federation (short-lived OIDC/IAM tokens) + immutable audit logs for multi-service production fleets; use single `.env` keys only for local single-developer prototyping.

- **Q30: D.** — *Domain 8 · Parallel Agent Isolation with Git Worktrees*
  - **Why Correct:** Giving each headless Claude Code agent its own isolated `git worktree` (`--worktree`) eliminates shared `.git` index lock contention and file overwrites. Assigning disjoint file/module boundaries and gating merges with automated tests plus a cross-worktree overlap check ensures clean parallel integration.
  - **Why Other Options Are Incorrect:**
    - **A:** Running agents sequentially with a 5-second sleep sacrifices 3x parallelism and still risks dirty working-tree conflicts.
    - **B:** Mounting a single shared volume and committing with `--no-verify` worsens index lock collisions and bypasses pre-commit safety checks.
    - **C:** Working on the same `main` branch with `git push --force` overwrites peer commits and breaks repository integrity.
  - **When to Pick Which (Exam Hint):** Choose `--worktree` isolation + disjoint module boundaries + automated test/overlap merge gates whenever running parallel coding agents; run sequentially in one tree only for tightly coupled single-file edits.

- **Q31: C.** — *Domain 8 · Shadow-Mode Calibration for AI Code Review*
  - **Why Correct:** Deploying AI code review in shadow mode first lets the team measure precision and recall against human reviewers without blocking legitimate PRs. Retaining human oversight for high-risk changes before enabling merge gating prevents noisy false-positive bottlenecks.
  - **Why Other Options Are Incorrect:**
    - **A:** Enabling an uncalibrated AI reviewer as a hard merge blocker on day one while removing human review creates false-positive gridlock and misses high-risk bugs.
    - **B:** Skipping integration tests removes deterministic verification just to stay within the 2-minute PR check budget.
    - **D:** Restricting AI review to markdown and config files ignores the actual application code-review bottleneck.
  - **When to Pick Which (Exam Hint):** Choose shadow-mode calibration against human labels before enabling merge-blocking authority for any AI code reviewer; enable hard gating immediately only for deterministic linters and unit tests.

- **Q32: A.** — *Domain 8 · Enterprise Fleet Governance and Bounded Unattended Runs*
  - **Why Correct:** Organization-wide managed settings enforce MCP server allowlists, gateway routing, centralized OTel telemetry, and a security/quality review bar for shared `SKILL.md` files across all 150 developers. Bounding unattended CI/CD `claude -p` incident responders with `max_turns`, checkpoints, and human escalation prevents runaway loops and unauthorized actions.
  - **Why Other Options Are Incorrect:**
    - **B:** Allowing unvetted community MCP servers and unlimited unattended turns invites supply-chain compromises and unbounded cost/action loops.
    - **C:** Blocking all MCP servers across the engineering org removes critical engineering integrations rather than governing them.
    - **D:** Distributing a shared `ANTHROPIC_API_KEY` inside versioned `SKILL.md` templates leaks credentials across every developer workstation and repo.
  - **When to Pick Which (Exam Hint):** Choose org-wide managed settings + bounded `-p` runs (`max_turns`, checkpoints, escalation) for multi-team enterprise rollouts; allow local user-level MCP experimentation only in isolated sandbox accounts.
