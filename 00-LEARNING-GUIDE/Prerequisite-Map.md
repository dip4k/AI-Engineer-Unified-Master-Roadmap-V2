# Prerequisite Map & Module Dependency Graph

Senior engineers transition fastest when they **test existing fundamentals once and bridge only true gaps**. This map defines the `M00` diagnostic readiness gate, the strict dependency graph across `M00`–`M14`, how projects (`P0`–`P6`) and Capstone increments unlock, and how canonical topic ownership prevents circular or duplicated study.

---

## 1. `M00` Diagnostic Readiness Gate (Before Starting `M01`)

Before starting `M01` ([01-LLM-FOUNDATIONS/](../01-LLM-FOUNDATIONS/README.md)), prove readiness across the six baseline areas below ([00-LEARNING-GUIDE/Prerequisite-Bridge/](./Prerequisite-Bridge/README.md)). **Rule:** If you already use a skill in production, complete its readiness check and move on; study only the areas where you fail the check.

| Area | What Must Be Ready | Non-Goals (Do Not Over-Study) | Readiness Proof |
|---|---|---|---|
| **1. Python 3.12+** | Functions, type hints (`dict`, `list`, `|`, `Protocol`), virtual environments (`venv`/`uv`), stdlib `unittest` (`pytest` optional), Pydantic models, reading JSON/CSV | Deep metaclass magic, CPython C-API internals | Reproducible Python 3.12+ script with typed config and passing `unittest` suite (`python scripts/verify-labs.py`) |
| **2. HTTP & REST APIs** | Methods, status codes (`200`, `202`, `400`, `401`, `403`, `429`, `5xx`), JSON payloads, bearer auth, timeouts, SSE framing basics | Building custom HTTP servers from raw TCP sockets | Tested API client handling timeouts, retries, and structured error payloads |
| **3. Async & Concurrency** | `async`/`await`, `asyncio.gather`, `asyncio.Semaphore` bounded concurrency, timeouts, cancellation, backpressure basics | Writing custom OS thread schedulers | Explain and run bounded concurrent requests without exhausting rate limits |
| **4. Data & SQL** | Tables, schemas, primary/foreign keys, B-tree indexes, `JOIN`s, transactions, `JSONB` queries, basic data cleaning | Database engine kernel internals | Query and transform multi-table JSON/relational sample data cleanly |
| **5. Software Delivery** | Git branching/diffing, unit/integration tests, CI workflows, Dockerfiles, `.env`/secret hygiene, structured JSON logging | Full Kubernetes operator development | Clean repo with reproducible test run, containerized app, and zero committed secrets |
| **6. Statistics & ML Vocabulary** | Probability, random sampling, precision/recall/F1, train/validation/test splits, target leakage, baseline comparisons | Multivariable calculus, backpropagation derivations, classical ML theory proofs | Explain why a train/test split leaked and how to choose an evaluation metric |

---

## 2. Full Module Dependency Graph (`M00`–`M14`)

Dependencies below match [CURRICULUM-MANIFEST.yaml](../CURRICULUM-MANIFEST.yaml) and [ROADMAP.md](../ROADMAP.md) §2 verbatim.

```mermaid
---
config:
  fontFamily: "Arial, sans-serif"
  flowchart:
    htmlLabels: false
    padding: 16
---
flowchart TD
    M00["M00: Prerequisite\nBridge (Diagnostic)"] --> M01["M01: AI/ML Literacy\n& LLM Foundations"]
    M01 --> M02["M02: Prompt Eng. &\nStructured Outputs"]
    M01 --> M03["M03: Context Eng.,\nState & Memory"]
    M02 --> M03
    M01 --> M04["M04: Data Eng.,\nSearch & RAG"]
    M03 --> M04
    M02 --> M05["M05: App Arch.,\nAPIs, Tools & MCP"]
    M03 --> M05
    M03 --> M06["M06: Workflows,\nAgents & Orch."]
    M04 --> M06
    M05 --> M06
    M02 --> M07["M07: Evaluation &\nQuality Engineering"]
    M04 --> M07
    M06 --> M07
    M04 --> M08["M08: Security, Safety,\nPrivacy & Governance"]
    M05 --> M08
    M06 --> M08
    M05 --> M09["M09: Observability,\nReliability & SRE"]
    M06 --> M09
    M07 --> M09
    M08 --> M09
    M01 --> M10["M10: Cost, Latency,\nServing & Scaling"]
    M04 --> M10
    M06 --> M10
    M09 --> M10
    M06 --> M11["M11: Advanced Agents\n& Durable Execution"]
    M08 --> M11
    M09 --> M11
    M10 --> M11
    M05 --> M12["M12: Coding Agents &\nAI-Assisted SDLC"]
    M06 --> M12
    M07 --> M12
    M08 --> M12
    M01 --> M13["M13: Multimodal AI\nApplications"]
    M02 --> M13
    M04 --> M13
    M05 --> M13
    M07 --> M13
    M01 --> M14["M14: Model Adaptation\n& Fine-Tuning (Opt.)"]
    M04 --> M14
    M07 --> M14
    M10 --> M14
```

---

## 3. Module-by-Module Prerequisites & Why Each Dependency Matters

| Module | Tier | Hard Prerequisites | Why Those Prerequisites Are Required | Target Directory & Status |
|---|---|---|---|---|
| `M00` | Diagnostic | None | Establishes Python 3.12+, HTTP, `asyncio`, SQL, Git/Docker, and metric literacy | [00-LEARNING-GUIDE/Prerequisite-Bridge/](./Prerequisite-Bridge/README.md) (`Complete`) |
| `M01` | Core | `M00` | Benchmarking models and interpreting token/KV-cache behavior require Python, HTTP, and metric basics | [01-LLM-FOUNDATIONS/](../01-LLM-FOUNDATIONS/README.md) (`Complete`) |
| `M02` | Core | `M01` | Writing strict Pydantic schemas (`output_format=`) and prompt tests builds on model sampling and capability limits | [02-PROMPT-ENGINEERING/](../02-PROMPT-ENGINEERING/README.md) (`Complete`) |
| `M03` | Core | `M01`, `M02` | Context budgets, prompt-cache tiers (`512`–`4,096`), and compaction depend on token physics (`M01`) and structured prompts (`M02`) | [03-CONTEXT-ENGINEERING/](../03-CONTEXT-ENGINEERING/README.md) (`Complete`) |
| `M04` | Core | `M01`, `M03` | Ingestion, BM25/HNSW retrieval, Contextual Retrieval, and Citations require baseline framing (`M01`) and context placement (`M03`) | [04-RAG-AND-KNOWLEDGE-SYSTEMS/](../04-RAG-AND-KNOWLEDGE-SYSTEMS/README.md) (`Complete`) |
| `M05` | Core | `M02`, `M03` | SSE streaming, async `202` APIs, and `MCPServer` (`2026-07-28`) tool schemas rely on structured outputs (`M02`) and state/caching (`M03`) | [05-TOOLS-API-AND-MCP/](../05-TOOLS-API-AND-MCP/README.md) (`Complete`) |
| `M06` | Core | `M03`, `M04`, `M05` | Bounded single-agent loops and HITL approvals combine memory (`M03`), grounded lookup (`M04`), and tool/MCP contracts (`M05`) | [06-AGENTS-AND-ORCHESTRATION/](../06-AGENTS-AND-ORCHESTRATION/README.md) (`Complete`) |
| `M07` | Core | `M02`, `M04`, `M06` | Evaluating prompts (`M02`), RAG grounding (`M04`), and agent consistency (`pass^k`, `M06`) requires all three surfaces first | [07-EVALUATION-ENGINEERING/](../07-EVALUATION-ENGINEERING/README.md) (`Complete`) |
| `M08` | Core | `M04`, `M05`, `M06` | Threat modeling, ABAC retrieval filters (`M04`), MCP tool hash pinning (`M05`), and Dual-LLM quarantine (`M06`) secure those exact surfaces | [08-AI-SECURITY-AND-GOVERNANCE/](../08-AI-SECURITY-AND-GOVERNANCE/README.md) (`Complete`) |
| `M09` | Core | `M05`, `M06`, `M07`, `M08` | OTel GenAI tracing, `429`/`529` error handling, PII redaction, and burn-rate SLOs instrument live apps, agents, evals, and security controls | [09-OBSERVABILITY-AND-SRE/](../09-OBSERVABILITY-AND-SRE/README.md) (`Complete`) |
| `M10` | Engineering | `M01`, `M04`, `M06`, `M09` | Optimizing TTFT/TPOT, cache/batch stacking, token-bucket rate limiters, and vLLM serving requires model physics (`M01`), RAG/agent workloads (`M04`, `M06`), and telemetry (`M09`) | [10-COST-LATENCY-AND-SCALE/](../10-COST-LATENCY-AND-SCALE/README.md) (`Complete`) |
| `M11` | Advanced | `M06`, `M08`, `M09`, `M10` | WAL-before-side-effect, Temporal replay, and multi-agent conflict synthesis require single-agent loops (`M06`), security boundaries (`M08`), traces (`M09`), and budgets (`M10`) | [11-ADVANCED-AGENTS-AND-DURABILITY/](../11-ADVANCED-AGENTS-AND-DURABILITY/README.md) (`Complete`) |
| `M12` | Engineering / Advanced | `M05`, `M06`, `M07`, `M08` | Governed coding-agent fleets (Claude Code hooks, `--worktree`, `-p`) build on MCP (`M05`), orchestration (`M06`), CI eval gates (`M07`), and sandboxing (`M08`) | [12-CODING-AGENTS-AND-AI-SDLC/](../12-CODING-AGENTS-AND-AI-SDLC/README.md) (`Complete`) |
| `M13` | Core awareness + lab | `M01`, `M02`, `M04`, `M05`, `M07` | Mixed PDF/image claims intake and ASR pipelines build on vision/token limits (`M01`), structured extraction (`M02`), document RAG (`M04`), async APIs (`M05`), and extraction evals (`M07`) | [13-MULTIMODAL-AI/](../13-MULTIMODAL-AI/README.md) (`Complete`) |
| `M14` | Optional specialization | `M01`, `M04`, `M07`, `M10` | You can only justify LoRA/SFT/DPO/GRPO after proving prompting, RAG (`M04`), eval baselines (`M07`), and serving/TCO math (`M10`) cannot meet requirements | [14-MODEL-ADAPTATION/](../14-MODEL-ADAPTATION/README.md) (`Complete`) |

---

## 4. Project Ladder (`P0`–`P6`) & Capstone Unlock Order

Projects and Capstone increments (`PORTFOLIO/` and `CAPSTONE/Enterprise-Insurance-Claims-AI/`, both `Planned — Stage 6`) unlock as you complete each module cluster:

| Project / Capstone Gate | Unlocked After | Prerequisite Modules | What You Build |
|---|---|---|---|
| `P0` — AI API Playground & Model Comparison | `M01`–`M02` | `M00` -> `M01` -> `M02` | Reproducible Python 3.12+ client, model benchmark memo, token/cost/latency logging, Pydantic validation |
| `P1` — Structured Business Assistant | `M02`–`M03` | `M01` -> `M02` -> `M03` | Versioned XML prompts, strict `output_format` schemas, context budgeter, early smoke evals |
| `P2` — Tenant-Aware Knowledge Assistant | `M04` | `M03` -> `M04` | `docling` ingestion, BM25 + hybrid retrieval (`pgvector`/`qdrant`), ACL filtering, Citations API, GDPR delete |
| `P3` — Tool-Using Workflow | `M05`–`M06` | `M04` -> `M05` -> `M06` | `MCPServer` gateway, read/write separation, idempotency, bounded state machine + HITL approvals |
| `P4` — Quality & Security Release Gate | `M07`–`M08` | `M06` -> `M07` -> `M08` | Golden datasets, `ragas 0.4.x` / `ranx` thresholds, judge calibration, adversarial/injection tests |
| `P5` — Productionized AI Service | `M09`–`M10` | `M08` -> `M09` -> `M10` | OTel GenAI `v0.1.0` tracing, burn-rate SLO alerts, token-bucket limiter, cache/batch cost tuning, runbook |
| `P6` — Durable Agent & Coding-Agent Workflow | `M11`–`M12` | `M10` -> `M11` -> `M12` | WAL/Temporal checkpoint recovery, multi-agent isolation, governed coding-agent CI workflow |
| **Capstone Final (Multimodal Claims Intake)** | `M13` | All core modules (`M01`–`M13`) | Mixed PDF/image claims extraction + ASR composition + confidence thresholds + low-confidence human routing |

---

## 5. Tailored Tracks by Role & Starting Experience

Use the comparison table below to choose your pacing strategy without skipping core hands-on labs or Section 12 assessments:

| Role Track | Target Pace | Fast-Tracked Modules | Deep-Dived Modules | Primary Focus Artifacts |
|---|---|---|---|---|
| **Standard AI Engineer** | `28–32` weeks (`+2–3` wks optional `M14`) | `M00` (skip only verified passing areas) | `M01`–`M13` in strict sequence (`M08` and `M11` get extra buffer if needed); optional `M14` | All `P0`–`P6` projects, full Claims AI Capstone, target certification mocks |
| **Accelerated Backend / SRE** | `24` weeks | `M00` (rapid pass), `M05` (REST/idempotency review), `M09` (SRE SLO mechanics review; keep OTel GenAI & `429`/`529` labs) | `M03` (context/caching), `M04` (hybrid RAG/ACLs), `M06` (agent loops), `M07` (evals), `M08` (AI security), `M11` (durable execution), `M13` (multimodal) | All Python labs, `P0`–`P6`, Capstone, and Section 12 assessments |
| **Architect-First (`CCAR-P` Priority)** | `24–30` weeks | Low-level boilerplate repetition once core lab mechanics are verified | `M01`–`M13` Sections 6 (*Trade-Offs*), 7 (*Failure Modes*), 8 (*Cloud Parity*), and 10 (*Architect Lens*), with extra depth in `M04`, `M06`, `M07`, `M08`, `M10`, `M11` | `P0`–`P6` Architecture Decision Records (ADRs), threat models, TCO memos, `CCAR-P` mocks |
| **Developer-First (`CCDV-F` -> `CCDV-P`)** | `24–28` weeks | `M14` (optional), high-level governance prose after threat controls are implemented | `M01`–`M10` and `M12` Python SDK implementations, `M05` (`MCPServer`), `M07` (eval harnesses), `M09` (OTel `v0.1.0` & `429`/`529` debugging), `M12` (Claude Code hooks/worktrees) | Runnable Python 3.12+ SDK labs, `unittest` suites, `P0`–`P6` code, `CCDV-F`/`CCDV-P` mocks |

- **Standard Full Track (28–32 weeks):** `M00` -> `M01`..`M13` in strict sequence + `P0`–`P6` + Capstone + target certification mocks (`CCDV-F` / `CCDV-P` / `CCAR-P`). Add `M14` (`+2–3` weeks) if your role involves fine-tuning or hosting open-weight models.
- **Accelerated Track for Experienced Backend / SRE Engineers (24 weeks):** Validate `M00` quickly (skip refreshing areas you pass), compress review time in `M05` (APIs/idempotency) and `M09` (SRE SLO mechanics), and focus deeper time on AI-specific mechanisms (`M03`, `M04`, `M06`, `M07`, `M08`, `M11`, `M13`). Never skip labs or Section 12 assessments.
- **Architect-First Certification Track (`CCAR-P` Priority):** Complete `M00`–`M13` conceptually and through worked labs, paying extra attention to Section 6 (*Alternatives and Trade-Offs*), Section 7 (*Production and Failure Modes*), Section 8 (*Cloud Parity & Platform Notes*), and Section 10 (*Architect Certification Lens*), plus all `P0`–`P6` ADRs and threat models.
- **Developer-First Certification Track (`CCDV-F` -> `CCDV-P` Priority):** Focus heavily on `M01`–`M10` and `M12` Python SDK implementations, MCP `2026-07-28`, OTel `v0.1.0` trace diagnosis, `429`/`529` error handling, and coding-agent hooks/worktrees.

---

## 6. Canonical Ownership Rules (How Cross-Module Links Work)

Do not re-learn the same mechanism twice. Each cross-cutting concept lives in **one canonical owner module** (listed in [ROADMAP.md](../ROADMAP.md) §3). For example:
- **Prompt caching token minimums (`512`/`1,024`/`2,048`/`4,096`)** are explained mechanically in `M03`; `M04` (Contextual Retrieval caching) and `M10` (cache + Batch API cost stacking) link back to `M03` and apply the rules.
- **MCP `2026-07-28` protocol & `MCPServer` Python API** are taught in `M05`; `M08` covers MCP tool-poisoning/hash-pinning security (`MCP01–10`) and links back to `M05` for protocol mechanics.
- **`pass@k` vs. `pass^k` and `ragas`/`ranx`** live in `M07`; `M04` and `M06` use light smoke evals early and defer deep metric engineering to `M07`.
