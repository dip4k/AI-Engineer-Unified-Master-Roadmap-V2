# `CCDV-F` Pre-Exam Refresher (15–30 Minute Rapid Review)

Read this page right before sitting the exam. It targets the highest-yield decision rules and traps across all 8 domains.

---

## 1. Ten-Second Decision Rules

1. **Workflow vs. Agent:** Steps known at design time -> **Workflow**. Open-ended exploration -> **Bounded Agent** (`max_turns`).
2. **Enforcing Rules:** Never trust a prompt alone for security or compliance -> **Deterministic Hook** (`PreToolUse`, `on_failure="block"`, exit code `2`).
3. **Streaming Bug:** Cut off mid-response -> Check **`message_stop`** (not `content_block_stop`) and read **`message_delta.delta.stop_reason`**.
4. **Prompt Caching `0%` Hit Rate:** Breakpoint placed after user query -> Move breakpoints earlier in **`Tools -> System -> Messages`** order by change cadence.
5. **Wrong Tool Argument:** Model passes name instead of ID -> Fix the **tool description + example + structured error**, not a system-prompt plea or a second lookup-by-name tool.
6. **Mechanism Selection:** Portable playbook -> **Skill** (`SKILL.md`). Shared external REST API -> **`MCPServer`**. Single-app logic -> **Custom Tool**.
7. **HTTP `400` on `5.x`:** Remove `budget_tokens` (use `thinking={"type": "adaptive"}` + `output_config={"effort": ...}`) and remove assistant prefill (`4.6+`).
8. **Prompt Injection:** Separate untrusted data (XML/roles) + isolate tool-less reader + enforce least-privilege **hooks**.
9. **API Keys:** Server-side proxy (never client bundle) + workspace-scoped keys per environment (never shared admin keys).
10. **Eval Failures:** Isolate integration layer (retrieval `top_k=0`, streaming, schema) before rewriting prompts; calibrate LLM-as-judge against human-labeled golden sets.

---

## 2. Rapid-Fire Flashcards

| Prompt / Clue | Instant Answer |
|---|---|
| *What is the terminal SSE event in Messages API streaming?* | `message_stop` (and read `stop_reason` from `message_delta`). |
| *What are the 4 prompt-caching minimum token floors?* | `512` (`5.2`/`5.5`), `1,024` (`sonnet-4-6`/`4-8`/`sonnet-5`), `2,048` (`opus-4-7`), `4,096` (`opus-4-5`/`4-6`/`haiku-4-5`). |
| *Which cloud platform rejects Files API and Agent Skills with `400`?* | Microsoft Foundry (and Managed Agents is unavailable on Bedrock, Vertex, and Foundry). |
| *What replaced `FastMCP` in `mcp>=2.0.0`?* | `MCPServer` (`from mcp.server import MCPServer`) and `streamable_http_client`. |
| *Can you combine `output_config.format` with Citations?* | No—they are incompatible in a single Messages API request. |
| *Can you combine `compact-2026-01-12` with `context-management-2025-06-27`?* | No—threshold compaction cannot be combined with context editing. |
| *What is the difference between `pass@k` and `pass^k`?* | `pass@k` = at least 1 of `k` succeeds; `pass^k` = all `k` succeed. |
| *Which Claude Code config wins in a conflict?* | Enterprise Managed Policy > `.claude/settings.local.json` > `.claude/settings.json` > `~/.claude/settings.json`. |
| *When should you use the Message Batches API?* | Latency-tolerant bulk jobs (24h window, `50%` discount, 29d retention, no ZDR). |
| *How do you renew `CCDV-F` after 12 months?* | Free, non-proctored renewal assessment on Anthropic Partner Academy before expiration. |

---

## 3. Domain-Weight Pacing Cues (120-Minute / 70-Item Live Exam)

The top four domains (**D2**, **D1**, **D6**, **D5**) account for **64%** of your total score. Budget roughly **90 seconds per question** (`~105 minutes` for the first pass), reserving **15 minutes** at the end to review flagged `Select TWO` and multi-constraint architecture items.

| Domain | Exam Weight | Expected Items (~70 Total) | Target Time Budget | Pacing & Triage Focus |
|---|---|---|---|---|
| **D2** Applications & Integration | `20%` | `~14` | `~21 min` | Highest weight: double-check SSE event names (`message_delta` vs `message_stop`), cloud parity (`Foundry`/`Bedrock`/`Vertex`), and `429`/`400` codes. |
| **D1** Agents & Workflows | `17%` | `~12` | `~18 min` | Spot workflow-vs-agent cues (fixed steps vs open-ended), `PreToolUse` hooks (`on_failure="block"`), and `ThinkingBlock` signature preservation. |
| **D6** Prompt & Context Engineering | `15%` | `~10–11` | `~16 min` | Watch for incompatible pairs (`output_config.format` + Citations; `compact-2026-01-12` + `context-management-2025-06-27`) and `/clear` vs `/compact`. |
| **D5** Model Selection & Optimization | `12%` | `~8–9` | `~13 min` | Verify model cache floors (`512`/`1,024`/`2,048`/`4,096`), `Tools -> System -> Messages` ordering, and `adaptive` thinking on `4.7+`/`5.x`. |
| **D4** Eval, Testing & Debugging | `10%` | `~7` | `~10 min` | Separate `pass@k` vs `pass^k`, isolate integration bugs before rewriting prompts, and verify judge calibration against golden sets. |
| **D8** Tools & MCP | `10%` | `~7` | `~10 min` | Distinguish `MCPServer` vs `SKILL.md` vs custom tool, `isError: true` vs empty results, and `strict: true` schema limits. |
| **D3** Claude Code | `8%` | `~5–6` | `~8 min` | Check settings precedence (`Managed Policy` > `settings.local.json` > `settings.json`), `CLAUDE.md` scoping, and headless `-p` flags. |
| **D7** Security & Safety | `8%` | `~5–6` | `~9 min` | Eliminate any option relying on prompts alone for security; enforce server-side API proxies, workspace-scoped keys, and least-privilege hooks. |
| **Review Buffer** | — | Flagged items | `~15 min` | Re-read `Select TWO` stems to confirm you selected **two** answers and checked every constraint flip. |

---

## 4. Teach-Back Prompts (Explain in 60 Seconds Without Notes)

If you can explain each of these five mechanisms out loud in plain English, you are ready for the hardest scenario questions on `CCDV-F`:

1. **Streaming Assembly & Truncation (`D2`):** Explain why stopping on `content_block_stop` breaks multi-block responses (such as adaptive thinking followed by text or tool use), and walk through how `message_delta.delta.stop_reason` and `message_stop` work together.
2. **Layered Prompt Caching (`D5`):** Explain why prompt caching requires an exact prefix match, why placing `cache_control` after the user query yields `0%` cache reads, and how the `Tools -> System -> Messages` ordering and model token floors (`512` to `4,096`) determine actual cache hits.
3. **Deterministic Guardrails vs. Prompts (`D1` / `D7`):** Explain why a system-prompt instruction cannot guarantee safety against indirect prompt injection, and describe how untrusted-content isolation plus a `PreToolUse` hook (`on_failure="block"`, exit code `2`) closes that gap.
4. **Capability Mechanism Selection (`D8` / `D3`):** Contrast a **Skill** (`SKILL.md`), a **custom Messages API tool**, a **built-in tool**, and a remote **`MCPServer`** (`mcp>=2.3.0`), giving one concrete scenario where each is the only clean architectural choice.
5. **Diagnosing `pass@k` vs. `pass^k` (`D4`):** Explain what it means when an agent scores `pass@4 = 0.92` but `pass^4 = 0.38`, and name two engineering fixes (one in the tool/harness layer, one in evaluation) that close the reliability gap.
