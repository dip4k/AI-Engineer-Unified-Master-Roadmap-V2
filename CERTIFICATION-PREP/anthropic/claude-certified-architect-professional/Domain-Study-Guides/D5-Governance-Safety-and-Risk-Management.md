# Domain 5: Governance, Safety, and Risk Management (`16%`)

Domain 5 tests how you design layered defenses against misuse, prompt injection, compliance violations, and disparate group bias without crippling legitimate workflows.

---

## 1. Human-in-the-Loop (HITL) Checkpoints & Guardrail Placement

A common mistake is gating *every* tool call or relying on post-execution audit logs for irreversible actions. Place gates strictly by **reversibility** and **stakes**:

```mermaid
flowchart LR
    S1["Read Request & Account Lookup"] --> S2["Update Contact Details (Reversible)"]
    S2 --> G{"Change Billing Plan (Irreversible Charge)"}
    G -- "Human Approves" --> S3["Execute Billing Charge"]
    G -- "Human Rejects" --> AB["Abort & Log"]
    S3 --> S4["Send Confirmation (Deterministic Address on File)"]
```

- **Irreversible, high-stakes actions** (immediate financial charges, data deletion, external commitments): Require a **deterministic pre-execution human approval gate**. Never rely on model self-reported confidence thresholds.
- **Reversible actions** (contact-detail updates): Let execute without blocking, backed by an immutable audit log for rollback.
- **Constrainable actions** (confirmation emails): Enforce a deterministic code-level constraint (e.g., send *only* to the verified email already on file) rather than manual human review.
- **Guardrail Placement:** Place input/output guardrails where they close the specific misuse path (such as blocking PII egress or unauthorized tool arguments) without degrading legitimate domain queries (e.g., avoid overly broad keyword filters that block benign medical or legal terms).

---

## 2. Prompt Injection Surface & Risk Ranking

Any untrusted text entering the model's context—retrieved `RAG` documents, tool outputs, `MCP` server responses, or third-party Agent Skills—is a **prompt injection surface**.
- **Architectural Controls:**
  1. Clearly separate trusted system instructions from untrusted data (XML/structural delimiters + instruction hierarchy).
  2. Enforce **least-privilege tool scopes** and **pre-execution parameter validation** in code so injected text cannot trigger privileged writes or exfiltrate secrets.
  3. Treat third-party `MCP` servers and Skills as supply-chain dependencies: pin versions, inspect manifests, and sandbox execution.
- **Risk Assessment & Ranking:** Rank deployment risks by **exposure** (likelihood × blast radius) across four categories: attack surface (indirect injection), operational failure modes (duplicate side effects), token/quota exhaustion (runaway loops), and dependency/supply-chain risk (compromised MCP servers or Skills).

---

## 3. Architectural Controls for Compliance & Bias Mitigation

Map compliance obligations to concrete technical controls—never treat one control as a substitute for another:

| Compliance Obligation | Required Architectural Control | Common Misconception |
|---|---|---|
| **Data Residency** | Cloud marketplace surface (`Bedrock` / `Vertex` / `Foundry`) in approved region | `ZDR` does *not* satisfy processing residency |
| **Retention Minimization** | Zero-Data Retention (`ZDR`) agreement + ephemeral logs | Standard API logging retains abuse-monitoring logs |
| **PII Protection** | Pre-inference `PII` detection & redaction pipeline | System prompt "don't repeat PII" is not an enforceable control |
| **Auditability** | Immutable structured audit logs (actor, tool, inputs, approval ID) | Uncorrelated console stdout logs |
| **Multi-Tenant SaaS** | Strict per-tenant vector namespace, auth context, and cache isolation | Shared vector index without metadata/ACL filtering |

When outputs or evals show disparate results across demographic or customer groups, isolate the **bias source**:
- **Data Bias:** Skewed training, retrieval corpus, or imbalanced evaluation dataset -> rebalance corpus and stratify evals.
- **Prompt-Framing Bias:** Leading examples, stereotyping personas, or asymmetric rubric wording -> rewrite neutral prompts and balanced few-shots.
- **Evaluation-Design Bias:** Judge rubric penalizes valid dialect or regional phrasing -> recalibrate judge rubric against diverse human reviewers.

---

## 4. Readiness Checklist

- [ ] Can I place HITL gates strictly on irreversible/high-stakes steps while keeping acceptable-risk paths fast?
- [ ] Can I defend a multi-source RAG + MCP architecture against indirect prompt injection?
- [ ] Can I map residency, `ZDR`, `PII` redaction, audit logging, and tenant isolation to compliance requirements?
- [ ] Can I distinguish data bias from prompt-framing and evaluation-design bias?
