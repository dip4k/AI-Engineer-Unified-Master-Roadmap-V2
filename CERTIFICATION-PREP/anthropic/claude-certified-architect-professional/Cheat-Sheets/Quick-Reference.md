# CCAR-P Architect Quick-Reference Cheat Sheet

---

## 1. Deployment Surface Parity Matrix

| Capability / Constraint | Anthropic API | Amazon Bedrock | Google Vertex AI | Microsoft Foundry |
|---|---|---|---|---|
| **Processing Residency in Customer Cloud** | No (`ZDR` = retention only) | Yes (AWS region) | Yes (GCP region) | Yes (Azure region) |
| **Feature Velocity** | Day-one GA/Beta | Marketplace lag | Marketplace lag | Marketplace lag |
| **Claude Managed Agents** | **Supported** | **Unavailable** | **Unavailable** | **Unavailable** |
| **Dynamic Filtering** | Supported | Supported (where rolled out) | Supported (where rolled out) | **HTTP `400` Excluded** |
| **Agent Skills** | Supported | Supported (where rolled out) | Supported (where rolled out) | **HTTP `400` Excluded** |
| **Programmatic Tool Calling (`PTC`)** | Supported | Supported (where rolled out) | Supported (where rolled out) | **HTTP `400` Excluded** |
| **Files API** | Supported | N/A (use S3) | N/A (use GCS) | **HTTP `400` Excluded** |
| **Session State & Loop Hosting** | Managed or Self-Hosted | Self-Hosted (`Agent SDK` / loop) | Self-Hosted (`Agent SDK` / loop) | Self-Hosted (`Agent SDK` / loop) |

---

## 2. Retrieval Architecture Matrix

| Dimension | Full-Corpus Context | Pre-Built RAG Pipeline | Agentic Search with Tools |
|---|---|---|---|
| **Best Corpus Size** | Fits `<= 60%` of context window | `1M+` tokens / enterprise knowledge base | Dynamic repos, live APIs, multi-hop |
| **Update Frequency** | Static / infrequent | Periodic indexing (daily/hourly) | Real-time / continuously mutating |
| **Latency Profile** | Low-to-moderate (with prompt caching) | **Lowest predictable `p95`** | Highest (multi-turn tool loops) |
| **Must-Have Config** | Static corpus before cache breakpoint | **Contextual Retrieval** + hybrid + abstention | `max_steps` cap + partial-evidence fallback |

---

## 3. HITL Reversibility Gate Matrix

| Action Category | Example | Gate Placement | Why |
|---|---|---|---|
| **Read-Only** | Lookup account, read ticket | **No gate** | Zero side effects; gating wastes human time |
| **Reversible + Auditable** | Update contact address | **No pre-gate; audit log** | Can be rolled back cleanly from audit trail |
| **Constrainable Output** | Send confirmation email | **Deterministic code constraint** | Restrict recipient to on-file address in code |
| **Irreversible / High Stakes** | Immediate billing charge, delete prod data | **Pre-execution HITL gate** | Cannot be undone; never rely on confidence score |

---

## 4. Exact Model, Cache & SDK Rules

- **Cache Token Minimum Floors:** `512` (compaction floor), `1,024` (`Sonnet 4.5`/`4.6`, `Opus 4.5`), `2,048` (`Haiku 4.5`), `4,096` (`Opus 4.6`). Always place static system prompts, tools, and Skills *before* dynamic user input.
- **Claude `4.7+` / `5.x` Thinking:** Use `thinking={"type": "adaptive"}` + `output_config={"effort": ...}`; `budget_tokens` returns `400`.
- **Assistant Prefill:** Returns `400` on `4.6+`; use `output_config={"format": ...}` or `.parse()`.
- **Structured Outputs + Citations:** Incompatible on the same request.
- **Compaction:** `compact-2026-01-12` (threshold) vs. `compact-2026-09-04` (on-demand).
- **MCP Python (`mcp>=2.0.0`):** `MCPServer` (`from mcp.server import MCPServer`) and `streamable_http_client`.
- **Claude Code CI Permission Mode:** Use `dontAsk` with explicit allowlists; reserve `bypassPermissions` strictly for isolated ephemeral sandboxes.

---

## 5. Five High-Frequency Exam Traps

1. **ZDR != Residency:** Zero-Data Retention never satisfies a cloud-boundary processing residency requirement.
2. **Timeouts != Idempotency:** Raising timeouts or prompting Claude to "check first" never stops duplicate side effects on client retries—use **idempotency keys**.
3. **Single-Trial Eval:** One run per test case cannot separate config effect from stochastic variance—use multiple paired trials.
4. **Confidence-Gated HITL:** Model self-reported confidence is never a valid gate for irreversible actions.
5. **Silent Subagent Swallowing:** Always propagate typed failure states and circuit-breaker signals to the orchestrator.
