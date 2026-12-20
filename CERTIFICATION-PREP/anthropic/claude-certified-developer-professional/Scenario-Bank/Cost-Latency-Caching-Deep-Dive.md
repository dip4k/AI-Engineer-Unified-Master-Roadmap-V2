# Cost Architecture, Prompt Caching & Latency Engineering at Scale

> **Cross-Domain Deep-Dive Learning Guide** · **`CCDV-P` Exam Focus:** `D6.1` (`Cost Architecture at Scale`), `D6.2` (`Latency Engineering`), cross-linked to `D1.4` (`Context Engineering & Cache Safety`) and `D2.2` (`Throughput Limits & Batch Trade-Offs`).
>
> **Companion Guides:** [D6 Cost & Latency Optimization](../Domain-Study-Guides/D6-Cost-Latency-Optimization.md) · [D1 Advanced Agent Architecture](../Domain-Study-Guides/D1-Advanced-Agent-Architecture.md) · [CCDV-P Scenario Bank](./Scenarios.md)

---

## 1. Why This Matters (Plain-English Analogies)

An artificial intelligence (AI) agent that costs `$0.05` during a quiet developer test can easily burn tens of thousands of dollars per month once thousands of customers use it every day. At the same time, a prompt that feels fast on one developer's laptop can feel painfully sluggish in production when five tool calls run one after another instead of side by side.

Three everyday analogies make cost, caching, and latency click immediately:

1. **The Restaurant Kitchen Prep Station (Prompt Caching):** Imagine a busy restaurant that makes the exact same salad base for every table. Instead of washing and chopping lettuce from scratch for each order, the chef preps a large tray once and keeps it chilled on the counter. As long as the base recipe does not change, every new order reuses that prepped tray for a tiny fraction of the effort. Changing one ingredient at the very start of the recipe—such as swapping the dressing in the shared base—forces the kitchen to throw away the tray and start over.
2. **Highway Toll Tiers (Model Routing & Price Cliffs):** Driving a delivery van on a local road costs far less than chartering a cargo jet. You only pay for the jet when the package genuinely demands it. On top of that, some highways impose a sudden weight-class surcharge: carrying `100` kilograms costs the standard rate, while carrying `101` kilograms bumps the **entire** shipment into a much more expensive toll bracket.
3. **Express Courier vs. Freight Shipping (Realtime vs. Batch Processing):** If a customer is staring at a loading spinner waiting for an answer, you pay for an express courier right now. If you are summarizing fifty thousand nightly support tickets while nobody is watching, you pack them onto an overnight freight truck and pay half the price.

---

## 2. Two Visual Mental Models

Before diving into pricing tables and Application Programming Interface (API) flags, lock in these two diagrams. The first shows the exact byte-for-byte order that prompt caching checks. The second helps you diagnose whether a slow application needs faster first-token delivery or faster end-to-end completion.

### 2.1 Prompt-Cache Prefix Order (`Tools -> System -> Messages`)

Prompt caching compares your incoming request from left to right against previously cached requests. A single changed character early in the sequence invalidates everything that comes after it.

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    Start["Incoming API Request"] --> Tools["1. Tools Array\n(Static Schemas)"]
    Tools --> Sys["2. System Prompt\n(Immutable Rules)"]
    Sys --> Msg["3. Messages History\n(Append-Only Turns)"]
    Msg --> Check{"Prefix Match &\nAbove Min Floor?"}
    Check -->|"Yes (Same Bytes)"| Hit["Cache Read Hit\n(0.05x or 0.1x Rate)"]
    Check -->|"No (Edited Early\nor Below Floor)"| Miss["Cache Miss / Rewrite\n(1.0x or 1.25x/2.0x)"]
```

### 2.2 Cost & Latency Optimization Decision Tree (`TTFT` vs. Total Latency)

Latency is not one single number. Separating **Time-to-First-Token (`TTFT`)** from **Total Latency** prevents you from applying the wrong fix.

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    Req["Slow or Expensive\nProduction Workload"] --> Live{"User Waiting\nLive?"}
    Live -->|"No (Async, 24h OK,\nNo ZDR Needed)"| Batch["Use Message Batches\n(50% Off + Cache Stack)"]
    Live -->|"Yes (Interactive\nSLO Required)"| Split{"Which Metric\nIs Too High?"}
    Split -->|"High TTFT\n(Slow First Word)"| FixTTFT["Add Prompt Caching,\nStream SSE, Lower Effort"]
    Split -->|"Fast TTFT, High\nTotal Latency"| FixTotal["Parallelize Safe Tools\n& Trim Output Length"]
    Split -->|"High Monthly Bill"| FixCost["Route Haiku <= 100K &\nEnforce Tenant Budgets"]
```

---

## 3. Core Concepts: From Simple to Production

### 3.1 Cost Modeling, Model Cascades, and Per-Tenant Budgets

A common beginner mistake is sending every user request to the smartest, most expensive model. Senior engineers build a **model cascade**, which acts like a hospital triage desk:

1. **Deterministic Layer (Free):** Regular expressions, schema validators, and exact database lookups answer predictable requests without calling a language model at all.
2. **Fast Tier (`claude-haiku-5-5`):** High-volume classification, extraction, routing, and simple summaries run here—as long as the total prompt stays at or below `100,000` tokens.
3. **Balanced and Frontier Tiers (`claude-sonnet-5-5` and `claude-opus-5-5`):** Only ambiguous questions, multi-step synthesis, or high-stakes reasoning escalate up to these models.

When forecasting monthly spend, always measure **per-request token breakdowns** separately: uncached input tokens, cache creation input tokens, cache read input tokens, and output tokens. Because output tokens usually cost five times more than base input tokens, a chatty model can blow past a budget even when input tokens look cheap.

In multi-tenant Software-as-a-Service (SaaS) applications, never rely solely on an organization-wide spending cap. When one noisy customer triggers the global ceiling, Anthropic returns Hypertext Transfer Protocol (`HTTP`) `429 enforced_spend_limit_reached`, which blocks **every** customer at once. Isolate tenants at your own API gateway with **per-tenant token-bucket budgets**, soft alerts at `80%` utilization, and graceful per-tenant model downgrades or rate limits. Remember that `429 enforced_spend_limit_reached` is a hard billing stop, not a transient blip—your retry wrapper must trip a circuit breaker immediately instead of retrying with backoff.

---

### 3.2 Prompt Caching in Plain English

Behind the scenes, a Transformer model performs heavy math to build **Key-Value (`KV`)** memory states for every token in your prompt before it writes the first word of its answer. Prompt caching saves those precomputed `KV` states so future requests that begin with the **exact same prefix** skip the expensive recalculation.

Think of the prefix as a locked stack of building blocks arranged strictly as **`Tools` → `System` → `Messages`**. If you attach a `cache_control` breakpoint at the end of a static block, Claude stores the prefix from the start of the request up to that marker.

#### The 4 Exact Minimum Cacheable Token Floors

Caching does not activate for tiny prompts. Each model family requires a strict minimum prefix size before a `cache_control` breakpoint takes effect. If your static prefix falls even one token short, caching silently does nothing and `cache_creation_input_tokens` stays at `0`.

| Minimum Token Floor | Model Families | Practical Takeaway |
|---|---|---|
| **`512` tokens** | `5.2` and `5.5` (`claude-haiku-5-5`, `claude-sonnet-5-5`, `claude-opus-5-5`, `claude-fable-5-2`) | Even short tool definitions and rulebooks qualify for caching on current models. |
| **`1,024` tokens** | `claude-sonnet-4-6`, `4.8`, and `sonnet-5` | Verify prefixes below `1,024` tokens before migrating down from a `5.5` model. |
| **`2,048` tokens** | `claude-opus-4-7` | A `1,500`-token prefix that caches on `sonnet-5-5` silently stops caching here. |
| **`4,096` tokens** | `claude-opus-4-5`, `claude-opus-4-6`, and `claude-haiku-4-5` | Older frontier and Haiku models require large shared prefixes before caching kicks in. |

#### Read Multipliers and Write Time-to-Live (`TTL`) Rules

Writing a new cache entry costs slightly more up front than a normal uncached read, while every subsequent hit costs a tiny fraction of the normal price:

- **Cache Read Multiplier:**
  - **`0.05x` (95% discount)** on `claude-sonnet-5-5` and `claude-opus-5-5`.
  - **`0.10x` (90% discount)** on `claude-haiku-5-5` and `4.x` models.
- **Cache Write Time-to-Live (`TTL`):**
  - **5-minute ephemeral (`1.25x` write multiplier):** The default option (`{"type": "ephemeral"}`). It pays for itself after just one or two cache hits within a five-minute window, and each hit refreshes the timer.
  - **1-hour extended (`2.0x` write multiplier):** Use this option (`{"type": "ephemeral", "ttl": "1h"}`) only when traffic is sparse and the same static prefix will be reused roughly every `10` to `50` minutes without hitting the `5`-minute refresh window.

#### Why Hidden Edits Silently Bust Your Cache

Engineers often wonder why their cache hit rate collapses overnight even though they never touched the `system` string. Three subtle changes silently invalidate the prefix:

1. **Mutating the `system` prompt or tool schemas:** Injecting a live timestamp, a user ID, or updated repository lint rules inside `system` changes the prefix bytes on every request. Instead, keep `Tools` and `System` frozen and append dynamic rule deltas as new `user` or `tool` messages.
2. **Toggling `output_config.effort` between turns:** Changing reasoning effort mid-conversation invalidates cached message blocks. Keep `effort` constant within a cached session.
3. **Reordering JSON keys or tool arrays:** Prompt caching matches raw serialized bytes, so shuffling the order of tools inside the `tools` list causes an immediate cache miss. Sort tool definitions deterministically before sending them.

---

### 3.3 Worked Numerical Token and Cost Traces

Numbers make trade-offs obvious. Below are two concrete traces you can verify with a pocket calculator.

#### Trace A: Crossing the Haiku 5.5 `100K` Token `5x` Price Cliff

On `claude-haiku-5-5`, once total prompt tokens exceed `100,000`, every rate on the **entire request** jumps by `5x` (from `$0.10` to `$0.50` per Million Tokens (`MTok`) input, `$0.01` to `$0.05` per `MTok` cache read, and `$0.50` to `$2.50` per `MTok` output). Crucially, **total prompt tokens include cached tokens** (`input_tokens + cache_creation_input_tokens + cache_read_input_tokens`).

Assume each request generates `1,000` output tokens (`0.001 MTok`).

| Request Scenario | Total Prompt Tokens | Cliff Active? | Cache Read Cost | Uncached Input Cost | Output Cost | Total / Request | Cost per `10,000` Requests |
|---|---|---|---|---|---|---|---|
| `90K` read + `5K` uncached | `95,000` | No (`<= 100K`) | `$0.00090` | `$0.00050` | `$0.00050` | **`$0.00190`** | **`$19.00`** |
| `95K` read + `5K` uncached | `100,000` | No (exact cap) | `$0.00095` | `$0.00050` | `$0.00050` | **`$0.00195`** | **`$19.50`** |
| `90K` read + `8K` uncached (trimmed) | `98,000` | No (`<= 100K`) | `$0.00090` | `$0.00080` | `$0.00050` | **`$0.00220`** | **`$22.00`** |
| `110K` read + `10K` uncached | **`120,000`** | **Yes (`5x`!)** | `$0.00550` | `$0.00500` | `$0.00250` | **`$0.01300`** | **`$130.00`** |
| `0K` read + `120K` uncached | **`120,000`** | **Yes (`5x`!)** | `$0.00000` | `$0.06000` | `$0.00250` | **`$0.06250`** | **`$625.00`** |

Notice the trap: adding `20,000` tokens to go from `100K` to `120K` (even while heavily cached) does not increase the bill by `20%`—it multiplies the bill by **`6.67x`**, jumping from `$19.50` to `$130.00` per `10,000` requests. Trimming or retrieving context so the request stays at `98K` saves `$108.00` per `10,000` requests immediately.

#### Trace B: Broken vs. Fixed Prefix Caching Across 10 Turns (`claude-sonnet-5-5`)

Imagine a multi-turn coding assistant on `claude-sonnet-5-5` (`$2.00/MTok` base input, `$2.50/MTok` for a `5`-minute cache write, and `$0.10/MTok` for a cache read). The session has a **`40,000`-token** static `Tools + System` prefix, and each turn appends **`2,000` new conversation tokens**. (Output tokens are identical in both setups and omitted here so you can isolate input savings.)

- **Broken Setup:** A live timestamp is injected into the `system` prompt on every turn, busting the prefix cache every time so the entire prompt is billed as uncached input (`$2.00/MTok`).
- **Fixed Setup:** The `Tools + System` prefix is frozen with a `5`-minute `cache_control` breakpoint at token `40,000`, and dynamic updates are appended inside `messages`.

| Turn | Total Input Tokens | Broken Input Cost (Uncached) | Fixed Cache Write (`40K` @ `1.25x`) | Fixed Cache Read (`40K` @ `0.05x`) | Fixed Uncached Tail | Fixed Total Input Cost | Savings This Turn |
|---|---|---|---|---|---|---|---|
| Turn 1 | `42,000` | `$0.084` | `$0.100` | `$0.000` | `$0.004` (`2K`) | **`$0.104`** | `-$0.020` (write upfront) |
| Turn 2 | `44,000` | `$0.088` | `$0.000` | `$0.004` | `$0.008` (`4K`) | **`$0.012`** | `$0.076` |
| Turn 3 | `46,000` | `$0.092` | `$0.000` | `$0.004` | `$0.012` (`6K`) | **`$0.016`** | `$0.076` |
| Turn 4 | `48,000` | `$0.096` | `$0.000` | `$0.004` | `$0.016` (`8K`) | **`$0.020`** | `$0.076` |
| Turn 5 | `50,000` | `$0.100` | `$0.000` | `$0.004` | `$0.020` (`10K`) | **`$0.024`** | `$0.076` |
| Turn 6 | `52,000` | `$0.104` | `$0.000` | `$0.004` | `$0.024` (`12K`) | **`$0.028`** | `$0.076` |
| Turn 7 | `54,000` | `$0.108` | `$0.000` | `$0.004` | `$0.028` (`14K`) | **`$0.032`** | `$0.076` |
| Turn 8 | `56,000` | `$0.112` | `$0.000` | `$0.004` | `$0.032` (`16K`) | **`$0.036`** | `$0.076` |
| Turn 9 | `58,000` | `$0.116` | `$0.000` | `$0.004` | `$0.036` (`18K`) | **`$0.040`** | `$0.076` |
| Turn 10 | `60,000` | `$0.120` | `$0.000` | `$0.004` | `$0.040` (`20K`) | **`$0.044`** | `$0.076` |
| **Total** | **`510,000`** | **`$1.020`** | **`$0.100`** | **`$0.036`** | **`$0.220`** | **`$0.356`** | **`$0.664` (`65.1%` saved)** |

Turn 1 costs `$0.020` more because it writes the cache once. By Turn 2, the investment pays for itself almost four times over. Across 10 turns, keeping the prefix intact cuts input cost by **`65.1%`**—and adding a second rolling breakpoint on the conversation tail trims the growing uncached tail even further.

---

### 3.4 Batch vs. Realtime Economics

When a workload does not have a human waiting on the line, the **Message Batches API** is one of your strongest cost levers.

| Dimension | Realtime `POST /v1/messages` | Message Batches API |
|---|---|---|
| **Pricing** | `1.0x` standard token rates | **`0.5x` (`50%` discount)**, and stacks multiplicatively with prompt caching (for example, `0.05x * 0.5x = 0.025x` on Sonnet 5.5 cache reads) |
| **Completion Window** | Immediate synchronous or streaming response | Asynchronous with a **`24`-hour** completion window |
| **Batch Limits** | Governed by live `RPM` and cache-aware Input Tokens Per Minute (`ITPM`) | Up to **`100,000` requests** or **`256 MB`** per batch |
| **Data Retention & `ZDR`** | Eligible for Zero Data Retention (`ZDR`) agreements | **`29`-day** retention window; **excluded from `ZDR`** |
| **Partial Failures** | Retry individual failed requests | Inspect batch results and **resubmit only failed `custom_id` items**—never rerun the whole batch |

Also watch out for the classic `ITPM` trap: if a nightly realtime job hits `429 rate_limit_error` while Requests Per Minute (`RPM`) is only at `15%`, your **binding constraint is `ITPM`**, not `RPM`. Moving that workload to the Message Batches API (when `ZDR` allows it) removes live rate-limit pressure and slashes the bill in half.

---

### 3.5 Latency Engineering: `TTFT` vs. Total Latency

Every interactive Claude response has two separate speed metrics:

1. **Time-to-First-Token (`TTFT`):** How long the user waits before the very first visible token appears. It is driven by network round-trip time, **uncached prompt prefill computation**, and any adaptive thinking tokens generated before visible text starts.
2. **Total Latency (End-to-End):** The sum of `TTFT`, total output generation time (`output_tokens × time_per_output_token`), and every sequential tool round-trip.

If your ninety-fifth percentile (`p95`) `TTFT` is a snappy `400 ms` but `p95` total latency is `11.5 seconds`, streaming is already doing its job—your bottleneck is either **too many output tokens** or **sequential tool calls waiting in line**.

Four practical levers target the right metric:

- **Streaming with Server-Sent Events (`SSE`):** Use `client.messages.stream()` to improve *perceived* responsiveness (`TTFT`). Remember that streaming never reduces total generation time or sequential tool round-trips.
- **Parallel Tool Execution:** When Claude emits multiple independent `tool_use` blocks in a single turn, execute them concurrently using `asyncio.gather()`. That shrinks turn wait time from the sum of all tool latencies to the single slowest tool call. Only parallelize read-safe or conflict-free tools—never run overlapping database writes in parallel.
- **Cache Checkpointing:** Reusing precomputed `KV` states on static `Tools -> System -> Messages` blocks sharply reduces prefill compute and directly improves both `TTFT` and cost.
- **`output_config.effort` Tuning (Adaptive Thinking):** On Claude `4.7+` and `5.x` models, **never** pass deprecated `budget_tokens` (it triggers an `HTTP 400` error). Instead, pair `thinking={"type": "adaptive"}` with `output_config={"effort": "low" | "medium" | "high" | "max"}` so routine routing or extraction calls do not burn unnecessary thinking tokens. Remember to keep `effort` consistent within a single cached session to avoid busting message caches.

---

## 4. Python 3.12+ Layered Cache-Breakpoint Ordering

This concise snippet demonstrates the exact **`Tools -> System -> Messages`** ordering using deterministic tool sorting, a static breakpoint on `system`, and a rolling breakpoint on the latest stable message turn—plus adaptive thinking configured properly for `5.x` models.

```python
from typing import Any
from anthropic import Anthropic


def build_cached_request(
    *,
    tools: list[dict[str, Any]],
    static_system_text: str,
    stable_history: list[dict[str, Any]],
    new_user_turn: str,
    effort: str = "medium",
) -> dict[str, Any]:
    """Assemble a Messages API payload ordered Tools -> System -> Messages."""
    # Sort tool definitions deterministically so key/order drift never busts the prefix.
    ordered_tools = sorted(tools, key=lambda tool: tool["name"])
    if ordered_tools:
        # Breakpoint 1: cache static tool schemas (requires >= 512 tokens on 5.x models).
        ordered_tools[-1] = {
            **ordered_tools[-1],
            "cache_control": {"type": "ephemeral"},
        }

    # Breakpoint 2: cache immutable system instructions (never inject live timestamps here).
    system_blocks = [
        {
            "type": "text",
            "text": static_system_text,
            "cache_control": {"type": "ephemeral"},
        }
    ]

    # Breakpoint 3: optional rolling checkpoint on the prior conversation turn.
    messages = list(stable_history)
    if messages:
        last = dict(messages[-1])
        content = last["content"]
        if isinstance(content, str):
            last["content"] = [
                {"type": "text", "text": content, "cache_control": {"type": "ephemeral"}}
            ]
        messages[-1] = last

    # Append dynamic user deltas at the very end so earlier prefixes stay intact.
    messages.append({"role": "user", "content": new_user_turn})

    return {
        "model": "claude-sonnet-5-5",
        "max_tokens": 1024,
        "thinking": {"type": "adaptive"},
        "output_config": {"effort": effort},  # Keep constant across turns in one session.
        "tools": ordered_tools,
        "system": system_blocks,
        "messages": messages,
    }


client = Anthropic()
# payload = build_cached_request(...)
# response = client.messages.create(**payload)
```

---

## 5. Common Exam Traps Table

| Tempting Mistake | Why It Fails in Production & on the Exam | Correct Design Choice |
|---|---|---|
| Putting `95K` tokens in cache and `6K` uncached user tokens on `claude-haiku-5-5` | Cached tokens **count toward** the `100,000`-token cliff (`101K` triggers `5x` pricing on the whole request). | Enforce a hard pre-flight prompt budget at or below `100K` total tokens, or trim/route above `100K`. |
| Switching a `1,500`-token cached prefix from `sonnet-5-5` to `opus-4-7` | `sonnet-5-5` caches at `512` tokens, whereas `opus-4-7` requires **`2,048` tokens**, so caching silently turns off. | Measure prefix size against the exact target model floor (`512` / `1,024` / `2,048` / `4,096`). |
| Injecting dynamic rule updates or timestamps into `system` mid-session | Any edit in `system` invalidates both `system` and `messages` caches downstream. | Freeze `Tools` and `System` at turn `0`, and append deltas as new `user` or `tool` messages. |
| Toggling `output_config.effort` from `"low"` to `"high"` between turns | Switching `effort` invalidates cached message blocks and spikes cache rewrites. | Pick a stable `effort` level per cached session, or route distinct workloads to separate sessions. |
| Sending regulated **`ZDR`** workloads to the Message Batches API | Message Batches retain data for **`29` days** and are excluded from `ZDR`. | Use rate-paced Realtime API with prompt caching when strict `ZDR` compliance is required. |
| Passing `budget_tokens` on Claude `4.7+` or `5.x` to cap thinking latency | `budget_tokens` is rejected with `HTTP 400` on `4.7+` and `5.x` models. | Use `thinking={"type": "adaptive"}` paired with `output_config={"effort": ...}`. |
| Retrying `429 enforced_spend_limit_reached` with exponential backoff | That error indicates a hard billing ceiling, not a temporary rate limit, so retries never recover. | Fail fast, trip a circuit breaker, and enforce per-tenant budgets at the gateway. |
| Enabling streaming to fix high `p95` total latency when `TTFT` is already `400 ms` | Streaming only improves perceived `TTFT`; it does not speed up tool round-trips or output length. | Parallelize independent read-only tool calls and tighten output token budgets. |

---

## 6. Self-Test Checkpoints (`CCDV-P` Style)

Test your judgment before checking the hidden answer blocks. Each item mirrors the exam's multi-constraint style.

<details>
<summary><strong>Q1 (D6.1 — Cost Architecture at Scale): Haiku 5.5 Cliff & Quiet Cache Drop</strong></summary>

**Scenario:** A support-triage service routes `50,000` requests per day to `claude-haiku-5-5`. Each request sends a `96,000`-token cached knowledge base plus `6,000` uncached user tokens. Daily spend suddenly jumps by more than `5x`, even though `cache_read_input_tokens` still reports `96,000` hits. What is the **best** root-cause diagnosis and fix?

- **A.** Increase the cache Time-to-Live (`TTL`) from `5` minutes to `1` hour (`2.0x` write) so fewer cache misses occur.
- **B.** Total prompt tokens (`96,000 + 6,000 = 102,000`) crossed Haiku 5.5's `100,000`-token cliff, triggering `5x` pricing on the entire request; trim or retrieve context to keep total prompt size `<= 100,000` tokens.
- **C.** Replace `claude-haiku-5-5` with `claude-haiku-4-5` because it does not have a `512`-token minimum cache floor.
- **D.** Add `max_retries=5` and split each request into two sequential `51,000`-token Haiku calls.

> **Answer:** **B**
> - **Domain & Main Topic:** `D6.1` (`Cost Architecture at Scale`) — Haiku 5.5 `100K` prompt-length pricing cliff.
> - **Why Correct (`B`):** Anthropic counts `input_tokens + cache_creation_input_tokens + cache_read_input_tokens` against Haiku 5.5's `100,000`-token tier boundary. At `102,000` total tokens, the entire request—including cached reads and output tokens—jumps `5x` in price. Trimming or retrieving only relevant chunks keeps total prompt size at or below `100K` and immediately eliminates the surcharge.
> - **Why Other Options Are Incorrect:**
>   - **`A`:** Cache reads are already hitting (`96,000`), so extending `TTL` only increases write cost (`2.0x`) without lowering total prompt tokens below `100K`.
>   - **`C`:** `claude-haiku-4-5` actually has a *higher* minimum cache floor (`4,096` tokens vs. `512` tokens), and switching away from `5.5` does not solve unbounded context growth.
>   - **`D`:** Retrying has zero effect on pricing tiers, and splitting every request into two sequential calls doubles round-trip latency and complicates state management unnecessarily.
> - **When to Pick Which (Exam Hint):** Whenever a `claude-haiku-5-5` workload shows a sudden `~5x` cost jump with high cache hits intact, sum cached and uncached input tokens immediately to check whether the request crossed `100,000`.

</details>

<details>
<summary><strong>Q2 (D6.1 / D2.2 — Batch Economics & ZDR Constraint): Nightly Compliance Job</strong></summary>

**Scenario:** A regulated healthcare firm processes `40,000` patient-note summaries nightly (`20,000` tokens each, sharing a `4,000`-token rubric). The firm has a strict **Zero Data Retention (`ZDR`)** requirement. During last night's Realtime run, the job hit `429 rate_limit_error` while `RPM` was at `18%` of quota. What should the team do?

- **A.** Move the nightly job to the Message Batches API for `50%` off and add a `cache_control` breakpoint after the shared `4,000`-token rubric.
- **B.** Keep the job on the Realtime API, add a `cache_control` breakpoint after the shared `4,000`-token rubric, and pace submissions to stay under the cache-aware `ITPM` limit.
- **C.** Increase `max_retries` on `429` errors to `10` with fixed `1`-second sleeps so requests push through faster.
- **D.** Switch the model from `claude-sonnet-5-5` to `claude-opus-5-5` to take advantage of lower `RPM` consumption.

> **Answer:** **B**
> - **Domain & Main Topic:** `D6.1` (`Cost Architecture at Scale`) & `D2.2` (`Throughput Limits & Batch Trade-Offs`) — Binding `ITPM` constraint and `ZDR` disqualification of Batch API.
> - **Why Correct (`B`):** The Message Batches API retains data for `29` days and is **excluded from `ZDR`**, so the healthcare firm must stay on the Realtime API. Because `RPM` is only at `18%`, Input Tokens Per Minute (`ITPM`) is the binding limit. Caching the shared `4,000`-token rubric lowers cache-aware `ITPM` pressure and cost while rate pacing avoids `429` storms.
> - **Why Other Options Are Incorrect:**
>   - **`A`:** Using the Message Batches API violates the firm's strict `ZDR` compliance requirement because batches have a `29`-day retention window.
>   - **`C`:** Fixed `1`-second sleeps ignore `Retry-After` headers and worsen `429` rate-limit storms across concurrent workers.
>   - **`D`:** Moving to a more expensive frontier model does not solve the `ITPM` bottleneck and dramatically raises nightly processing costs.
> - **When to Pick Which (Exam Hint):** Always scan async batch questions for the words **`ZDR`** or **Zero Data Retention**—that single constraint instantly eliminates the Message Batches API.

</details>

<details>
<summary><strong>Q3 (D6.2 — Latency Engineering): Fast TTFT, Slow Total Latency</strong></summary>

**Scenario:** An internal analytics copilot running on `claude-sonnet-5-5` reports `p95` `TTFT` of `380 ms`, yet `p95` total latency is `12.4 seconds`. OpenTelemetry traces show that the model emits `4` independent read-only SQL/metric `tool_use` blocks in one turn, and the application loop executes them one after another (`2.5 s` each). What is the **highest-impact** fix?

- **A.** Enable `client.messages.stream()` Server-Sent Events (`SSE`) so the user sees tokens sooner.
- **B.** Replace `thinking={"type": "adaptive"}` with `thinking={"type": "enabled", "budget_tokens": 512}` to cut thinking overhead.
- **C.** Execute the `4` independent read-only tool calls concurrently with `asyncio.gather()` and keep output formatting concise.
- **D.** Upgrade the cache breakpoint TTL from `5` minutes to `1` hour to eliminate prefill delay.

> **Answer:** **C**
> - **Domain & Main Topic:** `D6.2` (`Latency Engineering`) — Separating `TTFT` from total latency and parallelizing independent tools.
> - **Why Correct (`C`):** Running `4` independent `2.5`-second read-only tool calls sequentially adds `10.0 seconds` (`4 × 2.5 s`) directly onto total latency. Running them concurrently with `asyncio.gather()` shrinks that tool phase from `10.0 seconds` down to roughly `2.5 seconds`, saving `7.5 seconds` on `p95` total latency.
> - **Why Other Options Are Incorrect:**
>   - **`A`:** `TTFT` is already fast (`380 ms`), and streaming never shortens sequential tool execution time.
>   - **`B`:** Passing `budget_tokens` on `claude-sonnet-5-5` fails immediately with `HTTP 400`; `4.7+` and `5.x` require adaptive thinking with `output_config.effort`.
>   - **`D`:** Extending cache `TTL` improves hit rate over long idle gaps, not the `10`-second sequential tool bottleneck.
> - **When to Pick Which (Exam Hint):** Fast `TTFT` paired with slow total latency always points to either **sequential tool round-trips** or **excessive output decode length**—never reach for streaming first.

</details>

<details>
<summary><strong>Q4 (D1.4 / D6.1 — Prompt-Cache Prefix Debugging): Silent Cache Miss After Migration</strong></summary>

**Scenario:** After migrating an agent's `1,600`-token static `system` prompt from `claude-sonnet-5-5` to `claude-opus-4-7`, telemetry shows `cache_creation_input_tokens` and `cache_read_input_tokens` both dropped to `0`—even though the request still passes `cache_control={"type": "ephemeral"}` and never edits `system`. What caused this?

- **A.** `claude-opus-4-7` requires a minimum cacheable prefix of `2,048` tokens, so a `1,600`-token prefix silently skips caching.
- **B.** `claude-opus-4-7` does not support the `5`-minute ephemeral `TTL`; it only accepts `1h`.
- **C.** Prompt caching is disabled whenever `output_config.effort` is set on `4.7` models.
- **D.** The `cache_control` marker must be placed on `messages[0]` rather than on `system`.

> **Answer:** **A**
> - **Domain & Main Topic:** `D1.4` (`Context Engineering & Cache Safety`) & `D6.1` (`Cost Architecture at Scale`) — Exact minimum cacheable token floors.
> - **Why Correct (`A`):** `claude-sonnet-5-5` has a minimum cache floor of `512` tokens, whereas `claude-opus-4-7` requires **`2,048` tokens**. Because `1,600` is below `2,048`, the API silently ignores the `cache_control` breakpoint and bills full uncached input without raising an error.
> - **Why Other Options Are Incorrect:**
>   - **`B`:** Both `5m` (`1.25x`) and `1h` (`2.0x`) ephemeral `TTL` options are supported on `opus-4-7` once the prefix meets the minimum floor.
>   - **`C`:** Setting a constant `output_config.effort` works with prompt caching; only *changing* `effort` between turns invalidates cached message blocks.
>   - **`D`:** Placing `cache_control` on static `tools` and `system` blocks is the standard prefix order (`Tools -> System -> Messages`).
> - **When to Pick Which (Exam Hint):** Memorize the 4 exact cache floors (**`512`** / **`1,024`** / **`2,048`** / **`4,096`**). If `cache_creation_input_tokens` drops to `0` with no `HTTP` error after a model swap, check the prefix size against the new model's floor first.

</details>

---

## 7. Quick Links for Continued Study

- [D6 — Cost and Latency Optimization at Scale (`8%`)](../Domain-Study-Guides/D6-Cost-Latency-Optimization.md) — Full objective coverage map, Python 3.12+ cost calculator, and `S15`/`S16` anchors.
- [D1 — Advanced Agent Architecture and Orchestration (`17%`)](../Domain-Study-Guides/D1-Advanced-Agent-Architecture.md) — Context isolation, compaction rules, and cache-safe instruction updates (`D1.4`).
- [CCDV-P Production Scenario Bank (`S01`–`S20`)](./Scenarios.md) — Full multi-constraint case studies including `S04`, `S06`, `S15`, and `S16`.
