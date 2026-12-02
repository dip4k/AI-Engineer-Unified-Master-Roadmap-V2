---
name: curriculum-orchestration
description: >-
  Staged orchestration workflow, delegation template, quality rubric, and validation
  gates for building the AI Engineer Unified Master Roadmap V2 curriculum repository.
  Use when executing any curriculum research, planning, authoring, certification
  mapping, review, or validation stage.
---

# Curriculum Orchestration Workflow

Follow [AGENTS.md](../../../AGENTS.md), [SESSION-HANDOFF.md](../../../SESSION-HANDOFF.md), [00-LEARNING-GUIDE/Lesson-Template.md](../../../00-LEARNING-GUIDE/Lesson-Template.md), [AI_Engineer_Unified_Master_Roadmap_V2.md](../../../AI_Engineer_Unified_Master_Roadmap_V2.md), and [Antigravity_Claude_Master_Curriculum_Generation_Instructions_V2.md](../../../Antigravity_Claude_Master_Curriculum_Generation_Instructions_V2.md).

## Staged Gates
1. **Stage 0 — Baseline Audit:** Inspect existing files, git state, and missing artifacts; record in `RESEARCH/BASELINE-AUDIT.md`, `WORKLOG.md`, and `CURRICULUM-MANIFEST.yaml`.
2. **Stage 1 — Parallel Read-Only Research:** Spawn independent read-only researchers across the 9 research domains (covering Anthropic, OpenAI Responses API / `openai-agents`, and Google `google-genai` / Interactions API). Require source-backed briefs only—no lesson writing.
3. **Stage 2 — Synthesis & Curriculum Lock:** Reconcile findings into `RESEARCH/SOURCE-LEDGER.md` (single-source-of-truth version pins) and `RESEARCH/CURRICULUM-GAP-AUDIT.md`. Lock scope/sequence in `CURRICULUM-MANIFEST.yaml` before authoring.
4. **Stage 3 — Scaffold & Navigation:** Create directory structure, `README.md`, `ROADMAP.md`, `00-LEARNING-GUIDE/`, pure-Python stdlib validators (`scripts/`), and CI workflow; verify links.
5. **Stage 4 — Sequential Authoring Batches:** Assign 1 scoped writer per module in batches of 2–3 related modules using `00-LEARNING-GUIDE/Lesson-Template.md`, `RESEARCH/SOURCE-LEDGER.md`, and Python 3.12+ as the default language.
6. **Stage 5 — Certification Overlay:** Map `CCDV-F`, `CCDV-P`, and `CCAR-P` strictly to archived PDFs in `CERTIFICATION-PREP/anthropic/official-guides/` and `CERTIFICATION-PREP/BLUEPRINT-VERSION-LOG.md`, authoring all code/diagnostics in **Python** with plain, easy-to-understand prose. Every cert track must include deep multi-constraint scenarios (with 4-option distractor breakdowns and follow-up twisters), Look-Alike Pairs & Red-Flag Elimination Filters, **at least 6 full weighted mock exams** (`Mock-Exam-1.md`–`Mock-Exam-6.md`), and 4-part rationales (**Domain & Main Topic**, **Why Correct**, **Why Other Options Are Incorrect**, **When to Pick Which**). Use repo-relative links and `https://` URLs only (never local/absolute paths).
7. **Stage 6 — Labs, Project Ladder & Capstone:** Implement `P0`–`P6` and `CAPSTONE/Enterprise-Insurance-Claims-AI/` in **Python 3.12+** using stdlib `unittest` (`scripts/verify-labs.py`).
8. **Stage 7 — Independent Review & Repair:** Run separate read-only reviewers (technical, pedagogy, certification, security, source/links) per batch; integration editor applies fixes and runs the mandatory post-batch status-sync pass; reviewers verify high/critical repairs.
9. **Stage 8 — Final Validation:** Run `scripts/validate-links.py`, `scripts/validate-curriculum.py`, and `scripts/verify-labs.py`; update `CURRICULUM-MANIFEST.yaml` and `WORKLOG.md` with exact observed outputs.

## Mandatory Quality & Policy Gates
1. **Topic-Driven Adaptive Structure Rule:** Follow the topic's natural learning arc using the 6 Core Building Blocks in `00-LEARNING-GUIDE/Lesson-Template.md`; modules may reorder, merge, or split sections dynamically based on the topic (the 12-section layout is an optional default, not a rigid cage) while still satisfying `scripts/validate-curriculum.py` anchors (`>= 4` H2 sections covering Motivation/Objectives, Mechanics/Patterns, Hands-on Practice, and Assessment) and zero cross-section repetition.
2. **Human-First Full-Sentence Rule:** Write in clear, full, fluent teaching sentences that explain *why* and *how* in plain English before introducing jargon or formulas, and expand every technical acronym on first use in a module. Enforce this across **all Markdown prose, table cells, cheat sheets, exam hints, look-alike tables, and notebook Markdown cells**—never use telegraphic `=` / `;` / `+` shorthand fragments outside actual code blocks or mathematical equations.
3. **Zero Cross-Section Repetition Rule:** Enforce distinct roles per section (motivation vs. full mechanism vs. failure diagnosis vs. dated platform specifics vs. concise cheat-sheet/checklist) and link to canonical explanations instead of duplicating them.
4. **Q&A Option-to-Rationale Verification Gate:** Reviewers (`pedagogy-reviewer` and `technical-reviewer`) must explicitly verify that every knowledge-check / assessment distractor rationale (`A`/`B`/`C`/`D`) matches the exact options printed in the question.
5. **Multi-Provider Parity Rule:** Core modules (`M00`–`M14`) and labs must cover Anthropic + OpenAI (Responses API / `openai-agents`) + Google (`google-genai` / Interactions API) where relevant, reserving Anthropic-deep exam specifics for the platform-specifics section (default Section 8) and `CERTIFICATION-PREP/anthropic/`.
6. **`unittest`, Version-Pin & Status-Sync Gate:** All labs and tests must be compatible with Python 3.12+ stdlib `unittest` (`scripts/verify-labs.py`). Version pins must match single-source-of-truth entries in `RESEARCH/SOURCE-LEDGER.md` + `CURRICULUM-MANIFEST.yaml`. After every batch/stage, `integration-editor` must run a mandatory status-sync pass across `ROADMAP.md`, `00-LEARNING-GUIDE/`, `CURRICULUM-MANIFEST.yaml`, and cross-links so zero stale `Planned` labels remain.
7. **Visuals & Diagrams Standard:** Every module (`M00`–`M14`) must include **at least 1–2 Mermaid diagrams** (`flowchart`, `sequenceDiagram`, or `stateDiagram-v2`) and **at least 1 worked numerical/token trace or before/after comparison table** outside the pattern-catalog and platform-specifics reference tables. Follow GitHub Mermaid 12.3.0+ guidelines to prevent `<foreignObject>` truncation: include YAML frontmatter with `fontFamily: "Arial, sans-serif"`, top-level `htmlLabels: false` for `flowchart`/`stateDiagram-v2` (and `flowchart: { padding: 16 }` for flowcharts), prefer `flowchart TD` for 4+ nodes, wrap labels to `<= 25` chars/line (`\n` in `flowchart`/`stateDiagram-v2`; `<br/>` in `sequenceDiagram`), quote labels with spaces/parentheses/brackets, and omit hardcoded `theme` settings.
8. **Progressive Disclosure ("Hello World" → Production) Rule:** Teach the happy path and a minimal 10–15 line Python or numerical trace first before introducing multi-class production harnesses, Common Vulnerabilities and Exposures (CVEs), or 20-row taxonomy tables; teach the mechanism and story first, and place large reference tables as synthesis maps. For code-oriented topics in core concept sections, include a concise 5–12 line inline code or configuration snippet directly below the explanation so learners immediately see how the code looks before reaching later worked-example sections.
9. **Fluent Narrative Flow & Citation Placement Rule:** Keep `SRC-xxx` tags and exact patch-version lists out of mid-sentence teaching prose in core narrative/concept sections (place them at the end of subsections, in the platform-specifics section, or in Resources), and include 1–2 sentence narrative bridges between major sections.

## Mandatory Delegated Task Packet
Every subagent prompt must specify:
1. Goal
2. Scope and explicit exclusions
3. Prerequisites
4. Inputs and relevant roadmap/guide excerpts
5. Exact output path (or `READ-ONLY: return brief in message`)
6. Research/source verification rules
7. Teaching/quality standards
8. Acceptance checklist
9. Required return format (files changed, key findings, evidence/URLs, gaps, unresolved questions)

## Module Completion Threshold (0–5 Rubric)
Score 0–5 across all 10 rubric criteria (`Concept clarity`, `Coverage`, `Progression`, `Mechanism`, `Engineering`, `Trade-offs`, `Production`, `Exercises`, `Assessment`, `Sources`).
- **Minimum gate:** No criterion `< 3`; `Concept clarity`, `Coverage`, `Progression`, `Engineering`, `Production`, and `Assessment` must be `>= 4`.
- Zero broken links, zero stale `Planned` labels, zero placeholders, topic-driven adaptive structure satisfying `scripts/validate-curriculum.py` anchors (`>= 4` H2 sections covering Motivation/Objectives, Mechanics/Patterns, Hands-on Practice, and Assessment), at least 1–2 valid Mermaid diagrams + 1 worked numerical/token trace or before/after comparison table outside pattern/platform reference tables, progressive disclosure, clean citation placement + narrative bridges between major sections, verified assessment Q&A option-to-rationale alignment, and passing `py_compile` + `unittest` checks (`scripts/validate-links.py`, `scripts/validate-curriculum.py`, `scripts/verify-labs.py`).
