# 🔗 Cross-Domain Deep-Dive: Retrieval, Integration Security, and Trace Isolation (`D3` + `D2` + `D4`)

Together, **Domain 3 (`21%`)**, **Domain 4 (`17%`)**, and **Domain 2 (`13%`)** account for **`51%`** of the `CCAR-P` exam. This deep-dive connects retrieval sizing, prompt-cache ordering, `OAuth 2.1` tool security, idempotency, and `OpenTelemetry` (`OTel`) trace diagnosis into one cohesive architecture.

---

## 1. End-to-End Integration & Diagnosis Pipeline

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    In["Caller Request\n(OAuth 2.1 + OTel)"] --> Cache["Static Prefix First\n(Tools -> System)"]
    Cache --> Ret{"Retrieval Strategy"}
    Ret -- "<=60% Window\nStatic" --> Full["Full-Corpus Context\n(Prompt Cached)"]
    Ret -- "1M+ Docs or\n<2.5s SLA" --> RAG["Contextual Hybrid RAG\n+ Reranker + Abstention"]
    Ret -- "Dynamic Multi-Hop" --> Ag["Agentic Search\n(max_steps Cap)"]
    Full --> Tool["Scoped MCPServer\n(RFC 8707 + Idempotency)"]
    RAG --> Tool
    Ag --> Tool
    Tool --> Trace["OTel Trace Analysis:\nRetrieval, Tool,\nPrompt, or Model"]
```

---

## 2. Worked Numerical Trace: Why Prompt Cache + Progressive Discovery Win Together

Consider an internal engineering assistant with **`60` `MCP` tools** (`~24,000` schema tokens) running **`10,000` requests/day** on `claude-sonnet-5-5` (`512`-token cache floor; `0.05x` cache read):
1. **Monolithic Uncached:** `24,000` tool tokens × `10,000` calls = **`240M` input tokens/day** at `1.0x` price—plus degraded tool-selection accuracy because 60 similar schemas compete for attention.
2. **Progressive Discovery + Static Prefix Caching:** Load a compact `1,600`-token tool index + `2,400`-token static system prompt **before** the cache breakpoint (`4,000` cached tokens `>= 512` floor), and fetch only the `1–2` needed tool schemas (`~800` tokens) on demand. Effective input cost drops by **`> 88%`**, `TTFT` improves, and tool-selection accuracy rises.

---

## 3. Self-Check Scenario

<details>
<summary>Drill: During a 429 burst, an expense agent double-pays vendors AND logs show 0% cache hits despite cache_control being set. What two fixes resolve both issues?</summary>

1. **Duplicate Payments (`D3.8`):** Attach a deterministic **`idempotency_key`** per logical payment intent on the downstream payments tool server (never rely on `/v1/messages` headers or raising HTTP timeouts).
2. **`0%` Cache Hits (`D2.5`):** Move dynamic per-request metadata (user ID, timestamp, retrieved chunks) **after** all `cache_control` breakpoints so the static `Tools -> System` prefix is identical across requests and exceeds the model's token floor.

</details>
