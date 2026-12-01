# Domain 1: Solution Design and Architecture (`18%`)

Domain 1 tests whether you can translate messy enterprise requirements into a defensible Claude system architecture. At the Professional level, the exam rarely asks what a pattern is in the abstract. Instead, it gives you competing constraints—such as strict cloud data residency, a tight Service Level Agreement (`SLA`), and a platform team's desire for zero-ops hosting—and asks you to identify the **binding constraint** and the **trade-off you must accept**.

---

## 1. Deployment Surface and Agent Runtime Selection

Selecting where Claude runs (`Deployment Surface`) and what drives the multi-turn loop (`Agent Runtime`) is the highest-leverage decision in an enterprise design.

### Surface Parity vs. Residency Constraints
- **Anthropic API (First-Party):** Gives immediate access to new models and features, **Claude Managed Agents**, `Files API`, `Agent Skills`, `Programmatic Tool Calling (PTC)`, and `Dynamic Filtering`. Supports Zero-Data Retention (`ZDR`), but inputs are processed on Anthropic infrastructure.
- **Amazon Bedrock & Google Vertex AI:** Keep model inputs inside your AWS or GCP cloud boundary to satisfy existing data-residency attestations. Trade-off: marketplace feature lag relative to the Anthropic API, no Claude Managed Agents, and your team owns the agent loop and session state.
- **Microsoft Foundry:** Keeps model inputs inside your Azure boundary, but enforces **hard HTTP `400` exclusions** on `Dynamic Filtering`, `Agent Skills`, `Programmatic Tool Calling`, and the `Files API`, and does not support Claude Managed Agents.

```mermaid
flowchart LR
    C["Enterprise Constraints"] --> R{"Cloud Boundary Residency Required?"}
    R -- "Yes" --> M["Bedrock / Vertex / Foundry"]
    R -- "No" --> A["Anthropic API"]
    M --> M1["Trade-off: Feature lag + Self-hosted Agent SDK or Messages loop"]
    M --> M2["Foundry Note: HTTP 400 on Skills, PTC, Files API, Dynamic Filtering"]
    A --> A1{"Want Hosted Loop & Session State?"}
    A1 -- "Yes" --> MA["Claude Managed Agents"]
    A1 -- "No" --> SDK["Self-Hosted Agent SDK or Messages API"]
```

> **Exam Rule:** Never confuse **Zero-Data Retention (`ZDR`)** with **data residency**. `ZDR` controls *how long* data is retained after inference; it does not keep inference inside your AWS, GCP, or Azure cloud boundary.

### Python 3.12+ Constraint Solver Example
You can verify surface/runtime trade-offs programmatically using [`solve_deployment_architecture`](../cert_diagnostics.py):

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
print(rec.surface, rec.runtime)
# Output: microsoft_foundry self_hosted_agent_sdk
# Warnings flag HTTP 400 exclusions and Managed Agents unavailability.
```

---

## 2. Architectural Pattern Selection & Delegation Boundaries

Choose the simplest pattern that satisfies your governance, reuse, and risk profile:

| Pattern | When to Use | Delegation Boundary | Failure Mode if Misused |
|---|---|---|---|
| **Augmented LLM** | Single-turn enrichment, extraction, or classification with retrieval or a deterministic tool | Human or deterministic code owns all control flow | Fails on multi-step tasks needing iterative verification |
| **Workflow (Deterministic DAG)** | Predictable multi-step processes (e.g., claims intake -> classify -> route -> draft) | Code owns branching; Claude handles bounded reasoning nodes | Brittle when input paths cannot be enumerated upfront |
| **Agentic Loop** | Open-ended investigation where next steps depend on intermediate tool outputs | Claude owns step selection within strict tool and budget guardrails | Unpredictable latency, runaway token spend, harder auditability |
| **Skills-Based Architecture** | Reusable domain playbooks packaged with progressive disclosure across teams | Central team owns Skill definitions; runtime loads instructions on demand | Bloats context if Skills are loaded monolithically instead of on demand |

---

## 3. Orchestrator and Subagent Decomposition

When a workload is too large or risky for a single context window, split it into an **orchestrator** and specialized **subagents**. A sound decomposition must preserve **observability** and **error recovery**:
1. **Clear Task Boundaries:** Each subagent receives only the context and tools required for its subtask (minimal footprint).
2. **Typed Synthesis Contracts:** Subagents return structured outputs (e.g., Pydantic-validated JSON via `output_config={"format": ...}` or `.parse()`) so the orchestrator does not misparse free-form prose.
3. **Failure Isolation:** If a subagent times out or hits a rate limit, the orchestrator must know whether to retry idempotently, fall back, or degrade gracefully—never silently drop partial results.

---

## 4. Task Delegation Between Claude and Humans & Value-Based Decisions

Evaluate every step in a business process against three axes: **reversibility**, **stakes**, and **accountability**.
- **Delegate to Claude:** Read-only synthesis, drafting, classification, and reversible low-stakes updates logged to an audit trail.
- **Handle Collaboratively:** High-impact recommendations (e.g., underwriting memo) where Claude gathers evidence and drafts options, while a human makes the final binding call.
- **Retain with Humans:** Irreversible financial commitments, legal sign-offs, and policy exceptions.

When weighing competing feature proposals under a fixed cost or `SLA` ceiling, anchor on **business value pillars**: efficiency, transformation, productivity, solution cost, and performance SLAs. Reject proposals that optimize a vanity metric (such as raw token throughput) while violating the binding `SLA` or unit-economics ceiling.

---

## 5. Readiness Checklist

- [ ] Can I distinguish **data residency** (processing location) from **ZDR** (retention duration)?
- [ ] Do I know which features return HTTP `400` on **Microsoft Foundry** (`Dynamic Filtering`, `Agent Skills`, `PTC`, `Files API`)?
- [ ] Can I justify when **Workflow** beats an **Agentic Loop** under governance and latency constraints?
- [ ] Can I spot the component that fails first in a proposed end-to-end architecture under load or trust failure?
