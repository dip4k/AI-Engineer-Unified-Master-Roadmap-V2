# D3 — Observability and Production Monitoring (`12%`)

- **Exam Weight:** `12%` (~7 scored items)
- **Verified Named Skills (`v1.0`):** `Telemetry and Instrumentation` · `Production Monitoring and Alerting` · `Trace Analysis at Scale`
- **Canonical Core Modules:** [M07 Evaluation Engineering](../../../../07-EVALUATION-ENGINEERING/README.md) · [M08 Security & Governance](../../../../08-AI-SECURITY-AND-GOVERNANCE/README.md) · [M09 Observability & SRE](../../../../09-OBSERVABILITY-AND-SRE/README.md)
- **Runnable Diagnostic:** [cert_diagnostics.py (`detect_duplicate_otel_spans`)](../cert_diagnostics.py)

---

## 1. Why This Domain Matters in Production

Traditional Application Performance Monitoring (`APM`) tracks HTTP status codes and CPU latency, which are blind to silent AI failures: a model returning `200 OK` with hallucinated facts, a prompt cache miss that doubles your bill, or an agent stuck in a 15-turn tool loop. Domain 3 tests your ability to instrument distributed traces under strict privacy rules, define meaningful Service Level Indicators (`SLIs`) and Service Level Objectives (`SLOs`), and mine high-volume traces for systemic regressions.

---

## 2. Mental Model: Privacy-Safe Telemetry & Multi-Window Alerting

Observability in Claude systems balances **debuggability** against **data minimization**. Under OpenTelemetry (`OTel`) GenAI Semantic Conventions (`semantic-conventions-genai` `v0.1.0`, `2026-11-21`), prompt and completion bodies default to `NO_CONTENT` so personally identifiable data is never exported by accident.

```mermaid
flowchart LR
    App["Python Service (anthropic>=2.14.0)"] -->|"Built-in OTel Span (Single Source)"| Col["OTel Collector"]
    Col -->|"ZDR=True: NO_CONTENT (Tokens, Latency, Cache, Request ID)"| TS["Trace & Metrics Store"]
    TS -->|"14.4x / 6x Burn-Rate Alerts"| Pager["On-Call Pager"]
    TS -->|"Stratified Failure-Cohort Sampling"| QA["Offline Eval & Regression Suite"]
```

### Core Mechanics Across All Three Skills
1. **Telemetry and Instrumentation:**
   - **Duplicate-Span Trap (`anthropic>=2.0`):** `anthropic>=2.14.0` ships built-in OTel tracing by default. Stacking `opentelemetry-instrumentation-genai-anthropic` without disabling one source creates duplicate spans per LLM call, inflating latency/cost aggregations.
   - **Zero Data Retention (`ZDR`) & Privacy:** Under `ZDR`, configure `NO_CONTENT` capture so `gen_ai.input.messages` and `gen_ai.output.messages` are omitted, while still emitting `gen_ai.request.id` (from the `request-id` header), `gen_ai.usage.input_tokens`, `cache_read_input_tokens`, `cache_creation_input_tokens`, `stop_reason`, and tool-call span names. Note that Message Batches (`29d` retention) and Covered Models safety mandates (`30d`) have distinct retention rules.
2. **Production Monitoring and Alerting:**
   - Define **SLIs** beyond HTTP 5xx: `cache_hit_ratio`, `tool_error_rate`, `refusal_rate`, `max_tokens_truncation_rate`, `tokens_per_task`, and `grounded_citation_rate`.
   - Use **multi-window burn-rate alerting** (`14.4x` 1h/5m fast burn for pages; `6x` 6h/30m slow burn for tickets) rather than static per-minute thresholds that misfire on spiky traffic.
   - Monitor **post-update drift**: track output length, refusal rate, and tool-selection distribution before and after every model or prompt rollout.
3. **Trace Analysis at Scale:**
   - Individual traces hide systemic patterns. Use **tail-based / failure-cohort sampling** (retain 100% of errors, refusals, high-latency tails, and multi-turn loops; sample 1–5% of healthy traffic) and aggregate by `prompt_version`, `model_id`, `tenant_id`, and `tool_name` to isolate cohorts driving regressions.

---

## 3. Python 3.12+ Diagnostic Example: Auditing OTel Spans

Use `detect_duplicate_otel_spans` from [cert_diagnostics.py](../cert_diagnostics.py) in CI or staging telemetry smoke tests to catch double-instrumentation and ZDR leaks before production rollout:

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

---

## 4. Readiness Checklist

- [ ] Know that `anthropic>=2.0` emits built-in OTel spans by default and must not be blindly stacked with `opentelemetry-instrumentation-genai-anthropic`.
- [ ] Can configure `ZDR`-compliant telemetry (`NO_CONTENT` default, retaining `request-id`, token/cache counters, and `stop_reason`).
- [ ] Can define LLM SLIs/SLOs with multi-window burn-rate alerting (`14.4x`/`6x`) and post-model-update drift checks.
- [ ] Can design stratified/tail-based trace sampling and failure-cohort aggregation for high-volume fleets.
