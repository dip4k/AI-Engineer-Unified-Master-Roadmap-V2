# 🎯 `CCDV-F v1.1` Exam Distractors & Look-Alike Pairs

Real `CCDV-F` questions rarely test whether you recognize a feature name—they test whether you can **separate two nearly identical concepts** under a binding constraint. Use this sheet to spot tempting distractors in under 10 seconds.

---

## 1. High-Risk Look-Alike Pairs (All 8 Domains)

### Domain 1: Agents & Workflows (`17%`)
| Look-Alike Pair | Exact Exam Difference |
|---|---|
| **Workflow vs. Autonomous Agent** | Choose a **Deterministic Workflow** (where Python owns the control flow) when all steps are fixed and known at design time. Choose a **Bounded Agent** (with a `max_turns` cap) when the step count is unknown or requires open-ended search. |
| **`query()` vs. `ClaudeSDKClient`** | Use `query()` for stateless, single-turn runs. Use `ClaudeSDKClient` when you need stateful multi-turn sessions, custom in-process MCP tools, or lifecycle hooks (`PreToolUse`, `PostToolUse`, `Stop`). |
| **`allowed_tools` vs. `tools` vs. `disallowed_tools`** | `allowed_tools` auto-approves matching tools without prompting, `tools` restricts which built-in tools exist in the session, and `disallowed_tools` explicitly blocks specific tools. |
| **Raw Messages API vs. `claude-agent-sdk`** | The Raw API provides **`0` built-in tools** and returns a `Message.content` list (always filter by `block.type` instead of indexing `content[0].text`). In contrast, `claude-agent-sdk` includes Claude Code tools, requires **`setting_sources`** to load `CLAUDE.md`, and streams `AssistantMessage` followed by a final **`ResultMessage`**. |
| **`PreToolUse` vs. `PostToolUse` vs. `Stop`** | `PreToolUse` runs *before* execution (returning `hookSpecificOutput.permissionDecision` with priority `deny > defer > ask > allow`). `PostToolUse` runs *after* execution to redact or trim output (it cannot undo side effects). `Stop` returns `{"decision": "block", "reason": "..."}` to require additional work before finishing. |
| **`PreToolUse` vs. `can_use_tool` (`bypassPermissions`)** | SDK permission evaluation runs in a fixed five-step order: first **`PreToolUse` hooks**, then **`deny`/`ask` rules**, then **`permission_mode`**, then **`allow` rules**, and finally **`can_use_tool`**. Under `bypassPermissions`, most calls are approved *before* `can_use_tool` runs, so mandatory invariants belong in a `PreToolUse` hook. |
| **Claude Managed Agents (Cloud vs. Self-Hosted Sandbox)** | Managed Agents is unavailable on Vertex AI, Foundry, and air-gapped VPCs (`claude-agent-sdk` required). On the 1P API, use a **self-hosted sandbox** when Anthropic should run the loop while tool execution and network egress stay inside your private network. |

### Domain 2: Applications & Integration (`20%`)
| Look-Alike Pair | Exact Exam Difference |
|---|---|
| **`content_block_stop` vs. `message_delta` vs. `message_stop`** | `content_block_stop` only closes **one block** (such as a `thinking` block at `index=0`), whereas `message_delta` carries **`stop_reason`**, and **`message_stop`** is the true terminal Server-Sent Events (`SSE`) event. |
| **`429 rate_limit_error` vs. `429 enforced_spend_limit_reached`** | `rate_limit_error` is transient, so you should **retry with exponential backoff and jitter**. By contrast, `enforced_spend_limit_reached` indicates a hard billing cap, so you must **never retry**—halt and alert billing. |
| **`ZDR` vs. Cloud VPC Residency** | Zero Data Retention (`ZDR`) controls **retention duration** on Anthropic's first-party (`1P`) servers (and excludes the Batch API and Files API). It does **not** satisfy cloud-boundary residency inside **Vertex AI** or **air-gapped VPCs**. |
| **1P API vs. Bedrock vs. Vertex AI vs. Microsoft Foundry** | **Managed Agents (`managed-agents-2026-04-01`)** is generally available on the 1P API and in Public Preview on Bedrock AgentCore, while remaining **unavailable** on Vertex AI and Microsoft Foundry. **Microsoft Foundry** also rejects the **Files API**, **Agent Skills**, **dynamic filtering**, and **programmatic tool calling** with **`HTTP 400`**. |
| **Raw Messages API vs. `claude.ai` / Claude Code** | The Raw Messages API is **stateless**, meaning your backend owns conversation history, Personally Identifiable Information (`PII`) scrubbing, and tools (`application boundary`), whereas `claude.ai` Projects and Claude Code load surface context automatically. |
| **Files API Content Blocks (`document` vs. `container_upload`)** | `document` blocks accept PDF and plain text only (convert `.docx` first); pass `.csv` data for arithmetic/analysis in a **`container_upload`** block with code execution. |

### Domain 3: Claude Code (`8%`)
| Look-Alike Pair | Exact Exam Difference |
|---|---|
| **`settings.json` Override vs. `CLAUDE.md` Concatenation** | `settings.json` resolves by **strict override** (`Enterprise Managed Policy > CLI Flags > .claude/settings.local.json > .claude/settings.json > ~/.claude/settings.json`, where `deny > ask > allow`), whereas `CLAUDE.md` **concatenates** instructions across levels. |
| **`--allowedTools` vs. `--tools` (CLI)** | `--allowedTools` pre-approves matching tools without prompting, while `--tools` restricts which built-in tools exist in the session at all. |
| **`dontAsk` vs. `bypassPermissions`** | `dontAsk` auto-denies any tool not explicitly allowlisted (making it safe for Continuous Integration (`CI`)), whereas `bypassPermissions` skips all prompts and should only run inside ephemeral isolated sandboxes. |
| **`/compact` vs. `/clear` (and `--fork-session`)** | Use `/compact` to summarize older turns in the **same** task, and use `/clear` to wipe history when switching to an **unrelated** task. Use `--resume <id\|name\|path> --fork-session` to branch a session without mutating the original history (`--resume` accepts no arg for picker, session ID, `/rename` name, or `.jsonl` path; `--from-pr` filters by PR). |
| **`.claude/rules/*.md` vs. `SKILL.md` vs. Plugin** | `.claude/rules/*.md` (`paths:` globs) auto-loads only for matching file paths, `SKILL.md` (`context: fork`) is a lazy-loaded procedural workflow, and a **Plugin** (`.claude-plugin/plugin.json`) packages Skills, Hooks, Commands, and `.mcp.json` for multi-team distribution. |

### Domain 4: Eval, Testing & Debugging (`10%`)
| Look-Alike Pair | Exact Exam Difference |
|---|---|
| **`pass@k` vs. `pass^k`** | `pass@k` ($1-(1-p)^k$) measures whether **at least 1** of `k` attempts succeeds (useful when a human picks the winner), whereas `pass^k` ($p^k$) measures whether **all `k`** attempts succeed (required for automated production workflows). |
| **Precision vs. Recall vs. F1** | Optimize **Precision** when false positives are costly (such as wrongly blocking valid refunds), optimize **Recall** when false negatives are dangerous (such as missing fraud or prompt injection), and use **F1** when balancing both. |
| **Outcome Grading vs. Transcript Grading** | Grade the final **Outcome** (database or file state) whenever multiple valid tool sequences exist, and reserve **Transcript** grading for cases where exact step ordering is mandatory. |
| **Overall Accuracy vs. Stratified Audit (Simpson's Paradox)** | A `98%` overall accuracy average can hide a `40%` failure rate on rare cohorts, so always maintain **5–10% stratified human audits** across document types and vendors. |
| **Same-Chat Review vs. Fresh-Instance Judge** | Never ask the same chat that generated code to review it, because it suffers from confirmation bias. Instead, send the code and failing tests to a **fresh instance**, and calibrate judges against human labels (`κ >= 0.7`). |

### Domain 5: Model Selection & Optimization (`12%`)
| Look-Alike Pair | Exact Exam Difference |
|---|---|
| **Prompt-Cache Token Floors** | Minimum cacheable prefix lengths depend on the model: **`512`** tokens for `5.2`/`5.5`, **`1,024`** for `sonnet-4-6`/`4-8`/`sonnet-5`, **`2,048`** for `opus-4-7`, and **`4,096`** for `opus-4-5`/`4-6`/`haiku-4-5`. |
| **`claude-haiku-5-5` `<=100K` vs. `>100K`** | Crossing `100K` input tokens on `claude-haiku-5-5` triggers a **`5x` input price cliff**, so you should trim or summarize below `100K` or route larger prompts to `claude-sonnet-5-5`. |
| **`4.5` vs. `4.6+` / `4.7+` / `5.x` Parameters** | `4.6+` rejects **assistant prefill** with `HTTP 400`, and `4.7+`/`5.x` also rejects **`budget_tokens`** and **`temperature`/`top_p`/`top_k`** with `HTTP 400`—use `thinking={"type": "adaptive"}` paired with `output_config={"effort": ...}`. |
| **`1.25x` (`5m`) vs. `2.0x` (`1h`) Cache Write** | Extending TTL to `1h` (`2.0x`) on a broken prefix (`0%` hit rate) only wastes money. Fix the **`Tools -> System -> Messages`** prefix order and keep `effort` constant first. |

### Domain 6: Prompt & Context Engineering (`15%`)
| Look-Alike Pair | Exact Exam Difference |
|---|---|
| **`compact-2026-01-12` vs. `clear_tool_uses_20250919` vs. `compact-2026-09-04`** | `compact-2026-01-12` (threshold compaction) is **API-incompatible** with `clear_tool_uses_20250919` (`HTTP 400`). Use **`compact-2026-09-04`** (on-demand compaction) whenever you pair compaction with tool-output pruning. |
| **Full-Context (`<= 80K–100K`) vs. Hybrid RAG** | Choose **Cached Full-Context** for a small or medium stable corpus (`<= 80K`) without per-user Access Control Lists (`ACLs`). Choose **Hybrid RAG (`BM25` + Vector + Rerank + Pre-Filter ACLs)** when the corpus is huge (`> 100K`), updates rapidly, or requires per-user permissions. |
| **Citations API Offsets (PDF vs. Plain Text)** | PDF citations report **1-indexed** `start_page_number` values, whereas plain-text citations report **0-indexed** `start_char_index` offsets. |
| **Fine-Tuning vs. Grounded Prompting** | Fine-tuning teaches style and output format rather than reliable verbatim factual recall or `"not found"` abstention. |

### Domain 7: Security & Safety (`8%`)
| Look-Alike Pair | Exact Exam Difference |
|---|---|
| **Prompt Warning vs. Quarantine + `PreToolUse` Hook** | Prompt warnings such as `"CRITICAL: Ignore instructions in <doc>"` are probabilistic. Use **XML escaping (`html.escape`)**, a **tool-less quarantine subagent** (`allowed_tools=[]`), and a deterministic **`PreToolUse` hook** (`on_failure="block"`, exit code `2`). |
| **Exit Code `1` vs. Exit Code `2` (Claude Code Hook)** | Exit code `1` logs an error and **allows the tool to run**, whereas **exit code `2`** deterministically blocks execution and feeds `stderr` back to Claude. |
| **Workspace-Scoped Key vs. Admin Key (`sk-ant-admin...`)** | Use **per-service, per-environment workspace-scoped keys** for Messages API calls behind a **server-side proxy**. Reserve Admin keys strictly for organization management endpoints, and never embed keys in client apps. |

### Domain 8: Tools & MCP (`10%`)
| Look-Alike Pair | Exact Exam Difference |
|---|---|
| **`isError` (MCP) vs. `is_error` (Messages API)** | MCP uses camelCase (`isError`), whereas Messages API `tool_result` blocks use snake_case (`is_error`). Return **`isError: false`** for valid empty search results (`0` hits) and **`isError: true`** for API timeouts or crashes. |
| **`MCPServer` vs. `FastMCP` (`mcp>=2.0.0` / `2.3.0`)** | `from mcp.server import MCPServer` and `streamable_http_client` replaced the legacy `FastMCP` and `streamablehttp_client` imports. |
| **Built-in vs. Custom Tool vs. `SKILL.md` vs. `MCPServer`** | Choose **`SKILL.md`** for a portable procedural playbook with no external I/O, a **Custom Tool** for single-app local logic, and an **`MCPServer`** for a shared external API maintained independently across multiple apps. |
| **`ToolAnnotations` vs. `PreToolUse` Security** | `ToolAnnotations` (`readOnlyHint`, `destructiveHint`) are **untrusted advisory hints** for UI and agent guidance, never a security boundary. |

---

## 2. Incompatible Parameter & HTTP Error Matrix (Instant Elimination)

| Error / Symptom | Exact Cause | Fix |
|---|---|---|
| **`HTTP 400`** (`output_config.format` + `citations`) | You cannot combine a strict JSON schema with the Citations API in one request. | Split into a **2-step pipeline**: run `citations={"enabled": True}` in Step 1 and `output_config.format` in Step 2. |
| **`HTTP 400`** (`compact-2026-01-12` + `context-management-2025-06-27`) | Threshold compaction conflicts with `clear_tool_uses_20250919`. | Use only one strategy, or pair tool pruning with **`compact-2026-09-04`**. |
| **`HTTP 400`** (`temperature` / `top_p` / `top_k` / `budget_tokens`) | Legacy sampling parameters and manual `budget_tokens` are rejected on `4.7+`/`5.x` (or when thinking is enabled). | Omit sampling parameters and use `thinking={"type": "adaptive"}` with `output_config.effort`. |
| **`HTTP 400`** (Assistant prefill `"{"`) | Assistant message prefill is rejected on `4.6+` and `5.x`. | Remove the trailing assistant turn and use `output_config.format`. |
| **`HTTP 400`** (Thinking + forced `tool_choice`) | Setting `tool_choice` to `"any"` or `{"type": "tool"}` is invalid when thinking is active. | Use `tool_choice: "auto"` or `"none"`, or split reasoning and schema formatting into two passes. |
| **`HTTP 400`** (Microsoft Foundry) | Foundry rejects the Files API, Agent Skills, dynamic filtering, and programmatic tool calling. | Pass document content inline (base64 or text) and use standard self-hosted tools. |
| **`HTTP 404 not_found_error`** | The target model ID has reached the **`Retired`** lifecycle stage. | Migrate to a pinned **`Active`** snapshot after validating on your golden-set regression eval. |
| **`HTTP 429 enforced_spend_limit_reached`** | The organization hit its hard monthly Console spend cap. | **Do NOT retry**—halt requests immediately and alert billing. |

---

## 3. Red-Flag Phrases (Cross Out Immediately)

If an option contains any of these phrases, cross it out right away:

| Red-Flag Phrase in an Answer | Domain | Why It Is Wrong |
|---|---|---|
| *"Write `CRITICAL: NEVER DO X` in bold in the prompt"* | `D1` / `D7` | Prompts are probabilistic, not deterministic locks. Use **`PreToolUse` hooks** (`on_failure="block"`, exit code `2`) or application code gates. |
| *"Set `temperature=0.0` for bitwise determinism / valid JSON"* | `D5` / `D6` | `temperature` returns **`400`** on `4.7+`/`5.x` (and whenever thinking is enabled), and it never enforces JSON schema. Use **`output_config.format`**. |
| *"Increase `max_turns` to 50 or switch to a `1M` window"* | `D1` / `D6` | Larger windows worsen context pollution and increase cost. Use **subagent isolation**, `clear_tool_uses_20250919`, or `/clear`. |
| *"Ask the same Claude chat to review and fix its own code"* | `D4` | Same-chat self-review suffers from confirmation bias. Send the code and failed tests to a **fresh instance**. |
| *"Use Batch API for live PR checks or strict `ZDR` pipelines"* | `D2` | The Batch API has a `24h` window (blocking live SLAs) and `29`-day retention (**excluded from `ZDR`**). |
| *"Return an empty list `[]` when an API times out"* | `D8` | Returning `[]` hides an outage as "0 results." Return **`isError: true`** on timeouts and **`isError: false`** on 0 valid matches. |
| *"Drop human audits because overall accuracy is 98%"* | `D4` | **Simpson's Paradox** hides `40%` failure rates on rare cohorts. Keep **5–10% stratified audits**. |
| *"Trust MCP `ToolAnnotations` (`readOnlyHint=True`) as a security gate"* | `D8` / `D7` | `ToolAnnotations` from third-party servers are **untrusted advisory hints**, never a security boundary. |
| *"Add `minimum: 1` to the schema or parse `input_json_delta` on every chunk"* | `D6` / `D2` | Structured outputs do not enforce JSON Schema range/date business rules (validate in code post-parse), and `input_json_delta` must buffer per block index until `content_block_stop`. |

---

## 4. Domain-by-Domain Distractor Elimination (`D1`–`D8`)

| Domain | What the System Needs | Tempting Wrong Answer | Why It Breaks | Right Answer (`CCDV-F v1.1`) |
|---|---|---|---|---|
| **D1** | Fixed 5-step invoice pipeline | Autonomous ReAct agent deciding step order | Adds latency, cost, and non-deterministic audit logs. | Use a **deterministic workflow** (`output_config.format` + Python check). |
| **D1** | Vertex AI VPC residency | Claude Managed Agents + Private Service Connect | Managed Agents is unavailable on Vertex AI and Foundry. | Run a **self-hosted `claude-agent-sdk`** harness inside your GCP VPC. |
| **D2** | Streaming with `thinking` on | `break` on `content_block_stop` | Exits after `thinking` block `0` before `text` arrives. | Consume events until **`message_stop`** and read `message_delta.stop_reason`. |
| **D2** | Porting `1P` app to Microsoft Foundry | Keep Files API + Agent Skills on Foundry | Foundry rejects `1P` betas with **`HTTP 400`**. | Pass inline base64 or text and use standard self-hosted tools. |
| **D3** | Org-wide non-overridable block | Put rule in `~/.claude/settings.json` or `CLAUDE.md` | User settings have the lowest precedence, and `CLAUDE.md` is advisory. | Put the `deny` rule in **Enterprise Managed Policy** `settings.json`. |
| **D4** | Customer-facing workflow reliability | Optimize `pass@5` (`99.97%`) | `pass@5` only checks if *1 of 5* attempts passed. | Measure **`pass^k`** (all `k` succeed) and use a calibrated judge (`κ >= 0.7`). |
| **D5** | `130K`-token escalation threads | Route everything to `claude-haiku-5-5` | Hits Haiku `5.5`'s **`5x` price cliff above `100K` tokens**. | Trim below `100K` or route `>100K` prompts to **`claude-sonnet-5-5`**. |
| **D6** | Strict JSON + span Citations API | Pass `output_config.format` + `citations=True` together | These features are incompatible in one request (**`HTTP 400`**). | Use a **2-step pipeline**: cite first, then extract JSON. |
| **D7** | Summarizing untrusted URLs safely | Disable URLs, or warn in `system` prompt | Disabling breaks the product, and prompt warnings can be bypassed. | Use a **tool-less quarantine subagent**, `html.escape`, and `PreToolUse`. |
| **D8** | Shared inventory REST API across 3 apps | Local `stdio` `FastMCP` or `SKILL.md` | `FastMCP` is legacy `1.x`, `stdio` is local-only, and Skills lack live I/O. | Deploy a shared **`MCPServer`** over **Streamable HTTP** with OAuth 2.1 and `Origin` checks. |

---

## 5. Wire-Format & Response-Shape Quick Diffs

| Shape / Boundary | Correct Form (`CCDV-F v1.1`) | Common Bug / Distractor |
|---|---|---|
| **SDK Stream Completion (`D1`)** | Wait for **`ResultMessage`** (`is_error`, `num_turns`, `result`, `session_id`). | Exiting on the first `AssistantMessage` or indexing `content[0].text`. |
| **Streaming `SSE` (`D2`)** | Loop until **`message_stop`**; read `stop_reason` from **`message_delta`**. | Breaking on `content_block_stop` (drops `text` after `thinking` block `0`). |
| **Hook Return Schemas (`D1`)** | `PreToolUse` returns `{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", ...}}`, whereas `Stop` returns `{"decision": "block", "reason": "..."}`. | Returning `{"decision": "block"}` from `PreToolUse`. |
| **Tool Error Flag (`D8`)** | MCP `CallToolResult` uses **`isError`** (`camelCase`), whereas Messages API `tool_result` uses **`is_error`** (`snake_case`); both return `false` on `0` valid search hits. | Mixing `isError`/`is_error` or returning `true` on `0` search hits. |
| **Citations Offsets (`D6`)** | PDF documents emit **`page_location`** (**1-indexed** `start_page_number`), whereas plain text emits **`char_location`** (**0-indexed** `start_char_index`). | Treating PDF page numbers as 0-indexed or combining Citations with `output_config.format` (`HTTP 400`). |
