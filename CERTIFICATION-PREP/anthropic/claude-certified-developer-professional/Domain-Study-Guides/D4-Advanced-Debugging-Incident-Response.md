# D4 — Advanced Debugging and Incident Response (`10%`)

- **Exam Weight:** `10%` (~6 scored items)
- **Verified Named Skills (`v1.0`):** `Complex Failure Diagnosis` · `Incident Response and Learning Loops`
- **Canonical Core Modules:** [M06 Agents & Orchestration](../../../../06-AGENTS-AND-ORCHESTRATION/README.md) · [M07 Evaluation Engineering](../../../../07-EVALUATION-ENGINEERING/README.md) · [M09 Observability & SRE](../../../../09-OBSERVABILITY-AND-SRE/README.md)
- **Runnable Diagnostic:** [cert_diagnostics.py (`classify_stop_condition`)](../cert_diagnostics.py)

---

## 1. Why This Domain Matters in Production

When a multi-turn, tool-using agent fails intermittently in production, guessing at the prompt wastes hours while users see broken responses. Domain 4 tests whether you can systematically **localize the fault boundary**—separating model output issues, agent harness bugs, external tool/MCP failures, and stale/poisoned retrieval data—and execute a disciplined incident response that turns every outage into a permanent regression test.

---

## 2. Mental Model: Four-Boundary Fault Isolation

Every agentic failure originates in one of four boundaries. Walk the distributed trace from the inside out before touching any prompt:

```mermaid
flowchart LR
    T["Distributed Trace + request-id"] --> B1{"1. Data / Retrieval?"}
    B1 -->|"Empty/stale/unfiltered chunks"| F1["Fix Index, Tenant Filter, or Reranker"]
    B1 -->|"Chunks valid"| B2{"2. Tool / MCP?"}
    B2 -->|"Timeout, 4xx/5xx, schema drift"| F2["Fix Tool / MCP Server or Retry Policy"]
    B2 -->|"Tool output valid"| B3{"3. Agent Harness?"}
    B3 -->|"Loop bug, bad compaction, wrong stop_reason branch"| F3["Fix Harness State / Retry Logic"]
    B3 -->|"Harness valid"| B4{"4. Model Output?"}
    B4 -->|"Refusal, hallucination, schema miss"| F4["Pin/Rollback Model or Prompt + Add Eval"]
```

### Core Mechanics Across Both Skills
1. **Complex Failure Diagnosis:**
   - **Model Output vs. Harness:** If a mid-stream Server-Sent Events (`SSE`) `529` error occurs after `200 OK` headers, a harness that treats HTTP `200` as guaranteed completion will emit truncated output. Capture `request-id` on every turn for Anthropic support escalation.
   - **Model Refusals as a Failure Class:** Distinguish legitimate safety refusals (`stop_reason="refusal"`) from false-positive refusals triggered by over-aggressive system-prompt wording or adversarial tool output. Never retry `refusal` blindly.
   - **Retrieval-Grounding Failures:** Compare the retrieved chunks in the trace against the final answer. If the answer contradicts the chunks, it is a **faithfulness/grounding** bug (model/prompt); if the right chunk was never retrieved, it is a **retrieval** bug (chunking, embedding, ACL filter, or reranker).
   - **Non-Deterministic Multi-Agent Failures:** Pin seeds/temperatures where supported, log exact tool-call arguments and `model_version` per turn, and replay failing transcripts in an isolated sandbox.
2. **Incident Response and Learning Loops:**
   - **Triage & Mitigation First:** During an active quality regression or outage, **mitigate immediately** (roll back the prompt/model version, trip a circuit breaker, or route traffic to a verified fallback) *before* attempting root-cause prompt surgery in production.
   - **Blameless Postmortem & Regression Lock-In:** Every production incident must produce three artifacts: (a) a deterministic **regression eval case** added to the CI/CD golden suite, (b) a **monitoring/alerting gap fix** (so the next occurrence pages in minutes, not via customer tickets), and (c) a documented **runbook update**.

---

## 3. Worked Triage Trace: Isolating a Multi-Turn Regression

| Turn | Span | Observed Signal | Fault Boundary | Immediate Action |
|---:|---|---|---|---|
| 1 | `rag.retrieve` | Top-3 chunks score `0.81`, contain exact policy | Healthy | None |
| 2 | `mcp.crm_lookup` | Returns `200 OK`, `account_tier="enterprise"` | Healthy | None |
| 3 | `claude.messages.create` | `stop_reason="max_tokens"`, JSON truncated | **Agent Harness** (`max_tokens` too low + blind retry) | Raise `max_tokens`, stop retrying `length_truncated` |
| 4 | Post-incident | Added trace-derived test to `tests/` + alert on `max_tokens` spike | **Learning Loop** | Prevents recurrence in CI/CD |

---

## 4. Readiness Checklist

- [ ] Can isolate a production failure among Data, Tool/MCP, Agent Harness, and Model Output using trace evidence.
- [ ] Know how to handle mid-stream SSE errors (`529`) and record `request-id` for incident escalation.
- [ ] Always stabilize production via rollback/circuit-breaker before debugging prompts.
- [ ] Convert every postmortem into a CI/CD regression test and an observability alert.
