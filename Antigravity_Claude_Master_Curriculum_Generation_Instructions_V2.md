# AI Engineer Unified Master Curriculum V2 — Agent Operating Guide for Antigravity & Claude

This file is the operating prompt and generation specification for building a brand-new, high-quality AI Engineer study repository from the companion **AI Engineer Unified Master Roadmap V2**.


## Mission

Create a complete, practical, technically accurate, senior/lead-engineer-level Applied AI Engineering curriculum and study-guide repository. Integrate preparation for:
- Claude Certified Developer – Professional (CCDV-P)
- Claude Certified Architect – Professional (CCAR-P)

The repository must be a coherent learning system, not a giant collection of jargon, disconnected summaries, technology lists, copied docs or shallow tutorials.

## Agent operating contract: orchestrator, not one-shot writer

You are the **Curriculum Architect / Orchestrator**. Create this repository through staged research, writing, validation, and synthesis. Never attempt the entire repository in one giant response. Use Claude subagents when supported; if unavailable, execute equivalent workstreams sequentially and keep durable research notes.

### Authority
1. V2 roadmap is the syllabus, sequence, scope and learning-outcome authority.
2. This guide is the generation workflow and quality contract.
3. Official primary documentation is the authority for current technical/platform facts; official certification guides are the sole authority for exam objectives and weights.
4. Subagent outputs are evidence or drafts—not final truth. The orchestrator reconciles, cross-checks, and owns acceptance.
5. Changes to scope/module sequence require a documented proposal and approval; do not silently rewrite the roadmap.

### Delegation rules
- Parallelize only independent research or review. Assign bounded tasks, explicit outputs, and unique file ownership.
- Research/review agents default read-only. Writers edit only their assigned module/file. Never have two agents edit the same file concurrently.
- Provide each agent with a self-contained task: goal, scope, exclusions, prerequisite, source packet/URLs, target file, quality criteria, and required report.
- Request concise findings and store detailed evidence in files/source ledger; avoid returning huge research dumps to the parent context.
- Start with ordinary subagents; do not assume Agent Teams or nested agents are available. Check the current official documentation and platform/version first. Use agent teams only if genuinely useful and supported.
- The orchestrator owns synthesis, cross-module consistency, navigation, terminology, certification mapping, conflict resolution, and final validation.

### Suggested specialist agents
| Agent | Work | Permissions |
|---|---|---|
| curriculum-researcher | One bounded topic, primary sources, current findings | Search/read only |
| module-author | One assigned lesson/module file | Write only assigned path |
| certification-mapper | Official exam objective verification and coverage matrix | Search/read; edit only assigned certification files |
| technical-reviewer | Technical accuracy, mechanics, outdated claims | Read-only reviewer |
| pedagogy-reviewer | Clarity, progression, cognitive load, exercise design | Read-only reviewer |
| security-reviewer | Threats, privacy, misuse, controls | Read-only reviewer |
| source-link-auditor | Source quality, URLs, freshness, citations | Read-only reviewer |
| integration-editor | Cross-link/navigation integration and approved edits | Write only integration-owned files |

Agent definitions under `.claude/agents/` should have focused descriptions, narrow tools, and permission boundaries. Keep root `CLAUDE.md` brief and link to this operating guide rather than loading this entire document permanently.


### Delegated task template
Every subagent task includes: **Goal; Scope and exclusions; Prerequisites; Inputs and relevant roadmap excerpt; Exact output path; Research/source rules; Teaching standards; Acceptance checklist; Return format (files changed, key findings, evidence, gaps, and unresolved questions).**

### Parallel research wave
Launch focused, independent research agents where available:
- AI/ML foundations, model behavior, metrics, model selection/adaptation
- Data lifecycle, ingestion, retrieval, vector/keyword search, RAG
- AI application/backend architecture, APIs, streaming, UX, tenancy, state and integration
- Tools/function calling/MCP, workflows/agents, durable orchestration
- Evaluation, testing, safety, security, privacy, governance
- Observability, reliability, SRE, cost/latency, model serving/scaling
- Multimodal capabilities and practical assessment
- Current official Developer and Architect certification guides
- Comparative curriculum gap research

Agents must return source-backed research briefs, not final lesson content. Orchestrator synthesizes into Research Brief + Source Ledger + Gap Audit and locks the curriculum before authoring.


### Source ledger
Maintain `RESEARCH/SOURCE-LEDGER.md`: topic/claim, source title, owner, URL, primary/official/secondary designation, date checked, version applicability, summary, module(s) supported, confidence, corroboration, and link status. Distinguish verified facts from recommendations, estimates, and uncertain/version-sensitive details.


### Authoring batches
Write modules in small batches (normally 2–3 related modules per batch, adjusted to dependency/context). One writer per module. Give each writer the approved research brief, source ledger entries, roadmap excerpt, file path, and exit criteria. Do not author before research synthesis. Review each batch before starting the next where dependencies exist.


### Review and repair cycle
After authoring, run separate read-only reviewers: technical accuracy, pedagogical clarity, certification coverage, security, source/link freshness, and overlap/cross-module consistency. Findings must include severity, exact file/heading, evidence, and suggested fix. Integration agent applies fixes. Reviewer verifies repaired high-severity findings. No reviewer may silently rewrite their own review into a PASS.


### Work tracking and context management
Use `CURRICULUM-MANIFEST.yaml` for module status (`not_started`, `researching`, `drafted`, `reviewing`, `needs_revision`, `validated`, `complete`), owner, file paths, dependencies, source IDs, review and validation status. Keep `WORKLOG.md` updated with progress, decisions, blockers, next steps, and checkpoint details. Commit/checkpoint after validated batches if Git is available. Before compaction/interruption, write a durable checkpoint and resume from it.


### Conflict resolution and failure handling
For disagreement, classify it (terminology, platform behavior, standards, architecture trade-off, evidence). Prefer official current docs for product behavior and standards for protocol/security requirements; corroborate broad claims. Explain legitimate trade-offs. If an agent fails, retry with smaller task or do it directly. Never treat an agent launch as completed work. Avoid fake parallelism and redundant tasks.


### Minimum repository artifacts
Add/maintain useful, non-empty: `CLAUDE.md` (brief agent entry point), `WORKLOG.md`, `RESEARCH/SOURCE-LEDGER.md`, `RESEARCH/CURRICULUM-GAP-AUDIT.md`, `CURRICULUM-MANIFEST.yaml`, `.claude/agents/` definitions if supported, and validation workflow. Document any differences between Antigravity and Claude Code instead of assuming their agent/subagent features are interchangeable.


### Recommended first instruction
> Read the repo `CLAUDE.md`, the V2 roadmap, and this operating guide. Act as the curriculum orchestrator. Inspect the current repository and create a baseline audit first. Spawn bounded, read-only research subagents in parallel for independent topics listed above. Require source-backed briefs and record evidence in the source ledger. Do not start writing lessons yet. Synthesize findings into a curriculum gap audit and a proposed content-generation plan; report file ownership, stages, dependencies, risks, and uncertainties. Proceed only after research and curriculum are locked. Use checkpoints and manifest updates throughout.


## Current orchestration documentation links (check at runtime)
- Subagents: https://code.claude.com/docs/en/sub-agents
- Agent teams: https://code.claude.com/docs/en/agent-teams
- Agents overview: https://code.claude.com/docs/en/agents
- Skills: https://code.claude.com/docs/en/skills
- Anthropic subagent guidance: https://claude.com/resources/articles/subagents-in-claude-code

---

## Inputs
1. `AI_Engineer_Unified_Master_Roadmap_V2.md` — canonical syllabus, module sequence, completion criteria and certification mapping.
2. This file — content quality, generation workflow, certification study-artifact requirements, validation and repository rules.
3. Official/current resources discovered through web research, especially Anthropic's official docs and exam guides, MCP specification, OWASP, NIST and framework documentation.
4. Existing reference curriculum for gap comparison only: https://github.com/dip4k/senior-engineer-to-ai-engineer-roadmap/blob/main/AI_ENGINEER_ROADMAP.md

Do not copy this reference roadmap. Use it to identify missing concepts, depth, implementation and architecture topics, and research directions. Independently verify each important technical claim.


## Audience and voice

- Experienced senior software engineer, tech lead, platform/backend/cloud engineer, or solution architect transitioning to Applied AI Engineering.
- Assume strong software engineering and distributed-system fundamentals, but do not assume AI-specific vocabulary.
- Teach in natural, human language—like an excellent engineering instructor working through a concept with a capable colleague.
- Be clear, complete, direct and specific. Define unfamiliar terms at first use.
- Do not use jargon as a substitute for explaining the mechanism.
- Do not write artificially dramatic or marketing-style prose.
- Avoid unexplained abbreviations, buzzword lists, filler, repetitive summaries and excessive Mermaid diagrams.
- Default primary implementation examples to C#/.NET where suitable for the learner; use Python when it is the natural AI/data ecosystem choice. Explain language-specific choices.
- Examples should be enterprise-relevant and include insurance, e-commerce, customer support, supply chain or internal knowledge systems when helpful.


## Non-negotiable teaching standards

Every generated study guide must:
1. Explain what the concept is in plain language.
2. Explain the problem it solves and why an engineer needs it.
3. Establish a mental model before presenting technical details.
4. Explain how it works step by step, without skipping essential mechanics.
5. Identify prerequisites and build on earlier lessons.
6. Show a realistic example and walkthrough.
7. Explain implementation approaches, not just definitions.
8. Discuss alternatives and decision trade-offs.
9. Include failure modes, edge cases and production implications.
10. Include testing, validation and measurable outcomes.
11. Connect to Claude ecosystem features where relevant, without treating Anthropic-specific APIs as universal AI concepts.
12. Include links to credible, relevant sources and state version/date for changing APIs or features.
13. Have practical exercises and solutions or evaluation rubrics.
14. Include certification-specific perspective where relevant.
15. Avoid repeating material. Link to the canonical explanation and add only context needed by the current lesson.

Never generate incomplete sections with placeholder text such as "etc.", "more to come", "add details later", "TODO", or vague bullet lists.


## Curriculum architecture

Create one new repository with this structure, adapting if the roadmap provides a more appropriate naming convention. Keep paths consistent and link them from the root README.


```text
ai-engineer-unified-roadmap/
├── README.md
├── ROADMAP.md
├── CONTRIBUTING.md
├── CHANGELOG.md
├── CURRICULUM-MANIFEST.yaml
├── .github/workflows/
│   └── curriculum-validation.yml
├── 00-LEARNING-GUIDE/
│   ├── How-to-Use-This-Curriculum.md
│   ├── Prerequisite-Map.md
│   ├── Progress-Tracker.md
│   ├── Study-Strategy.md
│   ├── Lesson-Template.md
│   ├── Glossary.md
│   └── Resource-Curation-Policy.md
├── 01-LLM-FOUNDATIONS/
├── 02-PROMPT-ENGINEERING/
├── 03-CONTEXT-ENGINEERING/
├── 04-RAG-AND-KNOWLEDGE-SYSTEMS/
├── 05-TOOLS-API-AND-MCP/
├── 06-AGENTS-AND-ORCHESTRATION/
├── 07-EVALUATION-ENGINEERING/
├── 08-AI-SECURITY-AND-GOVERNANCE/
├── 09-OBSERVABILITY-AND-SRE/
├── 10-COST-LATENCY-AND-SCALE/
├── 11-ADVANCED-AGENTS-AND-DURABILITY/
├── 12-CODING-AGENTS-AND-AI-SDLC/
├── CAPSTONE/
│   └── Enterprise-Insurance-Claims-AI/
├── CERTIFICATION-PREP/
│   ├── README.md
│   ├── BLUEPRINT-VERSION-LOG.md
│   ├── DEVELOPER-PROFESSIONAL/
│   │   ├── Exam-Blueprint.md
│   │   ├── Coverage-Matrix.md
│   │   ├── Domain-Study-Guides/
│   │   ├── Scenario-Bank/
│   │   ├── Artifact-Diagnostics/
│   │   ├── Cheat-Sheets/
│   │   ├── Refreshers/
│   │   ├── Question-Bank/
│   │   ├── Mock-Exams/
│   │   └── Error-Notebook.md
│   └── ARCHITECT-PROFESSIONAL/
│       ├── Exam-Blueprint.md
│       ├── Coverage-Matrix.md
│       ├── Domain-Study-Guides/
│       ├── Architecture-Scenarios/
│       ├── Decision-Tradeoffs/
│       ├── Cheat-Sheets/
│       ├── Refreshers/
│       ├── Question-Bank/
│       ├── Mock-Exams/
│       └── Error-Notebook.md
├── PORTFOLIO/
│   ├── Architecture-Decision-Records/
│   ├── Production-Case-Studies/
│   ├── Performance-Reports/
│   └── Security-Reviews/
└── scripts/
    ├── validate-links.py
    ├── validate-curriculum.py
    └── verify-labs.py
```


## Required study-guide structure

Each substantial topic or module guide should use the following format. Minor reference pages may use a reduced format, but must not omit essential teaching or correctness information.

### 1. Overview and motivation
- What is the subject?
- Why does it exist?
- What engineering problem does it solve?
- When does it matter in real systems?
- What is the learner expected to know beforehand?

### 2. Learning objectives
Write measurable outcomes with verbs such as explain, compare, implement, evaluate, troubleshoot, design and justify.

### 3. Plain-language mental model
Use a concrete analogy only if it improves understanding. Then clarify where the analogy stops being accurate.

### 4. Concepts and mechanics
- Define each core concept.
- Explain how it works.
- Walk through the flow in order.
- Define terminology as it appears.
- Include diagrams only where they reduce complexity.
- Cover key variants, boundaries and assumptions.

### 5. Engineering patterns and implementation
- Recommended patterns and why they work.
- A complete realistic example.
- C#/.NET example when appropriate; Python for AI ecosystem-specific work when more useful.
- Explain important code rather than dumping it.
- Include config, schemas, error handling, tests and expected output when relevant.
- Code must be runnable or clearly labeled pseudocode.

### 6. Alternatives and trade-offs
Use decision tables when useful. Include use cases, advantages, limitations, cost, latency, reliability, complexity, security and operational implications.

### 7. Production and failure modes
Include realistic scenarios, symptoms, evidence, root cause, remediation, permanent fix, regression test and monitoring improvement.

### 8. Claude ecosystem and current platform specifics
- Relevant API/SDK/Claude Code/Agent SDK/Managed Agents/MCP/Skills features as appropriate.
- Explain feature purpose and how it fits conceptually.
- State official reference link and date verified.
- Distinguish GA, beta, preview, deprecated or platform-specific status.
- Do not invent capabilities or assume feature parity across Anthropic API, AWS Bedrock, Google Vertex AI or Microsoft Foundry.

### 9. Hands-on exercises
Include:
- Beginner warm-up
- Core implementation exercise
- Debugging or failure exercise
- Architecture decision exercise
- Stretch challenge

Provide setup, acceptance criteria, expected output, test instructions and solution/rubric. Exercises must be achievable and build on earlier modules.

### 10. Certification lens
- Developer: implementation, operation, security, testing, debugging, evaluation, logs, traces, configs and incident scenarios.
- Architect: business requirements, constraints, architecture choice, trade-offs, stakeholder needs, lifecycle, governance and decision communication.

### 11. Summary and refresher
- Key concepts
- Rules of thumb
- Decision checklist
- Common traps
- Short refresher that can be read in 5–10 minutes

### 12. Knowledge check and Q&A
- At least 10 questions for module guides, more for high-weight certification domains.
- Mix conceptual, scenario, select-best-option, diagnose-artifact and explain-your-choice questions.
- Provide answers after the questions in a separate section, with detailed rationale.
- Explain why plausible wrong answers are wrong.
- Never use or reproduce live exam items or proprietary question banks. Create original questions.


## Roadmap completeness research

Before generating full study content, perform an exhaustive-but-curated research audit. “Exhaustive” means complete coverage of the important competencies, not collecting every framework, tool or research paper.

### Research workflow
1. Read the entire supplied master roadmap.
2. Inspect the referenced existing roadmap at `AI_ENGINEER_ROADMAP.md` and its linked table of contents. Use it as a coverage comparison, not as content to copy.
3. Build a topic taxonomy across the 12 modules.
4. Research current official documentation and credible primary sources.
5. Identify missing topics, weak explanations, prerequisite gaps, dated/obsolete material, unsupported claims and duplicate subjects.
6. Classify topics as Core, Engineering, Advanced or Deep Dive.
7. Prioritize gaps using foundational importance, production relevance, senior-level architectural value, certification relevance and learning dependency.
8. Build a gap matrix before generating content.
9. Write the roadmap and certification mapping.
10. Generate module study guides in dependency order.
11. Validate each module, labs, code and internal references.

### Source hierarchy
1. Official vendor/platform documentation and exam guides.
2. Official standards, specifications and security frameworks.
3. Original research papers for mechanisms and foundational claims.
4. Maintainer documentation for tools and frameworks.
5. Reputable engineering blogs, talks and postmortems—clearly labeled as secondary sources.

For all changing information, record URL, title, source owner, last verified date, version/status, module, and why the resource matters. If a URL is unavailable, do not fabricate a replacement. Use alternative sources and record the limitation.


## Certification coverage requirements (must be exact and versioned)

Certification coverage is a separate deliverable from the AI Engineer syllabus. Use the official guides as source of truth. Create one study page per domain, an exact objective checklist, and a matrix mapping every official objective to study content and practice.

### Claude Certified Developer – Professional (CCDV-P)
Guide version 1.0 effective November 2026. Exam facts: 70 items (60 scored, 10 unscored), 120 minutes, passing scaled score 720. Eight domains:
1. Advanced Agent Architecture and Orchestration — 17%
2. Production Integration, Reliability, and Knowledge Grounding — 20%
3. Observability and Production Monitoring — 12%
4. Advanced Debugging and Incident Response — 10%
5. Evaluation Engineering and Quality Assurance — 12%
6. Cost and Latency Optimization at Scale — 8%
7. Runtime Guardrails and Production Security — 11%
8. Agent Fleet Operations for Software Delivery — 10%

### Claude Certified Architect – Professional (CCAR-P)
As of 30 November 2026, use the currently effective November guide v1.1, unless the candidate's exam date requires a different blueprint. The currently effective guide has 63 items, 120 minutes, passing scaled score 720, and seven domains:
1. Solution Design and Architecture — 17%
2. Claude Models, Prompting and Context Engineering — 13%
3. Integration — 19%
4. Evaluation, Testing and Optimization — 16%
5. Governance, Safety and Risk Management — 14%
6. Stakeholder Communication and Lifecycle Management — 14%
7. Developer Productivity and Operational Enablement — 7%

**Version watch:** A revised CCAR-P v1.1 guide with an effective date of 7 December 2026 exists. If the exam is on or after the effective date, re-read that guide and update the coverage matrix, domain sheets, question banks and weights before using this prep set. Do not mix versions. The roadmap author must clearly label the exam blueprint date/version used.

### Per certification domain, generate these artifacts
1. `Domain-Overview.md`: official domain name, weight, what competence means, objectives and exam lens.
2. `Domain-Study-Guide.md`: complete plain-language lessons covering every objective, concepts, mechanisms, patterns, decision rules, failures and worked examples.
3. `Scenario-Practice.md`: at least 20 original domain-focused scenarios with varied difficulty and context.
4. `Artifact-Diagnostics.md`: at least 8 artifact cases where candidate reads traces/logs/configs/code/architecture/evaluation data and identifies the best fix. Include answer key, diagnosis, fix and rejected alternatives.
5. `Cheat-Sheet.md`: concise printable domain summary, decision rules, important terms and common traps.
6. `Refresher.md`: quick revision sheet designed for 15–30 minutes before a mock exam.
7. `Question-Bank.md`: at least 30 original questions per domain where feasible, scenario-driven, with detailed answers and distractor rationale. Do not use actual leaked/live exam questions.
8. `Domain-Readiness-Checklist.md`: objective-by-objective self-assessment and evidence fields.
9. Domain links and references: official source links, version and date checked.

High-weight domains may require more questions and deeper coverage. Keep question bank coverage mapped to objective IDs to prevent gaps.


## Scenario design rules

Scenarios must be realistic and senior-level. Avoid trivial questions that only test definitions. Include some of the following:
- Business requirement and measurable success metric.
- Architectural constraint or competing SLA.
- Tool, agent, retrieval or model failure.
- Logs, traces, config snippets, metrics or architecture diagrams.
- Multi-tenant or security boundary.
- Budget, latency, reliability or throughput limit.
- A change request, rollout, incident or migration.
- Several plausible solutions, with one best answer for the given constraints.

For every question, explain:
- What evidence in the scenario matters?
- Why the selected answer is best under the constraints?
- Why the alternatives are inferior or riskier?
- What principle should the learner remember?


## Q&A and assessment standards

- Original questions only; never reproduce live exam questions.
- Provide a mix of MCQ, multiple-select, short answer, architecture case and artifact diagnosis.
- Do not make the correct option obvious through length, phrasing or pattern.
- Randomize correct answer positions.
- For multiple-select, state how many options to choose.
- Avoid trick wording unless it tests a real ambiguity.
- Give comprehensive rationales, not just answer letters.
- Track objective IDs for every question.
- Avoid reusing the same scenario with minor wording changes to inflate question count.


## Module-level certification overlays

Every 12-module study unit should include a short Developer checkpoint and Architect checkpoint. These are not substitutes for the separate exam domain guides.
- Developer checkpoint: logs, trace, config, code, implementation, testing, incident, security and operations.
- Architect checkpoint: requirements, constraint, architecture options, trade-off, stakeholder communication, risk and lifecycle decision.


## Capstone

Use a progressive Enterprise Insurance Claims AI project as the main capstone. It assists claims officers by extracting claim information, retrieving policy evidence, identifying missing information, summarizing and recommending next steps, and invoking only controlled tools. High-impact actions require deterministic policy checks and human approval.

Evolve the capstone module by module; do not build it all at once. Each module should add a feature, quality measure, test suite, architecture note and certification scenario.


## Progress management

Create and maintain:
- Master module tracker (status, theory, lab, assessment, artifact, review date).
- Certification objective trackers, separate for Developer and Architect.
- Study session log.
- Error notebook.
- Resource version/update log.
- Capstone milestone tracker.

A topic is not marked complete because a document exists. Completion requires the learner to explain, implement, test, troubleshoot, and make an informed decision.


## Repository quality gates

Build scripts or CI checks for:
- Markdown and link validation.
- Required lesson sections and metadata.
- Module and certification mapping integrity.
- Resource URL, version/date and source metadata.
- Code example execution or compilation where feasible.
- Lab verification.
- No broken internal links.
- No duplicate canonical content or excessive cross-module repetition.
- No placeholder text or unfinished sections.
- Certification objectives all mapped to lessons and practice artifacts.
- Change log and blueprint-version integrity.

Human review is still required for accuracy, clarity, completeness, teaching quality, security and trade-off reasoning.


## Generation workflow — staged and auditable

### Stage 0 — Inventory/baseline: inspect existing files, mark gaps, preserve user work.
### Stage 1 — Parallel research: use specialist read-only agents for independent curriculum domains; return source-backed briefs only.
### Stage 2 — Synthesis/curriculum lock: orchestrator reconciles sources, creates ledger and gap audit, confirms sequence/tier/dependencies before authoring.
### Stage 3 — Scaffold/navigation: create repository structure, README, roadmap, manifest, tracker, lesson template, glossary, study strategy, research ledger, work log, and validation checks; test links.
### Stage 4 — Authoring batches: assign unique module files to writers; write 2–3 modules at a time; use approved research and the teaching contract; avoid thin outlines.
### Stage 5 — Certification overlay: independent mapper verifies official current Developer/Architect objectives and version/date. Never invent domain weights; flag unavailable details.
### Stage 6 — Labs/project ladder/capstone: build progressively from P0–P6, then complete integrated insurance-claims capstone. Reuse earlier work.
### Stage 7 — Review: separate read-only reviewers for technical, pedagogy, certification, security, sources/links, and cross-module consistency; integrate fixes and re-review.
### Stage 8 — Final validation: verify manifest/file alignment, links, source ledger, cross-references, placeholders, duplicates, completeness, tests/evals, and certification version. Report exact checks and failures; do not claim unrun checks.

At each batch checkpoint update manifest/work log, record open issues and next steps, and commit if Git is available. Prioritize correctness/safety, coverage, teaching quality, then polish.


## Quality rubric (score each module 0–5)

| Criterion | 0 | 3 | 5 |
|---|---|---|---|
| Concept clarity | Missing/confusing | Understandable with gaps | Clear, natural, complete explanation |
| Coverage | Major gaps | Most core items | All objectives and important edges covered |
| Progression | Disjointed | Mostly logical | Prerequisites and flow are seamless |
| Mechanism | Buzzwords | Partial explanation | Mechanism explained accurately step by step |
| Engineering | No implementation | Some examples | Complete implementation guidance and validation |
| Trade-offs | None | Generic | Concrete constraints and decision rules |
| Production | No failure context | Some failure cases | Realistic failures, mitigations and monitoring |
| Exercises | Missing | Basic | Graduated exercises with solution/rubric |
| Assessment | Definitions only | Mixed questions | Scenario-rich, objective-mapped assessments |
| Sources | Missing/stale | Some relevant sources | Primary sources, version/date and traceability |

Minimum release threshold: no criterion below 3; Coverage, Concept Clarity, Progression, Engineering, Production and Assessment must score at least 4. A module must not be declared complete if its score is below the threshold or if an objective is uncovered.


## Research and accuracy policy

- Web research is mandatory for current technologies, official APIs, platform behavior, SDKs, models, certifications and version-sensitive claims.
- Cite or link sources close to claims. Prefer official sources.
- If sources conflict, explain the conflict and choose the most authoritative and current source; note uncertainty.
- Do not claim exhaustive verification if only a summary or search snippet was reviewed.
- Never invent version numbers, features, exam weights, official requirements, links, test results or benchmark values.
- Clearly label recommendations, opinions, experimental approaches and official facts.
- Do not assume Anthropic feature parity across cloud platforms.
- Use secure examples and avoid exposing credentials.


## Final acceptance criteria

The new repo is acceptable only when:
- It has one stable and navigable learning roadmap.
- All 12 modules have prerequisites, outcomes, complete topic coverage and assessment.
- Content is written in clear, human language with an organic learning flow.
- Senior/lead-level architecture and production depth is present without overwhelming foundations.
- Certification coverage is mapped accurately to official objectives and versioned.
- Every certification domain has a study guide, scenario bank, artifact diagnostics, cheat sheet, refresher, Q&A with explanations and readiness checklist.
- Labs and capstone work are runnable or reproducibly documented.
- Links and manifests validate.
- No duplicate content, unexplained jargon, placeholders or unsupported claims remain.
- A final curriculum audit report shows coverage, quality scores, remaining gaps and maintenance recommendations.

## Start command

Begin with **Stage 0 and Stage 1 only**: inspect, research, audit completeness, compare against the reference roadmap, confirm certification blueprint versions, and present the proposed curriculum and gap report. Do not generate all study guides until the roadmap and certification matrices have been finalized and approved.


## Agent-oriented final launch command

Use the Recommended first instruction above as the opening task. Explicitly request subagents and staged execution; do not ask for all files to be generated in one pass.
