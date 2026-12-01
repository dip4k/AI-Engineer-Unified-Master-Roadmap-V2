# D6 — Cost and Latency Optimization at Scale (`8%`)

- **Exam Weight:** `8%` (~5 scored items of 60)
- **Verified Named Skills (`v1.0`):** `Cost Architecture at Scale` · `Latency Engineering` *(strictly 2 skills in `v1.0`)*
- **Canonical Core Modules:** [M01 Foundations](../../../../01-LLM-FOUNDATIONS/README.md) · [M03 Context Engineering](../../../../03-CONTEXT-ENGINEERING/README.md) · [M10 Cost, Latency & Scale](../../../../10-COST-LATENCY-AND-SCALE/README.md)

---

## 1. Exam Scope & Objective Coverage Map

| Objective ID | Official Named Skill (`v1.0`) | Guide Section | Scenario Bank | Artifact Diagnostics | Question Bank |
|---|---|---|---|---|---|
| `D6.1` | Cost Architecture at Scale | [§4.1](#41-cost-architecture-at-scale-d61), [§5.1–§5.3](#5-progressive-worked-examples-python-312) | [`S15`](../Scenario-Bank/Scenarios.md#s15--eliminating-haiku-55s-100k-tier-cliff--per-tenant-quotas-d61) | [`DIAG-02`](../Artifact-Diagnostics/Diagnostics.md#diag-02--prompt-cache-misses--haiku-tier-cliff-domain-1--domain-6) | [`Q24`](../Question-Bank/Questions.md#q24-d61--cost-architecture-at-scale) |
| `D6.2` | Latency Engineering | [§4.2](#42-latency-engineering-d62), [§5.2](#52-production-prompt-caching-effort-tuning--parallel-tool-execution) | [`S16`](../Scenario-Bank/Scenarios.md#s16--cutting-p95-total-latency-without-hurting-ttft-d62) | [`DIAG-08`](../Artifact-Diagnostics/Diagnostics.md#diag-08--high-total-latency-despite-fast-ttft-domain-6) | [`Q25`](../Question-Bank/Questions.md#q25-d62--latency-engineering) |

---

## 2. Prerequisites

Before studying Domain 6, you should understand:
1. Claude token accounting: `input_tokens`, `cache_creation_input_tokens`, `cache_read_input_tokens`, and `output_tokens`.
2. Prefix-based Key-Value (`KV`) caching in Transformer models and why mutating an early token invalidates all downstream cached prefixes.
3. Basic Service Level Objectives (`SLOs`) such as `p95` latency and the difference between synchronous request-response and asynchronous batch processing.

---

## 3. Core Mental Model

An agent prototype that costs `$0.12` per run in staging can burn tens of thousands of dollars per month at fleet scale—or miss interactive `SLOs` because sequential tool calls and uncached system prompts add 8 seconds of avoidable delay.

Cost and latency at scale are governed by three levers: **routing** (send simple work to smaller models), **prefix reuse** (cache static `Tools -> System -> Messages` blocks), and **parallelism** (overlap independent tool calls and stream tokens early).

```mermaid
---
config:
  fontFamily: "Arial, sans-serif"
  flowchart:
    htmlLabels: false
    padding: 16
---
flowchart TD
    Req["Incoming Request"] --> Budget{"Tenant Budget OK?"}
    Budget -->|"Exceeded"| Reject["Degrade / Rate-Limit\nTenant"]
    Budget -->|"OK"| Route{"Complexity / SLA?"}
    Route -->|"Simple /\nHigh Volume"| Haiku["Haiku 5.5 (<=100K)\n+ Prompt Cache"]
    Route -->|"Complex Reasoning"| Sonnet["Sonnet 5.5 / Opus 5.5\n(effort='medium')"]
    Route -->|"Async /\nNon-Interactive"| Batch["Message Batches API\n(50% Off + Cache Stack)"]
```

---

## 4. Concepts & Technical Deep Dives

### 4.1 Cost Architecture at Scale (`D6.1`)

#### Model Routing & Cascades
Do not route every request to your largest frontier model. Use **model cascades** (inspired by FrugalGPT / RouteLLM):
1. **Deterministic Layer (`$0`):** Regex, schema validators, or exact cache lookups handle trivial classifications first.
2. **Fast Tier (`claude-haiku-5-5`):** Handles high-volume extraction, routing, and straightforward summarization—provided total prompt size stays `<= 100K` tokens.
3. **Balanced / Frontier Tier (`claude-sonnet-5-5` / `claude-opus-5-5`):** Escalate only low-confidence turns, multi-step synthesis, or complex reasoning.

#### The Haiku 5.5 `100K` Pricing Cliff (`5x` Jump)
A critical `CCDV-P` exam invariant is `claude-haiku-5-5`'s prompt-length tier cliff:
- **`<= 100,000` total prompt tokens:** `$0.10 / MTok` input, `$0.50 / MTok` output (`$0.01 / MTok` cache read at `0.1x`).
- **`> 100,000` total prompt tokens:** **`$0.50 / MTok`** input, **`$2.50 / MTok`** output (`$0.05 / MTok` cache read)—an immediate **`5x` price jump** on the entire request!
- **Critical rule:** Total prompt tokens for the `100K` check equal `input_tokens + cache_creation_input_tokens + cache_read_input_tokens`. Putting `95K` tokens in prompt cache and adding `6K` uncached user tokens still crosses `100K` (`101K` total) and triggers the `5x` cliff.

#### Prompt Caching Economics & Exact Cache Floors
Prompt caching reuses precomputed `KV` states when prefixes match byte-for-byte in strict order: **`Tools -> System -> Messages`**.

| Model | Base Input (`/ MTok`) | Output (`/ MTok`) | 5-Min Write (`1.25x`) | 1-Hour Write (`2.0x`) | Cache Read | Min Cache Floor (Tokens) |
|---|---|---|---|---|---|---|
| **`claude-haiku-5-5` (`<=100K`)** | `$0.10` | `$0.50` | `$0.125` | `$0.20` | `$0.01` (`0.1x`) | `512` |
| **`claude-haiku-5-5` (`>100K`)** | `$0.50` | `$2.50` | `$0.625` | `$1.00` | `$0.05` (`0.1x`) | `512` |
| **`claude-sonnet-5-5`** | `$2.00` | `$10.00` | `$2.50` | `$4.00` | `$0.10` (`0.05x`) | `512` |
| **`claude-opus-5-5`** | `$4.00` | `$20.00` | `$5.00` | `$8.00` | `$0.20` (`0.05x`) | `512` |

**Exact Minimum Cacheable Token Thresholds Across Models:**
- **`512` tokens:** `5.2` / `5.5` (`claude-haiku-5-5`, `claude-sonnet-5-5`, `claude-opus-5-5`, `claude-fable-5-2`)
- **`1,024` tokens:** `claude-sonnet-4-6`, `4.8`, `sonnet-5`
- **`2,048` tokens:** `claude-opus-4-7`
- **`4,096` tokens:** `claude-opus-4-5`, `claude-opus-4-6`, `claude-haiku-4-5`

If your static prefix is `1,500` tokens and you switch from `claude-sonnet-5-5` (`512` floor) to `claude-opus-4-7` (`2,048` floor), caching silently stops working and `cache_creation_input_tokens` drops to `0`.

#### Batch API (`0.5x`) & Multiplicative Cache Stacking
For asynchronous workloads that tolerate a **24-hour completion window** (up to `100,000` requests or `256 MB` per batch; `29-day` data retention), the **Message Batches API** applies a flat **`0.5x` (`50%`) discount**—and **stacks multiplicatively** with prompt caching:
- **Batch + Cache Read (`Sonnet 5.5` / `Opus 5.5`):** `0.05x * 0.5x = 0.025x` (`$0.05 / MTok` on Sonnet 5.5).
- **Batch + Cache Read (`Haiku 5.5 <=100K`):** `0.10x * 0.5x = 0.05x` (`$0.005 / MTok`).
- **Batch + 5m Cache Write:** `1.25x * 0.5x = 0.625x`.

#### Worked Numerical Cost Trace (10,000 Requests/Day)
Suppose each request has a **`50,000`-token static context**, **`2,000` uncached user tokens**, and **`500` output tokens** (`52,000` total input tokens, safely `<= 100K`):
- **Uncached Realtime `claude-haiku-5-5`:** `10,000 * (0.052 * $0.10 + 0.0005 * $0.50) = 10,000 * ($0.0052 + $0.00025) = $54.50 / day`.
- **Cached Realtime `claude-haiku-5-5` (99% cache hit):** `10,000 * (0.050 * $0.01 + 0.002 * $0.10 + 0.0005 * $0.50) = 10,000 * ($0.0005 + $0.0002 + $0.00025) = $9.50 / day` (`82.6%` savings).
- **Cached Batch `claude-haiku-5-5` (`0.5x` stack):** `$9.50 * 0.5 = $4.75 / day`.
- **What if the static context grows to `102,000` tokens (`104K` total > `100K`)?** Haiku 5.5 jumps `5x` across the entire request: `10,000 * (0.102 * $0.05 + 0.002 * $0.50 + 0.0005 * $2.50) = $73.50 / day` even with `99%` cache hits!

#### Per-Tenant Budget Enforcement
Org-wide spend caps trigger `429 enforced_spend_limit_reached` across *all* customers when one noisy tenant spikes. Isolate tenants at the application gateway using **per-tenant token-bucket budgets**, soft alerts (e.g., `80%` quota), and hard per-tenant circuit breakers or model-downgrade policies.

---

### 4.2 Latency Engineering (`D6.2`)

#### Decomposing `TTFT` vs. Total Latency
Never treat latency as a single number. Every Claude response has two distinct phases:
1. **Time-to-First-Token (`TTFT`):** Time from request arrival until the first visible output token streams back. Driven by **network RTT**, **uncached prompt prefill tokens**, and **adaptive thinking tokens** emitted before visible text.
2. **Total Latency (End-to-End):** `TTFT + (Output Tokens * Time-Per-Output-Token) + Sequential Tool Round-Trips`.

If `TTFT` is `400 ms` but `p95` total latency is `11.5 seconds`, streaming is already working—your bottleneck is **decode length** or **sequential tool round-trips**.

#### Four Primary Latency Levers

| Lever | Primary Target | Mechanism & Trade-Off |
|---|---|---|
| **1. Streaming (`messages.stream()`)** | Perceived `TTFT` | Streams Server-Sent Events (`SSE`) as tokens generate; does **not** reduce total decode time or sequential tool round-trips |
| **2. Parallel Tool Execution** | Total Latency | When Claude emits multiple independent `tool_use` blocks in one turn, execute them concurrently (`asyncio.gather`); cuts turn time from $\sum t_i$ to $\max(t_i)$. *Only* parallelize read-safe / conflict-free tools |
| **3. Cache Checkpointing** | `TTFT` + Cost | Reuses precomputed `KV` state for static `Tools -> System -> Messages` blocks, slashing prefill compute on long prompts |
| **4. Effort-Level Tuning** | `TTFT` + Total Latency + Cost | Pass `output_config={"effort": "low" | "medium" | "high" | "max"}` on `4.7+`/`5.x` so routine routing/formatting turns do not burn extra thinking tokens. **Never** pass deprecated `budget_tokens` on `4.7+`/`5.x` (`400` error) |

---

## 5. Progressive Worked Examples (Python 3.12+)

### 5.1 Minimal: Haiku 5.5 `100K` Cliff & Batch+Cache Cost Calculator (Python 3.12+)

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class CostBreakdown:
    total_prompt_tokens: int
    cliff_triggered: bool
    realtime_usd: float
    batch_usd: float


def estimate_haiku_55_cost(
    *,
    uncached_input_tokens: int,
    cache_read_tokens: int,
    cache_write_5m_tokens: int,
    output_tokens: int,
) -> CostBreakdown:
    """Compute Haiku 5.5 realtime vs. Batch (0.5x) cost including the 100K cliff."""
    total_prompt = uncached_input_tokens + cache_read_tokens + cache_write_5m_tokens
    cliff = total_prompt > 100_000

    # Haiku 5.5 pricing per 1M tokens: 5x jump above 100K total prompt tokens
    in_rate = 0.50 if cliff else 0.10
    out_rate = 2.50 if cliff else 0.50
    read_rate = in_rate * 0.10
    write_5m_rate = in_rate * 1.25

    realtime = (
        (uncached_input_tokens / 1_000_000) * in_rate
        + (cache_read_tokens / 1_000_000) * read_rate
        + (cache_write_5m_tokens / 1_000_000) * write_5m_rate
        + (output_tokens / 1_000_000) * out_rate
    )
    return CostBreakdown(
        total_prompt_tokens=total_prompt,
        cliff_triggered=cliff,
        realtime_usd=round(realtime, 6),
        batch_usd=round(realtime * 0.5, 6),
    )


under = estimate_haiku_55_cost(
    uncached_input_tokens=4_000, cache_read_tokens=95_000, cache_write_5m_tokens=0, output_tokens=500
)
over = estimate_haiku_55_cost(
    uncached_input_tokens=6_000, cache_read_tokens=95_000, cache_write_5m_tokens=0, output_tokens=500
)
print("99K prompt:", under)
print("101K prompt (cliff!):", over)
```

**Why this works & edge cases:**
- Crossing from `99,000` to `101,000` total prompt tokens triggers `cliff_triggered=True`, jumping realtime cost from `$0.0016` to `$0.0090` (**more than `5.6x`** for adding just `2,000` tokens).
- Remember that `cache_read_tokens` **count toward** the `100K` limit.

---

### 5.2 Production: Prompt Caching, Effort Tuning & Parallel Tool Execution

```python
import asyncio
import os
from anthropic import AsyncAnthropic


class TenantBudgetExceededError(RuntimeError):
    """Raised when a single tenant exhausts its allocated spend cap."""


class TenantBudgetGuard:
    """Simple per-tenant spend tracker isolating noisy neighbors."""

    def __init__(self, limits_usd: dict[str, float]) -> None:
        self._limits = limits_usd
        self._spent: dict[str, float] = {}

    def check_and_reserve(self, tenant_id: str, estimated_usd: float) -> None:
        used = self._spent.get(tenant_id, 0.0)
        cap = self._limits.get(tenant_id, 0.0)
        if used + estimated_usd > cap:
            raise TenantBudgetExceededError(
                f"Tenant {tenant_id} exceeded budget ({used:.4f} + {estimated_usd:.4f} > {cap:.4f})"
            )
        self._spent[tenant_id] = used + estimated_usd


async def run_low_latency_turn(
    client: AsyncAnthropic,
    system_prompt: str,
    user_query: str,
    tools: list[dict],
) -> tuple[str, list[dict]]:
    """Use ordered prompt caching (Tools -> System -> Messages) and low effort."""
    response = await client.messages.create(
        model="claude-sonnet-5-5",
        max_tokens=1024,
        # Low effort cuts adaptive thinking latency on routine routing/tool turns.
        output_config={"effort": "low"},
        tools=tools,
        system=[
            {
                "type": "text",
                "text": system_prompt,
                "cache_control": {"type": "ephemeral"},
            }
        ],
        messages=[{"role": "user", "content": user_query}],
    )
    tool_calls = [b.model_dump() for b in response.content if b.type == "tool_use"]
    text = "".join(b.text for b in response.content if b.type == "text")
    return text, tool_calls


async def execute_read_tools_parallel(tool_calls: list[dict], registry: dict) -> list[dict]:
    """Run independent read-only tool calls concurrently in one turn."""
    async def _run_one(call: dict) -> dict:
        fn = registry[call["name"]]
        result = await fn(**call["input"])
        return {"type": "tool_result", "tool_use_id": call["id"], "content": str(result)}

    return await asyncio.gather(*(_run_one(c) for c in tool_calls))
```

**Why this works & edge cases:**
- Placing `tools` before `system` (with `cache_control: {"type": "ephemeral"}`) and dynamic `messages` last preserves the `Tools -> System -> Messages` cache prefix across turns.
- `output_config={"effort": "low"}` avoids paying adaptive thinking latency on simple tool-dispatch turns, and `asyncio.gather` collapses `N` independent read-only tool calls from $\sum t_i$ to $\max(t_i)$. Never parallelize stateful write tools that depend on each other's mutations.

---

### 5.3 Production: Batch API (`0.5x`) + Prompt Cache Stacking Payload Builder

```python
def build_batch_requests(
    items: list[tuple[str, str]],
    shared_policy_doc: str,
) -> list[dict]:
    """Build Message Batches API requests that stack 0.5x batch with 0.05x cache reads."""
    requests = []
    for custom_id, ticket_text in items:
        requests.append(
            {
                "custom_id": custom_id,
                "params": {
                    "model": "claude-sonnet-5-5",
                    "max_tokens": 512,
                    "output_config": {"effort": "low"},
                    "system": [
                        {
                            "type": "text",
                            "text": shared_policy_doc,
                            "cache_control": {"type": "ephemeral"},
                        }
                    ],
                    "messages": [{"role": "user", "content": ticket_text}],
                },
            }
        )
    return requests
```

**Why this works & edge cases:**
- Submitting all `items` with the identical `shared_policy_doc` in `system` lets batch workers hit the cached prefix (`0.05x * 0.5x = 0.025x` effective read cost on `claude-sonnet-5-5`).
- Remember Batch API enforces a **24-hour SLA** and **29-day retention** (not eligible for Zero Data Retention (`ZDR`)).

---

## 6. Decision Frameworks & Constraint-Flip Scenarios

### Constraint Flip 1: Noisy Tenant Exhausting Org Spend Cap
- **Initial state:** All tenants share one Anthropic organization key and spend limit.
- **Flip:** One tenant launches an unthrottled backfill job, triggering `429 enforced_spend_limit_reached` for every customer on the platform.
- **Correct decision:** Enforce **per-tenant token-bucket budgets**, soft alerts, and hard per-tenant circuit breakers/degradation in your gateway so one tenant never starves others.

### Constraint Flip 2: Batch Pipeline Becomes Interactive
- **Initial state:** Overnight document classification runs via Message Batches API (`0.5x` discount, 24h SLA).
- **Flip:** Product requires results in under `2 seconds` inside a live user dashboard.
- **Correct decision:** Drop Batch API (cannot meet 2s SLA) and combine **Haiku 5.5 (`<=100K`)** + **prompt caching (`0.1x` read)** + **`effort="low"`** + **streaming (`messages.stream()`)**.

### Constraint Flip 3: Model Upgrade Breaks Prompt Caching
- **Initial state:** A `1,500`-token static system prompt caches cleanly on `claude-sonnet-5-5` (`512`-token floor).
- **Flip:** A team switches that endpoint to `claude-opus-4-7` for higher reasoning quality and sees `cache_creation_input_tokens == 0`.
- **Correct decision:** `claude-opus-4-7` requires a **`2,048`-token** minimum cache floor. Consolidate static instructions/examples above `2,048` tokens (or stay on `claude-opus-5-5` which uses the `512`-token floor).

---

## 7. Failure Modes & Troubleshooting

| Symptom | Likely causes | Evidence to inspect | Correct diagnosis | Recommended fix | Exam trap |
|---|---|---|---|---|---|
| Haiku 5.5 bill jumps `5x` overnight | Total prompt (`input + cache_read + cache_write`) crossed `100K` | `usage` token sum per request (`> 100,000`) | Triggered Haiku 5.5 `>100K` pricing tier cliff (`$0.50/$2.50`) | Trim/chunk context `<=100K` or compare cost vs. cached Sonnet 5.5 | Assuming `cache_read_input_tokens` don't count toward the `100K` limit |
| `cache_creation_input_tokens` stays `0` | Prefix below model's cache floor (`512`/`1,024`/`2,048`/`4,096`) or mutated prefix | `usage.cache_creation_input_tokens` & token count of `Tools + System` | Prefix too short for target model or dynamic data placed before `cache_control` | Order `Tools -> System -> Messages` and pad/consolidate above model floor | Putting timestamps or user IDs in `system` before `cache_control` |
| `TTFT` is `350 ms` but `p95` total latency is `12 s` | Sequential multi-turn tool calls or verbose `max_tokens` decode | Per-turn trace spans (`tool_use` count vs. decode duration) | Total latency dominated by sequential tool round-trips or output length | Execute independent read tools in parallel (`asyncio.gather`) and cap output | Enabling `stream=True` and expecting total latency to drop |
| `400 Bad Request` on thinking config | Passed deprecated `budget_tokens` to `4.7+` or `5.x` model | Request JSON payload (`thinking` block) & `400` error message | `4.7+`/`5.x` reject manual `budget_tokens` in favor of adaptive thinking | Switch to `thinking={"type": "adaptive"}` + `output_config={"effort": ...}` | Trying to tune `budget_tokens` lower on `claude-sonnet-5-5` |
| `429 enforced_spend_limit_reached` across all users | Shared org spend cap hit by one tenant; retry loop hammering `429` | HTTP `429` `error.type` & per-tenant token telemetry | Billing cap (not transient rate limit) + missing tenant isolation | Stop retrying `enforced_spend_limit_reached`; add per-tenant quotas | Retrying `enforced_spend_limit_reached` with exponential backoff |

---

## 8. What Candidates Commonly Confuse

| Concept A | Concept B | Difference | How to identify in a scenario | Memory aid |
|---|---|---|---|---|
| **`TTFT`** | **Total Latency** | `TTFT` = time to first token (prefill/thinking); Total = `TTFT` + decode + tool loops | User sees first word fast (`0.4s`) but waits `10s` for final answer | **TTFT = Start; Total = Finish** |
| **Streaming (`stream=True`)** | **Parallel Tool Execution** | Streaming improves perceived `TTFT`; parallel tools cut total multi-tool turn time | Scenario has 4 independent MCP lookups taking `2s` each | **Stream = First Token; Parallel = Multi-Tool** |
| **Haiku 5.5 `<=100K`** | **Haiku 5.5 `>100K`** | `<=100K` is `$0.10/$0.50`; `>100K` jumps `5x` to `$0.50/$2.50` across all tokens | Prompt grows from `98K` to `102K` and bill jumps `5x` | **100K + 1 = 5x cliff** |
| **Cache Read (`0.05x`/`0.1x`)** | **Batch (`0.5x`)** | Cache read discounts repeated prefixes; Batch discounts async 24h jobs—and they stack | Offline nightly job with shared 20K system prompt | **Cache + Batch = Multiply (`0.025x`/`0.05x`)** |
| **`budget_tokens`** | **`output_config.effort`** | `budget_tokens` is rejected (`400`) on `4.7+`/`5.x`; `effort` (`low..max`) controls adaptive thinking | Migrating `4.5`/`4.6` thinking config to `5.5` | **5.x = `effort`, never `budget_tokens`** |

---

## 9. Active Recall, Flashcards & Teach-Back Prompts

### Knowledge Check Questions
1. **Q1:** Your `claude-haiku-5-5` pipeline caches a `96,000`-token knowledge base and appends `5,000` user tokens (`101,000` total). Do you pay the `<=100K` rate or the `>100K` rate?
2. **Q2:** A `1,500`-token static system prompt caches fine on `claude-sonnet-5-5`. Why does `cache_read_input_tokens` drop to `0` when you route it to `claude-opus-4-7`?
3. **Q3:** Your chat app has `TTFT = 300 ms` with `messages.stream()`, yet `p95` total latency is `9.5 seconds` because the agent runs 4 sequential read-only database lookups. What is the single highest-impact fix?
4. **Q4:** What is the effective input cache-read multiplier when you run `claude-sonnet-5-5` inside the Message Batches API with prompt caching?

### Flashcards
- **Card 1:** *Front:* What are the four exact minimum cacheable token floors across Claude models? *Back:* `512` (`5.2`/`5.5`), `1,024` (`sonnet-4-6`/`4.8`/`sonnet-5`), `2,048` (`opus-4-7`), `4,096` (`opus-4-5`/`opus-4-6`/`haiku-4-5`).
- **Card 2:** *Front:* What is the required prefix order for Anthropic prompt caching? *Back:* `Tools -> System -> Messages`.
- **Card 3:** *Front:* How do you tune thinking latency on Claude `4.7+` and `5.x`? *Back:* Use `output_config={"effort": "low" | "medium" | "high" | "max"}` (never `budget_tokens`).

### Teach-Back Prompt
Explain to a product manager why enabling `stream=True` will make a slow multi-tool agent *feel* faster initially without fixing its `9-second` `p95` completion SLO.

---

### Active Recall Answer Key
1. **A1:** You pay the **`>100K` (`5x`) rate** across the request, because `input_tokens + cache_creation_input_tokens + cache_read_input_tokens = 101,000 > 100,000`.
2. **A2:** `claude-opus-4-7` has a **`2,048`-token** minimum cache floor (versus `512` on `claude-sonnet-5-5`), so a `1,500`-token prefix is below the floor and is not cached.
3. **A3:** Execute the 4 independent read-only tool calls **in parallel** within a single turn (`asyncio.gather`), reducing tool wait from $\sum t_i$ to $\max(t_i)$.
4. **A4:** **`0.025x`** (`0.05x` Sonnet 5.5 cache read $\times$ `0.5x` Batch API discount = `$0.05 / MTok`).

---

## 10. Mastery Checklist & Remediation

- [ ] Can compute Haiku 5.5 `<=100K` vs `>100K` (`5x` cliff) costs including cached tokens -> *Review [§4.1](#41-cost-architecture-at-scale-d61) & [§5.1](#51-minimal-haiku-55-100k-cliff--batchcache-cost-calculator-python-312)*.
- [ ] Know all 4 cache floors (`512`, `1,024`, `2,048`, `4,096`), `Tools -> System -> Messages` ordering, and Batch `0.5x` stacking -> *Review [§4.1](#41-cost-architecture-at-scale-d61) & [§5.3](#53-production-batch-api-05x--prompt-cache-stacking-payload-builder)*.
- [ ] Can isolate `TTFT` bottlenecks from total-latency bottlenecks and apply streaming, parallel tools, cache checkpoints, and `output_config.effort` -> *Review [§4.2](#42-latency-engineering-d62) & [§5.2](#52-production-prompt-caching-effort-tuning--parallel-tool-execution)*.
- [ ] Can enforce per-tenant budgets without triggering org-wide `enforced_spend_limit_reached` outages -> *Review [§4.1](#41-cost-architecture-at-scale-d61) & [§6](#6-decision-frameworks--constraint-flip-scenarios)*.

---

## 11. Sources & Version Notes

*Verified against official sources on `2026-12-01`.*

| Claim / API / Policy | Evidence Label | Source |
|---|---|---|
| `CCDV-P` Domain 6 weight (`8%`) and strictly 2 named skills (`v1.0`) | **Official requirement** | [CCDV-P Exam Guide PDF](../../official-guides/Claude_Certified_Developer-Professional_Exam_Guide.pdf) (`SRC-024`) |
| Claude 5.x pricing & Haiku 5.5 `<=100K` vs `>100K` tier cliff | **Officially documented behavior** | [Claude Pricing](https://platform.claude.com/docs/en/models-and-pricing/pricing) (`SRC-003`) |
| Prompt caching (`Tools -> System -> Messages`, `1.25x`/`2x`/`0.1x`/`0.05x`, `512`/`1,024`/`2,048`/`4,096` floors) | **Officially documented behavior** | [Prompt Caching Docs](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) (`SRC-009`) |
| Adaptive thinking & `output_config.effort` (`4.7+`/`5.x` reject `budget_tokens` with `400`) | **Officially documented behavior** | [Thinking & Effort Docs](https://platform.claude.com/docs/en/build-with-claude/thinking) (`SRC-004`) |
| Message Batches API (`50%` discount, `24h` window, `29d` retention, cache stacking) | **Officially documented behavior** | [Batch Processing Docs](https://platform.claude.com/docs/en/build-with-claude/batch-processing) (`SRC-021`) |
