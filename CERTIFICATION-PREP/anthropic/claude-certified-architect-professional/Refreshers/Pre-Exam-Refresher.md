# CCAR-P Pre-Exam Rapid Refresher (15–30 Minutes)

Read this sheet the night before or morning of your `CCAR-P` exam. It compresses the highest-weight decisions across all 7 domains (`v1.1 · Effective December 7, 2026`).

---

## 1. The 60-Second Architect Mindset

Every `CCAR-P` scenario question has **one binding constraint** and **two or three plausible-sounding distractors** that either:
- Pretend you can satisfy conflicting constraints with zero trade-offs (always reject "no trade-off required" options),
- Solve an infrastructure/code problem (retries, auth, PII, irreversible gates) with a **system prompt instruction** instead of a deterministic control, or
- Apply a heavy-handed fix (gating every tool call, upgrading to Opus, monolithic context loading) that breaks the latency or cost SLA.

---

## 2. Domain-by-Domain Rapid Flashcards

| Domain (Weight) | Question Prompt | Instant Architect Answer |
|---|---|---|
| **D1 (18%)** | Cloud-boundary residency vs. day-one features & Managed Agents? | Residency is binding -> **Bedrock / Vertex / Foundry**; accept feature lag + self-hosted `Agent SDK` / loop. |
| **D1 (18%)** | Microsoft Foundry returns `400` on which features? | `Dynamic Filtering`, `Agent Skills`, `Programmatic Tool Calling`, and `Files API` (plus no Managed Agents). |
| **D2 (13%)** | Prompt cache hit rate is `0%` despite `cache_control`? | Dynamic tokens appeared *before* static tokens, or prefix is below the model floor (`512`/`1,024`/`2,048`/`4,096`). |
| **D2 (13%)** | `4.7+`/`5.x` returns `400` on `budget_tokens` or prefill? | Use `thinking={"type": "adaptive"}` + `output_config={"effort": ...}` and `output_config={"format": ...}`. |
| **D3 (21%)** | Client retries after timeout cause duplicate payments? | Attach deterministic **idempotency keys** on the side-effecting tool endpoint. |
| **D3 (21%)** | `4M` docs, `< 2 s` SLA, daily updates? | **Pre-Built Hybrid RAG + Contextual Retrieval** + abstention fallback. |
| **D3 (21%)** | `65` tools bloating every turn's input tokens? | **Progressive Discovery** + least-privilege tool scoping per subagent. |
| **D4 (17%)** | Pairwise LLM-as-judge disagrees with human SMEs? | Randomize A/B order (**position**), use length-neutral rubric (**verbosity**), pin & calibrate (**drift** / **self-preference**). |
| **D4 (17%)** | Comparing Config A vs. Config B reliably within budget? | Paired multi-trial runs (`pass@k` / variance-aware trials per case), not 1 trial per case. |
| **D5 (16%)** | 6-step workflow with 1 irreversible billing step is too slow? | Pre-execution HITL gate **only** on the billing step; deterministic constraint on email; audit log on reversible edit. |
| **D5 (16%)** | Indirect prompt injection from RAG docs / MCP responses? | Delimit untrusted data + least-privilege tools + deterministic parameter validation + output sanitization. |
| **D6 (7%)** | Draft SLA promises "100% accuracy at 300 ms" or ADR hides risk? | Flag unsupportable commitment; revise `ADR` to state binding constraints, trade-offs, and residual risk explicitly. |
| **D7 (8%)** | Rolling out Claude Code org-wide + unattended CI? | **Versioned plugin + marketplace** for workflows; **managed settings** for security; **`dontAsk`** (not `bypassPermissions`) in CI + human PR ownership. |

---

## 3. Exam-Day Pacing Plan (`70` Items / `120` Minutes)

- **Target pace:** `1.6` minutes per item (`~22` items every `35` minutes), leaving `~10` minutes at the end to review flagged items.
- **Unscored items:** `10` of `70` items are unscored and unmarked—treat every item equally and never leave any question blank.
- **Multi-select check:** Each item states how many responses to select; verify your selection count before clicking Next.
