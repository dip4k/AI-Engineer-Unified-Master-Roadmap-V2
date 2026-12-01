# CCAR-P Practice Question Bank (30 Weighted Scenario Items)

These 30 original scenario-driven items mirror the active **December 7, 2026 (`v1.1`)** blueprint weights (`D1` 5, `D2` 4, `D3` 6, `D4` 5, `D5` 5, `D6` 2, `D7` 3). Complete all 30 items before checking the Answer Key in Section 8.

---

## Domain 1: Solution Design and Architecture (`Q1`–`Q5`)

**Q1.** A European insurer is building a claims-review assistant. Legal requires all customer inputs to remain inside the firm's existing AWS `eu-central-1` boundary. The platform team wants Anthropic to host the agent loop via Claude Managed Agents, and product wants day-one access to new Anthropic features. Which architecture satisfies the binding constraint?
- **A.** Deploy on Amazon Bedrock in `eu-central-1` with a self-hosted Agent SDK loop, accepting marketplace feature lag and session-state ownership.
- **B.** Deploy on the Anthropic API with Zero-Data Retention (`ZDR`) and Claude Managed Agents so inputs are never stored.
- **C.** Deploy on Amazon Bedrock with Claude Managed Agents enabled through an AWS PrivateLink endpoint.
- **D.** Deploy on the Anthropic API for day-one features and asynchronously replicate audit logs to AWS `eu-central-1`.

**Q2.** A team migrates an Anthropic API agent that uses `Agent Skills`, `Programmatic Tool Calling`, and the `Files API` onto **Microsoft Foundry** to meet an Azure residency mandate. Every request fails immediately with HTTP `400`. What is the correct architectural response?
- **A.** Increase exponential-backoff retries on the Foundry client wrapper to absorb transient `400` responses.
- **B.** Refactor the agent to standard tool definitions and Azure Blob-backed retrieval on a self-hosted Agent SDK loop, because Foundry returns `400` on those excluded features.
- **C.** Enable `ZDR` on Microsoft Foundry so the excluded beta headers are bypassed.
- **D.** Switch the model string to `claude-sonnet-4-5-20250929`, which supports `Files API` on Foundry.

**Q3.** An enterprise document pipeline processes 10,000 standardized tax forms daily through four predictable stages: OCR intake, field extraction, tax-rule validation, and CRM update. Which architectural pattern best fits stated governance and cost constraints?
- **A.** An open-ended autonomous agent loop where Claude decides which stages to run and in what order.
- **B.** A deterministic workflow where Python code owns stage control flow and Claude executes bounded extraction/validation nodes.
- **C.** A multi-agent swarm with dynamic peer-to-peer handoffs between four autonomous agents.
- **D.** A pure prompt-only zero-shot call without schema validation.

**Q4.** A multi-step research orchestrator delegates to three subagents: `PolicySubagent`, `PricingSubagent`, and `InventorySubagent`. During an `InventorySubagent` timeout, the orchestrator catches the exception, returns `""`, and generates a final customer quote omitting out-of-stock warnings. What is the primary architectural flaw?
- **A.** The orchestrator uses Sonnet instead of Opus.
- **B.** Subagent boundaries lack typed synthesis contracts and explicit error propagation, causing silent partial-failure degradation.
- **C.** The orchestrator should pass all raw system prompts to every subagent.
- **D.** Inventory lookups should be moved into the system prompt.

**Q5.** A retail bank evaluates two proposals under a `$0.05`/request cost ceiling and `2.5 s` `p95` SLA: Proposal X uses Opus for all queries (`$0.14`/request, `4.2 s` `p95`); Proposal Y routes 85% of queries to Haiku + cached RAG and escalates 15% complex disputes to Sonnet (`$0.03`/request, `1.6 s` `p95`). Which decision aligns with value-based architectural design?
- **A.** Choose Proposal X because Opus maximizes raw capability regardless of SLA.
- **B.** Choose Proposal Y because it meets both the cost ceiling and latency SLA while preserving quality on complex disputes.
- **C.** Choose Proposal X and disable all evaluation suites to save money.
- **D.** Choose Proposal Y but remove the Sonnet escalation path to cut cost further, ignoring dispute accuracy.

---

## Domain 2: Claude Models, Prompting, and Context Engineering (`Q6`–`Q9`)

**Q6.** After upgrading an application from Claude `4.5` to Claude `4.7`/`5.x`, production calls fail with HTTP `400`. The request payload includes `thinking={"type": "enabled", "budget_tokens": 2048}` and an assistant prefill message `{ "role": "assistant", "content": "{" }`. Which fix resolves both `400` errors?
- **A.** Raise `budget_tokens` to `4096` and keep the assistant prefill.
- **B.** Switch to `thinking={"type": "adaptive"}` with `output_config={"effort": "medium"}` and replace assistant prefill with `output_config={"format": ...}` structured output.
- **C.** Remove `thinking` completely and double the temperature.
- **D.** Move the `{` prefill into the user message.

**Q7.** A legal-assistant prompt has a `3,200`-token static policy block, a `150`-token dynamic user profile, and `1,800` tokens of tool schemas. Currently, the user profile sits at the very top of the system prompt, and `cache_control: ephemeral` is placed after the static policy block. Cache hit rate is `0%`. Why?
- **A.** Prompt caching is disabled on prompts longer than `4,000` tokens.
- **B.** Dynamic user tokens appear *before* static content from token 0, invalidating the prefix on every user request.
- **C.** Tool schemas cannot be cached.
- **D.** Haiku requires `8,192` tokens minimum to cache.

**Q8.** A support classifier running on `Haiku 4.5` has a `1,400`-token static system prompt and experiences `0%` cache hits despite placing static content first. What is the most likely cause?
- **A.** `Haiku 4.5` has a `2,048`-token minimum cache floor, so `1,400` tokens silently miss the cache.
- **B.** `Haiku 4.5` does not support prompt caching.
- **C.** System prompts must be placed in the `assistant` role to cache.
- **D.** `cache_control` only works with `Citations` enabled.

**Q9.** A 60-turn autonomous debugging agent accumulates `170k` tokens of raw test logs and loses track of the original bug reproduction steps. Which context-lifecycle combination best sustains accuracy?
- **A.** Disable tool calls after turn 10.
- **B.** Enable context editing to prune stale logs, trigger compaction (`compact-2026-01-12` or `compact-2026-09-04`), and externalize verified findings to a memory tool.
- **C.** Repeat the entire system prompt in every user turn.
- **D.** Switch to zero-shot prompting with `effort="low"`.

---

## Domain 3: Integration (`Q10`–`Q15`)

**Q10.** An expense agent calls a `reimburse_employee` tool. During a `429` rate-limit spike, the client wrapper retries timed-out requests with exponential backoff, causing duplicate reimbursements. What is the right fix?
- **A.** Increase the client HTTP timeout from 10 s to 60 s and reduce max retries.
- **B.** Add a system prompt instruction telling Claude to check whether a payment already exists before retrying.
- **C.** Attach a deterministic `idempotency_key` to each `reimburse_employee` call so the tool deduplicates replayed requests.
- **D.** Route all real-time expense reimbursements through the asynchronous Batch API.

**Q11.** An HR assistant uses a single `MCP` server backed by a static admin service account token. A junior analyst asks the assistant for executive salary bands and receives them. What is the root cause and fix?
- **A.** Missing OAuth 2.1 per-caller token propagation (`RFC 8707`) and server-side row-level authorization inside the `MCP` server.
- **B.** The model temperature is too high.
- **C.** The `MCP` server used `streamable_http_client` instead of `stdio`.
- **D.** The system prompt lacked a polite refusal example.

**Q12.** A knowledge assistant queries `3.5 million` engineering docs that update nightly, with a strict `1.8 s` `p95` latency SLA. Which retrieval architecture should you select?
- **A.** Full-corpus context loading with prompt caching.
- **B.** Multi-turn agentic search using `grep` and file-read tools.
- **C.** Pre-built hybrid `RAG` pipeline with **Contextual Retrieval**, reranking, and an abstention fallback.
- **D.** Fine-tuning Haiku on the 3.5M documents every night.

**Q13.** An agent has `70` `MCP` tools totaling `42,000` tokens of JSON schemas loaded on every turn, causing high cost and tool-selection errors. What pattern solves this?
- **A.** Progressive Discovery—load lightweight tool/Skill metadata first and fetch full schemas only for the active task domain, combined with least-privilege tool trimming.
- **B.** Merge all 70 tools into one giant `execute_anything` shell tool.
- **C.** Double `max_tokens` on the response.
- **D.** Disable `OTel` tracing to save tokens.

**Q14.** Three internal apps (Claude Code, a Python FastAPI service, and an internal CLI) need standardized, stateful access to the same Jira and PagerDuty integrations with per-user OAuth. Which connection mechanism fits best?
- **A.** Copy-paste direct REST wrappers into all three codebases.
- **B.** Expose a shared **MCP server (`MCPServer` over Streamable HTTP)** with OAuth 2.1.
- **C.** Embed Jira credentials inside each app's `CLAUDE.md`.
- **D.** Use an Agent-to-Agent (`A2A`) handoff for every single Jira read.

**Q15.** A scaled orchestrator-subagent system intermittently times out at `p99`, but engineering cannot tell which subagent or tool caused the delay. What instrumentation gap exists?
- **A.** Missing distributed OpenTelemetry (`OTel`) trace propagation linking orchestrator spans, subagent spans, tool latencies, and token/cache metrics.
- **B.** Missing `print()` statements in the system prompt.
- **C.** Using Python `unittest` instead of `pytest`.
- **D.** Failing to stack a second third-party OTel wrapper on top of `anthropic>=2.0`'s built-in tracing.

---

## Domain 4: Evaluation, Testing, and Optimization (`Q16`–`Q20`)

**Q16.** A RAG support bot passes 99% of JSON-schema and tone checks in CI, yet ships to production and fabricates non-existent warranty periods. Which evaluation dimension was missing?
- **A.** Latency (`p95`)
- **B.** Groundedness / faithfulness against retrieved source chunks
- **C.** Token throughput per second
- **D.** Cache hit rate

**Q17.** A pairwise LLM-as-judge prefers Candidate B in 80% of evaluations, whereas human SMEs prefer Candidate A in 68% of cases. Inspection shows Candidate B is always placed second and is twice as long as Candidate A. Which biases are responsible?
- **A.** Position bias and verbosity bias.
- **B.** Hardware quantization bias and network jitter.
- **C.** Prompt caching bias and compaction drift.
- **D.** Tokenization bias only.

**Q18.** You have budget for `300` total model calls to compare Prompt A vs. Prompt B on a stochastic agentic task. Which experimental design yields the most interpretable comparison?
- **A.** Run 300 distinct cases with 1 trial each on Prompt A only.
- **B.** Run `50` representative paired cases with `3` trials per case on Prompt A and `3` trials per case on Prompt B (`50 * 3 * 2 = 300`) to separate configuration effect from run-to-run variance.
- **C.** Run 150 cases on Prompt A today and 150 different cases on Prompt B next week.
- **D.** Run 1 case 300 times.

**Q19.** Traces for a failing RAG query show the retriever returned `top_k=3` irrelevant appendix chunks and missed the pricing table entirely; Claude then guessed a price. What is the root cause and primary fix?
- **A.** Model mismatch; upgrade to Opus.
- **B.** Retrieval failure; improve chunking with Contextual Retrieval, hybrid search, and add an explicit abstention rule when evidence is missing.
- **C.** Prompt injection; add XML tags.
- **D.** Rate-limit exhaustion; add idempotency keys.

**Q20.** With `claude-sonnet-4-5-20250929` retiring on `2026-11-30`, your regression suite on `claude-sonnet-4-6` passes `95%` of cases and fails `5%` because `4.6` adds helpful markdown headers around JSON. What should you do?
- **A.** Stay on `claude-sonnet-4-5-20250929` past retirement.
- **B.** Migrate to `claude-sonnet-4-6`, enforce `output_config={"format": ...}` structured output so no markdown wrapper is emitted, and re-baseline the evals before `2026-11-30`.
- **C.** Disable the 5% failing evals permanently.
- **D.** Add an assistant prefill `{` on `claude-sonnet-4-6`.

---

## Domain 5: Governance, Safety, and Risk Management (`Q21`–`Q25`)

**Q21.** An account-change agent runs 6 steps: read request, lookup account, draft plan, update contact details (reversible), change billing plan (immediate pro-rated charge), and send confirmation email. Gating every step caused 4-hour queues. Which revision preserves safety without stalling acceptable-risk paths?
- **A.** Remove all gates and rely on post-execution audit logs.
- **B.** Keep a pre-execution HITL gate **only** on the billing plan change; let read/lookup/reversible contact updates run with audit logging, and constrain the confirmation email deterministically to the address already on file.
- **C.** Gate only the draft plan step, then let all execution steps run unreviewed.
- **D.** Replace gates with a model self-reported confidence threshold `>= 0.9`.

**Q22.** An agent summarizes external vendor emails retrieved via `MCP` and has access to an `export_crm_csv` tool. What is the highest-priority security control against indirect prompt injection?
- **A.** Ask the model in the system prompt to ignore malicious instructions in emails.
- **B.** Remove `export_crm_csv` from the summarization agent (least privilege), delimit untrusted email data clearly, and enforce deterministic parameter/egress validation in code.
- **C.** Increase `effort` to `"high"`.
- **D.** Cache the untrusted email body.

**Q23.** A healthcare SaaS vendor must prove: (1) patient data is processed in the EU, (2) logs contain no `PII`, and (3) Tenant A cannot retrieve Tenant B's vectors. Which control set evidences all three?
- **A.** Anthropic API with `ZDR` + shared vector index + system prompt "do not mix tenants."
- **B.** Cloud marketplace EU region (`Bedrock`/`Vertex`/`Foundry`) + pre-logging `PII` redaction pipeline + per-tenant vector namespace and auth-context filtering.
- **C.** `ZDR` + `bypassPermissions` + console logging.
- **D.** Fine-tuning a shared model on all tenants' data.

**Q24.** When ranking deployment risks for a public-facing agent with an unauthenticated `search_web` tool and an unguarded `create_ticket` write tool, which risk ranks highest in exposure?
- **A.** Indirect prompt injection + quota/token exhaustion via unauthenticated callers triggering unbounded loops and ticket spam.
- **B.** Minor markdown formatting inconsistency.
- **C.** Choosing `dataclass` over `TypedDict` in Python.
- **D.** Slightly slower cold start on Monday mornings.

**Q25.** An automated loan-prequalification eval shows a `14%` lower approval score for applicants from one zip-code region, even when prompts are identical. Inspection reveals historical training/retrieval examples under-represented that region and the judge rubric penalized regional phrasing. Which bias sources are present?
- **A.** Data bias and evaluation-design bias.
- **B.** Position bias and cache-floor bias.
- **C.** Verbosity bias only.
- **D.** Rate-limit bias.

---

## Domain 6: Stakeholder Communication and Lifecycle Management (`Q26`–`Q27`)

**Q26.** Sales discovery notes promise a client: "Our multi-hop Opus agent will deliver 100% factual accuracy with zero hallucinations at `< 400 ms` `p99` latency." How should the architect respond?
- **A.** Sign off on the SLA and add a retry loop.
- **B.** Flag both commitments as unsupportable; clarify measurable groundedness targets (`>= 98%` on golden set + human escalation) and align latency SLA with single-turn/tiered routing reality.
- **C.** Replace Opus with Haiku and keep the "100% accuracy" promise.
- **D.** Move the promise into a code comment.

**Q27.** An engineering team is handing off a Claude system to SRE. The package includes Dockerfiles and API keys, but lacks pinned model retirement dates, `429` fallback runbooks, and golden-eval release gates. What is the risk?
- **A.** None; SRE only needs the Dockerfile.
- **B.** Incomplete operational handoff—SRE cannot handle model deprecations, rate-limit incidents, or safe prompt/model updates without those runbooks and gates.
- **C.** The system will automatically switch to Managed Agents.
- **D.** `OTel` will generate runbooks automatically.

---

## Domain 7: Developer Productivity and Operational Enablement (`Q28`–`Q30`)

**Q28.** One product team built a high-performing Claude Code workflow (Skills, hooks, subagents, `MCP` config). How should the platform team roll it out org-wide while keeping unattended runs safe?
- **A.** Email a zip file of `.claude/` folders to all engineers.
- **B.** Package the workflow as a versioned **plugin** in an internal **marketplace**, and enforce `MCP` allowlists, blocked commands, and audit hooks via **central managed settings**.
- **C.** Enable `bypassPermissions` globally for all developers.
- **D.** Disable all hooks so teams can customize freely.

**Q29.** Which Claude Code permission mode is safest for an unattended CI job that should only read files, run `unittest`, and suggest edits in `src/`?
- **A.** `bypassPermissions`
- **B.** `dontAsk` with an explicit allowlist of read, `unittest`, and `src/` edit tools, paired with pre-tool hooks blocking sensitive paths.
- **C.** `default` (which hangs waiting for interactive stdin).
- **D.** `plan` (if the CI job actually needs to write patch suggestions, `plan` blocks all edits).

**Q30.** After adopting Claude Code, PR volume triples and two production incidents occur because engineers auto-merged large AI-generated diffs. Which control preserves human accountability?
- **A.** Allow the CI bot to approve and merge its own PRs if `unittest` passes.
- **B.** Enforce `CODEOWNERS` + named human reviewer sign-off (blocking bot self-approval), passing CI test/SAST gates, and structured change summaries.
- **C.** Ban all AI-assisted coding tools.
- **D.** Ask Claude to review its own PR and auto-merge on a "LGTM" response.

---

## 8. Answer Key & Option-by-Option Rationales

- **Q1: A.** *A* satisfies the binding AWS `eu-central-1` residency constraint and accepts marketplace feature lag + self-hosted Agent SDK ownership. *B* violates processing residency (`ZDR` governs retention, not location). *C* is invalid because Managed Agents is unavailable on Bedrock. *D* still processes customer inputs outside the AWS boundary.
- **Q2: B.** *B* correctly identifies Microsoft Foundry's HTTP `400` exclusions (`Agent Skills`, `PTC`, `Files API`, `Dynamic Filtering`) and refactors to supported patterns. *A* retries a deterministic `400`. *C* is false (`ZDR` does not unlock excluded features). *D* is false (`Files API` is excluded on Foundry regardless of model).
- **Q3: B.** *B* matches predictable 4-stage pipelines to a deterministic workflow with bounded Claude nodes. *A* and *C* add unnecessary agentic cost/unpredictability. *D* lacks schema guarantees.
- **Q4: B.** *B* pinpoints the missing typed subagent contract and silent exception swallowing. *A* cannot fix wrapper code dropping empty strings. *C* bloats subagent context. *D* cannot hold live inventory.
- **Q5: B.** *B* satisfies both the `$0.05` cost ceiling and `2.5 s` SLA while preserving Sonnet accuracy on complex disputes. *A* breaks both ceilings. *C* removes quality visibility. *D* breaks dispute accuracy.
- **Q6: B.** *B* uses `4.7+`/`5.x` adaptive thinking + `effort` and `output_config` structured output. *A* keeps `budget_tokens` and prefill (both return `400`). *C* degrades reasoning unnecessarily. *D* does not enforce JSON schema reliably.
- **Q7: B.** *B* explains prefix-from-token-0 cache matching: dynamic tokens at the start bust the entire cache. *A* is false (`200k` context caches fine). *C* is false (tool schemas cache cleanly). *D* is false (`Haiku 4.5` floor is `2,048`, not `8,192`).
- **Q8: A.** *A* cites the exact `Haiku 4.5` cache floor (`2,048` tokens). *B* is false. *C* and *D* are false.
- **Q9: B.** *B* combines context editing, compaction (`compact-2026-01-12`/`compact-2026-09-04`), and external memory. *A* breaks multi-step debugging. *C* worsens bloat. *D* weakens reasoning.
- **Q10: C.** *C* stops duplicate side effects deterministically via `idempotency_key` deduplication. *A* only reduces frequency. *B* relies on prompt instructions when retries happen in the client wrapper. *D* breaks synchronous tool semantics.
- **Q11: A.** *A* fixes credential over-privilege via OAuth 2.1 `RFC 8707` per-caller tokens and server-side row auth. *B* and *C* do not enforce authorization. *D* is bypassable via prompt injection.
- **Q12: C.** *C* fits `3.5M` docs + `1.8 s` SLA via Contextual Retrieval + hybrid RAG + abstention. *A* exceeds context window. *B* violates `1.8 s` SLA. *D* is slow, costly, and poor for factual lookup.
- **Q13: A.** *A* uses Progressive Discovery + least-privilege trimming. *B* creates a dangerous unrestricted shell blast radius. *C* and *D* do not reduce input schema tokens.
- **Q14: B.** *B* standardizes multi-client access with `MCPServer` over Streamable HTTP + OAuth 2.1. *A* duplicates integration logic. *C* exposes secrets. *D* adds unnecessary agent-to-agent overhead for simple reads.
- **Q15: A.** *A* restores end-to-end distributed `OTel` span correlation. *B* and *C* do not trace distributed latency. *D* causes duplicate instrumentation because `anthropic>=2.0` ships built-in OTel tracing.
- **Q16: B.** *B* identifies missing groundedness/faithfulness checks. *A*, *C*, and *D* measure performance/cost, not factual grounding.
- **Q17: A.** *A* identifies position bias (always second) and verbosity bias (twice as long). *B*, *C*, and *D* do not explain systematic pairwise length/order skew.
- **Q18: B.** *B* pairs 50 cases with 3 trials each per config (`300` calls total) to separate real config delta from variance. *A* compares nothing. *C* is unpaired. *D* tests only 1 case.
- **Q19: B.** *B* correctly diagnoses retrieval failure from trace evidence and applies Contextual Retrieval + abstention. *A* cannot fix missing chunks. *C* and *D* address unrelated failure modes.
- **Q20: B.** *B* completes migration before `2026-11-30` and enforces structured output (`output_config`) rather than brittle prose parsing. *A* risks outage at retirement. *C* hides regressions. *D* fails with `400` on `4.6+`.
- **Q21: B.** *B* gates only the irreversible billing charge, uses deterministic constraints for email, and logs reversible edits. *A* leaves irreversible charges unguarded. *C* still stalls every request. *D* relies on unreliable self-reported confidence.
- **Q22: B.** *B* removes unnecessary write/export privilege, delimits untrusted data, and validates egress in code. *A* is bypassable. *C* and *D* do not block tool misuse.
- **Q23: B.** *B* satisfies EU processing residency, `PII`-free logs, and tenant isolation. *A* violates EU cloud residency (`ZDR` != residency) and lacks tenant vector isolation. *C* and *D* leak tenant data.
- **Q24: A.** *A* ranks indirect injection + unauthenticated quota/write abuse highest in exposure. *B*, *C*, and *D* have negligible security/financial blast radius.
- **Q25: A.** *A* identifies under-represented historical data (data bias) and rubric penalizing regional phrasing (evaluation-design bias). *B*, *C*, and *D* are unrelated.
- **Q26: B.** *B* replaces unsupportable absolutes with measurable groundedness and realistic latency SLAs. *A* and *C* keep impossible promises. *D* hides the mismatch.
- **Q27: B.** *B* identifies missing lifecycle, `429`, and eval-gate artifacts required for SRE operations. *A*, *C*, and *D* are false.
- **Q28: B.** *B* distributes reusable workflows via versioned plugins/marketplace while locking security controls in managed settings. *A* creates drift. *C* and *D* remove safety guardrails.
- **Q29: B.** *B* uses `dontAsk` with an explicit allowlist and hooks—safe for unattended CI edits. *A* disables all permission checks. *C* hangs in headless CI. *D* blocks edits completely.
- **Q30: B.** *B* enforces human ownership via `CODEOWNERS`, named reviewers, and CI gates. *A* and *D* allow unreviewed bot merges. *C* sacrifices productivity unnecessarily.
