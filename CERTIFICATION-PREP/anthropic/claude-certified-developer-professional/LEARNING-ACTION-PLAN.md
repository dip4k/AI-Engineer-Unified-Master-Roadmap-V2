# 🧭 `CCDV-P` Course Content Review & Learning Action Plan

This guide gives you a **complete content review** of the **Claude Certified Developer – Professional (`CCDV-P v1.0`, Effective November 2026)** preparation suite and an **exact, file-by-file learning sequence** so you always know which file to open next and why.

---

## 1. Course Content Review (How Every Asset Fits Together)

The `CCDV-P` directory is **100% aligned to all 8 Domains and 25 Named Skills (`D1.1`–`D8.4`)** of the `v1.0` official exam guide ([PDF](../official-guides/Claude_Certified_Developer-Professional_Exam_Guide.pdf)). Because Professional tests **operating Claude systems reliably at scale** rather than just building a single prototype, each layer plays a distinct role:

| Layer | Files | Purpose & When to Use |
|---|---|---|
| **1. Blueprint & Tracking** | [Exam-Blueprint.md](./Exam-Blueprint.md), [Coverage-Matrix.md](./Coverage-Matrix.md), [Error-Notebook.md](./Error-Notebook.md) | Learn the exact `v1.0` weights (`D2 20%`, `D1 17%`, `D3 12%`, `D5 12%`, `D7 11%` = **72%** of the scored exam) and record every missed question with its deterministic fix. |
| **2. Domain Study Guides (`8` files)** | [D1](./Domain-Study-Guides/D1-Advanced-Agent-Architecture.md)–[D8](./Domain-Study-Guides/D8-Agent-Fleet-Operations.md) | **Canonical rulebook.** Read these in weight order to understand every production pattern, API invariant, telemetry signal, and governance rule in plain English. |
| **3. Cross-Domain Deep-Dives (`8` guides)** | [Scenario-Bank/*-Deep-Dive.md](./Scenario-Bank/Scenarios.md) | **Beginner-friendly synthesis.** Each guide connects 2–4 domains into one cohesive production architecture using plain-English analogies, Mermaid decision trees, worked Python snippets, and `<details>` self-tests. |
| **4. Case Bank & Diagnostics** | [Scenarios.md](./Scenario-Bank/Scenarios.md) (`S01`–`S20`), [Diagnostics.md](./Artifact-Diagnostics/Diagnostics.md) (`AD01`–`AD10`) | **Trap-spotting drills.** Practice separating four plausible production options under layered constraints (`ZDR`, cloud parity, SLOs, merge safety) and debugging realistic OpenTelemetry (`OTel`), retry, and judge traces. |
| **5. Runnable Notebooks & Diagnostics** | [Notebooks/README.md](./Notebooks/README.md) (`D1`–`D8`), [cert_diagnostics.py](./cert_diagnostics.py), [tests/test_cert_diagnostics.py](./tests/test_cert_diagnostics.py) | **Verify by running.** Practice each domain in Offline Simulation Flow (`$0` spend, `unittest`-verified) and Live API Flow (`.env`-reloadable `Anthropic()` calls), plus 12 standalone `unittest` diagnostic checks. |
| **6. Exam Drilling & Final Review** | [Questions.md](./Question-Bank/Questions.md) (`32`), [Mock-Exam-1](./Mock-Exams/Mock-Exam-1.md)–[6](./Mock-Exams/Mock-Exam-6.md) (`210`), [Mock-Exam-7-Full-Length.md](./Mock-Exams/Mock-Exam-7-Full-Length.md) (`70`), [Quick-Reference.md](./Cheat-Sheets/Quick-Reference.md), [Exam-Distractors-and-Lookalikes.md](./Cheat-Sheets/Exam-Distractors-and-Lookalikes.md), [CCDV-P-Complete-Exam-Refresher.md](./Refreshers/CCDV-P-Complete-Exam-Refresher.md) ([Printable HTML](./Refreshers/CCDV-P-Pre-Exam-Refresher-Printable.html)), [Pre-Exam-Refresher.md](./Refreshers/Pre-Exam-Refresher.md) | **Timed stamina & recall.** Build fluency across six 60-minute sprints and one full 120-minute / 70-item exam simulation (`312` total practice items), eliminate look-alike traps, and lock in 10-second decision rules. |

### Content Audit Verdict
- **Strengths:** Complete `25/25` named-skill coverage across all 8 domains, full 4-part rationales (**Domain & Main Topic**, **Why Correct**, **Why Other Options Are Incorrect**, **When to Pick Which**) across the Question Bank and all 7 Mock Exams, 8 plain-language cross-domain Deep-Dives for beginners stepping up from Foundations, and executable `unittest` diagnostics.
- **How to Avoid Redundancy:** Do **not** read `Domain-Study-Guides/`, `Scenarios.md`, and `Mock-Exams/` linearly back-to-back for the same domain on day 1. Follow the **paired loop** below: read the Domain Study Guide → read the matching Deep-Dive → run the relevant check in `cert_diagnostics.py` → practice scenarios and questions.

---

## 2. Visual Learning Sequence

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    P1["Phase 1: Orientation\nExam-Blueprint +\nQuick-Reference"] --> P2["Phase 2: High-Weight\nCore (72%): D2, D1,\nD3, D5, and D7"]
    P2 --> P3["Phase 3: Remaining\nDomains (28%):\nD4, D8, and D6"]
    P3 --> P4["Phase 4: Case Bank\nScenarios + Diagnostics\n+ cert_diagnostics.py"]
    P4 --> P5["Phase 5: Timed Mocks\nQuestions + Mock 1..7\n+ Error-Notebook"]
    P5 --> P6["Phase 6: Exam-Day\nComplete & Pre-Exam\nRefreshers"]
```

---

## 3. Exact File-by-File Action Sequence (14-Day Standard Track)

### Phase 1: Orientation (Day 1 · ~45 mins)
1. Open [Exam-Blueprint.md](./Exam-Blueprint.md) — Review the 8 domain weights, `v1.0` exam logistics (`$175 USD`, `70` items, `120` min, `720` passing score), and all 25 named skills.
2. Skim [Cheat-Sheets/Quick-Reference.md](./Cheat-Sheets/Quick-Reference.md) — Preview the high-frequency numbers (`512`/`1,024`/`2,048`/`4,096` cache floors, `100K` Haiku cliff, `0.70` Cohen's kappa threshold, `NO_CONTENT` under `ZDR`) so they look familiar as you study.
3. Open [Error-Notebook.md](./Error-Notebook.md) — Read the 8 pre-populated high-yield `CCDV-P` traps before touching any practice questions.

### Phase 2: High-Weight Domains First — `72%` of Exam (Days 2–7)
For each domain, read the **Domain Study Guide** first to learn the rules, then read the paired **Cross-Domain Deep-Dive** to see how those rules interact in a real production system:

1. **Days 2–3 — Domain 2 (`20%`: Production Integration, Reliability, and Knowledge Grounding):**
   - Read [D2-Production-Integration-Reliability.md](./Domain-Study-Guides/D2-Production-Integration-Reliability.md)
   - Read [Reliability-Cloud-Parity-MCP-Deep-Dive.md](./Scenario-Bank/Reliability-Cloud-Parity-MCP-Deep-Dive.md)
   - Read [Retrieval-Grounding-Scale-Deep-Dive.md](./Scenario-Bank/Retrieval-Grounding-Scale-Deep-Dive.md)
2. **Day 4 — Domain 1 (`17%`: Advanced Agent Architecture and Orchestration):**
   - Read [D1-Advanced-Agent-Architecture.md](./Domain-Study-Guides/D1-Advanced-Agent-Architecture.md)
   - Read [Multi-Agent-Durable-Execution-Deep-Dive.md](./Scenario-Bank/Multi-Agent-Durable-Execution-Deep-Dive.md)
3. **Day 5 — Domain 3 (`12%`: Observability and Production Monitoring):**
   - Read [D3-Observability-Production-Monitoring.md](./Domain-Study-Guides/D3-Observability-Production-Monitoring.md)
   - Read [Observability-ZDR-SLO-Deep-Dive.md](./Scenario-Bank/Observability-ZDR-SLO-Deep-Dive.md)
4. **Day 6 — Domain 5 (`12%`: Evaluation Engineering and Quality Assurance):**
   - Read [D5-Evaluation-Engineering-QA.md](./Domain-Study-Guides/D5-Evaluation-Engineering-QA.md)
   - Read [Eval-Judge-Calibration-Deep-Dive.md](./Scenario-Bank/Eval-Judge-Calibration-Deep-Dive.md)
5. **Day 7 — Domain 7 (`11%`: Runtime Guardrails and Production Security):**
   - Read [D7-Runtime-Guardrails-Security.md](./Domain-Study-Guides/D7-Runtime-Guardrails-Security.md)
   - Read [Guardrails-Exfiltration-Identity-Deep-Dive.md](./Scenario-Bank/Guardrails-Exfiltration-Identity-Deep-Dive.md)

### Phase 3: Remaining 3 Domains — `28%` of Exam (Days 8–9)
6. **Day 8 — Domain 4 (`10%`: Advanced Debugging and Incident Response):**
   - Read [D4-Advanced-Debugging-Incident-Response.md](./Domain-Study-Guides/D4-Advanced-Debugging-Incident-Response.md)
   - Review the Debugging sections of [Observability-ZDR-SLO-Deep-Dive.md](./Scenario-Bank/Observability-ZDR-SLO-Deep-Dive.md) and [Reliability-Cloud-Parity-MCP-Deep-Dive.md](./Scenario-Bank/Reliability-Cloud-Parity-MCP-Deep-Dive.md)
7. **Day 9 — Domain 8 (`10%`: Agent Fleet Operations for Software Delivery) + Domain 6 (`8%`: Cost and Latency Optimization at Scale):**
   - Read [D8-Agent-Fleet-Operations.md](./Domain-Study-Guides/D8-Agent-Fleet-Operations.md) + [Agent-Fleet-Worktree-Governance-Deep-Dive.md](./Scenario-Bank/Agent-Fleet-Worktree-Governance-Deep-Dive.md)
   - Read [D6-Cost-Latency-Optimization.md](./Domain-Study-Guides/D6-Cost-Latency-Optimization.md) + [Cost-Latency-Caching-Deep-Dive.md](./Scenario-Bank/Cost-Latency-Caching-Deep-Dive.md)

### Phase 4: Case Bank, Trace Debugging & Runnable Diagnostics (Day 10)
8. Work through [Scenario-Bank/Scenarios.md](./Scenario-Bank/Scenarios.md) (`S01`–`S20`), covering the winning answer first and practicing every **Follow-Up Twister**.
9. Solve all 10 realistic trace and config investigations in [Artifact-Diagnostics/Diagnostics.md](./Artifact-Diagnostics/Diagnostics.md) (`AD01`–`AD10`).
10. Run the offline verification suite to see every invariant enforced in Python 3.12+:
    ```powershell
    python -m unittest discover -s tests -t . -v
    ```

### Phase 5: Timed Mock Exams & Error-Notebook Loop (Days 11–13)
11. **Day 11:** Complete [Question-Bank/Questions.md](./Question-Bank/Questions.md) (`32` items, untimed focus on distractor analysis) and sit **[Mock-Exam-1.md](./Mock-Exams/Mock-Exam-1.md)** (`35` items, strict `60`-minute timer). Log every miss in [Error-Notebook.md](./Error-Notebook.md).
12. **Day 12:** Remediate weak domains using [Coverage-Matrix.md](./Coverage-Matrix.md) and [Cheat-Sheets/Exam-Distractors-and-Lookalikes.md](./Cheat-Sheets/Exam-Distractors-and-Lookalikes.md), then sit **[Mock-Exam-2.md](./Mock-Exams/Mock-Exam-2.md)** and **[Mock-Exam-3.md](./Mock-Exams/Mock-Exam-3.md)** (`60` min each).
13. **Day 13:** Sit **[Mock-Exam-4.md](./Mock-Exams/Mock-Exam-4.md)**, **[Mock-Exam-5.md](./Mock-Exams/Mock-Exam-5.md)**, and **[Mock-Exam-6.md](./Mock-Exams/Mock-Exam-6.md)** (`60` min each), then complete **[Mock-Exam-7-Full-Length.md](./Mock-Exams/Mock-Exam-7-Full-Length.md)** (`70` items, strict `120`-minute full-stamina simulation). Target **`>= 80%`** consistently before exam day.

### Phase 6: Final 30 Minutes Before Sitting the Exam (Day 14)
14. Review [Cheat-Sheets/Exam-Distractors-and-Lookalikes.md](./Cheat-Sheets/Exam-Distractors-and-Lookalikes.md) to refresh every red-flag elimination rule.
15. Read [Refreshers/Pre-Exam-Refresher.md](./Refreshers/Pre-Exam-Refresher.md) (15–30 minutes) and practice all five 60-second **Teach-Back Prompts** out loud. Keep [Refreshers/CCDV-P-Complete-Exam-Refresher.md](./Refreshers/CCDV-P-Complete-Exam-Refresher.md) handy for any last-minute code/config lookup.

---

## 4. Accelerated 4-Day Weekend Sprint (If You Passed `CCDV-F` Recently)

If you already hold `CCDV-F` and want to bridge straight into `CCDV-P` production operations:

| Day | Focus | Exact Files | Time |
|---|---|---|---:|
| **Day 1** | Production Reliability, Cloud Parity, RAG & Multi-Agent Durability (`D2 20%` + `D1 17%`) | `Exam-Blueprint.md`, `Reliability-Cloud-Parity-MCP-Deep-Dive.md`, `Retrieval-Grounding-Scale-Deep-Dive.md`, `Multi-Agent-Durable-Execution-Deep-Dive.md` | ~3 hrs |
| **Day 2** | Observability, Eval Calibration, Guardrails, Fleet Ops & Cost (`D3`+`D5`+`D7`+`D8`+`D6`) | Remaining 5 Deep-Dive guides + `cert_diagnostics.py` (`unittest`) | ~3.5 hrs |
| **Day 3** | Case Analysis & Timed Sprints | `Scenarios.md`, `Diagnostics.md`, `Mock-Exam-1.md`, `Mock-Exam-2.md`, `Mock-Exam-3.md` + `Error-Notebook.md` | ~4 hrs |
| **Day 4** | Full Stamina Simulation & Final Drill | `Mock-Exam-7-Full-Length.md` (`120` min), `Exam-Distractors-and-Lookalikes.md`, `Pre-Exam-Refresher.md` | ~3 hrs |
