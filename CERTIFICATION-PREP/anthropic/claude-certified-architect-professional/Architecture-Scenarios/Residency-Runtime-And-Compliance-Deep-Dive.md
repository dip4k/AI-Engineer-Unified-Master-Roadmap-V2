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
| **Amazon Bedrock** | Customer AWS region | **Public Preview** *(AWS-hosted harness)* | Follows marketplace rollout lag | Team must still own fallback routing, `429`/`529` budgets, and preview-tier risk |
| **Google Vertex AI** | Customer GCP region | **Unavailable** *(self-host `Agent SDK`)* | Follows marketplace rollout lag | Team owns session state, checkpointing, and `429`/`529` retry budgets |
| **Microsoft Foundry** | Customer Azure region | **Unavailable** *(self-host `Agent SDK`)* | **HTTP `400`** on `Dynamic Filtering`, `Agent Skills`, Programmatic Tool Calling (`PTC`), `Files API`, `response inclusion`, and `cache bypass` | Must replace `Files API` with Azure Blob + app-layer parsing; no `Agent Skills` |

---

## 3. Compliance Control-to-Evidence Mapping (`D5.5`)

On the exam, compliance obligations require **verifiable architectural controls** rather than policy statements in a prompt. Map each regulatory requirement to its exact control:

| Compliance Obligation | Required Architectural Control | Common Distractor to Reject |
|---|---|---|
| **Regional Processing Residency** | Deploy on **Amazon Bedrock**, **Google Vertex AI**, or **Microsoft Foundry** in the mandated cloud region | Enabling `ZDR` on the first-party Anthropic API (covers retention only, not processing geography) |
| **Zero Payload Retention** | Execute a **Zero-Data Retention (`ZDR`)** agreement on synchronous first-party API traffic and avoid Batch API (`29`-day retention) | Assuming standard API logging is automatically zero-retention without a `ZDR` configuration |
| **`PII` Minimization** | Run deterministic regex or Named Entity Recognition (`NER`) redaction **pre-inference** before prompts leave your trust boundary | Asking Claude in the system prompt to "ignore or mask Social Security Numbers" after sending them |
| **Multi-Tenant Isolation** | Bind caller tenant identity in `OAuth 2.1` tokens and enforce per-tenant `RBAC`/`ABAC` filters inside the retrieval/tool server | Letting a shared service account fetch all tenants and asking the `LLM` to filter by `tenant_id` |
| **Auditability & Accountability** | Write immutable, append-only audit logs with `OTel` trace IDs, tool arguments, and Human-in-the-Loop (`HITL`) approver IDs | Logging only final chat text without recording which tool calls or human approvals occurred |

---

## 4. Reversibility-Based `HITL` & Guardrail Placement (`D5.1`, `D5.4`)

Do not place synchronous human review on every step (which causes reviewer fatigue), and do not gate irreversible actions on model self-reported confidence scores:

1. **Read-Only Lookups:** No pre-execution gate; enforce caller `RBAC` inside the tool server.
2. **Reversible State Changes** (such as updating a contact phone number): Execute automatically and record an immutable audit log for rollback.
3. **Constrainable External Actions** (such as sending a confirmation email): Enforce the recipient address deterministically in Python code from the verified customer record rather than trusting a model-supplied email parameter.
4. **Irreversible or High-Stakes Commitments** (such as issuing a wire transfer, changing a billing plan, or deleting production data): Pause execution behind a **deterministic pre-execution `HITL` approval gate** outside the prompt.

---

## 5. Self-Check Drills

<details>
<summary>Drill 1: A European bank mandates EU Azure processing, wants Claude Managed Agents + Files API, and asks for a 99.99% zero-hallucination SLA. What are the three architectural corrections?</summary>

1. **Deployment Surface (`D1.6` & `D5.5`):** Keep **Microsoft Foundry** in an EU Azure region to satisfy the binding residency mandate (never substitute `ZDR` on the first-party API).
2. **Runtime & Feature Replacement (`D1.6`):** Drop **Claude Managed Agents** and **Files API** (both unavailable / HTTP `400` on Foundry); run a **self-hosted `claude-agent-sdk` loop** inside Azure and ingest documents via Azure Blob Storage + deterministic Python extractors.
3. **SLA & ADR Revision (`D6.1`–`D6.2`):** Reject the `99.99%` zero-hallucination `SLA` as unsupportable; replace it with `>= 98%` golden-set groundedness, an explicit abstention threshold, and pre-execution `HITL` gates on irreversible banking actions.

</details>

<details>
<summary>Drill 2: A healthcare claims workflow asks Claude to (a) summarize medical notes, (b) update a reversible claim status tag, and (c) disburse a $50,000 settlement payment. The team proposes gating all three steps when Claude's confidence is below 0.90. Why does this fail?</summary>

1. **Gating Step (a) and Step (b) wastes reviewer bandwidth:** Read-only summarization and reversible status tags do not need synchronous `HITL` gates; use schema validation and audit logging instead.
2. **Confidence-gating Step (c) is unsafe:** A probabilistic model can be confidently wrong (`> 0.95` confidence on a hallucinated or prompt-injected payload), so a `$50,000` irreversible disbursement **always** requires a deterministic pre-execution `HITL` approval gate regardless of model confidence.

</details>
