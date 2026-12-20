# 🎯 `CCDV-P v1.0` Exam Distractors & Look-Alike Pairs

Real **Claude Certified Developer – Professional (`CCDV-P`)** questions rarely test whether you recognize a product name. Instead, they test whether you can **separate two nearly identical production mechanisms** under layered operational constraints such as Zero Data Retention (`ZDR`), cloud parity, Service Level Objectives (`SLOs`), evaluation reliability, and fleet safety. Use this sheet to eliminate tempting distractors in under 10 seconds.

---

## 1. High-Risk Look-Alike Pairs (All 8 Domains)

### Domain 1: Advanced Agent Architecture and Orchestration (`17%`)
| Look-Alike Pair | Exact Exam Difference |
|---|---|
| **Deterministic Workflow vs. Bounded Agent** | Compile predictable high-frequency paths (for example, `92%` of invoices following 4 fixed steps) into a **deterministic workflow** where Python controls step order. Reserve a **bounded autonomous agent** (`max_turns` cap) only for genuinely open-ended exceptions. |
| **Hub-and-Spoke vs. Peer-to-Peer Mesh** | Use a **hub-and-spoke supervisor/worker hierarchy** where isolated workers start with empty memory (`[]`) and return typed contracts. Avoid peer-to-peer mesh chatter because it causes exponential token growth and untraceable circular delegation. |
| **Durable Checkpoint vs. SDK Retry (`max_retries`)** | SDK retries (`max_retries`) only survive brief HTTP blips inside one living process. A **durable checkpoint** (Write-Ahead Log, PostgreSQL, or Temporal) persists step state to disk so long-running workflows resume after pod restarts or timeouts without re-running completed workers. |
| **`model_id` Pinning vs. Blind Rollout** | Store both `model_id` and `harness_version` inside every durable checkpoint. Blindly resuming a `claude-sonnet-4-6` checkpoint containing `budget_tokens` on `claude-sonnet-5-5` crashes with `HTTP 400` unless you pin the version or normalize payloads at the gateway. |
| **Cache-Safe Delta Turn vs. System Prompt Edit** | Updating the `system` prompt or reordering `tools` mid-conversation invalidates the entire **`Tools -> System -> Messages`** prefix cache. Append newly discovered rules as a new `user` or `tool` message turn instead. |
| **`compact-2026-01-12` vs. `compact-2026-09-04`** | Threshold compaction (`compact-2026-01-12`) is **API-incompatible** with `clear_tool_uses_20250919` (`HTTP 400`). Use on-demand compaction (`compact-2026-09-04`) whenever you combine compaction with tool-output pruning. |
| **Cross-Session Memory vs. Longer Context** | Raising `max_tokens` or stuffing old transcripts into `system` fails across separate days and wastes input tokens. Use persistent cross-session memory (`memory_20250818` or an external store) to recall user preferences across sessions. |

### Domain 2: Production Integration, Reliability, and Knowledge Grounding (`20%`)
| Look-Alike Pair | Exact Exam Difference |
|---|---|
| **`429 rate_limit_error` vs. `429 enforced_spend_limit_reached`** | `rate_limit_error` is a transient capacity limit, so you should **retry with exponential backoff and full jitter**. By contrast, `enforced_spend_limit_reached` is a hard monthly billing cap, so you must **never retry**—trip a circuit breaker and alert the billing owner. |
| **`stop_reason="max_tokens"` vs. `stop_reason="refusal"`** | Neither should be retried identically. On `max_tokens`, raise the output budget or chunk the work; on `refusal`, route to a safety-handling fallback and log the event. |
| **Mid-Stream SSE `529` vs. `HTTP 200 OK`** | Server-Sent Events (`SSE`) streams return `HTTP 200 OK` as soon as the stream opens. Always inspect the **terminal SSE event (`message_stop`)** and error events so a mid-stream `overloaded_error` (`529`) is caught and retried rather than parsed as a finished reply. |
| **Anthropic `1P` API vs. Bedrock vs. Vertex AI vs. Microsoft Foundry** | **Claude Managed Agents (`managed-agents-2026-04-01`)** is generally available on the first-party API and in Public Preview on Amazon Bedrock, while remaining **unavailable on Google Vertex AI and Microsoft Foundry**. **Microsoft Foundry** also rejects the **Files API**, **Agent Skills**, **dynamic filtering**, and **programmatic tool calling** with **`HTTP 400`**. |
| **`Idempotency-Key` on API vs. Tool Gateway** | `POST /v1/messages` does **not** support an `Idempotency-Key` header for deduplicating business mutations. Enforce idempotency keys inside your **tool gateway or downstream service** before executing side effects. |
| **Agentic Search vs. Hybrid RAG** | Choose **agentic search** for small or fast-changing codebases and exploratory multi-hop lookups where indexing lag hurts. Choose **Hybrid Retrieval-Augmented Generation (`RAG`)** (`BM25` + vector embeddings + reranking + pre-filter Access Control Lists (`ACLs`)) for massive, permissioned enterprise corpora. |
| **Full Re-Run vs. Failed `custom_id` Retry (Batch API)** | When 20 items fail inside a 50,000-item Message Batches job, **re-submit only the failed `custom_id`s**. A `custom_id` is strictly a correlation label, not a live tool trigger. |

### Domain 3: Observability and Production Monitoring (`12%`)
| Look-Alike Pair | Exact Exam Difference |
|---|---|
| **Built-In OTel (`anthropic>=2.14.0`) vs. Contrib Auto-Instrumentation** | The `anthropic>=2.0` SDK ships built-in OpenTelemetry (`OTel`) tracing by default. Stacking `opentelemetry-instrumentation-genai-anthropic` on top of it emits **duplicate spans** and doubles collector volume—disable one source. |
| **`NO_CONTENT` Mode vs. Full Prompt Logging (`ZDR`)** | Under Zero Data Retention (`ZDR`), configure OTel GenAI `v0.1.0` in **`NO_CONTENT` mode** so `gen_ai.input.messages` and `gen_ai.output.messages` never leave the privacy boundary, while retaining `gen_ai.request.id`, token counts, cache hits, latency, and `stop_reason`. |
| **Multi-Window Burn-Rate Alerts vs. Static Thresholds** | A single static error-rate spike generates noisy false pages during brief bursts. **Multi-window burn-rate alerts** compare fast and slow windows against your error budget so you page on-call engineers only when sustained impact threatens the `SLO`. |
| **Individual Trace Inspection vs. Failure-Cohort Analysis** | Reading three random traces misses systemic failures affecting 5% of enterprise traffic. Use **tail-based sampling, aggregation, and cohort slicing** (by tenant, model, tool, and document type) to surface hidden regressions. |

### Domain 4: Advanced Debugging and Incident Response (`10%`)
| Look-Alike Pair | Exact Exam Difference |
|---|---|
| **Prompt Rewrite vs. Boundary Isolation** | Do not rewrite prompts first when accuracy drops. Isolate the fault across the **model output, agent harness, tool/retriever layer, and data/state boundary** first (for example, checking whether the retriever returned `top_k=0` or a tool timed out). |
| **Hotfix Only vs. Regression Eval Loop** | Resolving an incident without locking in a test invites repeat outages. Every postmortem should convert the production failure trace into a **permanent golden-set regression test** plus a monitoring alert. |
| **Conflicting Sources: Show Both vs. Average** | When two authoritative sources disagree (for example, `$1.2B` and `$1.4B`), **never average them into `$1.3B`**. Present both figures side-by-side with dates and source citations, and disclose the conflict explicitly. |
| **Empty Valid Result vs. API Timeout** | Returning `[]` silently on a tool timeout hides missing data and encourages hallucinations. Emit `isError: true` (MCP) or `is_error: true` (Messages API) together with a clear **Coverage Note** stating the data source was unreachable. |

### Domain 5: Evaluation Engineering and Quality Assurance (`12%`)
| Look-Alike Pair | Exact Exam Difference |
|---|---|
| **`pass@k` vs. `pass^k`** | `pass@k` measures whether **at least one** of `k` attempts succeeds (useful when a human picks the best draft). `pass^k` measures whether **all `k`** attempts succeed (required for automated production reliability). |
| **Pairwise Position Bias vs. Symmetric Swap** | An uncalibrated pairwise Large Language Model (`LLM`)-as-judge often favors the first slot (`first_slot_win_rate` skewed away from `0.50`). Always **randomize or swap `(A, B)` and `(B, A)` pairs** and withhold Continuous Integration (`CI`) gating authority until **Cohen's kappa (`κ`) is `>= 0.70`** against human labels. |
| **Overall Accuracy vs. Stratified Cohort Audit** | A `98%` global accuracy score can hide a `40%` failure rate on a rare document type (Simpson's Paradox). Maintain **5–10% stratified human audits** broken down by cohort and tenant. |
| **Model Self-Confidence vs. Calibrated Eval** | Asking Claude `"How confident are you?"` and filtering `< 85%` is unreliable because models are poorly calibrated self-judges. Use deterministic checks, citation verification, and calibrated human-anchored evaluations instead. |

### Domain 6: Cost and Latency Optimization at Scale (`8%`)
| Look-Alike Pair | Exact Exam Difference |
|---|---|
| **`TTFT` vs. Total Latency** | **Time-to-First-Token (`TTFT`)** measures responsiveness before the user sees text (improved by streaming, cache reads, and lower effort). **Total latency** covers the entire response including tool calls and output generation (improved by parallel tool execution and concise outputs). |
| **Prompt-Cache Minimum Token Floors** | Prefixes shorter than the model's minimum token floor are **never cached**: **`512`** (`5.2`/`5.5`), **`1,024`** (`sonnet-4-6`/`4.8`/`sonnet-5`), **`2,048`** (`opus-4-7`), and **`4,096`** (`opus-4-5`/`4-6`/`haiku-4-5`). |
| **`claude-haiku-5-5` `<=100K` vs. `>100K`** | Crossing `100K` input tokens on `claude-haiku-5-5` triggers a **`5x` input price cliff**. Trim/compact context below `100K` or route oversized prompts to `claude-sonnet-5-5`. |
| **Message Batches (`50%` Off) vs. Realtime SLA** | Use the Batch API only for **latency-tolerant bulk jobs** (`24`-hour window, `29`-day retention, **no `ZDR`**). Never use Batch API for interactive chat or blocking pull-request gates. |

### Domain 7: Runtime Guardrails and Production Security (`11%`)
| Look-Alike Pair | Exact Exam Difference |
|---|---|
| **Prompt Warning vs. Deterministic Exfiltration Gate** | Whenever **private data access + untrusted input + external communication** coexist (the **exfiltration triad**), prompt warnings cannot stop indirect injection. Enforce **deterministic controls outside the model**: recipient allowlisting, tenant-scoped data access, and Human-in-the-Loop (`HITL`) approval gates. |
| **Static API Keys vs. Workload Identity Federation** | Static long-lived API keys create rotation risk and blast radius. Prefer **workload identity federation**, short-lived scoped tokens, and secret managers with audit logging of security-relevant actions. |
| **MCP `ToolAnnotations` vs. `PreToolUse` Hooks** | `ToolAnnotations` (`readOnlyHint`, `destructiveHint`) are **untrusted advisory hints** for user interfaces, never a security boundary. Enforce policy deterministically inside `PreToolUse` hooks (`on_failure="block"`) and isolated sandboxes. |
| **OAuth 2.1 + Schema Hash Pinning vs. Unauthenticated HTTP** | Remote Model Context Protocol (`MCP`) servers using `streamable_http_client` require **OAuth 2.1 (`RFC 8707`/`9207`)**, **`Origin` header validation**, and **tool-schema hash pinning** to defend against Server-Side Request Forgery (`SSRF`), token theft, and rug-pull tool poisoning. |

### Domain 8: Agent Fleet Operations for Software Delivery (`10%`)
| Look-Alike Pair | Exact Exam Difference |
|---|---|
| **Shared Working Directory vs. `git --worktree`** | Running parallel coding agents in one directory causes destructive file overwrites and mixed diffs. Give every parallel agent its own **isolated `git --worktree`**, plus a pre-merge file-overlap and test gate. |
| **Shadow Mode vs. Day-One Hard Merge Gate** | Enabling an uncalibrated AI code reviewer as a blocking merge gate floods teams with false positives and alert fatigue. Roll it out in **shadow mode** first, measure agreement against human reviewers, and promote to gating only after calibration. |
| **Same-Chat Self-Review vs. Fresh Reviewer Instance** | Asking the same agent session to review the code it just wrote introduces confirmation bias. Send the diff and failing test output to a **fresh reviewer instance** with isolated context. |
| **`managed-settings.json` vs. Project `.mcp.json`** | Enterprise **managed settings and policies** override project-level and user-level settings (`deny > ask > allow`) and enforce org-wide MCP allowlists. Team-shared MCP configs live in committed `.mcp.json` using `${ENV_VAR}` expansion, while personal servers stay in `~/.claude.json`. |

---

## 2. Incompatible Parameter & HTTP Error Matrix (Instant Elimination)

| Error / Signal | Root Cause | Production Fix |
|---|---|---|
| **`HTTP 400`** (`compact-2026-01-12` + `context-management-2025-06-27`) | Threshold compaction cannot be combined with `clear_tool_uses_20250919` on one request. | Pick one strategy, or pair tool pruning with on-demand **`compact-2026-09-04`**. |
| **`HTTP 400`** (`output_config.format` + `citations`) | Strict structured output schema conflicts with the Citations API in a single call. | Split into a **2-step pipeline**: extract grounded facts with `citations` first, then format JSON. |
| **`HTTP 400`** (`budget_tokens` / `temperature` / `top_p` / `top_k`) | Legacy parameters are rejected on `4.7+`/`5.x` (and when thinking is active). | Remove sampling flags and use `thinking={"type": "adaptive"}` with `output_config={"effort": ...}`. |
| **`HTTP 400`** (Assistant prefill `"{"`) | Assistant message prefill was removed on `4.6+` and `5.x`. | Remove the trailing assistant turn and enforce structure with `output_config.format` / `.parse()`. |
| **`HTTP 400`** (Thinking + forced `tool_choice`) | Setting `tool_choice` to `"any"` or a named tool is invalid when thinking is enabled. | Use `"auto"` or `"none"`, or separate reasoning from forced extraction across two calls. |
| **`HTTP 400`** (Microsoft Foundry) | Foundry rejects Files API, Agent Skills, dynamic filtering, and programmatic tool calling. | Route by **capability parity** or strip unsupported features (e.g., send inline document bytes). |
| **`HTTP 404 not_found_error`** | Target pinned model ID is retired (e.g., `claude-sonnet-4-5-20250929` retired `2026-11-30`). | Normalize payload and migrate to an active `5.x` snapshot validated on your golden set. |
| **`HTTP 429 enforced_spend_limit_reached`** | Hard organization spend cap hit—*not* a transient rate limit. | Trip circuit breaker immediately, **do not retry**, and alert billing. |

---

## 3. Red-Flag Phrases (Cross Out Immediately)

If an exam option contains any phrase below, eliminate it immediately unless the stem explicitly describes an anti-pattern to identify:

| Red-Flag Phrase in an Option | Domain | Why It Is Wrong |
|---|---|---|
| *"Add `Idempotency-Key` header to `POST /v1/messages`"* | `D2` | The Messages API does not support `Idempotency-Key`; deduplicate side effects in your tool gateway. |
| *"Retry `429 enforced_spend_limit_reached` with longer backoff"* | `D2`, `D4` | Retrying a hard billing cap wastes requests and never succeeds until quota increases. |
| *"Strengthen the system prompt to block prompt injection / exfiltration"* | `D7` | Prompts are probabilistic and cannot enforce security invariants against untrusted inputs. |
| *"Fail over Managed Agents / Files API unchanged to Vertex AI or Foundry"* | `D1`, `D2` | Managed Agents is unavailable on Vertex/Foundry; Foundry rejects Files API with `HTTP 400`. |
| *"Enable `opentelemetry-instrumentation-genai-anthropic` alongside default `anthropic>=2.14.0` tracing"* | `D3` | Both emit spans by default, creating duplicate traces and doubled ingestion costs. |
| *"Log full `gen_ai.input.messages` under `ZDR` for easier debugging"* | `D3`, `D7` | Violates Zero Data Retention; use `NO_CONTENT` capture mode instead. |
| *"Switch an uncalibrated pairwise judge to hard CI gating immediately"* | `D5` | Without swapping slot order and verifying Cohen's `κ >= 0.70`, gates ship biased regressions. |
| *"Ask Claude for a confidence score `< 85%` to filter hallucinations"* | `D5`, `D2` | Uncalibrated self-reported confidence scores correlate poorly with actual correctness. |
| *"Average conflicting source numbers (`$1.2B` and `$1.4B` -> `$1.3B`)"* | `D2`, `D4` | Fabricates an unsupported fact; present both values with dates and source citations. |
| *"Return `[]` silently on tool timeout to avoid crashing the agent"* | `D4`, `D2` | Masks outages as empty truth; return `isError: true` with an explicit Coverage Note. |
| *"Re-submit all 50,000 Batch API items when 20 fail"* | `D2`, `D6` | Wastes `99.96%` of batch spend; re-run only the failed `custom_id` items. |
| *"Run parallel coding agents in one shared directory with hard day-one AI merge gates"* | `D8` | Causes file clobbering and false-positive blocking; use `--worktree` and shadow mode first. |
