# 🧭 `CCDV-F` Course Content Review & Learning Action Plan

This guide gives you a **complete content review** of the `CCDV-F` (`v1.1`, Effective December 7, 2026) preparation suite and an **exact, file-by-file learning sequence** so you always know which file to open next and why.

---

## 1. Course Content Review (How Every Asset Fits Together)

The `CCDV-F` directory is **100% aligned to all 8 Domains and 24 Named Skills (`D1.1`–`D8.3`)** of the `v1.1` blueprint. Rather than reading files randomly, understand the distinct role of each layer:

| Layer | Files | Purpose & When to Use |
|---|---|---|
| **1. Blueprint & Tracking** | [Exam-Blueprint.md](./Exam-Blueprint.md), [Coverage-Matrix.md](./Coverage-Matrix.md), [Error-Notebook.md](./Error-Notebook.md) | Know the exact `v1.1` weights (`D2 20%`, `D1 17%`, `D6 15%`, `D5 12%` = **64%** of the exam) and track every missed question. |
| **2. Domain Study Guides (`8` files)** | [D1](./Domain-Study-Guides/D1-Agents-and-Workflows.md)–[D8](./Domain-Study-Guides/D8-Tools-and-MCP.md) | **Canonical rulebook.** Read these first in weight order to learn every API parameter, threshold, and `v1.1` invariant. |
| **3. Cross-Domain Deep-Dives (`11` guides)** | [Scenario-Bank/*-Deep-Dive.md](./Scenario-Bank/Scenarios.md) | **Plain-English synthesis.** Each guide weaves 2–5 domains into one real architecture with analogies, Mermaid decision trees, and `<details>` self-tests. |
| **4. Case Bank & Diagnostics** | [Scenarios.md](./Scenario-Bank/Scenarios.md) (`S01`–`S24`), [Diagnostics.md](./Artifact-Diagnostics/Diagnostics.md) (`AD01`–`AD12`) | **Trap-spotting drills.** Practice eliminating plausible distractors (`A`/`B`/`C`/`D`) and debugging broken SSE/cache/hook traces. |
| **5. Hands-On Code & Capstone** | [Agent-Patterns/README.md](./Agent-Patterns/README.md) (`10` patterns), [Notebooks/README.md](./Notebooks/README.md) (`D1`–`D8`), [Capstone/README.md](./Capstone/README.md), [cert_diagnostics.py](./cert_diagnostics.py) | **Verify by running.** Run `unittest` offline (zero API spend) or with `.env` live mode to lock in all 10 agent architectures and SDK invariants. |
| **6. Exam Drilling & Final Review** | [Questions.md](./Question-Bank/Questions.md) (`32`), [Mock-Exam-1](./Mock-Exams/Mock-Exam-1.md)–[6](./Mock-Exams/Mock-Exam-6.md) (`210`), [Mock-Exam-7-Full-Length.md](./Mock-Exams/Mock-Exam-7-Full-Length.md) (`70`), [Quick-Reference.md](./Cheat-Sheets/Quick-Reference.md), [Exam-Distractors-and-Lookalikes.md](./Cheat-Sheets/Exam-Distractors-and-Lookalikes.md), [CCDV-F-Complete-Exam-Refresher.md](./Refreshers/CCDV-F-Complete-Exam-Refresher.md) ([PDF](./Refreshers/CCDV-F-Pre-Exam-Refresher-Printable.pdf)), [Pre-Exam-Refresher.md](./Refreshers/Pre-Exam-Refresher.md) | **Timed stamina & recall.** Simulate both 60-minute sprints and full 120-minute / 70-item exam pacing (`~1.71 min/item`), eliminate look-alike traps, and lock in 10-second rules. |

### Content Audit Verdict
- **Strengths:** Complete `24/24` skill coverage, zero stale `4.5`-era traps (`4.6+`/`5.x` adaptive thinking, `output_config.format`, `MCPServer` v2, and `v1.1` weights are consistent across guides, mocks, and diagnostics), plus `11` cross-domain deep-dives bridging individual rules into end-to-end systems.
- **How to Avoid Redundancy:** Do **not** read `Domain-Study-Guides/`, `Scenarios.md`, and `Notebooks/` linearly back-to-back for the same domain on day 1. Follow the **paired sequence** below: learn the domain rules → read the matching Deep-Dive → run the Notebook/Diagnostic → test yourself.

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
    P1["Phase 1: Orientation\nExam-Blueprint +\nQuick-Reference"] --> P2["Phase 2: High-Weight\nCore (64%): D2, D1,\nD6, and D5"]
    P2 --> P3["Phase 3: Remaining\nDomains (36%): D4,\nD8, D3, and D7"]
    P3 --> P4["Phase 4: Case Bank\nScenarios + Diagnostics\n+ Capstone"]
    P4 --> P5["Phase 5: Timed Mocks\nQuestions + Mock 1..6\n+ Error-Notebook"]
    P5 --> P6["Phase 6: Exam-Day\nPre-Exam-Refresher.md"]
```

---

## 3. Exact File-by-File Action Sequence (14-Day Standard Track)

### Phase 1: Orientation (Day 1 · ~45 mins)
1. Open [Exam-Blueprint.md](./Exam-Blueprint.md) — Review the 8 domain weights and 24 named skills.
2. Skim [Cheat-Sheets/Quick-Reference.md](./Cheat-Sheets/Quick-Reference.md) — Preview the key numbers (`512`/`1,024`/`2,048`/`4,096` cache floors, `100K` Haiku cliff, `100K`/`256 MB` batch ceiling) so you recognize them while studying.
3. Open [Error-Notebook.md](./Error-Notebook.md) — Read the 8 pre-populated high-yield traps before touching any practice questions.

### Phase 2: High-Weight Domains First — `64%` of Exam (Days 2–6)
For each domain, read the **Domain Study Guide**, then the paired **Cross-Domain Deep-Dive(s)**, and optionally run the matching **Notebook** (`Notebooks/D*.ipynb`) in Offline Mode:

1. **Days 2–3 — Domain 2 (`20%`: Applications & Integration):**
   - Read [D2-Applications-and-Integration.md](./Domain-Study-Guides/D2-Applications-and-Integration.md)
   - Read [Streaming-Resilience-Context-Deep-Dive.md](./Scenario-Bank/Streaming-Resilience-Context-Deep-Dive.md)
   - Read [Surface-Parity-Model-Lifecycle-Deep-Dive.md](./Scenario-Bank/Surface-Parity-Model-Lifecycle-Deep-Dive.md)
   - Run [D2-Applications-and-Integration-Practice.ipynb](./Notebooks/D2-Applications-and-Integration-Practice.ipynb)
2. **Day 4 — Domain 1 (`17%`: Agents & Workflows):**
   - Read [D1-Agents-and-Workflows.md](./Domain-Study-Guides/D1-Agents-and-Workflows.md)
   - Read [Agent-Runtime-Isolation-Deep-Dive.md](./Scenario-Bank/Agent-Runtime-Isolation-Deep-Dive.md)
   - Read [Multi-Turn-Tool-Loop-Escalation-Deep-Dive.md](./Scenario-Bank/Multi-Turn-Tool-Loop-Escalation-Deep-Dive.md)
   - Run [D1-Agents-and-Workflows-Practice.ipynb](./Notebooks/D1-Agents-and-Workflows-Practice.ipynb)
3. **Day 5 — Domain 6 (`15%`: Prompt & Context Engineering):**
   - Read [D6-Prompt-and-Context-Engineering.md](./Domain-Study-Guides/D6-Prompt-and-Context-Engineering.md)
   - Read [Structured-Extraction-Deep-Dive.md](./Scenario-Bank/Structured-Extraction-Deep-Dive.md)
   - Read [Prompt-Grounding-RAG-Deep-Dive.md](./Scenario-Bank/Prompt-Grounding-RAG-Deep-Dive.md)
   - Run [D6-Prompt-and-Context-Engineering-Practice.ipynb](./Notebooks/D6-Prompt-and-Context-Engineering-Practice.ipynb)
4. **Day 6 — Domain 5 (`12%`: Model Selection & Optimization):**
   - Read [D5-Model-Selection-and-Optimization.md](./Domain-Study-Guides/D5-Model-Selection-and-Optimization.md)
   - Read [Prompt-Caching-Cost-Deep-Dive.md](./Scenario-Bank/Prompt-Caching-Cost-Deep-Dive.md)
   - Run [D5-Model-Selection-and-Optimization-Practice.ipynb](./Notebooks/D5-Model-Selection-and-Optimization-Practice.ipynb)

### Phase 3: Remaining 4 Domains — `36%` of Exam (Days 7–9)
5. **Day 7 — Domain 4 (`10%`: Eval, Testing & Debugging):**
   - Read [D4-Eval-Testing-and-Debugging.md](./Domain-Study-Guides/D4-Eval-Testing-and-Debugging.md)
   - Read [Eval-Judge-Diagnosis-Deep-Dive.md](./Scenario-Bank/Eval-Judge-Diagnosis-Deep-Dive.md)
   - Run [D4-Eval-Testing-and-Debugging-Practice.ipynb](./Notebooks/D4-Eval-Testing-and-Debugging-Practice.ipynb)
6. **Day 8 — Domain 8 (`10%`: Tools & MCP):**
   - Read [D8-Tools-and-MCP.md](./Domain-Study-Guides/D8-Tools-and-MCP.md)
   - Read [Tools-MCP-Capability-Deep-Dive.md](./Scenario-Bank/Tools-MCP-Capability-Deep-Dive.md)
   - Run [D8-Tools-and-MCP-Practice.ipynb](./Notebooks/D8-Tools-and-MCP-Practice.ipynb)
7. **Day 9 — Domain 3 (`8%`: Claude Code) + Domain 7 (`8%`: Security & Safety):**
   - Read [D3-Claude-Code.md](./Domain-Study-Guides/D3-Claude-Code.md) + [Claude-Code-SDLC-Deep-Dive.md](./Scenario-Bank/Claude-Code-SDLC-Deep-Dive.md)
   - Read [D7-Security-and-Safety.md](./Domain-Study-Guides/D7-Security-and-Safety.md) + [Security-Hooks-Isolation-Deep-Dive.md](./Scenario-Bank/Security-Hooks-Isolation-Deep-Dive.md)
   - Run [D3-Claude-Code-Practice.ipynb](./Notebooks/D3-Claude-Code-Practice.ipynb) and [D7-Security-and-Safety-Practice.ipynb](./Notebooks/D7-Security-and-Safety-Practice.ipynb)

### Phase 4: Case Bank, Trace Debugging & Capstone (Day 10)
8. Work through [Scenario-Bank/Scenarios.md](./Scenario-Bank/Scenarios.md) (`S01`–`S24`), covering the answer first and practicing the **Follow-Up Twisters**.
9. Solve all 12 cases in [Artifact-Diagnostics/Diagnostics.md](./Artifact-Diagnostics/Diagnostics.md) (`AD01`–`AD12`).
10. Review [Capstone/README.md](./Capstone/README.md) and run its offline verification suite (`python -m unittest discover -s Capstone -t Capstone -v`) to see all 8 domains working together.

### Phase 5: Timed Mock Exams & Error-Notebook Loop (Days 11–13)
11. **Day 11:** Complete [Question-Bank/Questions.md](./Question-Bank/Questions.md) (`32` items, untimed focus on distractor analysis) and sit **[Mock-Exam-1.md](./Mock-Exams/Mock-Exam-1.md)** (`35` items, strict `60`-minute timer). Log every miss in [Error-Notebook.md](./Error-Notebook.md).
12. **Day 12:** Remediate weak domains using [Coverage-Matrix.md](./Coverage-Matrix.md), then sit **[Mock-Exam-2.md](./Mock-Exams/Mock-Exam-2.md)** and **[Mock-Exam-3.md](./Mock-Exams/Mock-Exam-3.md)** (`60` min each).
13. **Day 13:** Sit **[Mock-Exam-4.md](./Mock-Exams/Mock-Exam-4.md)**, **[Mock-Exam-5.md](./Mock-Exams/Mock-Exam-5.md)**, and **[Mock-Exam-6.md](./Mock-Exams/Mock-Exam-6.md)** (`60` min each), then complete **[Mock-Exam-7-Full-Length.md](./Mock-Exams/Mock-Exam-7-Full-Length.md)** (`70` items, strict `120`-minute full-stamina simulation). Target **>= 80%** consistently before exam day.

### Phase 6: Final 30 Minutes Before Sitting the Exam (Day 14)
14. Read [Refreshers/Pre-Exam-Refresher.md](./Refreshers/Pre-Exam-Refresher.md), [Cheat-Sheets/Exam-Distractors-and-Lookalikes.md](./Cheat-Sheets/Exam-Distractors-and-Lookalikes.md), and your personal entries in [Error-Notebook.md](./Error-Notebook.md) (or keep [CCDV-F-Pre-Exam-Refresher-Printable.pdf](./Refreshers/CCDV-F-Pre-Exam-Refresher-Printable.pdf) handy for offline review).

---

## 4. Weekend Intensive Track (4-Day Fast Path for Experienced Claude Builders)

If you already build with the Anthropic Messages API and Claude Code daily:
- **Day 1 (Foundations & Traps):** [Exam-Blueprint.md](./Exam-Blueprint.md) → [Error-Notebook.md](./Error-Notebook.md) → all 5 high-yield Deep-Dives (`Structured-Extraction`, `Prompt-Caching-Cost`, `Streaming-Resilience-Context`, `Surface-Parity-Model-Lifecycle`, `Agent-Runtime-Isolation`).
- **Day 2 (Remaining Deep-Dives + Diagnostics):** Remaining 6 Deep-Dives → [Diagnostics.md](./Artifact-Diagnostics/Diagnostics.md) (`AD01`–`AD12`) → [Questions.md](./Question-Bank/Questions.md).
- **Day 3 (Timed Mocks 1–3):** Sit [Mock-Exam-1](./Mock-Exams/Mock-Exam-1.md)–[3](./Mock-Exams/Mock-Exam-3.md) (`60` min each), logging every miss in [Error-Notebook.md](./Error-Notebook.md) and reviewing the exact `Domain-Study-Guides/` section for any domain below `75%`.
- **Day 4 (Timed Mocks 4–7 + Refresher):** Sit [Mock-Exam-4](./Mock-Exams/Mock-Exam-4.md)–[6](./Mock-Exams/Mock-Exam-6.md) (`60` min) + [Mock-Exam-7-Full-Length.md](./Mock-Exams/Mock-Exam-7-Full-Length.md) (`120` min) → final pass over [Pre-Exam-Refresher.md](./Refreshers/Pre-Exam-Refresher.md).
