# Session Handoff & Repository Fact File

**Generated:** 2026-12-04  
**Current Stage:** `stage_5.5_complete` (Core `M00`–`M14` + Stage 5/5.5 Certification Prep Overlay `CCDV-F`, `CCDV-P`, `CCAR-P` with full mock exams, deep case studies, and 4-part rationales/hints complete) → **Next Up: Stage 6 — Integrated Capstone (`CAPSTONE/Enterprise-Insurance-Claims-AI/`) & Portfolio (`PORTFOLIO/`)**  
**Scope Lock Status:** `curriculum_locked: true` ([CURRICULUM-MANIFEST.yaml](./CURRICULUM-MANIFEST.yaml))

Use this file to resume curriculum generation in a fresh Antigravity (Gemini) or Claude Code session without re-auditing the repository or repeating Stage 0–2 research.

---

## 1. Locked Operating Rules & Execution Preferences

- **Default Language Across Entire Repo:** **Python 3.12+** (verified host runtime: `Python 3.14.7`) for all core modules (`M00`–`M14`), code snippets, labs, `P0`–`P6`, Capstone, and `CERTIFICATION-PREP/` (`CCDV-F`, `CCDV-P`, `CCAR-P`). Mention TypeScript or C#/.NET only briefly in polyglot architectural comparisons.
- **Voice & Pedagogy:** Plain, direct, easy-to-understand senior/lead engineering language—mechanisms before jargon, trade-offs over hype, realistic failure modes, and concrete decision rules. **New Stage 4.6 Standards (codified in `AGENTS.md`, `SKILL.md`, `Lesson-Template.md`, and `.claude/agents/`):**
  - **Visuals & Diagrams Standard:** Every module (`M00`–`M14`) must include **at least 1–2 Mermaid diagrams** (`flowchart`, `sequenceDiagram`, `stateDiagram-v2`) and **at least 1 worked numerical/token trace or before/after comparison table** outside §6/§8.
  - **Progressive Disclosure ("Hello World" → Production):** Teach the happy path and a minimal 10–15 line Python or numerical trace first before multi-class harnesses, CVEs, or 20-row taxonomy tables.
  - **Fluent Narrative Flow & Clean Citations:** Keep `SRC-xxx` tags and patch-version lists out of mid-sentence prose in Sections 1–5; include 1–2 sentence narrative bridges between Sections 1 → 3 → 4 → 5 → 6.
- **Execution Mode:** **Sequential subagent decomposition** using the 9-part task packet ([SKILL.md](./.agents/skills/curriculum-orchestration/SKILL.md)). One writer per module/file; never assign two writers to the same file concurrently.
- **Completion Gate:** Never mark a module `complete` when drafted. Require: (1) all **6 Core Building Blocks** from [Lesson-Template.md](./00-LEARNING-GUIDE/Lesson-Template.md) using a **topic-driven adaptive structure** (the 12-section layout is an optional default, not a rigid cage; `scripts/validate-curriculum.py` verifies `>=4` H2 sections + core pedagogical anchors), (2) independent read-only `technical-reviewer`, `pedagogy-reviewer`, and `source-link-auditor` (plus `security-reviewer` where relevant) `PASS` (`0–5` rubric: none `< 3`; `Concept clarity`, `Coverage`, `Progression`, `Engineering`, `Production`, `Assessment` `>= 4`), (3) repairs applied by `integration-editor`, and (4) `0` failures across all 3 scripts in `scripts/`.
- **Offline/Stdlib Lab Requirement:** `pytest` and `pyyaml` are **not** installed globally on the host Python (`pydantic` and stdlib are). Keep runnable lab harnesses and `tests/test_*.py` compatible with Python stdlib `unittest` (with optional live-SDK imports lazy-loaded) so `python scripts/verify-labs.py` passes cleanly everywhere.

---

## 2. Key Files & Current Status Inventory

### A. Agent Rules, Skills & Subagent Definitions (`Ready`)
| Path | Purpose | Status |
|---|---|---|
| [AGENTS.md](./AGENTS.md) | Shared cross-agent rules, Python-default policy, Antigravity vs. Claude Code differences | `Active` |
| [GEMINI.md](./GEMINI.md) | Antigravity / Gemini entry point | `Active` |
| [CLAUDE.md](./CLAUDE.md) | Claude Code entry point | `Active` |
| [.agents/skills/curriculum-orchestration/SKILL.md](./.agents/skills/curriculum-orchestration/SKILL.md) | Antigravity staged orchestration skill | `Active` |
| [.claude/skills/curriculum-orchestration/SKILL.md](./.claude/skills/curriculum-orchestration/SKILL.md) | Claude Code staged orchestration skill mirror | `Active` |
| [.claude/agents/](./.claude/agents/) | 8 scoped Claude Code subagents (`curriculum-researcher`, `module-author`, `certification-mapper`, `technical-reviewer`, `pedagogy-reviewer`, `security-reviewer`, `source-link-auditor`, `integration-editor`) | `Active` |

### B. Authoritative Specs, Governance & Research (`Locked / Complete`)
| Path | Purpose | Status |
|---|---|---|
| [AI_Engineer_Unified_Master_Roadmap_V2.md](./AI_Engineer_Unified_Master_Roadmap_V2.md) | Canonical V2 syllabus (read-only reference) | `Authoritative` |
| [Antigravity_Claude_Master_Curriculum_Generation_Instructions_V2.md](./Antigravity_Claude_Master_Curriculum_Generation_Instructions_V2.md) | Operating workflow & quality contract (read-only reference) | `Authoritative` |
| [CURRICULUM-MANIFEST.yaml](./CURRICULUM-MANIFEST.yaml) | Machine-readable status, owners, dependencies, source IDs | `Active (Locked)` |
| [WORKLOG.md](./WORKLOG.md) | Durable checkpoints (`Checkpoint 0`–`Checkpoint 5` recorded) | `Active` |
| [RESEARCH/BASELINE-AUDIT.md](./RESEARCH/BASELINE-AUDIT.md) | Stage 0 inventory & structural tension findings | `Complete` |
| [RESEARCH/SOURCE-LEDGER.md](./RESEARCH/SOURCE-LEDGER.md) | 97 verified primary/secondary sources (`SRC-001`–`SRC-097`, including top-lab frontier portals, OpenAI/Gemini APIs, A2A, sandboxing, Computer Use & RFT) | `Complete` |
| [RESEARCH/CURRICULUM-GAP-AUDIT.md](./RESEARCH/CURRICULUM-GAP-AUDIT.md) | Reconciled gaps, canonical ownership map, and Stage 1.5 corrections | `Complete` |

### C. Root Navigation, Learning Guide & Validation CI (`Complete — Stage 3`)
| Path | Purpose | Status |
|---|---|---|
| [README.md](./README.md), [ROADMAP.md](./ROADMAP.md), [CONTRIBUTING.md](./CONTRIBUTING.md), [CHANGELOG.md](./CHANGELOG.md) | Root hub, reconciled 15-module roadmap, contributor rules, changelog | `Complete` |
| [00-LEARNING-GUIDE/](./00-LEARNING-GUIDE/How-to-Use-This-Curriculum.md) | 7 guide files (`How-to-Use-This-Curriculum.md`, `Prerequisite-Map.md`, `Progress-Tracker.md`, `Study-Strategy.md`, `Lesson-Template.md`, `Glossary.md`, `Resource-Curation-Policy.md`) | `Complete` |
| [scripts/validate-links.py](./scripts/validate-links.py) | Internal Markdown link & `file://` leak checker | `Passing (Exit 0)` |
| [scripts/validate-curriculum.py](./scripts/validate-curriculum.py) | Manifest, core files, 12-section structure, and anti-placeholder validator | `Passing (Exit 0)` |
| [scripts/verify-labs.py](./scripts/verify-labs.py) | `py_compile` + subprocess-isolated `unittest` runner across modules/labs | `Passing (Exit 0)` |
| [.github/workflows/curriculum-validation.yml](./.github/workflows/curriculum-validation.yml) | GitHub Actions CI running all 3 validators on Python 3.12 | `Complete` |

### D. Curriculum Modules (`M00`–`M14`)
| Module | Path | Batch | Status | Tests / Validation |
|---|---|---|---|---|
| **M00** | [00-LEARNING-GUIDE/Prerequisite-Bridge/](./00-LEARNING-GUIDE/Prerequisite-Bridge/README.md) | Batch 1 | **`complete`** | `12/12` `unittest` passing; `PASS` on Tech/Pedagogy/Link reviews |
| **M01** | [01-LLM-FOUNDATIONS/](./01-LLM-FOUNDATIONS/README.md) | Batch 1 | **`complete`** | `8/8` `unittest` passing (`P0` harness); `PASS` on Tech/Pedagogy/Link reviews |
| **M02** | [02-PROMPT-ENGINEERING/](./02-PROMPT-ENGINEERING/README.md) | Batch 1 | **`complete`** | `15/15` `unittest` passing (`P1` toolkit); `PASS` on Tech/Pedagogy/Link reviews |
| **M03** | [03-CONTEXT-ENGINEERING/](./03-CONTEXT-ENGINEERING/README.md) | Batch 2 | **`complete`** | `11/11` `unittest` passing; `PASS` on Tech/Pedagogy/Link reviews |
| **M04** | [04-RAG-AND-KNOWLEDGE-SYSTEMS/](./04-RAG-AND-KNOWLEDGE-SYSTEMS/README.md) | Batch 2 | **`complete`** | `12/12` `unittest` passing (`P2` pipeline); `PASS` on Tech/Pedagogy/Link reviews |
| **M05** | [05-TOOLS-API-AND-MCP/](./05-TOOLS-API-AND-MCP/README.md) | Batch 3 | **`complete`** | `13/13` `unittest` passing (`P3` MCP gateway); `PASS` on Tech/Pedagogy/Link reviews |
| **M06** | [06-AGENTS-AND-ORCHESTRATION/](./06-AGENTS-AND-ORCHESTRATION/README.md) | Batch 3 | **`complete`** | `14/14` `unittest` passing (`P3` orchestrator); `PASS` on Tech/Pedagogy/Link reviews |
| **M07** | [07-EVALUATION-ENGINEERING/](./07-EVALUATION-ENGINEERING/README.md) | Batch 4 | **`complete`** | `14/14` `unittest` passing (`P4` eval harness); `PASS` on Tech/Pedagogy/Link reviews |
| **M08** | [08-AI-SECURITY-AND-GOVERNANCE/](./08-AI-SECURITY-AND-GOVERNANCE/README.md) | Batch 4 | **`complete`** | `16/16` `unittest` passing (`P4` security suite); `PASS` on Tech/Pedagogy/Link/Security reviews |
| **M09** | [09-OBSERVABILITY-AND-SRE/](./09-OBSERVABILITY-AND-SRE/README.md) | Batch 4 | **`complete`** | `14/14` `unittest` passing (`P5` telemetry/SRE); `PASS` on Tech/Pedagogy/Link/Security reviews |
| **M10** | [10-COST-LATENCY-AND-SCALE/](./10-COST-LATENCY-AND-SCALE/README.md) | Batch 5 | **`complete`** | `9/9` `unittest` passing (`P5` cost/latency); `PASS` on Tech/Pedagogy/Link reviews |
| **M11** | [11-ADVANCED-AGENTS-AND-DURABILITY/](./11-ADVANCED-AGENTS-AND-DURABILITY/README.md) | Batch 5 | **`complete`** | `9/9` `unittest` passing (`P6` WAL/Temporal/Saga); `PASS` on Tech/Pedagogy/Link reviews |
| **M12** | [12-CODING-AGENTS-AND-AI-SDLC/](./12-CODING-AGENTS-AND-AI-SDLC/README.md) | Batch 5 | **`complete`** | `12/12` `unittest` passing (`P6` coding fleet); `PASS` on Tech/Pedagogy/Link reviews |
| **M13** | [13-MULTIMODAL-AI/](./13-MULTIMODAL-AI/README.md) | Batch 6 | **`complete`** | `15/15` `unittest` passing (multimodal intake); `PASS` on Tech/Pedagogy/Link reviews |
| **M14** | [14-MODEL-ADAPTATION/](./14-MODEL-ADAPTATION/README.md) | Batch 6 | **`complete`** | `10/10` `unittest` passing (adaptation advisor); `PASS` on Tech/Pedagogy/Link reviews |

### E. Certification Prep, Capstone & Portfolio
| Path | Purpose | Status |
|---|---|---|
| [CERTIFICATION-PREP/README.md](./CERTIFICATION-PREP/README.md) | Semantic `<provider>/<cert-slug>/` convention (`anthropic/`, reserved `openai/`, `gemini/`, `github-copilot/`) | `Complete` |
| [CERTIFICATION-PREP/BLUEPRINT-VERSION-LOG.md](./CERTIFICATION-PREP/BLUEPRINT-VERSION-LOG.md) | Exact blueprint dates, weights, and PDF SHA-256 records | `Complete` |
| [CERTIFICATION-PREP/anthropic/official-guides/](./CERTIFICATION-PREP/anthropic/official-guides/README.md) | All 5 official Anthropic PDFs downloaded and verified locally (`CCDV-F` v1.0 & v1.1, `CCDV-P` v1.0, `CCAR-P` Nov & Dec 7) | **`archived_local`** |
| `CERTIFICATION-PREP/anthropic/claude-certified-developer-foundations/` (`CCDV-F`) | Strictly post-Dec-7 `v1.1` (`70` items, `$125`, `17/20/8/10/12/15/8/10`; `Mock-Exam-1..6` rebalanced + `Mock-Exam-7-Full-Length.md` 70-item/120-min simulation, 24 deep scenarios `S01`–`S24`, 312 items w/ 4-part rationales+hints, `13/13` `unittest` + `7/7` Capstone tests passing) | **`complete`** |
| `CERTIFICATION-PREP/anthropic/claude-certified-developer-professional/` (`CCDV-P`) | `v1.0` Nov 2026 (`70` items, `$175`, `17/20/12/10/12/8/11/10`; 26 files incl. `Mock-Exam-1..6`, 20 deep scenarios, 242 items w/ 4-part rationales+hints, `12/12` `unittest` passing) | **`complete`** |
| `CERTIFICATION-PREP/anthropic/claude-certified-architect-professional/` (`CCAR-P`) | Strictly post-Dec-7 `v1.1` (`70` items, `$175`, `18/13/21/17/16/7/8`; 31 MD files incl. `Mock-Exam-1..6` + `Mock-Exam-7-Full-Length.md`, 21 deep scenarios, 310 items w/ 4-part rationales+hints, 7 `.ipynb` notebooks, Capstone, Refreshers, `22/22` `unittest` passing) | **`complete`** |
| `CAPSTONE/Enterprise-Insurance-Claims-AI/` & `PORTFOLIO/` | Integrated Python Capstone (`P0`–`P6`) + ADRs/Reports | `not_started` (Stage 6) |

---

## 3. Critical Verified Technical Facts (Do Not Regress in Future Batches)

1. **Anthropic Python SDK (`anthropic>=2.14.0`) & Claude 5.x/4.x (`SRC-001`–`SRC-008`, `SRC-011`, `SRC-013`):**
   - `claude-sonnet-4-5-20250929` retired `2026-11-30`; `claude-opus-4-5-20251101` retires `2027-01-22`.
   - `4.7+`/`5.x` reject `budget_tokens` (`400`); use `thinking={"type": "adaptive"}` + `output_config={"effort": ...}`.
   - Assistant prefill returns `400` on `4.6+`.
   - `output_config={"format": ...}` is GA on `.create()`, while `output_format=PydanticModel` remains active on `.parse()` and `.stream()` (`.parsed_output`). Incompatible with Citations.
   - Four exact prompt-caching token minimums (`512` / `1,024` / `2,048` / `4,096`); `compact-2026-01-12` (threshold) vs `compact-2026-09-04` (on-demand); **Microsoft Foundry** returns `400` on dynamic filtering, response inclusion, cache bypass, Agent Skills, programmatic tool calling, and Files API; **Claude Managed Agents** is GA on the Anthropic API (public preview on Amazon Bedrock; unavailable on Vertex AI/Foundry).
   - `anthropic>=2.0` ships built-in OTel tracing by default—warn before stacking `opentelemetry-instrumentation-genai-anthropic`.
   - **Cache & Turn Invariants:** Changing `output_config.effort`, toggling `citations`, or changing `tool_choice` mid-session invalidates cached blocks; `tool_choice` with extended thinking only permits `"auto"` or `"none"` (`"any"`/forced tool = `400`); preserve `ThinkingBlock` signatures verbatim (`400` if stripped); `stop_reason == "pause_turn"` requires echoing the assistant turn unchanged.
   - **Tools, Hooks & Subagents:** `isError` (MCP camelCase) vs. `is_error` (API snake_case); `0` search hits = `isError: false` (valid empty set); `strict: true` requires `additionalProperties: false`; `PreToolUse` matchers match tool names only (inspect `tool_input`), run in parallel (`deny > defer > ask > allow`), and fail closed on timeout; subagents start with empty memory `[]` in a flat hub-and-spoke topology (`"Agent"` in `allowedTools`); use `context: fork` in `SKILL.md`, `.mcp.json` (`${ENV_VAR}`) vs. `~/.claude.json`, `dontAsk` for unattended CI, and `3-stage Edit Fallback` (`Edit` -> expand anchor -> `Read`+`Write`).
2. **MCP `2026-07-28` & Python SDK `mcp>=2.0.0` (`2.3.0`) (`SRC-046`, `SRC-047`):**
   - `FastMCP` was **renamed to `MCPServer`** (`from mcp.server import MCPServer`) and `streamablehttp_client` → `streamable_http_client`.
   - Stateless core (`server/discover`, `Mcp-Method`/`Mcp-Name`, MRTR `input_required`, OAuth 2.1 + RFC 8707/9207 + CIMD, `Origin` check, SEP-2577 deprecation of Sampling/Roots/Logging).
3. **RAG, Eval, OTel, Agents & Multimodal (`SRC-018`, `SRC-038`–`SRC-049`, `SRC-054`–`SRC-069`):**
   - `ragas>=0.4.0` uses `ragas.metrics.collections` + `llm_factory` + `await scorer.ascore(...)` -> `.value`.
   - `claude-agent-sdk` `ClaudeSDKClient` uses `await client.query(...)` + `async for msg in client.receive_response():`.
   - OTel `semantic-conventions-genai` `v0.1.0` (`2026-11-21`, `Development`, `NO_CONTENT` default).
   - OWASP LLM Top 10 `2026-08-04` (`LLM08:2026` Hidden Context Exposure), Agentic `ASI01–10` (`2025-12-09`), MCP `MCP01–10:2025` (Phase 3 Beta), EU AI Act `2026/1744` (Art. 50 active Aug 2026; Annex III Dec 2, 2027), Deepgram `Nova-3` (`/v1/listen` + diarization) vs `Flux` (`/v2/listen` turn-taking, no diarization), Illinois BIPA `740 ILCS 14/` & GDPR Art. 9.

---

## 4. Stage 4.6 Visuals & Narrative Flow Upgrade (Complete — `2026-12-01`)

All 17 visual, progressive-disclosure, and narrative-flow upgrades across `README.md`, `ROADMAP.md`, `00-LEARNING-GUIDE/Prerequisite-Map.md`, and `M00`–`M14` are complete (`33` Mermaid blocks across 18 files, worked trace/before-after tables, minimal "Hello World" Python traces in `M01`/`M04`/`M06`/`M08`/`M11`, story-first `M08`, clean `SRC-xxx` placement, and narrative bridges) and verified **`PASS`** by independent read-only review (`738aa841`) plus all 3 validators (`527` links, `15/15` modules, `184/184` tests).

---

## 5. Health Check Commands & Next-Session Starter Prompt

Run these three commands anytime to verify repository integrity (in proxied shells, set `NO_PROXY=127.0.0.1,localhost` so `test_diagnostic.py` loopback checks do not hit an upstream proxy):
```powershell
python scripts/validate-links.py
python scripts/validate-curriculum.py
$env:NO_PROXY="127.0.0.1,localhost"; python scripts/verify-labs.py
```

**Copy-paste prompt to resume in a new session:**
> Read `AGENTS.md`, `SESSION-HANDOFF.md`, `CURRICULUM-MANIFEST.yaml`, and `WORKLOG.md`. All 15 core modules (`M00`–`M14`) and Stage 5/5.5 Certification Prep (`CCDV-F`, `CCDV-P`, `CCAR-P`; 794 items with 4-part rationales/hints, `1,647` links, `221/221` passing `unittest` tests) are complete. Continue with **Stage 6 — Integrated Capstone (`CAPSTONE/Enterprise-Insurance-Claims-AI/`) & Portfolio (`PORTFOLIO/`)** in Python 3.12+ (`unittest`-compatible), followed by independent reviews and `validate-links.py` / `validate-curriculum.py` / `verify-labs.py` verification.
