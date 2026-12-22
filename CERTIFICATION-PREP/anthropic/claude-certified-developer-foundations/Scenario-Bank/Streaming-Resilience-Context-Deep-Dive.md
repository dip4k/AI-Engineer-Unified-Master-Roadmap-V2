# 🌊 Deep-Dive Scenario: SSE Streaming, Error Semantics & Context Compaction (`CCDV-F v1.1`)

> 🔗 **Cross-Domain Synthesis:** Unifies `S05` (`D2.1`) and `S17` (`D6.1`) in [`Scenarios.md`](./Scenarios.md) with `D2.4` (Integration Resilience) into one end-to-end streaming, recovery, and context-management playbook.

---

## 1. The Big Picture (In Plain English)

Long-running agents and streaming web applications rarely fail with syntax errors—they fail subtly in production:
- **🫥 Blank UI:** Rendering stops when Claude emits a `thinking` block before a `text` block.
- **🔁 Retry storm:** Loops hammer an account that already hit its hard billing cap.
- **⛔ Compaction conflict:** Combining two incompatible context-compaction betas returns Hypertext Transfer Protocol (`HTTP`) `400`.

`CCDV-F v1.1` tests the exact **Server-Sent Events (`SSE`) lifecycle**, **error-retry boundaries**, and **context-compaction rules**.

**Everyday Analogy — A Multi-Course Meal vs. Leaving After the Appetizer:**
Treating `content_block_stop` as the end of a streamed response is like walking out of a restaurant as soon as the waiter clears your appetizer plate (`index=0`, `thinking`) before your main course (`index=1`, `text`) ever leaves the kitchen. In a multi-course meal, you stay seated until the check arrives (`message_stop`).

- **Domains Tested (`CCDV-F v1.1`):**
  - **Domain 2 (`20%`):** `D2.1` (`SSE` event lifecycle, `stop_reason`, and `tool_use` continuation), `D2.4` (Retryable vs. non-retryable errors and mid-stream `event: error`)
  - **Domain 6 (`15%`):** `D6.1` (`compact-2026-01-12` vs. `clear_tool_uses_20250919` conflict, `compact-2026-09-04`, Case Facts pinning, and `/clear`)

### Top 3 `CCDV-F v1.1` Mistakes to Watch Out For
1. **Breaking the `SSE` loop on `content_block_stop`:** When `thinking={"type": "adaptive"}` is enabled, block `0` is a `thinking` block and block `1` is the `text` block. Exiting on the first `content_block_stop` drops the entire answer with zero logged exceptions.
2. **Retrying HTTP `429` blindly when `error.type == "enforced_spend_limit_reached"`:** Standard `429 rate_limit_error` responses are transient and should be retried with exponential backoff and jitter, whereas `enforced_spend_limit_reached` is a hard billing cap that will never succeed on retry.
3. **Combining `compact-2026-01-12` and `clear_tool_uses_20250919` in one call:** Threshold compaction (`compact-2026-01-12`) and context editing (`context-management-2025-06-27`) are Application Programming Interface (`API`)-incompatible in the same request and always return `HTTP 400`.

---

## 2. Core Terminology & Study-Guide Anchor

For full wire-format event tables, error-code matrices, and compaction parameter references, see [D2 Study Guide](../Domain-Study-Guides/D2-Applications-and-Integration.md), [D6 Study Guide](../Domain-Study-Guides/D6-Prompt-and-Context-Engineering.md), and [Quick-Reference.md](../Cheat-Sheets/Quick-Reference.md). In this scenario, focus on four terms:
- **`content_block_stop` vs. `message_stop`:** `content_block_stop` closes only a single indexed block (`thinking`, `text`, or `tool_use`), whereas `message_stop` is the only signal that the full turn is complete.
- **`input_json_delta`:** Partial JSON string fragments for a `tool_use` block that must be buffered per `event.index` and parsed only when that block's `content_block_stop` fires.
- **`enforced_spend_limit_reached`:** A non-retryable `HTTP 429` sub-type indicating a hard workspace billing cap, unlike transient `rate_limit_error`.
- **Context rot & compaction compatibility:** Performance degrades as stale tool outputs bloat history; prune with `clear_tool_uses_20250919`, optionally pair with `compact-2026-09-04`, and never combine with `compact-2026-01-12`.

---

## 3. How the System Works (End-to-End Lifecycle)

The diagram below traces a single streaming request from the moment the `SSE` stream opens until your application commits a complete response, executes requested tools, or retries a transient failure.

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    Stream["SSE Stream Starts\n(HTTP 200 OK)"] --> Ev{"Incoming\nSSE Event?"}
    Ev -->|"content_block_delta"| Accum["Buffer by Block Index\n(thinking / text / json)"]
    Accum --> Ev
    Ev -->|"content_block_stop"| ParseBlock["Finalize Block\n(Parse tool JSON if\ntool_use); Keep Reading"]
    ParseBlock --> Ev
    Ev -->|"message_delta"| Reason["Capture stop_reason\n& output_tokens"]
    Reason --> Ev
    Ev -->|"error (e.g. 529)"| Discard["Discard Partial Output\nLog request-id + Retry"]
    Ev -->|"message_stop"| Commit["Commit Complete Turn\nCheck stop_reason"]
```

### Step-by-Step Walkthrough of a Multi-Block Stream
1. **Connection opens (`message_start`):** The API returns `HTTP 200 OK` and sends `message_start` with the message ID and initial `input_tokens`.
2. **Block `0` streams (`thinking`):** With adaptive thinking enabled, Claude emits `content_block_start` (`index=0`), `thinking_delta` events, and `content_block_stop` (`index=0`). Your handler **must keep reading** here.
3. **Subsequent blocks stream (`text` or `tool_use`):** Claude opens `index=1` (and `index=2` for tools), streams `text_delta` or `input_json_delta` fragments, and closes each block with `content_block_stop`.
4. **Stop metadata arrives (`message_delta`):** After all blocks close, `message_delta` delivers the authoritative `stop_reason` (`"end_turn"`, `"tool_use"`, or `"max_tokens"`) and final `output_tokens`.
5. **Stream terminates (`message_stop`):** Only `message_stop` confirms the response is complete. If the stream closes early or emits `event: error`, discard the partial buffer and retry cleanly.

---

## 4. Resilient Multi-Block Streaming Pattern (`D2.1` & `D2.4`)

The Python 3.12+ function below combines multi-block `SSE` parsing (`thinking`, `text`, and `tool_use` JSON buffering) with domain-accurate retry classification. For the raw `SSE` wire format, `tool_result` continuation, and full status-code reference, see [D2 Study Guide](../Domain-Study-Guides/D2-Applications-and-Integration.md).

```python
import json, random, time
from typing import Any
from anthropic import Anthropic, APIStatusError, APITimeoutError, RateLimitError


def stream_turn_with_resilience(
    client: Anthropic, messages: list[dict[str, Any]], tools: list[dict[str, Any]], max_attempts: int = 4
) -> tuple[str, str | None, list[dict[str, Any]], Any]:
    """Stream one multi-block turn with safe JSON buffering and retry classification."""
    for attempt in range(1, max_attempts + 1):
        text_chunks, json_bufs, tool_meta, parsed_tools = [], {}, {}, []
        stop_reason, saw_stop = None, False
        try:
            with client.messages.stream(
                model="claude-haiku-5-5", max_tokens=2048,
                thinking={"type": "adaptive"}, tools=tools, messages=messages,
            ) as stream:
                for ev in stream:
                    if ev.type == "content_block_start" and ev.content_block.type == "tool_use":
                        tool_meta[ev.index] = {"id": ev.content_block.id, "name": ev.content_block.name}
                        json_bufs[ev.index] = []
                    elif ev.type == "content_block_delta":
                        if ev.delta.type == "text_delta":
                            text_chunks.append(ev.delta.text)
                        elif ev.delta.type == "input_json_delta":
                            json_bufs[ev.index].append(ev.delta.partial_json)
                    elif ev.type == "content_block_stop" and ev.index in tool_meta:
                        meta = tool_meta[ev.index]
                        parsed_tools.append({**meta, "input": json.loads("".join(json_bufs[ev.index]) or "{}")})
                    elif ev.type == "message_delta":
                        stop_reason = getattr(ev.delta, "stop_reason", None)
                    elif ev.type == "error":
                        raise RuntimeError(f"Mid-stream SSE error: {ev.error.type}")
                    elif ev.type == "message_stop":
                        saw_stop = True
                if not saw_stop:
                    raise RuntimeError("Stream truncated before message_stop.")
                return "".join(text_chunks), stop_reason, parsed_tools, stream.get_final_message()
        except RateLimitError as exc:
            if "enforced_spend_limit_reached" in str(exc).lower() or attempt == max_attempts:
                raise
        except APIStatusError as exc:
            if exc.status_code not in (500, 502, 503, 529) or attempt == max_attempts:
                raise
        except (APITimeoutError, RuntimeError):
            if attempt == max_attempts:
                raise
        time.sleep(min(16.0, (2 ** (attempt - 1)) + random.uniform(0.0, 0.5)))
    raise RuntimeError("Exhausted retry attempts.")
```

When `stop_reason == "tool_use"`, append `{"role": "assistant", "content": final_message.content}` **unchanged** (preserving `ThinkingBlock` cryptographic signatures) followed by a `user` turn containing one `tool_result` block per `tool_use.id`.

---

## 5. Long-Session Context Pruning & Compaction (`D6.1`)

When multi-turn tool runs bloat history past `40K`–`120K` tokens, combine four defenses instead of letting context rot set in:
1. **Shape tool outputs & isolate noisy runs:** Return concise failure summaries from tools, and run broad test suites in subagents.
2. **Prune stale tool results safely:** Use `betas=["context-management-2025-06-27", "compact-2026-09-04"]` with `clear_tool_uses_20250919`—**never** pair `clear_tool_uses_20250919` with `compact-2026-01-12` (`HTTP 400`).
3. **Pin exact Case Facts:** Keep critical IDs, dollar amounts, and constraints in a `<case_facts>` block in `system` so compaction never rounds `$149.99` to `~$150`.
4. **Use `/clear` on task switches:** Start a fresh session instead of `/compact` when switching to an unrelated repository or task.

```python
response = client.beta.messages.create(
    model="claude-haiku-5-5",
    max_tokens=1024,
    system=[{"type": "text", "text": f"Senior debugger.\n<case_facts>\n{case_facts}\n</case_facts>"}],
    betas=["context-management-2025-06-27", "compact-2026-09-04"],
    context_management={"edits": [{"type": "clear_tool_uses_20250919", "trigger": {"type": "input_tokens", "value": 40_000}}]},
    messages=messages,
)
```

---

## 6. Cross-Domain Practice Questions

> 💡 For `S05` (blank UI with adaptive thinking) and `S17` (`compact-2026-01-12` + `clear_tool_uses_20250919` `HTTP 400`), practice directly in [`Scenarios.md`](./Scenarios.md). Below are two cross-domain synthesis questions.

### Q1. Retry Storm on `429` vs. Mid-Stream `529`
A production worker retries every `RateLimitError` (`429`) up to 5 times, and parses whatever JSON arrived before an `event: error` (`529 overloaded_error`) so the user still gets a partial result. During a billing incident, logs show thousands of failed retries. What two fixes are required?

- **A)** Retry `400` errors as well, and pad truncated JSON with `"}"` before parsing.
- **B)** Fail fast without retrying when `429` contains `enforced_spend_limit_reached`, and discard partial output on mid-stream `event: error` (`529`) before retrying with exponential backoff and jitter.
- **C)** Disable streaming so `529` errors never occur.
- **D)** Ignore `event: error` and wait for `message_stop` anyway.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D2.4` (Integration Resilience & Error Classification)
- **Why Correct (`B`):** `enforced_spend_limit_reached` indicates a hard workspace spend cap that cannot recover via retries, so it must fail fast and alert billing. Meanwhile, a mid-stream `event: error` (`529`) leaves the output incomplete and never sends `message_stop`, so partial output must be discarded before retrying with backoff and jitter.
- **Why Other Options Are Incorrect:**
  - **A is wrong:** `400` errors are permanent client bugs, and patching truncated JSON produces corrupted data.
  - **C is wrong:** Non-streaming requests can still receive `HTTP 529` overloaded errors.
  - **D is wrong:** After a mid-stream `event: error`, the server closes the stream without sending `message_stop`.
- **When to Pick Which (Exam Hint):** Always inspect the `429` error body for `enforced_spend_limit_reached` (fail fast) vs. `rate_limit_error` (retry with jitter), and never parse partial buffers after a mid-stream `event: error`.

</details>

---

### Q2. Streaming `tool_use` Arguments & Long-Session History Preservation
An agent streams `tool_use` calls with `thinking={"type": "adaptive"}` and `clear_tool_uses_20250919`. An engineer calls `json.loads(event.delta.partial_json)` inside `content_block_delta` and strips `ThinkingBlock` items before appending the assistant turn to `messages` to save tokens. Both tool parsing and the next API turn fail. What fixes both bugs?

- **A)** Buffer `input_json_delta` per `event.index` and parse on `content_block_stop`, and append `final_message.content` unchanged so `ThinkingBlock` signatures stay intact while `clear_tool_uses_20250919` prunes old tool payloads.
- **B)** Call `json.loads()` on `message_start` and add `compact-2026-01-12` to the `betas` list.
- **C)** Set `tool_choice={"type": "any"}` alongside `thinking={"type": "adaptive"}` so JSON arrives in one chunk.
- **D)** Skip `tool_result` blocks when `stop_reason == "tool_use"`.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D2.1` (`SSE` Tool-Use Streaming) & `D6.1` (Context Management)
- **Why Correct (`A`):** `input_json_delta` delivers partial JSON fragments that must be buffered per `event.index` until `content_block_stop`. Preserving `ThinkingBlock` signatures verbatim avoids `HTTP 400` on the next turn, while `clear_tool_uses_20250919` safely prunes older tool payloads.
- **Why Other Options Are Incorrect:**
  - **B is wrong:** `message_start` has no tool arguments, and combining `compact-2026-01-12` with `clear_tool_uses_20250919` returns `HTTP 400`.
  - **C is wrong:** Forced `tool_choice={"type": "any"}` is rejected with `HTTP 400` when adaptive thinking is enabled.
  - **D is wrong:** Every `tool_use.id` must be answered by a matching `tool_result` in the next `user` turn.
- **When to Pick Which (Exam Hint):** Buffer `input_json_delta` per `event.index` until `content_block_stop`, keep `ThinkingBlock` signatures intact, and prune old tool outputs via `clear_tool_uses_20250919`.

</details>

---

## 7. Self-Check & Exam-Day Memory Hook

**Exam-Day Memory Hook:** *"Consume `SSE` streams until `message_stop` (never `break` on `content_block_stop`), buffer `input_json_delta` per `index` until block stop, fail fast on `400` and `429 enforced_spend_limit_reached`, discard partial output on mid-stream `event: error`, never mix `compact-2026-01-12` with `clear_tool_uses_20250919`, pin `<case_facts>`, and `/clear` on unrelated task switches."*
