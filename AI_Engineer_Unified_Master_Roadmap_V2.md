# AI Engineer Unified Master Roadmap — Version 2.0

**Audience:** Senior Software Engineers, Lead Engineers, Staff Engineers, Solution Architects, and Cloud/Platform Engineers transitioning into Applied AI Engineering.  
**Goal:** Build the skills to design, implement, evaluate, secure, deploy, operate, and evolve production AI systems—and prepare for Claude Certified Developer – Professional (CCDV-P) and Claude Certified Architect – Professional (CCAR-P).  
**Curriculum principle:** Learn the concepts once; apply them through the AI Engineer, Developer, and Architect lenses.  
**Suggested duration:** 24–32 weeks at 8–10 hours/week; extend based on competency, not calendar.  
**Status:** Version 2.0 curriculum blueprint. Adds prerequisite diagnostics, AI/ML literacy, data lifecycle, AI product/backend architecture, multimodal, model adaptation decision-making, project progression, and source links. Certification blueprints must be checked against the official guide version applicable on exam day.

---

## 1. How to Use This Roadmap

This is not a list of technologies to collect. Follow each module in order, build the labs, and demonstrate competency before marking it complete. Each module links to a progressively developed capstone and creates portfolio evidence.

### Three lenses
- **AI Engineer:** Understand and implement AI capabilities and complete the system.
- **Developer Professional:** Build, test, secure, instrument, debug, optimize, deploy, and operate Claude-powered systems.
- **Architect Professional:** Frame business problems, select architecture and deployment surfaces, evaluate trade-offs, govern risk, and communicate decisions.

### Learning levels
- **Core:** Must understand and use confidently.
- **Engineering:** Implement, test, troubleshoot, and apply in production-oriented scenarios.
- **Advanced:** Understand architecture options, scale, trade-offs, and failure modes.
- **Deep dive:** Explore internals when they materially inform engineering decisions; not a requirement to master every research detail.

### Module completion standard
For every module, demonstrate: (1) explain concepts in plain language, (2) implement a representative pattern, (3) test and evaluate it, (4) diagnose at least one failure, (5) justify architecture choices, (6) complete module questions without notes, and (7) create a reusable artifact.

---
## 2. Curriculum at a Glance

| # | Module | Phase | Main deliverable |
|---|---|---|---|
| 01 | LLM Foundations, Model Behavior & Inference | Foundations | Model benchmark and selection report |
| 02 | Prompt Engineering & Structured Outputs | Foundations | Versioned prompt and validation toolkit |
| 03 | Context Engineering, State & Memory | Foundations | Context/memory service with budget controls |
| 04 | Embeddings, Search, RAG & Grounding | Application Engineering | Multi-tenant enterprise RAG prototype |
| 05 | Tool Calling, APIs, MCP & Integrations | Application Engineering | Secure tool gateway and MCP server/client |
| 06 | AI Workflows, Agents & Orchestration | Application Engineering | Bounded agent workflow with state and approvals |
| 07 | AI Evaluation, Testing & Quality Engineering | Production Engineering | Evaluation harness and release quality gates |
| 08 | AI Security, Safety, Privacy & Governance | Production Engineering | Threat model and adversarial test suite |
| 09 | Observability, Reliability, SRE & Incident Response | Production Engineering | Tracing, dashboards, alerts and incident playbooks |
| 10 | Cost, Latency, Performance & Scaling | Production Engineering | Benchmark and optimization report |
| 11 | Advanced Agents, Durable Execution & Multi-Agent Systems | Advanced Systems | Resumable multi-agent workflow |
| 12 | Coding Agents, AI-assisted SDLC & Agent Fleets | Advanced Systems | Governed coding-agent workflow |

---
## V2 additions: gaps closed and learning guardrails

V2 separates the **Applied AI Engineer core** from optional **ML/model-engineering depth**. Senior software engineers should be able to ship and operate AI products without becoming research scientists.

- **Prerequisite bridge (diagnostic):** Python/data tooling, HTTP/API fundamentals, async/concurrency, SQL, Git, tests, Docker/CI, statistics, and ML vocabulary. Refresh gaps only; do not repeat programming basics if already competent.
- **AI/ML literacy:** supervised/unsupervised learning, train/validation/test splits, leakage, baselines, metrics, overfitting, calibration, and choosing conventional ML vs LLM approaches.
- **Data lifecycle:** ingestion, schemas, data quality, deduplication, metadata, access control, lineage, freshness, versioning, feedback loops, retention.
- **AI product/backend architecture:** UX for uncertainty, streaming, async jobs, persistence, auth, tenancy, API design, retries, idempotency, human feedback, graceful degradation.
- **Multimodal engineering:** practical image, audio, video, and document workflows, capability limits, and evaluation; deep internals optional.
- **Model customization decision tree:** prompting vs context/RAG vs fine-tuning/adapters vs training, including data, licensing, cost, maintenance, and evaluation trade-offs.
- **Portfolio progression:** incremental deliverables throughout rather than one capstone only.
- **Learning tiers:** Core (required), Engineering (production application), Advanced (architectural depth), Optional specialization (model-centric/research topics).

### Diagnostic bridge: prove readiness or study the gap
| Area | Refresh topics | Readiness evidence |
|---|---|---|
| Python | functions/types, packages, virtual environments, notebooks, data libraries | runnable reproducible script/notebook |
| APIs | REST, JSON, auth, status codes, streaming, timeouts | tested API client |
| Async | async/await, queues, cancellation, backpressure basics | explain bounded concurrency and failure behavior |
| Data | SQL, schemas, indexes, joins, transactions, JSON | query and transform sample data |
| Software delivery | Git, tests, CI, Docker, configuration/secrets, logging | repo build/test/CI workflow |
| Statistics/ML | probability, sampling, metrics, leakage, baseline | explain metric selection and leakage risk |

Do not make calculus, a full algorithms course, or classical ML theory mandatory unless the learner opts into an ML specialization.

### V2 module sequence
| Module | Topic | Tier | Evidence |
|---|---|---|---|
| 00 | Prerequisite Bridge & AI Engineering Setup | Diagnostic | Skills-gap report, working environment |
| 01 | AI/ML Literacy + LLM Foundations, Model Behavior & Inference | Core | Approach/model selection memo and benchmark |
| 02 | Prompt Engineering, Structured Outputs & Prompt Testing | Core | Versioned prompts, schemas, tests |
| 03 | Context Engineering, Context Assembly, State & Memory | Core | Context budget and memory/state design |
| 04 | Data Engineering for AI, Embeddings, Search, RAG & Knowledge Systems | Core | Reproducible ingestion and tenant-aware RAG |
| 05 | AI Application Architecture, APIs, Tool Calling, Integrations & MCP | Core | Secure application/tool boundary |
| 06 | AI Workflows, Agents & Orchestration | Core | Bounded workflow with approvals |
| 07 | Evaluation, Testing & AI Quality Engineering | Core | Eval suite and release quality gates |
| 08 | AI Security, Safety, Privacy & Governance | Core | Threat model and controls |
| 09 | Observability, Reliability, SRE & Incident Response | Core | Traces, alerts, incident runbook |
| 10 | Cost, Latency, Performance, Model Serving & Scaling | Engineering | Benchmark/optimization decision |
| 11 | Advanced Agents, Durable Execution, Memory & Multi-Agent Systems | Advanced | Resumable workflow |
| 12 | Coding Agents, AI-Assisted SDLC & Agent Fleets | Engineering/Advanced | Governed coding-agent workflow |
| 13 | Multimodal AI Applications | Core awareness + lab | Image/document/audio/video workflow and eval |
| 14 | Model Adaptation, Fine-Tuning & Open-Weight Models | Optional specialization | Prompt/RAG/adaptation decision experiment |

Modules 13–14 follow the core sequence; multimodal basics are useful for general AI engineering, while model customization is optional unless role requirements justify it.

### Project ladder (build evidence as you learn)
| Milestone | Project | Demonstrates |
|---|---|---|
| P0 | AI API playground/model comparison | API calls, prompts, output validation, cost/latency logging |
| P1 | Structured business assistant | prompt versioning, schema validation, failure handling |
| P2 | Tenant-aware knowledge assistant | data ingestion, retrieval, grounding/citations, access controls |
| P3 | Tool-using workflow | tool schemas, approvals, idempotency, bounded steps |
| P4 | Quality/security release gate | golden sets, evals, adversarial tests, regression thresholds |
| P5 | Productionized service | telemetry, deployment, budgets, reliability playbook |
| P6 | Durable agent/coding-agent workflow | state, checkpoints, recovery, human approval, auditability |

Each project needs a README, diagram, tests/eval results, relevant ADR/threat model, failure demonstration, and demo walkthrough.

### Senior/lead lens across every module
Add at least one architecture decision, production failure scenario, quality/cost/latency/reliability trade-off, stakeholder decision, or operational artifact (runbook, SLO, threat model, evaluation report). Learners must explain why—not merely how.

---

### Module 13 — Multimodal AI Applications (new V2 module)
**Outcome:** Choose and build multimodal workflows using model APIs or hosted models while recognizing modality-specific constraints.
**Core topics:** image understanding and visual grounding; OCR/document extraction vs vision-language models; audio transcription, speech input/output and diarization concepts; video summarization/frame sampling; multimodal prompting; modality-specific privacy and data handling; modality-specific eval (accuracy, extraction fidelity, timestamp/grounding, subjective quality); tool/API orchestration for media.
**Engineering depth:** file upload/validation, preprocessing, chunk/frame selection, payload limits, asynchronous processing, user consent and retention, failure fallback, multimodal cost/latency.
**Lab:** Build a claims/document intake workflow that extracts fields from mixed image/PDF input, validates extracted data, flags uncertainty and routes low-confidence cases for human review. Compare at least two approaches and record error categories.
**Exit checks:** explain modality limits and choose a suitable workflow; evaluate representative examples; identify privacy risks; handle uncertainty and fallback.

### Module 14 — Model Adaptation, Fine-Tuning & Open-Weight Models (optional specialization)
**Outcome:** Make informed model customization decisions without assuming fine-tuning is the default answer.
**Core topics:** prompting/context/RAG vs fine-tuning vs adapter-based tuning vs continued pretraining vs training from scratch; dataset curation and labeling; train/validation/test separation; quality and safety evaluation; licensing/model cards; versioning and rollback.
**Engineering depth:** supervised fine-tuning, LoRA/QLoRA at a decision-making level, training infrastructure and GPU constraints, data privacy, catastrophic forgetting, regression evaluation, serving adapted models.
**Advanced optional:** preference optimization/RLHF/DPO/GRPO overview only if role/project needs it; do not require research-grade derivations.
**Lab:** Use a small open model or hosted fine-tuning sandbox where feasible. Compare base model, prompt-only, RAG, and adapted model on a defined task; report quality, failure categories, costs, operational complexity, and whether adaptation is justified.
**Exit checks:** recommend or reject fine-tuning using evidence; describe dataset and evaluation safeguards; understand maintenance and deployment implications.

---

## 3. Detailed Syllabus

## Module 01 — LLM Foundations, Model Behavior & Inference
**Outcome:** Understand how language models work well enough to select, integrate, benchmark, and troubleshoot them without becoming a model-training researcher.

### Core concepts
- AI/ML/deep learning/generative AI/LLM distinctions; capabilities and limitations.
- Transformer intuition: token embeddings, attention, layers, prediction, next-token generation.
- Tokenization, token counting, vocabulary and why token counts differ from words.
- Inference lifecycle; prefill and decode; streaming; sampling; temperature/top-p; deterministic-seeming vs stochastic output.
- Context window, output limits, reasoning/thinking modes and multimodal inputs/outputs.
- Model families and tiers; quality, speed, price, context, modality, tool support and availability trade-offs.
- Hallucinations, uncertainty, refusal behavior, prompt sensitivity, model drift and task variance.
### Engineering depth
- API request/response lifecycle; streaming and non-streaming; retries and timeouts.
- Benchmark design: representative test cases, quality, latency, throughput, cost, variance and task success.
- Model selection and routing; fallback behavior; model migration and compatibility tests.
- Embedding models vs generation models; rerankers vs generative models.
### Advanced/deep dive (selective)
- Transformer attention variants at a conceptual level; MHA/GQA and KV-cache implications.
- GPU memory and bandwidth constraints; inference batching; quantization trade-offs; serving basics.
- Prefill/decode bottlenecks and how to interpret performance claims.
### Lab
Build a model evaluation harness across a small representative workload. Capture output quality, latency, token usage, estimated cost, errors, and repeatability. Write a model selection decision memo.
### Exit checks
Explain inference; estimate token and cost budgets; choose a model with evidence; diagnose a model mismatch; explain when smaller/cheaper models are sufficient.

## Module 02 — Prompt Engineering & Structured Generation
**Outcome:** Design prompts and output contracts that are clear, repeatable, testable, and maintainable.
### Core concepts
- Instruction hierarchy and message roles; system/developer/user/tool messages.
- Task framing, audience, objective, boundaries, output requirements and examples.
- Zero-shot, few-shot, examples, constraints, decomposition and prompt iteration.
- Prompt templates, reusable components, variable injection and separation of trusted/untrusted content.
- Structured output, JSON/schema constraints, tool-call formats, parsing and validation.
- Prompt injection basics; why prompts alone are not a security boundary.
### Engineering depth
- Prompt versioning and change control; prompt test suites and regression evaluation.
- Schema validation, retries for malformed outputs, repair strategies and deterministic post-processing.
- Prompt quality rubric; ambiguity reduction; concise prompts vs over-constrained prompts.
- Structured extraction/classification/routing; handling missing, conflicting, and uncertain data.
### Lab
Create versioned prompts for classification, extraction, summarization, and decision support. Validate outputs against schemas, evaluate prompt versions on fixed cases, and document regressions.
### Exit checks
Explain why prompt changes need tests; improve a flawed prompt; implement structured output validation; distinguish prompt guidance from enforceable controls.

## Module 03 — Context Engineering, State & Memory
**Outcome:** Assemble the right information at the right time while managing token budget, relevance, continuity, privacy and cost.
### Core concepts
- Prompt vs context; context as the model's working information.
- Context sources: instructions, user input, conversation, retrieved knowledge, tool results, memory, examples and state.
- Context window budgeting, prioritization, relevance, freshness, duplication and noise.
- Context degradation/attention limitations; long-context testing.
- Conversation/session state; transient vs persistent state; user vs task memory.
- Memory types: working, episodic, semantic, procedural; when memory is unnecessary.
### Engineering depth
- Context assembly pipeline; metadata and provenance; access control on retrieved context.
- Summarization, compaction, context editing, pruning, progressive disclosure and tool catalog discovery.
- Memory write/read/update/delete lifecycle, expiration, correction and consent.
- Cache-friendly prompt structure and safe changes during long-running sessions.
- Context injection and untrusted-data boundaries.
### Lab
Implement a context builder with a budget, prioritization, summarization, memory retrieval, provenance and redaction. Test context overflow and stale-memory behavior.
### Exit checks
Design context strategy for short and long sessions; explain memory trade-offs; identify context pollution; safely compact without losing critical facts.

## Module 04 — Embeddings, Search, RAG & Knowledge Grounding
**Outcome:** Build grounded systems and diagnose failures across ingestion, retrieval, reranking, context construction and generation.
### Core concepts
- RAG architecture and when RAG is/not appropriate.
- Document ingestion: source connectors, extraction, OCR, normalization, metadata, deduplication and versioning.
- Chunking: fixed, semantic, structure-aware, parent-child, overlap and late chunking concepts.
- Embeddings, similarity, vector dimensions, distance metrics and embedding-model compatibility.
- Vector stores and indexes; HNSW basics; filtering; index trade-offs.
- Sparse search (BM25/keyword), dense search, hybrid retrieval and fusion (e.g., RRF).
- Query transformations: rewrite, decomposition, expansion and multi-query.
- Top-K, filtering, reranking, relevance thresholds and context packing.
- Grounded generation, citation design, source traceability, uncertainty and abstention.
- RAG patterns: basic, hybrid, contextual, hierarchical, multi-hop, graph-assisted, agentic retrieval; use cases and limits.
### Engineering depth
- Retrieval evaluation: Recall@K, Precision@K, MRR, nDCG; ranking and relevance labeling.
- Grounded answer metrics: faithfulness, relevance, completeness, citation correctness; human review.
- Diagnose retrieval vs generation failure; stale, conflicting, missing or unauthorized sources.
- Multi-tenant isolation, row/document-level permissions, filter-before-retrieval, ACL propagation.
- Incremental ingestion, reindexing, embedding changes, deletion propagation and data freshness.
- Query latency, index sizing, metadata filters, reranking cost and caching.
### Advanced topics
- GraphRAG and knowledge graphs; when graph structure earns its complexity.
- Advanced vector indexes and filtering strategies (conceptual comparison; benchmark before adoption).
- Agentic search and multi-step retrieval.
### Lab
Build a multi-tenant enterprise document assistant. Include ingestion, hybrid retrieval, reranking (if justified), citations, ACL filtering, retrieval metrics, answer evaluation and a failure-analysis report.
### Exit checks
Choose chunking and search strategy for different data; evaluate retrieval; diagnose hallucinations; demonstrate tenant isolation; explain when not to use RAG.

## Module 05 — Tool Calling, APIs, MCP & Enterprise Integration
**Outcome:** Connect AI systems to enterprise capabilities with typed contracts, least privilege, predictable failure behavior and controlled side effects.
### Core concepts
- Tool/function calling vs model-generated text; tool selection, arguments, results and follow-up.
- Tool schemas; validation; descriptions; capability boundaries; tool catalog design.
- API basics: REST, HTTP, authentication, authorization, asynchronous operations and streaming.
- MCP purpose and architecture: host, client, server; tools, resources, prompts; transports and lifecycle.
- MCP vs direct API vs CLI vs agent-to-agent protocol: decision criteria, not hype.
- Local vs remote MCP; discovery, capabilities and versioning.
### Engineering depth
- Authentication, authorization, scopes, workload identity, secret handling and delegated access.
- Tool input validation, output normalization, error taxonomy, timeouts and retries.
- Idempotency, safe mutation, transaction boundaries and duplicate actions.
- Least privilege, allowlists, read/write separation, approval gates and audit trails.
- MCP deployment, transport, authentication, schema compatibility, observability and upgrade strategy.
- Tool context reduction, progressive discovery, caching and tool bloat.
### Lab
Create a secure tool gateway and MCP server with read-only and mutating tools, schemas, auth, policy enforcement, idempotency, approval, audit, error handling and tests.
### Exit checks
Trace a tool call end-to-end; identify security gaps; select integration mechanism; design safe mutations and robust error handling.

## Module 06 — AI Workflows, Agents & Orchestration
**Outcome:** Use deterministic workflows where appropriate and agentic autonomy only where it creates value; design bounded, observable orchestration.
### Core concepts
- AI feature vs workflow vs agent; decision criteria.
- Workflow patterns: sequential, routing, parallelization, map-reduce, evaluator/optimizer, state-machine orchestration.
- Agent loop: goal, plan/action, observe, update, stop; termination and bounded autonomy.
- Planning vs execution; tool use; task decomposition; verification and self-correction limits.
- Single agent, supervisor-worker, specialist agents and multi-agent patterns.
- Human-in-the-loop and human-on-the-loop; approval, escalation and fallback.
### Engineering depth
- State model, agent harness, typed steps, transition validation and budgets.
- Agent identity and per-agent permissions; context isolation; delegation contracts.
- Tool errors, retries, loop detection, action fingerprints, step/time/token limits.
- Checkpointing, session persistence, resumability and durable workflows.
- Observability of plans, tool calls, transitions and intermediate artifacts.
- Agent framework selection: custom loop vs SDK/framework; abstraction and lock-in trade-offs.
### Lab
Build a claims-support agent with bounded steps, state transitions, tools, deterministic policy checks, human approval for high-impact actions, checkpointing and traceability.
### Exit checks
Select workflow vs agent; draw state transitions; diagnose runaway loops; design recovery and approval boundaries.

## Module 07 — Evaluation, Testing & Quality Engineering
**Outcome:** Measure AI system quality beyond subjective demos and use evaluation to prevent regressions.
### Core concepts
- Testing AI systems: unit, contract, integration, end-to-end, behavior and regression tests.
- Golden datasets, representative cases, edge cases, adversarial cases and data leakage.
- Metrics by task: correctness, precision/recall, relevance, groundedness, completeness, tool success, safety, latency, cost.
- Evaluation of retrieval, generated answers, tool use, agent trajectories and whole workflows.
- LLM-as-judge: rubric, calibration, judge selection, bias, position/verbosity bias and limitations.
- Human evaluation, annotation guidelines, disagreement and inter-rater consistency.
### Engineering depth
- Offline vs online evaluation; sampling, shadow testing, A/B tests, canary and rollout gates.
- Dataset versioning, coverage, contamination, saturation, freshness and drift.
- CI evaluation gates; thresholds, guard bands, failure policy and release criteria.
- Evaluate prompt/model/retrieval/tool changes separately and end-to-end.
- Feedback loop from production to labeled cases, regression suites and prioritization.
### Lab
Create a 100-case evaluation dataset, baseline results, task-specific metrics, a calibrated judge with human comparison, regression report and CI release gate.
### Exit checks
Choose metrics; critique a judge; design a meaningful eval set; interpret regressions; explain why a high aggregate score can hide a critical failure.

## Module 08 — AI Security, Safety, Privacy & Governance
**Outcome:** Treat model, data, tools and agent behavior as threat surfaces; enforce controls outside model instructions.
### Core concepts
- Threat modeling AI applications and trust boundaries.
- Prompt injection, indirect injection, jailbreaks, untrusted documents and tool-result attacks.
- Data exfiltration, sensitive data leakage, PII, secrets and cross-tenant exposure.
- Tool abuse, excessive autonomy, unsafe actions, supply-chain risks and memory poisoning.
- AI risk, fairness, transparency, accountability, privacy and governance principles.
- Security standards and frameworks: OWASP LLM guidance, NIST AI RMF; applicable laws/regulations at a high level.
### Engineering depth
- Defense in depth: deterministic validation, policy engines, permissions, least privilege, sandboxing, allowlists, output validation and monitoring.
- Identity and secrets; tenant isolation; data residency, retention and deletion.
- Approval policies, irreversible actions, audit and incident response.
- Red-team test design; attack simulation; false positives/negatives and control effectiveness.
- Risk-tiering and human accountability; security review at design and release.
### Lab
Threat-model the capstone; red-team prompt injection, data leakage, tool misuse and tenant boundaries; implement layered controls and produce a remediation report.
### Exit checks
Identify trust boundaries; choose controls; explain why prompts are not security controls; demonstrate security tests and documented risk acceptance.

## Module 09 — Observability, Reliability, SRE & Incident Response
**Outcome:** Operate AI systems with useful telemetry, reliability controls, incident procedures and quality-aware service objectives.
### Core concepts
- Logs, metrics, traces, correlation IDs and distributed tracing.
- AI traces: model calls, tool calls, retrieval, agent steps, context size, tokens, latency, cost and outcome.
- SLIs, SLOs, service health, availability, quality, error budgets and alerting.
- Reliability patterns: timeouts, retry/backoff/jitter, circuit breakers, bulkheads, rate limiting, queues, backpressure, DLQ, fallback and graceful degradation.
- Distinguish platform errors, rate limits, safety refusals, invalid outputs, context limits, retrieval errors and tool failures.
### Engineering depth
- Privacy-aware instrumentation, redaction, sampling, aggregation and retention.
- Quality/drift monitoring, model or prompt change detection, usage anomaly detection.
- Failure cohort analysis; tracing complex multi-agent incidents.
- Incident triage, mitigation, rollback, communication, postmortems and regression actions.
- Runbooks, operational ownership and readiness reviews.
### Lab
Instrument capstone with traces and structured logs, dashboards, SLOs, alerts and failure simulations. Run incident drills and create postmortems.
### Exit checks
Interpret traces; propose SLOs; diagnose a multi-component failure; select mitigation and permanent fixes; convert incident learnings into tests.

## Module 10 — Cost, Latency, Performance & Scaling
**Outcome:** Improve economics and responsiveness using measured trade-offs while preserving quality, safety and tenant fairness.
### Core concepts
- Token-based cost, model pricing, input/output tokens, caching, batch and tool/retrieval costs.
- Latency components: queueing, retrieval, model time-to-first-token (TTFT), decode, tool calls and end-to-end latency.
- Streaming and user-perceived latency; throughput and concurrency.
- Model routing, cascades, fallback, task complexity and quality/cost trade-offs.
- Caching: exact, semantic, prompt/prefix; cache safety and invalidation.
### Engineering depth
- Token/context budgets; response length controls; prompt and retrieval efficiency.
- Parallel vs sequential tool calls; orchestration overhead; batching and queueing.
- Rate limits, token throughput, quotas, fairness, backpressure and capacity planning.
- Cost attribution by feature, tenant and agent; budgets and alerts.
- Profiling, benchmarking, representative workload and statistical comparisons.
### Lab
Benchmark a baseline; optimize model routing, context, retrieval, caching or orchestration; target improvement with evidence and quality/safety guardrails; write before/after report.
### Exit checks
Find the bottleneck; quantify cost; select optimization; interpret latency distributions; demonstrate improvements without quality regression.

## Module 11 — Advanced Agents, Durable Execution & Multi-Agent Systems
**Outcome:** Design long-running systems that can recover, coordinate and maintain progress safely.
### Core concepts
- Long-running tasks and durable workflows.
- Memory architecture and persistence; task state vs conversational memory.
- Agent delegation and specialization; supervisor/worker and parallel agents.
- Coordination, shared state, message passing, result synthesis and conflict resolution.
- Human oversight, autonomy budgets, failure containment and stopping conditions.
### Engineering depth
- Checkpoint design, resumability, replay, idempotency, durable queues and state stores.
- Workflow saga patterns, compensating actions and transaction boundaries.
- Multi-agent context isolation, permissions, communication contracts and shared-resource contention.
- Agent lifecycle, timeout, cancellation, retry and recovery.
- Measure whether multi-agent systems outperform simpler solutions.
### Lab
Build a long-running research or claims investigation workflow with worker agents, isolated contexts, durable checkpoints, recovery, evidence synthesis, evaluation and approval.
### Exit checks
Design recovery; identify distributed failure modes; select multi-agent pattern; justify added complexity; test interrupted runs.

## Module 12 — Coding Agents, AI-assisted SDLC & Agent Fleets
**Outcome:** Direct coding agents responsibly and integrate them into software delivery without surrendering engineering accountability.
### Core concepts
- Coding-agent capability boundaries; task specification, planning, execution and verification.
- Claude Code concepts: settings, permissions, modes, tools, hooks, skills, subagents, MCP and headless workflows; verify details against current documentation.
- IDE/CLI agents, agent harnesses and repository instructions; compare capability and security models.
- Specification-driven development; small tasks, acceptance criteria, test-first or test-guided execution.
- AI-generated code review, test generation, debugging, refactoring and documentation.
### Engineering depth
- Task decomposition, parallel agent coordination and isolated worktrees.
- Shared repo conflicts, branch strategy, integration and merge conflict handling.
- Verification pipeline: compile, unit/integration tests, lint, security scans, review and CI gates.
- Agent permissions, secret access, sandboxing, command allowlists and human approval.
- Fleet operations: queues, task state, checkpoints, telemetry, unattended runs, escalation and policy.
- Measure productivity with quality-adjusted metrics; track rework and defects, not lines of code.
### Lab
Run a controlled coding-agent workflow on a sample repository: plan, implement, test, security review, verify, report and human-approved merge. Include a second-agent review and failure recovery.
### Exit checks
Write a strong task specification; configure boundaries; verify output; diagnose agent mistakes; propose safe fleet operating policy.

---
## 4. Cross-Module Competencies (Must be revisited throughout)

### Software engineering for AI
- API design, modularity, dependency injection, configuration, contracts, error handling, testing, clean architecture and maintainability.
- Async/concurrency, queues, state persistence, database transactions, caching and distributed systems.
- Containers, CI/CD, deployment, secrets, identity and infrastructure-as-code at a practical level.

### Data engineering and ML essentials (Applied AI focus)
- Data quality, labeling, leakage, train/validation/test distinctions where relevant, dataset lineage, drift and privacy.
- Classification, ranking, clustering, regression and traditional ML boundaries; when a non-LLM model is better.
- Basic statistics and experiment design needed to interpret evaluations and A/B tests.

### Product and business thinking
- Use-case discovery, process mapping, user experience, success metrics, adoption, risk, cost and ROI.
- Identify which work should remain deterministic, human-owned or AI-assisted.

---
## 5. Certification Coverage Overlay

Study the core curriculum once, then add certification-specific scenarios, artifacts, domain review sheets and timed mocks. Official guides—not this curriculum—are the final authority for exam scope.

### A. Claude Certified Developer – Professional (CCDV-P)
**Guide:** Version 1.0, effective November 2026. 70 items (60 scored, 10 unscored), 120 minutes, scenario-based MCQ/multiple-response, passing scaled score 720. 8 domains:

| Domain | Weight | Primary modules |
|---|---:|---|
| Advanced Agent Architecture & Orchestration | 17% | M6, M11, M3 |
| Production Integration, Reliability & Knowledge Grounding | 20% | M4, M5, M9, M6 |
| Observability & Production Monitoring | 12% | M9, M7, M10 |
| Advanced Debugging & Incident Response | 10% | M9, M7, M1, M4, M5, M6 |
| Evaluation Engineering & Quality Assurance | 12% | M7, M2, M4, M6, M9 |
| Cost & Latency Optimization at Scale | 8% | M10, M1, M3, M4, M6, M9 |
| Runtime Guardrails & Production Security | 11% | M8, M5, M6, M11 |
| Agent Fleet Operations for Software Delivery | 10% | M12, M8, M9, M7 |
| **Total** | **100%** | |

### Developer exam study artifacts per domain
For each domain, create: plain-language guide; objective checklist; key concepts and decision rules; implementation/configuration walkthroughs; production scenario; log/trace/config/code artifact diagnostic; 1-page cheat sheet; refresher notes; at least 15 original scenario questions with answer key and rationale; weak-area flashcards. The question bank must be original, not copied from live exams.

### B. Claude Certified Architect – Professional (CCAR-P)
**Current guide on 30 November 2026:** Version 1.1, effective November 2026, 63 items, 120 minutes, multiple-choice/multiple-response, passing scaled score 720. Seven domains:

| Domain | Weight | Primary modules |
|---|---:|---|
| Solution Design & Architecture | 17% | M1, M4, M5, M6, M8, M10, M11 |
| Claude Models, Prompting & Context Engineering | 13% | M1, M2, M3 |
| Integration | 19% | M4, M5, M6, M9, M10 |
| Evaluation, Testing & Optimization | 16% | M7, M9, M10, M1, M4 |
| Governance, Safety & Risk Management | 14% | M8, M5, M6, M9 |
| Stakeholder Communication & Lifecycle Management | 14% | Cross-module; M1–M10 capstone/design reviews |
| Developer Productivity & Operational Enablement | 7% | M12, M2, M5, M6, M7, M9 |
| **Total** | **100%** | |

> **Blueprint version watch:** An updated Architect Professional guide is published for an effective date of 7 December 2026. This roadmap is dated 30 November 2026 and uses the currently effective November guide. Re-verify and update weights/objectives before exams scheduled on or after the new effective date.

### Architect exam study artifacts per domain
For each domain, create: business problem framing; decision framework; architecture patterns; trade-off matrix; constraints and assumptions; design case; architecture diagram; ADR; stakeholder explanation; 1-page cheat sheet; refresher notes; at least 15 original scenario questions with answer key and rationale. Avoid memorizing product features without learning when to choose them.

### Certification coverage validation rule
Every official objective must map to one or more study pages, scenario exercises, and evidence of mastery. Mark coverage as **Covered**, **Partial**, **Missing**, or **Needs current-version verification**. No objective is “Covered” based only on keyword presence.

---
## 6. Certification Domain-by-Domain Study Checklist

### Developer Professional
1. **Advanced Agent Architecture & Orchestration (17%)** — multi-agent patterns, supervisor/worker, parallel delegation, context isolation, communication, approvals, durable execution, checkpoint/resume, memory, workflow-vs-agent choices, harness/framework selection, context compaction and cache-safe changes.
2. **Production Integration, Reliability & Knowledge Grounding (20%)** — retries/backoff/jitter, breakers, degradation/fallback, rate limits, queues/backpressure, batch, quotas/tenant isolation, capacity, remote MCP auth/versioning/deployment, model/prompt migration/rollout/rollback, RAG chunking/embedding/hybrid/reranking/citations/grounding and retrieval diagnosis.
3. **Observability & Production Monitoring (12%)** — tracing, tool spans, tokens/cost/cache metrics, structured logs, grounding traceability, privacy/ZDR, SLIs/SLOs, alerts, drift, anomaly detection, sampling, aggregation and cohort analysis.
4. **Advanced Debugging & Incident Response (10%)** — multi-turn/multi-agent failures, isolate model/prompt/harness/tool/data/platform, refusal vs error distinction, triage, mitigation, rollback, communication, postmortem and regression creation.
5. **Evaluation Engineering & QA (12%)** — golden datasets, behavioral tests, retrieval/groundedness/tool correctness, CI gates, coverage gaps, LLM judges, rubric/calibration, judge bias, human labels, inter-rater reliability, online eval, sampling, A/B, feedback and drift.
6. **Cost & Latency Optimization (8%)** — cost modeling, routing/cascades, caching, batch, token budgets, tenant attribution/budgets, TTFT/total latency, streaming, parallel tool calls, context and retrieval optimization, profiling, quality-cost trade-offs.
7. **Runtime Guardrails & Production Security (11%)** — input/output controls, PII redaction, hooks, destructive-action prevention, sandboxing, allowlists, approval, refusals/fallbacks, injection, poisoning, exfiltration, autonomy limits, permissions/identity, secrets, least privilege, MCP security and audit.
8. **Agent Fleet Operations (10%)** — coding-agent task decomposition, fan-out, isolated worktrees, conflict/merge strategy, telemetry, verification/review, shadow mode, calibration, merge gating, unattended/scheduled agents, checkpoints, notifications/escalation, enterprise policies, MCP allowlists, shared skills and governance.

### Architect Professional — current blueprint
1. **Solution Design & Architecture (17%)** — business-to-solution mapping, end-to-end architecture, workflow/agent/augmented LLM/Skills pattern selection, orchestrator/subagent decomposition, value and SLA constraints, deployment surface/runtime selection.
2. **Claude Models, Prompting & Context Engineering (13%)** — model tier selection, system prompt diagnosis, zero/few-shot, structured output, prompt vs native reasoning, context/token economics, caching breakpoints, modular packaging/Skills, reasoning effort, context lifecycle/compaction/memory.
3. **Integration (19%)** — tool and agent configuration/capability bloat, authentication/authorization, accuracy-latency decisions, observability at scale, RAG chunking/indexing, retrieval strategy, MCP/API/CLI/agent-to-agent choice, progressive discovery vs monolithic context.
4. **Evaluation, Testing & Optimization (16%)** — metric selection, evaluation data, mixed test methodologies, A/B and iterative improvement, diagnosing prompt/hallucination/model mismatch, cost/latency optimization, monitoring.
5. **Governance, Safety & Risk Management (14%)** — guardrails, risk and failure modes, human validation, regulation, bias/fairness/transparency, compliance and governance.
6. **Stakeholder Communication & Lifecycle Management (14%)** — discovery, requirements, decision communication, trade-offs, feedback and SLA expectations, architecture documentation, implementation guidance, lifecycle from discovery to monitoring and iteration.
7. **Developer Productivity & Operational Enablement (7%)** — Claude Code/team workflows, tool and environment configuration, developer productivity, debugging and operations enablement.

---
## 7. Progressive Capstone — Enterprise Insurance Claims AI

**Business scenario:** Help claims staff process incoming claims by extracting information, retrieving relevant policy terms, identifying missing evidence, summarizing case context, recommending next steps, and assisting with approved actions. The AI must not make prohibited or high-impact decisions autonomously.

### Architecture evolution
1. **M1–M3:** Model gateway, model comparison, prompt versions, structured outputs, context assembly, session state and memory.
2. **M4:** Policy/document ingestion, hybrid retrieval, ACL filtering, reranking, citations and retrieval evaluation.
3. **M5:** Claims/customer APIs, MCP tools, read/write separation, idempotency, identity and approvals.
4. **M6:** Bounded claims workflow/agent, deterministic rules, state machine and human handoff.
5. **M7:** Dataset, evaluation harness, quality rubric, judge calibration and release gate.
6. **M8:** Threat model, injection defense, privacy, tenant isolation and security tests.
7. **M9:** Traces, metrics, SLOs, alerting, incident simulations and postmortems.
8. **M10:** Cost/latency benchmark and optimization.
9. **M11:** Durable investigation workflow, specialist workers, checkpoint/resume and recovery.
10. **M12:** Coding-agent workflow to implement, test, review and verify capstone changes safely.

### Suggested stack (adapt based on learning objective)
- C#/.NET and ASP.NET Core as the primary application stack; use Python where ecosystem or experiment benefit justifies it.
- Claude API/native SDK; compare deployment surfaces when exam objectives require it.
- Microsoft.Extensions.AI or other abstractions selectively—learn native concepts underneath.
- MCP, tool gateway, Azure Service Bus or equivalent queue; SQL Server/PostgreSQL; Redis where justified.
- Vector search plus hybrid retrieval; use a small local setup for learning before managed services.
- OpenTelemetry, Application Insights or comparable observability stack; custom evaluation harness.
- Docker, CI/CD and cloud deployment.

### Capstone quality criteria
- Clear use case and non-goals.
- Tenant isolation and access enforcement.
- Grounded answers with citations and uncertainty handling.
- Safe tools with permission checks and approvals.
- Reproducible evaluation and regression gate.
- Traceability from user request to model, retrieval and tool actions.
- Resilience, timeout/retry/fallback and recovery.
- Cost and latency budgets.
- Human review and audit trail.
- Architecture documentation and ADRs.

---
## 8. Standard Lesson Template

Every full study guide should follow this learning sequence. Use plain language, define unfamiliar terms when first introduced, and avoid unexplained jargon.

1. **Why this matters:** Real engineering problem and practical motivation.
2. **Learning outcomes:** Observable skills, not vague goals.
3. **Prerequisites:** What must already be understood.
4. **Concept and mental model:** Explain simply and accurately; use a concrete example.
5. **How it works:** Mechanism, components and flow.
6. **Engineering patterns:** Common approaches, implementation guidance and code where useful.
7. **Decision guide:** When to use, when not to use, alternatives and trade-offs.
8. **Claude/platform notes:** Relevant current capabilities, SDKs, API, settings, deployment surfaces, with dated official references.
9. **Production concerns:** Failure modes, security, observability, reliability, cost and scaling.
10. **Worked example:** A complete example with reasoning, not unexplained code.
11. **Hands-on lab:** Steps, prerequisites, expected output and validation.
12. **Developer certification lens:** Scenario, artifact diagnosis or implementation decision.
13. **Architect certification lens:** Business constraint, design decision and trade-off.
14. **Common mistakes:** Why they happen and how to avoid them.
15. **Summary/refresher:** Key takeaways and decision rules.
16. **Knowledge check:** Questions with answers and rationales.
17. **Scenario practice:** At least 3 scenarios from easy to difficult.
18. **Resources:** Official documentation first; research/blogs clearly labeled and dated.
19. **Completion gate:** Practical evidence required before moving on.

Not every small reference page requires all 19 headings. Full study guides and module lessons should.

---
## 9. 24–32 Week Study Schedule

Use 8–10 hours/week. Suggested pacing:

| Weeks | Modules | Milestone |
|---|---|---|
| 1–2 | M1 | Model benchmark and decision memo |
| 3–4 | M2 | Prompt/structured-output framework |
| 5–6 | M3 | Context and memory service |
| 7–10 | M4 | Multi-tenant RAG prototype |
| 11–12 | M5 | Tool gateway and MCP implementation |
| 13–16 | M6 | Bounded agent workflow |
| 17–19 | M7 | Evaluation framework and CI gate |
| 20–21 | M8 | Threat model and red-team report |
| 22–24 | M9 | Observability and incident toolkit |
| 25–26 | M10 | Optimization report |
| 27–28 | M11 | Durable multi-agent workflow |
| 29–30 | M12 | Coding-agent SDLC workflow |
| 31–32 | Revision, certification mocks and capstone polish | Readiness review |

Extend modules as required. Certification practice is continuous: after each module, do its mapped scenarios; after M12, perform focused blueprint review and timed mocks.

---
## 10. Progress Tracking

Track module progress using the following statuses: Not Started / Learning / Practicing / Revision Needed / Completed.

### Module tracker
| Module | Status | Theory | Lab | Developer scenarios | Architect scenarios | Artifact | Notes |
|---|---|---|---|---|---|---|
| M01 | Not Started | ☐ | ☐ | ☐ | ☐ | |
| M02 | Not Started | ☐ | ☐ | ☐ | ☐ | |
| M03 | Not Started | ☐ | ☐ | ☐ | ☐ | |
| M04 | Not Started | ☐ | ☐ | ☐ | ☐ | |
| M05 | Not Started | ☐ | ☐ | ☐ | ☐ | |
| M06 | Not Started | ☐ | ☐ | ☐ | ☐ | |
| M07 | Not Started | ☐ | ☐ | ☐ | ☐ | |
| M08 | Not Started | ☐ | ☐ | ☐ | ☐ | |
| M09 | Not Started | ☐ | ☐ | ☐ | ☐ | |
| M10 | Not Started | ☐ | ☐ | ☐ | ☐ | |
| M11 | Not Started | ☐ | ☐ | ☐ | ☐ | |
| M12 | Not Started | ☐ | ☐ | ☐ | ☐ | |

### Certification tracker
| Certification | Blueprint version verified | Domain mapping | Scenarios | Mock exams | Readiness |
|---|---|---|---|---|
| CCDV-P | ☐ | ☐ | ☐ | ☐ | Not assessed |
| CCAR-P | ☐ | ☐ | ☐ | ☐ | Not assessed |

### Study session log
| Date | Module/topic | Time spent | What I learned | Difficulty/gaps | Next action |
|---|---|---:|---|---|---|
| | | | | |

### Error notebook
For every missed question or lab failure record: topic; mistaken assumption; correct principle; why distractors were wrong; practical evidence; review date. Revisit errors using spaced repetition.

---
## 11. Certification Readiness Rules

Do not schedule solely because the roadmap is finished. Require:
- Every blueprint objective reviewed and status documented.
- No critical objective marked Missing or Partial without a plan.
- At least two timed practice exams per certification, using original questions.
- Target at least 85% on unseen scenario practice as a personal readiness benchmark (not an official pass predictor).
- Explain why the correct choice is best and why alternatives are weaker.
- Perform artifact-based diagnostics using traces, logs, configs, architecture diagrams and evaluation results.
- Review errors and weak domains before final attempt.
- Recheck official blueprint and exam rules before scheduling.

---
## 12. Resource Curation Standards

Prioritize:
1. Official Anthropic documentation, API docs, SDK docs, Claude Code docs, MCP docs, certification guides and official courses.
2. Official standards and security frameworks (MCP specification, OWASP guidance, NIST AI RMF, relevant privacy/regulatory material).
3. Original papers and research for foundational mechanisms.
4. Maintainer documentation for frameworks and infrastructure.
5. Credible engineering write-ups and production case studies, clearly identified as non-official.

For every curated resource record: title, URL, resource type, applicable module, why it is useful, version/date checked, prerequisite, and status (active/archived/replaced). Avoid large link dumps. Add a link only when it supports a learning objective.

---
## 13. Curriculum Maintenance and Change Policy

- Keep the syllabus stable; update implementation details as tools evolve.
- Review version-sensitive topics quarterly or when a major release changes behavior.
- Mark experimental, preview, deprecated and GA features clearly.
- Research new topics first; integrate only if they address a competency gap or materially improve a current lesson.
- Maintain changelog entries for significant curriculum changes.
- Certification blueprints must be versioned separately and rechecked before exam preparation.
- Never silently replace an exam blueprint. Preserve old versions for learners who prepared under them.
- Prefer a small number of strong, tested labs over many shallow demos.
- Validate internal links, code, labs and notebook execution through CI where possible.

---
## 14. Career and Portfolio Outcomes

At the end of the roadmap, aim to produce:
- Model benchmarking and model-selection report.
- Prompt and structured-output framework with evaluation.
- Context/memory design and implementation.
- Enterprise RAG with retrieval and grounding evaluation.
- Secure MCP server and tool gateway.
- Agent orchestration with state, budgets and approvals.
- AI evaluation framework and release gates.
- Threat model and security test suite.
- Observability dashboard and incident postmortem.
- Cost/latency before-and-after optimization report.
- Durable multi-agent system with recovery.
- Coding-agent delivery workflow.
- Capstone architecture, ADRs, runbook and demo.
- Developer and Architect certification study artifacts and mock-exam analysis.

## 15. Sources and Blueprint Authority

The syllabus is a curated engineering curriculum, not an official certification program. Verify every exam objective against the applicable official guide before relying on the coverage map.


### Claude Certification guides (official source links)
- Developer Professional guide (CCDV-P): https://cc.sj-cdn.net/instructor/6nizmqk8tpzpfjvt6qmmav7rh/public/1794947325/Claude_Certified_Developer-Professional_Exam_Guide.pdf
- Architect Professional guide version 1.0 (current through 6 Dec 2026): https://cc.sj-cdn.net/instructor/6nizmqk8tpzpfjvt6qmmav7rh/public/1794946331/Claude_Certified_Architect_-_Professional_Exam_Guide.pdf
- Architect Professional guide version 1.1 (effective 7 Dec 2026): https://cc.sj-cdn.net/instructor/6nizmqk8tpzpfjvt6qmmav7rh/public/1794946420/Claude_Certified_Architect_-_Professional_Exam_Guide_Updated_Dec_7.pdf

### Existing repository used as a completeness comparison
- Existing AI Engineer Roadmap: https://github.com/dip4k/senior-engineer-to-ai-engineer-roadmap/blob/main/AI_ENGINEER_ROADMAP.md
- Existing repository: https://github.com/dip4k/senior-engineer-to-ai-engineer-roadmap

### Additional authoritative starting points (curate and verify during content generation)
- Anthropic documentation: https://docs.anthropic.com/
- Anthropic API docs: https://docs.anthropic.com/en/api/overview
- Claude Code docs: https://docs.anthropic.com/en/docs/claude-code/overview
- MCP specification: https://modelcontextprotocol.io/
- OWASP GenAI Security Project: https://genai.owasp.org/
- NIST AI Risk Management Framework: https://www.nist.gov/itl/ai-risk-management-framework
- OpenTelemetry: https://opentelemetry.io/docs/
- Hugging Face documentation: https://huggingface.co/docs
- LangGraph documentation: https://docs.langchain.com/oss/python/langgraph/overview
- Semantic Kernel documentation: https://learn.microsoft.com/en-us/semantic-kernel/
- Microsoft AI documentation: https://learn.microsoft.com/en-us/azure/ai-services/

**Last blueprint verification date:** 30 November 2026. Recheck exam guide versions, weights, objective wording, features and links before starting certification-specific study or booking an exam.

## V2 source library (starting points; revalidate during content generation)

### Curriculum references
- roadmap.sh AI Engineer: https://roadmap.sh/ai-engineer
- Full Stack Deep Learning: https://fullstackdeeplearning.com/ and https://github.com/fullstackdeep
- Hugging Face Learn: https://huggingface.co/learn and https://huggingface.co/course
- DataTalks.Club LLM Zoomcamp: https://github.com/DataTalksClub/llm-zoomcamp
- NVIDIA Developer learning: https://developer.nvidia.com/learn

### Technical primary sources
- Anthropic docs: https://docs.anthropic.com/
- Claude Code docs: https://code.claude.com/docs/
- Claude API docs: https://platform.claude.com/docs/
- MCP specification: https://modelcontextprotocol.io/
- OWASP Top 10 for LLM Applications: https://owasp.org/www-project-top-10-for-large-language-model-applications/
- NIST AI Risk Management Framework: https://www.nist.gov/itl/ai-risk-management-framework
- Hugging Face docs: https://huggingface.co/docs
- PyTorch tutorials: https://pytorch.org/tutorials/
- Microsoft Azure AI documentation: https://learn.microsoft.com/azure/ai-services/
- OpenTelemetry: https://opentelemetry.io/docs/
- Kubernetes documentation: https://kubernetes.io/docs/ (only where labs need it)

### Claude Code orchestration references (verify current behavior)
- Subagents: https://code.claude.com/docs/en/sub-agents
- Agent teams (experimental; confirm enabled/limitations): https://code.claude.com/docs/en/agent-teams
- Agents overview: https://code.claude.com/docs/en/agents
- Anthropic practical guide: https://claude.com/resources/articles/subagents-in-claude-code
- Skills: https://code.claude.com/docs/en/skills

### Certification source-of-truth
Use Anthropic's official certification pages/guides linked from https://www.anthropic.com/ and confirm titles, exam objectives, blueprint version, eligibility, domain weights, and date at generation time. Never copy exam weights from third-party material as authority. Record source URL, version, date checked, and changes in `CERTIFICATION-PREP/BLUEPRINT-VERSION-LOG.md`.


