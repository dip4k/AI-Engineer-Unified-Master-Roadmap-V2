# CCAR-P Practice Question Bank (30 Weighted Scenario Items)

These 30 original scenario-driven items mirror the active **December 7, 2026 (`v1.1`)** blueprint weights (`D1` 5, `D2` 4, `D3` 6, `D4` 5, `D5` 5, `D6` 2, `D7` 3). Complete all 30 items before checking the Answer Key in Section 8.

---

## Domain 1: Solution Design and Architecture (`Q1`–`Q5`)

**Q1.** A European insurer is building a claims-review assistant. Legal requires all customer inputs to remain inside the firm's existing AWS `eu-central-1` boundary. The platform team wants Anthropic to host the agent loop via Claude Managed Agents, and product wants day-one access to new Anthropic features. Which architecture satisfies the binding constraint?
- **A.** Deploy on Amazon Bedrock in `eu-central-1` with a self-hosted Agent SDK loop, accepting marketplace feature lag.
- **B.** Deploy on the Anthropic API with Zero-Data Retention (`ZDR`) and Claude Managed Agents so customer inputs are never stored on disk.
- **C.** Deploy on Amazon Bedrock in `eu-central-1` with Claude Managed Agents enabled through an AWS PrivateLink VPC endpoint.
- **D.** Deploy on the Anthropic API for day-one feature access and asynchronously replicate audit logs to an S3 bucket in `eu-central-1`.

**Q2.** A team migrates an Anthropic API agent that uses `Agent Skills`, `Programmatic Tool Calling`, and the `Files API` onto **Microsoft Foundry** to meet an Azure residency mandate. Every request fails immediately with HTTP `400`. What is the correct architectural response?
- **A.** Increase exponential-backoff retries and circuit-breaker thresholds on the Foundry client wrapper to absorb the `400` responses.
- **B.** Enable Zero-Data Retention (`ZDR`) on the Microsoft Foundry resource so excluded beta headers are bypassed at the gateway.
- **C.** Switch the deployment model string to `claude-sonnet-4-5-20250929`, which supports the `Files API` on Microsoft Foundry.
- **D.** Refactor to standard tool definitions and Azure Blob retrieval on a self-hosted Agent SDK loop.

**Q3.** An enterprise document pipeline processes 10,000 standardized tax forms daily through four predictable stages: OCR intake, field extraction, tax-rule validation, and CRM update. Which architectural pattern best fits stated governance and cost constraints?
- **A.** An open-ended autonomous agent loop where Claude decides which pipeline stages to run and in what order on each form.
- **B.** A multi-agent swarm with dynamic peer-to-peer handoffs between four autonomous agents sharing an open scratchpad.
- **C.** A deterministic workflow where Python owns stage control flow and Claude executes bounded extraction/validation nodes.
- **D.** A single-turn zero-shot prompt that extracts and validates all fields without intermediate schema checks or stage boundaries.

**Q4.** A multi-step research orchestrator delegates to three subagents: `PolicySubagent`, `PricingSubagent`, and `InventorySubagent`. During an `InventorySubagent` timeout, the orchestrator catches the exception, returns `""`, and generates a final customer quote omitting out-of-stock warnings. Which two architectural fixes address this failure? *(Select TWO)*
- **A.** Enforce typed synthesis contracts with explicit failure/degraded status propagation across subagent boundaries.
- **B.** Pass the orchestrator's entire raw conversation history and system prompt into every subagent call.
- **C.** Propagate distributed OpenTelemetry (`OTel`) trace spans across orchestrator and subagent boundaries to surface timeout hops.
- **D.** Upgrade the orchestrator model from `Sonnet 5.5` to `Opus 5.5` and raise `effort` to `"high"`.

**Q5.** A retail bank evaluates two proposals under a `$0.05`/request cost ceiling and `2.5 s` `p95` SLA: Proposal X uses Opus for all queries (`$0.14`/request, `4.2 s` `p95`); Proposal Y routes 85% of queries to Haiku + cached RAG and escalates 15% complex disputes to Sonnet (`$0.03`/request, `1.6 s` `p95`). Which decision aligns with value-based architectural design?
- **A.** Choose Proposal X because Opus maximizes raw reasoning capability across every customer query regardless of SLA.
- **B.** Choose Proposal Y because it meets both cost and latency SLAs while escalating complex disputes to Sonnet.
- **C.** Choose Proposal X and route all traffic through the asynchronous Batch API to reduce per-request cost below `$0.05`.
- **D.** Choose Proposal Y and remove the Sonnet escalation path so all 100% of queries run on Haiku for maximum margin.

---

## Domain 2: Claude Models, Prompting, and Context Engineering (`Q6`–`Q9`)

**Q6.** After upgrading an application from Claude `4.5` to Claude `4.7`/`5.x`, production calls fail with HTTP `400`. The request payload includes `thinking={"type": "enabled", "budget_tokens": 2048}` and an assistant prefill message `{ "role": "assistant", "content": "{" }`. Which fix resolves both `400` errors?
- **A.** Raise `budget_tokens` to `4096` to meet the newer model's minimum thinking floor and keep the `{` assistant prefill.
- **B.** Remove `thinking` completely, set `temperature=0.0`, and instruct the model in the system prompt to emit valid JSON.
- **C.** Move the `{` assistant prefill into the end of the `user` message and switch `thinking` to `{"type": "enabled", "budget_tokens": 1024}`.
- **D.** Switch to `thinking={"type": "adaptive"}` with `output_config={"effort": "medium"}` and use `output_config={"format": ...}`.

**Q7.** A legal-assistant prompt has a `3,200`-token static policy block, a `150`-token dynamic user profile, and `1,800` tokens of tool schemas. Currently, the user profile sits at the very top of the system prompt, and `cache_control: ephemeral` is placed after the static policy block. Cache hit rate is `0%`. Why?
- **A.** Prompt caching is disabled whenever the combined `Tools` and `System` prefix exceeds `4,000` tokens.
- **B.** Tool schemas cannot be included in a cached prefix and must always be sent after the user message.
- **C.** Dynamic user tokens appear *before* static content from token 0, invalidating the prefix on every request.
- **D.** `cache_control: ephemeral` only activates when `output_config={"effort": "low"}` is set alongside `Citations`.

**Q8.** A support classifier running on `claude-haiku-4-5` has a `1,400`-token static system prompt and experiences `0%` cache hits despite placing static content first. What is the most likely cause?
- **A.** `claude-haiku-4-5` has a `4,096`-token minimum cache floor, so `1,400` tokens silently miss the cache.
- **B.** `claude-haiku-4-5` does not support prompt caching on `system` prompts and only caches `messages` blocks.
- **C.** System prompts must be placed after the first `user` turn in the `messages` array to trigger caching.
- **D.** `cache_control` only triggers when `Citations` and `thinking` are both enabled in the same request.

**Q9.** A 60-turn autonomous debugging agent accumulates `170k` tokens of raw test logs and loses track of the original bug reproduction steps. Which context-lifecycle combination best sustains accuracy?
- **A.** Enforce a hard turn cap of 10 turns and restart the debugging loop from scratch if the bug is unresolved.
- **B.** Pair context editing (`clear_tool_uses_20250919`), `compact-2026-09-04`, and a memory tool.
- **C.** Repeat the entire system prompt and original bug report inside every `user` turn so attention stays focused.
- **D.** Switch to zero-shot prompting with `effort="low"` and disable all tool-output history in the SDK.

---

## Domain 3: Integration (`Q10`–`Q15`)

**Q10.** An expense agent calls a `reimburse_employee` tool. During a `429` rate-limit spike, the client wrapper retries timed-out requests with exponential backoff, causing duplicate reimbursements. What is the right fix?
- **A.** Increase the client HTTP timeout from 10 s to 60 s and cap automatic retries at one attempt per request.
- **B.** Add a system prompt instruction telling Claude to query the ledger and verify no payment exists before retrying.
- **C.** Attach a deterministic `idempotency_key` to each `reimburse_employee` call so the backend deduplicates replays.
- **D.** Route all interactive expense reimbursements through the asynchronous Batch API with a 24-hour SLA.

**Q11.** An HR assistant uses a single `MCP` server backed by a static admin service account token. A junior analyst asks the assistant for executive salary bands and receives them. What is the root cause and fix?
- **A.** The `temperature` parameter is too high, causing the model to ignore role boundaries; lower `temperature` to `0.0`.
- **B.** The `MCP` server uses `streamable_http_client` instead of local `stdio` transport, bypassing local OS user permissions.
- **C.** The system prompt lacks explicit few-shot refusal examples showing how to decline salary-band requests.
- **D.** Missing OAuth 2.1 token propagation (`RFC 8707`) and server-side row authorization.

**Q12.** A knowledge assistant queries `3.5 million` engineering docs that update nightly, with a strict `1.8 s` `p95` latency SLA. Which retrieval architecture should you select?
- **A.** Pre-built hybrid `RAG` with Contextual Retrieval, reranking, and an abstention fallback.
- **B.** Full-corpus context loading into the `200k`–`1M` window with prompt caching refreshed every night.
- **C.** Multi-turn agentic search using `grep` and file-read tools across the mounted document repository.
- **D.** Nightly supervised fine-tuning of `Haiku 5.5` on the `3.5 million` updated engineering documents.

**Q13.** An agent has `70` `MCP` tools totaling `42,000` tokens of JSON schemas loaded on every turn, causing high cost and tool-selection errors. Which two patterns solve this? *(Select TWO)*
- **A.** Collapse all 70 endpoints into a single untyped `execute_shell` tool with a natural-language command string.
- **B.** Apply Progressive Discovery—load lightweight tool/Skill metadata first and fetch full schemas only for the active domain.
- **C.** Increase `max_tokens` on the response and disable `OTel` tracing to reclaim context budget.
- **D.** Enforce least-privilege tool trimming so each subagent receives only the tools required for its role.

**Q14.** Three internal apps (Claude Code, a Python FastAPI service, and an internal CLI) need standardized, stateful access to the same Jira and PagerDuty integrations with per-user OAuth. Which connection mechanism fits best?
- **A.** Maintain separate direct REST client wrappers inside each of the three codebases with local token caches.
- **B.** Expose a shared MCP server (`MCPServer` over Streamable HTTP) with OAuth 2.1.
- **C.** Store shared Jira and PagerDuty service tokens in a central `CLAUDE.md` file imported by all three clients.
- **D.** Route every individual Jira read and PagerDuty lookup through an Agent-to-Agent (`A2A`) negotiation hop.

**Q15.** A scaled orchestrator-subagent system intermittently times out at `p99`, but engineering cannot tell which subagent or tool caused the delay. What instrumentation gap exists?
- **A.** Missing `temperature=0.0` determinism across subagent calls, making latency profiles non-reproducible.
- **B.** Using Python `unittest` instead of `pytest` for local integration tests, masking async event-loop stalls.
- **C.** Missing distributed `OTel` trace propagation across orchestrator, subagent, and tool spans.
- **D.** Failing to stack a second third-party OTel wrapper on top of `anthropic>=2.0`'s built-in SDK tracing.

---

## Domain 4: Evaluation, Testing, and Optimization (`Q16`–`Q20`)

**Q16.** A RAG support bot passes 99% of JSON-schema and tone checks in CI, yet ships to production and fabricates non-existent warranty periods. Which evaluation dimension was missing?
- **A.** `p95` Time-to-First-Token (`TTFT`) latency percentiles under simulated production concurrency.
- **B.** Output token throughput per second across `Haiku 5.5` and `Sonnet 5.5` worker pools.
- **C.** Prompt cache hit rate across multi-turn customer support conversations in staging.
- **D.** Groundedness / faithfulness against retrieved source chunks.

**Q17.** A pairwise LLM-as-judge prefers Candidate B in 80% of evaluations, whereas human SMEs prefer Candidate A in 68% of cases. Inspection shows Candidate B is always placed second and is twice as long as Candidate A. Which two mitigations directly address the biases present? *(Select TWO)*
- **A.** Randomize or swap `A/B` candidate presentation order across paired trials to neutralize position bias.
- **B.** Switch the judge model from `Sonnet 5.5` to `Haiku 5.5` with `temperature=1.0` to increase scoring diversity.
- **C.** Increase `max_tokens` on Candidate A so both responses hit the same token ceiling.
- **D.** Use length-normalized rubric criteria and calibrate against human SMEs to neutralize verbosity bias.

**Q18.** You have budget for `300` total model calls to compare Prompt A vs. Prompt B on a stochastic agentic task. Which experimental design yields the most interpretable comparison?
- **A.** Run 300 distinct representative cases with 1 trial each on Prompt A to establish a low-variance baseline.
- **B.** Run `50` paired cases with `3` trials per case on both Prompt A and Prompt B (`50 * 3 * 2 = 300`).
- **C.** Run 150 cases on Prompt A during week 1 and 150 newly collected production cases on Prompt B during week 2.
- **D.** Run 1 high-complexity edge-case task 300 times (150 per prompt) to measure exact run-to-run variance.

**Q19.** Traces for a failing RAG query show the retriever returned `top_k=3` irrelevant appendix chunks and missed the pricing table entirely; Claude then guessed a price. What is the root cause and primary fix?
- **A.** Model capability mismatch; upgrade the generation step from `Sonnet 5.5` to `Opus 5.5` with `effort="high"`.
- **B.** Prompt injection in the appendix chunks; wrap retrieved text in XML delimiters without changing retrieval.
- **C.** Retrieval failure; improve chunking with Contextual Retrieval, hybrid search, and add an abstention rule.
- **D.** Rate-limit exhaustion on the retriever; attach deterministic `idempotency_key` values to search calls.

**Q20.** With `claude-sonnet-4-5-20250929` retiring on `2026-11-30`, your regression suite on `claude-sonnet-5-5` passes `95%` of cases and fails `5%` because `4.6` adds helpful markdown headers around JSON. What should you do?
- **A.** Migrate to `claude-sonnet-5-5` with `output_config={"format": ...}` and re-baseline evals.
- **B.** Request a permanent exception to stay on `claude-sonnet-4-5-20250929` past the `2026-11-30` retirement date.
- **C.** Exclude the `5%` formatting-sensitive cases from the CI release gate so the migration passes before `2026-11-30`.
- **D.** Add an assistant prefill `{` on `claude-sonnet-5-5` to force raw JSON output without markdown headers.

---

## Domain 5: Governance, Safety, and Risk Management (`Q21`–`Q25`)

**Q21.** An account-change agent runs 6 steps: read request, lookup account, draft plan, update contact details (reversible), change billing plan (immediate pro-rated charge), and send confirmation email. Gating every step caused 4-hour queues. Which revision preserves safety without stalling acceptable-risk paths?
- **A.** Remove all pre-execution gates and rely on post-execution audit logs and billing reversal workflows.
- **B.** Gate only the draft-plan step for human review, then let all downstream execution steps run autonomously.
- **C.** Replace human gates with a model self-reported confidence threshold requiring `confidence >= 0.90`.
- **D.** Keep a pre-execution HITL gate only on the billing change; log reversible steps and pin the email target in code.

**Q22.** An agent summarizes external vendor emails retrieved via `MCP` and has access to an `export_crm_csv` tool. What is the highest-priority security control against indirect prompt injection?
- **A.** Remove `export_crm_csv` from the summarization agent (least privilege), delimit untrusted emails, and validate egress in code.
- **B.** Add a system-prompt instruction telling Claude to ignore any imperative commands found inside vendor email bodies.
- **C.** Raise `output_config={"effort": "high"}` so the model reasons more carefully about malicious email instructions.
- **D.** Place a prompt cache breakpoint after the untrusted email body so repeated vendor threads are isolated.

**Q23.** A healthcare SaaS vendor must prove: (1) patient data is processed in the EU, (2) logs contain no `PII`, and (3) Tenant A cannot retrieve Tenant B's vectors. Which two architectural controls are required to evidence all three? *(Select TWO)*
- **A.** Deploy on the first-party Anthropic API with Zero-Data Retention (`ZDR`) and a single shared vector index.
- **B.** Deploy in a cloud marketplace EU region (`Bedrock`/`Vertex`/`Foundry`) and enforce pre-logging `PII` redaction.
- **C.** Enforce per-tenant vector namespaces with OAuth-derived `tenant_id` filtering at the retrieval layer.
- **D.** Fine-tune a shared model nightly on all tenants' de-identified records with `bypassPermissions` enabled.

**Q24.** When ranking deployment risks for a public-facing agent with an unauthenticated `search_web` tool and an unguarded `create_ticket` write tool, which risk ranks highest in exposure?
- **A.** Indirect prompt injection + quota exhaustion from unauthenticated loops and ticket spam.
- **B.** Minor markdown formatting inconsistency when rendering multi-bullet ticket summaries in the web UI.
- **C.** Slight `p95` cold-start variance on Monday mornings when the container pool scales from zero.
- **D.** Using `effort="medium"` instead of `effort="low"` on internal admin-only classification endpoints.

**Q25.** An automated loan-prequalification eval shows a `14%` lower approval score for applicants from one zip-code region, even when prompts are identical. Inspection reveals historical training/retrieval examples under-represented that region and the judge rubric penalized regional phrasing. Which bias sources are present?
- **A.** Position bias in pairwise comparison and cache-floor mismatch on short regional prompts.
- **B.** Data bias in the under-represented corpus and evaluation-design bias in the judge rubric.
- **C.** Verbosity bias only, because regional applicants wrote slightly shorter free-text explanations.
- **D.** Self-preference bias from using `Sonnet 5.5` to grade outputs generated by `Haiku 5.5`.

---

## Domain 6: Stakeholder Communication and Lifecycle Management (`Q26`–`Q27`)

**Q26.** Sales discovery notes promise a client: "Our multi-hop Opus agent will deliver 100% factual accuracy with zero hallucinations at `< 400 ms` `p99` latency." How should the architect respond?
- **A.** Sign off on the SLA as written and add an automatic 3-retry verification loop to catch hallucinations.
- **B.** Replace `Opus 5.5` with `Haiku 5.5` to hit `< 400 ms` `p99` while keeping the `"100% factual accuracy"` SLA.
- **C.** Flag both guarantees as unsupportable; propose measurable groundedness targets (`>= 98%` + HITL) and realistic latency SLAs.
- **D.** Set `temperature=0.0` and `output_config={"effort": "low"}` in the `ADR` to justify both commitments.

**Q27.** An engineering team is handing off a Claude system to SRE. The package includes Dockerfiles and API keys, but lacks pinned model retirement dates, `429` fallback runbooks, and golden-eval release gates. What is the risk?
- **A.** Incomplete operational handoff—SRE cannot safely manage model retirements, `429` spikes, or prompt updates.
- **B.** Negligible risk; Dockerfiles and API keys give SRE everything needed to restart failing containers.
- **C.** Moderate risk only if the team forgets to enable `OTel` tracing, which auto-generates `429` runbooks.
- **D.** The platform will automatically fail over to Claude Managed Agents if a pinned model retires.

---

## Domain 7: Developer Productivity and Operational Enablement (`Q28`–`Q30`)

**Q28.** One product team built a high-performing Claude Code workflow (Skills, hooks, subagents, `MCP` config). How should the platform team roll it out org-wide while keeping unattended runs safe?
- **A.** Distribute a versioned `.claude/` archive via internal Slack and ask squads to copy it into each repository.
- **B.** Enable `bypassPermissions` globally in org settings so unattended CI workflows never stall on prompts.
- **C.** Remove all pre-tool hooks from the shared template so individual squads can customize tool access freely.
- **D.** Package the workflow as an internal marketplace plugin and enforce `MCP` allowlists and hooks via central managed settings.

**Q29.** Which Claude Code permission mode is safest for an unattended CI job that should only read files, run `unittest`, and suggest edits in `src/`?
- **A.** `bypassPermissions` paired with a post-commit hook that reverts changes outside `src/` after execution.
- **B.** `dontAsk` with an explicit allowlist of read, `unittest`, and `src/` edit tools, plus pre-tool hooks blocking sensitive paths.
- **C.** `default` mode, which prompts interactively on `stdin` before each file edit in `src/`.
- **D.** `plan` mode, which allows bounded edits in `src/` while blocking shell commands outside `unittest`.

**Q30.** After adopting Claude Code, PR volume triples and two production incidents occur because engineers auto-merged large AI-generated diffs. Which control preserves human accountability?
- **A.** Allow the CI bot to approve and merge its own PRs whenever `unittest` and linter checks pass.
- **B.** Configure a second Claude Code agent to review the first agent's diff and auto-merge on an `"LGTM"` verdict.
- **C.** Enforce `CODEOWNERS` named human sign-off (blocking bot self-approval), CI/SAST gates, and change summaries.
- **D.** Lower `temperature` to `0.0` during code generation and restrict PRs to `<= 200` lines without human review.

---

## 8. Answer Key & Option-by-Option Rationales

- **Q1: A.**
  - **Domain & Main Topic:** Domain 1 · Deployment Surface & Cloud Residency
  - **Why Correct:** Amazon Bedrock in `eu-central-1` keeps all model inference inside the mandated EU AWS boundary while using a self-hosted Agent SDK loop, accepting marketplace feature lag and session-state ownership.
  - **Why Other Options Are Incorrect:**
    - **B:** Zero-Data Retention (`ZDR`) on the Anthropic API governs retention duration rather than EU processing location.
    - **C:** Even with Bedrock's public-preview Managed Agents (AWS-operated harness), it does not provide Anthropic-hosted GA parity or day-one access to new Anthropic features due to marketplace feature lag.
    - **D:** Replicating audit logs asynchronously to `eu-central-1` still processes customer inputs outside the AWS EU boundary.
  - **When to Pick Which (Exam Hint):** Pick a cloud marketplace (`Bedrock`/`Vertex`/`Foundry`) with a self-hosted Agent SDK whenever regional cloud residency and GA production control are binding; pick first-party Managed Agents on the Anthropic API when first-party hosting is permitted.

- **Q2: D.**
  - **Domain & Main Topic:** Domain 1 · Microsoft Foundry Feature Exclusions
  - **Why Correct:** Microsoft Foundry returns HTTP `400` on `Agent Skills`, `Programmatic Tool Calling`, `Files API`, and `Dynamic Filtering`, so the team must refactor to standard tool definitions and Azure Blob retrieval on a self-hosted Agent SDK loop.
  - **Why Other Options Are Incorrect:**
    - **A:** Exponential-backoff retries cannot resolve a deterministic HTTP `400` configuration error.
    - **B:** Enabling `ZDR` does not unlock features that are excluded on the Foundry surface.
    - **C:** `Files API` is excluded on Microsoft Foundry regardless of which Claude model string is selected.
  - **When to Pick Which (Exam Hint):** Pick standard tools plus cloud-native storage (`Azure Blob`/`S3`/`GCS`) on Foundry; use `Files API` or `Agent Skills` only when deploying on the first-party Anthropic API.

- **Q3: C.**
  - **Domain & Main Topic:** Domain 1 · Workflows vs. Autonomous Agents
  - **Why Correct:** Because the four pipeline stages are fixed and predictable, Python code should own the control flow while Claude executes bounded extraction and validation nodes with lower cost and higher governance.
  - **Why Other Options Are Incorrect:**
    - **A:** An open-ended autonomous loop adds unnecessary latency, token cost, and non-determinism to a fixed four-stage pipeline.
    - **B:** A dynamic multi-agent swarm introduces coordination overhead when stage ordering never changes.
    - **D:** A single-turn zero-shot call without schema checks risks malformed downstream CRM updates.
  - **When to Pick Which (Exam Hint):** Pick a deterministic workflow when steps are known upfront; pick an autonomous agent loop only when the next action depends dynamically on intermediate tool outputs.

- **Q4: A, C.** *(Select TWO)*
  - **Domain & Main Topic:** Domain 1 · Subagent Contracts & Distributed Tracing
  - **Why Correct:** Enforcing typed synthesis contracts with explicit failure/degraded status propagation (**A**) stops the orchestrator from silently dropping out-of-stock warnings, while propagating distributed `OTel` trace spans across subagent boundaries (**C**) makes timeout hops immediately visible.
  - **Why Other Options Are Incorrect:**
    - **B:** Passing the orchestrator's entire raw conversation history and system prompt into every subagent bloats context and causes cross-task distraction.
    - **D:** Upgrading from `Sonnet 5.5` to `Opus 5.5` cannot fix orchestrator wrapper code that swallows exceptions as `""`.
  - **When to Pick Which (Exam Hint):** Pick typed failure/degraded status contracts plus distributed `OTel` tracing across subagent boundaries whenever partial failures must be surfaced; use graceful fallback summaries only when missing a subagent is explicitly acceptable.

- **Q5: B.**
  - **Domain & Main Topic:** Domain 1 · Value-Based Architecture & Tiered Routing
  - **Why Correct:** Proposal Y (`$0.03`/request, `1.6 s` `p95`) satisfies both the `$0.05` cost ceiling and `2.5 s` SLA while escalating the complex 15% of disputes to Sonnet to preserve decision quality.
  - **Why Other Options Are Incorrect:**
    - **A:** Proposal X (`$0.14`/request, `4.2 s` `p95`) violates both the cost ceiling and latency SLA despite using Opus.
    - **C:** The Batch API has a multi-hour asynchronous turnaround and violates the interactive `2.5 s` `p95` SLA.
    - **D:** Removing the Sonnet escalation path cuts cost further but breaks accuracy on complex disputes.
  - **When to Pick Which (Exam Hint):** Pick tiered routing (`Haiku` + cached RAG with `Sonnet` escalation) when a single frontier model breaches cost or latency SLAs; use a single frontier model only when budgets allow and complexity is uniformly high.

- **Q6: D.**
  - **Domain & Main Topic:** Domain 2 · Thinking & Structured Output Migration (`4.6+` / `5.x`)
  - **Why Correct:** Claude `4.7+`/`5.x` rejects `budget_tokens` and `4.6+` rejects assistant prefills with HTTP `400`, so migrating to `thinking={"type": "adaptive"}` with `output_config={"effort": "medium"}` and `output_config={"format": ...}` resolves both errors cleanly.
  - **Why Other Options Are Incorrect:**
    - **A:** Raising `budget_tokens` and keeping assistant prefill leaves both deprecated/unsupported parameters in place, continuing to trigger `400`.
    - **B:** Removing `thinking` degrades reasoning quality, and prose instructions alone do not guarantee strict JSON schema conformance.
    - **C:** Moving `{` into the user message does not enforce JSON schema conformance, and `budget_tokens` still triggers `400` on `4.7+`.
  - **When to Pick Which (Exam Hint):** Pick `adaptive` thinking + `effort` and `output_config={"format": ...}` on Claude `4.6+`/`5.x`; only use `budget_tokens` or assistant prefill on legacy `4.5` models before their retirement.

- **Q7: C.**
  - **Domain & Main Topic:** Domain 2 · Prompt Cache Prefix Ordering
  - **Why Correct:** Anthropic prompt caching matches prefixes strictly from token 0, so placing a dynamic `150`-token user profile at the top of the system prompt invalidates the cache on every user request.
  - **Why Other Options Are Incorrect:**
    - **A:** Prompt caching works on prefixes well above `4,000` tokens up to the full context window.
    - **B:** Tool schemas are fully cacheable when placed first in the `Tools -> System -> Messages` order.
    - **D:** `cache_control: ephemeral` works independently of `effort` and `Citations`.
  - **When to Pick Which (Exam Hint):** Always order prompts `Tools -> Static System -> Static Context -> Dynamic User/Messages` with `cache_control: ephemeral` on static boundaries; place dynamic data first only if caching is not desired.

- **Q8: A.**
  - **Domain & Main Topic:** Domain 2 · Model-Specific Cache Minimum Floors
  - **Why Correct:** When static content is already placed first, `0%` cache hits on a `1,400`-token prefix occur because `1,400` tokens falls below `claude-haiku-4-5`'s `4,096`-token minimum cache floor.
  - **Why Other Options Are Incorrect:**
    - **B:** `claude-haiku-4-5` supports prompt caching on `system` prompts once the static prefix meets its `4,096`-token floor.
    - **C:** Static `system` prompts belong in the `system` parameter before `messages`, not after the first `user` turn.
    - **D:** `cache_control` operates independently of `Citations` and `thinking`.
  - **When to Pick Which (Exam Hint):** Ensure static prefixes meet the model's floor (`512` on `5.2`/`5.5`, `1,024` on `sonnet-4-6`/`4-8`/`5`, `2,048` on `opus-4-7`, `4,096` on `opus-4-5`/`opus-4-6`/`haiku-4-5`); upgrade to a `5.5` model (`512`-token floor) or `sonnet-4-8` (`1,024`-token floor) if your static prefix sits below `4,096` tokens.

- **Q9: B.**
  - **Domain & Main Topic:** Domain 2 · Long-Horizon Context Lifecycle
  - **Why Correct:** Combining context editing (`clear_tool_uses_20250919`) to prune stale test logs, on-demand compaction (`compact-2026-09-04`, avoiding the `compact-2026-01-12` mutual-exclusion `400`), and an external memory tool preserves bug reproduction state across 60 turns.
  - **Why Other Options Are Incorrect:**
    - **A:** Capping at 10 turns and restarting from scratch destroys debugging progress on complex multi-step bugs.
    - **C:** Repeating the entire system prompt in every user turn accelerates token bloat rather than curbing it.
    - **D:** Switching to zero-shot prompting with `effort="low"` strips iterative debugging state and weakens reasoning.
  - **When to Pick Which (Exam Hint):** Pick context editing + `compact-2026-09-04` + memory tools for long multi-turn agents; use single-turn full-corpus caching only for short, stateless queries.

- **Q10: C.**
  - **Domain & Main Topic:** Domain 3 · Tool Idempotency & Retry Safety
  - **Why Correct:** Attaching a deterministic `idempotency_key` to each `reimburse_employee` call lets the backend deduplicate replayed requests during `429` retry storms without blocking legitimate retries.
  - **Why Other Options Are Incorrect:**
    - **A:** Increasing the HTTP timeout and capping retries only reduces duplicate frequency rather than eliminating double-payments.
    - **B:** System prompt instructions cannot prevent HTTP client-wrapper retries that happen outside the model loop.
    - **D:** Routing real-time reimbursements through the asynchronous Batch API breaks interactive tool-call latency.
  - **When to Pick Which (Exam Hint):** Pick deterministic `idempotency_key` enforcement on every state-mutating tool; use Batch API only for offline, non-interactive workloads with multi-hour SLAs.

- **Q11: D.**
  - **Domain & Main Topic:** Domain 3 · MCP Authorization & Per-User Token Propagation
  - **Why Correct:** Sharing a static admin service account token across all callers lets any user inherit admin privileges, so the `MCP` server must propagate per-caller OAuth 2.1 tokens (`RFC 8707`) and enforce server-side row-level authorization.
  - **Why Other Options Are Incorrect:**
    - **A:** Model `temperature` controls sampling randomness and has no effect on data access permissions.
    - **B:** Switching between `streamable_http_client` and `stdio` changes transport, not per-user row-level authorization.
    - **C:** Prompt-based refusal examples are easily bypassed via prompt injection.
  - **When to Pick Which (Exam Hint):** Pick OAuth 2.1 per-caller token propagation + server-side row auth for any multi-user `MCP` server; use a static service token only for single-tenant, non-sensitive public data.

- **Q12: A.**
  - **Domain & Main Topic:** Domain 3 · Retrieval Architecture for Large Dynamic Corpora
  - **Why Correct:** At `3.5 million` documents with nightly updates and a `1.8 s` `p95` SLA, a pre-built hybrid `RAG` pipeline using Contextual Retrieval, reranking, and an abstention fallback meets both scale and latency targets.
  - **Why Other Options Are Incorrect:**
    - **B:** `3.5 million` documents far exceed any Claude context window, making full-corpus loading impossible.
    - **C:** Multi-turn agentic `grep` and file reads cannot reliably finish within a `1.8 s` `p95` SLA.
    - **D:** Nightly fine-tuning on `3.5M` docs is prohibitively slow, expensive, and unreliable for exact factual lookup.
  - **When to Pick Which (Exam Hint):** Pick pre-built hybrid RAG + Contextual Retrieval for large corpora (`>= 1M` tokens) or tight SLAs (`<= 2.5 s`); pick cached full-corpus context only when static docs fit `<= 60%` of the context window.

- **Q13: B, D.** *(Select TWO)*
  - **Domain & Main Topic:** Domain 3 · Progressive Discovery & Tool Trimming
  - **Why Correct:** **Progressive Discovery** (**B**) loads lightweight tool/Skill metadata first and fetches full schemas only for the active task domain, while **least-privilege tool trimming** (**D**) ensures each subagent receives only the tools its role needs—cutting the `42,000`-token overhead and improving selection accuracy.
  - **Why Other Options Are Incorrect:**
    - **A:** Collapsing 70 tools into one unrestricted `execute_shell` tool creates a severe security blast radius.
    - **C:** Increasing `max_tokens` expands output length and disabling `OTel` blinds observability without reducing input schema tokens.
  - **When to Pick Which (Exam Hint):** Pick Progressive Discovery + least-privilege trimming when tool schemas bloat context or degrade selection; load all schemas upfront only when a small, fixed toolset (`<= 5–10` tools) is always needed.

- **Q14: B.**
  - **Domain & Main Topic:** Domain 3 · Shared MCP Server over Streamable HTTP
  - **Why Correct:** Exposing a shared `MCPServer` over Streamable HTTP with OAuth 2.1 standardizes Jira and PagerDuty access across Claude Code, FastAPI, and the CLI without duplicating integration or auth logic.
  - **Why Other Options Are Incorrect:**
    - **A:** Maintaining separate REST wrappers in three codebases duplicates auth handling, schemas, and maintenance.
    - **C:** Storing shared service tokens in `CLAUDE.md` leaks credentials into source-controlled documentation.
    - **D:** Using `A2A` handoffs for simple Jira reads adds unnecessary agent-to-agent orchestration overhead.
  - **When to Pick Which (Exam Hint):** Pick a shared `MCPServer` over Streamable HTTP when multiple clients need standardized, stateful, OAuth-scoped tool access; use direct internal SDK calls only for single-service, ultra-low-latency paths.

- **Q15: C.**
  - **Domain & Main Topic:** Domain 3 · Distributed OpenTelemetry (`OTel`) Tracing
  - **Why Correct:** Intermittent `p99` timeouts across an orchestrator and subagents require distributed `OTel` trace propagation linking orchestrator spans, subagent spans, tool latencies, and token/cache metrics to pinpoint the slow hop.
  - **Why Other Options Are Incorrect:**
    - **A:** Setting `temperature=0.0` stabilizes token sampling, not network or tool-call latency profiles.
    - **B:** Choosing `unittest` over `pytest` affects local test execution, not production distributed tracing.
    - **D:** Stacking a second third-party OTel wrapper on `anthropic>=2.0` duplicates built-in SDK spans rather than fixing missing subagent correlation.
  - **When to Pick Which (Exam Hint):** Pick end-to-end distributed `OTel` trace context propagation for multi-agent/tool systems; rely on `anthropic>=2.0` built-in OTel spans alone only for simple single-hop calls.

- **Q16: D.**
  - **Domain & Main Topic:** Domain 4 · Groundedness & Faithfulness Evaluation
  - **Why Correct:** Passing JSON-schema and tone checks only verifies format and style, whereas evaluating groundedness/faithfulness against retrieved source chunks catches fabricated warranty periods before release.
  - **Why Other Options Are Incorrect:**
    - **A:** `p95` TTFT latency measures response speed, not whether claims are supported by retrieved evidence.
    - **B:** Token throughput measures generation speed and ignores factual accuracy.
    - **C:** Cache hit rate tracks prefix reuse, not hallucinated outputs.
  - **When to Pick Which (Exam Hint):** Always include groundedness/faithfulness evals for RAG and citation-bearing systems; use schema/tone checks alone only for pure formatting or non-factual tasks.

- **Q17: A, D.** *(Select TWO)*
  - **Domain & Main Topic:** Domain 4 · LLM-as-Judge Biases (Position & Verbosity)
  - **Why Correct:** Randomizing or swapping `A/B` candidate presentation order across paired trials (**A**) neutralizes **position bias**, and using length-normalized rubric criteria calibrated against human SMEs (**D**) neutralizes **verbosity bias**.
  - **Why Other Options Are Incorrect:**
    - **B:** Switching to `Haiku 5.5` with `temperature=1.0` adds scoring noise without fixing systematic order or length bias.
    - **C:** Increasing `max_tokens` on Candidate A does not force Candidate A to match Candidate B's length or fix rubric skew.
  - **When to Pick Which (Exam Hint):** Pick randomized A/B position swapping and length-normalized rubrics whenever using pairwise LLM-as-judge; use deterministic assertions when outputs have an exact ground-truth answer.

- **Q18: B.**
  - **Domain & Main Topic:** Domain 4 · Paired Variance-Aware Eval Design
  - **Why Correct:** Running `50` paired cases with `3` trials per case on both Prompt A and Prompt B (`300` calls total) isolates real configuration differences from run-to-run stochastic variance.
  - **Why Other Options Are Incorrect:**
    - **A:** Running 300 cases on Prompt A alone provides zero comparison data on Prompt B.
    - **C:** Running different cases across different weeks confounds prompt differences with dataset and temporal drift.
    - **D:** Running 1 case 300 times measures variance on a single input but cannot generalize across the distribution.
  - **When to Pick Which (Exam Hint):** Pick paired multi-trial evals (`cases * trials * configs`) for stochastic agentic comparisons; use single-trial sweeps only for deterministic `temperature=0` classification with zero tool variance.

- **Q19: C.**
  - **Domain & Main Topic:** Domain 4 · Trace-Based Root Cause Isolation (Retrieval vs. Model)
  - **Why Correct:** Because traces show the retriever returned `top_k=3` irrelevant chunks and missed the pricing table, the root cause is retrieval failure—fixed by Contextual Retrieval, hybrid search, and an explicit abstention rule.
  - **Why Other Options Are Incorrect:**
    - **A:** Upgrading to `Opus 5.5` cannot recover a pricing table that was never retrieved into the context window.
    - **B:** XML tags delimit untrusted text against prompt injection, not missing retrieval chunks.
    - **D:** Idempotency keys prevent duplicate tool writes, not empty or irrelevant RAG results.
  - **When to Pick Which (Exam Hint):** Fix retrieval (chunking, hybrid search, reranking, abstention) whenever traces show missing evidence; upgrade the model tier only when evidence is present in context and reasoning still fails.

- **Q20: A.**
  - **Domain & Main Topic:** Domain 4 · Model Retirement & Structured Output Migration
  - **Why Correct:** Migrating to `claude-sonnet-5-5` before the `2026-11-30` retirement date and enforcing `output_config={"format": ...}` eliminates markdown wrappers deterministically and re-baselines the eval suite safely.
  - **Why Other Options Are Incorrect:**
    - **B:** Staying on `claude-sonnet-4-5-20250929` past `2026-11-30` risks a hard production outage when the model retires.
    - **C:** Excluding the 5% failing evals hides formatting regressions rather than fixing them.
    - **D:** Assistant prefill `{` returns HTTP `400` on Claude `4.6+`.
  - **When to Pick Which (Exam Hint):** Pick `output_config={"format": ...}` + eval re-baselining before model retirement dates; never rely on prose formatting instructions or deprecated assistant prefills on `4.6+`.

- **Q21: D.**
  - **Domain & Main Topic:** Domain 5 · Proportionality & HITL Gate Placement
  - **Why Correct:** Placing a pre-execution HITL gate strictly on the irreversible pro-rated billing change preserves safety while letting read/lookup/reversible steps run with audit logging and deterministic email-address constraints.
  - **Why Other Options Are Incorrect:**
    - **A:** Removing all gates leaves irreversible financial charges unguarded until after execution.
    - **B:** Gating only the draft plan still stalls every request in a 4-hour queue while leaving final execution unreviewed.
    - **C:** Model self-reported confidence is uncalibrated and cannot safely authorize billing mutations.
  - **When to Pick Which (Exam Hint):** Pick pre-execution HITL gates only for irreversible, high-stakes actions; use audit logging for reversible edits and deterministic code constraints for fixed parameters.

- **Q22: A.**
  - **Domain & Main Topic:** Domain 5 · Indirect Prompt Injection & Least-Privilege Defense
  - **Why Correct:** Removing `export_crm_csv` eliminates the exfiltration capability entirely (least privilege), while delimiting untrusted email data and validating egress in code provides defense in depth.
  - **Why Other Options Are Incorrect:**
    - **B:** System-prompt instructions telling the model to ignore malicious email text are bypassable by crafted injections.
    - **C:** Raising `effort` improves reasoning depth but does not enforce security boundaries.
    - **D:** Caching untrusted email bodies reduces token cost without blocking tool hijacking.
  - **When to Pick Which (Exam Hint):** Always strip unnecessary write/export tools and validate parameters in code when processing untrusted external content; rely on delimiters alone only when no sensitive tools exist.

- **Q23: B, C.** *(Select TWO)*
  - **Domain & Main Topic:** Domain 5 · EU Residency, PII Redaction & Tenant Isolation
  - **Why Correct:** Deploying in a cloud marketplace EU region (`Bedrock`/`Vertex`/`Foundry`) with pre-logging `PII` redaction (**B**) satisfies EU processing residency and clean logs, while per-tenant vector namespaces with OAuth-derived `tenant_id` filtering (**C**) isolate Tenant A from Tenant B.
  - **Why Other Options Are Incorrect:**
    - **A:** Anthropic API with `ZDR` does not guarantee EU processing residency, and a shared vector index without tenant filtering risks cross-tenant leakage.
    - **D:** Fine-tuning a shared model on all tenants' data risks cross-tenant memorization, and `bypassPermissions` is an unrelated Claude Code setting.
  - **When to Pick Which (Exam Hint):** Pick cloud-marketplace EU deployment + code-enforced namespace/auth filtering + pre-log redaction for multi-tenant regulated SaaS; use `ZDR` on the Anthropic API only when retention—not regional residency—is the requirement.

- **Q24: A.**
  - **Domain & Main Topic:** Domain 5 · Risk Ranking & Blast Radius
  - **Why Correct:** Unauthenticated access to `search_web` and an unguarded `create_ticket` write tool exposes the system to indirect prompt injection, unbounded token/quota exhaustion, and automated ticket spam.
  - **Why Other Options Are Incorrect:**
    - **B:** Minor markdown formatting inconsistency has negligible security or financial impact.
    - **C:** Slight Monday cold-start variance affects latency mildly without creating security or cost-exhaustion risk.
    - **D:** Adjusting `effort` on internal admin-only endpoints does not expose a public unauthenticated attack surface.
  - **When to Pick Which (Exam Hint):** Rank unauthenticated cost-amplification loops and unguarded write tools highest in risk triage; deprioritize cosmetic or internal latency items until exposure controls are in place.

- **Q25: B.**
  - **Domain & Main Topic:** Domain 5 · Fairness, Data Bias & Evaluation-Design Bias
  - **Why Correct:** Under-representing the zip-code region in historical examples introduces data bias, and a judge rubric penalizing regional phrasing introduces evaluation-design bias.
  - **Why Other Options Are Incorrect:**
    - **A:** Position bias and cache-floor mismatch are unrelated to geographic under-representation or rubric phrasing penalties.
    - **C:** Verbosity bias alone overlooks the under-represented historical corpus and rubric phrasing penalty.
    - **D:** Self-preference bias refers to a judge favoring its own model family, not regional zip-code disparities.
  - **When to Pick Which (Exam Hint):** Audit both the retrieval/training corpus (data bias) and judge rubric criteria (evaluation-design bias) whenever subgroup scores diverge on identical inputs; check position/verbosity bias when judge preferences skew on length or order.

- **Q26: C.**
  - **Domain & Main Topic:** Domain 6 · Stakeholder Expectation Calibration
  - **Why Correct:** Flagging both "100% factual accuracy" and `< 400 ms` `p99` for a multi-hop Opus agent as unsupportable lets the architect set measurable groundedness targets (`>= 98%` + human escalation) and realistic latency SLAs.
  - **Why Other Options Are Incorrect:**
    - **A:** Signing off on an impossible SLA and adding a retry loop worsens latency without achieving `100%` accuracy.
    - **B:** Swapping Opus for Haiku lowers latency but still cannot deliver `100%` factual accuracy.
    - **D:** Setting `temperature=0.0` and `effort="low"` reduces sampling variance without guaranteeing `100%` accuracy or `< 400 ms` multi-hop latency.
  - **When to Pick Which (Exam Hint):** Always challenge absolute accuracy guarantees and mismatched latency SLAs during discovery; propose probabilistic thresholds + HITL fallbacks instead.

- **Q27: A.**
  - **Domain & Main Topic:** Domain 6 · Operational Handoff Readiness
  - **Why Correct:** Without pinned model retirement dates, `429` fallback runbooks, and golden-eval release gates, SRE cannot safely manage model deprecations, rate-limit incidents, or prompt/model updates in production.
  - **Why Other Options Are Incorrect:**
    - **B:** Dockerfiles and API keys alone are insufficient to operate an AI system through model retirements and `429` spikes.
    - **C:** `OTel` collects telemetry but does not generate `429` incident runbooks or golden-eval gates.
    - **D:** Self-hosted services do not automatically fail over to Managed Agents when a pinned model retires.
  - **When to Pick Which (Exam Hint):** Require runbooks, retirement calendars, and eval gates before SRE sign-off on any production system; lightweight handoffs are acceptable only for disposable internal prototypes.

- **Q28: D.**
  - **Domain & Main Topic:** Domain 7 · Enterprise Claude Code Rollout & Governance
  - **Why Correct:** Packaging the workflow as a versioned plugin in an internal marketplace distributes reusable Skills/hooks cleanly, while central managed settings enforce `MCP` allowlists, blocked commands, and audit hooks across unattended runs.
  - **Why Other Options Are Incorrect:**
    - **A:** Distributing `.claude/` archives via Slack creates version drift and provides no central security enforcement.
    - **B:** Enabling `bypassPermissions` globally removes all execution guardrails.
    - **C:** Removing hooks strips critical audit and safety controls.
  - **When to Pick Which (Exam Hint):** Pick internal marketplace plugins for shared workflows + central managed settings for non-negotiable security controls; leave only local test/lint preferences in repo-level config.

- **Q29: B.**
  - **Domain & Main Topic:** Domain 7 · Headless CI Permission Modes (`dontAsk` vs. `bypassPermissions`)
  - **Why Correct:** In headless CI that must edit `src/` and run `unittest`, `dontAsk` with an explicit tool allowlist and pre-tool hooks blocks unapproved tools and sensitive paths without hanging on stdin.
  - **Why Other Options Are Incorrect:**
    - **A:** `bypassPermissions` disables all permission checks, creating excessive blast radius before any post-commit hook runs.
    - **C:** `default` mode waits for interactive stdin confirmation and hangs in unattended CI.
    - **D:** `plan` mode blocks all file edits, preventing the job from writing patch suggestions in `src/`.
  - **When to Pick Which (Exam Hint):** Pick `dontAsk` + explicit allowlist when headless CI needs bounded edits; pick `plan` mode when CI should only read/analyze without editing files.

- **Q30: C.**
  - **Domain & Main Topic:** Domain 7 · Human Accountability on AI-Generated PRs
  - **Why Correct:** Enforcing `CODEOWNERS` with named human reviewer sign-off (blocking bot self-approval), passing CI/SAST gates, and structured change summaries preserves human ownership as PR volume scales.
  - **Why Other Options Are Incorrect:**
    - **A:** Allowing the CI bot to approve and merge its own PRs removes human accountability for production changes.
    - **B:** Asking a second Claude Code agent to approve the first agent's PR still lacks independent human sign-off.
    - **D:** Setting `temperature=0.0` and capping line count does not replace human review accountability.
  - **When to Pick Which (Exam Hint):** Always pair AI code generation with `CODEOWNERS`, blocked bot self-approval, and CI/SAST gates; use automated triage bots only to summarize or label PRs for human reviewers.
