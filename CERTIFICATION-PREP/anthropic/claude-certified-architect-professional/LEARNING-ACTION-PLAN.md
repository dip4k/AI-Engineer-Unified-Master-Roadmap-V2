# 🧭 `CCAR-P` Course Content Review & Learning Action Plan

This guide gives you a **complete map** of the `CCAR-P` (`v1.1`, Effective December 7, 2026) preparation suite and an **exact, weight-ordered study sequence** so you always know which file to open next and why.

---

## 1. Course Content Review (How Every Asset Fits Together)

Every file in this folder is aligned to all **7 Domains** and **39 Named Skills (`D1.1`–`D7.3`)** of the active **December 7, 2026** `70`-item blueprint (`18/13/21/17/16/7/8`).

| Layer | Files | Purpose & When to Use |
|---|---|---|
| **1. Blueprint & Delta** | [Exam-Blueprint.md](./Exam-Blueprint.md), [Pre-Dec-7-to-Dec-7-Delta.md](./Pre-Dec-7-to-Dec-7-Delta.md), [Coverage-Matrix.md](./Coverage-Matrix.md), [Error-Notebook.md](./Error-Notebook.md) | Understand the `70`-item `v1.1` blueprint, why D6 dropped from `14%` to `7%` while D3 rose to `21%`, and track every missed item. |
| **2. Domain Study Guides (`7` files)** | [D1](./Domain-Study-Guides/D1-Solution-Design-and-Architecture.md)–[D7](./Domain-Study-Guides/D7-Developer-Productivity-and-Enablement.md) | **Canonical rulebook.** Read in exact weight order (`D3` → `D1` → `D4` → `D5` → `D2` → `D7` → `D6`) to master every architectural trade-off and API invariant. |
| **3. Cross-Domain Deep-Dives & Simulators** | [Architecture-Scenarios/Scenarios.md](./Architecture-Scenarios/Scenarios.md) + Deep-Dives | **Applied synthesis.** Work through 21 multi-constraint case studies and runnable Python architecture simulators to see how domains interact under load. |
| **4. Diagnostics & Hands-On Code** | [Decision-Tradeoffs/Diagnostics.md](./Decision-Tradeoffs/Diagnostics.md), [cert_diagnostics.py](./cert_diagnostics.py), [Notebooks/](./Notebooks/README.md), [Capstone/](./Capstone/README.md) | **Debug & verify.** Isolate broken traces, run Python `unittest` simulations offline, and build an end-to-end enterprise architecture capstone. |
| **5. Exam Technique & Cheat Sheets** | [Quick-Reference.md](./Cheat-Sheets/Quick-Reference.md), [Exam-Distractors-and-Lookalikes.md](./Cheat-Sheets/Exam-Distractors-and-Lookalikes.md), [CCAR-P-Complete-Exam-Refresher.md](./Refreshers/CCAR-P-Complete-Exam-Refresher.md), [Pre-Exam-Refresher.md](./Refreshers/Pre-Exam-Refresher.md) | **Pattern recognition.** Master the decision sequences the exam tests, confusion pairs, and red-flag distractor elimination filters. |
| **6. Timed Practice & Full Simulation** | [Questions.md](./Question-Bank/Questions.md) (`30`), [Mock-Exam-1](./Mock-Exams/Mock-Exam-1.md)–[6](./Mock-Exams/Mock-Exam-6.md) (`210`), [Mock-Exam-7-Full-Length.md](./Mock-Exams/Mock-Exam-7-Full-Length.md) (`70`) | **Exam stamina.** Drill 60-minute half-length sprints (`35` items) and a full **120-minute / 70-item** simulation (`~1.71 min/item`). |

---

## 2. Visual Learning Sequence (Weight-Ordered)

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    P1["Phase 1: Blueprint\nExam-Blueprint + Delta\n+ Quick-Reference"] --> P2["Phase 2: Top 4 (72%)\nD3 (21%) -> D1 (18%)\n-> D4 (17%) -> D5 (16%)"]
    P2 --> P3["Phase 3: Next 3 (28%)\nD2 (13%) -> D7 (8%)\n-> D6 (7%)"]
    P3 --> P4["Phase 4: Synthesis\nScenarios + Deep-Dives\n+ Diagnostics + Capstone"]
    P4 --> P5["Phase 5: Timed Drilling\nMock 1..6 + Full 70-Item\nMock 7 + Error-Notebook"]
    P5 --> P6["Phase 6: Exam-Day\nComplete Refresher +\nDistractors & Lookalikes"]
```

---

## 3. Choose Your Study Track by Timeline

| Study Track | Best For | Exact Sequence |
|---|---|---|
| **2-Day Rapid Sprint (`~4 hours`)** | Experienced Claude builders taking the exam within 48 hours | Read [Pre-Dec-7-to-Dec-7-Delta.md](./Pre-Dec-7-to-Dec-7-Delta.md) → [Exam-Distractors-and-Lookalikes.md](./Cheat-Sheets/Exam-Distractors-and-Lookalikes.md) → [CCAR-P-Complete-Exam-Refresher.md](./Refreshers/CCAR-P-Complete-Exam-Refresher.md) → sit [Mock-Exam-7-Full-Length.md](./Mock-Exams/Mock-Exam-7-Full-Length.md) (`70` items, `120` min) → log misses in [Error-Notebook.md](./Error-Notebook.md) → [Pre-Exam-Refresher.md](./Refreshers/Pre-Exam-Refresher.md). |
| **7-Day Focused Prep (`~10 hours`)** | Architects with prior API/agent experience who need `v1.1` precision | Complete Days 1–4 across `D3`, `D1`, `D4`, `D5` guides + both Cross-Domain Deep-Dives (`Architecture-Scenarios/`), Day 5 on `D2`, `D7`, `D6` + `Diagnostics.md`, Day 6 on `Mock-Exam-1`–`3` + `Mock-Exam-7`, and Day 7 on `Error-Notebook.md` + `Pre-Exam-Refresher.md`. |
| **14-Day Full Mastery (`~16 hours`)** | Complete end-to-end preparation across all 39 skills and Python labs | Follow the full 5-phase plan below: all 7 Domain Guides (`D1`–`D7`), all 21 Scenarios, all 7 `.ipynb` Notebooks, the Capstone, `Questions.md`, all 7 Mock Exams (`Mock 1`–`7`), and final refreshers. |

---

## 4. Exact 10-Hour / 14-Day Study Plan

### Phase 1: Orientation (`45 minutes`)
1. Read [Exam-Blueprint.md](./Exam-Blueprint.md) and [Pre-Dec-7-to-Dec-7-Delta.md](./Pre-Dec-7-to-Dec-7-Delta.md) to lock in the `70`-item `v1.1` weights (`18/13/21/17/16/7/8`).
2. Skim [Quick-Reference.md](./Cheat-Sheets/Quick-Reference.md) and [Error-Notebook.md](./Error-Notebook.md) to preview the **9** highest-frequency Architect traps (`TRAP-01`–`TRAP-09`).

### Phase 2: The High-Weight Core — `72%` of the Exam (`5.5 hours`)
Study these four domains in descending weight order, pairing each Study Guide with its Scenarios and Notebook:
1. **Domain 3 (`21%` · Integration):** Read [D3-Integration.md](./Domain-Study-Guides/D3-Integration.md) → solve Scenarios `S7`–`S9` → run `Notebooks/D3-Integration-Practice.ipynb`.
2. **Domain 1 (`18%` · Solution Design & Architecture):** Read [D1-Solution-Design-and-Architecture.md](./Domain-Study-Guides/D1-Solution-Design-and-Architecture.md) → solve Scenarios `S1`–`S3` → run `Notebooks/D1-Solution-Design-Practice.ipynb`.
3. **Domain 4 (`17%` · Evaluation, Testing & Optimization):** Read [D4-Evaluation-Testing-and-Optimization.md](./Domain-Study-Guides/D4-Evaluation-Testing-and-Optimization.md) → solve Scenarios `S10`–`S12` → run `Notebooks/D4-Evaluation-and-Optimization-Practice.ipynb`.
4. **Domain 5 (`16%` · Governance, Safety & Risk):** Read [D5-Governance-Safety-and-Risk-Management.md](./Domain-Study-Guides/D5-Governance-Safety-and-Risk-Management.md) → solve Scenarios `S13`–`S15` → run `Notebooks/D5-Governance-and-Safety-Practice.ipynb`.

### Phase 3: Remaining Three Domains — `28%` of the Exam (`2 hours`)
5. **Domain 2 (`13%` · Models, Prompting & Context):** Read [D2-Claude-Models-Prompting-and-Context-Engineering.md](./Domain-Study-Guides/D2-Claude-Models-Prompting-and-Context-Engineering.md) → solve `S4`–`S6`.
6. **Domain 7 (`8%` · Developer Productivity & Enablement):** Read [D7-Developer-Productivity-and-Enablement.md](./Domain-Study-Guides/D7-Developer-Productivity-and-Enablement.md) → solve `S19`–`S21`.
7. **Domain 6 (`7%` · Stakeholder Communication & Lifecycle):** Read [D6-Stakeholder-Communication-and-Lifecycle-Management.md](./Domain-Study-Guides/D6-Stakeholder-Communication-and-Lifecycle-Management.md) → solve `S16`–`S18`.

### Phase 4: Diagnostics, Capstone & Exam Technique (`2 hours`)
8. Work through all 10 cases in [Diagnostics.md](./Decision-Tradeoffs/Diagnostics.md) and run `python -m unittest discover -s tests -t . -v` to verify `cert_diagnostics.py` and the Capstone.
9. Study [Exam-Distractors-and-Lookalikes.md](./Cheat-Sheets/Exam-Distractors-and-Lookalikes.md) to internalize the **decision sequences** and **confusion pairs** the exam tests.

### Phase 5: Timed Mocks & Final Review (`6+ hours` of exam simulation)
10. Complete [Questions.md](./Question-Bank/Questions.md), then sit [Mock-Exam-1.md](./Mock-Exams/Mock-Exam-1.md) through [Mock-Exam-6.md](./Mock-Exams/Mock-Exam-6.md) at a strict **60-minute** pace (`35` items each). Log every miss in [Error-Notebook.md](./Error-Notebook.md).
11. Sit [Mock-Exam-7-Full-Length.md](./Mock-Exams/Mock-Exam-7-Full-Length.md) (`70` items, **120 minutes**) to test full-exam stamina.
12. The night before the exam, review [CCAR-P-Complete-Exam-Refresher.md](./Refreshers/CCAR-P-Complete-Exam-Refresher.md) and [Pre-Exam-Refresher.md](./Refreshers/Pre-Exam-Refresher.md).
