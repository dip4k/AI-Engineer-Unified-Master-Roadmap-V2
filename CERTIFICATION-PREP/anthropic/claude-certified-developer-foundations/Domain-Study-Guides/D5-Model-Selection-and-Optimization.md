# 💰 Domain 5: Model Selection and Optimization (`12%`)

🎯 **Blueprint Target:** ~7 of 60 scored items (Claude Certified Developer — Foundations, `CCDV-F` `v1.1`).
🔑 **Named Skills (`v1.1`):** `Generation Mechanics and Model Options`, `Model Tier Selection and Release Planning`, and `Cost Diagnosis and Optimization`.
📚 **Core Modules:** [M01](../../../../01-LLM-FOUNDATIONS/README.md), [M03](../../../../03-CONTEXT-ENGINEERING/README.md), [M07](../../../../07-EVALUATION-ENGINEERING/README.md), [M10](../../../../10-COST-LATENCY-AND-SCALE/README.md).

---

## 1. Exam Scope & Objective Coverage Map

Domain 5 accounts for **12%** of scored items on the Claude Certified Developer – Foundations (`CCDV-F` `v1.1`) exam. Every question in this domain tests whether you can reason quantitatively about token economics, generation parameters, model tier trade-offs, and lifecycle cutovers rather than guessing by rule of thumb.

| Official Named Skill (`v1.1`) | Guide Sections | Scenario Practice | Artifact Diagnostics | Question Bank |
|---|---|---|---|---|
| **Generation Mechanics and Model Options** | [Section 3](#3-core-mental-model-token-volume-thinking-budget-and-cache-prefix-economics), [Section 4.1](#41-generation-mechanics-and-model-options), [Section 5.1](#51-hello-world-adaptive-thinking-and-effort-configuration) | [Scenarios.md](../Scenario-Bank/Scenarios.md) | [Diagnostics.md](../Artifact-Diagnostics/Diagnostics.md) | [Questions.md](../Question-Bank/Questions.md) |
| **Model Tier Selection and Release Planning** | [Section 4.2](#42-model-tier-selection-and-release-planning), [Section 6](#6-decision-frameworks--constraint-flip-scenarios) | [Scenarios.md](../Scenario-Bank/Scenarios.md) | [Diagnostics.md](../Artifact-Diagnostics/Diagnostics.md) | [Questions.md](../Question-Bank/Questions.md) |
| **Cost Diagnosis and Optimization** | [Section 4.3](#43-cost-diagnosis-and-layered-prompt-caching), [Section 5.2](#52-production-pattern-validating-layered-and-rolling-cache-breakpoints), [Section 7](#7-failure-modes--troubleshooting) | [Scenarios.md](../Scenario-Bank/Scenarios.md) | [Diagnostics.md](../Artifact-Diagnostics/Diagnostics.md) | [Questions.md](../Question-Bank/Questions.md) |

---

## 2. Prerequisites & Exam Focus

Before studying Domain 5, make sure you are comfortable with Messages API token accounting (`usage` counters, input/output multipliers) and Python `anthropic>=2.14.0`. On `CCDV-F`, this domain tests **quantitative reasoning** across:
- **🧠 Adaptive thinking:** `thinking={"type": "adaptive"}` with `output_config.effort`, rejecting legacy `budget_tokens` and `temperature`/`top_p`/`top_k` on `4.7+`/`5.x`.
- **📈 Price cliffs:** The `Haiku 5.5` `> 100K` **`5x`** price cliff.
- **⚡ Prompt caching:** Exact `Tools -> System -> Messages` cache floors (`512` / `1,024` / `2,048` / `4,096`) and cache-aware `ITPM`.
- **🔁 Safe upgrades:** Regression-gated model cutovers.

---

## 3. Core Mental Model: Token Volume, Thinking Budget, and Cache Prefix Economics

Every Claude API call is governed by **three coupled levers**:
- **📏 Token volume:** How many tokens enter the context window.
- **🧠 Reasoning depth:** How deeply the model thinks per request (`output_config.effort`).
- **💵 Model tier:** Which model prices those tokens.

> **⚠️ Watch Out — Single-Lever Traps**
> Switching to `claude-haiku-5-5` while sending `140K` input tokens triggers a **`5x` price cliff**. Turning on adaptive thinking without bounding `effort` or `max_tokens` inflates both latency and output spend.

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    REQ["Incoming Request"] --> PREFIX["1. Prefix Assembly:\nTools -> System -> Messages"]
    PREFIX --> CACHE{"Exact Byte Match\n>= Model Floor?"}
    CACHE -->|"Yes\n(0.05x or 0.1x)"| TIER["2. Model Tier &\nWindow Check"]
    CACHE -->|"No\n(1.0x or 1.25x)"| TIER
    TIER -->|"Haiku 5.5 > 100K?"| CLIFF["5x Input Price Cliff\n-> Trim or Sonnet 5.5"]
    TIER -->|"Within Budget"| THINK["3. Adaptive Thinking\n+ Effort Level"]
    THINK --> OUT["4. Bounded Output\n(max_tokens + format)"]
```

The central habit to build for the exam is **prefix-first thinking**: think of Claude's prompt cache like reading a book from page 1—Claude hashes bytes from the start of `tools`, then `system`, then `messages`. Any byte that changes early in that chain forces Claude to re-read everything after it from scratch, invalidating all downstream cached blocks.

---

## 4. Concepts & Technical Deep Dives

With that prefix-first mental model in place, let us examine the exact API mechanics, pricing cliffs, and caching rules that govern every Domain 5 calculation.

### 4.1 Generation Mechanics and Model Options

#### Why Tokenization, Sampling, and Adaptive Thinking Govern Output Behavior
Generation mechanics govern how Claude tokenizes input, samples the next token, allocates internal reasoning steps, and bounds output length. Understanding these mechanics lets you explain *why* an output varied, *why* latency spiked, or *why* an API call failed with Hypertext Transfer Protocol (`HTTP`) `400`.

#### Tokens and Context Windows (`200K` vs. `1M`)
Claude models process text in subword **tokens** (roughly 3.5–4 characters per token in English, though code, JavaScript Object Notation (`JSON`), and non-English text tokenize more densely). Standard deployments use a **`200K`-token** context window, while extended-context configurations support **`1M` tokens**.

A larger context window does **not** make extra tokens free or harmless. Stuffing unneeded history into a `1M` window increases Time To First Token (`TTFT`), raises per-turn input cost, and dilutes attention over critical instructions. Use `1M` windows when the task genuinely requires cross-document synthesis over large payloads, and prune or cache aggressively otherwise.

#### Sampling and Non-Determinism (`temperature`, `top_p`, `top_k`)
When Claude generates text, it scores every possible next token and selects one. On **non-thinking `4.5` and `4.6` requests**, three sampling parameters control how narrowly or broadly the model chooses:
- **`temperature` (`0.0` to `1.0`):** Controls how predictable or varied word choice is. Lower values (`0.0`–`0.2`) keep Claude focused on the most likely tokens for extraction and classification, whereas higher values (`0.7`–`1.0`) allow less-likely tokens to win for creative brainstorming. Under the hood, it scales the raw token scores (logits) before softmax normalization.
- **`top_p` (nucleus sampling) and `top_k`:** Instead of scaling scores, these parameters trim the candidate list. `top_p` keeps only the smallest group of top tokens whose probabilities add up to `p` (for example, `0.9`), while `top_k` caps selection to the top `k` candidates. Adjust **either** `temperature` **or** `top_p`—avoid tuning both simultaneously unless you have a measured evaluation reason.
- **Incompatible with thinking modes, `4.7+`/`5.x`, and API version `2026-10-21`:** `temperature`, `top_p`, and `top_k` are **incompatible** with thinking modes and all **`4.7+` and `5.x` models** (`4.7`, `4.8`, `claude-fable-5-2`, `claude-opus-5-5`, `claude-sonnet-5-5`, `claude-haiku-5-5`). API version **`2026-10-21`** removed sampling parameters altogether, so passing them returns **`400 invalid_request_error`**. On `4.7+`/`5.x` models—or whenever thinking is enabled—steer reasoning depth with `output_config.effort`. Enforce predictable formatting with `output_config.format` and prompt/schema constraints instead. When testing sampled outputs in `unittest` or CI, assert on **required output properties** and measure pass rates across repeated trials rather than asserting character-for-character string equality.
- **Why `temperature=0` Still Has Variance (on non-thinking `4.5`/`4.6`):** Setting `temperature=0` selects the highest-probability token at each step, but **it does not guarantee bitwise determinism**. Parallel Graphics Processing Unit (`GPU`) floating-point reductions are non-associative, and dynamic request batching or Mixture-of-Experts (`MoE`) routing can flip near-tie logits across runs.
  - **When to use `temperature=0`:** Non-thinking `4.5`/`4.6` extraction, classification, and regression evaluations where you want minimal variance.
  - **When NOT to rely on `temperature=0` alone:** Downstream code that requires strict `JSON` schema compliance. Always pair sampling or effort controls with `output_config={"format": ...}` and code-level validation.

#### Adaptive Thinking and Effort (`4.7+` / `5.x`)
Older Claude models (`4.5`, `4.6`) accepted a manual `thinking={"type": "enabled", "budget_tokens": N}` parameter. On modern Claude models (`claude-fable-5-2`, `claude-opus-5-5`, `claude-sonnet-5-5`, `claude-haiku-5-5`, `4.7`, and `4.8`), **manual `budget_tokens` is rejected with HTTP `400`**.

Instead, enable **`thinking={"type": "adaptive"}`** and steer reasoning depth with **`output_config={"effort": "low" | "medium" | "high" | "xhigh" | "max"}`**:
- **Mechanism:** Claude dynamically decides whether and how much to think based on prompt complexity, capped by your `effort` setting (`opus-5-5` and `haiku-5-5` default to `"medium"`).
- **Trade-offs:** `"low"` minimizes TTFT and output token spend for classification or routing; `"high"`, `"xhigh"`, or `"max"` improves multi-step code synthesis and edge-case debugging at the cost of higher latency and thinking-token billing.
- **Tool-choice constraint (`HTTP 400`):** When thinking is enabled, only `tool_choice="auto"` or `tool_choice="none"` is valid—forcing a tool with `tool_choice="any"` or `{"type": "tool", ...}` returns **HTTP `400`**.

| Option | What It Means | Accepted Values / `4.7+` & `5.x` Rule |
|---|---|---|
| `thinking` | Enables adaptive reasoning tokens. | `{"type": "adaptive"}` (manual `budget_tokens` returns `HTTP 400`). |
| `output_config.effort` | Caps reasoning depth and token latency. | `"low"`, `"medium"`, `"high"`, `"xhigh"`, or `"max"`. |
| `count_tokens()` | Zero-inference pre-flight input token check. | `client.messages.count_tokens(model=..., system=..., messages=...)` -> `input_tokens`. |
| `temperature` / `top_p` / `top_k` | Legacy sampling controls (`4.5`/`4.6` non-thinking only). | Rejected with `HTTP 400` on `4.7+`/`5.x` or when thinking is enabled. |

```python
# INVALID on 4.7+ / 5.x: legacy budget_tokens and temperature=0.0 both return HTTP 400
# bad = client.messages.create(model="claude-sonnet-5-5", max_tokens=4096, temperature=0.0, thinking={"type": "enabled", "budget_tokens": 2048}, messages=messages)

# VALID: pre-flight token count + adaptive thinking with effort control (no temperature on 5.x)
token_count = client.messages.count_tokens(
    model="claude-sonnet-5-5",
    messages=messages,  # Zero-inference check to verify context limits and cache floors before billing
).input_tokens
response = client.messages.create(
    model="claude-sonnet-5-5",
    max_tokens=4096,  # Hard cap shared by internal thinking tokens and visible output text
    thinking={"type": "adaptive"},  # Required on 4.7+ / 5.x; manual budget_tokens is rejected
    output_config={"effort": "low"},  # Bounds reasoning depth to keep TTFT and output spend low
    messages=messages,
)
```

**Why valid is better:** `4.7+` and `5.x` models reject manual `budget_tokens` and `temperature` with `HTTP 400`; using `thinking={"type": "adaptive"}` with `output_config={"effort": "low"}` avoids request errors and keeps thinking-token output costs bounded.
- **Cache interaction:** Changing `output_config.effort` between turns alters prefix framing and invalidates downstream cached blocks—keep `effort` constant across a cached conversation.

#### `max_tokens` & Thinking-Token Billing
`max_tokens` sets the hard upper bound on generated tokens for a single response, up to the model's **`128K`** maximum output cap (note that `128K` output capacity is distinct from the `200K`/`1M` total context window). Two billing and budgeting rules trip up developers most often:
- **Thinking tokens bill as output tokens:** Internal thinking tokens are billed at the **output token rate** and count toward both your `max_tokens` limit and the `128K` output cap. Because **output tokens cost ~3x–5x input tokens**, high `output_config.effort` or careless `max_tokens` values inflate unit cost. Setting `max_tokens` too tight during thinking can also exhaust the budget before a `text` block is emitted (`stop_reason="max_tokens"`).
- **Pre-flight budgeting with `client.messages.count_tokens()`:** Before dispatching large or variable-length prompts, call `client.messages.count_tokens()` to measure exact input token counts offline from billing. This lets you detect whether a `claude-haiku-5-5` prompt would cross the `100K` price cliff. It also confirms that a static prefix meets the model's minimum cache floor and reserves enough headroom under `max_tokens` and context limits.

*References: [Models Overview](https://platform.claude.com/docs/en/models/overview) · [Adaptive Thinking & Effort](https://platform.claude.com/docs/en/build-with-claude/thinking)*

> **Exam Perspective:** On `4.7+` and `5.x` models, never pass `temperature` or `thinking={"type": "enabled", "budget_tokens": ...}` (both trigger `HTTP 400`). Remember that thinking tokens bill at the **output** rate, and toggling `output_config.effort` mid-session invalidates prompt caches.

---

### 4.2 Model Tier Selection and Release Planning

#### Why Workload-to-Tier Matching Beats Defaulting to the Largest Model
Model tier selection matches a workload's accuracy, latency, and budget constraints to the right Claude family (`Haiku`, `Sonnet`, `Opus`, or `Fable`), while release planning ensures model upgrades and deprecations never break production behavior silently.

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    TASK["Incoming Workload"] --> Q1{"High-volume routing,\nclassification, or low\nlatency UI?"}
    Q1 -->|Yes| Q2{"Is total prompt\n<= 100K tokens?"}
    Q2 -->|Yes| HAIKU["Use claude-haiku-5-5\n(Fast, Lowest Cost)"]
    Q2 -->|No| SONNET["Use claude-sonnet-5-5\n(Avoid >100K Price Cliff)"]
    Q1 -->|No| Q3{"Complex multi-step\nsynthesis or edge cases?"}
    Q3 -->|Yes| OPUS["Use claude-opus-5-5\n(Highest Reasoning)"]
    Q3 -->|No| SONNET
```

#### Tier Comparison and Operational Watchouts

| Model Tier | Best-Fit Workloads | When NOT to Use | Key Pricing / Operational Watchout |
|---|---|---|---|
| **`claude-haiku-5-5`** | High-throughput classification, routing, extraction, and low-latency User Interfaces (`UIs`) | Prompts exceeding `100K` tokens or deep multi-hop architecture synthesis | Hits a **`5x` input price cliff above `100K` tokens**; cache read is `0.1x` |
| **`claude-sonnet-5-5`** | Balanced default for coding, tool-using agents, and production Retrieval-Augmented Generation (`RAG`) | Ultra-simple routing where Haiku (`<=100K`) meets accuracy at lower cost | Best cost-to-quality ratio for general agent loops; **`0.05x`** cache read multiplier |
| **`claude-opus-5-5`** | Complex multi-step reasoning, architecture synthesis, and hard edge cases | High-volume classification where latency and per-token cost dominate | Higher per-token cost and latency; test `effort="medium"` or `"high"` before `"max"` |
| **`claude-fable-5-2`** | Flagship frontier model for demanding reasoning, coding, science, finance, and long-horizon agentic tasks (`1M` context, `128,000` (`128K`) max output shared across thinking + text tokens, adaptive thinking always on defaulting to `"high"` effort) | Ultra-simple, latency-sensitive routing where Haiku 5.5 (`<=100K`) meets accuracy at a fraction of the cost (`$8.00 / $40.00` per MTok) | Shares the `512`-token minimum cache floor with `5.5` models; **`0.025x`** cache read multiplier (`$0.20 / $8.00`) |

#### Release Planning, Lifecycle Stages, and Deprecations
Anthropic manages every released model snapshot through **four lifecycle stages**:
1. **`Active`:** Current, recommended production model with full support.
2. **`Legacy`:** Superseded by a newer release; still callable, but no longer recommended for new workloads.
3. **`Deprecated`:** Scheduled for shutdown with at least a **60-day deprecation notice** before removal.
4. **`Retired`:** Permanently shut down—any API request targeting a retired model ID fails with **`404 not_found_error`**.

- **Pin exact dated model IDs in production:** Never deploy floating aliases in production services; dated IDs prevent silent behavior shifts in tool calling, formatting, or refusal boundaries.
- **Track retirement dates and cloud-provider schedules:** For example, on Anthropic's first-party API, **`claude-sonnet-4-5-20250929` retired on `2026-11-30`**, and **`claude-opus-4-5-20251101` is deprecated and retires on `2027-01-22`**. Note that **Amazon Bedrock and Google Cloud Vertex AI** maintain independent lifecycle and retirement schedules for hosted Claude models, so always verify dates against your active deployment platform.
- **Regression-gated model cutover:** Before switching a production service to a newer model (such as `opus-4-5` to `opus-5-5` or `sonnet-5-5`), run your golden evaluation suite first. Verify accuracy, structured output adherence, and latency Service Level Agreements (`SLAs`). Also check parameter compatibility by replacing `budget_tokens` with `adaptive` thinking and removing any `temperature`, `top_p`, or `top_k`.
- **Tuning `effort` against `p95` latency:** When tuning reasoning depth, **step `output_config.effort` upward (`low` -> `medium` -> `high`) on your golden eval set**. Stop at the lowest setting that meets your accuracy bar and keeps 95th-percentile (`p95`) latency within your SLA. Do not default to `"max"` or a higher-cost tier.

*References: [Models Overview](https://platform.claude.com/docs/en/models/overview) · [Model Deprecations](https://platform.claude.com/docs/en/about-claude/models/model-deprecations) · [Pricing & Tier Cliffs](https://platform.claude.com/docs/en/models-and-pricing/pricing)*

---

### 4.3 Cost Diagnosis and Layered Prompt Caching

#### How Prompt Caching Works
Prompt caching hashes an **exact byte-for-byte prefix** in the fixed order **`Tools -> System -> Messages`** up to each `cache_control` breakpoint:
- **⏱️ TTL window:** Matches repeat requests within **5 minutes** (default) or **1 hour** (optional).
- **⚡ Compute skipped:** On a hit, Claude skips recomputing the Key-Value (`KV`) cache.
- **💰 Cached input rate:** **`0.05x`** on Sonnet 5.5 / Opus 5.5, or **`0.1x`** on Haiku 5.5 / 4.x.

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    T["1. Tools (Static)"] --> S["2. System Prompt (Static)\n+ Breakpoint 1"]
    S --> M1["3. Shared Policy / Few-Shot\n(Periodic) + Breakpoint 2"]
    M1 --> M2["4. User Query\n(Per-Request - NO Breakpoint)"]
```

#### Exact Minimum Cacheable Token Floors and Multipliers (`v1.1` Reference)
Cumulative tokens from the start of the request up to a breakpoint must meet the model's minimum floor. If they fall below that floor, **caching silently does not activate**. You pay `1.0x` input with zero cache writes or hits.

| Model Family | Minimum Prefix Floor | Cache Read Multiplier | Cache Write Multiplier |
|---|---:|---|---|
| `claude-fable-5-2`, `opus-5-5`, `sonnet-5-5`, `haiku-5-5` | **`512` tokens** | `0.025x` (Fable 5.2) / `0.05x` (Sonnet/Opus 5.5) / `0.1x` (Haiku 5.5) | `1.25x` (5-min TTL) / `2.0x` (1-hr TTL) |
| `claude-sonnet-4-6`, `sonnet-4-8`, `sonnet-5` | **`1,024` tokens** | `0.1x` | `1.25x` (5-min TTL) / `2.0x` (1-hr TTL) |
| `claude-opus-4-7` | **`2,048` tokens** | `0.1x` | `1.25x` (5-min TTL) / `2.0x` (1-hr TTL) |
| `claude-opus-4-5`, `opus-4-6`, `haiku-4-5` | **`4,096` tokens** | `0.1x` | `1.25x` (5-min TTL) / `2.0x` (1-hr TTL) |

#### Cache-Aware Rate Limits and Parameter Invalidation
- **Cache-aware Input Tokens Per Minute (`ITPM`):** On Anthropic's API, cached read tokens (`cache_read_input_tokens`) do **not** count against your `ITPM` rate limit on `4.x`/`5.x` models—only uncached input tokens and `cache_creation_input_tokens` count. That means fixing a broken cache both cuts spend and unlocks higher throughput.
- **Parameter-driven cache invalidation:** Changing `output_config.effort`, toggling `citations` on or off, or switching `tool_choice` mid-session alters internal prefix framing and invalidates downstream cached blocks. Keep those settings constant across cached turns.

#### Single vs. Layered vs. Rolling Breakpoints (and Automatic Caching)
- **Single Breakpoint:** Place one `cache_control` at the end of your static `Tools + System` block when user turns are short and single-turn.
- **Layered Breakpoints:** Place Breakpoint 1 after `Tools + System` (changes rarely) and Breakpoint 2 after shared policy docs or few-shot examples (changes hourly/daily). Even if the policy doc updates, `Tools + System` remains a cache hit.
- **Rolling Multi-Turn Breakpoint:** In a 20-turn conversation, a static breakpoint after `System` alone still re-bills turns 1–19 at full `1.0x` input cost on turn 20 (quadratic cost growth). Advancing a single rolling `cache_control` breakpoint onto the latest stable turn keeps all prior turns warm at `0.05x`–`0.1x` while only the newest user message pays full price.
- **Top-Level Automatic Caching:** You can pass a top-level `cache_control={"type": "ephemeral"}` parameter on the request instead of moving block markers manually. Anthropic's API then automatically places and advances the cache breakpoint on the last cacheable block in multi-turn conversations. Keep explicit block-level `cache_control` breakpoints when you need deterministic layered separation between static `Tools + System` and periodic policy documents.

```python
# INVALID: placing cache_control on the dynamic user message yields a 0% cache hit rate
broken_cache_response = client.messages.create(
    model="claude-sonnet-5-5",
    max_tokens=512,
    tools=static_tools,
    system=[{"type": "text", "text": static_policy}],
    messages=[
        {
            "role": "user",
            # Every unique query changes the prefix before this breakpoint, forcing 100% cache writes
            "content": [{"type": "text", "text": dynamic_user_query, "cache_control": {"type": "ephemeral"}}],
        }
    ],
)

# VALID: layer Tools -> System -> Messages breakpoints before dynamic user input
layered_cache_response = client.messages.create(
    model="claude-sonnet-5-5",
    max_tokens=512,
    # Breakpoint 1 marks the static tool schema prefix (hashed first in Tools -> System -> Messages order)
    tools=[*static_tools[:-1], {**static_tools[-1], "cache_control": {"type": "ephemeral"}}],
    # Breakpoint 2 isolates periodic policy text so tool schemas stay cached even when policy updates
    system=[{"type": "text", "text": static_policy, "cache_control": {"type": "ephemeral"}}],
    # Leave per-request user queries uncached so the static prefix hits at 0.05x input cost
    messages=[{"role": "user", "content": dynamic_user_query}],
)
```

**Why valid is better:** Prompt caching hashes byte-for-byte from `Tools -> System -> Messages`. Placing breakpoints after static `tools` and `system` blocks achieves high cache hit rates. In contrast, placing a breakpoint after the dynamic user query forces a `0%` cache hit rate on every unique request.

#### `5m` (`1.25x`) vs. `1h` (`2.0x`) TTL Break-Even Guidance
Choosing the default **5-minute (`5m`) TTL (`1.25x` write multiplier)** versus the **1-hour (`1h`) TTL (`2.0x` write multiplier)** depends on request cadence:
- **Use `5m` (`1.25x`)** for active, high-frequency traffic where requests arrive at least once every few minutes. Each cache hit refreshes the `5m` window. The lower `1.25x` write surcharge breaks even on the **first warm read (2nd request total)** (`1.25x + 0.10x = 1.35x < 2.00x`).
- **Use `1h` (`2.0x`)** when requests arrive at sparse intervals between 5 and 60 minutes apart. Good examples include low-traffic internal tools, scheduled batch stages, or agent tool calls taking **6 to 9 minutes** to return. Those gaps would expire a `5m` cache before every next turn. Paying `2.0x` once per hour is cheaper than letting a `5m` cache expire and repeatedly paying `1.25x` cold writes (`2 * 1.25x = 2.5x` after only two expirations).
- **Quick steady-state sanity check:** Consider a `20,000`-token prefix receiving `1,000` steady requests per hour (never more than a few seconds apart). At `1.25x` write and `0.1x` read, `1` request writes at `1.25x` and `999` read at `0.1x`. The average prefix cost settles near `0.1x`, which is roughly a **`90%` cost reduction**.

#### Worked Numerical Cost-Optimization Trace (`claude-sonnet-5-5`, `1,760` Input Tokens/Request)
Suppose each request sends `350` static tool tokens, `450` static system tokens, `900` periodic policy-doc tokens, and `60` per-request user-query tokens. Assume `1,000` steady-state calls arrive within the 5-minute TTL (`1` cold write and `999` warm reads):

| Strategy | Breakpoint Placement | Cached Tokens Hit / Call | Effective Input Cost Units / Call (Steady State) | 1,000-Call Total (Including Cold Write) | Relative Spend |
|---|---|---:|---:|---:|---|
| **1. Misplaced Single Breakpoint** | After `user_question` (`per_request`) | `0` (unique prefix every call) | `1,760 * 1.0 = 1,760.0` | `1,760,000` | `100%` (Baseline) |
| **2. Layered Breakpoints** | After `system` (`800` tokens) + after `policy` (`1,700` total) | `1,700` at `0.05x` | `(1,700 * 0.05) + 60 = 145.0` | `2,185 + (999 * 145) = 147,040` | **`8.4%`** (`91.6%` saved) |
| **3. Rolling Multi-Turn Breakpoint** | Advance breakpoint onto latest stable turn as history grows | Prior turns stay cached at `0.05x` | Only newest turn pays `1.0x` / `1.25x` | Eliminates `O(N^2)` history re-billing | Prevents quadratic re-billing |
| **4. Layered Cache + Batch API (`0.5x`)** | Same layered breakpoints submitted via Message Batches API | `1,700` cached + `50%` batch discount | `145.0 * 0.5 = 72.5` | `~73,520` | **`4.2%`** (`95.8%` saved) |

Pair caching with explicit **token budgets** (`max_tokens` sized to expected output, plus `output_config={"effort": "low"}` for simple routing) so runaway verbosity never erodes input savings.

*References: [Prompt Caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) · [Pricing](https://platform.claude.com/docs/en/models-and-pricing/pricing)*

---

### 4.4 Cost Attribution and Latency Measurement

#### Cost Attribution by Tenant, Feature, and Workspace Key
In production multi-tenant systems, aggregate monthly bills hide which workflow or customer is driving spend. Attribute cost at the request level by logging `response.usage` counters (`input_tokens`, `output_tokens`, `cache_creation_input_tokens`, `cache_read_input_tokens`) alongside application metadata (`tenant_id`, `feature`, `model`, and `is_batch`), or by isolating environments and teams behind separate Anthropic **workspace API keys**.

When computing attributed United States Dollar (`USD`) spend per request, apply the exact multiplier for each token bucket rather than multiplying total input tokens by the base rate:
- **Uncached input:** `input_tokens * base_input_rate` (watch for the `5x` cliff on `claude-haiku-5-5` above `100K` tokens).
- **Cache write:** `cache_creation_input_tokens * base_input_rate * (1.25 for 5m TTL or 2.0 for 1h TTL)`.
- **Cache read:** `cache_read_input_tokens * base_input_rate * (0.05 on Sonnet/Opus 5.5, 0.10 on Haiku 5.5 / 4.x)`.
- **Batch discount:** Multiply the entire request cost (input + cache + output) by `0.50` when executed via the Message Batches API.

#### 3-Step Cost Spike Diagnostic Workflow
When a tenant or feature bill spikes unexpectedly, inspect `response.usage` counters in this exact order to isolate the root cause:
1. **Check for uncached input (`input_tokens` vs. `cache_read_input_tokens`):** If `input_tokens` dominates and `cache_read_input_tokens` is `0` (or tiny), your cache is not activating. Verify `Tools -> System -> Messages` ordering and check that the prefix meets the model's minimum token floor. Also check whether `claude-haiku-5-5` crossed the `100K` `5x` price cliff.
2. **Check for cache-write churn (`cache_creation_input_tokens`):** If `cache_creation_input_tokens` stays high relative to `cache_read_input_tokens`, something is invalidating or expiring the prefix. Look for dynamic text before breakpoints or mid-session changes to `output_config.effort`, `citations`, or `tool_choice`. Also check whether a `5m` TTL is expiring on sparse traffic, and switch to `1h` TTL if so.
3. **Check for output and thinking bloat (`output_tokens`):** Output tokens (including adaptive thinking tokens) cost ~3x–5x input tokens. High `output_tokens` often dominates total spend even when input caching works. For example, consider an extraction endpoint averaging `1,200` input tokens and `2,800` output tokens (mostly thinking) at `5x` output pricing. Output accounts for `~92%` of its cost (`(2800 * 5) / (1200 + 2800 * 5) = 92.1%`). In that case, **lower `output_config.effort`** and return concise **structured output without prose explanations** (and do not recommend the asynchronous Batch API if a human is waiting interactively).

#### Latency Measurement: TTFT vs. Total Latency Benchmarking
Averages over a single non-streaming call conflate network overhead, prompt prefill time, and output generation length. Always benchmark two distinct metrics using streaming (`client.messages.stream`):
1. **Time To First Token (`TTFT`):** Elapsed time from request dispatch (`t0 = time.perf_counter()`) to the first `content_block_delta` event. `TTFT` reflects prompt size, cache hit vs. miss (cache hits skip KV prefill), and `output_config.effort` thinking overhead.
2. **Total End-to-End Latency:** Elapsed time from `t0` to `message_stop`. Total latency is dominated by `output_tokens` generated (including thinking tokens) and `max_tokens` bounds.

Run at least 20–30 warm requests per configuration. Report `p50` and `p95` separately for cache-miss cold calls versus cache-hit warm calls. That lets you verify whether switching from `"high"` to `"low"` effort or enabling layered caching meets your interactive SLA.

```python
import time

start_time = time.perf_counter()
with client.messages.stream(model="claude-sonnet-5-5", max_tokens=512, messages=messages) as stream:
    # Measure TTFT at the first emitted delta to separate prefill/thinking overhead from generation length
    ttft_seconds = next((time.perf_counter() - start_time for _ in stream.text_stream), None)
    # Collect final usage counters after the stream closes to verify cache hits
    final_message = stream.get_final_message()
print(f"TTFT={ttft_seconds:.3f}s, cache_read={final_message.usage.cache_read_input_tokens}")
```

> **Exam Perspective:** When a scenario describes a sudden cost spike, inspect `response.usage` in order: `input_tokens` (cache miss or Haiku `100K` cliff), `cache_creation_input_tokens` (prefix churn or short `5m` TTL), then `output_tokens` (high `effort` thinking bloat).

---

## 5. Progressive Worked Examples (Python 3.12+)

Having covered the core mechanics of thinking budgets, tier cliffs, and cache prefixes, let us put them into practice—starting with a minimal `claude-sonnet-5-5` classification call and scaling up to layered caching and `0.5x` batching.

### 5.1 Hello World: Adaptive Thinking and Effort Configuration

This minimal example configures `claude-sonnet-5-5` with adaptive thinking and low effort for a latency-sensitive classification call, avoiding the deprecated `budget_tokens` parameter.

```python
import anthropic


def classify_ticket(ticket_text: str) -> str:
    """Classify a support ticket using adaptive thinking at low effort."""
    client = anthropic.Anthropic()  # Reads ANTHROPIC_API_KEY from env
    response = client.messages.create(
        model="claude-sonnet-5-5",
        max_tokens=128,  # Tight cap keeps single-word classification fast and inexpensive
        thinking={"type": "adaptive"},  # Let Claude 5.5 skip deep reasoning when unnecessary
        output_config={"effort": "low"},  # Minimize TTFT and thinking-token billing for routing
        system="Classify the ticket as 'billing', 'technical', or 'other'. Reply with one word.",
        messages=[{"role": "user", "content": ticket_text}],
    )
    # Extract the first text block (adaptive thinking may emit a thinking block before text)
    for block in response.content:
        if block.type == "text":
            return block.text.strip()
    raise RuntimeError("No text block returned in response.")
```

✅ **Why this works & edge cases:**
- `thinking={"type": "adaptive"}` lets Claude `5.5` decide whether any internal thinking is needed; `effort="low"` keeps TTFT low.
- Iterating over `response.content` and checking `block.type == "text"` is essential because adaptive thinking may emit a `thinking` block before the `text` block—blindly indexing `response.content[0].text` can fail.

### 5.2 Production Pattern: Validating Layered and Rolling Cache Breakpoints

Before deploying a prompt pipeline, validate breakpoint ordering and model token floors locally so you never ship a silent `0%` cache-hit bug. The repository's `cert_diagnostics.py` helper models this exact check:

```python
from cert_diagnostics import CacheBlock, validate_cache_breakpoints

blocks = [
    # Static prefix: tools (350) + system (450) = 800 tokens, exceeding Sonnet 5.5's 512-token floor
    CacheBlock("tools", "crm_tools", 350, "static", has_breakpoint=False),
    CacheBlock("system", "core_instructions", 450, "static", has_breakpoint=True),
    # Second breakpoint caches periodic policy separately so policy edits do not bust tools+system
    CacheBlock("messages", "customer_policy", 900, "periodic", has_breakpoint=True),
    # Per-request user input stays uncached at the tail of the prefix
    CacheBlock("messages", "user_question", 60, "per_request", has_breakpoint=False),
]
result = validate_cache_breakpoints(blocks, "claude-sonnet-5-5")
assert result.valid and result.effective_cached_tokens == 1700
```

In a live Messages API call, you apply `cache_control={"type": "ephemeral"}` to the static system block and the periodic policy block, while leaving the trailing `user_question` uncached:

```python
import anthropic


def query_with_layered_cache(policy_text: str, user_question: str) -> dict[str, int | str]:
    """Send a layered-cache request and return text plus cache usage telemetry."""
    client = anthropic.Anthropic()
    response = client.messages.create(
        model="claude-sonnet-5-5",
        max_tokens=512,
        output_config={"effort": "medium"},  # Keep constant across turns to avoid busting cache
        system=[
            {
                "type": "text",
                "text": "You are a policy analyst. Answer strictly from the policy document.",
                "cache_control": {"type": "ephemeral"},  # Breakpoint 1: static system instructions
            }
        ],
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": f"<policy>{policy_text}</policy>",
                        "cache_control": {"type": "ephemeral"},  # Breakpoint 2: periodic policy doc
                    },
                    {
                        "type": "text",
                        "text": f"<question>{user_question}</question>",  # Uncached per-request query
                    },
                ],
            }
        ],
    )
    answer = next(block.text for block in response.content if block.type == "text")
    return {
        "answer": answer,
        # Default to 0 because usage cache fields may be None when caching does not activate
        "cache_creation_input_tokens": response.usage.cache_creation_input_tokens or 0,
        "cache_read_input_tokens": response.usage.cache_read_input_tokens or 0,
    }
```

#### Sample Cache Write vs. Cache Read `usage` Responses

Compare `response.usage` across Turn 1 (cold cache write) and Turn 2 (warm cache hit) for the exact same `Tools -> System -> Messages` prefix:

```json
// Turn 1 (Cache Write): cache_creation_input_tokens > 0, cache_read_input_tokens == 0
{
  "stop_reason": "end_turn",
  "usage": {
    "input_tokens": 60,
    "cache_creation_input_tokens": 1350,
    "cache_read_input_tokens": 0,
    "output_tokens": 88
  }
}

// Turn 2 (Cache Hit): cache_creation_input_tokens == 0, cache_read_input_tokens == 1350 (0.05x on Sonnet 5.5)
{
  "stop_reason": "end_turn",
  "usage": {
    "input_tokens": 64,
    "cache_creation_input_tokens": 0,
    "cache_read_input_tokens": 1350,
    "output_tokens": 79
  }
}
```

**What to check when parsing `usage`:** Sum `input_tokens`, `cache_creation_input_tokens`, and `cache_read_input_tokens` to find total prompt size. If both `cache_creation_input_tokens` and `cache_read_input_tokens` are `0`, check two things. Your prefix may be below the model's minimum token floor (`512` on `5.5`), or your breakpoint sits after changing user text.

⚠️ **Edge cases:**
- If `system` alone is under `512` tokens on `sonnet-5-5`, the first breakpoint will not activate unless `tools + system >= 512`. Combine `tools` and `system` or ensure the cumulative prefix before the first breakpoint meets the model's floor.
- For multi-turn chat, move the second `cache_control` marker onto the latest stable message block on each turn (maximum 4 `cache_control` breakpoints per request).

### 5.3 Batch Processing (`0.5x`) Stacked with Prompt Caching & TypeScript Parity

When a workload can tolerate a 24-hour asynchronous turnaround (for example, nightly document classification or bulk evaluation), submit requests via `client.messages.batches.create(...)` to get a **`50%` (`0.5x`) discount** on all input, cache, and output tokens. Including `cache_control={"type": "ephemeral"}` on the shared `system` prefix stacks prompt caching (`0.05x`–`0.1x` reads) with the `0.5x` batch discount, while `custom_id` supports per-tenant or per-feature cost attribution:

```python
import anthropic


def submit_cached_batch(policy_text: str, tickets: list[dict[str, str]]) -> str:
    """Submit a Message Batch that stacks 0.5x batch pricing with prompt caching."""
    client = anthropic.Anthropic()
    requests = [
        {
            # Encode tenant_id in custom_id so JSONL batch results support per-tenant cost attribution
            "custom_id": f"{item['tenant_id']}::{item['ticket_id']}",
            "params": {
                "model": "claude-sonnet-5-5",
                "max_tokens": 256,
                "thinking": {"type": "adaptive"},
                "output_config": {"effort": "low"},  # Keep thinking spend bounded across bulk items
                "system": [
                    {
                        "type": "text",
                        "text": f"Classify the ticket against this policy:\n{policy_text}",
                        # Stacks 0.05x cache reads on top of the 0.5x Batch API discount
                        "cache_control": {"type": "ephemeral"},
                    }
                ],
                "messages": [{"role": "user", "content": item["text"]}],
            },
        }
        for item in tickets
    ]
    batch = client.messages.batches.create(requests=requests)
    return batch.id
```

When polling `client.messages.batches.retrieve(batch_id)` until `processing_status == "ended"`, each line in the downloaded JSONL results file has a `custom_id` and a `result` envelope:

```json
{
  "custom_id": "tenant_a::ticket_101",
  "result": {
    "type": "succeeded",
    "message": {
      "stop_reason": "end_turn",
      "content": [{"type": "text", "text": "billing"}],
      "usage": {"input_tokens": 42, "cache_read_input_tokens": 1200, "output_tokens": 4}
    }
  }
}
```

Check `result.type == "succeeded"` (handling `"errored"`, `"canceled"`, or `"expired"` separately) and verify `message.stop_reason == "end_turn"` before attributing `message.usage` to `custom_id`.

For polyglot TypeScript services using `@anthropic-ai/sdk`, the exact same batch and adaptive-thinking structure applies:

```typescript
import Anthropic from "@anthropic-ai/sdk";

const client = new Anthropic();
const batch = await client.messages.batches.create({
  requests: [
    {
      // Encode tenant and ticket IDs for per-tenant cost attribution in batch JSONL output
      custom_id: "tenant_a::ticket_101",
      params: {
        model: "claude-sonnet-5-5",
        max_tokens: 256,
        thinking: { type: "adaptive" }, // Required on 4.7+ / 5.x instead of manual budget_tokens
        output_config: { effort: "low" }, // Bound thinking tokens for high-volume batch triage
        // Ephemeral cache breakpoint stacks prompt caching with the 0.5x Batch API discount
        system: [{ type: "text", text: policyText, cache_control: { type: "ephemeral" } }],
        messages: [{ role: "user", content: ticketText }],
      },
    },
  ],
});
```

---

## 6. Decision Frameworks & Constraint-Flip Scenarios

When an exam question asks you to pick a model tier or cut API spend, identify the **binding constraint** first. Look for limits such as a 3-second Service Level Agreement (`SLA`) or a `100K`-token prompt length before choosing an optimization.

### 6.1 Quick Selection Matrix

| Scenario Requirement | Primary Choice | Why |
|---|---|---|
| Synchronous, `<100K` tokens, simple routing/extraction | `claude-haiku-5-5` + `effort="low"` | Lowest cost and TTFT while staying below the `100K` price cliff |
| Synchronous, `>100K` tokens or multi-step agent loop | `claude-sonnet-5-5` + layered caching | Avoids Haiku's `5x` `>100K` cliff; `0.05x` cache read multiplier |
| Offline bulk processing (24h window acceptable) | Message Batches API (`0.5x`) + layered caching | Stacks `50%` batch discount on top of `90%–95%` cache savings |
| Hard architecture synthesis or failing Sonnet edge cases | `claude-opus-5-5` + `effort="high"` | Maximum reasoning depth; keep `max_tokens` bounded |

### 6.2 Constraint-Flip Scenarios: How Latency SLAs, Volume, or Model Retirements Flip the Choice

- **Flip 1 (Latency SLA vs. Cost):** An overnight batch summarization pipeline (`0.5x` Batch API) is promoted to a synchronous user-facing endpoint with a 3-second SLA.
  - 🎯 *Decision:* Drop the asynchronous Batch API immediately; keep **layered prompt caching + `output_config={"effort": "low"}`** on `claude-haiku-5-5` (if `<=100K` tokens) or `claude-sonnet-5-5` (if `>100K` tokens).
- **Flip 2 (Model Retirement):** Your production service is pinned to `claude-opus-4-5-20251101` (retiring `2027-01-22`).
  - 🎯 *Decision:* Do **not** swap the model ID blindly in production. Run your golden evaluation suite against `claude-opus-5-5` and `claude-sonnet-5-5`, migrate any `thinking.budget_tokens` config to `thinking={"type": "adaptive"}` + `output_config.effort`, and verify that your prefix meets the `512`-token cache floor.
- **Flip 3 (Multi-Turn Growth):** A single-turn cached lookup evolves into a 20-turn coding assistant.
  - 🎯 *Decision:* Static `Tools + System` breakpoints alone will re-bill growing conversation history at `1.0x` on every turn. Add a **rolling breakpoint** on the latest stable turn (and pair with compaction or pruning if history approaches window limits).

---

## 7. Failure Modes & Troubleshooting

Once your implementation moves into testing and production, most Domain 5 debugging questions involve either a `400` error after a model upgrade or a prompt cache that silently reports zero hits. Use this table to trace each symptom to its exact cause.

| Symptom | Likely causes | Evidence to inspect | Correct diagnosis | Recommended fix | Exam trap |
|---|---|---|---|---|---|
| **HTTP `400` on `messages.create()` after upgrading to `5.5`** | Request still passes `thinking={"type": "enabled", "budget_tokens": ...}` | Request payload & `400` error message | `4.7+` and `5.x` reject manual `budget_tokens` | Switch to `thinking={"type": "adaptive"}` + `output_config={"effort": ...}` | Assuming `budget_tokens` is still valid on `5.x` |
| **HTTP `400 invalid_request_error` with `temperature`, `top_p`, or `top_k`** | Passing sampling parameters to a thinking request or a `4.7+`/`5.x` model | Request payload & `400 invalid_request_error` message | `temperature`, `top_p`, and `top_k` are incompatible with thinking modes and `4.7+`/`5.x` models | Remove `temperature`/`top_p`/`top_k`; steer reasoning with `output_config.effort` and structure with `output_config.format` / prompt constraints | Trying to set `temperature=0` on `claude-sonnet-5-5` or alongside `thinking` |
| **`cache_read_input_tokens` stays `0` despite `cache_control`** | Prefix under model's minimum floor (`512`/`1,024`/`2,048`/`4,096`), or breakpoint placed after per-request user text | `usage.cache_creation_input_tokens`, `usage.cache_read_input_tokens`, token count before breakpoint | Prefix either fails minimum floor or changes bytes every call | Reorder `Tools -> System -> Messages`, move breakpoint before user text, meet floor | Putting `cache_control` at the end of `messages` |
| **Sudden `5x` bill jump on `claude-haiku-5-5`** | Prompt length crossed `100K` input tokens | `usage.input_tokens` per request | Haiku `5.5` hits a `5x` pricing cliff above `100K` tokens | Prune/retrieve context under `100K` or switch to `claude-sonnet-5-5` | Thinking Haiku is always cheaper than Sonnet at any length |
| **Cache invalidates mid-conversation** | Toggling `output_config.effort`, `citations`, or `tool_choice` between turns | Request diffs across turns + `cache_creation_input_tokens` spikes | Parameter change altered prefix framing | Keep `effort`, `citations`, and `tool_choice` constant across cached turns | Blaming the 5-minute TTL when parameters changed |
| **Output varies slightly at `temperature=0` (non-thinking `4.5`/`4.6`)** | GPU floating-point non-associativity or MoE/batching tie-breakers | Repeated runs with identical payloads | `temperature=0` is not bitwise-deterministic | Add `output_config={"format": ...}` and code-level validation | Assuming `temperature=0` guarantees identical strings |
| **HTTP `400` or unexpected output truncation despite `200K`/`1M` window** | Setting `max_tokens` above the model's `128K` max output limit | `max_tokens` request value vs. model output cap | Confusing context window capacity (`200K`/`1M` input+output) with max output capacity (`128K`) | Keep `max_tokens <= 128_000` (and sized to actual expected output) | Assuming a `1M` context window allows `500K`-token single responses |
| **High spend & missed latency SLA on simple tasks** | Defaulting to `claude-opus-5-5` based on general benchmark reputation | Golden eval scores vs. TTFT and cost per 1K calls by tier | Selecting models solely by benchmark reputation rather than workload fit | Benchmark `claude-haiku-5-5` (`<=100K`) or `claude-sonnet-5-5` on your golden dataset first | Picking the flagship model when a faster tier passes the same eval |
| **Token bill spikes after fixing `stop_reason="max_tokens"`** | Raising `max_tokens` blindly without inspecting token usage | `usage.output_tokens`, `effort` setting, and prompt verbosity | Increasing `max_tokens` without investigating why the model rambled or over-thought | Inspect `usage` logs, lower `output_config.effort`, or enforce concise `output_config.format` schemas | Treating `max_tokens` as a free fix instead of diagnosing output/thinking bloat |

---

## 8. What Candidates Commonly Confuse

Even after mastering individual API flags, exam scenarios often pair two similar-sounding controls or caching mechanisms as distractors. Use the comparisons below to separate look-alike concepts quickly under exam time pressure.

| Concept A | Concept B | Difference | How to identify in a scenario | Memory aid |
|---|---|---|---|---|
| **`thinking.budget_tokens`** | **`output_config.effort`** | `budget_tokens` is a hard token cap (`4.5`/`4.6` only; returns HTTP `400` on `4.7+`/`5.x`); `effort` steers adaptive thinking (`low` through `max`) | Scenario mentions `claude-sonnet-5-5` or `4.7+` returning `400` on thinking config | Modern `5.x` models require adaptive thinking with `effort`, whereas `budget_tokens` triggers HTTP `400`. |
| **`temperature` / `top_p` / `top_k`** | **`output_config.effort` & `output_config.format`** | Sampling knobs only work on non-thinking `4.5`/`4.6` requests and return `400 invalid_request_error` on thinking modes and `4.7+`/`5.x`; `effort` + `format`/prompt constraints steer modern models | Scenario migrates a `temperature=0` extraction call to `claude-sonnet-5-5` or enables thinking and hits `400` | Drop `temperature`/`top_p`/`top_k` on `4.7+`/`5.x` and thinking requests; use `effort` and `format` instead. |
| **Static Breakpoint** | **Rolling Breakpoint** | Static caches `Tools + System` once; rolling advances onto the latest stable turn in multi-turn chat | Scenario describes a 20-turn session whose input cost grows quadratically | Use static breakpoints for single-turn prompts, and add a rolling breakpoint for multi-turn conversations. |
| **`512` Cache Floor** | **`4,096` Cache Floor** | `512` applies to `5.2`/`5.5` models; `4,096` applies to `opus-4-5`, `opus-4-6`, and `haiku-4-5` (`1,024` for `sonnet-4-6`/`4-8`/`5`; `2,048` for `opus-4-7`) | Scenario gives an exact model ID and a `1,500`-token static prompt with `0` cache hits | Remember the four cache floors: `512` for `5.5`, `1,024` for Sonnet `4.6`/`5`, `2,048` for Opus `4.7`, and `4,096` for `4.5`. |
| **Batch API (`0.5x`)** | **Prompt Caching (`0.05x`–`0.1x`)** | Batch is async (up to 24h) for `50%` off; caching is sync/async prefix reuse for `90%–95%` off—and they stack | Scenario asks whether to use Batch or Caching for a 2-second SLA endpoint | The Batch API requires 24-hour latency tolerance, while prompt caching works in real time and stacks with Batch. |

---

## 9. Active Recall, Flashcards & Teach-Back Prompts

To lock in these distinctions before moving to hands-on labs, test yourself on the core numbers, failure modes, and model constraints below.

🧠 **Active Recall Check:** Try answering all prompts *before* checking the Answer Key below.

1. **Active Recall:** What are the exact four minimum cacheable token floors across Claude model families, and which models get a `0.05x` cache read multiplier instead of `0.1x`?
2. **Scenario Drill:** A team sends `135,000` input tokens per call to `claude-haiku-5-5` for document triage and wonders why their bill jumped dramatically compared to `80,000`-token calls. What happened, and what are the two fixes?
3. **Diagnostic Drill:** Your `claude-opus-4-7` service has a `1,600`-token static system prompt with `cache_control={"type": "ephemeral"}`, yet `cache_creation_input_tokens` and `cache_read_input_tokens` are both `0`. Why?
4. **Teach-Back Prompt:** Explain in 3–4 plain sentences why `temperature=0` (on non-thinking `4.5`/`4.6` models) does not guarantee bitwise-identical outputs, why `temperature`/`top_p`/`top_k` fail on `4.7+`/`5.x` models, and how an engineer should make downstream parsing reliable.

### Active Recall Answer Key

1. **Minimum floors:** `512` (`claude-fable-5-2`, `opus-5-5`, `sonnet-5-5`, `haiku-5-5`), `1,024` (`sonnet-4-6`, `sonnet-4-8`, `sonnet-5`), `2,048` (`opus-4-7`), `4,096` (`opus-4-5`, `opus-4-6`, `haiku-4-5`). **Read multiplier:** `0.05x` on `sonnet-5-5` and `opus-5-5`; `0.1x` on `haiku-5-5` and `4.x` models.
2. **Haiku 5.5 `>100K` cliff:** Crossing `100K` input tokens triggers a `5x` pricing cliff on `claude-haiku-5-5`. Fix by either trimming/retrieving context below `100K` tokens or evaluating `claude-sonnet-5-5`.
3. **Below floor:** `claude-opus-4-7` requires a **`2,048`-token** minimum prefix floor. A `1,600`-token prefix silently skips caching.
4. **Non-determinism & `4.7+`/`5.x` sampling rule:** On non-thinking `4.5`/`4.6` models, parallel GPU floating-point reductions are non-associative, and dynamic batching or MoE routing can flip near-tie token probabilities even at `temperature=0`. On `4.7+`/`5.x` models and any thinking-enabled request, `temperature`, `top_p`, and `top_k` are rejected with `400 invalid_request_error`. In all cases, enforce structural reliability with `output_config={"format": ...}`, `output_config.effort`, and code-level schema validation.

---

## 10. Mastery Checklist & Remediation

Once you can answer those prompts without peeking, cement each calculation in code using the Domain 5 notebook and verify every skill on the checklist below.

### 10.1 Hands-On Labs: Adaptive Thinking, Cache Breakpoints, and Batch Cost Exercises

Practice every Domain 5 calculation and guard offline (zero API spend) or with an optional live check in the Domain 5 notebook:

| Lab Exercise | Notebook Link | Prerequisites | Expected Outcomes |
|---|---|---|---|
| **Adaptive Thinking & Prefill Guard** | [D5-Model-Selection-and-Optimization-Practice.ipynb](../Notebooks/D5-Model-Selection-and-Optimization-Practice.ipynb) (Section 1) | Python 3.12+, `cert_diagnostics.py` | Validate `thinking={"type": "adaptive"}` + `output_config.effort` and catch `budget_tokens` / prefill `400` traps |
| **Tier Router & `Haiku 5.5` `>100K` Cliff** | [D5-Model-Selection-and-Optimization-Practice.ipynb](../Notebooks/D5-Model-Selection-and-Optimization-Practice.ipynb) (Section 2) | Section 4.2 tier rules | Route workloads across `claude-haiku-5-5`, `claude-sonnet-5-5`, and `claude-opus-5-5` while enforcing the `>100K` cliff |
| **Layered & Rolling Cache Breakpoints** | [D5-Model-Selection-and-Optimization-Practice.ipynb](../Notebooks/D5-Model-Selection-and-Optimization-Practice.ipynb) (Section 3) | Section 4.3 floors (`512`/`1,024`/`2,048`/`4,096`) | Verify `Tools -> System -> Messages` ordering, model floors, and optional live `usage` cache counters |
| **Batch `0.5x` + Cache Cost Attribution & TTFT Lab** | [D5-Model-Selection-and-Optimization-Practice.ipynb](../Notebooks/D5-Model-Selection-and-Optimization-Practice.ipynb) (Sections 4–5) | Python `unittest` stdlib | Pass all `unittest` checks for per-tenant `usage` cost attribution (`0.5x` + `0.05x`/`0.1x`) and TTFT/total latency simulation |

### 10.2 Mastery Checklist

- [ ] I configure `thinking={"type": "adaptive"}` and `output_config={"effort": ...}` on `4.7+`/`5.x` models and know manual `budget_tokens` returns HTTP `400` *(if missed, review [Section 4.1](#41-generation-mechanics-and-model-options))*.
- [ ] I know why `temperature=0` (on non-thinking `4.5`/`4.6` models) is not bitwise-deterministic. I know why `temperature`, `top_p`, and `top_k` return `400 invalid_request_error` on thinking modes and `4.7+`/`5.x` models. I can use `output_config.effort`, `output_config.format`, `max_tokens` (`128K` cap), and `client.messages.count_tokens()` *(if missed, review [Section 4.1](#41-generation-mechanics-and-model-options))*.
- [ ] I select model tiers using workload, latency SLA, and the `Haiku 5.5` `>100K` `5x` price cliff. I manage the 4 lifecycle stages (`Active -> Legacy -> Deprecated -> Retired`) with dated IDs and golden evals *(if missed, review [Section 4.2](#42-model-tier-selection-and-release-planning))*.
- [ ] I place cache breakpoints in `Tools -> System -> Messages` order and use rolling breakpoints for multi-turn chat. I know all four floors (`512`, `1,024`, `2,048`, `4,096`) and stack caching with the Batch API *(if missed, review [Section 4.3](#43-cost-diagnosis-and-layered-prompt-caching))*.
- [ ] I attribute token spend by `tenant_id`/`feature`/workspace key and benchmark `TTFT` separately from total latency *(if missed, review [Section 4.4](#44-cost-attribution-and-latency-measurement))*.

---

## 11. Sources & Version Notes

*Verified `2026-12-01` against `CCDV-F` `v1.1` and `RESEARCH/SOURCE-LEDGER.md`.*

- **Official requirement (`CCDV-F` `v1.1`):** Exam Blueprint (`Exam-Blueprint.md`) — 12% weight, 3 named skills (`Generation Mechanics and Model Options`, `Model Tier Selection and Release Planning`, `Cost Diagnosis and Optimization`). Official Anthropic Academy certification portal: [https://academy.claude.com](https://academy.claude.com).
- **Officially documented behavior:**
  - Models overview & 1M context: [https://platform.claude.com/docs/en/models/overview](https://platform.claude.com/docs/en/models/overview)
  - Model deprecations (`claude-sonnet-4-5` retired `2026-11-30`; `claude-opus-4-5` retires `2027-01-22`): [https://platform.claude.com/docs/en/about-claude/models/model-deprecations](https://platform.claude.com/docs/en/about-claude/models/model-deprecations)
  - Pricing & `Haiku 5.5` `>100K` tier cliff: [https://platform.claude.com/docs/en/models-and-pricing/pricing](https://platform.claude.com/docs/en/models-and-pricing/pricing)
  - Adaptive thinking & `output_config.effort`: [https://platform.claude.com/docs/en/build-with-claude/thinking](https://platform.claude.com/docs/en/build-with-claude/thinking)
  - Prompt caching floors, multipliers, & cache-aware ITPM: [https://platform.claude.com/docs/en/build-with-claude/prompt-caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching)
  - Message Batches API (`0.5x` discount): [https://platform.claude.com/docs/en/build-with-claude/batch-processing](https://platform.claude.com/docs/en/build-with-claude/batch-processing)
- **Engineering best practice:** Pinning dated model IDs, regression-gated cutovers, and local breakpoint validation (`cert_diagnostics.py`).
