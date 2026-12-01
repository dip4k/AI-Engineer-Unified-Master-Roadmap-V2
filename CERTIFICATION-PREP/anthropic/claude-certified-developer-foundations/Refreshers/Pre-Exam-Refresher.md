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
