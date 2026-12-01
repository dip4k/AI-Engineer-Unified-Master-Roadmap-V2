# 🗺️ `CCDV-F` Exam Blueprint (`v1.1`, Effective December 7, 2026)

This blueprint records the exact domain weights and all 24 named skill objectives from the official [Claude Certified Developer – Foundations Exam Guide v1.1](../official-guides/Claude_Certified_Developer_-_Foundations_Exam_Guide_Updated_Dec_7.pdf) (effective **December 7, 2026**).

> 📌 **Version Note:** `Version 1.0` (53 items, effective July 2026 through December 6, 2026) was superseded on **December 7, 2026** by `Version 1.1` (70 items: 60 scored, 10 unscored). All study guides, scenarios, diagnostics, and practice items in this folder target **`v1.1`** exclusively.

---

## Domain Weight Distribution (`100%` Total)

| Domain | Content Domain | Weight | Approx. Scored Items (of 60) | Study Guide |
|---|---|---:|---:|---|
| 🤖 **1** | **Agents and Workflows** | **17%** | ~10 | [D1-Agents-and-Workflows.md](./Domain-Study-Guides/D1-Agents-and-Workflows.md) |
| 🌐 **2** | **Applications and Integration** | **20%** | ~12 | [D2-Applications-and-Integration.md](./Domain-Study-Guides/D2-Applications-and-Integration.md) |
| 💻 **3** | **Claude Code** | **8%** | ~5 | [D3-Claude-Code.md](./Domain-Study-Guides/D3-Claude-Code.md) |
| 🧪 **4** | **Eval, Testing, and Debugging** | **10%** | ~6 | [D4-Eval-Testing-and-Debugging.md](./Domain-Study-Guides/D4-Eval-Testing-and-Debugging.md) |
| 💰 **5** | **Model Selection and Optimization** | **12%** | ~7 | [D5-Model-Selection-and-Optimization.md](./Domain-Study-Guides/D5-Model-Selection-and-Optimization.md) |
| ✍️ **6** | **Prompt and Context Engineering** | **15%** | ~9 | [D6-Prompt-and-Context-Engineering.md](./Domain-Study-Guides/D6-Prompt-and-Context-Engineering.md) |
| 🔒 **7** | **Security and Safety** | **8%** | ~5 | [D7-Security-and-Safety.md](./Domain-Study-Guides/D7-Security-and-Safety.md) |
| 🛠️ **8** | **Tools and MCP** | **10%** | ~6 | [D8-Tools-and-MCP.md](./Domain-Study-Guides/D8-Tools-and-MCP.md) |
| **Total** | **8 Domains, 24 Named Skills** | **100%** | **60 scored (+10 unscored)** | |

---

## Detailed Objectives by Domain (`v1.1`)

### Domain 1: Agents and Workflows (`17%`)
1. **Architecture and Runtime Selection:** Evaluating whether a workflow or an agentic architecture fits a set of business requirements, error tolerance, and audit constraints. Includes choosing orchestrator/subagent decomposition and selecting a self-hosted harness vs. a managed, sandboxed agent runtime.
2. **Agent SDK Construction and Hooks:** Building and correcting Claude Agent SDK agent definitions, custom agent loops and harnesses, and hook configurations so required actions execute deterministically rather than at the model's discretion.
3. **Agent Pattern Diagnosis:** Analyzing a trace or description of a misbehaving agent to identify which design pattern is missing or misapplied (such as tool-use loop termination, subagent isolation, memory, or context-window management) and selecting the pattern that corrects the behavior.

### Domain 2: Applications and Integration (`20%`)
1. **Messages API Mechanics:** Applying Messages API mechanics in application code and API requests, including message structure, tool use, streaming, vision, thinking, prompt caching, structured output, and stop reasons, and choosing between realtime and batch processing.
2. **Application Boundary and Surface Behavior:** Evaluating an application design for how Claude interprets instructions on different surfaces, what content crosses the application boundary, and whether its schema and session decisions meet stated requirements.
3. **Configuration and SDLC Integration:** Determining the correct configuration for a Claude system from its configuration artifacts and Software Development Life Cycle (`SDLC`) context (`CLAUDE.md` files, `settings.json`, model version pinning, prompt versioning, plugin dependencies, CI integration) and assessing how a change affects each environment.
4. **Integration Resilience:** Analyzing failing or degraded integration code and error output to find the defect and select a correction consistent with documented API error semantics (streaming events and terminal-event semantics, retry/fallback logic distinguishing rate limits, overloaded, invalid request, timeout, and Files API multi-format ingestion).

### Domain 3: Claude Code (`8%`)
1. **Claude Code Operation:** Operating Claude Code correctly across CLI, desktop, IDE, web, and mobile surfaces, including session management, `CLAUDE.md` hierarchy and precedence, `settings.json`, permission modes, headless and streaming modes, and built-in commands.
2. **Claude Code Customization and Extension:** Analyzing a repeatable team workflow to choose the extension mechanism that fits it (Skill, plugin, Rules file, hook, subagent, or slash command) and authoring and packaging that extension for distribution.

### Domain 4: Eval, Testing, and Debugging (`10%`)
1. **Evaluation Design:** Constructing an evaluation that measures a stated quality goal for a Claude application or component, including LLM-as-judge harnesses calibrated against human-labeled data, golden sets, regression tests, and behavioral checks, and selecting defensible metrics.
2. **Failure-Mode Diagnosis:** Analyzing a trace excerpt or reproduction to identify the failure mode (hallucination, refusal, under-acting, context loss, format drift, or inconsistent output), isolating whether it originates in the integration layer or model output, and selecting a recovery that addresses the cause rather than the symptom.

### Domain 5: Model Selection and Optimization (`12%`)
1. **Generation Mechanics and Model Options:** Applying an understanding of tokens, context windows, sampling and non-determinism, and model options such as adaptive thinking and effort levels to predict, explain, and control observed behavior.
2. **Model Tier Selection and Release Planning:** Evaluating model tier options across quality, latency, and cost against task requirements and binding constraints, justifying the selection, and planning for behavior change across model releases using regression evaluations.
3. **Cost Diagnosis and Optimization:** Analyzing usage or cost data to identify the dominant cost driver, selecting the optimization that addresses it (single, layered, and rolling prompt-cache breakpoints, batch processing, or token budgets), and quantifying the expected impact.

### Domain 6: Prompt and Context Engineering (`15%`)
1. **Context Management for Long-Running Sessions:** Analyzing context bloat or drift in a long-running session or agent and selecting the management technique that restores intended behavior (compaction, tool-output pruning, subagent isolation, or criteria for starting a fresh session).
2. **Prompt Revision:** Revising a prompt to close a gap between intended and actual output exposed by regression evaluations, using instruction clarity, system-versus-user placement, zero-/single-/multi-shot examples, output constraints, and input sanitization.
3. **Structured Output and Defensive Parsing:** Applying structured outputs with strict schema validation, response validation, and defensive parsing of free-text fallbacks to protect downstream code from malformed or unexpected model output.
4. **Grounding and Source Citation:** Constructing a request that grounds answers in supplied documents, cites their source, and returns "not found" when documents do not contain the answer, including deciding between full-context document supply and passage retrieval based on corpus size, cost, and freshness.

### Domain 7: Security and Safety (`8%`)
1. **Prompt Injection and Jailbreak Defense:** Analyzing prompt-injection and jailbreak exposure of an agent processing untrusted content, and selecting layered mitigations that prevent data leakage and unintended actions without breaking the agent's function.
2. **Deterministic Guardrails and Least Privilege:** Applying guardrail layering, least privilege, and hooks as deterministic enforcement so destructive actions cannot execute even under adversarial instruction.
3. **API Key and Credential Handling:** Handling Anthropic API keys and credentials correctly in development and production (server-side proxying rather than client embedding, workspace-scoped keys vs. admin keys, environment separation, rotation, and access monitoring).

### Domain 8: Tools and MCP (`10%`)
1. **Tool Design and Response Shaping:** Implementing a tool for an integration need: function schema, description driving correct invocation, response shaping for minimal actionable results, error handling, execution side choice, approval patterns, and tool-set assembly for performance.
2. **MCP Server Development and Integration:** Building, deploying, and integrating a Model Context Protocol (`MCP`) server into Claude applications and workflows (resources, tools, prompts, `stdio` vs. HTTP transport, and authentication).
3. **Capability Mechanism Selection:** Evaluating built-in tools, custom tools, Skills, and MCP servers for a use case based on where the capability must live, who maintains it, and how Claude discovers and invokes it, and justifying the selection.
