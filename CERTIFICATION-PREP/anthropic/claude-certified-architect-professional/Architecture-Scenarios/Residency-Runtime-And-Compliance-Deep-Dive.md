# 🏛️ Cross-Domain Deep-Dive: Cloud Residency, Agent Runtimes, and Compliance (`D1` + `D5` + `D6`)

Most high-difficulty `CCAR-P` scenarios weave **Domain 1 (`18%`)**, **Domain 5 (`16%`)**, and **Domain 6 (`7%`)** into one multi-constraint problem: a regulated enterprise wants day-one Anthropic features and zero-ops agent hosting, *while* mandating regional cloud residency and ironclad auditability.

---

## 1. The Binding-Constraint Mental Model

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    Req["Enterprise Mandate"] --> Q1{"Must Inference Stay\nInside AWS/GCP/Azure?"}
    Q1 -- "Yes" --> Cloud["Bedrock / Vertex /\nMicrosoft Foundry"]
    Q1 -- "No (ZDR Only)" --> API["Anthropic First-Party API\n+ ZDR Agreement"]
    Cloud --> R1["Self-Hosted Agent SDK\nor Messages API Loop"]
    Cloud --> F1{"Surface is\nMicrosoft Foundry?"}
    F1 -- "Yes" --> F2["Block Skills, PTC,\nFiles API, Dynamic Filter"]
    F1 -- "No" --> F3["Check Region Rollout\nfor Feature Parity"]
    API --> R2["Claude Managed Agents\nor Self-Hosted SDK"]
```

---

## 2. Worked Trade-Off Table: What Each Surface Costs You

| Surface | Processing Boundary | Managed Agents | Foundry-Excluded Features | Typical `ADR` Residual Risk |
|---|---|---|---|---|
| **Anthropic API + `ZDR`** | Anthropic-managed (not customer `VPC`) | Supported (`managed-agents-2026-04-01`) | All supported on day one | Batch API (`29`-day retention) is excluded from `ZDR`; requires `PII` redaction before send |
| **Amazon Bedrock / Google Vertex AI** | Customer AWS / GCP region | Unavailable (self-host `Agent SDK`) | Follows marketplace rollout lag | Team owns session state, checkpointing, and `429`/`529` retry budgets |
| **Microsoft Foundry** | Customer Azure region | Unavailable (self-host `Agent SDK`) | **HTTP `400`** on `Dynamic Filtering`, `Agent Skills`, `PTC`, and `Files API` | Must replace `Files API` with Azure Blob + app-layer parsing; no `Agent Skills` |

---

## 3. Self-Check Scenario

<details>
<summary>Drill: A European bank mandates EU Azure processing, wants Claude Managed Agents + Files API, and asks for a 99.99% zero-hallucination SLA. What are the three architectural corrections?</summary>

1. **Deployment Surface (`D1.6` & `D5.5`):** Keep **Microsoft Foundry** in an EU Azure region to satisfy the binding residency mandate (never substitute `ZDR` on the first-party API).
2. **Runtime & Feature Replacement (`D1.6`):** Drop **Claude Managed Agents** and **Files API** (both unavailable / HTTP `400` on Foundry); run a **self-hosted `claude-agent-sdk` loop** inside Azure and ingest documents via Azure Blob Storage + deterministic Python extractors.
3. **SLA & ADR Revision (`D6.1`–`D6.2`):** Reject the `99.99%` zero-hallucination `SLA` as unsupportable; replace it with `>= 98%` golden-set groundedness, an explicit abstention threshold, and pre-execution `HITL` gates on irreversible banking actions.

</details>
