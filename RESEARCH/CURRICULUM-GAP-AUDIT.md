# Curriculum Gap Audit & Reconciliation Report (Stage 2 — Enhanced via Stage 1.5)

**Audit Date:** 2026-11-30  
**Author:** Curriculum Architect / Orchestrator  
**Inputs Reconciled:**
- `AI_Engineer_Unified_Master_Roadmap_V2.md` (Canonical V2 Syllabus)
- `Antigravity_Claude_Master_Curriculum_Generation_Instructions_V2.md` (Operating Contract & Quality Rubric)
- User Stack & Voice Directive (2026-11-30): **Python 3.12+ as the default language across the entire repository** (`M00`–`M14`, code snippets, labs, `P0`–`P6`, capstone, and `CERTIFICATION-PREP/`), written in **plain, easy-to-understand** senior engineering language.
- User Certification Directive (2026-11-30): Semantic multi-provider layout under `CERTIFICATION-PREP/<provider>/<cert-slug>/` + `<provider>/official-guides/`, and include **`CCDV-F` (Claude Certified Developer – Foundations)** alongside `CCDV-P` and `CCAR-P`.
- All 9 Stage 1 Research Briefs + 4 Stage 1.5 Verification Pass Briefs (`SRC-001`–`SRC-069` in [SOURCE-LEDGER.md](./SOURCE-LEDGER.md)).

---

## 1. Structural & Policy Reconciliations Required Before Locking Scope

### 1.1 Module Count & Directory Structure (`M00`–`M14` vs. `01`–`12`)
- **Finding:** `AI_Engineer_Unified_Master_Roadmap_V2.md` §2 defines `M01`–`M12`, then its V2 Sequence Table (lines 74–90) adds **`M00` (Prerequisite Bridge)**, **`M13` (Multimodal AI Applications)**, and **`M14` (Model Adaptation, Fine-Tuning & Open-Weight Models)**—yet §2 (lines 32–45), §9 (24–32 week schedule), and §10 (progress tracker) omit `M00`, `M13`, and `M14`.
- **Proposed Lock:** Honor the full V2 sequence (`M00`–`M14`):
  - `M00` → `00-LEARNING-GUIDE/Prerequisite-Bridge/` (Diagnostic bridge + Python 3.12+ AI engineering setup)
  - `M01`–`M12` → `01-LLM-FOUNDATIONS/` through `12-CODING-AGENTS-AND-AI-SDLC/`
  - `M13` → `13-MULTIMODAL-AI/` (**Core awareness + lab**, cross-linked directly into `M04`/Capstone document intake while keeping stable ID `M13`)
  - `M14` → `14-MODEL-ADAPTATION/` (**Optional specialization**)
  - Track all 15 modules (`M00`–`M14`) in `ROADMAP.md`, `00-LEARNING-GUIDE/Progress-Tracker.md`, and `CURRICULUM-MANIFEST.yaml`.

### 1.2 Python-Default Stack Standardization
- **Proposed Lock:** Standardize **all** runnable code, SDK snippets, labs, `P0`–`P6`, capstone, and `CERTIFICATION-PREP/` examples on **Python 3.12+** (`anthropic>=2.14.0,<3`, `claude-agent-sdk`, `mcp[cli]>=2.0.0,<3`, `pydantic`, `langgraph>=1.2.0,<2`, `temporalio>=1.35.0,<2`, `docling>=2.154.0,<3`, `ragas>=0.4.0,<0.5`, `ranx`, `pgvector>=0.4.0,<0.5`, `qdrant-client>=1.17.0,<2`, `opentelemetry-instrumentation-genai-anthropic`, `pytest`). Mention TypeScript or C#/.NET only briefly in polyglot architectural trade-off notes.

### 1.3 Unified Study-Guide Template (12 Sections + 19 Roadmap Headings)
- **Proposed Lock:** Adopt the **12-section Operating Guide structure** as the canonical `00-LEARNING-GUIDE/Lesson-Template.md` and embed all 19 Roadmap headings cleanly inside those 12 sections so every lesson fulfills both specs without repetition.

### 1.4 Certification Scope, Semantic Layout & Blueprint Reconciliation (`CCDV-F`, `CCDV-P`, `CCAR-P`)
- **Semantic Structure Locked (`CERTIFICATION-PREP/`):**
  - `CERTIFICATION-PREP/anthropic/official-guides/` (local PDF archive + inventory)
  - `CERTIFICATION-PREP/anthropic/claude-certified-developer-foundations/` (`CCDV-F`)
  - `CERTIFICATION-PREP/anthropic/claude-certified-developer-professional/` (`CCDV-P`)
  - `CERTIFICATION-PREP/anthropic/claude-certified-architect-professional/` (`CCAR-P`)
  - Reserved future providers: `openai/`, `gemini/`, `github-copilot/`.
- **Verified Blueprint Status (`SRC-024`–`SRC-027`, `SRC-063`–`SRC-064`):**
  1. **`CCDV-F` (Newly Included):**
     - *Primary Target (`v1.1`, effective **7 Dec 2026**):* **70 items** (60 scored, 10 unscored), 120 min, passing score **720**, **$125 USD**, 8 domains: Applications & Integration `20%`, Agents & Workflows `17%`, Prompt & Context Engineering `15%`, Model Selection & Opt `12%`, Eval/Testing/Debugging `10%`, Tools & MCP `10%`, Claude Code `8%`, Security & Safety `8%`.
     - *Legacy Delta (`v1.0`, through 6 Dec 2026):* ~53 items (`~33.1 / 14.7 / 11.0 / 16.8 / 2.6 / 10.6 / 3.1 / 8.1%`), preserved in `BLUEPRINT-VERSION-LOG.md`.
  2. **`CCDV-P` (`v1.0`, effective Nov 2026):**
     - **70 items** (60 scored, 10 unscored), 120 min, passing score **720**, 8 domains (`17/20/12/10/12/8/11/10`), subdomains `1.1–8.4`. Stage 1.5 resolved Domain 6 strictly as `6.1 Cost Architecture at Scale` and `6.2 Latency Engineering` (no `6.3`).
  3. **`CCAR-P` (Two Blueprints Across 7 Dec 2026 Cutover):**
     - *Primary Target (`v1.1`, effective **7 Dec 2026**):* **70 items** (60 scored, 10 unscored), 120 min, passing score **720**, revised weights **`18 / 13 / 21 / 17 / 16 / 7 / 8`** (Stakeholder halved `14% -> 7%`; Integration `19% -> 21%`; Governance `14% -> 16%`).
     - *Legacy Delta (`v1.0`, through 6 Dec 2026):* 63 items, weights `17/13/19/16/14/14/7`, preserved in `BLUEPRINT-VERSION-LOG.md`.
  - **Eligibility & Delivery Gate:** All three exams route via **Anthropic Partner Academy** (`anthropic-partners.skilljar.com`, Claude Partner Network corporate email required) to **Pearson VUE** (`home.pearsonvue.com/anthropic`), distinct from public free courses at `academy.claude.com`.
- **Proposed Lock:** Target the **Dec 7, 2026 blueprints as primary** for `CCDV-F` (`v1.1`) and `CCAR-P` (`v1.1`), alongside `CCDV-P` (`v1.0`), while preserving pre-Dec-7 deltas in `BLUEPRINT-VERSION-LOG.md`.

---

## 2. Prioritized Technical & Curriculum Gap Matrix (Reconciled Across Stages 1 & 1.5)

| Priority | Gap / Verified Technical Correction | Affected Modules | Tier | Source IDs | Action in Locked Curriculum |
|---|---|---|---|---|---|
| **P0** | **Title-to-Syllabus Drift inside V2:** Restore missing detailed syllabus coverage for AI/ML literacy (`M01`), LUI/uncertainty UX & async/tenancy (`M05`), and Model Serving / vLLM / PagedAttention (`M10`). | M00, M01, M05, M10 | Core / Eng | `SRC-028`, `SRC-029`, `SRC-033`, `SRC-052`, `SRC-061`, `SRC-062` | Add explicit topics and deliverables to M01, M05, and M10 before authoring. |
| **P0** | **Claude 5.x Lifecycle, API Breaking Changes & Python SDK `2.14.0` Ergonomics:** `claude-fable-5-2`, `opus-5-5`, `sonnet-5-5`, `haiku-5-5` (100K price cliff); `claude-sonnet-4-5` retired `2026-11-30`; `4.7+`/`5.x` reject `budget_tokens` (`400`) in favor of `adaptive` + `effort` (`opus-5-5`/`haiku-5-5` default `medium`); assistant prefill removed (`400` on `4.6+`); `output_config.format` GA on `.create()` while **`output_format=PydanticModel` remains the active Python SDK kwarg on `.parse()` and `.stream()`**; no `Idempotency-Key` on `/v1/messages`. | M01, M02, M03, M05, M10, Cert | Core / Eng | `SRC-001`–`SRC-005`, `SRC-007`, `SRC-008` | Author exact Python `anthropic>=2.14.0` snippets with these rules explicitly highlighted. |
| **P0** | **MCP `2026-07-28` & `mcp>=2` (`2.3.0`) Breaking Python API Rename:** Stateless protocol (`server/discover`, `Mcp-Method`/`Mcp-Name`, MRTR `input_required`, OAuth 2.1 + RFC 8707/9207 + CIMD, `Origin` check, SEP-2577 deprecations) AND Python SDK v2 rename (**`FastMCP` -> `MCPServer`**, **`streamablehttp_client` -> `streamable_http_client`**), plus `ClaudeSDKClient` `await .query()` + `receive_response()` pattern. | M05, M06, M08, Cert | Core / Eng | `SRC-018`, `SRC-046`, `SRC-047` | Pin `mcp[cli]>=2.0.0,<3` (`MCPServer`) and document `mcp<2` (`FastMCP`) migration trap cleanly. |
| **P0** | **2026 Security, Privacy & Regulatory Updates:** OWASP LLM Top 10 (`2026-08-04`: `LLM03:2026` Excessive Agency `#6->#3`, `LLM06:2026` Unbounded Consumption `#10->#6`, `LLM08:2026` Hidden Context Exposure); OWASP Agentic (`2025-12-09`: `ASI01–10`, Least Agency); OWASP MCP (`MCP01–10:2025` Phase 3 Beta, Tool Poisoning/Rug Pulls/Hash Pinning); NIST AI 600-1; Dual-LLM Quarantine & ABAC; ZDR caveats (Batch 29d / Covered Models / EFS); EU AI Act `2026/1744` (Art. 50 active Aug 2026; Annex III Dec 2, 2027). | M08, M11, M13, Cert | Core / Eng | `SRC-023`, `SRC-054`–`SRC-057`, `SRC-061`, `SRC-066` | Embed exact 2026 taxonomies, hash pinning, Dual-LLM quarantine, and ZDR edge cases into M08. |
| **P1** | **Prompt Caching Tiers, Compaction & Cloud Parity Reality:** Four exact caching min tiers (`512` / `1,024` / `2,048` / `4,096` silent ignore below floor); `compact-2026-01-12` (threshold) vs `compact-2026-09-04` (on-demand); Bedrock `InvokeModel` vs `Converse`; **Microsoft Foundry explicit `400` exclusions** (dynamic filtering, Agent Skills, programmatic tool calling, Files API); **Claude Managed Agents unavailable** on partner Bedrock/Vertex/Foundry. | M03, M05, M06, M10, Cert | Core / Eng | `SRC-009`, `SRC-011`, `SRC-013`, `SRC-017` | Include accurate cloud-parity tables so learners do not assume API portability. |
| **P1** | **OpenTelemetry `semantic-conventions-genai v0.1.0` & Duplicate-Span Trap:** `v0.1.0` tagged `2026-11-21` (`Development` status, `NO_CONTENT` default, Collector `redaction`/`transform`); official Python `opentelemetry-instrumentation-genai-anthropic`; **caution: `anthropic>=2.0` ships built-in OTel tracing by default—stacking both creates duplicate spans**; Google SRE multi-window burn-rate alerting; `429` spend-cap (no `retry-after`) vs quota `429` vs mid-stream SSE `529`; **token-bucket reservation + settlement** rate limiter. | M09, M10, M12, Cert | Core / Eng | `SRC-005`, `SRC-012`, `SRC-020`, `SRC-058`, `SRC-059`, `SRC-061`, `SRC-069` | Standardize M09/P5/Capstone telemetry on OTel GenAI `v0.1.0` and teach pre-call token reservation/settlement. |
| **P1** | **Multimodal Provider Asymmetry, Vision `28x28` Patches & Biometric Law:** Claude has no native audio/video file input (`28x28` patches: `1568px` `<=4.6` vs `2576px` `4.7+/5.x`; `600p` on 1M vs `100p` on 200K; `128MB` vs `32MB` cloud); Deepgram `Nova-3` (`/v1/listen` + diarization) vs `Flux` (`/v2/listen` turn-taking, no diarization); Gemini 30m diarization silent truncation; OpenAI `whisper-1` Feb 2027 shutdown; Illinois BIPA `740 ILCS 14/` (`$1k`/`$5k` damages) & GDPR Art. 9; white-on-white PDF injection; `ANLS*`/`TEDS`/`WER`/`DER`/`IoU`. | M13, M04, Cert | Core / Eng | `SRC-016`, `SRC-034`–`SRC-037`, `SRC-065`, `SRC-067`, `SRC-068` | Build M13 around two-pass PDF/image claims intake + external ASR composition + sanitization & evals. |
| **P1** | **RAG Production Mechanics (`docling`, `pgvector`, `qdrant`, `ragas 0.4.x`):** Mandatory BM25 baseline first; `docling 2.154.0` `HybridChunker`; HNSW overfiltering fixes (`pgvector` `0.8.0+` `hnsw.iterative_scan`, `qdrant-client 1.20.0` `Prefetch` + `Fusion.RRF`, ACORN-1, Azure OData); CDC streaming sync & GDPR tombstones/compaction; Contextual Retrieval + caching vs Late Chunking; MRL/1-bit quantization; GraphRAG vs LazyGraphRAG; `ranx` + `ragas 0.4.x` (`ragas.metrics.collections` + `ascore().value`). | M04, M07, M10 | Core / Eng / Adv | `SRC-014`, `SRC-015`, `SRC-038`–`SRC-045`, `SRC-061`, `SRC-062` | Pin `ragas>=0.4.0,<0.5`, `docling>=2.154.0,<3`, and `pgvector>=0.8.0` server in M04/M07 labs. |
| **P2** | **Eval Rigor (`M07`), Durable WAL Replay (`M06` vs `M11`) & Coding Fleets (`M12`):** `pass@k` vs `pass^k`, Cohen's κ, canary GUIDs, lightweight smoke evals in P1–P3; M06 (bounded single-agent state machines, `langgraph 1.2.24` `interrupt()`/`Command`) vs M11 (**WAL-before-side-effect** + Temporal `1.35.0` deterministic replay + Sagas + multi-agent isolation); M12 Claude Code 6 modes, Hooks, `SKILL.md`, `--worktree`, `-p`, Experimental Agent Teams. | M02–M07, M11, M12, Cert | Core / Eng / Adv | `SRC-019`, `SRC-022`, `SRC-048`, `SRC-049`, `SRC-053`, `SRC-061` | Enforce crisp M06 vs M11 boundaries and embed early smoke evals in P1–P3. |

---

## 3. Canonical Module Ownership & Boundary Rules
Each cross-cutting topic has **one canonical owner** (downstream modules link and apply only):
- **M01:** Tokenization, prefill/decode, KV-cache physics, AI/ML vs LLM triage, Claude 5.x/4.x lineup & adaptive thinking.
- **M02:** Instruction hierarchy, XML delimiters, `output_config.format` / Python `.parse(output_format=...)`, schema validation, prompt testing.
- **M03:** Attention budget, context rot, prompt caching breakpoints (`512`–`4,096` tiers), CoALA memory, `memory_20250818`, context editing/compaction.
- **M04:** Ingestion (`docling`), chunking, BM25/RRF, filterable HNSW (`pgvector`/`qdrant`/ACORN-1) + ACLs, GDPR tombstones, Citations API, GraphRAG/LazyGraphRAG.
- **M05:** SSE streaming, async `202` jobs, app-level idempotency, LUI uncertainty UX, MCP `2026-07-28` (`MCPServer`), `tool_search`, CodeAct.
- **M06:** Workflows vs single-agent bounded loops, state machines, HITL `interrupt()`, `claude-agent-sdk` vs `Claude Managed Agents` vs `langgraph`.
- **M07:** Error analysis, `pass@k` vs `pass^k`, RAG Triad / `ragas 0.4.x` / `ranx`, LLM judge biases & Cohen's κ, CI release gates.
- **M08:** Threat modeling, OWASP LLM/Agentic/MCP 2026, Dual-LLM quarantine, ABAC, hash pinning, ZDR/EFS, NIST AI 600-1, EU AI Act `2026/1744`.
- **M09:** OpenTelemetry `semantic-conventions-genai v0.1.0`, `429`/`529` error taxonomy, multi-window burn-rate SLOs, collector redaction, `tenacity`.
- **M10:** TTFT/TPOT economics, caching/Batch API stacking, token-bucket reservation/settlement, FrugalGPT/RouteLLM, semantic cache traps, vLLM/PagedAttention.
- **M11:** WAL-before-side-effect, event-sourced deterministic replay (`temporalio`), Sagas, multi-agent isolation & conflict synthesis.
- **M12:** Spec-driven SDLC, Claude Code settings/modes/hooks/`SKILL.md`/`--worktree`/headless `-p`/Experimental Agent Teams, fleet verification.
- **M13:** Multimodal limits (`28x28` patches, `100p`/`600p`, Bedrock/Vertex parity), Deepgram `Nova-3` vs `Flux`, Gemini silent truncation, BIPA/GDPR Art 9, PDF injection, `ANLS*`/`TEDS`/`WER`/`DER`.
- **M14:** Prompt/RAG vs SFT/LoRA/QLoRA/DPO/GRPO decision tree, dataset hygiene, open-weight licensing, `vLLM` multi-LoRA serving TCO.

---

## 4. Open Uncertainties & Verification Backlog
1. **Local PDF Inspection (`CERTIFICATION-PREP/anthropic/official-guides/`):** All 5 Anthropic official PDFs (`CCDV-F` v1.0 & v1.1, `CCDV-P` v1.0, `CCAR-P` v1.0 & v1.1) remain `pending_local_copy` because outbound HTTP from the agent shell timed out (`task-69`). Domain counts, formats, weights, and `CCDV-P` / `CCAR-P` core task areas are verified via `search_web`, while verbatim alphanumeric task statements (`1.1–8.x` in `CCDV-F`, `8.4` in `CCDV-P`, `1.1–7.x` codes in `CCAR-P`) remain `Needs direct PDF verification`.
2. **`memory_20250818` & Compaction on Google-Managed Vertex AI:** Conflicting signals exist between `platform.claude.com` summaries and community proxy errors on older regional endpoints; mark as version/endpoint-sensitive.
3. **Exact `anthropic==2.14.0` Native OTel Opt-Out Flag & `messages.parse(output_config=...)` Kwarg:** Verify against installed `anthropic==2.14.0` and `mcp==2.3.0` packages when creating the Stage 3/6 Python environment (`pyproject.toml`).
