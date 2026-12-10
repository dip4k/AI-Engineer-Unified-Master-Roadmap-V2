# 🤖 Core Agent Types, Patterns & Architectures (`CCDV-F` Implementation List)

This directory provides **runnable, offline-verifiable Python 3.12+ implementations** of the **10 core agent types, workflow patterns, and safety architectures** tested on the **Claude Certified Developer – Foundations (`CCDV-F v1.1`)** exam.

While [D1: Agents and Workflows](../Domain-Study-Guides/D1-Agents-and-Workflows.md) teaches the blueprint rules and [Capstone](../Capstone/README.md) combines all 8 domains into one document assistant, this suite isolates **each architectural pattern one by one** so you can inspect its exact control loop, termination guard, and failure modes in code and `unittest`.

---

## 1. Architecture Selection Map

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    START["New CCDV-F Task"] --> Q1{"Steps fixed at\ndesign time?"}
    Q1 -->|Yes| WF["Workflow Patterns\n1. Prompt Chaining\n2. Routing\n3. Parallelization"]
    Q1 -->|No| Q2{"Dynamic subtasks or\nrubric refinement?"}
    Q2 -->|"Subtask count unknown"| ORCH["4. Orchestrator-Workers\n(Flat Hub-and-Spoke)"]
    Q2 -->|"Iterative rubric polish"| EVAL["5. Evaluator-Optimizer\n(Fresh-Context Critic)"]
    Q2 -->|"Open-ended tool loop"| AGT["6. Bounded ReAct Loop\n(stop_reason + max_turns)"]
    AGT --> GUARD["Production Guardrails\n7. PreToolUse / Stop Hooks\n8. HITL Out-of-Band Token\n9. Dual-LLM Quarantine\n10. Two-Pass / Cite-Extract"]
```

---

## 2. Complete Implementation List (`10` Exam-Tested Patterns)

| # | Pattern / Architecture | Primary `CCDV-F` Domain(s) | Python Implementation | What the Exam Tests |
|---|---|---|---|---|
| **1** | **Prompt Chaining (Sequential + Gate)** | `D1.1`, `D2.1` | [`workflow_patterns.py`](./workflow_patterns.py) | Fixed `Extract -> Validate -> Format` steps with deterministic Python assertions between stages. |
| **2** | **Routing (Triage -> Tiered Specialist)** | `D1.1`, `D5.2` | [`workflow_patterns.py`](./workflow_patterns.py) | Classifying inputs to route simple traffic to `Haiku` (`<= 100K` tokens) and complex cases to `Sonnet` or `Opus`. |
| **3** | **Parallelization (Sectioning & Voting)** | `D1.1`, `D4.1` | [`workflow_patterns.py`](./workflow_patterns.py) | Concurrent fan-out over independent sections or consensus voting across `N` independent runs. |
| **4** | **Orchestrator-Workers (Flat Hub-and-Spoke)** | `D1.1`, `D1.3` | [`workflow_patterns.py`](./workflow_patterns.py) | Central coordinator spawning isolated workers with empty memory (`[]`) and synthesizing results without mesh chatter. |
| **5** | **Evaluator-Optimizer (Fresh-Context Critic)** | `D1.1`, `D4.1`, `D6.2` | [`workflow_patterns.py`](./workflow_patterns.py) | Generator draft + fresh-instance evaluator loop capped by `max_iterations` to prevent infinite polish loops. |
| **6** | **Bounded ReAct Tool-Use Loop** | `D1.2`, `D1.3`, `D2.1` | [`autonomous_and_guarded_agents.py`](./autonomous_and_guarded_agents.py) | `while stop_reason == "tool_use"` loop with `max_turns`, `ThinkingBlock` signature preservation, `pause_turn` replay, and circuit breaker. |
| **7** | **Hook-Guarded Deterministic Agent** | `D1.2`, `D7.2` | [`autonomous_and_guarded_agents.py`](./autonomous_and_guarded_agents.py) | `PreToolUse` (`deny > defer > ask > allow`, `on_failure="block"`), `PostToolUse` secret redaction, and `Stop` completion enforcement. |
| **8** | **Human-in-the-Loop (`HITL`) Approval Gate** | `D1.1`, `D7.2`, `D8.1` | [`autonomous_and_guarded_agents.py`](./autonomous_and_guarded_agents.py) | Pausing mutating tools with `"ask"`/`"defer"` and requiring a single-use out-of-band confirmation token bound to tool arguments. |
| **9** | **Quarantined Dual-LLM Reader + Executor** | `D1.2`, `D7.1` | [`autonomous_and_guarded_agents.py`](./autonomous_and_guarded_agents.py) | Isolating untrusted PDFs/emails in a `tools=[]` quarantine subagent with `html.escape` XML delimiters before privileged execution. |
| **10** | **Two-Pass Review & Cite-Then-Extract** | `D1.3`, `D6.3`, `D6.4` | [`autonomous_and_guarded_agents.py`](./autonomous_and_guarded_agents.py) | Pass-1 per-file cards + Pass-2 synthesis to avoid middle-context rot, plus 2-step Citations-then-JSON to avoid the `HTTP 400` conflict. |

---

## 3. Running the Verification Suite

All 10 patterns are implemented in pure Python 3.12+ with zero external API calls required and verified by [`tests/test_agent_patterns.py`](../tests/test_agent_patterns.py):

```powershell
python -m unittest discover -s CERTIFICATION-PREP/anthropic/claude-certified-developer-foundations/tests -t CERTIFICATION-PREP/anthropic/claude-certified-developer-foundations -v
```
