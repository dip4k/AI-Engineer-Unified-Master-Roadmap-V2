# Domain 1: Solution Design and Architecture (`18%`)

**Exam Weight:** `18%` (~11 scored items of 60 scored / 70 total items)  
**Blueprint Version:** `CCAR-P v1.1` (Effective December 7, 2026)  
**Verified Named Skills (6):**
1. **Task Delegation Between Claude and Humans**
2. **End-to-End Architecture Evaluation**
3. **Architectural Pattern Selection**
4. **Orchestrator and Subagent Decomposition**
5. **Value-Based Architectural Decisions**
6. **Deployment Surface and Agent Runtime Selection**

**Canonical Core Modules:** [M01 LLM Foundations](../../../../01-LLM-FOUNDATIONS/README.md) · [M05 Tools, API, and MCP](../../../../05-TOOLS-API-AND-MCP/README.md) · [M06 Agents and Orchestration](../../../../06-AGENTS-AND-ORCHESTRATION/README.md) · [M08 AI Security and Governance](../../../../08-AI-SECURITY-AND-GOVERNANCE/README.md) · [M09 Observability and SRE](../../../../09-OBSERVABILITY-AND-SRE/README.md) · [M10 Cost, Latency, and Scale](../../../../10-COST-LATENCY-AND-SCALE/README.md) · [M11 Advanced Agents and Durability](../../../../11-ADVANCED-AGENTS-AND-DURABILITY/README.md)

Domain 1 tests whether you can translate messy enterprise requirements into a defensible Claude system architecture. At the Professional level, the exam rarely asks what an architectural pattern is in the abstract. Instead, it presents competing constraints—such as strict cloud data residency, a tight Service Level Agreement (`SLA`), irreversible financial or legal actions, and a platform team's desire for zero-operations hosting—and asks you to identify the **binding constraint**, select the simplest sound architecture, and accept the resulting trade-offs explicitly.

---

## 1. Exam Scope & Objective Coverage Map

| # | Official Named Skill (`CCAR-P v1.1`) | Guide Section | Scenarios | Diagnostics | Practice Questions |
|---|---|---|---|---|---|
| 1.1 | **Task Delegation Between Claude and Humans** | [Section 4.1](#41-task-delegation-between-claude-and-humans) | [Scenarios S1–S3](../Architecture-Scenarios/Scenarios.md) | — | [Questions.md](../Question-Bank/Questions.md) |
| 1.2 | **End-to-End Architecture Evaluation** | [Section 4.2](#42-end-to-end-architecture-evaluation) | [Scenarios S1–S3](../Architecture-Scenarios/Scenarios.md) | [Diag D1](../Decision-Tradeoffs/Diagnostics.md) | [Questions.md](../Question-Bank/Questions.md) |
| 1.3 | **Architectural Pattern Selection** | [Section 4.3](#43-architectural-pattern-selection) | [Scenarios S1–S3](../Architecture-Scenarios/Scenarios.md) | — | [Q1–Q5](../Question-Bank/Questions.md) |
| 1.4 | **Orchestrator and Subagent Decomposition** | [Section 4.4](#44-orchestrator-and-subagent-decomposition) | [Scenarios S1–S3](../Architecture-Scenarios/Scenarios.md) | [Diag D2](../Decision-Tradeoffs/Diagnostics.md) | [Q1–Q5](../Question-Bank/Questions.md) |
| 1.5 | **Value-Based Architectural Decisions** | [Section 4.5](#45-value-based-architectural-decisions) | [Scenarios S2–S3](../Architecture-Scenarios/Scenarios.md) | — | [Questions.md](../Question-Bank/Questions.md) |
| 1.6 | **Deployment Surface and Agent Runtime Selection** | [Section 4.6](#46-deployment-surface-and-agent-runtime-selection) | [Scenarios S1–S3](../Architecture-Scenarios/Scenarios.md) | [cert_diagnostics.py](../cert_diagnostics.py) | [Q1–Q5](../Question-Bank/Questions.md) |

---

## 2. Prerequisites

Before tackling Domain 1 scenarios, make sure you are comfortable with:
- **Distributed Systems Basics:** Understanding synchronous request-response versus asynchronous execution, single points of failure, rate-limit propagation, and how trust boundaries separate untrusted inputs from privileged state-changing endpoints.
- **Enterprise Cloud & Compliance Vocabulary:** Knowing the difference between where data is *processed* (data residency) and how long logs or payloads are *stored* (data retention), as well as what an Architecture Decision Record (`ADR`) and a Service Level Agreement (`SLA`) commit a team to.
- **Claude Platform Fundamentals:** Familiarity with the Messages API multi-turn tool loop, the Claude Agent SDK (`claude-agent-sdk`), and cloud marketplace hosting options (Amazon Bedrock, Google Vertex AI, and Microsoft Foundry).

---

## 3. Core Mental Model

**In plain terms:** Designing a Claude system is like building a house on a budget—you start with the rules you *cannot* break (such as where data is allowed to live and which actions cannot be undone), and then pick the simplest design that fits inside those walls.

Every Domain 1 architecture decision flows from **binding constraints downward** rather than from hype upward. First, legal and cloud-boundary rules determine *where* inference may run (Deployment Surface) and *who* hosts the loop (Agent Runtime). Second, process predictability and risk determine *how much autonomy* Claude receives (Architectural Pattern and Human Delegation). Third, context limits and failure isolation determine whether a single context suffices or whether you need a flat hub-and-spoke orchestrator with typed subagent contracts.

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    C["Enterprise Constraints"] --> R{"Cloud Boundary\nResidency Required?"}
    R -- "Yes" --> M["Bedrock / Vertex\n/ Foundry"]
    R -- "No" --> A["Anthropic API"]
    M --> M1["Trade-off: Feature lag\n+ Self-hosted SDK/loop"]
    M --> M2["Foundry HTTP 400 on:\nDynamic Filtering,\nresponse inclusion,\ncache bypass, Skills,\nPTC, and Files API"]
    A --> A1{"Want Hosted Loop\n& Session State?"}
    A1 -- "Yes" --> MA["Claude Managed Agents"]
    A1 -- "No" --> SDK["Self-Hosted Agent SDK\nor Messages API"]
```

Notice the core discipline in that flow: you never get cloud-boundary residency, zero feature lag, and zero-operations managed agent hosting in the same box. An Architect's job is to name the binding constraint first and design cleanly around the trade-off it forces.

---

## 4. Concepts & Technical Deep Dives

### 4.1 Task Delegation Between Claude and Humans

**What it is & why it exists:** Task delegation defines which steps in a business workflow are executed autonomously by Claude, which are drafted by Claude for human review, and which must remain strictly human-owned. This boundary exists because Large Language Models (`LLMs`) are probabilistic: they excel at synthesis, classification, and drafting, yet they cannot legally bear fiduciary, medical, or regulatory accountability for irreversible actions.

**Mechanism:** Evaluate every workflow step along three axes:
1. **Reversibility:** Can the action be undone cleanly via compensation or rollback (for example, creating a draft ticket vs. wiring `$250,000` or deleting a production database)?
2. **Stakes:** What is the financial, legal, safety, or reputational blast radius if Claude is confidently wrong 2% of the time?
3. **Accountability:** Does a regulation or internal policy require a named human decision-maker to sign off?

| Delegation Mode | Appropriate Workloads | Required Controls | When NOT to Use |
|---|---|---|---|
| **Delegate to Claude** | Read-only triage, summarization, classification, reversible low-stakes updates | Schema validation, audit logging, confidence/abstention thresholds | Any irreversible external commitment or policy exception |
| **Handle Collaboratively** | Underwriting memos, incident root-cause briefs, contract redlines | Claude gathers evidence with citations; human approves or edits final action | Low-value high-volume chores where human review creates a bottleneck without reducing risk |
| **Retain with Humans** | Final credit/loan approval, legal sign-offs, production access grants, policy exceptions | Deterministic Human-in-the-Loop (`HITL`) approval gate outside the prompt | Purely mechanical read-only formatting where human latency adds zero safety value |

**Exam insight:** Never rely on a system prompt instruction ("ask the user before transferring funds") as your sole delegation control. If a step is irreversible and high-stakes, enforce the pause in deterministic application code before the side-effecting tool executes.

---

### 4.2 End-to-End Architecture Evaluation

**What it is & why it exists:** An end-to-end architecture spans **input ingestion**, **processing and tool execution**, **output validation**, and **feedback/observability**. Evaluating an architecture means stress-testing every stage against stated scalability, maintainability, and access-control requirements to find **which component fails first** under a specified load spike or trust failure.

**How to evaluate systematically:**
1. **Trace the critical path under peak load:** Check where tokens, concurrent requests, or downstream database connections saturate first. For example, if 500 concurrent users trigger an uncached 80K-token prompt without prompt caching, Input Tokens Per Minute (`ITPM`) rate limits fail before your web tier does.
2. **Trace the trust boundary:** Ask what happens when an untrusted input (such as a customer email or third-party Model Context Protocol (`MCP`) tool output) enters the context window. If the agent holds broad write credentials without per-caller authorization inside the tool server, the authorization boundary fails first.
3. **Trace the feedback and recovery path:** If a downstream worker times out or returns malformed output, does the system surface partial failure cleanly, or does it silently drop work and corrupt downstream state?

**Trade-offs:** Adding synchronous validation layers (guardrail classifiers, cross-encoder rerankers, human approval queues) improves safety and maintainability but adds tail latency and operational complexity. Always verify whether the added stage keeps the critical path inside the stated `SLA`.

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    I["1. Input Ingestion\n(Untrusted Payloads)"] --> P["2. Processing &\nTool Execution"]
    P --> O["3. Output Validation\n(& Action Gate)"]
    O --> F["4. Feedback &\nRecovery Path"]
    I -. "Fails First:\nPrompt Injection" .-> T1["Trust Gap: Missing\nPer-Caller AuthZ"]
    P -. "Fails Second:\nScale Bottleneck" .-> L1["Load Gap: Uncached\nITPM Saturation"]
    O -. "Fails First:\nUnchecked Action" .-> T2["Safety Gap: Missing\nHITL Approval Gate"]
```

---

### 4.3 Architectural Pattern Selection

**What it is & why it exists:** Architectural pattern selection matches the degree of control-flow autonomy to the predictability, governance, and reuse profile of the problem. Over-engineering a predictable workflow into an autonomous agent is the single most common architectural mistake on the exam.

| Pattern | When to Use | Delegation Boundary | Failure Mode if Misused |
|---|---|---|---|
| **Augmented LLM** | Single-turn enrichment, extraction, or classification backed by retrieval or a deterministic tool | Deterministic code owns all control flow; Claude performs one bounded inference step | Fails on multi-step tasks requiring iterative verification or tool-driven branching |
| **Workflow (Deterministic DAG)** | Predictable multi-step processes (for example, claims intake, classification, routing, and drafting) modeled as a Directed Acyclic Graph (`DAG`) | Code owns every branch and retry; Claude executes bounded reasoning nodes | Brittle when input paths cannot be enumerated upfront |
| **Agentic Loop** | Open-ended investigation where the next step genuinely depends on intermediate tool outputs | Claude owns step selection inside strict tool, turn, and budget guardrails | Unpredictable tail latency, runaway token spend, and harder auditability |
| **Skills-Based Architecture** | Reusable domain playbooks packaged with progressive disclosure across multiple teams | Central domain team owns Skill definitions; runtime loads instructions on demand | Bloats context and degrades tool selection if all Skills are loaded monolithically up front |

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    Q1{"Reusable Playbook\nAcross Teams?"}
    Q1 -- "Yes" --> SK["Skills-Based\nArchitecture"]
    Q1 -- "No" --> Q2{"Are Steps Known\nUpfront?"}
    Q2 -- "Single Step" --> AU["Augmented LLM"]
    Q2 -- "Multi-Step" --> WG["Workflow\n(Deterministic DAG)"]
    Q2 -- "Open-Ended" --> AG["Agentic Loop"]
```

**When to combine patterns:** Hybrid designs are often optimal. Keep a deterministic `DAG` workflow for the predictable 90%+ fast path and route only genuine unstructured exceptions to a bounded subagent, rather than turning the entire pipeline into an open-ended agentic loop.

---

### 4.4 Orchestrator and Subagent Decomposition

**What it is & why it exists:** When a task exceeds what a single context window can hold cleanly—or mixes incompatible trust levels and tool sets—you decompose it into a **coordinator (orchestrator)** and specialized **worker subagents**. This prevents context rot and limits blast radius.

**Verified Anthropic invariants & mechanisms:**
1. **Flat Hub-and-Spoke Topology:** Use a central coordinator that dispatches to specialized leaf subagents. Avoid mesh subagent-to-subagent chatter, and do not allow leaf subagents to spawn nested subagents (which destroys observability and multiplies token cost).
2. **Zero Inherited Memory (`[]`):** Subagents start with an **empty conversation history (`[]`)**. They do not automatically see the coordinator's prior turns. The coordinator must inject the exact task specification, explicit facts, and minimal required tools.
3. **Parallel Dispatch Mechanics:** To run independent subagents concurrently in the Claude Agent SDK, ensure `"Agent"` is included in `allowed_tools` (Python `snake_case`) and emit all `Agent` tool calls in **one coordinator turn**.
4. **Diagnosis Rule for Missing Synthesis Topics:** If every individual worker subagent returns accurate results for its assigned slice, yet the final report omits an entire topic, the fault lies in the **coordinator's task decomposition or synthesis**, not the workers.
5. **Typed Contracts & History Invariants:** Require workers to return structured outputs (for example, Pydantic-validated JSON via `output_config={"format": ...}` or `.parse()`) so the coordinator does not misparse free-form prose. Preserve `ThinkingBlock` signatures verbatim across tool turns (stripping them causes HTTP `400`), handle `stop_reason == "pause_turn"` by passing the assistant turn back unchanged, and use **two-pass decomposition** (Pass 1 per-file finding cards -> Pass 2 cross-file contract checks) for large codebase reviews.
6. **Session Lifecycle:** Use `fork_session=True` (`--fork-session`) to branch cleanly from a shared baseline when comparing designs. After major repository rewrites (such as a `git rebase`), carry a structured summary into a fresh session rather than resuming stale line numbers.

```python
# VALID: coordinator enables "Agent" in allowed_tools and echoes ThinkingBlock / pause_turn unchanged
coordinator_options = {
    "allowed_tools": ["Agent", "Read", "Grep"],
    "permission_mode": "dontAsk",
}

def resume_turn_safely(messages: list[dict], assistant_msg: dict, stop_reason: str) -> list[dict]:
    # Preserve ThinkingBlock signatures verbatim; never strip or summarize pause_turn blocks.
    messages.append(assistant_msg)
    if stop_reason == "pause_turn":
        return messages  # Re-send immediately without injecting a synthetic user turn
    return messages

# INVALID (causes HTTP 400 or silent sequential bottleneck):
# 1) Stripping block["signature"] from ThinkingBlock before appending assistant_msg
# 2) Omitting "Agent" from allowed_tools or dispatching one subagent per turn
```

```mermaid
---
config:
  fontFamily: "Arial, sans-serif"
---
sequenceDiagram
    participant C as "Coordinator<br/>(Hub)"
    participant W1 as "Worker 1<br/>(Memory: [])"
    participant W2 as "Worker 2<br/>(Memory: [])"
    C->>W1: "Analyze Policy Slice A<br/>(Typed Schema)"
    C->>W2: "Analyze Policy Slice B<br/>(Typed Schema)"
    W1-->>C: "OK: JSON Finding Card"
    W2-->>C: "ERR: Timeout (Coverage Note)"
    C->>C: "Synthesize + Surface<br/>Partial Coverage Gap"
```

---

### 4.5 Value-Based Architectural Decisions

**What it is & why it exists:** Senior architects are evaluated on business outcomes, not cleverness. Value-based architectural decisions require choosing the design that maximizes measurable business value under a stated cost ceiling or `SLA`, rather than optimizing a vanity metric like raw tokens per second.

**The five business value pillars tested in `CCAR-P`:**
1. **Efficiency:** Reducing unit cost or manual handling time per transaction.
2. **Transformation:** Enabling a capability that was previously infeasible (for example, 100% contract coverage instead of 5% random sampling).
3. **Productivity:** Accelerating cycle time for engineers, analysts, or support staff.
4. **Solution Cost:** Total cost of ownership, including inference, retrieval infrastructure, engineering maintenance, and human review labor.
5. **Performance SLAs:** Latency (`p95`/`p99`), availability, and accuracy floors required by the business.

**How to apply it:** When two proposals both work functionally, reject the one that violates the binding `SLA` or unit-economics ceiling, and reject "gold-plated" architectures (such as running Opus 5.5 with full agentic search for a simple classification step) when a deterministic workflow or Haiku 5.5 tier achieves the required business outcome at a fraction of the cost.

| Value Pillar | Primary Question to Ask | Typical Architectural Lever | Exam Trap to Avoid |
|---|---|---|---|
| **Efficiency** | Does this lower unit cost or handling time per case? | Enable prompt caching, route triage to Haiku, and batch offline jobs | Using Opus for high-volume mechanical classification |
| **Transformation** | Does this unlock coverage previously impossible manually? | Automate 100% audit sampling while routing exceptions to a Human-in-the-Loop (`HITL`) gate | Over-gating low-risk paths until throughput collapses |
| **Productivity** | Does this accelerate human analyst or engineer cycle time? | Use collaborative drafting with inline source citations so reviewers verify claims quickly | Forcing humans to verify ungrounded prose from scratch |
| **Solution Cost** | What is the total cost including inference, infrastructure, and review? | Load small static corpora directly into context instead of operating a vector database | Building a managed vector pipeline for 150 KB of static policy |
| **Performance SLAs** | Does `p95` latency and accuracy hold under peak load? | Combine pre-built Hybrid Retrieval-Augmented Generation (`RAG`) with cache-aware `ITPM` routing | Multi-turn agentic search on a strict sub-2-second `SLA` |

---

### 4.6 Deployment Surface and Agent Runtime Selection

**What it is & why it exists:** Choosing *where* Claude runs (Deployment Surface) and *what* executes the multi-turn loop (Agent Runtime) is the highest-leverage infrastructure decision in an enterprise design.

**Verified Surface Parity & Constraints:**
- **Anthropic API (First-Party):** Immediate access to new Claude models and features, **Claude Managed Agents** (`managed-agents-2026-04-01`), `Files API`, `Agent Skills`, `Programmatic Tool Calling (PTC)`, and `Dynamic Filtering`. Supports Zero-Data Retention (`ZDR`), **but** inference is processed on Anthropic-managed infrastructure, not inside your Amazon Web Services (`AWS`), Google Cloud Platform (`GCP`), or Azure cloud boundary.
- **Amazon Bedrock & Google Vertex AI:** Keep model inputs inside your `AWS` or `GCP` cloud boundary to satisfy cloud data-residency attestations. **Trade-offs:** marketplace feature lag relative to the Anthropic API, **no Claude Managed Agents on Google Vertex AI** (Amazon Bedrock supports Managed Agents in public preview, while Generally Available (`GA`) day-one parity remains on the first-party API), and your engineering team owns any self-hosted agent loop and session state.
- **Microsoft Foundry:** Keeps model inputs inside your Azure cloud boundary, **but** enforces **hard HTTP `400` exclusions** on `Dynamic Filtering`, `response inclusion`, `cache bypass`, `Agent Skills`, `Programmatic Tool Calling`, and the `Files API`, and does not support Claude Managed Agents.

> **Critical Exam Rule:** Never confuse **Zero-Data Retention (`ZDR`)** with **data residency**. `ZDR` governs *how long* Anthropic retains payloads after inference; it does **not** keep processing inside your AWS, GCP, or Azure cloud boundary.

**Runtime Selection:**
- **Messages API Loop:** Best when you need total control over custom state, custom durability (such as Temporal or LangGraph), or a simple deterministic workflow.
- **Self-Hosted Agent SDK (`claude-agent-sdk`) or Headless Claude Code:** Best when you need built-in subagent orchestration, hooks, and tool loops while keeping execution inside your own Virtual Private Cloud (`VPC`), Continuous Integration and Continuous Delivery (`CI/CD`) runner, or cloud boundary (Bedrock, Vertex AI, Foundry, or Anthropic API).
- **Claude Managed Agents:** Best when you want zero-operations hosted loop execution, sandboxing, and session state—GA on the first-party Anthropic API (and in public preview on Amazon Bedrock), while unavailable on Google Vertex AI and Microsoft Foundry.

### Multi-Axis Surface & Runtime Trade-Off Matrix

| Option (Surface or Runtime) | Latency | Feature Availability | Hosting | Session State | Sandboxing | Data Custody |
|---|---|---|---|---|---|---|
| **Anthropic API** *(Surface)* | Direct first-party routing delivers the lowest platform overhead and full prompt caching support. | Provides day-one access to new models, `Files API`, `Agent Skills`, `PTC`, `Dynamic Filtering`, and Managed Agents. | Hosted by Anthropic on first-party infrastructure outside your cloud account. | Stateless at the raw Messages API layer unless paired with Managed Agents or your own store. | Available via Anthropic-hosted containers when using code execution or Managed Agents. | Supports `ZDR` for retention duration, yet inference runs outside your AWS, Google Cloud Platform (`GCP`), or Azure boundary. |
| **Amazon Bedrock** *(Surface)* | Delivers low regional latency inside AWS with cross-region inference profiles and prompt caching. | Experiences marketplace feature lag relative to the first-party API; supports Managed Agents in public preview. | Managed AWS endpoints accessed inside your AWS account and `VPC`. | Stateless model endpoint; your application or self-hosted runtime manages conversation state. | Your team provisions and isolates tool execution environments inside AWS compute services. | Inference and payloads remain inside your AWS cloud boundary to satisfy AWS data-residency requirements. |
| **Google Vertex AI** *(Surface)* | Delivers low regional latency inside `GCP` with regional and global endpoint options. | Experiences marketplace feature lag relative to the first-party API and offers no Managed Agents. | Managed `GCP` endpoints accessed inside your `GCP` project and `VPC`. | Stateless model endpoint; your application or self-hosted runtime manages conversation state. | Your team provisions and isolates tool execution environments inside `GCP` compute services. | Inference and payloads remain inside your `GCP` cloud boundary to satisfy `GCP` data-residency requirements. |
| **Microsoft Foundry** *(Surface)* | Delivers low regional latency inside Azure, while unsupported beta parameters fail fast with HTTP `400`. | Enforces hard HTTP `400` exclusions on `Dynamic Filtering`, `response inclusion`, `cache bypass`, `Agent Skills`, `Programmatic Tool Calling (PTC)`, and the `Files API`, with no Managed Agents. | Managed Azure endpoints deployed inside your Azure subscription and virtual network. | Stateless model endpoint; your application or self-hosted runtime manages conversation state. | Your team provisions and isolates tool execution environments inside Azure compute resources. | Inference and payloads remain inside your Azure cloud boundary to satisfy Azure data-residency requirements. |
| **Messages API Loop** *(Runtime)* | Adds minimal runtime overhead because your code calls the model endpoint directly. | Supports every feature exposed by the underlying surface with complete control over tool loops. | Self-hosted by your team on any compute platform or durable engine such as Temporal. | Owned completely by your application database, checkpoint store, or workflow engine. | Your team implements all tool-execution isolation, filesystem limits, and egress controls. | Follows the deployment surface you call, while all loop logs and state remain in your infrastructure. |
| **Self-Hosted Agent SDK / Headless Claude Code** *(Runtime)* | Adds light local orchestration overhead for subagent dispatch, hooks, and tool loops. | Provides built-in subagents, hooks, `allowed_tools`, and `fork_session` across all four deployment surfaces. | Self-hosted inside your own `VPC`, container orchestrator, or headless CI/CD runner. | Persisted in your own storage via session files and explicit `fork_session` branching. | Controlled by your container boundaries, OS permissions, and `allowed_tools` configuration. | Loop execution and session artifacts stay inside your `VPC`, while inference follows your chosen surface. |
| **Claude Managed Agents** *(Runtime)* | Managed orchestration removes self-hosted setup, though container startup adds initial session latency. | Exposes the full first-party feature set (`managed-agents-2026-04-01`) on the Anthropic API (with public-preview support on Amazon Bedrock), and is **unavailable** on Vertex AI or Foundry. | Zero-operations runtime hosted and scaled by Anthropic (or AWS Bedrock in preview). | Built-in durable server-side session state managed automatically. | Isolated execution containers with built-in tool sandboxing. | First-party GA requires Anthropic API processing; AWS boundary residency requires Bedrock public preview or self-hosted `Agent SDK`. |

---

## 5. Progressive Worked Examples (Python 3.12+)

### Example 1: Minimal Deployment Surface & Runtime Check

This minimal script uses [`solve_deployment_architecture`](../cert_diagnostics.py) to verify how a hard cloud-residency constraint immediately eliminates first-party Managed Agents and flags Microsoft Foundry's HTTP `400` exclusions. Run it from `CERTIFICATION-PREP/anthropic/claude-certified-architect-professional/` (or set `PYTHONPATH=..` from inside `Domain-Study-Guides/`).

```python
from cert_diagnostics import DeploymentConstraints, solve_deployment_architecture

rec = solve_deployment_architecture(
    DeploymentConstraints(
        require_cloud_residency=True,
        preferred_cloud="azure",
        prefer_managed_agent_runtime=True,
        required_features=("dynamic_filtering", "files_api"),
    )
)
print(f"Surface: {rec.surface} | Runtime: {rec.runtime}")
print(f"Binding constraint: {rec.binding_constraint}")
for warning in rec.warnings:
    print(f"WARNING: {warning}")
```

**Why this works:** It encodes the exam's strict constraint hierarchy: hard residency overrides hosting preference (`prefer_managed_agent_runtime=True`), forcing `microsoft_foundry` + `self_hosted_agent_sdk`, and surfaces the exact HTTP `400` feature conflicts before a line of application code is written.

### Example 2: Production End-to-End Architecture Evaluator (Load & Trust Bottleneck Finder)

In Domain 1, you are frequently asked to inspect a proposed architecture and identify **which component fails first** under load or trust failure. The following standalone Python 3.12+ evaluator models an end-to-end pipeline and flags the first-failing bottleneck deterministically.

```python
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PipelineSpec:
    """Simplified end-to-end architecture specification for bottleneck analysis."""

    name: str
    peak_requests_per_min: int
    tokens_per_request: int
    itpm_limit: int
    has_prompt_cache: bool
    cache_hit_ratio: float
    untrusted_input_enters_context: bool
    tool_server_enforces_caller_authz: bool
    has_side_effecting_tools: bool
    has_hitl_gate_for_irreversible: bool


def evaluate_end_to_end_architecture(spec: PipelineSpec) -> dict[str, str]:
    """Identify the first failing component under trust or load stress."""
    # Trust and safety failures precede scale failures in enterprise architecture.
    if spec.has_side_effecting_tools and not spec.has_hitl_gate_for_irreversible:
        return {
            "first_failure": "Output / Action Gate",
            "category": "Delegation & Accountability Failure",
            "remediation": (
                "Add a deterministic pre-execution Human-in-the-Loop (HITL) gate "
                "for irreversible actions instead of relying on prompt instructions."
            ),
        }

    if spec.untrusted_input_enters_context and not spec.tool_server_enforces_caller_authz:
        return {
            "first_failure": "Tool Authorization Boundary",
            "category": "Access-Control Failure",
            "remediation": (
                "Enforce per-caller authorization inside the tool server so prompt "
                "injection in untrusted context cannot escalate privileges."
            ),
        }

    # Check whether cache-aware Input Tokens Per Minute (ITPM) saturates under peak load.
    effective_uncached_ratio = 1.0 - (spec.cache_hit_ratio if spec.has_prompt_cache else 0.0)
    effective_itpm = int(
        spec.peak_requests_per_min * spec.tokens_per_request * effective_uncached_ratio
    )
    if effective_itpm > spec.itpm_limit:
        return {
            "first_failure": "Inference Rate Limit (ITPM Saturation)",
            "category": "Scalability Failure",
            "remediation": (
                f"Effective ITPM ({effective_itpm:,}) exceeds limit ({spec.itpm_limit:,}). "
                "Enable prompt caching or reduce per-request context size."
            ),
        }

    return {
        "first_failure": "None",
        "category": "Healthy",
        "remediation": "Architecture satisfies stated trust and load constraints.",
    }


if __name__ == "__main__":
    candidate = PipelineSpec(
        name="Claims Triage v1",
        peak_requests_per_min=120,
        tokens_per_request=45_000,
        itpm_limit=2_000_000,
        has_prompt_cache=False,
        cache_hit_ratio=0.0,
        untrusted_input_enters_context=True,
        tool_server_enforces_caller_authz=True,
        has_side_effecting_tools=True,
        has_hitl_gate_for_irreversible=True,
    )
    print(evaluate_end_to_end_architecture(candidate))
```

**Edge cases:** Notice two architectural nuances in this model. First, trust-boundary gaps (missing `HITL` on irreversible actions or missing server-side authorization) are flagged *before* throughput math because a fast, scalable system that leaks data or executes unauthorized wires fails on day one. Second, Anthropic rate limits are **cache-aware** for `ITPM` on supported models, which is why enabling prompt caching can relieve an `ITPM` bottleneck without changing the model tier.

---

## 6. Decision Frameworks & Constraint-Flip Scenarios

### Constraint-Flip Matrix

| Baseline Scenario | Flipped Constraint | Architectural Shift Required | Why the Naive Option Fails |
|---|---|---|---|
| **Flip 1: Predictable 4-stage claims `DAG` workflow** | 8% of incoming claims arrive as unstructured multi-document exceptions | Keep the deterministic `DAG` for the 92% fast path, and route only the 8% exceptions to a bounded subagent | Converting the entire pipeline into an open-ended agentic loop blows latency and cost on the 92% predictable traffic |
| **Flip 2: First-party Anthropic API with `Agent Skills` and `Files API`** | Legal mandates processing inside the company's Azure subscription | Migrate to **Microsoft Foundry** with a self-hosted `claude-agent-sdk` runtime, and refactor away from `Agent Skills` and the `Files API` | Foundry enforces hard HTTP `400` on `Agent Skills` and `Files API`, and `ZDR` on the Anthropic API does not satisfy Azure boundary residency |
| **Flip 3: Single-agent codebase reviewer** | Repository grows to 400 files, causing context rot and missed cross-file bugs | Switch to a **two-pass hub-and-spoke orchestrator** where Pass 1 creates parallel per-file finding cards and Pass 2 runs cross-file contract synthesis | Single context hits attention degradation, and mesh subagents lose observability |
| **Flip 4: Automated customer refund assistant** | Refunds above `$500` are irreversible and regulated | Delegate reversible adjustments of `$500` or less with audit logs, and enforce a deterministic `HITL` gate for amounts above `$500` | Relying on prompt wording ("always ask a manager over $500") is not an enforceable control |

---

## 7. Failure Modes & Troubleshooting

| Symptom | Likely causes | Evidence to inspect | Correct diagnosis | Recommended fix | Exam trap |
|---|---|---|---|---|---|
| **HTTP `400` immediately after moving a working Anthropic API app to Microsoft Foundry** | App still sends `Files API`, `Agent Skills`, `Programmatic Tool Calling`, `Dynamic Filtering`, `response inclusion`, or `cache bypass` parameters | API error payload and request headers or tools configuration | Microsoft Foundry hard-excludes those six features | Replace `Files API` with inline or cloud storage, replace `Agent Skills` with explicit prompt or tool loading, and disable `PTC`, `Dynamic Filtering`, `response inclusion`, and `cache bypass` | Blaming Identity and Access Management (`IAM`) permissions or regional quota instead of Foundry's feature exclusions |
| **Final orchestrator report omits an entire topic while every worker output looks accurate** | Coordinator's task decomposition missed the topic or synthesis prompt dropped it | Coordinator plan, subagent task prompts, and individual worker outputs | **Coordinator decomposition/synthesis failure**, not worker failure | Fix the coordinator's task-splitting and typed synthesis contract | Upgrading the worker model tier when the workers already succeeded |
| **Subagents execute sequentially instead of concurrently, doubling latency** | Coordinator emits one `Agent` call per turn, or `"Agent"` is missing from `allowed_tools` | Coordinator turn trace and `allowed_tools` configuration | Sequential turn dispatch or missing `"Agent"` permission | Include `"Agent"` in `allowed_tools` and emit all independent `Agent` calls in one coordinator turn | Increasing max output tokens or switching to a faster model tier |
| **Audit rejects architecture that uses Anthropic API + `ZDR` for "EU/AWS cloud residency"** | Team equated Zero-Data Retention (`ZDR`) with cloud-boundary residency | Data-flow diagram and compliance attestation wording | `ZDR` governs retention duration, not processing location | Deploy on Amazon Bedrock or Google Vertex AI in the required region with self-hosted Agent SDK | Assuming `ZDR` keeps inference inside the customer's AWS/GCP/Azure VPC |

---

## 8. What Candidates Commonly Confuse

| Concept A | Concept B | Difference | How to identify in a scenario | Memory aid |
|---|---|---|---|---|
| **Zero-Data Retention (`ZDR`)** | **Cloud Data Residency** | `ZDR` means payloads are not retained after inference; residency means inference executes inside your AWS/GCP/Azure boundary | Look for "must not leave our AWS/Azure/GCP boundary" (residency) versus "must not be stored after inference" (`ZDR`) | Remember that `ZDR` controls how long data is stored, whereas residency controls where processing happens. |
| **Workflow (`DAG`)** | **Agentic Loop** | In a workflow, code owns branching; in an agentic loop, Claude chooses the next step from tool outputs | Look for fixed stages ("intake, classify, and route") versus open-ended discovery ("investigate until resolved") | Use a workflow when deterministic code steers the path, and use an agent when Claude steers dynamically. |
| **Claude Managed Agents** | **Claude Agent SDK** | Managed Agents is Anthropic's hosted runtime (GA on first-party API; public preview on Amazon Bedrock; unavailable on Vertex AI/Foundry); Agent SDK is a library you self-host anywhere | Look for "zero-ops hosted session state" (Managed Agents) versus "inside our VPC on Bedrock/Vertex/Foundry" (Agent SDK) | Choose Managed Agents when Anthropic hosts the loop (or Bedrock preview fits), and choose the Agent SDK when you host inside your own cloud. |
| **Collaborative Delegation** | **Full Delegation** | Collaborative means Claude drafts and gathers evidence while a human commits; Full means Claude executes end-to-end | Look for irreversible stakes, legal sign-off, or fiduciary accountability | Let Claude draft and synthesize evidence, while a named human signs off on irreversible commitments. |

---

## 9. Active Recall, Flashcards & Teach-Back Prompts

### Scenario Quick-Checks

1. **Scenario 1 (Cloud Migration Failure):** A platform team migrates a working Anthropic API document-triage agent to **Microsoft Foundry** inside its Azure subscription and immediately sees HTTP `400` errors on every request. The team has already verified its Azure Identity and Access Management (`IAM`) roles and regional quota. What is the most likely root cause, and which six features must be audited?

<details>
<summary>Show Answer</summary>

Microsoft Foundry enforces hard HTTP `400` exclusions on six features: `Dynamic Filtering`, `response inclusion`, `cache bypass`, `Agent Skills`, `Programmatic Tool Calling (PTC)`, and the `Files API`. The team should inspect the request payload and disable or replace whichever of those excluded features the application still sends, rather than changing `IAM` roles or quota settings.

</details>

2. **Scenario 2 (Missing Topics in Multi-Agent Synthesis):** A hub-and-spoke compliance orchestrator dispatches four parallel worker subagents to review separate policy sections. Every worker returns accurate, schema-validated findings for its assigned section, yet the final executive summary completely omits the data-retention section. Where is the defect, and what should you fix?

<details>
<summary>Show Answer</summary>

The defect lies in the **coordinator's task decomposition or synthesis contract**, not in the workers or their model tier. Audit the coordinator's task-splitting plan and synthesis prompt, and enforce a typed checklist contract that requires every assigned slice to appear in the final output (or explicitly report a coverage gap).

</details>

3. **Scenario 3 (Predictable Workflow vs. Agentic Loop):** A finance operations team processes 10,000 standard invoices per day through a fixed four-stage sequence (extract fields, match purchase order, verify policy cap, and draft approval note). Only 5% of invoices involve ambiguous multi-document exceptions. Should you replace the pipeline with an open-ended autonomous agentic loop?

<details>
<summary>Show Answer</summary>

No. Keep a **deterministic Directed Acyclic Graph (`DAG`) workflow** for the predictable 95% fast path to preserve low latency, predictable cost, and auditability, and route only the 5% ambiguous exceptions to a bounded subagent with a Human-in-the-Loop (`HITL`) approval gate for irreversible payments.

</details>

### Flashcards & Teach-Back Prompts

Try answering each prompt before checking the key below.

1. **Flashcard 1:** A healthcare enterprise requires all Protected Health Information (`PHI`) to remain inside its AWS `us-east-1` boundary and wants a zero-operations hosted agent loop. Why can it not use **GA Claude Managed Agents without preview risk**, and what must it use instead?
2. **Flashcard 2:** Which six features return **HTTP `400`** on **Microsoft Foundry**?
3. **Flashcard 3:** In a hub-and-spoke orchestrator, what is the initial conversation memory of a newly spawned subagent, and what happens if you strip `ThinkingBlock` signatures across tool turns?
4. **Teach-Back Prompt:** Explain in two plain sentences to a VP of Engineering why turning a predictable 4-step invoice-approval pipeline into an autonomous agentic loop hurts both `SLA` predictability and auditability.

### Active Recall Answer Key
1. First-party GA **Claude Managed Agents** runs on the Anthropic API (Amazon Bedrock offers public-preview support with feature lag; Google Vertex AI and Microsoft Foundry do not support it). For GA AWS boundary residency without preview risk, the enterprise should deploy on **Amazon Bedrock** and self-host the agent loop using `claude-agent-sdk` or the Messages API.
2. `Dynamic Filtering`, `Agent Skills`, `Programmatic Tool Calling (PTC)`, `Files API`, `response inclusion`, and `cache bypass`.
3. A newly spawned subagent starts with an **empty memory (`[]`)** and receives only what the coordinator explicitly injects. Stripping `ThinkingBlock` signatures across tool turns causes an **HTTP `400`** error.
4. When your process steps are already known, letting an LLM choose the control flow adds unnecessary round-trips, unpredictable tail latency, and variable token cost without adding capability. Keeping branching in deterministic code (`DAG`) makes every path testable, auditable, and fast while reserving Claude for the bounded reasoning steps.

---

## 10. Mastery Checklist & Remediation

- [ ] **Skill 1.1:** I can classify any business step into Delegate, Collaborate, or Retain-with-Human using reversibility, stakes, and accountability ([Section 4.1](#41-task-delegation-between-claude-and-humans)).
- [ ] **Skill 1.2:** I can trace an end-to-end architecture to pinpoint the first component that fails under load or trust failure ([Section 4.2](#42-end-to-end-architecture-evaluation), [Section 5 Example 2](#example-2-production-end-to-end-architecture-evaluator-load--trust-bottleneck-finder)).
- [ ] **Skill 1.3:** I can justify Augmented LLM vs. Deterministic `DAG` Workflow vs. Agentic Loop vs. Skills-Based Architecture ([Section 4.3](#43-architectural-pattern-selection)).
- [ ] **Skill 1.4:** I can design a flat hub-and-spoke orchestrator with explicit context injection, `allowed_tools` parallel dispatch, typed contracts, and clean session lifecycles ([Section 4.4](#44-orchestrator-and-subagent-decomposition)).
- [ ] **Skill 1.5:** I can evaluate competing proposals against business value pillars and reject vanity optimizations that breach the `SLA` or cost ceiling ([Section 4.5](#45-value-based-architectural-decisions)).
- [ ] **Skill 1.6:** I can select Deployment Surface and Agent Runtime accurately, distinguishing `ZDR` from cloud residency and accounting for Microsoft Foundry's HTTP `400` exclusions ([Section 4.6](#46-deployment-surface-and-agent-runtime-selection), [Section 6](#6-decision-frameworks--constraint-flip-scenarios)).

---

## 11. Sources & Version Notes

*Verified against official documentation as of `2026-12-01`.*

- **Official requirement (`CCAR-P v1.1`):** [CCAR-P Exam Blueprint](../Exam-Blueprint.md) — Domain 1 weight (`18%`) and all 6 named skills effective December 7, 2026.
- **Officially documented behavior:** [Anthropic Cloud Deployment Parity (Bedrock / Vertex / Foundry)](https://platform.claude.com/docs/en/build-with-claude/claude-on-amazon-bedrock) — Cloud residency vs. `ZDR`, Managed Agents first-party availability, and Microsoft Foundry `400` exclusions (`SRC-013`, `SRC-023`).
- **Officially documented behavior:** [Building Effective Agents](https://www.anthropic.com/engineering/building-effective-agents) & [Claude Agent SDK Python](https://github.com/anthropics/claude-agent-sdk-python) — Workflows vs. agents, flat hub-and-spoke subagents, empty subagent memory, and `allowed_tools` (`SRC-017`, `SRC-018`).
- **Engineering best practice:** [cert_diagnostics.py](../cert_diagnostics.py) — Reference Python 3.12+ constraint solver for surface and runtime selection.
