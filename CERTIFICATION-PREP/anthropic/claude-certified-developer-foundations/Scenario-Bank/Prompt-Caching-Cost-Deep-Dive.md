# 💰 Deep-Dive Scenario: Prompt Caching, Model Tiers & Cost Cliffs (`CCDV-F v1.1`)

> 🔗 **Cross-Domain Synthesis:** Unifies `S15` (`D5.2`) and `S16` (`D5.3`) in [`Scenarios.md`](./Scenarios.md) with `D2.1` (Message Batches stacking) into a visual cost-optimization playbook with Python 3.12+ examples and worked token math.

---

## 1. The Big Picture (In Plain English)

Teams often add `cache_control` breakpoints and still see `0%` cache hits—or switch long prompts to `claude-haiku-5-5` expecting lower bills only to watch costs surge. On `CCDV-F v1.1`, cost optimization requires checking **exact prefix order**, **model-specific minimum token floors**, **cache-busting parameters**, and **prompt-length price cliffs**.

**Everyday Analogy — A Reusable Rubber Stamp vs. Re-Typing Every Form:**
Prompt caching is like pre-inking a shared rubber stamp for the top of 1,000 forms. If you put today's date *above* the shared paragraph, or change the ink color (`output_config.effort`) on every form, the stamp never matches—so you pay a `1.25x`–`2.0x` setup fee for zero reuse.

- **Domains Tested (`CCDV-F v1.1`):**
  - **Domain 5 (`12%`):** `D5.2` (Model tier selection & Haiku `>100K` `5x` price cliff), `D5.3` (Single, layered, and rolling breakpoints; exact floors; invalidation rules)
  - **Domain 2 (`20%`):** `D2.1` (Stacking prompt caching with Message Batches `50%` discount)

### Top 3 `CCDV-F v1.1` Mistakes to Watch Out For
1. **Putting `cache_control` after per-request user text:** Any byte change before a breakpoint yields `0%` cache reads. Static prefixes must follow **`Tools -> System -> Messages`**.
2. **Ignoring the 4 exact token floors:** `1,500` tokens caches on `claude-sonnet-5-5` (`512` floor), but **never** activates on `claude-opus-4-7` (`2,048` floor) or `claude-opus-4-5` (`4,096` floor).
3. **Sending `>100K`-token prompts to `claude-haiku-5-5`:** Crossing `100K` tokens on `claude-haiku-5-5` triggers a **`5x` price cliff**—route `>100K`-token prompts to `claude-sonnet-5-5` instead.

---

## 2. Core Terminology & Study-Guide Anchor

- **Authoritative References:** See the [D5 Model Selection & Optimization Study Guide](../Domain-Study-Guides/D5-Model-Selection-and-Optimization.md) for the complete 4-tier cache token floor table (`512`, `1,024`, `2,048`, `4,096`), `5m` vs. `1h` Time-To-Live (`TTL`) multipliers, and invalidation rules; the [D2 Applications & Integration Guide](../Domain-Study-Guides/D2-Applications-and-Integration.md) for Message Batches (`D2.1`); and [Quick-Reference.md](../Cheat-Sheets/Quick-Reference.md) for exam-day token formulas.
- **Related Scenarios:** See `S15` and `S16` in [`Scenarios.md`](./Scenarios.md) for focused single-domain drills.

---

## 3. How the System Works (Cost & Cache Decision Flow)

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    Req["Incoming Request"] --> Tier{"Prompt > 100K\ntokens?"}
    Tier -->|"Yes"| Sonnet["Use claude-sonnet-5-5\n(Avoid Haiku 5x cliff)"]
    Tier -->|"No (<= 100K)"| Haiku["claude-haiku-5-5\nfor fast routing/QA"]
    Sonnet --> Order["Verify Prefix Order:\nTools -> System ->\nMessages"]
    Haiku --> Order
    Order --> Floor{"Static Prefix >=\nModel Token Floor?"}
    Floor -->|"No"| Expand["Pad Static Context\nor Move to 5.5 (512)"]
    Floor -->|"Yes"| Params{"Toggling effort\nor citations?"}
    Params -->|"Yes"| Pin["Keep effort & citations\nconstant across turns"]
    Params -->|"No"| Hit["Cache Hit (0.1x / 0.05x)\n+ Optional 50% Batch"]
```

---

## 4. Usage Flow 1: Layered Breakpoints & Usage Verification (`D5.3`)

**Scenario Delta:** An assistant sends `1,800` tokens of static tools and policy before a unique `200`-token user query. Place `cache_control` in `Tools -> System -> Messages` order, keep `output_config.effort` constant, and sum all three input counters (`input_tokens + cache_creation_input_tokens + cache_read_input_tokens`) to verify `cache_read_input_tokens > 0`.

```python
from typing import Any
from anthropic import Anthropic


def query_with_layered_cache(
    client: Anthropic, static_tools: list[dict[str, Any]], static_policy: str, user_question: str
) -> dict[str, Any]:
    """Place cache_control breakpoints in exact Tools -> System -> Messages order."""
    cached_tools = [*static_tools[:-1], {**static_tools[-1], "cache_control": {"type": "ephemeral"}}]
    response = client.messages.create(
        model="claude-sonnet-5-5",  # 512-token floor; avoids Haiku >100K 5x cliff
        max_tokens=1024,
        output_config={"effort": "low"},  # Keep constant across turns or cache busts
        tools=cached_tools,
        system=[{"type": "text", "text": static_policy, "cache_control": {"type": "ephemeral"}}],
        messages=[{"role": "user", "content": user_question}],
    )
    usage = response.usage
    cache_read = getattr(usage, "cache_read_input_tokens", 0)
    total_in = usage.input_tokens + getattr(usage, "cache_creation_input_tokens", 0) + cache_read
    return {"total_input_tokens": total_in, "cache_read_tokens": cache_read}
```

See the [D5 Study Guide](../Domain-Study-Guides/D5-Model-Selection-and-Optimization.md) for the full `usage` payload breakdown and all 4 model-specific token floors.

---

## 5. Usage Flow 2: Rolling Breakpoints & Batch Stacking (`D2.1`, `D5.3`)

- **25-Turn Agent (Rolling Breakpoint):** Move a single `cache_control` breakpoint onto the last content block of the latest stable turn in `messages` (up to Anthropic's 4-breakpoint limit) so turns `1–24` are read from cache on turn `25`.
- **Overnight Non-Zero-Data-Retention (`Non-ZDR`) Backlog:** Stack **Message Batches (`50%` discount)** with **5-minute prompt caching (`0.1x` read)** for `100` requests sharing a `1,800`-token rubric + `200` dynamic tokens:

| Configuration | Request 1 Cost Units | Requests 2–100 Cost Units | Total Cost Units |
|---|---|---|---|
| **Realtime, No Cache** | `2,000` | `99 × 2,000 = 198,000` | **`200,000`** |
| **Realtime + 5m Cache (`0.1x` read)** | `(1,800 × 1.25) + 200 = 2,450` | `99 × (180 + 200) = 37,620` | **`40,070`** (`80%` saved) |
| **Message Batches (`50%`) + 5m Cache** | `2,450 × 0.5 = 1,225` | `37,620 × 0.5 = 18,810` | **`20,035`** (`90%` saved) |

---

## 6. Practice Questions (Try Before Peeking!)

### Q1. Diagnosing `0` Cache Reads Across Token Floors and `effort` Toggling
A `claude-opus-4-7` service has a `1,500`-token static `Tools + System` prefix with `cache_control` at the end of `system`, yet logs `0` cache reads. A team also plans to toggle `output_config.effort` between `"low"` and `"high"` per turn once caching works. What two issues must be fixed?

- **A)** `1,500` tokens is below `claude-opus-4-7`'s **`2,048`-token** floor, and toggling **`output_config.effort`** invalidates cached blocks across turns.
- **B)** `tools` must come after `system`, and `temperature=0.0` is required for caching.
- **C)** Switching `TTL` from `5m` to `1h` lowers the floor to `512` tokens and ignores `effort` changes.
- **D)** `claude-opus-4-7` does not support prompt caching on `system` blocks.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D5.3` (Cost Diagnosis — Token Floors & Cache Invalidation)
- **Why Correct (`A`):** `claude-opus-4-7` requires at least **`2,048` tokens** before caching activates (`1,500 < 2,048`), and `output_config.effort` is part of the cache key—toggling it invalidates the cache even when prompt text is identical.
- **Why Other Options Are Incorrect:**
  - **B is wrong:** Required order is `Tools -> System -> Messages`, and `temperature=0.0` returns `HTTP 400` on `4.7+`/`5.x`.
  - **C is wrong:** Changing `TTL` never lowers a model's minimum token floor or bypasses `effort` invalidation.
  - **D is wrong:** `claude-opus-4-7` supports caching once the `2,048`-token floor is met.
- **When to Pick Which (Exam Hint):** Check the 4 floors (`512`, `1,024`, `2,048`, `4,096`) and keep `effort`, `citations`, and `tool_choice` constant across cached turns.

</details>

---

### Q2. Routing `130K`-Token Threads & Stacking Batch Discounts
A support platform routes both live `130K`-token escalations and an overnight `Non-ZDR` backlog of `10,000` archived tickets (sharing a `2,500`-token rubric) to `claude-haiku-5-5`, causing live spend to surge. What two changes optimize cost?

- **A)** Keep `130K`-token live threads on `claude-haiku-5-5` with `effort="max"` and disable caching.
- **B)** Route `> 100K`-token live escalations to **`claude-sonnet-5-5`** (avoiding Haiku's `5x` cliff), and process the overnight `Non-ZDR` backlog with **Message Batches (`50%`) + Prompt Caching**.
- **C)** Move the live router to Message Batches (`24h` SLA) and keep `130K`-token threads on Haiku `5.5`.
- **D)** Put per-ticket user text *before* the `2,500`-token rubric in `system`.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D5.2`, `D5.3`, & `D2.1` (Model Tier Cliffs & Batch + Cache Stacking)
- **Why Correct (`B`):** Crossing `100K` tokens on `claude-haiku-5-5` triggers a **`5x` price cliff**, making `claude-sonnet-5-5` cheaper and more accurate for `130K`-token escalations; meanwhile, asynchronous `Non-ZDR` backlogs stack Message Batches (`50%`) with prompt caching (`0.1x` read) for up to `90%` savings.
- **Why Other Options Are Incorrect:**
  - **A is wrong:** Still hits the `>100K` `5x` price cliff and adds thinking token cost.
  - **C is wrong:** Message Batches is asynchronous (up to `24h`) and violates live routing latency.
  - **D is wrong:** Placing dynamic text before the static rubric breaks prefix matching (`0%` cache hits).
- **When to Pick Which (Exam Hint):** Never send `> 100K` tokens to `claude-haiku-5-5`, and stack **Batches + Caching** for async `Non-ZDR` workloads.

</details>

---

## 7. Self-Check & Exam-Day Memory Hook

**Exam-Day Memory Hook:** *"Cache prefixes hash in `Tools -> System -> Messages` order, require `512` / `1,024` / `2,048` / `4,096` token minimums by model, invalidate if you toggle `effort`, `citations`, or `tool_choice`, and never feed `claude-haiku-5-5` more than `100K` tokens—route `>100K` to Sonnet `5.5` and stack Batches + Caching for async `Non-ZDR` backlogs."*
