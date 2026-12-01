# M03 — Context Engineering & Memory Systems

- **Module ID:** `M03`
- **Tier:** `Core`
- **Prerequisites:** `M00` ([Prerequisite Bridge](../00-LEARNING-GUIDE/Prerequisite-Bridge/README.md), [Prerequisite Map](../00-LEARNING-GUIDE/Prerequisite-Map.md)), `M01` ([LLM Foundations](../01-LLM-FOUNDATIONS/README.md)), `M02` ([Prompt Engineering](../02-PROMPT-ENGINEERING/README.md))
- **Canonical Ownership Scope:** Attention budget, context rot, CoALA memory taxonomy, `memory_20250818`, prompt caching tiers (`512` / `1,024` / `2,048` / `4,096` token minimums), and context editing/compaction (`compact-2026-01-12` vs `compact-2026-09-04`).
- **Default Stack:** Python 3.12+ (`anthropic>=2.14.0,<3`, stdlib `unittest`, `dataclasses`, `re`, `datetime`)
- **Source Ledger IDs:** `SRC-009`, `SRC-010`, `SRC-011`, `SRC-013`, `SRC-051`, `SRC-070`, `SRC-072`
- **Last Verified Date:** `2026-11-30`

---

## 1. Overview and motivation

### Why this matters
Models with 200K–1M token context windows create a dangerous illusion: engineers treat the context window like unlimited RAM and dump every system rule, tool schema, retrieved PDF, and raw JSON tool output into every turn. In production—such as our **Insurance Claims AI (`P1`)** assistant handling multi-turn claim triage, adjuster notes, and policy lookups—that habit fails in three measurable ways:

1. **Context rot degrades accuracy before the window is full:** As token count grows, pairwise attention competition dilutes focus on critical policy rules and mid-context facts ("lost in the middle"). Stale tool outputs and contradictory earlier turns cause the model to miss exclusions or hallucinate deductibles.
2. **Unbounded prefix costs and silent cache misses:** Without deterministic prefix ordering (`tools -> system -> messages`) and awareness of model-specific minimum token floors, teams pay full input token rates (`1.0x`) instead of `0.1x` cache-read rates—or hit `400 Bad Request` by exceeding 4 explicit `cache_control` breakpoints or misordering `5m` and `1h` Time-To-Live (`TTL`) tiers.
3. **Broken tool-call chains and unsafe memory persistence:** Naive conversation truncation or compaction splits an assistant `tool_use` from its `tool_result` (triggering `400` errors), while unredacted persistent memory writes leak claimant Personally Identifiable Information (PII) such as Social Security Numbers (SSNs), emails, or phone numbers across sessions.

*Sources: `SRC-009`, `SRC-010`, `SRC-011`.*

This module teaches you how to engineer **finite attention budgets**, **valid prompt-cache layouts**, **safe compaction boundaries**, and **governed Cognitive Architectures for Language Agents (CoALA) memory stores** in Python 3.12+ via [context_manager.py](./context_manager.py).

### Prerequisites
- **Completed `M00`, `M01`, and `M02`:** Tokenization, prefill/decode latency, and adaptive thinking ([M01 LLM Foundations](../01-LLM-FOUNDATIONS/README.md)); instruction hierarchy, XML delimiters, and structured outputs ([M02 Prompt Engineering](../02-PROMPT-ENGINEERING/README.md)).
- **Explicit Scope Boundaries (Deferred to Downstream Modules):**
  - RAG ingestion, chunking, BM25/HNSW hybrid retrieval, and Citations -> [M04 RAG & Knowledge Systems](../04-RAG-AND-KNOWLEDGE-SYSTEMS/README.md).
  - MCP tool servers and `tool_search` deferred loading -> [M05 Tools, API & MCP](../05-TOOLS-API-AND-MCP/README.md).
  - Full security threat models and Dual-LLM quarantine -> [M08 AI Security & Governance](../08-AI-SECURITY-AND-GOVERNANCE/README.md).
  - Cache + Batch API cost stacking and rate-limiting architecture -> [M10 Cost, Latency & Scale](../10-COST-LATENCY-AND-SCALE/README.md).

With those boundaries set, the next section defines the exact context-engineering capabilities you will build in `M03`.

---

## 2. Learning objectives

By the end of this module, you can:
1. **Explain** why the context window is a finite attention budget subject to context rot, and how prompt caching, context editing, compaction, and external memory each solve a different part of the budget problem.
2. **Compare** prompt caching (`5m` vs. `1h` TTL, automatic vs. explicit breakpoints), context editing (`clear_tool_uses_20250919`, `clear_thinking_20251015`), threshold vs. on-demand compaction (`compact-2026-01-12` vs. `compact-2026-09-04`), and CoALA memory backends under latency, cost, and consistency constraints.
3. **Implement** a Python 3.12+ context manager with priority/provenance budgeting, prompt-cache layout validation, `memory_20250818` file-system commands with PII redaction/TTL/consent, and a tool-pair-safe compaction boundary guard.
4. **Evaluate** cache hit efficiency, silent floor bypasses, and context utilization ratios across model cache tiers (§4.2).
5. **Troubleshoot** `400 Bad Request` errors caused by >4 cache breakpoints, `5m`-before-`1h` TTL ordering, combining threshold compaction with context editing, improper thinking-block modification, and orphaned `tool_use`/`tool_result` pairs.
6. **Design & Justify** a multi-turn session-state and memory architecture for a regulated enterprise assistant (`P1`).

Before diving into cache floors and compaction APIs, let us frame the context window using a systems analogy.

---

## 3. Plain-language mental model

Andrej Karpathy's systems framing captures the core intuition: **the LLM is the CPU, and the context window is its RAM (working memory)**. Just as an operating system never dumps an entire hard drive into RAM for a single function call, your application acts as the memory manager deciding what to page into the context window—and what to evict—for each turn:

1. **Finite Attention Budget:** Every extra tool dump or irrelevant paragraph paged into RAM forces the model to attend across clutter. Even if the window can physically hold 200K–1M tokens, decision accuracy drops as clutter grows (**context rot**).
2. **Prompt Caching is pinning shared read-only pages in RAM:** If the static prefix (`tools`, then `system`, then stable conversation prefix) never changes byte-for-byte between turns, the provider keeps its computed Key-Value (`KV`) state warm so subsequent turns only pay `0.1x` to read it.
3. **Context Editing & Compaction are garbage collection:** When old tool outputs or earlier turns pile up, you either prune stale tool outputs in place (**context editing**) or summarize older turns into a signed summary block (**compaction**) while keeping active tool pairs intact.
4. **CoALA Memory is the disk/database outside RAM:** Facts needed across sessions live in structured external storage (`/memories` or a memory backend) and are selectively paged back into RAM only when relevant.

> **Where the analogy breaks:** Physical OS RAM stays equally fast up to 99% capacity, whereas an LLM's attention degrades **continuously and silently** before hitting `max_tokens`. Furthermore, prompt caching requires **exact byte-level prefix identity** from token 0 (`tools -> system -> messages`); changing one character near the start invalidates every downstream cache breakpoint.

Now let us examine the exact mechanics of attention budgets, prompt-cache rules, compaction cut-points, and CoALA memory stores.

---

## 4. Concepts and mechanics

### 4.1 Attention Budget & Context Rot
In transformer self-attention, every token attends to every preceding token (`O(n^2)` pairwise relationships across `n` tokens). As `n` increases:
- **Attention dilution:** Useful signal competes with stale tool payloads, boilerplate, and superseded turns.
- **Lost-in-the-middle recall drop:** Models recall instructions at the very beginning (`system`) and very end (`user`) reliably, while facts buried in the middle of long contexts suffer higher miss rates.
- **Engineering rule:** Curate the **smallest high-signal token set** needed for the current step. Assign every candidate segment a **provenance** (e.g., `system_policy`, `coala_memory`, `tool_output`, `user_input`) and **priority**, pin mandatory instructions and the active user turn, and evict low-priority stale tool outputs before hitting the model's degradation knee.

*Source: `SRC-010`.*

### 4.2 Prompt Caching (GA)
Anthropic prompt caching (`GA`) caches the `KV` prefix up to explicit `cache_control` breakpoints and evaluates the request in **strict prefix order**:

```mermaid
---
config:
  fontFamily: "Arial, sans-serif"
  flowchart:
    htmlLabels: false
    padding: 16
---
flowchart TD
    T["1. Static Tools\n(ttl: 1h)"] --> S["2. System Policy\n(ttl: 1h or 5m)"]
    S --> C["Compacted Summary\n+ Safe Cut"]
    C --> M["3. Active Turns:\ntool_use + tool_result\n(ttl: 5m)"]
```

Key mechanics and hard API rules:
- **Maximum 4 explicit breakpoints:** You may place at most `4` explicit `cache_control` blocks per request. Exceeding `4` returns **`400 Bad Request`**.
- **Automatic caching:** Passing top-level `cache_control={"type": "ephemeral"}` automatically advances a cache breakpoint on the last cacheable block as conversations grow, **but returns `400 Bad Request` if all 4 explicit breakpoint slots are already occupied**.
- **Exact Minimum Token Thresholds by Model:** A breakpoint only creates a cache entry if the cumulative prefix up to that breakpoint meets the model's minimum token floor. **Prefixes below the floor silently bypass caching without error (`cache_creation_input_tokens == 0`)**:

| Minimum Token Floor | Models (`SRC-009`) |
|---|---|
| **`512` tokens** | `claude-opus-5-5`, `claude-sonnet-5-5`, `claude-haiku-5-5`, Fable `5.2`/`5.1`, Mythos `5.2`/`5.1` |
| **`1,024` tokens** | `claude-sonnet-5`, `claude-opus-4-8`, `claude-sonnet-4-6`, `claude-opus-4-1`, `claude-opus-4`, `claude-sonnet-4` |
| **`2,048` tokens** | `claude-opus-4-7` |
| **`4,096` tokens** | `claude-opus-4-6`, `claude-opus-4-5`, `claude-haiku-4-5` |

- **TTLs & Cost Multipliers:**
  - **5-minute default (`"ttl": "5m"` or omitted):** `1.25x` base input price on cache write, `0.1x` on cache read. Every cache hit refreshes the 5-minute TTL.
  - **1-hour (`"ttl": "1h"`):** `2.0x` base input price on cache write, `0.1x` on cache read.
  - **Strict TTL Ordering Rule:** If you mix `1h` and `5m` breakpoints in the same request, **`1h` entries must precede `5m` entries**. Placing a `5m` breakpoint before a `1h` breakpoint returns **`400 Bad Request`**.

| Layout / Cut-Point Scenario | Prefix / Cut Structure | API Outcome | Cost / Reliability Impact |
|---|---|---|---|
| **Valid Monotonic TTLs** | `tools (1h)` -> `system (1h)` -> `messages (5m)` | `200 OK` | `0.1x` cache read on steady prefix |
| **Under-Floor Prefix** | `tools (400 tokens)` on `claude-sonnet-5-5` (`512` floor) | `200 OK` (`cache_creation_input_tokens == 0`) | Silent bypass; pays `1.0x` input rate |
| **Inverted TTL Order** | `tools (5m)` -> `system (1h)` | `400 Bad Request` | Request fails immediately |
| **Slot Overflow** | `4` explicit breakpoints + top-level auto-cache | `400 Bad Request` | Exceeds 4-slot breakpoint limit |
| **Split Tool Pair (Compaction)** | Cut between assistant `tool_use` and user `tool_result` | `400 Bad Request` | Orphaned `tool_use`; must snap past `tool_result` |

*Source: `SRC-009`.*

### 4.3 Context Editing, Compaction & Memory Tool (Beta)
When multi-turn agent loops accumulate large tool outputs or exceed long-horizon budgets, Anthropic provides four Beta mechanisms:

1. **Context Editing (`context-management-2025-06-27`, Beta):**
   - `clear_tool_uses_20250919`: Server-side rule that prunes older `tool_result` (and optionally tool input) payloads once context crosses a trigger, keeping recent turns intact.
   - `clear_thinking_20251015`: Clears older `thinking` blocks across turns. **Invariant:** Never manually mutate or drop preserved thinking blocks in client state; modifying or dropping preserved thinking blocks improperly triggers **`400 Bad Request`**.
2. **Threshold Compaction (`compact-2026-01-12`, Beta):**
   - Configured via `context_management.edits` for automatic server-side summarization when token count crosses a threshold.
   - **Mutual Exclusivity:** `compact-2026-01-12` **cannot be combined with context editing (`context-management-2025-06-27`) in the same request**.
3. **On-Demand Compaction (`compact-2026-09-04`, Beta):**
   - Triggered via top-level `compaction={"type": "summarize"}`, returning a **signed summary block** that replaces older turns.
   - **Safe Cut-Point Invariant:** Whether compacting server-side or in application code, a compaction cut point must **never** split an assistant `tool_use` block from its subsequent `tool_result` block. Orphaning a `tool_use` or `tool_result` breaks message pairing and triggers `400`.
4. **Memory Tool (`memory_20250818`, Beta):**
   - Exposes a client-side `/memories` virtual file system to Claude with six commands: `view`, `create`, `str_replace`, `insert`, `delete`, and `rename`.
   - Your application owns the backing store (filesystem, database, or encrypted object store) and must enforce path-traversal protection, user consent, TTL expiration, and PII redaction.

### 4.4 CoALA Memory Taxonomy & Python 2026 Ecosystem
The Cognitive Architectures for Language Agents (CoALA) framework divides agent memory into four functional types:

| CoALA Memory Type | What It Stores | Claims AI (`P1`) Example | Persistence Scope |
|---|---|---|---|
| **Working** | Active turn scratchpad & intermediate calculations | Current windshield quote comparison | Single turn / request |
| **Episodic** | Past interaction sequences & outcomes | `CLM-8841` prior adjuster escalation note | Multi-turn / cross-session |
| **Semantic** | Structured domain facts & user preferences | Claimant prefers email; policy `#POL-9921` active | Long-lived (with TTL/consent) |
| **Procedural** | Learned workflows, skills, and tool-use heuristics | Escalate to SIU when invoice dates conflict | Versioned app/agent config |

- **When memory is unnecessary:** Do **not** add persistent memory to stateless single-turn tasks (such as one-shot claim extraction or isolated document classification). Cross-session memory adds retrieval latency, compliance scope, and stale-fact contamination with zero benefit when each request is self-contained.
- **Python 2026 Ecosystem:**
  - `mem0ai`: Vector + graph store using overwrite-in-place updates for user/agent facts.
  - `langmem`: LangGraph store-backed JSON + embeddings memory primitives.
  - `letta-client`: OS-inspired core memory blocks (in-context editable RAM) paired with archival storage.
  - `graphiti-core` / `zep-cloud`: Bi-temporal knowledge graph preserving `valid_from` and `valid_to` timestamps on edges so superseded facts (e.g., an updated policy deductible) remain auditable rather than silently overwritten.

*Sources: `SRC-011`, `SRC-013`, `SRC-051`.*

Now let us see how these four invariants—budget assembly, cache layout validation, safe compaction, and redacted CoALA memory—fit together in Python 3.12+.

---

## 5. Engineering patterns and implementation

### Recommended Python 3.12+ patterns

#### Pattern 1: Guarded Live API Pattern (`anthropic>=2.14.0`)
Keep static `tools` and `system` prefixes at the top with `1h` or `5m` breakpoints, and validate layouts locally before calling the API:

```python
# PSEUDOCODE: Requires live ANTHROPIC_API_KEY and `anthropic>=2.14.0`
import anthropic

client = anthropic.Anthropic(max_retries=2, timeout=30.0)

response = client.messages.create(
    model="claude-sonnet-5-5",  # 512-token cache floor (SRC-009)
    max_tokens=1024,
    system=[
        {
            "type": "text",
            "text": "<instructions>Claims triage policy (>512 tokens)...</instructions>",
            "cache_control": {"type": "ephemeral", "ttl": "1h"},
        }
    ],
    messages=[{"role": "user", "content": "Check windshield coverage for CLM-8841."}],
)
```

#### Pattern 2: Offline Reference Architecture ([context_manager.py](./context_manager.py))
Our runnable Python 3.12+ module implements four production building blocks for `P1` (*Insurance Claims AI*) that work together before any request leaves your service:

```python
from datetime import datetime, timezone
from context_manager import (
    CacheBreakpoint, CoALAMemoryStore, CoALAMemoryType,
    ContextBudgetAssembler, ContextSegment, PromptCacheLayoutValidator,
    Provenance, SafeCompactionGuard,
)

# 1. Assemble context within the attention budget (pinned rules stay, stale tools drop)
assembler = ContextBudgetAssembler(max_context_tokens=200, reserve_output_tokens=44)
assembled = assembler.assemble([
    ContextSegment("sys", Provenance.SYSTEM_POLICY, "Claims policy", 20, pinned=True),
    ContextSegment("old_tool", Provenance.TOOL_OUTPUT, "Stale payload", 180, priority=10),
])

# 2. Validate prompt-cache prefix order, TTL order (1h -> 5m), and model token floor
cache_report = PromptCacheLayoutValidator.validate(
    model_id="claude-sonnet-5-5",
    breakpoints=[
        CacheBreakpoint("tools", 640, ttl="1h"),
        CacheBreakpoint("system", 800, ttl="5m"),
    ],
)

# 3. Store cross-session facts with consent, TTL, and automatic PII redaction
memory = CoALAMemoryStore()
memory.create("/memories/clm_8841.txt", "Claimant SSN 123-45-6789, glass deductible $250.",
              memory_type=CoALAMemoryType.EPISODIC, consent_granted=True,
              ttl_seconds=86400, now=datetime.now(timezone.utc))

# 4. Compact long histories without splitting tool_use / tool_result pairs
guard = SafeCompactionGuard()
safe_result = guard.compact(turns, requested_cut_index=2, summary_text="Prior triage summary.")
```

Each class enforces one failure-prevention invariant: `ContextBudgetAssembler` protects pinned instructions, `PromptCacheLayoutValidator` catches silent under-floor bypasses and `400` TTL/slot errors, `CoALAMemoryStore` blocks path traversal and unconsented PII writes, and `SafeCompactionGuard` snaps compaction cut points past open `tool_use` blocks.

### Worked example
Run the syntax check, 11-test `unittest` suite, and `P1` walkthrough directly from the repository root:

```bash
python -m py_compile 03-CONTEXT-ENGINEERING/context_manager.py 03-CONTEXT-ENGINEERING/tests/test_context_manager.py
python -m unittest discover -s 03-CONTEXT-ENGINEERING/tests -v
python 03-CONTEXT-ENGINEERING/context_manager.py
```

Observed output:
```text
Ran 11 tests in 0.001s

OK
Assembled 3/4 segments (44/200 tokens).
Dropped old_tool: budget_exceeded(needed=235, remaining=156)
Cache valid for claude-sonnet-5-5 (floor=512): 2 active, write_mult=2.0x
Stored memory: Adjuster note: claimant SSN [REDACTED_SSN], email [REDACTED_EMAIL], glass deductible $250.
Compaction requested_cut=2 -> safe_cut=3
```

Notice how each guard acts before an API call is sent: `old_tool` is evicted to protect the attention budget, the `512`-token floor and `1h -> 5m` TTL order are verified locally, PII is redacted before persistence, and `requested_cut=2` snaps to `safe_cut=3` to keep `tool_use` and `tool_result` paired. Next, let us compare when to use each context mechanism.

---

## 6. Alternatives and trade-offs

### Decision guide

| Option | Best When | Avoid When | Cost & Latency | Reliability & Complexity | Security & Ops Impact |
|---|---|---|---|---|---|
| **Prompt Caching (`5m` / `1h`)** | Static `tools` + `system` >= model floor (`512`–`4,096`) reused across turns | Dynamic per-request tokens at start of prefix | `1.25x`/`2.0x` write, `0.1x` read; cuts prefill TTFT | Low complexity; requires deterministic serialization | Zero extra storage; watch `400` on >4 breakpoints or TTL order |
| **Context Editing (`clear_tool_uses_20250919`)** | Long tool-heavy loops where old `tool_result`s bloat context | Workflows needing full verbatim audit of earlier tool outputs | Drops stale tokens without extra LLM summary call | Medium; never mutate preserved thinking blocks | Beta feature; check cloud parity before relying on it |
| **Compaction (`compact-2026-01-12` / `09-04`)** | Multi-turn conversations exceeding working budget needing narrative continuity | Combining with context editing (`01-12` conflict) or unaligned tool pairs | Adds summarization compute; shrinks future turn costs | Medium-high; requires safe `tool_use`/`tool_result` boundary | Beta; signed summary blocks preserve continuity |
| **CoALA / `memory_20250818` Store** | Cross-session preferences, episodic history, or bi-temporal facts | Stateless single-turn extraction/classification | Retrieval + storage overhead per session | High; requires TTL, schema, and conflict resolution | High compliance surface: requires consent + PII redaction |
| **Stateless Single-Turn** | Isolated document extraction, triage, or batch classification | Multi-turn adjuster investigations | Lowest operational overhead | Highest predictability; zero state drift | Minimal privacy/retention footprint |

**Decision rule:** Start stateless. Add **prompt caching** first for static `tools`/`system` prefixes above the model floor. Add **context editing** or **compaction** only when multi-turn traces exceed ~40–60% of the effective attention budget, and add **CoALA persistent memory** only when cross-session state demonstrably improves task success and is backed by consent, TTL, and PII redaction.

When any of these boundaries—floors, TTL ordering, tool pairing, or mutual exclusions—are violated in production, they produce distinct failure signatures. The next section walks through how to diagnose and fix them.

---

## 7. Production and failure modes

### Production concerns & failure scenarios

1. **Silent Prompt Cache Bypass (`cache_creation_input_tokens == 0`)**
   - **Symptom:** Monthly input token spend is ~10x higher than projected despite passing `cache_control={"type": "ephemeral"}`.
   - **Evidence:** API usage metadata reports `cache_creation_input_tokens: 0` and `cache_read_input_tokens: 0` on `claude-opus-4-6`.
   - **Root cause:** The cached prefix is `2,200` tokens, which is below `claude-opus-4-6`'s **`4,096`-token minimum floor** (`SRC-009`), so the API silently bypasses caching without raising an error.
   - **Immediate remediation & permanent fix:** Consolidate `tools` + `system` above `4,096` tokens or switch to a `512`-floor model (`claude-sonnet-5-5`). Run `PromptCacheLayoutValidator.validate()` in CI.
   - **Regression test & monitoring:** Unit test asserting `len(report.silent_bypass_breakpoints) == 0`; alert when `cache_read_input_tokens / input_tokens < 0.5` on steady-state traffic.

2. **`400 Bad Request` on Mixed TTLs or Automatic Caching Slot Overflow**
   - **Symptom:** Requests fail with HTTP `400` after a developer adds a `1h` cache breakpoint on `messages` or enables top-level automatic caching.
   - **Evidence:** `400 invalid_request_error` citing `cache_control` TTL ordering or >4 breakpoints.
   - **Root cause:** A `5m` breakpoint in `system` preceded a `1h` breakpoint in `messages`, or top-level `cache_control` was enabled while 4 explicit breakpoints were already set (`SRC-009`).
   - **Immediate remediation & permanent fix:** Place `1h` breakpoints strictly before `5m` breakpoints, and reserve at least one slot if using automatic caching.
   - **Regression test & monitoring:** `test_max_four_breakpoints_and_auto_cache_conflict` and `test_prefix_order_and_ttl_ordering_enforced`; alert on any `4xx` spike after config deploys.

3. **Orphaned `tool_use` After Compaction (`400 Bad Request`)**
   - **Symptom:** Multi-turn tool-calling sessions crash mid-investigation right after history compaction runs.
   - **Evidence:** `400 Bad Request`: `tool_use` block without a matching `tool_result` in the next user message.
   - **Root cause:** A naive `turns[-N:]` slice or fixed-index cut landed between an assistant `tool_use` turn and its user `tool_result` turn (`SRC-011`).
   - **Immediate remediation & permanent fix:** Route all compaction through `SafeCompactionGuard.compact()` so cut points snap past open `tool_use` IDs.
   - **Regression test & monitoring:** `test_snaps_cut_point_to_avoid_orphaning_tool_use`; log `requested_cut_index != safe_cut_index` events.

4. **Combining Threshold Compaction with Context Editing**
   - **Symptom:** Enabling `compact-2026-01-12` alongside `clear_tool_uses_20250919` fails immediately.
   - **Evidence:** HTTP `400` rejecting `context_management.edits` combination.
   - **Root cause:** Threshold compaction (`compact-2026-01-12`) and context editing (`context-management-2025-06-27`) are mutually exclusive in a single request (`SRC-011`).
   - **Immediate remediation & permanent fix:** Choose one strategy per request profile and enforce `SafeCompactionGuard.validate_feature_combination()` at startup.
   - **Regression test & monitoring:** `test_threshold_compaction_and_context_editing_mutually_exclusive`.

### Common mistakes
- **Placing dynamic timestamps or user IDs at the start of `system`:** Busts the entire `tools -> system -> messages` cache prefix on every request.
- **Modifying or dropping preserved thinking blocks:** Triggers `400` when `clear_thinking_20251015` or multi-turn thinking is active.
- **Writing unredacted user text to `/memories`:** Persists SSNs, emails, and card numbers indefinitely without consent or TTL.

*Sources: `SRC-009`, `SRC-011`.*

---

## 8. Claude ecosystem and current platform specifics

- **Verification Status & Date (`2026-11-30`):**
  - Prompt Caching (`cache_control`, `5m` & `1h` TTLs, automatic caching, `512`/`1,024`/`2,048`/`4,096` floors): **`GA`** (`SRC-009`).
  - Context Editing (`context-management-2025-06-27`: `clear_tool_uses_20250919`, `clear_thinking_20251015`): **`Beta`** (`SRC-011`).
  - Threshold Compaction (`compact-2026-01-12`) & On-Demand Compaction (`compact-2026-09-04`): **`Beta`** (`SRC-011`).
  - Memory Tool (`memory_20250818`): **`Beta`** (`SRC-011`).

### Cloud Parity Matrix (`SRC-009`, `SRC-011`, `SRC-013`)

| Capability | Anthropic Direct API | Amazon Bedrock | Google Vertex AI | Microsoft Foundry |
|---|---|---|---|---|
| **Prompt Caching (`5m` / `1h` / Auto)** | GA (`SRC-009`) | Supported via `InvokeModel` / `mantle`; **NOT** supported via Bedrock `Converse` for native Anthropic headers (`SRC-013`) | Supported via native Messages integration (`SRC-013`) | Supported on native Messages endpoint (`SRC-013`) |
| **Context Editing & Compaction (`compact-2026-*`)** | Beta (`SRC-011`) | Supported via `InvokeModel` / `mantle`; not `Converse` (`SRC-013`) | Native Messages supported; **rollout lag noted on some regional endpoints** (`SRC-013`) | Native Messages supported; **unrelated features (dynamic filtering, Agent Skills, programmatic tool calling, Files API) return `400`** (`SRC-013`) |
| **Memory Tool (`memory_20250818`)** | Beta (`SRC-011`) | Supported via `InvokeModel` / `mantle` (`SRC-013`) | Native Messages supported; check regional endpoint rollout (`SRC-013`) | Native Messages supported (`SRC-013`) |

---

## 9. Hands-on exercises

### 9.1 Beginner warm-up
- **Setup & Goal:** Run `python 03-CONTEXT-ENGINEERING/context_manager.py` and inspect `PromptCacheLayoutValidator.validate()`. Change `cumulative_prefix_tokens` on the `tools` breakpoint from `640` to `400` on `claude-sonnet-5-5`, then test the same `640`-token prefix on `claude-opus-4-6`.
- **Acceptance criteria & expected output:** `400` tokens on `claude-sonnet-5-5` (floor `512`) and `640` tokens on `claude-opus-4-6` (floor `4,096`) both produce `0` errors and appear in `report.silent_bypass_breakpoints` with `estimated_write_multiplier == 1.0`.

### 9.2 Core implementation exercise
- **Setup & Goal:** Extend `CoALAMemoryStore` in [context_manager.py](./context_manager.py) to add a `search(query: str, memory_type: CoALAMemoryType | None = None)` method that returns non-expired matching records sorted by `updated_at` descending, and integrate it into `ContextBudgetAssembler` as `Provenance.COALA_MEMORY` segments.
- **Acceptance criteria, test instructions & solution rubric:** Add at least 2 unit tests in [tests/test_context_manager.py](./tests/test_context_manager.py) verifying expired records are excluded from `search()` and retrieved memories respect `available_budget`.
  - **Pass:** `search()` purges expired records, filters by `memory_type`, and `python -m unittest discover -s 03-CONTEXT-ENGINEERING/tests -v` passes with `0` failures.
  - **Partial:** `search()` works for active records but forgets `_purge_expired()` or lacks budget integration tests.
  - **Fail:** Expired or unconsented records leak into context assembly, or `unittest` fails.

### 9.3 Debugging or failure exercise
- **Broken artifact / failure symptom:** A production claims agent throws `400 Bad Request` intermittently after 12 turns. Inspection shows: (1) `breakpoints = [("tools", 0, 700, "5m"), ("system", 0, 1400, "1h")]` with `auto_cache=True` and 4 explicit slots; (2) a custom compaction slice `turns[4:]` starts with a user `tool_result` block.
- **Diagnosis & fix rubric:** Identify all three defects (`5m` before `1h`, `auto_cache` with 4 explicit slots, and orphaned `tool_result`), fix them using `PromptCacheLayoutValidator` and `SafeCompactionGuard`, and verify with unit tests.

### 9.4 Architecture decision exercise
- **Constraints & SLA:** Your Insurance Claims AI (`P1`) handles 30,000 multi-turn adjuster sessions/day (average 18 turns, heavy PDF/tool outputs) plus 20,000 stateless single-turn intake classifications/day. Budget requires minimizing input token spend while preserving auditability of deductible changes over time.
- **Required ADR / trade-off rubric:** Write a 1-page ADR justifying: (a) stateless single-turn intake with `1h` prompt caching on `tools -> system`, (b) multi-turn adjuster sessions using `compact-2026-09-04` (or `clear_tool_uses_20250919`) with `SafeCompactionGuard`, and (c) bi-temporal `graphiti-core`/`zep-cloud` vs. overwrite-in-place `mem0ai` for deductible history.

### 9.5 Stretch challenge
- **Extended production constraint:** Extend `SafeCompactionGuard` to support **token-threshold triggering** (auto-compacting oldest turns whenever total turn tokens exceed `75%` of `available_budget`) and add a `bi_temporal` mode (`valid_from`, `valid_to`) to `MemoryRecord` so updating a claim deductible preserves historical versions instead of overwriting in place.
- **Validation criteria:** All existing 11 tests plus >= 3 new tests pass offline via `python -m unittest discover -s 03-CONTEXT-ENGINEERING/tests -v` in `< 1s`.

### Completion gate
Verify all 7 criteria before marking `M03` complete:
1. Explain attention budget, context rot, and prompt-cache prefix evaluation in plain language.
2. Implement priority/provenance budgeting, cache validation, CoALA memory, and compaction safety in Python 3.12+ ([context_manager.py](./context_manager.py)).
3. Pass all `unittest` cases (`python -m unittest discover -s 03-CONTEXT-ENGINEERING/tests -v`).
4. Diagnose silent cache bypasses, `400` TTL/slot errors, and orphaned `tool_use` compaction failures.
5. Complete the Exercise 9.4 ADR with explicit cost, latency, and bi-temporal audit trade-offs.
6. Pass Section 12 closed-book Q&A and all 3 scenarios.
7. Integrate `ContextBudgetAssembler` + `CoALAMemoryStore` into your `P1` (*Structured Business Assistant*) deliverable.

---

## 10. Certification lens

### Developer certification lens (`CCDV-F` / `CCDV-P`)
- **Prompt Caching Precision (`SRC-009`):** Memorize prefix evaluation order (`tools -> system -> messages`), max `4` explicit breakpoints, `1h` before `5m` TTL ordering, automatic caching `400` when 4 explicit slots are full, and the four model token floors (`512`, `1,024`, `2,048`, `4,096`) where under-floor blocks silently bypass caching (`cache_creation_input_tokens == 0`).
- **Context Management & Compaction (`SRC-011`):** Know that `compact-2026-01-12` cannot be combined with `context-management-2025-06-27`, modifying/dropping preserved thinking blocks returns `400`, compaction cut points must never orphan `tool_use`/`tool_result`, and `memory_20250818` exposes `view`, `create`, `str_replace`, `insert`, `delete`, `rename`.

### Architect certification lens (`CCAR-P`)
- **Cloud Parity & Portability (`SRC-013`):** Account for Bedrock `InvokeModel`/`mantle` vs. `Converse` limitations, Vertex AI regional rollout lag on `memory_20250818`/compaction, and Microsoft Foundry `400` exclusions before committing to a multi-cloud context architecture.
- **Memory Governance & Cost (`SRC-051`):** Know when to reject persistent memory (stateless single-turn tasks), require consent/TTL/PII redaction on `/memories`, and choose bi-temporal graphs (`graphiti-core`/`zep-cloud`) over overwrite-in-place stores (`mem0ai`) when regulatory auditability is required.

---

## 11. Summary and refresher

- **Key takeaways:**
  - Context is a finite **attention budget**; evict low-priority stale tool outputs before context rot degrades accuracy.
  - Prompt caching evaluates `tools -> system -> messages` with max `4` breakpoints, `1h` (`2.0x` write) before `5m` (`1.25x` write), `0.1x` reads, and model-specific minimum token floors (§4.2) below which caching silently bypasses.
  - Never combine `compact-2026-01-12` with `context-management-2025-06-27`, never mutate preserved thinking blocks, and never split `tool_use` from `tool_result` during compaction.
  - Use CoALA taxonomy (`Working`, `Episodic`, `Semantic`, `Procedural`) with consent, TTL, and PII redaction—and skip persistent memory entirely for stateless single-turn tasks.
- **Rules of thumb & decision checklist:**
  - [ ] Are static `tools` and `system` placed first, free of per-request timestamps?
  - [ ] Does the cached prefix meet the target model's minimum token floor (§4.2)?
  - [ ] Are `1h` breakpoints placed before `5m` breakpoints, with `<= 4` total slots?
  - [ ] Does compaction snap cut points to keep `tool_use` and `tool_result` paired?
  - [ ] Are `/memories` writes gated by consent, TTL, path normalization, and PII redaction?
- **Common traps:** Assuming `cache_control` errors when below the token floor (it silently bypasses); enabling automatic caching on top of 4 explicit breakpoints (`400`); adding persistent memory to stateless classifiers.

### Resources
1. **Prompt Caching** — Anthropic (`T1`, Checked `2026-11-30`, GA): https://platform.claude.com/docs/en/build-with-claude/prompt-caching — Prefix order, 4 breakpoints, TTLs, automatic caching, and model token floors (`SRC-009`).
2. **Effective Context Engineering for AI Agents** — Anthropic (`T1`, Checked `2026-11-30`, Current Guidance): https://www.anthropic.com/research/effective-context-engineering-for-ai-agents — Attention budget, context rot, JIT retrieval, and sub-agent isolation (`SRC-010`).
3. **Context Editing, Compaction & Memory Tool** — Anthropic (`T1`, Checked `2026-11-30`, Beta): https://platform.claude.com/docs/en/build-with-claude/context-editing — `context-management-2025-06-27`, `compact-2026-01-12`, `compact-2026-09-04`, and `memory_20250818` (`SRC-011`).
4. **Cloud Parity (`Bedrock / Vertex AI / Microsoft Foundry`)** — Anthropic (`T1`, Checked `2026-11-30`, GA): https://platform.claude.com/docs/en/build-with-claude/claude-on-amazon-bedrock — Provider endpoint differences and exclusions (`SRC-013`).
5. **CoALA: Cognitive Architectures for Language Agents** — Sumers et al. (`T1`, Checked `2026-11-30`): https://arxiv.org/abs/2309.02427 — Working, Episodic, Semantic, and Procedural memory taxonomy (`SRC-051`).
6. **Anthropic Engineering Blog** — Anthropic (`T1`, Checked `2026-11-30`, Active): https://anthropic.com/engineering — Production engineering deep dives on agentic loops and context engineering (`SRC-070`).
7. **OpenAI Cookbook** — OpenAI (`T1`, Checked `2026-11-30`, Active): https://developers.openai.com/cookbook — Production Python recipes for session state, context optimization, and agent workflows (`SRC-072`).

---

## 12. Knowledge check and Q&A

### Questions

**Q1 (Prompt Caching — Objective 1 & 4):** You enable `cache_control={"type": "ephemeral"}` on a `1,600`-token `system` prompt using `claude-opus-4-6`. The request succeeds (`200 OK`), but `cache_creation_input_tokens` is `0`. Why?
- A) `claude-opus-4-6` does not support prompt caching
- B) `1,600` tokens is below `claude-opus-4-6`'s `4,096`-token minimum floor, so caching silently bypasses without error
- C) `cache_control` requires `"ttl": "1h"` on `claude-opus-4-6`
- D) `system` prompts cannot be cached unless `messages` is empty

**Q2 (Cache Breakpoints — Objective 5):** Your request already has `4` explicit `cache_control` breakpoints across `tools`, `system`, and `messages`. You then enable top-level automatic caching (`cache_control={"type": "ephemeral"}`). What happens?
- A) The API silently ignores automatic caching
- B) The API replaces the oldest breakpoint automatically
- C) The API returns `400 Bad Request` because all 4 explicit slots are already occupied
- D) Automatic caching doubles the TTL to `2h`

**Q3 (TTL Ordering — Objective 5):** Which prompt-cache TTL layout is valid in a single request?
- A) `tools` (`5m`) -> `system` (`1h`)
- B) `tools` (`1h`) -> `system` (`5m`)
- C) `messages` (`1h`) -> `tools` (`5m`)
- D) `system` (`5m`) -> `tools` (`1h`)

**Q4 (Model Floors — Objective 4):** Which model group has a `512`-token minimum prompt-cache threshold?
- A) `claude-opus-4-6` and `claude-haiku-4-5`
- B) `claude-opus-4-7`
- C) `claude-opus-5-5`, `claude-sonnet-5-5`, `claude-haiku-5-5`, Fable `5.2`/`5.1`, and Mythos `5.2`/`5.1`
- D) `claude-sonnet-4` and `claude-opus-4-1`

**Q5 (Context Editing & Compaction — Objective 5):** Why does a request enabling both `compact-2026-01-12` (threshold compaction) and `context-management-2025-06-27` (`clear_tool_uses_20250919`) fail?
- A) `clear_tool_uses_20250919` is only for `memory_20250818`
- B) Threshold compaction (`compact-2026-01-12`) cannot be combined with context editing in the same request
- C) Compaction requires `claude-opus-4-7` exclusively
- D) Context editing disables `tools`

**Q6 (Compaction Safety — Objective 3 & 5):** What invariant must every compaction cut point enforce?
- A) It must cut inside an assistant `thinking` block
- B) It must never leave an open `tool_use` block separated from its matching `tool_result` block
- C) It must always remove the `system` prompt
- D) It must convert all JSON schemas to XML

**Q7 (Thinking Blocks — Objective 5):** Under `clear_thinking_20251015`, what happens if client code manually edits or drops preserved thinking blocks from prior assistant turns?
- A) The model ignores the edit and regenerates thinking silently
- B) The API returns `400 Bad Request`
- C) Prompt caching automatically repairs the block
- D) Latency improves by 50%

**Q8 (CoALA & Ecosystem — Objective 2):** Your insurance compliance team requires that updating a claimant's deductible from `$500` to `$250` preserves when `$500` was valid (`valid_from` / `valid_to`) rather than overwriting it in place. Which Python ecosystem pattern fits best?
- A) Overwrite-in-place vector store (`mem0ai` default)
- B) Bi-temporal knowledge graph (`graphiti-core` / `zep-cloud`)
- C) Stateless single-turn prompt with no storage
- D) Ephemeral `5m` prompt cache

**Q9 (Memory Tool & Governance — Objective 3):** Which command set belongs to Anthropic's `memory_20250818` tool, and what must the app enforce?
- A) `SELECT`, `INSERT`, `DROP`; no validation needed
- B) `view`, `create`, `str_replace`, `insert`, `delete`, `rename`; app must enforce `/memories` path safety, consent, TTL, and PII redaction
- C) `read`, `write`, `eval`; executed server-side by Anthropic
- D) `push`, `pop`, `compact`; requires Bedrock `Converse`

**Q10 (Cloud Parity — Objective 6):** You want to use native Anthropic prompt caching and context management on AWS. Which Bedrock API surface supports them, and which does not?
- A) Bedrock `Converse` supports them; `InvokeModel` does not
- B) Bedrock `InvokeModel` / `mantle` supports them; Bedrock `Converse` does not support native Anthropic caching/context-management/memory headers
- C) Neither supports them
- D) Both have identical 100% parity with Microsoft Foundry

### Scenario practice

**Scenario 1 (Easy — Stateless vs. Stateful Memory):**
A teammate proposes attaching `CoALAMemoryStore` (`EPISODIC` + `SEMANTIC`) to a single-turn endpoint that classifies incoming insurance emails into 4 queues (`glass`, `collision`, `bodily_injury`, `fraud_review`). Should you approve or reject persistent memory here? Justify your answer.

**Scenario 2 (Medium — Prompt Cache Cost & `400` Triage):**
Your `claude-opus-4-7` claims service has: `tools` (`900` tokens, `"ttl": "5m"`), `system` (`1,300` tokens, `"ttl": "1h"`), and `messages` (`3,000` tokens, `"ttl": "5m"`). Explain both why the `tools` breakpoint behaves unexpectedly and why the request fails with `400`, then provide the exact corrected layout.

**Scenario 3 (Hard — Multi-Cloud Long-Horizon Agent):**
You are architecting a 30-turn Insurance Claims AI investigator across Anthropic Direct API and Microsoft Foundry, using `compact-2026-09-04` compaction, `memory_20250818` adjuster notes, and `tools` + `system` caching. Design the session-state pipeline, specifying: (1) how `SafeCompactionGuard` prevents `400` tool-pair errors, (2) how `/memories` enforces privacy/TTL, and (3) what Microsoft Foundry `400` exclusions and Vertex AI caveats your multi-cloud router must guard against.

---

### Answer key & distractor rationales

- **Q1: B.**
  - *Key evidence:* `claude-opus-4-6` requires a `4,096`-token minimum prefix (`SRC-009`); blocks below the floor silently bypass caching (`cache_creation_input_tokens == 0`).
  - *Distractors:* A is false (it supports caching at `4,096+`); C is false (`5m` default works); D is false.
  - *Principle:* Always verify prefix token count against the exact model floor.

- **Q2: C.**
  - *Key evidence:* Automatic caching advances a breakpoint on the last cacheable block, but returns `400` if all 4 explicit slots are already occupied (`SRC-009`).
  - *Distractors:* A is false (it does not silently evict slot 1); B is false (the API does not merge slots); D is false (automatic caching does not bypass the 4-slot limit).
  - *Principle:* Automatic caching consumes one of the 4 total breakpoint slots.

- **Q3: B.**
  - *Key evidence:* Prefix evaluation is `tools -> system -> messages`, and `1h` entries must precede `5m` entries (`SRC-009`).
  - *Distractors:* A and D put `5m` before `1h`; C puts `messages` before `tools`.
  - *Principle:* Order both sections (`tools -> system -> messages`) and TTLs (`1h -> 5m`) monotonically.

- **Q4: C.**
  - *Key evidence:* `512`-token floor applies to `claude-opus-5-5`, `claude-sonnet-5-5`, `claude-haiku-5-5`, Fable `5.2`/`5.1`, and Mythos `5.2`/`5.1` (`SRC-009`).
  - *Distractors:* A is `4,096`; B is `2,048`; D is `1,024`.
  - *Principle:* Newer `5.5`/Fable/Mythos tiers lower the caching floor to `512` tokens.

- **Q5: B.**
  - *Key evidence:* `compact-2026-01-12` cannot be combined with `context-management-2025-06-27` in the same request (`SRC-011`).
  - *Distractors:* A is false (`clear_tool_uses_20250919` clears stale `tool_use`/`tool_result` blocks, not `memory_20250818`); C is false (compaction is not exclusive to `claude-opus-4-7`); D is false (context editing manages tool-result history rather than disabling `tools`).
  - *Principle:* Choose either threshold compaction or context editing per request.

- **Q6: B.**
  - *Key evidence:* Compaction cut points must never leave an open `tool_use` without its matching `tool_result` (`SRC-011`).
  - *Distractors:* A causes `400` on thinking blocks; C and D are false.
  - *Principle:* Preserve atomic `tool_use`/`tool_result` pairs across any history slice.

- **Q7: B.**
  - *Key evidence:* Modifying or dropping preserved thinking blocks improperly triggers `400` (`SRC-011`).
  - *Distractors:* A is false (it is not silently ignored or regenerated); C is false (prompt caching does not repair altered thinking blocks); D is false (the request fails with `400` rather than improving latency).
  - *Principle:* Treat preserved thinking blocks as immutable unless cleared by `clear_thinking_20251015`.

- **Q8: B.**
  - *Key evidence:* `graphiti-core` / `zep-cloud` maintain bi-temporal `valid_from`/`valid_to` edges (`SRC-051`).
  - *Distractors:* A overwrites in place; C and D do not persist cross-session history.
  - *Principle:* Use bi-temporal graphs when historical fact validity must be audited.

- **Q9: B.**
  - *Key evidence:* `memory_20250818` defines `view`, `create`, `str_replace`, `insert`, `delete`, `rename` executed against app-managed storage (`SRC-011`).
  - *Distractors:* A is SQL; C is false (it is client/app-managed); D invents commands.
  - *Principle:* `/memories` is a client-governed virtual filesystem requiring consent, TTL, and PII redaction.

- **Q10: B.**
  - *Key evidence:* Bedrock `InvokeModel`/`mantle` supports native Anthropic caching and context management, whereas Bedrock `Converse` does not (`SRC-013`).
  - *Distractors:* A reverses `InvokeModel` and `Converse`; C and D are false.
  - *Principle:* Never assume wrapper APIs (`Converse`) expose provider-native beta/caching headers.

#### Scenario Rubrics
- **Scenario 1:** Reject persistent memory. Single-turn email classification is stateless; adding `CoALAMemoryStore` adds latency, PII compliance scope, and stale-fact contamination with zero accuracy gain. Use `1h`/`5m` prompt caching on the static `system` classification rubric instead.
- **Scenario 2:** Two issues: (1) `tools` (`900` tokens) is below `claude-opus-4-7`'s `2,048`-token floor, so `tools` alone silently bypasses caching (`900 < 2,048`), though cumulative `tools + system` (`2,200`) meets the floor; (2) `tools` (`5m`) precedes `system` (`1h`), which violates `1h`-before-`5m` ordering and returns `400`. Fix: remove the sub-floor breakpoint on `tools` (or set `tools` to `1h` if needed), place `"ttl": "1h"` on `system` (cumulative `2,200 >= 2,048`), and keep `"ttl": "5m"` on `messages`.
- **Scenario 3:** (1) Route every `compact-2026-09-04` cut through `SafeCompactionGuard.compact()` so cut indices snap past any open `tool_use` until its `tool_result` is included, and never combine `compact-2026-01-12` with `context-management-2025-06-27`. (2) Back `memory_20250818` with `CoALAMemoryStore` enforcing `posixpath` normalization, `consent_granted`, `ttl_seconds`, and `redact_pii()`. (3) In the multi-cloud router, allow native Messages caching/context/memory on Anthropic Direct and Microsoft Foundry while blocking Foundry-unsupported features that return `400` (dynamic filtering, Agent Skills, programmatic tool calling, Files API), and gate Vertex AI regional endpoints for `memory_20250818`/compaction rollout availability (`SRC-013`).
