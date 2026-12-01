# AGENTS.md — Shared Agent Operating Entry Point

This repository builds the **AI Engineer Unified Master Roadmap V2** study curriculum and certification preparation system (`CCDV-F`, `CCDV-P`, and `CCAR-P`, extensible to additional providers under `CERTIFICATION-PREP/<provider>/<cert-slug>/`).

## Authoritative Documents (Read in Order)
1. [AI_Engineer_Unified_Master_Roadmap_V2.md](./AI_Engineer_Unified_Master_Roadmap_V2.md) — Canonical syllabus, module sequence (M00–M14), project ladder (P0–P6), capstone, completion criteria, and certification mapping.
2. [Antigravity_Claude_Master_Curriculum_Generation_Instructions_V2.md](./Antigravity_Claude_Master_Curriculum_Generation_Instructions_V2.md) — Staged generation workflow, quality rubric, research/source policy, and repository validation contract.
3. [CURRICULUM-MANIFEST.yaml](./CURRICULUM-MANIFEST.yaml) — Live module/artifact status, file ownership, dependencies, and review gates.
4. [WORKLOG.md](./WORKLOG.md) — Durable progress checkpoints, decisions, blockers, and next steps.
5. [SESSION-HANDOFF.md](./SESSION-HANDOFF.md) — Current stage fact file, key files inventory, verified technical invariants, and next-session starter prompt.

## Core Operating Rules
- **Orchestrate in stages; never one-shot.** Follow Stages 0–8 strictly: Baseline Audit → Parallel Research → Synthesis & Curriculum Lock → Scaffold → Authoring Batches (2–3 modules) → Certification Overlay → Labs/Capstone → Independent Review & Repair → Final Validation.
- **Do not write lessons before research is synthesized and scope is locked.** All claims, APIs, SDKs, and certification weights must be backed by [RESEARCH/SOURCE-LEDGER.md](./RESEARCH/SOURCE-LEDGER.md) and reconciled in [RESEARCH/CURRICULUM-GAP-AUDIT.md](./RESEARCH/CURRICULUM-GAP-AUDIT.md).
- **Strict file ownership & read-only boundaries:**
  - Research and review agents operate **read-only** and return concise, evidence-backed briefs.
  - Writers edit **only** their explicitly assigned file(s). Never assign two writers to the same file concurrently.
  - Reviewers never silently rewrite their own review to `PASS`; fixes are applied by an assigned writer/integration editor and re-verified.
- **Never mark a module `complete` merely because a draft exists or an agent finished.** Completion requires passing the 0–5 quality rubric (no criterion < 3; Concept Clarity, Coverage, Progression, Engineering, Production, Assessment >= 4), verified links, and runnable/reproducibly checked examples.
- **Voice & technical stack:** Teach senior/lead engineers in plain, direct, easy-to-understand language—mechanisms before jargon, trade-offs over hype.
  - **Human-First Full-Sentence Rule:** Write in clear, full teaching sentences that explain *why* and *how* in plain English before introducing jargon or formulas, and expand every technical acronym on first use in a module (no telegraphic bullet dumps).
  - **Topic-Driven Adaptive Structure Rule:** Follow the topic's natural learning arc using the 6 Core Building Blocks in `00-LEARNING-GUIDE/Lesson-Template.md`; modules may reorder, merge, or split sections dynamically based on the topic (the 12-section layout is an optional default, not a rigid cage) while still satisfying `scripts/validate-curriculum.py` anchors (`>= 4` H2 sections covering Motivation/Objectives, Mechanics/Patterns, Hands-on Practice, and Assessment) and zero cross-section repetition.
  - **Zero Cross-Section Repetition Rule:** Enforce distinct roles per section (motivation vs. full mechanism vs. failure diagnosis vs. dated platform specifics vs. concise cheat-sheet/checklist) and link to canonical explanations instead of repeating them.
  - **Multi-Provider Parity Rule:** Core modules (`M00`–`M14`) and labs must cover Anthropic + OpenAI (Responses API / `openai-agents`) + Google (`google-genai` / Interactions API) where relevant, reserving Anthropic-deep exam specifics for the platform-specifics section (default Section 8) and `CERTIFICATION-PREP/anthropic/`.
  - **Python & `unittest` Default:** **Use Python 3.12+ as the default language across the entire repository—for core curriculum modules (`M00`–`M14`), labs, project ladder (`P0`–`P6`), capstone, and all certification prep materials (`CERTIFICATION-PREP/` including `CCDV-F`, `CCDV-P`, and `CCAR-P`).** All runnable lab code and tests must be compatible with Python stdlib `unittest` (`scripts/verify-labs.py`) rather than requiring `pytest`-only features. Reference other ecosystems (e.g., TypeScript or C#/.NET) only briefly when comparing architectural trade-offs or polyglot enterprise integration.
  - **Q&A Option-to-Rationale & Exam-Hint Gate:** Every knowledge-check / assessment item must have answer-key distractor rationales (`A`/`B`/`C`/`D`) matching the exact printed options. Across `CERTIFICATION-PREP/`, every question and mock-exam item must include: (1) **Domain & Main Topic**, (2) **Why Correct**, (3) **Why Other Options Are Incorrect** (explicit per-letter rationale—never lumped shortcuts), and (4) **When to Pick Which (Exam Hint)**; every scenario bank must use full multi-constraint case studies with 4-option distractor breakdowns and follow-up twisters; and every certification track must provide **at least 6 full weighted mock exams** (`Mock-Exam-1.md`–`Mock-Exam-6.md`) plus Look-Alike Pairs & Red-Flag Elimination Filters.
  - **GitHub-Portable Links Only:** Never include machine-specific absolute paths (`C:\...`, `/Users/...`) or local-only sibling repo paths in repository Markdown, skills, or agent specs—use repo-relative links for internal files and `https://` URLs for external documentation.
  - **Visuals & Diagrams Standard:** Every module (`M00`–`M14`) must include **at least 1–2 Mermaid diagrams** (`flowchart`, `sequenceDiagram`, or `stateDiagram-v2`, quoting node labels containing parentheses or brackets and using no HTML tags) and **at least 1 worked numerical/token trace or before/after comparison table** outside the pattern-catalog and platform-specifics reference tables.
  - **Progressive Disclosure ("Hello World" → Production) Rule:** Teach the happy path and a minimal 10–15 line Python or numerical trace first before introducing multi-class production harnesses, Common Vulnerabilities and Exposures (CVEs), or 20-row taxonomy tables; teach the mechanism and story first, and place large reference tables as synthesis maps.
  - **Fluent Narrative Flow & Citation Placement Rule:** Keep `SRC-xxx` tags and exact patch-version lists out of mid-sentence teaching prose in core narrative/concept sections (place them at the end of subsections, in the platform-specifics section, or in Resources), and include 1–2 sentence narrative bridges between major sections.
- **Version Pins & Status Sync:** Maintain single-source-of-truth version pins in [RESEARCH/SOURCE-LEDGER.md](./RESEARCH/SOURCE-LEDGER.md) and [CURRICULUM-MANIFEST.yaml](./CURRICULUM-MANIFEST.yaml). Run a mandatory status-sync pass across `ROADMAP.md`, `00-LEARNING-GUIDE/`, and cross-links after every batch/stage so zero stale `Planned` labels remain.
- **Truthfulness:** Never invent URLs, API behaviors, SDK flags, benchmark numbers, or certification weights. Label verified facts vs recommendations vs version-sensitive/uncertain items.

## Platform Differences: Antigravity (Gemini) vs. Claude Code
Do not assume agent features are identical across environments:

| Capability | Antigravity / Gemini | Claude Code |
|---|---|---|
| Root instruction file | `GEMINI.md` and `AGENTS.md` | `CLAUDE.md` |
| Reusable workflow skills | `.agents/skills/<name>/SKILL.md` | `.claude/skills/<name>/SKILL.md` (Agent Skills standard) |
| Custom subagent definitions | Dynamic via `define_subagent` + `invoke_subagent`, or built-in `research` / `self` | Static `.claude/agents/<name>.md` with YAML frontmatter (`tools`, `model`, `permissionMode`) |
| Read-only research | Built-in `research` subagent (read-only sandbox + `search_web`; no shell network) | `curriculum-researcher` in `.claude/agents/` (`Read`, `Grep`, `Glob`, `WebSearch`, `WebFetch`) |
| Multi-agent teams | `run_workflow` (Python orchestration) or parallel `invoke_subagent` | Experimental Agent Teams (`CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1`) |
| Tool names | `read_file`, `write_file`, `edit_file`, `run_command`, `search_web` | `Read`, `Write`, `Edit`, `Grep`, `Glob`, `Bash`, `WebSearch`, `WebFetch` |
