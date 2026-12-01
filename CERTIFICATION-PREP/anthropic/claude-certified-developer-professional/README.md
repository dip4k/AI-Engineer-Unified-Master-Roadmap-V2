# Claude Certified Developer – Professional (`CCDV-P`)

**Official Blueprint:** Version 1.0 · Effective November 2026 ([Official Exam Guide PDF](../official-guides/Claude_Certified_Developer-Professional_Exam_Guide.pdf) · [Blueprint Version Log](../../BLUEPRINT-VERSION-LOG.md))  
**Default Stack:** Python 3.12+ (`anthropic>=2.14.0`, `claude-agent-sdk`, `mcp>=2.0.0`, `ragas>=0.4.0`, `langgraph`, `temporalio`, OpenTelemetry)

---

## 1. Exam Logistics at a Glance

The **Claude Certified Developer – Professional (`CCDV-P`)** credential validates that you can operate Claude-powered applications, tool-using agents, and coding-agent fleets in production at scale. Whereas Foundations focuses on building and integrating single-app workflows, Professional tests whether you can keep live systems reliable, observable, calibrated, cost-controlled, and secure under real traffic and adversarial inputs.

| Attribute | Verified Value (`v1.0`, Nov 2026) |
|---|---|
| **Exam Code** | `CCDV-P` |
| **Items & Scoring** | **70 items** (60 scored + 10 unidentified unscored pretest items) |
| **Item Format** | Scenario-based multiple-choice and multiple-response (each item states how many responses to select) |
| **Time Limit** | **120 minutes** (~1.7 minutes per item) |
| **Passing Standard** | Scaled score **720** on a **100–1,000** scale (criterion-referenced) |
| **Delivery** | Proctored via Pearson VUE (OnVUE online proctored or test center) |
| **Prerequisites** | None required (`CCDV-F` is recommended preparation) |
| **Exam Fee** | **$175 USD** |
| **Validity & Renewal** | **12 months**; free non-proctored on-time renewal assessment on Anthropic Partner Academy |
| **Retake Policy** | 14 days (1st fail) / 30 days (2nd) / 90 days (3rd); max 4 attempts per rolling 12 months |

---

## 2. Readiness Map & Study Workflow

Follow the four-stage readiness loop below: map your core curriculum gaps first, drill the eight domain guides in weight order, practice with the production scenarios and artifact diagnostics, and validate your readiness with the timed mock exam and runnable Python diagnostics.

```mermaid
---
config:
  fontFamily: "Arial, sans-serif"
  flowchart:
    htmlLabels: false
    padding: 16
---
flowchart TD
    B["Exam Blueprint &\nCoverage Matrix"] --> D1["Domain Guides (D1-D8)"]
    D1 --> S["20+ Production Scenarios\n& 10 Diagnostics"]
    S --> P["cert_diagnostics.py\n(12 unittest checks)"]
    P --> Q["32-Item Question Bank &\n6x 35-Item Mock Exams"]
    Q -->|"Score < 80% or\nweak domain"| E["Error Notebook &\nPre-Exam Refresher"]
    E --> D1
```

---

## 3. Complete Study Suite Index

### Core Reference & Tracking
- [Exam Blueprint](./Exam-Blueprint.md) — All 8 domains, exact weights, and all 25 verified named skills from `v1.0`.
- [Coverage Matrix](./Coverage-Matrix.md) — Maps every `CCDV-P` skill to core modules (`M00`–`M14`), domain guides, scenarios, diagnostics, and questions.
- [Error Notebook](./Error-Notebook.md) — Mistake-tracking template plus 8 pre-populated high-yield Professional exam traps.

### Domain Study Guides (8 Guides — 100% Weight)
1. [D1 — Advanced Agent Architecture and Orchestration (`17%`)](./Domain-Study-Guides/D1-Advanced-Agent-Architecture.md)
2. [D2 — Production Integration, Reliability, and Knowledge Grounding (`20%`)](./Domain-Study-Guides/D2-Production-Integration-Reliability.md)
3. [D3 — Observability and Production Monitoring (`12%`)](./Domain-Study-Guides/D3-Observability-Production-Monitoring.md)
4. [D4 — Advanced Debugging and Incident Response (`10%`)](./Domain-Study-Guides/D4-Advanced-Debugging-Incident-Response.md)
5. [D5 — Evaluation Engineering and Quality Assurance (`12%`)](./Domain-Study-Guides/D5-Evaluation-Engineering-QA.md)
6. [D6 — Cost and Latency Optimization at Scale (`8%`)](./Domain-Study-Guides/D6-Cost-Latency-Optimization.md)
7. [D7 — Runtime Guardrails and Production Security (`11%`)](./Domain-Study-Guides/D7-Runtime-Guardrails-Security.md)
8. [D8 — Agent Fleet Operations for Software Delivery (`10%`)](./Domain-Study-Guides/D8-Agent-Fleet-Operations.md)

### Practice, Diagnostics & Rapid Revision
- [Production Scenario Bank (`20` Scenarios)](./Scenario-Bank/Scenarios.md) — Multi-constraint production-ops scenarios across Domains 1–8.
- [Artifact Diagnostics (`10` Cases)](./Artifact-Diagnostics/Diagnostics.md) — Realistic OpenTelemetry (`OTel`), retry, judge-calibration, guardrail, and git-worktree failure investigations.
- [Quick-Reference Cheat Sheet](./Cheat-Sheets/Quick-Reference.md) — Printable retry/stop-reason, judge-calibration, Zero Data Retention (`ZDR`), and worktree merge tables.
- [Pre-Exam Refresher](./Refreshers/Pre-Exam-Refresher.md) — 15–30 minute final review and weak-area flashcards.
- [Question Bank (`32` Items)](./Question-Bank/Questions.md) — Weighted scenario-driven items with full A/B/C/D rationales.
- **Mock Exams (`6` Full 35-Item Timed Simulations):** [Mock Exam 1](./Mock-Exams/Mock-Exam-1.md) · [Mock Exam 2](./Mock-Exams/Mock-Exam-2.md) · [Mock Exam 3](./Mock-Exams/Mock-Exam-3.md) · [Mock Exam 4](./Mock-Exams/Mock-Exam-4.md) · [Mock Exam 5](./Mock-Exams/Mock-Exam-5.md) · [Mock Exam 6](./Mock-Exams/Mock-Exam-6.md) — Each 60-minute weighted simulation includes `score_mock_exam()` scoring and full A/B/C/D rationales.

### Runnable Python Diagnostics (`unittest`)
- [cert_diagnostics.py](./cert_diagnostics.py) and [tests/test_cert_diagnostics.py](./tests/test_cert_diagnostics.py) — Python 3.12+ standard-library diagnostics covering stop-condition classification, Cohen's kappa and position-bias auditing, exfiltration triad guardrails, OTel duplicate-span detection, and worktree merge gates.

Run the verification suite from this directory:
```powershell
python -m unittest discover -s tests -t . -v
```
