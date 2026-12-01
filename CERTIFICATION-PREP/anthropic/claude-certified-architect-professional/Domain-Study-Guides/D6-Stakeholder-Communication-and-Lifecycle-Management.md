# Domain 6: Stakeholder Communication and Lifecycle Management (`7%`)

Domain 6 (`7%`) tests whether you can protect engineering teams and business stakeholders from unrealistic promises, write honest Architecture Decision Records (`ADRs`), and hand off production Claude systems without missing operational assumptions.

---

## 1. Unsupportable Commitments in Requirements and SLAs

During discovery, stakeholders frequently ask for guarantees that probabilistic language models or specific deployment surfaces cannot satisfy:
- **"100% accuracy / zero hallucinations" SLA:** Unsupportable for open-ended generation. Clarify by committing to measurable thresholds (e.g., `>= 98%` groundedness on golden set + deterministic schema validation + human escalation for low-confidence cases).
- **"Zero feature lag AND strict AWS/Azure residency":** Mutually exclusive. Clarify which constraint is binding (residency vs. day-one Anthropic API features) and document the accepted trade-off.
- **"Sub-500 ms end-to-end SLA for multi-hop Opus agentic search":** Physics/latency mismatch. Resolve by switching to Haiku/Sonnet single-turn `RAG` or relaxing the latency `SLA` for deep agentic workflows.

---

## 2. Architecture Decision Records (`ADRs`)

A strong `CCAR-P` `ADR` never overstates certainty about model behavior and always makes **trade-offs** and **residual risk** explicit:

```mermaid
flowchart LR
    C["Stakeholder Constraint (e.g., EU Residency)"] --> D["Architectural Decision (e.g., Vertex AI EU + Self-Hosted SDK)"]
    D --> T["Explicit Trade-Offs (Feature lag + Runtime ops ownership)"]
    D --> R["Residual Risk & Mitigation (Prompt injection -> deterministic tool checks)"]
```

### Python 3.12+ ADR Structure Check
```python
from dataclasses import dataclass

@dataclass(frozen=True)
class ArchitectureDecisionRecord:
    title: str
    binding_constraints: tuple[str, ...]
    decision: str
    tradeoffs_accepted: tuple[str, ...]
    residual_risks: tuple[str, ...]
    verification_plan: str
```

When reviewing a draft `ADR` on the exam, reject any revision that hides residual risk, claims a prompt instruction eliminates a security risk, or fails to address a stated stakeholder constraint (such as cost ceiling, residency, or auditability).

---

## 3. Operational Handoff Completeness

Before transferring a Claude system to an operations or SRE team, verify the handoff package closes every operational gap:
- **Model & Surface Lifecycle:** Exact pinned model IDs, deprecation dates, fallback model routing, and cloud quota/rate-limit tiers.
- **Runbooks & Alerting:** Thresholds for `429` rate-limit spikes, cache-hit-rate drops, `p95` latency regressions, and human-approval queue backlogs.
- **Assumptions & Dependencies:** Upstream `MCP` server ownership, `OAuth` token rotation schedule, `ZDR` / residency attestations, and golden eval regression gate before any prompt or model change.

---

## 4. Readiness Checklist

- [ ] Can I spot an unsupportable SLA or contradictory requirement in discovery notes?
- [ ] Can I revise a weak `ADR` to state binding constraints, trade-offs, and residual risk honestly?
- [ ] Can I identify the missing runbook, quota, or deprecation assumption in an operational handoff package?
