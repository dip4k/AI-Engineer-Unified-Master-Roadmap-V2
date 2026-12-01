# D2 — Production Integration, Reliability, and Knowledge Grounding (`20%`)

- **Exam Weight:** `20%` (~12 scored items — **highest-weighted domain**)
- **Verified Named Skills (`v1.0`):** `Reliability Engineering for Claude Services` · `Scale and Throughput Management` · `Production MCP and Change Management` · `Retrieval and Knowledge Grounding at Scale`
- **Canonical Core Modules:** [M01 Foundations](../../../../01-LLM-FOUNDATIONS/README.md) · [M02 Prompt Engineering](../../../../02-PROMPT-ENGINEERING/README.md) · [M04 RAG & Knowledge](../../../../04-RAG-AND-KNOWLEDGE-SYSTEMS/README.md) · [M05 Tools & MCP](../../../../05-TOOLS-API-AND-MCP/README.md) · [M09 Observability & SRE](../../../../09-OBSERVABILITY-AND-SRE/README.md) · [M10 Cost & Scale](../../../../10-COST-LATENCY-AND-SCALE/README.md)
- **Runnable Diagnostic:** [cert_diagnostics.py (`classify_stop_condition`)](../cert_diagnostics.py)

---

## 1. Why This Domain Matters in Production

Domain 2 carries the largest exam weight (`20%`) because integration failures are the number-one source of production outages. Retrying every error blindly turns a minor truncation or safety refusal into a retry storm and a billing spike. Similarly, assuming first-party Anthropic API features work identically on Amazon Bedrock, Google Vertex AI, or Microsoft Foundry breaks cross-cloud fallbacks at the worst possible moment.

---

## 2. Mental Model: Stop-Condition Branching & Cloud Parity

A resilient Claude integration treats every response and error as a **typed signal** rather than a generic "failed" boolean. Before retrying or failing over, inspect the HTTP status, error code, and `stop_reason`:

```mermaid
flowchart TD
    R["Claude API Response / Error"] --> C1{"HTTP 429 + enforced_spend_limit_reached?"}
    C1 -->|"Yes"| A1["Trip Circuit Breaker & Page Billing Owner (No Retry)"]
    C1 -->|"No"| C2{"HTTP 429 / 529 Transient?"}
    C2 -->|"Yes"| A2["Exponential Backoff + Jitter / Cross-Region Fallback"]
    C2 -->|"No"| C3{"stop_reason == max_tokens?"}
    C3 -->|"Yes"| A3["Raise Output Budget or Chunk Request (No Identical Retry)"]
    C3 -->|"No"| C4{"stop_reason == refusal?"}
    C4 -->|"Yes"| A4["Route to Safety-Handling Path (No Retry)"]
    C4 -->|"No"| A5["Normal Completion (end_turn / tool_use)"]
```

### Core Mechanics Across All Four Skills
1. **Reliability Engineering for Claude Services:** Distinguish transient rate limits (`429 rate_limit_error`, `529 overloaded_error`) from billing caps (`429 enforced_spend_limit_reached`), length stops (`stop_reason="max_tokens"`), context-window `400`s, and safety refusals (`stop_reason="refusal"`). Note that `/v1/messages` does **not** support `Idempotency-Key` headers, so application-level deduplication is required for side-effecting tool loops.
2. **Scale and Throughput Management:** Identify your **binding constraint** before scaling: Requests Per Minute (`RPM`), Input Tokens Per Minute (`ITPM` — which is cache-aware on Anthropic), Output Tokens Per Minute (`OTPM`), or batch economics. Use queueing and backpressure for interactive traffic, per-tenant token-bucket quotas to prevent noisy neighbors, and the **Message Batches API** (`50%` cost discount, up to `100,000` requests / `256 MB`, 24-hour window, 29-day retention) for non-interactive workloads.
3. **Production MCP and Change Management:** Under Model Context Protocol (`MCP` `2026-07-28`, Python `mcp>=2.0.0`), `FastMCP` was renamed to `MCPServer` (`from mcp.server import MCPServer`) and `streamablehttp_client` became `streamable_http_client`. Production remote MCP servers require OAuth 2.1 + Resource Indicators (`RFC 8707` / `RFC 9207`) + `Origin` validation, stateless `server/discover`, and strict tool-schema versioning. Gate model migrations (`claude-sonnet-4-5` retired `2026-11-30`; `claude-opus-4-5` retires `2027-01-22`) and prompt updates behind progressive canary rollouts with automated rollback.
4. **Retrieval and Knowledge Grounding at Scale:** Compare **Agentic Search** (iterative tool-driven grep/read, zero index staleness, higher latency) against **Retrieval-Augmented Generation (`RAG`)** (chunking, hybrid BM25 + dense vector + Reciprocal Rank Fusion (`RRF`), cross-encoder reranking, lower latency). Diagnose retrieval failures by stage: chunking/parsing (`docling`), embedding/recall (`Recall@K`), ranking (`nDCG@K`), or generation grounding (Citations API — note that Citations uses 1-indexed PDF pages and 0-indexed text chars, and is **incompatible** with `output_config={"format": ...}`).

---

## 3. Cloud Platform Feature Parity Matrix (Critical for Fallbacks)

Never configure a blind failover from the Anthropic first-party API to a cloud-hosted endpoint without checking feature parity:

| Feature / API | Anthropic 1st-Party API | Amazon Bedrock | Google Vertex AI | Microsoft Foundry |
|---|---|---|---|---|
| **Adaptive Thinking (`4.7+`/`5.x`)** | `GA` | `GA` (`InvokeModel`) | `GA` | `GA` |
| **Prompt Caching (`512`–`4,096` min)** | `GA` | `GA` | `GA` | `GA` |
| **`tool_search` (regex / BM25)** | `GA` | `GA` (`InvokeModel`) | `GA` | `GA` |
| **Dynamic Filtering / Agent Skills / Files API / Programmatic Tool Calling** | `GA` | Partial / varies | Partial / varies | **Returns `400`** |
| **Claude Managed Agents (`managed-agents-2026-04-01`)** | `Beta` | **Unavailable** | **Unavailable** | **Unavailable** |
| **Max Inline PDF Size** | `128 MB` (`500 MB` Files API) | `32 MB` (`4.5 MB` Converse) | `30–32 MB` | `32 MB` |

---

## 4. Python 3.12+ Implementation: Stop-Condition Router

Our runnable module [cert_diagnostics.py](../cert_diagnostics.py) implements `classify_stop_condition(...)`. Here is how a production gateway uses it to prevent retry storms:

```python
from cert_diagnostics import classify_stop_condition

events = [
    {"http_status": 429, "error_code": "rate_limit_error", "attempt": 2},
    {"http_status": 429, "error_code": "enforced_spend_limit_reached", "attempt": 1},
    {"stop_reason": "max_tokens"},
    {"stop_reason": "refusal"},
]

for ev in events:
    decision = classify_stop_condition(**ev)
    print(f"{decision.classification} -> {decision.action} (retry={decision.should_retry})")
```

---

## 5. Readiness Checklist

- [ ] Can classify `429` rate limit vs `429 enforced_spend_limit_reached` vs `529` vs `max_tokens` vs `refusal` in code and trace logs.
- [ ] Know the exact `mcp>=2.0.0` (`MCPServer`, `streamable_http_client`) and `2026-07-28` OAuth 2.1 security requirements.
- [ ] Can verify cloud parity before routing fallback traffic to Bedrock, Vertex AI, or Microsoft Foundry.
- [ ] Can isolate a RAG failure to ingestion/chunking, recall, reranking, or grounded citation generation.
