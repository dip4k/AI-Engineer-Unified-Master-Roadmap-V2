# AI Engineer Unified Master Roadmap — V2

A complete, senior-engineer-level Applied AI Engineering curriculum and certification preparation repository built in **Python 3.12+**.

> **Current Repository Stage:** `stage_4_complete` (`curriculum_locked: true` in [CURRICULUM-MANIFEST.yaml](./CURRICULUM-MANIFEST.yaml)). Authoritative research (`97` curated sources, `SRC-001`–`SRC-097`), gap reconciliation, official exam PDF archiving, Stage 3 scaffolding/validators, and **all 15 curriculum modules (`M00`–`M14`) across Stage 4 Batches 1–6** are complete. Next up: Stage 5 (`CERTIFICATION-PREP/` for `CCDV-F`, `CCDV-P`, `CCAR-P`).

---

## Who This Is For & How It Teaches

- **Audience:** Senior Software Engineers, Lead/Staff Engineers, Platform/Backend Engineers, and Solution Architects transitioning into Applied AI Engineering.
- **Teaching Approach:** Plain, direct engineering language—mechanisms before jargon, concrete failure modes over hype, and explicit architecture trade-offs.
- **Default Stack:** **Python 3.12+** across all 15 modules (`M00`–`M14`), labs, the `P0`–`P6` project ladder, the progressive Capstone, and all `CERTIFICATION-PREP/` guides, SDK examples, and artifact diagnostics. Other ecosystems (such as TypeScript or C#/.NET) appear only briefly where polyglot enterprise integration trade-offs matter.
- **Three Applied Lenses:**
  1. **AI Engineer:** Understand core mechanics and ship complete, evaluated systems.
  2. **Developer Professional:** Build, test, secure, instrument, debug, optimize, and operate Claude-powered production applications.
  3. **Architect Professional:** Frame business constraints, select deployment surfaces, manage governance and risk, and justify system trade-offs.

---

## Quick Start for Learners

1. **Read the Orientation Guide:** Start with [00-LEARNING-GUIDE/How-to-Use-This-Curriculum.md](./00-LEARNING-GUIDE/How-to-Use-This-Curriculum.md) to understand the 7-point completion standard, weekly study loop, and [ROADMAP.md](./ROADMAP.md) pacing (`24–32` weeks).
2. **Prepare Your Python 3.12+ Environment:** Ensure Python 3.12+ (`venv`/`uv`, `pydantic`, `anthropic>=2.14.0,<3`) is available locally. All module test suites run with Python's standard library `unittest` via `python scripts/verify-labs.py` (`pytest` is optional, not required).
3. **Pass the Diagnostic Gate (`M00`):** Complete [00-LEARNING-GUIDE/Prerequisite-Bridge/README.md](./00-LEARNING-GUIDE/Prerequisite-Bridge/README.md) (`M00`) to verify baseline Python, HTTP, `asyncio`, SQL, Git/Docker, and ML metric readiness—refreshing only genuine gaps.
4. **Begin Core Study (`M01`):** Move directly into [01-LLM-FOUNDATIONS/README.md](./01-LLM-FOUNDATIONS/README.md) (`M01`) and track your progress in [00-LEARNING-GUIDE/Progress-Tracker.md](./00-LEARNING-GUIDE/Progress-Tracker.md).

---

## Curriculum Structure (`M00`–`M14`, Projects & Capstone)

Each module has **one canonical owner** for its core topics; downstream modules cross-link rather than duplicating explanations. Directories marked `Planned` will be populated during their scheduled build stage.

### End-to-End Learning Path (`M00`–`M14` -> `P0`–`P6` -> Capstone)

```mermaid
---
config:
  fontFamily: "Arial, sans-serif"
  flowchart:
    htmlLabels: false
    padding: 16
---
flowchart TD
    M00["M00: Diagnostic Gate"] --> M12["M01-M02:\nFoundations & Prompts"]
    M12 --> P0["P0: API Playground"]
    M12 --> M03["M03: Context & Memory"]
    M03 --> P1["P1: Structured Assistant"]
    M03 --> M04["M04: Data,\nSearch & RAG"]
    M04 --> P2["P2: Tenant-Aware RAG"]
    M04 --> M56["M05-M06:\nTools, MCP & Agents"]
    M56 --> P3["P3: Tool-Using\nWorkflow"]
    M56 --> M78["M07-M08:\nEvals & AI Security"]
    M78 --> P4["P4: Quality &\nSecurity Gate"]
    M78 --> M910["M09-M10:\nSRE & Cost/Scale"]
    M910 --> P5["P5: Production\nAI Service"]
    M910 --> M1112["M11-M12: Durability\n& Coding Fleets"]
    M1112 --> P6["P6: Durable &\nCoding Agents"]
    M1112 --> M13["M13: Multimodal\nClaims Intake"]
    M13 --> CAP["Capstone: Enterprise\nInsurance Claims AI"]
    M910 -.->|"Optional\n(+2-3 wks)"| M14["M14: Model Adaptation\n& Fine-Tuning"]

    P0 -.->|"Gateway & Schemas"| CAP
    P2 -.->|"Policy RAG & ACLs"| CAP
    P3 -.->|"MCP & HITL Triage"| CAP
    P4 -.->|"Eval & Security\nGates"| CAP
    P5 -.->|"OTel, SLOs &\nBudgets"| CAP
    P6 -.->|"WAL Replay & SDLC"| CAP
```

| ID | Module | Tier | Target Path & Status |
|---|---|---|---|
| `M00` | Prerequisite Bridge & AI Engineering Setup | Diagnostic | [00-LEARNING-GUIDE/Prerequisite-Bridge/](./00-LEARNING-GUIDE/Prerequisite-Bridge/README.md) (`Complete`) |
| `M01` | AI/ML Literacy + LLM Foundations, Model Behavior & Inference | Core | [01-LLM-FOUNDATIONS/](./01-LLM-FOUNDATIONS/README.md) (`Complete`) |
| `M02` | Prompt Engineering, Structured Outputs & Prompt Testing | Core | [02-PROMPT-ENGINEERING/](./02-PROMPT-ENGINEERING/README.md) (`Complete`) |
| `M03` | Context Engineering, Context Assembly, State & Memory | Core | [03-CONTEXT-ENGINEERING/](./03-CONTEXT-ENGINEERING/README.md) (`Complete`) |
| `M04` | Data Engineering for AI, Embeddings, Search, RAG & Knowledge Systems | Core | [04-RAG-AND-KNOWLEDGE-SYSTEMS/](./04-RAG-AND-KNOWLEDGE-SYSTEMS/README.md) (`Complete`) |
| `M05` | AI Application Architecture, APIs, Tool Calling, Integrations & MCP | Core | [05-TOOLS-API-AND-MCP/](./05-TOOLS-API-AND-MCP/README.md) (`Complete`) |
| `M06` | AI Workflows, Agents & Orchestration | Core | [06-AGENTS-AND-ORCHESTRATION/](./06-AGENTS-AND-ORCHESTRATION/README.md) (`Complete`) |
| `M07` | Evaluation, Testing & AI Quality Engineering | Core | [07-EVALUATION-ENGINEERING/](./07-EVALUATION-ENGINEERING/README.md) (`Complete`) |
| `M08` | AI Security, Safety, Privacy & Governance | Core | [08-AI-SECURITY-AND-GOVERNANCE/](./08-AI-SECURITY-AND-GOVERNANCE/README.md) (`Complete`) |
| `M09` | Observability, Reliability, SRE & Incident Response | Core | [09-OBSERVABILITY-AND-SRE/](./09-OBSERVABILITY-AND-SRE/README.md) (`Complete`) |
| `M10` | Cost, Latency, Performance, Model Serving & Scaling | Engineering | [10-COST-LATENCY-AND-SCALE/](./10-COST-LATENCY-AND-SCALE/README.md) (`Complete`) |
| `M11` | Advanced Agents, Durable Execution, Memory & Multi-Agent Systems | Advanced | [11-ADVANCED-AGENTS-AND-DURABILITY/](./11-ADVANCED-AGENTS-AND-DURABILITY/README.md) (`Complete`) |
| `M12` | Coding Agents, AI-Assisted SDLC & Agent Fleets | Engineering / Advanced | [12-CODING-AGENTS-AND-AI-SDLC/](./12-CODING-AGENTS-AND-AI-SDLC/README.md) (`Complete`) |
| `M13` | Multimodal AI Applications | Core awareness + lab | [13-MULTIMODAL-AI/](./13-MULTIMODAL-AI/README.md) (`Complete`) |
| `M14` | Model Adaptation, Fine-Tuning & Open-Weight Models | Optional specialization | [14-MODEL-ADAPTATION/](./14-MODEL-ADAPTATION/README.md) (`Complete`) |

### Supporting & Applied Tracks

- **Learning Framework:** [00-LEARNING-GUIDE/](./00-LEARNING-GUIDE/How-to-Use-This-Curriculum.md) (`Complete`) — Study strategy, prerequisite map, Adaptive Module Guide & Fluency Contract (6 Core Building Blocks), progress tracker, glossary, and resource curation policy.
- **Validation & CI:** [scripts/](./scripts/validate-curriculum.py) and [GitHub Actions CI](./.github/workflows/curriculum-validation.yml) (`Complete`) — Link checker, manifest integrity validator, placeholder scanner, and Python `unittest` lab verification (`python scripts/verify-labs.py`).
- **Progressive Capstone:** `CAPSTONE/Enterprise-Insurance-Claims-AI/` (`Planned — Stage 6`) — End-to-end Python 3.12+ claims-triage AI system evolved incrementally from `M01` through `M13`.
- **Portfolio Evidence:** `PORTFOLIO/` (`Planned — Stage 6`) — Architecture Decision Records (ADRs), production case studies, performance benchmarks, and security reviews generated across `P0`–`P6`.

---

## Frontier AI Engineering Resources (Top Labs & Official Guides)

All primary external references are tracked, dated, and tiered (`T1`–`T3`) in [RESEARCH/SOURCE-LEDGER.md](./RESEARCH/SOURCE-LEDGER.md) per [Resource-Curation-Policy.md](./00-LEARNING-GUIDE/Resource-Curation-Policy.md).

| Organization | Resource | Focus | Ledger ID |
|---|---|---|---|
| **Anthropic** | [Anthropic Engineering Blog](https://anthropic.com/engineering) | Agentic loops, context engineering, AI-resistant evals, and production architecture | `SRC-070` |
| **Anthropic** | [Claude Platform Documentation](https://platform.claude.com/docs/en) | Official Claude API, Python SDK (`anthropic`), prompt caching, context editing, Citations, and Managed Agents | `SRC-001`–`SRC-018` |
| **Anthropic** | [Claude Academy](https://academy.claude.com) | Free official courses on applied Claude workflows, Claude Code, and MCP | `SRC-071` |
| **OpenAI** | [OpenAI Cookbook](https://developers.openai.com/cookbook) | Production Python recipes for agents, evals, guardrails, multimodal pipelines, and optimization | `SRC-072` |
| **OpenAI** | [OpenAI Platform Docs](https://platform.openai.com/docs) & [OpenAI Research](https://openai.com/research) | API specs, prompt engineering, Agents API, and frontier model research | `SRC-073`, `SRC-074` |
| **Google / DeepMind** | [Gemini API Docs](https://ai.google.dev/gemini-api/docs) & [Vertex AI GenAI Docs](https://cloud.google.com/vertex-ai/generative-ai/docs) | `google-genai` SDK, multimodal prompting, grounding, RAG, and enterprise GCP deployment | `SRC-075`, `SRC-076` |
| **Google DeepMind** | [Google DeepMind Research](https://deepmind.google/research/) | Foundational AI research publications and frontier model architectures | `SRC-076` |
| **Meta AI** | [Meta Llama Docs](https://www.llama.com/docs) & [Meta AI Research](https://research.meta.ai/) | Open-weights Llama 3.x/4 engineering, prompt formatting, quantization, and fine-tuning | `SRC-077` |
| **Microsoft** | [GraphRAG Docs](https://microsoft.github.io/graphrag/) & [Azure AI Architecture Center](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/) | GraphRAG / LazyGraphRAG, Well-Architected AI workloads, GenAIOps, and Foundry patterns | `SRC-044`, `SRC-078` |

---

## Certification Preparation (`CERTIFICATION-PREP/`)

Certification materials use a semantic multi-provider layout (`CERTIFICATION-PREP/<provider>/<cert-slug>/`) documented in [CERTIFICATION-PREP/README.md](./CERTIFICATION-PREP/README.md). Future provider directories (`openai/`, `gemini/`, `github-copilot/`) follow the same convention.

All Anthropic exam guide PDFs are archived locally and verified in [CERTIFICATION-PREP/anthropic/official-guides/README.md](./CERTIFICATION-PREP/anthropic/official-guides/README.md), with exact blueprint dates and version deltas tracked in [CERTIFICATION-PREP/BLUEPRINT-VERSION-LOG.md](./CERTIFICATION-PREP/BLUEPRINT-VERSION-LOG.md).

| Code | Certification | Primary Blueprint | Study Directory & Status |
|---|---|---|---|
| `CCDV-F` | Claude Certified Developer – Foundations | `v1.1` (Effective 7 Dec 2026; 70 items, 120 min, 720 pass, `$125 USD`; `v1.0` pre-Dec-7 delta preserved) | `CERTIFICATION-PREP/anthropic/claude-certified-developer-foundations/` (`Planned — Stage 5`) |
| `CCDV-P` | Claude Certified Developer – Professional | `v1.0` (Effective Nov 2026; 70 items, 120 min, 720 pass, `$175 USD`, 8 domains) | `CERTIFICATION-PREP/anthropic/claude-certified-developer-professional/` (`Planned — Stage 5`) |
| `CCAR-P` | Claude Certified Architect – Professional | `v1.1` (Effective 7 Dec 2026; 70 items, 120 min, 720 pass, `$175 USD`; Nov 2026 63-item delta preserved) | `CERTIFICATION-PREP/anthropic/claude-certified-architect-professional/` (`Planned — Stage 5`) |

> **Exam Delivery Note:** All three Anthropic exams route through Anthropic Partner Academy (Claude Partner Network corporate email required) and Pearson VUE (`home.pearsonvue.com/anthropic`). Always confirm the active exam guide effective on your exam date before scheduling.

---

## Contributor & Repository Governance

For contributors, reviewers, and AI coding agents maintaining this repository:

### Core Documentation (Live)

| File | Purpose |
|---|---|
| [ROADMAP.md](./ROADMAP.md) | Reconciled V2 syllabus (`M00`–`M14`), 24–32 week pacing, `P0`–`P6` project ladder, Capstone evolution, and `CCDV-F` / `CCDV-P` / `CCAR-P` alignment |
| [CONTRIBUTING.md](./CONTRIBUTING.md) | Staged workflow (Stages 0–8), single-writer ownership, 0–5 quality rubric thresholds, Python conventions, and validation gates |
| [CHANGELOG.md](./CHANGELOG.md) | Versioned milestone history, scope-lock decisions, and blueprint updates |
| [CURRICULUM-MANIFEST.yaml](./CURRICULUM-MANIFEST.yaml) | Machine-readable status, file ownership, module dependencies, source IDs, and review gates |
| [WORKLOG.md](./WORKLOG.md) | Durable stage checkpoints, policy updates, and verification records |

### Authoritative Blueprints & Research (Live)

| File | Purpose |
|---|---|
| [AI_Engineer_Unified_Master_Roadmap_V2.md](./AI_Engineer_Unified_Master_Roadmap_V2.md) | Canonical V2 syllabus, project ladder, and completion criteria |
| [Antigravity_Claude_Master_Curriculum_Generation_Instructions_V2.md](./Antigravity_Claude_Master_Curriculum_Generation_Instructions_V2.md) | Staged generation workflow, 12-section study-guide spec, and 0–5 quality rubric |
| [RESEARCH/BASELINE-AUDIT.md](./RESEARCH/BASELINE-AUDIT.md) | Stage 0 repository inventory and initial structural audit |
| [RESEARCH/SOURCE-LEDGER.md](./RESEARCH/SOURCE-LEDGER.md) | Verified source ledger (`SRC-001`–`SRC-097`) with version applicability and source tiers |
| [RESEARCH/CURRICULUM-GAP-AUDIT.md](./RESEARCH/CURRICULUM-GAP-AUDIT.md) | Stage 2 reconciliation of V2 syllabus drift, Python stack lock, and module ownership boundaries |

### Agent Entry Points (Live)

| File | Environment |
|---|---|
| [AGENTS.md](./AGENTS.md) | Shared operating contract for all contributors and AI coding agents |
| [GEMINI.md](./GEMINI.md) | Antigravity / Gemini entry point and workspace skill reference |
| [CLAUDE.md](./CLAUDE.md) | Claude Code entry point and scoped subagent summary |
