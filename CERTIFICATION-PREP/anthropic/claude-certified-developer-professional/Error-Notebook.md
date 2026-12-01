# `CCDV-P` Error Notebook

Use this notebook to turn every missed practice item, diagnostic bug, or production near-miss into a permanent mental rule. Never log only "I picked B instead of C"—always record **why the distractor tempted you** and **what deterministic signal separates the right answer**.

---

## 1. Mistake-Tracking Template

Copy a new row for every missed item in [Questions.md](./Question-Bank/Questions.md) or [Mock-Exam-1.md](./Mock-Exams/Mock-Exam-1.md):

| Date | Item ID / Domain | My Choice | Correct Choice | Trap That Fooled Me | Deterministic Decision Rule | Re-Test Status |
|---|---|---|---|---|---|---|
| `YYYY-MM-DD` | `Qxx (Dx)` | `X` | `Y` | `<e.g., Confused 429 spend-cap with rate-limit>` | `<e.g., Check error_code == enforced_spend_limit_reached before retrying>` | `Pending / Cleared` |

---

## 2. Eight Pre-Populated High-Yield `CCDV-P` Traps

| # | Domain | Common Wrong Instinct | Correct Professional Engineering Rule | Where Verified |
|---|---|---|---|---|
| **1** | **D2 / D4** | Retry all failed Claude requests with wider exponential backoff and a fallback model. | **Branch on the stop condition:** back off and retry `429`/`529` rate limits, trip a circuit breaker on `enforced_spend_limit_reached`, raise `max_tokens` or chunk on `stop_reason="max_tokens"`, and route `stop_reason="refusal"` to a safety-handling path. | [cert_diagnostics.py](./cert_diagnostics.py) (`classify_stop_condition`), Official PDF Sample 1 |
| **2** | **D5** | Switch an uncalibrated pairwise LLM-as-judge to absolute scoring or a larger model immediately so CI/CD gates keep moving. | **Randomize/swap candidate order, re-measure Cohen's kappa against human labels, and withhold gating authority** until inter-rater agreement and position symmetry meet thresholds. | [cert_diagnostics.py](./cert_diagnostics.py) (`audit_judge_calibration`), Official PDF Sample 2 |
| **3** | **D7** | Strengthen the system prompt to tell the agent to ignore prompt injections inside customer tickets. | **Enforce deterministic controls outside the model:** when private data + untrusted input + external communication coexist (the exfiltration triad), require recipient allowlisting, human approval gates, and least-privilege tenant scoping. | [cert_diagnostics.py](./cert_diagnostics.py) (`evaluate_exfiltration_guardrail`), Official PDF Sample 3 |
| **4** | **D3** | Install `opentelemetry-instrumentation-genai-anthropic` on top of `anthropic>=2.14.0` without checking built-in tracing, and log full prompts for debugging under `ZDR`. | `anthropic>=2.0` ships **built-in OTel tracing by default**—stacking contrib instrumentation emits duplicate spans. Under `ZDR`, keep OTel GenAI `v0.1.0` `NO_CONTENT` capture mode so prompt/completion bodies never leave the boundary. | [cert_diagnostics.py](./cert_diagnostics.py) (`detect_duplicate_otel_spans`), `SESSION-HANDOFF.md` §3 |
| **5** | **D1** | Combine `compact-2026-01-12` (threshold compaction) with `context-management-2025-06-27` (`clear_tool_uses_20250919`), or mutate the system prompt mid-conversation. | Threshold compaction (`compact-2026-01-12`) and context editing cannot be combined on the same request; use `compact-2026-09-04` for on-demand compaction. Keep static prefixes (`Tools -> System -> Messages`) immutable and inject mid-session deltas as new user/tool turns to preserve prompt-cache hits. | [D1 Guide](./Domain-Study-Guides/D1-Advanced-Agent-Architecture.md), [M03](../../../03-CONTEXT-ENGINEERING/README.md) |
| **6** | **D1 / D2** | Assume first-party Anthropic API features (`dynamic filtering`, `Agent Skills`, `Files API`, `Claude Managed Agents`, `budget_tokens`) work identically on Bedrock, Vertex AI, and Microsoft Foundry. | **Never assume cloud parity.** `4.7+`/`5.x` reject `budget_tokens` (`400`; use `thinking={"type": "adaptive"}` + `output_config={"effort": ...}`); `4.6+` reject assistant prefill (`400`); Microsoft Foundry rejects dynamic filtering, Agent Skills, programmatic tool calling, and Files API (`400`); Managed Agents is unavailable on Bedrock/Vertex/Foundry. | [D2 Guide](./Domain-Study-Guides/D2-Production-Integration-Reliability.md), `SESSION-HANDOFF.md` §3 |
| **7** | **D6** | Optimize only total latency or route every request to Opus, forgetting prompt-caching minimum token tiers and Haiku 5.5's `>100K` cliff. | Distinguish **Time-to-First-Token (`TTFT`)** (streaming, cache read, effort level) from **total latency** (output length, parallel tool execution). Respect the 4 exact cache minimums (`512` / `1,024` / `2,048` / `4,096` tokens) and Haiku 5.5's `<=100K` vs `>100K` pricing tier cliff. | [D6 Guide](./Domain-Study-Guides/D6-Cost-Latency-Optimization.md), [M10](../../../10-COST-LATENCY-AND-SCALE/README.md) |
| **8** | **D8** | Enable AI code review as a hard merge gate on day one, or run parallel coding agents in a single shared working directory. | Run each parallel coding agent in an **isolated git worktree**, check for cross-worktree file overlaps before merge, and deploy AI code review in **shadow mode** first—calibrating precision/recall against human reviewers before granting merge-gating authority. | [cert_diagnostics.py](./cert_diagnostics.py) (`evaluate_worktree_merge_gate`), [D8 Guide](./Domain-Study-Guides/D8-Agent-Fleet-Operations.md) |
