# 🌐 Domain 2: Applications and Integration (`20%`)

🎯 **Blueprint Target:** ~12 of 60 scored items (highest-weighted domain) · 🔑 **Named Skills (`v1.1`):** `Messages API Mechanics`, `Application Boundary and Surface Behavior`, `Configuration and SDLC Integration`, `Integration Resilience` · 📚 **Core Modules:** [M01](../../../../01-LLM-FOUNDATIONS/README.md), [M05](../../../../05-TOOLS-API-AND-MCP/README.md), [M09](../../../../09-OBSERVABILITY-AND-SRE/README.md), [M12](../../../../12-CODING-AGENTS-AND-AI-SDLC/README.md), [M13](../../../../13-MULTIMODAL-AI/README.md)

---

## 1. Exam Scope & Objective Coverage Map

Domain 2 carries the **highest weight (`20%`)** on `CCDV-F v1.1` (~12 of 60 scored items) because production failures most often happen at the integration boundary: stopping a stream on the wrong Server-Sent Events (`SSE`) event, retrying non-retryable Hypertext Transfer Protocol (`HTTP`) `400` or spend-cap errors, overlooking cloud-provider payload caps, or assuming `claude.ai` surface behavior applies to raw Application Programming Interface (`API`) calls.

| `v1.1` Named Skill | Study Guide Section | Scenario Bank (`Scenarios.md`) | Artifact Diagnostics (`Diagnostics.md`) | Question Bank (`Questions.md`) |
|---|---|---|---|---|
| **1. Messages API Mechanics** | [Section 3](#3-core-mental-model), [Section 4.1](#41-messages-api-mechanics), [Section 5](#5-progressive-worked-examples-python-312) | [`S05`](../Scenario-Bank/Scenarios.md#s05--streaming-multi-block-truncation-bug-d21-messages-api--sse-lifecycle), [`S06`](../Scenario-Bank/Scenarios.md#s06--overnight-50000-document-classification-d21-realtime-vs-batch--zdr) | [`AD03`](../Artifact-Diagnostics/Diagnostics.md#ad03--streaming-ui-truncates-multi-block-responses-d21-d24), [`AD11`](../Artifact-Diagnostics/Diagnostics.md#ad11--vision-28x28-patch--8000px-dimension-rejection-d21) | `Q06`, `Q07` |
| **2. Application Boundary and Surface Behavior** | [Section 4.2](#42-application-boundary-and-surface-behavior) | [`S07`](../Scenario-Bank/Scenarios.md#s07--surface-instruction-differences--cloud-parity-d22-d24) | [`AD04`](../Artifact-Diagnostics/Diagnostics.md#ad04--mcp-client-fails-to-import--connect-d22-d23-d82) | `Q08` |
| **3. Configuration and SDLC Integration** | [Section 4.3](#43-configuration-and-sdlc-integration) | [`S08`](../Scenario-Bank/Scenarios.md#s08--regulated-pipeline-model-pinning--retirement-d23-sdlc--deprecations) | [`AD04`](../Artifact-Diagnostics/Diagnostics.md#ad04--mcp-client-fails-to-import--connect-d22-d23-d82) | `Q09` |
| **4. Integration Resilience** | [Section 4.4](#44-integration-resilience-files-api--cloud-parity), [Section 7](#7-failure-modes--troubleshooting) | [`S07`](../Scenario-Bank/Scenarios.md#s07--surface-instruction-differences--cloud-parity-d22-d24), [`S09`](../Scenario-Bank/Scenarios.md#s09--retry-storm-on-400-and-429-spend-cap-d24-integration-resilience) | [`AD03`](../Artifact-Diagnostics/Diagnostics.md#ad03--streaming-ui-truncates-multi-block-responses-d21-d24), [`AD05`](../Artifact-Diagnostics/Diagnostics.md#ad05--zero-prompt-cache-reads-despite-cache_control-d24-d53) | `Q10`, `Q11` |

---

## 2. Prerequisites

Before studying Domain 2, make sure you are comfortable with:

- **HTTP status codes and exponential backoff:** Knowing why `4xx` client errors generally mean "fix your request" while `5xx` and transient `429` capacity errors benefit from jittered retries.
- **Python `anthropic>=2.14.0` Software Development Kit (`SDK`) basics:** Installing `anthropic`, creating `Anthropic()`, and using Pydantic models for structured schema validation.
- **JavaScript Object Notation (`JSON`) Schema fundamentals:** Understanding `type`, `properties`, `required`, and `additionalProperties: false`.

---

## 3. Core Mental Model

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

---

## 4. Concepts & Technical Deep Dives

### 4.1 Messages API Mechanics

#### Message Structure & Tool-Use Turn Rules
- **Stateless `messages` array:** Every request carries a top-level `system` prompt (optional), `messages` (strictly alternating `user` -> `assistant` -> `user`), and execution parameters (`max_tokens`, `thinking`, `output_config`, `cache_control`).
- **Assistant prefill removal (`4.6+`):** Sending a trailing `assistant` message to "prefill" the start of Claude's reply returns **HTTP `400`** on Claude `4.6+` and `5.x`. Use `output_config={"format": ...}` or explicit `system` instructions instead.
- **Adaptive thinking (`4.7+` / `5.x`):** Claude `4.7+` and `5.x` reject legacy `thinking={"type": "enabled", "budget_tokens": ...}` with **HTTP `400`**. Use `thinking={"type": "adaptive"}` paired with `output_config={"effort": "low" | "medium" | "high" | "max"}`.
- **Tool-use handshake:** When Claude returns `stop_reason == "tool_use"`, its `assistant` message contains one or more `tool_use` blocks, each with a unique `id`. Your code must execute those tools and send a **new `user` turn** whose `tool_result` blocks reference **every single `tool_use_id`** before any new `text` block. Dropping an ID or breaking `user`/`assistant` alternation triggers an immediate HTTP `400`.

#### Always Inspect `stop_reason`
Never assume a completed HTTP `200` response finished cleanly—branch on `stop_reason`:
- `end_turn`: The model completed its response naturally.
- `max_tokens`: Output hit your `max_tokens` ceiling and was truncated mid-thought—raise `max_tokens` or paginate.
- `tool_use`: The model paused to request one or more tool calls; execute them and append `tool_result` blocks in the next `user` turn.
- `stop_sequence`: The model emitted one of your configured `stop_sequences`.
- `refusal`: A safety classifier or policy boundary refused the request.

#### Structured Outputs (`anthropic>=2.14.0`)
- On `client.messages.create()`, pass `output_config={"format": {"type": "json_schema", "schema": ...}}` (with `strict: true`).
- On `client.messages.parse()` or `client.messages.stream()`, pass `output_format=YourPydanticModel` and read `response.parsed_output`.
- 🚨 **Verified Anthropic constraint:** `output_config={"format": ...}` is **incompatible with Citations**—combining both in the same request returns HTTP `400`.

#### Vision Sizing & Token Mechanics
Claude processes images in **`28 x 28` pixel patches** (~1 token per patch). Images larger than **`1568px`** on the long edge (or `2576px` on `4.7+`/`5.x` high-res modes) are automatically downscaled before inference, wasting upload bandwidth without improving Optical Character Recognition (`OCR`) accuracy. Images exceeding **`8000px`** on either dimension (or `> 2000px` when sending many images in one request) are rejected with **HTTP `400`**. Pre-resize images client-side so the long edge is **`<= 1568px`** while preserving aspect ratio.

#### Realtime Messages API vs. Message Batches API

| Dimension | Realtime Messages API | Message Batches API |
|---|---|---|
| **Latency / Service Level Agreement (`SLA`)** | Interactive (seconds, supports `SSE` streaming). | Asynchronous within a **24-hour** processing window (no streaming). |
| **Scale Limits** | Single request per HTTP call. | Up to **100,000 requests** or **256 MB** per batch. |
| **Pricing** | Standard per-token rate. | **50% cost discount** on input and output tokens (stacks with prompt caching). |
| **Data Retention & Zero Data Retention (`ZDR`)** | Eligible for `ZDR` agreements. | **29-day result retention**; **excluded from `ZDR`**. |

---

### 4.2 Application Boundary and Surface Behavior

A frequent source of production surprises is that **different Claude surfaces wrap the model in different harnesses**:

- **End-User Surfaces (`claude.ai`, Claude Desktop, Claude Code):** These products automatically inject their own hidden system prompts, built-in tools, memory, citation rendering, and safety wrappers. For example, Claude Code automatically reads `CLAUDE.md` and `.claude/rules/` from your repository.
- **Raw Messages API:** When your Python microservice calls `client.messages.create()`, **none** of that surface scaffolding exists. Your application owns the **application boundary** completely—you decide what crosses into `system`, which conversation turns stay in `messages`, how schemas are enforced, and whether workspace rules are loaded. If a prompt worked in Claude Code only because `.claude/rules/style.md` was present, it will lose that behavior in a raw API call unless your code explicitly loads and passes it.

---

### 4.3 Configuration and SDLC Integration

Treat prompts, tool schemas, and agent configs with the same rigor as application code across your Software Development Life Cycle (`SDLC`):

1. **Pin exact model snapshots:** Use pinned snapshot IDs (or explicitly governed releases) in regulated or schema-sensitive pipelines rather than floating aliases, and track deprecations proactively (for example, **`claude-sonnet-4-5-20250929` retired on `2026-11-30`** and must be migrated before retirement).
2. **Version prompts and configs in Git:** Store `CLAUDE.md`, `.claude/settings.json`, prompt templates, and tool JSON schemas alongside the Python code that calls them, and package shared team workflows as versioned Plugins with explicit dependency pins.
3. **Gate merges in Continuous Integration (`CI`):** Run deterministic `unittest` schema/tool checks and golden regression evaluations on every Pull Request (`PR`) before promoting changes from `dev` to `staging` and `prod`.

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

#### Files API & Cloud-Provider Parity
When an application asks multiple follow-up questions about the same large PDF, image, or text file, re-sending base64 bytes on every turn wastes upload bandwidth and slows down requests. On the **first-party Anthropic API**, you can upload the file once via the **Files API (`files-api-2025-04-14`, up to `500 MB`)** and reference its `file_id` across subsequent turns. However, if you deploy on **Amazon Bedrock**, **Google Vertex AI**, or **Microsoft Foundry**, check feature parity carefully before writing code:

| Capability | First-Party Anthropic API | Amazon Bedrock / Google Vertex AI | Microsoft Foundry |
|---|---|---|---|
| **Files API (`500 MB`)** | Supported (`files-api-2025-04-14`). | Not supported (use inline payloads or cloud-bucket references). | **Returns `400`** (unsupported). |
| **Inline PDF / Document Cap** | `128 MB` inline PDFs; up to `600` pages on 1M-context models (`100` on 200K). | **`~32 MB`** payload cap; Vertex caps at **`100` visual pages**. | Standard inline limits; verify model-specific cap. |
| **Agent Skills / Dynamic Filtering / Programmatic Tool Calling** | Supported. | Verify per-feature General Availability (`GA`) status. | **Returns `400`** on Files API, Agent Skills, dynamic filtering, and programmatic tool calling. |

---

## 5. Progressive Worked Examples (Python 3.12+)

With those API mechanics, surface boundaries, and cloud parity limits in mind, let us put them into practice with two Python examples: first a minimal structured-output call, and then a resilient streaming handler.

### Example 1: Minimal Hello World (`messages.parse()` With Adaptive Thinking & Structured Output)

This minimal script uses `anthropic>=2.14.0` to extract a strict Pydantic schema using `output_format=` on `.parse()` alongside `thinking={"type": "adaptive"}` and `output_config={"effort": "low"}` (never `budget_tokens` on `5.x`).

```python
from pydantic import BaseModel
from anthropic import Anthropic


class InvoiceSummary(BaseModel):
    vendor: str
    total_usd: float
    requires_review: bool


def extract_invoice(raw_text: str) -> InvoiceSummary:
    client = Anthropic()
    response = client.messages.parse(
        model="claude-sonnet-5-5",
        max_tokens=512,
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
    if response.stop_reason == "max_tokens":
        raise RuntimeError("Response truncated before schema completed; raise max_tokens.")
    return response.parsed_output


if __name__ == "__main__":
    sample = "Vendor: Acme Cloud Inc. Amount Due: $1,250.00. Status: Pending PO."
    print(extract_invoice(sample))
```

✅ **Why this works:** `.parse(output_format=InvoiceSummary)` enforces the JSON schema via constrained decoding and populates `.parsed_output` directly.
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
                    if event.type == "content_block_delta" and event.delta.type == "text_delta":
                        text_chunks.append(event.delta.text)
                    elif event.type == "message_delta":
                        stop_reason = getattr(event.delta, "stop_reason", None)
                    elif event.type == "message_stop":
                        saw_message_stop = True
                    elif event.type == "error":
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

        delay = min(16.0, (2 ** (attempt - 1)) + random.uniform(0.0, 0.5))
        time.sleep(delay)

    raise RuntimeError("Unreachable retry loop exit.")
```

✅ **Why this works:**
- Text is accumulated across all content blocks until `message_stop`, and `stop_reason` is captured from `message_delta`.
- `400 BadRequestError`, `401`, `403`, and `enforced_spend_limit_reached` fail immediately without wasting quota or causing a retry storm.
- Transient `429`, `529`, and timeouts back off exponentially with random jitter.

*(For a pure-stdlib unit-testable `SSE` parser used by the repo's verification suite, see [`cert_diagnostics.py`](../cert_diagnostics.py) `parse_sse_stream`.)*

---

## 6. Decision Frameworks & Constraint-Flip Scenarios

When evaluating an integration question on the exam, look first for the **binding operational constraint**—such as sub-5-second latency, strict Zero Data Retention (`ZDR`), or a cloud-provider boundary—and let that constraint eliminate invalid architectures.

### Quick Integration Decision Rules
- **When you need an interactive user interface (`< 5s` latency) or strict `ZDR`:** Choose the **Realtime Messages API** with `stream=True`, because it streams tokens immediately and supports `ZDR` agreements.
- **When you have an offline bulk job (`<= 100K` requests or `256 MB`) that can wait up to 24 hours without `ZDR`:** Choose the **Message Batches API** to cut input and output token costs by `50%`.
- **When you run repeated multi-turn question-answering over a large PDF (`> 32 MB`):** Choose the **Files API (`files-api-2025-04-14`)** on the first-party Anthropic API, or chunk and pre-extract the document on Bedrock, Vertex AI, and Microsoft Foundry.

### Constraint-Flip Scenarios

1. **Flip 1 — Urgent Interactive to Nightly Bulk:**
   *If* a document-classification pipeline shifts from a 3-second user-facing `UI` to an overnight 80,000-document backfill (and does **not** require `ZDR`), **flip from the Realtime API to the Message Batches API** to cut token costs by **50%**.
2. **Flip 2 — Overnight Batch to Strict `ZDR` Healthcare:**
   *If* that same 80,000-document nightly job is subject to a strict Zero Data Retention (`ZDR`) compliance contract, **flip back to the Realtime Messages API** with rate-paced concurrency, because Message Batches retain results for 29 days and are excluded from `ZDR`.
3. **Flip 3 — Single-Turn Text to `tool_use` Loop:**
   *If* `message_delta` reports `stop_reason == "tool_use"` instead of `"end_turn"`, **do not return the partial text as final**—execute every requested `tool_use` block and send a new `user` turn with matching `tool_result` blocks.
4. **Flip 4 — First-Party API to Vertex AI (`50 MB` PDF):**
   *If* a workflow sending `50 MB` inline PDFs moves from the first-party Anthropic API to Google Vertex AI, **split or pre-extract the PDF** because Vertex enforces a **`32 MB` / `100` visual page** ceiling and does not support the `500 MB` Files API.

---

## 7. Failure Modes & Troubleshooting

Most Domain 2 exam debugging questions show a realistic error log or truncated UI output. Use the table below to connect each symptom directly to the integration defect behind it.

| Symptom | Likely causes | Evidence to inspect | Correct diagnosis | Recommended fix | Exam trap |
|---|---|---|---|---|---|
| UI shows only thinking or first sentence and stops early | `SSE` handler breaks on `content_block_stop` instead of `message_stop` | `SSE` event log showing `index=0` `content_block_stop` before `index=1` | Client exited on block boundary, not message boundary | Accumulate all blocks until `message_stop`; read `stop_reason` from `message_delta` | Treating `content_block_stop` as end of stream |
| Retry storm on `429` that never recovers | Code retries all `RateLimitError` exceptions including `enforced_spend_limit_reached` | `429` JSON error body / `request-id` | Hard workspace spend cap hit, not transient `RPM`/`ITPM`/`OTPM` burst | Inspect error body; halt and page billing/ops on `enforced_spend_limit_reached` | Retrying every `429` blindly with exponential backoff |
| `400 BadRequestError` after upgrading to `claude-sonnet-5-5` | Payload still sends `thinking={"type": "enabled", "budget_tokens": ...}` or assistant prefill | Request JSON payload (`thinking` and trailing `assistant` message) | `4.7+`/`5.x` reject `budget_tokens` (`400`), and `4.6+` reject assistant prefill (`400`) | Switch to `thinking={"type": "adaptive"}` + `output_config={"effort": ...}`; remove prefill | Assuming `budget_tokens` and prefill remain valid on `5.x` |
| `400 BadRequestError` on Microsoft Foundry only | Request uses Files API, Agent Skills, Dynamic Filtering, or Programmatic Tool Calling | Target cloud endpoint vs. beta headers/features in request | Microsoft Foundry returns `400` on those 4 features | Use inline/chunked payloads and standard tool calling for Foundry parity | Assuming 100% feature parity across all cloud providers |
| `400 BadRequestError` on Vision request | Image exceeds `8000px` on one side (or `> 2000px` in multi-image batch) | Image pixel dimensions (`width x height`) | Exceeded Vision API dimension limit | Pre-resize images client-side to `<= 1568px` long edge | Sending raw `4000px+` screenshots assuming better `OCR` |
| Prompt works in Claude Code but fails via raw Messages API | Prompt relied on `.claude/rules/` or `CLAUDE.md` auto-loaded by Claude Code | Compare Claude Code session context vs. raw API `system` / `messages` | Raw Messages API has no surface scaffolding | Explicitly load and pass required rules into `system` at the application boundary | Assuming `claude.ai` / Claude Code rules apply automatically to API calls |

---

## 8. What Candidates Commonly Confuse

| Concept A | Concept B | Difference | How to identify in a scenario | Memory aid |
|---|---|---|---|---|
| **`content_block_stop`** | **`message_stop`** | `content_block_stop` ends one block (`thinking`, `text`, or `tool_use`); `message_stop` is the terminal event for the entire response. | Stream truncates after thinking or first block. | `content_block_stop` finishes one piece, whereas `message_stop` means the entire response is done. |
| **Transient `429` (`RPM`/`ITPM`/`OTPM`)** | **`429` `enforced_spend_limit_reached`** | Transient `429` clears after backoff; `enforced_spend_limit_reached` is a hard billing stop that never clears on retry. | Check whether the `429` error body cites spend limit vs. rate limit. | Retry rate-limit errors with jittered backoff, but halt and alert immediately on a spend limit. |
| **Message Batches API** | **Realtime Messages API (`ZDR`)** | Batches give `50%` off and `24h` turnaround with `29d` retention (no `ZDR`); Realtime supports `ZDR` and streaming. | Look for **`ZDR` / HIPAA / zero retention** vs. **overnight bulk cost savings**. | Batches save `50%` with 29-day retention, which means they are never eligible for `ZDR`. |
| **First-Party Files API (`500 MB`)** | **Bedrock / Vertex / Foundry** | Files API (`files-api-2025-04-14`) works on first-party API; Bedrock/Vertex use `~32 MB` inline caps and Foundry returns `400`. | Any multi-cloud or Bedrock/Vertex/Foundry constraint. | The Files API is available on the first-party Anthropic API only. |
| **`output_config={"format": ...}`** | **`output_format=` (`.parse()`)** | Both enforce structured JSON schemas; `output_config.format` is the raw `.create()` dict, while `output_format=` is the Python SDK kwarg on `.parse()`/`.stream()`. | Check whether the code calls `.create()` or `.parse()`/`.stream()`. | Pass `output_config` when calling `.create()`, and pass `output_format` when calling `.parse()`. |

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

---

## 10. Mastery Checklist & Remediation

- [ ] ✅ **SSE & `stop_reason`:** I wait for `message_stop`, read `stop_reason` from `message_delta`, and handle `tool_use`, `max_tokens`, `refusal`, and mid-stream `error` events. *(If missed, review [Section 3](#3-core-mental-model) and [Section 4.1](#41-messages-api-mechanics).)*
- [ ] ✅ **API Compatibility:** I use `thinking={"type": "adaptive"}` + `output_config={"effort": ...}` on `4.7+`/`5.x`, avoid assistant prefill on `4.6+`, and never combine `output_config.format` with Citations. *(If missed, review [Section 4.1](#41-messages-api-mechanics) and [Section 5](#5-progressive-worked-examples-python-312).)*
- [ ] ✅ **Vision & Batches:** I pre-resize Vision inputs to `<= 1568px` (`8000px` hard limit) and know Batch limits (`100K` req / `256 MB`, `24h`, `50%` off, `29d` retention, no `ZDR`). *(If missed, review [Section 4.1](#41-messages-api-mechanics).)*
- [ ] ✅ **Resilience & Cloud Parity:** I never retry `400`, `401`/`403`, or `enforced_spend_limit_reached` `429` errors, and I account for Bedrock/Vertex `32 MB` caps and Foundry `400` exclusions. *(If missed, review [Section 4.4](#44-integration-resilience-files-api--cloud-parity) and [Section 7](#7-failure-modes--troubleshooting).)*
- [ ] ✅ **SDLC & Surfaces:** I pin model snapshots, track retirements (`claude-sonnet-4-5-20250929` retired `2026-11-30`), and manage surface vs. raw API boundaries explicitly. *(If missed, review [Section 4.2](#42-application-boundary-and-surface-behavior) and [Section 4.3](#43-configuration-and-sdlc-integration).)*

---

## 11. Sources & Version Notes

*Verified against `RESEARCH/SOURCE-LEDGER.md` and `Exam-Blueprint.md` (`CCDV-F v1.1`) on `2026-12-01`.*

- **Official requirement (`CCDV-F v1.1`):** Domain 2 (`20%`, ~12 scored items) covers `Messages API Mechanics`, `Application Boundary and Surface Behavior`, `Configuration and SDLC Integration`, and `Integration Resilience` — [CCDV-F Exam Blueprint](../Exam-Blueprint.md).
- **Officially documented behavior:** `anthropic>=2.14.0` (`max_retries=2`, `timeout=600.0`, `.parse(output_format=...)`, `.stream()`) — [PyPI `anthropic` 2.14.0](https://pypi.org/project/anthropic/2.14.0/).
- **Officially documented behavior:** Streaming `SSE` lifecycle (`message_start` to `message_stop`, `message_delta`, mid-stream `error`) — [Streaming Messages](https://platform.claude.com/docs/en/build-with-claude/streaming).
- **Officially documented behavior:** Rate limits (`RPM`/`ITPM`/`OTPM`, `enforced_spend_limit_reached`) and retry semantics — [Rate Limits](https://platform.claude.com/docs/en/api/rate-limits).
- **Officially documented behavior:** Message Batches API (`100K` / `256 MB`, `24h`, `50%` off, `29d` retention, no `ZDR`) — [Batch Processing](https://platform.claude.com/docs/en/build-with-claude/batch-processing).
- **Officially documented behavior:** Cloud parity (Files API `500 MB`, Bedrock/Vertex `32 MB` cap, Foundry `400` exclusions) and model deprecations (`claude-sonnet-4-5-20250929` retired `2026-11-30`) — [Claude on Amazon Bedrock](https://platform.claude.com/docs/en/build-with-claude/claude-on-amazon-bedrock) and [Model Deprecations](https://platform.claude.com/docs/en/about-claude/models/model-deprecations).
- **Engineering best practice:** Client-side image resizing to `<= 1568px` long edge and gating `SDLC` prompt/schema changes in `CI` with `unittest`.
