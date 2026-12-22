# 🔄 Deep-Dive Scenario: Multi-Turn Tool Loops, `stop_reason` & Escalation Handoffs (`CCDV-F v1.1`)

> 🔗 **Cross-Domain Synthesis:** Connects **Domain 1 (`D1.1`, `D1.3`)**, **Domain 2 (`D2.1`)**, and **Domain 8 (`D8.1`)**—combining the Messages Application Programming Interface (`API`) `tool_use` loop, all 5 `stop_reason` branches, parallel tool results, and deterministic human escalation handoffs.

---

## 1. The Big Picture (In Plain English)

A large share of `CCDV-F v1.1` debugging questions center on the **multi-turn tool loop**: Claude requests two tools in one turn and your code returns only one `tool_result`, your loop hits `max_tokens` or `refusal` and tries to parse truncated JavaScript Object Notation (`JSON`), or an agent guesses on an out-of-policy refund instead of escalating to a human.

**Everyday Analogy — A Drive-Thru Order Ticket with Matching Receipt Numbers:**
If the kitchen (`Claude`) hands you two numbered tickets (`tool_use_id: "t1"` and `"t2"`), your runner (`Python loop`) must bring back **both** numbered bags (`tool_result` for `"t1"` and `"t2"`) in the very next handoff—never skip one, never insert a separate customer note in between, and never hand back an unnumbered bag.

- **Domains Tested (`CCDV-F v1.1`):**
  - **Domain 1 (`17%`):** `D1.1` (Escalation & approval boundaries), `D1.3` (Tool-use loop termination)
  - **Domain 2 (`20%`):** `D2.1` (All 5 `stop_reason` values & `tool_use` / `tool_result` message pairing)
  - **Domain 8 (`10%`):** `D8.1` (Parallel tool results, `is_error`, approval gates)

---

## 2. Core Terminology & Study-Guide Anchor

Before diving into the synthesis flow, review the foundational `stop_reason` table, `tool_choice` constraints, and Model Context Protocol (`MCP`) error conventions in:
- [D1 Study Guide](../Domain-Study-Guides/D1-Agents-and-Workflows.md) — Bounded loops (`max_turns`), escalation triggers, and approval boundaries.
- [D2 Study Guide](../Domain-Study-Guides/D2-Applications-and-Integration.md) — All 5 `stop_reason` values, `ThinkingBlock` preservation, and `tool_use` / `tool_result` pairing.
- [D8 Study Guide](../Domain-Study-Guides/D8-Tools-and-MCP.md) — Parallel tool calls, `disable_parallel_tool_use`, and `is_error` vs. `MCP` `isError`.
- [Quick-Reference.md](../Cheat-Sheets/Quick-Reference.md) & [Scenarios.md](./Scenarios.md) (`S01`, `S04`, `S05`, `S22`).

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

1. **Inspect `response.stop_reason` before reading content (`D2.1`):** Return text on `"end_turn"` or `"stop_sequence"`, never parse partial `JSON` on `"max_tokens"`, and return a safe fallback on `"refusal"`.
2. **Preserve `response.content` verbatim (`D2.1`):** Append `{"role": "assistant", "content": response.content}` unchanged so `ThinkingBlock` signatures and `tool_use` IDs stay intact.
3. **Return every `tool_result` in one `user` message (`D2.1`, `D8.1`):** Execute all `tool_use` blocks from that turn (using snake_case `"is_error": True` on tool failures) and match every `tool_use.id` 1-to-1—omitting even one ID returns Hypertext Transfer Protocol (`HTTP`) `400`.
4. **Enforce deterministic escalation and turn caps (`D1.1`, `D1.3`):** Intercept out-of-policy actions (such as refunds over `$500`) and cap iterations with `max_turns` to return a structured human handoff.

---

## 4. Scenario-Specific Code Delta: Bounded Loop & Policy Escalation (`D1.1`, `D2.1`, `D8.1`)

For the full `Anthropic` client setup and tool schemas, see [D2 Study Guide](../Domain-Study-Guides/D2-Applications-and-Integration.md). The scenario-specific delta below shows the exact multi-turn loop combining all 5 `stop_reason` branches, 1-to-1 parallel `tool_result` pairing, and a deterministic `$500` escalation gate:

```python
def run_support_loop(client, messages: list[dict], tools: list[dict], max_turns: int = 6) -> dict:
    for turn in range(1, max_turns + 1):
        resp = client.messages.create(
            model="claude-haiku-5-5", max_tokens=1024, thinking={"type": "adaptive"}, tools=tools, messages=messages
        )
        if resp.stop_reason in ("end_turn", "stop_sequence"):
            return {"status": "completed", "answer": "".join(b.text for b in resp.content if b.type == "text")}
        if resp.stop_reason == "max_tokens":
            return {"status": "truncated", "action": "Increase max_tokens or split input."}
        if resp.stop_reason == "refusal":
            return {"status": "refused", "answer": "Unable to fulfill this request safely."}

        messages.append({"role": "assistant", "content": resp.content})  # Preserves ThinkingBlock signatures verbatim
        tool_results = []
        for b in (blk for blk in resp.content if blk.type == "tool_use"):
            if b.name == "issue_refund" and float(b.input.get("amount", 0)) > 500.0:
                return {"status": "escalated", "reason": "Refund exceeds $500 limit.", "order_id": b.input.get("order_id")}
            out, is_err = run_tool(b.name, b.input)  # Your deterministic dispatcher
            tool_results.append({"type": "tool_result", "tool_use_id": b.id, "content": out, "is_error": is_err})
        messages.append({"role": "user", "content": tool_results})  # ALL matching IDs in ONE user message
    return {"status": "escalated", "reason": f"Exceeded max_turns={max_turns}"}
```

**Sequential & Thinking Constraint (`D2.1`, `D8.1`):** To force at most one tool call per turn for serial downstream systems, pass `tool_choice={"type": "auto", "disable_parallel_tool_use": True}`. When `thinking={"type": "adaptive"}` is enabled, `tool_choice` only permits `"auto"` or `"none"` (`"any"` or forced tool names return `HTTP 400`).

---

## 5. Cross-Domain Synthesis Practice Questions

For single-domain `SSE` streaming and runaway-loop scenarios, see `S04` and `S05` in [Scenarios.md](./Scenarios.md). Try these cross-domain synthesis questions before peeking:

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

### Q2. `HTTP 400` When Forcing a Tool With Adaptive Thinking
An engineer enables `thinking={"type": "adaptive"}` alongside `tool_choice={"type": "any"}` to guarantee Claude calls a tool on turn 1, and receives `HTTP 400`. What is the fix?

- **A)** Keep `tool_choice={"type": "any"}` and add `budget_tokens=2048`.
- **B)** Use `tool_choice={"type": "auto"}` (or disable thinking if forced tool selection is strictly required).
- **C)** Switch `is_error` to `isError` in the request.
- **D)** Retry the `400` error with exponential backoff.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D2.1` & `D5.1` (`tool_choice` + Thinking Constraints)
- **Why Correct (`B`):** When extended or adaptive thinking is enabled, `tool_choice` only permits `"auto"` or `"none"`; forced tool modes (`"any"` or `"tool"`) return `HTTP 400`.
- **Why Other Options Are Incorrect:**
  - **A is wrong:** `budget_tokens` also returns `HTTP 400` on `4.7+`/`5.x`, and `"any"` remains invalid with thinking.
  - **C is wrong:** `is_error` belongs in `tool_result`, not initial `tool_choice`.
  - **D is wrong:** `400` parameter errors never succeed on retry.
- **When to Pick Which (Exam Hint):** With thinking enabled, only `tool_choice="auto"` or `"none"` is valid.

</details>

---

## 6. Self-Check & Exam-Day Memory Hook

- **Pairing & Thinking (`D2.1`, `D8.1`):** Return **all** `tool_result`s for a parallel `tool_use` turn in **one** `user` message with exact `tool_use_id`s and snake_case `is_error`, preserve `response.content` unchanged, and only use `tool_choice="auto"` or `"none"` with thinking.
- **Boundaries & Truncation (`D1.1`, `D1.3`, `D2.1`):** Never parse `JSON` on `stop_reason == "max_tokens"`, cap `max_turns`, and return a structured human escalation payload on out-of-policy actions.
