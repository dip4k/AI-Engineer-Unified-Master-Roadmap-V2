# 📚 `CCAR-P` Complete Exam Refresher (`v1.1 · Effective December 7, 2026`)

Use this complete, domain-by-domain refresher for your final review pass. Every rule below reflects the active **December 7, 2026** `70`-item `CCAR-P` blueprint (`18/13/21/17/16/7/8`).

---

## Domain 1: Solution Design and Architecture (`18%` · ~11 Scored Items)

- **Task Delegation (`D1.1`):** Split workflow steps by **reversibility**, **stakes**, and **accountability**. Delegate read-only synthesis and reversible updates to Claude; use collaborative drafting with human sign-off for high-stakes memos; retain irreversible external commitments behind deterministic code gates.
- **End-to-End Evaluation (`D1.2`):** Trace the critical path under peak load (`ITPM` rate limits, tail latency, connection pools) and trust boundaries (untrusted inputs entering privileged tool servers) to identify **which component fails first**.
- **Pattern Selection (`D1.3`):** Prefer the simplest pattern that satisfies the workload: start with a single augmented `LLM` call, move to deterministic workflows (`Chaining`, `Routing`, `Parallelization`, `Evaluator-Optimizer`) when steps are predictable, use `Orchestrator-Workers` for dynamic subtasks, and reserve an autonomous open-ended agent for unbounded exploration.
- **Orchestrator & Subagent Decomposition (`D1.4`):** Keep subagents in a **flat hub-and-spoke topology** starting with empty memory (`[]`). Propagate typed failure states and Coverage Notes rather than swallowing errors silently.
- **Value-Based Decisions (`D1.5`):** Weigh proposals against explicit business value pillars (**efficiency**, **transformation**, **productivity**, **solution cost**, **performance SLAs**) and pick the option that meets the binding `SLA` at the lowest architectural complexity.
- **Deployment Surface & Agent Runtime (`D1.6`):** Cloud-boundary residency forces **Amazon Bedrock**, **Google Vertex AI**, or **Microsoft Foundry** (accepting feature lag and self-hosting the `Agent SDK` or Messages API loop). `Claude Managed Agents` is GA on the first-party Anthropic API (public preview on Amazon Bedrock, unavailable on Vertex AI and Foundry). Microsoft Foundry returns HTTP `400` on `Dynamic Filtering`, `Agent Skills`, `Programmatic Tool Calling`, and `Files API`.

---

## Domain 2: Claude Models, Prompting, and Context Engineering (`13%` · ~8 Scored Items)

- **Model Tier Selection (`D2.1`):** Route simple classification/triage to Haiku, balanced production workloads to Sonnet, and complex multi-step synthesis to Opus; never upgrade the entire pipeline to Opus when retrieval or schema design is the real bottleneck.
- **System Prompt Diagnosis (`D2.2`):** Fix inconsistent output by specifying explicit boundaries, abstention rules, and XML/JSON structure—without over-constraining legitimate domain variation.
- **Prompting & Structured Output (`D2.3`):** Use `output_config={"format": ...}` (or `.parse()` with Pydantic) on the first call rather than adding a second `LLM` call to reformat prose. Remember that Structured Outputs and Citations cannot be enabled together, and assistant prefill returns HTTP `400` on `4.6+`.
- **Token Economics & Cache Breakpoints (`D2.4`–`D2.5`):** Order prompt prefixes strictly from most static to most dynamic (`Tools`, then `System`, then `Skills`, then `Messages`). Verify prefix length meets model-tier floors: **`512`** (`5.2`/`5.5`), **`1,024`** (`sonnet-4-6`/`4-8`/`5`), **`2,048`** (`opus-4-7`), and **`4,096`** (`opus-4-5`/`4-6`, `haiku-4-5`). Never mutate `tool_choice`, `effort`, or `citations` mid-session if you want cache hits.
- **Reasoning Effort & Context Lifecycle (`D2.6`):** On Claude `4.7+` and `5.x`, `budget_tokens` returns HTTP `400`; use `thinking={"type": "adaptive"}` with `output_config={"effort": ...}`. For long-running sessions, choose `compact-2026-01-12` (threshold-triggered, incompatible with `context-management-2025-06-27`) or `compact-2026-09-04` (on-demand), and pin exact **Case Facts** outside compaction summaries.

---

## Domain 3: Integration (`21%` · ~13 Scored Items — Highest Weight)

- **Least-Privilege Tools (`D3.1`):** Scope each subagent to `4–5` focused tools, separate read and write endpoints, set `strict: true` (`additionalProperties: false`), and return `isError: false` for `0` valid search hits (`isError: true` for real failures). Remember `MCP` uses `isError` while the Messages API uses `is_error`, and extended/adaptive thinking only permits `tool_choice` `"auto"` or `"none"`.
- **AuthN & AuthZ Posture (`D3.2`):** Keep credentials out of prompts and tool descriptions. Use short-lived `OAuth 2.1` tokens with `RFC 8707` audience binding (and `RFC 9207` issuer validation), enforce per-caller `RBAC`/`ABAC` inside the downstream tool server, and validate `Origin` headers on Streamable HTTP `MCP` servers.
- **Binding Performance Constraint (`D3.3`) & Retrieval (`D3.5`):** Use **Full-Corpus Context with Prompt Caching** when static corpora fit within `<= 60%` of the window; use **Pre-Built Hybrid RAG** (combining `BM25`, dense embeddings, cross-encoder reranking, Contextual Retrieval, and explicit abstention) for `1M+`-token corpora or strict latency `SLA`s; and use **Agentic Search** with a `max_steps` cap for dynamic multi-hop corpora.
- **Instrumentation (`D3.4`) & Connection Mechanisms (`D3.6`):** Propagate `OpenTelemetry` (`OTel`) trace IDs across orchestrator, subagents, and `MCP` servers (noting `anthropic>=2.0` ships built-in `OTel` tracing). Choose direct API/CLI for single-app simplicity, `MCPServer` (`mcp>=2.0.0`, `streamable_http_client`) for shared multi-client tool governance, and Agent-to-Agent (`A2A`) handoffs for autonomous remote agents.
- **Progressive Discovery (`D3.7`) & Reliability Controls (`D3.8`):** Load compact tool/Skill indexes upfront and fetch full schemas on demand. Handle `429`/`529` surges with exponential backoff with jitter, and enforce **deterministic idempotency keys** on side-effecting tool endpoints (`/v1/messages` does not support `Idempotency-Key`).

---

## Domain 4: Evaluation, Testing, and Optimization (`17%` · ~10 Scored Items)

- **Evaluation Coverage & Business Derivation (`D4.1`–`D4.2`):** Cover all six dimensions (accuracy, groundedness, latency, cost, safety, security) and derive release gates directly from business outcomes using deterministic code graders, calibrated LLM-as-judge rubrics, and human `SME` review.
- **LLM-as-Judge Bias (`D4.3`):** Mitigate **position bias** by randomizing `A`/`B` order, **verbosity bias** with length-neutral rubrics, **self-preference** by using a distinct or pinned judge family, and **judge drift** by calibrating against human-labeled golden sets.
- **Experimental Design (`D4.4`):** Run **paired multi-trial evaluations** (`pass@k` / `pass^k`) across representative cases to separate true configuration effects from run-to-run variance within budget.
- **Root-Cause Isolation (`D4.5`):** Isolate failures systematically from logs and traces across five buckets: **Prompt Failure**, **Retrieval Failure**, **Hallucination**, **Tool/Subagent Error**, and **Model Mismatch**.
- **Cost/Latency Optimization (`D4.6`) & Model Migration (`D4.7`):** Target the dominant driver (cache hit rate, input bloat, unnecessary Opus calls) without breaching the quality floor. Manage deprecations (`claude-sonnet-4-5-20250929` retired `2026-11-30`; `claude-opus-4-5-20251101` retiring `2027-01-22`) by pinning snapshots, running regression evals on the candidate version, re-tuning prompts, and re-baselining thresholds.

---

## Domain 5: Governance, Safety, and Risk Management (`16%` · ~10 Scored Items)

- **Guardrail Placement (`D5.1`):** Place deterministic filters where they block misuse paths without degrading legitimate traffic; avoid blanket keyword blocks that break valid domain queries.
- **Prompt Injection Controls (`D5.2`):** Treat retrieved `RAG` chunks, `MCP` tool results, and third-party Skills as untrusted data—delimit untrusted blocks, enforce least-privilege tool scopes, validate tool parameters deterministically, and sanitize outputs (blocking Markdown image exfiltration).
- **Risk Ranking (`D5.3`) & HITL Checkpoints (`D5.4`):** Rank risks by exposure (likelihood × blast radius) across attack surface, failure modes, token/quota exhaustion, and supply-chain dependencies. Place synchronous `HITL` gates **strictly** on irreversible or high-stakes actions.
- **Compliance Controls (`D5.5`) & Bias Mitigation (`D5.6`):** Pair cloud-region residency, `ZDR`, `PII` detection/redaction, immutable audit logs, and tenant isolation to evidence compliance obligations. Distinguish **data bias**, **prompt-framing bias**, and **evaluation-design bias** before selecting a fix.

---

## Domain 6: Stakeholder Communication and Lifecycle Management (`7%` · ~4 Scored Items)

- **Unsupportable Commitments (`D6.1`):** Push back immediately on impossible `SLA`s (e.g., `"100% accuracy"` or `"zero hallucinations at 300 ms"`). Replace them with measurable targets (retrieval recall, abstention rate, `p95` latency tiers, and `HITL` escalation thresholds).
- **Architecture Decision Records (`D6.2`):** Document the binding constraint, rejected alternatives, explicit trade-offs, and **residual risk** honestly without overstating certainty about probabilistic model behavior.
- **Operational Handoff (`D6.3`):** Ensure runbooks include escalation paths, rollback/fallback triggers, model deprecation schedules, quota/cache-hit alerts, and ownership boundaries before production cutover.

---

## Domain 7: Developer Productivity and Operational Enablement (`8%` · ~5 Scored Items)

- **Packaging & Distribution (`D7.1`):** Package proven team workflows (skills, hooks, subagents, commands, `.mcp.json` with `${ENV_VAR}` expansion) as **versioned plugins** distributed via a marketplace, while enforcing security boundaries centrally through **managed settings**.
- **Agent SDK & Claude Code Configuration (`D7.2`):** Know all six permission modes (`default`, `acceptEdits`, `plan`, `auto`, `dontAsk`, `bypassPermissions`). Use **`dontAsk`** with explicit allowlists in unattended `CI` (`-p` headless mode), use `context: fork` in `SKILL.md` for noisy log/test skills, and keep personal overrides in `~/.claude.json`.
- **Accountability (`D7.3`):** Preserve human ownership of AI-generated code through mandatory human `PR` review, automated test/security gates, and **fresh-context reviewer instances** rather than same-chat self-review.
