# AI Engineer Unified Master Roadmap — V2 Curriculum Map

This document is the reconciled learning blueprint for the **AI Engineer Unified Master Roadmap V2**. It resolves internal syllabus gaps identified during Stage 2 synthesis ([RESEARCH/CURRICULUM-GAP-AUDIT.md](./RESEARCH/CURRICULUM-GAP-AUDIT.md)), locks **Python 3.12+** as the default stack across every deliverable, and aligns the full 15-module sequence (`M00`–`M14`) with the `P0`–`P6` project ladder, the progressive Capstone, and Anthropic's three developer/architect certifications (`CCDV-F`, `CCDV-P`, `CCAR-P`).

For canonical source authority, see [AI_Engineer_Unified_Master_Roadmap_V2.md](./AI_Engineer_Unified_Master_Roadmap_V2.md) and [CURRICULUM-MANIFEST.yaml](./CURRICULUM-MANIFEST.yaml).

---

## 1. Curriculum Principles & Default Python Stack

1. **Master Concepts Once, Apply Through Three Lenses:** Every module teaches the underlying mechanism first, then applies it from the **AI Engineer**, **Developer Professional**, and **Architect Professional** viewpoints.
2. **Python 3.12+ Default Across the Repository:** All module code, labs, `P0`–`P6` projects, the Capstone, and `CERTIFICATION-PREP/` artifacts standardize on **Python 3.12+**. Core locked ecosystem packages:
   - **Anthropic & Agents:** `anthropic>=2.14.0,<3`, `claude-agent-sdk`, `mcp[cli]>=2.3.0,<3` (`MCPServer` v2 API), `langgraph>=1.2.0,<2`, `temporalio>=1.35.0,<2`
   - **Data, Retrieval & Validation:** `pydantic`, `docling>=2.154.0,<3`, `pgvector>=0.4.0,<0.6` (with `pgvector>=0.8.7` server `hnsw.iterative_scan`), `qdrant-client>=1.17.0,<2`, `ragas>=0.4.0,<0.5`, `ranx`
   - **Observability & Testing:** `opentelemetry-instrumentation-genai-anthropic` (used carefully alongside `anthropic>=2.0` native OTel tracing to avoid duplicate spans), Python stdlib `unittest` (run via `python scripts/verify-labs.py`; `pytest` is optional, not required)
   - *Polyglot Note:* TypeScript or C#/.NET are referenced only briefly when comparing enterprise integration trade-offs.
3. **Competency Over Calendar:** Suggested pacing is **24–32 weeks at 8–10 hours/week**, extended whenever diagnostic checks or labs require deeper mastery.
4. **Single Canonical Owner Rule:** Each cross-cutting concept has one primary home module; downstream modules link to the canonical explanation and add only task-specific application context.

---

## 2. Complete 15-Module Sequence (`M00`–`M14`)

This sequence reconciles the V2 overview (`M01`–`M12`) with the V2 additions (`M00`, `M13`, `M14`) so every module is tracked, dependency-ordered, and assigned a clear deliverable.

| ID | Module | Tier | Batch | Dependencies | Primary Deliverable | Target Directory & Status |
|---|---|---|---|---|---|---|
| `M00` | Prerequisite Bridge & AI Engineering Setup | Diagnostic | Batch 1 | None | Diagnostic skills-gap report + verified Python 3.12+ environment | [00-LEARNING-GUIDE/Prerequisite-Bridge/](./00-LEARNING-GUIDE/Prerequisite-Bridge/README.md) (`Complete`) |
| `M01` | AI/ML Literacy + LLM Foundations, Model Behavior & Inference | Core | Batch 1 | `M00` | Classical ML vs. LLM triage memo + model benchmark report | [01-LLM-FOUNDATIONS/](./01-LLM-FOUNDATIONS/README.md) (`Complete`) |
| `M02` | Prompt Engineering, Structured Outputs & Prompt Testing | Core | Batch 1 | `M01` | Versioned prompt templates, Pydantic schemas, and prompt test suite | [02-PROMPT-ENGINEERING/](./02-PROMPT-ENGINEERING/README.md) (`Complete`) |
| `M03` | Context Engineering, Context Assembly, State & Memory | Core | Batch 2 | `M01`, `M02` | Context budgeter, prompt-cache layout, and state/memory service | [03-CONTEXT-ENGINEERING/](./03-CONTEXT-ENGINEERING/README.md) (`Complete`) |
| `M04` | Data Engineering for AI, Embeddings, Search, RAG & Knowledge Systems | Core | Batch 2 | `M01`, `M03` | Reproducible ingestion pipeline + tenant-aware hybrid RAG with citations | [04-RAG-AND-KNOWLEDGE-SYSTEMS/](./04-RAG-AND-KNOWLEDGE-SYSTEMS/README.md) (`Complete`) |
| `M05` | AI Application Architecture, APIs, Tool Calling, Integrations & MCP | Core | Batch 3 | `M02`, `M03` | Streaming/async API boundary + secure `MCPServer` gateway | [05-TOOLS-API-AND-MCP/](./05-TOOLS-API-AND-MCP/README.md) (`Complete`) |
| `M06` | AI Workflows, Agents & Orchestration | Core | Batch 3 | `M03`, `M04`, `M05` | Bounded workflow/single-agent state machine with human approvals | [06-AGENTS-AND-ORCHESTRATION/](./06-AGENTS-AND-ORCHESTRATION/README.md) (`Complete`) |
| `M07` | Evaluation, Testing & AI Quality Engineering | Core | Batch 4 | `M02`, `M04`, `M06` | Evaluation harness (`pass@k`/`pass^k`, `ragas 0.4.x`, `ranx`) + CI release gate | [07-EVALUATION-ENGINEERING/](./07-EVALUATION-ENGINEERING/README.md) (`Complete`) |
| `M08` | AI Security, Safety, Privacy & Governance | Core | Batch 4 | `M04`, `M05`, `M06` | Threat model, Dual-LLM quarantine, ABAC, and adversarial test suite | [08-AI-SECURITY-AND-GOVERNANCE/](./08-AI-SECURITY-AND-GOVERNANCE/README.md) (`Complete`) |
| `M09` | Observability, Reliability, SRE & Incident Response | Core | Batch 4 | `M05`, `M06`, `M07`, `M08` | OpenTelemetry GenAI traces, burn-rate SLO alerts, and incident runbook | [09-OBSERVABILITY-AND-SRE/](./09-OBSERVABILITY-AND-SRE/README.md) (`Complete`) |
| `M10` | Cost, Latency, Performance, Model Serving & Scaling | Engineering | Batch 5 | `M01`, `M04`, `M06`, `M09` | Cost/latency benchmark, token-bucket rate limiter, and serving trade-off memo | [10-COST-LATENCY-AND-SCALE/](./10-COST-LATENCY-AND-SCALE/README.md) (`Complete`) |
| `M11` | Advanced Agents, Durable Execution, Memory & Multi-Agent Systems | Advanced | Batch 5 | `M06`, `M08`, `M09`, `M10` | WAL-backed / Temporal durable multi-agent workflow with crash recovery | [11-ADVANCED-AGENTS-AND-DURABILITY/](./11-ADVANCED-AGENTS-AND-DURABILITY/README.md) (`Complete`) |
| `M12` | Coding Agents, AI-Assisted SDLC & Agent Fleets | Engineering / Advanced | Batch 5 | `M05`, `M06`, `M07`, `M08` | Governed coding-agent workflow (hooks, `SKILL.md`, `--worktree`, headless CI) | [12-CODING-AGENTS-AND-AI-SDLC/](./12-CODING-AGENTS-AND-AI-SDLC/README.md) (`Complete`) |
| `M13` | Multimodal AI Applications | Core awareness + lab | Batch 6 | `M01`, `M02`, `M04`, `M05`, `M07` | Mixed PDF/image claims intake + ASR composition pipeline & modality evals | [13-MULTIMODAL-AI/](./13-MULTIMODAL-AI/README.md) (`Complete`) |
| `M14` | Model Adaptation, Fine-Tuning & Open-Weight Models | Optional specialization | Batch 6 | `M01`, `M04`, `M07`, `M10` | Prompt vs. RAG vs. LoRA/SFT decision experiment and TCO evaluation | [14-MODEL-ADAPTATION/](./14-MODEL-ADAPTATION/README.md) (`Complete`) |

---

## 3. Canonical Module Ownership Boundaries

To eliminate cross-module drift and repetition, each major engineering topic has one canonical owner:

- **`M00`:** Diagnostic readiness across Python 3.12+, REST/JSON, bounded `asyncio`, SQL, Git/Docker/CI, and basic probability/leakage vocabulary.
- **`M01`:** Supervised/unsupervised ML baselines, train/val/test splits and leakage, tokenization, prefill vs. decode, KV-cache physics, Claude 5.x/4.x lifecycle, and adaptive thinking + `effort`.
- **`M02`:** Instruction hierarchy, XML delimiters, `output_config.format` (and Python `.parse(output_format=...)`), strict schema validation, and deterministic prompt testing.
- **`M03`:** Attention budget, context rot, CoALA memory taxonomy, `memory_20250818`, prompt caching tiers (`512` / `1,024` / `2,048` / `4,096` token minimums), and context editing/compaction (`compact-2026-01-12` vs. `compact-2026-09-04`).
- **`M04`:** Ingestion lifecycle (`docling`), chunking (`HybridChunker`), BM25 baseline + Reciprocal Rank Fusion (`RRF`, rank-based merging of lexical and vector search results), filterable Hierarchical Navigable Small World (`HNSW`, graph-based approximate nearest-neighbor vector index via `pgvector` `iterative_scan`, `qdrant` `Prefetch`, or `ACORN-1`), tenant Access Control Lists (`ACL`s, per-tenant permission filters enforced before retrieval), Change Data Capture (`CDC`, incremental streaming of source updates into search indexes) sync + GDPR tombstones, Citations API, and GraphRAG vs. LazyGraphRAG.
- **`M05`:** SSE streaming lifecycle, async `202` job patterns, LUI uncertainty UX, application-level idempotency, MCP `2026-07-28` (`MCPServer`, OAuth 2.1, stateless discovery), `tool_search`, and cloud-provider API parity boundaries.
- **`M06`:** Deterministic workflows vs. bounded single-agent loops, state machines, HITL `interrupt()`/`Command`, and choosing `claude-agent-sdk` vs. Claude Managed Agents vs. `langgraph`.
- **`M07`:** Error analysis, `pass@k` vs. `pass^k`, RAG Triad / `ragas 0.4.x` / `ranx`, LLM-as-judge calibration (Cohen's kappa), canary GUIDs, and CI release gates.
- **`M08`:** AI threat modeling, OWASP LLM Top 10 (2026), OWASP Agentic (`ASI01–10`), OWASP MCP (`MCP01–10`), Dual-LLM quarantine, ABAC, tool hash pinning, ZDR/EFS retention caveats, NIST AI 600-1, and EU AI Act `2026/1744`.
- **`M09`:** OpenTelemetry `semantic-conventions-genai v0.1.0` (including the `anthropic>=2.0` duplicate-span trap), `429` spend-cap vs. quota vs. mid-stream SSE `529` error handling, multi-window burn-rate SLOs, collector PII redaction, and incident runbooks.
- **`M10`:** TTFT/TPOT economics, prompt cache + Batch API cost stacking, token-bucket reservation + settlement, model routing (FrugalGPT/RouteLLM), semantic cache risks, and vLLM/PagedAttention serving architecture.
- **`M11`:** Write-Ahead Log (WAL) before side effect, deterministic event-sourced replay (`temporalio`), compensating Sagas, and multi-agent context isolation + conflict synthesis.
- **`M12`:** Spec-driven AI SDLC, Claude Code settings precedence, 6 permission modes, Hooks (exit code 2), `SKILL.md`, `--worktree` isolation, headless `-p` automation, and Experimental Agent Teams governance.
- **`M13`:** Vision `28x28` patch math and PDF page/size limits, provider multimodal asymmetry (no native Claude audio/video files), Deepgram `Nova-3` vs. `Flux`, Gemini silent diarization truncation, BIPA/GDPR Art. 9 biometrics, hidden PDF injection defense, and extraction/speech metrics: Average Normalized Levenshtein Similarity (`ANLS*`, fuzzy string-matching accuracy for document fields), Tree-Edit-Distance-based Similarity (`TEDS`, structural accuracy for extracted tables), Word Error Rate (`WER`, speech transcription accuracy), and Diarization Error Rate (`DER`, speaker-attribution accuracy).
- **`M14`:** Prompt/RAG vs. SFT/LoRA/QLoRA/DPO/GRPO decision framework, dataset curation and leakage prevention, open-weight licensing, and `vLLM` multi-LoRA TCO.

---

## 4. Reconciled 24–32 Week Study Schedule (8–10 Hours/Week)

This schedule reconciles V2's 24–32 week timeline to explicitly include `M00`, `M13`, and optional `M14`.

| Schedule Window | Module(s) | Focus & Milestone | Project / Capstone Step |
|---|---|---|---|
| Pre-Week 1 (Diagnostic) | `M00` | Prove Python 3.12+, HTTP, `asyncio`, SQL, Git/Docker, and ML metrics readiness; refresh gaps only | Readiness check complete |
| Weeks 1–2 | `M01` | AI/ML triage, tokenization, KV-cache physics, Claude 5.x/4.x benchmarking | `P0` started; Capstone model gateway |
| Weeks 3–4 | `M02` | XML prompts, Pydantic structured outputs, prompt regression tests | `P0` complete -> `P1` started |
| Weeks 5–6 | `M03` | Context budgets, prompt caching breakpoints, CoALA memory & compaction | `P1` complete; Capstone session state |
| Weeks 7–9 | `M04` | `docling` ingestion, BM25 + hybrid HNSW, tenant ACLs, Citations API | `P2` complete; Capstone policy RAG |
| Weeks 10–11 | `M05` | Streaming/async APIs, LUI uncertainty UX, `MCPServer` gateway, cloud parity | `P3` started; Capstone claims/MCP APIs |
| Weeks 12–14 | `M06` | Bounded agent loops, state machines, HITL approvals (`langgraph` / Agent SDK) | `P3` complete; Capstone triage workflow |
| Weeks 15–17 | `M07` | Golden sets, `ragas 0.4.x` / `ranx`, judge calibration, CI quality gates | `P4` started; Capstone eval harness |
| Weeks 18–19 | `M08` | Threat model, prompt-injection/MCP defenses, ZDR, regulatory controls | `P4` complete; Capstone security suite |
| Weeks 20–21 | `M09` | OTel GenAI `v0.1.0` tracing, `429`/`529` resilience, burn-rate SLOs, runbooks | `P5` started; Capstone observability |
| Weeks 22–23 | `M10` | TTFT/TPOT tuning, cache/batch stacking, token-bucket rate limiter, serving | `P5` complete; Capstone optimization report |
| Weeks 24–25 | `M11` | WAL-before-side-effect, Temporal deterministic replay, multi-agent isolation | `P6` started; Capstone durable investigation |
| Weeks 26–27 | `M12` | Governed coding-agent SDLC, Claude Code hooks/worktrees/headless CI | `P6` complete; Capstone SDLC workflow |
| Weeks 28–29 | `M13` | Multimodal claims intake (PDF/image extraction + ASR composition + evals) | Capstone multimodal intake |
| Weeks 30–32 | Review & Mocks | Weak-domain repair, Capstone polish, and timed certification mocks (`CCDV-F` / `CCDV-P` / `CCAR-P`) | Final readiness review |
| Optional (+2–3 weeks) | `M14` | Adaptation decision experiment (prompt vs. RAG vs. LoRA/SFT) & serving TCO | Optional specialization report |

> **Pacing Note:** **Weeks 18–19** (`M08`: threat modeling, OWASP 2026 catalogs, Dual-LLM quarantine, ABAC, and regulatory controls) and **Weeks 24–25** (`M11`: WAL-before-side-effect, Temporal deterministic replay, Sagas, and multi-agent isolation) are especially dense—budget an extra 1–2 weeks if needed rather than rushing labs or failure drills. Conversely, learners targeting a 24-week finish who already have strong backend/SRE fluency can compress `M00`, `M05`, and `M09` review weeks while preserving full hands-on labs and evaluation gates.

---

## 5. Project Ladder (`P0`–`P6`) & Progressive Capstone

### Visual Progression: Modules to Projects & Claims AI Capstone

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

### Project Ladder (`PORTFOLIO/`, `Planned — Stage 6`)

Every milestone builds reusable Python 3.12+ evidence and requires a `README.md`, architecture diagram, automated tests/evals, ADR or threat model where applicable, a documented failure demonstration, and a short demo walkthrough.

| Milestone | Project | Unlocked After | Demonstrates |
|---|---|---|---|
| `P0` | AI API Playground & Model Comparison | `M01`–`M02` | Reproducible Python client, model comparison, token/cost/latency logging, schema validation |
| `P1` | Structured Business Assistant | `M02`–`M03` | Versioned prompts, strict Pydantic outputs, context budgeting, early smoke evals |
| `P2` | Tenant-Aware Knowledge Assistant | `M04` | `docling` ingestion, BM25 + hybrid retrieval, ACL filtering, Citations API, GDPR delete |
| `P3` | Tool-Using Workflow | `M05`–`M06` | `MCPServer` tool schemas, read/write separation, idempotency, bounded steps, HITL approvals |
| `P4` | Quality & Security Release Gate | `M07`–`M08` | Golden datasets, `ragas`/`ranx` thresholds, judge calibration, adversarial/injection tests |
| `P5` | Productionized AI Service | `M09`–`M10` | OTel GenAI tracing, burn-rate alerts, token-bucket limiter, cache/batch cost tuning, runbook |
| `P6` | Durable Agent & Coding-Agent Workflow | `M11`–`M12` | WAL/Temporal checkpoint recovery, multi-agent isolation, governed coding-agent CI workflow |

### Progressive Capstone — Enterprise Insurance Claims AI (`CAPSTONE/Enterprise-Insurance-Claims-AI/`, `Planned — Stage 6`)

- **Business Scenario:** Assist claims staff with incoming multi-document claims by extracting fields from mixed PDFs/images, retrieving relevant policy clauses with tenant isolation, identifying missing evidence, summarizing case state, recommending next steps, and executing only approved, bounded tool actions.
- **Explicit Non-Goal:** The AI must never autonomously approve or deny high-impact payouts or bypass deterministic policy checks and human sign-off.
- **Incremental Evolution:**
  - `M01`–`M03`: Model gateway, model selection memo, versioned prompts, structured outputs, context budget, session state.
  - `M04`: Policy ingestion, hybrid search, tenant ACLs, reranking, grounded citations.
  - `M05`–`M06`: Claims/customer MCP tools, read/write separation, idempotency, bounded state-machine triage + HITL escalation.
  - `M07`–`M08`: Release quality gates, threat model, injection/MCP defenses, privacy/ZDR controls.
  - `M09`–`M10`: OTel tracing, SLO burn-rate alerting, incident runbook, cost/latency optimization.
  - `M11`–`M12`: Durable WAL/Temporal investigation recovery + governed coding-agent change workflow.
  - `M13`: Mixed PDF/image claims intake with confidence thresholds and low-confidence human routing.
- **Capstone Quality Criteria:** Clear non-goals; strict tenant isolation; grounded citations with uncertainty handling; permissioned tools + HITL approvals; reproducible eval gates; end-to-end request-to-tool traceability; timeout/retry/fallback recovery; cost/latency budgets; audit trail; ADRs.

---

## 6. Certification Alignment (`CCDV-F`, `CCDV-P`, `CCAR-P`)

Certification prep is governed separately from the general AI Engineer syllabus in [CERTIFICATION-PREP/README.md](./CERTIFICATION-PREP/README.md) and version-locked against locally archived official PDFs in [CERTIFICATION-PREP/BLUEPRINT-VERSION-LOG.md](./CERTIFICATION-PREP/BLUEPRINT-VERSION-LOG.md).

### Exam Blueprints & Primary Targets

| Exam | Primary Target Version | Format & Logistics | Official Domains & Weights |
|---|---|---|---|
| `CCDV-F` (Claude Certified Developer – Foundations) | `v1.1` (Effective **7 Dec 2026**; `v1.0` 53-item pre-Dec-7 delta logged) | **70 items** (60 scored, 10 unscored), 120 min, passing score **720**, **`$125 USD`**, 12-mo validity | Applications & Integration `20%`, Agents & Workflows `17%`, Prompt & Context Engineering `15%`, Model Selection & Optimization `12%`, Eval/Testing/Debugging `10%`, Tools & MCP `10%`, Claude Code `8%`, Security & Safety `8%` |
| `CCDV-P` (Claude Certified Developer – Professional) | `v1.0` (Effective **Nov 2026**) | **70 items** (60 scored, 10 unscored), 120 min, passing score **720**, **`$175 USD`**, 12-mo validity | Production Integration, Reliability & Knowledge Grounding `20%`, Advanced Agent Architecture & Orchestration `17%`, Observability & Production Monitoring `12%`, Evaluation Engineering & QA `12%`, Runtime Guardrails & Production Security `11%`, Advanced Debugging & Incident Response `10%`, Agent Fleet Operations for Software Delivery `10%`, Cost & Latency Optimization at Scale `8%` |
| `CCAR-P` (Claude Certified Architect – Professional) | `v1.1` (Effective **7 Dec 2026**; Nov 2026 63-item `17/13/19/16/14/14/7` delta logged) | **70 items** (60 scored, 10 unscored), 120 min, passing score **720**, **`$175 USD`**, 12-mo validity | Integration `21%`, Solution Design & Architecture `18%`, Evaluation, Testing & Optimization `17%`, Governance, Safety & Risk Management `16%`, Claude Models, Prompting & Context Engineering `13%`, Developer Productivity & Operational Enablement `8%`, Stakeholder Communication & Lifecycle Management `7%` |

### Module-to-Certification Coverage Summary

- **Foundations (`M01`–`M03`):** Core coverage for `CCDV-F` (Prompt & Context Engineering, Model Selection) and `CCAR-P` Domain 2.
- **Integration, Grounding & Tools (`M04`–`M05`, `M13`):** Core coverage for `CCDV-F` (Applications & Integration, Tools & MCP), `CCDV-P` Domain 2 (`20%`), and `CCAR-P` Domain 3 (`21%`).
- **Agents, Durability & Coding Fleets (`M06`, `M11`, `M12`):** Core coverage for `CCDV-F` (Agents & Workflows, Claude Code), `CCDV-P` Domains 1 (`17%`) and 8 (`10%`), and `CCAR-P` Domains 1 (`18%`) and 7 (`8%`).
- **Evals, Security, SRE & Economics (`M07`–`M10`):** Core coverage for `CCDV-F` (Eval/Testing/Debugging, Security & Safety), `CCDV-P` Domains 3–7 (`53%` combined), and `CCAR-P` Domains 4–6 (`40%` combined).

---

## 7. Completion & Certification Readiness Gates

### Module Completion Standard (Required for Every Module `M00`–`M14`)
A module is complete only when you can:
1. Explain every core concept in plain language without hiding behind buzzwords.
2. Implement the representative Python 3.12+ pattern cleanly.
3. Run automated tests and evaluations against it.
4. Diagnose at least one realistic production failure mode.
5. Justify your architecture and trade-off choices in writing.
6. Answer the module knowledge check and scenario practice without notes.
7. Produce the module's reusable portfolio or capstone artifact.

### Certification Readiness Gate
Before scheduling `CCDV-F`, `CCDV-P`, or `CCAR-P`:
- Verify the active blueprint version and effective date in [CERTIFICATION-PREP/BLUEPRINT-VERSION-LOG.md](./CERTIFICATION-PREP/BLUEPRINT-VERSION-LOG.md) and on Anthropic Partner Academy / Pearson VUE.
- Confirm every official objective has a mapped study artifact and zero unaddressed `Missing` or `Partial` gaps.
- Complete at least **two timed practice exams** per target certification using original questions.
- Maintain a **personal readiness benchmark of >= 85%** on unseen scenario questions (an internal study bar, not an official pass guarantee) and clear your Error Notebook on weak domains.
