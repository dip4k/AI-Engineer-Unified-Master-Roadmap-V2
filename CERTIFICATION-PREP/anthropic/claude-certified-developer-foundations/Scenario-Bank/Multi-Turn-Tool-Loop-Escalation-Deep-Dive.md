# 🔄 Deep-Dive Scenario: Multi-Turn Tool Loops, `stop_reason` & Escalation Handoffs (`CCDV-F v1.1`)

> 🔗 **Cross-Domain Synthesis:** Covers **Domain 1 (`D1.1`, `D1.3`)**, **Domain 2 (`D2.1`)**, and **Domain 8 (`D8.1`)**—mastering the complete Messages API `tool_use` loop, all 5 `stop_reason` branches, parallel tool calls, and clean human escalation handoffs.

---

## 1. The Big Picture (In Plain English)

A huge share of `CCDV-F v1.1` debugging questions center on the **multi-turn tool loop**: Claude asks for two tools at once, your code executes only one (or forgets to match `tool_use_id`), or the loop hits `max_tokens` / `refusal` and crashes—or a support agent keeps guessing instead of escalating an out-of-policy refund to a human.

**Everyday Analogy — A Drive-Thru Order Ticket with Matching Receipt Numbers:**
If the kitchen (`Claude`) hands you two numbered tickets (`tool_use_id: "t1"` and `"t2"`), your runner (`Python loop`) must bring back **both** numbered bags (`tool_result` for `"t1"` and `"t2"`) in the very next handoff—never skip one, and never hand back an unnumbered bag.

- **Domains Tested (`CCDV-F v1.1`):**
  - **Domain 1 (`17%`):** `D1.1` (Escalation & approval boundaries), `D1.3` (Tool-use loop termination)
  - **Domain 2 (`20%`):** `D2.1` (All 5 `stop_reason` values & `tool_use` / `tool_result` message pairing)
  - **Domain 8 (`10%`):** `D8.1` (Parallel tool results, `is_error`, approval gates)

### Top 3 `CCDV-F v1.1` Mistakes to Watch Out For
1. **Orphaning a `tool_use_id` in multi-tool turns:** If Claude emits 2 `tool_use` blocks in one assistant message and you only return 1 `tool_result` (or put another `user` text message in between), the API returns **`HTTP 400`**.
2. **Treating `stop_reason == "max_tokens"` as a finished answer:** Truncated output can leave partial JSON or an incomplete `tool_use` block—detect `"max_tokens"` and handle/continue or raise `max_tokens` rather than parsing truncated text.
3. **Letting an agent guess on ambiguous policy or high-risk actions:** Define explicit escalation criteria (e.g., refund `> $500`, missing customer record, policy conflict) and return a structured handoff payload to a human agent.

---

## 2. The Complete `stop_reason` & Tool-Loop State Machine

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

---

## 3. Core Design Rules (`D1.1`, `D1.3`, `D2.1`, `D8.1`)

1. **Handle all 5 `stop_reason` values explicitly (`D2.1`):**
   - `"end_turn"` / `"stop_sequence"`: Normal completion.
   - `"tool_use"`: Execute every `tool_use` block, collect all `tool_result` blocks (with matching `tool_use_id`), and send them in **one** `user` message.
   - `"max_tokens"`: Output was cut off—never treat partial JSON as valid.
   - `"refusal"`: Model declined; surface a safe fallback rather than retrying blindly.
2. **Preserve exact `tool_use` -> `tool_result` pairing (`D2.1`, `D8.1`):**
   If your sequential loop can only execute one tool per turn, set `tool_choice={"type": "auto", "disable_parallel_tool_use": True}`. Otherwise, answer every `tool_use` block in one `user` message:
   ```python
   # Pair EVERY tool_use block in assistant_msg.content inside ONE user message
   tool_results = []
   for block in assistant_msg.content:
       if block.type == "tool_use":
           output, is_err = run_tool(block.name, block.input)
           tool_results.append({
               "type": "tool_result",
               "tool_use_id": block.id,
               "content": output,
               "is_error": is_err,  # snake_case in Messages API!
           })
   messages.append({"role": "assistant", "content": assistant_msg.content})
   messages.append({"role": "user", "content": tool_results})
   ```
   ```json
   // Sample assistant response requiring parallel tool execution (loop MUST continue):
   {
     "stop_reason": "tool_use",
     "content": [
       {"type": "tool_use", "id": "toolu_1", "name": "lookup_order", "input": {"order_id": "ORD-101"}},
       {"type": "tool_use", "id": "toolu_2", "name": "get_policy", "input": {"topic": "refund"}}
     ]
   }
   ```
   *What to check on every turn:* `assistant_msg.stop_reason` (`"end_turn"` vs. `"tool_use"` vs. `"max_tokens"` vs. `"refusal"`), verbatim `ThinkingBlock` preservation in `assistant_msg.content`, and 1-to-1 `tool_use_id` matching (`toolu_1` and `toolu_2`) in the next `user` turn before any `text` block.
3. **Design clean human-escalation boundaries (`D1.1`, `D8.1`):**
   For customer support or financial ops, keep read-only lookups automatic (`lookup_order`), gate mutating/high-value actions (`issue_refund` `> $500`) behind `PreToolUse` approval, and escalate unresolvable cases with a structured handoff (`ticket_id`, `customer_id`, `reason`, `attempted_tools`).

---

## 4. Practice Questions (Try Before Peeking!)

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
  - **C is wrong:** Messages API uses snake_case `is_error` (MCP uses camelCase `isError`).
  - **D is wrong:** `temperature=0.0` returns `400` on `4.7+`/`5.x` and is unrelated to `tool_result` pairing.
- **When to Pick Which (Exam Hint):** If `HTTP 400` appears right after `stop_reason="tool_use"`, check for a **missing or mismatched `tool_use_id`** in the next `user` message.

</details>

---

### Q2. Handling `stop_reason == "max_tokens"` in a JSON Extractor
A non-streaming extraction call returns `stop_reason == "max_tokens"` with `{"vendor": "Acme", "items": [{"sku": "A1"`. What should your application do?

- **A)** Run regex to close the brackets and insert into the database.
- **B)** Recognize `"max_tokens"` as truncated output, do **not** parse partial JSON as complete, and retry with a higher `max_tokens` (or split/summarize the input).
- **C)** Treat `"max_tokens"` the same as `"end_turn"`.
- **D)** Switch to `tool_result` without a `tool_use` block.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D2.1` (Messages API `stop_reason` Semantics)
- **Why Correct (`B`):** `"max_tokens"` means generation hit the token ceiling mid-response. Never patch or commit truncated JSON; adjust `max_tokens` or chunk the workload.
- **Why Other Options Are Incorrect:**
  - **A is wrong:** Closing brackets on truncated JSON fabricates/loses remaining line items.
  - **C is wrong:** Only `"end_turn"` / `"stop_sequence"` indicate normal completion.
  - **D is wrong:** Sending an orphaned `tool_result` triggers `HTTP 400`.
- **When to Pick Which (Exam Hint):** Treat `stop_reason == "max_tokens"` as **truncated output**, and never parse or commit partial JSON.

</details>

---

## 5. Self-Check & Exam-Day Memory Hook

- [ ] I handle all 5 `stop_reason` values (`end_turn`, `tool_use`, `max_tokens`, `stop_sequence`, `refusal`).
- [ ] I return **all** `tool_result`s for a parallel `tool_use` turn in **one** `user` message with exact `tool_use_id`s.
- [ ] I cap `max_turns` and escalate out-of-policy or ambiguous cases with a structured handoff.

**Exam-Day Memory Hook:** *"Every `tool_use.id` gets a `tool_result` in one `user` turn; `max_tokens` means truncated; cap `max_turns` and escalate cleanly."*
