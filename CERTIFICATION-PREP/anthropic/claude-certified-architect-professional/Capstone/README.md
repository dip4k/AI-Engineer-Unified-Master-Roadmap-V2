# 🏗️ `CCAR-P` Enterprise Architecture Capstone (`Python 3.12+`)

This runnable capstone integrates all **7 domains** of the active **December 7, 2026 (`v1.1`)** `CCAR-P` blueprint into a single offline-verifiable **Enterprise Claims & Compliance Architecture Engine** ([`architect_engine.py`](./architect_engine.py)).

---

## Architecture Overview

The diagram below illustrates how all seven domain invariants compose end to end inside `architect_engine.py`.

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
  D1["D1: Deployment Surface\nsolve_deployment_\narchitecture()"]
  D2["D2: Payload & Cache\nvalidate_claude_payload()\nCache Simulation"]
  D3["D3: Integration\nverify_oauth_audience()\nIdempotentToolExecutor"]
  D5["D5: Safety & HITL\nredact_pii_pre_inference()\nevaluate_hitl_gate()"]
  D4["D4: Reliability\ncompute_reliability_\nmetrics() (pass^k)"]
  D6["D6: Honest ADR\nvalidate_adr_\ncompleteness()"]
  D7["D7: CI Runner Policy\nvalidate_ci_policy()\ndontAsk + Allowlist"]

  D1 --> D2 --> D3 --> D5 --> D4 --> D6 --> D7
```

| Domain | Component in `architect_engine.py` | Verified `CCAR-P v1.1` Invariant |
|---|---|---|
| **D1 (`18%`)** | `DeploymentConstraints` + `solve_deployment_architecture` | Cloud-boundary residency forces Bedrock/Vertex/Foundry + self-hosted `Agent SDK`; Foundry blocks `Files API`, `Agent Skills`, `PTC`, `Dynamic Filtering`, `response inclusion`, and `cache bypass`. |
| **D2 (`13%`)** | `validate_claude_payload` + `simulate_prompt_cache_economics` | Rejects `budget_tokens` and prefill on `4.7+`/`5.x`, blocks `Citations` + `output_config.format` on the same call, blocks forced `tool_choice` with thinking, and checks prefix order + model cache floor via `dynamic_before_breakpoint`. |
| **D3 (`21%`)** | `verify_oauth_audience` + `IdempotentToolExecutor` | Enforces `RFC 8707` audience binding and deterministic `idempotency_key` deduplication (pair with `select_retrieval_architecture` in `cert_diagnostics.py` for corpus/SLA routing). |
| **D4 (`17%`)** | `compute_reliability_metrics` (via `run_enterprise_audit`) | Computes `pass@k` and `pass^k` reliability across multi-trial runs (pair with `classify_trace_root_cause` in `architecture_sim.py` for trace isolation). |
| **D5 (`16%`)** | `redact_pii_pre_inference` + `evaluate_hitl_gate` | Redacts `SSN`s before inference and enforces pre-execution `HITL` strictly on irreversible/high-stakes actions. |
| **D6 (`7%`)** | `validate_adr_completeness` | Rejects `ADR`s that hide residual risk or claim `100%` prompt-only security. |
| **D7 (`8%`)** | `validate_ci_policy` | Blocks `bypassPermissions` on shared `CI` runners and enforces `dontAsk` + explicit allowlists. |

Orchestrate all seven checks together with `run_enterprise_audit(...)`, which returns an `EnterpriseArchitectureAudit` dataclass, or run `run_capstone_workflow_demo()` for an end-to-end claims triage, `HITL`, and idempotency walkthrough.

---

## Run Offline Verification (`unittest`)

```powershell
python -m unittest discover -s CERTIFICATION-PREP/anthropic/claude-certified-architect-professional/Capstone -p "test_*.py" -v
```
