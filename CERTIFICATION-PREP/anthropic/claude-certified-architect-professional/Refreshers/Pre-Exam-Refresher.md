# CCAR-P Pre-Exam Rapid Refresher (15–30 Minutes)

Read this page the night before or morning of your `CCAR-P` exam. It pulls together the highest-weight decisions across all 7 domains (`v1.1 · Effective December 7, 2026`) in plain, direct English so you can walk into the exam calm and decisive.

---

## 1. The 60-Second Architect Mindset

Almost every `CCAR-P` scenario has **one hard rule that cannot be broken** and **two or three tempting wrong choices** that fail in one of three predictable ways:
- **No-Trade-Off Fantasy:** They pretend you can get strict cloud residency, day-one beta features, and zero-ops hosting all at the same time.
- **Prompt-Only Fix:** They try to solve a code or security problem (such as duplicate payments, authentication, or irreversible actions) by writing a polite rule in the system prompt instead of enforcing it in application code.
- **Heavy-Handed Overkill:** They put human approval on read-only lookups, send simple routing to Opus, or load dozens of tools into every turn, blowing your latency or cost budget.

---

## 2. Domain-by-Domain Rapid Flashcards

| Domain (Weight) | Scenario Question | Plain-English Architect Answer |
|---|---|---|
| **D1 (`18%`)** | Data must stay in AWS/GCP/Azure, but the team wants day-one features and Managed Agents. | Cloud residency wins. Deploy on **Amazon Bedrock, Google Vertex AI, or Microsoft Foundry**, accept marketplace feature lag, and run your own `Agent SDK` loop. |
| **D1 (`18%`)** | Which features fail with HTTP `400` on Microsoft Foundry? | Microsoft Foundry blocks `Dynamic Filtering`, `Agent Skills`, `Programmatic Tool Calling`, and `Files API` with `400`, and does not support `Claude Managed Agents`. |
| **D2 (`13%`)** | Prompt caching is enabled, yet the cache hit rate is `0%`. | Dynamic user data appeared *before* unchanging instructions, or your static prefix is shorter than the model's minimum (`512`, `1,024`, `2,048`, or `4,096` tokens). |
| **D2 (`13%`)** | Claude `4.7+` or `5.x` returns `400` on `budget_tokens` or `"{"` prefill. | Switch to `thinking={"type": "adaptive"}` with `output_config={"effort": ...}`, and use `output_config={"format": ...}` for guaranteed JSON. |
| **D3 (`21%`)** | Network retries after a timeout cause duplicate vendor payments. | Attach a unique **idempotency key** to every payment call on the tool server so retries never double-charge. |
| **D3 (`21%`)** | You have 4 million docs, daily updates, and a `< 2 s` speed target. | Use **Pre-Built Hybrid `RAG`** (keyword + vector search, reranking, and Contextual Retrieval) with a clear "not found" fallback. |
| **D3 (`21%`)** | Loading `65` tools into every prompt bloats input tokens and hurts accuracy. | Use **Progressive Discovery** (start with a short tool index and load full schemas only when needed) and limit each subagent to `4–5` focused tools. |
| **D4 (`17%`)** | Your automated LLM judge disagrees with human reviewers. | Randomize A/B answer order (fixes position bias), score with length-neutral rubrics (fixes verbosity bias), and pin/calibrate the judge against human gold labels. |
| **D4 (`17%`)** | You need to compare Config A vs. Config B reliably on a fixed budget. | Run **multiple paired trials per test case** rather than a single run, so random model variation does not masquerade as a real improvement. |
| **D5 (`16%`)** | A 6-step workflow is too slow because humans approve every step, including 1 billing charge. | Put human approval **only** in front of the irreversible billing charge, lock down email recipients in code, and log reversible edits for rollback. |
| **D5 (`16%`)** | Untrusted text in `RAG` docs or `MCP` responses tries to hijack the agent. | Wrap untrusted text in XML tags, separate read tools from write tools, validate tool arguments in code, and strip unsafe external links before rendering. |
| **D6 (`7%`)** | A draft `SLA` promises `"100% accuracy at 300 ms"`, or an `ADR` claims prompts stop all attacks. | Push back on impossible promises, replace them with measurable golden-set targets, and document the real trade-offs and remaining risks honestly in the `ADR`. |
| **D7 (`8%`)** | How do you roll out Claude Code across teams and run it safely in `CI`? | Share workflows as **versioned plugins** via a private marketplace, enforce org security with **managed settings**, run `CI` with **`dontAsk`** (never `bypassPermissions`), and require human `PR` ownership. |

---

## 3. Exam-Day Pacing Plan (`70` Items / `120` Minutes)

- **Target pace:** Spend about **`1.6` minutes per question** (`~22` questions every `35` minutes), leaving `~10` minutes at the end to check flagged items.
- **Unscored questions:** `10` of the `70` items are unscored pretest questions mixed invisibly—treat every question equally and never leave any blank.
- **Multi-select check:** Every item tells you how many answers to pick; double-check your count before moving on.

### Where Your Points Come From

The top four domains (**D3**, **D1**, **D4**, **D5**) make up **`72%`** of your scored exam. Use this table to keep your time aligned with the points:

| Priority | Domain | Weight | Approx. Scored Items (of 60) | What to Watch For |
|---|---|---|---|---|
| **1** | **D3: Integration** | **`21%`** | `12–13` | Check tool scoping, `OAuth 2.1` audience binding, search speed limits, and idempotency keys carefully. |
| **2** | **D1: Solution Design & Architecture** | **`18%`** | `11` | Find the one hard constraint (cloud residency vs. features, simple workflow vs. agent) and reject "zero trade-off" answers. |
| **3** | **D4: Evaluation, Testing & Optimization** | **`17%`** | `10` | Separate search failures from model errors in traces, and spot single-trial or judge-bias traps. |
| **4** | **D5: Governance, Safety & Risk** | **`16%`** | `9–10` | Match controls to whether an action can be undone, and reject prompt-only security fixes. |
| **5** | **D2: Claude Models, Prompting & Context** | **`13%`** | `8` | Check cache order (`Tools`, `System`, `Messages`), model prefix minimums, adaptive thinking, and structured JSON. |
| **6** | **D7: Developer Productivity & Enablement** | **`8%`** | `5` | Default to versioned plugins, managed settings, `dontAsk` in `CI`, and human `PR` review. |
| **7** | **D6: Stakeholder Communication & Lifecycle** | **`7%`** | `4` | Reject impossible `SLA`s and require honest remaining-risk notes in `ADR`s; do not spend more than `2.5` minutes on one item. |

---

## 4. Five Pre-Exam Teach-Back Prompts

Before sitting the exam, explain each idea out loud in plain English for 60 seconds, then check your answer below:

1. **Residency vs. Zero-Data Retention (`D1`):** Why does Zero-Data Retention (`ZDR`) on the Anthropic API *not* satisfy a rule that data must stay inside AWS, Google Cloud, or Azure?
2. **Prompt Caching (`D2`):** Why does putting a user ID at the top of the prompt drop your cache hit rate to `0%`, and why do short prompts silently miss caching on older models?
3. **Idempotency & Progressive Discovery (`D3`):** Why do longer HTTP timeouts fail to stop double payments, and why is loading `60` tools upfront worse than loading a short index first?
4. **Fair Judges & Reversibility (`D4` & `D5`):** How do you keep an automated judge fair compared to human reviewers, and why should human approval sit *only* in front of actions that cannot be undone?
5. **Honest `ADR`s & Team Rollout (`D6` & `D7`):** How do you push back on a `"100% accuracy"` `SLA`, and why should teams distribute Claude Code workflows as plugins with `dontAsk` in `CI`?

<details>
<summary>Quick Self-Check Answers (Open After Speaking Out Loud)</summary>

- **1 (`D1`):** `ZDR` only stops Anthropic from saving data after the call—it does not keep computing inside your cloud account. Moving to `Vertex AI` or `Foundry` gives cloud residency, but you lose `Claude Managed Agents` (Bedrock has public preview only) and Foundry blocks `Dynamic Filtering`, `Agent Skills`, `Programmatic Tool Calling`, `Files API`, `response inclusion`, and `cache bypass` with HTTP `400`.
- **2 (`D2`):** Caching matches strictly from Token `0`, so any changing text at the top breaks every block after it. Also, prefixes shorter than the model's floor (`512` on `5.2`/`5.5`, `1,024` on `sonnet-4-6`/`4-8`/`5`, `2,048` on `opus-4-7`, `4,096` on `haiku-4-5`/`opus-4-5`/`opus-4-6`) are silently ignored.
- **3 (`D3`):** When a payment succeeds on the server right before a network timeout, a retry replays it unless the tool server checks a unique **idempotency key**. Progressive Discovery loads a compact index first and fetches full tool schemas on demand, saving tokens and improving tool choice.
- **4 (`D4` & `D5`):** Randomize A/B order, use length-neutral rubrics, and calibrate against human gold labels. Put human approval only on irreversible, high-stakes actions; let read-only lookups run freely and log reversible edits.
- **5 (`D6` & `D7`):** Replace `"100% accuracy"` with measurable golden-set targets (`>= 98%` groundedness) and document remaining risks honestly in the `ADR`. Distribute workflows via versioned plugins, enforce safety with managed settings, run `CI` with `dontAsk`, and keep human `PR` ownership.

</details>

> **Need deeper domain summaries first?** Read [CCAR-P-Complete-Exam-Refresher.md](./CCAR-P-Complete-Exam-Refresher.md) the day before your exam, then use this rapid sheet in the final 15–30 minutes before check-in.
