# Cross-Domain Deep Dive: Observability, Zero Data Retention, SLOs, Debugging, and Incident Learning Loops (`D3.1`–`D3.3`, `D4.1`–`D4.2`)

- **Exam Coverage:** Domain 3 (`12%`) and Domain 4 (`10%`) — **`22%` combined (~13 of 60 scored items)** on the Claude Certified Developer – Professional (`CCDV-P v1.0`) exam.
- **Verified Named Skills:** `Telemetry and Instrumentation` · `Production Monitoring and Alerting` · `Trace Analysis at Scale` · `Complex Failure Diagnosis` · `Incident Response and Learning Loops`
- **Primary Companion Guides:** [D3 Observability and Production Monitoring](../Domain-Study-Guides/D3-Observability-Production-Monitoring.md) · [D4 Advanced Debugging and Incident Response](../Domain-Study-Guides/D4-Advanced-Debugging-Incident-Response.md)
- **Practice & Code:** [cert_diagnostics.py](../cert_diagnostics.py) · [Scenario Bank (`Scenarios.md`)](./Scenarios.md)

---

## 1. Why This Matters & Everyday Analogy

Traditional web monitoring watches whether your server answered with `HTTP 200 OK` and how fast the CPU responded. Large Language Model (`LLM`) applications break that habit because an AI system can return `HTTP 200 OK` while fabricating a legal citation, silently truncating a JavaScript Object Notation (`JSON`) payload, doubling your token bill from a broken prompt cache, or trapping an agent inside a 15-turn tool loop.

Think of production AI observability and incident response using **two everyday analogies**:

- **The airplane black-box flight recorder:** When investigators reconstruct why a flight went wrong, they do not need recordings of every private passenger conversation in the cabin. They rely on structured metadata—altitude, airspeed, engine temperature, warning lights, and exact timestamps. That is exactly how **Zero Data Retention (`ZDR`)** telemetry works for Claude: you strip private prompt and completion text while keeping structured operational facts like request identifiers, token counts, latency, and stop reasons.
- **A smoke alarm versus a carbon-monoxide monitor:** A cheap kitchen smoke alarm screams at the slightest whiff of toast and trains your family to pull the battery out. A steady leak of carbon monoxide, by contrast, is invisible to a sudden-spike alarm until it is far too late. **Static threshold alerts** act like that jumpy smoke alarm—paging engineers over harmless three-request blips while missing slow, steady failures. **Multi-window burn-rate alerts** measure how fast you are draining your monthly reliability budget so fast outages wake someone immediately and slow leaks open a prioritized daytime ticket.

> **Core Takeaway:** You do not need to log customer secrets to debug production AI, and you do not need to page engineers for every hiccup. Combine clean single-source metadata, budget-based alerts, disciplined fault isolation, and permanent regression tests so every failure makes your system safer.

---

## 2. Two Visual Mental Models

### 2.1 The Telemetry-to-Incident Learning Loop

The diagram below traces the complete lifecycle from a live Python service emitting single-source OpenTelemetry (`OTel`) spans all the way to permanent regression tests and updated runbooks. Notice how privacy filtering happens **before** telemetry ever reaches long-term storage, and how incidents feed back into both automated tests and alerting rules.

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    App["Python Service\n(anthropic>=2.14.0)"] -->|"Single-source\nbuilt-in OTel"| Col["OTel Collector\n(Tail Sampler)"]
    Col -->|"NO_CONTENT mode\n(metadata only)"| Store["Trace & Metrics\nStore"]
    Store -->|"14.4x fast burn\nor 6x slow burn"| Alert["Burn-Rate Alert\nor Ticket"]
    Alert -->|"Rollback first,\nno live edits"| Mit["Incident\nMitigation"]
    Mit -->|"Isolate fault\n& replay trace"| Post["Blameless\nPostmortem"]
    Post -->|"Convert trace\nto golden case"| Eval["CI/CD Regression\nEval Suite"]
    Post -->|"Close blind\nspot or tune"| Store
```

### 2.2 The Four-Boundary Failure Isolation Flowchart

When a multi-turn agent misbehaves, jumping straight into the system prompt wastes hours because upstream data, tool, and harness bugs frequently masquerade as model mistakes. Walk the distributed trace through these four boundaries in strict order from the inside out before rewriting a single prompt instruction.

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    Start["Failing Trace\n+ request-id"] --> B1{"1. Data or\nState Valid?"}
    B1 -->|"Empty, stale, or\nbad ACL filter"| F1["Fix Index, Cache,\nor Tenant Filter"]
    B1 -->|"Chunks valid"| B2{"2. Tool or\nRetriever OK?"}
    B2 -->|"Timeout, 5xx, or\nschema drift"| F2["Fix Tool, MCP, or\nRetry Policy"]
    B2 -->|"Tool output OK"| B3{"3. Agent\nHarness OK?"}
    B3 -->|"Loop, truncation,\nwrong branch"| F3["Fix State, Limits,\nor SSE Handling"]
    B3 -->|"Harness valid"| B4{"4. Model\nOutput OK?"}
    B4 -->|"Refusal or wrong\ngrounding"| F4["Rollback Model,\nAdd Eval & Fix"]
```

---

## 3. Core Concepts: From Simple to Production

### 3.1 Single-Source OpenTelemetry (`OTel`) Instrumentation (`D3.1`)

Start with the simplest question: *what happens inside one Claude request?* Distributed tracing connects each step—Application Programming Interface (`API`) gateway, retrieval lookup, Model Context Protocol (`MCP`) tool call, and model generation—under a shared `trace_id`, with each step recorded as a child `span_id`.

**The duplicate-span trap:** Starting in `anthropic>=2.0` (and current in `anthropic>=2.14.0`), the official Python Software Development Kit (`SDK`) ships **built-in OTel tracing enabled by default**. Many teams upgrade their SDK while keeping the older third-party package `opentelemetry-instrumentation-genai-anthropic` installed. Without disabling one of the two sources, every single Claude API call emits **two sibling spans** that share the same `trace_id` and `gen_ai.request.id` under different `instrumentation_scope` values.

When duplicate spans enter your dashboard:
- Request counts appear **twice as high** as actual traffic.
- Token usage and estimated spend **double-count** every call.
- Latency aggregates mix two overlapping timing wrappers, making regressions harder to spot.

**Production rule:** Standardize on **exactly one instrumentation source**—prefer the SDK's built-in OTel exporter when running `anthropic>=2.14.0`, or explicitly disable built-in tracing if your platform mandates a separate collector wrapper. Enforce this automatically in Continuous Integration (`CI`) by inspecting emitted test spans before deployment.

---

### 3.2 Zero Data Retention (`ZDR`) Telemetry & `NO_CONTENT` Mode (`D3.1`)

Under **OTel Generative AI (`GenAI`) Semantic Conventions (`v0.1.0`)**, message content capture defaults to **`NO_CONTENT`**. That design exists to protect teams from accidentally shipping Personally Identifiable Information (`PII`), secrets, or regulated customer documents into third-party observability backends.

Think back to the airplane black box: stripping the passenger audio does not make you blind. Under `ZDR`, you keep `NO_CONTENT` strictly enforced while emitting rich operational metadata.

| Field or Signal | Captured in `NO_CONTENT` (`ZDR`) Mode? | Why It Matters in Production |
|---|---|---|
| `gen_ai.input.messages` / `gen_ai.prompt` | **Stripped (Excluded)** | Prevents raw user text, secrets, and retrieved documents from leaving your security boundary. |
| `gen_ai.output.messages` / `gen_ai.completion` | **Stripped (Excluded)** | Prevents model outputs containing PII or proprietary analysis from leaking into log stores. |
| `gen_ai.request.id` (from `request-id` header) | **Kept (Required)** | Lets Anthropic support locate server-side diagnostics during outages without you emailing customer prompts. |
| `gen_ai.usage.input_tokens` & `output_tokens` | **Kept (Required)** | Tracks cost, context growth, and token-efficiency regressions per task and per tenant. |
| `cache_read_input_tokens` & `cache_creation_input_tokens` | **Kept (Required)** | Reveals prompt-prefix mutations when cache hit ratio suddenly collapses. |
| `stop_reason` | **Kept (Required)** | Distinguishes normal completion (`end_turn`) from truncation (`max_tokens`) and safety blocks (`refusal`). |
| `model_id`, `prompt_version`, & tool span latency | **Kept (Required)** | Enables before/after drift checks and pinpoints slow or failing external MCP tools. |

**Important retention nuance:** Do not assume `ZDR` erases every product-specific retention window. **Message Batches** retain batch results for **29 days** and are excluded from standard zero-retention agreements, **Covered Models** safety monitoring retains flagged data for **30 days**, and **Enterprise Frontier Safeguards (`EFS`, Beta)** carries its own separate governance scope. Know which endpoints fall inside your `ZDR` boundary before routing sensitive traffic.

---

### 3.3 SLIs, SLOs, Multi-Window Burn-Rate Alerting & Drift Detection (`D3.2`)

A **Service Level Indicator (`SLI`)** is a concrete ratio measuring user experience—such as the percentage of requests that finish cleanly without truncation or refusal. A **Service Level Objective (`SLO`)** is the reliability target you commit to over a rolling window, usually **30 days (720 hours)**. The gap between `100%` and your SLO target is your **error budget**: a `99.9%` SLO grants you a `0.1%` budget of allowed failures over 30 days.

**AI-specific SLIs to monitor alongside HTTP health:**
- **`cache_hit_ratio`:** Cache read tokens divided by total input tokens (`cache_read + cache_creation + uncached_input`). A sudden drop usually signals an accidental dynamic value injected into the top of your system prompt.
- **`refusal_rate`:** Share of requests ending with `stop_reason == "refusal"`. Spikes often indicate over-aggressive prompt rules or a model-snapshot behavioral shift.
- **`max_tokens_truncation_rate`:** Share of requests ending with `stop_reason == "max_tokens"`. Catches silently cut-off JSON or incomplete answers that still return `HTTP 200 OK`.
- **`tool_error_rate` and `avg_tool_calls_per_turn`:** Catches broken external MCP servers and runaway agent loops early.
- **`tokens_per_task` and `grounded_citation_rate`:** Measures cost efficiency and answer faithfulness over time.

**Why multi-window burn-rate alerting beats static thresholds:**
Burn rate expresses how fast you are draining your 30-day (`720`-hour) error budget. A burn rate of **`1x`** consumes exactly `100%` of the budget over 30 days.

- **Fast-burn page (`14.4x`):** Drains `2%` of the monthly budget in **1 hour** (`720 / 14.4 = 50` hours to total exhaustion, so `1 / 50 = 2%`). Require **both** a `1-hour` window **and** a `5-minute` confirmation window to breach `14.4x`. Requiring both catches real outages fast while clearing immediately after rollback.
- **Slow-burn ticket (`6x`):** Drains `5%` of the monthly budget in **6 hours** (`720 / 6 = 120` hours to exhaustion, so `6 / 120 = 5%`). Require **both** a `6-hour` window **and** a `30-minute` confirmation window to breach `6x`. This opens a high-priority daytime ticket for gradual leaks without waking on-call at 3:00 a.m.

#### Worked Before/After Alerting Comparison Table (`99.9%` Monthly SLO)

| Scenario | Before: Static Threshold (`error > 1% for 1m`) | After: Multi-Window Burn-Rate (`14.4x` & `6x`) | Operational Impact |
|---|---|---|---|
| **3-request transient blip** (4 requests in 1 min, 1 fails) | Fires a 3:00 a.m. page immediately because `25% > 1%`. | **Silent.** Neither the `1h` nor the `6h` window breaches its burn-rate threshold. | Eliminates false-positive wake-ups and alert fatigue. |
| **Hard outage** (`5%` steady error rate from bad deploy) | Fires after 1 minute, but may flap if traffic pauses briefly. | **Pages fast** (`5% / 0.1% = 50x`, far above `14.4x` on both `1h` and `5m`) and clears quickly after rollback. | Faster true-positive detection with clean auto-recovery. |
| **Slow silent leak** (`0.6%` steady refusal spike after prompt update) | **Never fires** because `0.6%` stays below the `1%` threshold all week. | **Opens daytime ticket** (`0.6% / 0.1% = 6x` sustained on both `6h` and `30m`). | Catches budget-draining drift before customers complain. |
| **Post-mitigation recovery** (rollback deployed at minute 12) | Stays noisy until traffic completely normalizes. | Short `5m` / `30m` confirmation window drops below threshold and resolves the alert cleanly. | Keeps on-call status honest during active incidents. |

**Detecting drift after model or prompt updates:** Whenever you roll out a new model snapshot or prompt version, slice your core SLIs (`refusal_rate`, `max_tokens_truncation_rate`, `avg_output_tokens`, and tool-selection distribution) by both `model_id` and `prompt_version`. Global averages hide regressions during canary rollouts when the new version serves only `5%` of traffic.

---

### 3.4 Trace Analysis at Scale (`D3.3`)

High-volume AI products generate tens or hundreds of thousands of multi-turn traces every day. Keeping `100%` of every healthy trace wastes storage budgets, while uniform `1%` **head-based sampling** (deciding at the very start of the request) throws away `99%` of rare failures—including a `0.3%` cohort bug affecting only one enterprise customer.

**Use tail-based sampling instead:** Buffer each trace inside your OTel Collector until it finishes, then decide whether to keep it based on what actually happened:
1. **Keep `100%` of anomalous traces:** Any trace containing HTTP `4xx`/`5xx` errors, `stop_reason` in `("refusal", "max_tokens")`, latency above `p99`, or tool-call counts above your loop threshold.
2. **Keep `1%`–`5%` of healthy traces:** Retain a small random sample of fast, clean `end_turn` runs as your baseline cohort for comparison.

**Slice by failure cohorts:** Never stop at single-trace inspection. Aggregate sampled traces across **`tenant_id`**, **`model_id`**, **`prompt_version`**, **`tool_name`**, and **document type** (or retrieval corpus version). A hidden systemic bug—such as malformed scanned Portable Document Format (`PDF`) files from one tenant, or schema drift on a single MCP tool—jumps straight off the screen when grouped by cohort.

---

### 3.5 Complex Failure Diagnosis & Incident Learning Loops (`D4.1`–`D4.2`)

Multi-turn, multi-agent, and non-deterministic traces rarely hand you a neat stack trace. Apply two habits consistently:

1. **Walk the four fault boundaries in order** (matching Diagram 2.2):
   - **Data and state:** Did retrieval return empty, stale, or Access Control List (`ACL`)-filtered chunks? If the right chunk never reached the prompt, fix the index or filter rather than rewriting the prompt.
   - **Tool and retriever:** Did an MCP tool time out, return a `5xx`, or silently change its output schema?
   - **Agent harness:** Did your orchestration code hit a **mid-stream Server-Sent Events (`SSE`) error** after headers already opened with `HTTP 200 OK`? In streaming mode, a `529 overloaded_error` or `stop_reason == "max_tokens"` arrives inside the event stream *after* `HTTP 200 OK`, so always verify `message_stop` and inspect `stop_reason`. Also check for blind retries of `max_tokens`, stripped `ThinkingBlock` signatures, or dropped facts during compaction.
   - **Model output (including refusals as a failure class):** When `stop_reason == "refusal"`, **never retry the identical request blindly**. Treat refusals as a distinct failure class—determine whether the input genuinely violated safety policy, or whether an over-broad system instruction or poisoned tool output caused a false-positive refusal. To replay non-deterministic multi-agent bugs safely in staging, log `model_id`, `prompt_version`, `request-id`, tool arguments, and tool outputs on every turn.

2. **Execute a disciplined three-phase incident response:**
   - **Phase 1 — Mitigate first (Minutes 0–15):** Declare severity using concrete SLI impact, then **roll back immediately** to the last known-good `model_id` or `prompt_version`, flip a feature flag, or trip a circuit breaker. Never perform live prompt surgery directly in production during an active outage.
   - **Phase 2 — Isolate root cause (Minutes 15–60):** Walk the four boundaries using your captured traces and `request-id` values, then reproduce the defect in an isolated staging environment.
   - **Phase 3 — Close the learning loop (Blameless Postmortem):** Do not close an incident until three concrete artifacts exist: (a) a **deterministic regression eval case** added to your CI/CD golden suite so the exact failure cannot ship again, (b) a **monitoring and alerting fix** if customers caught the outage before your alerts did, and (c) an **updated runbook** showing the trace signature and rollback command.

---

## 4. Python 3.12+ Worked Example: Auditing Duplicate Spans & `ZDR` Leaks

The runnable example below uses the exact `detect_duplicate_otel_spans` diagnostic from [cert_diagnostics.py](../cert_diagnostics.py). It catches both double-instrumentation (`anthropic.sdk` stacked with `opentelemetry-instrumentation-genai-anthropic`) and raw prompt leaks when `ZDR` `NO_CONTENT` mode is enforced, using Python standard-library `unittest`.

```python
from __future__ import annotations

import unittest
from cert_diagnostics import detect_duplicate_otel_spans


class TestOtelZdrGate(unittest.TestCase):
    """Verify CI gate catches duplicate spans and ZDR content leaks."""

    def test_detects_double_instrumentation_and_prompt_leak(self) -> None:
        spans = [
            {
                "span_id": "sp-1",
                "trace_id": "tr-100",
                "instrumentation_scope": "anthropic.sdk",
                "attributes": {
                    "gen_ai.request.id": "req_01ABC",
                    "gen_ai.usage.input_tokens": 1200,
                },
            },
            {
                "span_id": "sp-2",
                "trace_id": "tr-100",
                "instrumentation_scope": "opentelemetry.instrumentation.genai.anthropic",
                "attributes": {
                    "gen_ai.request.id": "req_01ABC",
                    "gen_ai.input.messages": "Customer SSN 123-45-6789",
                },
            },
        ]
        report = detect_duplicate_otel_spans(spans, zdr_enforced=True)
        self.assertFalse(report.healthy)
        self.assertEqual(report.duplicate_clusters, (("sp-1", "sp-2"),))
        self.assertEqual(len(report.zdr_violations), 1)


if __name__ == "__main__":
    unittest.main()
```

Running this check inside CI stops misconfigured telemetry pipelines **before** they pollute production dashboards or expose sensitive text under `ZDR`.

---

## 5. Common Exam Traps

| Common Exam Trap | Why It Fails in Production | What the Winning Answer Does Instead |
|---|---|---|
| **Adding `opentelemetry-instrumentation-genai-anthropic` alongside `anthropic>=2.14.0` without disabling built-in tracing** | Emits two sibling spans sharing `trace_id` and `gen_ai.request.id`, doubling token and request metrics. | Standardize on a single instrumentation source and verify with a CI span audit. |
| **Turning off *all* OTel tracing to satisfy `ZDR` compliance** | Leaves you completely blind during outages and removes `request-id` support escalation. | Keep `NO_CONTENT` mode enabled so prompts/completions stay stripped while metadata (tokens, latency, `stop_reason`, `request-id`) flows. |
| **Assuming `ZDR` covers Message Batches or Covered Models safety retention** | Message Batches keep results for 29 days, and Covered Models retain flagged data for 30 days. | Match each endpoint against its documented retention boundary before routing regulated payloads. |
| **Alerting on static `error_rate > 1% for 1m` thresholds** | Wakes engineers over tiny traffic blips while ignoring steady `0.6%` leaks that drain the error budget. | Use multi-window burn-rate alerts (`14.4x` on `1h` AND `5m` to page; `6x` on `6h` AND `30m` for tickets). |
| **Using uniform `1%` head-based sampling on high-volume agents** | Drops `99%` of rare `0.3%` failure cohorts before you know the request failed. | Use tail-based sampling (`100%` of errors, refusals, truncations, slow/looping traces + `1%`–`5%` baseline). |
| **Editing the production prompt live during an outage** | Extends downtime and introduces unmeasured regressions without an eval baseline. | Roll back to the last known-good version first, then isolate the boundary, replay, and add a regression eval. |
| **Blindly retrying `stop_reason == "refusal"` or trusting `HTTP 200 OK` on SSE streams** | Refusals and truncated SSE frames fail deterministically on identical retries and waste spend. | Check `message_stop` and `stop_reason`; treat refusals as a distinct failure class to diagnose. |

---

## 6. Self-Test Questions (Collapsible Checkpoints)

### Question 1 — Duplicate Spans and `ZDR` Telemetry (`D3.1`)

After upgrading to `anthropic>=2.14.0`, a healthcare team reports that token usage dashboards suddenly doubled overnight, even though billing stayed flat. Their compliance officer also warns that raw patient messages may appear in traces under a strict Zero Data Retention (`ZDR`) policy. Which fix resolves **both** issues cleanly?

<details>
<summary>Show Answer &amp; Full Rationale</summary>

- **Domain & Main Topic:** `D3.1` — Telemetry and Instrumentation (single-source OTel tracing and `ZDR` `NO_CONTENT` capture).
- **Correct Answer:** **B** — Keep one instrumentation source (disable either the third-party `opentelemetry-instrumentation-genai-anthropic` package or built-in SDK tracing) and enforce OTel GenAI `v0.1.0` `NO_CONTENT` mode while retaining `gen_ai.request.id`, token/cache counts, latency, and `stop_reason`.
- **Why Other Options Are Incorrect:**
  - **Option A** (*Disable all OpenTelemetry export completely and rely solely on Anthropic billing invoices*): Incorrect because disabling telemetry destroys real-time observability, removes latency and `stop_reason` visibility, and loses the `request-id` values needed for incident escalation.
  - **Option C** (*Keep both instrumentation libraries active and divide dashboard token charts by two*): Incorrect because dividing by two breaks whenever a single span fails to emit, masks real cost spikes, and does nothing to stop raw patient messages from leaking into trace attributes.
  - **Option D** (*Use uniform `1%` sampling while keeping raw message capture enabled*): Incorrect because logging even `1%` of unredacted patient messages violates `ZDR` compliance, and sampling does not eliminate duplicate sibling spans.
- **When to Pick Which (Exam Hint):** Whenever a prompt describes **suddenly doubled token/request counts after upgrading `anthropic>=2.0`/`2.14.0`**, look for duplicate instrumentation scopes first—and pair `ZDR` with **`NO_CONTENT` metadata-only telemetry**, never with turning observability off.

</details>

---

### Question 2 — Multi-Window Burn-Rate Alerting (`D3.2`)

Your customer-support agent operates under a `99.9%` monthly (`720`-hour) availability SLO. After a minor prompt update, `refusal_rate` creeps up from `0.1%` to `0.6%` and stays there for two days. Engineers are also exhausted from weekly 3:00 a.m. pages caused by a static `error_rate > 1% for 1 minute` rule firing on tiny traffic blips. Which alerting redesign solves **both** problems?

<details>
<summary>Show Answer &amp; Full Rationale</summary>

- **Domain & Main Topic:** `D3.2` — Production Monitoring and Alerting (multi-window burn-rate alerting and SLO error budgets).
- **Correct Answer:** **C** — Replace the static rule with a fast-burn page at `14.4x` (`1h` AND `5m` windows both breached) and a slow-burn ticket at `6x` (`6h` AND `30m` windows both breached), segmented by `model_id` and `prompt_version`.
- **Why Other Options Are Incorrect:**
  - **Option A** (*Raise the static threshold to `error_rate > 5% for 1 minute`*): Incorrect because raising the static limit reduces blip noise only by hiding the steady `0.6%` refusal leak completely until the entire monthly error budget is exhausted.
  - **Option B** (*Lower the static threshold to `error_rate > 0.3% for 1 minute`*): Incorrect because a lower single-minute threshold dramatically increases false-positive 3:00 a.m. pages whenever a handful of requests fail together.
  - **Option D** (*Disable alerts for `refusal_rate` and alert only on HTTP `5xx` responses*): Incorrect because over-refusals arrive with `HTTP 200 OK` and silently break customer workflows without triggering transport error alerts.
- **When to Pick Which (Exam Hint):** Pair **`14.4x` (`1h` AND `5m`)** with **immediate paging** for hard outages, and **`6x` (`6h` AND `30m`)** with **daytime tickets** for slow budget-draining drift.

</details>

---

### Question 3 — Tail-Based Sampling & Cohort Slicing (`D3.3`)

Your document-analysis platform handles `200,000` agent traces per day. One enterprise tenant (`0.3%` of total traffic) reports that scanned PDFs frequently trap the agent in a 12-turn tool loop, yet your current `1%` uniform head-based trace sample shows zero examples of the bug. What should you change?

<details>
<summary>Show Answer &amp; Full Rationale</summary>

- **Domain & Main Topic:** `D3.3` — Trace Analysis at Scale (tail-based sampling and failure-cohort slicing).
- **Correct Answer:** **A** — Switch to tail-based sampling in the OTel Collector that retains `100%` of anomalous traces (errors, refusals, `max_tokens`, high latency, or excessive tool calls) plus a `1%`–`5%` baseline of healthy traces, and slice dashboards by `tenant_id`, `tool_name`, and document type.
- **Why Other Options Are Incorrect:**
  - **Option B** (*Store `100%` of all `200,000` daily traces indefinitely without filtering*): Incorrect because keeping every healthy trace creates unsustainable storage costs and buries rare failures under routine volume.
  - **Option C** (*Lower head-based sampling to `0.5%` to save money before investigating*): Incorrect because head-based sampling decides before the request finishes, making rare `0.3%` failure cohorts even less likely to be captured.
  - **Option D** (*Inspect a single random healthy trace from the existing `1%` sample to infer the bug*): Incorrect because healthy baseline traces do not exhibit the rare looping failure mode affecting that tenant's scanned PDFs.
- **When to Pick Which (Exam Hint):** Anytime a stem mentions a **rare percentage bug (`< 1%`) disappearing under uniform sampling**, the answer is **tail-based sampling + failure-cohort slicing** (tenant, model, prompt version, tool name, or document type).

</details>

---

### Question 4 — Mid-Incident Isolation & Learning Loop (`D4.1`–`D4.2`)

During a live deployment, a multi-turn billing agent starts emitting truncated JSON while returning `HTTP 200 OK` over Server-Sent Events (`SSE`). The retrieval span shows valid, up-to-date chunks, and the external Customer Relationship Management (`CRM`) tool returned `200 OK` with complete data. The Claude span shows `stop_reason == "max_tokens"`. What is the correct immediate sequence?

<details>
<summary>Show Answer &amp; Full Rationale</summary>

- **Domain & Main Topic:** `D4.1` & `D4.2` — Complex Failure Diagnosis and Incident Response Learning Loops.
- **Correct Answer:** **D** — Roll back or mitigate immediately to stop customer impact, classify the defect at the **agent harness boundary** (inspecting `message_stop` and `stop_reason` rather than trusting `HTTP 200 OK`, and stopping blind retries of `max_tokens`), and close the postmortem with a deterministic regression eval, a `max_tokens_truncation_rate` alert, and an updated runbook.
- **Why Other Options Are Incorrect:**
  - **Option A** (*Rewrite the system prompt directly in production to ask Claude for shorter JSON*): Incorrect because live prompt surgery during an active outage risks new regressions and treats a harness output-limit bug as a wording problem.
  - **Option B** (*Rebuild the vector index and re-embed all billing documents first*): Incorrect because the trace already proved retrieval returned valid, up-to-date chunks, so the data/state boundary is healthy.
  - **Option C** (*Add automatic exponential-backoff retries whenever truncated JSON appears*): Incorrect because `stop_reason == "max_tokens"` is deterministic under the same limit; retrying identically wastes tokens and doubles latency without producing complete JSON.
- **When to Pick Which (Exam Hint):** During an active incident, **mitigate/roll back first**, isolate the boundary using trace evidence (**never blame data or the model when the harness ignored `stop_reason`**), and always end with **three permanent artifacts**: regression eval, missing alert, and runbook update.

</details>

---

## 7. Related Study Resources

- [D3 — Observability and Production Monitoring](../Domain-Study-Guides/D3-Observability-Production-Monitoring.md) — Full Domain 3 syllabus, SLI formulas, and progressive worked examples.
- [D4 — Advanced Debugging and Incident Response](../Domain-Study-Guides/D4-Advanced-Debugging-Incident-Response.md) — Full Domain 4 syllabus, multi-turn trace triage, and incident runbook checklist.
- [cert_diagnostics.py](../cert_diagnostics.py) — Runnable Python 3.12+ implementations of `detect_duplicate_otel_spans` and `classify_stop_condition`.
- [Scenario Bank (`Scenarios.md`)](./Scenarios.md) — Full multi-constraint `CCDV-P` case studies across all eight exam domains.
