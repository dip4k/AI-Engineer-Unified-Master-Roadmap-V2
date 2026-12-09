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
  D2["D2: Payload & Cache\nvalidate_claude_payload()\nTools, System, Messages"]
  D3["D3: Integration\nverify_oauth_audience()\nIdempotentToolExecutor\nselect_retrieval_arch()"]
  D5["D5: Safety & HITL\nredact_pii_pre_inference\nevaluate_hitl_gate()"]
  D4["D4: Release Gate\nevaluate_release_gate()\npass^k & Trace Triage"]
  D6["D6: Honest ADR\nvalidate_adr_\ncompleteness()"]
  D7["D7: CI Runner Policy\nvalidate_ci_policy()\ndontAsk + Allowlist"]

  D1 --> D2 --> D3 --> D5 --> D4 --> D6 --> D7
```

| Domain | Component in `architect_engine.py` | Verified `CCAR-P v1.1` Invariant |
|---|---|---|
| **D1 (`18%`)** | `DeploymentPlan` + `solve_deployment_architecture` | Cloud-boundary residency forces Bedrock/Vertex/Foundry + self-hosted `Agent SDK`; Foundry blocks `Files API`, `Agent Skills`, `PTC`, `Dynamic Filtering`. |
| **D2 (`13%`)** | `validate_claude_payload` | Rejects `budget_tokens` and prefill on `4.7+`/`5.x`, blocks `Citations` + `output_config.format` on the same call, enforces `Tools -> System -> Messages` cache prefix order. |
| **D3 (`21%`)** | `verify_oauth_audience` + `IdempotentToolExecutor` + `select_retrieval_architecture` | Enforces `RFC 8707` audience binding, deterministic `idempotency_key` deduplication, and corpus/SLA retrieval routing. |
| **D4 (`17%`)** | `evaluate_release_gate` | Computes `pass^k` reliability and isolates trace root causes (`retrieval_failure`, `tool_or_subagent_error`, `prompt_failure`, `hallucination`, `model_mismatch`). |
| **D5 (`16%`)** | `redact_pii_pre_inference` + `evaluate_hitl_gate` | Redacts `SSN`s before inference and enforces pre-execution `HITL` strictly on irreversible/high-stakes actions. |
| **D6 (`7%`)** | `validate_adr_completeness` | Rejects `ADR`s that hide residual risk or claim `100%` prompt-only security. |
| **D7 (`8%`)** | `validate_ci_policy` | Blocks `bypassPermissions` on shared `CI` runners and enforces `dontAsk` + explicit allowlists. |

---

## Run Offline Verification (`unittest`)

```powershell
python -m unittest discover -s CERTIFICATION-PREP/anthropic/claude-certified-architect-professional/Capstone -p "test_*.py" -v
```
