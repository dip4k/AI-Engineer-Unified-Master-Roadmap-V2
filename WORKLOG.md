# Curriculum Work Log

Maintained by the Curriculum Architect / Orchestrator. Every stage transition, research checkpoint, batch decision, blocker, and validation run is recorded here.

---

## Checkpoint 0 — Repo Setup & Stage 0 Baseline Audit (2026-11-30)

- **Stage:** Stage 0 (Inventory / Baseline) + Generic Gemini & Claude Repo Setup
- **Completed:**
  - Inspected existing repository (`README.md`, `.gitignore`, `AI_Engineer_Unified_Master_Roadmap_V2.md`, `Antigravity_Claude_Master_Curriculum_Generation_Instructions_V2.md`, `git log`).
  - Configured shared and platform-specific agent files: `AGENTS.md`, `GEMINI.md`, `CLAUDE.md`, `.agents/skills/curriculum-orchestration/SKILL.md`, and 8 specialist agent definitions under `.claude/agents/`.
  - Created `RESEARCH/BASELINE-AUDIT.md`, `CURRICULUM-MANIFEST.yaml`, and `WORKLOG.md`.
- **Key Baseline Findings:**
  - Repository starts clean with only the V2 roadmap and operating guide untracked; no study guides, scripts, or certification prep files exist yet.
  - Identified 4 items to reconcile during Stage 1/2 before locking the curriculum: (1) M00–M14 vs. 01–12 directory mapping, (2) 19-heading vs. 12-section lesson template unification, (3) CCAR-P v1.0 vs. v1.1 effective-date labeling (through 6 Dec 2026 vs. 7 Dec 2026), and (4) official C#/.NET + Python SDK currency for Anthropic, MCP, Microsoft.Extensions.AI, and Agent SDKs.
- **Next Step:** Launch **Stage 1 — Parallel Read-Only Research** across the 9 independent research domains defined in the operating guide. Do NOT begin lesson generation until research is reconciled and curriculum scope/sequence are locked.

## Policy Update (2026-11-30)
- **User Directive 1:** Certification prep materials (`CERTIFICATION-PREP/` for `CCDV-P` and `CCAR-P`) must use **Python** for code/SDK/artifact examples and prioritize **easy-to-understand**, plain-language explanations.
- **User Directive 2 (Supersedes C#/.NET default):** **Python** is now the default language across the **entire repository** (modules `M00`–`M14`, code snippets, labs, practice exercises, project ladder `P0`–`P6`, capstone, and certification prep). Updated `AGENTS.md`, `.claude/agents/module-author.md`, `.claude/agents/certification-mapper.md`, `.agents/skills/curriculum-orchestration/SKILL.md`, and `CURRICULUM-MANIFEST.yaml`.

---

## Checkpoint 1 — Stage 1 Parallel Research & Stage 2 Synthesis Complete (2026-11-30)

- **Stage:** Stage 1 (Complete) → Stage 2 (Synthesis Complete; Awaiting Scope/Sequence Lock)
- **Completed:**
  - Completed all 9 parallel read-only `research` subagent briefs covering AI/ML foundations, RAG/data lifecycle, app/context architecture, MCP/agents/coding-agents, evals/security/governance, observability/SRE/cost/serving, multimodal AI, `CCDV-P` & `CCAR-P` certifications, and comparative gap analysis against `dip4k/senior-engineer-to-ai-engineer-roadmap`, `roadmap.sh`, FSDL, and LLM Zoomcamp.
  - Tested outbound direct HTTP from local shell (`task-69`): timed out on `raw.githubusercontent.com` and `cc.sj-cdn.net`; recorded honestly in `RESEARCH/SOURCE-LEDGER.md` (`62` curated source entries, `SRC-001`–`SRC-062`).
  - Created `RESEARCH/CURRICULUM-GAP-AUDIT.md` reconciling internal V2 drift (`M00`/`M13`/`M14` omissions in §2/§9/§10, `M01`/`M05`/`M10` title-vs-syllabus gaps), `CCAR-P` pre-Dec-7 vs Dec-7 blueprint weights, Python-default standardization, canonical module ownership boundaries, and prioritized technical gaps.
  - Updated `CURRICULUM-MANIFEST.yaml` with `source_ids`, batch assignments (`Batch 1`–`Batch 6`), and proposed file ownership.
- **Open Uncertainties / Gate Before Stage 3:**
  - Direct PDF extraction for `CCDV-P` / `CCAR-P` verbatim task lists (`1794947325`, `1794946331`, `1794946420`) could not be run from the local network-restricted shell; weights, formats, and `CCDV-P` subdomains `1.1–8.4` are verified via `search_web`.
  - Awaiting user approval on the locked curriculum scope (`M00`–`M14` in Python), `CCAR-P` Dec-7 primary blueprint choice (with pre-Dec-7 delta appendix), and generation plan before creating Stage 3 scaffolding and beginning Stage 4 Batch 1 authoring.

---

## Checkpoint 1.5 — Semantic Multi-Provider Cert Layout, `CCDV-F` Addition & Verification Pass (2026-11-30)

- **User Directives Applied:**
  - Established semantic multi-provider certification hierarchy under `CERTIFICATION-PREP/<provider>/<cert-slug>/` (`CERTIFICATION-PREP/README.md`, `CERTIFICATION-PREP/BLUEPRINT-VERSION-LOG.md`) to support Anthropic now and OpenAI, Gemini, GitHub Copilot, etc. in the future.
  - Created `CERTIFICATION-PREP/anthropic/official-guides/` for local archived vendor exam PDFs (`README.md` tracks source URLs and expected filenames).
  - Added **Claude Certified Developer – Foundations (`CCDV-F`)** under `CERTIFICATION-PREP/anthropic/claude-certified-developer-foundations/`.
- **Completed Stage 1.5 Verification Pass:**
  - Verified `CCDV-F` (`v1.0` through 6 Dec 2026, ~53 items; `v1.1` effective 7 Dec 2026, 70 items, `$125`, 8 domains `17/20/8/10/12/15/8/10`), resolved `CCDV-P` Domain 6 (`6.1–6.2` only, no `6.3`), and reconciled `CCAR-P` `v1.0` vs `v1.1` (`1794946331` vs `1794946420`). Updated `CERTIFICATION-PREP/anthropic/official-guides/README.md` and `CERTIFICATION-PREP/BLUEPRINT-VERSION-LOG.md` with all 5 official PDF URLs and local filenames.
  - Verified exact Python APIs and breaking 2026 details: `mcp==2.3.0` (`FastMCP -> MCPServer`, `streamablehttp_client -> streamable_http_client`), `anthropic==2.14.0` (`output_format=` on `.parse()`/`.stream()` vs `output_config.format` on `.create()`, built-in OTel duplicate-span trap with `opentelemetry-instrumentation-genai-anthropic`, no `Idempotency-Key` on `/v1/messages`), 4 exact prompt-caching token minimums (`512/1024/2048/4096`), `claude-sonnet-4-5` retired `2026-11-30`, `compact-2026-09-04`, Microsoft Foundry `400` exclusions, Vision `28x28` patches, `ragas 0.4.x` collections API, `docling 2.154.0`, `ClaudeSDKClient` `await .query()` + `receive_response()`, `langgraph 1.2.24`, `temporalio 1.35.0`, `open-telemetry/semantic-conventions-genai v0.1.0`, OWASP LLM `2026-08-04` / Agentic `2025-12-09` / MCP Phase 3 Beta, Deepgram `Nova-3` vs `Flux`, Illinois BIPA `740 ILCS 14/`, GDPR Art. 9, and `dip4k` token-bucket reservation/settlement + WAL-before-side-effect patterns.
  - Enhanced `RESEARCH/SOURCE-LEDGER.md` (`SRC-001`–`SRC-069`), `RESEARCH/CURRICULUM-GAP-AUDIT.md`, and `CURRICULUM-MANIFEST.yaml`.
- **Gate:** Ready for user confirmation to lock scope/sequence and proceed to **Stage 3 (Scaffold & Validators)** + **Stage 4 Batch 1 (`M00`, `M01`, `M02`)**.

---

## Checkpoint 3 — Official PDFs Archived Locally & Curriculum Scope Locked (2026-11-30)

- **Official PDFs Downloaded & Verified (`CERTIFICATION-PREP/anthropic/official-guides/`):**
  - `Claude_Certified_Developer-Foundations_Exam_Guide_v1_0.pdf` (387,955 B, `sha256:8C52679323CB`)
  - `Claude_Certified_Developer_-_Foundations_Exam_Guide_Updated_Dec_7.pdf` (166,887 B, `sha256:4E1DC064795D`)
  - `Claude_Certified_Developer-Professional_Exam_Guide.pdf` (167,422 B, `sha256:189ACCDCB26D`)
  - `Claude_Certified_Architect_-_Professional_Exam_Guide.pdf` (159,023 B, `sha256:3DD2A14E3613`)
  - `Claude_Certified_Architect_-_Professional_Exam_Guide_Updated_Dec_7.pdf` (183,200 B, `sha256:D5E286BCC2E2`)
- **PDF-Verified Blueprint Clarifications:**
  - Both `CCAR-P` PDFs print `Version 1.1` on the cover (`1794946331` = Nov 2026 registration/support update, 63 items; `1794946420` = Dec 7 2026 revised objectives/sample items, 70 items).
  - Official PDFs use named skill headings (e.g., `Multi-Agent Orchestration`, `Organization-Wide Coding Agent Configuration`) rather than `1.1–8.4` numeric codes.
- **Scope Locked (`CURRICULUM-MANIFEST.yaml` -> `curriculum_locked: true`):**
  - Full `M00`–`M14` syllabus in Python (`3.12+` compatible; host `Python 3.14.7`, `pydantic` installed, `unittest` + `pytest`-compatible tests).
  - Certifications: `CCDV-F` (v1.1 Dec 7 primary + v1.0 delta), `CCDV-P` (v1.0), `CCAR-P` (Dec 7 primary + Nov 2026 delta) under `CERTIFICATION-PREP/anthropic/<cert-slug>/`.
- **Next Execution (Sequential Subagent Decomposition):** Stage 3A (`integration-editor`: root docs) -> Stage 3B (`integration-editor`: `00-LEARNING-GUIDE/`) -> Stage 3C (`integration-editor`: `scripts/` + CI) -> Stage 4 Batch 1 (`module-author` sequential on `M00`, `M01`, `M02`) -> Batch 1 sequential read-only reviews & validation.

---

## Checkpoint 4 — Stage 3 Scaffold, Learning Guide & Validation CI Complete (2026-11-30)

- **Stage 3A Complete (`117dc529`):** Created/updated `README.md`, `ROADMAP.md`, `CONTRIBUTING.md`, `CHANGELOG.md` (65 internal links checked, 0 broken).
- **Stage 3B Complete (`4c3c5e56`):** Created all 7 files under `00-LEARNING-GUIDE/` (54 internal links checked, 0 broken).
- **Stage 3C Complete (`f1595c2a`):** Created pure-Python stdlib validators (`scripts/validate-links.py`, `scripts/validate-curriculum.py`, `scripts/verify-labs.py`) and `.github/workflows/curriculum-validation.yml`.
- **Stage 3 Validation Output (All Exit 0):**
  - `validate-links.py`: `files_scanned=32, links_checked=145, failures=0`
  - `validate-curriculum.py`: `core_files=17, modules_expected=15, authored_modules_checked=0, certs_expected=3, md_scanned=16, failures=0`
  - `verify-labs.py`: `py_files_checked=0, compile_failures=0, test_suites=0, test_failures=0`
- **Next:** Stage 4 Batch 1 sequential module authoring (`M00` -> `M01` -> `M02`) followed by independent read-only review and repair.

---

## Checkpoint 5 — Stage 4 Batch 1 (`M00`, `M01`, `M02`) Complete, Reviewed & Validated (2026-11-30)

- **Sequential Module Authoring Complete:**
  - `M00` (`00-LEARNING-GUIDE/Prerequisite-Bridge/`): 12-section guide, `pyproject.toml`, `diagnostic_check.py`, `tests/test_diagnostic.py` (12 tests).
  - `M01` (`01-LLM-FOUNDATIONS/`): 12-section guide, `benchmark_harness.py` (`P0` Model Selection Memo), `tests/test_benchmark_harness.py` (8 tests).
  - `M02` (`02-PROMPT-ENGINEERING/`): 12-section guide, `prompt_toolkit.py` (`P1` foundation), `tests/test_prompt_toolkit.py` (15 tests).
- **Independent Read-Only Reviews (All `PASS`):**
  - `technical-reviewer` (`07264897`): `M00`–`M02` all `PASS` (`4–5/5` across Mechanism, Engineering, Trade-offs, Production, Sources); flagged 3 Medium + 4 Low polish items.
  - `pedagogy-reviewer` (`9b8e32dc`): `M00`–`M02` all `PASS` (`4–5/5` across Concept Clarity, Coverage, Progression, Exercises, Assessment); flagged 6 Low polish items.
  - `source-link-auditor` (`900c6e4d`): `M00`–`M02` all `PASS` (0 broken links, 0 ledger mismatches, 0 placeholders).
- **Repairs & Validator Fix:**
  - `integration-editor` (`27a2ba02`) applied all 10 Medium/Low fixes across `M00`–`M02`.
  - Orchestrator updated `scripts/verify-labs.py` to isolate each `tests/` suite in its own subprocess so `sys.modules["tests"]` does not collide across modules.
- **Final Observed Validation (All Exit 0):**
  - `python scripts/validate-links.py`: `files_scanned=35, links_checked=181, failures=0`
  - `python scripts/validate-curriculum.py`: `core_files=17, modules_expected=15, authored_modules_checked=3, certs_expected=3, md_scanned=19, failures=0`
  - `python scripts/verify-labs.py`: `py_files_checked=9, compile_failures=0, test_suites=3, test_cases_run=35, test_failures=0`
- **Next:** Ready to begin **Stage 4 Batch 2 (`M03 — Context Engineering` & `M04 — Data Engineering, Embeddings & RAG`)**.
- **Session Continuity:** Created `SESSION-HANDOFF.md` and `.claude/skills/curriculum-orchestration/SKILL.md` so any new Antigravity/Gemini or Claude Code session can resume directly from Batch 2.

---

## Checkpoint 6 — Stage 4 Batch 2 (`M03`, `M04`) & Frontier Resources Complete, Reviewed & Validated (2026-11-30)

- **Analysis Pass & Frontier Resource Update:**
  - Ran parallel read-only `research` subagents via `search_web` for `M03`, `M04`, and top AI lab portals (Anthropic, OpenAI, Google/DeepMind, Meta AI, Microsoft).
  - Updated `RESEARCH/SOURCE-LEDGER.md` (`SRC-009` `claude-sonnet-4-6` `1,024` vs `claude-opus-4-6` `4,096` floor, `SRC-042` `pgvector` Python `0.5.1` / Postgres `0.8.7` + `CVE-2026-3172` + Qdrant `AcornSearchParams`, `SRC-044` LazyGraphRAG `~0.1%` indexing cost, and added `SRC-070`–`SRC-078` frontier portals).
  - Updated `README.md` with live `M00`–`M04` status and the **Frontier AI Engineering Resources (Top Labs & Official Guides)** table.
- **Sequential Module Authoring Complete:**
  - `M03` (`03-CONTEXT-ENGINEERING/`): 12-section guide, `context_manager.py` (budget assembler, prompt-cache layout validator, `CoALAMemoryStore` with `memory_20250818` + PII redaction/TTL/consent, `SafeCompactionGuard`), `tests/test_context_manager.py` (11 tests).
  - `M04` (`04-RAG-AND-KNOWLEDGE-SYSTEMS/`): 12-section guide, `rag_pipeline.py` (`P2` structure-aware chunker, CDC versioning + SHA-256 dedup, BM25 + dense/MRL + RRF, pre-filter vs post-filter ACLs, reranker, GDPR tombstones, IR metrics, Citations coordinate validation & abstention), `tests/test_rag_pipeline.py` (12 tests).
- **Independent Read-Only Reviews & Repairs:**
  - `technical-reviewer` (`19870892`), `pedagogy-reviewer` (`0ddc4224`), `source-link-auditor` (`02ba44a3`): `M04` `PASS` across all 3; `M03` `PASS` on Technical/Pedagogy and `FAIL` on `source-link-auditor` due to 4 `SRC-*` misattributions in `03-CONTEXT-ENGINEERING/README.md` (`SRC-052`, `SRC-010`, `SRC-070`, `SRC-072`) + `SRC-011` URL mismatch.
  - Applied all `SRC-*` repairs, pedagogy distractor/decision-rule polish, `Lesson-Template.md` `pgvector<0.6` pin, and added `tests/__init__.py` in `M03`/`M04` for root `unittest discover`.
- **Final Observed Validation (All Exit 0):**
  - `python scripts/validate-links.py`: `files_scanned=39, links_checked=255, failures=0`
  - `python scripts/validate-curriculum.py`: `core_files=17, modules_expected=15, authored_modules_checked=5, certs_expected=3, md_scanned=22, failures=0`
  - `python scripts/verify-labs.py`: `py_files_checked=15, compile_failures=0, test_suites=5, test_cases_run=58, test_failures=0`
- **Next:** Ready to begin **Stage 4 Batch 3 (`M05 — AI Application Architecture, APIs, Tool Calling, Integrations & MCP` & `M06 — AI Workflows, Agents & Orchestration`)**.

---

## Checkpoint 7 — Stage 4 Batch 3 (`M05`, `M06`) Complete, Reviewed & Validated (2026-11-30)

- **Analysis Pass:**
  - Ran parallel read-only `research` subagents via `search_web` for `M05` (`mcp==2.3.0`, MCP `2026-07-28`, SSE streaming, `tool_search`, PTC, async `202`, HAX `G2`/`G10`/`G11`) and `M06` (`claude-agent-sdk` `0.2.x`, Claude Managed Agents `managed-agents-2026-04-01`, `langgraph 1.2.24` + `PostgresSaver 3.2.1`, Microsoft Agent Framework `v1.0 GA` PyPI `agent-framework`).
  - Updated `RESEARCH/SOURCE-LEDGER.md` (`SRC-018` `claude-agent-sdk` `0.2.x` & Managed Agents parity nuance; `SRC-050` PyPI `agent-framework` / `agent-framework-core` package correction).
- **Sequential Module Authoring Complete:**
  - `M05` (`05-TOOLS-API-AND-MCP/`): 12-section guide, `tool_gateway.py` (`P3` Claims & Customer MCP Tool Gateway: strict schema + approval gate, `IdempotencyStore`, `202 Accepted` polling, `SSEStreamParser` with mid-stream `event: error`, `tool_search` + Foundry PTC parity, MCP `2026-07-28` `Origin`/`server/discover`/MRTR), `tests/test_tool_gateway.py` (13 tests).
  - `M06` (`06-AGENTS-AND-ORCHESTRATION/`): 12-section guide, `claims_orchestrator.py` (`P3` `ClaimsTriageWorkflow`, `BoundedClaimsAgent` with step/token/fingerprint loop bounds + adaptive thinking `tool_choice` guard, `PermissionEvaluator` 6-stage `claude-agent-sdk` order, `HITLInterruptManager` + `IdempotentSideEffectGuard` for LangGraph `interrupt()`/`Command(resume=...)` node re-execution), `tests/test_claims_orchestrator.py` (14 tests).
- **Independent Read-Only Reviews & Repairs:**
  - `technical-reviewer` (`6697f487`), `pedagogy-reviewer` (`fffc1783`), `source-link-auditor` (`74142644`): `PASS` on both `M05` and `M06` (`5/5` across all technical criteria; `4–5/5` pedagogy).
  - Applied polish repairs: trimmed unused `SRC-015` from `M05` header, linked `M06` directly in `M05`, added CLI/A2A/REST row to `M05` Decision Guide, expanded per-option distractor rationales in `M05` and `M06`, added monitoring alert to `M06` Scenario 4, and removed unused `importlib.util` in `M06` tests.
- **Final Observed Validation (All Exit 0):**
  - `python scripts/validate-links.py`: `files_scanned=41, links_checked=292, failures=0`
  - `python scripts/validate-curriculum.py`: `core_files=17, modules_expected=15, authored_modules_checked=7, certs_expected=3, md_scanned=24, failures=0`
  - `python scripts/verify-labs.py`: `py_files_checked=21, compile_failures=0, test_suites=7, test_cases_run=85, test_failures=0`
- **Next:** Ready to begin **Stage 4 Batch 4 (`M07 — Evaluation Engineering`, `M08 — AI Security & Governance`, `M09 — Observability & SRE`)**.

---

## Checkpoint 8 — Stage 4 Batch 4 (`M07`, `M08`, `M09`) Complete, Reviewed, Security-Verified & Validated (2026-12-01)

- **Analysis Pass:**
  - Ran 3 parallel read-only `research` subagents via `search_web` verifying `M07` (`Task`/`Trial`/`Transcript`/`Outcome`/`Grader`, `pass@k` vs. `pass^k`, `ragas 0.4.x` collections API, `ranx 0.3.21`, judge biases + Cohen's κ, BIG-bench canary GUIDs), `M08` (OWASP LLM `2026-08-04` `LLM01–10:2026`, Agentic `ASI01–10` Least Agency, MCP `MCP01–10:2025`, CaMeL Dual-LLM Quarantine `arXiv:2503.18813`, Anthropic ZDR/Batch 29d/Covered Models 30d/EFS Beta, NIST AI 600-1, MITRE ATLAS `AML.T0051`, EU AI Act `2026/1744`), and `M09` (OTel `semantic-conventions-genai v0.1.0`, `anthropic>=1.14` duplicate-span trap + `ANTHROPIC_OPEN_TELEMETRY=false`, Collector `transform`/`redaction`, `429` spend-cap vs. quota vs. mid-stream SSE `529`, Google SRE `14.4x`/`6x` burn rates, `tenacity` + external retry budgets).
- **Sequential Module Authoring Complete:**
  - `M07` (`07-EVALUATION-ENGINEERING/`): 12-section guide, `eval_harness.py` (`P4` Quality Release Gate), `tests/test_eval_harness.py` (14 tests).
  - `M08` (`08-AI-SECURITY-AND-GOVERNANCE/`): 12-section guide, `security_controls.py` (`P4` Dual-LLM Quarantine, ABAC, MCP SHA-256 hash pinning, ZDR/EFS checker, output exfil guard, red-team suite), `tests/test_security_controls.py` (16 tests).
  - `M09` (`09-OBSERVABILITY-AND-SRE/`): 12-section guide, `telemetry_sre.py` (`P5` OTel GenAI `v0.1.0` span builder, duplicate-span detector, Collector scrubber, `429`/`529` classifier, multi-window burn-rate evaluator, fleet retry budget + Full Jitter), `tests/test_telemetry_sre.py` (14 tests).
- **Independent Read-Only Reviews & Security Re-Verification:**
  - `technical-reviewer` (`ab302e81`), `pedagogy-reviewer` (`b3da388d`), `source-link-auditor` (`e2e10cd0`): `PASS` on `M07`–`M09` (`5/5` across all technical criteria; `4–5/5` pedagogy).
  - `security-reviewer` (`a4ebaf12`): Flagged 1 High (`_is_allowed_host()` userinfo+port URL bypass), 1 Medium (defense-in-depth heuristic labeling + conflicting `$` amounts + image regexes), and 3 Low items. All repaired (`urlsplit` check, `max()` + `conflicting_amounts`, expanded image regexes, `EFS` scope warning, recursive `_scrub_value`, `M07` online eval subsection + `bool` guard, `M09` headerless `429` fix) and re-verified **`PASS`** by `security-reviewer` (`9e5c8c24`).
- **Final Observed Validation (All Exit 0):**
  - `python scripts/validate-links.py`: `files_scanned=44, links_checked=343, failures=0`
  - `python scripts/validate-curriculum.py`: `core_files=17, modules_expected=15, authored_modules_checked=10, certs_expected=3, md_scanned=27, failures=0`
  - `python scripts/verify-labs.py`: `py_files_checked=30, compile_failures=0, test_suites=10, test_cases_run=129, test_failures=0`
- **Next:** Ready to begin **Stage 4 Batch 5 (`M10 — Cost, Latency, Performance & Scale`, `M11 — Advanced Agents & Durability`, `M12 — Coding Agents & AI SDLC`)**.

---

## Checkpoint 9 — Stage 4 Batch 5 (`M10`, `M11`, `M12`) Complete, Reviewed & Validated (2026-12-01)

- **Analysis Pass & Source Ledger Updates:**
  - Ran 3 parallel read-only `research` subagents via `search_web` verifying `M10` (`claude-haiku-5-5` `100K` `5x` cliff, `0.05x` Sonnet/Opus 5.5 vs `0.1x` Haiku 5.5 cache reads, Batch `0.5x` multiplicative stacking, cache-aware ITPM exclusion, vLLM V1 / PagedAttention, FrugalGPT/RouteLLM, token-bucket reservation + settlement, semantic cache risks), `M11` (`temporalio 1.37.0` Event History deterministic replay, `@workflow.update` + `@<fn>.validator`, Saga compensation, WAL-before-side-effect, multi-agent isolation), and `M12` (Claude Code 5-tier settings precedence, 6 permission modes + `Shift+Tab` cycle, Hooks exit code `2` + `on_failure="block"`, `SKILL.md` progressive disclosure, `--worktree`, `-p` headless JSON/`stream-json`, Experimental Agent Teams).
  - Updated `RESEARCH/SOURCE-LEDGER.md` (`SRC-009` `0.05x` Sonnet/Opus 5.5 cache-read rate; `SRC-049` `temporalio 1.37.0`).
- **Sequential Module Authoring Complete:**
  - `M10` (`10-COST-LATENCY-AND-SCALE/`): 12-section guide, `cost_latency_engine.py` (`P5` pricing/stacking calculator, cache-aware ITPM, `TokenBucketRateLimiter` reserve/settle, `TenantSafeSemanticCache`, `CascadeModelRouter`, TTFT/TPOT latency summary), `tests/test_cost_latency_engine.py` (9 tests).
  - `M11` (`11-ADVANCED-AGENTS-AND-DURABILITY/`): 12-section guide, `durable_agents.py` (`P6` `WriteAheadLog`, `DeterministicWorkflowContext` + `verify_workflow_replay`, `SagaCoordinator`, `IsolatedMultiAgentInvestigator` + `should_use_multi_agent`), `tests/test_durable_agents.py` (9 tests).
  - `M12` (`12-CODING-AGENTS-AND-AI-SDLC/`): 12-section guide, `coding_fleet.py` (`P6` `SettingsPrecedenceResolver`, `HookEvaluator`, `SkillRegistry`, `WorktreeFleetCoordinator`, `HeadlessRunConfig`, `DeterministicCIGate`), `tests/test_coding_fleet.py` (12 tests).
- **Independent Read-Only Reviews & Repairs:**
  - `technical-reviewer` (`ee1e3ac9`), `pedagogy-reviewer` (`c531d171`), `source-link-auditor` (`7f0a344d`): `PASS` on all three (`5/5` across all technical criteria; `4–5/5` pedagogy).
  - Applied polish repairs: fixed `M10` metadata Tier (`Engineering`), linked `M11` from `M10` and `M12` from `M11`, and expanded per-option distractor rationales across `M10`, `M11`, and `M12`.
- **Final Observed Validation (All Exit 0):**
  - `python scripts/validate-links.py`: `files_scanned=47, links_checked=398, failures=0`
  - `python scripts/validate-curriculum.py`: `core_files=17, modules_expected=15, authored_modules_checked=13, certs_expected=3, md_scanned=30, failures=0`
  - `python scripts/verify-labs.py`: `py_files_checked=39, compile_failures=0, test_suites=13, test_cases_run=159, test_failures=0`
- **Next:** Ready to begin **Stage 4 Batch 6 (`M13 — Multimodal AI Applications` & `M14 — Model Adaptation, Fine-Tuning & Open-Weight Models`)**.

---

## Checkpoint 10 — Stage 4 Complete: Batch 6 (`M13`, `M14`) Complete, Reviewed & Validated (2026-12-01)

- **Analysis Pass:**
  - Ran 2 parallel read-only `research` subagents via `search_web` verifying `M13` (Claude `28x28` patches `1568px`/`2576px`, PDF `600p`/`100p`, `128MB` 1st-party vs. `30MB` Vertex / `3.75MB` raw or `5MB` b64 Bedrock, Gemini `1000p` PDF + `30m` diarization silent truncation + `1 FPS`/agentic video, OpenAI `512x512` tiles + `2027-02-26` speech shutdown, Deepgram `Nova-3` vs `Flux`, BIPA `740 ILCS 14/` + SB 2979 + GDPR Art. 9, `OmniDocBench` `ANLS*`/`TEDS`/`IoU`/`WER`/`DER`) and `M14` (`peft 0.22.0`, `trl 1.19.0` + `AsyncGRPOTrainer`, `bitsandbytes 0.50.2`, MinHash/LSH + `n`-gram decontamination, Gemma 4 Apache-2.0 shift vs. Gemma 3 Terms vs. Llama 3.x/4 700M MAU + EU multimodal restriction, `vLLM` multi-LoRA `--enable-lora`).
- **Parallel Module Authoring Complete (Disjoint Single-Owner Scopes):**
  - `M13` (`13-MULTIMODAL-AI/`): 12-section guide, `multimodal_intake.py` (`compute_claude_vision_tokens`, `compute_openai_vision_tokens`, `validate_multimodal_payload`, `ASRPipelineSelector`, `sanitize_pdf_spans`, `WER`/`ANLS*`/`DER`/`IoU`, `route_claim_intake`), `tests/test_multimodal_intake.py` (15 tests).
  - `M14` (`14-MODEL-ADAPTATION/`): 12-section guide, `adaptation_advisor.py` (`recommend_adaptation_strategy`, `DatasetHygienePipeline`, `LicenseComplianceEvaluator`, `estimate_lora_vram_and_tco`, `evaluate_catastrophic_forgetting`), `tests/test_adaptation_advisor.py` (10 tests).
- **Independent Read-Only Reviews & Repairs:**
  - `technical-reviewer` (`89951632`), `pedagogy-reviewer` (`c7c88cdd`), `source-link-auditor` (`98e57352`): `PASS` on both `M13` and `M14` (`5/5` across all technical criteria; `4–5/5` pedagogy).
  - Applied polish repairs: smoothed `M13` Section 4.1 math prose, added Section 6 Decision rule summary in `M13`, added continued-pretraining scope note in `M14`, and expanded per-option distractor rationales in `M13` (`Q7`, `Q8`, `Q10`) and `M14` (`Q5`, `Q6`, `Q10`).
- **Final Observed Validation (All 15 Modules `M00`–`M14` Complete, All Exit 0):**
  - `python scripts/validate-links.py`: `files_scanned=49, links_checked=434, failures=0`
  - `python scripts/validate-curriculum.py`: `core_files=17, modules_expected=15, authored_modules_checked=15, certs_expected=3, md_scanned=32, failures=0`
  - `python scripts/verify-labs.py`: `py_files_checked=45, compile_failures=0, test_suites=15, test_cases_run=184, test_failures=0`
- **Next:** Ready to begin **Stage 5 — Certification Prep Overlay (`CERTIFICATION-PREP/anthropic/` for `CCDV-F`, `CCDV-P`, `CCAR-P`)**.

---

## Checkpoint 12 — Visuals, Progressive Disclosure & Narrative Flow Standards Codified in Agent Specs & Handoff (2026-12-01)

- **Benchmark & Visual Audit:**
  - Audited 18 core Markdown files (`README.md`, `ROADMAP.md`, `Prerequisite-Map.md`, `M00`–`M14`): found only `1` Mermaid diagram repo-wide, `0` code blocks in §4–§5 of `M08`/`M11`, inline `SRC-xxx` clutter in §1–§5, and taxonomy tables preceding narrative stories.
  - Benchmarked pedagogy against Chip Huyen, Andrej Karpathy, Sebastian Raschka, Eugene Yan, Hamel Husain, Anthropic Engineering, 3Blue1Brown, FSDL, and LLM Zoomcamp.
- **Agent Guidelines, Skills, Template, Validator & Subagent Specs Updated:**
  - Upgraded `scripts/validate-curriculum.py` to validate **topic-driven adaptive module structure** (`>=4` H2 sections + 4 core pedagogical anchors: Motivation/Objectives, Mechanics/Patterns, Hands-on Practice, Assessment) instead of forcing rigid 12-section headings.
  - Reframed `00-LEARNING-GUIDE/Lesson-Template.md` as **Adaptive Module Guide & Fluency Contract** (6 Core Building Blocks; 12-section layout is now an optional default).
  - Updated `AGENTS.md`, `GEMINI.md`, `CLAUDE.md`, `.agents/skills/curriculum-orchestration/SKILL.md`, `.claude/skills/curriculum-orchestration/SKILL.md`, and `.claude/agents/{module-author,pedagogy-reviewer,technical-reviewer,integration-editor}.md` to enforce: (1) **Topic-Driven Adaptive Structure**, (2) **Visuals & Diagrams Standard** (`>=1–2` Mermaid diagrams + `>=1` worked trace/before-after table per module), (3) **Progressive Disclosure ("Hello World" -> Production)**, and (4) **Fluent Narrative Flow & Clean Citation Placement**.
- **Session Continuity:**
  - Recorded the 17-item Stage 4.6 Visuals & Narrative Flow Upgrade Plan and next-session starter prompt in `SESSION-HANDOFF.md`.
- **Next:** Execute **Stage 4.6** (parallel visual/diagram/flow refactor across `README.md`, `ROADMAP.md`, `Prerequisite-Map.md`, and `M00`–`M14`) before **Stage 5 (`CERTIFICATION-PREP/`)**.

---

## Checkpoint 11 — Stage 4.5 Quality, Fluency, Multi-Provider Parity & Agent-Gate Overhaul (2026-12-01)

- **Parallel Audit & Source Expansion:**
  - Ran 5 parallel read-only audit subagents across structure, `M00`–`M14`, and 2026 web freshness, followed by a dedicated 2026 source verification pass adding `SRC-079`–`SRC-097` (`97` total sources in `RESEARCH/SOURCE-LEDGER.md`).
- **Parallel Remediation (6 Disjoint Writers):**
  - **Root & Learning Guide:** Reordered `README.md` for learner-first navigation, cleared all stale `Planned — Stage 4`/`Stage 3C` labels in `ROADMAP.md`, `How-to-Use-This-Curriculum.md`, and `Prerequisite-Map.md`, deduplicated the 24–32 week schedule in `Study-Strategy.md`, standardized `pgvector>=0.4.0,<0.6` (`>=0.8.7` server), `mcp[cli]>=2.3.0,<3`, and stdlib `unittest` (`scripts/verify-labs.py`), and expanded acronyms in `Glossary.md` and `ROADMAP.md`.
  - **`M00`–`M14` Fluency, Staleness & Coverage:** Fixed all remaining `Planned` cross-links, expanded acronyms on first use, added plain-English explanations before formulas/mechanics, trimmed cross-section repetition, fixed **11** Section 12 Q&A distractor mismatches (`M04` Q5/Q8, `M05` Q2/Q4/Q7/Q9/Q10, `M06` Q2/Q4/Q5/Q6/Q8/Q10, `M07` Q10), standardized `adaptation_advisor.py` on `StrEnum`, and added verified 2026 coverage for OpenAI Responses API / `openai-agents`, Google `google-genai` / Interactions API / Gemini 3 & 3.8, Agent2Agent (A2A) `v1.0` & Google ADK, OWASP `ASI01`–`ASI10` & Agent Execution Sandboxing (Firecracker, gVisor, `agent-sandbox`, `srt`), OTel Collector `transform` + `redaction` YAML, Computer Use GUI agents, and Managed Agent Trajectory RFT.
  - **Agent Guidelines, Skills & Subagent Specs:** Upgraded `AGENTS.md`, `GEMINI.md`, `CLAUDE.md`, `.agents/skills/curriculum-orchestration/SKILL.md`, `.claude/skills/curriculum-orchestration/SKILL.md`, and `.claude/agents/*.md` to codify the **Human-First Full-Sentence Rule**, **Zero Cross-Section Repetition Rule**, **Multi-Provider Parity Rule**, **Python & `unittest` Default**, **Q&A Option-to-Rationale Gate**, and **Version Pins & Post-Batch Status-Sync Gate**.
- **Independent Read-Only Verification & Final Validation (All Exit 0):**
  - Two independent read-only `curriculum-reviewer` subagents (`310aaecb`, `69532074`) verified Q&A alignment, `SRC-079`–`SRC-097` citations, and agent-spec synchronization; all flagged repair items (`04-RAG-AND-KNOWLEDGE-SYSTEMS/` Q5/Q8 & stale links, `M00`/`M01`/`M03` stale links, `AGENTS.md` Q&A gate) were fixed before final validation.
  - `python scripts/validate-links.py`: `files_scanned=49, links_checked=520, failures=0`
  - `python scripts/validate-curriculum.py`: `core_files=17, modules_expected=15, authored_modules_checked=15, certs_expected=3, md_scanned=32, failures=0`
  - `$env:NO_PROXY="127.0.0.1,localhost"; python scripts/verify-labs.py`: `py_files_checked=45, compile_failures=0, test_suites=15, test_cases_run=184, test_failures=0`
- **Next:** Ready to begin **Stage 5 — Certification Prep Overlay (`CERTIFICATION-PREP/anthropic/` for `CCDV-F`, `CCDV-P`, `CCAR-P`)**.

---

## Checkpoint 12 — Visuals, Progressive Disclosure & Narrative Flow Standards Codified in Agent Specs & Handoff (2026-12-01)

- **Benchmark & Visual Audit:**
  - Audited 18 core Markdown files (`README.md`, `ROADMAP.md`, `Prerequisite-Map.md`, `M00`–`M14`): found only `1` Mermaid diagram repo-wide, `0` code blocks in §4–§5 of `M08`/`M11`, inline `SRC-xxx` clutter in §1–§5, and taxonomy tables preceding narrative stories.
  - Benchmarked pedagogy against Chip Huyen, Andrej Karpathy, Sebastian Raschka, Eugene Yan, Hamel Husain, Anthropic Engineering, 3Blue1Brown, FSDL, and LLM Zoomcamp.
- **Agent Guidelines, Skills, Template, Validator & Subagent Specs Updated:**
  - Upgraded `scripts/validate-curriculum.py` to validate **topic-driven adaptive module structure** (`>=4` H2 sections + 4 core pedagogical anchors: Motivation/Objectives, Mechanics/Patterns, Hands-on Practice, Assessment) instead of forcing rigid 12-section headings.
  - Reframed `00-LEARNING-GUIDE/Lesson-Template.md` as **Adaptive Module Guide & Fluency Contract** (6 Core Building Blocks; 12-section layout is now an optional default).
  - Updated `AGENTS.md`, `GEMINI.md`, `CLAUDE.md`, `.agents/skills/curriculum-orchestration/SKILL.md`, `.claude/skills/curriculum-orchestration/SKILL.md`, and `.claude/agents/{module-author,pedagogy-reviewer,technical-reviewer,integration-editor}.md` to enforce: (1) **Topic-Driven Adaptive Structure**, (2) **Visuals & Diagrams Standard** (`>=1–2` Mermaid diagrams + `>=1` worked trace/before-after table per module), (3) **Progressive Disclosure ("Hello World" -> Production)**, and (4) **Fluent Narrative Flow & Clean Citation Placement**.
- **Session Continuity:**
  - Recorded the 17-item Stage 4.6 Visuals & Narrative Flow Upgrade Plan and next-session starter prompt in `SESSION-HANDOFF.md`.
- **Next:** Execute **Stage 4.6** (parallel visual/diagram/flow refactor across `README.md`, `ROADMAP.md`, `Prerequisite-Map.md`, and `M00`–`M14`) before **Stage 5 (`CERTIFICATION-PREP/`)**.

---

## Checkpoint 13 — Stage 4.6 Visuals, Progressive Disclosure & Adaptive Flow Complete (2026-12-01)

- **Parallel Visuals & Flow Refactor (6 Disjoint Writers):**
  - Added **33 verified Mermaid diagrams** (`flowchart`, `sequenceDiagram`, `stateDiagram-v2`—quoted special labels, zero HTML tags) across `README.md`, `ROADMAP.md`, `00-LEARNING-GUIDE/Prerequisite-Map.md`, and all 15 modules (`M00`–`M14`).
  - Added worked numerical/trace/before-after tables across `M00`–`M14` (e.g., 3-token prefill/decode trace in `M01`, prefix-layout table in `M03`, RRF/tenant trace in `M04`, `pass@k` vs. `pass^k` decay in `M07`, ZDR/retention matrix in `M08`, multi-window burn rates in `M09`, cache-aware ITPM spike in `M10`, WAL/replay trace in `M11`, 28x28 patch math in `M13`, 8B VRAM/TCO in `M14`) and minimal "Hello World" Python traces in `M01`, `M04`, `M06`, `M08`, and `M11`.
  - Applied topic-driven adaptive ordering in `M08` (concrete Dual-LLM Quarantine + ABAC + MCP Pinning story and 12-line Python trace *before* OWASP lookup tables), cleaned mid-sentence `SRC-xxx` clutter across §§1–5, added narrative bridges, and fixed `M13`/`M14` Q&A distractor rationales.
- **Independent Read-Only Review & Validation (All Exit 0):**
  - `curriculum-reviewer` (`738aa841`): **`PASS`** across all 18 files (`33` Mermaid blocks, `0` HTML tags, progressive disclosure & Q&A verified).
  - `python scripts/validate-links.py`: `files_scanned=49, links_checked=527, failures=0`
  - `python scripts/validate-curriculum.py`: `core_files=17, modules_expected=15, authored_modules_checked=15, certs_expected=3, md_scanned=32, failures=0`
  - `$env:NO_PROXY="127.0.0.1,localhost"; python scripts/verify-labs.py`: `py_files_checked=45, compile_failures=0, test_suites=15, test_cases_run=184, test_failures=0`
- **Next:** Ready to begin **Stage 5 — Certification Prep Overlay (`CERTIFICATION-PREP/anthropic/` for `CCDV-F`, `CCDV-P`, `CCAR-P`)**.

---

## Checkpoint 14 — Stage 5 Certification Prep Overlay (`CCDV-F`, `CCDV-P`, `CCAR-P`) Complete, Reviewed & Validated (2026-12-01)

- **Post-Dec-7 Active Syllabus Alignment:**
  - Applied user directive to strictly use the post-December 7, 2026 syllabus (`v1.1`, 70 items) as the sole active blueprint for `CCDV-F` (`17/20/8/10/12/15/8/10`, 24 skills) and `CCAR-P` (`18/13/21/17/16/7/8`, 39 skills), alongside `CCDV-P` (`v1.0` Effective Nov 2026, 70 items, `17/20/12/10/12/8/11/10`, 25 skills).
- **Parallel Certification Authoring Complete (3 Disjoint Owners):**
  - `CCDV-F` (`CERTIFICATION-PREP/anthropic/claude-certified-developer-foundations/`): 21 files (`README.md`, `Exam-Blueprint.md`, `Coverage-Matrix.md`, `Error-Notebook.md`, `D1`–`D8` Domain Study Guides, `Scenario-Bank/Scenarios.md`, `Artifact-Diagnostics/Diagnostics.md`, `Cheat-Sheets/Quick-Reference.md`, `Refreshers/Pre-Exam-Refresher.md`, `Question-Bank/Questions.md` [32 items], `Mock-Exams/Mock-Exam-1.md` [35 items], `cert_diagnostics.py`, `tests/test_cert_diagnostics.py` [13 tests]).
  - `CCDV-P` (`CERTIFICATION-PREP/anthropic/claude-certified-developer-professional/`): 21 files (`README.md`, `Exam-Blueprint.md`, `Coverage-Matrix.md`, `Error-Notebook.md`, `D1`–`D8` Domain Study Guides, `Scenario-Bank/Scenarios.md`, `Artifact-Diagnostics/Diagnostics.md`, `Cheat-Sheets/Quick-Reference.md`, `Refreshers/Pre-Exam-Refresher.md`, `Question-Bank/Questions.md` [32 items], `Mock-Exams/Mock-Exam-1.md` [35 items], `cert_diagnostics.py`, `tests/test_cert_diagnostics.py` [12 tests]).
  - `CCAR-P` (`CERTIFICATION-PREP/anthropic/claude-certified-architect-professional/`): 20 files (`README.md`, `Exam-Blueprint.md`, `Coverage-Matrix.md`, `Error-Notebook.md`, `D1`–`D7` Domain Study Guides, `Architecture-Scenarios/Scenarios.md`, `Decision-Tradeoffs/Diagnostics.md`, `Cheat-Sheets/Quick-Reference.md`, `Refreshers/Pre-Exam-Refresher.md`, `Question-Bank/Questions.md` [30 items], `Mock-Exams/Mock-Exam-1.md` [35 items], `cert_diagnostics.py`, `tests/test_cert_diagnostics.py` [12 tests]).
- **Independent Read-Only Reviews & Repairs:**
  - `CCDV-P` (`515bd767`) and `CCAR-P` (`b290bb03`): **`PASS`** on initial review (`0` issues).
  - `CCDV-F` (`539a229d`): Flagged 2 technical accuracy fixes (`D5-Model-Selection-and-Optimization.md:58` `1760` -> `1700`, `Question-Bank/Questions.md:263` `4,096` -> `2,048` for `claude-opus-4-7`); both repaired and re-verified **`PASS`**.
- **Final Observed Validation (All Exit 0):**
  - `python scripts/validate-links.py`: `files_scanned=102, links_checked=988, failures=0`
  - `python scripts/validate-curriculum.py`: `core_files=17, modules_expected=15, authored_modules_checked=15, certs_expected=3, md_scanned=85, failures=0`
  - `$env:NO_PROXY="127.0.0.1,localhost"; python scripts/verify-labs.py`: `py_files_checked=54, compile_failures=0, test_suites=18, test_cases_run=221, test_failures=0`
- **Next:** Ready to begin **Stage 6 — Integrated Capstone (`CAPSTONE/Enterprise-Insurance-Claims-AI/`) & Portfolio (`PORTFOLIO/`)**.

---

## Checkpoint 15 — Stage 5.5 Certification Prep Depth, 6-Exam Expansion & 4-Part Rationales Complete (2026-12-01)

- **Official Docs & Benchmark Verification:**
  - Verified current Anthropic platform behavior (`https://platform.claude.com/` / `https://docs.anthropic.com/`) and exam-prep depth against `https://github.com/dip4k/claude_cert_architect_foundation_prep`: added parameter-driven cache invalidation (`effort`/`citations`/`tool_choice`), `ThinkingBlock` signature preservation, `stop_reason == "pause_turn"`, `tool_choice` `"auto"`/`"none"` with thinking, `isError` vs. `is_error` (`0` search hits = `isError: false`), `PreToolUse` (`deny > defer > ask > allow`, fail-closed timeout, tool-name-only matchers), `PostToolUse` output normalization, flat hub-and-spoke subagents (`[]` empty memory, `"Agent"` in `allowedTools`), `context: fork`, `Case Facts` pinning, `3-stage Edit Fallback`, `.mcp.json` (`${ENV_VAR}`) vs. `~/.claude.json`, and `dontAsk` vs. `bypassPermissions`.
- **Content, Scenario & Mock-Exam Upgrades (`CCDV-F`, `CCDV-P`, `CCAR-P`):**
  - Fixed `CCAR-P` cache-floor mismatches (`haiku-4-5` = `4,096`), `CCAR-P` `S6` compaction conflict (`compact-2026-09-04` + `clear_tool_uses_20250919`), and `CCDV-P` / `CCAR-P` `Mock-Exam-1.md` answer distributions; added **Exam Distractor Traps & Constraint-Flip Twisters** and **Look-Alike Pairs & Red-Flag Elimination Filters** across all three tracks.
  - Rewrote all **63 scenarios** (`22` `CCDV-F`, `20` `CCDV-P`, `21` `CCAR-P`) into full multi-constraint case studies with key facts, winning decisions, 4-option distractor breakdowns, and follow-up twisters.
  - Expanded each certification track to **6 full 35-item weighted mock exams** (`Mock-Exam-1.md`–`Mock-Exam-6.md`, `15` new exams) and upgraded all **724 items** across `21` question/mock files to 4-part rationales (**Domain & Main Topic**, **Why Correct**, **Why Other Options Are Incorrect** per letter, **When to Pick Which** exam hint).
- **Agent & Handoff Governance Upgrade:**
  - Updated `AGENTS.md`, `.agents/skills/curriculum-orchestration/SKILL.md`, `.claude/skills/curriculum-orchestration/SKILL.md`, `.claude/agents/certification-mapper.md`, `SESSION-HANDOFF.md`, and `WORKLOG.md` to codify the cert-prep quality contract, verified technical facts, and GitHub-portable link rule (zero local/absolute paths).
- **Final Observed Validation (All Exit 0):**
  - `python scripts/validate-links.py`: `files_scanned=117, links_checked=1027, failures=0`
  - `python scripts/validate-curriculum.py`: `core_files=17, modules_expected=15, authored_modules_checked=15, certs_expected=3, md_scanned=100, failures=0`
  - `$env:NO_PROXY="127.0.0.1,localhost"; python scripts/verify-labs.py`: `py_files_checked=54, compile_failures=0, test_suites=18, test_cases_run=221, test_failures=0`
- **Next:** Ready to begin **Stage 6 — Integrated Capstone (`CAPSTONE/Enterprise-Insurance-Claims-AI/`) & Portfolio (`PORTFOLIO/`)**.

---

## Checkpoint 16 — Anthropic Certification Curriculum Quality Upgrade Complete & QA-Verified (2026-12-01)

- **Baseline Audit & Blueprint Sync:**
  - Verified all 3 scoped Anthropic certifications (`CCDV-F` v1.1 Dec 7, `CCDV-P` v1.0 Nov 2026, `CCAR-P` v1.1 Dec 7) against archived official PDFs and live docs; added missing Exam Logistics table to `CCDV-P/Exam-Blueprint.md` and updated stale singular mock-exam references in all three `README.md` files.
  - Fixed `CCAR-P/cert_diagnostics.py` and `tests/test_cert_diagnostics.py` cache-floor constants (`haiku_4_5: 4096`, `opus_4_5: 4096`, `opus_4_7: 2048`, `sonnet_4_6/4_8: 1024`, `5.2/5.5: 512`), plus `Mock-Exam-1.md`, `Mock-Exam-3.md`, `Mock-Exam-6.md` (`M8` Haiku 5.5 `>100K` tier cliff), and `CCAR-P/Error-Notebook.md`.
- **23 Domain Study Guides & 11 Supporting Files Upgraded:**
  - Upgraded all 23 `Domain-Study-Guides/*.md` (`CCDV-F` D1–D8, `CCDV-P` D1–D8, `CCAR-P` D1–D7) to full 11-section human-expert guides with Named Skills + Objective Coverage Maps, Prerequisites, Mermaid Mental Models, deep skill explanations, progressive Python 3.12+ worked examples, 3+ Constraint-Flip Scenarios, 6-column Troubleshooting Tables, 5-column Confusion Matrices, Active Recall before Answer Keys, Mastery Checklists with remediation pointers, and `2026-12-01` Sources & Version Notes.
  - Fixed `CCDV-F/D1` `PreToolUse` schema contradiction, `CCDV-F/D2` & `D5` duplicate paragraphs, `CCDV-F/D8` `~/.claude.json` typo, `CCDV-P/D1` & `CCAR-P/D1` `allowed_tools` snake_case, and `CCAR-P/D2` `5.5` model alignment.
  - Upgraded `Diagnostics.md` (`CCDV-P` & `CCAR-P` with concrete artifacts and `Twister / Follow-Up` prompts), `Coverage-Matrix.md` (all skills `Covered` with `Mock-Exam-1..6` & `cert_diagnostics.py` mappings), `Error-Notebook.md` (remediation links), and `Pre-Exam-Refresher.md` (pacing cues + teach-back prompts).
- **21 Question Banks & Mock Exams (724 Items) Debiased & Deduplicated:**
  - Reduced single-select longest-option-is-correct rate from `92.9%–100.0%` down to `25.0%–32.3%` across all 21 files, rebalanced `A`/`B`/`C`/`D` keys in `CCDV-P` & `CCAR-P` (`Questions.md` & `Mock-Exam-1.md`), deduplicated `CCDV-P` `Mock-Exam-5.md` & `6.md` against `Mock-Exam-1.md`, added `4` `*(Select TWO)*` items per file in `CCAR-P`, and replaced strawman distractors while preserving 4-part rationales.
- **Independent QA & Final Observed Validation (All Exit 0):**
  - `cert-qa-reviewer` (`29fb3408`): **`PASS` (`5/5` across all 10 rubric categories** for `CCDV-F`, `CCDV-P`, and `CCAR-P`).
  - `python scripts/validate-links.py`: `files_scanned=117, links_checked=1491, failures=0`
  - `python scripts/validate-curriculum.py`: `core_files=17, modules_expected=15, authored_modules_checked=15, certs_expected=3, md_scanned=100, failures=0`
  - `$env:NO_PROXY="127.0.0.1,localhost"; python scripts/verify-labs.py`: `py_files_checked=54, compile_failures=0, test_suites=18, test_cases_run=221, test_failures=0`
- **Next:** Ready to begin **Stage 6 — Integrated Capstone (`CAPSTONE/Enterprise-Insurance-Claims-AI/`) & Portfolio (`PORTFOLIO/`)**.
