# Claude Certified Architect – Professional (`CCAR-P`) Prep Hub

This study suite prepares senior engineers, technical leads, and solution architects for the **Claude Certified Architect – Professional (`CCAR-P`)** certification using the active **Version 1.1 (Effective December 7, 2026)** exam blueprint. Every guide, architectural scenario, diagnostic case, and practice question is written in plain, direct engineering language and uses **Python 3.12+** for runnable architectural tooling and code examples.

---

## 1. Exam Logistics at a Glance (`v1.1 · Effective December 7, 2026`)

| Attribute | Verified Exam Specification |
|---|---|
| **Credential & Code** | Claude Certified Architect – Professional (`CCAR-P`) |
| **Active Blueprint** | Version 1.1 · Effective December 7, 2026 (Asset `1794946420`) |
| **Item Count & Format** | **70** scenario-based multiple-choice items (**60 scored**, **10 unscored**); each item specifies how many responses to select |
| **Time Limit** | **120 minutes** |
| **Passing Standard** | Scaled score of **720** on a **100–1,000** scale (criterion-referenced) |
| **Exam Fee** | **`$175 USD`** (Anthropic Partner Academy + Pearson VUE OnVUE or test center) |
| **Prerequisites** | None required (`Claude Certified Architect – Foundations` is recommended preparation) |
| **Validity & Renewal** | **12 months**; free, non-proctored on-time renewal assessment on Anthropic Partner Academy |
| **Retake Policy** | Waiting periods of **14 / 30 / 90 days** after failed attempts (max 4 attempts per rolling 12-month period) |

---

## 2. Active Domain Weights (`100%`)

| Domain | Content Domain | Weight | Study Guide |
|---|---|---|---|
| **Domain 1** | Solution Design and Architecture | **18%** | [D1-Solution-Design-and-Architecture.md](./Domain-Study-Guides/D1-Solution-Design-and-Architecture.md) |
| **Domain 2** | Claude Models, Prompting, and Context Engineering | **13%** | [D2-Claude-Models-Prompting-and-Context-Engineering.md](./Domain-Study-Guides/D2-Claude-Models-Prompting-and-Context-Engineering.md) |
| **Domain 3** | Integration | **21%** | [D3-Integration.md](./Domain-Study-Guides/D3-Integration.md) |
| **Domain 4** | Evaluation, Testing, and Optimization | **17%** | [D4-Evaluation-Testing-and-Optimization.md](./Domain-Study-Guides/D4-Evaluation-Testing-and-Optimization.md) |
| **Domain 5** | Governance, Safety, and Risk Management | **16%** | [D5-Governance-Safety-and-Risk-Management.md](./Domain-Study-Guides/D5-Governance-Safety-and-Risk-Management.md) |
| **Domain 6** | Stakeholder Communication and Lifecycle Management | **7%** | [D6-Stakeholder-Communication-and-Lifecycle-Management.md](./Domain-Study-Guides/D6-Stakeholder-Communication-and-Lifecycle-Management.md) |
| **Domain 7** | Developer Productivity and Operational Enablement | **8%** | [D7-Developer-Productivity-and-Enablement.md](./Domain-Study-Guides/D7-Developer-Productivity-and-Enablement.md) |

---

## 3. Architecture Decision Map

In `CCAR-P`, most scenario questions test whether you can identify the **binding constraint** (such as cloud data residency, irreversible financial side effects, or tight latency Service Level Agreements (`SLAs`)) and accept the resulting architectural trade-off without pretending you can have everything for free.

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    Req["Enterprise Requirement\n& SLA"] --> Res{"Hard Cloud Boundary\nResidency?"}
    Res -- "Yes (Bedrock /\nVertex / Foundry)" --> Cloud["Cloud Marketplace:\nFeature lag + own runtime"]
    Res -- "No (ZDR /\nFirst-Party OK)" --> API["Anthropic API:\nFull parity +\nManaged Agents"]
    Cloud --> Ret{"Corpus Size &\nLatency Budget"}
    API --> Ret
    Ret -- "<=60% Window &\nStatic Corpus" --> Full["Full-Corpus Context\n+ Prompt Caching"]
    Ret -- "Large Corpus or\nTight SLA" --> RAG["Pre-Built Hybrid RAG\n+ Contextual Retrieval"]
    Ret -- "Dynamic Multi-Hop\n& Relaxed SLA" --> Agentic["Agentic Search\nwith Tools"]
    Full --> Gate{"Step\nReversibility?"}
    RAG --> Gate
    Agentic --> Gate
    Gate -- "Irreversible /\nHigh Stakes" --> HITL["Pre-Execution Human\nApproval Gate"]
    Gate -- "Reversible or\nConstrainable" --> Auto["Deterministic Constraint\n+ Audit Log"]
```

---

## 4. Study Suite Navigation

| Resource | Purpose | Link |
|---|---|---|
| **Official Blueprint** | All 7 domains, 39 exact named skills, and scoring/policy rules | [Exam-Blueprint.md](./Exam-Blueprint.md) |
| **Pre-Dec-7 → Dec-7 Delta** | Exact `63`-item (`17/13/19/16/14/14/7`) → `70`-item (`18/13/21/17/16/7/8`) shift | [Pre-Dec-7-to-Dec-7-Delta.md](./Pre-Dec-7-to-Dec-7-Delta.md) |
| **Learning Action Plan** | Weight-ordered 10-hour / 14-day study sequence across all assets | [LEARNING-ACTION-PLAN.md](./LEARNING-ACTION-PLAN.md) |
| **Coverage Matrix** | Maps every named skill to core modules `M00`–`M14` and prep artifacts | [Coverage-Matrix.md](./Coverage-Matrix.md) |
| **Error Notebook** | Mistake-tracking template + 7 pre-populated high-yield Architect traps | [Error-Notebook.md](./Error-Notebook.md) |
| **Architecture Scenarios & Deep-Dives** | 21 enterprise scenarios + 2 cross-domain deep-dives + Python simulators | [Scenarios.md](./Architecture-Scenarios/Scenarios.md) · [Residency/Compliance](./Architecture-Scenarios/Residency-Runtime-And-Compliance-Deep-Dive.md) · [Integration/RAG](./Architecture-Scenarios/Integration-Retrieval-And-Reliability-Deep-Dive.md) |
| **Decision Trade-Offs** | 10 architecture, config, trace, and ADR diagnostic cases | [Diagnostics.md](./Decision-Tradeoffs/Diagnostics.md) |
| **Quick Reference & Distractors** | Parity tables, 8 exam decision sequences, confusion pairs, red-flag filters | [Quick-Reference.md](./Cheat-Sheets/Quick-Reference.md) · [Exam-Distractors-and-Lookalikes.md](./Cheat-Sheets/Exam-Distractors-and-Lookalikes.md) |
| **Refreshers** | Complete 7-domain refresher + 15–30 minute exam-day rapid sheet | [CCAR-P-Complete-Exam-Refresher.md](./Refreshers/CCAR-P-Complete-Exam-Refresher.md) · [Pre-Exam-Refresher.md](./Refreshers/Pre-Exam-Refresher.md) |
| **Question Bank** | 30 weighted scenario questions with full A/B/C/D rationales | [Questions.md](./Question-Bank/Questions.md) |
| **Mock Exams (7 Sets)** | Six 35-item sprints + one full-length 70-item / 120-min simulation (`Mock 7`) | [Mock 1](./Mock-Exams/Mock-Exam-1.md) · [2](./Mock-Exams/Mock-Exam-2.md) · [3](./Mock-Exams/Mock-Exam-3.md) · [4](./Mock-Exams/Mock-Exam-4.md) · [5](./Mock-Exams/Mock-Exam-5.md) · [6](./Mock-Exams/Mock-Exam-6.md) · [7 (Full)](./Mock-Exams/Mock-Exam-7-Full-Length.md) |
| **Interactive Notebooks & Capstone** | 7 offline-first `.ipynb` notebooks (`D1`–`D7`) + 7-domain Python Capstone | [Notebooks](./Notebooks/README.md) · [Capstone](./Capstone/README.md) |
| **Python Diagnostics & Tests** | Runnable stdlib solvers, simulators, and `unittest` suites | [cert_diagnostics.py](./cert_diagnostics.py) · [test_cert_diagnostics.py](./tests/test_cert_diagnostics.py) · [test_architecture_sim.py](./tests/test_architecture_sim.py) |

---

## 5. Recommended Study Sequence

Choose your timeline in [LEARNING-ACTION-PLAN.md](./LEARNING-ACTION-PLAN.md#3-choose-your-study-track-by-timeline) (**2-Day Rapid Sprint**, **7-Day Focused Prep**, or **14-Day Full Mastery**), or follow the standard 5-step progression below:

1. **Baseline & Blueprint:** Read [Exam-Blueprint.md](./Exam-Blueprint.md), [Pre-Dec-7-to-Dec-7-Delta.md](./Pre-Dec-7-to-Dec-7-Delta.md), and [Coverage-Matrix.md](./Coverage-Matrix.md) to spot any core curriculum modules (`M00`–`M14`) you should revisit first.
2. **Domain Mastery:** Work through Domain Guides `D1`–`D7` in weight order (`D3` 21%, `D1` 18%, `D4` 17%, `D5` 16%, `D2` 13%, `D7` 8%, `D6` 7%) alongside the two Cross-Domain Deep-Dives in `Architecture-Scenarios/`.
3. **Applied Architecture & Diagnosis:** Solve [Scenarios.md](./Architecture-Scenarios/Scenarios.md) and [Diagnostics.md](./Decision-Tradeoffs/Diagnostics.md), and run `python -m unittest discover -s tests -t . -v` to experiment with [cert_diagnostics.py](./cert_diagnostics.py).
4. **Timed Practice & Repair:** Complete [Questions.md](./Question-Bank/Questions.md), log every miss in [Error-Notebook.md](./Error-Notebook.md), sit [Mock-Exam-1.md](./Mock-Exams/Mock-Exam-1.md) through [Mock-Exam-6.md](./Mock-Exams/Mock-Exam-6.md) at a 60-minute pace (`35` items each), and finish with the 120-minute [Mock-Exam-7-Full-Length.md](./Mock-Exams/Mock-Exam-7-Full-Length.md) (`70` items).
5. **Final Review:** Run through [CCAR-P-Complete-Exam-Refresher.md](./Refreshers/CCAR-P-Complete-Exam-Refresher.md), [Pre-Exam-Refresher.md](./Refreshers/Pre-Exam-Refresher.md), and [Exam-Distractors-and-Lookalikes.md](./Cheat-Sheets/Exam-Distractors-and-Lookalikes.md) the day before your exam.
