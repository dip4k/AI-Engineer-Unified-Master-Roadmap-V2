# `CCDV-P v1.0` Complete Exam Refresher & Quick Guide

**Claude Certified Developer – Professional** | Complete Pre-Exam & Mock-Exam Study Reference  
**70 Items** (`60` Scored + `10` Unscored Pretest) · **120 Min** (~1.7 min/item) · **Passing Score:** `720 / 1,000` · **Fee:** `$175 USD` · **Effective:** November 2026 (`v1.0`)  
Cross-reference companions: [Exam-Blueprint.md](../Exam-Blueprint.md) · [Quick-Reference.md](../Cheat-Sheets/Quick-Reference.md) · [Exam-Distractors-and-Lookalikes.md](../Cheat-Sheets/Exam-Distractors-and-Lookalikes.md)

---

## 1. Exam Logistics, Three-Pass Pacing & 60-Second Triage

This refresher is your calm, high-yield companion right before a mock exam or the real **Claude Certified Developer – Professional (`CCDV-P v1.0`)** exam. Unlike Foundations (`CCDV-F`), which checks whether you know how the Application Programming Interface (`API`) works, Professional tests whether you can **make sound production trade-offs** under real constraints such as Zero Data Retention (`ZDR`), cloud feature parity, Service Level Objectives (`SLOs`), evaluation reliability, and multi-agent fleet safety.

### Official Exam Scoring & Policies

- **Criterion-referenced scoring:** Your pass or fail outcome depends strictly on your total scaled score reaching **`720`** on a `100–1,000` scale. Domain percentage bars on your score report are diagnostic feedback only, so a slightly weaker score in an `8%` domain will not fail you if your overall score clears `720`.
- **Unscored pretest items:** Ten of the `70` items are unscored experimental items mixed invisibly into the exam alongside the `60` scored items. If a scenario feels unusually ambiguous or niche, choose your strongest defensible answer, flag it for review, and protect your pacing.
- **Multiple-response items:** Each question explicitly states whether to select one option or more than one option. Read the bold selection count before locking in your choice so you never drop easy points by stopping early.
- **Cancellation and reschedule windows:** Online proctored exams (`OnVUE`) allow rescheduling or cancellation up to **1 hour** before your appointment, whereas in-person Pearson VUE test centers require **48 hours** of advance notice. Missing those windows forfeits the **`$175 USD`** fee.
- **Retake and renewal policy:** After an unsuccessful attempt, waiting periods are **14 days** (first fail), **30 days** (second fail), and **90 days** (third fail), with a cap of **4 attempts** in any rolling 12-month period. The credential remains valid for **12 months**, and on-time renewal is a free, non-proctored assessment on the Anthropic Partner Academy.

### Domain Weights & Three-Pass Time Budget (`120` Minutes)

Because Domains 1 and 2 together represent **`37%`** of the exam (~22 scored items), prioritize rock-solid mastery of agent orchestration, reliability, cloud parity, and retrieval grounding first.

| Domain | Content Domain | Weight | Approx. Scored Items | Time Budget | Primary Exam Focus |
|---|---|---:|---:|---:|---|
| **D2** | Production Integration, Reliability, and Knowledge Grounding | **20%** | ~12 | 24 min | Retry vs. stop reasons, Server-Sent Events (`SSE`), cloud parity, Batch API, Model Context Protocol (`MCP`), retrieval |
| **D1** | Advanced Agent Architecture and Orchestration | **17%** | ~10 | 20 min | Hub-and-spoke isolation, durable checkpoints, compaction policies, workflow vs. agent |
| **D3** | Observability and Production Monitoring | **12%** | ~7 | 14 min | OpenTelemetry (`OTel`) single-source tracing, `ZDR` `NO_CONTENT`, burn-rate `SLOs`, trace cohorts |
| **D5** | Evaluation Engineering and Quality Assurance | **12%** | ~7 | 14 min | `pass@k` vs. `pass^k`, judge calibration, Cohen's kappa, online A/B and shadow evaluation |
| **D7** | Runtime Guardrails and Production Security | **11%** | ~7 | 13 min | Exfiltration triad, deterministic hooks, workload identity federation, secure remote `MCP` |
| **D4** | Advanced Debugging and Incident Response | **10%** | ~6 | 12 min | Fault isolation across layers, refusal cohorts, postmortems converted to regression tests |
| **D8** | Agent Fleet Operations for Software Delivery | **10%** | ~6 | 12 min | `git --worktree` isolation, shadow-mode AI code review, unattended responders, managed settings |
| **D6** | Cost and Latency Optimization at Scale | **8%** | ~5 | 11 min | Prompt-cache floors, Haiku `5.5` `>100K` cliff, Time-to-First-Token (`TTFT`) vs. total latency |
| **Total** | **All 8 Domains (`25` named skills)** | **100%** | **60** (+10 pretest) | **120 min** | Scenario-based production trade-offs |

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart LR
  P1["Pass 1 (0:00-0:45)\n~35 direct items\nFlag dense stems"] --> P2["Pass 2 (0:45-1:45)\n~35 scenario items\nRead choices first"]
  P2 --> P3["Pass 3 (1:45-2:00)\nFlagged items only\nZero blank answers"]
```

### 60-Second Triage & Fast Elimination Checklist

Before comparing subtle wording between your final two options, run this quick elimination filter to clear out impossible distractors:

- [ ] **Circle the single binding constraint first:** Look for `ZDR`, `Microsoft Foundry`, `Vertex AI`, `Amazon Bedrock`, `< 3s` latency, `must never execute`, or `audit trail`. One hard constraint usually eliminates two options immediately.
- [ ] **Reject prompt-only security and compliance fixes:** Whenever an option says *"strengthen the system prompt"* to stop data exfiltration, prompt injection, or destructive actions, eliminate it in favor of deterministic code, hooks, allowlists, or sandboxes.
- [ ] **Reject `HTTP 400` and unsupported-feature traps:** Cross out `budget_tokens` or `temperature`/`top_p`/`top_k` on `4.7+`/`5.x`, assistant prefill on `4.6+`, combining `compact-2026-01-12` with `clear_tool_uses_20250919`, combining `output_config.format` with Citations, or sending `Files API` calls to Microsoft Foundry.
- [ ] **Reject silent error masking and blind averaging:** Cross out returning `[]` on a timeout, marking `0` valid search hits as `isError: true`, averaging two conflicting authoritative numbers, or trusting overall accuracy without stratified cohort audits.
- [ ] **Reject retrying non-transient failures:** Cross out retrying `429 enforced_spend_limit_reached`, `stop_reason == "max_tokens"`, `stop_reason == "refusal"`, or `HTTP 404` retired model IDs with an unchanged payload.
- [ ] **Reject uncalibrated automation on day one:** Cross out turning on an uncalibrated Large Language Model (`LLM`) judge or AI code reviewer as a blocking Continuous Integration (`CI`) merge gate without shadow mode, position-bias swapping, and human agreement checks.

---

## 2. Key Terms, Concepts, Flows & Essential Code/Config Patterns

This section walks through all eight domains (`A` through `H`) in plain English first, explains why each production pattern exists, shows a visual flow where helpful, and gives you a concise Python `3.12+` or configuration snippet you can mentally trace during the exam.

---

### A. Stop-Condition Branching, SSE Terminal Checks & Retry Resilience (`D2.1`, `D4.1`)

**Why this matters:** A single retry wrapper around every API exception is one of the most common causes of production outages and wasted spend. HTTP `200 OK` on a streaming request only tells you that the connection opened, not that the model finished generating a safe, complete answer. You must separate **transient capacity errors** (retry with exponential backoff and jitter) from **hard limits, truncation, refusals, and server-side tool pauses**.

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
  A["API response or\nSSE stream arrives"] --> B["Check HTTP code &\nterminal message_stop"]
  B --> C["429 rate limit /\n529 overloaded?"]
  C -->|"Yes"| D["Backoff + jitter\n+ region fallback"]
  C -->|"No"| E["Hard cap 429 or\nHTTP 400 / 404?"]
  E -->|"Yes"| F["Do NOT retry\nTrip breaker / fix"]
  E -->|"No"| G["stop_reason check:\npause_turn/refusal"]
  G --> H["Resume, chunk, or\nroute to fallback"]
```

```python
import random
import time
from typing import Any


def handle_claude_outcome(
    *,
    http_status: int,
    error_type: str | None,
    stop_reason: str | None,
    saw_message_stop: bool,
    attempt: int,
) -> dict[str, Any]:
    """Classify a Claude Messages API or SSE stream outcome before retrying."""
    # 1. Hard billing cap looks like HTTP 429, so inspect error_type first.
    if http_status == 429 and error_type == "enforced_spend_limit_reached":
        return {"action": "circuit_break_and_alert_billing", "retry": False}

    # 2. Mid-stream SSE 529 arrives after HTTP 200; missing message_stop means incomplete output.
    if error_type == "overloaded_error" or (http_status == 200 and not saw_message_stop):
        delay = min(30.0, (2 ** attempt)) * random.uniform(0.5, 1.0)
        return {"action": "discard_partial_and_retry", "retry": True, "sleep_s": round(delay, 2)}

    # 3. Standard transient rate limit or overload is safe to retry with full jitter.
    if http_status in (429, 529) and error_type in ("rate_limit_error", "overloaded_error"):
        delay = min(30.0, (2 ** attempt)) * random.uniform(0.5, 1.0)
        return {"action": "retry_with_backoff_and_region_fallback", "retry": True, "sleep_s": round(delay, 2)}

    # 4. Non-transient HTTP client errors require fixing the request or migrating the model ID.
    if http_status in (400, 404):
        return {"action": "fix_payload_or_migrate_model", "retry": False}

    # 5. Terminal stop_reason branching prevents blind retries on complete HTTP 200 responses.
    if stop_reason == "max_tokens":
        return {"action": "increase_max_tokens_or_chunk_task", "retry": False}
    if stop_reason == "refusal":
        return {"action": "route_to_safety_fallback_and_log_cohort", "retry": False}
    if stop_reason == "pause_turn":
        return {"action": "append_assistant_turn_unchanged_and_resume", "retry": True}
    return {"action": "accept_response", "retry": False}


if __name__ == "__main__":
    print(handle_claude_outcome(http_status=429, error_type="enforced_spend_limit_reached", stop_reason=None, saw_message_stop=False, attempt=0))
    print(handle_claude_outcome(http_status=200, error_type=None, stop_reason="pause_turn", saw_message_stop=True, attempt=0))
```

- **Remember the idempotency rule:** `POST /v1/messages` does **not** support an `Idempotency-Key` HTTP header. When retrying a tool-using turn that mutates a database or charges a card, enforce idempotency keys inside your **tool gateway or downstream service**, never on the Claude endpoint.
- **Debugging order (`D4.1`):** When accuracy drops in production, isolate the fault across four layers **before rewriting any prompt**: (1) model output and `stop_reason`, (2) agent harness and compaction logic, (3) tools and retrieval pipeline, and (4) source data or stale state.

---

### B. Multi-Agent Isolation, Durable Checkpoints & Context Policies (`D1.1`–`D1.4`)

**Why this matters:** Long-running agents break in three predictable ways: workers leak noisy conversation history into each other, pod restarts wipe out completed work, and context growth either overflows the window or busts the prompt cache. The professional pattern is **deterministic workflow first, bounded hub-and-spoke agents second**, backed by **durable checkpoints** and **cache-safe context management**.

- **Workflow vs. bounded agent (`D1.3`):** If `90%+` of requests follow fixed, predictable steps, compile that path into a deterministic Python workflow and reserve a bounded agent (with an explicit `max_turns` cap) only for genuine exceptions.
- **Hub-and-spoke isolation (`D1.1`):** Give each worker subagent a fresh, empty message history (`[]`) and require a typed structured return payload. Avoid peer-to-peer mesh chatter where every agent broadcasts to every other agent, because token growth explodes and circular delegation becomes nearly impossible to trace.
- **Human-in-the-Loop (`HITL`) pauses (`D1.1`):** For high-stakes actions, pause the workflow, persist the state to durable storage, notify a human reviewer, and resume only after an explicit approval event arrives.
- **Durable checkpoints (`D1.2`):** An Software Development Kit (`SDK`) retry (`max_retries`) only survives brief HTTP blips inside one living process. Persist step outputs, **`model_id`**, and **`harness_version`** to a Write-Ahead Log (`WAL`), PostgreSQL, or Temporal so a crashed workflow resumes without re-running finished steps—and without crashing when a newer `5.x` model rejects legacy parameters like `budget_tokens`.
- **Context and memory policy (`D1.4`):** Keep exact identifiers and amounts (such as `order_id` and `$149.99`) pinned outside rolling compaction summaries so they never get rounded or dropped. Never combine threshold compaction (`compact-2026-01-12`) with `clear_tool_uses_20250919` (`HTTP 400`); pair tool pruning with on-demand **`compact-2026-09-04`** instead. When adding a new rule mid-conversation, append it as a new `user` or `tool` delta message rather than editing the `system` prompt or reordering `tools`.

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
  S["Supervisor agent\nOwns plan & budget"] --> CK["Durable checkpoint\nPin model_id & step"]
  CK --> W1["Worker A (empty [])\nTyped JSON result"]
  CK --> W2["Worker B (empty [])\nTyped JSON result"]
  W1 --> M["Merge, verify &\ncompact context"]
  W2 --> M
```

```python
from dataclasses import dataclass, field


@dataclass
class DurableCheckpoint:
    """Persisted state that lets a long-running agent survive restarts and model upgrades."""
    run_id: str
    model_id: str
    harness_version: str
    pinned_facts: dict[str, str]
    completed_steps: dict[str, dict] = field(default_factory=dict)

    def should_run_step(self, step_name: str) -> bool:
        return step_name not in self.completed_steps

    def record_step(self, step_name: str, result: dict) -> None:
        self.completed_steps[step_name] = result


def run_worker_isolated(task_payload: dict) -> dict:
    """Each worker starts with an empty message list so context never leaks between workers."""
    worker_messages = [{"role": "user", "content": f"Execute task: {task_payload}"}]
    return {"status": "ok", "messages_sent": len(worker_messages), "summary": "typed_result"}


checkpoint = DurableCheckpoint(
    run_id="inv-2026-091",
    model_id="claude-sonnet-5-5",
    harness_version="v2.4.0",
    pinned_facts={"invoice_id": "INV-88412", "exact_total": "$149.99"},
)
if checkpoint.should_run_step("extract_line_items"):
    checkpoint.record_step("extract_line_items", run_worker_isolated(checkpoint.pinned_facts))
```

- **Modern parameter invariant (`4.7+` / `5.x`):** Use `thinking={"type": "adaptive"}` paired with `output_config={"effort": "low" | "medium" | "high" | "max"}`. Passing `budget_tokens`, `temperature`, `top_p`, `top_k`, or trailing assistant prefill returns `HTTP 400`.

---

### C. Cloud Parity, Throughput, Batch API & Remote MCP (`D2.2`, `D2.3`)

**Why this matters:** Enterprise teams rarely run on a single cloud provider. A failover architecture that blindly sends first-party (`1P`) payloads to Amazon Bedrock, Google Vertex AI, or Microsoft Foundry will crash with `HTTP 400` unless your gateway checks **feature parity per destination**. On the throughput side, you must identify whether **rate limits (requests or tokens per minute)**, **burst concurrency**, or **batch economics** is the real bottleneck.

#### Cloud-Platform Feature Parity (`SRC-013`)

| Capability | Anthropic `1P` API | Amazon Bedrock | Google Vertex AI | Microsoft Foundry |
|---|---|---|---|---|
| **Messages API + Prompt Caching** | Supported | Supported | Supported | Supported |
| **Claude Managed Agents (`managed-agents-2026-04-01`)** | **Generally Available (`GA`)** | **Public Preview** (AgentCore) | **Unavailable** | **Unavailable** |
| **Files API** | Supported | Limited | Limited | **`HTTP 400`** |
| **Agent Skills** | Supported | Varies by route | Varies by route | **`HTTP 400`** |
| **Dynamic Filtering** | Supported | Varies by route | Varies by route | **`HTTP 400`** |
| **Programmatic Tool Calling (`PTC`)** | Supported | Varies by route | Varies by route | **`HTTP 400`** |

- **Scale and Message Batches (`D2.2`):** Protect multi-tenant systems with per-tenant queues, backpressure, and token quotas so one noisy customer cannot starve everyone else. Use the **Message Batches API** for latency-tolerant bulk workloads to earn a **`50%` discount** (24-hour completion window, 29-day result retention, **no `ZDR`**). When 20 items fail inside a 50,000-item batch, re-submit **only the failed `custom_id` values**—never the entire batch.
- **Model Context Protocol (`MCP`) v2 and change management (`D2.3`):** On `mcp>=2.0.0`, use `from mcp.server import MCPServer` (replaces `FastMCP`) and `streamable_http_client` (replaces `streamablehttp_client`). Secure remote MCP servers with **OAuth 2.1 (`RFC 8707` / `RFC 9207`)**, **`Origin` header validation**, and **tool-schema hash pinning** to catch silent server-side tool tampering. Version tools, prompts, and schemas explicitly, test model migrations against your golden set before progressive rollout, and remember the casing rule: MCP uses **`isError`** (camelCase) while Messages API `tool_result` blocks use **`is_error`** (snake_case).

```python
from mcp.server import MCPServer
from mcp.types import TextContent

mcp = MCPServer("inventory-service")


@mcp.tool()
def lookup_sku(sku: str) -> dict:
    """Return inventory count. Distinguish zero matches from real outages."""
    # Example lookup result: valid empty search is NOT an error.
    found_rows: list[str] = []
    if not found_rows:
        return {"isError": False, "content": [TextContent(type="text", text="0 records matched.")]}
    return {"isError": False, "content": [TextContent(type="text", text=str(found_rows))]}
```

---

### D. Retrieval & Knowledge Grounding at Scale (`D2.4`)

**Why this matters:** Most "hallucination" tickets are actually **retrieval or grounding failures**—the model never received the right passage, or your pipeline hid a conflict or timeout. The exam tests whether you pick the right retrieval strategy for the corpus and handle disagreements and empty results honestly.

| Dimension | Hybrid Retrieval-Augmented Generation (`RAG`) | Agentic Search |
|---|---|---|
| **Best Fit** | Large, permissioned enterprise document corpora with millions of chunks. | Small or rapidly changing repositories and exploratory multi-hop lookups. |
| **Core Pipeline** | Keyword search (`BM25`) plus dense vector embeddings, fused and reranked, with **pre-filter Access Control Lists (`ACLs`)**. | The model iteratively calls search, `Grep`, `Glob`, or read tools until it gathers sufficient evidence. |
| **Primary Strength** | High recall at low latency, strict tenant permission isolation before scoring. | Zero indexing lag and strong adaptability for exact identifiers or symbol tracing. |
| **Failure Mode to Diagnose** | Check chunk boundaries, embedding drift, missing `ACL` filter, or reranker cutoff before touching the prompt. | Runaway tool loops and higher latency unless bounded by `max_turns` and result truncation. |

- **Grounding invariants (`D2.4`):** Always distinguish three outcomes explicitly:
  1. **Conflicting authoritative sources:** If Document A reports `$1.2B` and Document B reports `$1.4B`, **never average them into `$1.3B`**. Present both figures side by side with publication dates and source citations, and state the conflict clearly.
  2. **Valid empty search vs. upstream outage:** If a healthy query finds zero records, return `isError: false` (`is_error: false`) with `"0 matches found"`. If the search backend times out, return `isError: true` (`is_error: true`) with a **Coverage Note** explaining which source was unavailable.
  3. **Structured outputs vs. Citations:** Never combine `output_config.format` with the Citations API in a single request (`HTTP 400`). Split it into a **two-step pipeline**: collect grounded facts with Citations first, then extract strict JavaScript Object Notation (`JSON`) in a second call.

---

### E. Observability, OTel Single-Source, `ZDR` & Burn-Rate SLOs (`D3.1`–`D3.3`, `D4.2`)

**Why this matters:** You cannot debug non-deterministic agents with `print` statements, and you cannot log raw customer prompts under **Zero Data Retention (`ZDR`)**. You need **structured, single-source distributed traces** that preserve operational metadata without leaking sensitive message content.

- **Single-source OpenTelemetry (`OTel`) trap (`D3.1`):** `anthropic>=2.14.0` includes **built-in OTel tracing by default**. If you also activate `opentelemetry-instrumentation-genai-anthropic`, both libraries emit spans for the same request, doubling collector storage and creating confusing nested duplicates. Always enable **one** instrumentation source, never both.
- **`ZDR` capture configuration (`D3.1`):** Configure OTel Generative Artificial Intelligence (`GenAI`) semantic conventions (`v0.1.0`) in **`NO_CONTENT`** mode so `gen_ai.input.messages` and `gen_ai.output.messages` are never exported. Retain safe metadata such as `gen_ai.request.id`, input/output/cache token counts, latency, model ID, and `stop_reason`.
- **Multi-window burn-rate alerts (`D3.2`):** Static error-rate spikes wake engineers for brief, self-healing blips. Instead, monitor **multi-window `SLO` burn rates** (comparing a fast window like 5 minutes against a slow window like 1 hour relative to your error budget) so pages fire only during sustained customer impact.
- **Trace analysis at scale (`D3.3`):** Reading three random traces misses silent regressions affecting one tenant or document type. Use **tail-based sampling** (keeping `100%` of errors, refusals, and slow traces plus a small baseline of healthy traffic) and slice dashboards by **cohort** (tenant, model version, tool name, and `stop_reason`).
- **Incident response and learning loops (`D4.2`):** During a live regression, stabilize first (rollback prompt, model pin, or feature flag), communicate clearly, and **always convert the production failure trace into a permanent golden-set regression test** plus a monitoring alert during the postmortem.

```python
import os


def configure_zdr_otel_env() -> dict[str, str]:
    """Return environment settings for privacy-safe, single-source OTel tracing under ZDR."""
    settings = {
        # Keep built-in anthropic>=2.14.0 tracing OR contrib instrumentation—never both.
        "ANTHROPIC_OTEL_ENABLED": "true",
        "OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT": "NO_CONTENT",
        "OTEL_SEMCONV_STABILITY_OPT_IN": "gen_ai_latest_experimental",
        "OTEL_SERVICE_NAME": "claude-production-agent",
    }
    os.environ.update(settings)
    return settings


# Verify required metadata remains intact while raw message content stays stripped.
print(configure_zdr_otel_env()["OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT"])
```

---

### F. Evaluation Systems, LLM-as-Judge Calibration & Online Quality (`D5.1`–`D5.3`)

**Why this matters:** Shipping a prompt or model upgrade based on "vibes" breaks production quietly. You need offline **golden sets** in Continuous Integration / Continuous Delivery (`CI/CD`), **calibrated judges** that match human judgment, and **online measurement** on real traffic—because offline scores decay over time due to contamination, saturation, and coverage gaps.

| Metric | Formula | Plain-English Meaning & When to Choose It |
|---|---|---|
| **`pass@k`** | $1 - (1 - p)^k$ | Probability that **at least one** of `k` attempts succeeds. Use when a human picks the best draft from multiple options. |
| **`pass^k`** | $p^k$ | Probability that **every single one** of `k` attempts succeeds. Use when an automated pipeline must succeed reliably every time. |
| **Cohen's Kappa (`κ`)** | $(P_o - P_e) / (1 - P_e)$ | Measures judge-to-human agreement after removing chance agreement. Require **`κ >= 0.70`** before letting a judge gate `CI/CD` merges. |
| **Stratified Cohort Audit** | Per-cohort pass rate | Prevents **Simpson's Paradox**, where `98%` overall accuracy hides a `40%` failure rate on a rare high-value tenant or document type. |

- **Online quality (`D5.3`):** Match the metric to the task type—exact schema/field match for extraction, groundedness and citation recall for Retrieval-Augmented Generation (`RAG`), task completion and tool efficiency for agents, and rubric scoring plus A/B tests or live-traffic sampling for open-ended generation. For RAG evaluators using `ragas>=0.4.0`, import scorers from `ragas.metrics.collections`, wrap the judge with `llm_factory`, and call `await scorer.ascore(...)` reading `.value`.
- **Never trust self-reported confidence:** Asking Claude *"How confident are you?"* and dropping answers below `85%` fails because models are poorly calibrated self-judges.

```python
def cohens_kappa(human: list[int], judge: list[int]) -> float:
    """Compute binary Cohen's kappa between human labels and an LLM-as-judge."""
    n = len(human)
    agree = sum(1 for h, j in zip(human, judge) if h == j) / n
    p_h1 = sum(human) / n
    p_j1 = sum(judge) / n
    chance = (p_h1 * p_j1) + ((1 - p_h1) * (1 - p_j1))
    return round((agree - chance) / (1 - chance), 3) if chance < 1.0 else 1.0


def evaluate_position_bias(first_slot_wins: int, total_swapped_pairs: int) -> dict:
    """Flag pairwise judge bias when slot-1 win rate drifts far from 0.50."""
    rate = first_slot_wins / total_swapped_pairs
    return {"first_slot_win_rate": round(rate, 3), "bias_detected": abs(rate - 0.50) > 0.10}


kappa = cohens_kappa([1, 1, 0, 1, 0, 0, 1, 0], [1, 1, 0, 0, 0, 0, 1, 0])
print({"kappa": kappa, "ready_for_ci_gate": kappa >= 0.70})
print(evaluate_position_bias(first_slot_wins=34, total_swapped_pairs=50))
```

---

### G. Cost Architecture, Prompt Caching & Latency Engineering (`D6.1`–`D6.2`)

**Why this matters:** At fleet scale, cost and latency are shaped far more by **prefix caching, model routing, and context ceilings** than by minor wording tweaks. Anthropic evaluates prompt-cache prefixes strictly in **`Tools -> System -> Messages`** order—a single character change near the top invalidates everything downstream.

| Model Family | Minimum Cacheable Prefix | Cache Read Multiplier | Key Cost & Pricing Rule |
|---|---:|---:|---|
| **Claude `5.2` / `5.5` (Opus, Sonnet, Haiku)** | **`512` tokens** | `0.05x` (Sonnet/Opus `5.5`), `0.1x` (Haiku `5.5`) | **Haiku `5.5` cliff:** crossing **`100K`** input tokens triggers a **`5x`** input price jump. |
| **Claude `sonnet-4-6` / `4.8` / `sonnet-5`** | **`1,024` tokens** | `0.1x` | Keep `output_config.effort` constant across turns to avoid busting cache blocks. |
| **Claude `opus-4-7`** | **`2,048` tokens** | `0.1x` | Default to `5m` write (`1.25x`); pick `1h` write (`2.0x`) only with verified sustained hit rates. |
| **Claude `opus-4-5` / `4-6` / `haiku-4-5`** | **`4,096` tokens** | `0.1x` | Message Batches API cuts cost **`50%`** (`24h` window, `29d` retention, **no `ZDR`**). |

- **Model routing and cascades (`D6.1`):** Route simple classification and extraction to fast, low-cost tiers (keeping Haiku `5.5` strictly below `100K` tokens, or routing oversized inputs to `claude-sonnet-5-5`). Escalate only hard reasoning or low-pass cohorts to larger models, and enforce per-tenant spend budgets.
- **Latency engineering (`D6.2`):** Always distinguish **Time-to-First-Token (`TTFT`)** from **total latency**.
  - **Improve `TTFT`** (how fast the user sees the first word) with streaming, high prompt-cache hit rates, shorter prefixes, and lower `output_config.effort`.
  - **Improve total latency** (how fast the full turn completes) with **parallel tool execution**, concise output schemas, and avoiding unnecessary sequential hops.

---

### H. Runtime Guardrails, Exfiltration Triad, Identity & Coding Fleet Ops (`D7.1`–`D7.3`, `D8.1`–`D8.4`)

**Why this matters:** When an agent can read private data, process untrusted external text, and send outbound requests—the **exfiltration triad**—a clever prompt injection inside an email or web page can trick the model into leaking secrets. System-prompt instructions are probabilistic and can never serve as a security boundary. You must break at least one leg of the triad **deterministically outside the model**.

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
  P["Private Data\nCRM, docs, secrets"] --> G["Deterministic Gate\nPreToolUse hook /\nHITL / Allowlist"]
  U["Untrusted Input\nEmail, web, issues"] --> G
  E["External Comms\nHTTP, email, chat"] --> G
  G --> OUT["Safe Action Only\nAudit log written"]
```

```python
ALLOWED_EMAIL_DOMAINS = {"company.com", "trusted-partner.org"}


def pre_tool_use_exfiltration_gate(tool_name: str, tool_input: dict, *, has_untrusted_context: bool) -> dict:
    """Deterministic PreToolUse hook that blocks outbound exfiltration before execution."""
    if tool_name == "send_email":
        recipient = str(tool_input.get("to", "")).lower().strip()
        domain = recipient.rsplit("@", 1)[-1] if "@" in recipient else ""
        if domain not in ALLOWED_EMAIL_DOMAINS:
            return {"decision": "deny", "reason": f"Blocked external recipient domain: {domain}"}
        if has_untrusted_context:
            return {"decision": "ask", "reason": "Untrusted input present; require HITL approval."}
    return {"decision": "allow", "reason": "Policy checks passed."}


print(pre_tool_use_exfiltration_gate("send_email", {"to": "attacker@evil.example"}, has_untrusted_context=True))
```

- **Security frameworks, identity, and audit (`D7.2`–`D7.3`):** Map risks using the Open Worldwide Application Security Project (`OWASP`) Top 10 for Large Language Model (`LLM`) Applications (`LLM03:2026`, `LLM06:2026`, `LLM08:2026`), OWASP Agentic (`ASI01`–`ASI10`), OWASP MCP (`MCP01`–`MCP10:2025`), and National Institute of Standards and Technology (`NIST`) AI Risk Management Framework (`GOVERN` / `MAP` / `MEASURE` / `MANAGE`). Replace static long-lived API keys with **workload identity federation**, short-lived scoped tokens, least-privilege tool permissions, isolated sandboxes, and immutable audit logs. Remember that MCP **`ToolAnnotations`** (`readOnlyHint`, `destructiveHint`) are **untrusted advisory hints**, never security controls.

#### Coding-Agent Fleet & Organization-Wide Governance (`D8.1`–`D8.4`)

| Operational Concern | Recommended Production Pattern | Common Anti-Pattern to Eliminate |
|---|---|---|
| **Parallel Coding Isolation (`D8.1`)** | Run every parallel agent in its own **`git --worktree`** and block merges on cross-worktree file overlaps or failing tests. | Running multiple agents in one shared working directory where diffs clobber each other. |
| **AI Code Review Rollout (`D8.2`)** | Start in **shadow mode**, calibrate precision and recall against human reviewers, and use a **fresh reviewer context** (never same-chat self-review). | Turning on an uncalibrated AI reviewer as a hard blocking merge gate on day one. |
| **Unattended Responders (`D8.3`)** | Use durable checkpoints, explicit `max_turns` budgets, structured notifications, and clear escalation paths for scheduled or `CI/CD` incident agents. | Unbounded unattended loops that can push directly to production without guardrails. |
| **Enterprise Configuration (`D8.4`)** | Enforce org-wide policy and MCP allowlists in **`managed-settings.json`** (`deny > ask > allow`). Share team MCP configs in **`.mcp.json`** with `${ENV_VAR}` expansion; keep personal servers in **`~/.claude.json`**. | Hardcoding secrets in committed `.mcp.json` or letting user config override enterprise deny rules. |
| **CLI Flag & Skill Hygiene (`D8.4`)** | Use `--allowedTools` to auto-approve matching tools and `--tools` to restrict available built-in tools. Mark noisy log-analysis skills with **`context: fork`** in `SKILL.md`. | Confusing `--allowedTools` with `--tools` or dumping megabytes of logs into the main session. |

---

## 3. 50/50 Tie-Breakers & Exam-Day Decision Matrix

When two answer choices both sound professional and well-written, use these `12` tie-breakers to pick the exact answer Anthropic's blueprint rewards.

| # | Hard 50/50 Choice | Pick This Option | Because... |
|---:|---|---|---|
| **1** | Retry `429 rate_limit_error` vs. Retry `429 enforced_spend_limit_reached` | Retry **only** `rate_limit_error` with jitter | `enforced_spend_limit_reached` is a hard billing cap; trip a circuit breaker and alert billing instead. |
| **2** | SDK `max_retries` vs. Durable checkpointing | **Durable checkpointing** for multi-step agents | SDK retries die with the process; checkpoints survive restarts and pin `model_id` and `harness_version`. |
| **3** | Edit `system` prompt vs. Append delta `user`/`tool` turn | **Append a delta turn** mid-conversation | Editing `system` or reordering `tools` invalidates the entire **`Tools -> System -> Messages`** cache. |
| **4** | `compact-2026-01-12` vs. `compact-2026-09-04` with `clear_tool_uses_20250919` | **`compact-2026-09-04`** | `compact-2026-01-12` is API-incompatible with `clear_tool_uses_20250919` (`HTTP 400`). |
| **5** | Fail over Managed Agents / Files API to Vertex or Foundry vs. Route by capability parity | **Route by capability parity** | Managed Agents is unavailable on Vertex/Foundry; Foundry returns `HTTP 400` on Files API, Skills, dynamic filtering, and PTC. |
| **6** | Add `Idempotency-Key` to `POST /v1/messages` vs. Deduplicate in tool gateway | **Deduplicate inside the tool gateway** | The Messages API does not support an `Idempotency-Key` header for business mutations. |
| **7** | Hybrid RAG vs. Agentic Search | **Hybrid RAG** for huge ACL corpora; **Agentic Search** for small/live repos | Pre-filtered `BM25` + vectors + reranking scales permissioned enterprise search; agentic search avoids indexing lag. |
| **8** | Built-in `anthropic>=2.14.0` OTel vs. Both built-in + contrib auto-instrumentation | **Enable strictly one OTel source** | Running both emits duplicate spans and doubles telemetry ingestion cost. |
| **9** | Static threshold alert vs. Multi-window `SLO` burn-rate alert | **Multi-window burn-rate alert** | Fast + slow windows prevent false-positive paging during momentary traffic spikes. |
| **10** | `pass@k` vs. `pass^k` for unattended automation | **`pass^k`** (and Cohen's `κ >= 0.70` for judges) | Unattended pipelines require **all `k`** runs to succeed, not just one lucky draft. |
| **11** | Prompt injection warning vs. Deterministic exfiltration gate | **Deterministic gate outside the model** | Whenever private data, untrusted input, and external comms coexist, prompts cannot guarantee safety. |
| **12** | Day-one AI merge gate vs. Shadow mode + `git --worktree` + fresh reviewer | **Shadow mode + `git --worktree` + fresh reviewer** | Isolates parallel edits, avoids confirmation bias, and calibrates review quality before blocking teams. |

---

## 4. Printable Last-Minute Verification Checklist

Scan this final checklist the night before—or 10 minutes before—your exam session.

- [ ] **Logistics (`v1.0`):** `70` items (`60` scored + `10` unscored), `120` min, `720 / 1,000` passing, `$175 USD`, `OnVUE` 1-hour reschedule / test center 48-hour reschedule.
- [ ] **D1 (17%):** Workflow first, bounded hub-and-spoke agents second; empty `[]` worker memory; durable checkpoints pinning `model_id` + `harness_version`; pin exact facts outside compaction; `compact-2026-09-04` with tool pruning; `thinking={"type": "adaptive"}` + `output_config={"effort": ...}` (never `budget_tokens`/`temperature`/prefill on `4.7+`/`5.x`).
- [ ] **D2 (20%):** Inspect terminal SSE `message_stop`; retry `429 rate_limit_error` / `529 overloaded_error` with jitter; never retry `enforced_spend_limit_reached`, `max_tokens`, `refusal`, or `404`; Managed Agents `GA` on `1P`, Public Preview on Bedrock AgentCore, unavailable on Vertex/Foundry; Foundry rejects Files API, Skills, dynamic filtering, and PTC with `HTTP 400`; Batch API `50%` off (`24h`, `29d`, **no `ZDR`**), retry only failed `custom_id`s; `mcp>=2.0.0` uses `MCPServer`, `streamable_http_client`, OAuth `2.1`, `Origin` check, schema hash pinning, `isError` (camelCase) vs. `is_error` (snake_case).
- [ ] **D3 (12%):** Single-source OTel (`anthropic>=2.14.0` built-in tracing OR contrib, never both); `NO_CONTENT` mode under `ZDR`; multi-window `SLO` burn-rate alerts; tail-based sampling and cohort slicing.
- [ ] **D4 (10%):** Isolate faults across model, harness, tools/retrieval, and data before editing prompts; show conflicting numbers side by side (never average); return `isError: true` + Coverage Note on timeouts; convert incidents into regression evals + alerts.
- [ ] **D5 (12%):** `pass@k` (at least one) vs. `pass^k` (all `k`); swap `(A, B)`/`(B, A)` pairs for position bias; require Cohen's `κ >= 0.70` before CI gating; stratified human audits (`5–10%`) to prevent Simpson's Paradox; never trust model self-confidence scores; `ragas>=0.4.0` uses `ragas.metrics.collections` + `llm_factory` + `ascore()`.
- [ ] **D6 (8%):** Prefix cache order `Tools -> System -> Messages`; cache floors `512` (`5.2`/`5.5`), `1,024` (`sonnet-4-6`/`4.8`/`sonnet-5`), `2,048` (`opus-4-7`), `4,096` (`opus-4-5`/`4-6`/`haiku-4-5`); Haiku `5.5` `>100K` **`5x`** cliff; `TTFT` (streaming/cache/effort) vs. total latency (parallel tools/concise output).
- [ ] **D7 (11%):** Break the exfiltration triad (private data + untrusted input + external comms) deterministically outside the model; `ToolAnnotations` are advisory only; `PreToolUse` hooks enforce policy; workload identity federation replaces static API keys; align with `OWASP LLM/Agentic/MCP` and `NIST AI RMF`.
- [ ] **D8 (10%):** `git --worktree` per parallel coding agent; AI code review in shadow mode first with a fresh reviewer context; unattended responders use checkpoints and escalations; `managed-settings.json` overrides project/user (`deny > ask > allow`); `.mcp.json` uses `${ENV_VAR}`; personal servers live in `~/.claude.json`; mark noisy log skills with `context: fork`; `--allowedTools` (auto-approve) vs. `--tools` (restrict).
