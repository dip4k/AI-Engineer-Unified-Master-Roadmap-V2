# 🚀 `CCDV-F` Pre-Exam Refresher (15–30 Minute Rapid Review)

> 🎯 **Before You Sit the Exam:** Read this refresher 15–30 minutes before starting your Pearson VUE session. It locks in the highest-yield decision rules, numeric thresholds, and trap-elimination filters across all **8 domains (`v1.1`)**.

---

## ⚡ 1. Ten-Second Decision Rules

1. **🤖 Workflow vs. Agent (`D1`):** Are all steps known at design time? Pick a **Workflow**. Need open-ended exploration? Pick a **Bounded Agent** (`max_turns`).
2. **🛡️ Enforcing Rules (`D1`/`D7`):** Never trust a prompt alone for security or compliance—always use a **Deterministic Hook** (`PreToolUse`, `on_failure="block"`, Claude Code exit code `2`).
3. **📡 Streaming Bug (`D2`):** Response cut off mid-stream? Check **`message_stop`** (not `content_block_stop`) and read **`message_delta.delta.stop_reason`**.
4. **💰 Prompt Caching `0%` Hit Rate (`D5`):** Breakpoint placed after the user query? Move breakpoints earlier in **`Tools -> System -> Messages`** order by change cadence.
5. **🛠️ Wrong Tool Argument (`D8`):** Model passes a customer name instead of an ID? Fix the **tool description + format example + structured error**, not a system-prompt plea or a duplicate tool.
6. **🧭 Mechanism Selection (`D8`):** Portable playbook (no external I/O) → **Skill** (`SKILL.md`). Shared external API → **`MCPServer`**. Single-app logic → **Custom Tool**.
7. **⚠️ HTTP `400` on `5.x` (`D5`/`D2`):** Remove `budget_tokens` (use `thinking={"type": "adaptive"}` + `output_config={"effort": ...}`) and remove **assistant prefill** (`4.6+`).
8. **🔒 Prompt Injection (`D7`):** Wrap untrusted data in XML tags + isolate in a **tool-less quarantine subagent** (`allowed_tools=[]`) + enforce least-privilege **hooks**.
9. **🔑 API Keys (`D7`):** Use a **server-side proxy** (never client bundles) + **workspace-scoped keys** per environment (`dev`/`staging`/`prod`), never shared Admin keys.
10. **🧪 Eval Failures (`D4`):** Isolate the **integration layer** (retriever `top_k=0`, streaming, schema) before rewriting prompts; calibrate LLM-as-judge against human-labeled golden sets ($\kappa \ge 0.7$).

---

## 🧠 2. Rapid-Fire Flashcards (All 8 Domains)

| 💬 Prompt / Exam Clue | 🎯 Instant Answer |
|---|---|
| *What is the terminal SSE event in Messages API streaming?* | **`message_stop`** (and read `stop_reason` from **`message_delta`**). |
| *What are the 4 prompt-caching minimum token floors?* | **`512`** (`5.2`/`5.5`), **`1,024`** (`sonnet-4-6`/`4-8`/`sonnet-5`), **`2,048`** (`opus-4-7`), **`4,096`** (`opus-4-5`/`4-6`/`haiku-4-5`). |
| *Where is the `claude-haiku-5-5` pricing cliff?* | Above **`100K` input tokens** (`5x` price jump—trim context or switch to `claude-sonnet-5-5`). |
| *Which cloud platform rejects Files API and Agent Skills with `400`?* | **Microsoft Foundry** (and **Claude Managed Agents** is unsupported on **Vertex AI** and **Microsoft Foundry**; **Bedrock** is Public Preview via AgentCore). |
| *When do you switch from `query()` to `ClaudeSDKClient` in `claude-agent-sdk`?* | Use **`query()`** for one-shot stateless tasks; use **`ClaudeSDKClient`** for multi-turn, custom tools, or hooks (and preserve **`ThinkingBlock`** signatures verbatim). |
| *What replaced `FastMCP` in `mcp>=2.0.0`/`2.3.0`?* | **`MCPServer`** (`from mcp.server import MCPServer`) and **`streamable_http_client`**. |
| *Who controls MCP Tools, Resources, and Prompts?* | **Tools** = Model-controlled · **Resources** = App-controlled · **Prompts** = User-controlled. |
| *Can you combine `output_config.format` with Citations?* | **No**—they are incompatible in one request (use a 2-step pipeline: cite first, extract JSON second). |
| *Can you combine `compact-2026-01-12` with `context-management-2025-06-27`?* | **No**—threshold compaction conflicts with pruning; use **`compact-2026-09-04`** (on-demand) instead. |
| *What is the difference between `pass@k` and `pass^k`?* | **`pass@k`** = at least 1 of `k` succeeds; **`pass^k`** = all `k` succeed. |
| *When do you optimize Precision vs. Recall vs. F1?* | **Precision** when false positives are costly (auto-refunds); **Recall** when false negatives are dangerous (safety/fraud); **F1** for balanced tradeoffs. |
| *How do you secure untrusted inputs and high-risk tool calls?* | Parse untrusted data in a **tool-less quarantine subagent** (`allowed_tools=[]`), validate URLs against **`SSRF`**, and gate high-risk writes via **`HITL` (`"ask"`/`"defer"`)** + out-of-band token. |
| *Which Claude Code config wins in a conflict?* | **Enterprise Managed Policy** > CLI Flags > `.claude/settings.local.json` > `.claude/settings.json` > `~/.claude/settings.json`. |
| *When should you use the Message Batches API?* | Latency-tolerant bulk jobs (**24h** window, **`50%`** discount, **`29d`** retention, **no `ZDR`**). |
| *What is the difference between `429 rate_limit_error` and `enforced_spend_limit_reached`?* | Retry `rate_limit_error` with backoff + jitter; **never retry `enforced_spend_limit_reached`** (halt & alert billing). |
| *How do you renew `CCDV-F` after 12 months?* | Free, non-proctored renewal assessment on **Anthropic Partner Academy** before expiration. |

---

## ⏱️ 3. Domain-Weight Pacing Cues (`120`-Minute / `70`-Item Live Exam)

The exam has **70 items** (`60` scored + `10` unscored pretest) with a **`720`** passing score (`100–1,000` scale). The top four domains (**D2**, **D1**, **D6**, **D5**) account for **`64%`** of your total score. Budget roughly **90 seconds per question** (`~105 minutes` for the first pass), reserving **15 minutes** at the end to review flagged `Select TWO` and multi-constraint architecture items.

| Domain | Weight | Items (~70) | Time Budget | 🔍 Pacing & Triage Focus |
|---|---:|---:|---:|---|
| 🌐 **D2** Applications & Integration | `20%` | `~14` | `~21 min` | **Highest weight:** verify SSE events (`message_delta` vs. `message_stop`), cloud parity (`Foundry`/`Bedrock`/`Vertex`), and `429`/`400` codes. |
| 🤖 **D1** Agents & Workflows | `17%` | `~12` | `~18 min` | Spot workflow-vs-agent cues, `PreToolUse` hooks (`on_failure="block"`), and `ThinkingBlock` signature preservation. |
| ✍️ **D6** Prompt & Context Engineering | `15%` | `~10–11` | `~16 min` | Watch for incompatible pairs (`output_config.format` + Citations; `compact-2026-01-12` + pruning) and `/clear` vs. `/compact`. |
| 💰 **D5** Model Selection & Optimization | `12%` | `~8–9` | `~13 min` | Check cache floors (`512`/`1,024`/`2,048`/`4,096`), `Tools -> System -> Messages` order, `>100K` Haiku cliff, and `adaptive` thinking. |
| 🧪 **D4** Eval, Testing & Debugging | `10%` | `~7` | `~10 min` | Separate `pass@k` vs. `pass^k`, isolate integration bugs before rewriting prompts, and calibrate judges ($\kappa \ge 0.7$). |
| 🛠️ **D8** Tools & MCP | `10%` | `~7` | `~10 min` | Distinguish `MCPServer` vs. `SKILL.md` vs. custom tool, `isError` (0 hits = `false`), and `strict: true` schemas. |
| 💻 **D3** Claude Code | `8%` | `~5–6` | `~8–9 min` | Check **5 surfaces** (`CLI`, `desktop`, `IDE`, `web`, `mobile`), precedence (`Managed Policy` > `CLI Flags` > `settings.local.json` > `settings.json` > `~/.claude/settings.json`), `dontAsk` vs. `bypassPermissions`, and `-p` flags. |
| 🔒 **D7** Security & Safety | `8%` | `~5–6` | `~8–9 min` | Eliminate prompt-only security options; enforce server-side proxies, workspace-scoped keys, and tool-less quarantine subagents. |
| 🔄 **Review Buffer** | — | Flagged | `~15 min` | Re-read `Select TWO` stems to confirm you selected **two** answers and respected every binding constraint. |

---

## 🗣️ 4. Teach-Back Prompts (Explain in 60 Seconds Without Notes)

If you can explain each of these five mechanisms out loud in plain English, you are ready for the hardest scenario questions on `CCDV-F`:

1. **📡 Streaming Assembly & Truncation (`D2`):** Explain why stopping on `content_block_stop` breaks multi-block responses (such as adaptive thinking followed by text or tool use), and walk through how `message_delta.delta.stop_reason` and `message_stop` work together.
2. **🧱 Layered Prompt Caching (`D5`):** Explain why prompt caching requires an exact prefix match, why placing `cache_control` after the user query yields `0%` cache reads, and how the `Tools -> System -> Messages` ordering and model token floors (`512` to `4,096`) determine actual cache hits.
3. **🛡️ Deterministic Guardrails vs. Prompts (`D1` / `D7`):** Explain why a system-prompt instruction cannot guarantee safety against indirect prompt injection, and describe how a tool-less quarantine subagent plus a `PreToolUse` hook (`on_failure="block"`, exit code `2`) closes that gap.
4. **🧭 Capability Mechanism Selection (`D8` / `D3`):** Contrast a **Skill** (`SKILL.md`), a **custom Messages API tool**, a **built-in tool**, and a remote **`MCPServer`** (`mcp>=2.3.0`), giving one concrete scenario where each is the only clean architectural choice.
5. **📊 Diagnosing `pass@k` vs. `pass^k` (`D4`):** Explain what it means when an agent scores `pass@4 = 0.92` but `pass^4 = 0.38`, and name two engineering fixes (one in the tool/harness layer, one in evaluation) that close the reliability gap.

---

## ✅ 5. Exam-Day 60-Second Triage Checklist

- 🔍 **Step 1 — Spot the Binding Constraint:** Underline words like **`ZDR`**, **`Bedrock` / `Vertex` / `Foundry`**, **`< 3s` latency**, **`audit trail`**, or **`must never execute`**. One binding constraint usually eliminates 2–3 distractors immediately.
- 🚫 **Step 2 — Apply Red-Flag Elimination:** Cross out any option that uses prompts for security, retries `400` or `enforced_spend_limit_reached`, uses assistant prefill on `4.6+`/`5.x`, or uses `budget_tokens` on `5.x`.
- ✌️ **Step 3 — Verify `Select TWO` Counts:** On multi-response items, double-check that you picked **all required options** and that they complement rather than contradict each other.
