# `CCDV-P` Pre-Exam Refresher (15–30 Minute Rapid Review)

Read this page 30 minutes before your Pearson VUE / OnVUE session. Focus on **decision rules** rather than memorizing definitions.

---

## 1. Exam Pacing & Strategy
- **70 items in 120 minutes** (~1.7 minutes/item). `10` items are unidentified unscored pretest items—treat every item equally and never leave blanks.
- **Passing score:** `720 / 1,000`. Domain 2 (`20%`) and Domain 1 (`17%`) together account for **37% of the exam**—allocate extra care to reliability, MCP, retrieval, and multi-agent isolation questions.
- **Multiple-response items:** Each item states *how many* responses to select. Re-read the stem before submitting to confirm you did not miss a second or third required selection.
- **Elimination heuristic:** Immediately eliminate answers that (a) retry `max_tokens` or `refusal` blindly, (b) rely on system-prompt wording as a security boundary, (c) mutate system prompts mid-session, or (d) trust an uncalibrated LLM judge in CI/CD.

### Domain-Weight Pacing Cues (`70` Items / `120` Minutes)

| Domain | Exam Weight | Approx. Items | Time Budget | Highest-Yield Decision Cue |
|---|---|---|---|---|
| **D2: Production Integration, Reliability & Grounding** | **20%** | ~14 items | ~24 min | Branch on stop condition; never retry `400` or `enforced_spend_limit_reached`; check Bedrock/Vertex/Foundry parity. |
| **D1: Advanced Agent Architecture** | **17%** | ~12 items | ~20 min | Isolate subagent context; checkpoint durable steps; never mix `compact-2026-01-12` + context editing. |
| **D3: Observability & Production Monitoring** | **12%** | ~8–9 items | ~14 min | One OTel source (`anthropic>=2.0` has built-in tracing); `NO_CONTENT` under `ZDR`; multi-window SLO burn rates. |
| **D5: Evaluation Engineering & QA** | **12%** | ~8–9 items | ~14 min | Swap `(A, B)`/`(B, A)` pairs; require `cohens_kappa >= 0.70` before gating; distinguish `pass@k` vs `pass^k`. |
| **D7: Runtime Guardrails & Production Security** | **11%** | ~7–8 items | ~13 min | Break exfiltration triad deterministically (allowlist + tenant scope + human gate); pin MCP tool schemas. |
| **D4: Advanced Debugging & Incident Response** | **10%** | ~7 items | ~12 min | Inspect SSE terminal events after `200 OK`; isolate prompt vs tool vs retrieval vs state boundary; ship regression tests. |
| **D8: Agent Fleet Operations for Software Delivery** | **10%** | ~7 items | ~12 min | Use isolated `git --worktree` per agent; shadow-mode AI review before gating; `managed-settings.json` wins. |
| **D6: Cost & Latency Optimization at Scale** | **8%** | ~5–6 items | ~10 min | Cache tiers (`512`/`1,024`/`2,048`/`4,096`); Haiku 5.5 `100K` cliff; parallel tools + Batch `0.5x` + `effort`. |

---

## 2. High-Yield Flashcards (Cover the Right Column & Test Yourself)

| Prompt / Scenario Cue | Instant Professional Answer |
|---|---|
| Traces mix `429`, `max_tokens`, and `refusal` in one retry loop. | **Branch on stop condition:** backoff `429` rate limits, raise budget on `max_tokens`, route `refusal` to safety path. |
| `429` with `error_code="enforced_spend_limit_reached"`. | **Billing cap, not rate limit:** trip circuit breaker and alert; do not retry. |
| Pairwise LLM judge passes all prompts, picks slot 1, low human agreement. | **Randomize/swap order, re-measure Cohen's kappa, withhold gating authority** until calibrated. |
| Support agent with CRM + tickets + email leaks another user's record. | **Close exfiltration triad deterministically:** recipient allowlist / human approval + tenant-scoped CRM access. |
| `anthropic>=2.14.0` + `opentelemetry-instrumentation-genai-anthropic` emits 2x spans. | **Disable one OTel source** (`anthropic>=2.0` has built-in OTel) and keep `NO_CONTENT` under ZDR. |
| Mid-stream SSE `overloaded_error` (`529`) after `HTTP 200 OK`. | **Check SSE terminal event + `stop_reason`** before parsing; retry `529` with backoff and log `request-id`. |
| Model update `4.7+`/`5.x` returns `400` on `budget_tokens`. | Replace with **`thinking={"type": "adaptive"}`** + **`output_config={"effort": ...}`**. |
| Failover to Microsoft Foundry returns `400` on Files API / Agent Skills. | **No blind failover:** strip unsupported features at gateway or route to parity-verified endpoint. |
| Parallel coding agents overwrite each other's files. | Run each agent in an **isolated git `--worktree`** + run file-overlap & test merge gate. |
| AI code review generates noisy false-positive PR blocks. | Deploy in **shadow mode** first; calibrate against human reviewers before merge gating. |

---

## 3. Teach-Back Prompts (Say It Out Loud Before You Sit)

Test whether you can explain each mechanism in 60 seconds without looking at your notes:

1. **Stop-Condition Branching & Cloud Parity (`D2` / `D4`):** Explain why `429 enforced_spend_limit_reached`, `stop_reason="max_tokens"`, `stop_reason="refusal"`, and a mid-stream SSE `overloaded_error` (`529`) must each take a different code path—and why blind failover to Microsoft Foundry or Bedrock can trigger deterministic `400`s.
2. **Cache Prefix Immutability & Compaction (`D1` / `D6`):** Explain how the `Tools -> System -> Messages` cache hierarchy interacts with dynamic timestamps, why `compact-2026-01-12` cannot be combined with `context-management-2025-06-27`, and how the 4 cache minimums (`512`, `1,024`, `2,048`, `4,096`) plus Haiku 5.5's `100K` tier cliff change cost modeling.
3. **OTel Single-Source Tracing & ZDR (`D3`):** Explain why `anthropic>=2.14.0` + `opentelemetry-instrumentation-genai-anthropic` doubles collector volume, how `NO_CONTENT` mode protects Zero Data Retention (`ZDR`), and why multi-window burn-rate alerts beat single-window error thresholds.
4. **Judge Calibration & Consistency (`D5`):** Explain how to detect position bias in a pairwise LLM-as-judge, why `cohens_kappa >= 0.70` must be re-verified after any judge model upgrade, and when to optimize `pass^k` instead of `pass@k`.
5. **Exfiltration Triad & Fleet Governance (`D7` / `D8`):** Explain the three legs of the exfiltration triad, why prompt wording cannot stop it, and how `git --worktree` overlap checks + shadow-mode AI review + `managed-settings.json` precedence protect a fleet of parallel coding agents.
