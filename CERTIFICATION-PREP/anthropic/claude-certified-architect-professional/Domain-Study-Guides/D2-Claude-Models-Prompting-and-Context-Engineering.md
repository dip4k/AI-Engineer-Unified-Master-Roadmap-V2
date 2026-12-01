# Domain 2: Claude Models, Prompting, and Context Engineering (`13%`)

Domain 2 focuses on choosing the right Claude model tier, diagnosing broken system prompts, structuring context for prompt caching, and managing long-running context lifecycles without blowing your latency or token budget.

---

## 1. Model Tier Selection & Reasoning Effort

Anthropic model tiers trade off **latency**, **cost**, and **reasoning depth**:
- **Haiku tier:** High-throughput, low-latency routing, classification, guardrail checks, and simple extraction. Fails when asked to perform deep multi-constraint synthesis.
- **Sonnet tier:** Default workhorse for enterprise coding, RAG synthesis, tool orchestration, and balanced latency/cost SLAs.
- **Opus tier:** Complex architectural reasoning, subtle legal/financial analysis, and hard multi-step planning where error cost outweighs higher per-token cost and latency.

On Claude `4.7+` and `5.x` models, **never use legacy `budget_tokens`** (which returns HTTP `400`) or **assistant prefill** (returns HTTP `400` on `4.6+`). Instead, allocate reasoning depth dynamically with **adaptive thinking** and **effort**:

```python
# Supported pattern for Claude 4.7+ / 5.x (requires anthropic>=2.14.0)
request_payload = {
    "model": "claude-sonnet-4-6",
    "thinking": {"type": "adaptive"},
    "output_config": {"effort": "medium"},
    "messages": [{"role": "user", "content": "Evaluate this ADR for residency risk."}],
}
```

---

## 2. System Prompt Diagnosis and Revision

When production outputs drift or format inconsistently, diagnose **underspecification** before upgrading to a more expensive model:
- **Symptom:** Model invents edge-case categories or mixes prose with JSON. **Fix:** Constrain output schema deterministically using `output_config={"format": ...}` on `.create()` or `output_format=PydanticModel` on `.parse()`/`.stream()` (note: structured outputs are incompatible with `Citations`).
- **Symptom:** Model refuses valid requests or over-applies a rule. **Fix:** Replace vague prohibitions ("never discuss pricing") with explicit scope boundaries ("quote only published tier prices from `<pricing_table>`; state 'unavailable' for custom enterprise quotes").

---

## 3. Prompting Technique Selection

| Technique | Best When | Avoid When | Token Impact |
|---|---|---|---|
| **Zero-shot** | Clear, unambiguous instructions with deterministic schema | Subtle domain formatting or edge-case taxonomy | Lowest |
| **Few-shot** | Model misunderstands domain tone, edge-case boundaries, or label taxonomy | Examples are longer than needed or crowd out dynamic context | Moderate (cacheable) |
| **Prompted reasoning (CoT)** | Legacy models or explicit audit-visible intermediate steps | On `4.7+`/`5.x` where native adaptive thinking is cleaner | Higher output tokens |
| **Native adaptive thinking** | Complex planning, math, code, or multi-constraint trade-offs | Simple classification where latency SLA is `< 500 ms` | Scales with `effort` |
| **Structured output** | Downstream code parses fields deterministically | When `Citations` feature is required on the same call | Minimal overhead |

---

## 4. Context Composition, Cache Breakpoints & Token Economics

Prompt caching matches prefixes **strictly from token 0**. Any dynamic timestamp, user ID, or retrieved snippet placed *before* static instructions invalidates the entire cache prefix.

```mermaid
flowchart LR
    T0["Token 0: System Prompt + Policy"] --> T1["Tool Schemas + Static Skills"]
    T1 --> BP["Cache Breakpoint (cache_control: ephemeral)"]
    BP --> T2["Static Corpus / Few-Shot Examples"]
    T2 --> BP2["Cache Breakpoint 2"]
    BP2 --> Dyn["Dynamic User Query + Session Turns"]
```

Verify your static prefix meets the exact **minimum cacheable token floor** for the model tier (`512` compaction floor, `1,024` for Sonnet `4.5`/`4.6` and Opus `4.5`, `2,048` for Haiku `4.5`, `4,096` for Opus `4.6`). Prefixes below the floor silently miss cache.

---

## 5. Long-Running Context Lifecycle

For multi-hour or multi-turn agent sessions, pick the lifecycle strategy that preserves accuracy without hitting context limits:
- **Context Editing:** Strip stale tool results (e.g., giant intermediate search payloads) once summarized.
- **Compaction:** Use threshold-triggered compaction (`compact-2026-01-12`) for long autonomous loops, or on-demand compaction (`compact-2026-09-04`) at explicit phase boundaries.
- **Memory Tool:** Externalize durable facts (user preferences, resolved sub-goals) outside the active window so fresh turns stay lean.

---

## 6. Readiness Checklist

- [ ] Can I explain why `budget_tokens` (`4.7+`/`5.x`) and assistant prefill (`4.6+`) fail with HTTP `400`?
- [ ] Do I know the four exact cache token floors (`512`, `1,024`, `2,048`, `4,096`)?
- [ ] Can I reorder a broken prompt sequence so static content precedes dynamic content?
- [ ] Can I choose between context editing, compaction, and external memory for a long-running agent?
