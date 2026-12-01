# `CCDV-P` Production Scenario Bank (`20` Scenarios)

Use these 20 realistic production-operations scenarios to practice multi-constraint trade-off analysis across Domains 1–8. Read the constraints first, formulate your own architecture/remediation decision, and then check the **Model Solution** and **Rejected Trade-Offs**.

---

## Domain 1: Advanced Agent Architecture and Orchestration (`S01`–`S04`)

### `S01` — Evolving a Noisy Multi-Turn Agent Back to a Workflow
- **Context:** A billing reconciliation agent runs 9–14 turns per invoice, costs $0.42/run, and fails 11% of the time when it skips a tax-lookup step. Production traces show 92% of invoices follow the exact same 4-step path.
- **Constraints:** Reduce cost by >50%, bring failure rate below 1%, preserve agentic handling for the 8% complex edge cases.
- **Model Solution:** Extract the 4-step common path into a **deterministic workflow** (code-enforced sequence + structured output validation) and route only flagged exceptions (missing PO, multi-currency split) to a bounded supervisor agent.

### `S02` — Context-Isolated Parallel Subagents with Durable Checkpoints
- **Context:** A due-diligence orchestrator spawns 4 parallel subagents (legal, financial, security, compliance). When a subagent times out at minute 18, the entire 20-minute run restarts from scratch, and subagents leak irrelevant legal text into financial summaries.
- **Constraints:** Survive worker timeouts without re-running completed workers; eliminate cross-domain context bleed.
- **Model Solution:** Isolate each subagent in its own `ClaudeSDKClient` context receiving only its domain ID and typed schema, and persist a **durable checkpoint** (`WAL` / `PostgresSaver` / `Temporal` activity) after each worker completes so restarts resume from the failed worker only.

### `S03` — Surviving Model Version Upgrades Mid-Session
- **Context:** Long-running research sessions span 36 hours. When the team upgrades from `claude-sonnet-4-8` to `claude-sonnet-5-5`, resumed sessions crash with `400` errors on legacy thinking parameters.
- **Constraints:** Zero aborted in-flight sessions during model rollouts.
- **Model Solution:** Store `model_id` and `harness_version` inside every session checkpoint. Route resumed sessions to their checkpointed `model_id` (or normalize request parameters at the gateway, dropping `budget_tokens` in favor of `thinking={"type": "adaptive"}` + `output_config={"effort": ...}` on `4.7+`/`5.x`).

### `S04` — Long-Running Session Hits Context & Cache-Busting Ceiling
- **Context:** An engineering assistant injects updated repo rules into the `system` prompt every 5 turns. Cache read hit rate drops to 4%, and sessions hit the context limit at turn 28.
- **Constraints:** Restore >80% prompt-cache hit rate and extend sessions to 60+ turns.
- **Model Solution:** Keep `Tools -> System -> Messages` static; append dynamic repo rules as new user/tool turns (`cache-safe instruction delta`). Use `tool_search` (`tool_search_tool_regex_20251119`) for large tool catalogs and enable `compact-2026-09-04` (on-demand) or `compact-2026-01-12` (threshold, without combining with `context-management-2025-06-27`).

---

## Domain 2: Production Integration, Reliability, and Knowledge Grounding (`S05`–`S08`)

### `S05` — Cross-Cloud Fallback Breaks on Microsoft Foundry
- **Context:** A primary Anthropic API service uses `Files API`, `Agent Skills`, and `programmatic tool calling`. During an upstream spike, traffic fails over to Microsoft Foundry and every request fails with HTTP `400`.
- **Constraints:** Maintain seamless failover without stripping capabilities on primary traffic.
- **Model Solution:** Enforce **capability-aware routing** at the gateway: strip or emulate unsupported features before routing to Foundry (which returns `400` for dynamic filtering, Agent Skills, programmatic tool calling, and Files API), or fail over feature-dependent traffic to a parity-verified region/provider.

### `S06` — Binding Constraint Analysis: RPM vs. ITPM vs. Batch
- **Context:** A nightly compliance pipeline processes 60,000 contracts (average 45,000 tokens each). Realtime calls hit `429` `ITPM` limits within 90 seconds, even though `RPM` is at 15% of quota.
- **Constraints:** Finish nightly within 6 hours and cut spend by 50%+.
- **Model Solution:** `ITPM` (not `RPM`) is the binding constraint. Move the workload to the **Message Batches API** (`50%` discount, 100k requests / 256 MB per batch, 24h window) and stack **prompt caching** on the shared compliance rubric (`Tools -> System`).

### `S07` — Zero-Downtime Remote MCP Schema Migration
- **Context:** Upgrading an internal `MCPServer` (`mcp>=2.0.0`) changes a `search_orders` tool parameter from `customer_id: int` to `account_uuid: str`. Canary agents immediately fail schema validation.
- **Constraints:** Zero downtime across 12 consuming agent services.
- **Model Solution:** Version the MCP tool (`search_orders_v2` or dual-accepting schema during deprecation window), validate OAuth 2.1 + `Origin` headers on `streamable_http_client`, run migration evals against staging, and perform progressive canary rollout with automated rollback.

### `S08` — Isolating a RAG Grounding Regression
- **Context:** Customers report that a policy Q&A bot answers confidently with outdated 2024 refund rules despite 2026 PDFs being uploaded.
- **Constraints:** Pinpoint whether ingestion, retrieval, reranking, or generation is at fault.
- **Model Solution:** Inspect trace retrieval spans: if 2026 chunks are absent from `top_k`, fix ingestion/chunking (`docling` + metadata freshness filter); if present in `top_50` but dropped before `top_5`, tune hybrid BM25 + dense `RRF` and cross-encoder reranking; if in `top_5` but ignored, enforce Citations API + uncertainty declaration.

---

## Domain 3: Observability and Production Monitoring (`S09`–`S10`)

### `S09` — Privacy-Compliant Telemetry Under Zero Data Retention (`ZDR`)
- **Context:** Healthcare compliance requires `ZDR`, yet SREs need to debug sudden cost spikes and tool loops.
- **Constraints:** Zero prompt/completion bodies in logs or traces; full cost and loop visibility.
- **Model Solution:** Configure OTel GenAI `v0.1.0` in `NO_CONTENT` mode, use **single-source** `anthropic>=2.14.0` built-in OTel tracing (disabling redundant contrib instrumentation), and export `gen_ai.request.id`, `input_tokens`, `cache_read_input_tokens`, `stop_reason`, and tool-call latency/error spans.

### `S10` — Catching Silent Drift After a Model Update
- **Context:** After switching to a new model snapshot, HTTP `200` rate stays at 99.9%, but user escalations double over 48 hours.
- **Constraints:** Detect behavioral drift within 15 minutes on future rollouts.
- **Model Solution:** Add **multi-window burn-rate alerts** (`14.4x` / `6x`) on behavioral SLIs (`refusal_rate`, `max_tokens_rate`, `avg_tool_calls_per_turn`, `cache_hit_ratio`) and run **failure-cohort trace sampling** (100% capture of escalated/refused traces) segmented by `model_id`.

---

## Domain 4: Advanced Debugging and Incident Response (`S11`–`S12`)

### `S11` — Intermittent Truncation Behind HTTP `200 OK`
- **Context:** Streaming responses occasionally end mid-JSON even though the API gateway logs `HTTP 200`.
- **Constraints:** Prevent partial JSON from reaching downstream parsers.
- **Model Solution:** Inspect SSE stream events: `HTTP 200` is sent on stream start, while mid-stream `529` overloaded errors or `stop_reason="max_tokens"` arrive inside SSE frames. Check terminal event + `stop_reason` before parsing, log `request-id`, and handle `max_tokens` without blind retries.

### `S12` — Production Incident Response & Learning Loop
- **Context:** A prompt update causes 18% of legitimate financial queries to trigger `stop_reason="refusal"`.
- **Constraints:** Restore service in <5 minutes and prevent recurrence.
- **Model Solution:** Immediately **roll back** the prompt version via progressive delivery config (mitigate first, debug second). Then extract 20 failing anonymized traces into the CI/CD regression suite and add a `refusal_rate > 2%` burn-rate alert.

---

## Domain 5: Evaluation Engineering and Quality Assurance (`S13`–`S14`)

### `S13` — Preventing Golden-Set Saturation & Contamination
- **Context:** A team's 100-item golden set has scored 99% for four months, yet production CSAT is falling.
- **Constraints:** Restore predictive CI/CD gating without slowing releases.
- **Model Solution:** Separate **regression** tests (keep at 100%) from **capability** tests; mine recent production failure cohorts to add fresh, harder edge cases; audit for prompt-engineering contamination on held-out items.

### `S14` — Task-Matched Online Evaluation Under Live Traffic
- **Context:** A platform serves both structured invoice extraction and open-ended executive summaries, evaluated with a single generic "helpfulness" LLM judge.
- **Constraints:** Align online quality tracking with actual user outcomes.
- **Model Solution:** Split online metrics by task type: **extraction** uses schema validity + field-level audit sampling; **generation** uses A/B user edit rate + calibrated rubric sampling (with randomized pair order and `cohens_kappa >= 0.70`).

---

## Domain 6: Cost and Latency Optimization at Scale (`S15`–`S16`)

### `S15` — Eliminating Haiku 5.5's `>100K` Tier Cliff
- **Context:** A document classifier uses Haiku 5.5 with 115K-token prompts and sees unexpected per-token cost jumps.
- **Constraints:** Cut cost by >40% without losing accuracy.
- **Model Solution:** Trim/chunk context below `100K` tokens to stay on Haiku 5.5's `<=100K` pricing tier, place static classification instructions + few-shot examples first (`>= 512` tokens) for prompt caching, and route only ambiguous items to Sonnet 5.5.

### `S16` — Cutting p95 Total Latency Without Hurting TTFT
- **Context:** A research assistant has fast `TTFT` (0.6s) via streaming, but p95 total latency is 14s because it calls 4 MCP tools sequentially and uses `effort="high"` on every turn.
- **Constraints:** Bring p95 total latency under 5s.
- **Model Solution:** Execute independent read-only MCP tool calls **in parallel** within a single turn, lower `output_config={"effort": "low"}` on routing/formatting turns, and add prompt-cache checkpoints on the shared prefix.

---

## Domain 7: Runtime Guardrails and Production Security (`S17`–`S18`)

### `S17` — Closing an Indirect Prompt-Injection Exfiltration Path
- **Context:** A support agent summarizes external emails (untrusted), queries internal CRM (private data), and posts Slack/email updates (external channel). A crafted email tricks the agent into leaking another tenant's CRM record.
- **Constraints:** Close the exploit deterministically without removing email summarization.
- **Model Solution:** The **exfiltration triad** is active. Enforce deterministic controls outside the model: scope CRM queries to `ticket_account_id == target_account_id`, enforce a recipient domain allowlist, and require **human approval** before any external send.

### `S18` — Eliminating Static API Keys & MCP Tool Poisoning
- **Context:** 14 microservices share two static `ANTHROPIC_API_KEY` secrets and pull third-party MCP tool descriptions dynamically at runtime.
- **Constraints:** Meet enterprise audit and OWASP Agentic (`ASI01`–`ASI10`) / MCP (`MCP01`–`MCP10:2025`) standards.
- **Model Solution:** Migrate services to **workload identity federation** (short-lived OIDC/IAM tokens) with least-privilege per-agent scopes, pin MCP tool-schema hashes to block rug-pull poisoning, and log all security-relevant tool calls to an immutable audit sink.

---

## Domain 8: Agent Fleet Operations for Software Delivery (`S19`–`S20`)

### `S19` — Parallel Coding Agents Colliding on Shared Files
- **Context:** Four headless Claude Code agents run concurrently in one repo checkout to implement 4 features, overwriting each other's edits and breaking `git status`.
- **Constraints:** Run 4x parallel velocity with zero cross-agent corruption.
- **Model Solution:** Dispatch each agent in an isolated `git worktree` (`--worktree`) scoped to disjoint module boundaries, and run `evaluate_worktree_merge_gate` (tests + lint + file-overlap check) before merging any branch.

### `S20` — Scaling AI Code Review & Org-Wide Governance Safely
- **Context:** A 200-engineer org wants AI code review to auto-block PRs and teams are installing unvetted community MCP servers and `SKILL.md` skills.
- **Constraints:** Prevent noisy false-positive PR blocks and shadow MCP data leaks.
- **Model Solution:** Launch AI code review in **shadow mode** first, calibrating precision/recall against human reviewers before enabling merge gating. Enforce **organization-wide managed settings** with MCP allowlists, centralized gateway routing, OTel telemetry, and a security/quality review bar for shared Skills.
