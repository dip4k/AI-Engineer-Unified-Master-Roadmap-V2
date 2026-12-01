# Domain 2: Applications and Integration (`20%`)

**Blueprint Target:** ~12 of 60 scored items (highest-weighted domain) · **Named Skills (`v1.1`):** `Messages API Mechanics`, `Application Boundary and Surface Behavior`, `Configuration and SDLC Integration`, `Integration Resilience` · **Core Modules:** [M01](../../../../01-LLM-FOUNDATIONS/README.md), [M05](../../../../05-TOOLS-API-AND-MCP/README.md), [M09](../../../../09-OBSERVABILITY-AND-SRE/README.md), [M12](../../../../12-CODING-AGENTS-AND-AI-SDLC/README.md), [M13](../../../../13-MULTIMODAL-AI/README.md)

---

## 1. Why This Domain Matters

Domain 2 carries the **highest weight (`20%`)** on the `CCDV-F` exam because production AI failures most often happen at the integration boundary: stopping a stream handler on the wrong Server-Sent Events (`SSE`) event, retrying non-retryable HTTP `400` or spend-limit errors, overlooking cloud-provider payload caps, or assuming `claude.ai` surface behavior applies to raw Messages API calls.

---

## 2. Messages API Mechanics, Vision, & Streaming Lifecycle

Every Messages API request (`POST /v1/messages`) sends a `messages` array with **alternating `user` and `assistant` turns starting with `user`**, an optional top-level `system` prompt, optional `tools`, and execution parameters (`max_tokens`, `thinking`, `output_config`, `cache_control`). Each message contains typed `content` blocks (`text`, `image`, `document`, `tool_use`, `tool_result`, `thinking`).

Always inspect **`stop_reason`** on the final response to know *why* generation stopped:
- `end_turn`: Model completed its response naturally.
- `max_tokens`: Output hit your `max_tokens` ceiling (truncated—increase limit or paginate).
- `tool_use`: Model paused to request one or more tool calls; your application must execute them and append a `user` turn containing `tool_result` blocks.
- `stop_sequence`: Model emitted one of your configured `stop_sequences`.
- `refusal`: Safety classifier or policy boundary refused the request.

### Streaming SSE Lifecycle

When `stream=True`, **never** treat `content_block_stop` as the end of the message. A single response frequently emits multiple blocks (for example, `thinking` at `index=0`, `text` at `index=1`, and `tool_use` at `index=2`). Wait for **`message_stop`** as the terminal event, read `stop_reason` from **`message_delta`**, and handle mid-stream **`error`** events (such as `overloaded_error`) gracefully.

```mermaid
sequenceDiagram
    participant App as Python Application
    participant API as Anthropic Messages API
    App->>API: "POST /v1/messages (stream=True)"
    API-->>App: message_start
    API-->>App: "content_block_start (index=0, thinking or text)"
    API-->>App: content_block_delta
    API-->>App: "content_block_stop (index=0 - NOT end of response)"
    API-->>App: "content_block_start (index=1, text or tool_use)"
    API-->>App: content_block_delta
    API-->>App: "content_block_stop (index=1)"
    API-->>App: "message_delta (stop_reason='end_turn' or 'tool_use' or 'max_tokens')"
    API-->>App: "message_stop (Terminal Event)"
```

### Vision Sizing & Token Mechanics

Claude processes images in **`28 x 28` pixel patches** (on modern 4.x/5.x vision tokenization; ~1 token per patch). Images larger than **`1568px`** on the long edge are automatically downscaled before inference, wasting upload bandwidth without improving accuracy, while images exceeding **`8000px`** on either dimension (or `> 2000px` when sending many images in one request) are rejected with `400`. Pre-resize images client-side so the long edge is `<= 1568px` while preserving aspect ratio.

### Realtime Messages API vs. Message Batches API

| Dimension | Realtime Messages API | Message Batches API |
|---|---|---|
| **Latency / SLA** | Interactive (seconds, supports SSE streaming). | Asynchronous within a **24-hour** processing window (no streaming). |
| **Scale Limits** | Single request per HTTP call. | Up to **100,000 requests** or **256 MB** per batch. |
| **Pricing** | Standard per-token rate. | **50% cost discount** on input and output tokens. |
| **Data Retention & ZDR** | Eligible for Zero Data Retention (`ZDR`) agreements. | **29-day result retention**; **excluded from ZDR**. |

---

## 3. Application Boundary, Surfaces, & SDLC Configuration

- **Application Boundary & Surface Behavior:** End-user surfaces (`claude.ai`, Claude Desktop, Claude Code) inject their own system instructions, built-in tools, memory, and safety wrappers. When you call the **raw Messages API**, *none* of that harness scaffolding exists—your application owns the exact `system` prompt, conversation state, tool schemas, and citation enforcement.
- **Configuration & SDLC Integration:** Treat prompts and agent configs like production code. Pin **exact model snapshots** (e.g., `claude-sonnet-5-5` rather than unpinned moving aliases) in regulated pipelines, version system prompts alongside application code in Git, store project conventions in `CLAUDE.md` and `.claude/settings.json`, package reusable workflows as **Plugins**, and run evaluation gates in Continuous Integration (`CI`) before merging.

---

## 4. Integration Resilience, Files API, & Cloud Parity

The official Python Software Development Kit (`anthropic>=2.14.0`) defaults to `max_retries=2` and `timeout=600.0` seconds. Custom retry wrappers must distinguish permanent client/policy errors from transient capacity errors:

| HTTP Status / Exception | Root Meaning | Correct Production Recovery |
|---|---|---|
| `400 BadRequestError` | Invalid payload (e.g., `budget_tokens` on `5.x`, assistant prefill on `4.6+`, image `> 8000px`, unsupported cloud feature) | **Do not retry.** Fix request construction and alert engineering. |
| `401` / `403` | Invalid API key or insufficient workspace permissions | **Do not retry.** Rotate/fix credentials and check workspace role. |
| `429 RateLimitError` | Either transient RPM/ITPM/OTPM burst **or** `enforced_spend_limit_reached` | Retry with exponential backoff + jitter **only** for transient rate limits; **halt and alert immediately** on `enforced_spend_limit_reached`. |
| `529 overloaded_error` / mid-stream `error` | Upstream capacity saturation | Retry with exponential backoff + jitter, or fail over to a secondary model/region. |
| `APITimeoutError` | Request exceeded client timeout | Retry idempotent calls with bounded backoff; enable `stream=True` for long outputs. |

See [cert_diagnostics.py](../cert_diagnostics.py) (`parse_sse_stream`) for a runnable Python 3.12+ SSE parser handling `message_delta`, `message_stop`, and mid-stream `error` events.

### Files API & Cloud-Provider Parity

| Capability | First-Party Anthropic API | Amazon Bedrock / Google Vertex AI | Microsoft Foundry |
|---|---|---|---|
| **Files API (`500 MB`)** | Supported (`files-api-2025-04-14`). | Not supported (inline/cloud-bucket references instead). | **Returns `400`** (unsupported). |
| **Inline PDF / Document Cap** | `128 MB` inline PDFs; up to `600` pages on 1M-context models (`100` on 200K). | **`~32 MB`** payload cap; Vertex caps at **`100` visual pages**. | Standard inline limits; check model-specific cap. |
| **Agent Skills / Dynamic Filtering / Programmatic Tool Calling** | Supported. | Verify per-feature GA status. | **Returns `400`** on Files API, Agent Skills, dynamic filtering, and programmatic tool calling. |

---

## 5. Exam Distractor Traps & Constraint-Flip Twisters

### Exam Distractor Traps

- **Trap 1: `[Tempting Distractor]`** Close the SSE stream and return the answer to the user as soon as the first `content_block_stop` event arrives. **`-> [Why It Fails]`** A response can have multiple content blocks (e.g., a `thinking` block followed by `text` or `tool_use`). Stopping at the first `content_block_stop` drops the real answer. **`-> [Winning Answer]`** Accumulate blocks until **`message_stop`** and read `stop_reason` from **`message_delta`**.
- **Trap 2: `[Tempting Distractor]`** Retry all `429 RateLimitError` responses in a loop with exponential backoff up to 10 times. **`-> [Why It Fails]`** If the `429` body indicates `enforced_spend_limit_reached`, the organization has hit a hard billing cap and retries will always fail. **`-> [Winning Answer]`** Inspect the error type/code: retry transient RPM/TPM limits, but **halt and page billing/ops** on `enforced_spend_limit_reached`.
- **Trap 3: `[Tempting Distractor]`** Upload `4000 x 4000` pixel screenshots directly to save resizing code, assuming higher resolution always improves OCR. **`-> [Why It Fails]`** Claude downscales images above `1568px` on the long edge anyway, so sending `4000px` adds latency and payload bloat for zero accuracy gain. **`-> [Winning Answer]`** Downscale images client-side to **`<= 1568px`** on the long edge (and always stay under `8000px`).
- **Trap 4: `[Tempting Distractor]`** Use the **Message Batches API** for an overnight healthcare job that requires strict Zero Data Retention (`ZDR`). **`-> [Why It Fails]`** Message Batches retain results for **29 days** and are **excluded from ZDR**. **`-> [Winning Answer]`** Use the **Realtime Messages API** with rate-paced concurrency under a ZDR agreement.
- **Trap 5: `[Tempting Distractor]`** Use the `500 MB` Anthropic Files API and Agent Skills in a deployment targeting Microsoft Foundry. **`-> [Why It Fails]`** Microsoft Foundry returns HTTP `400` for the Files API, Agent Skills, dynamic filtering, and programmatic tool calling. **`-> [Winning Answer]`** Pre-extract or chunk documents to fit inline payload limits (`<= 32 MB` for Bedrock/Vertex parity) and avoid Foundry-excluded betas.

### What If the Constraint Flips?

1. **Flip 1 — Urgent Interactive to Nightly Bulk:** *If* a document-classification pipeline shifts from a 3-second user-facing UI to an overnight 80,000-document backfill (non-ZDR), **flip from the Realtime API to the Message Batches API** to cut token costs by **50%**.
2. **Flip 2 — Single-Turn Text to `tool_use` Loop:** *If* `message_delta` reports `stop_reason="tool_use"` instead of `"end_turn"`, **do not return the partial text as final**—execute the requested tool(s) and send a new `user` turn with `tool_result` blocks.
3. **Flip 3 — First-Party API to Vertex AI (`50 MB` PDF):** *If* a workflow sending `50 MB` inline PDFs moves from first-party Anthropic to Google Vertex AI, **split or pre-extract the PDF** because Vertex enforces a **`32 MB` / `100` visual page** ceiling.

---

## 6. Readiness Checklist

- [ ] I wait for `message_stop` in SSE streams, read `stop_reason` from `message_delta`, and handle mid-stream `error` events.
- [ ] I pre-resize Vision inputs to `<= 1568px` long edge (`28 x 28` patches, `8000px` max) and respect `user`/`assistant` alternation.
- [ ] I never retry `400`, `401`/`403`, or `enforced_spend_limit_reached` `429` errors, and I use backoff + jitter on transient `429`/`529`.
- [ ] I check Message Batches constraints (`100K` req / `256 MB`, `24h`, `50%` off, `29d` retention, no ZDR) and Bedrock/Vertex/Foundry parity before shipping.
