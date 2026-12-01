# D3 — Observability and Production Monitoring (`12%`)

- **Exam Weight:** `12%` (~7 scored items of 60 scored items)
- **Verified Named Skills (`v1.0`):** `Telemetry and Instrumentation` · `Production Monitoring and Alerting` · `Trace Analysis at Scale`
- **Canonical Core Modules:** [M07 Evaluation Engineering](../../../../07-EVALUATION-ENGINEERING/README.md) · [M08 Security & Governance](../../../../08-AI-SECURITY-AND-GOVERNANCE/README.md) · [M09 Observability & SRE](../../../../09-OBSERVABILITY-AND-SRE/README.md)
- **Runnable Diagnostic:** [cert_diagnostics.py (`detect_duplicate_otel_spans`)](../cert_diagnostics.py)

---

## 1. Exam Scope & Objective Coverage Map

Traditional Application Performance Monitoring (`APM`) tracks HTTP status codes and CPU latency, which are blind to silent Artificial Intelligence (`AI`) failures: a Large Language Model (`LLM`) returning `HTTP 200 OK` with hallucinated facts, a prompt cache miss that doubles your bill, or an agent stuck in a 15-turn tool loop. Domain 3 tests your ability to instrument distributed traces under strict privacy rules, define meaningful Service Level Indicators (`SLIs`) and Service Level Objectives (`SLOs`), and mine high-volume traces for systemic regressions.

| Verified Named Skill (`CCDV-P v1.0`) | Guide Section | Scenarios | Diagnostics | Questions |
|---|---|---|---|---|
| **1. Telemetry and Instrumentation** | [§4.1 Telemetry and Instrumentation](#41-telemetry-and-instrumentation) | [Scenario Bank](../Scenario-Bank/Scenarios.md) | [Artifact Diagnostics](../Artifact-Diagnostics/Diagnostics.md) | [Question Bank](../Question-Bank/Questions.md) |
| **2. Production Monitoring and Alerting** | [§4.2 Production Monitoring and Alerting](#42-production-monitoring-and-alerting) | [Scenario Bank](../Scenario-Bank/Scenarios.md) | [Artifact Diagnostics](../Artifact-Diagnostics/Diagnostics.md) | [Question Bank](../Question-Bank/Questions.md) |
| **3. Trace Analysis at Scale** | [§4.3 Trace Analysis at Scale](#43-trace-analysis-at-scale) | [Scenario Bank](../Scenario-Bank/Scenarios.md) | [Artifact Diagnostics](../Artifact-Diagnostics/Diagnostics.md) | [Question Bank](../Question-Bank/Questions.md) |

---

## 2. Prerequisites

Before studying Domain 3 at the Professional level, ensure you know:

- **Distributed Tracing Basics:** How `trace_id`, `span_id`, and parent-child spans link an API gateway, retrieval call, tool invocation, and LLM completion ([M09 Observability & SRE](../../../../09-OBSERVABILITY-AND-SRE/README.md)).
- **Error Budgets & SLOs:** The relationship between an SLO target (e.g., `99.9%` success over 30 days) and its remaining error budget (`0.1%` allowed failures).
- **Anthropic Privacy Controls:** Basic awareness of Zero Data Retention (`ZDR`) and why sensitive customer payloads cannot be logged to third-party telemetry backends ([M08 Security & Governance](../../../../08-AI-SECURITY-AND-GOVERNANCE/README.md)).

---

## 3. Core Mental Model

Observability in Claude systems balances **debuggability** against **data minimization**. Under OpenTelemetry (`OTel`) Generative AI (`GenAI`) Semantic Conventions (`semantic-conventions-genai` `v0.1.0`, tagged `2026-11-21`), prompt and completion bodies default to **`NO_CONTENT`** so Personally Identifiable Information (`PII`) is never exported by accident. Instead of logging raw text, you emit rich structural metadata—request IDs, token and cache counters, `stop_reason`, and tool-call timing—and feed those signals into multi-window burn-rate alerts and failure-cohort sampling.

```mermaid
---
config:
  fontFamily: "Arial, sans-serif"
  flowchart:
    htmlLabels: false
    padding: 16
---
flowchart TD
    App["Python Service\n(anthropic>=2.14.0)"] -->|"Built-in OTel Span\n(Single Source)"| Col["OTel Collector"]
    Col -->|"ZDR=True: NO_CONTENT\n(Tokens, Latency, ID)"| TS["Trace & Metrics Store"]
    TS -->|"14.4x / 6x\nBurn-Rate Alerts"| Pager["On-Call Pager"]
    TS -->|"Stratified Failure-\nCohort Sampling"| QA["Offline Eval &\nRegression Suite"]
```

---

## 4. Concepts & Technical Deep Dives

### 4.1 Telemetry and Instrumentation

**What it is & why it exists:** Telemetry instrumentation captures what happened inside every agent turn—how many tokens were read from cache, which tools ran, how long retrieval took, and which `request-id` Anthropic's servers assigned—without leaking sensitive user data.

**Mechanism & verified Anthropic behavior:**
- **The Duplicate-Span Trap (`anthropic>=2.0` / `2.14.0`):** Starting in `anthropic>=2.0`, the official Python Software Development Kit (`SDK`) ships **built-in OTel tracing by default**. If a team also installs `opentelemetry-instrumentation-genai-anthropic` without disabling one of the two sources, every single LLM call emits **two sibling spans** sharing the same `trace_id` and `gen_ai.request.id`. Dashboards and cost aggregators then double-count tokens and inflate request counts. Always standardize on a single instrumentation source and audit traces in Continuous Integration (`CI`) using `detect_duplicate_otel_spans`.
- **OTel GenAI Semantic Conventions (`v0.1.0`) & `NO_CONTENT` Default:** Under `semantic-conventions-genai` `v0.1.0`, message bodies (`gen_ai.input.messages`, `gen_ai.output.messages`) are **excluded by default (`NO_CONTENT`)**. You only opt in to content capture in non-production sandboxes or explicitly approved environments.
- **Zero Data Retention (`ZDR`) & Retention Boundaries:** Under `ZDR`, you must keep `NO_CONTENT` enforced so raw prompts, tool outputs, and completions never leave your boundary. You *can* and *should* still emit:
  - `gen_ai.request.id` (captured from the HTTP `request-id` response header—essential for Anthropic support escalation),
  - `gen_ai.usage.input_tokens`, `gen_ai.usage.output_tokens`, `cache_read_input_tokens`, and `cache_creation_input_tokens`,
  - `stop_reason`, `model_id`, `prompt_version`, and tool-call span names/latencies.
  - **Retention policy nuance:** Know that `ZDR` does not erase distinct product rules—Message Batches retain results for **29 days** (excluded from standard zero-retention), Covered Models safety monitoring retains flagged data for **30 days**, and Enterprise Frontier Safeguards (`EFS`, Beta) has its own governance scope.

**When to use content capture vs. `NO_CONTENT`:**
- **Use `NO_CONTENT` (metadata-only)** in all `ZDR`, regulated (healthcare/finance), and production customer environments.
- **Use redaction-gated content capture** only in isolated staging/eval environments or with explicit PII scrubbers when debugging qualitative prompt failures.

---

### 4.2 Production Monitoring and Alerting

**What it is & why it exists:** Monitoring HTTP `5xx` errors tells you if the network is down, not if your AI product is broken. Production LLM monitoring defines behavioral SLIs and alerts on **error-budget burn rate** rather than noisy per-minute thresholds.

**Mechanism & verified Anthropic behavior:**
- **Essential LLM-Specific SLIs:**
  - `cache_hit_ratio` = `cache_read_input_tokens / (cache_read_input_tokens + cache_creation_input_tokens + uncached_input_tokens)` (detects accidental prompt-prefix mutations).
  - `refusal_rate` (`stop_reason == "refusal"` / total requests) — catches sudden safety over-refusals after prompt or model updates.
  - `max_tokens_truncation_rate` (`stop_reason == "max_tokens"` / total requests) — catches silent JSON/answer truncation.
  - `tool_error_rate` and `avg_tool_calls_per_turn` — catches infinite loops or broken Model Context Protocol (`MCP`) servers.
  - `tokens_per_task` and `grounded_citation_rate` — tracks cost efficiency and faithfulness.
- **Multi-Window Burn-Rate Alerting Math (`14.4x` and `6x`):**
  - Why static thresholds fail: Alerting when "error rate > 1% for 1 minute" pages on-call for harmless 3-request blips, while missing a steady 0.5% leak that silently drains your monthly error budget.
  - **Burn rate** measures how fast you consume your 30-day (`720`-hour) error budget. A burn rate of `1x` consumes 100% of the budget in 30 days.
  - **Fast-burn page (`14.4x`):** Consumes `2%` of the monthly error budget in **1 hour** (`720 / 14.4 = 50` hours to total exhaustion; `1 / 50 = 2%`). Pair a **1-hour** window with a **5-minute** confirmation window (`1h` AND `5m` both `>= 14.4x`) so the alert fires quickly on real outages and clears immediately once mitigated.
  - **Slow-burn ticket (`6x`):** Consumes `5%` of the monthly error budget in **6 hours** (`720 / 6 = 120` hours to exhaustion; `6 / 120 = 5%`). Pair a **6-hour** window with a **30-minute** confirmation window (`6h` AND `30m` both `>= 6x`) to open a high-priority engineering ticket without waking someone at 3 a.m.
- **Post-Update Drift Detection:** Whenever a model snapshot or prompt version rolls out, compare `refusal_rate`, `max_tokens_truncation_rate`, `avg_output_tokens`, and tool-selection distribution segmented by `model_id` and `prompt_version`.

---

### 4.3 Trace Analysis at Scale

**What it is & why it exists:** At 100,000+ agent traces per day, storing 100% of traces is prohibitively expensive, while uniform `1%` head-based sampling misses rare `0.3%` failure modes (such as a specific tenant hitting a 12-turn tool loop).

**Mechanism & verified Anthropic behavior:**
- **Tail-Based & Failure-Cohort Sampling:** Make the sampling decision at the **end** of the trace (in the OTel Collector or gateway) rather than at the start:
  - Retain **100%** of traces with errors (`4xx`/`5xx`), `stop_reason` in `("refusal", "max_tokens")`, latency above p99, or `tool_calls > threshold`.
  - Retain **1%–5%** of healthy, fast `end_turn` traces as a baseline cohort.
- **Cohort Aggregation Dimensions:** Aggregate metrics and sampled traces by `prompt_version`, `model_id`, `tenant_id`, `tool_name`, and `retrieval_corpus_version`. Systemic issues—like a single broken MCP tool or one tenant's malformed PDFs—become obvious in cohort breakdowns even when they are invisible in single-trace inspection.

---

## 5. Progressive Worked Examples (Python 3.12+)

### Example 1 (Minimal): Auditing OTel Spans for Duplicates & ZDR Leaks

This minimal example uses `detect_duplicate_otel_spans` from [cert_diagnostics.py](../cert_diagnostics.py) to catch double-instrumentation (`anthropic>=2.0` + `opentelemetry-instrumentation-genai-anthropic`) and `NO_CONTENT` violations in CI before deployment.

```python
from cert_diagnostics import detect_duplicate_otel_spans

sample_spans = [
    {
        "span_id": "sp-1",
        "trace_id": "tr-99",
        "instrumentation_scope": "anthropic.sdk",
        "attributes": {"gen_ai.request.id": "req_01XYZ", "gen_ai.usage.input_tokens": 1200},
    },
    {
        "span_id": "sp-2",
        "trace_id": "tr-99",
        "instrumentation_scope": "opentelemetry.instrumentation.genai.anthropic",
        "attributes": {"gen_ai.request.id": "req_01XYZ", "gen_ai.usage.input_tokens": 1200},
    },
]

audit = detect_duplicate_otel_spans(sample_spans, zdr_enforced=True)
print("Healthy:", audit.healthy)
print("Duplicates:", audit.duplicate_clusters)
print("Remediation:", audit.remediation)
```

**Why this works & edge cases:** Grouping by `(trace_id, gen_ai.request.id)` across distinct `instrumentation_scope` values reliably catches double-instrumented LLM calls without false-positiving on legitimate multi-turn agent loops (which have different `request-id` values per turn).

### Example 2 (Production): Multi-Window Burn-Rate Evaluator & Tail-Based Cohort Sampler

This runnable Python 3.12+ module implements (a) `14.4x` / `6x` multi-window burn-rate alerting for a behavioral SLI (such as `refusal_rate` or `tool_error_rate`), and (b) tail-based failure-cohort trace sampling.

```python
from __future__ import annotations

from dataclasses import dataclass
import hashlib


@dataclass(frozen=True)
class BurnRateAlert:
    severity: str  # "PAGE", "TICKET", or "OK"
    long_burn: float
    short_burn: float
    reason: str


def evaluate_multi_window_burn_rate(
    *,
    slo_target: float,
    long_window_error_rate: float,
    short_window_error_rate: float,
    mode: str = "fast",
) -> BurnRateAlert:
    """Evaluate Google SRE multi-window burn-rate alerting (14.4x fast / 6x slow).

    For SLO 99.9% (0.999), error_budget = 0.001.
    Fast burn (14.4x over 1h & 5m) -> pages on-call (consumes 2% budget/hr).
    Slow burn (6.0x over 6h & 30m) -> opens ticket (consumes 5% budget/6hr).
    """
    error_budget = 1.0 - slo_target
    if error_budget <= 0:
        raise ValueError("slo_target must be < 1.0")

    long_burn = long_window_error_rate / error_budget
    short_burn = short_window_error_rate / error_budget
    threshold = 14.4 if mode == "fast" else 6.0

    if long_burn >= threshold and short_burn >= threshold:
        sev = "PAGE" if mode == "fast" else "TICKET"
        return BurnRateAlert(
            severity=sev,
            long_burn=round(long_burn, 2),
            short_burn=round(short_burn, 2),
            reason=f"Both windows exceed {threshold}x burn rate (budget={error_budget:.4f}).",
        )
    return BurnRateAlert(
        severity="OK",
        long_burn=round(long_burn, 2),
        short_burn=round(short_burn, 2),
        reason="Within multi-window burn-rate threshold.",
    )


def should_retain_trace(
    *,
    trace_id: str,
    http_status: int,
    stop_reason: str,
    turn_count: int,
    latency_ms: float,
    healthy_sample_rate: float = 0.02,
) -> tuple[bool, str]:
    """Tail-based sampler: keep 100% of failure/anomaly cohorts, 2% of healthy traffic."""
    if http_status >= 400:
        return True, "cohort:http_error"
    if stop_reason in ("refusal", "max_tokens"):
        return True, f"cohort:{stop_reason}"
    if turn_count > 8 or latency_ms > 15_000:
        return True, "cohort:latency_or_loop_outlier"

    # Deterministic hash sampling for healthy baseline cohort
    bucket = int(hashlib.sha256(trace_id.encode()).hexdigest()[:8], 16) / 0xFFFFFFFF
    if bucket < healthy_sample_rate:
        return True, "cohort:healthy_baseline"
    return False, "dropped_healthy"


if __name__ == "__main__":
    # 99.9% SLO -> error budget 0.001. A 1.5% error rate = 15x burn (>= 14.4x -> PAGE)
    alert = evaluate_multi_window_burn_rate(
        slo_target=0.999,
        long_window_error_rate=0.015,
        short_window_error_rate=0.016,
        mode="fast",
    )
    print("Burn-rate alert:", alert)
    print("Sample refusal:", should_retain_trace(trace_id="tr-1", http_status=200, stop_reason="refusal", turn_count=2, latency_ms=900))
    print("Sample healthy:", should_retain_trace(trace_id="tr-2", http_status=200, stop_reason="end_turn", turn_count=1, latency_ms=800))
```

**Why this works & edge cases:** Requiring *both* the long window (`1h` or `6h`) and the short window (`5m` or `30m`) to breach the burn-rate threshold prevents false pages from brief spikes *and* ensures alerts auto-resolve within 5 minutes once a rollback takes effect. Edge case: on very low-traffic services, even 1–2 errors can spike a 5-minute window; add a minimum request-count guard before paging.

---

## 6. Decision Frameworks & Constraint-Flip Scenarios

| Decision Dimension | Choose Option A | Choose Option B |
|---|---|---|
| **Instrumentation Source** | **Built-in `anthropic>=2.0` OTel** alone when using the official Python SDK. | **External `opentelemetry-instrumentation-genai-anthropic`** only if built-in SDK tracing is explicitly disabled. |
| **Alerting Strategy** | **Multi-window burn-rate (`14.4x` / `6x`)** on behavioral SLIs for production SLOs. | **Static thresholds** only for hard resource limits (e.g., disk full, spend-cap reached). |
| **Trace Sampling** | **Tail-based failure-cohort sampling** (100% anomalies + 1–5% healthy) at high volume. | **100% capture** only in staging or low-volume internal tools. |

### Constraint-Flip Scenarios

1. **Flip 1 — Rare Failure Invisible to Uniform Sampling:** *Initial design:* Your team uses `1%` head-based uniform trace sampling to save storage costs. *Constraint flip:* A `0.3%` multi-turn tool loop costs $4,000/day in wasted tokens, but almost never appears in the `1%` sample. **Decision:** Switch to **tail-based / failure-cohort sampling** that retains 100% of errors, refusals, `max_tokens` stops, and high-turn outliers while sampling healthy `end_turn` traffic at `1%–5%`.
2. **Flip 2 — Silent Regression After Model Snapshot Update:** *Initial design:* Dashboards only track `HTTP 200` availability and p95 latency, both of which stay green (`99.9%`). *Constraint flip:* Customer escalations double right after a new model snapshot rolls out. **Decision:** Segment behavioral SLIs (`refusal_rate`, `max_tokens_truncation_rate`, `avg_tool_calls_per_turn`) by **`model_id` and `prompt_version`** to isolate the post-update drift immediately.
3. **Flip 3 — Double Token Spend Reported in OTel Dashboards:** *Initial design:* Finance panics because OTel dashboards show twice the token spend of Anthropic's billing invoice after upgrading to `anthropic>=2.14.0`. *Constraint flip:* Actual API spend is normal; telemetry is doubled. **Decision:** Audit spans with `detect_duplicate_otel_spans` and disable either `anthropic` built-in OTel or `opentelemetry-instrumentation-genai-anthropic`.

---

## 7. Failure Modes & Troubleshooting

| Symptom | Likely causes | Evidence to inspect | Correct diagnosis | Recommended fix | Exam trap |
|---|---|---|---|---|---|
| **OTel dashboards show 2x token/cost metrics** | `anthropic>=2.0` built-in OTel stacked with `opentelemetry-instrumentation-genai-anthropic` | `instrumentation_scope` on spans sharing `(trace_id, gen_ai.request.id)` | Duplicate span emission per LLM call | Disable one instrumentation source and add `detect_duplicate_otel_spans` to CI | Assuming the model actually consumed 2x tokens without checking billing |
| **PII / customer prompts appear in trace backend** | Content capture enabled on OTel GenAI exporter under `ZDR` | Span attributes (`gen_ai.input.messages`, `gen_ai.output.messages`) | Violation of `NO_CONTENT` default under `ZDR` | Enforce OTel GenAI `v0.1.0` `NO_CONTENT` mode; retain only `request-id`, tokens, and `stop_reason` | Relying on downstream log-viewer masking instead of `NO_CONTENT` at emission |
| **On-call paged at 3 a.m. for 45-second blip** | Static per-minute error-rate threshold (`>1%` for `1m`) | Alert rule definition and 1h vs. 5m error counts | Noisy static threshold lacking multi-window confirmation | Replace with `14.4x` (1h/5m) fast-burn and `6x` (6h/30m) slow-burn alerts | Raising the static threshold to `10%`, which delays real outage detection |
| **Cache hit ratio drops silently while HTTP `200` is 100%** | Alerting only on HTTP `5xx` without behavioral/cache SLIs | `cache_read_input_tokens` vs. `cache_creation_input_tokens` | Unmonitored prompt-prefix invalidation | Add `cache_hit_ratio` SLI and alert on sustained drops | Treating `HTTP 200 OK` as proof of healthy LLM behavior |

---

## 8. What Candidates Commonly Confuse

| Concept A | Concept B | Difference | How to identify in a scenario | Memory aid |
|---|---|---|---|---|
| **Built-in `anthropic>=2.0` OTel** | **`opentelemetry-instrumentation-genai-anthropic`** | Both emit OTel spans for Anthropic calls; running both simultaneously without disabling one creates **duplicate spans**. | Scenario mentions doubled token/latency metrics after upgrading `anthropic` SDK. | **"One call, one span—never stack both."** |
| **Head-Based Uniform Sampling** | **Tail-Based Failure-Cohort Sampling** | Head-based decides at trace start (misses rare failures); tail-based decides at trace end (keeps 100% of errors/loops + 1–5% healthy). | Scenario describes a rare `0.3%` bug missing from a `1%` sample. | **"Head guesses blind; Tail keeps every failure."** |
| **`14.4x` Fast Burn (`1h` / `5m`)** | **`6x` Slow Burn (`6h` / `30m`)** | `14.4x` consumes `2%` budget/hr (pages on-call); `6x` consumes `5%` budget/6hr (creates a ticket). | Scenario asks which alert should wake an engineer vs. file a daytime ticket. | **"14.4x = Page now; 6x = Ticket soon."** |
| **`NO_CONTENT` under `ZDR`** | **Message Batches `29d` / Safety `30d`** | `ZDR` suppresses prompt/completion bodies in telemetry (`NO_CONTENT`); Batches (29d) and Covered Models safety (30d) have separate retention rules. | Scenario tests privacy/retention exceptions across real-time `ZDR` vs. Batches. | **"ZDR telemetry = `NO_CONTENT`; Batches = 29d."** |

---

## 9. Active Recall, Flashcards & Teach-Back Prompts

*Answer every question before checking the Answer Key below.*

1. **Active Recall — Duplicate Spans:** After upgrading to `anthropic>=2.14.0`, your OTel metrics show every Claude call taking two spans with identical `gen_ai.request.id` and `gen_ai.usage.input_tokens`. What caused this?
2. **Active Recall — Burn-Rate Math:** Your service has a `99.9%` monthly SLO (`error_budget = 0.001`). Over the last `1h` and `5m`, the `tool_error_rate` is `1.5%` (`0.015`). What is the burn rate, and should it page on-call?
3. **Active Recall — `ZDR` Telemetry:** Which four metadata fields *should* you still emit under `ZDR` (`NO_CONTENT` mode) so you can debug latency, cost, and escalate to Anthropic support?
4. **Teach-Back Prompt:** Explain to a Site Reliability Engineering (`SRE`) peer why monitoring `HTTP 200 OK` and p95 latency alone fails for Claude agents, and name three behavioral SLIs you would add on day one.
5. **Flashcard — Post-Update Drift:** Escalations spike after a model snapshot update while HTTP `200` stays at `99.9%`. Which two cohort dimensions should you group behavioral SLIs by first?

### Active Recall Answer Key

1. **Duplicate Spans:** `anthropic>=2.0` ships built-in OTel tracing by default, and it is stacked with `opentelemetry-instrumentation-genai-anthropic`. Disable one of the two instrumentation sources.
2. **Burn-Rate Math:** `0.015 / 0.001 = 15x` burn rate. Since `15x >= 14.4x` in both the `1h` and `5m` windows, **yes—page on-call**.
3. **`ZDR` Telemetry:** `gen_ai.request.id` (from `request-id` header), token/cache counters (`input_tokens`, `output_tokens`, `cache_read_input_tokens`, `cache_creation_input_tokens`), `stop_reason`, and tool-call span names/timings.
4. **Teach-Back:** An LLM can return `HTTP 200 OK` within 2 seconds while refusing valid requests, truncating JSON, or busting the prompt cache. Add `refusal_rate`, `max_tokens_truncation_rate`, `cache_hit_ratio`, and `tool_error_rate`.
5. **Post-Update Drift:** Segment by `model_id` and `prompt_version`.

---

## 10. Mastery Checklist & Remediation

- [ ] Can configure `NO_CONTENT` OTel GenAI `v0.1.0` telemetry under `ZDR` and prevent `anthropic>=2.0` duplicate spans → *If unsure, review [§4.1](#41-telemetry-and-instrumentation) and [§5 Example 1](#example-1-minimal-auditing-otel-spans-for-duplicates--zdr-leaks).*
- [ ] Can compute `14.4x` / `6x` multi-window burn rates and define behavioral LLM SLIs (`cache_hit_ratio`, `refusal_rate`, `max_tokens_truncation_rate`) → *If unsure, review [§4.2](#42-production-monitoring-and-alerting) and [§5 Example 2](#example-2-production-multi-window-burn-rate-evaluator--tail-based-cohort-sampler).*
- [ ] Can design tail-based failure-cohort sampling and isolate regressions by `model_id`, `prompt_version`, and `tenant_id` → *If unsure, review [§4.3](#43-trace-analysis-at-scale) and [§6](#6-decision-frameworks--constraint-flip-scenarios).*

---

## 11. Sources & Version Notes

*Verified against `RESEARCH/SOURCE-LEDGER.md` on `2026-12-01`.*

- **Official requirement (`CCDV-P v1.0`):** Domain 3 weight (`12%`) and three named skills verified in `Claude_Certified_Developer-Professional_Exam_Guide.pdf` (p. 6).
- **Officially documented behavior:** OpenTelemetry GenAI Semantic Conventions (`v0.1.0`, `2026-11-21`, `NO_CONTENT` default) and `anthropic>=2.0` / `2.14.0` built-in OTel vs. `opentelemetry-instrumentation-genai-anthropic` — [OTel `semantic-conventions-genai`](https://github.com/open-telemetry/semantic-conventions-genai/tree/main/docs/gen-ai) and [PyPI `opentelemetry-instrumentation-genai-anthropic`](https://pypi.org/project/opentelemetry-instrumentation-genai-anthropic/).
- **Officially documented behavior:** Zero Data Retention (`ZDR`), Message Batches 29-day retention, and Covered Models 30-day safety retention — [Data Retention & Privacy Controls](https://privacy.anthropic.com/en/articles/10023548-how-long-do-you-store-personal-data).
- **Engineering best practice:** Multi-window burn-rate alerting (`14.4x` / `6x`) and tail-based failure-cohort sampling — [Google SRE Workbook: Alerting on SLOs](https://sre.google/workbook/alerting-on-slos).
