# Contributing & Curriculum Authoring Contract

This repository is built as an audited, staged engineering system—never as a one-shot prompt dump. Whether you are a human contributor or an AI coding agent operating under [AGENTS.md](./AGENTS.md), [GEMINI.md](./GEMINI.md), or [CLAUDE.md](./CLAUDE.md), every change must obey the workflow, file-ownership rules, quality rubric, and validation gates below.

---

## 1. Staged Execution Workflow (Stages 0–8)

Never write module study guides before research is verified and scope is locked. All work progresses through explicit gates recorded in [WORKLOG.md](./WORKLOG.md) and [CURRICULUM-MANIFEST.yaml](./CURRICULUM-MANIFEST.yaml):

| Stage | Purpose | Key Outputs & Gate |
|---|---|---|
| **Stage 0** | Baseline Audit | Inventory repo state in [RESEARCH/BASELINE-AUDIT.md](./RESEARCH/BASELINE-AUDIT.md) |
| **Stage 1 / 1.5** | Parallel Read-Only Research | Source-backed research briefs logged in [RESEARCH/SOURCE-LEDGER.md](./RESEARCH/SOURCE-LEDGER.md) (`SRC-001`–`SRC-069`) |
| **Stage 2** | Synthesis & Curriculum Lock | Reconcile gaps in [RESEARCH/CURRICULUM-GAP-AUDIT.md](./RESEARCH/CURRICULUM-GAP-AUDIT.md); lock `curriculum_locked: true` |
| **Stage 3** | Scaffold & Governance | **3A:** Root docs (`README.md`, `ROADMAP.md`, `CONTRIBUTING.md`, `CHANGELOG.md`); **3B:** `00-LEARNING-GUIDE/` (`Planned`); **3C:** `scripts/` validators & CI (`Planned`) |
| **Stage 4** | Authoring Batches (1–6) | 1 writer per module, 2–3 related modules per batch, following canonical ownership boundaries |
| **Stage 5** | Certification Overlay | Map `CCDV-F`, `CCDV-P`, and `CCAR-P` strictly against locally archived official PDFs |
| **Stage 6** | Labs, `P0`–`P6` & Capstone | Build runnable Python 3.12+ labs, portfolio projects, and the Enterprise Insurance Claims AI capstone |
| **Stage 7** | Independent Review & Repair | Read-only reviewers inspect technical accuracy, pedagogy, security, certification coverage, and links; integration editor repairs |
| **Stage 8** | Final Validation | Run full automated checks, verify all rubric scores, and record exact observed output in [WORKLOG.md](./WORKLOG.md) |

---

## 2. File Ownership, Read-Only Boundaries & State Transitions

### Single-Writer Ownership
- **Never assign two writers to the same file concurrently.**
- A `module-author` edits only their explicitly assigned module directory/file.
- A `certification-mapper` edits only their assigned `CERTIFICATION-PREP/` target files.
- An `integration-editor` edits only explicitly assigned cross-cutting, navigation, or repair files.

### Read-Only Research & Review Integrity
- Research and review roles (`curriculum-researcher`, `technical-reviewer`, `pedagogy-reviewer`, `security-reviewer`, `source-link-auditor`) operate **read-only**.
- Reviewers emit structured findings (`severity`, `file/heading`, `evidence`, `suggested fix`).
- **No reviewer may silently rewrite their own review to `PASS`.** Repairs are applied by an assigned writer or integration editor, then re-verified by the reviewer.

### Manifest Lifecycle States
Track every module in [CURRICULUM-MANIFEST.yaml](./CURRICULUM-MANIFEST.yaml) using the exact status enum:
`not_started` -> `researching` -> `drafted` -> `reviewing` -> `needs_revision` -> `validated` -> `complete`

Never mark a module `complete` simply because a draft file exists or an agent finished running.

---

## 3. Quality Rubric & Release Thresholds (0–5 Scale)

Every authored module is scored `0`–`5` across 10 criteria defined in [Antigravity_Claude_Master_Curriculum_Generation_Instructions_V2.md](./Antigravity_Claude_Master_Curriculum_Generation_Instructions_V2.md):

| Criterion | Score `0` | Score `3` | Score `5` |
|---|---|---|---|
| **Concept clarity** | Missing or confusing | Understandable with gaps | Clear, plain-language, complete explanation |
| **Coverage** | Major gaps | Most core items covered | All objectives and important edge cases covered |
| **Progression** | Disjointed | Mostly logical | Prerequisites and flow are seamless |
| **Mechanism** | Buzzword definitions | Partial explanation | Step-by-step mechanics accurately explained |
| **Engineering** | No implementation | Some examples | Complete implementation guidance and validation |
| **Trade-offs** | None | Generic pros/cons | Concrete constraints and decision rules |
| **Production** | No failure context | Some failure cases | Realistic failures, mitigations, and monitoring |
| **Exercises** | Missing | Basic | Graduated exercises with setup, tests, and rubric |
| **Assessment** | Definitions only | Mixed questions | Scenario-rich, objective-mapped questions + rationales |
| **Sources** | Missing or stale | Some relevant sources | Primary sources with version, date, and traceability |

**Mandatory Release Gate:**
- **No criterion may score below `3`.**
- **`Concept clarity`, `Coverage`, `Progression`, `Engineering`, `Production`, and `Assessment` must all score `>= 4`.**
- All mapped certification objectives must have explicit, non-placeholder evidence.

---

## 4. Unified Study-Guide Structure & Voice Standards

### 12-Section Structure (Reconciled with 19 Roadmap Headings)
Full module study guides follow the 12-section template from [Antigravity_Claude_Master_Curriculum_Generation_Instructions_V2.md](./Antigravity_Claude_Master_Curriculum_Generation_Instructions_V2.md), incorporating all 19 headings from [AI_Engineer_Unified_Master_Roadmap_V2.md](./AI_Engineer_Unified_Master_Roadmap_V2.md) without repetition:

1. **Overview and motivation** (*Why this matters; Prerequisites*)
2. **Learning objectives** (*Learning outcomes*)
3. **Plain-language mental model** (*Concept and mental model*)
4. **Concepts and mechanics** (*How it works*)
5. **Engineering patterns and implementation** (*Engineering patterns; Worked example*)
6. **Alternatives and trade-offs** (*Decision guide*)
7. **Production and failure modes** (*Production concerns; Common mistakes*)
8. **Claude ecosystem and current platform specifics** (*Claude/platform notes*)
9. **Hands-on exercises** (*Hands-on lab; Completion gate*)
10. **Certification lens** (*Developer certification lens; Architect certification lens*)
11. **Summary and refresher** (*Summary/refresher; Resources*)
12. **Knowledge check and Q&A** (*Knowledge check; Scenario practice*)

### Voice & Anti-Placeholder Rules
- Write for experienced software engineers in plain, direct language. Define unfamiliar AI terms at first use and explain mechanisms before introducing terminology.
- **Zero placeholders:** Never leave `TODO`, `TBD`, `etc.`, `more to come`, `add details later`, or vague stub bullets.
- **Respect canonical ownership:** Do not duplicate deep explanations owned by another module (see [ROADMAP.md](./ROADMAP.md) §3). Link to the canonical owner and add only task-specific context.

---

## 5. Python 3.12+ & Technical Accuracy Conventions

- **Default Language:** Write all runnable code, SDK snippets, labs, `P0`–`P6`, the Capstone, and `CERTIFICATION-PREP/` examples in **Python 3.12+**.
- **Verify APIs Against Locked Sources:** Consult [RESEARCH/SOURCE-LEDGER.md](./RESEARCH/SOURCE-LEDGER.md) and [RESEARCH/CURRICULUM-GAP-AUDIT.md](./RESEARCH/CURRICULUM-GAP-AUDIT.md) before writing SDK code. Key locked details include:
  - `anthropic>=2.14.0,<3`: `messages.parse(output_format=...)` / `messages.stream()` vs. `output_config.format` on `messages.create()`; adaptive thinking (`thinking={"type": "adaptive"}`) + `effort` on Claude `4.7+`/`5.x` (`budget_tokens` returns `400`); no assistant prefill on `4.6+`; built-in OTel tracing by default (avoid double-instrumenting with `opentelemetry-instrumentation-genai-anthropic`).
  - `mcp[cli]>=2.0.0,<3`: Use `MCPServer` and `streamable_http_client` (not legacy `FastMCP` / `streamablehttp_client`).
  - `claude-agent-sdk`: Use `query()` async generator or stateful `ClaudeSDKClient` (`await client.query(...)` + `client.receive_response()`).
  - **Cloud Parity Honesty:** Never assume feature parity across Anthropic API, Amazon Bedrock, Google Vertex AI, and Microsoft Foundry (for example, Microsoft Foundry rejects dynamic filtering, Agent Skills, programmatic tool calling, and Files API with `400`, and Claude Managed Agents is Anthropic-hosted only).
- **Runnable or Clearly Labeled:** Code blocks must either be runnable Python 3.12+ with explicit dependencies or be clearly labeled pseudocode. Never include real credentials or secrets.

---

## 6. Research, Citations & Certification Blueprint Policy

- **Source Hierarchy:** (T1) Official docs, exam guides, standards (MCP, OWASP, NIST, OTel, EUR-Lex/statutes), and primary papers -> (T2) Maintainer/cloud docs and practitioner postmortems -> (T3) Comparison roadmaps only (never cited as platform or exam authority).
- **Truthfulness:** Never fabricate URLs, SDK flags, benchmark figures, or exam weights. Label verified facts separately from recommendations and version-sensitive behavior.
- **Blueprint Immutability:** Never overwrite older archived exam PDFs in [CERTIFICATION-PREP/anthropic/official-guides/README.md](./CERTIFICATION-PREP/anthropic/official-guides/README.md) or erase legacy deltas in [CERTIFICATION-PREP/BLUEPRINT-VERSION-LOG.md](./CERTIFICATION-PREP/BLUEPRINT-VERSION-LOG.md).

---

## 7. Validation Gates

Before any stage or pull request is accepted:
1. **Link & Path Integrity:** Every Markdown link must resolve to an existing file on disk; planned directories must appear in backticks with status until created.
2. **Manifest & Worklog Alignment:** Every module, owner, dependency, and status in [CURRICULUM-MANIFEST.yaml](./CURRICULUM-MANIFEST.yaml) matches disk reality and [WORKLOG.md](./WORKLOG.md).
3. **Content Hygiene:** Zero placeholder tokens, zero unexplained jargon walls, and all 12 sections present in full module guides.
4. **Python & Lab Verification:** Syntax-check (`python -m py_compile`) and execute automated tests (`pytest` / `unittest`) for runnable examples and labs.
5. **Automated Validators (`scripts/`, `Planned — Stage 3C`):** Once Stage 3C lands, `scripts/validate-links.py`, `scripts/validate-curriculum.py`, `scripts/verify-labs.py`, and `.github/workflows/curriculum-validation.yml` will enforce these checks in CI. Until then, verify manually and report exact observed command output.
