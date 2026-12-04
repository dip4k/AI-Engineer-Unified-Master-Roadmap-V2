# 💰 Deep-Dive Scenario: Prompt Caching, Model Tiers & Cost Cliffs (`CCDV-F v1.1`)

> 🔗 **Cross-Domain Synthesis:** Unifies `S15` (`D5.2`) and `S16` (`D5.3`) in [`Scenarios.md`](./Scenarios.md) with `D2.1` (Message Batches stacking) into a complete visual cost-optimization playbook with Python 3.12+ examples and worked token math.

---

## 1. The Big Picture (In Plain English)

Teams often add `cache_control` breakpoints and still see `0%` cache hits—or switch long prompts to `claude-haiku-5-5` expecting lower bills only to watch costs surge. On the `CCDV-F v1.1` exam, cost optimization is never "guess the cheapest model"; it is checking **exact prefix order**, **model-specific minimum token floors**, **cache-busting parameters**, and **prompt-length price cliffs**.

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

## 2. Key Terms Explained Simply (Focused on Real Use Cases)

| Term | Plain-English Meaning | Why It Matters in Production |
|---|---|---|
| **Prefix Order (`Tools -> System -> Messages`)** | The exact sequence Anthropic's cache engine hashes from start to finish. | Placing dynamic user text or changing tool definitions before a breakpoint invalidates every downstream cache block. |
| **Token Minimum Floor** | The smallest number of tokens required before a `cache_control` breakpoint activates (`512`, `1,024`, `2,048`, or `4,096` depending on model). | A `1,500`-token system prompt gets `0` cache reads on `claude-opus-4-7` (`2,048` floor) regardless of Time-To-Live (`TTL`). |
| **`5m` vs. `1h` Cache `TTL`** | How long cached blocks stay warm (`5 minutes` at `1.25x` write cost, or `1 hour` at `2.0x` write cost; reads cost `0.1x` or `0.05x`). | Use `5m` for steady traffic; use `1h` for bursty traffic or long batch jobs—but never change `TTL` to fix a broken prefix or sub-floor prompt. |
| **Cache-Busting Parameters** | Request fields (`output_config.effort`, `citations`, `tool_choice`) that are part of the cache key. | Toggling `effort` from `"low"` to `"high"` mid-session invalidates cached blocks even if the prompt text is identical. |
| **Layered Breakpoints** | Placing multiple `cache_control` markers (for example, one after `Tools`, one after `System`, one after shared `<document>` blocks). | Lets you update the document layer without re-paying cache writes for your static `Tools + System` prefix. |
| **Rolling Breakpoint** | Moving a `cache_control` marker forward onto the latest stable turn in a 25-turn conversation. | Prevents re-paying full input price for turns `1–24` on turn `25`. |
| **Haiku `5.5` `>100K` `5x` Price Cliff** | A pricing tier jump on `claude-haiku-5-5` when total prompt tokens exceed `100,000`. | Sending `130K`-token threads to Haiku `5.5` costs far more than expected; trim context or route `>100K` prompts to `claude-sonnet-5-5`. |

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
    Sonnet --> Order["Verify Prefix Order:\nTools -> System -> Messages"]
    Haiku --> Order
    Order --> Floor{"Static Prefix >=\nModel Token Floor?"}
    Floor -->|"No"| Expand["Pad/Combine Static Context\nor Move to 5.5 (512)"]
    Floor -->|"Yes"| Params{"Toggling effort\nor citations?"}
    Params -->|"Yes"| Pin["Keep effort & citations\nconstant across turns"]
    Params -->|"No"| Hit["Cache Hit (0.1x / 0.05x)\n+ Optional 50% Batch"]
```

### All 4 Model-Specific Cache Token Floors
- **`512` tokens:** `5.2` / `5.5` (`claude-haiku-5-5`, `claude-sonnet-5-5`, `claude-opus-5-5`)
- **`1,024` tokens:** `claude-sonnet-4-6`, `claude-sonnet-4-8`, `claude-sonnet-5`
- **`2,048` tokens:** `claude-opus-4-7`
- **`4,096` tokens:** `claude-opus-4-5`, `claude-opus-4-6`, `claude-haiku-4-5`

---

## 4. Usage Flow 1: Layered Breakpoints & Usage Verification (`D5.3`)

**Use Case:** An internal support assistant sends `1,800` tokens of static tools and policy on every call, followed by a unique `200`-token user question.

### Step-by-Step Python 3.12+ Implementation

```python
from typing import Any
from anthropic import Anthropic


def query_with_layered_cache(
    client: Anthropic,
    static_tools: list[dict[str, Any]],
    static_policy: str,
    user_question: str,
) -> dict[str, Any]:
    """Place cache_control breakpoints in exact Tools -> System -> Messages order."""
    # Mark the final static tool so the entire tools block is breakpoint 1.
    cached_tools = [
        *static_tools[:-1],
        {**static_tools[-1], "cache_control": {"type": "ephemeral"}},
    ]

    response = client.messages.create(
        model="claude-sonnet-5-5",  # 512-token cache floor; avoid Haiku >100K cliff
        max_tokens=1024,
        # Keep effort constant across cached turns so the cache key never busts.
        output_config={"effort": "low"},
        tools=cached_tools,
        system=[
            {
                "type": "text",
                "text": static_policy,
                "cache_control": {"type": "ephemeral"},  # Breakpoint 2
            }
        ],
        # Dynamic per-request query stays uncached at the very end.
        messages=[{"role": "user", "content": user_question}],
    )

    usage = response.usage
    total_input = (
        usage.input_tokens
        + getattr(usage, "cache_creation_input_tokens", 0)
        + getattr(usage, "cache_read_input_tokens", 0)
    )
    return {
        "text": "".join(b.text for b in response.content if b.type == "text"),
        "total_input_tokens": total_input,
        "cache_read_tokens": getattr(usage, "cache_read_input_tokens", 0),
    }
```

**Sample Turn 2 cache-hit `usage` payload:**
Always sum all three input counters (`input_tokens + cache_creation_input_tokens + cache_read_input_tokens`) for accurate token accounting and verify `cache_read_input_tokens > 0`:

```json
{
  "stop_reason": "end_turn",
  "usage": {
    "input_tokens": 64,
    "cache_creation_input_tokens": 0,
    "cache_read_input_tokens": 1800,
    "output_tokens": 79
  }
}
```

---

## 5. Usage Flow 2: Rolling Breakpoints & Batch Stacking (`D2.1`, `D5.3`)

**Use Case 1 (25-Turn Agent):** Place a rolling `cache_control` breakpoint on the last content block of the latest stable turn in `messages` (moving it forward each turn, up to Anthropic's 4-breakpoint limit) so turns `1–24` are read from cache on turn `25`.

**Use Case 2 (Overnight Non-ZDR Backlog):** Stack **Message Batches (`50%` discount)** with **5-minute prompt caching** (`0.1x` read) for 100+ archived documents sharing a `1,800`-token rubric:

### Worked Cost Trace: 100 Requests (`1,800` Static + `200` Dynamic Tokens)

| Configuration | Request 1 Cost Units | Requests 2–100 Cost Units | Total Cost Units |
|---|---|---|---|
| **Realtime, No Cache** | `2,000` | `99 × 2,000 = 198,000` | **`200,000`** |
| **Realtime + 5m Cache (`0.1x` read)** | `(1,800 × 1.25) + 200 = 2,450` | `99 × (180 + 200) = 37,620` | **`40,070`** (`80%` saved) |
| **Message Batches (`50%`) + 5m Cache** | `2,450 × 0.5 = 1,225` | `37,620 × 0.5 = 18,810` | **`20,035`** (`90%` saved) |

---

## 6. Decision Tree: Spotting the Exam Trap Fast

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    Q{"What cost or cache bug\nappears in the stem?"} -->|"0 cache reads on\n1,500-tok prompt on opus-4-7"| S1["D5.3: Below 2,048 floor;\ncross floor or use 5.5 (512)"]
    Q -->|"0 cache reads after\ndynamic user text"| S2["D5.3: Enforce exact order\nTools -> System -> Messages"]
    Q -->|"Cache busts every turn\ndespite identical text"| S3["D5.3: Stop toggling effort,\ncitations, or tool_choice"]
    Q -->|"Haiku 5.5 bill spikes\non 130K-token threads"| S4["D5.2: Avoid >100K 5x cliff;\nroute to claude-sonnet-5-5"]
    Q -->|"Overnight non-ZDR job\nwith shared 2.5K rubric"| S5["D2.1+D5.3: Stack Message\nBatches (50%) + Cache"]
```

---

## 7. Practice Questions (Try Before Peeking!)

### Q1. Zero Cache Reads on `claude-opus-4-7`
A service on `claude-opus-4-7` has a `400`-token static `tools` list followed by a `1,100`-token static `system` prompt (`1,500` tokens total) with `cache_control` at the end of `system`. Metrics show `0` cache reads across 5,000 requests. Why?

- **A)** `tools` must come after `system` for caching to work.
- **B)** `1,500` tokens is below `claude-opus-4-7`'s **`2,048`-token** minimum cacheable floor.
- **C)** The 5-minute `TTL` is too short; switching to the 1-hour `TTL` activates caching.
- **D)** Prompt caching is unsupported on `claude-opus-4-7`.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D5.3` (Cost Diagnosis and Optimization — Token Floors)
- **Why Correct (`B`):** `claude-opus-4-7` requires at least **`2,048` tokens** before a breakpoint activates. `400 + 1,100 = 1,500 < 2,048`, so every request is processed uncached.
- **Why Other Options Are Incorrect:**
  - **A is wrong:** The required order is `Tools -> System -> Messages`, which the service already follows.
  - **C is wrong:** Changing `TTL` (`5m` vs. `1h`) never lowers the model's minimum token floor.
  - **D is wrong:** `claude-opus-4-7` supports prompt caching once the `2,048`-token floor is met.
- **When to Pick Which (Exam Hint):** Memorize the 4 floors: `512` (`5.2`/`5.5`), `1,024` (`sonnet-4-6`/`4-8`/`5`), `2,048` (`opus-4-7`), `4,096` (`opus-4-5`/`4-6`/`haiku-4-5`).

</details>

---

### Q2. Choosing Model Tier for `130K`-Token Support Escalations
A router handles `150` req/s. Short tickets (`<= 20K` tokens) and long escalated threads (`130K` tokens) are both sent to `claude-haiku-5-5` to save money, yet total spend surges. What should change?

- **A)** Keep `130K`-token threads on `claude-haiku-5-5` and raise `effort="max"`.
- **B)** Route `<= 100K`-token tickets to `claude-haiku-5-5` (`effort="low"`) and trim/summarize or route `> 100K`-token escalations to `claude-sonnet-5-5`.
- **C)** Move the `150` req/s live router to the Message Batches API.
- **D)** Disable prompt caching so token counts stay smaller.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D5.2` (Model Tier Selection and Release Planning)
- **Why Correct (`B`):** Prompts exceeding `100K` tokens on `claude-haiku-5-5` hit a **`5x` price cliff**. Keeping Haiku `5.5` below `100K` and routing `> 100K` / complex escalations to `claude-sonnet-5-5` avoids the cliff and improves escalation accuracy.
- **Why Other Options Are Incorrect:**
  - **A is wrong:** Still hits the `>100K` `5x` price cliff and adds thinking token cost.
  - **C is wrong:** Batch API is asynchronous (up to `24h`), violating a live `150` req/s router Service Level Agreement (`SLA`).
  - **D is wrong:** Disabling caching increases input cost rather than fixing the `>100K` cliff.
- **When to Pick Which (Exam Hint):** Any prompt `> 100K` tokens on `claude-haiku-5-5` is an immediate red flag for the `5x` price cliff.

</details>

---

### Q3. Cache Invalidation Despite Identical Prompt Text
A 20-turn coding agent keeps the exact same `Tools + System` prefix on every turn, yet `cache_read_input_tokens` drops to `0` on turns where the router dynamically switches `output_config.effort` from `"low"` to `"high"`. Why?

- **A)** `output_config.effort` is part of the cache key; toggling it invalidates cached blocks.
- **B)** Prompt caching only works on turn 1.
- **C)** You must use `temperature=0.0` for prompt caching to match.
- **D)** `cache_control` expires after 2 turns.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D5.3` (Cache Invalidation Rules)
- **Why Correct (`A`):** Changing `output_config.effort`, toggling `citations`, or changing `tool_choice` mid-session invalidates cached blocks even when the prompt text is unchanged.
- **Why Other Options Are Incorrect:**
  - **B is wrong:** Prompt caching is designed for reuse across many turns.
  - **C is wrong:** `temperature=0.0` returns `HTTP 400` on `4.7+`/`5.x`.
  - **D is wrong:** Cache `TTL` is time-based (`5m` or `1h`), not turn-count-based.
- **When to Pick Which (Exam Hint):** Keep `effort`, `citations`, and `tool_choice` constant across turns that share a cached prefix.

</details>

---

## 8. Self-Check & Exam-Day Memory Hook

- [ ] I enforce exact prefix order (`Tools -> System -> Messages`) and know all 4 minimum token floors (`512`, `1,024`, `2,048`, `4,096`).
- [ ] I know toggling `output_config.effort`, `citations`, or `tool_choice` invalidates cached blocks.
- [ ] I know `claude-haiku-5-5` hits a `5x` price cliff above `100K` tokens, and Message Batches (`50%`) stacks with prompt caching for non-ZDR backlogs.

**Exam-Day Memory Hook:** *"Cache prefixes hash in `Tools -> System -> Messages` order, require `512` / `1,024` / `2,048` / `4,096` token minimums by model, invalidate if you toggle `effort`, and never feed Haiku `5.5` more than `100K` tokens."*
