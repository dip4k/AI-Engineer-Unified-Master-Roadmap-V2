# CCAR-P Architect Error Notebook

Use this notebook to log every missed question or flawed architectural assumption during practice. Recording *why* a distractor sounded tempting is the fastest way to break habitual exam traps.

---

## 1. Mistake-Tracking Template

| Date | Source (`Q#` / `Mock#` / `Diag#`) | Domain | Missed Concept | Why My Pick Failed | Binding Architectural Rule |
|---|---|---|---|---|---|
| `YYYY-MM-DD` | `Mock-1 Q12` | `D3` | `Example: Idempotency` | `Assumed longer timeout prevents retries` | `Always attach deterministic idempotency keys to side-effecting tools behind retry wrappers.` |

---

## 2. Seven High-Yield Pre-Populated Architect Traps

| Trap ID | Domain | Common Wrong Instinct | Correct Architect Decision | Remediation Section |
|---|---|---|---|---|
| **TRAP-01** | `D1` | "Use Anthropic API with Zero-Data Retention (`ZDR`) to satisfy a cloud-boundary data-residency requirement." | **ZDR governs retention duration, not processing location.** If inputs cannot leave an AWS, GCP, or Azure boundary, you must use Amazon Bedrock, Google Vertex AI, or Microsoft Foundry—and accept marketplace feature lag plus self-hosted runtime ownership. | [D1 §4.6 Deployment Surface & Runtime](./Domain-Study-Guides/D1-Solution-Design-and-Architecture.md#46-deployment-surface-and-agent-runtime-selection) |
| **TRAP-02** | `D1` | "Deploy Claude Managed Agents on Bedrock or Microsoft Foundry for enterprise compliance." | **Claude Managed Agents is available only on the first-party Anthropic API.** Cloud marketplace deployments require self-hosting the Agent SDK, Messages API loop, or headless Claude Code. | [D1 §4.6 Deployment Surface & Runtime](./Domain-Study-Guides/D1-Solution-Design-and-Architecture.md#46-deployment-surface-and-agent-runtime-selection) |
| **TRAP-03** | `D2` | "Place dynamic user variables at the top of the system prompt and static instructions below." | **Prompt caching matches prefixes strictly from token 0.** Dynamic content before static content invalidates the entire cache prefix. Always place static instructions, tools, and Skills *before* dynamic user/turn data, and verify model-tier cache floors: `haiku-4-5`/`opus-4-5` = `4,096`, `opus-4-7` = `2,048`, `sonnet-4-6`/`sonnet-4-8` = `1,024`, and `5.2`/`5.5` = `512` tokens. | [D2 §4.5 Cache Breakpoints & Packaging](./Domain-Study-Guides/D2-Claude-Models-Prompting-and-Context-Engineering.md#45-cache-breakpoints-and-reusable-packaging) |
| **TRAP-04** | `D3` | "Increase client timeouts or add a system prompt instruction to prevent duplicate payments during 429 retries." | **Timeouts and prompts do not stop client-wrapper replay.** When a tool executes before the client receives a response, exponential-backoff retries replay the side effect. Use deterministic **idempotency keys** on the tool endpoint. | [D3 §4.8 Production Reliability Controls](./Domain-Study-Guides/D3-Integration.md#48-production-reliability-controls) |
| **TRAP-05** | `D4` | "Run a single trial per test case when comparing two prompt or model configs." | **Single-trial comparisons confuse run-to-run variance with real configuration improvement.** Allocate multiple trials per case (`pass@k` or paired variance-aware trials) within your cost budget before declaring a winner. | [D4 §4.4 Experimental Design](./Domain-Study-Guides/D4-Evaluation-Testing-and-Optimization.md#44-experimental-design-for-configuration-comparison) |
| **TRAP-06** | `D5` | "Gate every tool call—or gate only on model self-reported confidence—to make an agent safe." | **Gate strictly by reversibility and stakes.** Pre-execution human approval belongs only on irreversible/high-stakes actions (such as billing charges). Read-only calls need no gate, reversible updates rely on audit logs, and deterministic code constraints (such as restricting email recipients) beat manual review. | [D5 §4.4 Human-in-the-Loop Checkpoints](./Domain-Study-Guides/D5-Governance-Safety-and-Risk-Management.md#44-human-in-the-loop-hitl-checkpoints) |
| **TRAP-07** | `D7` | "Share `.claude/` workflows across teams via copy-pasted instructions using `bypassPermissions` in CI." | **Package workflows as versioned plugins with centrally enforced managed settings.** Never use `bypassPermissions` as a default for unattended org-wide CI; scope permissions (`acceptEdits`, `plan`, `dontAsk`) and enforce human code-ownership controls in Pull Request (`PR`) review. | [D7 §4.1 Packaging](./Domain-Study-Guides/D7-Developer-Productivity-and-Enablement.md#41-packaging-and-distributing-claude-code-workflows) · [D7 §4.2 Agent SDK Config](./Domain-Study-Guides/D7-Developer-Productivity-and-Enablement.md#42-agent-sdk-and-claude-code-configuration) |
