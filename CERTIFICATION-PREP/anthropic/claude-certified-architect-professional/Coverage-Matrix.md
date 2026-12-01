# CCAR-P Coverage Matrix (`v1.1 · Effective December 7, 2026`)

This matrix maps all **39 named skills** from the active December 7, 2026 `CCAR-P` blueprint to the core curriculum modules (`M00`–`M14`), domain study guides, scenarios, diagnostics, and practice questions. Status values strictly use `Covered`, `Partial`, `Missing`, or `Needs current-version verification`.

---

## Domain 1: Solution Design and Architecture (`18%`)

| Skill | Core Modules | Prep Artifacts | Status |
|---|---|---|---|
| Task Delegation Between Claude and Humans | [M06](../../../06-AGENTS-AND-ORCHESTRATION/README.md), [M08](../../../08-AI-SECURITY-AND-GOVERNANCE/README.md) | [D1 Guide](./Domain-Study-Guides/D1-Solution-Design-and-Architecture.md), [Scenarios S1–S3](./Architecture-Scenarios/Scenarios.md) | `Covered` |
| End-to-End Architecture Evaluation | [M06](../../../06-AGENTS-AND-ORCHESTRATION/README.md), [M09](../../../09-OBSERVABILITY-AND-SRE/README.md), [M11](../../../11-ADVANCED-AGENTS-AND-DURABILITY/README.md) | [D1 Guide](./Domain-Study-Guides/D1-Solution-Design-and-Architecture.md), [Diag D1](./Decision-Tradeoffs/Diagnostics.md) | `Covered` |
| Architectural Pattern Selection | [M05](../../../05-TOOLS-API-AND-MCP/README.md), [M06](../../../06-AGENTS-AND-ORCHESTRATION/README.md), [M11](../../../11-ADVANCED-AGENTS-AND-DURABILITY/README.md) | [D1 Guide](./Domain-Study-Guides/D1-Solution-Design-and-Architecture.md), [Q1–Q5](./Question-Bank/Questions.md) | `Covered` |
| Orchestrator and Subagent Decomposition | [M06](../../../06-AGENTS-AND-ORCHESTRATION/README.md), [M11](../../../11-ADVANCED-AGENTS-AND-DURABILITY/README.md) | [D1 Guide](./Domain-Study-Guides/D1-Solution-Design-and-Architecture.md), [Diag D2](./Decision-Tradeoffs/Diagnostics.md) | `Covered` |
| Value-Based Architectural Decisions | [M10](../../../10-COST-LATENCY-AND-SCALE/README.md) | [D1 Guide](./Domain-Study-Guides/D1-Solution-Design-and-Architecture.md), [Scenarios S2–S3](./Architecture-Scenarios/Scenarios.md) | `Covered` |
| Deployment Surface and Agent Runtime Selection | [M01](../../../01-LLM-FOUNDATIONS/README.md), [M08](../../../08-AI-SECURITY-AND-GOVERNANCE/README.md), [M11](../../../11-ADVANCED-AGENTS-AND-DURABILITY/README.md) | [D1 Guide](./Domain-Study-Guides/D1-Solution-Design-and-Architecture.md), [cert_diagnostics.py](./cert_diagnostics.py) | `Covered` |

---

## Domain 2: Claude Models, Prompting, and Context Engineering (`13%`)

| Skill | Core Modules | Prep Artifacts | Status |
|---|---|---|---|
| Model Tier Selection | [M01](../../../01-LLM-FOUNDATIONS/README.md), [M10](../../../10-COST-LATENCY-AND-SCALE/README.md) | [D2 Guide](./Domain-Study-Guides/D2-Claude-Models-Prompting-and-Context-Engineering.md), [Q6](./Question-Bank/Questions.md) | `Covered` |
| System Prompt Diagnosis and Revision | [M02](../../../02-PROMPT-ENGINEERING/README.md) | [D2 Guide](./Domain-Study-Guides/D2-Claude-Models-Prompting-and-Context-Engineering.md), [Diag D3](./Decision-Tradeoffs/Diagnostics.md) | `Covered` |
| Prompting Technique Selection | [M02](../../../02-PROMPT-ENGINEERING/README.md), [M13](../../../13-MULTIMODAL-AI/README.md) | [D2 Guide](./Domain-Study-Guides/D2-Claude-Models-Prompting-and-Context-Engineering.md), [Q7](./Question-Bank/Questions.md) | `Covered` |
| Context Composition and Token Economics | [M03](../../../03-CONTEXT-ENGINEERING/README.md), [M10](../../../10-COST-LATENCY-AND-SCALE/README.md) | [D2 Guide](./Domain-Study-Guides/D2-Claude-Models-Prompting-and-Context-Engineering.md), [Scenarios S4–S6](./Architecture-Scenarios/Scenarios.md) | `Covered` |
| Cache Breakpoints and Reusable Packaging | [M03](../../../03-CONTEXT-ENGINEERING/README.md), [M10](../../../10-COST-LATENCY-AND-SCALE/README.md) | [D2 Guide](./Domain-Study-Guides/D2-Claude-Models-Prompting-and-Context-Engineering.md), [cert_diagnostics.py](./cert_diagnostics.py) | `Covered` |
| Reasoning Effort and Context Lifecycle | [M01](../../../01-LLM-FOUNDATIONS/README.md), [M03](../../../03-CONTEXT-ENGINEERING/README.md) | [D2 Guide](./Domain-Study-Guides/D2-Claude-Models-Prompting-and-Context-Engineering.md), [Q8–Q9](./Question-Bank/Questions.md) | `Covered` |

---

## Domain 3: Integration (`21%`)

| Skill | Core Modules | Prep Artifacts | Status |
|---|---|---|---|
| Least-Privilege Tool Configuration | [M05](../../../05-TOOLS-API-AND-MCP/README.md), [M08](../../../08-AI-SECURITY-AND-GOVERNANCE/README.md) | [D3 Guide](./Domain-Study-Guides/D3-Integration.md), [Q10](./Question-Bank/Questions.md) | `Covered` |
| Authentication and Authorization Posture | [M05](../../../05-TOOLS-API-AND-MCP/README.md), [M08](../../../08-AI-SECURITY-AND-GOVERNANCE/README.md) | [D3 Guide](./Domain-Study-Guides/D3-Integration.md), [Diag D4](./Decision-Tradeoffs/Diagnostics.md) | `Covered` |
| Relieving the Binding Performance Constraint | [M10](../../../10-COST-LATENCY-AND-SCALE/README.md), [M04](../../../04-RAG-AND-KNOWLEDGE-SYSTEMS/README.md) | [D3 Guide](./Domain-Study-Guides/D3-Integration.md), [Scenarios S7–S9](./Architecture-Scenarios/Scenarios.md) | `Covered` |
| Instrumentation and Monitoring Gaps | [M09](../../../09-OBSERVABILITY-AND-SRE/README.md) | [D3 Guide](./Domain-Study-Guides/D3-Integration.md), [Q11](./Question-Bank/Questions.md) | `Covered` |
| Retrieval Architecture Selection | [M04](../../../04-RAG-AND-KNOWLEDGE-SYSTEMS/README.md) | [D3 Guide](./Domain-Study-Guides/D3-Integration.md), [cert_diagnostics.py](./cert_diagnostics.py) | `Covered` |
| Connection Mechanism Selection | [M05](../../../05-TOOLS-API-AND-MCP/README.md), [M06](../../../06-AGENTS-AND-ORCHESTRATION/README.md) | [D3 Guide](./Domain-Study-Guides/D3-Integration.md), [Q12–Q13](./Question-Bank/Questions.md) | `Covered` |
| Progressive Discovery vs. Monolithic Context Loading | [M03](../../../03-CONTEXT-ENGINEERING/README.md), [M05](../../../05-TOOLS-API-AND-MCP/README.md) | [D3 Guide](./Domain-Study-Guides/D3-Integration.md), [Diag D5](./Decision-Tradeoffs/Diagnostics.md) | `Covered` |
| Production Reliability Controls | [M09](../../../09-OBSERVABILITY-AND-SRE/README.md), [M11](../../../11-ADVANCED-AGENTS-AND-DURABILITY/README.md) | [D3 Guide](./Domain-Study-Guides/D3-Integration.md), [cert_diagnostics.py](./cert_diagnostics.py) | `Covered` |

---

## Domain 4: Evaluation, Testing, and Optimization (`17%`)

| Skill | Core Modules | Prep Artifacts | Status |
|---|---|---|---|
| Evaluation Coverage Gaps | [M07](../../../07-EVALUATION-ENGINEERING/README.md) | [D4 Guide](./Domain-Study-Guides/D4-Evaluation-Testing-and-Optimization.md), [Q16](./Question-Bank/Questions.md) | `Covered` |
| Deriving Evaluations from Business Processes | [M07](../../../07-EVALUATION-ENGINEERING/README.md) | [D4 Guide](./Domain-Study-Guides/D4-Evaluation-Testing-and-Optimization.md), [Scenarios S10–S12](./Architecture-Scenarios/Scenarios.md) | `Covered` |
| LLM-as-Judge Design and Bias | [M07](../../../07-EVALUATION-ENGINEERING/README.md) | [D4 Guide](./Domain-Study-Guides/D4-Evaluation-Testing-and-Optimization.md), [Diag D6](./Decision-Tradeoffs/Diagnostics.md) | `Covered` |
| Experimental Design for Configuration Comparison | [M07](../../../07-EVALUATION-ENGINEERING/README.md), [M14](../../../14-MODEL-ADAPTATION/README.md) | [D4 Guide](./Domain-Study-Guides/D4-Evaluation-Testing-and-Optimization.md), [Q17–Q18](./Question-Bank/Questions.md) | `Covered` |
| Root-Cause Isolation from Logs and Traces | [M09](../../../09-OBSERVABILITY-AND-SRE/README.md), [M07](../../../07-EVALUATION-ENGINEERING/README.md) | [D4 Guide](./Domain-Study-Guides/D4-Evaluation-Testing-and-Optimization.md), [Diag D7](./Decision-Tradeoffs/Diagnostics.md) | `Covered` |
| Cost and Latency Optimization | [M10](../../../10-COST-LATENCY-AND-SCALE/README.md), [M09](../../../09-OBSERVABILITY-AND-SRE/README.md) | [D4 Guide](./Domain-Study-Guides/D4-Evaluation-Testing-and-Optimization.md), [Q19](./Question-Bank/Questions.md) | `Covered` |
| Model Version Migration | [M01](../../../01-LLM-FOUNDATIONS/README.md), [M07](../../../07-EVALUATION-ENGINEERING/README.md) | [D4 Guide](./Domain-Study-Guides/D4-Evaluation-Testing-and-Optimization.md), [Q20](./Question-Bank/Questions.md) | `Covered` |

---

## Domain 5: Governance, Safety, and Risk Management (`16%`)

| Skill | Core Modules | Prep Artifacts | Status |
|---|---|---|---|
| Guardrail Placement | [M08](../../../08-AI-SECURITY-AND-GOVERNANCE/README.md) | [D5 Guide](./Domain-Study-Guides/D5-Governance-Safety-and-Risk-Management.md), [Q21](./Question-Bank/Questions.md) | `Covered` |
| Prompt Injection Surface and Controls | [M08](../../../08-AI-SECURITY-AND-GOVERNANCE/README.md), [M05](../../../05-TOOLS-API-AND-MCP/README.md) | [D5 Guide](./Domain-Study-Guides/D5-Governance-Safety-and-Risk-Management.md), [Diag D8](./Decision-Tradeoffs/Diagnostics.md) | `Covered` |
| Risk Assessment and Ranking | [M08](../../../08-AI-SECURITY-AND-GOVERNANCE/README.md) | [D5 Guide](./Domain-Study-Guides/D5-Governance-Safety-and-Risk-Management.md), [Scenarios S13–S15](./Architecture-Scenarios/Scenarios.md) | `Covered` |
| Human-in-the-Loop Checkpoints | [M06](../../../06-AGENTS-AND-ORCHESTRATION/README.md), [M08](../../../08-AI-SECURITY-AND-GOVERNANCE/README.md) | [D5 Guide](./Domain-Study-Guides/D5-Governance-Safety-and-Risk-Management.md), [cert_diagnostics.py](./cert_diagnostics.py) | `Covered` |
| Architectural Controls for Compliance Obligations | [M08](../../../08-AI-SECURITY-AND-GOVERNANCE/README.md), [M09](../../../09-OBSERVABILITY-AND-SRE/README.md) | [D5 Guide](./Domain-Study-Guides/D5-Governance-Safety-and-Risk-Management.md), [Q22–Q24](./Question-Bank/Questions.md) | `Covered` |
| Bias Source Identification and Mitigation | [M07](../../../07-EVALUATION-ENGINEERING/README.md), [M08](../../../08-AI-SECURITY-AND-GOVERNANCE/README.md) | [D5 Guide](./Domain-Study-Guides/D5-Governance-Safety-and-Risk-Management.md), [Q25](./Question-Bank/Questions.md) | `Covered` |

---

## Domain 6: Stakeholder Communication and Lifecycle Management (`7%`)

| Skill | Core Modules | Prep Artifacts | Status |
|---|---|---|---|
| Unsupportable Commitments in Requirements and SLAs | [M00](../../../00-LEARNING-GUIDE/Prerequisite-Bridge/README.md), [M10](../../../10-COST-LATENCY-AND-SCALE/README.md) | [D6 Guide](./Domain-Study-Guides/D6-Stakeholder-Communication-and-Lifecycle-Management.md), [Scenarios S16–S18](./Architecture-Scenarios/Scenarios.md) | `Covered` |
| Architecture Decision Records | [M00](../../../00-LEARNING-GUIDE/Prerequisite-Bridge/README.md), [M08](../../../08-AI-SECURITY-AND-GOVERNANCE/README.md) | [D6 Guide](./Domain-Study-Guides/D6-Stakeholder-Communication-and-Lifecycle-Management.md), [Diag D9](./Decision-Tradeoffs/Diagnostics.md) | `Covered` |
| Operational Handoff Completeness | [M09](../../../09-OBSERVABILITY-AND-SRE/README.md) | [D6 Guide](./Domain-Study-Guides/D6-Stakeholder-Communication-and-Lifecycle-Management.md), [Q26–Q27](./Question-Bank/Questions.md) | `Covered` |

---

## Domain 7: Developer Productivity and Operational Enablement (`8%`)

| Skill | Core Modules | Prep Artifacts | Status |
|---|---|---|---|
| Packaging and Distributing Claude Code Workflows | [M12](../../../12-CODING-AGENTS-AND-AI-SDLC/README.md) | [D7 Guide](./Domain-Study-Guides/D7-Developer-Productivity-and-Enablement.md), [Scenarios S19–S21](./Architecture-Scenarios/Scenarios.md) | `Covered` |
| Agent SDK and Claude Code Configuration | [M12](../../../12-CODING-AGENTS-AND-AI-SDLC/README.md), [M05](../../../05-TOOLS-API-AND-MCP/README.md) | [D7 Guide](./Domain-Study-Guides/D7-Developer-Productivity-and-Enablement.md), [Diag D10](./Decision-Tradeoffs/Diagnostics.md) | `Covered` |
| Accountability for AI-Generated Code | [M12](../../../12-CODING-AGENTS-AND-AI-SDLC/README.md), [M08](../../../08-AI-SECURITY-AND-GOVERNANCE/README.md) | [D7 Guide](./Domain-Study-Guides/D7-Developer-Productivity-and-Enablement.md), [Q28–Q30](./Question-Bank/Questions.md) | `Covered` |
