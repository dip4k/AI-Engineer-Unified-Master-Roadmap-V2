# Domain 2: Claude Models, Prompting, and Context Engineering (`13%`)

**Exam Weight:** `13%` (~8 scored items of 60 scored / 70 total items)  
**Blueprint Version:** `CCAR-P v1.1` (Effective December 7, 2026)  
**Verified Named Skills (6):**
1. **Model Tier Selection**
2. **System Prompt Diagnosis and Revision**
3. **Prompting Technique Selection**
4. **Context Composition and Token Economics**
5. **Cache Breakpoints and Reusable Packaging**
6. **Reasoning Effort and Context Lifecycle**

**Canonical Core Modules:** [M01 LLM Foundations](../../../../01-LLM-FOUNDATIONS/README.md) · [M02 Prompt Engineering](../../../../02-PROMPT-ENGINEERING/README.md) · [M03 Context Engineering](../../../../03-CONTEXT-ENGINEERING/README.md) · [M10 Cost, Latency, and Scale](../../../../10-COST-LATENCY-AND-SCALE/README.md) · [M13 Multimodal AI](../../../../13-MULTIMODAL-AI/README.md)

Domain 2 tests whether you can select the right Claude model tier, repair underspecified system prompts without over-constraining legitimate variation, structure prefixes for prompt caching, and sustain accuracy across long-running agent sessions without blowing your latency or token budget.

---

## 1. Exam Scope & Objective Coverage Map

| # | Official Named Skill (`CCAR-P v1.1`) | Guide Section | Scenarios | Diagnostics | Practice Questions |
|---|---|---|---|---|---|
| 2.1 | **Model Tier Selection** | [§4.1](#41-model-tier-selection) | [Scenarios S4–S6](../Architecture-Scenarios/Scenarios.md) | — | [Q6](../Question-Bank/Questions.md) |
| 2.2 | **System Prompt Diagnosis and Revision** | [§4.2](#42-system-prompt-diagnosis-and-revision) | [Scenarios S4–S6](../Architecture-Scenarios/Scenarios.md) | [Diag D3](../Decision-Tradeoffs/Diagnostics.md) | [Questions.md](../Question-Bank/Questions.md) |
| 2.3 | **Prompting Technique Selection** | [§4.3](#43-prompting-technique-selection) | [Scenarios S4–S6](../Architecture-Scenarios/Scenarios.md) | — | [Q7](../Question-Bank/Questions.md) |
| 2.4 | **Context Composition and Token Economics** | [§4.4](#44-context-composition-and-token-economics) | [Scenarios S4–S6](../Architecture-Scenarios/Scenarios.md) | — | [Questions.md](../Question-Bank/Questions.md) |
| 2.5 | **Cache Breakpoints and Reusable Packaging** | [§4.5](#45-cache-breakpoints-and-reusable-packaging) | [Scenarios S4–S6](../Architecture-Scenarios/Scenarios.md) | [cert_diagnostics.py](../cert_diagnostics.py) | [Questions.md](../Question-Bank/Questions.md) |
| 2.6 | **Reasoning Effort and Context Lifecycle** | [§4.6](#46-reasoning-effort-and-context-lifecycle) | [Scenarios S4–S6](../Architecture-Scenarios/Scenarios.md) | — | [Q8–Q9](../Question-Bank/Questions.md) |

---

## 2. Prerequisites

Before working through Domain 2, ensure you understand:
- **Transformer Inference Mechanics:** Why input tokens (prefill) are cheaper and faster per token than generated output tokens (decode), and how Key-Value (`KV`) caching avoids recomputing static prefixes.
- **Anthropic Messages API Basics:** How `system`, `tools`, and `messages` are serialized in a request, and how `anthropic>=2.14.0` surfaces `.create()`, `.parse()`, and `.stream()`.
- **Baseline Retrieval & Grounding:** What Retrieval-Augmented Generation (`RAG`) does when injecting external evidence into a prompt.

---

## 3. Core Mental Model

Think of Claude's context window as a **strictly ordered, finite attention budget** rather than a free scratchpad. Every token from index `0` onward affects both **cacheability** (whether the prefix can be reused at `0.05x`–`0.1x` cost) and **attention quality** (whether stale tool outputs or sprawling instructions cause context rot).

```mermaid
---
config:
  fontFamily: "Arial, sans-serif"
  flowchart:
    htmlLabels: false
    padding: 16
---
flowchart TD
    T0["Token 0:\nSystem Prompt + Policy"] --> T1["Tool Schemas\n+ Static Skills"]
    T1 --> BP["Cache Breakpoint 1\n(cache_control: ephemeral)"]
    BP --> T2["Static Corpus /\nFew-Shot Examples"]
    T2 --> BP2["Cache Breakpoint 2"]
    BP2 --> Dyn["Dynamic User Query\n+ Session Turns"]
```

Notice the ordering invariant: **Tools -> System -> Messages**, with **static content strictly preceding dynamic content**. Put a single dynamic timestamp or user ID at Token `0`, and every downstream cache breakpoint misses silently.

---

## 4. Concepts & Technical Deep Dives

### 4.1 Model Tier Selection

**What it is & why it exists:** Anthropic's Claude `5.5` family (`claude-haiku-5-5`, `claude-sonnet-5-5`, `claude-opus-5-5`) offers a deliberate frontier trade-off across **latency**, **cost**, and **reasoning depth**. Choosing the wrong tier either breaks your latency/cost ceiling (over-tiering) or silently fails multi-constraint synthesis (under-tiering).

| Model Tier (`5.5` Active) | Best-Fit Workloads | Avoid When | Key Economic / API Nuance |
|---|---|---|---|
| **`claude-haiku-5-5`** | High-throughput classification, routing, guardrail checks, simple extraction | Deep multi-constraint architectural synthesis or subtle legal reasoning | Watch the **`100K`-token prompt-length tier cliff** on Haiku 5.5 (`<=100K` vs `>100K` pricing) and `0.1x` cache reads |
| **`claude-sonnet-5-5`** | Default enterprise workhorse: coding, `RAG` synthesis, tool orchestration, balanced Service Level Agreements (`SLAs`) | Ultra-low-latency `< 300 ms` binary routing or frontier mathematical/legal edge cases | `0.05x` cache reads make large static system/corpus prefixes highly economical |
| **`claude-opus-5-5`** | Complex architectural reasoning, high-stakes financial/legal analysis, multi-step planning | High-volume repetitive extraction where `claude-haiku-5-5` or `claude-sonnet-5-5` already meets the quality floor | Highest per-token cost and latency; defaults to `medium` adaptive effort unless tuned |

**Exam insight:** Never upgrade a model tier to fix an **underspecified prompt** or a **broken retriever**. Diagnose prompt clarity and retrieval evidence first; upgrade the tier only when the task genuinely exceeds the current tier's reasoning capacity.

---

### 4.2 System Prompt Diagnosis and Revision

**What it is & why it exists:** System prompts define role, scope, formatting, and refusal boundaries. When production outputs drift, invent categories, or over-refuse valid requests, the root cause is usually **underspecification** or **vague negative rules** rather than model capability.

**Diagnostic patterns:**
- **Symptom 1 — Format drift or prose mixed into JSON:** The prompt asks politely for JSON ("please return JSON") without enforcing a schema. **Fix:** Use deterministic structured outputs via `output_config={"format": ...}` on `.create()` or `output_format=PydanticModel` on `.parse()` / `.stream()`.
- **Symptom 2 — Over-refusal or rule over-application:** A vague prohibition ("never discuss pricing") causes Claude to refuse answering even about published public tiers. **Fix:** Replace vague prohibitions with **explicit positive scope boundaries** and XML delimiters (`<pricing_table>`, `<instructions>`): state exactly what sources Claude may quote and the exact fallback string (`"unavailable"`) for anything outside that table.
- **Symptom 3 — Over-constraining legitimate variation:** Forcing rigid templates on open-ended customer communication produces robotic, unhelpful responses. Constrain **invariants** (required fields, policy citations, tone floor) while leaving phrasing flexible.

**Verified compatibility rule:** Structured outputs (`output_config={"format": ...}`) are **incompatible with the `Citations` API** on the same call, and **assistant prefill** (sending a partial assistant message such as `'{'`) returns **HTTP `400`** on Claude `4.6+` and `5.x`.

---

### 4.3 Prompting Technique Selection

**What it is & why it exists:** Different prompting techniques trade off token cost, latency, and output predictability. Choosing a heavier technique than needed wastes tokens and time; choosing a lighter technique for a nuanced task causes accuracy failures.

| Technique | Best When | Avoid When | Token Impact |
|---|---|---|---|
| **Zero-shot** | Clear, unambiguous instructions with deterministic schema | Subtle domain formatting or edge-case taxonomy | Lowest |
| **Few-shot** | Model misunderstands domain tone, edge-case boundaries, or label taxonomy | Examples are longer than needed or crowd out dynamic context | Moderate (cacheable) |
| **Prompted reasoning (Chain-of-Thought, `CoT`)** | Legacy models (`<=4.5`) or explicit audit-visible intermediate steps | On `4.7+`/`5.x` where native adaptive thinking is cleaner and better calibrated | Higher output tokens |
| **Native adaptive thinking** | Complex planning, math, code, or multi-constraint trade-offs | Simple classification where latency SLA is `< 500 ms` | Scales with `effort` |
| **Structured output** | Downstream code parses fields deterministically (`output_config={"format": ...}`) | When `Citations` feature is required on the same call | Minimal overhead (24h grammar cache) |

---

### 4.4 Context Composition and Token Economics

**What it is & why it exists:** Token economics analyzes where input and output tokens are spent across a defined call volume so you can cut waste without losing task-relevant information.

**Key mechanisms:**
1. **Prompt Caching Economics:** On `claude-sonnet-5-5` and `claude-opus-5-5`, a 5-minute cache write costs **`1.25x`** base input price (1-hour write costs **`2.0x`**), while cache reads cost only **`0.05x`** (`0.1x` on `claude-haiku-5-5` and `4.x` models). On high-volume workloads, moving static instructions and few-shot examples before a cache breakpoint routinely cuts input spend by **80%–95%**.
2. **Cache-Aware Rate Limits:** Anthropic Input Tokens Per Minute (`ITPM`) rate limits are **cache-aware** on supported models—cached read tokens do not consume your uncached `ITPM` quota at 1:1, relieving throughput bottlenecks at scale.
3. **Eliminating Redundant Context:** Strip unused tool schemas, verbose boilerplate HTML, and duplicate system instructions. Every unnecessary token in the dynamic suffix is paid for on *every* turn at full `1.0x` input price.

---

### 4.5 Cache Breakpoints and Reusable Packaging

**What it is & why it exists:** Cache breakpoints (`cache_control: {"type": "ephemeral"}`) tell Anthropic where to snapshot a prefix for reuse across calls. Reusable packaging (such as modular `Agent Skills` or shared static system blocks) ensures multiple workflows share the same prefix instead of fragmenting the cache.

**Verified Minimum Cacheable Prefix Floors (Critical Exam Table):**

| Model Family | Minimum Cacheable Prefix Floor (Tokens) |
|---|---|
| **`claude-haiku-5-5`**, **`claude-sonnet-5-5`**, **`claude-opus-5-5`**, `claude-fable-5-2` | **`512`** |
| `claude-sonnet-4-6`, `claude-sonnet-4-8`, `claude-sonnet-5` | **`1,024`** |
| `claude-opus-4-7` | **`2,048`** |
| `claude-haiku-4-5`, `claude-opus-4-5`, `claude-opus-4-6` | **`4,096`** |

If your static prefix is shorter than the model's floor (for example, `1,500` tokens on `claude-opus-4-7`), the API **silently skips caching** without raising an error, and you pay `1.0x` input price on every call.

---

### 4.6 Reasoning Effort and Context Lifecycle

**What it is & why it exists:** Long-running agents accumulate hundreds of kilobytes of tool outputs and intermediate thoughts. Without deliberate reasoning allocation and context lifecycle management, agents either hit context limits or suffer severe attention degradation ("context rot").

**Verified Anthropic Controls:**
- **Adaptive Thinking & Effort (`4.7+` / `5.x`):** Use `thinking={"type": "adaptive"}` paired with `output_config={"effort": "low" | "medium" | "high" | "max"}`. Legacy `budget_tokens` returns **HTTP `400`** on `4.7+` and `5.x` models. (`claude-opus-5-5` and `claude-haiku-5-5` default to `medium` effort.)
- **Context Editing (`context-management-2025-06-27`):** Strips stale tool results (`clear_tool_uses_20250919`) or older thinking blocks (`clear_thinking_20251015`) once they are no longer needed, keeping the active window lean.
- **Compaction:** Summarizes older conversation turns into a compact continuation state. Use **threshold-triggered compaction (`compact-2026-01-12`)** for long autonomous loops, or **on-demand compaction (`compact-2026-09-04`)** at explicit phase boundaries. **Important incompatibility:** threshold compaction (`compact-2026-01-12`) **cannot** be combined with `context-management-2025-06-27` in the same API call.
- **Memory Tool (`memory_20250818`):** Externalizes durable facts (user preferences, resolved sub-goals, environment state) outside the context window so fresh sessions or compacted turns remain accurate.

---

## 5. Progressive Worked Examples (Python 3.12+)

### Example 1: Minimal `5.5` Adaptive Thinking + Structured Output (`output_config`)

This example uses the supported Claude `5.5` pattern (`anthropic>=2.14.0`)—replacing deprecated `budget_tokens` and assistant prefill with `thinking={"type": "adaptive"}` and `output_config={"format": ...}`.

```python
from __future__ import annotations

import json
from typing import Any


def build_claude_5_5_request(document_text: str) -> dict[str, Any]:
    """Construct a valid Claude Sonnet 5.5 request with adaptive thinking and JSON schema."""
    schema = {
        "type": "object",
        "properties": {
            "decision": {"type": "string", "enum": ["approve", "escalate", "reject"]},
            "risk_score": {"type": "integer", "minimum": 1, "maximum": 5},
            "rationale": {"type": "string"},
        },
        "required": ["decision", "risk_score", "rationale"],
        "additionalProperties": False,
    }

    return {
        "model": "claude-sonnet-5-5",
        "max_tokens": 2048,
        "thinking": {"type": "adaptive"},
        "system": [
            {
                "type": "text",
                "text": (
                    "<instructions>Evaluate the compliance memo against policy. "
                    "Return structured JSON matching the schema.</instructions>"
                ),
                "cache_control": {"type": "ephemeral"},
            }
        ],
        "output_config": {
            "effort": "medium",
            "format": {"type": "json_schema", "schema": schema},
        },
        "messages": [
            {
                "role": "user",
                "content": f"<document>{document_text}</document>",
            }
        ],
    }


if __name__ == "__main__":
    payload = build_claude_5_5_request("Vendor requests Azure EU residency with ZDR.")
    print(json.dumps(payload, indent=2))
```

**Why this works & edge cases:** `thinking={"type": "adaptive"}` lets `claude-sonnet-5-5` allocate reasoning dynamically under `effort="medium"` without risking HTTP `400` from legacy `budget_tokens`. Note that if you also need span-level `Citations` on the same document, you must remove `output_config["format"]` from this call and extract JSON in a second pass.

### Example 2: Worked Numerical Cache-Cost Trace (Broken vs. Fixed Prefix Ordering)

Suppose a team runs **`10,000` calls/day** on `claude-sonnet-5-5` (`512`-token cache floor; `1.25x` 5-minute cache write; **`0.05x`** cache read). Each call has:
- `4,000` tokens of static system policy + tool schemas
- `200` tokens of dynamic `request_timestamp` + `user_id`
- `800` tokens of dynamic user query

Assume base input price = `$3.00 / 1M tokens` (illustrative unit rate for clean arithmetic) and `100` distinct cache-write refreshes per day (`9,900` cache-hit calls/day).

| Configuration | Prefix Order | Cache Hit Rate | Daily Input Token Cost Calculation | Daily Input Spend |
|---|---|---|---|---|
| **Broken (Dynamic First)** | `[200 dyn] -> [4,000 static] -> [800 dyn]` | **0%** (every call differs at Token 0) | `10,000 * 5,000 * 1.0x = 50,000,000` equiv. tokens (`50M * $3.00/1M`) | **`$150.00 / day`** |
| **Fixed (Static First + Breakpoint)** | `[4,000 static + BP] -> [1,000 dyn]` | **99%** (`100` writes, `9,900` reads) | Writes: `100 * 4,000 * 1.25x = 500,000`<br>Reads: `9,900 * 4,000 * 0.05x = 1,980,000`<br>Dynamic: `10,000 * 1,000 * 1.0x = 10,000,000`<br>Total equiv.: `12,480,000` tokens (`12.48M * $3.00/1M`) | **`$37.44 / day` (75% savings)** |

**Python verification script:**

```python
def calculate_daily_cache_cost(
    total_calls: int,
    cache_writes: int,
    static_tokens: int,
    dynamic_tokens: int,
    base_price_per_million: float,
    read_multiplier: float = 0.05,
    write_multiplier: float = 1.25,
) -> float:
    """Compute daily input spend with prompt caching."""
    cache_reads = total_calls - cache_writes
    equiv_tokens = (
        (cache_writes * static_tokens * write_multiplier)
        + (cache_reads * static_tokens * read_multiplier)
        + (total_calls * dynamic_tokens * 1.0)
    )
    return round((equiv_tokens / 1_000_000) * base_price_per_million, 2)


print("Broken:", calculate_daily_cache_cost(10_000, 10_000, 0, 5_000, 3.00))
print("Fixed: ", calculate_daily_cache_cost(10_000, 100, 4_000, 1_000, 3.00))
```

---

## 6. Decision Frameworks & Constraint-Flip Scenarios

| Baseline Scenario | Flipped Constraint | Architectural Shift Required | Why the Naive Option Fails |
|---|---|---|---|
| **Flip 1: Strict JSON extraction using `output_config={"format": ...}`** | Legal requires span-level `Citations` pointing to exact PDF page numbers | Split into a **two-step pipeline**: Call 1 generates cited findings with `Citations`; Call 2 extracts strict JSON from Call 1's output | `Citations` and `output_config.format` cannot be enabled on the same `.create()` call |
| **Flip 2: `claude-haiku-5-5` classification pipeline with `40K`-token prompts** | Context grows to `130K` tokens per request | Evaluate prompt trimming/caching or `claude-sonnet-5-5` against total cost—do not blindly assume `haiku-5-5` stays cheap above `100K` | `claude-haiku-5-5` crosses its **`>100K` prompt-length pricing tier cliff**, changing unit economics |
| **Flip 3: Long-running coding agent using `compact-2026-01-12`** | Team wants to also add `clear_tool_uses_20250919` (`context-management-2025-06-27`) in the same call | Switch to **on-demand compaction (`compact-2026-09-04`)** at phase boundaries or separate passes | Threshold compaction (`compact-2026-01-12`) cannot be combined with `context-management-2025-06-27` in one API call |
| **Flip 4: Legacy `claude-opus-4-5` prompt using `budget_tokens=4000` and prefill `'{'`** | Migrating to `claude-opus-5-5` | Remove `budget_tokens` (use `thinking={"type": "adaptive"}` + `effort`) and replace prefill with `output_config={"format": ...}` | Both `budget_tokens` (`4.7+`/`5.x`) and assistant prefill (`4.6+`) return **HTTP `400`** |

---

## 7. Failure Modes & Troubleshooting

| Symptom | Likely causes | Evidence to inspect | Correct diagnosis | Recommended fix | Exam trap |
|---|---|---|---|---|---|
| **Cache hit rate is `0%` despite `cache_control: ephemeral` on system prompt** | Static prefix is below model's token floor, or dynamic metadata (`timestamp`, `user_id`) appears before Token `0` breakpoint | `usage.cache_creation_input_tokens`, `usage.cache_read_input_tokens`, prompt prefix order | Prefix misses floor (`512`/`1,024`/`2,048`/`4,096`) or dynamic prefix invalidation | Reorder `Tools -> System -> Messages` (static first) and ensure static block meets model floor | Raising TTL from 5m to 1h when the prefix never matches in the first place |
| **HTTP `400` after upgrading model ID from `4.5` to `5.5`** | Request still passes `thinking.budget_tokens` or ends `messages` with an assistant prefill | HTTP `400` error body and request payload | Deprecated `4.5` parameters rejected on `4.7+`/`5.x` | Switch to `thinking={"type": "adaptive"}` + `output_config={"effort": ...}` and `output_config={"format": ...}` | Rolling back permanently instead of updating deprecated request fields |
| **Model refuses legitimate customer questions about public pricing** | Vague negative rule in system prompt ("never mention prices") | System prompt wording and refused user turns | **Prompt underspecification / over-broad prohibition** | Replace vague ban with explicit `<pricing_table>` scope and fallback rule | Upgrading from `claude-sonnet-5-5` to `claude-opus-5-5` expecting better judgment |
| **Agent forgets early constraints in turn 45 of a 60-turn session** | Unbounded tool results crowded out early instructions ("context rot") | Token count per turn and tool payload sizes | Context lifecycle mismanagement | Apply `clear_tool_uses_20250919`, compaction, or `memory_20250818` | Doubling `max_tokens` instead of managing stale input context |

---

## 8. What Candidates Commonly Confuse

| Concept A | Concept B | Difference | How to identify in a scenario | Memory aid |
|---|---|---|---|---|
| **Adaptive Thinking (`effort`)** | **Legacy `budget_tokens`** | Adaptive thinking lets `4.7+`/`5.x` scale reasoning dynamically; `budget_tokens` is fixed-cap and rejected (`400`) on `4.7+`/`5.x` | Look for `claude-sonnet-5-5` or `claude-opus-4-7` in the stem | "`4.7+` and `5.x` = adaptive + effort only" |
| **Context Editing** | **Compaction** | Context editing strips stale tool/thinking blocks; compaction summarizes older conversation turns | Look for "huge raw search payloads" (editing) vs "multi-hour turn history" (compaction) | "Editing = prune payloads; Compaction = summarize turns" |
| **`compact-2026-01-12`** | **`compact-2026-09-04`** | `2026-01-12` is threshold-triggered (incompatible with `context-management-2025-06-27`); `2026-09-04` is on-demand | Look for "cannot combine with `clear_tool_uses`" | "`01-12` = auto-threshold; `09-04` = on-demand" |
| **Assistant Prefill** | **Structured Outputs (`output_config.format`)** | Prefill (`400` on `4.6+`) nudges output text; `output_config.format` enforces a JSON schema deterministically | Look for `"model": "claude-sonnet-5-5"` + guaranteed JSON requirement | "Prefill is dead on `4.6+`; use `output_config.format`" |

---

## 9. Active Recall, Flashcards & Teach-Back Prompts

1. **Flashcard 1:** What are the four exact minimum cacheable prefix floors across Anthropic's `4.x` and `5.x` models?
2. **Flashcard 2:** You are migrating a `claude-opus-4-5` workflow to `claude-opus-5-5`. Which two request patterns must you remove to avoid HTTP `400` errors?
3. **Flashcard 3:** Why does placing `Current date: 2026-12-01` at the top of a `10,000`-token system prompt destroy your prompt cache hit rate?
4. **Teach-Back Prompt:** Explain to an engineering lead why a `1,500`-token static system prompt works with caching on `claude-sonnet-5-5` (`512` floor) and `claude-sonnet-4-6` (`1,024` floor), yet silently misses cache on `claude-opus-4-7`.

### Active Recall Answer Key
1. **`512`** (`5.2` / `5.5` models: `haiku-5-5`, `sonnet-5-5`, `opus-5-5`, `fable-5-2`), **`1,024`** (`sonnet-4-6`, `sonnet-4-8`, `sonnet-5`), **`2,048`** (`opus-4-7`), and **`4,096`** (`haiku-4-5`, `opus-4-5`, `opus-4-6`).
2. Legacy **`budget_tokens`** (replace with `thinking={"type": "adaptive"}` + `output_config={"effort": ...}`) and **assistant prefill** (replace with `output_config={"format": ...}` or `.parse()`).
3. Prompt caching matches prefixes **strictly from Token `0`**. Any dynamic text before the static block changes the prefix hash on every new date/user, invalidating every downstream cache breakpoint.
4. `claude-opus-4-7` requires a **`2,048`-token** minimum prefix floor to create a cache entry, so a `1,500`-token prefix silently misses cache without throwing an error; `claude-sonnet-5-5` (`512`) and `claude-sonnet-4-6` (`1,024`) both clear their floors at `1,500` tokens.

---

## 10. Mastery Checklist & Remediation

- [ ] **Skill 2.1:** I can choose between `claude-haiku-5-5`, `claude-sonnet-5-5`, and `claude-opus-5-5` (and spot Haiku 5.5's `100K` tier cliff) ([§4.1](#41-model-tier-selection)).
- [ ] **Skill 2.2:** I can diagnose prompt underspecification and fix it with explicit scope boundaries and `output_config={"format": ...}` ([§4.2](#42-system-prompt-diagnosis-and-revision)).
- [ ] **Skill 2.3:** I can match zero-shot, few-shot, `CoT`, adaptive thinking, and structured output to task complexity without wasting tokens ([§4.3](#43-prompting-technique-selection)).
- [ ] **Skill 2.4:** I can calculate cache-write vs. cache-read (`0.05x`/`0.1x`) economics and spot dynamic prefix invalidation ([§4.4](#44-context-composition-and-token-economics), [§5 Example 2](#example-2-worked-numerical-cache-cost-trace-broken-vs-fixed-prefix-ordering)).
- [ ] **Skill 2.5:** I know the exact `512` / `1,024` / `2,048` / `4,096` cache floors and `Tools -> System -> Messages` ordering ([§4.5](#45-cache-breakpoints-and-reusable-packaging)).
- [ ] **Skill 2.6:** I can combine adaptive thinking `effort` with context editing, compaction (`2026-01-12` vs `2026-09-04`), and `memory_20250818` ([§4.6](#46-reasoning-effort-and-context-lifecycle)).

---

## 11. Sources & Version Notes

*Verified against official documentation as of `2026-12-01`.*

- **Official requirement (`CCAR-P v1.1`):** [CCAR-P Exam Blueprint](../Exam-Blueprint.md) — Domain 2 weight (`13%`) and all 6 named skills effective December 7, 2026.
- **Officially documented behavior:** [Anthropic Models Overview & Pricing](https://platform.claude.com/docs/en/models/overview) — Claude `5.5` lineup and Haiku `5.5` `100K` tier cliff (`SRC-001`, `SRC-003`).
- **Officially documented behavior:** [Thinking, Structured Outputs & Prompt Caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) — Adaptive thinking (`4.7+`/`5.x` reject `budget_tokens`), prefill removal (`4.6+`), `Citations` incompatibility, and `512`/`1,024`/`2,048`/`4,096` cache floors (`SRC-004`, `SRC-007`, `SRC-008`, `SRC-009`).
- **Officially documented behavior:** [Context Editing, Compaction & Memory Tool](https://platform.claude.com/docs/en/build-with-claude/context-editing) — `context-management-2025-06-27`, `compact-2026-01-12` vs `compact-2026-09-04`, and `memory_20250818` (`SRC-010`, `SRC-011`).
