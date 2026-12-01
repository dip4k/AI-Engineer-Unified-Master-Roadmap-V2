# D6 — Cost and Latency Optimization at Scale (`8%`)

- **Exam Weight:** `8%` (~5 scored items)
- **Verified Named Skills (`v1.0`):** `Cost Architecture at Scale` · `Latency Engineering` *(strictly 2 skills in `v1.0`)*
- **Canonical Core Modules:** [M01 Foundations](../../../../01-LLM-FOUNDATIONS/README.md) · [M03 Context Engineering](../../../../03-CONTEXT-ENGINEERING/README.md) · [M10 Cost, Latency & Scale](../../../../10-COST-LATENCY-AND-SCALE/README.md)

---

## 1. Why This Domain Matters in Production

An agent prototype that costs $0.12 per run in staging can burn tens of thousands of dollars per month at fleet scale—or miss interactive Service Level Objectives (`SLOs`) because sequential tool calls and uncached system prompts add 8 seconds of avoidable delay. Domain 6 tests your ability to model fleet spend, enforce per-tenant budgets, and engineer both **Time-to-First-Token (`TTFT`)** and **total latency**.

---

## 2. Mental Model: Cost Cascades & Latency Decomposition

Cost and latency are governed by **routing**, **prefix reuse**, and **parallelism**:

```mermaid
flowchart LR
    Req["Incoming Request"] --> Budget{"Tenant Budget OK?"}
    Budget -->|"Exceeded"| Reject["Degrade / Rate-Limit Tenant"]
    Budget -->|"OK"| Route{"Complexity / SLA?"}
    Route -->|"Simple / High Volume"| Haiku["Haiku 5.5 (<=100K tier) + Prompt Cache"]
    Route -->|"Complex Reasoning"| Sonnet["Sonnet 5.5 / Opus 5.5 (effort='medium')"]
    Route -->|"Async / Non-Interactive"| Batch["Message Batches API (50% Off + Cache Stack)"]
```

### Core Mechanics Across Both Skills
1. **Cost Architecture at Scale:**
   - **Model Routing & Cascades:** Route routine classification, extraction, and simple queries to **Haiku 5.5** (`<=100K` input tokens avoids the `>100K` pricing tier cliff), escalating only low-confidence or complex reasoning turns to **Sonnet 5.5** or **Opus 5.5**.
   - **Prompt Caching Economics:** Order prefixes strictly as `Tools -> System -> Messages`. Cache writes cost `1.25x` (5-minute TTL) or `2x` (1-hour TTL), while cache reads drop to `0.1x` (Haiku 5.5 / 4.x) or `0.05x` (Sonnet 5.5 / Opus 5.5). Respect the four exact minimum cacheable token thresholds: `512` (`5.2`/`5.5`), `1,024` (`sonnet-4-6`/`4.8`/`sonnet-5`), `2,048` (`opus-4-7`), and `4,096` (`opus-4-5`/`opus-4-6`/`haiku-4-5`).
   - **Batch vs. Realtime Economics:** Use the **Message Batches API** for async/offline jobs (`50%` discount, 24h SLA) and stack prompt caching on shared prefixes inside batch payloads.
   - **Per-Tenant Budget Enforcement:** Track token and dollar spend per tenant in real time; enforce soft alerts and hard circuit breakers so one tenant cannot exhaust org-wide spend caps (`enforced_spend_limit_reached`).
2. **Latency Engineering:**
   - **TTFT vs. Total Latency:** **TTFT** is driven by prompt prefill size, prompt-cache hit rate, and thinking effort before the first output token; **total latency** is driven by output token count (`max_tokens`), model decode speed, and sequential tool round-trips.
   - **Four Primary Levers:** (a) **Streaming** (`messages.stream()`) to slash perceived TTFT, (b) **Parallel tool execution** when multiple independent tool calls appear in one `tool_use` turn, (c) **Cache checkpointing** on long prefixes to cut prefill latency, and (d) **Effort-level tuning** (`output_config={"effort": "low" | "medium" | "high" | "max"}`) so simple steps do not spend extra adaptive thinking tokens.

---

## 3. Worked Cost & Latency Trade-Off Table

| Optimization Lever | Primary Target | Typical Gain | Watch Out For |
|---|---|---|---|
| **Prompt Caching (`Tools -> System -> Messages`)** | Cost + TTFT | `90–95%` read-token discount; faster prefill | Mutating system prompt or tool order busts the cache |
| **Message Batches API** | Cost | `50%` flat discount (stacks with caching) | 24-hour completion window; 29-day data retention |
| **Parallel Tool Execution** | Total Latency | Cuts multi-tool turn time from sum to `max(t_i)` | Ensure tools are read-safe / conflict-free before parallelizing |
| **Effort Tuning (`output_config.effort`)** | TTFT + Cost | Lower thinking tokens on routine turns | Never pass `budget_tokens` on `4.7+`/`5.x` (`400` error) |

---

## 4. Readiness Checklist

- [ ] Can model fleet cost across Haiku/Sonnet/Opus, prompt caching (`512`/`1,024`/`2,048`/`4,096` tiers), and Batch API (`50%` off).
- [ ] Know Haiku 5.5's `<=100K` vs `>100K` prompt-length pricing cliff.
- [ ] Can separate TTFT bottlenecks from total-latency bottlenecks and apply streaming, parallel tools, cache checkpoints, and `effort` tuning.
- [ ] Can design per-tenant budget enforcement that degrades gracefully without affecting other tenants.
