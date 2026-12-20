# Deep-Dive Guide: Multi-Agent Orchestration & Durable Execution (`CCDV-P` Domain 1)

> **Cross-Domain Synthesis:** Connects `S01`–`S04` in [Scenarios.md](./Scenarios.md) and the canonical rules in [D1-Advanced-Agent-Architecture.md](../Domain-Study-Guides/D1-Advanced-Agent-Architecture.md) into one beginner-friendly walkthrough of **Domain 1 (`D1.1`–`D1.4`, `17%` of the scored exam)**. Follow your study sequence in [LEARNING-ACTION-PLAN.md](../LEARNING-ACTION-PLAN.md).

---

## 1. Why This Matters (In Plain English)

At Foundations level, a single Claude prompt inside a tool loop can handle most tasks. In production at scale, however, real workloads run for minutes or hours, inspect dozens of files, call mutating external Application Programming Interfaces (`APIs`), and survive rolling model upgrades and Kubernetes pod restarts. Without strong architectural boundaries, four failures happen almost immediately:

1. **Runaway autonomy:** An agent loop takes 12 turns to execute steps that follow the exact same order 9 times out of 10, occasionally skipping a mandatory check.
2. **Context bleed and bloat:** Passing one giant shared history into every worker mixes unrelated facts and floods the attention window until the model loses track of its goal.
3. **Fragile in-memory state:** A timeout at minute 18 wipes out 17 minutes of completed work—or worse, restarts a step that charges a credit card twice.
4. **Silent cache collapse:** Injecting updated rules into the `system` prompt mid-session destroys Anthropic's prefix cache and triples input-token costs.

**Everyday Analogy — An Operating System Kernel, Worker Processes, and Save-Game Checkpoints:**
Think of a production multi-agent harness like an **operating system (`OS`) kernel**:

- The **supervisor agent** is the kernel scheduler. It breaks a user goal into smaller jobs, enforces safety policies, and combines the final results.
- Each **worker subagent** is an isolated worker process with its own private virtual memory (`messages = []`). It cannot see another worker's scratchpad, and it reports back through a strict typed contract (a clean summary card rather than a 40-page transcript).
- **Durable checkpoints** are like video-game save files written to disk after every boss fight. Each save records which game version you were playing (`model_id` and `harness_version`) and which quests are already finished, so a power outage never forces you to restart from level 1.

### Top 3 `CCDV-P` Domain 1 Mistakes to Watch Out For
1. **Treating a `1M`-token window or `max_turns=25` as a reliability fix:** Larger limits let noisy loops burn more tokens without guaranteeing mandatory steps run.
2. **Combining `compact-2026-01-12` with `clear_tool_uses_20250919`:** Threshold compaction and context editing are mutually exclusive in the same API request and return **HTTP `400`**.
3. **Assuming `/v1/messages` retries or `Idempotency-Key` headers make agent restarts safe:** Model endpoints do not support `Idempotency-Key` for deduplicating side effects, and Software Development Kit (`SDK`) retries do not survive pod restarts.

---

## 2. How the Pieces Fit Together (Two Visual Decision Maps)

### Diagram A: Hub-and-Spoke Isolation vs. Mesh Chatter + Durable Checkpointing

Use a **hub-and-spoke** hierarchy whenever multiple specialists collaborate. Keep a **durable checkpoint** outside process memory, and pair mutating tool calls with application-level idempotency keys.

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    Req["User Request"] --> Hub["Supervisor Kernel\n(Router + Policy)"]
    Hub -->|"Typed Task A"| W1["Worker 1: Legal\n(messages = [])"]
    Hub -->|"Typed Task B"| W2["Worker 2: Security\n(messages = [])"]
    W1 -->|"Finding Card +\nCitations"| Hub
    W2 -->|"Finding Card +\nCitations"| Hub
    Hub -->|"Write After Step"| Ckpt["Durable Checkpoint\n(model_id + step)"]
    Ckpt --> Idem["Idempotency Key\nfor Tool Mutations"]
    Mesh["Anti-Pattern:\nPeer-to-Peer Mesh"] --> Fail["Token Explosion &\nCircular Loops"]
```

### Diagram B: Context-Policy Decision Tree (`D1.4`)

When a long-running session slows down or gets expensive, pick **one** primary context-control mechanism based on the actual bottleneck—never guess or stack incompatible features.

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    Start["Context Growing\nor Too Many Tools?"] --> Q1{"Need > 30 MCP\ntool schemas?"}
    Q1 -->|"Yes"| A1["Use tool_search\n(Load Just-in-Time)"]
    Q1 -->|"No"| Q2{"Need facts across\nseparate sessions?"}
    Q2 -->|"Yes"| A2["Use memory_20250818\n(Cross-Session Store)"]
    Q2 -->|"No"| Q3{"At a logical\nphase boundary?"}
    Q3 -->|"Yes"| A3["compact-2026-09-04\n(On-Demand Summary)"]
    Q3 -->|"No"| Q4{"Only old tool\noutputs bloated?"}
    Q4 -->|"Yes"| A4["clear_tool_uses_\n20250919 (Prune)"]
    Q4 -->|"No"| A5["compact-2026-01-12\n(Alone, Never Paired)"]
    A4 --> Rule["Rule: Never Combine\ncompact-2026-01-12 +\nclear_tool_uses"]
    A5 --> Rule
```

---

## 3. Core Concepts: From Simple to Production

### 3.1 Architecture Selection at Scale: Compile the `92%` Happy Path (`D1.3`)

Many teams start with an autonomous agent because it feels flexible. Over time, production traces often reveal that the agent is actually rediscovering the same fixed script on almost every request.

Consider a billing reconciliation agent running 9–14 turns on `claude-sonnet-5-5` at `$0.42` per invoice. Trace analysis across 20,000 runs shows that:
- **`92%` of invoices** follow the exact same 4-step path (`parse_pdf`, then `lookup_tax`, then `match_po`, then `post_ledger`).
- **`8%` of invoices** are genuine exceptions (missing purchase orders (`POs`) or multi-currency splits).

The winning architecture is a **hybrid compile-down**:
1. **Compile the `92%` happy path into a deterministic Python workflow.** Code enforces the exact step order so `lookup_tax` can never be skipped. Use structured outputs (`output_config={"format": ...}`) only for extraction where a Large Language Model (`LLM`) adds value.
2. **Escalate only the `8%` exceptions to a bounded agent.** Set a tight turn cap (for example, `max_turns=6`) and deterministic `PreToolUse` hooks so unexpected cases stay safe and affordable.

Remember the core trade-off: workflows guarantee bounded latency and zero skipped steps, while agents handle open-ended branching. Evolve in *both* directions based on telemetry.

---

### 3.2 Hub-and-Spoke Isolation & Two-Pass Review (`D1.1`)

When a task genuinely needs multiple specialists (such as analyzing an acquisition target across legal, financial, security, and compliance documents), resist two common traps: stuffing everything into one prompt, or letting agents chat freely in a peer-to-peer mesh.

Instead, enforce a **hub-and-spoke supervisor/worker hierarchy**:
- **Start every worker with `messages = []`.** Subagents must never inherit the supervisor's noisy 48,000-token history. Pass *only* the task specification, explicit identifiers (record IDs, dates, constraints), and the expected output schema.
- **Communicate with typed contracts.** Each worker returns a compact, validated structure (such as a finding card with file paths and line citations) rather than raw tool dumps.
- **Use Python snake_case in `claude-agent-sdk`.** When enabling a supervisor to spawn workers, include `"Agent"` in `allowed_tools` (never TypeScript camelCase `allowedTools`).
- **Use a two-pass pattern for 15+ files.** Stuffing 15 or more files into a single turn causes "lost in the middle" attention decay. Run **Pass 1** with parallel workers generating compact per-file finding cards. Then run **Pass 2** inside the supervisor to synthesize cross-file dependencies and conflicts.
- **Gate irreversible actions with Human-in-the-Loop (`HITL`).** Pause before sending external emails, deleting data, or deploying infrastructure so a human approves the exact arguments.

A handy debugging rule: if every individual worker report is accurate, yet the final synthesized answer drops a required topic, the bug lives in the **supervisor's decomposition or synthesis prompt**, not in the workers.

---

### 3.3 Durable Checkpointing, Model Upgrades & Gateway Idempotency (`D1.2`)

A durable harness assumes the container *will* crash, time out, or get redeployed mid-session. Store a checkpoint after each completed step using a Write-Ahead Log (`WAL`), `LangGraph` `PostgresSaver`, or a durable workflow engine like `Temporal`.

Every checkpoint should record **four essentials**:
1. **Completed step outputs and logical step index** so a restart skips already-finished work.
2. **Exact `model_id` and `harness_version`** so you know which model snapshot and parameter contract created the checkpoint.
3. **Gateway/application-level idempotency keys** for every mutating tool call (such as charging a card or creating a ticket). Because `/v1/messages` does not provide `Idempotency-Key` deduplication for your downstream APIs, your tool gateway must reject duplicate writes sharing the same key.
4. **Verbatim `ThinkingBlock` objects and cryptographic `signature` fields** when replaying assistant turns with extended or adaptive thinking. Modifying or stripping a signature causes an **HTTP `400 Bad Request`**. Also handle `stop_reason == "pause_turn"` on long server-side tool loops by echoing the assistant turn back unchanged so Claude can continue.

#### Surviving a Model Upgrade Mid-Session (`4.6` to `4.7+`/`5.x`)
Suppose a 36-hour research session checkpointed on `claude-sonnet-4-6` using `thinking={"type": "enabled", "budget_tokens": 4096}`. During a rolling deploy, your service upgrades to `claude-sonnet-5-5`. Resuming the old payload verbatim crashes immediately with **HTTP `400`** because Claude `4.7+` and `5.x` **reject `budget_tokens`** (as well as `temperature`, `top_p`, and `top_k`) and Claude `4.6+` rejects assistant prefill.

When upgrading a checkpoint onto `4.7+` or `5.x`, your gateway has two clean options:
- **Pin** the in-flight session to its original `model_id` until it finishes (only if that model has not retired).
- **Normalize** the request payload before calling the new model: strip `budget_tokens` (never pass `budget_tokens` alongside `adaptive`), strip any sampling parameters (`temperature`, `top_p`, `top_k`) and assistant prefill, and replace them with `thinking={"type": "adaptive"}` plus `output_config={"effort": "high"}`.

---

### 3.4 Cache-Safe Instruction Deltas & Context Engineering (`D1.4`)

Anthropic's prompt cache hashes prefixes strictly in **`Tools -> System -> Messages`** order. It also respects model-specific minimum cacheable token floors (`512`, `1,024`, `2,048`, or `4,096` tokens depending on the model tier). Changing a tool schema, editing a single word in `system`, or toggling `output_config.effort` mid-conversation invalidates the prefix cache from that point forward.

To keep cache-hit rates high and transcripts accurate in long sessions:
- **Freeze `Tools` and `System` at turn 0.** Never rewrite the `system` prompt every 5 turns to inject updated lint rules or user state. Instead, append a **cache-safe instruction delta** as a new `user` or `tool` message at the tail of `Messages`.
- **Keep `output_config.effort` constant** across turns that share cached message prefixes.
- **Pin exact case facts outside rolling summaries.** Rolling summarization can quietly round `$149.99` to `~$150` or drop a Universally Unique Identifier (`UUID`). Keep exact IDs, amounts, and deadlines in a dedicated immutable block that compaction never rewrites.
- **Defer large tool catalogs with `tool_search`.** If you expose more than 30 Model Context Protocol (`MCP`) tools, use `tool_search_tool_regex_20251119` or `tool_search_tool_bm25_20251119` so unused schemas stay out of every turn.
- **Respect compaction mutual exclusion.** Never send `compact-2026-01-12` (automatic threshold compaction) and `context-management-2025-06-27` (`clear_tool_uses_20250919` or `clear_thinking_20251015`) in the same API request—that combination returns **HTTP `400`**. Prefer on-demand `compact-2026-09-04` at clean phase boundaries, or `clear_tool_uses_20250919` alone when only stale tool outputs are bloated.
- **Store cross-session facts in `memory_20250818`.** Save durable preferences outside the active conversation window instead of stuffing old transcripts into `system`.

> **Citation Note:** Version behaviors and mutual-exclusion rules above reflect `CCDV-P v1.0` and `RESEARCH/SOURCE-LEDGER.md` (`SRC-013`). Also note that `output_config.format` is incompatible with the Citations API if you combine structured extraction with grounded quotes.

---

## 4. Worked Before/After Comparison Table

| Dimension | Before (Fragile Prototype) | After (Production `D1` Architecture) | Operational Impact |
|---|---|---|---|
| **Billing Agent (`S01`)** | Autonomous 9–14 turn loop on `100%` of invoices; `$0.42`/run, `11%` failure rate from skipped `lookup_tax`. | Deterministic 4-step workflow for `92%` happy path + bounded agent (`max_turns=6`) for `8%` exceptions. | Eliminates skipped steps on `92%` of volume and cuts LLM round-trips by roughly `75%`. |
| **Due-Diligence Team (`S02`)** | Full `48K` parent history copied to 4 workers; in-memory state lost on minute-18 timeout. | Hub-and-spoke workers start with `messages = []`, return typed schemas, and write durable checkpoints per worker. | Zero cross-domain leak; restarts resume only the failed `security` worker. |
| **Rolling Model Upgrade (`S03`)** | Resumes `claude-sonnet-4-6` checkpoint with `budget_tokens=4096` verbatim on `claude-sonnet-5-5`. | Stores `model_id` and `harness_version`; gateway normalizes to `thinking={"type": "adaptive"}` + `effort`. | Eliminates HTTP `400` rollout crashes while preserving active sessions. |
| **Long Engineering Chat (`S04`)** | Rewrites `system` every 5 turns; loads 48 MCP tools upfront; mixes `compact-2026-01-12` + `clear_tool_uses_20250919`. | Freezes `Tools -> System`; appends rule deltas as `user` messages; uses `tool_search` + `compact-2026-09-04`. | Restores prefix cache hits, stops HTTP `400` errors, and keeps exact case facts pinned. |

---

## 5. Concise Runnable Python 3.12+ Example

This self-contained standard-library script demonstrates **all four Domain 1 pillars** together: an isolated worker task starting with `messages = []`, pinned `CaseFacts`, a durable checkpoint with `model_id` and `harness_version`, gateway normalization from `budget_tokens` to `adaptive` thinking + `effort` on `4.7+`/`5.x`, and a gateway idempotency guard for mutating tool calls.

```python
from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import json
from typing import Any


@dataclass(frozen=True)
class CaseFacts:
    """Exact identifiers kept outside rolling compaction summaries."""

    invoice_id: str
    exact_amount_usd: str  # Stored as exact string so compaction never rounds it


@dataclass(frozen=True)
class IsolatedWorkerTask:
    """Typed contract dispatched to a hub-and-spoke worker (starts with messages=[])."""

    worker_name: str
    objective: str
    facts: CaseFacts
    messages: tuple[dict[str, str], ...] = ()  # Always empty by default


@dataclass
class DurableCheckpoint:
    """Persisted step state with model/harness version pinning."""

    session_id: str
    model_id: str
    harness_version: str
    completed_steps: dict[str, dict[str, Any]] = field(default_factory=dict)
    seen_idempotency_keys: set[str] = field(default_factory=set)


def normalize_request_for_model(payload: dict[str, Any], target_model: str) -> dict[str, Any]:
    """Upgrade legacy 4.6 thinking/sampling payloads cleanly for Claude 4.7+ and 5.x."""
    normalized = dict(payload)
    is_modern = any(tag in target_model for tag in ("4-7", "4.7", "5-5", "5.5", "5."))
    if is_modern:
        thinking = normalized.get("thinking", {})
        if isinstance(thinking, dict) and "budget_tokens" in thinking:
            # Never pass budget_tokens alongside adaptive on 4.7+ / 5.x (HTTP 400).
            normalized["thinking"] = {"type": "adaptive"}
            normalized.setdefault("output_config", {"effort": "high"})
        for removed_param in ("temperature", "top_p", "top_k"):
            normalized.pop(removed_param, None)
    normalized["model"] = target_model
    return normalized


def execute_mutation_once(
    checkpoint: DurableCheckpoint,
    step_name: str,
    args: dict[str, Any],
) -> dict[str, Any]:
    """Enforce application-level idempotency so checkpoint replay never double-writes."""
    raw = json.dumps({"step": step_name, "args": args}, sort_keys=True)
    idem_key = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]
    if idem_key in checkpoint.seen_idempotency_keys:
        return checkpoint.completed_steps[step_name]

    # Simulate side-effecting write and persist key + result in the same checkpoint step.
    result = {"status": "committed", "idempotency_key": idem_key, "args": args}
    checkpoint.seen_idempotency_keys.add(idem_key)
    checkpoint.completed_steps[step_name] = result
    return result


if __name__ == "__main__":
    facts = CaseFacts(invoice_id="INV-90421", exact_amount_usd="149.99")
    task = IsolatedWorkerTask("tax_worker", "Verify state tax code", facts)
    ckpt = DurableCheckpoint("sess-001", "claude-sonnet-4-6", "v2.3.0")

    legacy_req = {
        "model": "claude-sonnet-4-6",
        "thinking": {"type": "enabled", "budget_tokens": 4096},
        "temperature": 0.2,
    }
    upgraded_req = normalize_request_for_model(legacy_req, "claude-sonnet-5-5")
    first_write = execute_mutation_once(ckpt, "post_ledger", {"invoice": facts.invoice_id})
    replay_write = execute_mutation_once(ckpt, "post_ledger", {"invoice": facts.invoice_id})

    assert task.messages == ()
    assert "budget_tokens" not in upgraded_req["thinking"]
    assert upgraded_req["thinking"] == {"type": "adaptive"}
    assert "temperature" not in upgraded_req
    assert first_write == replay_write
    print("All D1 invariants verified:", json.dumps(upgraded_req), replay_write["idempotency_key"])
```

---

## 6. Common Exam Traps & Look-Alike Pairs

| Look-Alike Pair | When to Choose the First | When to Choose the Second | Classic Exam Trap |
|---|---|---|---|
| **Deterministic workflow vs. bounded autonomous agent** | Steps are repeatable across `> 90%` of requests and order must never be skipped. | Branching depth or tool sequence is genuinely unpredictable (e.g., the `8%` exception tail). | Keeping an agent running 14 turns because "it works most of the time" instead of compiling the happy path into code. |
| **Hub-and-spoke vs. peer-to-peer mesh** | Parallel specialists need clean isolation, clear auditability, and predictable token spend. | Almost never in production enterprise systems where circular loops create runaway cost. | Giving every worker the full 48K parent transcript or letting workers message each other freely. |
| **`clear_tool_uses_20250919` vs. `compact-2026-01-12` vs. `compact-2026-09-04`** | Only stale tool outputs are bloated; preserve exact conversation turns. | `compact-2026-01-12` auto-summarizes at a token threshold (alone). `compact-2026-09-04` summarizes on demand at phase boundaries. | Combining `compact-2026-01-12` and `clear_tool_uses_20250919` in the same request triggers **HTTP `400`**. |
| **`tool_search` vs. `memory_20250818`** | You have `> 30` MCP tool schemas bloating every turn inside one session. | You need durable user preferences or facts remembered *across separate sessions*. | Stuffing 50 tool definitions or old session logs into the `system` prompt. |
| **System-prompt mutation vs. tail message delta** | Never mutate `system` mid-session if you rely on prompt caching. | Append updated rules or state changes as a new `user` or `tool` message at the end of `Messages`. | Paying `2.0x` for a 1-hour cache TTL while rewriting `system` every 5 turns. |

---

## 7. Quick Self-Test (`4` Collapsible Exam Drills)

<details>
<summary><strong>Q1 (D1.3):</strong> An invoice agent runs 11 turns on <code>claude-sonnet-5-5</code> and skips <code>lookup_tax</code> on 9% of runs. Traces show 92% of invoices follow <code>parse_pdf -&gt; lookup_tax -&gt; match_po -&gt; post_ledger</code>. What is the best fix?</summary>

- **A.** Upgrade the autonomous agent to `claude-opus-5-5` with `effort="max"` and add five few-shot examples.
- **B.** Raise `max_turns` from 14 to 25 so the model has more chances to catch skipped steps.
- **C.** Compile the `92%` common path into a deterministic Python workflow and route only the `8%` exceptions to a bounded agent.
- **D.** Switch the entire open-ended agent loop to `claude-haiku-5-5` to cut cost per turn.

**Correct Answer:** `C`
- **Domain & Main Topic:** `D1.3` — Architecture Selection at Scale (Workflow vs. Agent Evolution).
- **Why Correct:** Compiling the dominant `92%` path into code enforces mandatory step ordering deterministically while reserving the bounded agent (`max_turns=6`) for genuine multi-currency or missing-PO exceptions.
- **Why Other Options Are Incorrect:**
  - `A`: Upgrading to Opus with `effort="max"` increases cost and latency while leaving step ordering probabilistic.
  - `B`: Raising `max_turns` lets failing loops burn more tokens without guaranteeing `lookup_tax` runs.
  - `D`: A smaller model in an open loop still skips mandatory steps and performs worse on the `8%` complex exceptions.
- **When to Pick Which (Exam Hint):** Whenever traces show `~90%+` of agent runs follow a fixed sequence, pick the **hybrid workflow + bounded exception agent** option.
</details>

<details>
<summary><strong>Q2 (D1.1 / D1.2):</strong> A 4-worker due-diligence orchestrator copies its 48K history to every worker and keeps state in memory. When the security worker times out at minute 18, everything restarts. What fixes both issues?</summary>

- **A.** Combine all four workers into one single-agent prompt using a `1M`-token context window.
- **B.** Dispatch parallel workers with `messages = []` and typed schemas, and write a durable checkpoint after each completed worker (plus idempotency keys for mutations).
- **C.** Increase the Anthropic SDK `timeout` to 1,800 seconds and set `max_retries=5` without persistence.
- **D.** Raise `output_config={"effort": "max"}` on the supervisor so it ignores leaked clauses from other workers.

**Correct Answer:** `B`
- **Domain & Main Topic:** `D1.1` / `D1.2` — Context-Isolated Parallel Subagents & Durable Checkpointing.
- **Why Correct:** Empty worker histories (`messages = []`) eliminate cross-domain bleed, typed schemas keep synthesis clean, and per-worker durable checkpoints let restarts resume only the failed `security` worker.
- **Why Other Options Are Incorrect:**
  - `A`: Merging workers removes parallelism, worsens attention drift, and still loses all progress on timeout.
  - `C`: SDK retries cannot survive process crashes or Kubernetes pod restarts at minute 18.
  - `D`: Higher effort treats the symptom at extra cost instead of fixing worker isolation and state persistence.
- **When to Pick Which (Exam Hint):** Pair **isolation (`messages = []` + typed contract)** with **external durable state + idempotency keys** whenever workers time out or share polluted context.
</details>

<details>
<summary><strong>Q3 (D1.2):</strong> During a rollout from <code>claude-sonnet-4-6</code> (with <code>budget_tokens: 4096</code>) to <code>claude-sonnet-5-5</code>, resumed checkpoints immediately fail with HTTP <code>400</code>. What is the right architectural fix?</summary>

- **A.** Store `model_id` and `harness_version` in checkpoints; pin active sessions or normalize `budget_tokens` to `thinking={"type": "adaptive"}` plus `output_config={"effort": ...}` (stripping sampling params).
- **B.** Send both `thinking={"type": "adaptive"}` and `budget_tokens=4096` together for backward compatibility.
- **C.** Catch HTTP `400` and retry five times with exponential backoff.
- **D.** Delete all active checkpoints during every model deployment.

**Correct Answer:** `A`
- **Domain & Main Topic:** `D1.2` — Durable Checkpointing Across Model Version Upgrades.
- **Why Correct:** Claude `4.7+` and `5.x` reject `budget_tokens` (and `temperature`/`top_p`/`top_k`). Pinning `model_id` lets active sessions finish cleanly, while gateway normalization safely migrates payloads onto newer models.
- **Why Other Options Are Incorrect:**
  - `B`: Including `budget_tokens` triggers HTTP `400` on `4.7+`/`5.x` even when `adaptive` is also set.
  - `C`: Deterministic HTTP `400` validation errors never succeed on retry.
  - `D`: Deleting checkpoints destroys hours of in-flight customer work.
- **When to Pick Which (Exam Hint):** On any `4.6 -> 4.7+/5.x` upgrade question, look for **`model_id` pinning + `adaptive` + `effort` normalization**.
</details>

<details>
<summary><strong>Q4 (D1.4):</strong> An assistant injects updated lint rules into <code>system</code> every 5 turns, loads 48 MCP schemas upfront, and wants to combine <code>compact-2026-01-12</code> with <code>clear_tool_uses_20250919</code>. Cache hit rate is 4%. What should you do?</summary>

- **A.** Enable both `compact-2026-01-12` and `clear_tool_uses_20250919` together and increase cache TTL to 1 hour.
- **B.** Toggle `output_config.effort` between `"low"` and `"high"` on every turn to lower average token usage.
- **C.** Keep `Tools -> System` immutable, append rule deltas as new `user` messages, use `tool_search` for the 48 schemas, and pick either `clear_tool_uses_20250919` or on-demand `compact-2026-09-04` (not `compact-2026-01-12` combined with `clear_tool_uses_20250919`).
- **D.** Move all 48 MCP schemas into the `system` prompt text so they are cached once.

**Correct Answer:** `C`
- **Domain & Main Topic:** `D1.4` — Prompt Cache Immutability, `tool_search`, and Compaction Mutual Exclusion.
- **Why Correct:** Freezing `Tools -> System` protects the prefix cache, appending rule deltas to `Messages` keeps history cache-safe, `tool_search` defers unused schemas, and avoiding the `compact-2026-01-12` + `clear_tool_uses_20250919` pair prevents HTTP `400`.
- **Why Other Options Are Incorrect:**
  - `A`: Mixing those two beta features causes HTTP `400`, and rewriting `system` busts a 1-hour cache on turn 5 anyway.
  - `B`: Changing `output_config.effort` between turns invalidates cached message blocks.
  - `D`: Pasting 48 tool schemas into `system` still bloats every turn and degrades tool-selection accuracy.
- **When to Pick Which (Exam Hint):** Anytime you see `system` prompt mutations or `compact-2026-01-12` paired with `clear_tool_uses_20250919`, immediately eliminate that option.
</details>

---

## 8. Next Steps in Your Study Plan

- Review the full formal rules and edge cases in [D1-Advanced-Agent-Architecture.md](../Domain-Study-Guides/D1-Advanced-Agent-Architecture.md).
- Drill the complete multi-constraint case studies `S01`–`S04` in [Scenarios.md](./Scenarios.md).
- Return to [LEARNING-ACTION-PLAN.md](../LEARNING-ACTION-PLAN.md) to move on to Domain 2 or run the offline Python `unittest` diagnostics.
