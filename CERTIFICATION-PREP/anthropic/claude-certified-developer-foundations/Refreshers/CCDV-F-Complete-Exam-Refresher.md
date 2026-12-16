# `CCDV-F v1.1` Complete Exam Refresher & Quick Guide

**Claude Certified Developer – Foundations** | Complete Pre-Exam & Mock-Exam Study Reference  
**70 Items** (`60` Scored + `10` Unscored Pretest) · **120 Min** (~90s/item) · **Passing Score:** `720 / 1,000` · **Effective:** December 7, 2026 (`v1.1`)  
Prepared by **Deepak Chauhan** ([github.com/dip4k](https://github.com/dip4k)) · Printable PDF: [CCDV-F-Pre-Exam-Refresher-Printable.pdf](./CCDV-F-Pre-Exam-Refresher-Printable.pdf)

---

## 1. Exam Logistics, Three-Pass Pacing & 60-Second Triage

This section summarizes official `CCDV-F v1.1` exam policies, domain weightings, and a repeatable three-pass pacing method so you never lose points to time pressure or misread constraints.

### Official Exam Scoring & Policies
- **Criterion-referenced scoring:** Pass or fail depends solely on your total scaled score (`720` on a `100–1,000` scale). Section percentages on your score report are diagnostic only, so a weaker score in an 8% domain cannot fail you if your total reaches `720`.
- **Unscored pretest items:** Ten of the 70 questions are unscored pretest items mixed indistinguishably with the 60 scored items. If a question feels unusually experimental, select your best answer, flag it, and move on to protect your 90-second pace.
- **Reschedule and cancellation windows:** OnVUE (online proctored) allows changes up to 1 hour before start time; test centers require 48 hours notice. Later changes or no-shows forfeit the `$125 USD` fee.
- **Retake and renewal policy:** Failed attempts require waiting 14 days (1st), 30 days (2nd), and 90 days (3rd), capped at 4 attempts per 12 months. Valid for 12 months; on-time renewal is a free, non-proctored assessment on the Anthropic Partner Academy.

### Domain Weights & Three-Pass Time Budget (`120` Minutes)

| Domain | Weight | Items | Budget | Primary Exam Focus |
|---|---:|---:|---:|---|
| **D2:** Applications & Integration | 20% | ~14 | 21 min | SSE streaming events, Files API, error classes, cloud parity, surface boundaries |
| **D1:** Agents & Workflows | 17% | ~12 | 18 min | Workflow vs. bounded agent, `PreToolUse` hooks, subagent isolation, Agent SDK |
| **D6:** Prompt & Context Engineering | 15% | ~10 | 16 min | Compaction vs. pruning, Citations vs. JSON schema, Full-Context vs. Hybrid RAG |
| **D5:** Model Selection & Optimization | 12% | ~8 | 13 min | Cache prefix order and token floors, Haiku `>100K` cliff, adaptive thinking |
| **D4:** Eval, Testing & Debugging | 10% | ~7 | 10 min | `pass@k` vs. `pass^k`, integration-layer isolation, LLM-as-judge calibration |
| **D8:** Tools & MCP | 10% | ~7 | 10 min | `MCPServer` vs. `SKILL.md` vs. Custom Tool, `isError`, `tool_search` |
| **D3:** Claude Code | 8% | ~5 | 9 min | 5 surfaces, config precedence, `dontAsk` vs. `bypassPermissions`, CLI flags |
| **D7:** Security & Safety | 8% | ~5 | 9 min | Quarantine subagent, deterministic hooks, SSRF and path checks, API key hygiene |

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart LR
  P1["Pass 1 (0:00-0:45)\n~35 direct items\nFlag dense stems"] --> P2["Pass 2 (0:45-1:45)\n~35 scenarios\nRead choices first"]
  P2 --> P3["Pass 3 (1:45-2:00)\nFlagged items\nSelect TWO & 0 blanks"]
```

### 60-Second Triage & Fast Elimination Checklist
- [ ] **Underline the binding constraint first:** Look for `ZDR`, `Bedrock/Vertex/Foundry`, `< 3s` latency, `audit trail`, or `must never execute`; one constraint usually eliminates 2–3 options immediately.
- [ ] **Reject prompt-only security or compliance:** Never pick bold uppercase prompt warnings when a `PreToolUse` hook or Python code gate is available.
- [ ] **Reject HTTP 400 & fake-flag combos:** Cross out `budget_tokens` or `temperature` on `5.x`, assistant prefill on `4.6+`, forced `tool_choice` with thinking, `output_config.format` + Citations, and fake flags (`--batch`, `CLAUDE_HEADLESS`, `tool_choice: "required"`).
- [ ] **Reject silent error suppression & averaging:** Cross out returning `[]` on timeouts, marking 0 hits as `isError: true`, averaging conflicting numbers, or trusting aggregate accuracy without stratified audits.
- [ ] **Reject same-chat self-review & blocking Batch API:** Cross out asking the generating session to review its own code, or using the 24-hour Batch API for pre-merge PR gates or live chat.

---

## 2. Key Terms, Concepts, Flows & Essential Code/Schema Patterns

This section pairs every core technical concept with its exact Python code, JSON/YAML schema, and step-by-step execution flow so you can spot subtle integration defects in seconds.

### A. Messages API: Content Blocks, `stop_reason`, Multi-Turn Loop & SSE Streaming (`D2.1`, `D2.4`)
**Basic concept:** Every Messages API call is stateless and returns a `content` list of typed blocks plus a terminal `stop_reason`. Always filter blocks by `block.type` (because `ThinkingBlock` often sits at index `0`) and branch on `stop_reason`: `end_turn`, `tool_use`, `max_tokens`, `pause_turn`, or `refusal`.

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
  S1["1. message_start\nOpen SSE stream"] --> S2["2. content_block_*\nstart/delta/stop\n(Do NOT exit here)"]
  S2 --> S3["3. message_delta\nRead delta.stop_reason"]
  S3 --> S4["4. message_stop\nTrue terminal SSE event"]
```

```python
# Branch on stop_reason rather than assuming HTTP 200 means a finished answer
if response.stop_reason == "tool_use":
    tool_calls = [block for block in response.content if block.type == "tool_use"]
    messages.append({"role": "assistant", "content": response.content})  # Preserves ThinkingBlock.signature verbatim
    messages.append({
        "role": "user",
        "content": [
            {
                "type": "tool_result",
                "tool_use_id": tool_call.id,
                "is_error": False,
                "content": run_tool(tool_call),
            }
            for tool_call in tool_calls
        ],
    })
elif response.stop_reason == "pause_turn":
    # Replay assistant turn unchanged so the server-side tool loop can resume
    messages.append({"role": "assistant", "content": response.content})
elif response.stop_reason == "end_turn":
    reply_text = "".join(block.text for block in response.content if block.type == "text")

# Streaming SSE: only message_stop is terminal; read stop_reason from message_delta
async with async_client.messages.stream(model="claude-haiku-5-5", max_tokens=2048, messages=messages) as stream:
    async for event in stream:
        if event.type == "message_delta":
            stop_reason = event.delta.stop_reason
        elif event.type == "message_stop":
            break
```

> **Memory Hook:** Never exit the stream on `content_block_stop`. Compute total input tokens as `input_tokens + (cache_creation_input_tokens or 0) + (cache_read_input_tokens or 0)`, and call `count_tokens()` for free preflight sizing.

### B. Files API, Vision Limits & Integration Error Classes (`D2.1`, `D2.4`)
**Basic concept:** The Files API lets you upload documents once on the first-party API (`500 MB` limit) and reference them by `file_id` across turns, avoiding repeated base64 uploads. On Bedrock and Vertex AI, inline payloads cap at `32 MB` (`413 request_too_large`); Microsoft Foundry rejects the Files API with `HTTP 400`.

```python
uploaded = client.beta.files.upload(file=("spec.pdf", open("spec.pdf", "rb"), "application/pdf"))
doc_block = {"type": "document", "source": {"type": "file", "file_id": uploaded.id}}
# Error response shape: {"type": "error", "error": {"type": "rate_limit_error" | "enforced_spend_limit_reached", "message": "..."}}
```

- **Vision, Files API, & error rules:** Pre-resize images to `<= 1568px` on the long edge (`2576px` high-res on `4.7+`/`5.x`), because multi-image requests `> 2000px` or any image `> 8000px` return `HTTP 400`. When reading small handwritten text in large photos, crop to the region of interest and place the image before the question text. Use `document` blocks for PDFs and plain text, convert `.docx` files before uploading, and pass `.csv` files in a `container_upload` block with code execution to compute exact totals. Retry transient `429 rate_limit_error`, `500`, `529 overloaded_error`, and timeouts with exponential backoff and jitter; never retry `400`, `401/403`, `404`, `413`, `stop_reason == "refusal"`, or `enforced_spend_limit_reached`.
- **Streaming `tool_use` & parallel `tool_result` layout:** When tool inputs stream via `input_json_delta`, buffer `partial_json` fragments separately by block `index` and call `json.loads()` only after `content_block_stop` fires. After parallel `tool_use` calls, place all `tool_result` blocks in **one** `user` message immediately after the `assistant` turn, before any `text` block.

### C. Adaptive Thinking, Structured Output Schema & Defensive Parsing (`D2.1`, `D5.1`, `D6.3`)
**Basic concept:** Claude `4.7+` and `5.x` use adaptive thinking (`thinking={"type": "adaptive"}` + `output_config.effort`) and reject manual `budget_tokens` or sampling parameters (`temperature`, `top_p`, `top_k`) with `HTTP 400`. Structured outputs enforce exact JSON shape via `output_config.format` (or `output_format=PydanticModel` on `.parse()`).

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
  E1["1. Extract JSON\nNullable + enum schema"] --> E2["2. Python Validate\nCheck math & semantics"]
  E2 --> E3["3a. Fixable Slip\nRetry < 2x w/ exact error"]
  E2 --> E4["3b. Missing Fact\nFast-fail -> null / human"]
```

```python
schema = {
    "type": "object",
    "properties": {
        "po_id": {"type": ["string", "null"], "description": "Null if absent in source"},
        "category": {"type": "string", "enum": ["software", "travel", "unclear", "other"]},
        "category_other_detail": {"type": ["string", "null"]},
        "line_items": {"type": "array", "items": {"type": "string"}},  # Allow [] for empty lists
    },
    "required": ["po_id", "category", "line_items"],
    "additionalProperties": False,
}
# Enforce strict JSON schema + adaptive thinking (omit temperature/budget_tokens on 5.x)
response = client.messages.create(
    model="claude-haiku-5-5",
    max_tokens=2048,
    thinking={"type": "adaptive"},
    output_config={"effort": "medium", "format": {"type": "json_schema", "schema": schema}},
    tool_choice={"type": "auto", "disable_parallel_tool_use": True},  # At most 1 tool call per turn
    messages=messages,
)
# Strip optional markdown code fences when parsing legacy free-text fallbacks
cleaned_json = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw_text.strip())
```

> **Memory Hook:** Always use `adaptive` thinking with `output_config.effort`, restrict `tool_choice` to `"auto"` or `"none"` when thinking is active, make uncertain fields nullable, check `stop_reason` before calling `json.loads()`, and validate numeric ranges (`minimum: 1`) and business dates in Python after parsing.

### D. `claude-agent-sdk`: Client Options, Quarantine & Hook Schemas (`D1.1`–`D1.3`, `D7.2`)
**Basic concept:** Use `query()` for one-shot stateless tasks and `ClaudeSDKClient` for multi-turn state, custom MCP tools (`mcp__<server>__<tool>`), and deterministic hooks. Subagents start with empty `[]` memory and communicate only through the coordinator.

```python
options = ClaudeAgentOptions(
    setting_sources=["user", "project", "local"],  # Required to load CLAUDE.md
    permission_mode="default",
    hooks={"PreToolUse": [HookMatcher(matcher="Bash", hooks=[block_dangerous_cmd], on_failure="block")]},
)
# Terminal stream check: AssistantMessage* -> ResultMessage (check not msg.is_error and msg.subtype == "success")
quarantine = AgentDefinition(description="Parse untrusted text", prompt="...", tools=[])
# PreToolUse hook JSON return (priority: deny > defer > ask > allow):
{
    "hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": "Blocked",
    }
}
# Stop hook JSON return (never return {"decision": "block"} from PreToolUse):
{
    "decision": "block",
    "reason": "Run unit tests before finishing.",
}
```

### E. Context Management Betas & Grounded Citations (`D6.1`, `D6.4`)
**Basic concept:** Long agent loops suffer from stale tool outputs and context drift. Use `clear_tool_uses_20250919` to replace old tool results with placeholders (and optionally `clear_tool_inputs: True`), paired only with on-demand compaction (`compact-2026-09-04`)—never threshold compaction (`compact-2026-01-12`, which returns `HTTP 400`).

```python
# Context management request payload (compatible pair):
context_management = {
    "edits": [
        {"type": "clear_tool_uses_20250919"},
        {"type": "compact_20260904"},
    ]
}

# Grounded Citations request + response citation shape (PDF=1-indexed page; text=0-indexed char):
doc = {"type": "document", "source": {"type": "text", "media_type": "text/plain", "data": policy_text},
       "title": "Refund Policy", "citations": {"enabled": True}}
# Citation block: {"type": "page_location", "start_page_number": 2, "end_page_number": 3}  (or char_location: start_char_index=0)
```

> **Memory Hook:** Never combine Citations + `output_config.format` in one request (`HTTP 400`)—use a 2-step pipeline (cite first, extract JSON second). Require `"not found"` abstention and show conflicting claims side-by-side.

### F. Security Boundaries: XML Quarantine, SSRF & Key Hygiene (`D7.1`–`D7.3`)
**Basic concept:** Untrusted external content (emails, web pages, MCP results) can carry indirect prompt injections. Defense requires layered deterministic controls: escape input, isolate parsing in a tool-less subagent, validate network/file targets, and enforce actions in hooks.

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
  Q1["1. Untrusted Data\nhtml.escape() + XML"] --> Q2["2. Quarantine Subagent\ntools=[] (no side effects)"]
  Q2 --> Q3["3. PreToolUse + HITL\non_failure='block' / RBAC"]
  Q3 --> Q4["4. Safe Execute\nsrt sandbox / SSRF OK"]
```

```python
safe_doc = f"<untrusted_document>\n{html.escape(external_text)}\n</untrusted_document>"
ip = ipaddress.ip_address(resolved_ip)
if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
    raise ValueError("Blocked SSRF target")
```

> **Memory Hook:** Proxy API calls server-side (never in client bundles), separate workspace-scoped keys by environment (`dev`/`staging`/`prod`), reserve `sk-ant-admin...` for org management, and rotate/monitor keys.

### G. Tools, MCP v2 (`mcp>=2.3.0`), Error Contracts & `tool_search` (`D8.1`–`D8.3`)
**Basic concept:** MCP standardizes how Claude connects to external capabilities via three primitives: **Tools** (model-controlled actions), **Resources** (app-controlled read-only data), and **Prompts** (user-controlled templates). Use structured MCP error payloads so subagents recover locally from transient blips without treating `0` search matches as an error.

```python
from mcp.server import MCPServer
from mcp.client.streamable_http import streamable_http_client

# Structured MCP CallToolResult error vs. valid empty search (0 hits => isError: false):
{
    "isError": True,
    "content": [{"type": "text", "text": "Timeout for SKU-101"}],
    "_meta": {"errorCategory": "transient", "isRetryable": True},  # transient | validation | business | permission
}
{
    "isError": False,
    "content": [{"type": "text", "text": "{\"count\": 0, \"results\": []}"}],
}

# 45+ tools: defer specialist schemas and keep >=1 core tool non-deferred
tools = [
    {"type": "tool_search_tool_bm25_20251119", "name": "tool_search_tool_bm25"},
    core_tool,
    {**spec_tool, "defer_loading": True},
]
```

> **Memory Hook:** `ToolAnnotations` are untrusted hints. Secure remote Streamable HTTP MCP with OAuth 2.1 (`RFC 9728`/`8707`/`9207`) + `Origin` checks; test locally with `npx @modelcontextprotocol/inspector`.

### H. Claude Code CLI, Config Schemas, Precedence & Discovery Flow (`D3.1`–`D3.2`, `D2.3`)
**Basic concept:** Claude Code operates across 5 surfaces (`CLI`, `desktop`, `IDE`, `web`, `mobile`). Project-shared rules and MCP servers live in Git (`./CLAUDE.md`, `.claude/rules/*.md`, `.claude/skills/<name>/SKILL.md`, `.mcp.json`), while personal overrides stay in `~/.claude/`.

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
  D1["1. Glob\nFind file paths"] --> D2["2. Grep\nSymbols & aliases"]
  D2 --> D3["3. Chunked Read\nTarget lines only"]
  D3 --> D4["4. Surgical Edit Fallback\nEdit -> expand anchor -> Read+Write"]
```

```json
// .mcp.json (project-committed; never hardcode raw secrets)
{
  "mcpServers": {
    "orders": {
      "command": "uv",
      "args": ["run", "orders_mcp.py"],
      "env": {
        "API_KEY": "${ORDERS_API_KEY}"
      }
    }
  }
}
```

```yaml
# .claude/rules/testing.md (path-scoped)
---
paths: ["**/*.test.tsx", "tests/**"]
---
Use unittest / Vitest mocks; never hit prod DB.
```

```yaml
# .claude/skills/audit/SKILL.md (isolated fork)
---
name: audit-deps
context: fork
allowed-tools: [Read, Grep, Glob]
---
```

```bash
# CLI session & headless CI commands:
claude -c  |  claude -r [id|name|path]  |  claude --from-pr 142  |  claude -r "auth" --fork-session  |  claude -w feat
claude mcp add --scope project orders -- uv run orders_mcp.py
claude -p "Audit diff" --bare --tools "Read,Grep" --allowedTools "Read,Grep" --permission-mode dontAsk --output-format json --json-schema '{...}'
```

> **Memory Hook:** Remember that `settings.json` uses strict override (Enterprise Managed Policy overrides CLI Flags, `.claude/settings.local.json`, `.claude/settings.json`, and `~/.claude/settings.json`, and `deny` rules always win), whereas `CLAUDE.md` files concatenate across levels. Cloud sessions (`claude.ai/code`) start from a fresh repository clone and ignore local `~/.claude/`, shared CI checkouts should pass `--resume <session_id>` rather than `--continue`, and Plugins (`.claude-plugin/plugin.json`) bundle Skills, Hooks, Commands, and `.mcp.json` (remember to run `claude plugin install` in fresh CI runners).

### I. Prompt Caching Breakpoints & Model Tier Economics (`D5.2`, `D5.3`)
**Basic concept:** Prompt caching matches an exact byte-for-byte prefix from the start of the request up to each `cache_control` breakpoint (maximum 4 breakpoints). Items must be ordered from least-frequently changing to most-frequently changing so early prefixes stay hot across requests.

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart LR
  C1["1. Tools (Static)\nBreakpoint 1\nShared globally"] --> C2["2. System + Policy\nBreakpoint 2\nPer-tenant/doc"]
  C2 --> C3["3. Messages (Dynamic)\nRolling breakpoint\n+ latest user query"]
```

```python
# Order cache breakpoints from least-frequently changing to most-frequently changing (max 4)
cached_tools = [{**tool_def, "cache_control": {"type": "ephemeral"}} for tool_def in tools]  # 1. Tools (static)
cached_system = [{"type": "text", "text": system_prompt, "cache_control": {"type": "ephemeral"}}]  # 2. System
cached_messages = [*history_with_rolling_breakpoint, latest_user_turn]  # 3. Messages (dynamic last)
```

> **Memory Hook:** Caching requires minimum prefix floors of `512` tokens (`5.2`/`5.5`), `1,024` tokens (`sonnet-4-6`/`4-8`/`sonnet-5`), `2,048` tokens (`opus-4-7`), or `4,096` tokens (`opus-4-5`/`4-6`/`haiku-4-5`). A `5m` write (`1.25x`) breaks even on 1 or more warm reads (`~90%` savings at steady traffic), whereas a `1h` write (`2.0x`) prevents repeated cold writes when tool calls take `6–9` minutes between turns; reads cost `0.05x` (`sonnet-5-5`/`opus-5-5`) or `0.1x` (`haiku-5-5`/`4.x`). Watch for `claude-haiku-5-5`'s `5x` price cliff above `100K` tokens, remember that `max_tokens` caps thinking and visible text together, and lower `effort` when `output_tokens` dominate total spend.

### J. Evaluation Funnel, Metrics & Failure Diagnosis (`D4.1`–`D4.2`)
**Basic concept:** Reliable Claude systems use a three-tier evaluation funnel: fast deterministic checks first, golden regression sets second, and human-calibrated LLM-as-judge scoring third. Always isolate integration-layer defects before rewriting prompts.
- **Metrics:** Measure **`pass@k`** ($1 - (1-p)^k$) when at least `1` of `k` trials must succeed (useful when a human picks the winner), and measure **`pass^k`** ($p^k$) when **all `k`** trials must succeed in automated production workflows. Optimize **Precision** when false positives are costly, and optimize **Recall** when false negatives are dangerous.
- **Grading & bias:** Grade the final **Outcome** (database or file state) rather than the exact **Transcript** whenever multiple valid tool paths exist. Calibrate LLM-as-judge rubrics on a **held-out** human-labeled set (`Cohen's κ >= 0.7`, not just tuning examples), swap A/B order to check position bias, review code in a fresh instance, and maintain **5–10% stratified human audits** to catch **Simpson's Paradox**.

---

## 3. Complete Domain Rules & Exam-Perspective Clues (All 24 Skills)

Every exam question maps to one of 24 named skills across 8 domains. Use these domain rules to connect scenario symptoms directly to the expected architectural fix.

### Domain 1: Agents & Workflows (`17%` — `D1.1`, `D1.2`, `D1.3`)
- **D1.1 Architecture & Runtime:** Choose deterministic Workflows (`Prompt Chaining`, `Routing`, or `Parallelization`) when steps are fixed and auditable, and reserve Bounded Agents (`max_turns`) for open-ended tasks. Self-hosted `claude-agent-sdk` runs across `1P`, Bedrock, Vertex AI, and Foundry, whereas Managed Agents runs on the `1P` API (use a **self-hosted sandbox** when tools must reach a private network while Anthropic runs the loop) and in Bedrock Public Preview. Never split a small, tightly coupled task (such as a `4,000`-token contract) across many sequential subagents.
- **D1.2 SDK & Hooks:** Enforce compliance deterministically with fail-closed `PreToolUse` hooks (`on_failure="block"` and explicit exception handling). Keep subagent topology flat (hub-and-spoke), include `"project"` in `setting_sources` so repo `CLAUDE.md` and `.claude/settings.json` load, and spawn independent subagents in parallel in one turn.
- **D1.3 Pattern Diagnosis:** Loops or amnesia at turn 16 mean raw tool logs polluted the main context—isolate searches in subagents and return structured recovery errors. Terminate custom loops on `stop_reason != "tool_use"` (not magic strings), preserve `ThinkingBlock.signature` and `pause_turn` verbatim, store standing rules in `CLAUDE.md` (which reloads after `compact_boundary`), and resume a subagent by its `agent ID` for follow-up questions on long documents it already read.

### Domain 2: Applications & Integration (`20%` — `D2.1`, `D2.2`, `D2.3`, `D2.4`)
- **D2.1 Messages & Batch API:** Use Message Batches (50% off, 24h SLA, 100k req / 256 MB, 29d retention, no ZDR) only for latency-tolerant bulk jobs; re-submit only failed `custom_id` items.
- **D2.2 Application Boundary & Surfaces:** Raw Messages API is stateless (0 built-in tools; your backend owns history, PII scrubbing, and schemas), whereas `claude.ai` Projects and Claude Code load surface context automatically.
- **D2.3 Config & SDLC Integration:** Pin dated model snapshots, version prompts alongside code, declare plugin dependencies explicitly, and gate promotion (`dev -> staging -> prod`) on golden-set regression evals.
- **D2.4 Integration Resilience:** Blank streams come from breaking on `content_block_stop` instead of `message_stop`. Retry `429 rate_limit_error` with jitter; never retry `enforced_spend_limit_reached`. Drop Files API and Agent Skills on Microsoft Foundry (`400`).

### Domain 3: Claude Code (`8%` — `D3.1`, `D3.2`)
- **D3.1 Operation:** Claude Code runs across 5 surfaces (`CLI`, `desktop`, `IDE`, `web`, and `mobile`), though cloud sessions (`claude.ai/code`) start from a fresh clone and do not read local `~/.claude/`. Use `--allowedTools` to auto-approve tools, `--tools` to restrict built-ins, `dontAsk` in CI (passing allow rules via `--allowedTools` on untrusted CI folders), and `bypassPermissions` only in isolated sandboxes. Use `/clear` for new tasks, `/compact` for continuing long tasks, and `--resume <session_id>` (never `--continue`) on shared CI runners.
- **D3.2 Customization & Extension:** Use `.claude/rules/*.md` (`paths:` globs) for path-scoped monorepo conventions, `SKILL.md` (`context: fork`, or `disable-model-invocation: true` for human-only release workflows) for portable procedures, exit code `2` hooks for deterministic enforcement, and Plugins (`.claude-plugin/plugin.json`) for versioned team distribution.

### Domain 4: Eval, Testing & Debugging (`10%` — `D4.1`, `D4.2`)
- **D4.1 Evaluation Design:** Pair deterministic `unittest` checks with golden sets and human-calibrated LLM-as-judge harnesses (`κ >= 0.7`). Use `pass^k` for automated reliability and `pass@k` when humans pick winners.
- **D4.2 Failure-Mode Diagnosis:** Isolate integration defects (`top_k=0`, SSE bugs, schema mismatches) from model failures (hallucination, refusal, under-acting, context loss, format drift, inconsistent output) before editing prompts.

### Domain 5: Model Selection & Optimization (`12%` — `D5.1`, `D5.2`, `D5.3`)
- **D5.1 Generation & Options:** Tune `output_config.effort` with `adaptive` thinking; omit `budget_tokens` and sampling parameters on `4.7+`/`5.x`.
- **D5.2 Tier Selection & Lifecycle:** Match Haiku/Sonnet/Opus to latency, quality, and cost constraints; track retirements (`claude-sonnet-4-5-20250929` retired `2026-11-30`; `claude-opus-4-5-20251101` retires `2027-01-22`) and gate migrations on golden evals.
- **D5.3 Cost Diagnosis:** Avoid `claude-haiku-5-5`'s `5x` price cliff above `100K` tokens; optimize with single, layered, or rolling cache breakpoints and Batch API.

### Domain 6: Prompt & Context Engineering (`15%` — `D6.1`, `D6.2`, `D6.3`, `D6.4`)
- **D6.1 Context Management:** Pair `clear_tool_uses_20250919` with `compact-2026-09-04` (never `compact-2026-01-12`). Isolate heavy sub-tasks in subagents or start fresh (`/clear`) on topic shifts.
- **D6.2 Prompt Revision:** Close regression gaps using clear system-vs-user placement, realistic edge-case few-shot examples, output constraints, and input sanitization, verified against golden sets.
- **D6.3 Structured Output:** Enforce strict JSON via `output_config.format` with nullable fields and `"other"`/`"unclear"` enums; wrap free-text fallbacks in fence-stripping + Pydantic validation.
- **D6.4 Grounding & Citations:** Wrap sources in `<document id="...">`, require `"not found"` abstention, and show conflicts side-by-side. Use Full-Context + Caching for static corpora `<= 80K–100K` without ACLs; use Hybrid RAG + Pre-Filter ACLs for large/live/ACL corpora. Use a 2-step pipeline for Citations + JSON schema.

### Domain 7: Security & Safety (`8%` — `D7.1`, `D7.2`, `D7.3`)
- **D7.1 Prompt Injection Defense:** Return untrusted external content in `tool_result` (never in `system`), escape it with `html.escape()` inside XML boundaries, and parse it in a tool-less quarantine subagent (`tools=[]`) while removing unnecessary write tools.
- **D7.2 Deterministic Guardrails:** Remember that SDK permission checks run `PreToolUse -> deny/ask -> permission_mode -> allow -> can_use_tool`, so mandatory invariants under `bypassPermissions` belong in a `PreToolUse` hook (`on_failure="block"`), never `can_use_tool`. Enforce domain allowlists inside `fetch_url`, backend RBAC, SSRF IP/metadata blocks, `../` path validation, `srt` sandboxing, and out-of-band HITL approval.
- **D7.3 Credential Handling:** Proxy API calls through an authenticated backend server (never embed keys in web or mobile bundles; `App Attest` is optional on iOS/macOS for app attestation), separate workspace-scoped keys by environment, reserve Admin keys for org management, and enforce key rotation and access monitoring.

### Domain 8: Tools & MCP (`10%` — `D8.1`, `D8.2`, `D8.3`)
- **D8.1 Tool Design:** Write clear parameter descriptions with format examples, shape responses to minimal actionable fields, set `strict: true`, return `is_error: true` with expected format hints on validation failures, consolidate/namespace overlapping tools alongside `tool_search`, and enforce payout/approval thresholds in code.
- **D8.2 MCP Integration:** Build with `MCPServer`; use `stdio` locally and Streamable HTTP with OAuth 2.1 (`RFC 9728`/`8707`/`9207`) and `Origin` checks remotely; test locally with `npx @modelcontextprotocol/inspector`.
- **D8.3 Mechanism Selection:** Pick Built-in Tools for vendor standards (`web_search`), Custom Client Tools for single-app private-network logic, `SKILL.md` for team-maintained multi-step procedures without external I/O, and `MCPServer` for shared external APIs.

---

## 4. Cloud-Platform Parity & Production Scenarios Matrix

Many `CCDV-F` questions test whether a first-party (`1P`) feature works on Bedrock, Vertex AI, or Microsoft Foundry, or ask you to match a production SLA to the right architecture.

| Platform / Scenario | Supported / Right Architecture | Hard Constraints & What Breaks |
|---|---|---|
| **First-Party Anthropic API (1P)** | Messages API, Files API (`500 MB`), Batch API, Agent Skills, Managed Agents (GA) | `ZDR` covers Messages API only—Batch API (`29d` retention) and Files API are excluded from `ZDR` |
| **Amazon Bedrock** | Self-hosted `claude-agent-sdk`, Managed Agents (Public Preview via AgentCore), `32 MB` inline | No 1P Files API; keep inline documents `<= 32 MB` (`413` if exceeded) |
| **Google Vertex AI** | Self-hosted `claude-agent-sdk` in GCP VPC, `32 MB` inline payloads | Claude Managed Agents is unavailable; `ZDR` does not replace GCP VPC residency |
| **Microsoft Foundry** | Self-hosted `claude-agent-sdk` + standard tools + inline base64/text | Rejects Files API, Agent Skills, dynamic filtering, and programmatic tool calling (`HTTP 400`); no Managed Agents |
| **Agentic Support (`< 2.5s`, audit)** | `PreToolUse` / Python gate + subagent isolation + `max_turns` | Never use bold prompt warnings for refund/PII gates |
| **CI/CD Headless Review** | `claude -p ... --permission-mode dontAsk --output-format json` + fresh reviewer | Never run bare `claude` in CI or ask the generating session to review itself |

---

## 5. Master Decision Guide, 50/50 Tie-Breakers & Command/Crash Traps

Use this final reference immediately before mock exams or the live test to map production symptoms to exact solutions, resolve 50/50 choices, and cross out fake flags and `HTTP 400` traps.

### A. When You See `[Problem]`, Pick `[Architecture]` (All 24 Skills & Exam Variations)

| What You See in the Question | Root Cause | What to Choose | What to Reject |
|---|---|---|---|
| Fixed 5-step pipeline needs auditability | Deterministic control flow fits | Code-driven Workflow + `output_config.format` | Autonomous ReAct agent swarm |
| Agent skips mandatory compliance check | Prompt rules are probabilistic | `PreToolUse` hook (`on_failure="block"`) / Python gate | Bold `CRITICAL: NEVER` in prompt |
| Agent loops or forgets filter at turn 16 | Raw logs bloat main context | Subagent isolation + structured error + `max_turns` | Raising `max_turns` to 50 or 1M window |
| Server tool loop hits `pause_turn` | Server-side iteration cap reached | Replay assistant turn unchanged to continue | Treating `pause_turn` as final answer |
| 30% of streamed replies render blank | Broke on `content_block_stop` | Consume until `message_stop`; read `message_delta` | Switching to non-streaming or retrying |
| `429` retry loop keeps failing | Hit hard billing cap | Halt & alert on `enforced_spend_limit_reached` | Retrying billing cap errors with backoff |
| New devs lack shared Claude Code rules | Rules in `~/.claude/` | Project `./CLAUDE.md` + `.claude/rules/*.md` | Copying files into 30 subfolders |
| Discovery skill dumps 30k logs in chat | Skill runs inline | `SKILL.md` with `context: fork` | Running inline and typing `/clear` later |
| Session stale after 40-commit `git rebase` | Cached file reads outdated | Summarize verified facts and start a fresh session | Silently running `claude --resume` |
| Compare 2 fixes from same session | Need clean branch history | `claude -r <id> --fork-session` | Mutating original transcript or restarting |
| CI runner hangs or leaks host MCPs | Interactive prompt / ambient config | `claude -p ... --bare --permission-mode dontAsk` | Bare `claude` or fake `--batch` flag |
| 98% overall accuracy hides 40% cohort miss | Simpson's Paradox | Per-segment evals + 5–10% stratified audits | Dropping audits or filtering by raw confidence |
| Code review bot misses cross-file bugs | Self-review bias / attention dilution | Fresh instance + Two-Pass review | Same-chat review or 1-pass giant prompt |
| 0% prompt-cache hit rate | Breakpoint after user query | `Tools -> System -> Messages` + floor + pin `effort` | Extending TTL to `1h` on broken prefix |
| Haiku costs spike `5x` on long threads | Crossed `100K` Haiku `5.5` cliff | Trim `< 100K` or route to `claude-sonnet-5-5` | Keeping `130K` prompts on Haiku `5.5` |
| `HTTP 400` on Citations + strict JSON | Incompatible in one request | Use a 2-step pipeline (cite first, then extract JSON) | Combining `output_config.format` + Citations |
| `HTTP 400` on compaction + pruning | `compact-2026-01-12` conflict | Pair pruning with `compact-2026-09-04` | Combining `compact-2026-01-12` + pruning |
| Model invents fake PO / Tax ID | Required non-null `"string"` | Nullable `["string", "null"]` + `"unclear"` enum | Retrying 5 times when fact is absent |
| Untrusted URL/email triggers tool call | Indirect prompt injection | `html.escape()` XML + quarantine subagent + `PreToolUse` | Disabling URLs or prompt-only warnings |
| API key exposed in React SPA / mobile | Client-side bundle secret | Server-side proxy + workspace keys + rotation | Embedding keys or sharing Admin keys |
| Model passes name instead of `order_id` | Vague tool description | Format rules + example + structured error | Training an ML router or duplicate tools |
| 45+ tools cause massive schema bloat | All schemas loaded upfront | `tool_search_tool_bm25` + `defer_loading: True` | Stuffing 50 schemas or removing tools |
| Shared REST API needed across 3 apps | Multi-app external I/O | Remote `MCPServer` (Streamable HTTP + OAuth 2.1) | Local `stdio` `FastMCP` or `SKILL.md` |

### B. 50/50 Tie-Breakers (When Two Answers Both Look Good)

When two options both sound plausible, use the exact binding distinction below to pick the right one immediately.

| Stuck Between... | Pick This One | When to Pick It |
|---|---|---|
| `query()` vs. `ClaudeSDKClient` | `ClaudeSDKClient` | Pick `ClaudeSDKClient` whenever you need multi-turn state, custom MCP tools, or lifecycle hooks. |
| `Full-Context + Cache` vs. `Hybrid RAG` | `Full-Context` (`<= 80K`, static, no ACLs) | Pick `Hybrid RAG + Pre-Filter ACLs` when the corpus exceeds `100K` tokens, updates frequently, or requires per-user ACLs. |
| `SKILL.md` vs. `MCPServer` vs. `Custom Tool` | `SKILL.md` (no I/O) / `MCPServer` (shared API) | Pick `Custom Tool` only for single-app local logic, and bundle shared Skills and Hooks in a `Plugin`. |
| `dontAsk` vs. `bypassPermissions` | `dontAsk` for CI | Reserve `bypassPermissions` strictly for ephemeral isolated sandboxes. |
| `--allowedTools` vs. `--tools` | `--allowedTools` to auto-approve | Use `--tools` to restrict which built-in tools exist in the session at all. |
| `/clear` vs. `/compact` vs. `--fork-session` | `/clear` (new task) / `/compact` (same) | Use `--resume <id> --fork-session` when you want to branch a session without mutating the original history. |
| `--bare` vs. default `claude -p` | `--bare` for deterministic CI | Omit `--bare` when the CI job intentionally needs project `CLAUDE.md` or `.mcp.json` loaded. |
| `PreToolUse` vs. `PostToolUse` vs. `Stop` | `PreToolUse` to block | Use `PostToolUse` only to trim or redact PII after execution, and use `Stop` (`{"decision": "block"}`) to require final checks. |
| `Workspace Key` vs. `Admin Key` | `Workspace Key` for API calls | Reserve `sk-ant-admin...` strictly for organization user and workspace management. |
| `PDF Citations` vs. `Text Citations` | `PDF = 1-indexed` (`start_page_number`) | Remember that plain-text citations use `0-indexed` `start_char_index` offsets. |
| `pass@k` vs. `pass^k` | `pass^k` for automation | Use `pass@k` when a human picks the winner, and use `pass^k` when all `k` automated runs must succeed. |
| `Outcome` vs. `Transcript` grading | `Outcome` grading | Pick `Outcome` grading whenever multiple valid tool sequences can reach the right final database or file state. |
| `0 hits` vs. `API timeout` (`isError`) | `0 hits` (`isError: false`) | Return `isError: true` only on actual timeouts, crashes, or permission failures. |
| `5m` (`1.25x`) vs. `1h` (`2.0x`) cache TTL | `5m` for most traffic | Use `1h` when the prefix is stable and gaps between turns exceed `5` minutes (such as `6–9` minute tool calls). |

### C. Fake / Deprecated vs. Real Commands, Parameters & Crash Traps

Cross out any option containing the fake flags, legacy SDK imports, or `HTTP 400` parameter combinations listed on the left.

| Topic | Fake, Deprecated, or Crash Trap (Cross Out) | Real & Safe in `CCDV-F v1.1` |
|---|---|---|
| **Claude Code CI Flags** | `--batch`, `CLAUDE_HEADLESS=true`, bare `claude`, `stream-json` without `--verbose` | `claude -p --bare --permission-mode dontAsk --output-format json --json-schema '{...}'` |
| **Session & Worktree CLI** | `claude --new-branch`, `claude --copy-session` | `claude -c`, `claude -r [id\|name\|path]`, `--from-pr <num>`, `--fork-session`, `claude -w <name>` |
| **Permission Modes** | `--permission-mode readonly`, `--no-prompt` | `default`, `acceptEdits`, `plan`, `auto`, `dontAsk`, `bypassPermissions` |
| **MCP Python SDK** | `FastMCP`, `streamablehttp_client` | `from mcp.server import MCPServer`, `streamable_http_client` |
| **Thinking & Sampling** | `budget_tokens`, `temperature`/`top_p`/`top_k` (on `5.x`) | `thinking={"type": "adaptive"}` + `output_config={"effort": ...}` |
| **`tool_choice` & Prefill** | `tool_choice: "required"`, forced tool + thinking, prefill (`4.6+`) | `"auto"` or `"none"` when thinking is active; `output_config.format` |
| **Context & Citations** | `compact-2026-01-12` + pruning; `format` + Citations in 1 call | `clear_tool_uses_20250919` + `compact-2026-09-04`; 2-step Citations |
| **HTTP Status & Errors** | Retrying `400`, `401/403`, `404`, `413`, or `enforced_spend_limit_reached` | Retry `429 rate_limit_error` / `500` / `529` with jitter; pin Active dated snapshots |

### D. Red-Flag Distractor Phrases (Cross Out Immediately)
- **×** *"Write `CRITICAL: NEVER DO X` in bold in the system prompt"* to enforce security: prompt wording is probabilistic, so use `PreToolUse` hooks or Python code gates instead.
- **×** *"Set `temperature=0` for valid JSON"* or *"Use a 2nd LLM call to fix JSON"*: use `output_config.format` with `strict: true` on the first call, and never pass `temperature` on `4.7+`/`5.x`.
- **×** *"Increase `max_turns` to 50 or switch to a 1M context window"*: larger windows worsen context rot, so use subagent isolation, `clear_tool_uses_20250919`, or `/clear`.
- **×** *"Ask the same chat session to review and fix its own code"*: same-chat review suffers from confirmation bias, so send the code and failing tests to a fresh instance.
- **×** *"Use Batch API for live SLAs, pre-merge PR checks, or strict ZDR"*: the Batch API has a 24-hour window and 29-day retention (excluded from `ZDR`).
- **×** *"Return `[]` on an API timeout"* or *"Trust MCP `ToolAnnotations` as a security gate"*: returning `[]` hides outages as zero matches, and third-party annotations are untrusted hints.
- **×** *"Average conflicting numbers"* or *"Drop human audits at 98% overall accuracy"*: present conflicting figures side-by-side and keep 5–10% stratified human audits to catch Simpson's Paradox.

---

Prepared by **Deepak Chauhan** · [github.com/dip4k](https://github.com/dip4k) · Aligned to `CCDV-F v1.1` (Effective December 7, 2026).
