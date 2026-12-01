# CCAR-P Exam Blueprint (`v1.1 · Effective December 7, 2026`)

This document reproduces the active **Claude Certified Architect – Professional (`CCAR-P`)** exam blueprint from the archived official guide: [Claude_Certified_Architect_-_Professional_Exam_Guide_Updated_Dec_7.pdf](../official-guides/Claude_Certified_Architect_-_Professional_Exam_Guide_Updated_Dec_7.pdf) (Asset `1794946420`, Version `1.1`, Effective December 7, 2026).

> **Version Note:** The earlier November 2026 63-item guide (Asset `1794946331`) was superseded on **December 7, 2026**. All study guides, scenarios, diagnostics, and practice exams in this folder target the active **December 7, 2026** 70-item blueprint exclusively.

---

## 1. Exam Format, Scoring, and Policies

| Policy Area | Official Specification |
|---|---|
| **Items** | **70** scenario-based multiple-choice items (**60 scored**, **10 unscored** pretest items mixed invisibly) |
| **Duration** | **120 minutes** (~1.7 minutes per item) |
| **Scoring** | Criterion-referenced scaled score **100–1,000**; passing cut score **720**; domain percentages shown for feedback only |
| **Fee & Delivery** | **`$175 USD`**; proctored online (OnVUE) or Pearson VUE test center |
| **Cancellation / Reschedule** | OnVUE: up to **1 hour** before appointment; Test center: up to **48 hours** before appointment |
| **Retake Waiting Period** | **14 days** after 1st fail, **30 days** after 2nd fail, **90 days** after 3rd fail; max **4 attempts** in 12 months |
| **Renewal** | Valid **12 months**; free, non-proctored renewal assessment on Anthropic Partner Academy before expiration |

---

## 2. Content Domain Weights (`100%`)

| Domain | Content Domain | Weight | Approx. Scored Items (of 60) |
|---|---|---|---|
| **1** | Solution Design and Architecture | **18%** | ~11 |
| **2** | Claude Models, Prompting, and Context Engineering | **13%** | ~8 |
| **3** | Integration | **21%** | ~13 |
| **4** | Evaluation, Testing, and Optimization | **17%** | ~10 |
| **5** | Governance, Safety, and Risk Management | **16%** | ~10 |
| **6** | Stakeholder Communication and Lifecycle Management | **7%** | ~4 |
| **7** | Developer Productivity and Operational Enablement | **8%** | ~5 |

---

## 3. All 39 Named Skills by Domain

### Domain 1: Solution Design and Architecture (`18%`)
1. **Task Delegation Between Claude and Humans:** Determining which components of a described business process should be delegated to Claude, retained by humans, or handled collaboratively, and justifying each assignment against reversibility, stakes, and accountability.
2. **End-to-End Architecture Evaluation:** Evaluating whether a proposed end-to-end architecture (input, processing, output, feedback) satisfies stated scalability, maintainability, and access-control requirements, and identifying the component that fails first under a specified load or trust condition.
3. **Architectural Pattern Selection:** Selecting among workflow, agentic, augmented-LLM, and Skills-based architectural patterns for a use case with stated reuse, governance, and risk-profile constraints, and justifying the delegation boundary the selected pattern establishes.
4. **Orchestrator and Subagent Decomposition:** Evaluating a proposed orchestrator/subagent decomposition for a multi-step workload against stated observability and error-recovery requirements, and identifying where task boundaries, control flow, or result synthesis will fail.
5. **Value-Based Architectural Decisions:** Selecting the architectural option that maximizes measurable business outcome under a stated cost or Service Level Agreement (`SLA`) ceiling, weighing competing feature proposals against stated business value pillars such as efficiency, transformation, productivity, solution cost, and performance SLAs.
6. **Deployment Surface and Agent Runtime Selection:** Selecting a deployment surface (Anthropic API, Amazon Bedrock, Google Vertex AI, Microsoft Foundry) and an agent runtime (Messages API loop, self-hosted Agent SDK or headless Claude Code, Claude Managed Agents) under data residency, compliance, model-availability, and operational-ownership constraints, and justifying the trade-offs the selection imposes on latency, feature availability, hosting, session state, sandboxing, and data custody.

### Domain 2: Claude Models, Prompting, and Context Engineering (`13%`)
1. **Model Tier Selection:** Selecting the Claude model tier that satisfies all binding latency, cost, and quality constraints for a stated workload profile, and identifying why each rejected alternative fails.
2. **System Prompt Diagnosis and Revision:** Diagnosing the underspecification in a system prompt that produces degraded or inconsistent output, and selecting the revision that constrains scope, format, and behavior without over-constraining legitimate variation.
3. **Prompting Technique Selection:** Applying the prompting technique (zero-shot, few-shot, prompted reasoning versus native thinking, structured output) that addresses an observed failure pattern for a task of stated complexity without unnecessary token cost.
4. **Context Composition and Token Economics:** Analyzing context composition and caching behavior against a token budget and a defined call volume to determine where token consumption can be reduced without loss of task-relevant information.
5. **Cache Breakpoints and Reusable Packaging:** Applying cache breakpoints and modular or Skill-based packaging to a repeated prompt sequence so that stable content precedes dynamic content and reuse is maximized across the stated call pattern.
6. **Reasoning Effort and Context Lifecycle:** Allocating reasoning effort and selecting a context lifecycle strategy (context editing, memory tool, compaction) that sustains task performance across the stated session length for a long-running agent workload with stated latency and accuracy requirements.

### Domain 3: Integration (`21%`)
1. **Least-Privilege Tool Configuration:** Evaluating an agent or subagent tool configuration against least-privilege and minimal-footprint principles, and determining which tool connections to remove, scope down, or replace with a context-efficient access pattern.
2. **Authentication and Authorization Posture:** Analyzing the authentication and authorization posture of an integration design to identify credential exposure and privilege escalation risks, and specifying the mitigation for each.
3. **Relieving the Binding Performance Constraint:** Evaluating candidate configuration changes (retrieval depth, model tier, caching, call pattern) for a system whose dominant constraint is accuracy or latency, and selecting the change that relieves the binding constraint at least cost to the other.
4. **Instrumentation and Monitoring Gaps:** Analyzing the instrumentation gap in a scaled agentic architecture where a described failure went undetected, and selecting the monitoring strategy that would have surfaced it.
5. **Retrieval Architecture Selection:** Selecting among retrieval architectures (pre-built Retrieval-Augmented Generation (`RAG`) pipeline, agentic search with tools, full-corpus context) based on corpus characteristics, query pattern, and latency and cost limits, and, when indexing is chosen, specifying the contextual-retrieval and fallback configuration that maximizes retrieval quality within those limits.
6. **Connection Mechanism Selection:** Evaluating Model Context Protocol (`MCP`), direct API/Command Line Interface (`CLI`), and agent-to-agent handoff against scenario constraints on latency, security, and statefulness, and selecting the connection mechanism the constraints favor.
7. **Progressive Discovery vs. Monolithic Context Loading:** Evaluating progressive discovery against loading everything into context up front for a task with stated context demands and latency tolerance, and selecting the strategy whose context economics fit the workload.
8. **Production Reliability Controls:** Analyzing the failure pattern in error traces or throughput data from a production integration, and specifying the reliability control (rate-limit handling, retry and backoff, idempotency for side-effecting tools, or fallback routing) that addresses it without introducing duplicate effects.

### Domain 4: Evaluation, Testing, and Optimization (`17%`)
1. **Evaluation Coverage Gaps:** Analyzing an existing evaluation suite after a failure reached production to determine which metric dimension (accuracy, groundedness, latency, cost, safety, security) or grading target was missing, and specifying the metric that would have detected the failure pre-release.
2. **Deriving Evaluations from Business Processes:** Determining which portion of a business process constitutes a valid evaluation for a decision it must support (model change, prompt change, release gate), deriving the success criterion from the business outcome, and selecting the test-methodology mix that covers the deployed distribution.
3. **LLM-as-Judge Design and Bias:** Evaluating the design of an LLM-as-judge or rubric-based evaluation whose results are inconsistent with human review, and selecting the correction that addresses the responsible bias (position, verbosity, self-preference, judge drift).
4. **Experimental Design for Configuration Comparison:** Applying an experimental design that, within a stated sample and cost budget, yields an interpretable comparison of two candidate prompt or model configurations, including the number of trials per case needed to separate the configuration effect from run-to-run variance.
5. **Root-Cause Isolation from Logs and Traces:** Isolating the root cause of a failing Claude system from its logs or traces among prompt failure, retrieval failure, hallucination, tool or subagent error, and model mismatch, and specifying the corrective action.
6. **Cost and Latency Optimization:** Analyzing cost and latency telemetry, including cache hit rates, to determine where spend or latency is concentrated, and specifying the optimization that reduces it without violating the stated quality floor.
7. **Model Version Migration:** Evaluating migration readiness from a model deprecation timeline and regression results for a candidate version, and selecting the response (pin, re-tune prompts, re-baseline evaluations, or defer) that manages behavioral drift within the timeline.

### Domain 5: Governance, Safety, and Risk Management (`16%`)
1. **Guardrail Placement:** Analyzing guardrail placement in a system design against a described misuse path, and selecting the control that closes the path without degrading a stated legitimate use case.
2. **Prompt Injection Surface and Controls:** Analyzing the injection surface of an architecture whose model context includes retrieved documents, tool results, MCP server responses, or third-party Skills, and specifying the controls that prevent untrusted content from being treated as instruction.
3. **Risk Assessment and Ranking:** Analyzing a proposed deployment for risk categories (attack surface, failure modes, token and quota exhaustion, dependency and supply-chain risk) and ranking them by exposure.
4. **Human-in-the-Loop Checkpoints:** Analyzing where human-in-the-loop checkpoints must sit in an agentic workflow containing irreversible or high-stakes actions, and specifying gates that pause execution without stalling acceptable-risk paths.
5. **Architectural Controls for Compliance Obligations:** Evaluating candidate architectural controls (data residency and deployment surface, retention and zero-data-retention configuration, Personally Identifiable Information (`PII`) detection and redaction, audit logging, tenant isolation) against a stated compliance obligation, and selecting the control set that evidences the obligation.
6. **Bias Source Identification and Mitigation:** Evaluating the evidence for bias when outputs or a dataset show disparate results across groups, and selecting the mitigation appropriate to its source, distinguishing data bias from prompt-framing and evaluation-design bias.

### Domain 6: Stakeholder Communication and Lifecycle Management (`7%`)
1. **Unsupportable Commitments in Requirements and SLAs:** Identifying a commitment in discovery notes or a draft SLA that the proposed Claude architecture cannot meet, and specifying the requirement clarification or architectural change that resolves it.
2. **Architecture Decision Records:** Evaluating a draft Architecture Decision Record (`ADR`) against a stakeholder constraint it fails to address, and selecting the revision that makes the trade-off and its residual risk explicit without overstating certainty about model behavior.
3. **Operational Handoff Completeness:** Identifying the missing assumption, dependency, or runbook element in a handoff package that would block the team receiving a Claude system entering operation, and specifying the documentation that closes the gap.

### Domain 7: Developer Productivity and Operational Enablement (`8%`)
1. **Packaging and Distributing Claude Code Workflows:** Evaluating how to package and distribute a Claude Code workflow proven on one team across an organization, including plugin contents (skills, hooks, subagents, commands, MCP configuration), marketplace, and managed settings, and deciding which controls are enforced centrally versus left to teams so the workflow stays safe when it runs unattended.
2. **Agent SDK and Claude Code Configuration:** Configuring the Claude Agent SDK or Claude Code (permission modes such as `default`, `acceptEdits`, `plan`, `auto`, `dontAsk`, and `bypassPermissions`; hooks; subagent definitions; headless or Continuous Integration (`CI`) operation) to support a team workflow within stated safety and automation guardrails.
3. **Accountability for AI-Generated Code:** Analyzing the review and accountability process of a team adopting AI-assisted development, and identifying the control that preserves human ownership of AI-generated code.
