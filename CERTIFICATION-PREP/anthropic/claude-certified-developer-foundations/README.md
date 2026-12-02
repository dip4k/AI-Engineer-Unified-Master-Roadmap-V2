# 🎓 Claude Certified Developer – Foundations (`CCDV-F`) Study Hub

**Active Blueprint:** `Version 1.1` (Effective December 7, 2026) · **Exam Code:** `CCDV-F` · **Authoritative Archive:** [Foundations Exam Guide v1.1 (PDF)](../official-guides/Claude_Certified_Developer_-_Foundations_Exam_Guide_Updated_Dec_7.pdf)

This directory is your complete, Python-first preparation suite for the **Claude Certified Developer – Foundations (`CCDV-F`)** credential. It pairs plain-language domain study guides with runnable Python 3.12+ diagnostics, realistic architecture scenarios, trace/log debugging labs, a 32-item weighted question bank, and six timed 35-item mock exams.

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
- 🎬 [Scenario-Bank/Scenarios.md](./Scenario-Bank/Scenarios.md) — 22 realistic Foundations engineering scenarios with constraints, trade-offs, and model solutions.
- 🔬 [Artifact-Diagnostics/Diagnostics.md](./Artifact-Diagnostics/Diagnostics.md) — 12 log, trace, config, and Python-code debugging cases with root causes and rejected alternatives.
- ⚡ [Cheat-Sheets/Quick-Reference.md](./Cheat-Sheets/Quick-Reference.md) — Printable 1-page reference for Messages API, streaming, caching floors, `MCPServer`, and Claude Code.
- 🚀 [Refreshers/Pre-Exam-Refresher.md](./Refreshers/Pre-Exam-Refresher.md) — 15–30 minute final review checklist and rapid-fire flashcards.
- ❓ [Question-Bank/Questions.md](./Question-Bank/Questions.md) — 32 weighted, scenario-driven items with full A/B/C/D rationales.
- **Mock Exams (`6` Full 35-Item Timed Simulations):** [Mock Exam 1](./Mock-Exams/Mock-Exam-1.md) · [Mock Exam 2](./Mock-Exams/Mock-Exam-2.md) · [Mock Exam 3](./Mock-Exams/Mock-Exam-3.md) · [Mock Exam 4](./Mock-Exams/Mock-Exam-4.md) · [Mock Exam 5](./Mock-Exams/Mock-Exam-5.md) · [Mock Exam 6](./Mock-Exams/Mock-Exam-6.md) — Each 60-minute weighted simulation includes `score_mock_exam()` scoring and full A/B/C/D rationales.

### Runnable Python 3.12+ Diagnostics & Practice Notebooks
- 📓 [Notebooks/README.md](./Notebooks/README.md) — 8 domain-aligned Jupyter practice notebooks (`D1`–`D8`) with GitHub rendering, exam-term highlights, Offline Simulation Mode, and reloadable `.env` Live API Mode.
- 🏗️ [Capstone/README.md](./Capstone/README.md) — Integrated 8-domain **Enterprise AI Document and Workflow Assistant** (`assistant.py`, `mcp_docs_server.py`, and 7 `unittest` verification cases in `test_capstone.py`).
- 🧩 [cert_diagnostics.py](./cert_diagnostics.py) — Stdlib diagnostic tools for SSE stream parsing, layered cache-breakpoint validation, capability mechanism selection, adaptive thinking/prefill guards, and mock exam scoring.
- 🧪 [tests/test_cert_diagnostics.py](./tests/test_cert_diagnostics.py) — 13 `unittest` verification cases (`python -m unittest discover -s tests -t . -v`).
