# M09 — Observability & SRE for AI Systems

- **Module ID:** `M09`
- **Tier:** `Core`
- **Prerequisites:** `M05` ([Tools, API & MCP](../05-TOOLS-API-AND-MCP/README.md)), `M06` ([Agents & Orchestration](../06-AGENTS-AND-ORCHESTRATION/README.md)), `M07` ([Evaluation Engineering](../07-EVALUATION-ENGINEERING/README.md)), `M08` ([AI Security & Governance](../08-AI-SECURITY-AND-GOVERNANCE/README.md))
- **Canonical Ownership Scope:** OpenTelemetry `semantic-conventions-genai v0.1.0` (`2026-11-21`, `Development` status, `SRC-058`, `SRC-069`) including the `anthropic>=1.14` / `2.x` duplicate-span trap (`SRC-005`, `SRC-069`), `429` spend-cap (`enforced_spend_limit_reached`) vs. `429` quota (`rate_limit_error`) vs. mid-stream SSE `529` (`overloaded_error`) error taxonomy + `request-id` correlation (`SRC-020`, `SRC-012`), Google SRE multi-window burn-rate SLOs (`14.4x` 1h/5m and `6x` 6h/30m, `SRC-059`), OTel Collector `transform`/`redaction` PII scrubbing, `tenacity` jittered backoff + external fleet-wide retry budgets (`SRC-059`), and incident runbooks.
- **Default Stack:** Python 3.12+ (stdlib `unittest`, `dataclasses`, `enum`, `collections`, `importlib.util`, `json`, `random`, `re`; optional `anthropic>=2.14.0,<3`, `opentelemetry-api`, `opentelemetry-instrumentation-genai-anthropic`, and `tenacity`)
- **Source Ledger IDs:** `SRC-004`, `SRC-005`, `SRC-012`, `SRC-020`, `SRC-023`, `SRC-052`, `SRC-058`, `SRC-059`, `SRC-069`
- **Last Verified Date:** `2026-11-30`

---

## 1. Overview and motivation

### Why this matters
In our **Insurance Claims AI (`P5` Observability & Incident Drill)**, an adjuster submits a batch of storm-damage claims at 08:00 Coordinated Universal Time (`UTC`). Suddenly, p99 latency spikes, token-cost dashboards show **2x** the actual Anthropic bill, raw claimant Social Security Numbers (`SSNs`: `123-45-6789`) appear in the observability backend, and an automated retry loop hammers a `429 enforced_spend_limit_reached` endpoint until the entire claims worker pool saturates.

Production AI systems fail operationally when teams treat Large Language Model (`LLM`) calls like ordinary stateless Representational State Transfer (`REST`) calls:
1. **Double-instrumented SDKs corrupt cost and latency telemetry:** Modern `anthropic` Python Software Development Kit (`SDK`) releases emit native OpenTelemetry (`OTel`) spans automatically whenever a global `TracerProvider` is registered. Stacking an external OTel GenAI instrumentor on top creates duplicate spans and double-counts `gen_ai.client.token.usage`.
2. **Prompts and tool payloads leak Personally Identifiable Information (`PII`) into logs and traces:** Without `NO_CONTENT` defaults and OTel Collector `transform` and `redaction` processors, sensitive claimant data and Application Programming Interface (`API`) keys (`sk-ant-...`) land in third-party Application Performance Monitoring (`APM`) storage—violating Zero Data Retention (`ZDR`) guarantees ([M08](../08-AI-SECURITY-AND-GOVERNANCE/README.md)).
3. **Treating every `429` as retryable triggers retry storms:** A `429` with `error.type="enforced_spend_limit_reached"` and no `retry-after` header is a hard organization spend cap. Retrying it wastes worker threads and delays incident escalation, whereas a mid-stream Server-Sent Events (`SSE`) `529 overloaded_error` arrives *after* HTTP `200 OK` and requires discarding partial output and retrying with full jitter.
4. **Naive error-rate alerts page too late or flap after recovery:** Single-window alerts either miss fast budget burns or keep paging after an incident recovers. Multi-window burn-rate Service-Level Objectives (`SLOs`: `14.4x` `1h AND 5m`; `6x` `6h AND 30m`) catch real outages without alert fatigue.

This module teaches you how to instrument, scrub, alert, and recover production AI workloads and verify every control offline in [telemetry_sre.py](./telemetry_sre.py).

### Prerequisites
- **Completed `M05`, `M06`, `M07`, and `M08`:**
  - SSE streaming lifecycle (`message_start`..`message_stop`) and HTTP/Model Context Protocol (`MCP`) error handling -> [M05 Tools, API & MCP](../05-TOOLS-API-AND-MCP/README.md).
  - Bounded agent loops and step budgets -> [M06 Agents & Orchestration](../06-AGENTS-AND-ORCHESTRATION/README.md).
  - Offline Continuous Integration (`CI`) evaluation gates (`pass^k`) -> [M07 Evaluation Engineering](../07-EVALUATION-ENGINEERING/README.md).
  - Threat modeling, Attribute-Based Access Control (`ABAC`), and Anthropic ZDR retention rules -> [M08 AI Security & Governance](../08-AI-SECURITY-AND-GOVERNANCE/README.md).
- **Explicit Scope Boundaries (Deferred to Other Modules):**
  - Token-bucket reservation/settlement, cache+batch cost stacking, and vLLM serving -> [M10 Cost, Latency & Scale Engineering](../10-COST-LATENCY-AND-SCALE/README.md).
  - Write-Ahead Log (`WAL`)/Temporal durable replay and long-horizon recovery -> [M11 Advanced Agents & Durability](../11-ADVANCED-AGENTS-AND-DURABILITY/README.md).

With the operational failure modes and scope boundaries clear, the next section defines the specific observability and Site Reliability Engineering (`SRE`) skills you will master.

---

## 2. Learning objectives

By the end of this module, you can:
1. **Explain** OpenTelemetry `semantic-conventions-genai` (`NO_CONTENT` defaults, `gen_ai.usage.input_tokens` semantics) and the native SDK duplicate-span trap.
2. **Compare** `429` quota (`rate_limit_error`), `429` spend-cap (`enforced_spend_limit_reached`), and mid-stream SSE `529` (`overloaded_error`) failure modes, plus `tenacity` per-call limits vs. fleet-wide retry budgets.
3. **Implement** an offline-reproducible Python 3.12+ SRE suite ([telemetry_sre.py](./telemetry_sre.py)) with `GenAISpanBuilder`, `detect_duplicate_span_conflict()`, `CollectorTelemetryScrubber`, `classify_api_failure()`, `MultiWindowBurnRateEvaluator`, and `RetryBudgetManager`.
4. **Evaluate** error-budget consumption using Google SRE multi-window burn-rate rules (`14.4x` 1h/5m and `6x` 6h/30m) without false stale-tail paging.
5. **Troubleshoot** double-counted token metrics, PII leakage in spans, retry storms, and post-`200 OK` SSE stream aborts using `request-id` (`req_...`) correlation.
6. **Design & Justify** an end-to-end observability, Collector PII redaction, and incident runbook architecture for regulated multi-cloud AI workloads.

Before diving into YAML pipelines and burn-rate math, let's build an intuitive mental model of how these five telemetry and resilience controls protect a live AI system.

---

## 3. Plain-language mental model

Think of AI observability and SRE as **running an airport air-traffic control tower with flight-data recorders**:

1. **OTel GenAI `v0.1.0` is the standardized flight-data recorder:** Every plane (`anthropic`, `aws.bedrock`, `gcp.vertex_ai`) logs the same core fields (`gen_ai.operation.name`, `gen_ai.request.model`, `gen_ai.usage.input_tokens`) while keeping passenger conversations off the public radar (`NO_CONTENT` default) unless explicitly authorized.
2. **The Duplicate-Span Trap is installing two transponders on the same aircraft:** When the `anthropic` SDK already broadcasts native OTel radar pings, bolting on `opentelemetry-instrumentation-genai-anthropic` makes air-traffic control count every flight—and every gallon of fuel—twice.
3. **OTel Collector `transform` + `redaction` is the customs checkpoint before telemetry leaves the hangar:** `transform` strips banned baggage (`delete_key`) and masks SSNs/API keys (`replace_pattern`), while `redaction` (`allowed_keys`) drops any unapproved suitcase on the tarmac.
4. **Multi-Window Burn-Rate (`14.4x` / `6x`) is the dual-sensor fire alarm:** A smoke detector (`5m` short window) *and* a heat sensor (`1h` long window) must both trigger before waking the fire chief—so a brief 30-second spike or an already-extinguished fire never causes a 03:00 AM false page.
5. **Retry Budgets are the runway capacity cap:** `tenacity` tells an individual pilot how long to circle (`wait_random_exponential` full jitter), while the `RetryBudgetManager` closes the holding pattern when retries exceed `10%` of fleet traffic so circling planes cannot crash the entire airport.

> **Where the analogy breaks:** Unlike physical aircraft that burn fuel linearly, a single `429` spend-cap response costs zero tokens to fail—yet retrying it in a tight loop consumes 100% of your application's worker threads and connection pools.

Now let's translate that control-tower model into concrete OpenTelemetry schemas, Collector pipelines, error-classification rules, and burn-rate thresholds.

---

## 4. Concepts and mechanics

### 4.1 OpenTelemetry GenAI `v0.1.0`
In November 2026, OpenTelemetry split GenAI conventions into the dedicated `semantic-conventions-genai` repository (`v0.1.0`, `Development` stability) (`SRC-058`, `SRC-069`):
- **`NO_CONTENT` Default:** Prompt and completion message bodies are **not** captured on spans or events by default. Teams must explicitly opt in via `OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT` (or `OTEL_INSTRUMENTATION_GENAI_CAPTURE_CONTENT`), and only when PII scrubbing is active.
- **Core Span Attributes:**
  - `gen_ai.operation.name`: `chat`, `embeddings`, `execute_tool`, `retrieval`, `invoke_agent`, or `create_agent`.
  - `gen_ai.provider.name`: `anthropic`, `aws.bedrock`, `gcp.vertex_ai`.
  - `gen_ai.request.model`: e.g., `claude-sonnet-5-5` (current 5.x) or `claude-sonnet-4-6` (legacy 4.x).
  - `gen_ai.usage.input_tokens`: **Includes uncached, cache-read, cache-creation, and multimodal input tokens** per `v0.1.0`.
- **Core Metrics:** `gen_ai.client.token.usage` (histogram) and `gen_ai.client.operation.duration` (histogram in seconds).

### 4.2 The Duplicate-Span Trap (`anthropic>=1.14` / `2.x`)
When a global `TracerProvider` is registered, `anthropic` (`v1.14.0+` through `2.x`) emits native OTel spans automatically (`SRC-005`, `SRC-069`). Stacking `opentelemetry-instrumentation-genai-anthropic` (`AnthropicInstrumentor().instrument()`) on top creates two spans per request and doubles token-usage metrics:

```mermaid
---
config:
  fontFamily: "Arial, sans-serif"
  flowchart:
    htmlLabels: false
    padding: 16
---
flowchart TD
    APP["App Code\n(Global TracerProvider)"] --> SDK["anthropic SDK\n>= 1.14 / 2.x"]
    SDK -->|"Native OTel Span"| COL["OTel Collector"]
    APP -->|"Stacked (BUG)"| INST["AnthropicInstrumentor"]
    INST -->|"Duplicate Span\n(2x tokens)"| COL
    SDK -.->|"Fix: ANTHROPIC_\nOPEN_TELEMETRY=false"| INST
```

- **Fix (choose one, never both):**
  1. **Preferred:** Remove `opentelemetry-instrumentation-genai-anthropic` (`AnthropicInstrumentor().instrument()`) and use native SDK OTel.
  2. **Alternative:** Set `ANTHROPIC_OPEN_TELEMETRY=false` in the environment *before* initializing `Anthropic()` if you standardize on the external OTel GenAI instrumentor.

### 4.3 OTel Collector PII Scrubbing (`transform` + `redaction`)
Defense-in-depth telemetry scrubbing runs in the OTel Collector pipeline before export (`SRC-058`):

```mermaid
---
config:
  fontFamily: "Arial, sans-serif"
  flowchart:
    htmlLabels: false
    padding: 16
---
flowchart TD
    RX["OTLP Receiver\n(Raw Spans)"] --> TR["transform Processor\n(delete_key & replace,\nerror_mode: ignore)"]
    TR --> RD["redaction Processor\n(allowed_keys fail-closed)"]
    RD --> BA["batch Processor"]
    BA --> EX["OTLP Exporter\n(Safe APM Backend)"]
```

1. **`transform` processor (OpenTelemetry Transformation Language, `OTTL`):** Uses `delete_key` to remove high-risk attributes (`gen_ai.prompt`, `http.request.header.x_api_key`) and `replace_pattern` to mask SSNs (`\b\d{3}-\d{2}-\d{4}\b`), `sk-ant-...` keys, Bearer tokens, and emails. Always configure `error_mode: ignore` so non-string attributes do not crash the Collector pipeline.
2. **`redaction` processor (fail-closed):** Enforces an `allowed_keys` allowlist (`allow_all_keys: false`)—any unexpected attribute added by a third-party library is dropped—plus `blocked_values` regexes as a second safety net.

```yaml
# OTel Collector pipeline: chain transform (error_mode: ignore) -> redaction (allowed_keys)
processors:
  transform:
    error_mode: ignore
    trace_statements:
      - context: span
        statements:
          - delete_key(attributes, "gen_ai.prompt")
          - delete_key(attributes, "gen_ai.completion")
          - delete_key(attributes, "http.request.header.x_api_key")
          - replace_pattern(attributes["error.message"], "\\b\\d{3}-\\d{2}-\\d{4}\\b", "[REDACTED_SSN]")
          - replace_pattern(attributes["error.message"], "sk-ant-[A-Za-z0-9_-]+", "[REDACTED_KEY]")
  redaction:
    allow_all_keys: false
    allowed_keys:
      - "gen_ai.operation.name"
      - "gen_ai.provider.name"
      - "gen_ai.request.model"
      - "gen_ai.usage.input_tokens"
      - "gen_ai.usage.output_tokens"
      - "anthropic.request_id"
      - "error.type"
      - "error.message"
    blocked_values:
      - "\\b\\d{3}-\\d{2}-\\d{4}\\b"
      - "sk-ant-[A-Za-z0-9_-]+"

service:
  pipelines:
    traces:
      receivers: [otlp]
      processors: [transform, redaction, batch]
      exporters: [otlp]
```

### 4.4 Anthropic Error & Rate-Limit Taxonomy + `request-id` Correlation
Every failed response or stream event carries a `request-id` (`req_...`) header/field that must be logged for Anthropic Support correlation (`SRC-020`, `SRC-012`):

| Failure Mode | HTTP Status / SSE | `error.type` & Headers | Retryable? | Required Action |
|---|---|---|---|---|
| **Quota Rate Limit** | `429` | `rate_limit_error`; `retry-after` present | **Yes** | Sleep `max(retry-after, full_jitter)` within fleet retry budget |
| **Spend Cap Exhausted** | `429` | `enforced_spend_limit_reached`; **`retry-after` absent** | **No** | **Fail fast**, log `request-id`, and **page Operations (`Ops`) / Financial Operations (`FinOps`)** immediately |
| **Pre-stream Overload** | `529` | `overloaded_error` | **Yes** | Retry with Full Jitter backoff or route to fallback model/region |
| **Mid-stream SSE Overload** | **`200 OK`** then `event: error` | `overloaded_error` inside SSE frame | **Yes** | Discard partial stream, log `request-id`, retry with Full Jitter / fallback |
| **Client Validation** | `400` / `422` | `invalid_request_error` (e.g., `budget_tokens` on `4.7+`/`5.x`) | **No** | Fail fast and fix request payload |

> **Why `budget_tokens` returns HTTP `400` on Claude `4.7+` and `5.x` (`SRC-004`):** Claude `4.7+` and `5.x` models (such as `claude-sonnet-5-5`) enforce adaptive thinking (`thinking.type="adaptive"` + `output_config.effort`) and reject legacy manual `budget_tokens` payloads with `400 invalid_request_error` (whereas `4.6` models like `claude-sonnet-4-6` still accepted both). Never retry `400` validation errors—migrate the request to `output_config.effort`.

### 4.5 Google SRE Multi-Window Burn-Rate Alerting
With a 30-day (`720h`) availability SLO of `99.9%` (`error_budget = 0.001`), a **burn rate** of `1.0x` consumes `100%` of the monthly budget in 30 days (`SRC-059`). Requiring **both** a long window and a short window (`AND`) ensures fast detection while eliminating stale-tail pages after recovery:

| Alert Tier | Burn Rate | Long Window `AND` Short Window | Error Rate Threshold (`99.9%` SLO) | 30-Day Budget Consumed | Action & Why `AND` Matters |
|---|---|---|---|---|---|
| **Fast Burn** | `14.4x` | `1h` `AND` `5m` | `1.44%` (`0.0144`) | `2.0%` in `1` hour (`14.4 / 720`) | **Page on-call:** Catches acute outages within minutes; `5m` prevents paging after recovery |
| **Slow Burn** | `6.0x` | `6h` `AND` `30m` | `0.60%` (`0.0060`) | `5.0%` in `6` hours (`36 / 720`) | **Page on-call:** Catches steady degradations below `14.4x` without flapping |
| **Low-Urgency Burn** | `3.0x` | `24h` `AND` `2h` | `0.30%` (`0.0030`) | `10.0%` in `24` hours (`72 / 720`) | **File ticket (no page):** Tracks chronic elevation for next-day triage |

### 4.6 Full-Jitter Backoff (`tenacity`) & Fleet-Wide Retry Budgets
- **Full Jitter (`wait_random_exponential`):** Sleeps `uniform(0, min(cap, base * 2^(attempt - 1)))`, spreading thundering herds evenly across the interval (`SRC-059`).
- **Critical `tenacity` Caveat:** `tenacity` enforces per-call limits (`stop_after_attempt(3) | stop_after_delay(10)`), but has **no built-in global ratio-based retry budget**. Pair `tenacity` with an external `RetryBudgetManager` (e.g., max `10%` retry-to-primary ratio in a sliding window) so an upstream outage cannot amplify into a cascading retry storm.

Now that you understand the telemetry schema, Collector scrubbing, error taxonomy, burn-rate math, and retry budgets, let's see how these components are implemented and tested offline in Python 3.12+.

---

## 5. Engineering patterns and implementation

### Recommended Python 3.12+ patterns
1. **Lazy Optional SDK Probing (`optional_sdk_status()`):** Probe `anthropic`, `opentelemetry`, and `tenacity` via `importlib.util.find_spec` wrapped in `try/except ModuleNotFoundError` so offline tests and CI runners never fail on missing optional packages.
2. **Typed Telemetry & Classification Contracts:** Use `@dataclass(frozen=True)` and `StrEnum` (`GenAIOperation`, `FailureKind`, `RecoveryAction`) so incident classifiers and OTel span builders are deterministic and unit-testable.
3. **External Retry Budget Wrapper:** Call `RetryBudgetManager.record_primary_request()` on every initial call and `request_retry()` before any `tenacity` or custom retry sleep.

```python
# PSEUDOCODE: Pairing tenacity per-call full jitter with external RetryBudgetManager
# (requires `pip install tenacity` when running live)
from tenacity import retry, stop_after_attempt, stop_after_delay, wait_random_exponential

@retry(
    stop=(stop_after_attempt(3) | stop_after_delay(10)),
    wait=wait_random_exponential(multiplier=0.5, max=8.0),
    reraise=True,
)
def call_claims_model_with_budget(budget_mgr, payload):
    budget_mgr.record_primary_request()
    # Inside retry callback / wrapper: check budget_mgr.request_retry(...) before sleeping
    return invoke_anthropic(payload)
```

### Worked example
The complete offline-reproducible `P5` Observability & SRE suite lives in [telemetry_sre.py](./telemetry_sre.py) and its 14-test `unittest` suite lives in [tests/test_telemetry_sre.py](./tests/test_telemetry_sre.py).

Run the incident drill and test suite:
```powershell
python 09-OBSERVABILITY-AND-SRE/telemetry_sre.py
python -m unittest discover -s 09-OBSERVABILITY-AND-SRE/tests -v
```

Exact expected output from `telemetry_sre.py`:
```json
{
  "optional_sdks": {
    "anthropic": true,
    "opentelemetry": false,
    "opentelemetry_genai_anthropic": false,
    "tenacity": false
  },
  "span_capture_mode": "NO_CONTENT",
  "span_input_tokens": 2500,
  "duplicate_span_conflict": true,
  "scrub_deleted_keys": [
    "gen_ai.prompt"
  ],
  "scrub_dropped_keys": [
    "claim.notes",
    "custom.debug_blob"
  ],
  "spend_cap_retryable": false,
  "sse_529_action": "retry_with_full_jitter_or_fallback",
  "burn_rate_alerts": [
    "fast_burn_14_4x_1h_5m"
  ],
  "retry_spend_allowed": false,
  "retry_sse_allowed": true,
  "retry_sse_backoff_seconds": 0.1619
}
```

Look closely at what that JSON drill confirms: `span_input_tokens` sums all `2,500` input tokens under `NO_CONTENT`, `duplicate_span_conflict` catches the stacked OTel instrumentor before metrics double, `CollectorTelemetryScrubber` deletes `gen_ai.prompt` and drops unlisted keys fail-closed, `spend_cap_retryable` is `false` so `retry_spend_allowed` immediately blocks retrying `429 enforced_spend_limit_reached`, and `MultiWindowBurnRateEvaluator` fires `fast_burn_14_4x_1h_5m`.

With the implementation verified, the decision guide below helps you choose the right instrumentation, scrubbing, and resilience trade-offs for your environment.

---

## 6. Alternatives and trade-offs

### Decision guide

| Option | Best When | Avoid When | Cost & Latency | Reliability & Complexity | Security & Ops Impact |
|---|---|---|---|---|---|
| **Native `anthropic` OTel (`v1.14+` / `2.x`)** | Single-provider Anthropic stack with global `TracerProvider` | Multi-provider apps needing identical custom span hooks across 4+ vendors | Zero extra wrapper overhead | Low complexity; avoids duplicate-span bugs | `NO_CONTENT` default; must still scrub custom attributes in Collector |
| **External `opentelemetry-instrumentation-genai-anthropic` (`ANTHROPIC_OPEN_TELEMETRY=false`)** | Polyglot/multi-provider OTel GenAI standardization | Stacked with native OTel enabled (causes 2x metrics) | Minimal wrapper overhead | Medium config discipline (must set env var before init) | Consistent `v0.1.0` attribute schema across providers |
| **OTel Collector `transform` + `redaction` (`allowed_keys`)** | Regulated PII (claims, HIPAA, GDPR/ZDR) | Local dev debugging where raw payloads are safe | Low Collector CPU (`< 2ms` async) | High reliability with `error_mode: ignore` | Fail-closed `allowed_keys` prevents accidental PII/key export |
| **Multi-window Burn-Rate (`14.4x` + `6x`)** | Production SLOs (`99.9%`+) needing low-noise paging | Tiny-traffic internal tools (`< 10 req/hr`, noisy ratios) | Zero runtime latency (async metrics) | Eliminates stale-tail false pages | Clear `2%` (1h) and `5%` (6h) error-budget burn visibility |
| **`tenacity` + `RetryBudgetManager` (`10%` cap)** | High-throughput APIs vulnerable to upstream `429`/`529` storms | Fire-and-forget batch jobs (use Batch API instead) | Adds bounded jitter (`0.5s–8s`) on retries only | Prevents cascading retry storms | Protects worker pools; fails fast on `429` spend caps |

Knowing these trade-offs makes it straightforward to diagnose the most common production observability and SRE failures.

---

## 7. Production and failure modes

### Production concerns & failure scenarios

1. **Double-Counted Token Metrics & Duplicate Spans**
   - **Symptom:** Billing dashboard shows `2x` token usage compared to Anthropic Console; traces show two nested `chat claude-sonnet-5-5` (or legacy `claude-sonnet-4-6`) spans per API call.
   - **Evidence:** `anthropic` (`2.14.0`) installed alongside `AnthropicInstrumentor().instrument()` with a registered global `TracerProvider`.
   - **Root cause:** Both native SDK OTel and the external GenAI instrumentor emit spans and increment `gen_ai.client.token.usage` (`SRC-005`, `SRC-069`).
   - **Immediate remediation & permanent fix:** Remove `AnthropicInstrumentor().instrument()` (or set `ANTHROPIC_OPEN_TELEMETRY=false` before client init) and gate CI with `detect_duplicate_span_conflict()`.
   - **Regression test & monitoring:** `test_duplicate_span_conflict_detected_on_sdk_2_14`; alert when trace span count per `anthropic.request_id > 1`.

2. **Retry Storm on `429` Spend Cap Exhaustion**
   - **Symptom:** Claims API worker threads hit `100%` utilization; p99 latency jumps to `30s+`; upstream calls fail immediately.
   - **Evidence:** Logs show `HTTP 429`, `error.type="enforced_spend_limit_reached"`, **`retry-after` header absent**, `request-id="req_spend_01"`.
   - **Root cause:** Generic retry decorator retries all `429` status codes without inspecting `error.type`, and lacks a fleet-wide retry budget (`SRC-020`, `SRC-059`).
   - **Immediate remediation & permanent fix:** Classify `enforced_spend_limit_reached` as non-retryable (`FAIL_FAST_PAGE_OPS`) via `classify_api_failure()`, and enforce `RetryBudgetManager(max_retry_ratio=0.10)`.
   - **Regression test & monitoring:** `test_429_spend_cap_never_retried_and_pages_ops` and `test_retry_budget_blocks_storm_and_honors_retry_after`; page FinOps/Ops immediately on any `enforced_spend_limit_reached` event.

3. **Silent Truncation from Mid-Stream SSE `529` After `200 OK`**
   - **Symptom:** Downstream parser receives partial JSON or truncated claim summary even though HTTP access logs recorded `200 OK`.
   - **Evidence:** SSE stream emits `event: error` with `{"type": "overloaded_error"}` mid-stream; `request-id` logged on stream open.
   - **Root cause:** Streaming responses commit HTTP `200 OK` on headers; overload errors arrive inside SSE frames and are missed by status-code-only checks (`SRC-012`).
   - **Immediate remediation & permanent fix:** Monitor SSE `event: error` frames, discard partial buffers, log `request-id`, and retry with Full Jitter or route to a fallback model/region.
   - **Regression test & monitoring:** `test_mid_stream_sse_529_after_http_200`; track `sse_mid_stream_error_rate` separately from HTTP `200` access logs.

4. **PII / API Key Leakage in Telemetry Backend**
   - **Symptom:** Security scan finds `123-45-6789` (SSN) and `sk-ant-...` in trace attributes.
   - **Evidence:** `OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT=true` enabled in prod without Collector `redaction`.
   - **Root cause:** Unscrubbed custom attributes and opt-in content capture exported directly to APM.
   - **Immediate remediation & permanent fix:** Revert to `NO_CONTENT` default and enforce `CollectorTelemetryScrubber` (`transform` `delete_key`/`replace_pattern` + `redaction` `allowed_keys` fail-closed).
   - **Regression test & monitoring:** `test_transform_and_redaction_scrub_pii_and_fail_closed`; run automated canary PII scan on staging traces.

### Common mistakes
- **Assuming `tenacity` prevents retry storms:** `tenacity` bounds *one* call, not *1,000 concurrent calls*. Always wrap with a fleet-wide `RetryBudgetManager`.
- **Counting only uncached tokens in `gen_ai.usage.input_tokens`:** Under OTel GenAI `v0.1.0`, `gen_ai.usage.input_tokens` must include cached and multimodal input tokens.
- **Paging on `1h` burn rate alone:** Without the `5m` short-window `AND` condition, a `5`-minute outage that already recovered will keep paging for the next `55` minutes.

With these operational traps covered, let's pin the current SDK versions, OpenTelemetry specifications, and cross-cloud correlation headers.

---

## 8. Claude ecosystem and current platform specifics

- **Verification Status & Date:** Verified `2026-11-30`.
  - `anthropic` Python SDK `2.14.0` (`GA`, `SRC-005`): Emits native OTel spans by default when a global `TracerProvider` is registered; disable via `ANTHROPIC_OPEN_TELEMETRY=false` if using `opentelemetry-instrumentation-genai-anthropic` (`SRC-069`).
  - OpenTelemetry `semantic-conventions-genai` `v0.1.0` (`Development` stability, tagged `2026-11-21`, `SRC-058`): `NO_CONTENT` default; `gen_ai.usage.input_tokens` includes cached + multimodal tokens.
  - Anthropic Rate Limits & SSE Streaming (`GA`, `SRC-020`, `SRC-012`): `429` quota (`rate_limit_error`, `retry-after`), `429` spend cap (`enforced_spend_limit_reached`, no `retry-after`), `529` (`overloaded_error`, can arrive mid-stream as SSE `event: error` after `200 OK`).

### Telemetry & Cloud Parity Matrix

| Capability | Anthropic Direct API | Amazon Bedrock | Google Vertex AI | Microsoft Foundry |
|---|---|---|---|---|
| **OTel `gen_ai.provider.name` (`v0.1.0`)** | `anthropic` | `aws.bedrock` | `gcp.vertex_ai` | `azure.ai.inference` / provider-specific |
| **Correlation ID Header** | `request-id` (`req_...`) | `x-amzn-requestid` | `x-goog-request-id` / Cloud Trace | `apim-request-id` / `x-ms-request-id` |
| **Spend-Cap vs. Quota Signal** | `429` `enforced_spend_limit_reached` vs `rate_limit_error` | Bedrock `ThrottlingException` / Service Quotas | Vertex `429 RESOURCE_EXHAUSTED` (Quota API) | Azure `429` TPM/RPM quota + subscription budget |
| **Native SDK OTel Conflict Risk** | High on `anthropic>=1.14` / `2.x` + `AnthropicInstrumentor` | `AnthropicBedrock` shares SDK OTel behavior | `AnthropicVertex` shares SDK OTel behavior | `AnthropicFoundry` / Azure Monitor OTel |
| **Safety/Retention Logging** | `NO_CONTENT` OTel + ZDR (`EFS Beta` CMK, `SRC-023`) | CloudWatch / S3 Model Invocation Logging (opt-in) | Cloud Logging / Vertex Model Monitoring | Azure Monitor / Diagnostic Settings |

---

## 9. Hands-on exercises

### 9.1 Beginner warm-up
- **Setup & Goal:** Run `python 09-OBSERVABILITY-AND-SRE/telemetry_sre.py` and inspect the JSON output. Verify why `span_input_tokens` equals `2500` when `uncached=420`, `cache_read=1800`, and `multimodal=280`.
- **Acceptance criteria & expected output:** Output prints `"span_capture_mode": "NO_CONTENT"` and `"span_input_tokens": 2500`, and `python -m unittest discover -s 09-OBSERVABILITY-AND-SRE/tests -v` passes all 14 tests.

### 9.2 Core implementation exercise
- **Setup & Goal:** Extend `CollectorTelemetryScrubber` in `telemetry_sre.py` to also mask US phone numbers (`\b\d{3}-\d{3}-\d{4}\b` -> `[REDACTED_PHONE]`) and add `>= 2` unit tests in `tests/test_telemetry_sre.py` verifying phone masking and `error_mode: ignore` on integer/boolean attributes.
- **Acceptance criteria, test instructions & solution rubric:**
  - **Pass:** All 14 existing tests + `>= 2` new tests pass via `python -m unittest discover -s 09-OBSERVABILITY-AND-SRE/tests -v`.
  - **Fail:** Phone numbers leak into `scrubbed_attributes` or non-string attributes raise `TypeError`.

### 9.3 Debugging or failure exercise
- **Broken artifact / failure symptom:** A staging `P5` service reports `2x` token usage in Grafana, and an incident drill shows workers retrying `HTTP 429` responses that lack a `retry-after` header.
- **Diagnosis & fix rubric:** Use `detect_duplicate_span_conflict(anthropic_sdk_version="2.14.0", global_tracer_provider_registered=True, genai_anthropic_instrumentor_enabled=True)` to prove `double_counted_metrics=True` and resolve via `ANTHROPIC_OPEN_TELEMETRY=false` (or removing `AnthropicInstrumentor`), and use `classify_api_failure(http_status=429, error_type="enforced_spend_limit_reached")` to enforce `retryable=False, page_ops=True`.

### 9.4 Architecture decision exercise
- **Constraints & SLA:** Design the `P5` Observability & Incident Response architecture for the Insurance Claims AI (`99.9%` 30-day availability SLO, strict ZDR on EU claims, `500` req/min peak).
- **Required ADR / trade-off rubric:** Write a 1-page ADR justifying: (a) native `anthropic` `2.14.0` OTel vs. external instrumentor, (b) `NO_CONTENT` + OTel Collector `transform`/`redaction` (`allowed_keys`), (c) `14.4x` (`1h/5m`) and `6x` (`6h/30m`) burn-rate paging thresholds, and (d) pairing `tenacity` full jitter with `RetryBudgetManager(max_retry_ratio=0.10)`.

### 9.5 Stretch challenge
- **Extended production constraint:** Add a `3.0x` (`24h` long `AND` `2h` short) ticket-level burn-rate rule (`severity="TICKET"`) to `MultiWindowBurnRateEvaluator` and verify that it sets `highest_severity="TICKET"` and `page_required=False` when neither `14.4x` nor `6x` fires.
- **Validation criteria:** All 14 existing tests + `>= 2` new tests pass offline via `python -m unittest discover -s 09-OBSERVABILITY-AND-SRE/tests -v`.

### Completion gate
Verify all 7 criteria before marking `M09` complete:
1. Explain OTel GenAI `v0.1.0` (`NO_CONTENT`, `input_tokens` summing) and the `anthropic>=1.14` / `2.x` duplicate-span trap.
2. Implement `telemetry_sre.py` in Python 3.12+ with span builder, conflict detector, Collector PII scrubber, error classifier, burn-rate evaluator, and retry-budget manager.
3. Pass all `unittest` cases (`python -m unittest discover -s 09-OBSERVABILITY-AND-SRE/tests -v`).
4. Diagnose double-counted metrics, `429` spend-cap retry storms, mid-stream SSE `529`, and PII trace leaks.
5. Complete the Exercise 9.4 ADR with explicit SLO, ZDR, and retry-budget trade-offs.
6. Pass Section 12 closed-book Q&A and all 3 scenarios.
7. Integrate the `P5` Observability & Incident Drill into your `P5` deliverable.

---

## 10. Certification lens

### Developer certification lens (`CCDV-F` / `CCDV-P`)
- **SDK Telemetry & Duplicate Spans (`SRC-005`, `SRC-069`):** Know that `anthropic>=1.14` (`2.14.0`) emits native OTel spans when a global `TracerProvider` is registered, and how `ANTHROPIC_OPEN_TELEMETRY=false` or removing `AnthropicInstrumentor` prevents double-counted metrics.
- **Error Handling & Streaming (`SRC-020`, `SRC-012`):** Distinguish `429 rate_limit_error` (honor `retry-after` + jitter) from `429 enforced_spend_limit_reached` (never retry, page ops) and mid-stream SSE `529 overloaded_error` (arrives after `200 OK`); always log `request-id` (`req_...`).

### Architect certification lens (`CCAR-P`)
- **SLOs, Burn Rates & Cascading Failures (`SRC-059`):** Justify Google SRE multi-window burn-rate paging (`14.4x` 1h/5m, `6x` 6h/30m) and fleet-wide retry budgets (`max_retry_ratio=0.10`) alongside `tenacity` per-call backoff.
- **Privacy-Preserving Observability & Cloud Parity (`SRC-058`, `SRC-023`):** Enforce `NO_CONTENT` defaults, Collector `transform`/`redaction` fail-closed scrubbing, and cloud-specific correlation IDs/logging across Anthropic, Bedrock, Vertex AI, and Foundry.

---

## 11. Summary and refresher

- **Key takeaways:**
  - **OTel GenAI `v0.1.0` (`SRC-058`):** `NO_CONTENT` by default; `gen_ai.usage.input_tokens` includes cached + multimodal tokens.
  - **Duplicate-Span Trap (`SRC-069`, `SRC-005`):** Never stack `AnthropicInstrumentor` on top of `anthropic>=1.14` / `2.x` native OTel without setting `ANTHROPIC_OPEN_TELEMETRY=false`.
  - **Collector PII Scrubbing:** Chain `transform` (`delete_key` / `replace_pattern`, `error_mode: ignore`) with fail-closed `redaction` (`allowed_keys`).
  - **Error Taxonomy (`SRC-020`, `SRC-012`):** Retry `429` quota (`retry-after`) and `529`/SSE `overloaded_error`; **never retry** `429 enforced_spend_limit_reached`; log `request-id` (`req_...`) on every failure.
  - **SRE Resilience (`SRC-059`):** Page on `14.4x` (`1h AND 5m`) and `6x` (`6h AND 30m`); pair `tenacity` full jitter with an external fleet-wide `RetryBudgetManager`.
- **Rules of thumb & decision checklist:**
  - [ ] Is only **one** OTel instrumentation path active (`native` OR `AnthropicInstrumentor` with `ANTHROPIC_OPEN_TELEMETRY=false`)?
  - [ ] Is `NO_CONTENT` enforced in production, with Collector `transform` + `redaction` scrubbing PII and keys?
  - [ ] Does the retry layer fail fast and page ops on `429 enforced_spend_limit_reached`?
  - [ ] Does the SSE stream consumer catch mid-stream `event: error` (`overloaded_error`) after `200 OK`?
  - [ ] Are `tenacity` retries bounded by a fleet-wide `RetryBudgetManager` (`<= 10%` retry ratio)?
- **Common traps:** Retrying `429` spend-cap errors; ignoring mid-stream SSE `529` after `200 OK`; double-counting tokens via stacked OTel instrumentors; paging on single-window error rates.

### Resources
1. **OpenTelemetry `semantic-conventions-genai` (`v0.1.0`, `2026-11-21`)** — OpenTelemetry (`T1`, Checked `2026-11-30`, `Development`): https://github.com/open-telemetry/semantic-conventions-genai/tree/main/docs/gen-ai — GenAI span/metric specs and `NO_CONTENT` default (`SRC-058`).
2. **`opentelemetry-instrumentation-genai-anthropic` & `anthropic` `2.14.0`** — OpenTelemetry / Anthropic (`T1`, Checked `2026-11-30`): https://pypi.org/project/opentelemetry-instrumentation-genai-anthropic/ & https://pypi.org/project/anthropic/2.14.0/ — Native OTel tracing and duplicate-span caveat (`SRC-069`, `SRC-005`).
3. **Anthropic Rate Limits & Streaming Errors** — Anthropic (`T1`, Checked `2026-11-30`): https://platform.claude.com/docs/en/api/rate-limits & https://platform.claude.com/docs/en/build-with-claude/streaming — `429` spend-cap vs. quota, mid-stream SSE `529`, `request-id` (`SRC-020`, `SRC-012`).
4. **Google SRE Workbook: Alerting on SLOs & AWS Builders' Library** — Google / AWS (`T1`, Checked `2026-11-30`): https://sre.google/workbook/alerting-on-slos — Multi-window burn-rate alerting (`14.4x` / `6x`), full jitter, and retry budgets (`SRC-059`).

---

## 12. Knowledge check and Q&A

### Questions

**Q1 (OTel GenAI `v0.1.0` Content Default — Objective 1):** What is the default content-capture behavior in OpenTelemetry `semantic-conventions-genai v0.1.0` (`SRC-058`)?
- A) Full prompt and completion bodies are exported on every span by default
- B) `NO_CONTENT` (metadata only); prompt/completion capture requires explicit opt-in via environment configuration
- C) Only system prompts are exported; user prompts are hashed
- D) Content is exported only on HTTP `500` errors

**Q2 (OTel `gen_ai.usage.input_tokens` Semantics — Objective 1):** Under OTel GenAI `v0.1.0` (`SRC-058`), if a Claude request uses `420` uncached input tokens, `1,800` cache-read tokens, and `280` multimodal image tokens, what value should `gen_ai.usage.input_tokens` record?
- A) `420` (uncached text only)
- B) `2,220` (uncached + cache-read only)
- C) `2,500` (all input tokens: uncached + cached + multimodal)
- D) `280` (multimodal tokens only)

**Q3 (Duplicate-Span Trap — Objective 1 & 5):** You upgrade `anthropic` to `2.14.0`, register a global `TracerProvider`, and keep `AnthropicInstrumentor().instrument()` enabled (`SRC-005`, `SRC-069`). Token dashboards immediately double. What is the cleanest fix?
- A) Divide `gen_ai.client.token.usage` by `2` in Grafana
- B) Remove `AnthropicInstrumentor().instrument()` (preferring native SDK OTel) OR set `ANTHROPIC_OPEN_TELEMETRY=false` before client initialization
- C) Disable `TracerProvider` in production
- D) Switch to `NO_CONTENT` mode

**Q4 (OTel Collector PII Scrubbing — Objective 3 & 5):** In an OTel Collector pipeline, why should you pair the `transform` processor (`error_mode: ignore`) with the `redaction` processor (`allowed_keys`)?
- A) `transform` deletes/masks known PII patterns safely without crashing on non-strings, while `redaction` fails closed by dropping any unapproved keys
- B) `redaction` encrypts payloads with KMS while `transform` compresses them
- C) `transform` replaces `TracerProvider` completely
- D) `allowed_keys` automatically enables `SPAN_AND_EVENT` capture

**Q5 (`429` Spend Cap vs. Quota — Objective 2 & 5):** An API call returns HTTP `429` with `error.type="enforced_spend_limit_reached"` and **no** `retry-after` header (`SRC-020`). What should `classify_api_failure()` and your worker do?
- A) Retry 5 times with `wait_random_exponential`
- B) Classify as non-retryable (`SPEND_CAP_EXHAUSTED`), fail fast, log `request-id`, and page Ops/FinOps
- C) Sleep `60` seconds and retry indefinitely
- D) Downgrade `NO_CONTENT` to `SPAN_AND_EVENT`

**Q6 (Mid-Stream SSE `529` — Objective 2 & 5):** Your streaming client receives HTTP `200 OK` headers, reads 12 SSE tokens, and then receives `event: error` with `overloaded_error` (`SRC-012`). How must your client handle this?
- A) Return the 12 partial tokens to the user as a complete response because HTTP status was `200`
- B) Discard the partial stream, log `request-id`, and retry with Full Jitter backoff or route to a fallback model
- C) Treat it as a `400` client validation error
- D) Ignore `event: error` frames

**Q7 (Multi-Window Burn-Rate Paging — Objective 4):** For a `99.9%` 30-day availability SLO (`error_budget = 0.001`), why does Google SRE (`SRC-059`) require **both** `1h >= 14.4x` **AND** `5m >= 14.4x` before paging?
- A) To ensure `50%` of the monthly budget is gone before alerting
- B) So a brief 1-minute glitch or an already-recovered outage does not trigger a false page while real `2%`/hour burns page within minutes
- C) Because Prometheus cannot query `1h` windows alone
- D) To disable slow-burn `6x` alerts

**Q8 (Slow-Burn Rule — Objective 4):** What window pair and 30-day budget consumption correspond to the Google SRE `6x` slow-burn page rule (`SRC-059`)?
- A) `1h` long `AND` `5m` short (`2%` budget)
- B) `6h` long `AND` `30m` short (`5%` budget)
- C) `24h` long `AND` `1h` short (`10%` budget)
- D) `7d` long `AND` `6h` short (`50%` budget)

**Q9 (`tenacity` Caveat & Retry Budgets — Objective 2 & 6):** Why is `tenacity` (`wait_random_exponential` + `stop_after_attempt(3)`) alone insufficient to prevent cascading retry storms during an upstream outage (`SRC-059`)?
- A) `tenacity` does not support Python 3.12+
- B) `tenacity` enforces per-call limits only and has no built-in global ratio-based retry budget across concurrent workers
- C) `wait_random_exponential` always sleeps `0` seconds
- D) `tenacity` automatically retries `400` errors

**Q10 (Correlation & Cloud Parity — Objective 5 & 6):** Which header should be logged on every Anthropic Direct API failure for support escalation, and what is its equivalent on Amazon Bedrock (`SRC-020`, `SRC-013`)?
- A) `request-id` (`req_...`) on Anthropic Direct; `x-amzn-requestid` on Amazon Bedrock
- B) `User-Agent` on both
- C) `ETag` on Anthropic Direct; `Content-Length` on Bedrock
- D) `Authorization` on both

### Scenario practice

**Scenario 1 (Easy — Duplicate Spans & PII Scrubbing):**
Your Insurance Claims AI (`anthropic==2.14.0`) shows `2x` token counts in traces and leaks `claim.raw_pdf_text` containing `SSN 123-45-6789` into your APM. Identify the two root causes and the exact `telemetry_sre.py` checks/fixes.

**Scenario 2 (Medium — `429` Spend Cap vs. Mid-Stream SSE `529`):**
During a storm surge, half your workers block retrying `429 enforced_spend_limit_reached` (no `retry-after`), while streaming workers emit truncated JSON after HTTP `200 OK` + SSE `event: error` (`overloaded_error`). Show how `classify_api_failure()` and `RetryBudgetManager` handle both failures.

**Scenario 3 (Hard — End-to-End `P5` SLO & Resilience Design):**
You operate a `99.9%` SLO Insurance Claims AI on Anthropic Direct + Bedrock fallback (`500` req/min). Over the last hour, `1h` error rate is `1.6%` (`160/10000`) and `5m` error rate is `1.8%` (`18/1000`). Compute the burn rates, state whether `MultiWindowBurnRateEvaluator` pages, and specify the full telemetry, Collector scrubbing, retry-budget, and fallback runbook.

---

### Answer key & distractor rationales

- **Q1: B.**
  - *Key evidence:* OTel `semantic-conventions-genai v0.1.0` (`SRC-058`) defaults to `NO_CONTENT` (metadata only) and requires explicit env opt-in.
  - *Distractors:* A, C, and D contradict the `NO_CONTENT` privacy default.
  - *Principle:* Telemetry must be privacy-safe by default.

- **Q2: C.**
  - *Key evidence:* Per `v0.1.0` (`SRC-058`), `gen_ai.usage.input_tokens` sums uncached (`420`) + cache-read (`1,800`) + multimodal (`280`) = `2,500`.
  - *Distractors:* A, B, and D omit required token categories.
  - *Principle:* Report total input token consumption consistently across providers.

- **Q3: B.**
  - *Key evidence:* `anthropic>=1.14` (`2.14.0`) emits native OTel spans when a global `TracerProvider` exists; remove `AnthropicInstrumentor` or set `ANTHROPIC_OPEN_TELEMETRY=false` (`SRC-005`, `SRC-069`).
  - *Distractors:* A masks broken instrumentation; C loses all tracing; D does not stop duplicate spans.
  - *Principle:* Maintain exactly one active OTel instrumentation path.

- **Q4: A.**
  - *Key evidence:* `transform` (`error_mode: ignore`) deletes/masks known keys/patterns safely, while `redaction` (`allowed_keys`) fails closed on unexpected keys.
  - *Distractors:* B, C, and D misstate Collector processor roles.
  - *Principle:* Combine pattern scrubbing with fail-closed allowlisting.

- **Q5: B.**
  - *Key evidence:* `429 enforced_spend_limit_reached` (no `retry-after`) is a hard spend cap (`SRC-020`); fail fast, log `request-id`, and page Ops/FinOps.
  - *Distractors:* A and C cause retry storms; D worsens PII exposure.
  - *Principle:* Never retry non-transient quota/spend-cap exhaustion.

- **Q6: B.**
  - *Key evidence:* Mid-stream SSE `overloaded_error` arrives after `200 OK` (`SRC-012`); discard partial output, log `request-id`, and retry with Full Jitter or fallback.
  - *Distractors:* A corrupts downstream data; C misclassifies `overloaded_error`; D drops errors silently.
  - *Principle:* Validate stream completion (`message_stop`), not just HTTP `200` headers.

- **Q7: B.**
  - *Key evidence:* Google SRE `14.4x` (`1h AND 5m`, `2%` budget) prevents stale-tail paging after recovery while catching fast burns (`SRC-059`).
  - *Distractors:* A, C, and D misstate the math and rationale.
  - *Principle:* Require both long and short windows to confirm active budget burn.

- **Q8: B.**
  - *Key evidence:* Google SRE slow-burn page is `6x` across `6h` long `AND` `30m` short (`5%` of 30-day budget, `SRC-059`).
  - *Distractors:* A is the fast-burn rule; C and D are not the standard `6x` page pair.
  - *Principle:* Pair fast (`14.4x`) and slow (`6x`) multi-window rules for complete SLO coverage.

- **Q9: B.**
  - *Key evidence:* `tenacity` bounds individual calls only; an external `RetryBudgetManager` (e.g., `10%` cap) is required to stop fleet-wide retry storms (`SRC-059`).
  - *Distractors:* A, C, and D are factually false.
  - *Principle:* Bound retries at both the per-call and fleet levels.

- **Q10: A.**
  - *Key evidence:* Log `request-id` (`req_...`) on Anthropic Direct (`SRC-020`) and `x-amzn-requestid` on Amazon Bedrock.
  - *Distractors:* B and C are non-correlation headers; D would log secrets.
  - *Principle:* Always log provider-specific request IDs for incident correlation.

#### Scenario Rubrics
- **Scenario 1:** (1) `detect_duplicate_span_conflict()` flags `anthropic==2.14.0` + global `TracerProvider` + `AnthropicInstrumentor` as `CRITICAL` (`double_counted_metrics=True`); fix by removing `AnthropicInstrumentor` or setting `ANTHROPIC_OPEN_TELEMETRY=false`. (2) `CollectorTelemetryScrubber.scrub()` deletes `claim.raw_pdf_text`, masks SSNs (`[REDACTED_SSN]`), and drops unlisted keys via `allowed_keys` fail-closed.
- **Scenario 2:** `classify_api_failure()` classifies `429 enforced_spend_limit_reached` as `SPEND_CAP_EXHAUSTED` (`retryable=False, page_ops=True`), so `RetryBudgetManager.request_retry()` immediately returns `allowed=False` without sleeping. For mid-stream SSE `overloaded_error` after `200 OK`, `classify_api_failure()` returns `MID_STREAM_SSE_OVERLOAD` (`retryable=True`), discarding partial output and approving a Full Jitter retry (or Bedrock fallback) as long as fleet retry ratio stays `<= 10%`.
- **Scenario 3:** For `slo_target=0.999` (`error_budget=0.001`), `1h` burn rate is `0.016 / 0.001 = 16.0x` and `5m` burn rate is `0.018 / 0.001 = 18.0x`. Both exceed `14.4x`, so `MultiWindowBurnRateEvaluator` triggers `fast_burn_14_4x_1h_5m` (`page_required=True`). Runbook: (1) Page on-call with `request-id`s, (2) verify single native OTel path + `NO_CONTENT` + Collector `transform`/`redaction`, (3) verify `RetryBudgetManager` caps retries at `10%`, and (4) fail fast on any `429` spend cap while routing `529` overloads to Bedrock fallback.
