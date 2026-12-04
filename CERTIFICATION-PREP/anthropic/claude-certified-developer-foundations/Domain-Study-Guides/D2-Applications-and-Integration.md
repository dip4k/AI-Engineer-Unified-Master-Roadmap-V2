# 🌐 Domain 2: Applications and Integration (`20%`)

🎯 **Blueprint Target:** ~12 of 60 scored items (highest-weighted domain) · 🔑 **Named Skills (`v1.1`):** `Messages API Mechanics`, `Application Boundary and Surface Behavior`, `Configuration and SDLC Integration` (Software Development Life Cycle, `SDLC`), `Integration Resilience` · 📚 **Core Modules:** [M01](../../../../01-LLM-FOUNDATIONS/README.md), [M05](../../../../05-TOOLS-API-AND-MCP/README.md), [M09](../../../../09-OBSERVABILITY-AND-SRE/README.md), [M12](../../../../12-CODING-AGENTS-AND-AI-SDLC/README.md), [M13](../../../../13-MULTIMODAL-AI/README.md)

---

## 1. Exam Scope & Objective Coverage Map

Domain 2 carries the **highest weight (`20%`)** on Claude Certified Developer — Foundations (`CCDV-F v1.1`, ~12 of 60 scored items) because production failures most often happen at the integration boundary: stopping a stream on the wrong Server-Sent Events (`SSE`) event, retrying non-retryable Hypertext Transfer Protocol (`HTTP`) `400` or spend-cap errors, overlooking cloud-provider payload caps, or assuming `claude.ai` surface behavior applies to raw Application Programming Interface (`API`) calls.

| `v1.1` Named Skill | Study Guide Section | Scenario Bank (`Scenarios.md`) | Artifact Diagnostics (`Diagnostics.md`) | Question Bank (`Questions.md`) |
|---|---|---|---|---|
| **1. Messages API Mechanics** | [Section 3](#3-core-mental-model-stateless-request-response-state-machine--streaming), [Section 4.1](#41-messages-api-mechanics), [Section 5](#5-progressive-worked-examples-python-312) | [`S05`](../Scenario-Bank/Scenarios.md#s05--streaming-multi-block-truncation-bug-d21-messages-api--sse-lifecycle), [`S06`](../Scenario-Bank/Scenarios.md#s06--overnight-50000-document-classification-d21-realtime-vs-batch--zdr) | [`AD03`](../Artifact-Diagnostics/Diagnostics.md#ad03--streaming-ui-truncates-multi-block-responses-d21-d24), [`AD11`](../Artifact-Diagnostics/Diagnostics.md#ad11--vision-28x28-patch--8000px-dimension-rejection-d21) | `Q06`, `Q07` |
| **2. Application Boundary and Surface Behavior** | [Section 4.2](#42-application-boundary-and-surface-behavior-first-party-api-vs-managed-surfaces) | [`S07`](../Scenario-Bank/Scenarios.md#s07--surface-instruction-differences--cloud-parity-d22-d24) | [`AD04`](../Artifact-Diagnostics/Diagnostics.md#ad04--mcp-client-fails-to-import--connect-d22-d23-d82) | `Q08` |
| **3. Configuration and SDLC Integration** | [Section 4.3](#43-configuration-and-sdlc-integration-versioning-prompts-schemas-and-model-pins) | [`S08`](../Scenario-Bank/Scenarios.md#s08--regulated-pipeline-model-pinning--retirement-d23-sdlc--deprecations) | [`AD04`](../Artifact-Diagnostics/Diagnostics.md#ad04--mcp-client-fails-to-import--connect-d22-d23-d82) | `Q09` |
| **4. Integration Resilience** | [Section 4.4](#44-integration-resilience-files-api--cloud-parity), [Section 7](#7-failure-modes--troubleshooting) | [`S07`](../Scenario-Bank/Scenarios.md#s07--surface-instruction-differences--cloud-parity-d22-d24), [`S09`](../Scenario-Bank/Scenarios.md#s09--retry-storm-on-400-and-429-spend-cap-d24-integration-resilience) | [`AD03`](../Artifact-Diagnostics/Diagnostics.md#ad03--streaming-ui-truncates-multi-block-responses-d21-d24), [`AD05`](../Artifact-Diagnostics/Diagnostics.md#ad05--zero-prompt-cache-reads-despite-cache_control-d24-d53) | `Q10`, `Q11` |

Before diving into code-level mechanics, verify which foundational concepts transfer from architecture work and which SDK-specific details you need to practice hands-on.

---

## 2. Prerequisites & Architect-to-Developer Transfer

Before studying Domain 2, make sure you are comfortable with:

- **HTTP status codes and exponential backoff:** Knowing why `4xx` client errors generally mean "fix your request" while `5xx` and transient `429` capacity errors benefit from jittered retries.
- **Python `anthropic>=2.14.0` Software Development Kit (`SDK`) basics:** Installing `anthropic`, creating `Anthropic()`, and using Pydantic models for structured schema validation.
- **JavaScript Object Notation (`JSON`) Schema fundamentals:** Understanding `type`, `properties`, `required`, and `additionalProperties: false`.

### Architect Foundations Knowledge That Transfers

If you have completed the Claude Certified Architect (`CCAR-P`) track or designed distributed Large Language Model (`LLM`) systems, the following architectural instincts transfer directly to `CCDV-F` Domain 2:

- **Application boundaries:** Separating what belongs in your application's backend harness (`system` prompts, workspace rules, tool execution) from what the model generates.
- **Synchronous vs. batch trade-offs:** Choosing real-time interactive APIs when sub-5-second latency or Zero Data Retention (`ZDR`) is required, versus offloading large non-urgent workloads to the Message Batches API (`50%` cost discount, `24h` window, no `ZDR`).
- **Cloud-provider deployment topology:** Recognizing that first-party Anthropic API, Amazon Bedrock, Google Vertex AI, and Microsoft Foundry differ in payload caps and feature support.

### Developer-Specific Knowledge Gaps

Unlike architecture-level exams, `CCDV-F` Domain 2 tests exact **code-level API and SDK mechanics** that require hands-on developer preparation:

- **Messages API lifecycle & headers:** Constructing valid `POST /v1/messages` payloads with `x-api-key`, `anthropic-version: 2023-06-01`, and `anthropic-beta` headers, and knowing there is no automatic `Idempotency-Key` on `/v1/messages`.
- **`AsyncAnthropic` async streaming:** Implementing `async with client.messages.stream(...)` without blocking an async event loop, and distinguishing `content_block_stop` from `message_stop` while reading `message_delta.delta.stop_reason`.
- **`response.usage` token accounting:** Tracking `input_tokens`, `output_tokens`, `cache_creation_input_tokens`, and `cache_read_input_tokens` accurately across non-cached and cached turns.
- **Error-body classification:** Differentiating transient `429 rate_limit_error` (retry with jittered backoff) from hard `429 enforced_spend_limit_reached` (halt and alert immediately), as well as `400` incompatibilities (`budget_tokens` on `4.7+`/`5.x`, assistant prefill on `4.6+`).
- **Files API & cloud parity:** Using `files-api-2025-04-14` on the first-party API while avoiding `400` failures on Microsoft Foundry or `32 MB` payload rejections on Bedrock and Vertex AI.

With those prerequisites in place, let us anchor your intuition around the single mental model that governs every Messages API call.

---

## 3. Core Mental Model: Stateless Request-Response State Machine & Streaming

Every Messages API integration is a **stateless request/response state machine**. Unlike a chat User Interface (`UI`) that stores conversation history for you, `POST /v1/messages` requires your application to send the full `messages` array on every turn—strictly alternating between `user` and `assistant` turns and starting with `user`.

When streaming is enabled (`stream=True`), the response arrives as a sequence of typed `SSE` events across one or more content blocks (for example, `thinking` at `index=0`, `text` at `index=1`, and `tool_use` at `index=2`). Think of `content_block_stop` as finishing a single paragraph inside a multi-part letter, whereas `message_stop` means the entire letter is finished and sealed. Your application must never stop at `content_block_stop`; instead, it must accumulate every block until `message_stop` and read `stop_reason` from `message_delta`.

```mermaid
---
config:
  fontFamily: "Arial, sans-serif"
---
sequenceDiagram
    participant App as "Python Application"
    participant API as "Anthropic<br/>Messages API"
    App->>API: "POST /v1/messages (stream=True)"
    API-->>App: message_start
    API-->>App: "content_block_start<br/>(index=0, thinking or text)"
    API-->>App: content_block_delta
    API-->>App: "content_block_stop<br/>(index=0 - NOT end of response)"
    API-->>App: "content_block_start<br/>(index=1, text or tool_use)"
    API-->>App: content_block_delta
    API-->>App: "content_block_stop (index=1)"
    API-->>App: "message_delta (stop_reason:<br/>end_turn / tool_use / max_tokens)"
    API-->>App: "message_stop (Terminal Event)"
```

Now that the core streaming and turn-taking mental model is clear, let us examine the exact headers, payload rules, schemas, and cloud boundaries you must implement in production.

---

## 4. Concepts & Technical Deep Dives

### 4.1 Messages API Mechanics

#### Client-Server Architecture & API Authentication Headers
Every Messages API call follows a standard client-server HTTPS boundary (`POST /v1/messages`) where your **server-side backend** holds credentials and constructs requests:

- **`x-api-key`:** Authenticates your organization/workspace. Always store it in a server-side secrets manager or environment variable—never embed it in browser JavaScript, mobile apps, or Git repositories.
- **`anthropic-version: 2023-06-01`:** Required protocol version header sent automatically by the official Python and TypeScript SDKs (and required explicitly when using raw `curl` or `httpx`).
- **`anthropic-beta`:** Comma-separated opt-in header for beta capabilities (for example, `files-api-2025-04-14` for the Files API or `context-management-2025-06-27` for context editing).
- **No `Idempotency-Key` on `/v1/messages`:** The official Python SDK (`anthropic>=2.14.0`) does **not** attach an `Idempotency-Key` header on `/v1/messages`. Applications must handle deduplication at the business-logic layer if a timeout leaves request state ambiguous. ([Streaming Messages](https://platform.claude.com/docs/en/build-with-claude/streaming))

#### Message Structure & Tool-Use Turn Rules
Because `POST /v1/messages` is completely stateless, Anthropic's servers do not remember what you or Claude said two seconds ago. Your application must store the conversation locally and resend the entire `messages` history on every turn, keeping `user` and `assistant` roles strictly alternating.

- **Stateless `messages` array:** Every request carries a top-level `system` prompt (optional), `messages` (strictly alternating `user` -> `assistant` -> `user`), and execution parameters (`max_tokens`, `thinking`, `output_config`, `cache_control`).
- **Assistant prefill removal (`4.6+`):** Sending a trailing `assistant` message to "prefill" the start of Claude's reply returns **HTTP `400`** on Claude `4.6+` and `5.x`. Use `output_config={"format": ...}` or explicit `system` instructions instead.
- **Adaptive thinking (`4.7+` / `5.x`):** Claude `4.7+` and `5.x` reject legacy `thinking={"type": "enabled", "budget_tokens": ...}` with **HTTP `400`**. Use `thinking={"type": "adaptive"}` paired with `output_config={"effort": "low" | "medium" | "high" | "xhigh" | "max"}`.
- **Tool-use handshake:** When Claude returns `stop_reason == "tool_use"`, its `assistant` message contains one or more `tool_use` blocks, each with a unique `id`. Your code must execute those tools and send a **new `user` turn** whose `tool_result` blocks reference **every single `tool_use_id`** before any new `text` block. Dropping an ID or breaking `user`/`assistant` alternation triggers an immediate HTTP `400`. To restrict Claude to **at most one** tool call per turn when your loop cannot handle concurrent calls, set `tool_choice={"type": "auto", "disable_parallel_tool_use": True}`.
- **Content-block indexing trap:** Never assume `response.content[0]` is a `TextBlock`. With `thinking` enabled or during `tool_use`, `content[0]` may be a `ThinkingBlock` or `ToolUseBlock`—always filter by `block.type`.

```python
# Restrict Claude to at most one tool call per turn and filter blocks safely
response = client.messages.create(
    model="claude-sonnet-5-5",
    max_tokens=1024,
    # disable_parallel_tool_use prevents concurrent tool_use blocks when your loop handles one at a time
    tool_choice={"type": "auto", "disable_parallel_tool_use": True},
    tools=[lookup_order_schema],
    messages=messages,
)
# Never assume response.content[0] is text or tool_use; ThinkingBlock may appear first
tool_calls = [block for block in response.content if block.type == "tool_use"]
```

#### `Anthropic` Client & `messages.create()` Parameter Reference
Every Messages API request (`client.messages.create`, `.stream`, or `.parse`) uses these core parameters:

| Parameter | What It Means | Accepted Values / Types |
|---|---|---|
| `model` | Exact Claude model ID for inference. | Dated snapshot string (for example, `"claude-sonnet-5-5"` or `"claude-haiku-5-5"`). |
| `max_tokens` | Hard ceiling on generated output tokens (includes thinking tokens). | Positive `int` (up to `128,000` on `5.x` models). |
| `system` | Durable instructions, persona, and schema/safety rules. | `str` or `list[dict]` of text blocks (supports `cache_control` breakpoints). |
| `messages` | Stateless conversation history in strict role alternation. | `list[dict]` alternating `"user"` and `"assistant"` turns (no trailing assistant prefill on `4.6+`/`5.x`). |
| `tools` | Custom JSON-schema tools or server tools available to Claude. | `list[dict]` with `name`, `description`, `input_schema` (`additionalProperties: False`), and optional `strict: True`. |
| `tool_choice` | Controls whether and how Claude invokes tools. | `{"type": "auto" \| "any" \| "none"}` or `{"type": "tool", "name": "..."}`; add `"disable_parallel_tool_use": True` for at most 1 call/turn. |
| `thinking` | Enables adaptive reasoning on `4.7+`/`5.x` models. | `{"type": "adaptive"}` (legacy `budget_tokens` returns `HTTP 400` on `4.7+`/`5.x`). |
| `output_config` | Configures reasoning depth and strict JSON schema decoding. | `{"effort": "low" \| "medium" \| "high" \| "xhigh" \| "max", "format": {"type": "json_schema", "schema": ...}}`. |
| `citations` | Enables span-level source citations (incompatible with `output_config.format`). | `{"enabled": True}` on document-backed requests. |
| `cache_control` | Marks a prompt-cache breakpoint (`Tools -> System -> Messages` order). | `{"type": "ephemeral"}` or `{"type": "ephemeral", "ttl": "5m" \| "1h"}`. |

#### Why You Must Always Inspect `stop_reason` After HTTP 200
An HTTP `200 OK` only means the API server processed your request without a transport or validation error; it does **not** guarantee that Claude finished answering your question. The model can still stop early because it hit your token ceiling (`max_tokens`), paused to call a tool (`tool_use`), or triggered a safety refusal (`refusal`), so your code must always branch on `stop_reason`:

- `end_turn`: The model completed its response naturally.
- `max_tokens`: Output hit your `max_tokens` ceiling and was truncated mid-thought—raise `max_tokens` or paginate.
- `tool_use`: The model paused to request one or more tool calls; execute them and append `tool_result` blocks in the next `user` turn.
- `pause_turn`: A server-side tool loop (such as web search or code execution) paused after reaching an internal turn limit; append the `assistant` response `content` unchanged to `messages` and continue the loop so Claude can finish.
- `stop_sequence`: The model emitted one of your configured `stop_sequences`.
- `refusal`: A safety classifier or policy boundary refused the request.

```python
# INVALID: assumes HTTP 200 means a complete text reply and ignores stop_reason
# reply_text = response.content[0].text  # Crashes on ThinkingBlock and hides truncation!

# VALID: branch on stop_reason and filter blocks by type
if response.stop_reason == "tool_use":
    tool_calls = [block for block in response.content if block.type == "tool_use"]
elif response.stop_reason == "max_tokens":
    # Truncated output can produce invalid JSON or incomplete answers
    raise RuntimeError("Response truncated; increase max_tokens or paginate.")
elif response.stop_reason == "pause_turn":
    # Replay server-side tool loop turn unchanged so the API can resume
    messages.append({"role": "assistant", "content": response.content})
elif response.stop_reason == "refusal":
    handle_policy_refusal(response)
```

**Why valid is better:** Reading `response.content[0].text` crashes whenever `ThinkingBlock` is first and silently displays half-finished answers when `stop_reason == "max_tokens"`; branching on `stop_reason` and filtering by `block.type` handles truncation, tool loops, and refusals safely.

#### Guaranteed Structured Outputs via Constrained Decoding (`anthropic>=2.14.0`)
Prompting alone cannot guarantee valid JSON under complex nesting, so Structured Outputs use **constrained decoding**—the sampler masks out any token that would violate your compiled JSON Schema grammar. Setting `additionalProperties: false` on every object schema prevents the model from inventing unrequested keys, ensuring deterministic downstream parsing:

- On `client.messages.create()`, pass `output_config={"format": {"type": "json_schema", "schema": ...}}` (with `strict: true` / `additionalProperties: false`).
- On `client.messages.parse()` or `client.messages.stream()`, pass `output_format=YourPydanticModel` and read `response.parsed_output`.
- 🚨 **Verified Anthropic constraint:** `output_config={"format": ...}` is **incompatible with Citations**—combining both in the same request returns HTTP `400`. ([Structured Outputs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs))

```python
from pydantic import BaseModel


class Invoice(BaseModel):
    """Structured schema enforced via constrained decoding."""

    invoice_id: str
    total_usd: float


# Constrained decoding guarantees response.parsed_output matches Invoice
response = client.messages.parse(
    model="claude-sonnet-5-5",
    max_tokens=512,  # Must be large enough to emit the full JSON object without truncation
    messages=[{"role": "user", "content": "Extract invoice INV-42 ($149.99)."}],
    output_format=Invoice,  # SDK compiles Invoice into output_config["format"]
)
```

#### Vision Sizing & Token Mechanics
Claude processes images in **`28 x 28` pixel patches** (~1 token per patch), governed by the token formula **`ceil(w / 28) * ceil(h / 28)`**. Images larger than **`1568px`** on the long edge (or `2576px` on `4.7+`/`5.x` high-res modes) are automatically downscaled server-side before inference, wasting upload bandwidth without improving Optical Character Recognition (`OCR`) accuracy. Images exceeding **`8000px`** on either dimension (or `> 2000px` when sending many images in one request) are rejected with **HTTP `400`**. Pre-resize images client-side so the long edge is **`<= 1568px`** while preserving aspect ratio.

| Input Image | Patch Calculation (`ceil(w/28) * ceil(h/28)`) | Billed Image Tokens & Bandwidth Impact |
|---|---|---|
| **`4000 x 3000` raw upload** | Server auto-downscales to `1568 x 1176` (`56 * 42` patches) | **`2,352` tokens** (`~3–5 MB` wasted upload; zero `OCR` gain over pre-resized) |
| **`1568 x 1176` pre-resized** | `ceil(1568/28) * ceil(1176/28) = 56 * 42` *(max `1568 x 1568` square = `3,136` tokens)* | **`2,352` tokens** (`~350 KB` upload; identical model detail) |

```python
image_block = {
    "type": "image",
    "source": {"type": "base64", "media_type": "image/jpeg", "data": b64_resized_bytes},
}
```

#### Prompt Caching in the Messages API
When your application repeatedly sends identical long system instructions, tool schemas, or shared policy documents, **prompt caching** lets Anthropic's servers reuse the Key-Value (`KV`) cache from prior requests instead of recomputing it, cutting input token cost by up to `90%`–`95%` and reducing Time to First Token (`TTFT`). You can enable caching in two ways:
- **Automatic Caching:** Pass top-level `cache_control={"type": "ephemeral"}` on `client.messages.create(...)` so the API automatically places and advances a cache breakpoint on the latest cacheable block.
- **Explicit Breakpoints:** Attach `"cache_control": {"type": "ephemeral"}` (or `{"type": "ephemeral", "ttl": "1h"}`) to specific blocks in the fixed prefix order **`Tools -> System -> Messages`** (up to `4` breakpoints). Static prefixes must meet the model's minimum token floor (for example, `512` tokens on Claude `5.5` models) or caching will not activate. *(See [D5: Cost Diagnosis and Layered Prompt Caching](./D5-Model-Selection-and-Optimization.md#43-cost-diagnosis-and-layered-prompt-caching) for full multiplier tables and break-even math.)*

#### Realtime Messages API vs. Message Batches API

| Dimension | Realtime Messages API | Message Batches API |
|---|---|---|
| **Latency / Service Level Agreement (`SLA`)** | Interactive (seconds, supports `SSE` streaming). | Asynchronous within a **24-hour** processing window (no streaming). |
| **Scale Limits** | Single request per HTTP call. | Up to **100,000 requests** or **256 MB** per batch. |
| **Pricing** | Standard per-token rate. | **50% cost discount** on input and output tokens (stacks with prompt caching). |
| **Data Retention & Zero Data Retention (`ZDR`)** | Eligible for `ZDR` agreements. | **29-day result retention**; **excluded from `ZDR`**. |

```python
# Message Batches API: 50% cost discount, 24h async window, 29-day retention (excluded from ZDR)
batch = client.messages.batches.create(
    requests=[{
        "custom_id": "doc-001",  # Required correlation ID to match async results to inputs
        "params": {
            "model": "claude-sonnet-5-5",
            "max_tokens": 512,
            "messages": [{"role": "user", "content": "..."}],
        },
    }]
)
```

([Batch Processing](https://platform.claude.com/docs/en/build-with-claude/batch-processing))

With single-request API mechanics in place, the next question is where your application's code ends and Claude's product scaffolding begins.

---

### 4.2 Application Boundary and Surface Behavior: First-Party API vs. Managed Surfaces

A frequent source of production surprises—and `CCDV-F` exam questions—is that **different Claude surfaces wrap the model in different harnesses**, and your backend owns the **application boundary** completely. Knowing what happens automatically on a managed surface versus what your own code must enforce prevents silent regressions when moving from prototype to production:

| Surface / Runtime | Hidden Harness & Auto-Loaded Rules | Session & Schema Ownership | What Crosses the Application Boundary |
|---|---|---|---|
| **`claude.ai` / Claude Desktop** | Injects Anthropic's product system prompt, built-in web/file tools, and memory. | Anthropic manages session history and UI rendering. | User messages, uploaded files, and configured Model Context Protocol (`MCP`) connectors. |
| **Claude Code (`CLI` / `IDE`)** | Auto-loads `CLAUDE.md`, `.claude/rules/*.md`, `.claude/settings.json`, `.mcp.json` (shared `MCP` tool server configs), and built-in file/bash tools. | Claude Code manages session history, compaction, and tool approvals. | Repository files, shell outputs, and `MCP` tool payloads. |
| **`claude-agent-sdk`** | Provides built-in tools and agent loop, **but omits `CLAUDE.md` / `settings.json` unless `setting_sources` (e.g., `["project"]`) is passed in `ClaudeAgentOptions`**. | SDK manages turn history (`ClaudeSDKClient`); your code supplies hooks and schemas. | Only the `system_prompt`, tools, `setting_sources`, and `messages` you configure. |
| **Raw Messages API (`client.messages.create`)** | **Zero** hidden scaffolding, zero auto-loaded `CLAUDE.md`, and zero built-in tools. | Your backend persists `messages`, enforces `output_config.format`, and runs all tools. | Only what your server explicitly serializes into `system`, `messages`, `tools`, and `files`. |

Three boundary rules govern almost every Domain 2 surface and schema question:
- **Explicit Boundary Control in Backend Services:** A browser Single-Page Application (`SPA`) or mobile client must **never** hold `x-api-key` or call `POST /v1/messages` directly. Route requests through your server-side backend, which injects credentials from a secrets manager, strips untrusted client-supplied `system` overrides, loads workspace rules (such as `.claude/rules/style.md`) from disk if needed, and validates outputs against your schema before returning data to the client.
- **Schema & Session Decisions at the Boundary:** When moving a workflow from Claude Code or `claude.ai` into an automated microservice, do **not** rely on conversational session memory or prose formatting instructions. Persist normalized turn history in your own database (trimming stale tool payloads), and enforce `output_config={"format": ...}` or `.parse(output_format=...)` at the API boundary so downstream systems receive guaranteed JSON.
- **`Anthropic()` vs. `AsyncAnthropic()`:** Use synchronous `Anthropic()` in Command-Line Interface (`CLI`) scripts, batch workers, or standard threaded web handlers. In asynchronous services (`FastAPI`, `aiohttp`, or `asyncio` worker pools), always use `AsyncAnthropic()` with `await` / `async with client.messages.stream(...)` so network Input/Output (`I/O`) never blocks the event loop.

```python
from pathlib import Path
from anthropic import AsyncAnthropic


async def handle_support_request(user_query: str, session_history: list[dict]) -> str:
    """Load workspace rules explicitly and call the raw Messages API asynchronously."""
    # Raw Messages API does not auto-load CLAUDE.md or .claude/rules/; read them explicitly
    style_rules = Path(".claude/rules/style.md").read_text(encoding="utf-8")
    # Use AsyncAnthropic in async services so network I/O never blocks the event loop
    client = AsyncAnthropic()  # Reads ANTHROPIC_API_KEY from server environment
    messages = [*session_history, {"role": "user", "content": user_query}]
    response = await client.messages.create(
        model="claude-sonnet-5-5",
        max_tokens=512,
        system=style_rules,
        messages=messages,
    )
    # Filter by block.type because ThinkingBlock may precede TextBlock
    return "".join(block.text for block in response.content if block.type == "text")
```

> **Exam Perspective:** If a scenario says *"A prompt worked in Claude Code but ignores coding standards when called from a Python microservice,"* the root cause is that the raw Messages API does not auto-load `CLAUDE.md` or `.claude/rules/`—your backend must load and pass them explicitly.

Once your backend boundary is cleanly separated from client surfaces, you need to govern prompts, schemas, and model versions across environments.

---

### 4.3 Configuration and SDLC Integration: Versioning Prompts, Schemas, and Model Pins

Treat prompts, tool schemas, `CLAUDE.md`, `settings.json`, and plugin manifests with the same rigor as application code across your Software Development Life Cycle (`SDLC`):

1. **Isolate `dev` / `staging` / `prod` Environments & Pin Model Snapshots:** Maintain separate workspaces, API keys, and spend caps per environment so runaway `dev` tests cannot exhaust `prod` rate limits or budgets. Pin exact model snapshot IDs in `staging` and `prod` (for example, tracking retirements such as **`claude-sonnet-4-5-20250929` retired on `2026-11-30`**) rather than relying on unpinned floating aliases in schema-sensitive pipelines.
2. **Version Prompts, Schemas, `CLAUDE.md`, and `settings.json` in Git:** Store `CLAUDE.md` (persistent project instructions), `.claude/settings.json` (team-shared permissions and hooks), prompt templates, and tool JSON schemas alongside the Python code that calls them, decoupling prompt and schema definitions from business logic so you can refactor or A/B test without rewriting orchestration code. Keep personal overrides in `.claude/settings.local.json` (excluded from Git via `.gitignore`) rather than modifying shared `.claude/settings.json` so one developer's local experiment never leaks to teammates or `CI`.
3. **Manage Plugin Dependencies & `.mcp.json` Explicitly:** When teams share skills, hooks, slash commands, and `MCP` servers as a versioned **Claude Code Plugin** (`.claude-plugin/plugin.json`), pin explicit plugin versions and declare required `MCP` servers in `.mcp.json` using `${ENV_VAR}` placeholders (so each developer's machine or `CI` runner injects its own API tokens at runtime instead of committing secrets to Git). Updating a plugin version or `settings.json` rule affects every downstream developer and headless `CI` runner that consumes it, so test plugin updates on a branch before rolling them out org-wide.
4. **Gate Merges in Continuous Integration / Continuous Deployment (`CI/CD`):** Run deterministic `unittest` schema/tool checks, deprecated-parameter linters (catching legacy `thinking={"type": "enabled", "budget_tokens": ...}` or trailing `assistant` prefill before `5.x` upgrades), headless `claude -p "..." --permission-mode dontAsk` checks (`-p` runs non-interactively in `CI`, and `dontAsk` auto-denies any tool not explicitly pre-approved so jobs never hang), and golden regression evaluations on every Pull Request (`PR`), then promote changes through `dev` -> `staging` -> canary `prod` rollouts.

| Configuration Change | Effect on Local Dev | Effect on Headless `CI` | Effect on Staging / Prod Microservice |
|---|---|---|---|
| **Edit `CLAUDE.md` or `.claude/rules/`** | Loaded automatically by Claude Code on next session. | Loaded automatically by `claude -p` in `CI`. | **No effect** unless your backend explicitly reads those files from disk. |
| **Edit `.claude/settings.json` (e.g., `allow`/`deny` or hooks)** | Changes permissions and hooks for all teammates after `git pull`. | Enforced in `CI` (note: `auto` and `bypassPermissions` are ignored in repo `settings.json`). | **No effect** on raw Messages API services; `claude-agent-sdk` requires `setting_sources=["project"]`. |
| **Update `.claude-plugin/plugin.json` or `.mcp.json`** | Updates shared skills, hooks, and `MCP` servers for all plugin consumers. | Breaks `CI` immediately if a required `${ENV_VAR}` or `MCP` dependency is missing. | **No effect** unless the production runtime connects to the same `MCP` server. |
| **Bump pinned `model` ID (e.g., `4.5` -> `5.5`)** | Immediate behavior shift if developer config uses the same pin. | Triggers golden-eval and deprecation gates on the `PR`. | Can trigger **`HTTP 400`** if legacy `budget_tokens` or assistant prefill remain in requests. |

```json
// .claude-plugin/plugin.json: pin team plugin version and declare dependencies cleanly
{
  "name": "payments-sdlc-kit",
  "version": "1.4.0",
  "description": "Shared compliance hooks, PR review skill, and Jira MCP config",
  "mcpServers": "./.mcp.json"
}
```

> **Exam Perspective:** When a question asks how a configuration change affects each environment, trace **which runtime actually reads that artifact**: `CLAUDE.md`, `.claude/settings.json`, and plugins govern Claude Code (and `claude-agent-sdk` only when `setting_sources` is configured), whereas raw Messages API microservices are governed solely by your backend code, environment variables, and pinned `model` IDs.

Even with clean `CI/CD` gates, live network calls and multi-cloud deployments will encounter transient failures, large files, and provider-specific caps.

---

### 4.4 Integration Resilience, Files API, & Cloud Parity

The official Python SDK (`anthropic>=2.14.0`) defaults to **`max_retries=2`** and **`timeout=600.0`** seconds (and does **not** send an `Idempotency-Key` header on `/v1/messages`). Custom retry wrappers must distinguish permanent client/policy errors from transient capacity errors:

| HTTP Status / Exception | Root Meaning | Correct Production Recovery |
|---|---|---|
| `400 BadRequestError` | Invalid payload (e.g., `budget_tokens` on `4.7+`/`5.x`, assistant prefill on `4.6+`, image `> 8000px`, retired model, `output_config.format` + Citations, unsupported cloud feature) | **Do not retry.** Fix request construction and alert engineering. |
| `401` / `403` | Invalid API key or insufficient workspace permissions | **Do not retry.** Rotate/fix credentials and check workspace role. |
| `429 RateLimitError` | Either transient Requests Per Minute (`RPM`) / Input Tokens Per Minute (`ITPM`) / Output Tokens Per Minute (`OTPM`) burst **or** `enforced_spend_limit_reached` | Retry with exponential backoff + jitter **only** for transient rate limits; **halt and alert immediately** on `enforced_spend_limit_reached`. |
| `529 overloaded_error` / mid-stream `error` | Upstream capacity saturation | Retry with exponential backoff + jitter, or fail over to a secondary model/region. |
| `APITimeoutError` | Request exceeded client timeout | Retry idempotent calls with bounded backoff; enable `stream=True` for long outputs. |

([Rate Limits](https://platform.claude.com/docs/en/api/rate-limits))

**Streaming Event & Terminal-Event Defects:** When debugging degraded streaming code, verify two invariants first: (1) the consumer must accumulate all `content_block_delta` chunks until **`message_stop`** rather than exiting on `content_block_stop` (which only closes one block, such as `thinking` at `index=0`), and (2) it must read `stop_reason` from **`message_delta`** and discard partial buffers if a mid-stream `event: error` (`overloaded_error`, `529`) arrives without `message_stop`.

```python
from anthropic import RateLimitError


# INVALID: exits SSE stream on content_block_stop and retries enforced_spend_limit_reached
def broken_stream_and_retry(stream_events, rate_limit_error: RateLimitError):
    """Demonstrate premature SSE termination and futile spend-limit retries."""
    accumulated_text = []
    for stream_event in stream_events:
        if stream_event.type == "content_block_delta" and stream_event.delta.type == "text_delta":
            accumulated_text.append(stream_event.delta.text)
        elif stream_event.type == "content_block_stop":
            # Bug: content_block_stop only ends one block (e.g., ThinkingBlock at index 0)
            break
    if isinstance(rate_limit_error, RateLimitError):
        return "retry_with_backoff"  # Bug: retries even when spend cap is exhausted


# VALID: consumes SSE until message_stop, reads message_delta.delta.stop_reason, and halts on spend limit
def resilient_stream_and_retry(stream_events, rate_limit_error: RateLimitError | None = None):
    """Consume full SSE stream to message_stop and halt immediately on enforced spend limits."""
    accumulated_text = []
    final_stop_reason = None
    for stream_event in stream_events:
        if stream_event.type == "content_block_delta" and stream_event.delta.type == "text_delta":
            accumulated_text.append(stream_event.delta.text)
        elif stream_event.type == "message_delta":
            # Terminal stop_reason arrives on message_delta, not content_block_stop
            final_stop_reason = stream_event.delta.stop_reason
        elif stream_event.type == "message_stop":
            break
    if rate_limit_error is not None:
        error_payload = str(rate_limit_error)
        if "enforced_spend_limit_reached" in error_payload:
            # Spend cap is a hard policy stop; retrying wastes calls until billing/limit is raised
            raise rate_limit_error
        return "retry_with_backoff"
    return "".join(accumulated_text), final_stop_reason
```

**Why valid is better:** Waiting for `message_stop` and reading `message_delta.delta.stop_reason` prevents truncating multi-block responses right after an initial `ThinkingBlock`, while checking for `enforced_spend_limit_reached` avoids futile retry storms against a hard workspace billing cap.

#### Files API (`file_id` Semantics), Multi-Format Ingestion & Cloud-Provider Parity
When an application asks multiple follow-up questions about the same large PDF, image, or plain-text file, re-sending base64 bytes on every turn wastes upload bandwidth and slows down requests. On the **first-party Anthropic API**, you can upload the file once via the **Files API (`files-api-2025-04-14`, up to `500 MB`)** and reference its `file_id` across subsequent turns.

Crucially, `file_id` is an **opaque, workspace-scoped server reference**—it is **not** a local filesystem path or Uniform Resource Locator (`URL`), so you cannot pass `file_id` to Python's `open()` or local shell tools; it is valid only inside Anthropic Messages API `document` or `image` content blocks within the same workspace. Common multi-format ingestion bugs include omitting the `files-api-2025-04-14` beta header (sent automatically when you use `client.beta.files.*` in the SDK), sending an image Multipurpose Internet Mail Extensions (`MIME`) type such as `image/png` inside a `"type": "document"` block instead of `"type": "image"`, passing an unresized `> 8000px` image, or sending `file_id` to Amazon Bedrock, Google Vertex AI, or Microsoft Foundry (which only accept inline/cloud payloads):

```python
uploaded = client.beta.files.upload(file=("contract.pdf", pdf_bytes, "application/pdf"))
doc_block = {"type": "document", "source": {"type": "file", "file_id": uploaded.id}}
# Clean up the workspace-scoped file once processing completes
client.beta.files.delete(uploaded.id)
```

| Multi-Format Ingestion Case | Correct Content Block & API Pattern | Common Defect That Triggers `400` or Bad Output | Recovery / Fix |
|---|---|---|---|
| **PDF (`application/pdf`)** | `{"type": "document", "source": {"type": "file", "file_id": ...}}` (with `files-api-2025-04-14`) | Sending > `32 MB` inline on Bedrock/Vertex or > `100` visual pages on Vertex | Use Files API on 1P Anthropic API (`<= 500 MB`) or split/pre-extract pages on Bedrock/Vertex |
| **Images (`image/png`, `image/jpeg`, `image/webp`)** | `{"type": "image", "source": {"type": "file", "file_id": ...}}` (resized `<= 1568px`) | Placing an `image/png` `file_id` inside `"type": "document"` or exceeding `8000px` per edge | Match `"type": "image"` to image MIME types and downscale edges before upload |
| **Plain Text / Markdown (`text/plain`)** | `{"type": "document", "source": {"type": "file", "file_id": ...}}` or inline `<document>` text | Assuming `file_id` works across different workspaces or passing `file_id` to `open()` | Upload inside the target workspace and keep `file_id` strictly inside API `source` blocks |
| **Unsupported Binary (`.docx`, `.xlsx`, `.pptx`)** | Pre-extract text/tables or convert to PDF before calling `client.beta.files.upload()` | Uploading raw `.xlsx`/`.docx` directly expecting native binary parsing | Convert Office documents to `text/plain`, `application/json`, or `application/pdf` in Python first |

([Vision & PDF Support](https://platform.claude.com/docs/en/build-with-claude/pdf-support))

If you deploy on **Amazon Bedrock**, **Google Vertex AI**, or **Microsoft Foundry**, check feature parity carefully before writing code:

| Capability | First-Party Anthropic API | Amazon Bedrock / Google Vertex AI | Microsoft Foundry |
|---|---|---|---|
| **Files API (`500 MB`)** | Supported (`files-api-2025-04-14`). | Not supported (use inline payloads or cloud-bucket references). | **Returns `400`** (unsupported). |
| **Inline PDF / Document Cap** | `128 MB` inline PDFs; up to `600` pages on 1M-context models (`100` on 200K). | **`~32 MB`** payload cap; Vertex caps at **`100` visual pages**. | Standard inline limits; verify model-specific cap. |
| **Agent Skills / Dynamic Filtering / Programmatic Tool Calling** | Supported. | Verify per-feature General Availability (`GA`) status. | **Returns `400`** on Files API, Agent Skills, dynamic filtering, and programmatic tool calling. |

> **Exam Perspective:** In Domain 2 debugging items, always check three things first: (1) does the streaming loop wait for `message_stop` and read `message_delta.stop_reason`, (2) does the retry handler halt on `400` and `429 enforced_spend_limit_reached`, and (3) is the code attempting `files-api-2025-04-14` or `file_id` on Bedrock, Vertex AI, or Microsoft Foundry?

With the full API contract, surface boundaries, `SDLC` controls, and cloud parity limits established, let us translate these rules into runnable Python `3.12+` code.

---

## 5. Progressive Worked Examples (Python 3.12+)

With those API mechanics, surface boundaries, and cloud parity limits in mind, let us put them into practice with three Python examples—first a minimal structured-output call, then a resilient synchronous streaming handler, and finally an `AsyncAnthropic` async stream with `response.usage` token accounting—followed by a secondary TypeScript parity reference.

### Hands-On Labs: Streaming, Structured Outputs, and Batch API Exercises

| Lab Notebook | Prerequisites | Expected Outcomes |
|---|---|---|
| [`D2-Applications-and-Integration-Practice.ipynb`](../Notebooks/D2-Applications-and-Integration-Practice.ipynb) | Python `3.12+`, `anthropic>=2.14.0`, `python-dotenv`; works **100% offline** (optional `ANTHROPIC_API_KEY` for live cells) | Parse multi-block `SSE` streams without `content_block_stop` truncation; run `AsyncAnthropic` streaming & `response.usage` token accounting; validate `client.messages.parse()` / `output_config.format` schemas; classify retryable `429`/`529` vs. `400`/`enforced_spend_limit_reached`; pass all `unittest` checks. |

### Example 1: Minimal Hello World (`messages.parse()` With Adaptive Thinking & Structured Output)

This minimal script uses `anthropic>=2.14.0` to extract a strict Pydantic schema using `output_format=` on `.parse()` alongside `thinking={"type": "adaptive"}` and `output_config={"effort": "low"}` (never `budget_tokens` on `5.x`).

```python
from pydantic import BaseModel
from anthropic import Anthropic


class InvoiceSummary(BaseModel):
    """Target Pydantic schema for constrained-decoding extraction."""

    vendor: str
    total_usd: float
    requires_review: bool


def extract_invoice(raw_text: str) -> InvoiceSummary:
    """Extract structured invoice fields using adaptive thinking and .parse()."""
    client = Anthropic()
    response = client.messages.parse(
        model="claude-sonnet-5-5",
        max_tokens=512,
        # Claude 4.7+/5.x require adaptive thinking + effort (legacy budget_tokens returns HTTP 400)
        thinking={"type": "adaptive"},
        output_config={"effort": "low"},
        output_format=InvoiceSummary,
        messages=[
            {
                "role": "user",
                "content": f"Extract invoice fields from:\n<document>{raw_text}</document>",
            }
        ],
    )
    # Always verify stop_reason before trusting parsed_output; max_tokens truncates JSON
    if response.stop_reason == "max_tokens":
        raise RuntimeError("Response truncated before schema completed; raise max_tokens.")
    return response.parsed_output


if __name__ == "__main__":
    sample = "Vendor: Acme Cloud Inc. Amount Due: $1,250.00. Status: Pending PO."
    print(extract_invoice(sample))
```

#### Sample Non-Streaming Response Message (`ParsedMessage`)

When `client.messages.parse()` (or `client.messages.create()`) returns HTTP `200`, the response object contains the full block list, `stop_reason`, and `usage` telemetry:

```json
{
  "id": "msg_01K4...",
  "type": "message",
  "role": "assistant",
  "model": "claude-sonnet-5-5",
  "stop_reason": "end_turn",
  "content": [
    {
      "type": "thinking",
      "thinking": "Vendor is Acme Cloud Inc., total is 1250.00, status is Pending PO.",
      "signature": "EqoBCkgI..."
    },
    {
      "type": "text",
      "text": "{\"vendor\":\"Acme Cloud Inc.\",\"total_usd\":1250.0,\"requires_review\":true}"
    }
  ],
  "parsed_output": {
    "vendor": "Acme Cloud Inc.",
    "total_usd": 1250.0,
    "requires_review": true
  },
  "usage": {
    "input_tokens": 185,
    "cache_creation_input_tokens": 0,
    "cache_read_input_tokens": 0,
    "output_tokens": 74
  }
}
```

Notice that `content[0]` is a `thinking` block, not `text`—this is why indexing `response.content[0].text` fails whenever adaptive thinking is enabled. Always verify `response.stop_reason == "end_turn"` before trusting `response.parsed_output`.

✅ **Why this works:** `.parse(output_format=InvoiceSummary)` merges `output_format` into `output_config["format"]` alongside `effort` under the hood, enforces the JSON schema via constrained decoding, and populates `.parsed_output` directly.
⚠️ **Edge case:** Do not enable Citations alongside structured outputs (`output_config={"format": ...}` or `output_format=`), or the API will return HTTP `400`.

### Example 2: Production `SSE` Stream Handler + Error-Classifying Retry Wrapper

This production pattern combines two critical Domain 2 skills:
1. Consuming a live `SSE` stream without stopping early on `content_block_stop` (waiting for `message_stop` and reading `stop_reason` from `message_delta`).
2. Classifying `429 RateLimitError` so transient `RPM`/`ITPM`/`OTPM` bursts retry with jitter, while `enforced_spend_limit_reached` and `400` errors fail fast.

```python
import random
import time
from typing import Any
from anthropic import Anthropic, APIStatusError, APITimeoutError, RateLimitError

# Also see ../cert_diagnostics.py (`parse_sse_stream`) for a pure-stdlib SSE event parser.


def call_with_resilience(
    client: Anthropic,
    messages: list[dict[str, Any]],
    max_attempts: int = 4,
) -> tuple[str, str | None]:
    """Stream a Messages API call with domain-accurate retry classification."""
    for attempt in range(1, max_attempts + 1):
        text_chunks: list[str] = []
        stop_reason: str | None = None
        saw_message_stop = False

        try:
            with client.messages.stream(
                model="claude-sonnet-5-5",
                max_tokens=1024,
                messages=messages,
            ) as stream:
                for event in stream:
                    if event.type == "content_block_delta":
                        if event.delta.type == "text_delta":
                            text_chunks.append(event.delta.text)
                        elif event.delta.type == "input_json_delta":
                            # Accumulate partial_json fragments for streaming tool_use inputs; parse only on content_block_stop.
                            pass
                        elif event.delta.type == "thinking_delta":
                            # Streamed adaptive-thinking reasoning tokens (inspectable, separate from final text).
                            pass
                    elif event.type == "message_delta":
                        # stop_reason is delivered on message_delta, not message_start
                        stop_reason = getattr(event.delta, "stop_reason", None)
                    elif event.type == "message_stop":
                        # Only message_stop confirms the full multi-block response finished
                        saw_message_stop = True
                    elif event.type == "error":
                        # Discard partial buffers on mid-stream error (e.g., 529 overloaded_error)
                        raise RuntimeError(f"Mid-stream SSE error: {event.error}")

            if not saw_message_stop:
                raise RuntimeError("Stream ended before message_stop terminal event.")
            return "".join(text_chunks), stop_reason

        except RateLimitError as exc:
            body_text = str(exc).lower()
            if "enforced_spend_limit_reached" in body_text:
                # Hard billing cap: retrying will always fail; alert ops/billing immediately.
                raise RuntimeError("Workspace spend limit reached; halting retries.") from exc
            if attempt == max_attempts:
                raise
        except APITimeoutError:
            if attempt == max_attempts:
                raise
        except APIStatusError as exc:
            # Retry only transient 529 overloaded / 5xx server errors; fail fast on 400/401/403.
            if exc.status_code not in (500, 502, 503, 529) or attempt == max_attempts:
                raise

        # Exponential backoff with random jitter prevents synchronized retry storms
        delay = min(16.0, (2 ** (attempt - 1)) + random.uniform(0.0, 0.5))
        time.sleep(delay)

    raise RuntimeError("Unreachable retry loop exit.")
```

✅ **Why this works:**
- Text is accumulated across all content blocks until `message_stop`, and `stop_reason` is captured from `message_delta`.
- `400 BadRequestError`, `401`, `403`, and `enforced_spend_limit_reached` fail immediately without wasting quota or causing a retry storm.
- Transient `429`, `529`, and timeouts back off exponentially with random jitter.

#### Sample Full `SSE` Wire Sequence & Multi-Turn Parsing Checklist

In streaming mode, **a full response is defined by reaching `message_stop` without a mid-stream `event: error`**, after collecting `stop_reason` from `message_delta`. Here is what arrives on the wire for a two-block (`thinking` + `text`) response:

```text
event: message_start
data: {"type":"message_start","message":{"id":"msg_01S9","role":"assistant","usage":{"input_tokens":140}}}

event: content_block_start
data: {"type":"content_block_start","index":0,"content_block":{"type":"thinking","thinking":""}}
event: content_block_delta
data: {"type":"content_block_delta","index":0,"delta":{"type":"thinking_delta","thinking":"Checking retry rules..."}}
event: content_block_stop
data: {"type":"content_block_stop","index":0}    <-- Block 0 ended; stream is NOT finished!

event: content_block_start
data: {"type":"content_block_start","index":1,"content_block":{"type":"text","text":""}}
event: content_block_delta
data: {"type":"content_block_delta","index":1,"delta":{"type":"text_delta","text":"Retry transient 429s with jitter."}}
event: content_block_stop
data: {"type":"content_block_stop","index":1}

event: message_delta
data: {"type":"message_delta","delta":{"stop_reason":"end_turn"},"usage":{"output_tokens":42}}

event: message_stop
data: {"type":"message_stop"}    <-- Terminal event: full response is complete
```

**What to check when parsing responses or managing a multi-turn session:**
1. **Terminal boundary:** Never break on `content_block_stop`; require `message_stop` (and discard partial buffers if `event: error` arrives).
2. **`stop_reason` branching:** Read `stop_reason` from `message_delta` (streaming) or `response.stop_reason` (non-streaming). Only `"end_turn"` means Claude finished normally; `"tool_use"` requires executing tools and sending a `user` turn with `tool_result` blocks, `"pause_turn"` requires replaying the assistant turn unchanged, and `"max_tokens"` signals truncation.
3. **Multi-turn alternation & IDs:** Keep `messages` strictly alternating (`user -> assistant -> user`), preserve `ThinkingBlock` objects verbatim, and answer **every** `tool_use_id` in the immediate next `user` turn before any `text` block.
4. **Full token accounting & `429` body inspection:** Sum `usage.input_tokens + cache_creation_input_tokens + cache_read_input_tokens`. On HTTP `429`, inspect `error.type`—retry `"rate_limit_error"` with jittered backoff, but **halt immediately** on `"enforced_spend_limit_reached"`:
   ```json
   // Retryable 429 vs. non-retryable 429 (halt & alert billing):
   {
     "type": "error",
     "error": {
       "type": "rate_limit_error",
       "message": "Rate limit exceeded."
     }
   }
   {
     "type": "error",
     "error": {
       "type": "enforced_spend_limit_reached",
       "message": "Spend limit reached."
     }
   }
   ```

*(For a pure-stdlib unit-testable `SSE` parser used by the repo's verification suite, see [`cert_diagnostics.py`](../cert_diagnostics.py) `parse_sse_stream`.)*

### Example 3: `AsyncAnthropic` Async Streaming & `response.usage` Token Accounting

In asynchronous services (such as `FastAPI` or `asyncio` workers), use `AsyncAnthropic` and `async with client.messages.stream(...)` so network I/O never blocks the event loop. After `message_stop`, inspect `final_msg.usage` to account for **both** uncached and cached input tokens (`input_tokens`, `cache_creation_input_tokens`, and `cache_read_input_tokens`) alongside `output_tokens`.

```python
import asyncio
from anthropic import AsyncAnthropic


async def stream_and_account_usage(prompt: str) -> dict[str, int | str | None]:
    """Stream text asynchronously and sum uncached plus cached input tokens."""
    client = AsyncAnthropic()
    chunks: list[str] = []

    async with client.messages.stream(
        model="claude-sonnet-5-5",
        max_tokens=512,
        messages=[{"role": "user", "content": prompt}],
    ) as stream:
        async for text in stream.text_stream:
            chunks.append(text)
        # get_final_message() waits for message_stop so stop_reason and usage are complete
        final_message = await stream.get_final_message()

    usage = final_message.usage
    # usage.input_tokens excludes cached prefix tokens; add cache write/read counts for true total
    cache_write = getattr(usage, "cache_creation_input_tokens", 0) or 0
    cache_read = getattr(usage, "cache_read_input_tokens", 0) or 0
    total_input = usage.input_tokens + cache_write + cache_read

    return {
        "text": "".join(chunks),
        "stop_reason": final_message.stop_reason,
        "total_input_tokens": total_input,
        "output_tokens": usage.output_tokens,
        "cache_creation_input_tokens": cache_write,
        "cache_read_input_tokens": cache_read,
    }


if __name__ == "__main__":
    print(asyncio.run(stream_and_account_usage("Summarize HTTP 429 retry rules in one sentence.")))
```

✅ **Why this works:** `stream.text_stream` yields text deltas asynchronously while `await stream.get_final_message()` guarantees the terminal `message_stop` event has arrived and returns the complete `usage` object.
🔗 **Cross-reference:** See [Domain 5 (`D5-Model-Selection-and-Optimization.md`)](./D5-Model-Selection-and-Optimization.md) for layered prompt caching economics (`Tools -> System -> Messages` order, `1.25x`/`2x` write vs. `0.1x`/`0.05x` read multipliers, and model-specific minimum token floors).

### TypeScript (`@anthropic-ai/sdk`) Parity Snippet *(Secondary Reference)*

While Python `3.12+` is the primary language for this curriculum, polyglot teams using TypeScript (`@anthropic-ai/sdk`) follow the exact same `SSE` lifecycle:

```typescript
import Anthropic from "@anthropic-ai/sdk";

const client = new Anthropic(); // Reads ANTHROPIC_API_KEY from environment

const stream = client.messages.stream({
  model: "claude-sonnet-5-5",
  max_tokens: 512,
  messages: [{ role: "user", content: "Summarize HTTP 429 retry rules." }],
});

// Stream incremental text deltas without blocking on full completion
stream.on("text", (textDelta) => process.stdout.write(textDelta));
// Wait for message_stop via finalMessage() to read complete stop_reason and usage
const finalMessage = await stream.finalMessage();
console.log("\nstop_reason:", finalMessage.stop_reason, "usage:", finalMessage.usage);
```

Having seen how these patterns look in working code, let us distill them into fast decision rules for selecting the right API mode under changing production constraints.

---

## 6. Decision Frameworks & Constraint-Flip Scenarios

When evaluating an integration question on the exam, look first for the **binding operational constraint**—such as sub-5-second latency, strict Zero Data Retention (`ZDR`), or a cloud-provider boundary—and let that constraint eliminate invalid architectures.

### Quick Integration Decision Rules
- **When you need an interactive user interface (`< 5s` latency) or strict `ZDR`:** Choose the **Realtime Messages API** with `stream=True`, because it streams tokens immediately and supports `ZDR` agreements.
- **When you have an offline bulk job (`<= 100K` requests or `256 MB`) that can wait up to 24 hours without `ZDR`:** Choose the **Message Batches API** to cut input and output token costs by `50%`.
- **When you run repeated multi-turn question-answering over a large PDF (`> 32 MB`):** Choose the **Files API (`files-api-2025-04-14`)** on the first-party Anthropic API, or chunk and pre-extract the document on Bedrock, Vertex AI, and Microsoft Foundry.

### Constraint-Flip Scenarios: How Latency, Volume, or ZDR Flips the Integration

1. **Flip 1 — Urgent Interactive to Nightly Bulk:**
   *If* a document-classification pipeline shifts from a 3-second user-facing `UI` to an overnight 80,000-document backfill (and does **not** require `ZDR`), **flip from the Realtime API to the Message Batches API** to cut token costs by **50%**.
2. **Flip 2 — Overnight Batch to Strict `ZDR` Healthcare:**
   *If* that same 80,000-document nightly job is subject to a strict Zero Data Retention (`ZDR`) compliance contract, **flip back to the Realtime Messages API** with rate-paced concurrency, because Message Batches retain results for 29 days and are excluded from `ZDR`.
3. **Flip 3 — Single-Turn Text to `tool_use` Loop:**
   *If* `message_delta` reports `stop_reason == "tool_use"` instead of `"end_turn"`, **do not return the partial text as final**—execute every requested `tool_use` block and send a new `user` turn with matching `tool_result` blocks.
4. **Flip 4 — First-Party API to Vertex AI (`50 MB` PDF):**
   *If* a workflow sending `50 MB` inline PDFs moves from the first-party Anthropic API to Google Vertex AI, **split or pre-extract the PDF** because Vertex enforces a **`32 MB` / `100` visual page** ceiling and does not support the `500 MB` Files API.

When those architectural boundaries are misconfigured or violated at runtime, they surface as predictable HTTP and streaming failure modes.

---

## 7. Failure Modes & Troubleshooting

Most Domain 2 exam debugging questions show a realistic error log or truncated UI output. Use the table below to connect each symptom directly to the integration defect behind it.

| Symptom | Likely causes | Evidence to inspect | Correct diagnosis | Recommended fix | Exam trap |
|---|---|---|---|---|---|
| UI shows only thinking or first sentence and stops early | `SSE` handler breaks on `content_block_stop` instead of `message_stop` | `SSE` event log showing `index=0` `content_block_stop` before `index=1` | Client exited on block boundary, not message boundary | Accumulate all blocks until `message_stop`; read `stop_reason` from `message_delta` | Treating `content_block_stop` as end of stream |
| Model stops mid-workflow or returns raw tool-call JSON to user | Code treats `tool_use` blocks as ordinary text instead of executing tools and returning `tool_result` | `stop_reason == "tool_use"` with `content` blocks of `type: "tool_use"` | Application never ran the requested tool loop | Branch on `stop_reason == "tool_use"`, execute every tool, and send a `user` turn with `tool_result` blocks | Returning partial `text` block or ignoring `tool_use` blocks |
| `400 BadRequestError` on multi-turn tool-use follow-up | Breaking `user`/`assistant` alternation or dropping a matching `tool_use_id` in `tool_result` | `messages` array showing consecutive same-role turns or missing `tool_use_id` | Invalid turn alternation or orphaned `tool_use` ID | Preserve strict `user` -> `assistant` -> `user` order and include a `tool_result` for **every** `tool_use_id` before any `text` block | Sending a new `user` text prompt while a `tool_use_id` is still unanswered |
| Retry storm on `429` that never recovers | Code retries all `RateLimitError` exceptions including `enforced_spend_limit_reached` | `429` JSON error body / `request-id` | Hard workspace spend cap hit, not transient `RPM`/`ITPM`/`OTPM` burst | Inspect error body; halt and page billing/ops on `enforced_spend_limit_reached` | Retrying every `429` blindly with exponential backoff |
| `400 BadRequestError` after upgrading to `claude-sonnet-5-5` | Payload still sends `thinking={"type": "enabled", "budget_tokens": ...}` or assistant prefill | Request JSON payload (`thinking` and trailing `assistant` message) | `4.7+`/`5.x` reject `budget_tokens` (`400`), and `4.6+` reject assistant prefill (`400`) | Switch to `thinking={"type": "adaptive"}` + `output_config={"effort": ...}`; remove prefill | Assuming `budget_tokens` and prefill remain valid on `5.x` |
| `400 BadRequestError` on Microsoft Foundry only | Request uses Files API, Agent Skills, Dynamic Filtering, or Programmatic Tool Calling | Target cloud endpoint vs. beta headers/features in request | Microsoft Foundry returns `400` on those 4 features | Use inline/chunked payloads and standard tool calling for Foundry parity | Assuming 100% feature parity across all cloud providers |
| `400 BadRequestError` on Vision request | Image exceeds `8000px` on one side (or `> 2000px` in multi-image batch) | Image pixel dimensions (`width x height`) | Exceeded Vision API dimension limit | Pre-resize images client-side to `<= 1568px` long edge | Sending raw `4000px+` screenshots assuming better `OCR` |
| Prompt works in Claude Code but fails via raw Messages API | Prompt relied on `.claude/rules/` or `CLAUDE.md` auto-loaded by Claude Code | Compare Claude Code session context vs. raw API `system` / `messages` | Raw Messages API has no surface scaffolding | Explicitly load and pass required rules into `system` at the application boundary | Assuming `claude.ai` / Claude Code rules apply automatically to API calls |
| Exposing API credentials | `x-api-key` embedded in browser JS, mobile app bundle, or committed `.env` | Client-side network bundle or Git commit history | Secret leaked outside trusted server-side boundary | Move all `/v1/messages` calls behind a server-side proxy; inject key via secrets manager and rotate exposed key immediately | Calling `POST /v1/messages` directly from a browser `SPA` |
| Incorrect token accounting | Billing/quota tracker sums only `usage.input_tokens` | `response.usage` showing `cache_creation_input_tokens` and `cache_read_input_tokens` | Uncached `input_tokens` excludes cached prefix tokens | Sum `input_tokens + cache_creation_input_tokens + cache_read_input_tokens` and apply write/read multipliers per `D5` | Treating `usage.input_tokens` as total prompt size when prompt caching is active |

To make sure you do not fall for look-alike exam distractors on those failure modes, review the side-by-side comparisons below.

---

## 8. What Candidates Commonly Confuse

| Concept A | Concept B | Difference | How to identify in a scenario | Memory aid |
|---|---|---|---|---|
| **`content_block_stop`** | **`message_stop`** | `content_block_stop` ends one block (`thinking`, `text`, or `tool_use`); `message_stop` is the terminal event for the entire response. | Stream truncates after thinking or first block. | `content_block_stop` finishes one piece, whereas `message_stop` means the entire response is done. |
| **Transient `429` (`RPM`/`ITPM`/`OTPM`)** | **`429` `enforced_spend_limit_reached`** | Transient `429` clears after backoff; `enforced_spend_limit_reached` is a hard billing stop that never clears on retry. | Check whether the `429` error body cites spend limit vs. rate limit. | Retry rate-limit errors with jittered backoff, but halt and alert immediately on a spend limit. |
| **Message Batches API** | **Realtime Messages API (`ZDR`)** | Batches give `50%` off and `24h` turnaround with `29d` retention (no `ZDR`); Realtime supports `ZDR` and streaming. | Look for **`ZDR` / Health Insurance Portability and Accountability Act (`HIPAA`) / zero retention** vs. **overnight bulk cost savings**. | Batches save `50%` with 29-day retention, which means they are never eligible for `ZDR`. |
| **First-Party Files API (`500 MB`)** | **Bedrock / Vertex / Foundry** | Files API (`files-api-2025-04-14`) works on first-party API; Bedrock/Vertex use `~32 MB` inline caps and Foundry returns `400`. | Any multi-cloud or Bedrock/Vertex/Foundry constraint. | The Files API is available on the first-party Anthropic API only. |
| **`output_config={"format": ...}`** | **`output_format=` (`.parse()`)** | Both enforce structured JSON schemas; `output_config.format` is the raw `.create()` dict, while `output_format=` is the Python SDK kwarg on `.parse()`/`.stream()`. | Check whether the code calls `.create()` or `.parse()`/`.stream()`. | Pass `output_config` when calling `.create()`, and pass `output_format` when calling `.parse()`. |

Now test your recall on these mechanics and edge cases before checking the answer key.

---

## 9. Active Recall, Flashcards & Teach-Back Prompts

🧠 **Active Recall Check:** Answer these **before** checking the answer key below.

1. **Flashcard 1:** In a streaming Messages API response, which `SSE` event carries `stop_reason`, and which `SSE` event signals the end of the stream?
2. **Flashcard 2:** What is the maximum long-edge pixel size you should resize images to client-side for Vision calls, and what dimension triggers an immediate `400` rejection?
3. **Scenario Prompt:** Your team runs a nightly classification job on 60,000 customer support transcripts. Latency can be up to 12 hours, and cost is the top priority. Last week, Legal added a strict Zero Data Retention (`ZDR`) requirement. Can you still use the Message Batches API?
4. **Teach-Back Prompt:** Explain in 2–3 plain sentences why a prompt that works reliably in Claude Code can suddenly ignore repository formatting rules when moved to a Python microservice calling `client.messages.create()`.
5. **Debug Prompt:** After migrating from `claude-sonnet-4-5-20250929` to `claude-sonnet-5-5`, your microservice starts throwing `400 BadRequestError` on every request. Name two deprecated request parameters that cause `400` on `5.x`.

### Active Recall Answer Key

1. **Answer 1:** `message_delta` carries `stop_reason` (such as `"end_turn"`, `"tool_use"`, or `"max_tokens"`), and `message_stop` is the terminal event.
2. **Answer 2:** Pre-resize images to **`<= 1568px`** on the long edge (avoiding wasted upload bandwidth from automatic downscaling). Any dimension exceeding **`8000px`** (or `> 2000px` in multi-image batches) triggers HTTP `400`.
3. **Answer 3:** **No.** The Message Batches API retains results for **29 days** and is **excluded from `ZDR`**. You must use the Realtime Messages API under a `ZDR` agreement.
4. **Answer 4:** Claude Code automatically loads `CLAUDE.md` and `.claude/rules/` into its harness context. The raw Messages API has no surface scaffolding—your Python application must explicitly load and pass those rules in `system` or `messages` at the application boundary.
5. **Answer 5:** (1) `thinking={"type": "enabled", "budget_tokens": ...}` (rejected on `4.7+`/`5.x`; use `thinking={"type": "adaptive"}` + `output_config={"effort": ...}`), and (2) trailing `assistant` prefill messages (rejected on `4.6+`).

Use the mastery checklist below to verify your readiness across every Domain 2 skill and jump directly to any section that needs reinforcement.

---

## 10. Mastery Checklist & Remediation

- [ ] ✅ **SSE & `stop_reason`:** I wait for `message_stop`, read `stop_reason` from `message_delta`, and handle `tool_use`, `max_tokens`, `refusal`, and mid-stream `error` events. *(If missed, review [Section 3](#3-core-mental-model-stateless-request-response-state-machine--streaming) and [Section 4.1](#41-messages-api-mechanics).)*
- [ ] ✅ **API Compatibility:** I use `thinking={"type": "adaptive"}` + `output_config={"effort": ...}` on `4.7+`/`5.x`, avoid assistant prefill on `4.6+`, and never combine `output_config.format` with Citations. *(If missed, review [Section 4.1](#41-messages-api-mechanics) and [Section 5](#5-progressive-worked-examples-python-312).)*
- [ ] ✅ **Vision & Batches:** I pre-resize Vision inputs to `<= 1568px` (`8000px` hard limit) and know Batch limits (`100K` req / `256 MB`, `24h`, `50%` off, `29d` retention, no `ZDR`). *(If missed, review [Section 4.1](#41-messages-api-mechanics).)*
- [ ] ✅ **Resilience & Cloud Parity:** I never retry `400`, `401`/`403`, or `enforced_spend_limit_reached` `429` errors, and I account for Bedrock/Vertex `32 MB` caps and Foundry `400` exclusions. *(If missed, review [Section 4.4](#44-integration-resilience-files-api--cloud-parity) and [Section 7](#7-failure-modes--troubleshooting).)*
- [ ] ✅ **SDLC & Surfaces:** I pin model snapshots, track retirements (`claude-sonnet-4-5-20250929` retired `2026-11-30`), and manage surface vs. raw API boundaries explicitly. *(If missed, review [Section 4.2](#42-application-boundary-and-surface-behavior-first-party-api-vs-managed-surfaces) and [Section 4.3](#43-configuration-and-sdlc-integration-versioning-prompts-schemas-and-model-pins).)*

All technical claims, SDK defaults, and retirement dates in this guide trace back to the verified Tier-1 sources listed below.

---

## 11. Sources & Version Notes

*Verified against `RESEARCH/SOURCE-LEDGER.md` and `Exam-Blueprint.md` (`CCDV-F v1.1`) on `2026-12-01`.*

- **Official requirement (`CCDV-F v1.1`):** Domain 2 (`20%`, ~12 scored items) covers `Messages API Mechanics`, `Application Boundary and Surface Behavior`, `Configuration and SDLC Integration`, and `Integration Resilience` — [CCDV-F Exam Blueprint](../Exam-Blueprint.md) and [Anthropic Academy](https://academy.claude.com).
- **Officially documented behavior:** `anthropic>=2.14.0` (`max_retries=2`, `timeout=600.0`, `.parse(output_format=...)`, `.stream()`) — [PyPI `anthropic` 2.14.0](https://pypi.org/project/anthropic/2.14.0/).
- **Officially documented behavior:** Streaming `SSE` lifecycle (`message_start` to `message_stop`, `message_delta`, mid-stream `error`) — [Streaming Messages](https://platform.claude.com/docs/en/build-with-claude/streaming).
- **Officially documented behavior:** Vision `28 x 28` patches (`ceil(w/28) * ceil(h/28)`), `1568px`/`8000px` limits, and Files API (`files-api-2025-04-14`, `file_id` semantics) — [Vision & PDF Support](https://platform.claude.com/docs/en/build-with-claude/pdf-support).
- **Officially documented behavior:** Rate limits (`RPM`/`ITPM`/`OTPM`, `enforced_spend_limit_reached`) and retry semantics — [Rate Limits](https://platform.claude.com/docs/en/api/rate-limits).
- **Officially documented behavior:** Message Batches API (`100K` / `256 MB`, `24h`, `50%` off, `29d` retention, no `ZDR`) — [Batch Processing](https://platform.claude.com/docs/en/build-with-claude/batch-processing).
- **Officially documented behavior:** Cloud parity (Files API `500 MB`, Bedrock/Vertex `32 MB` cap, Foundry `400` exclusions) and model deprecations (`claude-sonnet-4-5-20250929` retired `2026-11-30`) — [Claude on Amazon Bedrock](https://platform.claude.com/docs/en/build-with-claude/claude-on-amazon-bedrock) and [Model Deprecations](https://platform.claude.com/docs/en/about-claude/models/model-deprecations).
- **Engineering best practice:** Client-side image resizing to `<= 1568px` long edge and gating `SDLC` prompt/schema changes in `CI/CD` with `unittest`.
