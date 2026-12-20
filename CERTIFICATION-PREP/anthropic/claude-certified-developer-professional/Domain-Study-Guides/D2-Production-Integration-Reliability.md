# D2 — Production Integration, Reliability, and Knowledge Grounding (`20%`)

- **Exam Weight:** `20%` (~12 scored items of 60 scored items — **highest-weighted domain**)
- **Verified Named Skills (`v1.0`):** `Reliability Engineering for Claude Services` · `Scale and Throughput Management` · `Production MCP and Change Management` · `Retrieval and Knowledge Grounding at Scale`
- **Canonical Core Modules:** [M01 Foundations](../../../../01-LLM-FOUNDATIONS/README.md) · [M02 Prompt Engineering](../../../../02-PROMPT-ENGINEERING/README.md) · [M04 RAG & Knowledge](../../../../04-RAG-AND-KNOWLEDGE-SYSTEMS/README.md) · [M05 Tools & MCP](../../../../05-TOOLS-API-AND-MCP/README.md) · [M09 Observability & SRE](../../../../09-OBSERVABILITY-AND-SRE/README.md) · [M10 Cost & Scale](../../../../10-COST-LATENCY-AND-SCALE/README.md)
- **Runnable Diagnostic:** [cert_diagnostics.py (`classify_stop_condition`)](../cert_diagnostics.py)

---

## 1. Exam Scope & Objective Coverage Map

Domain 2 carries the largest exam weight (`20%`) because integration failures are the number-one source of production outages. Retrying every error blindly turns a minor truncation or safety refusal into a retry storm and a billing spike. Similarly, assuming first-party Anthropic Application Programming Interface (`API`) features work identically on Amazon Bedrock, Google Vertex AI, or Microsoft Foundry breaks cross-cloud fallbacks at the worst possible moment.

| Verified Named Skill (`CCDV-P v1.0`) | Guide Section | Scenarios | Diagnostics | Questions |
|---|---|---|---|---|
| **1. Reliability Engineering for Claude Services** | [§4.1 Reliability Engineering for Claude Services](#41-reliability-engineering-for-claude-services) | [Scenario Bank](../Scenario-Bank/Scenarios.md) | [Artifact Diagnostics](../Artifact-Diagnostics/Diagnostics.md) | [Question Bank](../Question-Bank/Questions.md) |
| **2. Scale and Throughput Management** | [§4.2 Scale and Throughput Management](#42-scale-and-throughput-management) | [Scenario Bank](../Scenario-Bank/Scenarios.md) | [Artifact Diagnostics](../Artifact-Diagnostics/Diagnostics.md) | [Question Bank](../Question-Bank/Questions.md) |
| **3. Production MCP and Change Management** | [§4.3 Production MCP and Change Management](#43-production-mcp-and-change-management) | [Scenario Bank](../Scenario-Bank/Scenarios.md) | [Artifact Diagnostics](../Artifact-Diagnostics/Diagnostics.md) | [Question Bank](../Question-Bank/Questions.md) |
| **4. Retrieval and Knowledge Grounding at Scale** | [§4.4 Retrieval and Knowledge Grounding at Scale](#44-retrieval-and-knowledge-grounding-at-scale) | [Scenario Bank](../Scenario-Bank/Scenarios.md) | [Artifact Diagnostics](../Artifact-Diagnostics/Diagnostics.md) | [Question Bank](../Question-Bank/Questions.md) |

---

## 2. Prerequisites

Before studying Domain 2 at the Professional level, ensure you know:

- **HTTP Status & Retry Fundamentals:** Why `HTTP 429` (rate limit) and `5xx` (server overload) are treated differently from `400 Bad Request`, and how exponential backoff with jitter prevents thundering herds ([M09 Observability & SRE](../../../../09-OBSERVABILITY-AND-SRE/README.md)).
- **Basic Model Context Protocol (`MCP`) Concepts:** How an MCP host/client discovers and invokes tools exposed by an MCP server ([M05 Tools & MCP](../../../../05-TOOLS-API-AND-MCP/README.md)).
- **Core Retrieval-Augmented Generation (`RAG`) Pipeline:** Document chunking, vector embeddings, and top-`K` similarity search ([M04 RAG & Knowledge](../../../../04-RAG-AND-KNOWLEDGE-SYSTEMS/README.md)).

---

## 3. Core Mental Model

A resilient Claude integration treats every response and error as a **typed signal** rather than a generic "failed" boolean. Before retrying, tripping a circuit breaker, or failing over to another region or cloud provider, inspect three things in order: the HTTP status code, the structured error code, and `stop_reason`.

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    R["Claude API\nResponse / Error"] --> C1{"HTTP 429 + enforced\nspend_limit_reached?"}
    C1 -->|"Yes"| A1["Trip Circuit Breaker &\nPage Billing (No Retry)"]
    C1 -->|"No"| C2{"HTTP 429 / 529\nTransient?"}
    C2 -->|"Yes"| A2["Exp. Backoff + Jitter /\nCross-Region Fallback"]
    C2 -->|"No"| C3{"stop_reason ==\nmax_tokens?"}
    C3 -->|"Yes"| A3["Raise Output Budget or\nChunk (No Identical Retry)"]
    C3 -->|"No"| C4{"stop_reason ==\nrefusal?"}
    C4 -->|"Yes"| A4["Route to Safety Path\n(No Retry)"]
    C4 -->|"No"| A5["Normal Completion\n(end_turn / tool_use)"]
```

Why does this branching model matter? Because in production, **only transient capacity errors (`429 rate_limit_error`, `529 overloaded_error`) should be retried identically**. Every other non-`end_turn` outcome requires a deterministic change—raising `max_tokens`, compacting context, alerting billing, or routing a refusal to a safe fallback.

---

## 4. Concepts & Technical Deep Dives

### 4.1 Reliability Engineering for Claude Services

**What it is & why it exists:** Reliability engineering ensures your service degrades gracefully when upstream capacity, spend caps, or model boundaries are hit, instead of amplifying failures into retry storms or silent data corruption.

**Mechanism & verified Anthropic behavior:**
- **Typed Error & Stop-Reason Classification:**
  - `HTTP 429` with `rate_limit_error` or `HTTP 529` (`overloaded_error`): Transient capacity limits. Retry with **exponential backoff + full jitter** (and honor `Retry-After` headers when present), or fail over to a secondary region/cloud.
  - `HTTP 429` with `enforced_spend_limit_reached`: A hard organization billing cap, **not** a transient quota blip. Retrying wastes compute and fails until the cap is raised. Trip a circuit breaker immediately and page the billing owner.
  - `HTTP 400` context-window overflow: Compact history or trim retrieved chunks before retrying; an identical retry always fails.
  - `stop_reason == "max_tokens"`: The output hit `max_tokens` (often truncating JSON mid-object). Do not retry identically; raise `max_tokens` or split the task into smaller chunks.
  - `stop_reason == "refusal"`: A safety policy refusal. Retrying identically repeats the refusal at extra cost; route to a deterministic safety-handling fallback.
- **No `Idempotency-Key` on `/v1/messages`:** The official Python Software Development Kit (`SDK`, `anthropic>=2.14.0`) defaults to `max_retries=2` and `timeout=600.0`, but `/v1/messages` does **not** support `Idempotency-Key` headers. If your agent executes side-effecting tools (payments, emails, database writes), you must implement **application-level deduplication** (an idempotent consumer key stored before tool execution).
- **Cloud Platform Feature Parity (Critical for Fallbacks):** Never configure a blind failover from Anthropic's first-party API to Amazon Bedrock, Google Vertex AI, or Microsoft Foundry without checking feature parity. Note that `GA` means **Generally Available** (production-ready, supported across standard SLAs):

| Feature / API | Anthropic 1st-Party API | Amazon Bedrock | Google Vertex AI | Microsoft Foundry |
|---|---|---|---|---|
| **Adaptive Thinking (`4.7+`/`5.x`)** | `GA` | `GA` (`InvokeModel`) | `GA` | `GA` |
| **Prompt Caching (`512`–`4,096` min)** | `GA` | `GA` | `GA` | `GA` |
| **`tool_search` (regex / BM25)** | `GA` | `GA` (`InvokeModel`) | `GA` | `GA` |
| **Dynamic Filtering / Agent Skills / Files API / Programmatic Tool Calling** | `GA` | Partial / varies | Partial / varies | **Returns `400`** |
| **Claude Managed Agents (`managed-agents-2026-04-01`)** | `GA` | `Public Preview` (AgentCore) | **Unavailable** | **Unavailable** |
| **Max Inline PDF Size** | `128 MB` (`500 MB` Files API) | `32 MB` (`4.5 MB` Converse) | `30–32 MB` | `32 MB` |

**When to use cross-region vs. cross-model vs. cross-platform fallback:**
- Use **cross-region fallback** first when one cloud region experiences `529` overload and feature parity is identical.
- Use **cross-model fallback** (for example, `claude-opus-5-5` -> `claude-sonnet-5-5`) when latency or capacity on the flagship model spikes and the fallback model meets your evaluation bar.
- Use **cross-platform fallback** (Anthropic 1st-party -> Bedrock/Vertex/Foundry) *only* through a **capability-aware gateway** that strips unsupported beta/first-party features (such as Files API or Agent Skills) or routes only compatible requests.

---

### 4.2 Scale and Throughput Management

**What it is & why it exists:** High-volume Claude workloads fail when teams scale blindly without identifying which quota dimension is actually choking their pipeline.

**Mechanism & verified Anthropic behavior:**
- **Four Binding Constraints:**
  1. **Requests Per Minute (`RPM`):** Total API calls per minute. Bites first on high-frequency, tiny-prompt workloads (e.g., classification).
  2. **Input Tokens Per Minute (`ITPM`):** Total uncached + cache-write input tokens per minute. On Anthropic, `ITPM` is **cache-aware**—cache-read tokens (`cache_read_input_tokens`) do not consume `ITPM` the same way uncached input tokens do, meaning high prompt-cache hit rates dramatically expand effective input throughput.
  3. **Output Tokens Per Minute (`OTPM`):** Total generated tokens per minute. Bites first on long-form generation or verbose reasoning workloads.
  4. **Batch Economics:** When interactive latency is not required, synchronous real-time calls waste both quota and money.
- **Queueing, Backpressure & Multi-Tenant Isolation:** Protect interactive user traffic from bulk background jobs by placing bulk jobs behind a bounded queue with explicit backpressure (returning `429` or `202 Accepted` early rather than timing out). Enforce **per-tenant token-bucket quotas** so one noisy-neighbor tenant cannot exhaust the organization's shared `RPM`/`ITPM`/`OTPM` pool.
- **Message Batches API:** For asynchronous workloads (overnight document extraction, bulk evaluations, offline indexing), use the **Message Batches API**: **`50%` cost discount**, up to **`100,000` requests or `256 MB`** per batch, **24-hour** processing window, **29-day** result retention, and stackable with prompt caching on shared system/rubric prefixes.

---

### 4.3 Production MCP and Change Management

**What it is & why it exists:** Model Context Protocol (`MCP`) servers connect Claude to live enterprise systems. In production, unauthenticated MCP servers, breaking tool-schema changes, and unguarded model upgrades cause silent regressions or security breaches.

**Mechanism & verified Anthropic behavior:**
- **MCP `2026-07-28` Specification & Python SDK `mcp>=2.0.0` (`2.3.0`):**
  - `FastMCP` was renamed to **`MCPServer`** (`from mcp.server import MCPServer`), and `streamablehttp_client` became **`streamable_http_client`**.
  - The `2026-07-28` spec introduces a **stateless core** (`server/discover` for capability discovery, `Mcp-Method` and `Mcp-Name` headers) so horizontal load balancers can route requests without sticky sessions.
  - **Production Security:** Remote MCP servers must enforce **OAuth 2.1** with **Resource Indicators (`RFC 8707` / `RFC 9207`)** (binding tokens to the exact MCP server audience so a stolen token cannot be replayed elsewhere) and strict **`Origin` header validation** to block Cross-Site Request Forgery (`CSRF`) and DNS-rebinding attacks.
- **Tool & Schema Versioning:** Never mutate an existing MCP tool's required parameters or output shape in place while live agents depend on it. Version tools explicitly (e.g., `create_invoice_v1`, `create_invoice_v2`) or add only optional fields with defaults, and pin tool definitions/hashes in your gateway.
- **Model Version Migrations & Progressive Rollout:** Models retire on fixed schedules (for example, `claude-sonnet-4-5` retired `2026-11-30`; `claude-opus-4-5` is deprecated and retires `2027-01-22`). Never flip 100% of production traffic to a new model or prompt in one shot. Run offline regression evals first (catching breaking behavior changes such as `4.7+`/`5.x` rejecting `budget_tokens`), then deploy via **canary rollout** (`5% -> 25% -> 100%`) with automated rollback triggers on refusal-rate, schema-miss, or latency spikes.

---

### 4.4 Retrieval and Knowledge Grounding at Scale

**What it is & why it exists:** Production knowledge assistants fail when they either hallucinate unsupported claims or retrieve stale, cross-tenant, or poorly chunked documents.

**Mechanism & verified Anthropic behavior:**
- **Agentic Search vs. Retrieval-Augmented Generation (`RAG`):**
  - **Agentic Search** gives Claude tools (`Grep`, `Read`, `search_files`) to explore a repository or knowledge base iteratively. It has **zero index staleness** and high precision on structured code/docs, at the cost of higher latency and multi-turn token usage.
  - **RAG** pre-indexes chunks into a search engine and retrieves top-`K` passages in one fast step before generation. It delivers **lower, predictable latency** and scales to millions of documents, but requires an ingestion/freshness pipeline.
- **Modern Hybrid RAG Stack:**
  1. **Layout-Aware Parsing & Chunking:** Use layout-aware parsers (such as `docling` `DocumentConverter` + `HybridChunker`) so tables and section headers stay intact rather than splitting mid-row.
  2. **Hybrid Search + Reciprocal Rank Fusion (`RRF`):** Combine **Best Matching 25 (`BM25`)** lexical search (which excels at exact error codes, SKUs, and part numbers) with **dense vector embeddings** (which capture semantic synonyms), fused via `RRF` (`1 / (k + rank)`).
  3. **Filter-Before-Retrieval for Multi-Tenancy:** Always enforce Access Control List (`ACL`) and tenant metadata filters *inside* the vector/search query (for example, `qdrant-client` `Prefetch` + `AcornSearchParams` or `pgvector` `hnsw.iterative_scan`), never post-filtering in Python after top-`K` retrieval (which leaks or starves results).
  4. **Cross-Encoder Reranking:** Retrieve top 50–100 candidates cheaply, then rerank with a cross-encoder down to top 5–10 before passing to Claude.
- **Grounding & Citations API:** Require explicit source citations and uncertainty declarations ("Not found in provided documents") when evidence is missing. When using Anthropic's **Citations API**, remember two verified constraints: PDF citations use **1-indexed pages** while plain-text citations use **0-indexed character offsets**, and the Citations API is **incompatible with `output_config={"format": ...}`** (structured outputs) in the same request—run a two-step pipeline (cite first, extract JSON second) if you need both.
- **Stage-by-Stage Failure Diagnosis:** Isolate RAG bugs by checking spans in order: (1) Ingestion/Freshness (was the 2026 PDF indexed and ACL-tagged?), (2) Recall (`Recall@K`: did the right chunk enter the top 50?), (3) Ranking (Normalized Discounted Cumulative Gain `nDCG@K`: did the reranker push it into the top 5?), (4) Grounding (did Claude ignore or contradict the retrieved chunk?).

---

## 5. Progressive Worked Examples (Python 3.12+)

### Example 1 (Minimal): Stop-Condition-Aware Retry & Circuit Breaker

This minimal Python 3.12+ example combines `cert_diagnostics.classify_stop_condition` with a lightweight circuit breaker so transient `429`/`529` errors back off cleanly while `enforced_spend_limit_reached` trips the breaker immediately.

```python
from __future__ import annotations

from dataclasses import dataclass
import time
from cert_diagnostics import classify_stop_condition


@dataclass
class CircuitBreaker:
    """Simple state-machine circuit breaker for upstream Claude endpoints."""

    failure_threshold: int = 3
    cooldown_seconds: float = 30.0
    consecutive_failures: int = 0
    opened_at: float | None = None

    def allow_request(self) -> bool:
        if self.opened_at is None:
            return True
        if (time.monotonic() - self.opened_at) >= self.cooldown_seconds:
            # Half-open probe allowed after cooldown
            self.opened_at = None
            self.consecutive_failures = 0
            return True
        return False

    def trip_immediately(self) -> None:
        self.opened_at = time.monotonic()

    def record_success(self) -> None:
        self.consecutive_failures = 0
        self.opened_at = None

    def record_transient_failure(self) -> None:
        self.consecutive_failures += 1
        if self.consecutive_failures >= self.failure_threshold:
            self.opened_at = time.monotonic()


def handle_api_outcome(
    breaker: CircuitBreaker,
    *,
    http_status: int | None = None,
    error_code: str | None = None,
    stop_reason: str | None = None,
    attempt: int = 1,
) -> str:
    if not breaker.allow_request():
        return "FAST_FAIL_CIRCUIT_OPEN"

    decision = classify_stop_condition(
        http_status=http_status,
        error_code=error_code,
        stop_reason=stop_reason,
        attempt=attempt,
    )
    if decision.classification == "spend_cap_reached":
        breaker.trip_immediately()
        return "CIRCUIT_TRIPPED_PAGE_BILLING"
    if decision.should_retry:
        breaker.record_transient_failure()
        return f"RETRY_IN_{decision.recommended_backoff_seconds:.1f}s"
    if decision.classification == "normal_completion":
        breaker.record_success()
    return decision.action


if __name__ == "__main__":
    cb = CircuitBreaker()
    print(handle_api_outcome(cb, http_status=429, error_code="rate_limit_error", attempt=2))
    print(handle_api_outcome(cb, http_status=429, error_code="enforced_spend_limit_reached"))
    print(handle_api_outcome(cb, http_status=200, stop_reason="end_turn"))  # Blocked while open
```

**Why this works & edge cases:** Separating `spend_cap_reached` from `rate_limit_error` prevents burning retry budgets against a hard billing wall. Edge case: in multi-worker deployments, store circuit-breaker state in shared Redis/memory rather than per-process globals so all workers stop hammering an exhausted quota together.

### Example 2 (Production): Versioned `MCPServer` with OAuth Audience & Origin Validation

This example demonstrates a production-ready `MCPServer` (`mcp>=2.3.0`) pattern with explicit tool versioning (`lookup_order_v2`), `Origin` header validation, and OAuth 2.1 `RFC 8707` audience verification before tool execution.

```python
from __future__ import annotations

from dataclasses import dataclass

# Production imports when `mcp>=2.3.0` is installed:
# from mcp.server import MCPServer
# mcp_server = MCPServer("orders-mcp", stateless_http=True)


@dataclass(frozen=True)
class McpSecurityConfig:
    """OAuth 2.1 + RFC 8707 Resource Indicator + Origin allowlist config."""

    expected_audience: str = "https://mcp.internal.example.com/orders"
    allowed_origins: frozenset[str] = frozenset({"https://app.internal.example.com"})


def validate_mcp_request(
    *,
    origin: str | None,
    token_audience: str | None,
    config: McpSecurityConfig,
) -> None:
    """Enforce Origin check and RFC 8707 Resource Indicator audience binding."""
    if origin not in config.allowed_origins:
        raise PermissionError(f"Rejected untrusted Origin header: {origin!r}")
    if token_audience != config.expected_audience:
        raise PermissionError(
            f"OAuth token audience mismatch: got {token_audience!r}, "
            f"expected {config.expected_audience!r} (RFC 8707 violation)."
        )


def lookup_order_v2(order_id: str, tenant_id: str, include_line_items: bool = False) -> dict:
    """Versioned MCP tool preserving backward compatibility via additive optional args."""
    # Application-level idempotency/tenant check happens before DB query
    if not order_id.startswith("ORD-"):
        raise ValueError("Invalid order_id format; expected 'ORD-...'")
    result = {"order_id": order_id, "tenant_id": tenant_id, "status": "shipped", "schema": "v2"}
    if include_line_items:
        result["line_items"] = [{"sku": "SKU-101", "qty": 1}]
    return result


if __name__ == "__main__":
    cfg = McpSecurityConfig()
    validate_mcp_request(
        origin="https://app.internal.example.com",
        token_audience="https://mcp.internal.example.com/orders",
        config=cfg,
    )
    print(lookup_order_v2("ORD-5512", tenant_id="tenant-acme", include_line_items=True))
```

**Why this works & edge cases:** Validating `Origin` blocks browser-based CSRF/DNS-rebinding against local or internal MCP endpoints, while checking `RFC 8707` audience binding ensures a token minted for another service cannot be replayed against `orders-mcp`. Versioning as `lookup_order_v2` with additive optional parameters (`include_line_items=False`) prevents breaking older agent prompts during canary rollouts.

---

## 6. Decision Frameworks & Constraint-Flip Scenarios

| Decision Dimension | Choose Option A | Choose Option B |
|---|---|---|
| **Throughput Strategy** | **Message Batches API** (`50%` off, 24h SLA) for bulk offline jobs. | **Real-time `/v1/messages` + Prompt Caching** for interactive user latency. |
| **Knowledge Retrieval** | **Agentic Search** when corpus changes every minute and latency can span multiple turns. | **Hybrid RAG (BM25 + Dense + RRF + Reranker)** for sub-second latency across large corpora. |
| **Cross-Cloud Failover** | **Capability-Aware Gateway** stripping unsupported beta/1st-party flags before routing. | **Same-Platform Multi-Region** when full 1st-party or Bedrock feature parity is required. |

### Constraint-Flip Scenarios

1. **Flip 1 — Quota Bottleneck Shift (`RPM` vs. `ITPM`):** *Initial design:* A nightly 50,000-contract analysis pipeline runs at `15%` of its `RPM` limit and assumes it has plenty of headroom. *Constraint flip:* Jobs start failing with `HTTP 429` because each contract is 25K tokens, saturating `ITPM` (`Input Tokens Per Minute`). **Decision:** Move the non-interactive job to the **Message Batches API** (`50%` discount, separate batch queue) and stack **prompt caching** on the shared legal rubric prefix.
2. **Flip 2 — Stale RAG Answers After Document Upload:** *Initial design:* Users report the support bot cites 2024 refund rules even though 2026 PDFs were uploaded yesterday. *Constraint flip:* Engineers want to rewrite the system prompt to say "Always prefer 2026 rules." **Decision:** Do *not* touch the prompt yet—inspect retrieval spans first (`Recall@K`, ingestion timestamps, and metadata freshness filters) to verify the 2026 chunks were actually parsed, ACL-tagged, and ranked into `top_k`.
3. **Flip 3 — Citations + Strict JSON Output Requirement:** *Initial design:* A compliance pipeline passes `citations={"enabled": True}` and `output_config={"format": ...}` in a single `messages.create()` call and receives `HTTP 400`. *Constraint flip:* Both verified page citations and strict JSON schema output are mandatory. **Decision:** Split into a **two-step pipeline**: Step 1 generates the grounded answer with Citations enabled; Step 2 extracts the strict JSON schema from Step 1's cited output.

---

## 7. Failure Modes & Troubleshooting

| Symptom | Likely causes | Evidence to inspect | Correct diagnosis | Recommended fix | Exam trap |
|---|---|---|---|---|---|
| **Retry storm & billing spike on `429`** | Retrying `enforced_spend_limit_reached` or `max_tokens` blindly | Error payload `error.type`, `stop_reason`, retry logs | Non-transient stop condition treated as transient rate limit | Classify errors via `classify_stop_condition`; trip breaker on spend cap; raise `max_tokens` on truncation | Assuming every `HTTP 429` is a transient rate limit |
| **Cross-cloud failover returns `HTTP 400`** | Sending `Files API`, `Agent Skills`, `dynamic filtering`, or `programmatic tool calling` to Microsoft Foundry | Request payload, target provider logs, `400` body | Platform feature-parity mismatch | Use a capability-aware gateway to strip/adapt unsupported features or fail over to a parity-compatible region | Assuming Anthropic 1st-party features work identically on all clouds |
| **Duplicate charges/tickets after timeout** | Retrying `/v1/messages` with `Idempotency-Key` expecting server-side tool dedupe | HTTP headers, tool execution logs | `/v1/messages` ignores `Idempotency-Key`; tool ran twice on retry | Implement application-level idempotency keys in your tool execution store | Assuming `/v1/messages` supports `Idempotency-Key` |
| **RAG misses exact SKU/error codes (`ERR-4092`)** | Dense-only vector search without lexical matching | `Recall@K` on exact-match queries vs. semantic queries | Semantic embeddings blur rare alphanumeric identifiers | Add **Hybrid Search (`BM25` + dense vector + `RRF`)** and cross-encoder reranking | Increasing chunk size instead of adding lexical `BM25` search |
| **Cross-tenant data leak or empty results** | Applying tenant `ACL` filter in Python *after* vector `top_k` | Vector query filter payload, returned doc metadata | Post-filtering drops unauthorized docs, leaving 0–1 results (or leaks if buggy) | Enforce **filter-before-retrieval** inside the vector/search engine | Relying on prompt instructions ("only show tenant X") for access control |

---

## 8. What Candidates Commonly Confuse

| Concept A | Concept B | Difference | How to identify in a scenario | Memory aid |
|---|---|---|---|---|
| **`429 rate_limit_error`** | **`429 enforced_spend_limit_reached`** | `rate_limit_error` is transient quota pressure (retry with backoff); `enforced_spend_limit_reached` is a hard billing cap (trip breaker, no retry). | Scenario shows `429` persisting even at low traffic or mentions monthly budget cap. | **"Rate = Backoff; Spend Cap = Break & Page."** |
| **`FastMCP` (`mcp<2.0`)** | **`MCPServer` (`mcp>=2.0` / `2.3.0`)** | `FastMCP` was renamed to `MCPServer` (`from mcp.server import MCPServer`) and `streamablehttp_client` to `streamable_http_client`. | Scenario tests current `2026-07-28` MCP Python SDK imports and stateless `server/discover`. | **"v2.0+ = `MCPServer` + `streamable_http_client`."** |
| **Agentic Search** | **Hybrid RAG** | Agentic search uses iterative tool calls (`Grep`/`Read`) with zero index staleness; Hybrid RAG pre-indexes chunks for low-latency top-`K` retrieval. | Scenario contrasts real-time freshness/multi-turn latency vs. sub-second latency on static/indexed docs. | **"Agentic = Fresh & Iterative; RAG = Fast & Indexed."** |
| **PDF Citations** | **Text Citations** | PDF citations are **1-indexed** by page; plain-text citations are **0-indexed** by character offset. | Scenario asks why a PDF citation or character slice is off by 1. | **"PDF Pages start at 1; Text Chars start at 0."** |

---

## 9. Active Recall, Flashcards & Teach-Back Prompts

*Answer every question before checking the Answer Key below.*

1. **Active Recall — Throughput:** Your application uses `10%` of `RPM` and `20%` of `OTPM`, but hits `HTTP 429` constantly during a 20,000-document overnight classification job. What is the binding constraint, and which two Anthropic features solve it together?
2. **Active Recall — Cloud Parity:** You configure automatic failover from Anthropic 1st-party API to Microsoft Foundry for an agent that uses the `Files API` and `Agent Skills`. What happens during failover?
3. **Active Recall — MCP Security:** Why is validating an OAuth 2.1 token's signature alone insufficient for a remote MCP server, and what `RFC` standard fixes it?
4. **Teach-Back Prompt:** Explain to a backend engineer why post-filtering vector search results by `tenant_id` in Python causes both recall collapse and security risk, and what to do instead.
5. **Flashcard — Citations + Structured Outputs:** What happens if you enable `citations` and `output_config={"format": ...}` in the same `/v1/messages` call?

### Active Recall Answer Key

1. **Throughput:** `ITPM` (`Input Tokens Per Minute`) is the binding constraint. **Solution:** Move the overnight job to the **Message Batches API** (`50%` discount, 24h window) and stack **prompt caching** on the shared classification instructions/rubric.
2. **Cloud Parity:** Microsoft Foundry returns **HTTP `400`** because it does not support `Files API`, `Agent Skills`, dynamic filtering, or programmatic tool calling. A capability-aware gateway is required.
3. **MCP Security:** Without audience binding, a valid token minted for Service A could be replayed against MCP Server B (confused-deputy/token-replay attack). **`RFC 8707` (Resource Indicators)** binds the OAuth 2.1 token to the exact MCP server URI.
4. **Teach-Back:** If you fetch `top_k=5` globally and then filter in Python for `tenant_id == "acme"`, all 5 global matches might belong to other tenants, leaving `"acme"` with 0 results (recall collapse)—or a coding bug could leak another tenant's chunk. Always use **filter-before-retrieval** inside the vector/search engine.
5. **Citations + Structured Outputs:** It returns **HTTP `400`** (they are incompatible in a single request). Run a two-step pipeline: cite first, then extract structured JSON.

---

## 10. Mastery Checklist & Remediation

- [ ] Can classify `429 rate_limit_error`, `429 enforced_spend_limit_reached`, `529`, `max_tokens`, and `refusal` and wire a circuit breaker without retry storms → *If unsure, review [§4.1](#41-reliability-engineering-for-claude-services) and [§5 Example 1](#example-1-minimal-stop-condition-aware-retry--circuit-breaker).*
- [ ] Can verify cloud feature parity across Anthropic 1st-party, Amazon Bedrock, Google Vertex AI, and Microsoft Foundry → *If unsure, review the parity table in [§4.1](#41-reliability-engineering-for-claude-services).*
- [ ] Can diagnose `RPM` vs. `ITPM` vs. `OTPM` vs. Batch bottlenecks and design per-tenant quotas → *If unsure, review [§4.2](#42-scale-and-throughput-management) and [§6 Flip 1](#constraint-flip-scenarios).*
- [ ] Can build a `MCPServer` (`mcp>=2.3.0`) with OAuth 2.1 (`RFC 8707`), `Origin` checks, versioned tools, and canary model rollouts → *If unsure, review [§4.3](#43-production-mcp-and-change-management) and [§5 Example 2](#example-2-production-versioned-mcpserver-with-oauth-audience--origin-validation).*
- [ ] Can design a hybrid RAG pipeline (`docling`, `BM25` + dense + `RRF`, filter-before-retrieval, reranking, Citations API) and isolate failures by stage → *If unsure, review [§4.4](#44-retrieval-and-knowledge-grounding-at-scale).*

---

## 11. Sources & Version Notes

*Verified against `RESEARCH/SOURCE-LEDGER.md` on `2026-12-01`.*

- **Official requirement (`CCDV-P v1.0`):** Domain 2 weight (`20%`) and four named skills verified in `Claude_Certified_Developer-Professional_Exam_Guide.pdf` (pp. 5–6).
- **Officially documented behavior:** Rate limits (`RPM`/`ITPM`/`OTPM`, cache-aware `ITPM`), `enforced_spend_limit_reached`, `529` overload, and no `Idempotency-Key` on `/v1/messages` — [Rate Limits](https://platform.claude.com/docs/en/api/rate-limits) and [Python SDK `anthropic` `2.14.0`](https://pypi.org/project/anthropic/2.14.0/).
- **Officially documented behavior:** Message Batches API (`50%` discount, `100k` requests / `256 MB`, 24h window, 29d retention) and Citations API (1-indexed PDF, 0-indexed text, incompatible with `output_config.format`) — [Batch Processing](https://platform.claude.com/docs/en/build-with-claude/batch-processing) and [Citations](https://platform.claude.com/docs/en/build-with-claude/citations).
- **Officially documented behavior:** Cloud parity (Foundry `400`s, Managed Agents 1st-party only, PDF size limits) — [Claude on Amazon Bedrock](https://platform.claude.com/docs/en/build-with-claude/claude-on-amazon-bedrock).
- **Officially documented behavior:** MCP `2026-07-28` specification (`server/discover`, OAuth 2.1 + `RFC 8707`/`9207`, `Origin` validation) and Python SDK `mcp` `2.3.0` (`MCPServer`, `streamable_http_client`) — [MCP Specification 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28) and [PyPI `mcp`](https://pypi.org/project/mcp/).
- **Engineering best practice:** Hybrid RAG (`docling`, `BM25` + `RRF`, `qdrant-client`/`pgvector` filter-before-retrieval, cross-encoder reranking) — [Qdrant Hybrid Queries](https://qdrant.tech/documentation/concepts/hybrid-queries/) and [Elasticsearch RRF](https://www.elastic.co/guide/en/elasticsearch/reference/current/rrf-retriever.html).
