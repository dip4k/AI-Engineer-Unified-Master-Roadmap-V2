# 🚀 `CCDV-P` Pre-Exam Refresher (15–30 Minute Rapid Review)

> 🎯 **Before You Sit the Exam:** Read this 15–30 minute rapid drill alongside [Exam-Distractors-and-Lookalikes.md](../Cheat-Sheets/Exam-Distractors-and-Lookalikes.md) right before your Pearson VUE / OnVUE session. For full code, config, telemetry, and governance patterns, see [CCDV-P-Complete-Exam-Refresher.md](./CCDV-P-Complete-Exam-Refresher.md).

---

## ⚡ 1. Ten-Second Decision Rules

1. **🔄 Retry vs. Branch (`D2` / `D4`):** Never put every error into one backoff loop. Retry `429 rate_limit_error` and `529 overloaded_error` with jitter, trip a circuit breaker on `enforced_spend_limit_reached`, raise budget or chunk on `max_tokens`, and route `refusal` to a safety path.
2. **🤖 Workflow vs. Agent (`D1`):** When 90%+ of production traces follow a fixed step sequence, compile the happy path into a **deterministic workflow** and route only rare exceptions to a bounded agent (`max_turns`).
3. **💾 Crash Recovery (`D1`):** SDK `max_retries` cannot survive pod restarts. Persist step-level **durable checkpoints** storing `model_id` and `harness_version`, and pair mutating tools with gateway **idempotency keys**.
4. **🧱 Cache-Safe Updates (`D1` / `D6`):** Keep **`Tools -> System -> Messages`** immutable and `output_config.effort` constant; append mid-session rule changes as new `user` or `tool` messages instead of editing `system`.
5. **☁️ Cloud Failover (`D2`):** Never fail over blindly. **Microsoft Foundry** rejects Files API, Agent Skills, dynamic filtering, and programmatic tool calling (`HTTP 400`); **Claude Managed Agents** is unavailable on **Vertex AI and Foundry** (Public Preview on Amazon Bedrock AgentCore).
6. **📡 ZDR Observability (`D3`):** Run **one** OpenTelemetry (`OTel`) source (`anthropic>=2.14.0` already ships built-in tracing) and keep **`NO_CONTENT` mode** so prompt/completion bodies never leave the Zero Data Retention (`ZDR`) boundary.
7. **⚖️ LLM-as-Judge Gate (`D5`):** Always swap `(A, B)` and `(B, A)` candidate positions and verify **Cohen's kappa (`κ >= 0.70`)** against human labels before granting Continuous Integration (`CI`) or release-gating authority.
8. **🔒 Exfiltration Triad (`D7`):** When private data, untrusted input, and external communication coexist, prompt warnings fail. Enforce **recipient allowlisting, tenant scoping, and Human-in-the-Loop (`HITL`) approval** deterministically outside the model.
9. **🚢 Parallel Coding Agents (`D8`):** Isolate every parallel agent in its own **`git --worktree`**, check cross-worktree file overlaps before merge, and deploy AI code review in **shadow mode** before enabling hard merge gates.
10. **💰 Latency & Cost Cliffs (`D6`):** Separate Time-to-First-Token (`TTFT`) from total latency, enforce the 4 prompt-cache floors (`512` / `1,024` / `2,048` / `4,096`), and keep `claude-haiku-5-5` prompts at or below `100K` tokens to avoid the `5x` price cliff.

---

## 🧠 2. Rapid-Fire Flashcards (Cover the Right Column & Test Yourself)

| 💬 Prompt / Exam Clue | 🎯 Instant Professional Answer |
|---|---|
| *Traces mix `429`, `max_tokens`, and `refusal` inside one retry loop.* | **Branch on stop condition:** back off `429`/`529` rate limits, raise budget or chunk on `max_tokens`, and route `refusal` to a safety path. |
| *`HTTP 429` returns `error_code="enforced_spend_limit_reached"`.* | **Hard billing cap, not a rate limit:** trip the circuit breaker immediately, **never retry**, and alert billing. |
| *Mid-stream SSE `overloaded_error` (`529`) arrives after `HTTP 200 OK`.* | Inspect the **terminal SSE event (`message_stop`)** before parsing; discard partial output and retry `529` with backoff. |
| *Can `POST /v1/messages` deduplicate mutations via `Idempotency-Key`?* | **No**—enforce idempotency keys inside your **tool gateway or downstream service**, not on `/v1/messages`. |
| *Which compaction pair returns `HTTP 400` if combined?* | **`compact-2026-01-12` + `clear_tool_uses_20250919`**—use on-demand **`compact-2026-09-04`** instead when pruning tools. |
| *Which structured-output combo returns `HTTP 400`?* | **`output_config.format` + Citations API**—split into a two-step cite-first, extract-JSON-second pipeline. |
| *What happens if you pass `budget_tokens` or `temperature` to `5.x`?* | **`HTTP 400`**—use `thinking={"type": "adaptive"}` paired with `output_config={"effort": ...}`. |
| *Where is `Claude Managed Agents` supported across clouds?* | **GA on Anthropic `1P` API**, **Public Preview on Amazon Bedrock (AgentCore)**, **unavailable on Vertex AI and Microsoft Foundry**. |
| *Why did `anthropic>=2.14.0` + contrib OTel double collector volume?* | `anthropic>=2.0` has **built-in OTel tracing by default**—disable one instrumentation source. |
| *Which fields stay allowed in OTel under `ZDR` (`NO_CONTENT`)?* | `gen_ai.request.id`, token counts, cache hit/miss counts, latency, and `stop_reason` (never `input.messages` / `output.messages`). |
| *Why do multi-window burn-rate alerts beat static error thresholds?* | They correlate fast and slow windows against your error budget, paging only on sustained `SLO` burn rather than brief spikes. |
| *What do you check when a pairwise judge favors slot 1?* | **Swap `(A, B)`/`(B, A)` pairs**, measure **Cohen's `κ >= 0.70`**, and withhold gating authority until calibrated. |
| *When should you optimize `pass^k` instead of `pass@k`?* | Use **`pass^k`** for **unattended production reliability** (all `k` runs must succeed); use `pass@k` when a human selects one winner. |
| *What is the `claude-haiku-5-5` pricing cliff?* | Crossing **`100K` input tokens** triggers a **`5x` input price jump**—compact context or route larger inputs to `claude-sonnet-5-5`. |
| *What are the 4 exact prompt-caching minimum token floors?* | **`512`** (`5.2`/`5.5`), **`1,024`** (`sonnet-4-6`/`4.8`/`sonnet-5`), **`2,048`** (`opus-4-7`), **`4,096`** (`opus-4-5`/`4-6`/`haiku-4-5`). |
| *Why must Batch API never be used for `ZDR` or live chat?* | Batch API has a **24-hour window**, **29-day retention**, and **does not support `ZDR`**. |
| *20 of 50,000 Batch API items failed. What do you re-submit?* | Re-submit **only the 20 failed `custom_id` items**, never the entire 50,000-item batch. |
| *Two authoritative RAG sources disagree (`$1.2B` vs. `$1.4B`). What next?* | **Show both values side-by-side** with dates and citations—never average them into `$1.3B`. |
| *A search tool finds 0 matches vs. times out. How is `isError` set?* | `0` valid matches returns **`isError: false`** (empty set); a timeout returns **`isError: true`** plus a Coverage Note. |
| *What replaces `FastMCP` and `streamablehttp_client` in `mcp>=2.0.0`?* | **`MCPServer`** (`from mcp.server import MCPServer`) and **`streamable_http_client`** with OAuth 2.1 (`RFC 8707`/`9207`) + `Origin` check. |
| *How do you secure an agent with CRM access, tickets, and email?* | Break the **exfiltration triad** deterministically with recipient allowlisting, tenant scoping, and `HITL` approval. |
| *Why use workload identity federation instead of static API keys?* | Eliminates long-lived shared secrets, provides short-lived scoped credentials, and ties actions to auditable workload identities. |
| *How do you keep parallel coding agents from clobbering files?* | Give each agent an **isolated `git --worktree`** and enforce a pre-merge file-overlap and test gate. |
| *Why start AI code review in shadow mode?* | To measure precision and recall against human reviewers without causing noisy false-positive pull-request blocks. |
| *Which config wins in enterprise Claude Code deployments?* | **`managed-settings.json`** overrides project and user settings (`deny > ask > allow`) and enforces MCP allowlists. |

---

## ⏱️ 3. Domain-Weight Pacing Cues (`120`-Minute / `70`-Item Live Exam)

The exam contains **70 items** (`60` scored + `10` unidentified unscored pretest) with a **`720`** passing scaled score (`100–1,000` scale). Plan roughly **90 seconds per item** (`~105 minutes` for your first pass), leaving **15 minutes** at the end to verify flagged scenarios and multiple-response items.

| Domain | Weight | Items (~70) | Time Budget | 🔍 Pacing & Triage Focus |
|---|---:|---:|---:|---|
| 🌐 **D2:** Production Integration, Reliability & Grounding | `20%` | `~14` | `~21 min` | **Highest weight:** stop-condition branching, cloud parity (`Foundry`/`Bedrock`/`Vertex`), remote MCP, and Hybrid RAG. |
| 🤖 **D1:** Advanced Agent Architecture & Orchestration | `17%` | `~12` | `~18 min` | Hub-and-spoke isolation, durable checkpoints (`model_id`), workflow compilation, and cache-safe updates. |
| 📡 **D3:** Observability & Production Monitoring | `12%` | `~8` | `~13 min` | Single OTel source, `NO_CONTENT` under `ZDR`, multi-window burn-rate alerts, and cohort trace analysis. |
| 🧪 **D5:** Evaluation Engineering & QA | `12%` | `~8` | `~13 min` | Swap `(A, B)`/`(B, A)` pairs, Cohen's `κ >= 0.70`, `pass^k` vs. `pass@k`, and stratified cohort audits. |
| 🔒 **D7:** Runtime Guardrails & Production Security | `11%` | `~8` | `~12 min` | Deterministic exfiltration-triad controls, workload identity federation, OWASP/NIST, and schema hash pinning. |
| 🩺 **D4:** Advanced Debugging & Incident Response | `10%` | `~7` | `~10 min` | Boundary isolation (model vs. harness vs. tool vs. data), SSE terminal checks, and postmortem regression evals. |
| 🚢 **D8:** Agent Fleet Operations for Software Delivery | `10%` | `~7` | `~10 min` | Isolated `git --worktree`, shadow-mode AI review, fresh reviewer context, and `managed-settings.json`. |
| 💰 **D6:** Cost & Latency Optimization at Scale | `8%` | `~6` | `~8 min` | Cache token floors, Haiku 5.5 `100K` cliff, `TTFT` vs. total latency, parallel tool calls, and Batch economics. |
| 🔄 **Review Buffer** | — | Flagged | `~15 min` | Re-read every multiple-response stem to verify exact selection counts and leave **zero blanks**. |

---

## 🗣️ 4. Teach-Back Prompts (Explain in 60 Seconds Without Notes)

If you can explain each mechanism below aloud in plain English, you are ready for the toughest multi-constraint `CCDV-P` stems:

1. **Stop-Condition Branching & Cloud Parity (`D2` / `D4`):** Explain why `429 enforced_spend_limit_reached`, `stop_reason="max_tokens"`, `stop_reason="refusal"`, and a mid-stream SSE `529` each require a separate code path—and why blind failover to Microsoft Foundry triggers deterministic `HTTP 400` errors.
2. **Cache Immutability & Compaction (`D1` / `D6`):** Explain how the `Tools -> System -> Messages` prefix interacts with dynamic timestamps, why `compact-2026-01-12` cannot be combined with `clear_tool_uses_20250919`, and how cache minimums (`512` / `1,024` / `2,048` / `4,096`) plus Haiku's `100K` cliff shape cost modeling.
3. **OTel Single-Source Tracing & `ZDR` (`D3`):** Explain why stacking `opentelemetry-instrumentation-genai-anthropic` on `anthropic>=2.14.0` duplicates spans, how `NO_CONTENT` protects `ZDR`, and why multi-window burn-rate alerts outperform single-window thresholds.
4. **Judge Calibration & Consistency (`D5`):** Explain how to detect and remove pairwise position bias, why `κ >= 0.70` must be re-verified after upgrading the judge model, and when `pass^k` matters more than `pass@k`.
5. **Exfiltration Triad & Fleet Safety (`D7` / `D8`):** Explain the three legs of the exfiltration triad, why prompt wording cannot stop it, and how `git --worktree`, overlap gates, shadow-mode AI review, and `managed-settings.json` protect a fleet of coding agents.

---

## ✅ 5. Exam-Day 60-Second Triage Checklist & Symptom Lookup

- 🔍 **Step 1 — Underline the Binding Constraint:** Spot **`ZDR`**, **`Foundry` / `Vertex` / `Bedrock`**, **`SLO` / latency**, **`audit trail`**, or **`must never execute`**. One constraint typically removes 2–3 distractors immediately.
- 🚫 **Step 2 — Run Red-Flag Elimination:** Cross out options that retry `400` or `enforced_spend_limit_reached`, use prompts as security boundaries, enable `compact-2026-01-12` with `clear_tool_uses_20250919`, log full prompts under `ZDR`, or gate CI on an uncalibrated judge.
- ✌️ **Step 3 — Verify Multi-Response Counts:** Confirm you picked the exact number of required options and that they complement rather than contradict each other.

### 🩺 30-Second Symptom → Root Cause → Exam Fix

| Production Symptom | Root Cause | Instant Exam Fix |
|---|---|---|
| **3x cost spike during `429`/`max_tokens` outage** | Single retry loop treats all failures as transient | **Branch on stop condition**; never retry `enforced_spend_limit_reached` or `max_tokens` |
| **In-flight resumed agents crash with `HTTP 400`** | Checkpoint carries `budget_tokens` onto `5.x` model | Store `model_id` in checkpoints and normalize to **`adaptive` thinking + `effort`** |
| **Cache hit rate drops from `80%` to `4%`** | Dynamic rules edited `system` or `effort` toggled | Freeze `Tools -> System`, append deltas as messages, and pin `effort` |
| **OTel collector ingestion suddenly doubles** | Built-in `anthropic>=2.14.0` tracing + contrib package | **Disable one OTel source** and keep `NO_CONTENT` mode under `ZDR` |
| **CI judge passes broken prompts & favors A** | Uncalibrated judge with slot-1 position bias | **Swap `(A, B)`/`(B, A)`**, require **`κ >= 0.70`**, and withhold gating until fixed |
| **Parallel coding fleet creates corrupted PRs** | Shared working directory + day-one hard AI review gate | Isolate in **`git --worktree`**, check overlaps, and run AI review in **shadow mode** |
