# Domain 6: Stakeholder Communication and Lifecycle Management (`7%`)

- **Exam Weight:** `7%` (~4 of 60 scored items) · **Blueprint:** `CCAR-P v1.1` (Effective December 7, 2026)
- **Verified Named Skills (`v1.1`, Effective Dec 7, 2026):**
  1. **Unsupportable Commitments in Requirements and SLAs**
  2. **Architecture Decision Records**
  3. **Operational Handoff Completeness**
- **Canonical Core Modules & Blueprint:** [Exam Blueprint](../Exam-Blueprint.md) · [M09: Observability and SRE](../../../../09-OBSERVABILITY-AND-SRE/README.md) · [M10: Cost, Latency, and Scale](../../../../10-COST-LATENCY-AND-SCALE/README.md) · [M01: LLM Foundations](../../../../01-LLM-FOUNDATIONS/README.md)

Domain 6 (`7%`) tests whether you can protect both engineering teams and business stakeholders from unrealistic promises before launch, document architectural choices honestly when trade-offs are unavoidable, and hand off a production Claude system so the receiving operations team can run it without guesswork. Even though it is the smallest domain by weight, its items appear as subtle scenario traps where a technically impressive option fails because it overpromises certainty or omits an operational dependency.

---

## 1. Exam Scope & Objective Coverage Map

| Official Named Skill (`v1.1`) | Guide Section | Scenarios | Diagnostics | Question Bank |
|---|---|---|---|---|
| **1. Unsupportable Commitments in Requirements and SLAs** | [Section 4.1](#41-unsupportable-commitments-in-requirements-and-slas), [Section 5.1](#51-minimal-example-sla-negotiation-framework--script), [Section 6](#6-decision-frameworks--constraint-flip-scenarios) | `S16` ([Scenarios](../Architecture-Scenarios/Scenarios.md)) | `Diag 9` ([Diagnostics](../Decision-Tradeoffs/Diagnostics.md)) | `Q26` ([Questions](../Question-Bank/Questions.md)) |
| **2. Architecture Decision Records** | [Section 3](#3-core-mental-model), [Section 4.2](#42-architecture-decision-records-adrs), [Section 5.2](#52-full-worked-architecture-decision-record-adr--python-validator) | `S17` ([Scenarios](../Architecture-Scenarios/Scenarios.md)) | `Diag 9` ([Diagnostics](../Decision-Tradeoffs/Diagnostics.md)) | `Q26` ([Questions](../Question-Bank/Questions.md)) |
| **3. Operational Handoff Completeness** | [Section 4.3](#43-operational-handoff-completeness), [Section 5.3](#53-production-operational-handoff-checklist), [Section 6](#6-decision-frameworks--constraint-flip-scenarios) | `S18` ([Scenarios](../Architecture-Scenarios/Scenarios.md)) | — | `Q27` ([Questions](../Question-Bank/Questions.md)) |

---

## 2. Prerequisites

Before studying Domain 6, you should already understand:
- Deployment surface trade-offs (first-party Anthropic Application Programming Interface (`API`), Amazon Bedrock, Google Vertex AI, and Microsoft Foundry) from [Domain 1](./D1-Solution-Design-and-Architecture.md).
- Latency, throughput, and prompt-caching economics from [Domain 2](./D2-Claude-Models-Prompting-and-Context-Engineering.md) and [Domain 3](./D3-Integration.md).
- Evaluation metrics (accuracy, groundedness, regression gates) and model deprecation timelines from [Domain 4](./D4-Evaluation-Testing-and-Optimization.md).
- Compliance boundaries (Zero-Data Retention (`ZDR`) vs. cloud residency) and Human-in-the-Loop (`HITL`) controls from [Domain 5](./D5-Governance-Safety-and-Risk-Management.md).

---

## 3. Core Mental Model

**In plain terms:** A good architect never promises `100%` perfection from a system that works on probabilities. Instead, you tell stakeholders clearly what the system can and cannot guarantee, write down what you traded away and why, and hand the operations team a clear playbook before launch.

An enterprise architect's job is **intellectual honesty under competing constraints**. Stakeholders naturally ask for everything at once—perfect accuracy, instant responses, strict regional residency, zero operational overhead, and day-one access to every new Claude feature. In practice, physical latency, probabilistic Large Language Model (`LLM`) behavior, and cloud-boundary isolation create hard boundaries that no prompt can wish away.

Your mental model for Domain 6 follows a three-stage lifecycle chain:
1. **Discovery & Service Level Agreement (`SLA`) Calibration:** Spot impossible or mutually exclusive promises early, translate them into measurable thresholds, and surface the binding constraint.
2. **Architecture Decision Record (`ADR`):** Lock the architectural choice in writing, making the accepted **trade-offs** and **residual risks** explicit—never claiming a system prompt eliminates a security or reliability risk.
3. **Operational Handoff:** Transfer the system to Site Reliability Engineering (`SRE`) or platform operations with every model ID, deprecation date, runbook, quota tier, and regression gate documented so the receiving team is never blindsided at 2:00 AM.

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    C["Stakeholder Constraint\n(e.g., EU Residency)"] --> D["Architectural Decision\n(Vertex EU + Self-Hosted)"]
    D --> T["Explicit Trade-Offs\n(Feature lag + ops owned)"]
    D --> R["Residual Risk & Controls\n(Deterministic checks)"]
```

---

## 4. Concepts & Technical Deep Dives

### 4.1 Unsupportable Commitments in Requirements and SLAs

**What it is:** An unsupportable commitment is any requirement in discovery notes, a Statement of Work, or a draft `SLA` that violates either the probabilistic nature of language models, network/inference physics, or the documented capabilities of the chosen deployment surface.

**Why it exists:** Business stakeholders often import deterministic software expectations ("no bugs, `100%` accuracy") or assume cloud marketplaces have identical feature parity and latency to first-party endpoints. If an architect signs off on those promises, the team is guaranteed to breach its `SLA` in production.

**Common Unsupportable Commitments & How to Resolve Them:**

| Unsupportable Draft Commitment | Why It Cannot Be Met | Architect's Resolution |
|---|---|---|
| **"100% accuracy / zero hallucinations"** on open-ended synthesis | Probabilistic models always have a non-zero error rate on novel or ambiguous inputs | Replace with measurable **golden-set thresholds** (e.g., `>= 98%` groundedness), **deterministic schema validation**, and **HITL escalation** for low-confidence or high-stakes outputs |
| **"Zero feature lag AND strict Amazon Web Services (`AWS`)/Azure cloud residency"** | Cloud marketplaces (Bedrock, Vertex AI, Foundry) lag the first-party Anthropic API; Microsoft Foundry also blocks `Dynamic Filtering`, `response inclusion`, `cache bypass`, `Agent Skills`, `Programmatic Tool Calling`, and `Files API` with HTTP `400` | Force a stakeholder choice on the **binding constraint**: keep cloud residency and accept feature lag (or self-host workarounds), or relax cloud residency to use first-party API features |
| **"Sub-500 ms end-to-end SLA for multi-hop Opus agentic search"** | Multiple sequential model turns plus tool round-trips exceed `500 ms` by physics | Either switch to a fast single-turn Retrieval-Augmented Generation (`RAG`) pipeline on Haiku/Sonnet, or relax the latency `SLA` for deep multi-hop workflows |
| **"Guaranteed zero prompt injection via system prompt"** | Untrusted text shares the model's token context; no prompt rule is an enforceable security boundary | Reject the claim; commit to **deterministic tool-argument validation**, least-privilege scopes, and `HITL` gates on irreversible actions |

**Before/After `SLA` Redline Comparison:**

Use this side-by-side redline pattern when reviewing draft statements of work or discovery `SLA` tables so you can rewrite impossible promises into testable commitments.

| Flawed Draft `SLA` Clause | Why It Fails | Exam-Ready Redline Revision |
|---|---|---|
| *"The assistant will answer 100% of customer policy questions with zero hallucinations."* | Open-ended language generation is probabilistic, so a non-zero error rate always remains on novel or ambiguous inputs. | *"The assistant will achieve at least `98%` groundedness on the 500-case golden evaluation set, enforce deterministic JSON schema validation, and escalate low-confidence responses to human review."* |
| *"All requests will run inside our AWS Bedrock VPC with day-one access to every new Anthropic beta tool."* | Cloud marketplaces lag the first-party Anthropic API, making strict VPC residency and day-one feature parity mutually exclusive. | *"All customer-facing inference will remain inside our AWS Bedrock Virtual Private Cloud (`VPC`) for regional residency, and the team accepts marketplace feature lag relative to the first-party Anthropic API."* |
| *"The 5-turn Opus agentic research workflow will maintain a `p95` latency under `400 ms`."* | Five sequential model turns plus tool round-trips exceed `400 ms` by network and inference physics alone. | *"Single-turn Haiku `RAG` lookups will target a `p95` latency under `500 ms`, while deep multi-hop Opus research workflows will target a `p95` latency under `10 s` with streaming progress updates."* |
| *"System prompt guardrails will prevent 100% of prompt-injection attacks and unauthorized refunds."* | System prompts share token context with untrusted user or document text and cannot serve as an enforceable security boundary. | *"Retrieved content will be wrapped in XML delimiters as a defense-in-depth layer, while deterministic code checks will enforce read-only tool scopes and require `HITL` approval before any refund executes."* |

**Multi-Turn Latency Arithmetic Check (Why a `400 ms` Agentic `SLA` Is Physically Impossible):**

```text
Sequential model turns:    5 turns × 600 ms average latency   = 3,000 ms
Sequential tool calls:     3 calls × 250 ms round-trip each   =   750 ms
Minimum end-to-end total:  3,000 ms + 750 ms                  = 3,750 ms
Proposed discovery SLA:    400 ms  (exceeded by ~9.4× before jitter or prefill)
```

**When to use / When NOT to use:** Always push back on unsupportable commitments *during discovery and design review*, before engineering builds against an impossible contract. Never "agree for now and hope prompts improve later."

---

### 4.2 Architecture Decision Records (`ADRs`)

**What it is:** An `ADR` is a short, version-controlled engineering document that captures a consequential architectural choice, the binding constraints that drove it, the alternatives considered, the trade-offs accepted, and the residual risks that remain after mitigation.

**Why it exists:** Six months after launch, nobody remembers *why* a team chose a self-hosted Claude Agent Software Development Kit (`SDK`) on Google Vertex AI instead of Claude Managed Agents, or why `p95` latency is 4 seconds instead of 500 milliseconds. An honest `ADR` prevents future teams from accidentally undoing critical safety or compliance boundaries.

**What Makes an Exam-Ready `ADR`:**
- **Explicit Binding Constraints:** States which requirement drove the decision (e.g., European Union (`EU`) data residency, `$0.02` per-ticket unit cost ceiling).
- **Honest Trade-Offs:** Names what you gave up (e.g., marketplace feature lag, self-hosted session-state management).
- **Explicit Residual Risk (Zero Overstatement):** Never claims a probabilistic control (like a system prompt or `LLM`-as-judge) eliminates a risk `100%`. States what can still fail and the deterministic control or monitoring that bounds the blast radius.
- **Verification Plan:** Defines the concrete evaluation or test that proves the decision works before release.

**When to reject a draft `ADR` on the exam:** Reject any draft `ADR` that hides residual risk, claims `"our system prompt prevents prompt injection,"` ignores a stated stakeholder constraint (cost, residency, auditability), or omits the operational ownership consequence of the chosen surface.

| Stakeholder Audience | Primary Decision Question | What to Emphasize in Your Brief or `ADR` |
|---|---|---|
| **Executive / Business Sponsor** | Does this hit our unit-cost and business-value goals? | Value pillars (`Efficiency`, `Transformation`), `SLA` targets, and total solution cost |
| **Security, Legal & Compliance** | Does this satisfy residency, retention, and audit obligations? | Deployment boundary (`Bedrock`/`Vertex`/`Foundry` vs. `ZDR`), `PII` redaction, `HITL` gates, residual risk |
| **SRE & Platform Engineering** | Can our team operate, debug, and upgrade this at `3 a.m.`? | OpenTelemetry (`OTel`) trace propagation, `429`/`529` runbooks, deprecation timelines, fallback routing |

**Before/After `ADR` Redline Comparison:**

| Flawed Draft `ADR` Statement | Exam-Ready `ADR` Revision |
|---|---|
| *"We will deploy Claude on Amazon Bedrock for residency and instruct the model in the system prompt to reject injected commands and never leak PII. Residual risk: None. Operations will be handled automatically by the cloud provider."* | *"We will deploy a self-hosted `claude-agent-sdk` runtime on Amazon Bedrock (`eu-central-1`) to satisfy EU data residency, accepting marketplace feature lag and platform-team ownership of session state and scaling. Residual risk: Indirect prompt injection and PII leakage remain possible because prompts are probabilistic; therefore, deterministic Python tool-argument validation, PII redaction filters, and `HITL` approval gates bound the blast radius."* |

**Residual-Risk Framing Table:**

| Control Type | What It Reduces | Residual Risk That Remains | Deterministic Backstop |
|---|---|---|---|
| **System Prompt & XML Delimiters** | Accidental instruction confusion and casual prompt-injection attempts in routine traffic. | Determined or novel indirect prompt injection embedded in retrieved documents can still steer model output. | Enforce least-privilege read-only tool scopes, strict parameter allowlists, and `HITL` approval gates in application code. |
| **LLM-as-Judge / Moderation Filter** | Obvious policy violations, off-topic replies, and low-quality generations before user delivery. | Probabilistic judges can miss subtle domain errors, edge-case hallucinations, or adversarial phrasing. | Run deterministic JSON schema validation, citation-existence checks, and confidence-based abstention or human escalation. |
| **Pinned Model IDs & Cloud Residency** | Unannounced behavioral drift from floating aliases and cross-region data processing exposure. | Published model deprecations eventually require migration, and marketplace surfaces lag first-party beta features. | Track deprecation calendars, maintain a pre-tested fallback model route, and gate all upgrades on a Continuous Integration (`CI`) golden-set evaluation. |

---

### 4.3 Operational Handoff Completeness

**What it is:** Operational handoff completeness means delivering every artifact, assumption, dependency, and runbook that a receiving `SRE` or operations team needs to monitor, debug, scale, and upgrade a Claude system without calling the original builders for tribal knowledge.

**Why it exists:** AI systems fail differently from stateless Create, Read, Update, and Delete (`CRUD`) microservices. They depend on external model lifecycles (deprecations and behavioral drift), dynamic prompt-cache hit rates, bursty token/request rate limits (`429`), upstream Model Context Protocol (`MCP`) servers, and human-approval queues.

**The Three Pillars of a Complete Handoff Package:**
1. **Model & Surface Lifecycle:** Exact pinned model IDs (never floating aliases in production without a regression gate), published deprecation dates, pre-tested fallback model routing, and cloud quota / rate-limit tiers (`RPM`, `ITPM`, `OTPM`).
2. **Runbooks & Alerting:** Actionable playbooks with numeric thresholds for `429` rate-limit spikes, `529` overloaded/mid-stream Server-Sent Events (`SSE`) errors, prompt-cache hit-rate drops, `p95` latency regressions, and `HITL` approval-queue backlogs.
3. **Assumptions, Dependencies & Release Gates:** Upstream `MCP` server owners and on-call contacts, Open Authorization (`OAuth`) / credential rotation schedules, Zero-Data Retention (`ZDR`) or cloud-residency attestations, and a mandatory golden-set evaluation regression gate before any prompt or model version change ships.

**Handoff Gap -> Production Impact Matrix:**

| Missing Handoff Element | Exact `SRE` Failure Caused in Production | Required Handoff Artifact |
|---|---|---|
| **Pinned Model ID & Deprecation Date** | An unannounced model retirement or floating-alias update silently alters output formatting, breaking downstream JSON parsers and triggering cascading customer-facing errors. | Exact pinned model IDs, published deprecation dates in the team calendar, and a pre-tested fallback model route. |
| **Cloud Quota Tiers (`RPM`, `ITPM`, `OTPM`)** | Traffic spikes exhaust undocumented Requests Per Minute (`RPM`), Input Tokens Per Minute (`ITPM`), or Output Tokens Per Minute (`OTPM`) limits, leaving `SRE` unable to tell whether failures stem from quota exhaustion or spend caps and delaying capacity relief. | Documented regional quota tiers, billing spend-cap contacts, and pre-approved quota-increase escalation paths. |
| **Cache-Hit, `429`, & `529` Runbooks** | A dynamic prefix change drops prompt-cache hit rates and doubles overnight spend, or `529` mid-stream `SSE` drops leave `SRE` without `request-id` capture procedures or backoff playbooks. | Numeric alert thresholds for cache-hit drops, `429` vs. `enforced_spend_limit_reached` triage steps, and `529` `SSE` recovery runbooks. |
| **`MCP` Owner & `OAuth` Rotation Schedule** | Expiring `OAuth` tokens or an unresponsive upstream `MCP` billing or Customer Relationship Management (`CRM`) server breaks tool execution across all agents while `SRE` pages the wrong team at `2:00 AM`. | Named `MCP` server owners, health-check endpoints, on-call escalation contacts, and automated `OAuth` credential rotation calendars. |
| **`CI` Golden-Set Regression Gate** | A routine system-prompt tweak or model patch ships to production unverified, causing silent accuracy regressions or unauthorized tool-call failures that are only discovered by users. | Automated golden-set evaluation suite wired into `CI` as a blocking release gate before any prompt or model change. |

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    H["Handoff Package\n(Model IDs + Quotas)"] --> R["Runbooks & Alerts\n(429, 529, Cache Drop)"]
    R --> D["Dependency Owners\n(MCP + OAuth Rotation)"]
    D --> G["CI Golden-Set Gate\n(Blocks Drift on Upgrade)"]
    G --> Ops["24/7 SRE Readiness\n(Zero Tribal Knowledge)"]
```

---

## 5. Progressive Worked Examples (`Python 3.12+`)

### 5.1 Minimal Example: SLA Negotiation Framework & Script

When a stakeholder presents an unsupportable `SLA` during discovery, use a structured 4-step negotiation script: **(1) Acknowledge the business goal -> (2) Name the physical/probabilistic boundary -> (3) Offer two concrete architectural options -> (4) Lock the measurable metric.**

Here is a practical negotiation script you can adapt directly in discovery meetings or `CCAR-P` scenario analysis:

> **Stakeholder asks:** *"We need 100% zero-hallucination answers in under 400 ms using our internal Bedrock Claude deployment, with day-one access to Anthropic's newest beta tools."*
>
> **Architect response:**
> 1. **Goal:** *"I hear two core goals: high factual trust for customers and fast response times inside AWS."*
> 2. **Boundary:** *"Two parts of that draft conflict with how models and cloud surfaces work: probabilistic LLMs cannot guarantee 100% zero hallucinations on open-ended text, and AWS Bedrock keeps data inside your VPC at the cost of feature lag relative to the first-party Anthropic API."*
> 3. **Options:** *"We can either (A) stay on Bedrock for AWS residency, use Haiku single-turn RAG with strict JSON schema validation, commit to `>= 98%` groundedness on our golden eval set, and route low-confidence or high-stakes cases to human review; or (B) move non-PII workloads to the first-party API if day-one beta features are the binding priority."*
> 4. **Measurable Metric:** *"Which constraint is binding—AWS residency or day-one features—so we can lock the `SLA` around `>= 98%` golden-set groundedness and realistic latency percentiles?"*

---

### 5.2 Full Worked Architecture Decision Record (`ADR`) & Python Validator

Below is a complete, exam-grade `ADR` that satisfies every `CCAR-P` Domain 6 requirement, followed by a Python 3.12+ dataclass validator that checks `ADR` completeness programmatically in Continuous Integration (`CI`).

```markdown
# ADR-014: EU Claims Triage Deployment on Vertex AI + Self-Hosted Agent SDK

- **Status:** Accepted
- **Date:** 2026-12-01
- **Owners:** Platform Architecture & Claims Engineering

## 1. Context & Binding Constraints
1. **EU Data Residency (Binding):** All customer claims text must be processed inside an approved `europe-west` cloud boundary under General Data Protection Regulation (`GDPR`) commitments.
2. **Workflow Complexity:** 92% of claims follow a predictable 4-step intake; 8% require multi-step policy lookup.
3. **Budget Ceiling:** Inference cost must stay below `$0.04` per claim at `50,000` claims/day.

## 2. Decision
Deploy a deterministic workflow for the 92% fast path and a bounded `claude-agent-sdk` subagent on **Google Vertex AI (`europe-west4`)** for the 8% exception path, using `claude-sonnet-5-5` with pinned model version IDs and deterministic Python tool-argument validation.

## 3. Alternatives Considered
- **First-Party Anthropic API with Zero-Data Retention (`ZDR`) + Claude Managed Agents:** Rejected because `ZDR` governs retention duration, not EU processing location, and Managed Agents is not available inside our Google Cloud Platform (`GCP`) boundary.
- **Microsoft Foundry:** Rejected because our exception handler relies on `Agent Skills` and `Files API`, which Foundry rejects with HTTP `400`.

## 4. Trade-Offs Accepted
- **Marketplace Feature Lag:** We accept delayed access to first-party Anthropic beta features in exchange for GCP EU residency.
- **Self-Hosted Runtime Ownership:** Because Claude Managed Agents is unavailable on Vertex AI, our platform team owns session persistence, retry/backoff logic, and container scaling.

## 5. Residual Risks & Mitigations
- **Residual Risk 1 (Prompt Injection via Uploaded Claim Portable Document Format (`PDF`) Files):** System prompts reduce but cannot eliminate indirect injection.
  - *Mitigation:* Wrap retrieved text in XML `<untrusted_document>` delimiters, restrict the subagent to read-only lookup tools, and gate irreversible payout actions behind a deterministic Human-in-the-Loop (`HITL`) approval step in code.
- **Residual Risk 2 (Model Behavioral Drift on Version Upgrades):** Future Vertex model updates could shift classification thresholds.
  - *Mitigation:* Pin exact model version IDs and require a passing golden-set evaluation (`>= 98%` groundedness) in CI before any model ID change.

## 6. Verification Plan
Run the 500-case stratified claims golden suite on `europe-west4` pre-release; verify `p95` latency `<= 4.5s`, unit cost `<= $0.04/claim`, and `0` unauthorized tool executions in red-team injection tests.
```

Now here is the Python 3.12+ validator that enforces these exact `ADR` invariants in code:

```python
from dataclasses import dataclass

FORBIDDEN_OVERSTATEMENTS = (
    "eliminates prompt injection",
    "100% zero hallucination",
    "guarantees zero errors",
    "zdr satisfies residency",
)


@dataclass(frozen=True)
class ArchitectureDecisionRecord:
    title: str
    binding_constraints: tuple[str, ...]
    decision: str
    tradeoffs_accepted: tuple[str, ...]
    residual_risks: tuple[str, ...]
    verification_plan: str

    def validate(self) -> list[str]:
        """Return a list of governance/clarity violations; empty list means exam-ready."""
        errors: list[str] = []
        if not self.binding_constraints:
            errors.append("Missing explicit binding constraints.")
        if not self.tradeoffs_accepted:
            errors.append("Missing explicit trade-offs accepted.")
        if not self.residual_risks:
            errors.append("Missing residual risks; cannot imply zero remaining risk.")
        if not self.verification_plan.strip():
            errors.append("Missing measurable verification plan.")

        combined = " ".join([self.decision, *self.tradeoffs_accepted, *self.residual_risks]).lower()
        for phrase in FORBIDDEN_OVERSTATEMENTS:
            if phrase in combined:
                errors.append(f"Overstates certainty with forbidden claim: '{phrase}'.")
        return errors


if __name__ == "__main__":
    draft = ArchitectureDecisionRecord(
        title="ADR-014: EU Claims Triage",
        binding_constraints=("EU data residency on GCP", "<= $0.04/claim"),
        decision="Use Vertex AI europe-west4 with self-hosted claude-agent-sdk.",
        tradeoffs_accepted=("Marketplace feature lag", "Self-hosted session state"),
        residual_risks=("Indirect prompt injection -> mitigated via XML delimiters + HITL gate",),
        verification_plan="500-case golden suite >= 98% groundedness; p95 <= 4.5s.",
    )
    print("Violations:", draft.validate())
```

**Why this works:** The `ADR` template and validator force every design to pair a **decision** with **trade-offs**, **residual risks**, and a **verification plan**, while catching overstatements like `"eliminates prompt injection"` before the `ADR` is approved.

**Edge cases:** Automated string checks catch obvious overstatements, but a human peer reviewer still needs to verify that the `tradeoffs_accepted` actually match the chosen deployment surface (for example, remembering that Bedrock/Vertex/Foundry require self-hosted runtime ownership).

---

### 5.3 Production Operational Handoff Checklist

Before transferring a Claude system to `SRE` or operations, verify every item in this handoff package:

- **1. Model & Deployment Surface Lifecycle**
  - [ ] Exact pinned model IDs documented (no unpinned floating aliases in production).
  - [ ] Official model deprecation dates recorded in the team calendar and runbook.
  - [ ] Pre-tested fallback model routing configured (and verified against schema/tool parity).
  - [ ] Cloud quota and rate-limit tiers (`RPM`, `ITPM`, `OTPM`) documented with quota-increase contacts.
- **2. Runbooks & Alerting Thresholds**
  - [ ] `429` rate-limit / `enforced_spend_limit_reached` runbook (distinguishing quota throttling from billing cap).
  - [ ] `529` overloaded & mid-stream `SSE` error recovery runbook (capturing `request-id` for support).
  - [ ] Prompt-cache hit-rate drop alert (detecting unintended dynamic prefix changes).
  - [ ] `p95` / `p99` latency regression and `HITL` approval-queue backlog alerts.
- **3. Dependencies, Security & Release Gates**
  - [ ] Upstream `MCP` server owners, health endpoints, and escalation paths listed.
  - [ ] `OAuth` / API key / service-account credential rotation schedule documented.
  - [ ] `ZDR` or regional cloud-residency attestations linked.
  - [ ] Automated golden-set evaluation regression gate wired into `CI` before any prompt or model change.

---

## 6. Decision Frameworks & Constraint-Flip Scenarios

### Decision Framework: Resolving Stakeholder Tension

| Stakeholder Tension | What to Preserve | What to Negotiate | Artifact to Update |
|---|---|---|---|
| **Accuracy vs. Open-Endedness** | Measurable golden-set quality floor + `HITL` on high-stakes errors | Drop `"100% zero hallucination"` wording | `SLA` / Requirements Doc |
| **Cloud Residency vs. Day-One Features** | Whichever constraint is legally or contractually binding | Timeline or architecture for the secondary constraint | `ADR` (Trade-Offs section) |
| **Ops Readiness vs. Launch Speed** | Model lifecycle dates, `429`/cache runbooks, and `CI` eval gate | Non-critical nice-to-have dashboards post-launch | Operational Handoff Package |

### Constraint-Flip Scenarios

- **Flip 1 (Weak Draft ADR):** *If* a draft `ADR` claims `"Our system prompt eliminates prompt injection risk,"` revise it immediately to state the **residual risk** honestly and anchor mitigation in deterministic code-level tool checks and `HITL` gates.
- **Flip 2 (Discovery SLA Demands Sub-500 ms Multi-Hop Opus):** *If* a product owner insists on a `400 ms` `p95` `SLA` for a 5-turn Opus agentic search, do **not** sign the `SLA` and try to tune prompts later. Present the latency physics: either keep deep multi-hop Opus with a realistic `SLA` (e.g., `8–12s`), or redesign the fast path as a single-turn Haiku/Sonnet `RAG` lookup under `500 ms` with async escalation for complex queries.
- **Flip 3 (Receiving SRE Team Rejects Handoff):** *If* the `SRE` team blocks go-live because `"we don't know what breaks when Anthropic deprecates this model or when the MCP server rotates tokens,"` close the gap with **pinned model IDs + deprecation calendar**, a **pre-tested fallback route**, **`MCP` ownership + `OAuth` rotation schedule**, and a **golden-set `CI` regression gate**—do not ask `SRE` to "just monitor stdout logs."

---

## 7. Failure Modes & Troubleshooting

| Symptom | Likely causes | Evidence to inspect | Correct diagnosis | Recommended fix | Exam trap |
|---|---|---|---|---|---|
| Production team breaches `SLA` in week 1 on latency | Draft `SLA` promised `<500 ms` for a multi-hop agentic loop | Trace showing 4 sequential LLM turns + 3 tool calls (`4.2s` total) | Unsupportable latency commitment in discovery `SLA` | Renegotiate `SLA` for multi-hop path or move fast path to single-turn Haiku/Sonnet `RAG` | Trying to fix a multi-hop latency `SLA` breach solely by shortening system prompt wording |
| `SRE` cannot diagnose why token spend doubled overnight | Prompt prefix changed dynamically, busting cache; no cache-hit alert in handoff | Cloud/API telemetry showing cache-read tokens dropped from 85% to 0% | Missing operational runbook & alert for prompt-cache hit-rate drops | Add cache-hit-rate alert + runbook to handoff package; restore static-first prefix order | Blaming model pricing instead of missing observability in the handoff package |
| Security audit flags an approved `ADR` | `ADR` stated `"System prompt prevents PII leaks and injection"` | Approved `ADR` text lacking deterministic controls or residual risk | `ADR` overstated certainty about probabilistic model behavior | Revise `ADR` to state residual risk explicitly and document deterministic code guardrails | Approving an `ADR` because the prompt looks thorough |
| Upgrade breaks downstream JSON parser during an unannounced model retirement | Team used a floating model alias with no deprecation tracking or eval gate | Error logs showing schema mismatch after model backend update | Missing model lifecycle dates and `CI` regression gate in handoff | Pin exact model IDs, track deprecation dates, and gate upgrades on golden-set evals | Assuming cloud or API model updates are always backward-compatible |

---

## 8. What Candidates Commonly Confuse

| Concept A | Concept B | Difference | How to identify in a scenario | Memory aid |
|---|---|---|---|---|
| **Measurable Quality Threshold** (`>= 98%` groundedness) | **Unsupportable Absolute** (`100%` zero hallucinations) | Thresholds are testable and paired with fallbacks; absolutes are impossible for probabilistic `LLM`s | Draft `SLA` says `"never hallucinates"` or `"100% accurate"` | Always replace absolute guarantees with testable thresholds, abstention fallbacks, and realistic latency targets. |
| **Residual Risk in an ADR** | **Unmitigated Blocker** | Residual risk is what *remains* after layered controls; blockers mean no control exists | `ADR` explains both the deterministic control and what could still slip through | Documenting residual risk honestly proves you understand model limits and have bounded the blast radius with deterministic controls. |
| **Repo + `.env` Template** | **Complete Operational Handoff** | Code and environment variables tell you how to start the app; handoff tells `SRE` how to *operate, alert, rotate, and upgrade* it | Scenario says a team handed over a repo plus `.env` and `SRE` asks about `429`s, `MCP` owners, or deprecations | Remember that a `.env` file only boots the service, whereas runbooks, alerts, and deprecation calendars keep it operable in production. |

---

## 9. Active Recall, Flashcards & Teach-Back Prompts

Test yourself before expanding the answer key below.

### Scenario Quick-Checks
1. A stakeholder's discovery brief requires: (a) strict AWS Bedrock boundary residency, (b) day-one access to every new Anthropic API beta feature, and (c) `100%` accuracy on open-ended legal summaries. Which items are unsupportable, and how do you reframe them?
2. You are reviewing a junior architect's draft `ADR`. It reads: *"We chose Bedrock for residency. Residual risk: None, because our system prompt instructs Claude to ignore injected instructions."* What two things are wrong with this `ADR`?
3. Before handing a Claude-powered customer support agent to `SRE`, you realize the system depends on an internal `MCP` billing server and a pinned `claude-sonnet-5-5` model. Name four specific items that must be in the handoff package before `SRE` signs off.

### Flashcards (Prompt -> Target Concept)
- **Card 1:** The 4 things an `ADR` must always make explicit -> *?*
- **Card 2:** Three alerting thresholds specific to Claude operations in an `SRE` handoff -> *?*
- **Card 3:** Why `"ZDR satisfies EU residency"` fails an `ADR` review -> *?*

### Teach-Back Prompt
In 3–4 plain sentences, explain to a product manager why writing `"Residual Risk: Indirect prompt injection remains possible; mitigated via XML delimiters and deterministic tool checks"` in an `ADR` is *stronger* engineering than writing `"Residual Risk: None."`

---

### Active Recall Answer Key

1. **(b) and (c) are unsupportable.** Bedrock residency and day-one Anthropic API beta parity are mutually exclusive (marketplaces have feature lag), and `100%` accuracy on open-ended summaries is impossible for probabilistic models. Reframe by confirming whether AWS residency is the binding constraint (accepting feature lag), and replace `100%` accuracy with a measurable golden-set groundedness threshold (e.g., `>= 98%`) plus deterministic schema checks and `HITL` escalation.
2. **(1) It overstates certainty** by claiming `"Residual risk: None"`, and **(2) it relies on a probabilistic system prompt** as a security boundary instead of deterministic code controls (least-privilege tool scopes, parameter validation, and `HITL` gates). It also omits the operational trade-off of Bedrock (feature lag and self-hosted runtime ownership).
3. Any four of: (1) Exact pinned model ID + deprecation date, (2) pre-tested fallback model route, (3) `429`/`529`/cache-hit-rate/`p95` latency runbooks, (4) `MCP` server owner + `OAuth`/credential rotation schedule, (5) cloud quota tiers (`RPM`/`ITPM`/`OTPM`), and (6) `CI` golden-set regression gate.
4. **Flashcards:**
   - **Card 1:** Binding constraints, architectural decision, accepted trade-offs, and residual risks (plus verification plan).
   - **Card 2:** `429` rate-limit spikes, prompt-cache hit-rate drops, `p95` latency regressions, and `HITL` approval-queue backlogs.
   - **Card 3:** `ZDR` controls retention duration, not processing location; regional residency requires a regional cloud surface (`Bedrock`, `Vertex AI`, or `Foundry`).
5. **Teach-Back Key Points:** Claiming `"Residual Risk: None"` hides a real failure mode from leadership and security reviewers, leaving no monitoring or fallback when an edge case happens. Naming the residual risk honestly proves the team understands how language models fail, documents the deterministic guardrails bounding the blast radius, and ensures `SRE` knows what to monitor in production.

---

## 10. Mastery Checklist & Remediation

- [ ] **SLA Calibration:** I can spot impossible or mutually exclusive discovery commitments (`100%` accuracy, residency + zero feature lag, impossible multi-hop latency) and reframe them into measurable thresholds. *(If not, review [Section 4.1](#41-unsupportable-commitments-in-requirements-and-slas) & [Section 5.1](#51-minimal-example-sla-negotiation-framework--script).)*
- [ ] **ADR Authoring & Review:** I can write and critique an `ADR` so that binding constraints, trade-offs, residual risks, and verification plans are explicit without overstating model certainty. *(If not, review [Section 4.2](#42-architecture-decision-records-adrs) & [Section 5.2](#52-full-worked-architecture-decision-record-adr--python-validator).)*
- [ ] **Operational Handoff:** I can audit a handoff package for missing model lifecycle dates, quota tiers, `429`/cache-hit/`HITL` runbooks, `MCP` ownership, credential rotation, and `CI` eval gates. *(If not, review [Section 4.3](#43-operational-handoff-completeness) & [Section 5.3](#53-production-operational-handoff-checklist).)*

---

## 11. Sources & Version Notes

*Verified `2026-12-01` against `RESEARCH/SOURCE-LEDGER.md` and `CCAR-P v1.1` (Effective December 7, 2026).*

- **Official requirement (`CCAR-P v1.1` Blueprint):** Domain 6 weight (`7%`) and all 3 named skills — [Exam Blueprint](../Exam-Blueprint.md) and [Claude Certified Architect – Professional Exam Guide (Updated Dec 7)](https://cc.sj-cdn.net/instructor/6nizmqk8tpzpfjvt6qmmav7rh/public/1794946420/Claude_Certified_Architect_-_Professional_Exam_Guide_Updated_Dec_7.pdf).
- **Officially documented behavior (Model Lifecycle & Deprecations):** Pinned model IDs and published deprecation timelines — [Anthropic Model Deprecations](https://platform.claude.com/docs/en/about-claude/models/model-deprecations).
- **Officially documented behavior (Rate Limits & Errors):** `429` (`enforced_spend_limit_reached` vs. quota), `529` mid-stream `SSE` errors, and `request-id` — [Anthropic Rate Limits & Errors](https://platform.claude.com/docs/en/api/rate-limits).
- **Engineering best practice (Cloud Parity & Surface Trade-Offs):** Marketplace feature lag and Foundry `400` exclusions — [Claude on Amazon Bedrock / Cloud Docs](https://platform.claude.com/docs/en/build-with-claude/claude-on-amazon-bedrock).
