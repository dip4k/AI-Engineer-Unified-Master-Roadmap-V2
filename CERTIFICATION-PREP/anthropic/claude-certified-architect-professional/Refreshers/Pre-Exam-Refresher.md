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
| **D1 (18%)** | Cloud-boundary residency vs. day-one features & Managed Agents? | Cloud residency is the binding constraint, so choose **Amazon Bedrock, Google Vertex AI, or Microsoft Foundry**, and accept marketplace feature lag alongside a self-hosted `Agent SDK` or custom loop. |
| **D1 (18%)** | Microsoft Foundry returns `400` on which features? | Microsoft Foundry returns `400` on `Dynamic Filtering`, `Agent Skills`, `Programmatic Tool Calling`, and `Files API`, and it does not support `Claude Managed Agents`. |
| **D2 (13%)** | Prompt cache hit rate is `0%` despite `cache_control`? | Dynamic tokens appeared *before* static tokens, or the prefix is below the model floor (`512`, `1,024`, `2,048`, or `4,096` tokens). |
| **D2 (13%)** | `4.7+`/`5.x` returns `400` on `budget_tokens` or prefill? | Use `thinking={"type": "adaptive"}` with `output_config={"effort": ...}` for reasoning, and use `output_config={"format": ...}` for structured outputs. |
| **D3 (21%)** | Client retries after timeout cause duplicate payments? | Attach deterministic **idempotency keys** on the side-effecting tool endpoint. |
| **D3 (21%)** | `4M` docs, `< 2 s` SLA, daily updates? | Use **Pre-Built Hybrid RAG with Contextual Retrieval** and an explicit abstention fallback. |
| **D3 (21%)** | `65` tools bloating every turn's input tokens? | Apply **Progressive Discovery** and least-privilege tool scoping per subagent. |
| **D4 (17%)** | Pairwise LLM-as-judge disagrees with human SMEs? | Randomize A/B order for position bias, use length-neutral rubrics for verbosity bias, and pin and calibrate the judge for drift and self-preference. |
| **D4 (17%)** | Comparing Config A vs. Config B reliably within budget? | Run paired multi-trial evaluations (`pass@k` or variance-aware trials per case) rather than a single trial per case. |
| **D5 (16%)** | 6-step workflow with 1 irreversible billing step is too slow? | Place a pre-execution `HITL` gate **only** on the billing step, enforce a deterministic code constraint on the email step, and record an audit log for the reversible edit. |
| **D5 (16%)** | Indirect prompt injection from RAG docs / MCP responses? | Delimit untrusted data, enforce least-privilege tools, validate parameters deterministically, and sanitize outputs. |
| **D6 (7%)** | Draft SLA promises "100% accuracy at 300 ms" or ADR hides risk? | Flag the unsupportable commitment and revise the `ADR` to state binding constraints, trade-offs, and residual risk explicitly. |
| **D7 (8%)** | Rolling out Claude Code org-wide + unattended CI? | Distribute workflows via **versioned plugins in a private marketplace**, lock security via **managed settings**, run CI with **`dontAsk`** (never `bypassPermissions`), and require human `PR` ownership. |

---

## 3. Exam-Day Pacing Plan (`70` Items / `120` Minutes)

- **Target pace:** `1.6` minutes per item (`~22` items every `35` minutes), leaving `~10` minutes at the end to review flagged items.
- **Unscored items:** `10` of `70` items are unscored and unmarked—treat every item equally and never leave any question blank.
- **Multi-select check:** Each item states how many responses to select; verify your selection count before clicking Next.

### Domain-Weight Pacing & Triage Cues

The top four domains (**D3**, **D1**, **D4**, **D5**) account for **`72%`** of your scored exam. Use the table below to avoid over-investing time on low-weight edge cases while protecting accuracy on high-weight architecture and integration items:

| Priority | Domain | Exam Weight | Approx. Scored Items (of 60) | Pacing & Triage Cue |
|---|---|---|---|---|
| **1** | **D3: Integration** | **`21%`** | `12–13` | Largest domain—read tool, auth (`RFC 8707`), retrieval, and retry/idempotency constraints carefully before eliminating options. |
| **2** | **D1: Solution Design & Architecture** | **`18%`** | `11` | Identify the single binding constraint (residency vs. features, orchestrator vs. subagent) and reject "zero trade-off" distractors. |
| **3** | **D4: Evaluation, Testing & Optimization** | **`17%`** | `10` | Distinguish retrieval failure from generation failure in traces, and spot judge bias or single-trial variance traps. |
| **4** | **D5: Governance, Safety & Risk** | **`16%`** | `9–10` | Match controls to reversibility and exposure; reject prompt-only security fixes. |
| **5** | **D2: Claude Models, Prompting & Context** | **`13%`** | `8` | Check cache prefix order and model-tier floors (`512`/`1,024`/`2,048`/`4,096`), adaptive thinking `effort`, and structured outputs. |
| **6** | **D7: Developer Productivity & Enablement** | **`8%`** | `5` | Default to versioned plugins + managed settings + `dontAsk` (never `bypassPermissions`) + human `PR` ownership. |
| **7** | **D6: Stakeholder Communication & Lifecycle** | **`7%`** | `4` | Flag unsupportable `SLA` guarantees and require honest residual-risk documentation in `ADR`s; do not burn `>2.5` minutes on a single item. |

---

## 4. Five Pre-Exam Teach-Back Prompts

Before sitting the exam, explain each prompt out loud in 60 seconds without looking at your notes, then verify against the self-check cues below:

1. **Residency vs. Zero-Data Retention (`D1`):** Explain why enabling Zero-Data Retention (`ZDR`) on the first-party Anthropic API does *not* satisfy a cloud-boundary data-residency mandate, and what runtime/feature trade-offs you accept when moving to Amazon Bedrock, Google Vertex AI, or Microsoft Foundry.
2. **Prompt Cache Floors & Prefix Ordering (`D2`):** Explain why placing dynamic user metadata above static system instructions drops cache hit rates to `0%`, and state the minimum cacheable prefix floors across `5.2`/`5.5`, `sonnet-4-6`/`4-8`, `opus-4-7`, and `haiku-4-5`/`opus-4-5`.
3. **Idempotency & Progressive Discovery (`D3`):** Explain why increasing client timeouts or adding system-prompt warnings fails to stop duplicate charges on `429`/timeout retries, and contrast Progressive Discovery against monolithic tool loading.
4. **Calibrated Judges & Reversibility-Based HITL (`D4` & `D5`):** Explain how position bias, verbosity bias, judge drift, and self-preference distort pairwise evaluations, and why Human-in-the-Loop (`HITL`) gates belong strictly on irreversible/high-stakes actions rather than every tool call or model confidence scores.
5. **Unsupportable SLAs & Org-Wide Claude Code Rollout (`D6` & `D7`):** Explain how to push back on an unsupportable `99.99%` accuracy `SLA` in an `ADR`, and why org-wide Claude Code standardization requires versioned plugins, managed settings, and `dontAsk` instead of copy-pasted `.claude/` folders and `bypassPermissions`.

<details>
<summary>Self-Check Cues (Verify After Speaking Out Loud)</summary>

- **Prompt 1:** `ZDR` governs retention duration (`0`), not processing geography/cloud boundary. `Google Vertex AI` and `Microsoft Foundry` have no `Claude Managed Agents` (self-host `Agent SDK` / loop; Bedrock offers Managed Agents in public preview only), and `Foundry` returns HTTP `400` on `Dynamic Filtering`, `Agent Skills`, `Programmatic Tool Calling`, and `Files API`.
- **Prompt 2:** Prefix matching starts at token `0`, so any early dynamic token invalidates the entire tail. Minimum cacheable prefix floors are `512` tokens for `5.2`/`5.5` models, `1,024` tokens for `sonnet-4-6`/`4-8`, `2,048` tokens for `opus-4-7`, and `4,096` tokens for `haiku-4-5`/`opus-4-5`.
- **Prompt 3:** Retries replay side effects executed before the client saw a response, so only deterministic **idempotency keys** on the endpoint prevent duplicates. Progressive Discovery loads a compact index first and fetches full schemas or Skills on demand, cutting input tokens and `TTFT`.
- **Prompt 4:** Fix judges by randomizing `A`/`B` order, using length-neutral rubrics, pinning models, and calibrating Cohen's kappa against human `SME`s alongside deterministic assertions for compliance. Gate `HITL` strictly by reversibility: read-only actions need no gate, reversible actions need an audit log, and irreversible or high-stakes actions require a pre-execution `HITL` gate.
- **Prompt 5:** Replace unsupportable `SLA`s with measurable engineering targets (retrieval recall, abstention rate, tiered latency) and document residual risk in the `ADR`. Distribute workflows via **versioned plugins**, lock permissions via **managed settings**, use **`dontAsk`** in unattended `CI`, and enforce human `PR` code ownership.

</details>
