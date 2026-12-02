# 🌊 Deep-Dive Scenario: SSE Streaming, Error Semantics & Context Compaction (`CCDV-F v1.1`)

> 🔗 **Cross-Domain Synthesis:** Unifies `S05` (`D2.1`) and `S17` (`D6.1`) with `D2.4` (Integration Resilience) into one lifecycle and recovery playbook.

---

## 1. The Big Picture (In Plain English)

Long-running agents and streaming web UIs fail in subtle ways: a UI renders blank responses when `thinking` runs before `text`, a retry loop hammers an account that hit its hard spend cap, or an engineer enables two incompatible context-compaction betas and gets `HTTP 400`. `CCDV-F v1.1` tests whether you know the **exact lifecycle events**, **error semantics**, and **compaction boundaries**.

**Everyday Analogy — A Multi-Course Meal vs. Leaving After the Appetizer:**
Treating `content_block_stop` as the end of a streamed response is like walking out of a restaurant as soon as the waiter clears the appetizer plate (`index=0`, `thinking`) before the main course (`index=1`, `text`) ever arrives. You only leave when the check arrives (`message_stop`).

- **Domains Tested (`CCDV-F v1.1`):**
  - **Domain 2 (`20%`):** `D2.1` (SSE event lifecycle & `stop_reason`), `D2.4` (Retryable vs. non-retryable errors & mid-stream `event: error`)
  - **Domain 6 (`15%`):** `D6.1` (`compact-2026-01-12` vs. `clear_tool_uses_20250919` conflict, `compact-2026-09-04`, and `/clear`)

### Top 3 `CCDV-F v1.1` Mistakes to Watch Out For
1. **Breaking the SSE loop on `content_block_stop`:** Drops `text` whenever `index=0` is a `thinking` block. Always consume until `message_stop` and read `stop_reason` from `message_delta`.
2. **Retrying `429` blindly when `error.type == "enforced_spend_limit_reached"`:** Standard `429 rate_limit_error` is retryable with backoff + jitter; `enforced_spend_limit_reached` is **not** retryable.
3. **Combining `compact-2026-01-12` and `clear_tool_uses_20250919` in one call:** Returns **`HTTP 400`**.

---

## 2. How the System Works

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    Stream["SSE Stream Starts"] --> Ev{"Event Type?"}
    Ev -->|"content_block_stop"| Keep["Keep Reading\n(More blocks follow!)"]
    Ev -->|"message_delta"| Reason["Capture stop_reason\n(end_turn / max_tokens)"]
    Ev -->|"error (529)"| Discard["Discard Partial Output\n+ Retry w/ Jitter"]
    Ev -->|"message_stop"| Done["Commit Complete\nResponse"]
```

---

## 3. Core Design Rules (Why Naive Fixes Fail)

1. **Multi-block SSE streams require `message_stop` (and paired `tool_result`s):**
   With `thinking={"type": "adaptive"}`, block `0` is `thinking` and block `1` is `text`. Breaking on `content_block_stop` exits after `thinking` and produces a blank UI with zero logged exceptions. When `stop_reason == "tool_use"`, every `tool_use.id` must be answered by a matching `tool_result` in the next `user` turn:
   ```python
   # Fixed SSE loop: never break on content_block_stop
   chunks, stop_reason = [], None
   for event in stream:
       if event.type == "content_block_delta" and getattr(event.delta, "text", None):
           chunks.append(event.delta.text)
       elif event.type == "message_delta":
           stop_reason = event.delta.stop_reason
       elif event.type == "error":
           raise RuntimeError(f"Mid-stream error: {event.error.type}")  # discard partial chunks
       elif event.type == "message_stop":
           break
   ```
   ```text
   // Sample SSE wire sequence: only message_stop ends the response
   event: content_block_stop   data: {"type":"content_block_stop","index":0}          <-- thinking block ended (keep reading!)
   event: content_block_delta  data: {"type":"content_block_delta","index":1,"delta":{"type":"text_delta","text":"..."}}
   event: message_delta        data: {"type":"message_delta","delta":{"stop_reason":"end_turn"},"usage":{"output_tokens":42}}
   event: message_stop         data: {"type":"message_stop"}                          <-- terminal event
   ```
2. **Never parse partial JSON after mid-stream `event: error`:**
   If a stream emits `event: error` (`overloaded_error`, `529`) and never sends `message_stop`, discard the partial buffer, log `request-id`, and retry with exponential backoff + jitter.
3. **Distinguish `429` causes before retrying:**
   `429 rate_limit_error` and `529 overloaded_error` are transient and retryable; `429 enforced_spend_limit_reached` and `400 invalid_request_error` must **fail fast**:
   ```python
   is_retryable = status_code in (429, 500, 503, 529) and error_type != "enforced_spend_limit_reached"
   ```
4. **Pick one context strategy—and use `/clear` on task switches:**
   Never mix `compact-2026-01-12` with `clear_tool_uses_20250919` (`HTTP 400`). Use `clear_tool_uses_20250919` for lightweight tool-output pruning, or `compact-2026-09-04` for on-demand compaction, and start a fresh session (`/clear`) when switching to an unrelated task.

---

## 4. Practice Questions (Try Before Peeking!)

### Q1. Blank Responses With `thinking={"type": "adaptive"}`
A streaming handler loops over SSE events, appends `event.delta.text`, and executes `break` when `event.type == "content_block_stop"`. `30%` of responses render blank with zero errors. What is the fix?

- **A)** Increase `max_tokens` to `128000` while keeping `break` on `content_block_stop`.
- **B)** Remove the `break` on `content_block_stop`, consume until `message_stop`, capture `stop_reason` from `message_delta`, and handle mid-stream `error` events.
- **C)** Break on `message_start` so headers are checked first.
- **D)** Set `temperature=0.0` so only one block is emitted.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D2.1` & `D2.4` (SSE Lifecycle & Integration Resilience)
- **Why Correct (`B`):** `content_block_stop` closes only the current block (such as `index=0` `thinking`), not the message. Consuming until `message_stop` ensures `text` and `tool_use` blocks are received, while `message_delta` provides `stop_reason`.
- **Why Other Options Are Incorrect:**
  - **A is wrong:** Higher `max_tokens` does not stop `break` from exiting after block `0`.
  - **C is wrong:** `message_start` fires before any content deltas arrive.
  - **D is wrong:** `temperature=0.0` returns `400` on `4.7+`/`5.x` and does not prevent multi-block responses.
- **When to Pick Which (Exam Hint):** Remember that `content_block_stop` closes **one block**, `message_delta` delivers **`stop_reason`**, and `message_stop` marks the **end of the message**.

</details>

---

### Q2. `HTTP 400` When Enabling Context Compaction & Tool Clearing
After 20 `pytest` runs bloat context to `120K` tokens, an engineer enables **both** `compact-2026-01-12` and `clear_tool_uses_20250919` (`context-management-2025-06-27`) in the same request and gets `HTTP 400`. What is the right fix?

- **A)** Retry the `400` error with `max_retries=3`.
- **B)** Use **one** strategy (`clear_tool_uses_20250919` or `compact-2026-09-04`), isolate noisy test output in a subagent, and use `/clear` when switching to an unrelated task.
- **C)** Switch to a `1M`-token window and disable all pruning.
- **D)** Run `/compact` when switching to an unrelated repository.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D6.1` (Context Management for Long-Running Sessions)
- **Why Correct (`B`):** `compact-2026-01-12` is API-incompatible with `clear_tool_uses_20250919` in the same request. Using a single strategy (or `compact-2026-09-04`), isolating noisy tool runs in subagents, and starting fresh on task switches resolves both the `400` and the context bloat.
- **Why Other Options Are Incorrect:**
  - **A is wrong:** `400` parameter conflicts never succeed on retry.
  - **C is wrong:** Larger windows still suffer context rot and higher input cost.
  - **D is wrong:** Unrelated tasks require a fresh session (`/clear`), not a summary of the previous task.
- **When to Pick Which (Exam Hint):** Never combine `compact-2026-01-12` with `clear_tool_uses_20250919` in the same request, and use `/clear` whenever the user switches to an unrelated task.

</details>

---

## 5. Self-Check & Exam-Day Memory Hook

- [ ] I consume SSE streams until `message_stop` (never `break` on `content_block_stop`) and read `stop_reason` from `message_delta`.
- [ ] I discard partial output on mid-stream `event: error` (`529`) and never retry `429 enforced_spend_limit_reached`.
- [ ] I never combine `compact-2026-01-12` with `clear_tool_uses_20250919`, and I use `/clear` on unrelated task switches.

**Exam-Day Memory Hook:** *"Stop on `message_stop` (not `content_block_stop`), never retry `enforced_spend_limit_reached`, never mix `compact-2026-01-12` with `clear_tool_uses_20250919`."*
