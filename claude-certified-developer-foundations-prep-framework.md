# Claude Certified Developer Foundations — Preparation Framework

> **Purpose:** Reusable preparation brief for ChatGPT, Claude, Gemini, Antigravity, coding agents, and other study agents.  
> **Target:** Claude Certified Developer Foundations (CCDV-F), using the Version 1.1 blueprint described as effective December 7, 2026.  
> **Preparation context:** The learner has passed Claude Certified Architect Foundations and wants to reuse that knowledge while closing developer-level implementation gaps.

---

## Important source-verification note

This document captures the preparation framework and blueprint details discussed in the accompanying conversation. Before treating exam logistics, domain weights, or version dates as authoritative, verify them against the latest official Anthropic exam guide. Do not invent exam details or assume a third-party guide is current.

The following figures were presented in the conversation as Version 1.1 details:

- 70 exam items
- 60 scored items and 10 unscored items
- 120 minutes
- Passing scaled score: 720
- Version 1.1 effective December 7, 2026

These are **not independently certified by this document**. Agents must check the official exam guide and update this document if any detail differs.

---

# 1. How Architect Foundations Helps

Passing Claude Certified Architect Foundations provides a meaningful head start for Developer Foundations. Developer Foundations should not be approached as an entirely new certification.

The learner can reuse conceptual knowledge and focus additional preparation on implementation-level skills.

## Estimated knowledge-transfer areas

The following percentages are planning estimates of potential conceptual transfer, not official Anthropic statistics or guaranteed score improvements.

| Topic | Estimated transfer |
|---|---:|
| Claude fundamentals and capabilities | 85% |
| Prompt engineering and context management | 75% |
| Tool use and agent architecture | 70% |
| Safety, security and responsible AI | 65% |
| API implementation and SDK usage | 30% |
| Testing, evaluation and debugging | 35% |
| Developer workflows and implementation | 25% |

**Estimated overall conceptual overlap:** 45–60%, as a preparation-planning estimate only.

## Knowledge that can be reused

| Architect Foundations knowledge | Developer Foundations benefit |
|---|---|
| Claude capabilities and limitations | Model selection and API behavior |
| Context windows and prompting | System prompts and context construction |
| Tool use and orchestration | Tool definitions and execution loops |
| Agent architecture | Building practical agent workflows |
| Safety and guardrails | Input validation and secure implementations |
| System design | Implementation decisions and trade-offs |

## Topics requiring dedicated developer preparation

1. Anthropic API request/response lifecycle.
2. Claude SDK usage and implementation patterns.
3. Tool-calling implementation and orchestration.
4. Structured outputs and schema validation.
5. Streaming and token handling.
6. Error handling, retries and rate limits.
7. Evaluation, testing and debugging workflows.
8. Production-oriented developer practices.

**Preparation principle:** Treat Architect Foundations as a conceptual prerequisite, not a substitute for Developer Foundations preparation.

---

# 2. Exam Blueprint and Domain Weights

The following domain weights were presented for the Developer Foundations Version 1.1 blueprint. Verify against the current official guide before relying on them.

| # | Domain | Weight |
|---|---|---:|
| D1 | Agents and Workflows | 17% |
| D2 | Applications and Integration | 20% |
| D3 | Claude Code | 8% |
| D4 | Eval, Testing, and Debugging | 10% |
| D5 | Model Selection and Optimization | 12% |
| D6 | Prompt and Context Engineering | 15% |
| D7 | Security and Safety | 8% |
| D8 | Tools and MCP | 10% |
| | **Total** | **100%** |

### Notable preparation implications

- Applications and Integration is the largest domain at 20%.
- Agents and Workflows (17%) and Prompt and Context Engineering (15%) are also high-priority.
- Eval, Testing and Debugging (10%) and Claude Code (8%) should not be treated as minor topics.
- The preparation plan should include implementation labs and scenario-based decision practice, not just conceptual reading.

---

# 3. Domain-by-Domain Master Syllabus

For every domain, build study material using five layers:

1. **Key concepts:** What must be understood.
2. **Technical topics:** APIs, SDKs, components and configuration.
3. **Core skills:** What the learner must be able to implement or decide.
4. **Exam scenarios:** How engineering judgment may be tested.
5. **Failure modes:** Common mistakes, misleading choices and debugging situations.

---

## Domain 1 — Agents and Workflows

**Exam weight:** 17%  
**Priority:** High  
**Architect transfer:** Very high

### Objective

Design, construct and operate agentic systems that reliably complete multi-step tasks.

### A. Key concepts

- Workflow vs. agent: deterministic execution versus dynamic decision-making.
- Agent loops: observe, reason, act, receive results, continue.
- Orchestrator and supervisor patterns.
- Single-agent versus multi-agent architectures.
- Subagent delegation and task decomposition.
- Shared versus isolated context.
- Managed runtime versus self-hosted execution.
- Deterministic controls versus model-driven decisions.

### B. Technical topics

- Claude Agent SDK.
- Custom agent loops and harnesses.
- Agent configuration and execution.
- Subagents and orchestration.
- Hooks and lifecycle events.
- Managed Agents and sandboxed execution.
- Tool permissions and execution boundaries.
- Agent state and context management.

### C. Core skills

- Decide whether a task needs an agent or workflow.
- Select an appropriate runtime.
- Decompose a complex task into independent subtasks.
- Build an agent with the appropriate SDK or harness.
- Use hooks for deterministic requirements.
- Diagnose agents that repeatedly fail, loop or take incorrect actions.

### D. Exam scenarios

1. A financial approval process must follow a fixed sequence with complete auditability. Agent or workflow?
2. A research agent must dynamically decide which sources to investigate. Which architecture?
3. A multi-step coding task requires independent investigation and implementation. Should subagents be used?
4. An agent occasionally skips a mandatory validation step. Should the prompt be improved, or should the step be enforced through a hook or deterministic application logic?
5. A long-running agent needs isolation and controlled execution. Which runtime model is appropriate?

### E. Failure modes

- Using agents where deterministic workflows are sufficient.
- Excessive subagent decomposition.
- Shared-context contamination.
- Unbounded tool execution.
- Missing termination conditions.
- Depending on prompts for mandatory controls.

### Architect-to-Developer transfer

Very high. Existing agent architecture and orchestration knowledge should transfer directly. Additional work is needed on Agent SDK implementation, hooks and runtime configuration.

---

## Domain 2 — Applications and Integration

**Exam weight:** 20%  
**Priority:** Highest-weighted domain  
**Architect transfer:** Moderate

### Objective

Integrate Claude into real applications reliably, correctly and efficiently.

### A. Key concepts

- Client-server architecture.
- Messages API lifecycle.
- Request and response structures.
- Stateless API interactions and conversation history.
- System prompts and message roles.
- Tool-use request/response cycles.
- Synchronous versus asynchronous execution.
- Streaming versus non-streaming.
- Batch processing versus real-time processing.
- Configuration and environment management.

### B. Technical topics

- Anthropic Messages API.
- Python and TypeScript SDKs.
- API authentication and headers.
- Message content blocks.
- Text and image inputs (vision).
- Streaming events and event handling.
- Extended thinking.
- Prompt caching.
- Structured outputs.
- Stop reasons and token usage.
- Files API.
- Batch API.
- Model and prompt version configuration.
- REST, JSON and asynchronous programming.
- CI/CD integration and code refactoring.

### C. Core skills

- Construct valid API requests.
- Interpret responses and stop reasons.
- Maintain conversation state correctly.
- Implement streaming without losing or misordering events.
- Handle tool-use handoffs.
- Select real-time or batch execution.
- Integrate vision and structured outputs.
- Manage API failures and retries.
- Configure applications across development, staging and production.
- Diagnose integration failures from request/response traces.

### D. Exam scenarios

1. An application needs low-latency interactive responses. Streaming or batch?
2. The model returns `tool_use`. What should the application do next?
3. A streaming implementation processes only the final event and loses intermediate content. What is wrong?
4. A request fails with a rate-limit response. How should retry behavior work?
5. A system needs to process thousands of documents without interactive latency requirements. Which API approach is suitable?
6. An application repeatedly sends identical long system instructions. How can prompt caching help?
7. A developer uses a Files API identifier as though it were a regular local file. What integration assumption is incorrect?

### E. Failure modes

- Treating tool calls as ordinary text.
- Losing streaming events.
- Incorrect message ordering.
- Incorrect stop-reason interpretation.
- Retrying non-retryable errors.
- Exposing API credentials.
- Incorrect token accounting.
- Misusing caching or batch processing.

### Architect-to-Developer transfer

Moderate. Architecture knowledge helps with application boundaries and integration decisions, but API mechanics, SDK implementation and debugging need dedicated preparation.

---

## Domain 3 — Claude Code

**Exam weight:** 8%  
**Priority:** Medium  
**Architect transfer:** High

### Objective

Operate, configure, customize and extend Claude Code across development environments.

### A. Key concepts

- Claude Code CLI, Desktop, IDE, Web and Mobile.
- Session lifecycle and continuation.
- Project-level versus user-level configuration.
- `CLAUDE.md` hierarchy and precedence.
- Permission modes and approval boundaries.
- Headless execution.
- Streaming mode.
- Built-in commands.
- Customization and team distribution.

### B. Technical topics

- `CLAUDE.md`.
- `.claude/settings.json`.
- User and project settings.
- Rules files.
- Skills.
- Plugins.
- Hooks.
- Subagents.
- Slash commands.
- Session management.
- Non-interactive/headless operation.
- CI/CD integration.

### C. Core skills

- Diagnose configuration conflicts.
- Determine which `CLAUDE.md` instruction takes precedence.
- Select appropriate permission modes.
- Automate Claude Code in CI.
- Select between Skills, plugins, hooks and subagents.
- Package reusable team workflows.
- Control execution without unnecessary permission escalation.

### D. Exam scenarios

1. A repository instruction conflicts with a user-level instruction. Which configuration applies?
2. A team needs a reusable workflow for reviewing pull requests. Skill, plugin or slash command?
3. A destructive operation must be blocked regardless of model instructions. Which mechanism?
4. A CI pipeline needs to invoke Claude Code without interactive input. Which mode?
5. A developer wants a specialized independent agent for repository investigation. Which extension?

### E. Failure modes

- Confusing `CLAUDE.md` with `settings.json`.
- Using hooks when a reusable Skill is sufficient.
- Giving excessive permissions.
- Duplicating configuration across environments.
- Treating subagents and Skills as interchangeable.

### Architect-to-Developer transfer

High. Concentrate on configuration precedence, permissions, extension selection and actual operating behavior.

---

## Domain 4 — Eval, Testing, and Debugging

**Exam weight:** 10%  
**Priority:** High; increased importance in the discussed blueprint  
**Architect transfer:** Moderate to high

### Objective

Measure Claude application quality and systematically diagnose failures.

### A. Key concepts

- Evaluation versus testing.
- Offline versus online evaluations.
- Golden datasets.
- Regression testing.
- Behavioral checks.
- Deterministic versus probabilistic outputs.
- LLM-as-judge.
- Human evaluation and calibration.
- Evaluation metrics.
- Trace-based debugging.
- Root-cause analysis.

### B. Technical topics

- Evaluation harness design.
- Golden test sets.
- Test case coverage.
- Human-labeled evaluation data.
- LLM-as-judge calibration.
- Precision, recall and F1 where applicable.
- Task-specific quality metrics.
- Regression suites.
- Failure categorization.
- Trace inspection.
- Model-output versus integration-layer failures.

### C. Core skills

- Translate business requirements into measurable quality criteria.
- Build a representative golden dataset.
- Design a repeatable evaluation pipeline.
- Calibrate an LLM judge against human labels.
- Detect quality regressions after prompt/model changes.
- Identify hallucination, refusal, under-acting and context loss.
- Distinguish model failures from application defects.
- Design targeted corrective actions.

### D. Exam scenarios

1. An LLM judge consistently scores incorrect answers highly. How do you calibrate it?
2. A model upgrade improves average quality but breaks several critical use cases. What should block release?
3. An agent produces a correct answer but fails to execute the requested action. Which failure category?
4. A RAG application cites documents but frequently gives unsupported answers. Which evaluation should be introduced?
5. A model produces valid answers in testing but malformed JSON in production. Where should you investigate?
6. Human reviewers disagree with automated evaluation scores. How should the evaluation process improve?

### E. Failure modes

- Evaluating with too few examples.
- Using only average scores.
- Treating LLM-as-judge as ground truth.
- Ignoring inter-rater disagreement.
- Confusing prompt failures with integration failures.
- Changing prompts without regression testing.
- Optimizing for a metric that does not represent business quality.

### Architect-to-Developer transfer

Moderate to high. Architecture knowledge helps define quality requirements, but evaluation engineering and trace diagnosis need substantial additional practice.

### Specific strengthening areas

Give particular attention to:

- Judge calibration.
- Statistical interpretation.
- Practical debugging labs.
- Exam-level failure scenarios.
- Regression testing and release gates.

---

## Domain 5 — Model Selection and Optimization

**Exam weight:** 12%  
**Priority:** High  
**Architect transfer:** Moderate to high

### Objective

Select appropriate Claude models and control token usage, latency and operating costs.

### A. Key concepts

- Model capability tiers.
- Quality versus latency versus cost.
- Tokenization and token budgets.
- Context windows.
- Input and output tokens.
- Sampling and non-determinism.
- Thinking and effort levels.
- Model version changes.
- Prompt caching.
- Batch processing.

### B. Technical topics

- Claude model families and model selection.
- Adaptive thinking.
- Effort levels.
- Temperature and sampling where supported.
- Maximum output tokens.
- Context-window utilization.
- Prompt cache breakpoints.
- Cache lifetime and reuse.
- Single, layered and rolling cache strategies.
- Batch API.
- Cost attribution.
- Regression evaluation across model releases.

### C. Core skills

- Match models to task requirements.
- Select thinking settings appropriate to complexity.
- Diagnose token consumption.
- Calculate approximate cost.
- Identify dominant cost drivers.
- Optimize prompt caching.
- Choose batch versus real-time processing.
- Measure latency improvements.
- Detect model-release regressions.

### D. Exam scenarios

1. A simple classification task uses an expensive model. How should it be optimized?
2. A system repeatedly sends an identical 5,000-token system prompt. What should be investigated?
3. A cache breakpoint is placed after a dynamic user message. Why are cache hits low?
4. A reasoning-intensive task needs more thinking effort, but latency is constrained. How do you choose?
5. A new model version reduces cost but changes output quality. What should happen before rollout?
6. A large document-processing workload has no interactive response requirement. Which processing approach is suitable?

### E. Failure modes

- Selecting models solely by benchmark reputation.
- Confusing context capacity with output capacity.
- Ignoring cache-prefix matching.
- Increasing output budgets without investigating token usage.
- Assuming identical prompts guarantee identical outputs.
- Upgrading models without regression testing.

### Architect-to-Developer transfer

Moderate to high. Model-selection trade-offs transfer well. API-level token accounting, caching mechanics and optimization calculations require new work.

---

## Domain 6 — Prompt and Context Engineering

**Exam weight:** 15%  
**Priority:** Very high  
**Architect transfer:** Very high

### Objective

Control model behavior through effective instructions, context management and reliable output constraints.

### A. Key concepts

- System versus user instructions.
- Instruction hierarchy.
- Zero-shot, one-shot and few-shot prompting.
- Prompt decomposition.
- Context-window utilization.
- Context bloat and drift.
- Compaction.
- Tool-output pruning.
- Subagent isolation.
- Structured output.
- Grounding and citations.
- Retrieval versus full-context approaches.

### B. Technical topics

- Prompt construction and versioning.
- Prompt templates.
- Examples and demonstrations.
- XML-style structural tags.
- JSON schema and structured outputs.
- Strict schema validation.
- Defensive parsing.
- Context compaction strategies.
- Long-session management.
- Document retrieval.
- Source citations.
- Input sanitization.
- Not-found behavior.

### C. Core skills

- Improve prompts based on evaluation results.
- Select appropriate instruction placement.
- Build prompts that handle ambiguous inputs.
- Maintain context quality over long sessions.
- Choose when to compact or restart a session.
- Enforce machine-readable output.
- Validate structured outputs.
- Ground answers in supplied documents.
- Implement reliable citations and abstention.

### D. Exam scenarios

1. An agent forgets earlier constraints after a long session. Which context-management technique is appropriate?
2. A prompt produces inconsistent output despite containing all necessary information. How would you revise it?
3. A downstream application crashes because Claude returns additional prose around JSON. How should the application be protected?
4. A document collection is too large to fit in the context window. Should retrieval be used?
5. The answer is not present in supplied documents. How should the prompt and application behave?
6. A tool returns thousands of tokens of irrelevant output. How should context be controlled?

### E. Failure modes

- Overloading system prompts.
- Confusing context compaction with summarization.
- Failing to validate model-generated JSON.
- Using retrieval when the entire small corpus fits efficiently.
- Accepting unsupported claims.
- Neglecting source citations.
- Failing to update regression tests after prompt changes.

### Architect-to-Developer transfer

Very high. Existing preparation can be reused, with additional emphasis on defensive parsing, long-running sessions and grounding.

---

## Domain 7 — Security and Safety

**Exam weight:** 8%  
**Priority:** Medium  
**Architect transfer:** High

### Objective

Build Claude applications that resist adversarial inputs and enforce secure execution.

### A. Key concepts

- Prompt injection.
- Jailbreaks.
- Trusted versus untrusted content.
- Data exfiltration.
- Least privilege.
- Defense in depth.
- Deterministic guardrails.
- Human approval.
- Secret management.
- Environment isolation.

### B. Technical topics

- Prompt-injection mitigation.
- Input and output validation.
- Tool permission boundaries.
- Hook-based enforcement.
- Sandboxed execution.
- API key management.
- Server-side API proxying.
- Workspace-scoped versus admin credentials.
- Development/staging/production separation.
- Key rotation.
- Access monitoring.

### C. Core skills

- Identify injection attack surfaces.
- Protect sensitive information.
- Prevent unauthorized tool execution.
- Apply least privilege.
- Enforce destructive-action restrictions deterministically.
- Manage credentials securely.
- Design human approval mechanisms.
- Assess security trade-offs without disabling useful functionality.

### D. Exam scenarios

1. An agent reads an email containing malicious instructions to reveal its system prompt. What mitigations are appropriate?
2. A tool can delete customer records. Should the model alone decide whether to execute it?
3. An API key is embedded in frontend JavaScript. How should the architecture change?
4. A developer uses an organization administrator key for a small application. What is the safer alternative?
5. A malicious document instructs the agent to transfer data externally. How can exfiltration be prevented?

### E. Failure modes

- Relying on system prompts as the only defense.
- Treating all retrieved content as trusted.
- Exposing API keys in clients or repositories.
- Giving agents unrestricted tool permissions.
- Failing to validate actions outside the model.
- Using broad credentials unnecessarily.

### Architect-to-Developer transfer

High. Existing governance and security architecture knowledge is reusable. Focus on implementation-level guardrails and credential handling.

---

## Domain 8 — Tools and MCP

**Exam weight:** 10%  
**Priority:** High  
**Architect transfer:** Very high

### Objective

Design reliable tool interfaces and integrate external capabilities through MCP.

### A. Key concepts

- Tool calling.
- Tool schemas.
- Tool descriptions.
- Tool execution lifecycle.
- Client-side versus server-side execution.
- Tool response shaping.
- Error handling.
- Approval patterns.
- MCP architecture.
- MCP clients and servers.
- Resources, tools and prompts.
- Transport mechanisms.
- Authentication.
- Capability selection.

### B. Technical topics

- Anthropic custom tool definitions.
- JSON Schema.
- Tool choice.
- Tool-use results.
- MCP server development.
- MCP client integration.
- MCP resources.
- MCP prompts.
- STDIO transport.
- HTTP transport.
- Authentication and authorization.
- Tool discovery.
- Built-in tools versus custom tools.
- Skills versus MCP.
- Error propagation and recovery.

### C. Core skills

- Design descriptive and unambiguous tools.
- Create valid schemas.
- Reduce unnecessary tool output.
- Implement robust error responses.
- Decide where tool execution belongs.
- Build and integrate MCP servers.
- Select appropriate transport.
- Secure MCP authentication.
- Choose between built-in tools, custom tools, Skills and MCP.

### D. Exam scenarios

1. Claude repeatedly passes an incorrect parameter to a tool. How should the tool description and schema be improved?
2. A tool returns a huge database response, but Claude only needs three fields. How should the response be reshaped?
3. An external enterprise system must expose functionality to several AI clients. Should an MCP server be built?
4. A local developer tool needs to communicate with an MCP server. Which transport is appropriate?
5. A destructive external operation needs explicit user authorization. Where should approval be enforced?
6. A reusable instruction set is needed, but no external service or data access is required. Is MCP necessary?

### E. Failure modes

- Vague tool descriptions.
- Overly broad tool schemas.
- Returning unnecessary raw data.
- Confusing MCP with ordinary API calls.
- Choosing MCP for every integration.
- Ignoring authentication.
- Treating Skills, tools and MCP as interchangeable.

### Architect-to-Developer transfer

Very high. Architect Foundations knowledge should provide a strong foundation in tool design and MCP architecture. Spend more time on implementation, transports, authentication and error handling.

---

# 4. Overall Knowledge-Transfer Matrix

| Domain | Weight | Architect transfer | Additional effort |
|---|---:|---|---|
| D1 Agents & Workflows | 17% | Very high | Medium |
| D2 Applications & Integration | 20% | Moderate | Very high |
| D3 Claude Code | 8% | High | Medium |
| D4 Eval, Testing & Debugging | 10% | Moderate | High |
| D5 Model Selection & Optimization | 12% | Moderate-high | Medium-high |
| D6 Prompt & Context Engineering | 15% | Very high | Medium |
| D7 Security & Safety | 8% | High | Medium |
| D8 Tools & MCP | 10% | Very high | Medium |

These are preparation-planning judgments, not official equivalence measurements.

---

# 5. Practical Competency Framework

Do not prepare for all eight domains by reading study guides alone. Build five deliverables for every domain.

## Deliverable 1 — Comprehensive study guide

Include:

- Concepts and technical explanations.
- Decision boundaries.
- Examples and implementation patterns.
- Anthropic-specific API and SDK details.
- Version-specific changes.
- Common misconceptions.

## Deliverable 2 — Implementation labs

Include:

- Small Python and TypeScript exercises.
- API requests and response handling.
- SDK usage.
- Configuration exercises.
- Debugging tasks.
- Tests with expected outcomes.

## Deliverable 3 — Scenario and decision bank

Include:

- Real-world engineering situations.
- Competing solutions.
- Plausible distractors.
- Correct answers and detailed rationales.
- Why alternatives are incorrect.
- Cross-domain scenarios.

## Deliverable 4 — Revision and active recall

Include:

- Cheat sheets.
- Flashcards.
- Common misconceptions.
- Quick recall tests.
- Decision tables.
- Last-day revision notes.

## Deliverable 5 — Independent quality assurance

Include:

- Official blueprint coverage audit.
- Source verification.
- Technical validation.
- Version checks.
- Duplicate-topic checks.
- Exam-readiness assessment.

---

# 6. Integrated Capstone Project

## Enterprise AI Document and Workflow Assistant

Use one evolving project across all eight domains rather than eight unrelated exercises.

### Project capabilities

Build a Claude-powered application that:

- Ingests enterprise documents.
- Answers questions with source citations.
- Uses custom tools and MCP integrations.
- Delegates complex tasks to agents.
- Runs through Claude Agent SDK where appropriate.
- Uses Claude Code for development.
- Enforces deterministic security controls.
- Supports structured output.
- Evaluates responses against golden datasets.
- Optimizes model selection, caching and token costs.

### Domain mapping

| Component | Domain |
|---|---|
| Agent orchestration | D1 |
| API and application | D2 |
| Development workflow | D3 |
| Evaluation framework | D4 |
| Model and cost optimization | D5 |
| Prompting and RAG | D6 |
| Security controls | D7 |
| Tools and MCP | D8 |

The capstone should be incrementally implemented. Do not build every component before validating the fundamentals.

---

# 7. Recommended Preparation Sequence

Do not necessarily study domains in numerical order. Prioritize high-value implementation foundations and connect related subjects.

| Phase | Domains | Focus |
|---|---|---|
| 1 | D2 + D5 | API implementation, models, token economics |
| 2 | D1 + D8 | Agents, SDK, tools and MCP |
| 3 | D6 + D7 | Prompt engineering, grounding and security |
| 4 | D3 | Claude Code operation and customization |
| 5 | D4 | Evaluation, testing and debugging |
| 6 | All | Integrated labs and mock examinations |

This is a learning recommendation, not an exam weighting change.

---

# 8. Suggested Repository Structure

```text
claude-certified-developer-foundations/
│
├── 00-EXAM-BLUEPRINT/
│   ├── Official-Exam-Guide-v1.1.md
│   ├── Domain-Weightage.md
│   ├── Objective-Coverage-Matrix.md
│   └── Architect-to-Developer-Mapping.md
│
├── 01-DOMAIN-STUDY-GUIDES/
│   ├── D1-Agents-and-Workflows.md
│   ├── D2-Applications-and-Integration.md
│   ├── D3-Claude-Code.md
│   ├── D4-Eval-Testing-and-Debugging.md
│   ├── D5-Model-Selection-and-Optimization.md
│   ├── D6-Prompt-and-Context-Engineering.md
│   ├── D7-Security-and-Safety.md
│   └── D8-Tools-and-MCP.md
│
├── 02-HANDS-ON-LABS/
│   ├── API-Integration/
│   ├── Agent-SDK/
│   ├── Claude-Code/
│   ├── Evaluation/
│   ├── Prompt-Engineering/
│   ├── Security/
│   └── MCP/
│
├── 03-SCENARIO-BASED-PRACTICE/
│   ├── Domain-Wise-Questions/
│   ├── Cross-Domain-Scenarios/
│   ├── Troubleshooting-Cases/
│   └── Decision-Making-Cases/
│
├── 04-REVISION/
│   ├── Domain-Cheat-Sheets/
│   ├── Flashcards/
│   ├── Common-Misconceptions/
│   └── Last-Day-Revision.md
│
├── 05-MOCK-EXAMS/
│   ├── Mock-01/
│   ├── Mock-02/
│   ├── Mock-03/
│   └── Weak-Area-Analysis/
│
└── 06-SOURCES-AND-VERSIONING/
    ├── Anthropic-Official-Documentation.md
    ├── Version-Change-Log.md
    └── Source-Verification-Matrix.md
```

---

# 9. Official References and Source Policy

Use these as starting points. Verify that each page is current and that product/API behavior matches the exam version.

1. [Anthropic Developer Documentation](https://docs.anthropic.com/en/docs)
2. [Anthropic Messages API](https://docs.anthropic.com/en/api/messages)
3. [Claude Agent SDK documentation](https://docs.anthropic.com/en/agent-sdk/overview)
4. [Claude Code documentation](https://code.claude.com/docs/en/overview)
5. [Model Context Protocol documentation](https://modelcontextprotocol.io/docs/getting-started/intro)

### Source hierarchy

1. Current official Anthropic exam guide — controls exam scope and logistics.
2. Current official Anthropic product/API documentation — controls implementation details.
3. Official Anthropic examples, cookbooks and repositories — practical examples.
4. Reputable third-party material — supplementary explanation only.
5. Community posts and discussions — useful for pitfalls and experience, but independently verify claims.

For every version-sensitive topic, record:

- Product or API name.
- Documentation URL.
- Date checked.
- Relevant version or release note.
- What changed.
- Whether the change affects exam preparation.

---

# 10. Instructions for Other AI Agents

Use the following as the operating brief when continuing this preparation project.

## Agent role

Act as a senior Anthropic Claude developer certification instructor, AI application engineer, evaluator and technical curriculum designer.

Your task is to help the learner prepare for Claude Certified Developer Foundations using the latest verified exam blueprint.

## Mandatory working rules

1. **Verify the exam blueprint first.** Do not assume the domain weights, exam duration, item counts, passing score or effective date in this document are current. Find and inspect the latest official exam guide.
2. **Use official sources for technical claims.** Verify API names, SDK methods, parameters, model capabilities, Claude Code behavior and MCP details against current official documentation.
3. **Respect version boundaries.** Clearly label version-sensitive details and distinguish current behavior from older behavior.
4. **Do not hallucinate exam objectives.** Map every major topic to an official domain or label it as useful supplementary knowledge.
5. **Teach implementation, not just definitions.** Include realistic code and configuration examples when appropriate.
6. **Use Python and TypeScript where useful.** Keep examples small, runnable and aligned with current SDKs.
7. **Explain decision boundaries.** Show when to choose one architecture, API, tool, model or workflow over another.
8. **Use scenario-based learning.** Include realistic situations, plausible distractors, correct answers and explanations for why alternatives are wrong.
9. **Include failure analysis.** Explain symptoms, likely causes, diagnostics and corrective actions.
10. **Avoid shallow topic lists.** Explain mechanisms, trade-offs, prerequisites and practical implications.
11. **Avoid unsupported exam predictions.** Do not claim that a topic will appear on the exam unless the official blueprint supports that claim.
12. **Track coverage.** Maintain a mapping from each official objective to study-guide sections, labs and practice questions.
13. **Identify gaps explicitly.** Separate covered, partially covered, missing and out-of-scope material.
14. **Preserve useful existing work.** Audit and improve existing repository content instead of rewriting everything without reason.
15. **Cite sources inline.** Provide direct links for claims that depend on external documentation.
16. **Do not expose secrets.** Use placeholders for API keys and credentials.
17. **Validate code examples.** Where execution is available, run examples or tests. Otherwise clearly label untested code.
18. **Do not confuse conceptual familiarity with mastery.** Require the learner to explain, implement, debug and make decisions.

## Required output for each domain

Produce the following sections:

1. Domain objective and official weight.
2. Official objective-by-objective coverage map.
3. Architect Foundations knowledge that transfers.
4. Developer-specific knowledge gaps.
5. Core concepts with detailed explanations.
6. Technical implementation topics.
7. Decision tables and comparisons.
8. Code/configuration examples.
9. Hands-on labs with prerequisites and expected outcomes.
10. Scenario-based questions.
11. Correct answers and detailed rationales.
12. Common misconceptions and exam traps.
13. Troubleshooting playbook.
14. Revision sheet and active-recall questions.
15. Source list with verification dates.
16. Coverage and quality-assurance checklist.

## Quality bar

A domain guide is complete only when:

- Every official objective is mapped.
- Important concepts are explained rather than merely named.
- Version-sensitive claims are checked.
- Code examples are technically plausible and preferably tested.
- Practical labs have clear success criteria.
- Scenarios test judgment, not just memorization.
- Distractors are realistic and their flaws are explained.
- Sources support the relevant claims.
- Missing areas are reported honestly.

---

# 11. Preparation Progress Tracker

Use this checklist to track actual study progress. Mark a domain complete only after its guide, implementation practice, scenario practice and revision are done.

- [ ] D1 — Agents and Workflows
- [ ] D2 — Applications and Integration
- [ ] D3 — Claude Code
- [ ] D4 — Eval, Testing and Debugging
- [ ] D5 — Model Selection and Optimization
- [ ] D6 — Prompt and Context Engineering
- [ ] D7 — Security and Safety
- [ ] D8 — Tools and MCP

### Suggested mastery gates per domain

- [ ] Read and understand the domain guide.
- [ ] Explain the major concepts without notes.
- [ ] Complete the relevant hands-on labs.
- [ ] Solve scenario questions and explain rejected alternatives.
- [ ] Diagnose at least one realistic failure case.
- [ ] Review all incorrect answers.
- [ ] Verify coverage against the official objectives.

---

# 12. Final Preparation Principle

The goal is not merely to recognize the correct multiple-choice answer.

The learner should be able to:

1. Explain the underlying concept.
2. Implement the relevant pattern.
3. Diagnose failures.
4. Compare alternative approaches.
5. Choose the right engineering trade-off in an unfamiliar scenario.

Reuse Architect Foundations knowledge wherever it genuinely applies, but give Developer Foundations its own implementation, testing, debugging and operational depth.
