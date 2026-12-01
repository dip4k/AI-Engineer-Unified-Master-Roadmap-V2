# Changelog

All notable repository milestones, syllabus locks, research reconciliations, and certification blueprint updates are recorded in this file.

---

## [2.0.2] - 2026-12-01

### Added & Changed
- **Topic-Driven Adaptive Structure (First-Class Standard):** Updated [scripts/validate-curriculum.py](scripts/validate-curriculum.py), [00-LEARNING-GUIDE/Lesson-Template.md](00-LEARNING-GUIDE/Lesson-Template.md), [AGENTS.md](AGENTS.md), [GEMINI.md](GEMINI.md), [CLAUDE.md](CLAUDE.md), `SKILL.md` mirrors, and `.claude/agents/*.md` so modules follow the topic's natural learning arc using the 6 Core Building Blocks (with `>=4` H2 sections covering Motivation/Objectives, Mechanics/Patterns, Hands-on Practice, and Assessment) rather than a rigid 12-section boilerplate.
- **Stage 4.6 Visuals, Progressive Disclosure & Narrative Flow (`M00`–`M14`, Root & Guide):**
  - Added **33 Mermaid diagrams** (`flowchart`, `sequenceDiagram`, `stateDiagram-v2`) across `README.md`, `ROADMAP.md`, `00-LEARNING-GUIDE/Prerequisite-Map.md`, and `M00`–`M14` (replacing `0`-diagram text walls).
  - Added worked numerical/trace/before-after tables across `M00`–`M14` and minimal "Hello World" Python traces in `M01`, `M04`, `M06`, `M08`, and `M11`.
  - Applied topic-driven story-first ordering in `M08` (Dual-LLM Quarantine + ABAC + MCP Pinning before OWASP lookup tables), cleaned mid-sentence `SRC-xxx` clutter, added narrative bridges, and fixed `M13`/`M14` Q&A distractor rationales.

---

## [2.0.1] - 2026-12-01

### Added
- **Multi-Provider, A2A, Sandboxing, Computer Use & Managed RFT Sources (`SRC-079`–`SRC-097`):** Expanded [RESEARCH/SOURCE-LEDGER.md](./RESEARCH/SOURCE-LEDGER.md) to `97` curated sources covering OpenAI Responses API & `openai-agents`, Google `google-genai` / Interactions API / Gemini 3 & 3.8, Agent2Agent (A2A) `v1.0` & Google ADK, Firecracker / gVisor / Kubernetes `agent-sandbox` / `srt` execution sandboxing, Anthropic/OpenAI Computer Use, and Bedrock/Foundry/Fireworks Managed RFT.
- **Concrete Examples & Coverage:** Added Git/Docker/CI baseline in `M00`, `docling`/`ranx`/`ragas`/Citations snippets in `M04`, LangGraph `StateGraph`/`interrupt()`/`Command(resume=...)` in `M06`, full `ASI01`–`ASI10` table + execution sandboxing in `M08`, OTel Collector `transform` + `redaction` YAML in `M09`, Computer Use in `M13`, and Managed Agent Trajectory RFT in `M14`.

### Changed & Fixed
- **Learner-First Navigation & Status Sync:** Reordered [README.md](./README.md) for learners first, cleared all stale `Planned — Stage 4` / `Stage 3C` labels across [ROADMAP.md](./ROADMAP.md), [00-LEARNING-GUIDE/](./00-LEARNING-GUIDE/How-to-Use-This-Curriculum.md), and `M00`–`M14`, deduplicated the study schedule in [Study-Strategy.md](./00-LEARNING-GUIDE/Study-Strategy.md), and standardized `pgvector>=0.4.0,<0.6` (`>=0.8.7` server), `mcp[cli]>=2.3.0,<3`, and stdlib `unittest` (`scripts/verify-labs.py`).
- **Human-First Fluency & Q&A Integrity:** Expanded acronyms on first use, added plain-English explanations before formulas/mechanics across `M00`–`M14`, trimmed cross-section repetition, standardized `adaptation_advisor.py` on `StrEnum`, and repaired Section 12 Q&A distractor rationales in `M04` (`Q5`, `Q8`), `M05` (`Q2`, `Q4`, `Q7`, `Q9`, `Q10`), `M06` (`Q2`, `Q4`–`Q6`, `Q8`, `Q10`), and `M07` (`Q10`).
- **Upgraded Agent Guidelines & Skills:** Codified the Human-First Full-Sentence Rule, Zero Cross-Section Repetition Rule, Multi-Provider Parity Rule, Python & `unittest` Default, Q&A Option-to-Rationale Gate, and Version Pins & Post-Batch Status-Sync Gate across [AGENTS.md](./AGENTS.md), [GEMINI.md](./GEMINI.md), [CLAUDE.md](./CLAUDE.md), `SKILL.md` mirrors, and `.claude/agents/*.md`.

---

## [2.0.0-lock] - 2026-11-30

### Added
- **Multi-Agent Orchestration Setup (Stage 0):** Added shared and platform-specific agent contracts ([AGENTS.md](./AGENTS.md), [GEMINI.md](./GEMINI.md), [CLAUDE.md](./CLAUDE.md)), the Antigravity workspace skill (`.agents/skills/curriculum-orchestration/SKILL.md`), and 8 scoped Claude Code agent definitions (`.claude/agents/`).
- **Baseline & Progress Tracking (Stage 0):** Created [RESEARCH/BASELINE-AUDIT.md](./RESEARCH/BASELINE-AUDIT.md), [WORKLOG.md](./WORKLOG.md), and [CURRICULUM-MANIFEST.yaml](./CURRICULUM-MANIFEST.yaml).
- **Verified Research Ledger & Gap Audit (Stages 1, 1.5 & 2):** Populated [RESEARCH/SOURCE-LEDGER.md](./RESEARCH/SOURCE-LEDGER.md) with 69 tiered sources (`SRC-001`–`SRC-069`) and reconciled syllabus, SDK, security, RAG, SRE, multimodal, and certification gaps in [RESEARCH/CURRICULUM-GAP-AUDIT.md](./RESEARCH/CURRICULUM-GAP-AUDIT.md).
- **Semantic Multi-Provider Certification Hub (Stage 1.5 & Checkpoint 3):**
  - Created [CERTIFICATION-PREP/README.md](./CERTIFICATION-PREP/README.md) with semantic layout `CERTIFICATION-PREP/<provider>/<cert-slug>/` (Anthropic active; `openai/`, `gemini/`, `github-copilot/` reserved).
  - Created [CERTIFICATION-PREP/BLUEPRINT-VERSION-LOG.md](./CERTIFICATION-PREP/BLUEPRINT-VERSION-LOG.md) tracking exact exam logistics, effective dates, and version deltas.
  - Downloaded, SHA-256 verified, and archived all 5 official Anthropic exam guide PDFs in [CERTIFICATION-PREP/anthropic/official-guides/README.md](./CERTIFICATION-PREP/anthropic/official-guides/README.md): `CCDV-F` (`v1.0` & `v1.1` Dec 7), `CCDV-P` (`v1.0` Nov 2026), and `CCAR-P` (pre-Dec-7 63-item & Dec-7+ 70-item).
- **Root Navigation & Governance Docs (Stage 3A):** Authored [README.md](./README.md), [ROADMAP.md](./ROADMAP.md), [CONTRIBUTING.md](./CONTRIBUTING.md), and `CHANGELOG.md` with link-checked navigation to live artifacts and explicit `Planned` stage labels for upcoming directories.

### Changed & Reconciled
- **Python 3.12+ Default Language Lock:** Standardized **Python 3.12+** across the entire repository (`M00`–`M14`, labs, `P0`–`P6`, Capstone, and `CERTIFICATION-PREP/`), superseding the earlier C#/.NET default while retaining brief polyglot architectural trade-off notes.
- **Full `M00`–`M14` Curriculum Lock:** Reconciled V2 §2 (`01`–`12`) with the complete 15-module sequence (`M00` Diagnostic Bridge through `M14` Optional Specialization), updated the 24–32 week pacing schedule to include `M00`, `M13`, and optional `M14`, and locked single-owner module boundaries in [CURRICULUM-MANIFEST.yaml](./CURRICULUM-MANIFEST.yaml) (`curriculum_locked: true`).
- **Unified Study-Guide Structure:** Reconciled the 12-section Operating Guide format with all 19 Roadmap headings for upcoming Stage 3B/Stage 4 authoring.
- **Certification Scope & Blueprint Targets:** Added **Claude Certified Developer – Foundations (`CCDV-F`)** alongside `CCDV-P` and `CCAR-P`; locked the **7 December 2026** blueprints (`v1.1`, 70 items) as primary targets for `CCDV-F` and `CCAR-P` while preserving pre-Dec-7 deltas (`v1.0` 53-item `CCDV-F` and Nov 2026 63-item `CCAR-P`).
- **Late-2026 Technical Baselines:** Updated curriculum baselines to verified versions and specifications: `anthropic>=2.14.0,<3`, `claude-agent-sdk`, `mcp[cli]>=2.0.0,<3` (`MCPServer` v2 API and `2026-07-28` spec), `claude-sonnet-4-5` retirement (`2026-11-30`), adaptive thinking (`4.7+`/`5.x`), 4 exact prompt-caching token minimums (`512`/`1,024`/`2,048`/`4,096`), `docling>=2.154.0`, `ragas>=0.4.0`, `langgraph>=1.2.0`, `temporalio>=1.35.0`, OpenTelemetry `semantic-conventions-genai v0.1.0`, OWASP LLM/Agentic/MCP 2026 taxonomies, and EU AI Act `2026/1744`.

---

## [0.1.0] - 2026-11-30

### Added
- Initial repository commit (`b760ca1`) with `.gitignore` and placeholder `README.md`.
- Added canonical syllabus specification [AI_Engineer_Unified_Master_Roadmap_V2.md](./AI_Engineer_Unified_Master_Roadmap_V2.md) and agent generation guide [Antigravity_Claude_Master_Curriculum_Generation_Instructions_V2.md](./Antigravity_Claude_Master_Curriculum_Generation_Instructions_V2.md).
