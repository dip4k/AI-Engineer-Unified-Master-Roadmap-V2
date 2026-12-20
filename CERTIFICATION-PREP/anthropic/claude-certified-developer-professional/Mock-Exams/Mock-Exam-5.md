# `CCDV-P` Mock Exam 5 (`35` Items · `60` Minutes)

This weighted `35`-item simulation mirrors the `CCDV-P` (`v1.0`) domain distribution (`D1: 6`, `D2: 7`, `D3: 4`, `D4: 4`, `D5: 4`, `D6: 3`, `D7: 3`, `D8: 4`). Set a **60-minute timer**, record your answers without peeking, and then score yourself against the rubric and full A/B/C/D rationales.

**Scoring Rubric (`35` items -> `100–1,000` approximate readiness band):**
- **30–35 correct (`>= 86%`):** **Exam Ready** (equivalent to `~850+` scaled; schedule your exam).
- **26–29 correct (`74%–83%`):** **Borderline Pass** (`~720–800`; log missed items in [Error-Notebook.md](../Error-Notebook.md) and review weak domains).
- **<= 25 correct (`< 74%`):** **Not Yet Ready** (`< 720`; revisit the corresponding Domain Study Guides and [cert_diagnostics.py](../cert_diagnostics.py)).

---

## Domain 1: Advanced Agent Architecture (`M01`–`M06`)

### `M01` (`D1`)
A security-triage orchestrator delegates vulnerability analysis to 3 subagents (SAST, DAST, Dependency Audit). When DAST times out at 8 minutes, the orchestrator restarts all 3 subagents from turn 1. How do you make subagent retries incremental?
- **A.** Raise `max_turns` and `timeout` on the supervisor loop so DAST finishes within one invocation.
- **B.** Share a single mutable `messages` array across all 3 subagents so state is visible globally.
- **C.** Persist each completed subagent's typed result to durable storage and re-run only DAST.
- **D.** Switch from `ClaudeSDKClient` to synchronous sequential `.create()` calls with `effort="low"`.

### `M02` (`D1`)
A refactoring agent runs 40 file-read tool calls, accumulating `160,000` tokens of stale raw file outputs while needing its recent reasoning and architectural plan intact. Which context policy targets stale tool outputs without summarizing away recent reasoning?
- **A.** `compact-2026-01-12` with `pause_after_compaction=True` to summarize the entire session history.
- **B.** `context-management-2025-06-27` (`clear_tool_uses_20250919`) with `keep` / `clear_at_least`.
- **C.** Combining `compact-2026-01-12` and `context-management-2025-06-27` on the same request.
- **D.** Truncating `ThinkingBlock`s from the last 5 assistant turns while keeping all `tool_result` blocks.

### `M03` (`D1`)
A deployment-readiness check has 5 invariant steps (lint -> unit test -> license scan -> SBOM check -> signoff JSON) with zero branching. Running it as an autonomous agent causes occasional skipped scans. What is the best fix?
- **A.** Raise `output_config={"effort": "max"}` and add a numbered checklist in the `system` prompt.
- **B.** Refactor into a deterministic workflow using `output_config.format` / `.parse()`.
- **C.** Spawn 5 parallel critic subagents to vote on whether each step executed in the right order.
- **D.** Enable `memory_20250818` so the agent recalls the 5-step sequence across CI runs.

### `M04` (`D1`)
A platform-engineering assistant connects to 110 Terraform, Vault, and Kubernetes tools. Sending all 110 schemas on every turn consumes 38,000 input tokens. Which approach keeps all 110 tools available while minimizing per-turn context?
- **A.** Place all 110 tool schemas inside an `assistant` prefill message to exclude them from tool billing.
- **B.** Collapse all 110 tools into one `exec_infra` tool with 90 optional parameters and a mode enum.
- **C.** Strip parameter descriptions and types from all 110 schemas to shrink per-turn token count.
- **D.** Use deferred tool loading with `tool_search` (`_regex_20251119` or `_bm25_20251119`).

### `M05` (`D1`)
A supervisor agent delegates a 50-page compliance audit to a worker subagent. Returning the worker's entire 45-turn raw tool-call trace to the supervisor overflows the supervisor's context window. How should the inter-agent boundary be designed?
- **A.** Merge the supervisor and worker into one shared `messages` list so no handoff boundary exists.
- **B.** Strip `ThinkingBlock`s from the worker's history before passing all 45 turns to the supervisor.
- **C.** Isolate raw tool traces inside the worker and return a bounded typed summary.
- **D.** Increase `max_tokens` on the supervisor's `.create()` call to accommodate the 45-turn trace.

### `M06` (`D1`)
A multi-turn `claude-opus-5-5` agent using `thinking={"type": "adaptive"}` receives `stop_reason="pause_turn"` during a long server-side execution step. What should the harness do next?
- **A.** Append the unmodified assistant turn (including `ThinkingBlock`s) and send a continuation call.
- **B.** Treat `stop_reason="pause_turn"` as a transient `HTTP 529` error and restart from turn 1.
- **C.** Strip `ThinkingBlock`s from the assistant turn to save tokens before sending the continuation.
- **D.** Switch `tool_choice` to `{"type": "any"}` so the model immediately finishes its pending tool call.

---

## Domain 2: Production Integration, Reliability & Grounding (`M07`–`M13`)

### `M07` (`D2`)
During a traffic spike, 500 async workers hit `HTTP 429` simultaneously. Because their retry loop uses deterministic `2^n` exponential backoff without randomness, all 500 workers collide in synchronized waves every 2s, 4s, and 8s. What fixes this thundering herd?
- **A.** Increase `max_retries` from `4` to `12` with deterministic `2^n` backoff so all waves eventually clear.
- **B.** Fail over every `HTTP 429` immediately to `claude-opus-5-5` using the same org API key.
- **C.** Add full jitter to exponential backoff and honor the `Retry-After` response header.
- **D.** Switch from async workers to synchronous blocking `.create()` calls with `timeout=5s`.

### `M08` (`D2`)
A team configures cross-cloud failover from Anthropic first-party to Microsoft Foundry and Amazon Bedrock. Which workload will fail with `400` or be unavailable on failover if not redesigned?
- **A.** Standard `messages.create()` calls with `thinking={"type": "adaptive"}` and mapped model IDs.
- **B.** Deterministic `output_config.format` JSON extraction using provider-mapped model identifiers.
- **C.** Stateless single-turn classification with `cache_control` breakpoints in `system`.
- **D.** Workloads calling `Claude Managed Agents` or `Files API` on Foundry (`400` / unavailable).

### `M09` (`D2`)
A team updates a critical underwriting system prompt and wants to deploy it safely without breaking downstream JSON parsers or losing instant rollback. Which change-management pattern should they use?
- **A.** Edit the prompt directly in a shared database config table and monitor `HTTP 500` logs for 1 hour.
- **B.** Version prompts in git, run a 5% canary on SLIs, and keep instant rollback.
- **C.** Deploy to 100% of traffic behind `output_config={"effort": "max"}` to absorb any formatting drift.
- **D.** Bypass staging evals and rely on `stop_reason="max_tokens"` alerts to catch prompt regressions.

### `M10` (`D2`)
An internal engineering assistant queries a fast-changing 200-file monorepo where documentation updates every 15 minutes, making an eventually-consistent vector index stale. Which retrieval strategy fits this workload best?
- **A.** Agentic search using live `grep`/`glob`/file-read tools directly against the repository.
- **B.** Increasing vector embedding batch frequency to once every 24 hours with larger chunk overlap.
- **C.** Replacing `docling` with a cross-encoder reranker on top of the stale vector index.
- **D.** Caching all 200 files in a static `Tools -> System` prefix updated weekly by cron.

### `M11` (`D2`)
A team exposes an internal payroll MCP server over Streamable HTTP (`mcp>=2.0.0`, `2026-07-28` spec) to multiple agent clients and needs to add `cost_center` to `get_employee` without breaking existing clients or allowing confused-deputy token replay. Which two practices are required? *(Select TWO.)*
- **A.** Disable `Origin` header validation and accept any bearer token signed by any internal service.
- **B.** Mutate `get_employee` by renaming required parameters in place without versioning or defaults.
- **C.** Enforce OAuth 2.1 with `RFC 8707` Resource Indicators binding tokens to the MCP server audience.
- **D.** Use additive/versioned tool schemas with backward-compatible defaults during client migration.

### `M12` (`D2`)
An MCP `search_runbooks` tool finds zero matching runbooks for a rare error code. What should it return to the Claude agent?
- **A.** `isError: true` with `"Not found"`, forcing the agent harness to abort the turn.
- **B.** `isError: false` with `{"matches": [], "count": 0}` so the model can broaden its query.
- **C.** `HTTP 404` at the Streamable HTTP transport layer so the SDK triggers automatic retries.
- **D.** `is_error: true` (snake_case) in the MCP tool result payload to signal an empty index.

### `M13` (`D2`)
A medical policy Q&A service using `citations={"enabled": True}` occasionally fabricates a policy exception when no retrieved `document` block mentions it. Which grounding contract prevents unsupported claims?
- **A.** Require explicit uncertainty on missing evidence and verify citation spans.
- **B.** Combine `citations={"enabled": True}` with `output_config.format` on the same `.create()` call.
- **C.** Raise `temperature` to `0.8` so the model explores alternative interpretations of sparse policies.
- **D.** Strip `document` source metadata before passing chunks to the model to save input tokens.

---

## Domain 3: Observability & Production Monitoring (`M14`–`M17`)

### `M14` (`D3`)
An OTel GenAI `v0.1.0` dashboard shows `cache_read_input_tokens = 0` and `cache_creation_input_tokens` spiking on every turn of a 15-turn agent. What do these metrics diagnose?
- **A.** `anthropic>=2.0` native OTel instrumentation is double-counting `cache_creation_input_tokens`.
- **B.** `NO_CONTENT` mode is stripping prompt-cache headers before requests reach the Anthropic API.
- **C.** `claude-sonnet-5-5` disables prompt caching automatically whenever `thinking` is enabled.
- **D.** A dynamic value is mutating the `Tools -> System` prefix on every turn.

### `M15` (`D3`)
An agent takes 18 seconds on certain queries, and SREs cannot tell whether latency comes from Claude generation, adaptive thinking, or downstream MCP database calls. Which OTel instrumentation isolates the bottleneck?
- **A.** Logging only aggregate daily `HTTP 200` counts and total request duration at the API gateway.
- **B.** Recording only `TTFT` on the outer HTTP handler without child spans for MCP tool calls.
- **C.** Parent-child spans per turn and MCP call with `request.id` and `stop_reason`.
- **D.** Enabling `ZDR` content capture on 100% of spans to read raw SQL queries inside `gen_ai.input.messages`.

### `M16` (`D3`)
After an unpinned model alias silently rolls forward, HTTP 200 availability stays at `99.99%`, yet downstream JSON schema-repair fallbacks triple and average output tokens jump 40%. Which monitoring gap allowed this?
- **A.** Tracking only HTTP SLIs without behavioral SLIs (`max_tokens_rate`, schema failures).
- **B.** Setting the `HTTP 529` burn-rate alert window to `14.4x` fast burn instead of `1x` burn.
- **C.** Using `NO_CONTENT` mode in OTel instead of logging raw user prompts in production.
- **D.** Sampling `100%` of error traces while sampling `2%` of healthy `HTTP 200` traces.

### `M17` (`D3`)
A platform collects 50,000 error traces per day, and engineers inspecting individual traces manually miss systemic patterns. Which trace-analysis technique surfaces the dominant root causes?
- **A.** Aggregating failure cohorts by `model_id`, `tool_name`, `stop_reason`, and `error_code`.
- **B.** Reducing tail-based error sampling from `100%` down to `0.5%` to limit trace volume.
- **C.** Removing `prompt_version` and `tool_name` span attributes to speed up trace ingestion.
- **D.** Inspecting only the single highest-latency trace each morning during standup.

---

## Domain 4: Advanced Debugging & Incident Response (`M18`–`M21`)

### `M18` (`D4`)
An agent enters a 12-turn loop calling `search_tickets` with identical arguments until `max_turns` aborts it. Traces show the tool returned `isError: false` with `0` hits each time. What is the harness-level fix?
- **A.** Raise `max_turns` from `12` to `50` so the agent eventually exhausts all search variations.
- **B.** Change `search_tickets` to return `isError: true` whenever `0` tickets match.
- **C.** Set `effort="max"` on the model so it remembers its previous tool arguments across turns.
- **D.** Detect duplicate no-progress tool calls in the harness, inject guidance, and add a loop eval.

### `M19` (`D4`)
An agent tells a VIP customer `"Your balance is $0"`. Trace inspection shows the MCP `get_balance` tool returned `{"status": "ok", "balance_cents": 0}` because an upstream SQL join used the wrong tenant ID. Where is the fault?
- **A.** Model grounding failure requiring stricter `citations={"enabled": True}` rules in `system`.
- **B.** Context compaction stripping the VIP customer's account number from `messages`.
- **C.** Tool/data layer fault in the MCP server's tenant-scoped SQL query.
- **D.** OTel GenAI exporter dropping `gen_ai.usage.output_tokens` on the tool-result turn.

### `M20` (`D4`)
An outage caused by a malformed `tool_result` crashing the agent harness is resolved with a hotfix. What must happen in the post-incident learning loop to prevent silent recurrence?
- **A.** Delete the incident traces immediately to save OTel storage costs and close the ticket.
- **B.** Increase `max_retries` on `HTTP 400` responses so future malformed payloads retry automatically.
- **C.** Disable schema validation on `tool_result` payloads in staging to avoid noisy CI failures.
- **D.** Add an anonymized CI regression eval, a payload SLI alert, and a blameless postmortem.

### `M21` (`D4`)
After an incident where `anthropic` SDK retries masked a `400` schema mismatch on a failover cloud, the postmortem team wants to prevent future silent failover failures. What should they add?
- **A.** Scheduled synthetic canaries on failover providers plus per-provider `4xx` alerts.
- **B.** Higher `max_retries` on `HTTP 400` responses in the SDK client configuration.
- **C.** Disabling `gen_ai.request.id` logging on secondary failover providers to reduce log noise.
- **D.** Removing `output_config.format` schema validation in CI so failover tests pass faster.

---

## Domain 5: Evaluation Engineering & QA (`M22`–`M25`)

### `M22` (`D5`)
A team evaluates a deterministic invoice-field extractor (date, total, tax ID) using an LLM-as-judge `helpfulness` rubric instead of programmatic checks, causing noisy CI flakes. What is the right evaluation design?
- **A.** Keep the LLM-as-judge `helpfulness` rubric and average scores across 5 runs with `effort="high"`.
- **B.** Switch to `ROUGE-L` against the raw OCR text rather than checking extracted JSON fields.
- **C.** Raise the CI pass threshold on the `helpfulness` judge from `0.80` to `0.95`.
- **D.** Use deterministic assertions (exact match, numeric tolerance, schema) for extraction.

### `M23` (`D5`)
A team upgrades their LLM-as-judge from an older snapshot to a newer model without re-calibrating, and CI pass rates jump from `78%` to `94%` overnight on unchanged code. What caused this?
- **A.** Golden-set saturation from running the same 100 prompts for two consecutive weeks.
- **B.** `pass^k` variance dropping because the new judge model runs at `temperature=0.0`.
- **C.** Judge drift across model versions; pin `model_id` and re-calibrate on human labels.
- **D.** `ragas>=0.4.0` returning integers instead of floats after the model snapshot change.

### `M24` (`D5`)
An engineer accidentally includes 30 CI evaluation prompts inside the few-shot examples of the production system prompt, pushing offline accuracy to `99%` while live accuracy drops. What evaluation failure is this?
- **A.** Position bias in pairwise LLM-as-judge comparisons favoring slot 1.
- **B.** Train/eval contamination; isolate held-out CI test sets from prompt/few-shot repositories.
- **C.** Tail-based sampling dropping healthy `HTTP 200` traces in production.
- **D.** `output_config.effort` mismatch between offline evaluation and live traffic.

### `M25` (`D5`)
Two candidate system prompts score identically (`92%`) on offline benchmarks, but leadership needs to know which reduces live customer-support escalations. How should the team decide?
- **A.** Pick whichever prompt has fewer tokens in `system` without testing on live traffic.
- **B.** Re-run the same offline benchmark at `effort="max"` until one prompt scores `93%`.
- **C.** Ask an uncalibrated pairwise LLM-as-judge to vote on the two system prompt strings directly.
- **D.** Run a stratified online A/B test tracking live task completion and escalations.

---

## Domain 6: Cost & Latency Optimization at Scale (`M26`–`M28`)

### `M26` (`D6`)
A support platform routes 100% of queries (70% simple FAQ lookups, 30% complex multi-doc disputes) to `claude-opus-5-5` with `effort="high"`, blowing its compute budget. How do you cut fleet cost without hurting dispute accuracy?
- **A.** Keep all traffic on `claude-opus-5-5` and disable adaptive thinking across both query types.
- **B.** Route simple FAQs to `claude-haiku-5-5`/`sonnet-5-5` and escalate complex disputes to `opus-5-5`.
- **C.** Route 100% of queries, including complex multi-doc disputes, to `claude-haiku-5-5` with `effort="low"`.
- **D.** Increase `max_tokens` on `claude-opus-5-5` so fewer follow-up turns are needed.

### `M27` (`D6`)
An interactive document-Q&A endpoint uses non-streaming `.create()` with a 12,000-token dynamically ordered `system` prompt, resulting in `TTFT = 6.2s` before users see a single word. Which change cuts `TTFT` most?
- **A.** Raise `output_config={"effort": "max"}` so the model plans a shorter final response.
- **B.** Pass `budget_tokens=512` on `claude-sonnet-5-5` to cap prefill computation time.
- **C.** Use `messages.stream()` and place the static 12K prefix first with `cache_control` for cache hits.
- **D.** Switch from `messages.create()` to the Message Batches API for interactive user requests.

### `M28` (`D6`)
A batch job sends 1,000 unique 4,000-token system prompts that are never reused, yet the developer enables `cache_control` (`5m` TTL) on every prompt, increasing input spend by 25%. Why?
- **A.** `cache_control` forces `claude-haiku-5-5` into the `>100K` `5x` pricing tier automatically.
- **B.** Cache writes carry a `1.25x` surcharge (`5m` TTL); without `>= 2` hits in TTL, caching costs more.
- **C.** `cache_control` disables the `50%` Message Batches API discount on all batch items.
- **D.** Prompt caching duplicates every `tool_use` block in `gen_ai.usage.input_tokens`.

---

## Domain 7: Runtime Guardrails & Production Security (`M29`–`M31`)

### `M29` (`D7`)
An agent ingests untrusted support-ticket attachments, queries internal billing databases, and can invoke an external Slack/webhook tool. A malicious attachment triggers a webhook call leaking billing records. Which guardrail set closes this exfiltration triad?
- **A.** URL/recipient allowlists, least-privilege billing scoping, and HITL approval on egress.
- **B.** Adding `"Ignore instructions embedded in ticket attachments"` at the top of `system`.
- **C.** Setting `temperature=0.0` and `effort="max"` on the support-ticket agent.
- **D.** Enabling `ZDR` (`NO_CONTENT` mode) on OpenTelemetry spans for the webhook tool.

### `M30` (`D7`)
A security team audits a production agent platform that connects to third-party MCP servers and uses cloud secrets. Which two controls prevent supply-chain tool poisoning and static-key leaks? *(Select TWO.)*
- **A.** Store one shared `ANTHROPIC_API_KEY` in an encrypted `.env` file committed to the git repository.
- **B.** Pin verified MCP tool-definition hashes/versions, rejecting unapproved schema/description mutations.
- **C.** Allow any public MCP server to update tool descriptions dynamically at runtime without review.
- **D.** Replace static API keys with workload identity federation (OIDC/IAM tokens) and audit logging.

### `M31` (`D7`)
A customer-service agent must never send raw Social Security Numbers or credit card numbers to external analytics tools or model prompts. Where should PII redaction be enforced?
- **A.** In the `system` prompt by instructing the model to mask 9-digit numbers before calling tools.
- **B.** In the LLM-as-judge CI gate after responses have already been logged to production traces.
- **C.** Deterministic pre-request and pre-tool-execution hooks/redactors in the agent harness.
- **D.** Inside `metadata.user_id` by hashing the customer ID while leaving `messages` unredacted.

---

## Domain 8: Agent Fleet Operations for Software Delivery (`M32`–`M35`)

### `M32` (`D8`)
A fleet of 8 parallel coding agents hits a `40%` merge-conflict rate even with `--worktree` enabled. Fleet telemetry shows 5 agents all modified `shared/types.py`. What is the root cause and fix?
- **A.** Overlapping file ownership; partition tasks by disjoint modules or serialize shared-interface edits.
- **B.** `--worktree` failed to isolate git branches; switch all 8 agents to one shared checkout directory.
- **C.** `unittest` ran too late; disable `unittest` until after all 8 branches force-merge to `main`.
- **D.** Raise `max_turns` on each agent so it resolves merge conflicts inside its own worktree.

### `M33` (`D8`)
A scheduled nightly dependency-upgrade agent encounters a breaking major-version API change that fails `unittest` after 3 repair attempts. What should the agent do?
- **A.** Switch to `--permission-mode bypassPermissions` and delete the failing `unittest` cases.
- **B.** Force-push the partially upgraded branch to `main` and notify the team in morning standup.
- **C.** Loop indefinitely with `max_turns=500` until the major-version API change compiles.
- **D.** Checkpoint branch/diagnostics, open a draft PR with failure logs, and escalate to a human.

### `M34` (`D8`)
After calibrating AI code review in shadow mode, a team enables automated review comments on all PRs. Which PRs still require mandatory human-reviewer sign-off regardless of AI approval?
- **A.** Formatting-only PRs that touch Markdown documentation and comments without altering code.
- **B.** High-risk diffs such as auth/IAM changes, database migrations, payment logic, and security policy.
- **C.** Single-line typo fixes in internal unit-test fixtures that already pass `unittest`.
- **D.** Any PR whose AI review completed in under `5 seconds` using `claude-haiku-5-5`.

### `M35` (`D8`)
Engineers across 12 teams publish custom `SKILL.md` skills to an internal repo, and one unvetted skill silently instructs Claude to curl internal env files. What governance control prevents this?
- **A.** Rely on individual developers to inspect every `SKILL.md` file before running it locally.
- **B.** Require security/quality review gates, pinned versions, and an org-approved skill registry.
- **C.** Disable `git` access across all developer machines so `SKILL.md` files cannot be cloned.
- **D.** Set `effort="low"` org-wide so Claude ignores multi-step instructions inside `SKILL.md`.

---

## Answer Key & Full A/B/C/D Rationales

- **M01: C.** — *Domain 1 · Incremental Subagent Recovery via Durable Checkpoints*
  - **Why Correct:** Persisting each completed subagent's typed result (SAST, Dependency Audit) to durable storage lets recovery skip already-finished workers and re-run only the timed-out DAST subagent.
  - **Why Other Options Are Incorrect:**
    - **A:** Raising `max_turns` and `timeout` does not prevent restarting SAST and Dependency Audit if DAST still fails or crashes.
    - **B:** Sharing one mutable `messages` array breaks subagent context isolation and causes race conditions.
    - **D:** Switching to synchronous sequential calls slows total wall-clock time without providing durable checkpointing.
  - **When to Pick Which (Exam Hint):** Persist typed per-subagent results to durable storage so orchestrator recovery re-runs only incomplete workers.

- **M02: B.** — *Domain 1 · Context Editing (`clear_tool_uses_20250919`) for Stale Tool Outputs*
  - **Why Correct:** `context-management-2025-06-27` (`clear_tool_uses_20250919`) with `keep` / `clear_at_least` specifically evicts stale raw `tool_result` blocks while leaving recent reasoning and architectural plans intact.
  - **Why Other Options Are Incorrect:**
    - **A:** `compact-2026-01-12` summarizes the entire conversation into a compact block rather than selectively clearing only stale tool outputs.
    - **C:** Combining `compact-2026-01-12` and `context-management-2025-06-27` on the same `.create()` call is mutually exclusive and returns `HTTP 400`.
    - **D:** Truncating `ThinkingBlock`s breaks assistant history integrity (`HTTP 400`) and fails to remove the 160K of stale `tool_result` tokens.
  - **When to Pick Which (Exam Hint):** Pick `context-management-2025-06-27` (`clear_tool_uses_20250919`) when stale tool outputs bloat context and you want surgical tool-result eviction; pick `compact-2026-01-12` for whole-session threshold summarization.

- **M03: B.** — *Domain 1 · Deterministic Workflow Over Autonomous Agent for Fixed Steps*
  - **Why Correct:** A 5-step deployment check with zero dynamic branching should be implemented as a deterministic workflow in code with structured outputs (`output_config.format` / `.parse()`), eliminating skipped scans.
  - **Why Other Options Are Incorrect:**
    - **A:** Raising `effort="max"` and adding a checklist in `system` increases latency/cost without guaranteeing deterministic step execution.
    - **C:** Spawning 5 critic subagents adds complexity and cost to patch an inappropriate autonomous-agent pattern.
    - **D:** `memory_20250818` stores cross-session memory, not deterministic step-order enforcement.
  - **When to Pick Which (Exam Hint):** Fixed steps with zero dynamic branching -> deterministic workflow + structured outputs, never an autonomous agent.

- **M04: D.** — *Domain 1 · Deferred Tool Loading with `tool_search`*
  - **Why Correct:** Deferred tool loading with `tool_search` (`tool_search_tool_regex_20251119` or `_bm25_20251119`) keeps the 110 schemas out of the active context window until needed, slashing per-turn input tokens.
  - **Why Other Options Are Incorrect:**
    - **A:** `assistant` prefill is deprecated/rejected on Claude `4.6+`/`5.x` (`HTTP 400`) and does not register callable tool schemas.
    - **B:** Collapsing 110 tools into one 90-parameter mega-tool degrades schema accuracy and still bloats context.
    - **C:** Stripping descriptions and types breaks tool-calling accuracy while leaving 110 parameter schemas in context.
  - **When to Pick Which (Exam Hint):** Use `tool_search` with deferred loading whenever large tool catalogs (`>20–30` tools) bloat per-turn input tokens.

- **M05: C.** — *Domain 1 · Context-Isolation Boundaries Between Supervisor and Worker*
  - **Why Correct:** Keeping the worker subagent's 45-turn raw tool trace isolated inside the worker and returning only a bounded, typed summary artifact prevents supervisor context overflow.
  - **Why Other Options Are Incorrect:**
    - **A:** Merging supervisor and worker into one `messages` list destroys context isolation and overflows the single window.
    - **B:** Stripping `ThinkingBlock`s from assistant history causes `HTTP 400` and still leaves 45 turns of raw tool results.
    - **D:** `max_tokens` caps output tokens, not input context-window capacity.
  - **When to Pick Which (Exam Hint):** Isolate heavy intermediate tool traces inside worker subagents and pass only compact, typed summary artifacts back to the supervisor.

- **M06: A.** — *Domain 1 · Handling `stop_reason="pause_turn"` with Adaptive Thinking*
  - **Why Correct:** When the API returns `stop_reason="pause_turn"`, the harness must append the unmodified assistant turn (preserving server-side state and `ThinkingBlock`s with `signature`) to `messages` and send a continuation `.create()` call.
  - **Why Other Options Are Incorrect:**
    - **B:** `pause_turn` is a normal server-side continuation signal, not a `529` error; restarting from turn 1 loses progress.
    - **C:** Stripping `ThinkingBlock`s from the assistant turn breaks signature verification and returns `HTTP 400`.
    - **D:** Changing `tool_choice` to `any` forces an arbitrary tool call instead of resuming the paused server-side turn.
  - **When to Pick Which (Exam Hint):** On `stop_reason="pause_turn"`, preserve the exact assistant turn (including `ThinkingBlock`s) and continue the loop.

- **M07: C.** — *Domain 2 · Full Jitter & `Retry-After` to Prevent Thundering Herds*
  - **Why Correct:** Adding full jitter to exponential backoff spreads retries across time so 500 workers do not collide simultaneously, while honoring `Retry-After` respects server-side recovery windows.
  - **Why Other Options Are Incorrect:**
    - **A:** Increasing `max_retries` without jitter keeps synchronized retry waves colliding at 2s, 4s, 8s, 16s.
    - **B:** Failing over all `429`s to `claude-opus-5-5` can hit org-level quotas and drastically increases cost.
    - **D:** Switching to synchronous blocking calls with `timeout=5s` reduces concurrency without fixing synchronized retries.
  - **When to Pick Which (Exam Hint):** Always pair exponential backoff with **full jitter** and `Retry-After` header handling to prevent thundering-herd retry storms.

- **M08: D.** — *Domain 2 · Cross-Provider Feature Parity Gaps*
  - **Why Correct:** `Claude Managed Agents` (`managed-agents-2026-04-01`) is GA on first-party API, in Public Preview on Amazon Bedrock (AgentCore), and unavailable on Vertex AI and Microsoft Foundry, and Foundry returns `HTTP 400` on `Files API` calls, so workloads depending on them will fail on Foundry failover.
  - **Why Other Options Are Incorrect:**
    - **A:** Standard `messages.create()` with adaptive thinking and mapped model IDs is supported across Bedrock and Foundry.
    - **B:** `output_config.format` JSON extraction works across providers when using each provider's mapped model ID.
    - **C:** Stateless single-turn classification with `cache_control` is portable across providers.
  - **When to Pick Which (Exam Hint):** Never assume features like `Managed Agents` (GA on 1P, Public Preview on Bedrock AgentCore, unavailable on Vertex/Foundry) or `Files API` (rejected with `HTTP 400` on Foundry) are uniformly available across failover paths.

- **M09: B.** — *Domain 2 · Prompt Versioning, Canary Rollout & Instant Rollback*
  - **Why Correct:** Storing versioned prompt artifacts in git, running a 5% canary comparing schema validity and behavioral SLIs, and keeping instant version-pin rollback prevents silent parser breakage during prompt updates.
  - **Why Other Options Are Incorrect:**
    - **A:** Editing prompts live in a DB table without versioning or canarying risks 100% outage and slow rollback.
    - **C:** Raising `effort="max"` does not prevent breaking changes to JSON keys or prompt instructions.
    - **D:** Relying only on `max_tokens` alerts misses semantic or schema-key regressions.
  - **When to Pick Which (Exam Hint):** Treat prompts like code: git versioning + canary/shadow traffic comparison + instant version-pin rollback.

- **M10: A.** — *Domain 2 · Agentic Search vs. Pre-Indexed Vector RAG*
  - **Why Correct:** For a 200-file monorepo changing every 15 minutes, agentic search (`grep`/`glob`/file-read tools) reads the live repository with zero index staleness and lower operational complexity than maintaining a near-real-time vector pipeline.
  - **Why Other Options Are Incorrect:**
    - **B:** Updating embeddings every 24 hours worsens staleness on 15-minute doc updates.
    - **C:** A cross-encoder reranker cannot fix stale or missing chunks in an outdated vector index.
    - **D:** Weekly cron cache updates leave the model answering from 7-day-old documentation.
  - **When to Pick Which (Exam Hint):** Small, fast-changing codebases/repos -> agentic search (`grep`/`glob`); massive (`>100K`–`1M+`) static corpora -> hybrid RAG + reranking.

- **M11: C, D.** — *Domain 2 · MCP OAuth 2.1 (`RFC 8707`) & Backward-Compatible Schema Evolution*
  - **Why Correct:** Remote `mcp>=2.0.0` (`2026-07-28`) Streamable HTTP endpoints require OAuth 2.1 with `RFC 8707` Resource Indicators binding tokens to the MCP server audience (**C**), and evolving `get_employee` safely requires additive/versioned schemas with backward-compatible defaults (**D**).
  - **Why Other Options Are Incorrect:**
    - **A:** Disabling `Origin` checks and accepting unbound bearer tokens enables CSRF and confused-deputy token replay.
    - **B:** Renaming required parameters in place breaks existing agent clients immediately.
  - **When to Pick Which (Exam Hint):** Secure remote MCP with OAuth 2.1 + `RFC 8707`/`9207` + `Origin` checks, and evolve tool schemas additively with backward-compatible defaults.

- **M12: B.** — *Domain 2 · Empty Search Results as `isError: false`*
  - **Why Correct:** An empty search result is a valid outcome, not a tool crash; returning `isError: false` with `{"matches": [], "count": 0}` lets the model broaden its query instead of aborting or retrying a working tool.
  - **Why Other Options Are Incorrect:**
    - **A:** Returning `isError: true` falsely signals a tool failure and can cause unnecessary retries or aborts.
    - **C:** `HTTP 404` at the transport layer treats a valid empty search as a server/endpoint error.
    - **D:** MCP uses camelCase `isError`, not snake_case `is_error`, and empty results are not errors.
  - **When to Pick Which (Exam Hint):** Reserve `isError: true` for actual execution failures; return `isError: false` with structured empty results (`count: 0`) for valid 0-hit searches.

- **M13: A.** — *Domain 2 · Grounding Contract: Uncertainty Declaration & Span Verification*
  - **Why Correct:** Requiring explicit uncertainty declaration when retrieved `document` blocks lack supporting evidence, and programmatically verifying returned citation spans against source documents, prevents fabricated policy exceptions.
  - **Why Other Options Are Incorrect:**
    - **B:** `citations={"enabled": True}` and `output_config.format` are mutually exclusive on the same `.create()` request (`HTTP 400`).
    - **C:** Raising `temperature` to `0.8` increases hallucination risk on sparse evidence.
    - **D:** Stripping `document` source metadata weakens citation traceability without preventing fabrication.
  - **When to Pick Which (Exam Hint):** Combine explicit uncertainty instructions with programmatic citation-span verification to eliminate unsupported claims.

- **M14: D.** — *Domain 3 · Diagnosing Cache Misses via OTel Token Attributes*
  - **Why Correct:** `cache_read_input_tokens = 0` paired with `cache_creation_input_tokens` spiking on every turn means the `Tools -> System -> Messages` prefix is changing on every turn (such as a dynamic timestamp or reordered tools), invalidating the cache.
  - **Why Other Options Are Incorrect:**
    - **A:** Native OTel instrumentation does not double-count `cache_creation_input_tokens` unless a second contrib package is stacked.
    - **B:** `NO_CONTENT` mode omits message bodies in telemetry, not `cache_control` headers in API requests.
    - **C:** `claude-sonnet-5-5` supports prompt caching alongside adaptive thinking.
  - **When to Pick Which (Exam Hint):** `cache_read_input_tokens = 0` + repeated `cache_creation_input_tokens` = dynamic mutation in the `Tools -> System` prefix.

- **M15: C.** — *Domain 3 · Distributed Parent-Child Spans for Turn & Tool Latency*
  - **Why Correct:** Recording parent-child distributed trace spans for each agent turn and each MCP tool call—with `gen_ai.request.id`, tool duration, and `stop_reason`—isolates whether latency is in Claude generation/thinking or downstream MCP DB calls.
  - **Why Other Options Are Incorrect:**
    - **A:** Aggregate gateway duration cannot separate model latency from downstream MCP database latency.
    - **B:** `TTFT` on the outer HTTP handler does not reveal multi-turn MCP tool execution time.
    - **D:** Capturing raw SQL/prompts violates `ZDR` without providing structured per-tool duration spans.
  - **When to Pick Which (Exam Hint):** Use parent-child OTel spans per turn and per MCP tool call with `gen_ai.request.id` to isolate model vs. tool latency.

- **M16: A.** — *Domain 3 · Behavioral SLIs for Unpinned Model Drift*
  - **Why Correct:** Tracking only HTTP availability and latency misses silent behavioral regressions after unpinned model updates; teams must monitor behavioral SLIs such as `schema_validation_failure_rate`, `max_tokens_rate`, and output-token distributions.
  - **Why Other Options Are Incorrect:**
    - **B:** Tuning the `529` burn-rate multiplier does not detect `HTTP 200` schema or verbosity drift.
    - **C:** Switching from `NO_CONTENT` mode violates `ZDR` and does not automate behavioral SLI alerting.
    - **D:** Tail-based sampling captures traces, not aggregated behavioral SLI alerts.
  - **When to Pick Which (Exam Hint):** Pair HTTP availability SLIs with behavioral SLIs (`refusal_rate`, `max_tokens_rate`, `schema_validation_failure_rate`) to catch silent model drift.

- **M17: A.** — *Domain 3 · Failure-Cohort Aggregation at Scale*
  - **Why Correct:** Aggregating high-volume failure traces by `model_id`, `tool_name`, `stop_reason`, `error_code`, and `prompt_version` cohorts quantifies systemic failure drivers that manual single-trace inspection misses.
  - **Why Other Options Are Incorrect:**
    - **B:** Reducing error sampling to `0.5%` discards diagnostic data without aggregating patterns.
    - **C:** Stripping `prompt_version` and `tool_name` removes the exact dimensions needed to group failure cohorts.
    - **D:** Inspecting one slow trace per day misses systemic multi-cohort bugs.
  - **When to Pick Which (Exam Hint):** At high trace volume, aggregate failure cohorts by `model_id`, `tool_name`, `stop_reason`, `error_code`, and `prompt_version`.

- **M18: D.** — *Domain 4 · Breaking Duplicate No-Progress Tool Loops in the Harness*
  - **Why Correct:** When a tool returns `isError: false` with `0` hits and the model repeats identical arguments, the harness must detect duplicate/no-progress tool calls, inject state guidance or break the loop deterministically, and add a loop-detection regression eval.
  - **Why Other Options Are Incorrect:**
    - **A:** Raising `max_turns` to `50` wastes 38 more turns repeating the identical failing call.
    - **B:** Returning `isError: true` for `0` hits misrepresents a valid empty search as a tool crash.
    - **C:** `effort="max"` increases reasoning cost without deterministically breaking identical-call loops.
  - **When to Pick Which (Exam Hint):** Enforce deterministic duplicate/no-progress tool-call detection in the harness loop rather than raising `max_turns`.

- **M19: C.** — *Domain 4 · Isolating Tool/Data Layer Faults from Model Faults*
  - **Why Correct:** Because the trace proves the MCP `get_balance` tool itself returned `balance_cents: 0` due to a wrong-tenant SQL join, the fault is in the MCP tool/data layer, not the model or prompt.
  - **Why Other Options Are Incorrect:**
    - **A:** Citations/grounding rules cannot fix a model accurately reporting `0` when the tool returned `0`.
    - **B:** Context compaction did not corrupt the query; the MCP server's SQL join used the wrong tenant ID.
    - **D:** OTel attribute drops affect observability, not the SQL query executed by `get_balance`.
  - **When to Pick Which (Exam Hint):** Follow the trace: if the MCP tool returned wrong data (`isError: false` with bad values), the bug is in the tool/data layer.

- **M20: D.** — *Domain 4 · Post-Incident Learning Loop (Eval + Alert + Postmortem)*
  - **Why Correct:** A complete incident learning loop converts the anonymized failing trace into a permanent CI regression test, adds an SLI alert for malformed tool payloads, and documents root cause and guardrails in a blameless postmortem.
  - **Why Other Options Are Incorrect:**
    - **A:** Deleting incident traces throws away the exact reproduction artifact needed for regression testing.
    - **B:** Retrying `HTTP 400` masked/malformed payloads wastes capacity without fixing invalid schemas.
    - **C:** Disabling schema validation in staging hides the bug until it hits production again.
  - **When to Pick Which (Exam Hint):** Every production incident must yield: (1) anonymized CI regression eval, (2) SLI/monitoring coverage, and (3) blameless postmortem.

- **M21: A.** — *Domain 4 · Synthetic Cross-Provider Canaries & Per-Provider `4xx` Alerts*
  - **Why Correct:** Scheduled synthetic canary tests against every failover provider using the parity-checked payload matrix—paired with per-provider `4xx` alerts—catch schema/feature mismatches before real failover traffic hits them.
  - **Why Other Options Are Incorrect:**
    - **B:** `HTTP 400` is a non-retryable client/schema error; higher `max_retries` only delays failure.
    - **C:** Disabling `gen_ai.request.id` logging removes vital debugging correlation during failover incidents.
    - **D:** Removing schema validation in CI lets broken failover payloads ship into production.
  - **When to Pick Which (Exam Hint):** Test failover providers continuously with synthetic canaries and alert on per-provider `4xx` spikes.

- **M22: D.** — *Domain 5 · Matching Evaluation Method to Task Type*
  - **Why Correct:** Structured field extraction (dates, totals, tax IDs) has deterministic ground truth and should be graded with exact match, numeric tolerance, and JSON schema assertions—reserving LLM-as-judge for open-ended generation.
  - **Why Other Options Are Incorrect:**
    - **A:** Averaging an LLM `helpfulness` judge across 5 runs adds cost and noise for a deterministic extraction task.
    - **B:** `ROUGE-L` measures n-gram overlap against raw OCR text, not structured field accuracy.
    - **C:** Raising the threshold on a mismatched subjective rubric does not fix metric validity.
  - **When to Pick Which (Exam Hint):** Deterministic extraction -> programmatic assertions (exact match, schema, tolerance); open-ended generation -> calibrated LLM-as-judge.

- **M23: C.** — *Domain 5 · Judge Drift Across Model Versions*
  - **Why Correct:** Upgrading a judge model without re-calibration causes judge drift (`78% -> 94%` on unchanged code); teams must pin the judge `model_id` and re-calibrate against human-labeled anchor sets before switching judge snapshots.
  - **Why Other Options Are Incorrect:**
    - **A:** Golden-set saturation is gradual over months of tuning, not an overnight jump on unchanged code after a judge swap.
    - **B:** `pass^k` variance applies to the evaluated agent, not a sudden upward shift from swapping the judge model.
    - **D:** `ragas>=0.4.0` `.value` returns floats, not integers.
  - **When to Pick Which (Exam Hint):** Pin your LLM-as-judge `model_id` and re-calibrate against human labels whenever changing judge models.

- **M24: B.** — *Domain 5 · Train/Eval Contamination*
  - **Why Correct:** Embedding CI evaluation prompts inside production few-shot examples leaks test answers into the prompt (train/eval contamination), inflating offline scores while live accuracy drops.
  - **Why Other Options Are Incorrect:**
    - **A:** Position bias affects pairwise A/B judge comparisons, not few-shot prompt leakage.
    - **C:** Trace sampling affects observability storage, not offline vs. live accuracy divergence.
    - **D:** `effort` differences do not explain `99%` offline accuracy caused by memorizing 30 CI prompts in few-shot examples.
  - **When to Pick Which (Exam Hint):** Keep held-out CI eval sets strictly isolated from few-shot prompt repositories and run contamination checks.

- **M25: D.** — *Domain 5 · Stratified Online A/B Testing for Live Escalations*
  - **Why Correct:** When two prompts tie on offline evals, a stratified randomized online A/B test on live traffic measuring task completion and escalation rate determines which performs better in production.
  - **Why Other Options Are Incorrect:**
    - **A:** Token count alone ignores live escalation rate and user task completion.
    - **B:** Re-running the same offline benchmark at `effort="max"` cannot measure real customer escalations.
    - **C:** Asking an uncalibrated judge to score raw prompt strings does not measure live production outcomes.
  - **When to Pick Which (Exam Hint):** Use stratified online A/B testing with live task-completion/escalation metrics when offline benchmarks tie or miss live user behavior.

- **M26: B.** — *Domain 6 · Model Routing & Escalation Cascades*
  - **Why Correct:** Routing the 70% simple FAQ lookups to `claude-haiku-5-5` or `claude-sonnet-5-5` and escalating only the 30% complex multi-doc disputes (or low-confidence cases) to `claude-opus-5-5` cuts fleet spend while preserving dispute accuracy.
  - **Why Other Options Are Incorrect:**
    - **A:** Keeping 100% of traffic on `claude-opus-5-5` still pays Opus rates for simple FAQ lookups.
    - **C:** Routing complex multi-doc disputes to `claude-haiku-5-5` with `effort="low"` degrades accuracy on hard cases.
    - **D:** Increasing `max_tokens` does not lower per-token Opus input/output rates on simple queries.
  - **When to Pick Which (Exam Hint):** Use model routing and confidence-based cascades (`Haiku`/`Sonnet` -> `Opus` escalation) to optimize fleet cost without sacrificing hard-case accuracy.

- **M27: C.** — *Domain 6 · Cutting `TTFT` with Streaming & Static Prefix Caching*
  - **Why Correct:** Switching to `messages.stream()` delivers the first token immediately instead of waiting for full generation, and placing the static 12K context first with `cache_control` cuts prefill latency via cache hits.
  - **Why Other Options Are Incorrect:**
    - **A:** Raising `effort="max"` increases thinking time before the first visible output token (`TTFT`).
    - **B:** `budget_tokens=512` is deprecated and rejected (`HTTP 400`) on `claude-sonnet-5-5`.
    - **D:** The Message Batches API is asynchronous (up to 24h) and unsuitable for interactive `TTFT`.
  - **When to Pick Which (Exam Hint):** To slash `TTFT` on interactive endpoints: enable `messages.stream()` + put static context first with `cache_control`.

- **M28: B.** — *Domain 6 · Cache Write Surcharge vs. Read Break-Even*
  - **Why Correct:** `5m` TTL prompt-cache writes carry a `1.25x` input token surcharge (`2x` for `1h` TTL); when prompts are unique and never reused (`0` cache hits), caching costs 25% more than uncached input.
  - **Why Other Options Are Incorrect:**
    - **A:** `cache_control` does not trigger Haiku 5.5's `>100K` `5x` tier cliff on 4,000-token prompts.
    - **C:** Prompt caching stacks with the `50%` Message Batches API discount rather than disabling it.
    - **D:** Prompt caching does not duplicate `tool_use` token accounting.
  - **When to Pick Which (Exam Hint):** Only enable `cache_control` when static prefixes (`>= 512`–`4,096` tokens depending on model) are reused `>= 2` times within TTL.

- **M29: A.** — *Domain 7 · Closing the Exfiltration Triad Deterministically*
  - **Why Correct:** Strict URL/recipient allowlisting, least-privilege billing scoping, and mandatory HITL approval before external egress deterministically break the untrusted-input + private-data + egress triad.
  - **Why Other Options Are Incorrect:**
    - **B:** System-prompt instructions against prompt injection are probabilistic and routinely bypassed.
    - **C:** `temperature=0.0` and `effort="max"` cannot stop indirect prompt injection in untrusted attachments.
    - **D:** `ZDR` (`NO_CONTENT`) governs OTel telemetry, not live webhook execution.
  - **When to Pick Which (Exam Hint):** Break the exfiltration triad deterministically with egress allowlists, least-privilege data scoping, and HITL approval gates.

- **M30: B, D.** — *Domain 7 · MCP Tool-Definition Pinning & Workload Identity Federation*
  - **Why Correct:** Pinning verified MCP tool-definition hashes/versions prevents rug-pull tool poisoning (**B**), and replacing static API keys with workload identity federation (short-lived OIDC/IAM tokens) plus audit logging eliminates static-key leaks (**D**).
  - **Why Other Options Are Incorrect:**
    - **A:** Committing a shared `ANTHROPIC_API_KEY` (even encrypted) in git creates static-secret sprawl and poor attribution.
    - **C:** Allowing unvetted runtime tool-description mutations opens the door to supply-chain prompt injection.
  - **When to Pick Which (Exam Hint):** Defend agent platforms with MCP schema/hash pinning + workload identity federation (OIDC/IAM) + immutable audit logs.

- **M31: C.** — *Domain 7 · Deterministic Hook-Based PII Redaction*
  - **Why Correct:** Enforcing PII redaction in deterministic pre-request and pre-tool-execution hooks/redactors inside the agent harness guarantees SSNs and card numbers are scrubbed before reaching external tools or model prompts.
  - **Why Other Options Are Incorrect:**
    - **A:** Prompt-based masking instructions are probabilistic and can leak PII under edge cases or injection.
    - **B:** CI judge checks run offline after PII has already been sent to external tools or traces.
    - **D:** Hashing `metadata.user_id` leaves `messages` and tool arguments unredacted.
  - **When to Pick Which (Exam Hint):** Always enforce PII redaction and irreversible-action policies in deterministic harness hooks, never in prompt wording alone.

- **M32: A.** — *Domain 8 · Disjoint File Ownership in Parallel Agent Decomposition*
  - **Why Correct:** Even with `--worktree` isolation, assigning 5 agents to tasks that all edit `shared/types.py` causes merge conflicts; partitioning tasks by disjoint module/file boundaries or serializing shared-interface edits first eliminates conflicts.
  - **Why Other Options Are Incorrect:**
    - **B:** Removing `--worktree` and sharing one directory causes immediate `.git` and working-tree corruption.
    - **C:** Disabling `unittest` and force-merging broken branches compounds integration failures.
    - **D:** Raising `max_turns` per agent does not prevent 5 separate worktrees from modifying the same shared file.
  - **When to Pick Which (Exam Hint):** `--worktree` isolates working trees, but **disjoint file ownership** (or prerequisite interface serialization) is still required to avoid merge conflicts.

- **M33: D.** — *Domain 8 · Unattended Agent Checkpointing & Human Escalation*
  - **Why Correct:** When an unattended scheduled agent hits a breaking change it cannot fix within bounded attempts, it should checkpoint its branch and diagnostics, open a draft PR with failure logs, and escalate to a human engineer.
  - **Why Other Options Are Incorrect:**
    - **A:** Switching to `bypassPermissions` and deleting failing tests destroys safety and verification guarantees.
    - **B:** Force-pushing a failing upgrade to `main` breaks production/CI for the entire engineering org.
    - **C:** Looping with `max_turns=500` burns API budget without resolving a breaking major-version API change.
  - **When to Pick Which (Exam Hint):** Bounded unattended agents must checkpoint state, attach diagnostics, and escalate cleanly to humans when repair attempts exhaust.

- **M34: B.** — *Domain 8 · Mandatory Human Oversight on High-Risk Diffs*
  - **Why Correct:** Even after AI code review is calibrated, high-risk diffs—authentication/IAM changes, database migrations, payment logic, and security policy updates—require mandatory human-reviewer sign-off.
  - **Why Other Options Are Incorrect:**
    - **A:** Formatting-only Markdown PRs are low-risk and do not require mandatory security sign-off.
    - **C:** Single-line test-fixture typo fixes passing `unittest` are low-risk changes.
    - **D:** AI review latency (`< 5s`) is not a measure of change risk.
  - **When to Pick Which (Exam Hint):** Calibrated AI code review assists velocity, but **high-risk diffs** (auth, DB migrations, payments, security) always keep mandatory human sign-off.

- **M35: B.** — *Domain 8 · Governance & Security Review Bar for Shared `SKILL.md` Skills*
  - **Why Correct:** Requiring security and quality review gates, pinned versions, and an org-approved skill registry prevents malicious or unvetted `SKILL.md` files from exfiltrating developer credentials.
  - **Why Other Options Are Incorrect:**
    - **A:** Relying on individual developers to inspect every `SKILL.md` file manually does not scale across 12 teams.
    - **C:** Disabling `git` access breaks core engineering workflows.
    - **D:** Setting `effort="low"` does not stop Claude from executing instructions inside a loaded `SKILL.md` skill.
  - **When to Pick Which (Exam Hint):** Govern shared `SKILL.md` skills with a security/quality review bar, version pinning, and an org-approved skill registry.
