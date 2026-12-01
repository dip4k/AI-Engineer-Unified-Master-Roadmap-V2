# `CCDV-P` Pre-Exam Refresher (15–30 Minute Rapid Review)

Read this page 30 minutes before your Pearson VUE / OnVUE session. Focus on **decision rules** rather than memorizing definitions.

---

## 1. Exam Pacing & Strategy
- **70 items in 120 minutes** (~1.7 minutes/item). `10` items are unidentified unscored pretest items—treat every item equally and never leave blanks.
- **Passing score:** `720 / 1,000`. Domain 2 (`20%`) and Domain 1 (`17%`) together account for **37% of the exam**—allocate extra care to reliability, MCP, retrieval, and multi-agent isolation questions.
- **Multiple-response items:** Each item states *how many* responses to select. Re-read the stem before submitting to confirm you did not miss a second or third required selection.
- **Elimination heuristic:** Immediately eliminate answers that (a) retry `max_tokens` or `refusal` blindly, (b) rely on system-prompt wording as a security boundary, (c) mutate system prompts mid-session, or (d) trust an uncalibrated LLM judge in CI/CD.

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
