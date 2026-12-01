# M10 — Cost, Latency & Scale Engineering

- **Module ID:** `M10`
- **Tier:** `Engineering`
- **Prerequisites:** `M01` ([LLM Foundations](../01-LLM-FOUNDATIONS/README.md)), `M04` ([RAG & Knowledge Systems](../04-RAG-AND-KNOWLEDGE-SYSTEMS/README.md)), `M06` ([Agents & Orchestration](../06-AGENTS-AND-ORCHESTRATION/README.md)), `M09` ([Observability & SRE for AI Systems](../09-OBSERVABILITY-AND-SRE/README.md)) (see [Prerequisite Map](../00-LEARNING-GUIDE/Prerequisite-Map.md))
- **Canonical Ownership Scope:** TTFT/TPOT latency economics, prompt cache + Batch API (`0.5x`) multiplicative cost stacking (`SRC-021`, `SRC-009`), `claude-haiku-5-5` `100K` `5x` price cliff (`SRC-003`), cache-aware ITPM (`SRC-020`), token-bucket reservation + settlement, model routing/cascades (`FrugalGPT`/`RouteLLM`, `SRC-060`), semantic cache risks (false positives, cross-tenant leakage, staleness), and vLLM V1 / PagedAttention serving architecture (`SRC-033`, `arXiv:2309.06180`).
- **Default Stack:** Python 3.12+ (stdlib `unittest`, `dataclasses`, `enum`, `math`, `time`, `json`, `importlib.util`; optional `anthropic>=2.14.0,<3`)
- **Source Ledger IDs:** `SRC-001`, `SRC-002`, `SRC-003`, `SRC-009`, `SRC-012`, `SRC-020`, `SRC-021`, `SRC-030`, `SRC-033`, `SRC-040`, `SRC-060`
- **Last Verified Date:** `2026-11-30`

---

## 1. Overview and motivation

### Why this matters
In our **Insurance Claims AI (`P5` Cost/Latency Optimization Report)**, an overnight batch of 80,000 storm-damage claim PDFs triggers three simultaneous production surprises:
1. A prompt template grows from `99,000` to `101,000` tokens on `claude-haiku-5-5`, crossing the `100K` cliff and multiplying the **entire** request bill by `5x`.
2. Cache-read tokens (`90%` of the prefix) suddenly expire after a `5`-minute queue delay in the Batch API, causing a `7x` Input Tokens Per Minute (`ITPM`) spike that exhausts the organization's rate limit.
3. A naive semantic cache returns Tenant A's claim settlement (`CLM-100`) to Tenant B, and a single-model `claude-opus-5-5` pipeline blows the monthly FinOps budget by `12x`.

Production AI economics are governed by non-linear cliffs, memory-bandwidth bottlenecks, and multi-tenant isolation boundaries. This module teaches you how to model, enforce, route, cache, and serve LLM workloads at scale—and verify every invariant offline in [cost_latency_engine.py](./cost_latency_engine.py).

### Prerequisites
- **Completed `M01`, `M04`, `M06`, and `M09`:**
  - Transformer prefill vs. decode and Key-Value (`KV`) cache MHA vs. GQA physics -> [M01 LLM Foundations](../01-LLM-FOUNDATIONS/README.md).
  - Prompt-cache breakpoint rules (`Tools -> System -> Messages`) -> [M03 Context Engineering](../03-CONTEXT-ENGINEERING/README.md).
  - MRL truncation and embedding quantization in RAG -> [M04 RAG & Knowledge Systems](../04-RAG-AND-KNOWLEDGE-SYSTEMS/README.md).
  - Bounded agent loops -> [M06 Agents & Orchestration](../06-AGENTS-AND-ORCHESTRATION/README.md).
  - OTel GenAI tracing, `429`/`529` error taxonomy, and burn-rate SLOs -> [M09 Observability & SRE](../09-OBSERVABILITY-AND-SRE/README.md).
- **Explicit Scope Boundaries (Deferred to Other Modules):**
  - WAL/Temporal durable replay -> [M11 Advanced Agents & Durability](../11-ADVANCED-AGENTS-AND-DURABILITY/README.md).
  - Fine-tuning / multi-LoRA TCO -> [M14 Model Adaptation](../14-MODEL-ADAPTATION/README.md).

With those scope boundaries in place, the next section translates these production failure modes into concrete engineering skills you will master and verify.

---

## 2. Learning objectives

By the end of this module, you can:
1. **Explain** Time to First Token (`TTFT`, compute/prefill-bound) vs. Time Per Output Token (`TPOT`, memory-bandwidth-bound), cache-aware `ITPM`, and vLLM V1 PagedAttention.
2. **Compare** interactive prompt caching, Batch API (`0.5x`) + cache stacking, model cascades (`FrugalGPT`/`RouteLLM`), and tenant-safe semantic caching under explicit Service-Level Agreement (`SLA`) and Zero Data Retention (`ZDR`) constraints.
3. **Implement** an offline-reproducible Python 3.12+ `P5` engine ([cost_latency_engine.py](./cost_latency_engine.py)) covering Claude 5.5 pricing (`claude-haiku-5-5` `100K` cliff), `TokenBucketRateLimiter` (`reserve()` + `settle()`), `TenantSafeSemanticCache`, `CascadeModelRouter`, and TTFT/TPOT reporting.
4. **Evaluate** p50/p95/p99 TTFT and TPOT benchmarks alongside cold-start ITPM spike multipliers when cache Time-To-Live (`TTL`) windows expire.
5. **Troubleshoot** unexpected `5x` Haiku bill jumps, `429` ITPM cold-start storms, Batch API cache misses, and cross-tenant semantic cache leaks.
6. **Design & Justify** a production cost, rate-limiting, and serving architecture across Anthropic Direct API, Bedrock, Vertex AI, Microsoft Foundry, and self-hosted vLLM V1.

Before diving into pricing tables and GPU memory mechanics, let's build an intuitive mental model for how latency, caching, and rate limits behave together.

---

## 3. Plain-language mental model

Think of production LLM inference and billing as **operating a commercial cargo airline with express and overnight freight**:

1. **TTFT vs. TPOT is boarding vs. cruising speed:** Boarding (`TTFT`, Time to First Token) is limited by gate scanners processing the entire passenger manifest at once (compute-bound prefill). Cruising (`TPOT`, Time Per Output Token) is limited by how fast fuel flows from the tanks (memory-bandwidth-bound decode reading KV-cache from High-Bandwidth Memory, `HBM`).
2. **Prompt Caching + Batch API is pre-staged overnight containers:** Pre-staging the manifest (`cache_read`) saves `90%`–`95%` of gate work, and flying overnight (`Batch API`) cuts the ticket price by `50%`—stacking multiplicatively to `0.025x` on Sonnet 5.5 / Opus 5.5.
3. **The Haiku `100K` Cliff is an overweight-pallet surcharge:** One extra token past `100,000` (`100,001`) reclassifies the **entire** pallet into the `5x` heavy-freight tariff.
4. **Token-Bucket Reservation + Settlement is fuel-weight pre-flight hold:** Before takeoff, you reserve `estimated_input + max_tokens` (`reserve()`), rejecting overload with `429`. After landing, you refund unused `max_tokens` and excluded `cache_read` tokens (`settle()`).
5. **Cascade Routing is triage-before-specialist:** Simple status checks use a deterministic lookup (`$0`), standard triage uses Haiku, general claims use Sonnet, and only complex fraud escalates to Opus.

> **Where the analogy breaks:** Unlike physical airline seats that stay empty if unused, a semantic cache hit with a missing `tenant_id` filter or entity check can actively hand one customer's confidential claim decision to another customer.

Now that you have the high-level intuition, let's examine the exact formulas, pricing cliffs, and serving mechanics that govern these trade-offs in production.

---

## 4. Concepts and mechanics

### 4.1 TTFT vs. TPOT & End-to-End Latency
- **TTFT (Time to First Token):** Dominated by **prefill** (processing all prompt tokens in parallel). Scales roughly linearly/quadratically with uncached prompt length and is **compute-bound** (Floating-Point Operations, `FLOPs`).
- **TPOT (Time Per Output Token):** Dominated by **autoregressive decode** (generating one token at a time while reading all model weights and the KV-cache from GPU High-Bandwidth Memory, `HBM`). Because the GPU must stream tens of gigabytes of weights and KV-cache from HBM just to produce a single token, its tensor cores spend most of the step waiting on memory transfers rather than doing math—which is why decode is **memory-bandwidth-bound**.
- **End-to-End Latency:** `E2E_ms = TTFT_ms + (TPOT_ms * output_tokens)`. Reducing `output_tokens` via concise structured schemas often cuts E2E latency more than switching serving engines.

### 4.2 Claude 5.5 Pricing & `claude-haiku-5-5` `100K` Price Cliff
Verified Claude 5.5 per-1M-token USD pricing:

| Model | Input / MTok | Output / MTok | 5m Write (`1.25x`) | 1h Write (`2.0x`) | Cache Read | Notes |
|---|---|---|---|---|---|---|
| **`claude-haiku-5-5` (`<= 100K`)** | `$0.10` | `$0.50` | `$0.125` | `$0.20` | `$0.01` (`0.1x`) | Total prompt `<= 100,000` tokens |
| **`claude-haiku-5-5` (`> 100K`)** | **`$0.50`** | **`$2.50`** | **`$0.625`** | **`$1.00`** | **`$0.05`** (`0.1x`) | **Entire request billed at `5x`** |
| **`claude-sonnet-5-5`** | `$2.00` | `$10.00` | `$2.50` | `$4.00` | `$0.10` (`0.05x`) | `0.05x` cache read |
| **`claude-opus-5-5`** | `$4.00` | `$20.00` | `$5.00` | `$8.00` | `$0.20` (`0.05x`) | Fast mode `2x`; US-only `1.1x` |

**Critical rule:** Total prompt tokens = `input_tokens + cache_creation_input_tokens + cache_read_input_tokens`. Crossing `100,000` tokens on `claude-haiku-5-5` triggers the `5x` rate on **every** token in that request, including output tokens.

### 4.3 Prompt Caching + Batch API (`0.5x`) Multiplicative Stacking
- **Batch API Limits:** `100,000` requests or `256 MB` per batch, `24h` completion window, `29d` result retention (**ZDR-ineligible**; see [M08](../08-AI-SECURITY-AND-GOVERNANCE/README.md)).
- **Multiplicative Stacking:**
  - Cache read + Batch (`0.5x`): **`0.05x`** on Haiku 5.5 (`0.1x * 0.5x = $0.005/MTok` under `100K`) and **`0.025x`** on Sonnet 5.5 (`$0.05/MTok`) / Opus 5.5 (`$0.10/MTok`).
  - Cache write + Batch (`0.5x`): **`0.625x`** for `5m` (`1.25x * 0.5x`) and **`1.0x`** for `1h` (`2.0x * 0.5x`).
- **TTL Guidance:** Batch queue times frequently exceed `5` minutes, and batch cache hits are best-effort (`30%`–`98%`). Prefer **`1h` TTL** (`cache_ttl="1h"`) for asynchronous batch jobs so prefixes survive queue delays.

### 4.4 Cache-Aware ITPM & Token-Bucket Reservation + Settlement
- **Cache-Aware ITPM:** On current Claude models, `cache_read_input_tokens` are **excluded** from Input Tokens Per Minute (`ITPM`). Only `input_tokens + cache_creation_input_tokens` count toward ITPM, while generated `output_tokens` are metered separately against Output Tokens Per Minute (`OTPM`).
- **Cold-Start Spike Hazard:** When a warm prefix cache expires, tokens that were previously excluded from ITPM suddenly shift into counted `cache_creation_input_tokens`. The table below shows a concrete before/after trace for `100` req/min (`500` uncached tokens + `10,000` prefix tokens per request):

| Cache State | Hit Rate | Counted Uncached / Req | Counted Cache Write / Req | Excluded Cache Read / Req | Total Metered ITPM | Spike Multiplier |
|---|---|---|---|---|---|---|
| **Before (Warm `1h` TTL)** | `90%` | `500` | `1,000` (`10%` misses) | `9,000` (`90%` hits) | **`150,000` ITPM** | `1.0x` (baseline) |
| **After (Cold-Start Expiry)** | `0%` | `500` | `10,000` (`100%` misses) | `0` (`0%` hits) | **`1,050,000` ITPM** | **`7.0x`** (`429` risk) |

- **Token-Bucket Reservation + Settlement:**
  ```text
  Pre-call:  reserve(estimated_input + max_tokens) ──▶ insufficient? ──▶ HTTP 429 + retry_after
                 │ (allowed)
                 ▼
  LLM Call:  returns actual usage (input, cache_creation, cache_read, output)
                 │
                 ▼
  Post-call: settle() charges (input + cache_creation + output), refunds unused reservation, logs USD
  ```

### 4.5 Model Routing & Cascades (`FrugalGPT` / `RouteLLM`)
- **FrugalGPT:** Sequentially invokes cheaper models first and escalates only when a scoring function falls below a confidence threshold.
- **RouteLLM:** Uses a preference-trained router to predict win probability before dispatching, avoiding the latency of sequential retries on obvious hard queries.
- **Claims AI 4-Tier Cascade:** `Deterministic lookup ($0)` -> `claude-haiku-5-5` -> `claude-sonnet-5-5` -> `claude-opus-5-5` (skipping Haiku when `prompt_tokens > 100,000` and complexity is moderate/high).

### 4.6 Semantic Caching Risks
1. **Cross-Tenant Leakage:** Searching a shared vector index by embedding similarity *before* filtering `tenant_id` can return Tenant A's private data to Tenant B. **Rule:** Hard-filter `tenant_id` *before* similarity search.
2. **False Positives:** `"Status of claim CLM-100"` and `"Status of claim CLM-200"` have near-identical cosine similarity (`> 0.96`). **Rule:** Require exact entity/slot match (`CLM-100` == `CLM-100`) alongside similarity threshold (`>= 0.92`).
3. **Staleness:** Cached claim statuses become wrong after an adjuster updates a claim. **Rule:** Enforce bounded `ttl_seconds` and event-driven invalidation.

### 4.7 vLLM V1 & PagedAttention Serving Architecture
- **PagedAttention:** Stores KV-cache in non-contiguous fixed-size virtual memory blocks, eliminating **60%–80% VRAM fragmentation** from pre-allocated contiguous buffers.
- **Continuous Batching:** Inserts new requests at every decode step rather than waiting for the slowest sequence in a static batch.
- **vLLM V1 Optimizations:**
  - **Automatic Prefix Caching (`APC`):** Reuses KV-cache blocks across requests sharing identical system/document prefixes.
  - **KV-Cache Quantization (`FP8` / `INT4`) & Prefix-Aware Routing:** Compressing KV-cache blocks to `FP8` or `INT4` cuts HBM footprint and decode bandwidth pressure by `2x`–`4x` so larger batches fit in GPU memory. Across multi-replica vLLM pools, **prefix-aware routing** (hashing the prompt prefix to route matching requests to the same replica) prevents cold KV-cache misses and preserves `APC` hit rates at scale.
  - **Chunked Prefill:** Splits long prefills into fixed-size chunks interleaved with decode steps so long prompts do not stall TPOT for active users.
  - **Disaggregated Prefill & Speculative Decoding:** Separates prefill (compute-heavy) and decode (bandwidth-heavy) worker pools, and uses a small draft model to propose multiple tokens verified in one target forward pass.

```mermaid
---
config:
  fontFamily: "Arial, sans-serif"
  flowchart:
    htmlLabels: false
    padding: 16
---
flowchart TD
  Req["Incoming Prompt\n(Prefix + Query)"] --> Router["Prefix-Aware Router\n(Hash Prefix)"]
  Router -->|"Warm Prefix Match"| Prefill["Disaggregated Prefill\nPool (Compute-Bound)"]
  Prefill -->|"Transfer KV Blocks\n(FP8/INT4)"| Decode["Disaggregated Decode\nPool (HBM BW-Bound)"]
  Decode -->|"Chunked / Continuous\nStream"| Out["Token Stream\n(Low TTFT + Stable TPOT)"]
```

With the serving physics and pricing mechanics clear, let's turn them into deterministic Python 3.12+ contracts that you can run and verify offline.

---

## 5. Engineering patterns and implementation

### Recommended Python 3.12+ patterns
1. **Frozen Pricing & Usage Contracts:** Represent `TokenUsage`, `CostBreakdown`, `ReservationResult`, and `SettlementResult` as `@dataclass(frozen=True)` with `StrEnum` identifiers (`ModelId`, `CacheTTL`, `RouteTier`) so billing math and cliff checks are deterministic.
2. **Two-Phase Token-Bucket Accounting:** Always call `TokenBucketRateLimiter.reserve(estimated_input, max_tokens)` before network dispatch and `settle(reservation_id, model, usage)` in a `finally`/post-response block so unused `max_tokens` and excluded `cache_read_input_tokens` are refunded immediately.
3. **Fail-Closed Tenant Isolation in Semantic Cache:** Partition or hard-filter by `tenant_id` before computing cosine similarity, and reject hits unless `required_entities` match and `now - created_at <= ttl_seconds`.

### Worked example
The complete offline-reproducible `P5` Cost/Latency engine lives in [cost_latency_engine.py](./cost_latency_engine.py) and its 9-test `unittest` suite lives in [tests/test_cost_latency_engine.py](./tests/test_cost_latency_engine.py).

Run the report and unit tests:
```powershell
python 10-COST-LATENCY-AND-SCALE/cost_latency_engine.py
python -m unittest discover -s 10-COST-LATENCY-AND-SCALE/tests -v
```

Exact expected output from `cost_latency_engine.py`:
```json
{
  "optional_sdks": {
    "anthropic": true
  },
  "haiku_under_100k_batch_usd": 0.000675,
  "haiku_over_100k_cliff_triggered": true,
  "haiku_over_100k_usd": 0.01125,
  "sonnet_batch_1h_cached_usd": 0.0095,
  "cache_aware_itpm_tokens": 3000,
  "itpm_cold_start_spike": {
    "warm_itpm": 150000.0,
    "cold_itpm": 1050000,
    "spike_multiplier": 7.0
  },
  "token_bucket_refunded": 13400,
  "token_bucket_429_blocked": true,
  "semantic_cache_same_tenant_hit": true,
  "semantic_cache_cross_tenant_blocked": true,
  "semantic_cache_wrong_entity_blocked": true,
  "cascade_fraud_route": [
    "claude-haiku-5-5",
    "claude-sonnet-5-5",
    "claude-opus-5-5"
  ],
  "latency_e2e_p95_ms": 5718.0,
  "decode_tok_per_sec_p50": 62.5
}
```

**What this output proves:** Crossing `100K` tokens on `claude-haiku-5-5` jumps the sample request from `$0.000675` (Batch + cache under `100K`) to `$0.01125`, while a `0%` cache hit rate triggers the `7.0x` ITPM cold-start spike (`150,000 -> 1,050,000`). Meanwhile, `TokenBucketRateLimiter.settle()` refunds `13,400` unused tokens, and `TenantSafeSemanticCache` blocks both cross-tenant and wrong-entity lookups.

Now that you can verify every cost and isolation invariant locally, let's compare when to choose each optimization lever in production.

---

## 6. Alternatives and trade-offs

### Decision guide

| Option | Best When | Avoid When | Cost & Latency | Reliability & Complexity | Security & Ops Impact |
|---|---|---|---|---|---|
| **Prompt Caching (`5m` / `1h`)** | Repeated system/RAG prefixes (`>= 512` tokens on Claude 5.5) | Unique one-off prompts with zero shared prefix | `0.05x`–`0.1x` read cost; lower TTFT | Low complexity; watch cold-start ITPM spikes | ZDR-compatible on standard Messages API |
| **Batch API + `1h` Cache Stacking** | Async bulk jobs (`<= 100K` req, `<= 256 MB`, `< 24h` SLA) | Interactive `< 2s` UX or strict ZDR workloads | `0.5x` batch * `0.05x` cache = `0.025x` (Sonnet/Opus) | Best-effort cache hits (`30%`–`98%`); `24h` window | **ZDR-ineligible** (`29d` retention, `SRC-021`) |
| **Cascade Router (`Haiku -> Sonnet -> Opus`)** | Mixed query difficulty (`70%+` simple/moderate) | Uniformly hard tasks (adds sequential hops) | `50%`–`80%` cost cut; slightly higher p95 on escalations | Medium complexity; needs confidence calibration | Guard `Haiku > 100K` `5x` cliff |
| **Tenant-Safe Semantic Cache** | High-volume FAQ / repeated lookups with clear entity IDs | Personalized/volatile state without entity keys | Near-zero USD & `< 20ms` hit latency | High risk if entity/TTL guards are omitted | **Must** hard-filter `tenant_id` before vector search |
| **Self-Hosted vLLM V1 (PagedAttention)** | High sustained GPU utilization, custom weights, strict VPC | Bursty low-volume traffic (idle GPU cost) | Lowest unit cost at high utilization; tunable TTFT/TPOT | High ops complexity (GPU autoscaling, KV tuning) | Full data residency inside your VPC |

**Decision rules (in plain English):**
- **Use Prompt Caching** whenever requests share a prefix of at least `512` tokens (on Claude 5.5), and always pick the `1h` TTL for async batch or bursty workloads so prefixes do not expire in the queue.
- **Stack Batch API with `1h` Prompt Caching** only for non-interactive jobs (`24h` SLA) that contain no strict-ZDR data, because Batch retains inputs and outputs at rest for `29` days (`SRC-021`).
- **Deploy a Cascade Router** when most traffic is simple or moderate, but cap `claude-haiku-5-5` prompts at `<= 100,000` total tokens so a single oversized RAG chunk never triggers the `5x` price cliff (`SRC-003`).
- **Enable Tenant-Safe Semantic Caching** only when you can hard-filter by `tenant_id` *before* vector similarity search and enforce exact entity-ID and TTL checks.
- **Self-host vLLM V1** with `APC`, `FP8`/`INT4` KV-cache quantization, and prefix-aware routing only when sustained GPU utilization justifies the operational overhead of managing GPU replicas.

Even with the right architecture selected, production systems fail in predictable ways when cliffs, TTLs, or tenant filters break; the next section catalogues those failure modes and their exact remedies.

---

## 7. Production and failure modes

### Production concerns & failure scenarios

1. **Silent `5x` Bill Explosion on `claude-haiku-5-5` (`SRC-003`)**
   - **Symptom:** Daily Haiku spend jumps `5x` overnight with identical request volume.
   - **Evidence:** `TokenUsage.total_prompt_tokens` rises from `99,200` to `101,400`; `haiku_cliff_triggered=True`.
   - **Root cause:** Adding a `2,200`-token RAG chunk pushed total prompt tokens past `100,000`, billing the **entire** request at `$0.50` in / `$2.50` out.
   - **Immediate remediation & permanent fix:** Enforce a `95,000`-token prompt budget on Haiku or route `> 100K` requests to Sonnet/compressed context.
   - **Regression test & monitoring:** `test_haiku_5_5_under_and_over_100k_cliff`; alert when `p95(haiku_prompt_tokens) > 90_000`.

2. **Cache-Expiry ITPM Rate-Limit Storm (`SRC-020`)**
   - **Symptom:** Sudden burst of `HTTP 429 rate_limit_error` despite constant RPM.
   - **Evidence:** `cache_read_input_tokens` drops to `0`, `cache_creation_input_tokens` spikes, and ITPM jumps `7x`.
   - **Root cause:** `5m` cache TTL expired during a traffic lull or Batch API queue wait, shifting excluded `cache_read` tokens into counted `cache_creation` ITPM.
   - **Immediate remediation & permanent fix:** Use `1h` TTL for batch/bursty prefixes and pre-warm prefixes with `TokenBucketRateLimiter` pacing.
   - **Regression test & monitoring:** `test_cache_aware_itpm_excludes_cache_reads`; alert when `cache_hit_ratio < 0.70`.

3. **Cross-Tenant Semantic Cache Leakage**
   - **Symptom:** Tenant B receives claim details belonging to Tenant A.
   - **Evidence:** Semantic cache hit log shows `query_tenant != entry_tenant` or mismatched `CLM-xxx` entity ID.
   - **Root cause:** Vector similarity search ran globally before metadata filtering, or entity IDs were ignored.
   - **Immediate remediation & permanent fix:** Partition/filter by `tenant_id` before similarity scoring and require exact `entities` match in `TenantSafeSemanticCache`.
   - **Regression test & monitoring:** `test_tenant_safe_semantic_cache_isolation_entity_and_ttl`; page SecOps on any cross-tenant assertion failure.

4. **Token-Bucket Starvation from Unsettled `max_tokens`**
   - **Symptom:** Limiter rejects healthy traffic with `429` at only `30%` actual token throughput.
   - **Evidence:** `available_tokens` stays near `0` because `reserve(input + 8192)` never calls `settle()`.
   - **Root cause:** Application code reserves worst-case `max_tokens` but forgets to refund unused output and excluded `cache_read` tokens after completion.
   - **Immediate remediation & permanent fix:** Wrap every call in `try/finally` calling `limiter.settle(...)`.
   - **Regression test & monitoring:** `test_token_bucket_reserve_settle_refund_and_429`; alert on `pending_reservations` age `> 60s`.

### Common mistakes
- **Assuming `cache_read_input_tokens` count toward ITPM:** They are excluded on current Claude models (`SRC-020`), which is why warm caches allow `5x`–`10x` higher RPM—and why cold starts spike ITPM violently.
- **Using `5m` cache TTL on Batch API jobs:** Batch queues often exceed `5` minutes; use `1h` TTL (`SRC-021`).
- **Ignoring `29d` Batch API retention under ZDR:** Batch API is ZDR-ineligible (`SRC-021`).

The next section pins the exact current platform limits and compares how Anthropic Direct API, Bedrock, Vertex AI, Microsoft Foundry, and vLLM V1 expose these controls.

---

## 8. Claude ecosystem and current platform specifics

- **Verification Status & Date:** Verified `2026-11-30`.
  - **Claude 5.5 Pricing & `100K` Cliff (`GA`, `SRC-003`):** `claude-haiku-5-5` (`<= 100K`: `$0.10`/`$0.50`; `> 100K`: `$0.50`/`$2.50`), `claude-sonnet-5-5` (`$2.00`/`$10.00`), `claude-opus-5-5` (`$4.00`/`$20.00`; Fast mode `2x`; US-only `1.1x`).
  - **Prompt Caching (`GA`, `SRC-009`):** `512`-token minimum breakpoint on Claude 5.5 (`5m` `1.25x` write, `1h` `2.0x` write, `0.05x` read on Sonnet/Opus 5.5, `0.1x` read on Haiku 5.5).
  - **Message Batches API (`GA`, `SRC-021`):** `0.5x` discount, `100,000` requests / `256 MB`, `24h` window, `29d` retention (ZDR-ineligible), multiplicative cache stacking (`0.025x` Sonnet/Opus read).
  - **vLLM V1 (`Current`, `SRC-033`):** PagedAttention, continuous batching, APC, chunked prefill, disaggregated prefill.

### Cloud & Serving Parity Matrix

| Capability | Anthropic Direct API | Amazon Bedrock | Google Vertex AI | Microsoft Foundry | Self-Hosted vLLM V1 |
|---|---|---|---|---|---|
| **Prompt Caching** | `5m` / `1h` TTL (`0.05x`–`0.1x` read) | Bedrock Prompt Caching (model-dependent) | Context Caching (explicit TTL) | Provider-dependent prompt caching | Automatic Prefix Caching (APC) |
| **Batch Discount** | `0.5x` (`100K` req / `256 MB`, `24h`, `29d` ret.) | Bedrock Batch Inference (`50%` on supported) | Vertex Batch Prediction (`50%` on supported) | Azure OpenAI / Foundry Batch (`50%`) | Offline queue / continuous batching |
| **Rate-Limit Accounting** | Cache-aware ITPM (excludes `cache_read`) | Tokens/min + Requests/min quotas | Dynamic Shared Quota / PTU | TPM / RPM + Provisioned Throughput | GPU VRAM / KV-cache saturation |
| **Latency Controls** | Fast mode (`2x` on Opus 5.5), streaming | Cross-region inference profiles | Provisioned Throughput (PTU) | Provisioned Throughput (PTU) | Chunked prefill, disaggregated prefill, spec. decode |
| **ZDR Compatibility** | Standard API ZDR-eligible; **Batch is NOT** | AWS VPC/no-retention defaults | Vertex ZDR / VPC-SC | Foundry data-privacy controls | Full VPC isolation |

---

## 9. Hands-on exercises

### 9.1 Beginner warm-up
- **Setup & Goal:** Run `python 10-COST-LATENCY-AND-SCALE/cost_latency_engine.py` and verify how `haiku_under_100k_batch_usd` (`0.000675`) jumps to `haiku_over_100k_usd` (`0.01125`) when crossing `100,000` prompt tokens.
- **Acceptance criteria & expected output:** CLI prints valid JSON matching Section 5, and `python -m unittest discover -s 10-COST-LATENCY-AND-SCALE/tests -v` passes all 9 tests.

### 9.2 Core implementation exercise
- **Setup & Goal:** Add a `TokenBucketRateLimiter.active_reservation_count()` helper and a per-tenant `invalidate_entity(tenant_id, entity)` method to `TenantSafeSemanticCache` in `cost_latency_engine.py`, plus `>= 2` unit tests in `tests/test_cost_latency_engine.py`.
- **Acceptance criteria, test instructions & solution rubric:**
  - **Pass:** All 9 existing tests + `>= 2` new tests pass via `python -m unittest discover -s 10-COST-LATENCY-AND-SCALE/tests -v`.
  - **Fail:** Invalidating an entity in `tenant_a` affects `tenant_b` or leaves stale hits active.

### 9.3 Debugging or failure exercise
- **Broken artifact / failure symptom:** A staging `P5` batch job experiences `429` ITPM storms every morning at 08:05 UTC and achieves only `12%` cache hit rate.
- **Diagnosis & fix rubric:** Use `validate_batch_submission(..., expected_queue_wait_minutes=15.0)` to show `5m` TTL expires in the queue (fix: `CacheTTL.ONE_HOUR`), and use `estimate_cold_start_itpm_spike()` to size `TokenBucketRateLimiter` for cold-start bursts.

### 9.4 Architecture decision exercise
- **Constraints & SLA:** Design the `P5` Cost & Serving architecture for Insurance Claims AI (`50,000` overnight PDFs under `24h` SLA, `200` req/min interactive triage `< 2.5s` p95 E2E, strict ZDR on EU claims).
- **Required ADR / trade-off rubric:** Write a 1-page ADR justifying: (a) why EU ZDR claims cannot use Anthropic Batch API (`29d` retention), (b) `1h` cache + Batch stacking for non-ZDR US overnight claims, (c) `CascadeModelRouter` + Haiku `100K` cliff guard, and (d) `TenantSafeSemanticCache` isolation.

### 9.5 Stretch challenge
- **Extended production constraint:** Extend `CascadeModelRouter` with a simulated RouteLLM preference-score predictor that skips Haiku directly to Opus when `complexity_score >= 0.85`, avoiding sequential escalation latency.
- **Validation criteria:** Add `>= 2` unit tests proving `cascade_path == (RouteTier.OPUS_5_5,)` for `complexity_score >= 0.85` and verify `unittest` passes with 0 failures.

### Completion gate
Verify all 7 criteria before marking `M10` complete:
1. Explain TTFT vs. TPOT, Haiku `100K` `5x` cliff, Batch+Cache stacking, cache-aware ITPM, and vLLM V1 PagedAttention.
2. Implement `cost_latency_engine.py` in Python 3.12+ with pricing, token bucket, tenant-safe semantic cache, cascade router, and latency reporter.
3. Pass all `unittest` cases (`python -m unittest discover -s 10-COST-LATENCY-AND-SCALE/tests -v`).
4. Diagnose Haiku `5x` cliffs, cold-start ITPM spikes, Batch `5m` TTL expiry, and cross-tenant cache leaks.
5. Complete the Exercise 9.4 ADR with explicit ZDR, SLA, and cost trade-offs.
6. Pass Section 12 closed-book Q&A and all 3 scenarios.
7. Integrate the `P5` Cost/Latency Optimization Report into your `P5` deliverable.

---

## 10. Certification lens

### Developer certification lens (`CCDV-F` / `CCDV-P`)
- **Pricing, Caching & Rate-Limit Mechanics (`SRC-003`, `SRC-009`, `SRC-020`, `SRC-021`):** Calculate exact cost with Haiku `100K` `5x` cliff and Batch (`0.5x`) + Cache (`0.05x`/`0.1x`) stacking; implement `reserve(input + max_tokens)` + `settle(usage)` with cache-aware ITPM (`cache_read` excluded).
- **Semantic Cache & Cascade Safety:** Enforce `tenant_id` filtering *before* vector similarity, entity matching, and TTL expiry.

### Architect certification lens (`CCAR-P`)
- **Compliance & Serving Topology (`SRC-021`, `SRC-033`):** Reject Batch API for ZDR workloads (`29d` retention); select between Anthropic Direct, Bedrock/Vertex/Foundry PTUs, and self-hosted vLLM V1 (PagedAttention, chunked prefill, disaggregated prefill) based on utilization, latency SLOs, and data residency.

---

## 11. Summary and refresher

- **Key takeaways:**
  - **TTFT vs. TPOT (`SRC-033`):** TTFT is prefill/compute-bound; TPOT is decode/memory-bandwidth-bound.
  - **Claude 5.5 Cliffs & Stacking (`SRC-003`, `SRC-009`, `SRC-021`):** Haiku `> 100K` bills the entire request at `5x`; Batch (`0.5x`) + Cache read stacks to `0.025x` (Sonnet/Opus) and `0.05x` (Haiku `<= 100K`); use `1h` TTL for batch queues `> 5m`.
  - **Cache-Aware ITPM (`SRC-020`):** `cache_read_input_tokens` are excluded from ITPM—guard against cold-start ITPM spikes on TTL expiry.
  - **Token-Bucket & Semantic Cache:** Always `reserve()` then `settle()` refunds; always hard-filter `tenant_id` before similarity search.
  - **vLLM V1 (`SRC-033`):** PagedAttention eliminates `60%`–`80%` VRAM fragmentation; APC, chunked prefill, and disaggregated prefill optimize throughput and tail latency.
- **Rules of thumb & decision checklist:**
  - [ ] Are `claude-haiku-5-5` prompts capped `<= 100,000` total tokens?
  - [ ] Do async Batch API jobs use `1h` cache TTL and exclude ZDR-restricted data?
  - [ ] Does `TokenBucketRateLimiter` call `settle()` in a `finally` block?
  - [ ] Does `TenantSafeSemanticCache` filter `tenant_id` *before* vector search and check entity IDs + TTL?
- **Common traps:** Crossing `100K` on Haiku; using Batch API on ZDR data; omitting `tenant_id` pre-filtering in semantic caches; forgetting cold-start ITPM spikes.

### Resources
1. **Anthropic Pricing & Models Overview** — Anthropic (`T1`, Checked `2026-11-30`): https://platform.claude.com/docs/en/models-and-pricing/pricing — Claude 5.5 rates and Haiku `100K` `5x` cliff (`SRC-003`, `SRC-001`).
2. **Anthropic Prompt Caching & Batch Processing** — Anthropic (`T1`, Checked `2026-11-30`): https://platform.claude.com/docs/en/build-with-claude/prompt-caching & https://platform.claude.com/docs/en/build-with-claude/batch-processing — `0.05x`/`0.1x` reads, `0.5x` batch stacking, `100K`/`256 MB`/`29d` retention (`SRC-009`, `SRC-021`).
3. **Anthropic Rate Limits** — Anthropic (`T1`, Checked `2026-11-30`): https://platform.claude.com/docs/en/api/rate-limits — Cache-aware ITPM (`cache_read` excluded) (`SRC-020`).
4. **vLLM V1 & PagedAttention** — vLLM Project / UC Berkeley (`T1`, Checked `2026-11-30`): https://docs.vllm.ai/en/latest/ — PagedAttention (`arXiv:2309.06180`), continuous batching, APC, chunked prefill (`SRC-033`).
5. **FrugalGPT & RouteLLM** — Stanford / LMSYS (`T1`, Checked `2026-11-30`): https://arxiv.org/abs/2406.18665 — Model cascades (`arXiv:2305.05176`) and preference routing (`SRC-060`).

---

## 12. Knowledge check and Q&A

### Questions

**Q1 (TTFT vs. TPOT Bottlenecks — Objective 1):** What hardware/compute bottleneck primarily governs TTFT versus TPOT during LLM inference (`SRC-033`)?
- A) TTFT is memory-bandwidth-bound; TPOT is compute/FLOPs-bound
- B) TTFT is compute/prefill-bound; TPOT is memory-bandwidth-bound (reading weights and KV-cache from HBM)
- C) Both are strictly network-bound
- D) Both are strictly disk-I/O-bound

**Q2 (`claude-haiku-5-5` `100K` Cliff — Objective 2 & 5):** A `claude-haiku-5-5` request has `11,000` uncached input tokens, `90,000` cache-read tokens, and `500` output tokens (`SRC-003`). How is it billed?
- A) Only the `1,000` tokens over `100K` are billed at `5x`
- B) The **entire** request (`101,000` input + `500` output) is billed at the `5x` tier (`$0.50` in / `$0.05` cache read / `$2.50` out per MTok)
- C) Cache-read tokens do not count toward the `100K` threshold
- D) It is automatically downgraded to `0.5x`

**Q3 (Batch + Cache Multiplicative Stacking — Objective 2):** On `claude-sonnet-5-5`, base input is `$2.00/MTok` and interactive cache read is `$0.10/MTok` (`0.05x`). When stacked with the `0.5x` Batch API (`SRC-009`, `SRC-021`), what is the effective cache-read cost per MTok?
- A) `$0.05/MTok` (`0.025x` of `$2.00`)
- B) `$1.00/MTok` (`0.50x`)
- C) `$0.20/MTok` (`0.10x`)
- D) `$0.00/MTok` (free)

**Q4 (Batch API ZDR & TTL — Objective 2 & 6):** Why should an async Batch API job with a `15`-minute queue wait avoid `5m` cache TTL and avoid strict ZDR payloads (`SRC-021`)?
- A) `5m` TTL expires before execution (`1h` TTL survives queue wait), and Batch API retains data for `29` days (ZDR-ineligible)
- B) `5m` TTL is `2x` more expensive than `1h` TTL
- C) Batch API only supports `claude-opus-5-5`
- D) Batch API deletes results after `1` second

**Q5 (Cache-Aware ITPM — Objective 1 & 5):** Which token fields count toward ITPM rate limits on current Claude models (`SRC-020`)?
- A) Only `cache_read_input_tokens`
- B) `input_tokens + cache_creation_input_tokens` (`cache_read_input_tokens` are excluded)
- C) `output_tokens` only
- D) All three input fields plus `output_tokens`

**Q6 (Token-Bucket Reservation + Settlement — Objective 3):** In `TokenBucketRateLimiter`, what happens in `reserve()` vs. `settle()`?
- A) `reserve()` deducts `estimated_input + max_tokens` (returning `429` if insufficient); `settle()` charges actual `input + cache_creation + output`, refunds unused tokens, and records USD spend
- B) `reserve()` always returns `200`; `settle()` throws `429`
- C) `settle()` charges `cache_read_input_tokens` at `5x`
- D) `reserve()` only checks `output_tokens`

**Q7 (Semantic Cache Isolation — Objective 3 & 5):** Why must `TenantSafeSemanticCache` filter `tenant_id` *before* vector similarity search and check `required_entities`?
- A) To prevent cross-tenant data leakage and false positives on structurally identical queries with different claim IDs
- B) To reduce embedding dimensionality from `1536` to `64`
- C) To disable TTL expiration
- D) To bypass cosine similarity

**Q8 (vLLM V1 PagedAttention — Objective 1):** What primary problem does PagedAttention (`arXiv:2309.06180`, `SRC-033`) solve in GPU serving?
- A) It eliminates `60%`–`80%` KV-cache VRAM fragmentation by paging KV blocks into non-contiguous virtual memory
- B) It replaces Python with C++ for client SDKs
- C) It compresses weights to `1`-bit integers
- D) It removes the need for `TTFT`

**Q9 (vLLM V1 Chunked Prefill — Objective 1 & 6):** Why does vLLM V1 enable Chunked Prefill (`SRC-033`)?
- A) To split long prefills into chunks interleaved with decode steps so long prompts do not stall TPOT for active users
- B) To disable Automatic Prefix Caching
- C) To increase `29d` Batch retention
- D) To force static batching

**Q10 (Model Cascades — Objective 2 & 3):** How does `FrugalGPT` (`arXiv:2305.05176`, `SRC-060`) differ from `RouteLLM` (`arXiv:2406.18665`)?
- A) `FrugalGPT` cascades sequentially (`cheap -> expensive`) using confidence checks; `RouteLLM` uses a preference-trained router to predict the best model upfront
- B) `RouteLLM` only runs deterministic regexes
- C) `FrugalGPT` requires fine-tuning every model
- D) Both always invoke `Opus` first

### Scenario practice

**Scenario 1 (Easy — Haiku `100K` Cliff & Batch TTL):**
Your team runs `claude-haiku-5-5` with `92,000` cached prefix tokens and adds `9,000` uncached RAG tokens (`101,000` total) in a Batch API job with `12`-minute queue times and `5m` cache TTL. Explain the two cost/efficiency failures and the exact fixes.

**Scenario 2 (Medium — Cold-Start ITPM Spike & Token-Bucket Settlement):**
A service running `100` req/min (`500` uncached + `10,000` cached prefix, `90%` warm hit rate) suffers a `429` storm when cache TTL expires. Compute the warm vs. cold ITPM spike using `estimate_cold_start_itpm_spike()` and explain how `TokenBucketRateLimiter.reserve()` + `settle()` prevent over-admission while refunding unused `max_tokens`.

**Scenario 3 (Hard — End-to-End `P5` Cost, Latency & ZDR Architecture):**
Design the `P5` architecture for an Insurance Claims platform handling: (1) `60,000` daily non-ZDR US claims (`24h` SLA), (2) `200` req/min interactive EU ZDR claims (`< 2.5s` p95 E2E), and (3) multi-tenant FAQ lookups (`CLM-xxx`). Specify Batch+Cache stacking, ZDR boundaries, `CascadeModelRouter`, `TenantSafeSemanticCache`, and TTFT/TPOT targets.

---

### Answer key & distractor rationales

- **Q1: B.**
  - *Key evidence:* Prefill processes prompt tokens in parallel (compute/FLOPs-bound TTFT); decode reads weights + KV-cache per token from HBM (memory-bandwidth-bound TPOT, `SRC-033`).
  - *Distractors:* A reverses the bottlenecks; C and D are not the primary GPU inference bottlenecks.
  - *Principle:* Optimize TTFT via prefix caching/chunked prefill and TPOT via smaller models/quantization/speculative decoding.

- **Q2: B.**
  - *Key evidence:* Total prompt tokens (`11,000 + 90,000 = 101,000`) exceed `100,000`, triggering the `5x` tier across the **entire** request (`SRC-003`).
  - *Distractors:* A is false (the `5x` multiplier applies to the entire request, not just the `1,000` tokens over `100K`); C is false (cache-read tokens *do* count toward total prompt tokens for the `100K` threshold); D is false (there is no automatic `0.5x` downgrade; exceeding `100K` triggers the `5x` tier).
  - *Principle:* Enforce hard prompt budgets below `100K` on `claude-haiku-5-5`.

- **Q3: A.**
  - *Key evidence:* `$0.10/MTok` (`0.05x`) * `0.5x` Batch = `$0.05/MTok` (`0.025x` of `$2.00`, `SRC-009`, `SRC-021`).
  - *Distractors:* B is false (`$1.00/MTok` applies only the `0.5x` Batch discount to base input without the `0.05x` cache-read discount); C is false (`$0.20/MTok` corresponds to `0.10x` of `$2.00`, not the `0.025x` stacked cache-read + Batch rate); D is false (cache reads are discounted to `0.025x`, never free at `$0.00/MTok`).
  - *Principle:* Prompt caching and Batch API discounts stack multiplicatively.

- **Q4: A.**
  - *Key evidence:* Batch queues often exceed `5` minutes (requiring `1h` TTL), and Batch API retains data `29` days (ZDR-ineligible, `SRC-021`).
  - *Distractors:* B is false (`1h` TTL cache writes cost `2x` base input vs. `1.25x` for `5m` TTL, not the reverse); C is false (Batch API supports multiple Claude models, not only `claude-opus-5-5`); D is false (Batch API retains data/results for `29` days, not `1` second).
  - *Principle:* Match cache TTL to queue latency and enforce ZDR boundaries before batching.

- **Q5: B.**
  - *Key evidence:* Current Claude models exclude `cache_read_input_tokens` from ITPM (`SRC-020`).
  - *Distractors:* A is false (`cache_read_input_tokens` are excluded from ITPM on current Claude models, while `input_tokens` and `cache_creation_input_tokens` count); C is false (`output_tokens` count toward OTPM, not ITPM); D is false (`cache_read_input_tokens` are excluded from ITPM and `output_tokens` are tracked separately under OTPM).
  - *Principle:* Size rate limiters for cold-start ITPM spikes when caches miss.

- **Q6: A.**
  - *Key evidence:* `reserve()` deducts `estimated_input + max_tokens` (`429` if short); `settle()` charges actual ITPM+OTPM, refunds unused tokens, and tracks USD spend.
  - *Distractors:* B is false (`reserve()` is the admission gate that returns `429` when capacity is insufficient; `settle()` reconciles post-call); C is false (`settle()` refunds unused reserved tokens and does not charge `cache_read_input_tokens` at `5x`); D is false (`reserve()` checks `estimated_input + max_tokens`, not `output_tokens` alone).
  - *Principle:* Pre-reserve worst-case capacity and post-settle actual usage.

- **Q7: A.**
  - *Key evidence:* Filtering `tenant_id` first prevents cross-tenant leakage; entity matching prevents false positives on `"CLM-100"` vs `"CLM-200"`.
  - *Distractors:* B is false (tenant pre-filtering and entity checks enforce isolation and precision; they do not reduce embedding dimensionality); C is false (semantic caches still require bounded TTL expiration); D is false (entity checks complement cosine similarity after tenant pre-filtering rather than bypassing it).
  - *Principle:* Never trade tenant isolation or entity precision for cache hit rate.

- **Q8: A.**
  - *Key evidence:* PagedAttention eliminates `60%`–`80%` VRAM fragmentation via non-contiguous KV blocks (`SRC-033`, `arXiv:2309.06180`).
  - *Distractors:* B is false (PagedAttention manages GPU KV-cache memory inside the serving engine, not client SDK languages); C is false (PagedAttention pages KV-cache blocks rather than compressing model weights to `1`-bit integers); D is false (prefill still incurs TTFT; PagedAttention improves KV-cache memory utilization and batch concurrency).
  - *Principle:* Virtualizing KV-cache memory unlocks higher batch concurrency.

- **Q9: A.**
  - *Key evidence:* Chunked prefill interleaves prefill chunks with decode steps to protect TPOT tail latency (`SRC-033`).
  - *Distractors:* B is false (Chunked Prefill works alongside Automatic Prefix Caching rather than disabling it); C is false (Chunked Prefill is an inference-engine scheduling technique unrelated to Batch API `29`-day retention); D is false (Chunked Prefill supports continuous batching and reduces TPOT stalls rather than forcing static batching).
  - *Principle:* Bound prefill chunk sizes to prevent head-of-line blocking on decode.

- **Q10: A.**
  - *Key evidence:* FrugalGPT cascades sequentially; RouteLLM predicts the winning model upfront (`SRC-060`).
  - *Distractors:* B is false (RouteLLM trains a preference-based router model, not deterministic regexes); C is false (FrugalGPT routes across existing models with confidence/scoring checks rather than fine-tuning every model); D is false (both try to avoid expensive models like `Opus` unless needed; FrugalGPT starts cheap and RouteLLM routes upfront).
  - *Principle:* Use cascades when sequential fallback is acceptable and upfront routers when tail latency is tight.

#### Scenario Rubrics
- **Scenario 1:** (1) `101,000 > 100,000` triggers the `5x` Haiku cliff across the entire request (`SRC-003`); fix by trimming RAG context `< 100,000` total tokens. (2) `5m` cache TTL expires during the `12`-minute batch queue wait; switch to `CacheTTL.ONE_HOUR` (`SRC-021`).
- **Scenario 2:** Warm ITPM = `100 * (500 + 0.10 * 10,000) = 150,000`; Cold ITPM = `100 * (500 + 10,000) = 1,050,000` (`7.0x` spike). `TokenBucketRateLimiter.reserve()` blocks overload with `429` + `retry_after_seconds`, while `settle()` refunds unused `max_tokens` and excluded `cache_read_input_tokens` so healthy traffic is not starved.
- **Scenario 3:** (1) US non-ZDR `60K` claims use Batch API (`0.5x`) + `1h` cache stacking (`0.025x` Sonnet reads). (2) EU ZDR claims use standard Messages API (never Batch API due to `29d` retention) with `CascadeModelRouter` (`Deterministic -> Haiku <=100K -> Sonnet -> Opus`) + `TokenBucketRateLimiter` + `5m`/`1h` caching. (3) FAQ lookups use `TenantSafeSemanticCache` with hard `tenant_id` pre-filtering, `entities` match, and bounded TTL. (4) Keep interactive p95 E2E `< 2,500ms` by bounding `output_tokens` and monitoring TTFT/TPOT percentiles.
