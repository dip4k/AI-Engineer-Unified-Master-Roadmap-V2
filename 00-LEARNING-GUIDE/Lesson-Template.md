# Adaptive Module Guide & Fluency Contract

Every module study guide (`M00`–`M14`) is designed for **human readability, visual clarity, and topic-driven flow** first. Rather than forcing every topic into a rigid 12-section boilerplate, authors adapt section titles, ordering, and depth to fit the subject—while ensuring every module covers the core pedagogical building blocks and all **19 Roadmap §8 elements** ([AI_Engineer_Unified_Master_Roadmap_V2.md](../AI_Engineer_Unified_Master_Roadmap_V2.md) §8) without repeating content.

---

## 1. Topic-Driven Structure vs. Default 12-Section Blueprint

Use the **6 Core Building Blocks** below in whatever order best teaches the topic (the classic 12-section layout in §3 is an **optional default**, not a mandatory straitjacket):

| Core Building Block | Roadmap §8 Elements Covered | When to Adapt Structure by Topic |
|---|---|---|
| **1. Hook, Motivation & Objectives** | `Why this matters`; `Prerequisites`; `Learning outcomes` | Open with a relatable "Demo vs. Product" story or problem; skip heavy postmortems until the happy path is clear. |
| **2. Mental Model, Visuals & Core Mechanics** | `Concept and mental model`; `How it works` | Pair plain-English analogies with **Mermaid diagrams** (`flowchart`, `sequenceDiagram`, `stateDiagram-v2`) and a 10–15 line "Hello World" trace. For Security (`M08`), teach the concrete attack/defense story *before* OWASP lookup tables. |
| **3. Engineering Implementation** | `Engineering patterns`; `Worked example` | Progress from a minimal Python snippet to the full typed module harness (`P0`–`P6`) with automated `unittest` checks. |
| **4. Trade-Offs, Failure Modes & Platform Notes** | `Decision guide`; `Production concerns`; `Common mistakes`; `Claude/platform notes` | Merge or interleave trade-offs and failure modes where natural; isolate dated SDK/model/cloud parity tables cleanly. |
| **5. Hands-On Labs & Certification Lens** | `Hands-on lab`; `Completion gate`; `Developer/Architect lens` | Provide graduated labs + role checkpoints (`CCDV-F`, `CCDV-P`, `CCAR-P`). |
| **6. Crisp Refresher, Q&A & Resources** | `Summary/refresher`; `Resources`; `Knowledge check`; `Scenario practice` | Keep refresher to a 5-minute checklist (no re-explaining mechanics), followed by Q&A with option-aligned rationales and dated sources. |

---

## 2. Mandatory Authoring Rules

### 2.1 Python 3.12+ & Technical Accuracy Standard
- **Default Language:** Write **all** runnable code, SDK snippets, labs, `P0`–`P6` projects, the Capstone, and certification artifact examples in **Python 3.12+**. Mention TypeScript or C#/.NET only briefly when comparing polyglot enterprise integration trade-offs.
- **Locked Ecosystem APIs:** Verify every snippet against [SOURCE-LEDGER.md](../RESEARCH/SOURCE-LEDGER.md) and [CURRICULUM-GAP-AUDIT.md](../RESEARCH/CURRICULUM-GAP-AUDIT.md):
  - `anthropic>=2.14.0,<3`: Use `output_config={"format": ...}` on `.create()` and `output_format=PydanticModel` on `.parse()`/`.stream()`. Use `thinking={"type": "adaptive"}` + `output_config={"effort": ...}` on `4.7+`/`5.x` (never `budget_tokens`, which returns `400`). Never use assistant prefill on `4.6+`. Account for built-in OTel tracing before adding `opentelemetry-instrumentation-genai-anthropic`.
  - `mcp[cli]>=2.3.0,<3`: Use `MCPServer` (`from mcp.server import MCPServer`) and `streamable_http_client` (never legacy `FastMCP` or `streamablehttp_client`).
  - `claude-agent-sdk`, `langgraph>=1.2.0,<2`, `temporalio>=1.35.0,<2`, `docling>=2.154.0,<3`, `pgvector>=0.4.0,<0.6` (`pgvector>=0.8.7` server), `qdrant-client>=1.17.0,<2`, `ragas>=0.4.0,<0.5`, `ranx`, `pydantic`, and Python stdlib `unittest` (run via `python scripts/verify-labs.py`; `pytest` is optional).
- **Runnable vs. Pseudocode:** Every Python block must either be runnable Python 3.12+ (with explicit imports/dependencies and zero hardcoded secrets) or start with `# PSEUDOCODE:` on line 1.

### 2.2 Canonical Ownership & Cross-Linking Rules
Each cross-cutting concept has **one canonical owner module** defined in [ROADMAP.md](../ROADMAP.md) §3:
- **If your module is the canonical owner:** Explain the full mechanism step by step in Section 4 and provide the reference Python implementation in Section 5.
- **If your module is a downstream consumer:** Link directly to the canonical module's guide (for example, `[M03 Prompt Caching](../03-CONTEXT-ENGINEERING/README.md)`) instead of repeating the theory. Add **only** the task-specific application context (such as caching prefixes during Contextual Retrieval in `M04` or stacking caching with Batch API in `M10`).
- **Link Safety:** Never link to a directory or file that does not yet exist on disk. Reference planned Stage 5/6 paths in backticks with status (for example, `` `CAPSTONE/Enterprise-Insurance-Claims-AI/` (`Planned — Stage 6`) ``) until the target file lands.

### 2.3 Voice, Visuals, Progressive Disclosure & Anti-Placeholder Rules
- **Human-First Prose & Clean Citations:** Write in full, clear teaching sentences for senior and lead software engineers. Explain **why** a concept matters and **how** it works simply before introducing acronyms, symbols, or formulas. Keep `SRC-xxx` tags and exact patch-version lists out of mid-sentence teaching prose in Sections 1–5 (place them at the end of subsections, in Section 8, or in Section 11 Resources) so reading flow stays smooth.
- **Acronym Expansion:** Expand every technical acronym on first use in a module (for example, *Reciprocal Rank Fusion (`RRF`)*) rather than assuming the reader remembers every abbreviation.
- **Visuals & Diagrams Standard:** Every module (`M00`–`M14`) must include **at least 1–2 Mermaid diagrams** (`flowchart`, `sequenceDiagram`, or `stateDiagram-v2`) and **at least 1 worked numerical/token trace or before/after comparison table** outside the §6 and §8 template tables. Follow GitHub Mermaid 12.3.0+ guidelines to prevent `<foreignObject>` truncation: include YAML frontmatter with `fontFamily: "Arial, sans-serif"`, top-level `htmlLabels: false` for `flowchart`/`stateDiagram-v2` (and `flowchart: { padding: 16 }` for flowcharts), prefer `flowchart TD` for 4+ nodes, wrap labels to `<= 25` chars/line (`\n` in `flowchart`/`stateDiagram-v2`; `<br/>` in `sequenceDiagram`), quote labels with spaces/parentheses/brackets, and omit hardcoded `theme` settings.
- **Progressive Disclosure ("Hello World" → Production):** Teach the happy path and a minimal 10–15 line Python or numerical trace first before introducing multi-class production harnesses, CVEs, or 20-row taxonomy tables (teach the mechanism/story first; place large reference tables as synthesis maps). Add 1–2 sentence narrative bridges between Sections 1 → 3 → 4 → 5 → 6, and interpret Section 5 outputs before jumping into Section 6 tables.
- **Zero Cross-Section Repetition:** Each section has a distinct role—do not copy-paste the same explanations across sections (§1 motivates why/when, §3 builds the mental model, §4 traces mechanics, §5 implements in Python, §6 compares trade-offs, §7 diagnoses failures, §11 summarizes concisely).
- **Zero Placeholders:** Never leave `TODO`, `TBD`, `etc.`, `more to come`, `add details later`, or stub bullets. Every section, code example, rubric, and answer rationale must be complete at author submission time.

### 2.4 Quality Rubric & Release Gate (`0`–`5` Scale)
Before any module transitions from `drafted` -> `reviewing` -> `validated` -> `complete` in [CURRICULUM-MANIFEST.yaml](../CURRICULUM-MANIFEST.yaml), independent read-only reviewers score all 10 criteria from `0` to `5` ([CONTRIBUTING.md](../CONTRIBUTING.md) §3):

| Criterion | Minimum Required Score | What Reviewers Verify |
|---|---|---|
| **Concept clarity** | **`>= 4`** | Plain, direct prose; mechanisms explained before jargon |
| **Coverage** | **`>= 4`** | All module objectives and key edge cases addressed |
| **Progression** | **`>= 4`** | Prerequisites honored; logical escalation from mental model to failure modes |
| **Mechanism** | `>= 3` | Step-by-step flow accurate without hand-waving |
| **Engineering** | **`>= 4`** | Runnable/typed Python 3.12+ patterns, schemas, error handling, and tests |
| **Trade-offs** | `>= 3` | Concrete decision constraints (no generic pros/cons lists) |
| **Production** | **`>= 4`** | Realistic failure modes, trace/log evidence, fixes, regression tests, alerts |
| **Exercises** | `>= 3` | All 5 graduated exercises with setup, acceptance criteria, tests, and rubric |
| **Assessment** | **`>= 4`** | `>= 10` questions + `>= 3` scenarios, objective-mapped, distractor rationales |
| **Sources** | `>= 3` | Primary (`T1`/`T2`) sources with version, date verified, and Source Ledger IDs |

**Release Gate:** **No criterion < 3**, the six bolded criteria above **`>= 4`**, zero placeholders, zero broken links, and verified Python syntax/tests (`python -m py_compile` + stdlib `unittest` via `python scripts/verify-labs.py`; `pytest` optional).

---

## 3. Copyable Module Study-Guide Template

Authors copy the Markdown skeleton below when creating a module study guide.

```markdown
# MXX — <Module Title>

- **Module ID:** `MXX`
- **Tier:** `Diagnostic | Core | Engineering | Advanced | Core awareness + lab | Optional specialization`
- **Prerequisites:** `MXX`, `MYY` (link to Prerequisite-Map.md)
- **Canonical Ownership Scope:** <Exact topics owned by this module per ROADMAP.md §3>
- **Default Stack:** Python 3.12+ (`<pinned packages>`)
- **Source Ledger IDs:** `SRC-XXX`, `SRC-YYY`
- **Last Verified Date:** `YYYY-MM-DD`

---

## 1. Overview and motivation

### Why this matters
<State the real engineering problem, why this capability exists, and when it matters in production systems.>

### Prerequisites
<List required prior modules and exact baseline skills. Link to canonical owner modules for deeper background.>

---

## 2. Learning objectives

By the end of this module, you can:
1. **Explain** <mechanism in plain language>.
2. **Compare** <architectural options under explicit constraints>.
3. **Implement** <typed Python 3.12+ pattern with validation and tests>.
4. **Evaluate** <measurable quality/latency/cost property>.
5. **Troubleshoot** <realistic failure mode from logs/traces/metrics>.
6. **Design & Justify** <system boundary or architecture choice>.

---

## 3. Plain-language mental model

<Explain the core concept clearly without buzzwords. Include one concrete analogy only if it sharpens intuition, followed immediately by an explicit "Where the analogy breaks" note.>

---

## 4. Concepts and mechanics

<Walk through each core concept, component, and data/control flow step by step. Define terms at first use. Add a Mermaid or ASCII diagram only when it reduces complexity. State key variants, boundaries, and assumptions.>

---

## 5. Engineering patterns and implementation

### Recommended Python 3.12+ patterns
<Explain why each pattern works, its configuration, schemas, and error handling.>

### Worked example
<Complete, runnable Python 3.12+ implementation with step-by-step commentary, automated stdlib `unittest` test/validation (`pytest` optional), and exact expected output.>

---

## 6. Alternatives and trade-offs

### Decision guide
| Option | Best When | Avoid When | Cost & Latency | Reliability & Complexity | Security & Ops Impact |
|---|---|---|---|---|---|
| Option A | | | | | |
| Option B | | | | | |

<Concrete decision rules explaining why one option wins under specific SLA, budget, or compliance constraints.>

---

## 7. Production and failure modes

### Production concerns & failure scenarios
For each realistic failure scenario document:
- **Symptom:** What operators or users observe.
- **Evidence:** Exact log line, trace span, HTTP status, or metric shift.
- **Root cause:** Underlying mechanism causing the failure.
- **Immediate remediation & permanent fix:** How to stabilize and fix structurally.
- **Regression test & monitoring improvement:** Automated test and alert threshold.

### Common mistakes
<List concrete engineering mistakes, why experienced developers make them, and how to prevent them.>

---

## 8. Claude ecosystem and current platform specifics

<Document relevant Anthropic API, Python SDK, Claude Code, Agent SDK, Managed Agents, MCP, or Skills behaviors.>
- **Verification Status & Date:** State `GA`, `Beta`, `Preview`, `Deprecated`, or `Retired` and verification date (`YYYY-MM-DD`).
- **Cloud Parity Matrix:** Explicitly note differences across Anthropic API, Amazon Bedrock, Google Vertex AI, and Microsoft Foundry—never assume parity.

---

## 9. Hands-on exercises

### 9.1 Beginner warm-up
- **Setup & Goal:** ...
- **Acceptance criteria & expected output:** ...

### 9.2 Core implementation exercise
- **Setup & Goal:** ...
- **Acceptance criteria, test instructions & solution rubric:** ...

### 9.3 Debugging or failure exercise
- **Broken artifact / failure symptom:** ...
- **Diagnosis & fix rubric:** ...

### 9.4 Architecture decision exercise
- **Constraints & SLA:** ...
- **Required ADR / trade-off rubric:** ...

### 9.5 Stretch challenge
- **Extended production constraint:** ...
- **Validation criteria:** ...

### Completion gate
Verify all 7 module completion criteria (plain explanation, Python 3.12+ implementation, passing tests/evals, failure diagnosis, written ADR/trade-off, closed-book Q&A, and `P0`–`P6`/Capstone deliverable).

---

## 10. Certification lens

### Developer certification lens (`CCDV-F` / `CCDV-P`)
<Focus on Python SDK mechanics, configs, trace/log diagnosis, security guardrails, debugging, and CI quality gates.>

### Architect certification lens (`CCAR-P`)
<Focus on business constraints, deployment surface selection, governance/compliance, cost/latency trade-offs, and stakeholder decisions.>

---

## 11. Summary and refresher

- **Key takeaways:** <5-minute bullet refresher>
- **Rules of thumb & decision checklist:** <Actionable pre-flight checks>
- **Common traps:** <Rapid anti-pattern list>

### Resources
<Curated T1/T2 sources formatted per Resource-Curation-Policy.md: title, URL, type, version/date checked, why it matters, and Ledger ID.>

---

## 12. Knowledge check and Q&A

### Questions (10+ mixed original items)
<Mix conceptual, select-best-option, diagnose-artifact (trace/log/config/code), and explain-your-choice questions mapped to module objectives.>

### Scenario practice (3+ graduated scenarios: Easy -> Medium -> Hard)
<Realistic senior scenarios with competing SLAs, constraints, and artifacts.>

### Answer key & distractor rationales
<Separate section after all questions. For every item explain: (1) key evidence, (2) why the best answer satisfies all constraints, (3) why each distractor fails, and (4) the underlying engineering principle.>
```
