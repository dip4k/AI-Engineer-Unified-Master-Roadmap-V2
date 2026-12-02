# 📓 `CCDV-F` Error Notebook

💡 **Why Keep an Error Notebook?** Use this notebook to turn every missed question or debugging mistake into a permanent rule. Log the exact symptom, why your first instinct failed, and the invariant that fixes it.

---

## Mistake-Tracking Template

Copy this block whenever you miss an item in [Questions.md](./Question-Bank/Questions.md) or [Mock-Exam-1.md](./Mock-Exams/Mock-Exam-1.md):

```markdown
### [Date] — Item ID / Domain (e.g., Mock-1 Q14 · D2)
- ❌ **What I chose:** Option X
- 🧲 **Why it looked right:** <The surface cue that tempted me>
- ✅ **Correct answer:** Option Y
- 🔑 **Root-cause rule:** <The underlying API/agent/security invariant I missed>
- ⚡ **Verification check:** <How I will spot this trap in 5 seconds on exam day>
```

---

## 8 High-Yield Foundations Traps (Pre-Populated)

| # | Domain | Trap / Tempting Distractor | Correct Engineering Rule | Study Guide Remediation |
|---|---|---|---|---|
| **1** | **D2** (`Integration Resilience`) | Stopping stream assembly on `content_block_stop` and ignoring `message_delta.stop_reason`. | `content_block_stop` only ends *one* block (e.g., a thinking or tool-use block). Always treat `message_stop` as the terminal event and inspect `message_delta.delta.stop_reason` (`"max_tokens"` means truncated). | [D2 §4.1 Messages API Mechanics](./Domain-Study-Guides/D2-Applications-and-Integration.md#41-messages-api-mechanics) |
| **2** | **D5** (`Cost Diagnosis`) | Putting a single `cache_control` breakpoint at the very end of the request (after the user's question). | Prompt caching requires an **exact prefix match**. Placing a breakpoint after per-request text makes every prefix unique (`0%` cache hits). Layer breakpoints by change cadence (`Tools -> System -> Static/Periodic Messages`). | [D5 §4.3 Cost Diagnosis and Layered Prompt Caching](./Domain-Study-Guides/D5-Model-Selection-and-Optimization.md#43-cost-diagnosis-and-layered-prompt-caching) |
| **3** | **D5** (`Generation Mechanics`) | Passing `thinking={"type": "enabled", "budget_tokens": 4096}` or an assistant prefill on Claude `4.7+` / `5.x`. | Claude `4.7+` and `5.x` reject manual `budget_tokens` with HTTP `400`—use `thinking={"type": "adaptive"}` + `output_config={"effort": "medium"}`. Assistant prefill returns `400` on `4.6+`. | [D5 §4.1 Generation Mechanics and Model Options](./Domain-Study-Guides/D5-Model-Selection-and-Optimization.md#41-generation-mechanics-and-model-options) |
| **4** | **D1** (`SDK & Hooks`) | Adding a polite system-prompt instruction ("Always run tests before committing") to enforce a critical rule. | Prompts are advisory, not deterministic. Use **Agent SDK / Claude Code Hooks** (e.g., `PreToolUse` returning exit code `2` or `on_failure="block"`) so destructive or unverified actions cannot execute. | [D1 §4.2 Agent SDK Construction and Hooks](./Domain-Study-Guides/D1-Agents-and-Workflows.md#42-agent-sdk-construction-and-hooks) |
| **5** | **D8** (`Tool Design`) | Writing a vague tool description ("Looks up an order") and adding a second tool (`lookup_by_name`) when the model guesses wrong. | Fix the parameter description, format constraint, and example *inside the tool schema*, instruct the model to ask when missing, and return a structured error naming the expected format. | [D8 §4.1 Tool Design and Response Shaping](./Domain-Study-Guides/D8-Tools-and-MCP.md#41-tool-design-and-response-shaping) |
| **6** | **D8** (`Capability Selection`) | Using a built-in tool or pasting data into the system prompt when multiple apps need a shared internal REST API. | Use an **`MCPServer`** (`from mcp.server import MCPServer`) when external I/O must be shared across multiple Claude applications and maintained independently; use a **Skill** (`SKILL.md`) for portable procedural playbooks. | [D8 §4.3 Capability Mechanism Selection](./Domain-Study-Guides/D8-Tools-and-MCP.md#43-capability-mechanism-selection-choosing-between-tools-mcp-skills-hooks-and-subagents) |
| **7** | **D6** (`Structured Output`) | Passing both `output_config={"format": ...}` and `citations={"enabled": True}` in the same Messages API call, or skipping defensive parsing on free-text fallbacks. | `output_config.format` is incompatible with Citations. Always validate structured JSON with Pydantic and wrap any free-text fallback in defensive parsing rather than trusting confident output. | [D6 §4.3 Structured Output and Defensive Parsing](./Domain-Study-Guides/D6-Prompt-and-Context-Engineering.md#43-structured-output-and-defensive-parsing) |
| **8** | **D7** (`Prompt Injection`) | Relying on higher temperature, a larger model, or a polite system-prompt warning to stop indirect prompt injection. | Treat retrieved web/PDF/tool text as **untrusted data**, separate it structurally (XML tags/roles), and enforce **least-privilege + deterministic hooks** so injected instructions cannot invoke sensitive tools. | [D7 §4.1 Prompt Injection and Jailbreak Defense](./Domain-Study-Guides/D7-Security-and-Safety.md#41-prompt-injection-and-jailbreak-defense) · [§4.2](./Domain-Study-Guides/D7-Security-and-Safety.md#42-deterministic-guardrails-and-least-privilege) |
