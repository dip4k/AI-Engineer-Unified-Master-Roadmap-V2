# How to Use This Curriculum

Welcome to the **AI Engineer Unified Master Roadmap V2**. This curriculum is designed for **senior, lead, staff, and platform software engineers** transitioning into Applied AI Engineering—and preparing for Anthropic's official certifications (`CCDV-F`, `CCDV-P`, and `CCAR-P`).

It is **not** a checklist of tools to memorize or a collection of toy notebooks. Every module teaches the underlying system mechanism first, shows how to implement and test it in **Python 3.12+**, and requires you to analyze failure modes and architectural trade-offs before moving on.

---

## 1. Core Philosophy & Design Principles

1. **Competency Over Calendar:** Suggested pacing is **24–32 weeks at 8–10 hours/week**, but you advance by demonstrating competence—not by skimming pages. Extend any module until you can explain, build, test, and debug its core system pattern without notes.
2. **Master Once, Apply Through Three Lenses:** Every module teaches the foundational concept once, then applies it across three engineering viewpoints:
   - **AI Engineer:** Understand the mechanism (tokenization, retrieval, evaluation, durability) and ship a complete, tested system.
   - **Developer Professional:** Build, instrument, secure, debug, optimize, and operate Claude-powered applications in Python.
   - **Architect Professional:** Frame business constraints, pick deployment surfaces, evaluate cost/latency/risk trade-offs, and justify decisions in writing.
3. **Python 3.12+ Default Stack:** All module study guides, labs, `P0`–`P6` projects, the Capstone, and `CERTIFICATION-PREP/` guides use **Python 3.12+** (`anthropic>=2.14.0,<3`, `claude-agent-sdk`, `mcp[cli]>=2.3.0,<3`, `pydantic`, `langgraph>=1.2.0,<2`, `temporalio>=1.35.0,<2`, `docling>=2.154.0,<3`, `pgvector>=0.4.0,<0.6` with `pgvector>=0.8.7` server, `qdrant-client>=1.17.0,<2`, `ragas>=0.4.0,<0.5`, `ranx`, and Python stdlib `unittest` via `python scripts/verify-labs.py`; `pytest` is optional). Other ecosystems (such as TypeScript or C#/.NET) appear only in brief polyglot trade-off comparisons.
4. **Single Canonical Owner Rule:** Every major concept has one home module (defined in [ROADMAP.md](../ROADMAP.md) §3). Downstream modules link back to that canonical owner rather than repeating theory, adding only task-specific application context.

---

## 2. How the Repository Is Organized

| Path | Purpose | Current Status |
|---|---|---|
| [README.md](../README.md) & [ROADMAP.md](../ROADMAP.md) | Master overview, reconciled `M00`–`M14` syllabus, schedule, and completion gates | Live |
| [CONTRIBUTING.md](../CONTRIBUTING.md) & [CURRICULUM-MANIFEST.yaml](../CURRICULUM-MANIFEST.yaml) | Staged build workflow, 0–5 quality rubric, ownership, and dependency graph | Live |
| `00-LEARNING-GUIDE/` | Orientation, [Prerequisite-Map.md](./Prerequisite-Map.md), [Study-Strategy.md](./Study-Strategy.md), [Progress-Tracker.md](./Progress-Tracker.md), [Lesson-Template.md](./Lesson-Template.md), [Glossary.md](./Glossary.md), and [Resource-Curation-Policy.md](./Resource-Curation-Policy.md) | Complete |
| [00-LEARNING-GUIDE/Prerequisite-Bridge/](./Prerequisite-Bridge/README.md) | `M00` diagnostic readiness check and Python 3.12+ setup | Complete |
| [01-LLM-FOUNDATIONS/](../01-LLM-FOUNDATIONS/README.md) through [14-MODEL-ADAPTATION/](../14-MODEL-ADAPTATION/README.md) | Core, Engineering, Advanced, Multimodal, and Optional Specialization study guides (`M01`–`M14`) | Complete |
| [CERTIFICATION-PREP/README.md](../CERTIFICATION-PREP/README.md) | Multi-provider exam prep hub (`CCDV-F`, `CCDV-P`, `CCAR-P`), blueprint version log, and archived official PDFs | Hub & PDFs Live; Domain Banks `Planned — Stage 5` |
| `PORTFOLIO/` | Incremental `P0`–`P6` project deliverables, ADRs, threat models, and failure demos | `Planned — Stage 6` |
| `CAPSTONE/Enterprise-Insurance-Claims-AI/` | Progressive multi-module production claims-triage system (`M01`–`M13`) | `Planned — Stage 6` |
| `RESEARCH/` | Verified [SOURCE-LEDGER.md](../RESEARCH/SOURCE-LEDGER.md) (`SRC-001`–`SRC-097`, `97` sources) and [CURRICULUM-GAP-AUDIT.md](../RESEARCH/CURRICULUM-GAP-AUDIT.md) | Complete |
| [scripts/](../scripts/validate-curriculum.py) & [GitHub Actions CI](../.github/workflows/curriculum-validation.yml) | Automated link, manifest, placeholder, and Python `unittest` lab validators | Complete |

---

## 3. Learning Tiers: What Is Mandatory vs. Optional

Each module in `M00`–`M14` carries one of four curriculum tiers so you know how deeply to invest:

| Tier | Modules | What It Means for You |
|---|---|---|
| **Diagnostic** | `M00` | Prove baseline readiness across Python, HTTP/APIs, `asyncio`, SQL, Git/Docker/CI, and probability/leakage. Refresh gaps only—do not re-study fundamentals you already use daily. |
| **Core** | `M01`–`M09` | Mandatory for every Applied AI Engineer. Master the mechanics, build the Python implementation, test/eval it, and diagnose realistic failure modes. |
| **Engineering** | `M10`, `M12` | Production economics, serving physics, token-bucket rate limiting, and governed coding-agent SDLC workflows. Required for shipping and operating systems at scale. |
| **Core Awareness + Lab** | `M13` | Multimodal capabilities, vision patch/PDF limits, ASR composition, privacy law (`BIPA` / `GDPR` Art. 9), and extraction evaluation—essential for modern document/voice products without becoming a vision/speech researcher. |
| **Advanced / Optional** | `M11` (Advanced), `M14` (Optional Specialization) | `M11` covers WAL-backed durable execution, Temporal replay, and multi-agent conflict synthesis. `M14` covers fine-tuning (`SFT`/`LoRA`/`DPO`/`GRPO`) and open-weight TCO—take `M14` when your role or TCO math justifies adapting weights instead of prompting/RAG. |

---

## 4. Step-by-Step Learner Quick Start

1. **Verify Your Baseline (`M00`):** Review [Prerequisite-Map.md](./Prerequisite-Map.md) and complete [Prerequisite-Bridge/README.md](./Prerequisite-Bridge/README.md) (`M00`) before jumping into [M01](../01-LLM-FOUNDATIONS/README.md). Confirm you have **Python 3.12+** running locally (`python --version`), a virtual environment (`venv` or `uv`), `pydantic`, and `anthropic>=2.14.0,<3`. All module test suites run with Python stdlib `unittest` via `python scripts/verify-labs.py` (`pytest` is optional).
2. **Initialize Your Tracker:** Copy or maintain [Progress-Tracker.md](./Progress-Tracker.md) as your living study log. Set your target pace (`24` weeks accelerated, `28–32` weeks standard, or `+2–3` weeks with `M14`) using [Study-Strategy.md](./Study-Strategy.md).
3. **Follow the Module Learning Loop:** For each module from `M01` onward:
   - Read Sections 1–4 of the module study guide first to build the mental model and trace the underlying mechanism.
   - Code and run the Python 3.12+ worked example and hands-on exercises (Sections 5 and 9).
   - Deliberately trigger and diagnose the production failure modes (Section 7).
   - Check cloud parity caveats and current SDK notes (Section 8) so you never assume identical behavior across Anthropic API, Amazon Bedrock, Google Vertex AI, and Microsoft Foundry.
   - Complete the Knowledge Check and Scenario Practice (Section 12) **without notes**, and log any mistakes in your **Error Notebook**.
4. **Build the `P0`–`P6` Ladder & Progressive Capstone:** Do not save engineering work for the end. Every 1–2 modules unlock a concrete `P0`–`P6` deliverable and add an incremental layer to `CAPSTONE/Enterprise-Insurance-Claims-AI/` (`Planned — Stage 6`).
5. **Layer Certification Prep After Core Mastery:** Once a module is complete, inspect its mapped objectives in `CERTIFICATION-PREP/` (`Planned — Stage 5`) and verify the active exam blueprint date in [BLUEPRINT-VERSION-LOG.md](../CERTIFICATION-PREP/BLUEPRINT-VERSION-LOG.md) before doing timed practice.

---

## 5. The 7-Point Module Completion Standard

Never mark a module `Completed` in [Progress-Tracker.md](./Progress-Tracker.md) just because you finished reading it. Every module (`M00`–`M14`) requires all seven proofs:

1. **Plain-Language Explanation:** Explain every core mechanism clearly without hiding behind buzzwords.
2. **Clean Implementation:** Write and run the representative Python 3.12+ pattern with typed schemas and explicit error handling.
3. **Automated Verification:** Run unit tests and/or evaluation checks (Python stdlib `unittest` via `python scripts/verify-labs.py`, `ragas`, `ranx`, or golden-set assertions; `pytest` is optional) that pass reproducibly.
4. **Failure Diagnosis:** Reproduce or trace at least one realistic production failure mode from logs, traces, or metrics, and identify the root cause.
5. **Written Justification:** Document why your chosen architecture or parameter choice beats plausible alternatives under concrete constraints.
6. **Closed-Book Check:** Pass the module knowledge check and scenario practice questions without looking up notes.
7. **Portfolio / Capstone Artifact:** Ship the module's project ladder milestone (`P0`–`P6`) or Capstone increment with a `README.md`, diagram, tests, and failure demo.

---

## 6. Key Companion Guides in `00-LEARNING-GUIDE/`

- [Prerequisite-Map.md](./Prerequisite-Map.md) — Diagnostic baseline gates, `M00`–`M14` dependency graph, and `P0`–`P6` / Capstone unlock order.
- [Study-Strategy.md](./Study-Strategy.md) — Weekly schedules (`24`–`32` weeks), effective study habits, spaced-repetition Error Notebook workflow, and exam prep integration.
- [Progress-Tracker.md](./Progress-Tracker.md) — Interactive tracker for `M00`–`M14`, `CCDV-F` / `CCDV-P` / `CCAR-P`, `P0`–`P6` / Capstone, Study Session Log, and Error Notebook.
- [Lesson-Template.md](./Lesson-Template.md) — Canonical 12-section study-guide structure (unifying all 19 Roadmap §8 headings), Python 3.12+ rules, canonical ownership, and the 0–5 quality gate.
- [Glossary.md](./Glossary.md) — Plain-language, mechanism-first definitions of terms across LLMs, RAG, MCP `2026-07-28`, Agents, Evals, Security, SRE, Serving, and Multimodal AI.
- [Resource-Curation-Policy.md](./Resource-Curation-Policy.md) — Source tiers (`T1`–`T3`), metadata schema, version-lock rules, and blueprint immutability standards.
