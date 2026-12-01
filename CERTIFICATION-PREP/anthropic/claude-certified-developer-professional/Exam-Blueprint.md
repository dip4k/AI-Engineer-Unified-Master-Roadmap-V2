# `CCDV-P` Official Exam Blueprint (`v1.0`, Effective November 2026)

Every domain title, percentage weight, and named skill below is verified directly against pages 4–8 of the archived official PDF: [Claude_Certified_Developer-Professional_Exam_Guide.pdf](../official-guides/Claude_Certified_Developer-Professional_Exam_Guide.pdf) (`sha256:189ACCDCB26D`).

---

## 0. Exam Format, Scoring, and Policies (`v1.0`, Verified in PDF pp. 3, 12–15)

| Policy Area | Official Specification |
|---|---|
| **Items** | **70** scenario-based multiple-choice and multiple-response items (**60 scored**, **10 unscored** pretest items mixed invisibly; each item states how many responses to select) |
| **Duration** | **120 minutes** (~1.7 minutes per item) |
| **Scoring** | Criterion-referenced scaled score **100–1,000**; passing cut score **720**; domain percentages shown for feedback only |
| **Fee & Delivery** | **`$175 USD`**; proctored online (OnVUE) or Pearson VUE test center |
| **Cancellation / Reschedule** | OnVUE: up to **1 hour** before appointment; Test center: up to **48 hours** before appointment |
| **Retake Waiting Period** | **14 days** after 1st fail, **30 days** after 2nd fail, **90 days** after 3rd fail; max **4 attempts** in rolling 12 months |
| **Renewal** | Valid **12 months**; free, non-proctored renewal assessment on Anthropic Partner Academy before expiration |

---

## 1. Domain Weight Summary

| Domain | Content Domain | Weight | Approximate Scored Items (of 60) | Named Skills |
|---|---|---:|---:|---:|
| **1** | Advanced Agent Architecture and Orchestration | **17%** | ~10 | 4 |
| **2** | Production Integration, Reliability, and Knowledge Grounding | **20%** | ~12 | 4 |
| **3** | Observability and Production Monitoring | **12%** | ~7 | 3 |
| **4** | Advanced Debugging and Incident Response | **10%** | ~6 | 2 |
| **5** | Evaluation Engineering and Quality Assurance | **12%** | ~7 | 3 |
| **6** | Cost and Latency Optimization at Scale | **8%** | ~5 | 2 |
| **7** | Runtime Guardrails and Production Security | **11%** | ~7 | 3 |
| **8** | Agent Fleet Operations for Software Delivery | **10%** | ~6 | 4 |
| **Total** | | **100%** | **60** (+10 unscored = 70) | **25** |

---

## 2. Detailed Objectives by Domain

### Domain 1: Advanced Agent Architecture and Orchestration (`17%`)
1. **Multi-Agent Orchestration** — Evaluating orchestration patterns for production multi-agent designs and inter-agent failures, including supervisor/worker hierarchies, parallel subagent dispatch, delegation and context-isolation boundaries, inter-agent communication, and human-in-the-loop (`HITL`) approval flows.
2. **Durable Execution and State Management** — Applying session persistence, checkpointing, resumability, and memory architecture patterns to long-running agents that must survive interruption, restart, and model version change.
3. **Architecture Selection at Scale** — Evaluating production cost, reliability, and quality data to decide whether to evolve a running system between workflow and agentic patterns, and selecting the agent harness, framework, and reusable-pattern standards a team should adopt.
4. **Context and Memory Architecture** — Evaluating context-policy options for long-running agents approaching context limits or cost ceilings, including context compaction and editing, persistent memory, cache-safe instruction changes mid-conversation, and tool-use techniques that keep large tool catalogs out of the context window.

### Domain 2: Production Integration, Reliability, and Knowledge Grounding (`20%`)
1. **Reliability Engineering for Claude Services** — Evaluating and applying resilience patterns for production Claude integrations, including retry and backoff design, circuit breakers, graceful degradation, and cross-model, cross-region, and cross-platform fallbacks that distinguish rate limits from safety refusals from context-window stops while respecting per-platform feature parity.
2. **Scale and Throughput Management** — Analyzing rate-limit strategy, queueing and backpressure, batch pipeline design, multi-tenant quota and isolation, and capacity planning for high-volume Claude workloads, and identifying whether rate limits, token throughput, or batch economics is the binding constraint.
3. **Production MCP and Change Management** — Applying production Model Context Protocol (`MCP`) operation and change-management practice to MCP server deployments, model version migrations, and prompt updates, including remote MCP deployment and authentication, tool and schema versioning, migration testing against breaking behavior changes, platform-specific configuration parity and gateway/routing architectures, prompt versioning, and progressive rollout with rollback.
4. **Retrieval and Knowledge Grounding at Scale** — Evaluating retrieval architecture for knowledge-grounded production applications, including agentic search versus Retrieval-Augmented Generation (`RAG`) tradeoffs, chunking and embedding strategy, hybrid search, and reranking, and designing grounding practices such as source citation, uncertainty declaration, and confidence signals, and diagnosing retrieval-quality failures by stage.

### Domain 3: Observability and Production Monitoring (`12%`)
1. **Telemetry and Instrumentation** — Applying instrumentation practice to production Claude systems under debuggability and privacy requirements, including distributed traces for agent loops and tool calls, token and cost metrics, cache-performance diagnostics, grounding and reasoning traceability, structured log events, and content-capture configuration under privacy constraints such as Zero Data Retention (`ZDR`).
2. **Production Monitoring and Alerting** — Analyzing production signals from Large Language Model (`LLM`)-backed services to define Service Level Indicators (`SLIs`) and Service Level Objectives (`SLOs`), design alerting and dashboards (including token and cost telemetry), and detect quality drift, behavioral regressions, and anomalous usage, including drift after model updates.
3. **Trace Analysis at Scale** — Analyzing high-volume trace data using sampling strategies, aggregation, and failure-cohort analysis to surface and quantify systemic issues that are not visible in individual traces.

### Domain 4: Advanced Debugging and Incident Response (`10%`)
1. **Complex Failure Diagnosis** — Analyzing evidence from complex production failures, including multi-turn, multi-agent, and non-deterministic failures, to isolate the problem origin among model output, agent harness, tools, and data, including model refusals as a failure class and retrieval-grounding failures.
2. **Incident Response and Learning Loops** — Evaluating incident-response options during an LLM-system outage or quality regression, including triage, mitigation, rollback, and communication, and converting the incident into regression evaluations, monitoring coverage, and postmortem findings.

### Domain 5: Evaluation Engineering and Quality Assurance (`12%`)
1. **Evaluation System Design** — Evaluating and designing offline evaluation systems for Claude applications, including golden sets, regression suites, behavioral checks, Continuous Integration / Continuous Delivery (`CI/CD`) evaluation gates, retrieval precision and groundedness metrics, and release criteria for prompt, model, and agent changes, and maintaining suite validity over time against contamination, saturation, and coverage gaps.
2. **LLM-as-Judge Engineering** — Analyzing LLM-as-judge evaluator quality against human-labeled data, including calibration, rubric design, bias and position effects, inter-rater reliability, and judge drift across model versions.
3. **Online Quality Measurement** — Analyzing quality on live production traffic using online evaluation techniques, including live-traffic sampling, A/B testing, feedback loops, and metric selection matched to task type (extraction, generation, agentic, retrieval-grounded).

### Domain 6: Cost and Latency Optimization at Scale (`8%`)
*(Verified: Domain 6 contains strictly two named skills in `v1.0`.)*
1. **Cost Architecture at Scale** — Evaluating fleet-level optimization strategies using usage and cost data, including cost modeling and forecasting, model routing and cascades across the Claude model family, caching strategy and cache diagnostics, batch-versus-realtime economics, and per-tenant budget enforcement.
2. **Latency Engineering** — Analyzing the latency profile of a Claude application against a latency target, distinguishing Time-to-First-Token (`TTFT`) from total latency, and applying streaming, parallel tool execution, cache checkpointing, and effort-level tuning.

### Domain 7: Runtime Guardrails and Production Security (`11%`)
1. **Runtime Guardrail Systems** — Evaluating layered guardrail architectures against a production agent's risk profile, including input/output filtering, Personally Identifiable Information (`PII`) redactors, hook-based policy enforcement, destructive-action prevention, sandboxing that grants tool and web access without exposing production systems, approval gates, refusal handling and safety fallbacks, deterministic enforcement for irreversible actions, and false-positive/false-negative tuning.
2. **Threat Defense and Adversarial Testing for Agentic Systems** — Analyzing the attack surface of tool-using agents that process untrusted content, including prompt injection, tool and memory poisoning, data exfiltration paths, unsafe-autonomy conditions, and the high-risk combination of private data access, untrusted input, and external communication, and applying defense-in-depth mitigations, red-team exercise design, and secure MCP configuration, drawing on the Open Worldwide Application Security Project (`OWASP`) Top 10 for LLM Applications and the National Institute of Standards and Technology (`NIST`) AI Risk Management Framework and its Generative AI Profile.
3. **Identity, Secrets, and Audit at Scale** — Applying enterprise identity and secrets practice to production Claude deployments, including agent identity, workload identity federation replacing static API keys, credential and secrets management, least-privilege tool permissioning, and audit logging of security-relevant agent actions.

### Domain 8: Agent Fleet Operations for Software Delivery (`10%`)
1. **Parallel Agent Orchestration for Engineering Work** — Evaluating parallel fan-out patterns for large engineering tasks, including parallel agents on isolated worktrees, task decomposition, and merge and conflict strategy, and diagnosing fleet-level failure modes from fleet telemetry.
2. **Verification and AI Code Review Operations** — Analyzing verification operations in delivery pipelines where generation outpaces review, including AI code review introduced in shadow mode, calibration against human review before merge gating, and human oversight design.
3. **Unattended and Event-Driven Agent Operations** — Applying unattended-operation patterns to goal- or schedule-driven engineering tasks, including agents running toward goals, on schedules, or as event-driven responders such as CI/CD incident first response, with checkpointing, notification, and escalation design.
4. **Organization-Wide Coding Agent Configuration** — Applying enterprise configuration for organizations adopting coding agents, including managed settings and policies, MCP allowlists, telemetry, gateway routing, and governance with a quality and safety bar for sharing prompts, Skills, and MCP servers across teams.
