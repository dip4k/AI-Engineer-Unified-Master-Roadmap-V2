# D4 — Advanced Debugging and Incident Response (`10%`)

- **Exam Weight:** `10%` (~6 scored items of 60 scored items)
- **Verified Named Skills (`v1.0`):** `Complex Failure Diagnosis` · `Incident Response and Learning Loops`
- **Canonical Core Modules:** [M06 Agents & Orchestration](../../../../06-AGENTS-AND-ORCHESTRATION/README.md) · [M07 Evaluation Engineering](../../../../07-EVALUATION-ENGINEERING/README.md) · [M09 Observability & SRE](../../../../09-OBSERVABILITY-AND-SRE/README.md)
- **Runnable Diagnostic:** [cert_diagnostics.py (`classify_stop_condition`)](../cert_diagnostics.py)

---

## 1. Exam Scope & Objective Coverage Map

When a multi-turn, tool-using agent fails intermittently in production, guessing at the prompt wastes hours while users see broken responses. Domain 4 tests whether you can systematically **localize the fault boundary**—separating model output issues, agent harness bugs, external tool or Model Context Protocol (`MCP`) failures, and stale or poisoned retrieval data—and execute a disciplined incident response that turns every outage into a permanent regression test.

| Verified Named Skill (`CCDV-P v1.0`) | Guide Section | Scenarios | Diagnostics | Questions |
|---|---|---|---|---|
| **1. Complex Failure Diagnosis** | [§4.1 Complex Failure Diagnosis](#41-complex-failure-diagnosis) | [Scenario Bank](../Scenario-Bank/Scenarios.md) | [Artifact Diagnostics](../Artifact-Diagnostics/Diagnostics.md) | [Question Bank](../Question-Bank/Questions.md) |
| **2. Incident Response and Learning Loops** | [§4.2 Incident Response and Learning Loops](#42-incident-response-and-learning-loops) | [Scenario Bank](../Scenario-Bank/Scenarios.md) | [Artifact Diagnostics](../Artifact-Diagnostics/Diagnostics.md) | [Question Bank](../Question-Bank/Questions.md) |

---

## 2. Prerequisites

Before studying Domain 4 at the Professional level, ensure you know:

- **Distributed Tracing & Request IDs:** How to read spans across retrieval, tool calls, and Claude Application Programming Interface (`API`) turns, and why Anthropic's `request-id` header is required for support escalation ([D3 Observability](./D3-Observability-Production-Monitoring.md)).
- **Stop-Condition & Streaming Semantics:** The difference between `stop_reason` values (`end_turn`, `tool_use`, `max_tokens`, `refusal`, `pause_turn`) and how Server-Sent Events (`SSE`) streaming delivers events after `HTTP 200 OK` headers ([D2 Reliability](./D2-Production-Integration-Reliability.md)).
- **Evaluation & Continuous Integration / Continuous Delivery (`CI/CD`) Gates:** How golden regression suites prevent fixed bugs from returning ([M07 Evaluation Engineering](../../../../07-EVALUATION-ENGINEERING/README.md)).

---

## 3. Core Mental Model

Every agentic failure originates in one of **four fault boundaries**. Walk the distributed trace from the inside out—**Data/Retrieval -> Tool/MCP -> Agent Harness -> Model Output**—before touching a single word of your system prompt:

```mermaid
---
config:
  fontFamily: "Arial, sans-serif"
  flowchart:
    htmlLabels: false
    padding: 16
---
flowchart TD
    T["Distributed Trace\n+ request-id"] --> B1{"1. Data / Retrieval?"}
    B1 -->|"Empty / stale /\nunfiltered chunks"| F1["Fix Index, Tenant\nFilter, or Reranker"]
    B1 -->|"Chunks valid"| B2{"2. Tool / MCP?"}
    B2 -->|"Timeout, 4xx/5xx,\nschema drift"| F2["Fix Tool / MCP Server\nor Retry Policy"]
    B2 -->|"Tool output valid"| B3{"3. Agent Harness?"}
    B3 -->|"Loop bug, compaction,\nwrong stop_reason"| F3["Fix Harness State /\nRetry Logic"]
    B3 -->|"Harness valid"| B4{"4. Model Output?"}
    B4 -->|"Refusal, hallucination,\nschema miss"| F4["Pin/Rollback Model or\nPrompt + Add Eval"]
```

Why walk in this exact order? Because **upstream data and harness bugs masquerade as model stupidity**. If retrieval returns zero chunks or a tool silently returns stale data, rewriting the prompt only masks the real defect—and often introduces new regressions elsewhere.

---

## 4. Concepts & Technical Deep Dives

### 4.1 Complex Failure Diagnosis

**What it is & why it exists:** Production Large Language Model (`LLM`) failures are rarely clean stack traces. They span multiple turns, non-deterministic tool sequences, streaming transport frames, and retrieval pipelines. Complex failure diagnosis isolates *which* boundary broke using concrete trace evidence.

**Mechanism & verified Anthropic behavior:**
- **Boundary 1 — Data & Retrieval Grounding Failures:** Compare the retrieved chunks logged in the retrieval span against the final answer.
  - If the right chunk was **never retrieved** (empty results, stale 2024 doc, or Access Control List (`ACL`) filter starvation), it is a **retrieval bug** (chunking, embedding, metadata filter, or reranker).
  - If the right chunk *was* in context and Claude **ignored or contradicted** it, it is a **faithfulness/grounding bug** (prompt or model boundary).
- **Boundary 2 — Tool & MCP Failures:** Inspect tool-call arguments, HTTP status codes, timeouts, and schema validation errors. Schema drift on an external MCP server or unvalidated tool arguments passed by the harness will break multi-turn loops even when the model is reasoning correctly.
- **Boundary 3 — Agent Harness & Streaming SSE Bugs:**
  - **Mid-Stream SSE Errors:** In SSE streaming, `HTTP 200 OK` is sent as soon as the response headers open. A mid-stream `529 overloaded_error` event or `stop_reason == "max_tokens"` arrives *later* inside the SSE frame stream. A harness that treats `HTTP 200` as guaranteed completion will emit truncated text or crash downstream JavaScript Object Notation (`JSON`) parsers. Always verify `message_stop` and inspect `stop_reason` before accepting a streamed response.
  - **Wrong `stop_reason` Branching or Bad Compaction:** Retrying `max_tokens` identically, stripping `ThinkingBlock` signatures, or dropping Case Facts during compaction are all harness bugs, not model bugs.
  - **Capture `request-id`:** Record the `request-id` response header on every turn so Anthropic support can trace server-side anomalies.
- **Boundary 4 — Model Output & Refusals as a Failure Class:**
  - **Legitimate vs. False-Positive Refusals:** When `stop_reason == "refusal"`, never retry blindly. Inspect whether the user input genuinely violated policy, or whether an over-aggressive system prompt ("never mention competitors or internal terms") or adversarial tool output triggered a false-positive refusal.
  - **Reproducing Non-Deterministic Multi-Agent Failures:** Log `model_version`, `prompt_version`, `request-id`, exact tool arguments, and tool outputs for every turn so a failing production transcript can be replayed deterministically in an isolated staging sandbox.

#### Worked Triage Trace: Isolating a Multi-Turn Regression

| Turn | Span | Observed Signal | Fault Boundary | Immediate Action |
|---:|---|---|---|---|
| 1 | `rag.retrieve` | Top-3 chunks score `0.81`, contain exact policy | Healthy | None |
| 2 | `mcp.crm_lookup` | Returns `200 OK`, `account_tier="enterprise"` | Healthy | None |
| 3 | `claude.messages.create` | `stop_reason="max_tokens"`, JSON truncated | **Agent Harness** (`max_tokens` too low + blind retry) | Raise `max_tokens`, stop retrying `length_truncated` |
| 4 | Post-incident | Added trace-derived test to `tests/` + alert on `max_tokens` spike | **Learning Loop** | Prevents recurrence in CI/CD |

---

### 4.2 Incident Response and Learning Loops

**What it is & why it exists:** During a live outage or sudden quality regression, engineers feel pressure to "quickly tweak the prompt" in production. That is almost always the wrong first move—live prompt surgery without offline evaluation prolongs outages and creates secondary regressions.

**Mechanism & verified Anthropic behavior:**
- **Phase 1 — Triage & Immediate Mitigation (Minutes 0–15):**
  1. **Declare severity & communicate** to affected stakeholders using Service Level Indicator (`SLI`) impact (e.g., `refusal_rate` jumped from `0.2%` to `18%`).
  2. **Mitigate immediately before debugging:** Roll back to the last known-good `prompt_version` or `model_version`, flip a feature flag, trip a circuit breaker, or route traffic to a verified fallback. Never edit prompts directly in production during an active incident.
- **Phase 2 — Root-Cause Isolation (Minutes 15–60):** Walk the four fault boundaries using captured traces (`request-id`, retrieval chunks, tool payloads, `stop_reason`) and replay the failing transcript in staging.
- **Phase 3 — Permanent Learning Loop (Postmortem):** Every production incident must produce **three concrete artifacts** before closure:
  1. **Deterministic Regression Eval Case:** Convert the failing trace into a permanent test case in the CI/CD golden suite so the exact bug can never ship again.
  2. **Monitoring & Alerting Coverage Fix:** If the incident was discovered via customer tickets rather than an automated alert, add or tune the missing SLI and multi-window burn-rate alert.
  3. **Runbook Update:** Document the symptom, trace signature, and rollback command so the next on-call engineer resolves it in minutes.

---

## 5. Progressive Worked Examples (Python 3.12+)

### Example 1 (Minimal): Four-Boundary Trace Isolator

This minimal Python 3.12+ function inspects a single captured turn trace and deterministically localizes the fault boundary (`data_retrieval`, `tool_mcp`, `agent_harness`, or `model_output`) before anyone touches a prompt.

```python
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TraceDiagnosis:
    boundary: str
    root_cause: str
    next_action: str
    request_id: str | None


def isolate_fault_boundary(trace: dict) -> TraceDiagnosis:
    """Walk the four boundaries in order: Data -> Tool/MCP -> Harness -> Model."""
    req_id = trace.get("request_id")

    # 1. Data / Retrieval boundary
    retrieved = trace.get("retrieved_chunks", [])
    if trace.get("retrieval_expected", False) and not retrieved:
        return TraceDiagnosis(
            boundary="data_retrieval",
            root_cause="Retrieval returned 0 chunks (index lag, query bug, or ACL starvation).",
            next_action="Inspect retrieval span filters, corpus freshness, and Recall@K.",
            request_id=req_id,
        )

    # 2. Tool / MCP boundary
    for tool in trace.get("tool_calls", []):
        if tool.get("status", 200) >= 400 or tool.get("timed_out", False):
            return TraceDiagnosis(
                boundary="tool_mcp",
                root_cause=f"Tool {tool.get('name')!r} failed (status={tool.get('status')}).",
                next_action="Check MCP server logs, schema version, and timeout/retry policy.",
                request_id=req_id,
            )

    # 3. Agent Harness boundary (SSE truncation, max_tokens, missing message_stop)
    if not trace.get("stream_completed", True):
        return TraceDiagnosis(
            boundary="agent_harness",
            root_cause="SSE stream ended without message_stop (mid-stream 529 or drop).",
            next_action="Treat incomplete stream as failed; retry transient error with backoff.",
            request_id=req_id,
        )
    if trace.get("stop_reason") == "max_tokens":
        return TraceDiagnosis(
            boundary="agent_harness",
            root_cause="Response truncated at max_tokens.",
            next_action="Raise max_tokens or chunk task; do not retry identically.",
            request_id=req_id,
        )

    # 4. Model Output boundary
    if trace.get("stop_reason") == "refusal":
        return TraceDiagnosis(
            boundary="model_output",
            root_cause="Model returned stop_reason='refusal'.",
            next_action="Route to safety fallback; check for over-strict prompt or injection.",
            request_id=req_id,
        )

    return TraceDiagnosis(
        boundary="healthy_or_faithfulness_check",
        root_cause="All infrastructure boundaries healthy; verify faithfulness against chunks.",
        next_action="Compare final answer against retrieved_chunks in offline eval.",
        request_id=req_id,
    )


if __name__ == "__main__":
    sample = {
        "request_id": "req_01ABC",
        "retrieval_expected": True,
        "retrieved_chunks": [{"id": "doc-9", "score": 0.84}],
        "tool_calls": [{"name": "crm_lookup", "status": 200}],
        "stream_completed": False,
        "stop_reason": None,
    }
    print(isolate_fault_boundary(sample))
```

**Why this works & edge cases:** Checking boundaries in strict order prevents misattributing a `0`-chunk retrieval failure or an incomplete SSE stream to "bad model output." Edge case: if `retrieved_chunks` is non-empty but contains *wrong* chunks (low relevance), `isolate_fault_boundary` passes to `healthy_or_faithfulness_check`, reminding you to inspect chunk relevance scores and faithfulness.

### Example 2 (Production): SSE Stream Validator + Incident Rollback & Regression Generator

This production-oriented Python 3.12+ example demonstrates two critical Domain 4 patterns:
1. Validating an SSE frame sequence so a mid-stream `529 overloaded_error` after `HTTP 200 OK` is never passed to downstream JSON parsers.
2. Executing a safe **mitigate-first incident decision** and emitting a deterministic **regression test fixture** from the failing trace.

```python
from __future__ import annotations

from dataclasses import dataclass
import json


@dataclass(frozen=True)
class StreamResult:
    ok: bool
    text: str
    stop_reason: str | None
    error_type: str | None
    request_id: str | None


def parse_sse_frames(frames: list[dict], *, request_id: str | None = None) -> StreamResult:
    """Validate SSE frames; never treat HTTP 200 headers as guaranteed completion."""
    chunks: list[str] = []
    stop_reason: str | None = None
    saw_message_stop = False

    for frame in frames:
        ftype = frame.get("type")
        if ftype == "error":
            err = frame.get("error", {})
            return StreamResult(
                ok=False,
                text="".join(chunks),
                stop_reason=None,
                error_type=err.get("type", "stream_error"),
                request_id=request_id,
            )
        if ftype == "content_block_delta":
            chunks.append(frame.get("delta", {}).get("text", ""))
        elif ftype == "message_delta":
            stop_reason = frame.get("delta", {}).get("stop_reason", stop_reason)
        elif ftype == "message_stop":
            saw_message_stop = True

    if not saw_message_stop or stop_reason == "max_tokens":
        return StreamResult(
            ok=False,
            text="".join(chunks),
            stop_reason=stop_reason,
            error_type="incomplete_or_truncated",
            request_id=request_id,
        )
    return StreamResult(
        ok=True,
        text="".join(chunks),
        stop_reason=stop_reason,
        error_type=None,
        request_id=request_id,
    )


def choose_incident_mitigation(
    *,
    affected_traffic_pct: float,
    previous_version_healthy: bool,
    single_prompt_edge_case: bool,
) -> str:
    """Incident-response rule: mitigate live impact first, debug offline second."""
    if affected_traffic_pct >= 5.0 and previous_version_healthy:
        return "ROLLBACK_IMMEDIATELY_TO_LAST_GOOD_VERSION"
    if affected_traffic_pct >= 5.0 and not previous_version_healthy:
        return "TRIP_CIRCUIT_BREAKER_AND_ROUTE_FALLBACK"
    if single_prompt_edge_case:
        return "CAPTURE_TRACE_AND_DEBUG_IN_STAGING"
    return "ESCALATE_AND_MONITOR"


def export_regression_eval_case(trace: dict, expected_behavior: str) -> str:
    """Convert a captured production failure into a deterministic CI/CD eval fixture."""
    fixture = {
        "eval_id": f"reg-{trace.get('request_id', 'unknown')}",
        "model_version": trace.get("model_version"),
        "prompt_version": trace.get("prompt_version"),
        "input_summary": trace.get("input_summary"),
        "tool_calls": trace.get("tool_calls", []),
        "expected_behavior": expected_behavior,
    }
    return json.dumps(fixture, indent=2)


if __name__ == "__main__":
    mid_stream_529 = [
        {"type": "message_start"},
        {"type": "content_block_delta", "delta": {"text": '{"status": "pend'}},
        {"type": "error", "error": {"type": "overloaded_error"}},
    ]
    res = parse_sse_frames(mid_stream_529, request_id="req_01MID529")
    print("Stream valid?", res.ok, "| error:", res.error_type)
    print("Mitigation:", choose_incident_mitigation(affected_traffic_pct=18.0, previous_version_healthy=True, single_prompt_edge_case=False))
    print("Regression fixture:\n", export_regression_eval_case({"request_id": "req_01MID529", "model_version": "claude-sonnet-5-5", "prompt_version": "v3.1"}, "handle_mid_stream_529_without_json_crash"))
```

**Why this works & edge cases:** `parse_sse_frames` refuses to mark a response `ok=True` unless `message_stop` is observed *and* `stop_reason != "max_tokens"`. That guarantees truncated JSON from a mid-stream `529` never reaches downstream business logic.

---

## 6. Decision Frameworks & Constraint-Flip Scenarios

| Incident Condition | Immediate Action | Prohibited Action |
|---|---|---|
| **Sudden spike in `refusal_rate` or `5xx` after deploy** | **Rollback** to last known-good `prompt_version`/`model_version` immediately. | Live prompt editing in production. |
| **Mid-stream SSE `529` after `HTTP 200`** | **Discard partial output**, log `request-id`, retry with backoff. | Parsing partial JSON or treating `200` as success. |
| **`rag.retrieve` returned `0` chunks** | **Fix ingestion, ACL filter, or index** in Data boundary. | Rewriting the system prompt to "try harder." |
| **Postmortem complete** | **Add CI/CD regression eval + SLI alert + runbook update.** | Closing the ticket with only a one-off config tweak. |

### Constraint-Flip Scenarios

1. **Flip 1 — Caught Only by Customer Tickets:** *Initial fix:* After a `max_tokens` JSON truncation outage, the team raises `max_tokens` from `1024` to `4096` and closes the ticket. *Constraint flip:* The postmortem reveals the outage ran undetected for 4 hours until enterprise customers complained. **Decision:** Raising `max_tokens` alone is incomplete—complete the learning loop by adding a **CI/CD regression test** derived from the failing trace and a **burn-rate alert** on `max_tokens_truncation_rate`.
2. **Flip 2 — Non-Deterministic Multi-Agent Failure:** *Initial symptom:* A 3-agent research pipeline fails ~8% of the time in production, but every local test run passes. *Constraint flip:* You cannot reproduce the bug locally because logs only record the final user answer. **Decision:** Instrument per-turn `model_version`, `prompt_version`, `request-id`, and exact tool-call arguments/outputs so failing transcripts can be replayed deterministically in staging.
3. **Flip 3 — False-Positive Refusals After Prompt Hardening:** *Initial change:* Security adds strict anti-exfiltration wording to the system prompt. *Constraint flip:* `stop_reason == "refusal"` jumps to `18%` on benign customer queries. **Decision:** Roll back the prompt change immediately to restore service, then tune the wording offline against a benign-vs-adversarial eval set before re-deploying.

---

## 7. Failure Modes & Troubleshooting

| Symptom | Likely causes | Evidence to inspect | Correct diagnosis | Recommended fix | Exam trap |
|---|---|---|---|---|---|
| **Downstream JSON parser crashes on truncated text** | Mid-stream SSE `529` or `stop_reason="max_tokens"` ignored because headers returned `HTTP 200` | SSE frame log (`message_stop` missing or `stop_reason`), `request-id` | Agent Harness failed to validate stream completion | Require `message_stop` and inspect `stop_reason` before parsing; retry `529`, raise `max_tokens` on truncation | Assuming `HTTP 200 OK` on an SSE stream means the full message succeeded |
| **Agent says "I don't have that policy" when PDF exists** | Retrieval returned `0` chunks or stale/ACL-filtered chunks | `rag.retrieve` span (`retrieved_chunks`, scores, tenant filter) | Data/Retrieval boundary failure | Fix ingestion pipeline, chunking, or tenant ACL filter | Rewriting the system prompt when the retrieved context was empty |
| **Outage drags on for 2 hours during prompt tweaks** | Engineers editing prompts live in production without rollback | Deployment history, `refusal_rate` / error SLI timeline | Missing mitigate-first incident protocol | Roll back immediately to last known-good version; debug offline | Treating live prompt editing as faster than a version rollback |
| **Same bug ships twice in 3 months** | Fix was applied without adding a trace-derived regression test | CI/CD eval suite vs. incident postmortem | Incomplete learning loop | Export failing trace to CI/CD golden regression suite + add burn-rate alert | Closing an incident after a manual config fix without regression coverage |

---

## 8. What Candidates Commonly Confuse

| Concept A | Concept B | Difference | How to identify in a scenario | Memory aid |
|---|---|---|---|---|
| **Retrieval Failure** | **Faithfulness / Grounding Failure** | Retrieval failure means the right chunk never entered context; Faithfulness failure means the chunk *was* in context, but Claude ignored or contradicted it. | Scenario asks whether to fix the vector index/ACL or the generation prompt. | **"Missing chunk = Retrieval; Ignored chunk = Faithfulness."** |
| **Mitigation (Rollback)** | **Root-Cause Debugging** | Mitigation restores user service first (rollback/circuit breaker); Root-cause debugging happens *after* service is stabilized. | Scenario describes an active outage with 18% errors right after a deploy. | **"Stabilize first, surgery second."** |
| **HTTP `200` Header (SSE)** | **`message_stop` Frame** | `HTTP 200` only means the SSE stream opened; `message_stop` confirms the stream finished cleanly without a mid-stream `529`. | Scenario describes truncated outputs despite `200` access logs. | **"200 opens the pipe; `message_stop` finishes the pour."** |

---

## 9. Active Recall, Flashcards & Teach-Back Prompts

*Answer every question before checking the Answer Key below.*

1. **Active Recall — Fault Isolation:** A RAG agent answers a billing question incorrectly. In the trace, `rag.retrieve` returned 3 chunks from the 2026 billing policy that explicitly state the correct rule, and `mcp.billing_lookup` returned `200 OK` with valid JSON. Which of the four boundaries is at fault?
2. **Active Recall — SSE Streaming:** Your logs show `HTTP 200 OK`, yet the user received half a JSON object and no `message_stop` frame. What likely happened, and which response header should you log for Anthropic support?
3. **Active Recall — Postmortem Completeness:** After rolling back a bad prompt deploy that caused a 15% refusal spike, what **three** artifacts must the postmortem produce?
4. **Teach-Back Prompt:** Explain to an engineering manager why editing a system prompt directly in production during a live outage is an anti-pattern, and describe the exact sequence you follow instead.
5. **Flashcard — Four Boundaries Order:** Name the four fault boundaries in the exact order you should inspect them in a distributed trace.

### Active Recall Answer Key

1. **Fault Isolation:** **Model Output** (specifically a faithfulness/grounding failure), because Data/Retrieval, Tool/MCP, and Harness boundaries all succeeded.
2. **SSE Streaming:** A mid-stream SSE error (such as `529 overloaded_error`) or network drop occurred after `200 OK` headers were sent. Log the **`request-id`** header for Anthropic support escalation.
3. **Postmortem Completeness:** (1) A deterministic **regression eval case** added to the CI/CD golden suite, (2) a **monitoring/alerting fix** (SLI + burn-rate alert), and (3) an updated **runbook**.
4. **Teach-Back:** Live prompt editing is unvalidated guesswork under pressure and often introduces secondary regressions. Instead: **Mitigate first** (rollback to last known-good version or trip circuit breaker) -> **Isolate** via trace boundaries offline -> **Fix & verify** in CI/CD -> **Lock in** with regression evals and alerts.
5. **Four Boundaries Order:** `Data / Retrieval` -> `Tool / MCP` -> `Agent Harness` -> `Model Output`.

---

## 10. Mastery Checklist & Remediation

- [ ] Can isolate complex multi-turn failures across Data/Retrieval, Tool/MCP, Agent Harness, and Model Output using trace evidence → *If unsure, review [§3](#3-core-mental-model), [§4.1](#41-complex-failure-diagnosis), and [§5 Example 1](#example-1-minimal-four-boundary-trace-isolator).*
- [ ] Can validate SSE streams (`message_stop` + `stop_reason`) to catch mid-stream `529`s and record `request-id` → *If unsure, review [§4.1](#41-complex-failure-diagnosis) and [§5 Example 2](#example-2-production-sse-stream-validator--incident-rollback--regression-generator).*
- [ ] Always mitigate live incidents via rollback/circuit breaker before offline debugging, and close every postmortem with regression evals, alerts, and runbook updates → *If unsure, review [§4.2](#42-incident-response-and-learning-loops) and [§6](#6-decision-frameworks--constraint-flip-scenarios).*

---

## 11. Sources & Version Notes

*Verified against `RESEARCH/SOURCE-LEDGER.md` on `2026-12-01`.*

- **Official requirement (`CCDV-P v1.0`):** Domain 4 weight (`10%`) and two named skills verified in `Claude_Certified_Developer-Professional_Exam_Guide.pdf` (pp. 6–7).
- **Officially documented behavior:** SSE streaming lifecycle (`message_start`..`message_stop`), mid-stream `529 overloaded_error`, `request-id` capture, and `stop_reason` handling — [Streaming Messages](https://platform.claude.com/docs/en/build-with-claude/streaming) and [Rate Limits & Errors](https://platform.claude.com/docs/en/api/rate-limits).
- **Officially documented behavior:** Agent evaluation taxonomy (`Task`/`Trial`/`Transcript`/`Outcome`/`Grader`) and regression evals — [Demystifying Evals for AI Agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents).
- **Engineering best practice:** Mitigate-first incident response, blameless postmortems, and cascading-failure prevention — [Google SRE Workbook](https://sre.google/workbook/alerting-on-slos).
