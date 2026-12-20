# Cross-Domain Deep-Dive: Production Reliability, Cloud Parity, Throughput & Remote MCP (`CCDV-P` D2.1–D2.3)

- **Exam Track:** Claude Certified Developer – Professional (`CCDV-P v1.0`, Domain 2: `20%` of scored items)
- **Primary Skills Covered:** `Reliability Engineering for Claude Services` · `Scale and Throughput Management` · `Production MCP and Change Management`
- **Related Repo Guides:** [D2 Production Integration & Reliability Study Guide](../Domain-Study-Guides/D2-Production-Integration-Reliability.md) · [Production Scenario Bank (`Scenarios.md`)](./Scenarios.md) · [Runnable Diagnostics (`cert_diagnostics.py`)](../cert_diagnostics.py)

---

## 1. Why This Matters

A prototype that calls Claude from a laptop only has to work once. A production service that serves thousands of users across multiple cloud regions has to survive rate limits, billing caps, mid-stream network drops, cloud feature mismatches, noisy background jobs, breaking tool updates, and model retirements—all without duplicating side effects or burning budget on useless retries.

Think of a production Claude integration like **air-traffic control combined with power-grid circuit breakers**. Air-traffic controllers never give every plane the exact same radio instruction. A plane circling in temporary bad weather gets a holding pattern (a timed retry with backoff). A plane with low fuel gets diverted immediately to an alternate runway (a capability-verified fallback cloud). A plane trying to land on a closed runway is told never to retry that approach (a hard block such as a spend cap, invalid request, or safety refusal). Meanwhile, power-grid circuit breakers automatically trip when a line hits a hard fault so one overloaded neighborhood does not black out the entire city.

That is the entire mental model behind Domain 2 (`20%`, the highest-weighted domain on the `CCDV-P` exam): **treat every Claude response, error, cloud endpoint, quota pool, and tool call as a typed contract rather than a generic boolean.**

---

## 2. Stop-Condition Branching: Simple to Production

When a call to the Claude Messages Application Programming Interface (`API`) does not return a normal final answer, the worst mistake an engineer can make is wrapping the call in a blanket `while True: retry()` loop. Retrying the wrong failure turns a small incident into a billing spike, a thundering-herd outage, or a silent safety bypass.

The safe pattern is to inspect three signals in order: the Hypertext Transfer Protocol (`HTTP`) status code, the structured error code, and the `stop_reason` field on the response. The flowchart below maps the exact decision tree for production traffic.

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    S["API Response or\nStream Event"] --> E1{"HTTP 429 and\nspend_limit_reached?"}
    E1 -->|"Yes"| A1["Trip Circuit Breaker\nAlert Billing Team"]
    E1 -->|"No"| E2{"HTTP 429 or 529\n(or SSE Error)?"}
    E2 -->|"Yes"| A2["Backoff + Jitter or\nFail Over Region"]
    E2 -->|"No"| E3{"HTTP 400 Context\nOverflow?"}
    E3 -->|"Yes"| A3["Compact History or\nTrim Chunks First"]
    E3 -->|"No"| E4{"HTTP 404 Retired\nModel ID?"}
    E4 -->|"Yes"| A4["Route to Active Model\nWith Param Mapping"]
    E4 -->|"No"| E5{"stop_reason equals\nmax_tokens?"}
    E5 -->|"Yes"| A5["Raise Output Cap or\nChunk the Task"]
    E5 -->|"No"| E6{"stop_reason equals\nrefusal?"}
    E6 -->|"Yes"| A6["Route to Safe Fallback\nDo Not Retry"]
    E6 -->|"No"| E7{"stop_reason equals\npause_turn?"}
    E7 -->|"Yes"| A7["Send Response Back to\nContinue Loop"]
    E7 -->|"No"| A8["Process end_turn or\ntool_use Result"]
```

### Understanding Each Stop Condition

| Condition / Signal | What Actually Happened | Should You Retry Identically? | Correct Production Action |
|---|---|---|---|
| `HTTP 429` (`rate_limit_error`) | Your organization temporarily exceeded Requests Per Minute (`RPM`), Input Tokens Per Minute (`ITPM`), or Output Tokens Per Minute (`OTPM`). | Yes, with care | Wait using exponential backoff plus full jitter, honor any `Retry-After` header, or fail over to a secondary region or model. |
| `HTTP 429` (`enforced_spend_limit_reached`) | Your workspace hit a hard monthly or daily billing cap configured by finance or administration. | Never | Trip a circuit breaker immediately so traffic stops hammering the API, then page the billing owner to raise or reset the cap. |
| Mid-stream Server-Sent Events (`SSE`) `529` after `HTTP 200` | The HTTP response headers succeeded with `200 OK`, and the stream started, but upstream capacity overloaded mid-generation and emitted an SSE `error` event. | Yes, as a new request | Do not assume `HTTP 200` guarantees completion. Parse SSE event types continuously, discard or checkpoint partial output cleanly, and retry the call with backoff. |
| `stop_reason = "max_tokens"` | Claude reached the configured `max_tokens` output ceiling and stopped mid-thought, which often produces truncated JavaScript Object Notation (`JSON`). | Never | Increase `max_tokens` for the request or split the generation into smaller sequential chunks. Retrying identically reproduces the same truncation. |
| `stop_reason = "refusal"` | A safety classifier or model policy declined the request on policy grounds. | Never | Route the turn to a deterministic safety-handling fallback or human review path. Retrying repeats the refusal and wastes tokens. |
| `stop_reason = "pause_turn"` | A server-side tool loop reached its internal turn boundary before finishing and paused execution cleanly so your caller can decide whether to continue. | No (continue, not retry) | Inspect the turn count against your loop budget, then pass the assistant response back in the next Messages request to let the server tool continue. |
| `HTTP 400` (context overflow) | The combined size of tools, system prompt, conversation history, and retrieved chunks exceeds the model's context window. | Never | Compact older turns, apply tool-result clearing, or trim lower-ranked retrieved chunks before issuing a fresh request. |
| `HTTP 404` (retired model) | Your caller requested a model identifier that has passed its retirement date (for example, `claude-sonnet-4-5` retired on `2026-11-30`). | Never | Update configuration to an active model (such as `claude-sonnet-5-5`) after running parameter normalization and regression checks. |

### Minimal Python 3.12+ Stop-Condition Classifier

Before building a full gateway, start with a small, pure function that converts raw API signals into an explicit decision. Notice how this mirrors the production implementation in [cert_diagnostics.py](../cert_diagnostics.py) and stays completely testable with Python's standard library `unittest` module.

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class StopDecision:
    action: str
    should_retry: bool

def classify_stop(
    http_status: int | None,
    error_code: str = "",
    stop_reason: str = "",
) -> StopDecision:
    code, stop = error_code.lower(), stop_reason.lower()
    if http_status == 429 and code == "enforced_spend_limit_reached":
        return StopDecision("TRIP_BREAKER_PAGE_BILLING", should_retry=False)
    if http_status in (429, 529) or code in ("rate_limit_error", "overloaded_error"):
        return StopDecision("BACKOFF_WITH_JITTER", should_retry=True)
    if http_status == 400 and "context" in code:
        return StopDecision("COMPACT_AND_TRIM", should_retry=False)
    if http_status == 404 and "model" in code:
        return StopDecision("MIGRATE_MODEL_ID", should_retry=False)
    if stop == "max_tokens":
        return StopDecision("RAISE_CAP_OR_CHUNK", should_retry=False)
    if stop == "refusal":
        return StopDecision("ROUTE_SAFETY_FALLBACK", should_retry=False)
    if stop == "pause_turn":
        return StopDecision("CONTINUE_SERVER_TOOL", should_retry=False)
    return StopDecision("PROCEED_NORMAL", should_retry=False)
```

> **Tip:** For a full version that also computes exponential backoff delays and handles unknown errors fail-closed, inspect `classify_stop_condition()` in [cert_diagnostics.py](../cert_diagnostics.py). Note also that the official Python Software Development Kit (`SDK`, `anthropic>=2.14.0`) defaults to `max_retries=2` and `timeout=600.0`, which helps with transient `429` and `529` responses at the HTTP layer, but it cannot recover from `enforced_spend_limit_reached`, context overflow, or mid-stream truncation without application-level handling.

---

## 3. Cloud-Platform Parity & Capability-Aware Failover

Once your service handles stop conditions locally, the next natural instinct is to add a backup cloud provider—for example, failing over from Anthropic's first-party (`1P`) API to Amazon Bedrock, Google Vertex AI, or Microsoft Foundry when one provider experiences a regional outage.

**Blind cross-cloud failover is one of the most common production outage causes.** First-party features and managed betas do not ship simultaneously across every hyperscaler. If your primary payload uses a feature that the backup cloud does not support, 100% of your failover requests will crash with `HTTP 400 Bad Request` during the exact incident when you need the backup most.

The diagram below shows how a **capability-aware gateway** evaluates required features before choosing a healthy fallback target.

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    R["Incoming Claude\nRequest Payload"] --> G["Capability-Aware\nRouting Gateway"]
    G --> Q1{"Requires Managed\nAgents?"}
    Q1 -->|"Yes"| T1["Anthropic 1P API (GA)\nor Bedrock Preview"]
    Q1 -->|"No"| Q2{"Uses Files API, Skills,\nPTC, or Dyn. Filter?"}
    Q2 -->|"Yes"| T2["Route to 1P API or\nStrip Before Foundry"]
    Q2 -->|"No"| Q3{"Inline PDF Larger\nThan 32 MB?"}
    Q3 -->|"Yes"| T3["Route to 1P API or\nChunk Before Cloud"]
    Q3 -->|"No"| T4["Fail Over Freely to\nBedrock, Vertex, Foundry"]
```

### Verified Cloud Feature Parity Matrix (`SRC-013`)

Note that **`GA`** means **Generally Available** (supported for production workloads under standard service agreements), and **Public Preview** means accessible for early production evaluation with evolving service guarantees.

| Feature or Platform Limit | Anthropic First-Party (`1P`) API | Amazon Bedrock | Google Vertex AI | Microsoft Foundry |
|---|---|---|---|---|
| **Claude Managed Agents** | `GA` | Public Preview (via AgentCore) | Unavailable | Unavailable |
| **Files API** | `GA` (up to `500 MB` files) | Varies / not identical to `1P` | Varies / not identical to `1P` | Rejects with `HTTP 400` |
| **Agent Skills** | `GA` | Partial / varies | Partial / varies | Rejects with `HTTP 400` |
| **Dynamic Filtering** | `GA` | Partial / varies | Partial / varies | Rejects with `HTTP 400` |
| **Programmatic Tool Calling (`PTC`)** | `GA` | Partial / varies | Partial / varies | Rejects with `HTTP 400` |
| **Adaptive Thinking (`4.7+` / `5.x`)** | `GA` | `GA` (`InvokeModel`) | `GA` | `GA` |
| **Prompt Caching (`512`–`4,096` token floors)** | `GA` | `GA` | `GA` | `GA` |
| **`tool_search` (regex / BM25)** | `GA` | `GA` (`InvokeModel`) | `GA` | `GA` |
| **Max Inline PDF Size** | `128 MB` (`500 MB` Files API) | `32 MB` (`4.5 MB` on `Converse`) | `30–32 MB` (`100` visual pages) | `32 MB` |

When designing failover tiers, always prefer this order:
1. **Cross-region failover first** within the same platform, because feature parity and payload schemas are identical.
2. **Cross-model failover second** (for example, `claude-opus-5-5` down to `claude-sonnet-5-5`), provided the fallback model passes your offline evaluation bar for the task.
3. **Cross-platform failover third**, strictly behind a capability-aware gateway that either strips and emulates unsupported features (converting Agent Skills to explicit `system` instructions or chunking large PDFs below `32 MB`) or routes only parity-safe traffic to that cloud.

---

## 4. Throughput, Backpressure, Multi-Tenant Quotas & Batch Economics

Even when every request succeeds and every cloud supports your features, high-volume workloads fail when teams ignore **which quota dimension actually saturates first**. Three real-time rate limits govern throughput:

- **Requests Per Minute (`RPM`):** Counts total API calls per minute. This ceiling bites first on high-frequency, short-prompt workloads such as spam triage or quick classification.
- **Input Tokens Per Minute (`ITPM`):** Counts input tokens per minute, and on Anthropic it is **cache-aware**. Tokens served from a prompt cache (`cache_read_input_tokens`) do not consume `ITPM` the same way uncached input tokens do. Raising your cache hit rate therefore increases effective input throughput as well as lowering cost.
- **Output Tokens Per Minute (`OTPM`):** Counts generated tokens per minute. This ceiling bites first on verbose code generation, long reports, or heavy adaptive thinking outputs.

### Protecting Interactive Users From Bulk Jobs

Never let an overnight bulk job share the same synchronous lane as interactive customers. Production architectures separate these workloads using three controls:

1. **Bounded queues and explicit backpressure:** Push background jobs onto a bounded queue with a strict depth cap. When the queue is full, return `HTTP 202 Accepted` for deferred work or `HTTP 429` immediately so callers slow down rather than piling up until every worker times out.
2. **Per-tenant token-bucket quotas:** Assign each enterprise tenant its own rate-limit bucket so a single noisy neighbor uploading 50,000 documents cannot exhaust the organization's shared `RPM`, `ITPM`, or `OTPM` pool.
3. **Message Batches API for non-interactive work:** When a job does not need a live human waiting on a response, switch from synchronous `POST /v1/messages` to the **Message Batches API**. It offers a **`50%` cost discount**, accepts up to **`100,000` requests or `256 MB`** per batch, completes within a **`24-hour` window**, retains results for **`29 days`**, and **stacks with prompt caching** on shared prefixes. Because results are stored for 29 days, the Message Batches API is **not compatible with Zero Data Retention (`ZDR`)** requirements. If a subset of batch items fails, extract their `custom_id` values and **retry only the failed `custom_id`s**—never resubmit the entire batch.

### Worked Numerical Comparison: Nightly Contract Extraction

Suppose your compliance pipeline processes **`20,000` contracts** every night. Each request shares a **`4,000`-token** immutable rubric (`system` prompt) and sends a **`16,000`-token** unique contract (`20,000` input tokens per call), generating **`1,000` output tokens**. Let us compare illustrative pricing units (assuming a baseline unit rate of `$3.00` per million input tokens, `$15.00` per million output tokens, and `0.05x` cache-read multiplier for illustrative math on a `5.5` tier):

| Execution Strategy | Uncached Input Tokens | Cache-Read Input Tokens | Output Tokens | Relative Total Cost (`20,000` Contracts) | Interactive Quota Impact & Compliance Note |
|---|---|---|---|---|---|
| **Realtime, No Caching** | `400M` (`$1,200`) | `0` (`$0`) | `20M` (`$300`) | **`$1,500.00`** (baseline `100%`) | Consumes full `ITPM` (`400M` tokens) and `OTPM`; competes directly with live users. |
| **Realtime + Shared Prefix Cache** | `320M` (`$960`) | `80M` (`$12`) | `20M` (`$300`) | **`$1,272.00`** (`~15%` savings) | Reduces effective `ITPM` pressure on the `80M` cached rubric tokens. Supports `ZDR`. |
| **Message Batches API (`50%` off) + Cache** | `320M` (`$480`) | `80M` (`$6`) | `20M` (`$150`) | **`$636.00`** (`~58%` savings) | Completely offloads interactive `RPM`/`ITPM`/`OTPM` pools; `24h` window, `29d` retention (incompatible with `ZDR`). |

Notice the key engineering trade-off: **Batch API saves money and spares interactive quota, but `29-day` retention disqualifies it for strict `ZDR` tenants.** For `ZDR`-bound bulk jobs, run throttled Realtime calls with prompt caching and bounded worker concurrency during off-peak hours.

---

## 5. Production Remote MCP & Idempotent Side Effects

The Model Context Protocol (`MCP`) lets Claude invoke live enterprise systems such as billing databases, ticketing tools, and internal search engines. Running an MCP server over standard input/output (`stdio`) on a developer laptop is easy; exposing a **remote MCP server** to production agents requires strict protocol hygiene, security controls, and retry safety.

In the Python MCP SDK (`mcp>=2.0.0`, aligned with the stateless `2026-07-28` specification), two key symbols were renamed from version `1.x`:
- **`FastMCP` was renamed to `MCPServer`** (`from mcp.server import MCPServer`).
- **`streamablehttp_client` was renamed to `streamable_http_client`** for HTTP streaming transports.

The stateless core (`server/discover` capability discovery plus `Mcp-Method` and `Mcp-Name` headers) allows horizontal load balancers to route MCP calls across replicas without sticky sessions.

### Essential Production MCP Controls

| Control Area | Exact Production Requirement | Why It Prevents Incidents |
|---|---|---|
| **Authentication & Audience Binding** | Enforce **OAuth 2.1** with **Resource Indicators** (`RFC 8707` and `RFC 9207`). | Binds access tokens to the exact remote MCP server audience so a token stolen from one service cannot be replayed against another server. |
| **Browser & Network Safety** | Strictly validate the HTTP **`Origin`** header on incoming remote MCP requests. | Blocks Cross-Site Request Forgery (`CSRF`) and DNS-rebinding attacks against local or internal MCP endpoints. |
| **Supply-Chain Integrity** | Compute and pin **SHA-256 hashes of tool schemas and descriptions** in your client or gateway registry. | Detects silent "rug pull" edits or hidden prompt-injection instructions injected into a remote tool's description after initial approval. |
| **Wire Error Field Casing** | Map **`isError`** (camelCase on the MCP wire protocol) accurately to **`is_error`** (snake_case inside the Claude Messages API `tool_result` block). | Mixing up casing drops error signals silently, tricking Claude into treating a crashed tool call as valid empty data. |
| **Empty Search Results vs. Errors** | Return **`isError: false`** with an empty array (for example, `{"results": []}`) when a search finds `0` hits. | Zero matching records is a valid query outcome, not a system failure. Returning `isError: true` causes unnecessary retries and false error alerts. |
| **Idempotency on Side Effects** | Store an **application-level idempotency key** before executing mutating tools (payments, emails, ledger writes). | `POST /v1/messages` does **not** support an `Idempotency-Key` header. If a network drop triggers an SDK retry, only application-level deduplication stops duplicate writes. |

---

## 6. Progressive Rollout, Versioning & Model Migration Safety

Production reliability does not stop at runtime retries; it also covers **how you change prompts, tools, and models over time**. Every model family has a fixed lifecycle—for example, `claude-sonnet-4-5` retired on `2026-11-30`, and `claude-opus-4-5` is deprecated with retirement scheduled for `2027-01-22`. Upgrading models in place without preparation causes instant `HTTP 400` outages whenever parameter contracts change.

Specifically, when migrating legacy code onto Claude `4.7+` or `5.x` models:
- **Remove `budget_tokens` and sampling overrides (`temperature`, `top_p`, `top_k`).** Claude `4.7+` and `5.x` reject them with `HTTP 400`. Replace them with **`thinking={"type": "adaptive"}`** and **`output_config={"effort": ...}`**.
- **Remove assistant message prefills.** Claude `4.6+` rejects assistant prefill turns with `HTTP 400`. Use structured outputs (`output_config={"format": ...}`) or clear system instructions instead.

Follow this four-step change-management loop for every prompt, tool schema, or model update:

1. **Version artifacts immutably:** Assign explicit versions to prompts (`prompt_v14`), tools (`create_invoice_v2` rather than breaking `create_invoice_v1` in place), and durable session checkpoints (storing both `model_id` and `harness_version`).
2. **Run offline regression evaluations first:** Execute your golden test dataset against the candidate model or prompt before sending a single live user request. Measure schema validity, tool-selection accuracy, refusal rate, and latency percentiles.
3. **Roll out progressively with a canary:** Shift traffic gradually (`5% -> 25% -> 100%`) behind a feature flag or routing gateway while comparing real-time telemetry spans from `anthropic>=2.14.0` built-in OpenTelemetry (`OTel`) tracing.
4. **Automate rollback triggers:** Define hard stop conditions in advance—for example, rolling back automatically if refusal rate rises by more than `2%`, structured-output validation failures jump above `0.5%`, or `p95` latency breaches your service-level objective (`SLO`).

---

## 7. Common Exam Traps to Watch For

| Exam Temptation (Trap) | Why It Fails on `CCDV-P` | Correct Answer Signal |
|---|---|---|
| Retrying `HTTP 429` blindly with higher `max_retries` | `enforced_spend_limit_reached` is a hard billing cap that will fail identically until raised. | Always branch on the error code: backoff for `rate_limit_error`, circuit-break and page billing for `enforced_spend_limit_reached`. |
| Treating `HTTP 200` on a streaming request as guaranteed success | Capacity overloads can arrive mid-stream as an SSE `529` error event after headers already sent `HTTP 200`. | Monitor SSE stream events throughout the full lifecycle and retry safely on mid-stream overload events. |
| Failing over `1P` API traffic directly to Microsoft Foundry | Foundry rejects the Files API, Agent Skills, dynamic filtering, and programmatic tool calling with `HTTP 400`. | Place a capability-aware gateway in front of cross-cloud failover targets to strip unsupported features or route selectively. |
| Failing over Claude Managed Agents to Vertex AI or Foundry | Claude Managed Agents is `GA` on the `1P` API and Public Preview on Bedrock AgentCore, but unavailable on Vertex AI and Foundry. | Keep Managed Agents workloads on supported platforms only; never assume hyperscaler parity. |
| Using the Message Batches API for a `ZDR` compliance workload | Batches retain results for `29 days`, violating Zero Data Retention mandates. | Use throttled Realtime calls with prompt caching for `ZDR` workloads; reserve Batches for non-`ZDR` async jobs. |
| Resubmitting an entire `100,000`-row batch after partial errors | Wastes compute and cost on the rows that already succeeded. | Parse the batch output file and resubmit only the failed `custom_id` entries. |
| Passing `Idempotency-Key` to `POST /v1/messages` | The Messages endpoint does not support `Idempotency-Key` headers. | Implement application-level idempotency keys in your own database before executing side-effecting tool calls. |
| Returning `isError: true` when an MCP search finds zero matches | Zero hits is a normal query outcome, not a transport or execution failure. | Return `isError: false` with an empty result collection so Claude knows the search succeeded with no matches. |

---

## 8. Self-Test Check (Collapsible Q&A)

Test your mastery against four exam-style multi-constraint scenarios. Try choosing an answer before expanding each rationale.

<details>
<summary><strong>Q1:</strong> Your production streaming gateway receives <code>HTTP 200 OK</code> on a Claude Messages request, consumes 400 tokens of text, and then receives an SSE <code>error</code> event containing status <code>529</code>. Simultaneously, a second tenant starts receiving <code>HTTP 429</code> with code <code>enforced_spend_limit_reached</code>. What is the correct combined handling strategy?</summary>

- **Domain & Main Topic:** Domain 2 (`D2.1` — Reliability Engineering for Claude Services: typed stop-condition handling and SSE errors).
- **Correct Answer:** **B**
- **Options:**
  - **A.** Increase `max_retries` to `6` for both tenants and treat the `HTTP 200` stream as complete to avoid duplicate billing.
  - **B.** Discard or checkpoint the partial stream, retry the `529` request with exponential backoff and full jitter, and trip a circuit breaker without retrying for the `enforced_spend_limit_reached` tenant while alerting billing.
  - **C.** Fail over both tenants immediately to Microsoft Foundry with identical request payloads containing `Files API` references.
  - **D.** Increase `max_tokens` on the `529` request and lower `temperature` to `0.0` on the `429` request.
- **Why Correct (`B`):** A mid-stream SSE `529` represents a transient upstream capacity overload after headers already returned `HTTP 200`, so discarding or checkpointing the partial output and retrying with exponential backoff plus jitter is safe and appropriate. In contrast, `HTTP 429` with `enforced_spend_limit_reached` is a hard billing cap that fails on every retry, so tripping a circuit breaker and paging billing prevents wasted calls.
- **Why Other Options Are Incorrect:**
  - **A is incorrect** because retrying `enforced_spend_limit_reached` wastes compute without resolving the billing cap, and treating a truncated `529` stream as complete serves corrupted partial output to users.
  - **C is incorrect** because failing over a hard spend cap masks an account limit problem, and Microsoft Foundry rejects `Files API` payloads with `HTTP 400`.
  - **D is incorrect** because `max_tokens` does not resolve capacity overload (`529`), and `temperature` is rejected with `HTTP 400` on Claude `4.7+` and `5.x` models anyway.
- **When to Pick Which (Exam Hint):** Whenever a stem combines `HTTP 200` streaming with `529`, always choose continuous SSE error inspection plus backoff; whenever `enforced_spend_limit_reached` appears, always choose circuit breaker plus no retry.

</details>

<details>
<summary><strong>Q2:</strong> A primary service on Anthropic's first-party API relies on Claude Managed Agents, the Files API (`80 MB` PDFs), and Agent Skills. Management asks you to configure automatic failover to Google Vertex AI and Microsoft Foundry whenever latency spikes. What should you recommend?</summary>

- **Domain & Main Topic:** Domain 2 (`D2.1` — Cloud Platform Feature Parity and Capability-Aware Failover).
- **Correct Answer:** **C**
- **Options:**
  - **A.** Configure round-robin load balancing across `1P`, Vertex AI, and Foundry using the exact same payload so no single cloud is overloaded.
  - **B.** Fail over exclusively to Microsoft Foundry for all features because Foundry supports identical beta headers to the `1P` API.
  - **C.** Introduce a capability-aware gateway: keep Managed Agents on `1P` (or Amazon Bedrock AgentCore Public Preview where approved), avoid routing unsupported features (`Files API`, Agent Skills, dynamic filtering, programmatic tool calling) directly to Foundry, and chunk PDFs below `32 MB` if falling back to cloud endpoints.
  - **D.** Add `Idempotency-Key` headers to all cross-cloud calls so Vertex AI and Foundry automatically emulate missing features.
- **Why Correct (`C`):** According to verified cloud parity rules (`SRC-013`), Claude Managed Agents is unavailable on both Google Vertex AI and Microsoft Foundry (Public Preview on Amazon Bedrock via AgentCore only). Furthermore, Foundry rejects the Files API, Agent Skills, dynamic filtering, and programmatic tool calling with `HTTP 400`, and inline PDFs cap around `32 MB` on Bedrock, Vertex AI, and Foundry.
- **Why Other Options Are Incorrect:**
  - **A is incorrect** because blind round-robin sends unsupported payloads directly to Vertex AI and Foundry, causing guaranteed `HTTP 400` failures.
  - **B is incorrect** because Microsoft Foundry explicitly rejects Files API, Agent Skills, dynamic filtering, and programmatic tool calling with `HTTP 400`.
  - **D is incorrect** because `/v1/messages` does not support `Idempotency-Key`, and HTTP headers cannot make an unsupported cloud feature magically exist.
- **When to Pick Which (Exam Hint):** Any question mentioning failover to Foundry with `Files API`, `Agent Skills`, `dynamic filtering`, or `programmatic tool calling` is testing the `HTTP 400` exclusion trap; pick the capability-aware gateway option.

</details>

<details>
<summary><strong>Q3:</strong> Your team processes `60,000` overnight compliance documents for a strict Zero Data Retention (`ZDR`) banking client using a shared `5,000`-token rubric. An engineer proposes moving the job to the Message Batches API to capture the `50%` discount. What should you do?</summary>

- **Domain & Main Topic:** Domain 2 (`D2.2` — Scale, Throughput Management, Batch Economics, and `ZDR` Compliance).
- **Correct Answer:** **A**
- **Options:**
  - **A.** Reject the Message Batches API for this client because its `29-day` result retention violates `ZDR`; instead run throttled Realtime calls during off-peak hours with prompt caching on the shared `5,000`-token rubric and bounded queues with per-tenant quotas.
  - **B.** Enable the Message Batches API anyway because the `50%` discount overrides retention policies when `custom_id`s are hashed.
  - **C.** Run all `60,000` Realtime calls in parallel without rate-limit buckets so the job finishes before market open.
  - **D.** Resubmit the entire batch automatically inside a `cron` job every hour until all rows succeed.
- **Why Correct (`A`):** The Message Batches API retains batch results for `29 days`, making it incompatible with strict `ZDR` requirements. Running off-peak throttled Realtime requests with prompt caching preserves `ZDR` while leveraging cache-aware `ITPM` headroom and cost savings on the shared rubric.
- **Why Other Options Are Incorrect:**
  - **B is incorrect** because hashing `custom_id` values does not remove the `29-day` storage of prompt and response payloads on the server.
  - **C is incorrect** because unthrottled parallel calls will saturate `ITPM`/`OTPM` and starve interactive users across shared tenant pools.
  - **D is incorrect** because resubmitting an entire batch wastes money on succeeded rows (and Batches still violates `ZDR` here).
- **When to Pick Which (Exam Hint):** Check every Batch API question for the three letters `ZDR`. If `ZDR` is required, Batch API is disqualified regardless of the `50%` discount.

</details>

<details>
<summary><strong>Q4:</strong> You are hardening a remote MCP server built with `mcp>=2.0.0` that exposes both `search_invoices` and `issue_refund`. Security review flags cross-service token replay risks, silent schema tampering, and duplicate refunds after network timeouts. Which configuration fixes all three issues accurately?</summary>

- **Domain & Main Topic:** Domain 2 (`D2.3` — Production MCP Security, Tool Schema Pinning, Wire Semantics, and Idempotency).
- **Correct Answer:** **D**
- **Options:**
  - **A.** Keep `FastMCP` with `streamablehttp_client`, return `isError: true` when `search_invoices` finds `0` matches, and send `Idempotency-Key` to `POST /v1/messages`.
  - **B.** Disable OAuth authentication inside the Virtual Private Cloud (`VPC`), rely solely on `Origin` headers for auth, and mutate `issue_refund` parameters in place.
  - **C.** Map MCP `is_error` to Claude's `isError` field and retry `issue_refund` automatically whenever the client times out.
  - **D.** Use `MCPServer` with `streamable_http_client`, enforce OAuth 2.1 with Resource Indicators (`RFC 8707`/`9207`) and `Origin` validation, pin tool-schema hashes, return `isError: false` for `0` search hits, and enforce application-level idempotency keys before executing `issue_refund`.
- **Why Correct (`D`):** `mcp>=2.0.0` uses `MCPServer` and `streamable_http_client`. OAuth 2.1 with `RFC 8707`/`9207` binds tokens to the specific MCP audience to block replay, `Origin` checks stop Cross-Site Request Forgery (`CSRF`) and DNS rebinding, hash pinning catches silent schema tampering, `0` hits is a valid empty outcome (`isError: false`), and application-level idempotency keys stop duplicate refunds because `POST /v1/messages` lacks an `Idempotency-Key` header.
- **Why Other Options Are Incorrect:**
  - **A is incorrect** because `FastMCP` and `streamablehttp_client` are legacy `1.x` names, `0` matches should return `isError: false`, and `POST /v1/messages` ignores/does not support `Idempotency-Key`.
  - **B is incorrect** because disabling OAuth violates defense-in-depth and breaking `issue_refund` in place crashes live agents.
  - **C is incorrect** because it reverses the wire casing (`isError` is camelCase on MCP and `is_error` is snake_case in Claude's `tool_result` block) and blindly retries a mutating refund.
- **When to Pick Which (Exam Hint):** Remember the MCP SDK v2 pair (`MCPServer` and `streamable_http_client`), the casing boundary (`isError` on MCP wire vs. `is_error` in Messages API), and the rule that `0` search results never equals an error.

</details>

---

## 9. Next Steps in Your Study Path

- Review the full domain summary and skill map in [D2 Production Integration & Reliability](../Domain-Study-Guides/D2-Production-Integration-Reliability.md).
- Run and inspect the stdlib-compatible `classify_stop_condition()` helper inside [cert_diagnostics.py](../cert_diagnostics.py).
- Practice multi-constraint exam stems (`S05`–`S08`) in the [Production Scenario Bank (`Scenarios.md`)](./Scenarios.md).
