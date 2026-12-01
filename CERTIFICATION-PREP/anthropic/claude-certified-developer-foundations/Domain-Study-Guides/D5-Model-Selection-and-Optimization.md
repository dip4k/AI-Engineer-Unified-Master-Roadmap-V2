# 💰 Domain 5: Model Selection and Optimization (`12%`)

🎯 **Blueprint Target:** ~7 of 60 scored items (`CCDV-F` `v1.1`) · 🔑 **Named Skills (`v1.1`):** `Generation Mechanics and Model Options`, `Model Tier Selection and Release Planning`, `Cost Diagnosis and Optimization` · 📚 **Core Modules:** [M01](../../../../01-LLM-FOUNDATIONS/README.md), [M03](../../../../03-CONTEXT-ENGINEERING/README.md), [M07](../../../../07-EVALUATION-ENGINEERING/README.md), [M10](../../../../10-COST-LATENCY-AND-SCALE/README.md)

---

## 1. Exam Scope & Objective Coverage Map

Domain 5 accounts for **12%** of scored items on the Claude Certified Developer – Foundations (`CCDV-F` `v1.1`) exam. Every question in this domain tests whether you can reason quantitatively about token economics, generation parameters, model tier trade-offs, and lifecycle cutovers rather than guessing by rule of thumb.

| Official Named Skill (`v1.1`) | Guide Sections | Scenario Practice | Artifact Diagnostics | Question Bank |
|---|---|---|---|---|
| **Generation Mechanics and Model Options** | [Section 3](#3-core-mental-model), [Section 4.1](#41-generation-mechanics-and-model-options), [Section 5.1](#51-hello-world-adaptive-thinking-and-effort-configuration) | [Scenarios.md](../Scenario-Bank/Scenarios.md) | [Diagnostics.md](../Artifact-Diagnostics/Diagnostics.md) | [Questions.md](../Question-Bank/Questions.md) |
| **Model Tier Selection and Release Planning** | [Section 4.2](#42-model-tier-selection-and-release-planning), [Section 6](#6-decision-frameworks--constraint-flip-scenarios) | [Scenarios.md](../Scenario-Bank/Scenarios.md) | [Diagnostics.md](../Artifact-Diagnostics/Diagnostics.md) | [Questions.md](../Question-Bank/Questions.md) |
| **Cost Diagnosis and Optimization** | [Section 4.3](#43-cost-diagnosis-and-layered-prompt-caching), [Section 5.2](#52-production-pattern-validating-layered-and-rolling-cache-breakpoints), [Section 7](#7-failure-modes--troubleshooting) | [Scenarios.md](../Scenario-Bank/Scenarios.md) | [Diagnostics.md](../Artifact-Diagnostics/Diagnostics.md) | [Questions.md](../Question-Bank/Questions.md) |

---

## 2. Prerequisites

Before studying Domain 5, you should be comfortable with:
- Basic Messages Application Programming Interface (`API`) request/response structure (`model`, `system`, `messages`, `tools`, `max_tokens`, and `usage` counters).
- Reading token-based billing tables (input tokens, output tokens, and cache read/write multipliers).
- Running a simple evaluation script with Python 3.12+ and the `anthropic` Software Development Kit (`SDK`, `>=2.14.0`).

---

## 3. Core Mental Model

Every Claude API call is governed by three coupled levers: **how many tokens enter the window**, **how deeply the model reasons per token**, and **which tier prices those tokens**. Optimizing one lever in isolation often backfires—for example, switching to a cheaper model tier (`claude-haiku-5-5`) while sending `140K` input tokens triggers a `5x` pricing cliff, and turning on adaptive thinking without bounding `effort` or `max_tokens` inflates latency and output spend.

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

### 4.1 Generation Mechanics and Model Options

#### What It Is and Why It Exists
Generation mechanics govern how Claude tokenizes input, samples the next token, allocates internal reasoning steps, and bounds output length. Understanding these mechanics lets you explain *why* an output varied, *why* latency spiked, or *why* an API call failed with Hypertext Transfer Protocol (`HTTP`) `400`.

#### Tokens and Context Windows (`200K` vs. `1M`)
Claude models process text in subword **tokens** (roughly 3.5–4 characters per token in English, though code, JSON, and non-English text tokenize more densely). Standard deployments use a **`200K`-token** context window, while extended-context configurations support **`1M` tokens**.

A larger context window does **not** make extra tokens free or harmless. Stuffing unneeded history into a `1M` window increases Time To First Token (`TTFT`), raises per-turn input cost, and dilutes attention over critical instructions. Use `1M` windows when the task genuinely requires cross-document synthesis over large payloads, and prune or cache aggressively otherwise.

#### Sampling and Non-Determinism (`temperature`, `top_p`, `top_k`)
- **`temperature` (`0.0` to `1.0`):** Scales logit sharpness before softmax. Lower values (`0.0`–`0.2`) concentrate probability mass on the highest-scoring tokens for extraction and classification; higher values (`0.7`–`1.0`) increase lexical diversity for brainstorming.
- **`top_p` (nucleus sampling) and `top_k`:** `top_p` restricts sampling to the smallest token set whose cumulative probability reaches `p`; `top_k` caps candidates to the top `k` tokens. Adjust **either** `temperature` **or** `top_p`—avoid tuning both simultaneously unless you have a measured eval reason.
- **Why `temperature=0` Still Has Variance:** Setting `temperature=0` selects the highest-probability token at each step, but **it does not guarantee bitwise determinism**. Parallel Graphics Processing Unit (`GPU`) floating-point reductions are non-associative, and dynamic request batching or Mixture-of-Experts (`MoE`) routing can flip near-tie logits across runs.
  - **When to use `temperature=0`:** Structured extraction, classification, and regression evaluations where you want minimal variance.
  - **When NOT to rely on `temperature=0` alone:** Downstream code that requires strict JSON schema compliance. Always pair `temperature=0` with `output_config={"format": ...}` and code-level validation.

#### Adaptive Thinking and Effort (`4.7+` / `5.x`)
Older Claude models (`4.5`, `4.6`) accepted a manual `thinking={"type": "enabled", "budget_tokens": N}` parameter. On modern Claude models (`claude-fable-5-2`, `claude-opus-5-5`, `claude-sonnet-5-5`, `claude-haiku-5-5`, `4.7`, and `4.8`), **manual `budget_tokens` is rejected with HTTP `400`**.

Instead, enable **`thinking={"type": "adaptive"}`** and steer reasoning depth with **`output_config={"effort": "low" | "medium" | "high" | "max"}`**:
- **Mechanism:** Claude dynamically decides whether and how much to think based on prompt complexity, capped by your `effort` setting (`opus-5-5` and `haiku-5-5` default to `"medium"`).
- **Trade-offs:** `"low"` minimizes TTFT and output token spend for classification or routing; `"high"` or `"max"` improves multi-step code synthesis and edge-case debugging at the cost of higher latency and thinking-token billing.
- **Cache interaction:** Changing `output_config.effort` between turns alters prefix framing and invalidates downstream cached blocks—keep `effort` constant across a cached conversation.

---

### 4.2 Model Tier Selection and Release Planning

#### What It Is and Why It Exists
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
| **`claude-haiku-5-5`** | High-throughput classification, routing, extraction, and low-latency UIs | Prompts exceeding `100K` tokens or deep multi-hop architecture synthesis | Hits a **`5x` input price cliff above `100K` tokens**; cache read is `0.1x` |
| **`claude-sonnet-5-5`** | Balanced default for coding, tool-using agents, and production Retrieval-Augmented Generation (`RAG`) | Ultra-simple routing where Haiku (`<=100K`) meets accuracy at lower cost | Best cost-to-quality ratio for general agent loops; **`0.05x`** cache read multiplier |
| **`claude-opus-5-5`** | Complex multi-step reasoning, architecture synthesis, and hard edge cases | High-volume classification where latency and per-token cost dominate | Higher per-token cost and latency; test `effort="medium"` or `"high"` before `"max"` |
| **`claude-fable-5-2`** | Creative and long-form narrative synthesis workloads | Deterministic extraction or tight-latency tool routing | Shares the `512`-token minimum cache floor with `5.5` models |

#### Release Planning, Model Pinning, and Deprecations
- **Pin exact dated model IDs in production:** Never deploy floating aliases in production services; dated IDs prevent silent behavior shifts in tool calling, formatting, or refusal boundaries.
- **Track retirement dates actively:** For example, **`claude-sonnet-4-5-20250929` retired on `2026-11-30`**, and **`claude-opus-4-5-20251101` is deprecated and retires on `2027-01-22`**.
- **Regression-gated cutover:** Before switching a production service to a newer model (such as migrating `opus-4-5` to `opus-5-5` or `sonnet-5-5`), run your golden evaluation suite to verify accuracy, structured output adherence, `thinking` parameter compatibility (`budget_tokens` -> `adaptive`), and latency Service Level Agreements (`SLAs`).

---

### 4.3 Cost Diagnosis and Layered Prompt Caching

#### How Prompt Caching Works
Prompt caching hashes an **exact byte-for-byte prefix** in the fixed order **`Tools -> System -> Messages`** up to each `cache_control` breakpoint. When a subsequent request within the cache Time To Live (`TTL`, 5 minutes by default or 1 hour optional) matches that prefix byte-for-byte, Claude skips recomputing the Key-Value (`KV`) cache and bills cached input tokens at `0.05x` (Sonnet 5.5 / Opus 5.5) or `0.1x` (Haiku 5.5 / 4.x).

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
If the cumulative tokens from the start of the request up to a breakpoint fall below the model's minimum floor, **caching silently does not activate** (you pay `1.0x` input with zero cache writes or hits).

| Model Family | Minimum Prefix Floor | Cache Read Multiplier | Cache Write Multiplier |
|---|---:|---|---|
| `claude-fable-5-2`, `opus-5-5`, `sonnet-5-5`, `haiku-5-5` | **`512` tokens** | `0.05x` (Sonnet/Opus 5.5) / `0.1x` (Haiku 5.5) | `1.25x` (5-min TTL) / `2.0x` (1-hr TTL) |
| `claude-sonnet-4-6`, `sonnet-4-8`, `sonnet-5` | **`1,024` tokens** | `0.1x` | `1.25x` (5-min TTL) / `2.0x` (1-hr TTL) |
| `claude-opus-4-7` | **`2,048` tokens** | `0.1x` | `1.25x` (5-min TTL) / `2.0x` (1-hr TTL) |
| `claude-opus-4-5`, `opus-4-6`, `haiku-4-5` | **`4,096` tokens** | `0.1x` | `1.25x` (5-min TTL) / `2.0x` (1-hr TTL) |

#### Cache-Aware Rate Limits and Parameter Invalidation
- **Cache-aware Input Tokens Per Minute (`ITPM`):** On Anthropic's API, cached read tokens (`cache_read_input_tokens`) do **not** count against your `ITPM` rate limit on `4.x`/`5.x` models—only uncached input tokens and `cache_creation_input_tokens` count. That means fixing a broken cache both cuts spend and unlocks higher throughput.
- **Parameter-driven cache invalidation:** Changing `output_config.effort`, toggling `citations` on or off, or switching `tool_choice` mid-session alters internal prefix framing and invalidates downstream cached blocks. Keep those settings constant across cached turns.

#### Single vs. Layered vs. Rolling Breakpoints
- **Single Breakpoint:** Place one `cache_control` at the end of your static `Tools + System` block when user turns are short and single-turn.
- **Layered Breakpoints:** Place Breakpoint 1 after `Tools + System` (changes rarely) and Breakpoint 2 after shared policy docs or few-shot examples (changes hourly/daily). Even if the policy doc updates, `Tools + System` remains a cache hit.
- **Rolling Multi-Turn Breakpoint:** In a 20-turn conversation, a static breakpoint after `System` alone still re-bills turns 1–19 at full `1.0x` input cost on turn 20 (quadratic cost growth). Advancing a single rolling `cache_control` breakpoint onto the latest stable turn keeps all prior turns warm at `0.05x`–`0.1x` while only the newest user message pays full price.

#### Worked Numerical Cost-Optimization Trace (`claude-sonnet-5-5`, `1,760` Input Tokens/Request)
Suppose each request sends `350` tool tokens (static), `450` system tokens (static), `900` policy-doc tokens (periodic), and `60` user-query tokens (per-request) across `1,000` steady-state calls within the 5-minute TTL (`1` cold write + `999` warm reads):

| Strategy | Breakpoint Placement | Cached Tokens Hit / Call | Effective Input Cost Units / Call (Steady State) | 1,000-Call Total (Including Cold Write) | Relative Spend |
|---|---|---:|---:|---:|---|
| **1. Misplaced Single Breakpoint** | After `user_question` (`per_request`) | `0` (unique prefix every call) | `1,760 * 1.0 = 1,760.0` | `1,760,000` | `100%` (Baseline) |
| **2. Layered Breakpoints** | After `system` (`800` tokens) + after `policy` (`1,700` total) | `1,700` at `0.05x` | `(1,700 * 0.05) + 60 = 145.0` | `2,185 + (999 * 145) = 147,040` | **`8.4%`** (`91.6%` saved) |
| **3. Rolling Multi-Turn Breakpoint** | Advance breakpoint onto latest stable turn as history grows | Prior turns stay cached at `0.05x` | Only newest turn pays `1.0x` / `1.25x` | Eliminates `O(N^2)` history re-billing | Prevents quadratic re-billing |
| **4. Layered Cache + Batch API (`0.5x`)** | Same layered breakpoints submitted via Message Batches API | `1,700` cached + `50%` batch discount | `145.0 * 0.5 = 72.5` | `~73,520` | **`4.2%`** (`95.8%` saved) |

Pair caching with explicit **token budgets** (`max_tokens` sized to expected output, plus `output_config={"effort": "low"}` for simple routing) so runaway verbosity never erodes input savings.

---

## 5. Progressive Worked Examples (Python 3.12+)

### 5.1 Hello World: Adaptive Thinking and Effort Configuration

This minimal example configures `claude-sonnet-5-5` with adaptive thinking and low effort for a latency-sensitive classification call, avoiding the deprecated `budget_tokens` parameter.

```python
import anthropic


def classify_ticket(ticket_text: str) -> str:
    """Classify a support ticket using adaptive thinking at low effort."""
    client = anthropic.Anthropic()  # Reads ANTHROPIC_API_KEY from env
    response = client.messages.create(
        model="claude-sonnet-5-5",
        max_tokens=128,
        thinking={"type": "adaptive"},
        output_config={"effort": "low"},
        system="Classify the ticket as 'billing', 'technical', or 'other'. Reply with one word.",
        messages=[{"role": "user", "content": ticket_text}],
    )
    # Extract the first text block (skipping any thinking blocks)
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
    CacheBlock("tools", "crm_tools", 350, "static", has_breakpoint=False),
    CacheBlock("system", "core_instructions", 450, "static", has_breakpoint=True),
    CacheBlock("messages", "customer_policy", 900, "periodic", has_breakpoint=True),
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
        output_config={"effort": "medium"},
        system=[
            {
                "type": "text",
                "text": "You are a policy analyst. Answer strictly from the policy document.",
                "cache_control": {"type": "ephemeral"},
            }
        ],
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": f"<policy>{policy_text}</policy>",
                        "cache_control": {"type": "ephemeral"},
                    },
                    {
                        "type": "text",
                        "text": f"<question>{user_question}</question>",
                    },
                ],
            }
        ],
    )
    answer = next(b.text for b in response.content if b.type == "text")
    return {
        "answer": answer,
        "cache_creation_input_tokens": response.usage.cache_creation_input_tokens or 0,
        "cache_read_input_tokens": response.usage.cache_read_input_tokens or 0,
    }
```

⚠️ **Edge cases:**
- If `system` alone is under `512` tokens on `sonnet-5-5`, the first breakpoint will not activate unless `tools + system >= 512`. Combine `tools` and `system` or ensure the cumulative prefix before the first breakpoint meets the model's floor.
- For multi-turn chat, move the second `cache_control` marker onto the latest stable message block on each turn (maximum 4 `cache_control` breakpoints per request).

---

## 6. Decision Frameworks & Constraint-Flip Scenarios

When an exam question asks you to pick a model tier or cut API spend, identify the **binding constraint** first—such as a 3-second Service Level Agreement (`SLA`) or a `100K`-token prompt length—before choosing an optimization.

### 6.1 Quick Selection Matrix

| Scenario Requirement | Primary Choice | Why |
|---|---|---|
| Synchronous, `<100K` tokens, simple routing/extraction | `claude-haiku-5-5` + `effort="low"` | Lowest cost and TTFT while staying below the `100K` price cliff |
| Synchronous, `>100K` tokens or multi-step agent loop | `claude-sonnet-5-5` + layered caching | Avoids Haiku's `5x` `>100K` cliff; `0.05x` cache read multiplier |
| Offline bulk processing (24h window acceptable) | Message Batches API (`0.5x`) + layered caching | Stacks `50%` batch discount on top of `90%–95%` cache savings |
| Hard architecture synthesis or failing Sonnet edge cases | `claude-opus-5-5` + `effort="high"` | Maximum reasoning depth; keep `max_tokens` bounded |

### 6.2 Constraint-Flip Scenarios

- **Flip 1 (Latency SLA vs. Cost):** An overnight batch summarization pipeline (`0.5x` Batch API) is promoted to a synchronous user-facing endpoint with a 3-second SLA.
  - 🎯 *Decision:* Drop the asynchronous Batch API immediately; keep **layered prompt caching + `output_config={"effort": "low"}`** on `claude-haiku-5-5` (if `<=100K` tokens) or `claude-sonnet-5-5` (if `>100K` tokens).
- **Flip 2 (Model Retirement):** Your production service is pinned to `claude-opus-4-5-20251101` (retiring `2027-01-22`).
  - 🎯 *Decision:* Do **not** swap the model ID blindly in production. Run your golden evaluation suite against `claude-opus-5-5` and `claude-sonnet-5-5`, migrate any `thinking.budget_tokens` config to `thinking={"type": "adaptive"}` + `output_config.effort`, and verify that your prefix meets the `512`-token cache floor.
- **Flip 3 (Multi-Turn Growth):** A single-turn cached lookup evolves into a 20-turn coding assistant.
  - 🎯 *Decision:* Static `Tools + System` breakpoints alone will re-bill growing conversation history at `1.0x` on every turn. Add a **rolling breakpoint** on the latest stable turn (and pair with compaction or pruning if history approaches window limits).

---

## 7. Failure Modes & Troubleshooting

Most Domain 5 debugging questions involve either a `400` error after a model upgrade or a prompt cache that silently reports zero hits. Use this table to trace each symptom to its exact cause.

| Symptom | Likely causes | Evidence to inspect | Correct diagnosis | Recommended fix | Exam trap |
|---|---|---|---|---|---|
| **HTTP `400` on `messages.create()` after upgrading to `5.5`** | Request still passes `thinking={"type": "enabled", "budget_tokens": ...}` | Request payload & `400` error message | `4.7+` and `5.x` reject manual `budget_tokens` | Switch to `thinking={"type": "adaptive"}` + `output_config={"effort": ...}` | Assuming `budget_tokens` is still valid on `5.x` |
| **`cache_read_input_tokens` stays `0` despite `cache_control`** | Prefix under model's minimum floor (`512`/`1,024`/`2,048`/`4,096`), or breakpoint placed after per-request user text | `usage.cache_creation_input_tokens`, `usage.cache_read_input_tokens`, token count before breakpoint | Prefix either fails minimum floor or changes bytes every call | Reorder `Tools -> System -> Messages`, move breakpoint before user text, meet floor | Putting `cache_control` at the end of `messages` |
| **Sudden `5x` bill jump on `claude-haiku-5-5`** | Prompt length crossed `100K` input tokens | `usage.input_tokens` per request | Haiku `5.5` hits a `5x` pricing cliff above `100K` tokens | Prune/retrieve context under `100K` or switch to `claude-sonnet-5-5` | Thinking Haiku is always cheaper than Sonnet at any length |
| **Cache invalidates mid-conversation** | Toggling `output_config.effort`, `citations`, or `tool_choice` between turns | Request diffs across turns + `cache_creation_input_tokens` spikes | Parameter change altered prefix framing | Keep `effort`, `citations`, and `tool_choice` constant across cached turns | Blaming the 5-minute TTL when parameters changed |
| **Output varies slightly at `temperature=0`** | GPU floating-point non-associativity or MoE/batching tie-breakers | Repeated runs with identical payloads | `temperature=0` is not bitwise-deterministic | Add `output_config={"format": ...}` and code-level validation | Assuming `temperature=0` guarantees identical strings |

---

## 8. What Candidates Commonly Confuse

| Concept A | Concept B | Difference | How to identify in a scenario | Memory aid |
|---|---|---|---|---|
| **`thinking.budget_tokens`** | **`output_config.effort`** | `budget_tokens` is a hard token cap (`4.5`/`4.6` only; `400` on `4.7+`/`5.x`); `effort` steers adaptive thinking (`low`..`max`) | Scenario mentions `claude-sonnet-5-5` or `4.7+` returning `400` on thinking config | Modern `5.x` models require adaptive thinking with `effort`, whereas `budget_tokens` triggers HTTP `400`. |
| **Static Breakpoint** | **Rolling Breakpoint** | Static caches `Tools + System` once; rolling advances onto the latest stable turn in multi-turn chat | Scenario describes a 20-turn session whose input cost grows quadratically | Use static breakpoints for single-turn prompts, and add a rolling breakpoint for multi-turn conversations. |
| **`512` Cache Floor** | **`4,096` Cache Floor** | `512` applies to `5.2`/`5.5` models; `4,096` applies to `opus-4-5`, `opus-4-6`, and `haiku-4-5` (`1,024` for `sonnet-4-6`/`4-8`/`5`; `2,048` for `opus-4-7`) | Scenario gives an exact model ID and a `1,500`-token static prompt with `0` cache hits | Remember the four cache floors: `512` for `5.5`, `1,024` for Sonnet `4.6`/`5`, `2,048` for Opus `4.7`, and `4,096` for `4.5`. |
| **Batch API (`0.5x`)** | **Prompt Caching (`0.05x`–`0.1x`)** | Batch is async (up to 24h) for `50%` off; caching is sync/async prefix reuse for `90%–95%` off—and they stack | Scenario asks whether to use Batch or Caching for a 2-second SLA endpoint | The Batch API requires 24-hour latency tolerance, while prompt caching works in real time and stacks with Batch. |

---

## 9. Active Recall, Flashcards & Teach-Back Prompts

🧠 **Active Recall Check:** Try answering all prompts *before* checking the Answer Key below.

1. **Active Recall:** What are the exact four minimum cacheable token floors across Claude model families, and which models get a `0.05x` cache read multiplier instead of `0.1x`?
2. **Scenario Drill:** A team sends `135,000` input tokens per call to `claude-haiku-5-5` for document triage and wonders why their bill jumped dramatically compared to `80,000`-token calls. What happened, and what are the two fixes?
3. **Diagnostic Drill:** Your `claude-opus-4-7` service has a `1,600`-token static system prompt with `cache_control={"type": "ephemeral"}`, yet `cache_creation_input_tokens` and `cache_read_input_tokens` are both `0`. Why?
4. **Teach-Back Prompt:** Explain in 3–4 plain sentences why `temperature=0` does not guarantee bitwise-identical outputs and how an engineer should make downstream parsing reliable anyway.

### Active Recall Answer Key

1. **Minimum floors:** `512` (`claude-fable-5-2`, `opus-5-5`, `sonnet-5-5`, `haiku-5-5`), `1,024` (`sonnet-4-6`, `sonnet-4-8`, `sonnet-5`), `2,048` (`opus-4-7`), `4,096` (`opus-4-5`, `opus-4-6`, `haiku-4-5`). **Read multiplier:** `0.05x` on `sonnet-5-5` and `opus-5-5`; `0.1x` on `haiku-5-5` and `4.x` models.
2. **Haiku 5.5 `>100K` cliff:** Crossing `100K` input tokens triggers a `5x` pricing cliff on `claude-haiku-5-5`. Fix by either trimming/retrieving context below `100K` tokens or evaluating `claude-sonnet-5-5`.
3. **Below floor:** `claude-opus-4-7` requires a **`2,048`-token** minimum prefix floor. A `1,600`-token prefix silently skips caching.
4. **Non-determinism at `temperature=0`:** Parallel GPU floating-point reductions are non-associative, and dynamic batching or MoE routing can flip near-tie token probabilities. You should still set `temperature=0` for low variance, but enforce structural reliability with `output_config={"format": ...}` and code-level schema validation.

---

## 10. Mastery Checklist & Remediation

- [ ] I configure `thinking={"type": "adaptive"}` and `output_config={"effort": ...}` on `4.7+`/`5.x` models and know manual `budget_tokens` returns HTTP `400` *(if missed, review [Section 4.1](#41-generation-mechanics-and-model-options))*.
- [ ] I know why `temperature=0` is not bitwise-deterministic and pair it with `output_config.format` *(if missed, review [Section 4.1](#41-generation-mechanics-and-model-options))*.
- [ ] I select model tiers using workload, latency SLA, and the `Haiku 5.5` `>100K` `5x` price cliff, and plan cutovers with dated IDs + golden evals *(if missed, review [Section 4.2](#42-model-tier-selection-and-release-planning))*.
- [ ] I place cache breakpoints in `Tools -> System -> Messages` order, use rolling breakpoints for multi-turn chat, know all four floors (`512`, `1,024`, `2,048`, `4,096`), and stack caching with the Batch API *(if missed, review [Section 4.3](#43-cost-diagnosis-and-layered-prompt-caching))*.

---

## 11. Sources & Version Notes

*Verified `2026-12-01` against `CCDV-F` `v1.1` and `RESEARCH/SOURCE-LEDGER.md`.*

- **Official requirement (`CCDV-F` `v1.1`):** Exam Blueprint (`Exam-Blueprint.md`) — 12% weight, 3 named skills (`Generation Mechanics and Model Options`, `Model Tier Selection and Release Planning`, `Cost Diagnosis and Optimization`).
- **Officially documented behavior:**
  - Models overview & 1M context: [https://platform.claude.com/docs/en/models/overview](https://platform.claude.com/docs/en/models/overview)
  - Model deprecations (`claude-sonnet-4-5` retired `2026-11-30`; `claude-opus-4-5` retires `2027-01-22`): [https://platform.claude.com/docs/en/about-claude/models/model-deprecations](https://platform.claude.com/docs/en/about-claude/models/model-deprecations)
  - Pricing & `Haiku 5.5` `>100K` tier cliff: [https://platform.claude.com/docs/en/models-and-pricing/pricing](https://platform.claude.com/docs/en/models-and-pricing/pricing)
  - Adaptive thinking & `output_config.effort`: [https://platform.claude.com/docs/en/build-with-claude/thinking](https://platform.claude.com/docs/en/build-with-claude/thinking)
  - Prompt caching floors, multipliers, & cache-aware ITPM: [https://platform.claude.com/docs/en/build-with-claude/prompt-caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching)
  - Message Batches API (`0.5x` discount): [https://platform.claude.com/docs/en/build-with-claude/batch-processing](https://platform.claude.com/docs/en/build-with-claude/batch-processing)
- **Engineering best practice:** Pinning dated model IDs, regression-gated cutovers, and local breakpoint validation (`cert_diagnostics.py`).
