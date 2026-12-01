# Domain 5: Model Selection and Optimization (`12%`)

**Blueprint Target:** ~7 of 60 scored items · **Named Skills (`v1.1`):** `Generation Mechanics and Model Options`, `Model Tier Selection and Release Planning`, `Cost Diagnosis and Optimization` · **Core Modules:** [M01](../../../../01-LLM-FOUNDATIONS/README.md), [M03](../../../../03-CONTEXT-ENGINEERING/README.md), [M07](../../../../07-EVALUATION-ENGINEERING/README.md), [M10](../../../../10-COST-LATENCY-AND-SCALE/README.md)

---

## 1. Why This Domain Matters

Choosing the largest model with maximum reasoning for every request burns budget and adds latency, while misplacing a single prompt-cache breakpoint can wipe out 90% of expected savings. Domain 5 tests whether you understand how Claude's generation parameters behave in production, how to pick and upgrade model tiers safely, and how to diagnose and optimize token spend using quantitative traces.

---

## 2. Generation Mechanics and Model Options

- **Tokens and Context Windows (`200K` vs `1M`):** Claude models process text in subword **tokens** (roughly 3.5–4 characters per token in English). Standard deployments use a **`200K`-token** context window, while extended-context configurations support **`1M` tokens**. Even with a `1M` window, stuffing unneeded history increases Time To First Token (TTFT), raises per-turn input cost, and dilutes attention over critical instructions.
- **Sampling and Non-Determinism (`temperature`, `top_p`, `top_k`):**
  - `temperature` (`0.0` to `1.0`) scales logit sharpness before softmax; lower values concentrate probability on top tokens, while higher values increase diversity.
  - `top_p` (nucleus sampling) restricts sampling to the smallest token set whose cumulative probability reaches `p`; `top_k` caps candidates to the top `k` tokens. Avoid tuning `temperature` and `top_p` simultaneously unless you have a measured reason.
  - **Why `temperature=0` Still Has Variance:** Setting `temperature=0` selects the highest-probability token at each step, but **does not guarantee bitwise determinism**. Parallel GPU floating-point reductions are non-associative, and dynamic batching or Mixture-of-Experts routing can break tie-breakers across requests. Always enforce strict output contracts with `output_config={"format": ...}` and code-level validation rather than assuming `temperature=0` makes outputs identical.
- **Adaptive Thinking and Effort (`4.7+` / `5.x`):** Modern Claude models (`claude-fable-5-2`, `claude-opus-5-5`, `claude-sonnet-5-5`, `claude-haiku-5-5`, `4.7`, `4.8`) **reject manual `budget_tokens` with HTTP `400`**. Configure `thinking={"type": "adaptive"}` and tune reasoning depth via `output_config={"effort": "low" | "medium" | "high" | "max"}` so the model allocates thinking tokens dynamically based on task difficulty.

---

## 3. Model Tier Selection and Release Planning

```mermaid
flowchart TD
    TASK["Incoming Workload"] --> Q1{"High-volume routing, classification, or low-latency UI?"}
    Q1 -->|Yes| Q2{"Is total prompt <= 100K tokens?"}
    Q2 -->|Yes| HAIKU["Use claude-haiku-5-5 (Fast, Lowest Cost)"]
    Q2 -->|No| SONNET["Use claude-sonnet-5-5 (Avoid Haiku 5x >100K Price Cliff)"]
    Q1 -->|No| Q3{"Complex multi-step synthesis or hard edge cases?"}
    Q3 -->|Yes| OPUS["Use claude-opus-5-5 (Highest Reasoning Depth)"]
    Q3 -->|No| SONNET
```

| Model Tier | Best-Fit Workloads | Key Pricing / Operational Watchout |
|---|---|---|
| **`claude-haiku-5-5`** | High-throughput classification, routing, extraction, and low-latency UIs | Watch the **`<=100K` vs `>100K` `5x` price cliff**—prompts crossing 100K tokens jump sharply in cost |
| **`claude-sonnet-5-5`** | Balanced default for coding, tool-using agents, and production RAG | Best cost-to-quality ratio for general agent loops; `0.05x` cache read multiplier |
| **`claude-opus-5-5`** | Complex multi-step reasoning, architecture synthesis, and hard edge cases | Higher per-token cost and latency; pair with `effort="medium"` or `"high"` before `"max"` |
| **`claude-fable-5-2`** | Creative and long-form narrative synthesis workloads | Shares the `512`-token minimum cache floor with `5.5` models |

- **Release Planning and Deprecations:** Always **pin exact dated model IDs** in production (never floating aliases) so silent model updates cannot shift behavior. Track deprecation schedules actively—for example, **`claude-sonnet-4-5-20250929` retired on `2026-11-30`**, and **`claude-opus-4-5-20251101` retires on `2027-01-22`**. Before cutting over to a replacement model, run your golden evaluation suite to verify accuracy, tool-calling format, and latency budgets.

---

## 4. Cost Diagnosis and Layered Prompt Caching

Prompt caching matches on an **exact byte-for-byte prefix** in the order **`Tools -> System -> Messages`** up to each `cache_control` breakpoint. Placing a breakpoint *after* per-request user input makes every prefix unique, yielding near-zero cache hits.

```mermaid
flowchart LR
    T["1. Tools (Static)"] --> S["2. System Prompt (Static) + Breakpoint 1"]
    S --> M1["3. Shared Policy / Few-Shot Docs (Periodic) + Breakpoint 2"]
    M1 --> M2["4. User Query (Per-Request - NO Breakpoint)"]
```

### Exact Minimum Cacheable Token Floors and Multipliers (`v1.1` Reference)

| Model Family | Minimum Prefix Floor | Cache Read Multiplier | Cache Write Multiplier |
|---|---:|---|---|
| `claude-fable-5-2`, `opus-5-5`, `sonnet-5-5`, `haiku-5-5` | **`512` tokens** | `0.05x` (Sonnet/Opus 5.5) / `0.1x` (Haiku 5.5) | `1.25x` (5-min TTL) / `2.0x` (1-hr TTL) |
| `claude-sonnet-4-6`, `sonnet-4-8`, `sonnet-5` | **`1,024` tokens** | `0.1x` | `1.25x` (5-min TTL) / `2.0x` (1-hr TTL) |
| `claude-opus-4-7` | **`2,048` tokens** | `0.1x` | `1.25x` (5-min TTL) / `2.0x` (1-hr TTL) |
| `claude-opus-4-5`, `opus-4-6`, `haiku-4-5` | **`4,096` tokens** | `0.1x` | `1.25x` (5-min TTL) / `2.0x` (1-hr TTL) |

### Worked Cost-Optimization Trace (`claude-sonnet-5-5`, `1,760` Input Tokens/Request)

Suppose each request sends `350` tool tokens (static), `450` system tokens (static), `900` policy-doc tokens (periodic), and `60` user-query tokens (per-request) across `1,000` steady-state calls within the 5-minute Time To Live (TTL):

| Strategy | Breakpoint Placement | Cached Tokens Hit | Effective Input Cost Units / Call | Relative Spend |
|---|---|---:|---:|---|
| **1. Misplaced Single Breakpoint** | After `user_question` (`per_request`) | `0` (unique prefix every call) | `1,760 * 1.0 = 1,760.0` | `100%` (Baseline) |
| **2. Layered Breakpoints** | After `system` (`800` tokens) + after `policy` (`1,700` total) | `1,700` at `0.05x` | `(1,700 * 0.05) + 60 = 145.0` | **`8.2%`** (`91.8%` saved) |
| **3. Rolling Multi-Turn Breakpoint** | Advance breakpoint onto latest stable turn as history grows | Prior turns stay cached at `0.05x` | Only newest turn pays `1.0x` / `1.25x` | Prevents quadratic re-billing |
| **4. Layered Cache + Batch API (`0.5x`)** | Same layered breakpoints submitted via Message Batches API | `1,700` cached + `50%` batch discount | `145.0 * 0.5 = 72.5` | **`4.1%`** (`95.9%` saved) |

Pair caching with explicit **token budgets** (`max_tokens` sized to expected output, plus `output_config={"effort": "low"}` for simple routing) so runaway verbosity never erodes input savings.

```python
from cert_diagnostics import CacheBlock, validate_cache_breakpoints

blocks = [
    CacheBlock("tools", "crm_tools", 350, "static", has_breakpoint=False),
    CacheBlock("system", "core_instructions", 450, "static", has_breakpoint=True),
    CacheBlock("messages", "customer_policy", 900, "periodic", has_breakpoint=True),
    CacheBlock("messages", "user_question", 60, "per_request", has_breakpoint=False),
]
result = validate_cache_breakpoints(blocks, "claude-sonnet-5-5")
assert result.valid and result.effective_cached_tokens == 1700
```

---

## 5. Exam Distractor Traps & Constraint-Flip Twisters

### Common Distractor Traps

1. **[Tempting Distractor]:** "Set `budget_tokens=2048` on `claude-sonnet-5-5` to cap reasoning cost."
   -> **[Why It Fails]:** Claude `4.7+` and `5.x` reject manual `budget_tokens` with HTTP `400`.
   -> **[Winning Answer]:** Use `thinking={"type": "adaptive"}` with `output_config={"effort": "low" | "medium"}`.
2. **[Tempting Distractor]:** "Set `temperature=0` to guarantee bitwise-identical outputs across all production runs."
   -> **[Why It Fails]:** GPU floating-point non-associativity and batching still cause small variance at `temperature=0`.
   -> **[Winning Answer]:** Combine `temperature=0` with `output_config={"format": ...}` and deterministic code validation.
3. **[Tempting Distractor]:** "Route a `140K`-token document summarization job to `claude-haiku-5-5` because Haiku is always the cheapest model."
   -> **[Why It Fails]:** Haiku `5.5` hits a **`5x` price cliff above `100K` tokens**, making it far more expensive than expected.
   -> **[Winning Answer]:** Trim context below `100K` via retrieval/pruning or evaluate `claude-sonnet-5-5` for long-context jobs.
4. **[Tempting Distractor]:** "Put a single `cache_control` breakpoint at the end of the `messages` array so the entire prompt is cached."
   -> **[Why It Fails]:** Per-request user text at the end makes every prefix byte-different, causing `0%` cache hits.
   -> **[Winning Answer]:** Order blocks `Tools -> System -> Messages` by change cadence and place breakpoints *before* per-request text.
5. **[Tempting Distractor]:** "Use an `800`-token static system prompt to trigger prompt caching on `claude-opus-4-7`."
   -> **[Why It Fails]:** `claude-opus-4-7` requires a **`2,048`-token** minimum prefix floor (`800` is silently uncached).
   -> **[Winning Answer]:** Meet the model's exact floor (`512` / `1,024` / `2,048` / `4,096`) or switch to a `5.5` model (`512`-token floor).

### What If the Constraint Flips?

- **Flip 1 (Latency SLA vs Cost):** If an overnight batch job suddenly becomes a synchronous user-facing endpoint with a 3-second SLA, drop the `0.5x` Batch API (which is asynchronous) and keep **layered prompt caching + `effort="low"`** on `claude-haiku-5-5` (`<=100K`) or `claude-sonnet-5-5`.
- **Flip 2 (Model Retirement):** If your production service is pinned to `claude-opus-4-5-20251101` (retiring `2027-01-22`), do **not** swap the ID in production blindly—run your golden eval suite against `claude-opus-5-5` or `claude-sonnet-5-5`, update `thinking` from `budget_tokens` to `adaptive`, and verify the `512`-token cache floor.
- **Flip 3 (Multi-Turn Growth):** If a single-turn cached lookup evolves into a 20-turn coding session, static `Tools + System` breakpoints alone will re-bill growing history at `1.0x`; add a **rolling breakpoint** on the latest stable turn.

---

## 6. Readiness Checklist

- [ ] I use `thinking={"type": "adaptive"}` + `output_config={"effort": ...}` on `4.7+`/`5.x` (never `budget_tokens`, which returns `400`).
- [ ] I know why `temperature=0` is not bitwise-deterministic and when Haiku `5.5` hits its `>100K` `5x` price cliff.
- [ ] I place cache breakpoints in `Tools -> System -> Messages` order by change cadence, use rolling breakpoints for multi-turn chat, and know all four floors (`512`, `1,024`, `2,048`, `4,096`).
- [ ] I stack prompt caching with the Batch API (`0.5x`) and pin dated model IDs with golden-eval cutover checks.
