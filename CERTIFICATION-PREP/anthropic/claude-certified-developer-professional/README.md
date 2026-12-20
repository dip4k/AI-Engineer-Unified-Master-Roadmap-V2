# 🎓 Claude Certified Developer – Professional (`CCDV-P`) Study Hub

**Active Blueprint:** `Version 1.0` (Effective November 2026) · **Exam Code:** `CCDV-P` · **Authoritative Archive:** [Professional Exam Guide v1.0 (PDF)](../official-guides/Claude_Certified_Developer-Professional_Exam_Guide.pdf) (`sha256:189ACCDCB26D`)  
**Default Stack:** Python 3.12+ (`anthropic>=2.14.0`, `claude-agent-sdk`, `mcp>=2.0.0`, `ragas>=0.4.0`, `langgraph`, `temporalio`, OpenTelemetry)

This directory is your complete, beginner-friendly, Python-first preparation suite for the **Claude Certified Developer – Professional (`CCDV-P`)** credential. It pairs plain-language domain study guides with **8 cross-domain Deep-Dive Learning Guides**, runnable Python 3.12+ diagnostics, 20 multi-constraint production scenarios, 10 trace/log debugging labs, a 32-item weighted question bank, six timed 35-item mock sprints, and a full-length 70-item / 120-minute stamina simulation (**`312` total practice items**).

Whereas Foundations (`CCDV-F`) focuses on building and integrating single-app workflows, Professional tests whether you can keep **live multi-agent applications and coding-agent fleets reliable, observable, calibrated, cost-controlled, and secure under real production traffic and adversarial inputs**.

---

## 1. Exam Logistics at a Glance

| Attribute | Verified Detail (`v1.0`, Effective November 2026) |
|---|---|
| **Credential & Code** | Claude Certified Developer – Professional (`CCDV-P`) |
| **Total Items** | **70 items** (60 scored, 10 unidentified unscored pretest items mixed invisibly) |
| **Item Format** | Scenario-based multiple-choice and multiple-response items (each states how many options to select) |
| **Time Limit** | **120 minutes** (~1.7 minutes per item) |
| **Passing Standard** | Scaled score of **720** on a **100–1,000** scale (criterion-referenced) |
| **Fee & Delivery** | **`$175 USD`**; proctored via Pearson VUE (OnVUE online or test center), registered through Anthropic Partner Academy |
| **Prerequisites** | None required (`CCDV-F` is recommended preparation) |
| **Validity & Renewal** | **12 months**; free non-proctored on-time renewal assessment on Anthropic Partner Academy |
| **Retake Policy** | Waiting periods of **14 / 30 / 90 days** after 1st / 2nd / 3rd failed attempt (max 4 attempts in rolling 12 months) |
| **Cancel / Reschedule** | Up to **1 hour** before OnVUE online appointments; up to **48 hours** before test center appointments |
| **Code Profile** | Repository examples use **Python 3.12+** (`anthropic>=2.14.0`, `claude-agent-sdk`, `mcp>=2.0.0`, stdlib `unittest`) |

---

## 2. Recommended Study Path

> 🧭 **Step-by-Step Guide:** Follow [LEARNING-ACTION-PLAN.md](./LEARNING-ACTION-PLAN.md) for a full course content review and exact file-by-file sequence (14-Day Standard Track or 4-Day Weekend Sprint).

Work through the highest-weight domains first (`Domain 2: 20%`, `Domain 1: 17%`, `Domain 3: 12%`, `Domain 5: 12%`, `Domain 7: 11%`—together **72%** of the scored exam), then complete the remaining three domains (`4`, `8`, `6`), practice scenarios and diagnostics, and sit the timed mock exams.

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    BP["1. Exam-Blueprint.md &\nCoverage-Matrix.md"] --> HIGH["2. High-Weight Guides\n(D2 20%, D1 17%, D3 12%,\nD5 12%, D7 11%)"]
    HIGH --> CORE["3. Remaining Guides\n(D4 10%, D8 10%, D6 8%)"]
    CORE --> LABS["4. Deep-Dives, Scenarios,\nDiagnostics & cert_diagnostics"]
    LABS --> QB["5. Questions.md (32)\n+ Error-Notebook.md"]
    QB --> MOCK["6. Mock-Exam-1..7.md\n+ Pre-Exam-Refresher.md"]
```

---

## 3. Complete Suite Navigation

### Blueprint, Mapping & Tracking
- 🧭 [LEARNING-ACTION-PLAN.md](./LEARNING-ACTION-PLAN.md) — Course content review plus exact file-by-file 14-day and 4-day study sequences.
- 🗺️ [Exam-Blueprint.md](./Exam-Blueprint.md) — All 8 domains, exact weights, and all 25 verified named skills from the `v1.0` official guide.
- 📊 [Coverage-Matrix.md](./Coverage-Matrix.md) — Skill-by-skill mapping to core modules (`M00`–`M14`), domain guides, scenarios, diagnostics, and questions.
- 📓 [Error-Notebook.md](./Error-Notebook.md) — Mistake-tracking template plus 8 pre-populated high-yield `CCDV-P` traps.

### Domain Study Guides (`100%` Blueprint Coverage)
1. 🤖 [D1: Advanced Agent Architecture and Orchestration (17%)](./Domain-Study-Guides/D1-Advanced-Agent-Architecture.md)
2. 🌐 [D2: Production Integration, Reliability, and Knowledge Grounding (20%)](./Domain-Study-Guides/D2-Production-Integration-Reliability.md)
3. 📡 [D3: Observability and Production Monitoring (12%)](./Domain-Study-Guides/D3-Observability-Production-Monitoring.md)
4. 🩺 [D4: Advanced Debugging and Incident Response (10%)](./Domain-Study-Guides/D4-Advanced-Debugging-Incident-Response.md)
5. 🧪 [D5: Evaluation Engineering and Quality Assurance (12%)](./Domain-Study-Guides/D5-Evaluation-Engineering-QA.md)
6. 💰 [D6: Cost and Latency Optimization at Scale (8%)](./Domain-Study-Guides/D6-Cost-Latency-Optimization.md)
7. 🔒 [D7: Runtime Guardrails and Production Security (11%)](./Domain-Study-Guides/D7-Runtime-Guardrails-Security.md)
8. 🚢 [D8: Agent Fleet Operations for Software Delivery (10%)](./Domain-Study-Guides/D8-Agent-Fleet-Operations.md)

### Practice, Cross-Domain Deep-Dives, Diagnostics & Timed Simulation
- 🎬 [Scenario-Bank/Scenarios.md](./Scenario-Bank/Scenarios.md) — 20 multi-constraint production-ops case studies (`S01`–`S20`) with 4-option distractor breakdowns and follow-up twisters, plus **8 beginner-friendly Cross-Domain Deep-Dive Learning Guides** covering all 8 domains and 25 named skills (`D1.1`–`D8.4`):
  1. [Multi-Agent Orchestration, Durable Execution & Context Policies](./Scenario-Bank/Multi-Agent-Durable-Execution-Deep-Dive.md) (`D1.1`–`D1.4`)
  2. [Production Reliability, Cloud Parity, Throughput & Remote MCP](./Scenario-Bank/Reliability-Cloud-Parity-MCP-Deep-Dive.md) (`D2.1`–`D2.3`)
  3. [Retrieval & Knowledge Grounding at Scale (RAG vs. Agentic Search)](./Scenario-Bank/Retrieval-Grounding-Scale-Deep-Dive.md) (`D2.4`, `D4.1`, `D5.1`)
  4. [Observability, Zero Data Retention (`ZDR`), SLOs & Incident Loops](./Scenario-Bank/Observability-ZDR-SLO-Deep-Dive.md) (`D3.1`–`D3.3`, `D4.1`–`D4.2`)
  5. [Evaluation Systems, LLM-as-Judge Calibration & Online Quality](./Scenario-Bank/Eval-Judge-Calibration-Deep-Dive.md) (`D5.1`–`D5.3`)
  6. [Cost Architecture, Prompt Caching & Latency Engineering at Scale](./Scenario-Bank/Cost-Latency-Caching-Deep-Dive.md) (`D6.1`–`D6.2`, `D1.4`, `D2.2`)
  7. [Runtime Guardrails, Exfiltration Triad & Enterprise Identity](./Scenario-Bank/Guardrails-Exfiltration-Identity-Deep-Dive.md) (`D7.1`–`D7.3`)
  8. [Coding-Agent Fleet Operations, Worktrees & Org Governance](./Scenario-Bank/Agent-Fleet-Worktree-Governance-Deep-Dive.md) (`D8.1`–`D8.4`)
- 🔬 [Artifact-Diagnostics/Diagnostics.md](./Artifact-Diagnostics/Diagnostics.md) — 10 realistic OpenTelemetry (`OTel`), retry, judge-calibration, guardrail, and git-worktree failure investigations (`AD01`–`AD10`).
- ⚡ [Cheat-Sheets/Quick-Reference.md](./Cheat-Sheets/Quick-Reference.md) — Printable API, retry, caching, OTel/`ZDR`, evaluation, security, and fleet-ops reference sheet.
- 🎯 [Cheat-Sheets/Exam-Distractors-and-Lookalikes.md](./Cheat-Sheets/Exam-Distractors-and-Lookalikes.md) — Canonical look-alike pairs across all 8 domains, incompatible-parameter / HTTP error matrix, and red-flag distractor elimination rules.
- 📖 [Refreshers/CCDV-P-Complete-Exam-Refresher.md](./Refreshers/CCDV-P-Complete-Exam-Refresher.md) — Complete study refresher with three-pass pacing, Mermaid decision flows, Python/config/telemetry patterns, and 50/50 tie-breakers ([Printable HTML](./Refreshers/CCDV-P-Pre-Exam-Refresher-Printable.html)).
- 🚀 [Refreshers/Pre-Exam-Refresher.md](./Refreshers/Pre-Exam-Refresher.md) — 15–30 minute exam-day rapid drill (10-second decision rules, flashcards, pacing cues, teach-back prompts, and symptom→root-cause→fix table).
- ❓ [Question-Bank/Questions.md](./Question-Bank/Questions.md) — 32 weighted, scenario-driven items with full 4-part A/B/C/D rationales.
- **Mock Exams (`6` 35-Item Timed Sprints + `1` Full-Length 70-Item Simulation):** [Mock Exam 1](./Mock-Exams/Mock-Exam-1.md) · [Mock Exam 2](./Mock-Exams/Mock-Exam-2.md) · [Mock Exam 3](./Mock-Exams/Mock-Exam-3.md) · [Mock Exam 4](./Mock-Exams/Mock-Exam-4.md) · [Mock Exam 5](./Mock-Exams/Mock-Exam-5.md) · [Mock Exam 6](./Mock-Exams/Mock-Exam-6.md) · [Mock Exam 7 — Full-Length (70 Items / 120 Min)](./Mock-Exams/Mock-Exam-7-Full-Length.md) — Every mock includes full A/B/C/D rationales and `score_mock_exam()` calibration guidance.

### Runnable Python 3.12+ Diagnostics & Practice Notebooks (`unittest`)
- 📓 [Notebooks/README.md](./Notebooks/README.md) — 8 domain-aligned Jupyter practice notebooks (`D1`–`D8`) with clear **Key Exam Terms**, **Offline Simulation Flow** (Part 1, `$0` spend), and **Live API Flow** (Part 2, reloadable `.env`).
- 🧩 [cert_diagnostics.py](./cert_diagnostics.py) — Standard-library diagnostics covering stop-condition classification, Cohen's kappa and position-bias auditing, exfiltration-triad guardrails, OTel duplicate-span detection, and git-worktree merge gates.
- 🧪 [tests/test_cert_diagnostics.py](./tests/test_cert_diagnostics.py) — 12 offline `unittest` verification cases. Run from this directory:

```powershell
python -m unittest discover -s tests -t . -v
```
