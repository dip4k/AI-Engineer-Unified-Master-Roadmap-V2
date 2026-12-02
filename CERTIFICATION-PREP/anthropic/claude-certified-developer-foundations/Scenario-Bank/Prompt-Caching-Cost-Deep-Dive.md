# 💰 Deep-Dive Scenario: Prompt Caching, Model Tiers & Cost Cliffs (`CCDV-F v1.1`)

> 🔗 **Cross-Domain Synthesis:** Unifies `S15` (`D5.2`) and `S16` (`D5.3`) with `D2.1` (Message Batches stacking) into a single visual cost-optimization playbook.

---

## 1. The Big Picture (In Plain English)

Teams often add `cache_control` breakpoints and still see `0%` cache hits—or switch long prompts to `claude-haiku-5-5` expecting lower bills only to watch costs spike. On the `CCDV-F v1.1` exam, cost optimization is never "guess the cheapest model"; it is checking **exact prefix order**, **model-specific minimum token floors**, **cache-busting parameters**, and **price cliffs**.

**Everyday Analogy — A Reusable Stamp vs. Re-Typing Every Form:**
Prompt caching is like pre-inking a shared rubber stamp for the top of 1,000 forms. If you put today's date *above* the shared paragraph, or change the ink color (`effort`) on every form, the stamp never matches—so you pay a `1.25x`–`2.0x` setup fee for zero reuse.

- **Domains Tested (`CCDV-F v1.1`):**
  - **Domain 5 (`12%`):** `D5.2` (Model tier selection & Haiku `>100K` `5x` price cliff), `D5.3` (Single, layered, and rolling breakpoints; exact floors; invalidation rules)
  - **Domain 2 (`20%`):** `D2.1` (Stacking prompt caching with Message Batches `50%` discount)

### Top 3 `CCDV-F v1.1` Mistakes to Watch Out For
1. **Putting `cache_control` after per-request user text:** Any byte change before a breakpoint yields `0%` cache reads.
2. **Ignoring the 4 exact token floors:** `1,500` tokens caches on `claude-sonnet-5-5` (`512` floor), but **never** activates on `claude-opus-4-7` (`2,048` floor) or `claude-opus-4-5` (`4,096` floor).
3. **Sending `>100K`-token prompts to `claude-haiku-5-5`:** Crossing `100K` tokens on `claude-haiku-5-5` triggers a **`5x` price cliff**.

---

## 2. How the System Works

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

---

## 3. Core Design Rules (Why Naive Fixes Fail)

1. **Enforce exact `Tools -> System -> Messages` ordering:**
   Placing `System` before `Tools`, or placing a breakpoint after a dynamic user query, breaks byte-for-byte prefix matching. Extending TTL from 5 minutes (`1.25x` write) to 1 hour (`2.0x` write) on a broken prefix just wastes more money.
2. **Respect all 4 model-specific cache token floors:**
   - **`512` tokens:** `5.2` / `5.5` (`claude-haiku-5-5`, `claude-sonnet-5-5`, `claude-opus-5-5`)
   - **`1,024` tokens:** `claude-sonnet-4-6`, `claude-sonnet-4-8`, `claude-sonnet-5`
   - **`2,048` tokens:** `claude-opus-4-7`
   - **`4,096` tokens:** `claude-opus-4-5`, `claude-opus-4-6`, `claude-haiku-4-5`
3. **Do not toggle `output_config.effort` or `citations` on cached turns:**
   Changing either parameter invalidates cached blocks even when the text is identical.
4. **Use layered & rolling breakpoints (`Tools -> System -> Messages`):**
   Place breakpoints after static `Tools + System` and after shared reference docs, leaving the dynamic user query uncached. In a 25-turn conversation, place a rolling `cache_control` breakpoint on the latest stable turn so prior turns are read from cache:
   ```python
   # Layered breakpoints: Tools -> System -> Messages (dynamic user query uncached at end)
   client.messages.create(
       model="claude-sonnet-5-5",
       max_tokens=1024,
       tools=[*static_tools[:-1], {**static_tools[-1], "cache_control": {"type": "ephemeral"}}],
       system=[{"type": "text", "text": static_policy, "cache_control": {"type": "ephemeral"}}],
       messages=[{"role": "user", "content": dynamic_user_query}],
   )
   ```
   ```json
   // Sample Turn 2 cache-hit usage: sum all 3 input counters; verify cache_read_input_tokens > 0
   {"stop_reason": "end_turn", "usage": {"input_tokens": 64, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 1800, "output_tokens": 79}}
   ```

### Worked Cost Trace: 100 Requests (`1,800` Static + `200` Dynamic Tokens)

| Configuration | Request 1 Cost Units | Requests 2–100 Cost Units | Total Cost Units |
|---|---|---|---|
| **Realtime, No Cache** | `2,000` | `99 × 2,000 = 198,000` | **`200,000`** |
| **Realtime + 5m Cache (`0.1x` read)** | `(1,800 × 1.25) + 200 = 2,450` | `99 × (180 + 200) = 37,620` | **`40,070`** (`80%` saved) |
| **Message Batches (`50%`) + 5m Cache** | `2,450 × 0.5 = 1,225` | `37,620 × 0.5 = 18,810` | **`20,035`** (`90%` saved) |

---

## 4. What `CCDV-F v1.1` Tests Here (Objective Map)

| Objective | How It Shows Up | Tempting Wrong Answer |
|---|---|---|
| **D5.2 Haiku `>100K` Cliff** | `130K`-token escalation threads sent to `claude-haiku-5-5` | "Haiku is always cheapest, send all 130K tokens as-is" |
| **D5.3 Prefix & Floors** | `1,500`-token system prompt on `claude-opus-4-7` gets `0` cache reads | Extending TTL from `5m` to `1h` instead of crossing `2,048` |
| **D5.3 Invalidation** | Toggling `output_config.effort` per turn busts cache | Moving breakpoint earlier while keeping per-turn `effort` toggles |
| **D2.1 + D5.3 Stacking** | Overnight non-ZDR job with shared `2,500`-token rubric | Running 200 Realtime threads because "Batch doesn't cache" |

---

## 5. Practice Questions (Try Before Peeking!)

### Q1. Zero Cache Reads on `claude-opus-4-7`
A service on `claude-opus-4-7` has a `400`-token static `tools` list followed by a `1,100`-token static `system` prompt (`1,500` tokens total) with `cache_control` at the end of `system`. Metrics show `0` cache reads across 5,000 requests. Why?

- **A)** `tools` must come after `system` for caching to work.
- **B)** `1,500` tokens is below `claude-opus-4-7`'s **`2,048`-token** minimum cacheable floor.
- **C)** The 5-minute TTL is too short; switching to the 1-hour TTL activates caching.
- **D)** Prompt caching is unsupported on `claude-opus-4-7`.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D5.3` (Cost Diagnosis and Optimization — Token Floors)
- **Why Correct (`B`):** `claude-opus-4-7` requires at least **`2,048` tokens** before a breakpoint activates. `400 + 1,100 = 1,500 < 2,048`, so every request is processed uncached.
- **Why Other Options Are Incorrect:**
  - **A is wrong:** The required order is `Tools -> System -> Messages`, which the service already follows.
  - **C is wrong:** Changing TTL (`5m` vs. `1h`) never lowers the model's minimum token floor.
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
  - **C is wrong:** Batch API is async (up to `24h`), violating a live `150` req/s router SLA.
  - **D is wrong:** Disabling caching increases input cost rather than fixing the `>100K` cliff.
- **When to Pick Which (Exam Hint):** Any prompt `> 100K` tokens on `claude-haiku-5-5` is an immediate red flag for the `5x` price cliff.

</details>

---

## 6. Self-Check & Exam-Day Memory Hook

- [ ] I can list the exact prefix order (`Tools -> System -> Messages`) and all 4 minimum token floors (`512`, `1,024`, `2,048`, `4,096`).
- [ ] I know toggling `output_config.effort` or `citations` invalidates cached blocks.
- [ ] I know `claude-haiku-5-5` hits a `5x` price cliff above `100K` tokens.

**Exam-Day Memory Hook:** *"Cache prefixes hash in `Tools -> System -> Messages` order, require `512` / `1,024` / `2,048` / `4,096` token minimums by model, invalidate if you toggle `effort`, and never feed Haiku `5.5` more than `100K` tokens."*
