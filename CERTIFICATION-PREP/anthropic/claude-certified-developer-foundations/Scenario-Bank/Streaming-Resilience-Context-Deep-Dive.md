# 🌊 Deep-Dive Scenario: SSE Streaming, Error Semantics & Context Compaction (`CCDV-F v1.1`)

> 🔗 **Cross-Domain Synthesis:** Unifies `S05` (`D2.1`) and `S17` (`D6.1`) in [`Scenarios.md`](./Scenarios.md) with `D2.4` (Integration Resilience) into one end-to-end streaming, recovery, and context-management playbook with runnable Python 3.12+ patterns.

---

## 1. The Big Picture (In Plain English)

Long-running agents and streaming web applications rarely crash with obvious syntax errors. Instead, they fail in subtle, production-breaking ways: a User Interface (`UI`) renders a completely blank screen when Claude emits a `thinking` block before a `text` block, a retry loop hammers an account that has already hit its hard billing cap, or an engineer enables two incompatible context-compaction betas in the same request and receives Hypertext Transfer Protocol (`HTTP`) `400`. The `CCDV-F v1.1` exam tests whether you understand the **exact Server-Sent Events (`SSE`) lifecycle**, **error-retry boundaries**, and **context-compaction rules** needed to keep these systems reliable.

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

## 2. Key Terms Explained Simply (Focused on Real Use Cases)

Before diving into code, make sure each term below is clear in the context of a live production application:

| Term | Plain-English Meaning | Why It Matters in Production |
|---|---|---|
| **Server-Sent Events (`SSE`)** | A one-way streaming protocol where the server pushes small labeled events (`event:` + `data:`) over a single `HTTP` connection as tokens are generated. | Lets a chat `UI` display words in real time instead of making the user wait 15 seconds for a complete response. |
| **`content_block_stop`** | The `SSE` event that marks the end of **one** content block (for example, `index=0` `thinking`), **not** the end of the whole message. | If your loop breaks on `content_block_stop`, users see blank answers whenever `thinking` or `tool_use` blocks appear. |
| **`message_delta` & `stop_reason`** | A late-stream `SSE` event carrying the final `stop_reason` (`"end_turn"`, `"max_tokens"`, `"tool_use"`, `"stop_sequence"`, `"refusal"`) and cumulative `output_tokens`. | Tells your application *why* Claude stopped—so you know whether to render the answer, execute a tool, or warn about truncation. |
| **`message_stop`** | The **true terminal `SSE` event** that confirms the entire response finished cleanly. | Only after receiving `message_stop` should your code mark a streamed response as complete and commit it to state. |
| **`input_json_delta`** | Streaming chunks of JavaScript Object Notation (`JSON`) arguments (`partial_json`) for a `tool_use` block. | You must buffer these fragments by block `index` and run `json.loads()` **only** when that block's `content_block_stop` arrives. |
| **Mid-stream `event: error`** | An error event (often `529 overloaded_error`) sent *after* `HTTP 200 OK` headers have already been delivered and tokens have started streaming. | Because the `HTTP` status was already `200`, your stream parser must explicitly catch `event.type == "error"`, discard partial text/JSON, log `request-id`, and retry. |
| **`enforced_spend_limit_reached`** | A specific `429` error body meaning the workspace hit its hard monthly or configured spend cap. | Unlike transient Requests Per Minute (`RPM`) or Input Tokens Per Minute (`ITPM`) limits, retrying this error wastes compute and creates a retry storm. |
| **`clear_tool_uses_20250919`** | A server-side context-editing rule (enabled via beta `context-management-2025-06-27`) that strips stale tool outputs while keeping recent turns intact. | Prevents 50-KB log dumps or `pytest` outputs from bloating token costs and degrading attention across a 30-turn agent session. |
| **`compact-2026-01-12` vs. `compact-2026-09-04`** | Two server-side compaction betas: `compact-2026-01-12` triggers automatically at a token threshold, while `compact-2026-09-04` triggers **on demand**. | `compact-2026-01-12` returns `HTTP 400` if paired with `clear_tool_uses_20250919`; `compact-2026-09-04` can be paired safely with tool-output pruning. |
| **`/clear` vs. `/compact`** | `/clear` starts a brand-new session with empty history; `/compact` summarizes the current session to free up tokens. | Use `/compact` at phase boundaries within the *same* project, and use `/clear` whenever switching to an *unrelated* task so old assumptions do not leak. |

---

## 3. How the System Works (End-to-End Lifecycle)

The diagram below traces a single streaming request from the moment the `SSE` stream opens until your application either commits a complete response, executes requested tools, or retries a transient failure.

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
1. **Connection opens (`message_start`):** The API returns `HTTP 200 OK` and sends `message_start` containing the message ID (`msg_...`) and initial `input_tokens`. No answer text has arrived yet.
2. **Block `0` streams (`thinking`):** With `thinking={"type": "adaptive"}`, Claude sends `content_block_start` (`index=0`, `type="thinking"`), followed by `thinking_delta` events, and finally `content_block_stop` (`index=0`). Your handler **must keep reading** here.
3. **Block `1` streams (`text` or `tool_use`):** Claude sends `content_block_start` (`index=1`), streams `text_delta` (or `input_json_delta` fragments for a tool call), and closes block `1` with `content_block_stop` (`index=1`).
4. **Stop metadata arrives (`message_delta`):** After all content blocks finish, `message_delta` delivers the authoritative `stop_reason` (such as `"end_turn"`, `"tool_use"`, or `"max_tokens"`) and final `output_tokens`.
5. **Stream terminates (`message_stop`):** Only `message_stop` confirms the response is complete. If the stream closes without `message_stop` or emits `event: error` mid-stream, treat the partial buffer as corrupted and retry cleanly.

---

## 4. Usage Flow 1: Multi-Block `SSE` Streaming & Tool-Use Loop (`D2.1`)

**Use Case:** You are building a live assistant endpoint that uses `thinking={"type": "adaptive"}` and tools (for example, `lookup_order`). You want to stream text to the user as it arrives, assemble tool arguments safely, and continue the conversation when `stop_reason == "tool_use"`.

### Sample `SSE` Wire Sequence (What Actually Travels Over HTTP)

Notice how block `0` (`thinking`), block `1` (`text`), and block `2` (`tool_use`) each have their own `content_block_start` and `content_block_stop`, while `message_delta` and `message_stop` appear only once at the end:

```text
event: message_start
data: {"type":"message_start","message":{"id":"msg_01AbC","role":"assistant","usage":{"input_tokens":180}}}

event: content_block_start
data: {"type":"content_block_start","index":0,"content_block":{"type":"thinking","thinking":""}}
event: content_block_delta
data: {"type":"content_block_delta","index":0,"delta":{"type":"thinking_delta","thinking":"I should check order ORD-10492 first."}}
event: content_block_stop
data: {"type":"content_block_stop","index":0}

event: content_block_start
data: {"type":"content_block_start","index":1,"content_block":{"type":"text","text":""}}
event: content_block_delta
data: {"type":"content_block_delta","index":1,"delta":{"type":"text_delta","text":"Let me look up that order for you."}}
event: content_block_stop
data: {"type":"content_block_stop","index":1}

event: content_block_start
data: {"type":"content_block_start","index":2,"content_block":{"type":"tool_use","id":"toolu_01XyZ","name":"lookup_order","input":{}}}
event: content_block_delta
data: {"type":"content_block_delta","index":2,"delta":{"type":"input_json_delta","partial_json":"{\"order_id\": \"ORD-10492\"}"}}
event: content_block_stop
data: {"type":"content_block_stop","index":2}

event: message_delta
data: {"type":"message_delta","delta":{"stop_reason":"tool_use"},"usage":{"output_tokens":64}}

event: message_stop
data: {"type":"message_stop"}
```

### Complete Python 3.12+ Streaming & Tool-Loop Sample

Using the official `anthropic` Software Development Kit (`SDK`, `v2.14.0+`), `client.messages.stream(...)` gives you both raw `SSE` events and `stream.get_final_message()`, which preserves `ThinkingBlock` signatures verbatim when you append the assistant turn back into `messages`:

```python
import json
from typing import Any
from anthropic import Anthropic


def stream_one_turn(
    client: Anthropic,
    messages: list[dict[str, Any]],
    tools: list[dict[str, Any]],
) -> tuple[str, str | None, list[dict[str, Any]], Any]:
    """Stream one Messages API turn across thinking, text, and tool_use blocks."""
    text_chunks: list[str] = []
    tool_json_buffers: dict[int, list[str]] = {}
    tool_meta: dict[int, dict[str, str]] = {}
    parsed_tools: list[dict[str, Any]] = []
    stop_reason: str | None = None
    saw_message_stop = False

    with client.messages.stream(
        model="claude-sonnet-5-5",
        max_tokens=2048,
        thinking={"type": "adaptive"},
        tools=tools,
        messages=messages,
    ) as stream:
        for event in stream:
            if event.type == "content_block_start":
                block = event.content_block
                if block.type == "tool_use":
                    tool_meta[event.index] = {"id": block.id, "name": block.name}
                    tool_json_buffers[event.index] = []

            elif event.type == "content_block_delta":
                if event.delta.type == "text_delta":
                    text_chunks.append(event.delta.text)
                elif event.delta.type == "input_json_delta":
                    tool_json_buffers[event.index].append(event.delta.partial_json)
                elif event.delta.type == "thinking_delta":
                    # Optional: forward reasoning trace to an internal debug log.
                    pass

            elif event.type == "content_block_stop":
                # Only finalize the block that just closed; NEVER break the loop here.
                if event.index in tool_meta:
                    raw_args = "".join(tool_json_buffers[event.index]) or "{}"
                    meta = tool_meta[event.index]
                    parsed_tools.append(
                        {"id": meta["id"], "name": meta["name"], "input": json.loads(raw_args)}
                    )

            elif event.type == "message_delta":
                stop_reason = getattr(event.delta, "stop_reason", None)

            elif event.type == "error":
                raise RuntimeError(f"Mid-stream SSE error: {event.error.type}")

            elif event.type == "message_stop":
                saw_message_stop = True

        if not saw_message_stop:
            raise RuntimeError("Stream ended before message_stop; discarding partial output.")

        final_message = stream.get_final_message()

    return "".join(text_chunks), stop_reason, parsed_tools, final_message
```

**How to handle `stop_reason == "tool_use"` cleanly:**
1. Append `{"role": "assistant", "content": final_message.content}` **unchanged** so `ThinkingBlock` cryptographic signatures remain intact (stripping or modifying thinking blocks causes `HTTP 400`).
2. Execute each tool in `parsed_tools` and append a single `user` message containing one `tool_result` block per `tool_use.id`.
3. For asynchronous web backends (such as FastAPI), swap `Anthropic` for `AsyncAnthropic` and use `async with client.messages.stream(...) as stream:` with `async for event in stream:`.

```python
# Continuing the conversation after stop_reason == "tool_use"
if stop_reason == "tool_use":
    messages.append({"role": "assistant", "content": final_message.content})
    tool_results = [
        {
            "type": "tool_result",
            "tool_use_id": call["id"],
            "content": run_tool(call["name"], call["input"]),
        }
        for call in parsed_tools
    ]
    messages.append({"role": "user", "content": tool_results})
```

---

## 5. Usage Flow 2: Error Classification & Mid-Stream Recovery (`D2.4`)

**Use Case:** Your production service calls Claude under heavy traffic. Sometimes it hits a transient rate limit (`429`) or server overload (`529`), and occasionally a workspace hits its hard monthly spend limit (`429 enforced_spend_limit_reached`) or sends a malformed request (`400`). You need a retry wrapper that recovers from transient glitches without triggering a retry storm on permanent failures.

### Retry Decision Table

| Error Condition | Retryable? | Root Cause | Required Engineering Action |
|---|---|---|---|
| `429` (`rate_limit_error`) | **Yes** | Transient `RPM`, `ITPM`, or `OTPM` quota burst | Retry with exponential backoff plus random jitter; respect `Retry-After` if present |
| `429` (`enforced_spend_limit_reached`) | **No (Fail Fast)** | Workspace hit its hard billing spend cap | Halt retries immediately, log `request-id`, and alert billing/operations |
| `529` (`overloaded_error`) or `500`/`502`/`503` | **Yes** | Temporary Anthropic capacity or upstream server spike | Discard any partial stream buffer and retry with exponential backoff plus jitter |
| Mid-stream `event: error` | **Yes** | Stream failed after `HTTP 200` headers were sent | Discard partial text/JSON (never parse truncated JSON), log `request-id`, and retry |
| `400`, `401`, `403`, `404` | **No (Fail Fast)** | Invalid schema/beta combo, bad key, or missing model | Fix the request or credentials; retrying will fail every time |

### Complete Python 3.12+ Resilient Retry Wrapper

```python
import logging
import random
import time
from typing import Any
from anthropic import Anthropic, APIStatusError, APITimeoutError, RateLimitError

logger = logging.getLogger(__name__)


def call_stream_with_resilience(
    client: Anthropic,
    messages: list[dict[str, Any]],
    max_attempts: int = 4,
) -> tuple[str, str | None]:
    """Stream a Messages API response with domain-accurate retry classification."""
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
                        raise RuntimeError(f"Mid-stream SSE error: {event.error.type}")

            if not saw_message_stop:
                raise RuntimeError("Stream ended before message_stop.")
            return "".join(text_chunks), stop_reason

        except RateLimitError as exc:
            # Inspect the 429 body: hard spend caps must NEVER be retried.
            if "enforced_spend_limit_reached" in str(exc).lower():
                logger.error("Spend cap reached; halting retries. request_id=%s", getattr(exc, "request_id", None))
                raise RuntimeError("Workspace spend limit reached; halt retries and alert billing.") from exc
            if attempt == max_attempts:
                raise

        except (APITimeoutError, RuntimeError) as exc:
            # Handles socket timeouts and mid-stream SSE error/truncation events.
            logger.warning("Transient stream failure on attempt %d: %s", attempt, exc)
            if attempt == max_attempts:
                raise

        except APIStatusError as exc:
            # Retry only transient 5xx / 529 overloaded errors; fail fast on 400/401/403/404.
            if exc.status_code not in (500, 502, 503, 529) or attempt == max_attempts:
                logger.error("Non-retryable API error %s: %s", exc.status_code, exc)
                raise

        # Exponential backoff with random jitter prevents synchronized retry storms.
        delay = min(16.0, (2 ** (attempt - 1)) + random.uniform(0.0, 0.5))
        time.sleep(delay)

    raise RuntimeError("Exhausted retry attempts.")
```

---

## 6. Usage Flow 3: Long-Session Context Pruning & Compaction (`D6.1`)

**Use Case:** A 30-turn coding agent runs `pytest` and `git diff` 20 times, bloating the conversation to `120K` tokens. Latency spikes, early architectural constraints start getting ignored (**context rot**), and an engineer tries to enable both `compact-2026-01-12` and `clear_tool_uses_20250919` in the same request, causing `HTTP 400`.

### Step-by-Step Context Hygiene Playbook
1. **Shape tool outputs first:** Return only the failing test names and last 20 lines of tracebacks from `run_tests` instead of dumping 50 KB of passing logs.
2. **Isolate noisy work in subagents:** Run broad codebase searches or multi-file test suites in a subagent so only a concise summary enters the main orchestrator's context.
3. **Prune stale tool results with `context-management-2025-06-27`:** Use `clear_tool_uses_20250919` to strip older tool payloads once input tokens cross a threshold (for example, `40_000`).
4. **Add on-demand compaction (`compact-2026-09-04`) when needed—never `compact-2026-01-12` alongside tool clearing:** Combining `compact-2026-01-12` (threshold compaction) with `clear_tool_uses_20250919` returns `HTTP 400`. Pairing `clear_tool_uses_20250919` with `compact-2026-09-04` is valid and avoids the conflict.
5. **Pin exact Case Facts outside rolling summaries:** Compaction can round exact values (turning `$149.99` into `~$150`). Keep critical identifiers, dollar amounts, and constraints in a pinned `<case_facts>` block in `system` or at the top of context.
6. **Start fresh with `/clear` on task switches:** When a developer switches from debugging billing to an unrelated UI repository, run `/clear` instead of `/compact` so old billing context does not pollute the new task.

### Complete Python 3.12+ Context Management Sample

```python
from typing import Any
from anthropic import Anthropic

client = Anthropic()

# INVALID (returns HTTP 400): Never combine threshold compaction (compact-2026-01-12)
# with context-management-2025-06-27 (clear_tool_uses_20250919) in the same request.
# bad_response = client.beta.messages.create(
#     model="claude-sonnet-5-5",
#     max_tokens=1024,
#     betas=["context-management-2025-06-27", "compact-2026-01-12"],
#     context_management={"edits": [{"type": "clear_tool_uses_20250919"}]},
#     messages=messages,
# )


def call_with_pruning_and_pinned_facts(
    messages: list[dict[str, Any]],
    case_facts: str,
) -> Any:
    """Prune stale tool payloads safely while pinning exact Case Facts."""
    response = client.beta.messages.create(
        model="claude-sonnet-5-5",
        max_tokens=1024,
        system=[
            {
                "type": "text",
                "text": (
                    "You are a senior debugging assistant.\n"
                    f"<case_facts>\n{case_facts}\n</case_facts>"
                ),
            }
        ],
        # VALID: pair tool-output pruning with on-demand compaction (compact-2026-09-04).
        betas=["context-management-2025-06-27", "compact-2026-09-04"],
        context_management={
            "edits": [
                {
                    "type": "clear_tool_uses_20250919",
                    "trigger": {"type": "input_tokens", "value": 40_000},
                }
            ]
        },
        messages=messages,
    )
    return response
```

When the server applies `clear_tool_uses_20250919`, inspect `response.context_management` to verify how many tool payloads and tokens were cleared, and append `response.content` unchanged to your history:

```json
{
  "stop_reason": "end_turn",
  "content": [
    {
      "type": "text",
      "text": "Summarized the 3 failing tests; order ORD-10492 ($149.99) remains pinned."
    }
  ],
  "context_management": {
    "applied_edits": [
      {
        "type": "clear_tool_uses_20250919",
        "cleared_tool_uses": 4,
        "cleared_input_tokens": 31200
      }
    ]
  }
}
```

---

## 7. Decision Tree: Spotting the Exam Trap Fast

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    Q{"What bug appears\nin the exam stem?"} -->|"Blank UI with adaptive\nthinking and no errors"| S1["D2.1: Remove break on\ncontent_block_stop;\nread to message_stop"]
    Q -->|"json.loads crashes on\nstreaming tool_use args"| S2["D2.1: Buffer input_json_delta\nby index; parse only on\ncontent_block_stop"]
    Q -->|"Stream sends event: error\n(529) after HTTP 200"| S3["D2.4: Discard partial\nbuffer, log request-id,\nretry w/ backoff + jitter"]
    Q -->|"429 retry storm on\nenforced_spend_limit"| S4["D2.4: Fail fast on\nenforced_spend_limit_reached\nand alert billing"]
    Q -->|"400 with compact-2026-01-12\nand clear_tool_uses"| S5["D6.1: Use one strategy or\npair clear_tool_uses with\ncompact-2026-09-04"]
    Q -->|"Switching to an unrelated\nrepo or task"| S6["D6.1: Run /clear for a\nfresh session instead\nof /compact"]
```

---

## 8. Practice Questions (Try Before Peeking!)

### Q1. Blank Responses With `thinking={"type": "adaptive"}`
A streaming handler loops over `SSE` events, appends `event.delta.text`, and executes `break` when `event.type == "content_block_stop"`. `30%` of responses render blank with zero logged errors. What is the fix?

- **A)** Increase `max_tokens` to `128000` while keeping `break` on `content_block_stop`.
- **B)** Remove the `break` on `content_block_stop`, consume until `message_stop`, capture `stop_reason` from `message_delta`, and handle mid-stream `error` events.
- **C)** Break on `message_start` so response headers are checked first.
- **D)** Set `temperature=0.0` so only one content block is emitted.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D2.1` & `D2.4` (`SSE` Lifecycle & Integration Resilience)
- **Why Correct (`B`):** `content_block_stop` closes only the current block (such as `index=0` `thinking`), not the entire message. Consuming until `message_stop` ensures subsequent `text` and `tool_use` blocks are received, while `message_delta` delivers `stop_reason`.
- **Why Other Options Are Incorrect:**
  - **A is wrong:** A higher `max_tokens` limit does not prevent `break` from exiting the loop immediately after block `0`.
  - **C is wrong:** `message_start` fires at the beginning of the stream before any content deltas arrive.
  - **D is wrong:** `temperature=0.0` returns `HTTP 400` on Claude `4.7+`/`5.x` and does not prevent multi-block responses.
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
- **Why Correct (`B`):** `compact-2026-01-12` is `API`-incompatible with `clear_tool_uses_20250919` in the same request. Using a single strategy (or pairing tool clearing with `compact-2026-09-04`), isolating noisy test runs in subagents, and starting fresh on task switches resolves both the `400` error and the context bloat.
- **Why Other Options Are Incorrect:**
  - **A is wrong:** `400` parameter conflicts are deterministic client errors and never succeed on retry.
  - **C is wrong:** Larger context windows still suffer from context rot and higher per-turn input costs.
  - **D is wrong:** Unrelated tasks require a fresh session (`/clear`), not a rolling summary of the previous task.
- **When to Pick Which (Exam Hint):** Never combine `compact-2026-01-12` with `clear_tool_uses_20250919` in the same request, and use `/clear` whenever the user switches to an unrelated task.

</details>

---

### Q3. Retry Storm on `429` vs. Mid-Stream `529`
A production worker wraps `client.messages.stream()` in a retry loop that retries every `RateLimitError` (`429`) up to 5 times, and parses whatever JSON arrived before an `event: error` (`529 overloaded_error`) so the user still gets a partial result. During a billing incident, logs show thousands of failed retries. What two fixes are required?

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

### Q4. Streaming `tool_use` Arguments Fail `json.loads()`
An engineer streams `tool_use` calls and runs `json.loads(event.delta.partial_json)` inside every `content_block_delta` event. Almost every tool call raises `json.JSONDecodeError`. What is the correct pattern?

- **A)** Append `event.delta.partial_json` to a buffer keyed by `event.index` during `content_block_delta`, and call `json.loads()` only when `content_block_stop` fires for that block index.
- **B)** Call `json.loads()` on `message_start` before deltas arrive.
- **C)** Set `tool_choice={"type": "any"}` alongside `thinking={"type": "adaptive"}` so JSON arrives in one chunk.
- **D)** Skip `tool_result` blocks when `stop_reason == "tool_use"`.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D2.1` (Messages API Streaming & Tool-Use Continuation)
- **Why Correct (`A`):** `input_json_delta` events deliver partial JSON string fragments across multiple deltas. Buffering by `event.index` and parsing on that block's `content_block_stop` guarantees a complete JSON string before `json.loads()` runs.
- **Why Other Options Are Incorrect:**
  - **B is wrong:** `message_start` contains no tool arguments.
  - **C is wrong:** Forced `tool_choice={"type": "any"}` is rejected with `HTTP 400` when extended/adaptive thinking is enabled, and does not change delta chunking.
  - **D is wrong:** Every `tool_use.id` must be answered by a matching `tool_result` in the next `user` turn.
- **When to Pick Which (Exam Hint):** Buffer `input_json_delta` fragments per `event.index`, parse on `content_block_stop`, and still keep reading the stream until `message_stop`.

</details>

---

## 9. Self-Check & Exam-Day Memory Hook

- [ ] I consume `SSE` streams until `message_stop` (never `break` on `content_block_stop`), buffer `input_json_delta` per block `index`, and read `stop_reason` from `message_delta`.
- [ ] I preserve `ThinkingBlock` signatures verbatim when appending `assistant` turns and pair every `tool_use.id` with a `tool_result` in the next `user` turn.
- [ ] I discard partial output on mid-stream `event: error` (`529`), retry transient `429`/`529`/timeouts with exponential backoff plus jitter, and fail fast on `400` and `429 enforced_spend_limit_reached`.
- [ ] I never combine `compact-2026-01-12` with `clear_tool_uses_20250919` (`HTTP 400`), I pin exact Case Facts outside rolling summaries, and I use `/clear` on unrelated task switches.

**Exam-Day Memory Hook:** *"Stop on `message_stop` (not `content_block_stop`), buffer `input_json_delta` until block stop, never retry `enforced_spend_limit_reached`, never mix `compact-2026-01-12` with `clear_tool_uses_20250919`, and `/clear` on task switches."*
