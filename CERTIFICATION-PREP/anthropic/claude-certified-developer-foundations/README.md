# 🎓 Claude Certified Developer – Foundations (`CCDV-F`) Study Hub

**Active Blueprint:** `Version 1.1` (Effective December 7, 2026) · **Exam Code:** `CCDV-F` · **Authoritative Archive:** [Foundations Exam Guide v1.1 (PDF)](../official-guides/Claude_Certified_Developer_-_Foundations_Exam_Guide_Updated_Dec_7.pdf)

This directory is your complete, Python-first preparation suite for the **Claude Certified Developer – Foundations (`CCDV-F`)** credential. It pairs plain-language domain study guides with runnable Python 3.12+ diagnostics, realistic architecture scenarios, trace/log debugging labs, a 32-item weighted question bank, six timed 35-item mock sprints, and a full-length 70-item / 120-minute simulation (`312` total items).

---

## 1. Exam Logistics at a Glance

| Attribute | Verified Detail (`v1.1`, Effective Dec 7, 2026) |
|---|---|
| **Credential & Code** | Claude Certified Developer – Foundations (`CCDV-F`) |
| **Total Items** | **70 items** (60 scored, 10 unscored pretest items mixed invisibly) |
| **Item Format** | Scenario-based multiple-choice and multiple-response items (each states how many options to select) |
| **Time Limit** | **120 minutes** (~1.7 minutes per item) |
| **Passing Standard** | Scaled score of **720** on a **100–1,000** scale (criterion-referenced) |
| **Fee & Delivery** | **`$125 USD`**; proctored via Pearson VUE (OnVUE online or test center), registered through Anthropic Partner Academy |
| **Validity & Renewal** | **12 months**; free non-proctored on-time renewal assessment on Partner Academy |
| **Retake Policy** | Waiting periods of **14 / 30 / 90 days** after 1st / 2nd / 3rd failed attempt (max 4 attempts in 12 months) |
| **Cancel / Reschedule** | Up to **1 hour** before OnVUE online appointments; up to **48 hours** before test center appointments |
| **Code Profile** | Repository examples use **Python 3.12+** (`anthropic>=2.14.0`, `claude-agent-sdk`, `mcp>=2.3.0`, stdlib `unittest`) |

---

## 2. Recommended Study Path

> 🧭 **Step-by-Step Guide:** Follow [LEARNING-ACTION-PLAN.md](./LEARNING-ACTION-PLAN.md) for a full course content review and exact file-by-file sequence (14-Day Standard Track or 4-Day Weekend Sprint).

Work through the highest-weight domains first (`Domain 2: 20%`, `Domain 1: 17%`, `Domain 6: 15%`, `Domain 5: 12%`—together **64%** of the scored exam), then complete the remaining four domains (`4`, `8`, `3`, `7`), practice diagnostics, and sit the timed mock.

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    BP["1. Exam-Blueprint.md &\nCoverage-Matrix.md"] --> HIGH["2. High-Weight Guides\n(D2 20%, D1 17%,\nD6 15%, D5 12%)"]
    HIGH --> CORE["3. Remaining Guides\n(D4 10%, D8 10%,\nD3 8%, D7 8%)"]
    CORE --> LABS["4. Scenarios.md, Labs &\ncert_diagnostics.py"]
    LABS --> QB["5. Questions.md (32)\n+ Error-Notebook.md"]
    QB --> MOCK["6. Mock-Exam-1..6.md\n+ Pre-Exam-Refresher.md"]
```

---

## 3. Complete Suite Navigation

### Blueprint, Mapping & Tracking
- 🧭 [LEARNING-ACTION-PLAN.md](./LEARNING-ACTION-PLAN.md) — Course content review + exact file-by-file 14-day and 4-day study sequences.
- 🗺️ [Exam-Blueprint.md](./Exam-Blueprint.md) — All 8 domains, exact weights, and all 24 named skills from the `v1.1` official guide.
- 📊 [Coverage-Matrix.md](./Coverage-Matrix.md) — Skill-by-skill mapping to core modules (`M00`–`M14`), domain guides, scenarios, diagnostics, and questions.
- 📓 [Error-Notebook.md](./Error-Notebook.md) — Mistake-tracking template plus 8 pre-populated high-yield `CCDV-F` traps.

### Domain Study Guides (`100%` Blueprint Coverage)
1. 🤖 [D1: Agents and Workflows (17%)](./Domain-Study-Guides/D1-Agents-and-Workflows.md)
2. 🌐 [D2: Applications and Integration (20%)](./Domain-Study-Guides/D2-Applications-and-Integration.md)
3. 💻 [D3: Claude Code (8%)](./Domain-Study-Guides/D3-Claude-Code.md)
4. 🧪 [D4: Eval, Testing, and Debugging (10%)](./Domain-Study-Guides/D4-Eval-Testing-and-Debugging.md)
5. 💰 [D5: Model Selection and Optimization (12%)](./Domain-Study-Guides/D5-Model-Selection-and-Optimization.md)
6. ✍️ [D6: Prompt and Context Engineering (15%)](./Domain-Study-Guides/D6-Prompt-and-Context-Engineering.md)
7. 🔒 [D7: Security and Safety (8%)](./Domain-Study-Guides/D7-Security-and-Safety.md)
8. 🛠️ [D8: Tools and MCP (10%)](./Domain-Study-Guides/D8-Tools-and-MCP.md)

### Practice, Diagnostics & Timed Simulation
- 🎬 [Scenario-Bank/Scenarios.md](./Scenario-Bank/Scenarios.md) — 24 realistic Foundations engineering scenarios (`S01`–`S24`) with constraints, trade-offs, and model solutions, plus **11 cross-domain Deep-Dive Learning Guides** covering all 8 domains and 24 named skills (`D1.1`–`D8.3`):
  1. [Agent Runtime, Cloud Parity & Subagent Isolation](./Scenario-Bank/Agent-Runtime-Isolation-Deep-Dive.md) (`D1.1`–`D1.3`)
  2. [Structured Data Extraction](./Scenario-Bank/Structured-Extraction-Deep-Dive.md) (`D1.1`, `D2.1`, `D4.2`, `D5.1`, `D6.3`)
  3. [SSE Streaming, Error Semantics & Context Compaction](./Scenario-Bank/Streaming-Resilience-Context-Deep-Dive.md) (`D2.1`, `D2.4`, `D6.1`)
  4. [Surface Boundaries, Cloud Parity & Model Lifecycle](./Scenario-Bank/Surface-Parity-Model-Lifecycle-Deep-Dive.md) (`D2.2`, `D2.3`, `D2.4`, `D5.2`)
  5. [Multi-Turn Tool Loops, `stop_reason` & Escalation Handoffs](./Scenario-Bank/Multi-Turn-Tool-Loop-Escalation-Deep-Dive.md) (`D1.1`, `D1.3`, `D2.1`, `D8.1`)
  6. [Claude Code, SDLC Config & Team Extensions](./Scenario-Bank/Claude-Code-SDLC-Deep-Dive.md) (`D2.3`, `D3.1`, `D3.2`)
  7. [Evaluation, LLM-as-Judge & Failure Diagnosis](./Scenario-Bank/Eval-Judge-Diagnosis-Deep-Dive.md) (`D4.1`, `D4.2`, `D5.2`)
  8. [Prompt Caching, Model Tiers & Cost Cliffs](./Scenario-Bank/Prompt-Caching-Cost-Deep-Dive.md) (`D2.1`, `D5.2`, `D5.3`)
  9. [Prompt Revision, Grounding & Full-Context vs. RAG](./Scenario-Bank/Prompt-Grounding-RAG-Deep-Dive.md) (`D2.2`, `D6.2`, `D6.4`)
  10. [Indirect Prompt Injection, Hooks & Credential Security](./Scenario-Bank/Security-Hooks-Isolation-Deep-Dive.md) (`D1.2`, `D7.1`–`D7.3`, `D8.1`)
  11. [Tools, MCP Servers & Capability Selection](./Scenario-Bank/Tools-MCP-Capability-Deep-Dive.md) (`D8.1`–`D8.3`)
- 🔬 [Artifact-Diagnostics/Diagnostics.md](./Artifact-Diagnostics/Diagnostics.md) — 12 log, trace, config, and Python-code debugging cases with root causes and rejected alternatives.
- ⚡ [Cheat-Sheets/Quick-Reference.md](./Cheat-Sheets/Quick-Reference.md) — 1-page API, CLI, caching-floor, and schema syntax reference.
- 🎯 [Cheat-Sheets/Exam-Distractors-and-Lookalikes.md](./Cheat-Sheets/Exam-Distractors-and-Lookalikes.md) — Canonical look-alike pairs, incompatible-parameter / HTTP error matrix, and red-flag distractor elimination.
- 📖 [Refreshers/CCDV-F-Complete-Exam-Refresher.md](./Refreshers/CCDV-F-Complete-Exam-Refresher.md) — Complete study refresher with code/schema patterns, pacing, and 50/50 tie-breakers ([Printable HTML](./Refreshers/CCDV-F-Pre-Exam-Refresher-Printable.html) · [Printable PDF](./Refreshers/CCDV-F-Pre-Exam-Refresher-Printable.pdf)).
- 🚀 [Refreshers/Pre-Exam-Refresher.md](./Refreshers/Pre-Exam-Refresher.md) — 15-minute exam-day rapid drill (10-second rules, flashcards, pacing cues, and teach-back prompts).
- ❓ [Question-Bank/Questions.md](./Question-Bank/Questions.md) — 32 weighted, scenario-driven items with full A/B/C/D rationales.
- **Mock Exams (`6` 35-Item Timed Sprints + `1` Full-Length 70-Item Simulation):** [Mock Exam 1](./Mock-Exams/Mock-Exam-1.md) · [Mock Exam 2](./Mock-Exams/Mock-Exam-2.md) · [Mock Exam 3](./Mock-Exams/Mock-Exam-3.md) · [Mock Exam 4](./Mock-Exams/Mock-Exam-4.md) · [Mock Exam 5](./Mock-Exams/Mock-Exam-5.md) · [Mock Exam 6](./Mock-Exams/Mock-Exam-6.md) · [Mock Exam 7 — Full-Length (70 Items / 120 Min)](./Mock-Exams/Mock-Exam-7-Full-Length.md) — Includes `score_mock_exam()` scoring and full A/B/C/D rationales.

### Runnable Python 3.12+ Diagnostics, Agent Patterns & Practice Notebooks
- 🤖 [Agent-Patterns/README.md](./Agent-Patterns/README.md) — Runnable Python 3.12+ implementations of all **10 exam-tested agent types, workflow patterns, and safety architectures** ([`workflow_patterns.py`](./Agent-Patterns/workflow_patterns.py), [`autonomous_and_guarded_agents.py`](./Agent-Patterns/autonomous_and_guarded_agents.py), and 10 `unittest` cases in [`tests/test_agent_patterns.py`](./tests/test_agent_patterns.py)).
- 📓 [Notebooks/README.md](./Notebooks/README.md) — 8 domain-aligned Jupyter practice notebooks (`D1`–`D8`) with GitHub rendering, exam-term highlights, Offline Simulation Mode, and reloadable `.env` Live API Mode.
- 🏗️ [Capstone/README.md](./Capstone/README.md) — Integrated 8-domain **Enterprise AI Document and Workflow Assistant** (`assistant.py`, `mcp_docs_server.py`, and 7 `unittest` verification cases in `test_capstone.py`).
- 🧩 [cert_diagnostics.py](./cert_diagnostics.py) — Stdlib diagnostic tools for SSE stream parsing, layered cache-breakpoint validation, capability mechanism selection, adaptive thinking/prefill guards, and mock exam scoring.
- 🧪 [tests/test_cert_diagnostics.py](./tests/test_cert_diagnostics.py) — 23 `unittest` cases across `test_cert_diagnostics.py` (13) and `test_agent_patterns.py` (10) (`python -m unittest discover -s tests -t . -v`).
