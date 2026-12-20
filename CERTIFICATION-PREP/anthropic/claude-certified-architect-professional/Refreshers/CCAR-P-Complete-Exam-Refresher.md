# 📚 `CCAR-P` Complete Exam Refresher (`v1.1 · Effective December 7, 2026`)

Use this complete refresher for your final review pass. Every rule below reflects the active **December 7, 2026** `70`-item `CCAR-P` blueprint (`18% / 13% / 21% / 17% / 16% / 7% / 8%`), written in plain, direct English so you can recall the reasoning—not just memorize flags.

---

## How Every Exam Scenario Fits Together

Every `CCAR-P` question tests whether you can spot the **one hard rule that cannot bend** first, and then build the simplest sound design around it.

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    B["1. Hard Rule First\n(Residency, Speed, Risk)"] --> S["2. Where Claude Runs\n(Cloud vs. Anthropic API)"]
    S --> P["3. Pattern & Context\n(Simple Flow & Caching)"]
    P --> I["4. Search & Tools\n(Scoped, Authed, Safe)"]
    I --> G["5. Safety & Approvals\n(Code Rules + HITL)"]
    G --> E["6. Testing, Traces & ADR\n(Evals + Honest Risks)"]
```

---

## Domain 1: Solution Design and Architecture (`18%` · ~11 Scored Items)

In plain terms, Domain 1 asks: **Where should Claude run, how much freedom should it have, and where will the design break first?**

| Skill | Plain-English Rule | Common Exam Trap to Reject |
|---|---|---|
| **Task Delegation (`D1.1`)** | Let Claude read, summarize, and draft. Keep humans in charge of actions that cannot be undone (like wiring money or signing binding contracts). | Writing *"ask the user before wiring money"* in a system prompt instead of enforcing the pause in application code. |
| **End-to-End Evaluation (`D1.2`)** | Follow a request from start to finish under peak traffic to see what breaks first (often uncached token limits, a single-process tool server, or missing per-user permissions). | Scaling web servers when the real bottleneck is an uncached 80K-token prompt or a single-threaded local tool server. |
| **Pattern Selection (`D1.3`)** | Use the simplest pattern that works: start with one augmented model call, use a fixed code workflow when steps are predictable, and use an open-ended agent only when the next step cannot be known upfront. | Building a multi-agent swarm for a predictable 4-step document pipeline. |
| **Orchestrator & Subagents (`D1.4`)** | Think of a project manager handing a clean brief to each specialist: use a flat hub-and-spoke layout where subagents start with empty memory (`[]`). Keep `ThinkingBlock` signatures intact and echo `stop_reason == "pause_turn"` unchanged. | Letting subagents spawn nested sub-subagents, or blaming a worker when the coordinator's final merge step drops a topic. |
| **Value-Based Decisions (`D1.5`)** | Pick the design that hits the customer's speed and cost limits while delivering real business value (efficiency, transformation, productivity). | Running `Opus 5.5` on 100% of simple routing requests when it blows the cost ceiling and response-time target. |
| **Deployment Surface & Runtime (`D1.6`)** | If data must stay inside AWS, Google Cloud, or Azure, you must use **Bedrock**, **Vertex AI**, or **Microsoft Foundry**—accepting feature lag and running your own `Agent SDK` loop. `Claude Managed Agents` is GA on the Anthropic API, in public preview on Bedrock, and unavailable on Vertex AI and Foundry. | Choosing Zero-Data Retention (`ZDR`) on the Anthropic API for cloud residency, or proposing `Agent Skills`, `Dynamic Filtering`, `Programmatic Tool Calling`, or `Files API` on Microsoft Foundry (all return HTTP `400`). |

---

## Domain 2: Claude Models, Prompting, and Context Engineering (`13%` · ~8 Scored Items)

In plain terms, Domain 2 asks: **Which Claude model fits the job, how do you get reliable JSON without hacks, and how do you keep prompt caching working?**

| Topic | Plain-English Rule | Exact Platform Detail to Remember |
|---|---|---|
| **Model Tier Selection (`D2.1`)** | Use Haiku for fast sorting and guardrails, Sonnet for everyday coding and search synthesis, and Opus for hard multi-constraint reasoning. Never upgrade the model to fix a sloppy prompt or broken search. | On `claude-haiku-5-5`, watch the `100K`-token pricing jump. Default workhorse is `claude-sonnet-5-5`. |
| **Prompt Diagnosis & JSON (`D2.2`–`D2.3`)** | Fix inconsistent replies by giving clear positive boundaries and XML tags (`<pricing_table>`), and enforce JSON on the *first* call rather than adding a second model call to reformat prose. | Use `output_config={"format": ...}` or `.parse()`. **Structured Outputs and `Citations` cannot be used together**, and starting an assistant message with `"{"` returns HTTP `400` on `4.6+` and `5.x`. |
| **Cache Ordering (`D2.4`–`D2.5`)** | Prompt caching is like reading a book from page 1: if page 1 changes for every user, nothing after it can be reused. Always put unchanging tools, instructions, and Skills *before* user messages. | Order requests as **Tools**, then **System**, then **Messages**. Keep `tool_choice`, `effort`, and `citations` steady mid-session. |
| **Minimum Cache Sizes (`D2.5`)** | If your unchanging prefix is too short, Anthropic silently skips caching without an error and charges full input price. | Minimum floors: **`512`** (`5.2`/`5.5`), **`1,024`** (`sonnet-4-6`/`4-8`/`5`), **`2,048`** (`opus-4-7`), and **`4,096`** (`opus-4-5`/`4-6`, `haiku-4-5`). |
| **Adaptive Thinking & Long Sessions (`D2.6`)** | Let newer models decide how hard to think using adaptive thinking, and keep long debugging sessions clean by summarizing old turns while pinning exact facts outside the summary. | On `4.7+` and `5.x`, use `thinking={"type": "adaptive"}` + `output_config={"effort": ...}` (`budget_tokens` returns `400`). Use `compact-2026-01-12` (threshold, incompatible with `context-management-2025-06-27`) or `compact-2026-09-04` (on-demand), and pin exact **Case Facts** outside summaries. |

---

## Domain 3: Integration (`21%` · ~13 Scored Items — Highest Weight)

In plain terms, Domain 3 is the largest part of the exam and asks: **How do you connect Claude to company data and tools safely, fast, and without duplicate side effects?**

| Skill | Plain-English Rule | Exact Detail to Remember |
|---|---|---|
| **Least-Privilege Tools (`D3.1`)** | Give each specialist only the `4–5` tools it truly needs, separate read tools from write tools, and lock down schemas so Claude cannot invent extra arguments. | Set `strict: true` (`additionalProperties: false`). Return `isError: false` for `0` valid search hits (`isError: true` only for real failures). Remember `MCP` uses `isError` while Messages API uses `is_error`, and thinking mode only permits `tool_choice` `"auto"` or `"none"`. |
| **Authentication & Permissions (`D3.2`)** | Never put passwords or API keys inside prompts. Think of `RFC 8707` like a valet key that only opens one door: each tool server checks that the caller's token was meant for it and enforces the user's own permissions. | Use short-lived `OAuth 2.1` tokens with `RFC 8707` audience binding (and `RFC 9207` issuer checks), enforce per-caller permissions inside the tool server, and validate `Origin` headers on Streamable HTTP `MCP` servers. |
| **Choosing How to Search (`D3.3`, `D3.5`)** | Put small static manuals straight in the cached prompt. Use a pre-built search pipeline (`RAG`) when you have millions of docs or tight speed limits. Use tool-based agentic search only for live, changing data. | Full-corpus fits `<= 60%` of the window; Hybrid `RAG` pairs keyword (`BM25`) + vector search + reranking + **Contextual Retrieval** + abstention; Agentic Search sets a `max_steps` cap. |
| **Tracing & Connections (`D3.4`, `D3.6`)** | Pass a shared trace ID through every hop so you can see where time or errors happened. Pick direct APIs for one app, `MCP` for shared team tools, and Agent-to-Agent (`A2A`) handoffs for remote autonomous agents. | Propagate `OpenTelemetry` (`OTel`) trace IDs (`anthropic>=2.0` ships built-in `OTel`). Use `MCPServer` (`mcp>=2.0.0`, `streamable_http_client`) for shared governed tools. |
| **Progressive Discovery & Retries (`D3.7`–`D3.8`)** | Instead of dumping `60` tool definitions into every turn, give Claude a short menu and load full details only when needed. Protect payment/write tools with unique receipt numbers (`idempotency_key`) so retries never double-charge. | Handle `429`/`529` spikes with exponential backoff + jitter. Put **`idempotency_key`** on the downstream tool server because `/v1/messages` does not support `Idempotency-Key`. |

---

## Domain 4: Evaluation, Testing, and Optimization (`17%` · ~10 Scored Items)

In plain terms, Domain 4 asks: **How do you prove the system works before launch, keep automated grading fair, and find the real bug when something breaks in production?**

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    F["Something Broke\nin Production"] --> R{"1. Did Search Find\nthe Right Facts?"}
    R -- "No" --> RF["Search Failure:\nFix Chunking or Reranking"]
    R -- "Yes" --> T{"2. Did Tools &\nSubagents Succeed?"}
    T -- "No" --> TF["Tool / Subagent Error:\nFix Schema or Timeout"]
    T -- "Yes" --> P{"3. Were Prompt &\nSchema Clear?"}
    P -- "No" --> PF["Prompt Failure:\nClarify Scope or JSON"]
    P -- "Yes" --> H{"4. Did Claude Invent\nUnsupported Claims?"}
    H -- "Yes" --> HF["Hallucination:\nAdd Grounding & Abstention"]
    H -- "No" --> MF["Model Mismatch:\nRaise Effort or Tier"]
```

- **Measure all six areas (`D4.1`):** Accuracy, Groundedness (sticking to the facts), Speed (`p95`/`p99`), Cost, Safety, and Security.
- **Test on real traffic (`D4.2`):** Build test sets from real production examples (including messy edge cases), combining exact code checks (like JSON schemas) with calibrated rubric judges.
- **Keep automated judges fair (`D4.3`):** Swap A/B answer order so the judge does not favor the first answer (**position bias**), penalize fluff (**verbosity bias**), avoid having a model grade only itself (**self-preference**), and check judge agreement against human reviewers (**judge drift**).
- **Run multiple trials (`D4.4`):** Because answers vary slightly from run to run, compare configurations across several paired trials (`pass@k` for "works at least once" vs. `pass^k` for "works every time").
- **Handle model retirements calmly (`D4.7`):** Pin exact model versions (`claude-sonnet-4-5-20250929` retired `2026-11-30`; `claude-opus-4-5-20251101` retiring `2027-01-22`), run your golden suite on the new model, adjust prompts if needed, and re-baseline before switching traffic.

---

## Domain 5: Governance, Safety, and Risk Management (`16%` · ~10 Scored Items)

In plain terms, Domain 5 asks: **How do you protect users and data with real code boundaries rather than wishful prompting?**

- **Put filters in the right place (`D5.1`):** Scrub personal data (`PII`) *before* calling Claude, check tool arguments in code *before* running side effects, and strip unsafe links *after* Claude replies. Avoid broad keyword bans that block legitimate medical or legal questions.
- **Defend against hidden instructions (`D5.2`):** Any outside text (search results, uploaded files, `MCP` replies, third-party Skills) can hide malicious instructions. Wrap untrusted text in XML tags (`<untrusted_document>`), separate read tools from write tools, validate tool inputs in code, and pin third-party `MCP`/Skill versions.
- **Rank risks & place human checks smartly (`D5.3`–`D5.4`):** Prioritize risks by likelihood times blast radius. Put human approval **only** in front of irreversible, high-stakes steps—never on read-only lookups, and never gated on model confidence scores.
- **Match compliance & bias fixes to their real cause (`D5.5`–`D5.6`):** Separate cloud residency (`Bedrock`, `Vertex`, `Foundry`) from retention (`ZDR`), keep immutable audit logs, and isolate tenants in the backend. Fix bias according to its actual source: skewed source data, leading prompt wording, or a flawed test set.

---

## Domain 6: Stakeholder Communication and Lifecycle Management (`7%` · ~4 Scored Items)

In plain terms, Domain 6 asks: **Can you push back on impossible promises, write honest design records, and hand a system over cleanly to operations?**

- **Push back early (`D6.1`):** Politely reject impossible goals like `"100% accuracy"` or `"zero hallucinations in 300 ms"` and replace them with measurable golden-set targets, "I don't know" thresholds, and realistic speed tiers.
- **Write honest `ADR`s (`D6.2`):** State the binding constraint, what alternatives were rejected, what trade-offs you accepted (such as feature lag or running your own loop), and what risks remain—never claiming a prompt eliminates security risk.
- **Hand off cleanly (`D6.3`):** Give the on-call team exact model IDs, retirement dates, fallback playbooks, quota alerts, and named owners for every external `MCP` server before launch.

---

## Domain 7: Developer Productivity and Operational Enablement (`8%` · ~5 Scored Items)

In plain terms, Domain 7 asks: **How do you scale Claude Code across an engineering org without losing security or code accountability?**

- **Share with plugins, lock down with managed settings (`D7.1`):** Package repeatable team workflows (Skills, hooks, subagents, slash commands, `.mcp.json` with `${ENV_VAR}` secrets) as **versioned plugins** in an internal marketplace, while enforcing non-overridable security rules in **managed settings** (`managed-settings.json`).
- **Pick the right permission mode (`D7.2`):**
  - `default` and `acceptEdits` for interactive local work.
  - `plan` (read-only) and `auto` (classifier-checked) for guided tasks.
  - **`dontAsk`** (blocks anything not pre-approved) with an explicit allowlist for unattended `CI` (`-p` mode).
  - **`bypassPermissions`** strictly for isolated, disposable sandboxes with zero production secrets.
  - Use `context: fork` in `SKILL.md` for noisy test/log skills, and keep personal settings in `~/.claude.json`.
- **Keep humans responsible (`D7.3`):** Require human Pull Request (`PR`) ownership, automated test/security checks, and **fresh-context reviewer sessions** instead of asking the same chat to review its own code.

---

> **Exam-Day Next Step:** In the final 15–30 minutes before check-in, switch to [Pre-Exam-Refresher.md](./Pre-Exam-Refresher.md) for rapid flashcards, pacing cues, and spoken self-checks. *(Note: approximate domain item counts above sum to `61` because of individual rounding across the `60` scored items.)*
