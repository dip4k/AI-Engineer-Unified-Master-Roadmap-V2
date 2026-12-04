# 🔄 Deep-Dive Scenario: Multi-Turn Tool Loops, `stop_reason` & Escalation Handoffs (`CCDV-F v1.1`)

> 🔗 **Cross-Domain Synthesis:** Covers **Domain 1 (`D1.1`, `D1.3`)**, **Domain 2 (`D2.1`)**, and **Domain 8 (`D8.1`)**—mastering the complete Messages Application Programming Interface (`API`) `tool_use` loop, all 5 `stop_reason` branches, parallel tool calls, and clean human escalation handoffs with runnable Python 3.12+ code.

---

## 1. The Big Picture (In Plain English)

A large share of `CCDV-F v1.1` debugging questions center on the **multi-turn tool loop**: Claude asks for two tools at once and your code executes only one (or forgets to match `tool_use_id`), your loop hits `max_tokens` or `refusal` and tries to parse half-written JavaScript Object Notation (`JSON`), or a support agent keeps guessing instead of escalating an out-of-policy refund to a human.

**Everyday Analogy — A Drive-Thru Order Ticket with Matching Receipt Numbers:**
If the kitchen (`Claude`) hands you two numbered tickets (`tool_use_id: "t1"` and `"t2"`), your runner (`Python loop`) must bring back **both** numbered bags (`tool_result` for `"t1"` and `"t2"`) in the very next handoff—never skip one, never insert a separate customer note in between, and never hand back an unnumbered bag.

- **Domains Tested (`CCDV-F v1.1`):**
  - **Domain 1 (`17%`):** `D1.1` (Escalation & approval boundaries), `D1.3` (Tool-use loop termination)
  - **Domain 2 (`20%`):** `D2.1` (All 5 `stop_reason` values & `tool_use` / `tool_result` message pairing)
  - **Domain 8 (`10%`):** `D8.1` (Parallel tool results, `is_error`, approval gates)

### Top 3 `CCDV-F v1.1` Mistakes to Watch Out For
1. **Orphaning a `tool_use_id` in multi-tool turns:** If Claude emits 2 `tool_use` blocks in one assistant message and you return only 1 `tool_result` (or insert a plain text `user` message before the `tool_result`s), the API returns **Hypertext Transfer Protocol (`HTTP`) `400`**.
2. **Treating `stop_reason == "max_tokens"` as a finished answer:** Truncated output can leave broken `JSON` or an incomplete `tool_use` block—always check `stop_reason` before parsing or continuing.
3. **Letting an agent guess on high-risk or out-of-policy actions:** Define explicit escalation rules (for example, refund `> $500` or missing customer record) and return a structured handoff payload to a human reviewer.

---

## 2. Key Terms Explained Simply (Focused on Real Use Cases)

| Term | Plain-English Meaning | Why It Matters in Production |
|---|---|---|
| **`stop_reason`** | A field on every Messages API response telling you *why* Claude stopped generating (`"end_turn"`, `"tool_use"`, `"max_tokens"`, `"stop_sequence"`, or `"refusal"`). | Drives your `while` loop's next branch; treating `"max_tokens"` like `"end_turn"` causes silent data corruption. |
| **Parallel `tool_use` Blocks** | When Claude emits two or more `tool_use` blocks in a single assistant turn (for example, `lookup_order` and `get_policy` together). | Cuts round-trip latency in half, but requires your code to execute all requested tools and return all matching `tool_result` blocks in one `user` turn. |
| **`tool_use_id` Pairing** | The exact 1-to-1 link between `block.id` in an assistant `tool_use` block and `tool_use_id` in the following user `tool_result` block. | Any missing, extra, or mismatched `tool_use_id` triggers an immediate `HTTP 400 BadRequestError`. |
| **`is_error` (Snake Case)** | The boolean field on a Messages API `tool_result` block (`"is_error": True`) telling Claude a tool execution failed. | Lets Claude recover or explain the failure instead of crashing—note that Model Context Protocol (`MCP`) uses camelCase `isError`, while the Messages API uses snake_case `is_error`. |
| **`disable_parallel_tool_use`** | An option on `tool_choice` (`{"type": "auto", "disable_parallel_tool_use": True}`) forcing Claude to request at most one tool per turn. | Useful when your downstream runner must execute tools strictly one-by-one (note: `tool_choice` with thinking only allows `"auto"` or `"none"`, not `"any"`). |
| **Thinking Block Preservation** | Appending `response.content` unchanged when `thinking={"type": "adaptive"}` is enabled so `ThinkingBlock` signatures remain intact. | Stripping or editing `ThinkingBlock`s across tool turns causes `HTTP 400`. |
| **Human Escalation Handoff** | Terminating the agent loop cleanly and returning a structured payload (`ticket_id`, `reason`, `attempted_tools`) when policy or `max_turns` is hit. | Prevents infinite loops and keeps high-stakes financial or compliance actions under human control. |

---

## 3. How the System Works (`stop_reason` & Tool-Loop State Machine)

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    Call["messages.create()"] --> Stop{"Inspect stop_reason"}
    Stop -->|"end_turn"| Done["Return Final Answer"]
    Stop -->|"stop_sequence"| Done
    Stop -->|"max_tokens"| Trunc["Truncated: Do NOT parse\npartial JSON; handle limit"]
    Stop -->|"refusal"| Ref["Safety Refusal:\nLog & safe fallback"]
    Stop -->|"tool_use"| Exec["Execute ALL tool_use\nblocks in assistant turn"]
    Exec --> Pair["Append 1 user msg with\nALL matching tool_result IDs"]
    Pair --> Cap{"turns < max_turns?"}
    Cap -->|"Yes"| Call
    Cap -->|"No"| Esc["Escalate to Human\n(Structured Handoff)"]
```

### Step-by-Step Walkthrough of One Complete Tool-Loop Turn
1. **Call `client.messages.create()`:** Send `messages`, `tools`, and `max_tokens`.
2. **Inspect `response.stop_reason` first:**
   - `"end_turn"` or `"stop_sequence"`: Extract `TextBlock`s (`b.type == "text"`) and return the final answer.
   - `"max_tokens"`: Output was cut off mid-generation. Never pass truncated text to `json.loads()`; raise `max_tokens` or split the input.
   - `"refusal"`: The model declined for safety/policy reasons. Surface a safe fallback message without blindly retrying.
   - `"tool_use"`: Proceed to Step 3.
3. **Preserve the assistant turn verbatim:** Append `{"role": "assistant", "content": response.content}` unchanged so all `ThinkingBlock` signatures and `tool_use` blocks remain intact.
4. **Execute every `tool_use` block & check escalation rules:** Run all requested tools, marking failures with `"is_error": True`, and escalate to a human if a policy boundary (such as refund `> $500`) is crossed.
5. **Return all `tool_result` blocks in ONE `user` message:** Match every `tool_use.id` 1-to-1 before looping back to Step 1 (up to `max_turns`).

---

## 4. Usage Flow 1: Complete Multi-Turn Loop With Parallel Tools & All 5 `stop_reason`s (`D2.1`, `D8.1`)

**Use Case:** A customer-support agent can look up orders (`lookup_order`), check policy (`get_policy`), or request a refund (`issue_refund`). Refunds over `$500` must escalate to a human supervisor instead of executing automatically.

### Sample Parallel `tool_use` Response from Claude
```json
{
  "stop_reason": "tool_use",
  "content": [
    {"type": "tool_use", "id": "toolu_1", "name": "lookup_order", "input": {"order_id": "ORD-101"}},
    {"type": "tool_use", "id": "toolu_2", "name": "get_policy", "input": {"topic": "refund"}}
  ]
}
```
Notice that both `toolu_1` and `toolu_2` are in the same assistant response—your next `user` message **must** contain `tool_result` blocks for both `toolu_1` and `toolu_2`.

### Complete Python 3.12+ Tool-Loop & Escalation Implementation

```python
import json
from typing import Any
from anthropic import Anthropic


def execute_tool_safely(name: str, tool_input: dict[str, Any]) -> tuple[str, bool, dict[str, Any] | None]:
    """Execute a tool, returning (output_text, is_error, optional_escalation_handoff)."""
    if name == "issue_refund":
        amount = float(tool_input.get("amount", 0.0))
        if amount > 500.0:
            handoff = {
                "status": "escalated",
                "reason": "Refund exceeds $500 autonomous limit.",
                "order_id": tool_input.get("order_id"),
                "requested_amount": amount,
            }
            return json.dumps(handoff), False, handoff
        return json.dumps({"refunded": True, "amount": amount}), False, None

    if name == "lookup_order":
        return json.dumps({"order_id": tool_input.get("order_id"), "total": 620.00, "status": "delivered"}), False, None

    if name == "get_policy":
        return json.dumps({"topic": tool_input.get("topic"), "window_days": 30, "auto_limit": 500}), False, None

    return json.dumps({"error": f"Unknown tool: {name}"}), True, None


def run_support_loop(
    client: Anthropic,
    user_query: str,
    tools: list[dict[str, Any]],
    max_turns: int = 6,
) -> dict[str, Any]:
    """Run a bounded Messages API tool loop handling all 5 stop_reason branches."""
    messages: list[dict[str, Any]] = [{"role": "user", "content": user_query}]

    for turn in range(1, max_turns + 1):
        response = client.messages.create(
            model="claude-sonnet-5-5",
            max_tokens=1024,
            thinking={"type": "adaptive"},
            tools=tools,
            messages=messages,
        )

        if response.stop_reason in ("end_turn", "stop_sequence"):
            text = "".join(b.text for b in response.content if b.type == "text")
            return {"status": "completed", "turns": turn, "answer": text}

        if response.stop_reason == "max_tokens":
            # Never parse truncated JSON or partial tool calls as valid.
            return {"status": "truncated", "turns": turn, "action": "Increase max_tokens or split input."}

        if response.stop_reason == "refusal":
            return {"status": "refused", "turns": turn, "answer": "Unable to fulfill this request safely."}

        if response.stop_reason == "tool_use":
            # 1. Preserve assistant turn verbatim (keeps ThinkingBlock signatures intact).
            messages.append({"role": "assistant", "content": response.content})

            # 2. Execute EVERY tool_use block and pair 1-to-1 in ONE user message.
            tool_results: list[dict[str, Any]] = []
            for block in response.content:
                if block.type == "tool_use":
                    output, is_err, handoff = execute_tool_safely(block.name, block.input)
                    if handoff is not None:
                        return {**handoff, "turns": turn, "attempted_tool": block.name}
                    tool_results.append(
                        {
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": output,
                            "is_error": is_err,  # snake_case in Messages API
                        }
                    )
            messages.append({"role": "user", "content": tool_results})

    return {"status": "escalated", "reason": f"Exceeded max_turns={max_turns}", "turns": max_turns}
```

---

## 5. Usage Flow 2: Sequential-Only Mode & `tool_choice` Rules (`D2.1`, `D8.1`)

**Use Case:** Sometimes a legacy downstream system cannot handle parallel tool execution (for example, a single-threaded browser or serial database lock).

- **How to force one tool per turn:** Pass `tool_choice={"type": "auto", "disable_parallel_tool_use": True}`.
- **Thinking + `tool_choice` rule:** When `thinking={"type": "adaptive"}` is enabled, `tool_choice` only permits `"auto"` or `"none"`. Passing `"any"` or forcing a specific tool (`{"type": "tool", "name": "..."}`) returns **`HTTP 400`**.

---

## 6. Decision Tree: Spotting the Exam Trap Fast

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    Q{"What tool-loop bug\nappears in the stem?"} -->|"400 after turn with\n2 tool_use blocks"| S1["D2.1: Return ALL matching\ntool_result IDs in ONE\nuser message"]
    Q -->|"json.loads fails when\nstop_reason is max_tokens"| S2["D2.1: Treat max_tokens as\ntruncated; raise max_tokens\nor chunk input"]
    Q -->|"400 when editing or\ndropping ThinkingBlock"| S3["D2.1: Append response.content\nunchanged across tool turns"]
    Q -->|"400 with thinking and\ntool_choice = any"| S4["D2.1: With thinking enabled,\nuse tool_choice auto or none"]
    Q -->|"Agent guesses on > $500\nrefund or loops forever"| S5["D1.1: Cap max_turns +\nescalate with structured\nhandoff payload"]
```

---

## 7. Practice Questions (Try Before Peeking!)

### Q1. `HTTP 400` on the Turn After Parallel Tool Calls
In turn 1, Claude returns two `tool_use` blocks (`id="toolu_1"` and `id="toolu_2"`). Your loop executes `toolu_1`, appends a `user` message with only `toolu_1`'s `tool_result`, and calls `messages.create()`—receiving `HTTP 400`. Why?

- **A)** Claude cannot emit two `tool_use` blocks in one turn.
- **B)** Every `tool_use` block in an assistant turn must have a matching `tool_result` (by `tool_use_id`) in the immediately following `user` message.
- **C)** `tool_result` must use camelCase `isError` in the Messages API.
- **D)** You must set `temperature=0.0` when using tools.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D2.1` & `D8.1` (Messages API Tool-Use Pairing)
- **Why Correct (`B`):** The Messages API requires a 1-to-1 `tool_result` for every `tool_use.id` in the preceding assistant message, all sent in the next `user` turn.
- **Why Other Options Are Incorrect:**
  - **A is wrong:** Parallel tool calls (`2+` `tool_use` blocks in one turn) are standard.
  - **C is wrong:** Messages API uses snake_case `is_error` (`MCP` uses camelCase `isError`).
  - **D is wrong:** `temperature=0.0` returns `HTTP 400` on `4.7+`/`5.x` and is unrelated to `tool_result` pairing.
- **When to Pick Which (Exam Hint):** If `HTTP 400` appears right after `stop_reason="tool_use"`, check for a **missing or mismatched `tool_use_id`** in the next `user` message.

</details>

---

### Q2. Handling `stop_reason == "max_tokens"` in a `JSON` Extractor
A non-streaming extraction call returns `stop_reason == "max_tokens"` with `{"vendor": "Acme", "items": [{"sku": "A1"`. What should your application do?

- **A)** Run regular expressions to close the brackets and insert into the database.
- **B)** Recognize `"max_tokens"` as truncated output, do **not** parse partial `JSON` as complete, and retry with a higher `max_tokens` (or split/summarize the input).
- **C)** Treat `"max_tokens"` the same as `"end_turn"`.
- **D)** Send a `tool_result` without a `tool_use` block.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D2.1` (Messages API `stop_reason` Semantics)
- **Why Correct (`B`):** `"max_tokens"` means generation hit the token ceiling mid-response. Never patch or commit truncated `JSON`; adjust `max_tokens` or chunk the workload.
- **Why Other Options Are Incorrect:**
  - **A is wrong:** Closing brackets on truncated `JSON` fabricates or loses remaining line items.
  - **C is wrong:** Only `"end_turn"` / `"stop_sequence"` indicate normal completion.
  - **D is wrong:** Sending an orphaned `tool_result` triggers `HTTP 400`.
- **When to Pick Which (Exam Hint):** Treat `stop_reason == "max_tokens"` as **truncated output**, and never parse or commit partial `JSON`.

</details>

---

### Q3. `HTTP 400` When Forcing a Tool With Adaptive Thinking
An engineer enables `thinking={"type": "adaptive"}` alongside `tool_choice={"type": "any"}` to guarantee Claude calls a tool on turn 1, and receives `HTTP 400`. What is the fix?

- **A)** Keep `tool_choice={"type": "any"}` and add `budget_tokens=2048`.
- **B)** Use `tool_choice={"type": "auto"}` (or disable thinking if forced tool selection is strictly required).
- **C)** Switch `is_error` to `isError` in the request.
- **D)** Retry the `400` error with exponential backoff.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D2.1` & `D5.1` (`tool_choice` + Thinking Constraints)
- **Why Correct (`B`):** When extended/adaptive thinking is enabled, `tool_choice` only permits `"auto"` or `"none"`; forced tool modes (`"any"` or `"tool"`) return `HTTP 400`.
- **Why Other Options Are Incorrect:**
  - **A is wrong:** `budget_tokens` also returns `HTTP 400` on `4.7+`/`5.x`, and `"any"` remains invalid with thinking.
  - **C is wrong:** `is_error` belongs in `tool_result`, not initial `tool_choice`.
  - **D is wrong:** `400` parameter errors never succeed on retry.
- **When to Pick Which (Exam Hint):** With thinking enabled, only `tool_choice="auto"` or `"none"` is valid.

</details>

---

## 8. Self-Check & Exam-Day Memory Hook

- [ ] I handle all 5 `stop_reason` values (`end_turn`, `tool_use`, `max_tokens`, `stop_sequence`, `refusal`).
- [ ] I return **all** `tool_result`s for a parallel `tool_use` turn in **one** `user` message with exact `tool_use_id`s and snake_case `is_error`.
- [ ] I preserve `response.content` unchanged across turns (keeping `ThinkingBlock` signatures intact) and cap `max_turns` with structured human escalation.

**Exam-Day Memory Hook:** *"Every `tool_use.id` gets a `tool_result` in one `user` turn; `max_tokens` means truncated; preserve `ThinkingBlock`s verbatim; cap `max_turns` and escalate cleanly."*
