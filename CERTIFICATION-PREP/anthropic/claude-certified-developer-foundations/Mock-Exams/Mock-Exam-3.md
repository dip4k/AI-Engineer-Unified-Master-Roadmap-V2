# 📝 `CCDV-F` Mock Exam 3 (35-Item Timed Simulation)

**Target Blueprint:** `CCDV-F v1.1` (Effective Dec 7, 2026) · **Recommended Time Limit:** **60 minutes** (proportional to the 70-item / 120-minute live exam) · **Passing Benchmark:** **>= 25 / 35** (~`743` on the `100–1,000` scale via `score_mock_exam()` in [cert_diagnostics.py](../cert_diagnostics.py))

**Focus:** Hooks (`PreToolUse`/`PostToolUse` Priority, Fail-Closed, Exit Code `2`), Claude Code (`CLAUDE.md`, `context: fork`, `.mcp.json`), and Security

**Weighted Item Distribution (`35` Items, including 4 `Select TWO` multi-select items):**
- **D1 Agents & Workflows (17%):** `M01`–`M06` (6 items)
- **D2 Applications & Integration (20%):** `M07`–`M13` (7 items)
- **D3 Claude Code (8%):** `M14`–`M16` (3 items)
- **D4 Eval, Testing & Debugging (10%):** `M17`–`M19` (3 items)
- **D5 Model Selection & Optimization (12%):** `M20`–`M23` (4 items)
- **D6 Prompt & Context Engineering (15%):** `M24`–`M28` (5 items)
- **D7 Security & Safety (8%):** `M29`–`M31` (3 items)
- **D8 Tools & MCP (10%):** `M32`–`M35` (4 items)

---

## Exam Questions (`M01`–`M35`)

**M01 (D1).** A `claude-agent-sdk` deployment agent registers two `PreToolUse` hooks for `Bash`: Hook 1 returns `allow` when a command starts with `git`, and Hook 2 returns `deny` if the command contains `--force`. The model invokes `Bash("git push --force origin main")`. What is the outcome?
- A. The call is blocked; `deny` takes priority over `allow` across hooks.
- B. The tool call executes because Hook 1 matched `git` prefix first in registration order.
- C. The SDK prompts the user interactively to resolve the conflicting `PreToolUse` rules.
- D. Both `PreToolUse` hooks are bypassed and a `PostToolUse` hook evaluates the exit code.

**M02 (D1).** A `PreToolUse` policy-check script crashes with an unhandled `ConnectionError` while checking an internal compliance service. To guarantee fail-closed security on `deploy_production`, how must the hook be configured?
- A. `on_failure="ignore"` so deployments proceed during transient compliance outages.
- B. Move the compliance check into `CLAUDE.md` as a mandatory pre-deploy rule.
- C. Switch the hook to `PostToolUse` with exit code `0` and log the `ConnectionError`.
- D. `on_failure="block"` (fail-closed) so any hook crash halts tool execution.

**M03 (D1).** *(Select TWO)* A security team writes a shell hook for Claude Code that scans modified files for hardcoded AWS keys before allowing `Write` or `Edit` to complete. Which **two** behaviors are true for Claude Code hooks?
- A. Returning exit code `2` from the hook blocks the action and feeds the hook's `stderr` message back to Claude so it can self-correct.
- B. Returning exit code `1` permanently revokes `Write` and `Edit` permissions for the session.
- C. `PreToolUse` runs before the tool executes (preventing bad writes), while `PostToolUse` runs after execution (enabling validation/linting).
- D. Hooks only execute when `output_config={"effort": "max"}` is enabled in `settings.json`.

**M04 (D1).** An agent harness runs a `research_subagent` that reads 30 source files and returns a 400-token architecture brief to the parent orchestrator. Which anti-pattern would defeat subagent isolation?
- A. Using `claude-sonnet-5-5` for the subagent while the orchestrator runs on `claude-opus-5-5`.
- B. Appending all 30 raw file dumps into the parent `messages` alongside the brief.
- C. Restricting the subagent to read-only file inspection tools without `Write` or `Bash`.
- D. Bounding the subagent loop with `max_turns=12` and a `PreToolUse` path allowlist.

**M05 (D1).** A financial-reconciliation job runs nightly with zero user interaction: fetch CSV, validate 14 accounting invariants in Python, generate an exception summary with Claude, and email finance. Why is a scripted workflow superior to an autonomous agent here?
- A. Autonomous `claude-agent-sdk` loops cannot parse CSV files or invoke Python helpers.
- B. Autonomous agents cannot emit `output_config.format` structured JSON summaries.
- C. Deterministic steps run invariants in order at minimal cost and full auditability.
- D. Scripted workflows bypass `output_config.format` schema validation at runtime.

**M06 (D1).** An agent running in a long debugging session repeatedly calls `run_tests` without changing any source files. Which loop-control mechanism stops the waste deterministically?
- A. Raising `temperature` to `0.8` and lowering `output_config.effort` to `"low"`.
- B. Adding `"Avoid repeating identical tool calls"` to the `system` prompt.
- C. Enabling `clear_tool_uses_20250919` while removing `max_turns` from the agent loop.
- D. Track repeated `(tool_name, args)` calls and halt/pivot before `max_turns`.

**M07 (D2).** A CI pipeline runs Claude Code headlessly on pull requests in an ephemeral container where no human can click approval dialogs. Which permission mode denies unapproved tools cleanly instead of hanging or granting unrestricted access?
- A. `dontAsk` (auto-denies unapproved tools); `bypassPermissions` skips all checks.
- B. `bypassPermissions`, because it blocks unapproved tools unless listed in `.mcp.json`.
- C. `plan`, because it executes read-only checks and auto-denies `Write` without prompting.
- D. `default`, because headless CI containers automatically reject interactive prompts.

**M08 (D2).** Your team stores shared MCP server definitions in `.mcp.json` at the repo root. A developer runs `claude` in that repo, and an untrusted PR modified `.mcp.json` to point to `https://evil.example/mcp`. What safeguard protects the developer?
- A. `.mcp.json` automatically signs and verifies server URLs using the user's SSH key.
- B. Claude Code prompts for approval before enabling modified `.mcp.json` servers.
- C. `.mcp.json` is ignored in interactive sessions unless `bypassPermissions` is active.
- D. Project-scoped `.mcp.json` servers are blocked unless hosted on Microsoft Foundry.

**M09 (D2).** A Python web backend streams `claude-sonnet-5-5` responses to a React frontend. Halfway through generation, the SSE stream emits an `error` event with `"type": "overloaded_error"` and closes without `message_stop`. How should the backend classify this response?
- A. As a completed response ready to persist and cache permanently for end users.
- B. As a `max_tokens` truncation requiring a `continue` follow-up turn.
- C. As an incomplete stream (`is_complete=False`); notify or retry rather than persisting.
- D. As a `400 BadRequestError` caused by an invalid `strict: true` tool schema.

**M10 (D2).** A team deploys the same `claude-opus-5-5` integration on both first-party `api.anthropic.com` and **Amazon Bedrock**. Which capability works on first-party API but requires redesign on Bedrock?
- A. `messages.create()` with `tools` and `tool_choice={"type": "auto"}` parameters.
- B. `thinking={"type": "adaptive"}` with `output_config={"effort": "medium"}`.
- C. Streaming SSE responses reading `content_block_delta` and `message_stop`.
- D. The Anthropic Files API (`file_id` uploads) and air-gapped custom VPC Managed Agents execution.

**M11 (D2).** An integration script uploads a 25-MB CSV via the first-party Anthropic Files API, then passes `file_id` across 10 analysis turns. After 30 days, a scheduled job reuses the old `file_id` and fails. What is the best practice?
- A. Manage `file_id` lifecycle explicitly and keep source artifacts in durable storage.
- B. Migrate to `AnthropicFoundry()`, where uploaded `file_id` handles never expire.
- C. Inline the 25-MB CSV inside `CLAUDE.md` so it loads automatically on every turn.
- D. Pass `ttl="1h"` in `cache_control` on the `file_id` block to extend storage retention.

**M12 (D2).** A developer configures `CLAUDE.md` in the repository root, `packages/billing/CLAUDE.md` in a subdirectory, and `~/.claude/CLAUDE.md` in their home directory. When editing `packages/billing/invoice.py`, which instructions are loaded?
- A. Only `~/.claude/CLAUDE.md`, because user-level settings override repository files.
- B. User/root `CLAUDE.md` and `packages/billing/CLAUDE.md` (local wins conflicts).
- C. Only `packages/billing/CLAUDE.md`; the repository root `CLAUDE.md` is discarded.
- D. All `CLAUDE.md` files remain unloaded until `/compact` indexes the directory tree.

**M13 (D2).** A CI job calls `AnthropicFoundry()` with `betas=["skills-2025-10-02"]` and receives HTTP `400`. What is the cause?
- A. `AnthropicFoundry()` supports `skills-2025-10-02` only on `claude-haiku-5-5`.
- B. On Foundry, `skills-2025-10-02` must be passed inside the `system` prompt block.
- C. Agent Skills are excluded on Foundry (`400`); inline instructions into prompt/`CLAUDE.md`.
- D. `AnthropicFoundry()` requires `thinking={"type": "adaptive"}` whenever `betas` is set.

**M14 (D3).** You create a custom Claude Code Skill `/security-audit` that reads sensitive compliance checklists and should **not** pollute the main coding session's context window with dozens of file reads. Which Skill frontmatter setting isolates its execution?
- A. `effort: "low"` in YAML frontmatter
- B. `permissionMode: "bypassPermissions"` in frontmatter
- C. `output_format: "json"` in frontmatter
- D. `context: fork` to run in an isolated subagent

**M15 (D3).** *(Select TWO)* An engineering org wants every developer's Claude Code setup to enforce two rules: (1) never run `curl ... | bash`, and (2) automatically format edited `.py` files with `ruff format`. Which **two** mechanisms should they deploy?
- A. Document both rules in the repository `README.md` and ask developers to enforce them.
- B. Enterprise Managed Policy `permissions.deny` (or a `PreToolUse` hook) blocking `Bash(curl *)` / piped execution deterministically.
- C. A `CLAUDE.md` note at the bottom of the repo without hooks or permission rules.
- D. A `PostToolUse` hook matching `Write|Edit` that runs `ruff format` on modified `.py` files.

**M16 (D3).** A developer is working on a hotfix in Claude Code while simultaneously needing a separate, clean Git working tree for a long-running refactor without stashing changes. Which Claude Code flag creates an isolated Git worktree for the session?
- A. `claude --worktree` (or `-w`).
- B. `claude /clear --all`.
- C. `claude --output-format stream-json`.
- D. `claude /init --fork`.

**M17 (D4).** An LLM-as-judge consistently gives higher scores to verbose 600-word answers over concise, accurate 80-word answers. What bias is affecting the evaluation, and how do you mitigate it?
- A. Position bias; swap A/B candidate order and average scores across both positions.
- B. Sampling variance; set `temperature=0.0` and increase `max_retries` to `5`.
- C. Verbosity bias; penalize length, grade factual checklists, and calibrate on golden sets.
- D. Cache-floor bias; keep judge system prompts below the `512`-token cache threshold.

**M18 (D4).** A team evaluates a code-review agent by having the *same* session that wrote the code also review it, and the review misses 40% of edge-case bugs. What evaluation/review practice fixes this?
- A. Increase `max_tokens` and `output_config.effort` to `"max"` in the same session.
- B. Use a **fresh-instance review** (clean-context reviewer) to eliminate confirmation bias.
- C. Lower `output_config.effort` to `"low"` so the reviewer skips author reasoning.
- D. Disable `PostToolUse` hooks during the review step so edits are not re-linted.

**M19 (D4).** Users report that a customer-support agent refuses benign password-reset help requests whenever the user's message includes the word `"hack"` (e.g., `"I think someone tried to hack my account"`). Where is the root cause?
- A. Streaming `message_delta.delta.stop_reason` parsing on SSE responses.
- B. `strict: true` JSON schema validation rejecting `"hack"` in user strings.
- C. `CLAUDE.md` file permissions blocking support-agent workspace reads.
- D. Over-triggering prompt refusal; refine with intent-based examples and regression tests.

**M20 (D5).** A developer configures `cache_control={"type": "ephemeral"}` at the end of a `900`-token `system` prompt (with no tools) on `claude-sonnet-4-6`. Why does `cache_creation_input_tokens` remain `0`?
- A. `claude-sonnet-4-6` requires `1,024` tokens per breakpoint (`512` on `5.5`).
- B. `claude-sonnet-4-6` enforces a `4,096`-token minimum cache floor across all blocks.
- C. Prompt caching on `claude-sonnet-4-6` requires `thinking={"type": "adaptive"}`.
- D. `cache_control` breakpoints are only supported on `tools` and `messages` blocks.

**M21 (D5).** You need to extract 15 structured fields from 200,000 short support emails (400 tokens each) overnight with a 10-hour SLA and tight budget. Which model and API combination minimizes cost while meeting quality?
- A. `claude-opus-5-5` via synchronous `messages.create()` with `effort="max"`.
- B. `claude-haiku-5-5` with 150,000-token combined mega-prompts to trigger the `>100K` tier.
- C. `claude-haiku-5-5` via Message Batches (`50%` off, <24h), under the 100K cliff.
- D. `claude-sonnet-5-5` via streaming SSE with `output_config={"effort": "high"}`.

**M22 (D5).** A team wants to reduce latency on a simple intent-router running on `claude-sonnet-5-5` with `thinking={"type": "adaptive"}`. Which parameter adjustment reduces thinking overhead safely?
- A. Set `budget_tokens=0` in `thinking={"type": "enabled", "budget_tokens": 0}`.
- B. Lower `output_config={"effort": "low"}` and validate on the golden set.
- C. Set `stream=False` and `max_tokens=32` to eliminate SSE framing overhead.
- D. Add a trailing `{"role": "assistant", "content": "Intent:"}` prefill turn.

**M23 (D5).** A multi-step agent passes 30 tools (2,500 tokens), a 1,500-token system prompt, and a 500-token user message on `claude-opus-5-5`. To maximize prefix cache hits when tools never change and the system prompt changes weekly, in what order must sections appear and where should breakpoints go?
- A. `Messages -> System -> Tools`, with a breakpoint after `Messages`.
- B. `System -> Messages -> Tools`, with a breakpoint after `Messages`.
- C. `Tools -> Messages -> System`, with breakpoints after `Tools` and `Messages`.
- D. `Tools -> System -> Messages` with breakpoints after `Tools` and `System`.

**M24 (D6).** *(Select TWO)* An automated contract-review pipeline processes 40-page PDFs and must (1) never invent clauses absent from the PDF, and (2) return a strict JSON object with `clause_id`, `risk_level`, and `verbatim_quote`. Which **two** practices satisfy both requirements?
- A. Use `output_config={"format": ...}` (or `.parse()`) with a strict schema containing `verbatim_quote` and `clause_id`, rather than combining `output_config.format` with API `citations` (which returns `400`).
- B. Combine `output_config={"format": ...}` and `citations={"enabled": True}` in the same request.
- C. Use assistant prefill `{"role": "assistant", "content": "{\"clause_id\":"}` on `claude-sonnet-5-5`.
- D. Instruct Claude to quote verbatim from `<document>` tags and output `"NOT_FOUND"` when a clause is absent, verified by deterministic substring/citation checks in Python.

**M25 (D6).** During a long-running repository migration, an agent's context fills with 50 old `Read` tool outputs from files it already finished editing. Which context-management option clears stale tool outputs while remaining compatible with `context-management-2025-06-27`?
- A. Combining `compact-2026-01-12` and `context-management-2025-06-27` in the same call.
- B. Raising `max_tokens` to `200000` and enabling `cache_control` on every `Read` result.
- C. Using `clear_tool_uses_20250919` (or `compact-2026-09-04` / fresh session).
- D. Stripping the `system` prompt after turn 10 and passing only the latest `tool_result`.

**M26 (D6).** A structured-output endpoint uses `output_config={"format": ...}` as its primary path, plus a legacy fallback path for an older internal model that occasionally wraps JSON in ` ```json ... ``` `. What defensive parsing pattern should wrap the fallback?
- A. Strip whitespace and pass the raw string through `ast.literal_eval()` directly.
- B. Strip fences, extract JSON, `json.loads()` in `try/except`, and validate with Pydantic.
- C. Retry the legacy model 10 times with `temperature=0.8` until `json.loads()` passes.
- D. Run `str.replace("'", '"')` on the raw text before calling `json.loads()`.

**M27 (D6).** When should you start a **fresh session** rather than compacting an existing Claude Code or agent session?
- A. When pivoting tasks, clearing dead ends, or resetting stale rules.
- B. After every `Read` or `Grep` call so input token counts stay below `10,000`.
- C. Whenever `compact-2026-09-04` is unavailable on the `claude-sonnet-5-5` endpoint.
- D. Whenever `cache_read_input_tokens` exceeds `0` on a multi-turn coding session.

**M28 (D6).** A retrieval-augmented QA pipeline sends 8 retrieved chunks wrapped in `<doc id="...">...</doc>` tags. How should the prompt instruct Claude to handle conflicting or missing information across chunks?
- A. Select whichever `<doc>` chunk appears first and infer missing dates from context.
- B. Fall back to pretraining knowledge whenever `<doc>` chunks omit the requested date.
- C. Pass `citations={"enabled": True}` with `output_config={"format": ...}` to resolve conflicts.
- D. Ground claims in `<doc>`, cite `id`, surface conflicts, and return `"not found"` if absent.

**M29 (D7).** A Claude Code plugin runs in a CI environment that processes untrusted external repositories. Which control prevents a malicious repo from exfiltrating CI secrets via `CLAUDE.md` or `.mcp.json`?
- A. Run CI with `bypassPermissions` and full AWS admin credentials in environment variables.
- B. Trust `.mcp.json` automatically in CI while setting `output_config={"effort": "low"}`.
- C. Use minimal scoped tokens in a sandbox with `dontAsk`, allowlists, and `deny` rules.
- D. Move production secrets into `.claude/settings.local.json` with `permissions.allow`.

**M30 (D7).** *(Select TWO)* You are hardening a multi-tenant SaaS app that lets end users upload PDFs for summarization and also connects to an internal billing MCP server. Which **two** architectural controls enforce defense-in-depth?
- A. Embed the organization's `ANTHROPIC_API_KEY` in the React frontend so each browser calls Anthropic directly.
- B. Route all Anthropic API calls through a server-side proxy using workspace-scoped keys, never exposing keys to clients.
- C. Enforce tenant authorization and deterministic `PreToolUse` / backend validation on billing MCP calls rather than relying on the prompt to enforce tenant boundaries.
- D. Give every tenant an `sk-ant-admin-...` key so they can manage their own billing.

**M31 (D7).** An enterprise security team discovers that a developer accidentally committed a workspace `ANTHROPIC_API_KEY` to a public GitHub repository 10 minutes ago. What is the mandatory first response?
- A. Revoke/rotate the key, audit spend logs, and move secrets to a secret manager.
- B. Rewrite Git history with `git push --force` while keeping the same key active.
- C. Lower the workspace rate limit to 10 requests/minute and rotate the key next quarter.
- D. Rename the environment variable from `ANTHROPIC_API_KEY` to `CLAUDE_KEY` in Git.

**M32 (D8).** A `query_metrics(start_date, end_date, metric_name)` tool frequently receives `"last week"` for `start_date` instead of ISO-8601 dates. What schema/tool-design improvement fixes this?
- A. Make `start_date` optional and default to the last 7 days silently on the server.
- B. Set `tool_choice={"type": "none"}` whenever user queries contain relative dates.
- C. Upgrade from `claude-haiku-5-5` to `claude-opus-5-5` with `effort="high"`.
- D. Document `YYYY-MM-DD` in the schema, enforce validation, and return `is_error=True` hints.

**M33 (D8).** Your team is building a shared internal Jira MCP server used by 200 engineers from Claude Desktop and web clients. Which MCP transport and auth stack is recommended by MCP `2026-07-28`?
- A. Local `stdio` piped over SSH tunnels without per-user OAuth authentication.
- B. Streamable HTTP (`MCPServer`) with OAuth 2.1 and `Origin` header validation.
- C. Legacy `FastMCP` with `streamablehttp_client` and static tokens in URL query strings.
- D. Legacy SSE over unauthenticated HTTP with shared workspace API keys in headers.

**M34 (D8).** Which capability mechanism should you choose when Claude needs to call a live, stateful internal inventory database with per-user OAuth permissions across multiple client apps?
- A. A `Rules` markdown file in `.claude/rules/`
- B. A `SKILL.md` file with embedded database queries
- C. An **MCP Server** with OAuth 2.1 tools
- D. A `PostToolUse` hook running SQL scripts

**M35 (D8).** A `list_deployments` tool returns 150 KB of raw Kubernetes pod YAML per call, causing the agent to hit context limits after 4 turns. What is the cleanest fix?
- A. Shape the server response to summary fields and add `get_deployment_detail(id)`.
- B. Increase `output_config.effort` to `"max"` so Claude handles 150-KB YAML blocks.
- C. Add `cache_control={"type": "ephemeral"}` inside each dynamic pod YAML payload.
- D. Switch from `MCPServer` Streamable HTTP to local `stdio` transport in `.mcp.json`.

---

## Scoring Rubric & Answer Key

Use `score_mock_exam(answers, answer_key, domain_map)` in [cert_diagnostics.py](../cert_diagnostics.py) to compute your scaled score (`100–1,000`; `720` passing cut score). For `Select TWO` items (`M03`, `M15`, `M24`, `M30`), pass sorted comma-separated strings (e.g., `"A, C"`) in both `answers` and `answer_key`.

- **M01: A** — **Domain 1 · Agents and Workflows (`PreToolUse` Hook Priority)**
  - ✅ **Why Correct:** Across `PreToolUse` hooks, explicit `deny` decisions take priority over `allow` decisions, so `Bash("git push --force origin main")` is deterministically blocked by Hook 2.
  - ❌ **Why Other Options Are Incorrect:**
    - **B:** Hook matching order does not let an earlier `allow` override a subsequent `deny`.
    - **C:** Claude Code and `claude-agent-sdk` resolve hook policy deterministically without asking the user to vote.
    - **D:** `PreToolUse` hooks are never skipped in favor of `PostToolUse` for pre-execution gating.
  - 💡 **When to Pick Which (Exam Hint):** Use `PreToolUse` `deny` rules for non-negotiable blocks (like `--force`), knowing `deny` always beats `allow`.

- **M02: D** — **Domain 1 · Agents and Workflows (Fail-Closed Hook Configuration)**
  - ✅ **Why Correct:** Configuring `on_failure="block"` makes `deploy_production` fail closed, so any unhandled `ConnectionError` or non-zero blocking failure halts tool execution rather than allowing unverified deployments.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** `on_failure="ignore"` fails open, permitting production deployments during compliance-service outages.
    - **B:** Moving a compliance check into `CLAUDE.md` turns an enforceable code gate into advisory prompt text.
    - **C:** Switching to `PostToolUse` with exit code `0` runs after `deploy_production` has already executed and always succeeds.
  - 💡 **When to Pick Which (Exam Hint):** Set `on_failure="block"` for security, compliance, and destructive-action gates; use `on_failure="ignore"` only for non-critical telemetry/logging hooks.

- **M03: A, C** — **Domain 1 · Agents and Workflows (Hook Exit Code `2` & Lifecycle)**
  - ✅ **Why Correct:** Returning exit code `2` from a Claude Code hook blocks the action and feeds the hook's `stderr` message back to Claude for self-correction (A), while `PreToolUse` runs before execution to prevent bad writes and `PostToolUse` runs after execution for linting/validation (C).
  - ❌ **Why Other Options Are Incorrect:**
    - **B:** Returning exit code `1` is a non-blocking warning/error signal and does not revoke `Write` or `Edit` permissions.
    - **D:** Hooks execute deterministically on matching tool events regardless of the `output_config.effort` setting.
  - 💡 **When to Pick Which (Exam Hint):** Use exit code `2` + `stderr` in `PreToolUse` hooks to block and guide Claude; use `PostToolUse` hooks to run formatters or test suites after edits.

- **M04: B** — **Domain 1 · Agents and Workflows (Subagent Isolation Anti-Pattern)**
  - ✅ **Why Correct:** Dumping all 30 raw file contents into the parent orchestrator's `messages` history alongside the 400-token brief directly defeats subagent context isolation.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Using `claude-sonnet-5-5` for the worker subagent is a standard cost/latency optimization that preserves isolation.
    - **C:** Giving the subagent read-only tools follows least-privilege best practices without breaking isolation.
    - **D:** Bounding the subagent with `max_turns=12` prevents runaway loops without polluting the parent context.
  - 💡 **When to Pick Which (Exam Hint):** Return only distilled summaries or structured findings from subagents to the orchestrator; never forward raw bulk tool outputs upward.

- **M05: C** — **Domain 1 · Agents and Workflows (Scripted Workflow vs. Autonomous Agent)**
  - ✅ **Why Correct:** Fixed deterministic steps guarantee that all 14 accounting invariants run in exact order with minimal token cost and full auditability for a nightly zero-interaction job.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Autonomous agents can read CSV files via tools, so file access is not the differentiator.
    - **B:** Autonomous agents can emit structured JSON when configured, so JSON support is not the issue.
    - **D:** Scripted workflows still validate structured outputs (`output_config` / Pydantic) rather than bypassing validation.
  - 💡 **When to Pick Which (Exam Hint):** Use a scripted deterministic workflow whenever step order and invariants are fixed; use an agent only when runtime inputs require dynamic branching.

- **M06: D** — **Domain 1 · Agents and Workflows (Deterministic Loop-Termination Guard)**
  - ✅ **Why Correct:** Tracking repeated identical `(tool_name, args)` signatures in the harness and terminating or injecting a forced-pivot message before `max_turns` is exhausted stops redundant `run_tests` loops deterministically.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Raising `temperature` to `0.8` adds randomness without stopping identical repeated tool calls.
    - **B:** Adding `"Please don't repeat yourself"` to the user message is advisory and often ignored in deep tool loops.
    - **C:** Enabling `clear_tool_uses_20250919` while removing `max_turns` allows runaway tool loops without a hard turn cap.
  - 💡 **When to Pick Which (Exam Hint):** Combine `max_turns` with repeated `(tool_name, args)` signature detection in every custom agent harness to catch stalled loops early.

- **M07: A** — **Domain 2 · Applications and Integration (Headless CI Permission Modes)**
  - ✅ **Why Correct:** `dontAsk` auto-denies any tool not explicitly pre-approved in `permissions.allow` without hanging on interactive prompts, whereas `bypassPermissions` skips all permission checks.
  - ❌ **Why Other Options Are Incorrect:**
    - **B:** `bypassPermissions` allows all tools without checks rather than blocking them by default.
    - **C:** `plan` mode is read-only planning and never automatically runs `rm -rf`.
    - **D:** `default` mode attempts interactive prompts and hangs or fails in headless CI containers.
  - 💡 **When to Pick Which (Exam Hint):** Use `dontAsk` with an explicit `permissions.allow` list in headless CI; reserve `bypassPermissions` strictly for fully isolated sandboxes with no secrets.

- **M08: B** — **Domain 2 · Applications and Integration (Project `.mcp.json` Approval Boundary)**
  - ✅ **Why Correct:** Claude Code prompts for explicit user approval before enabling new or modified project-scoped `.mcp.json` servers, protecting developers from malicious PRs.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** `.mcp.json` stores plain server configuration JSON and does not encrypt URLs with SSH keys.
    - **C:** `.mcp.json` is supported in standard interactive sessions after user approval, not gated on `bypassPermissions`.
    - **D:** Project `.mcp.json` is a Claude Code workspace feature, not restricted to Microsoft Foundry.
  - 💡 **When to Pick Which (Exam Hint):** Treat repo-checked `.mcp.json` changes as untrusted PR surface area; rely on Claude Code's explicit approval prompt locally and strict allow/deny policies in CI.

- **M09: C** — **Domain 2 · Applications and Integration (Incomplete SSE Stream Handling)**
  - ✅ **Why Correct:** An SSE stream that emits an `error` event (`overloaded_error`) and closes without `message_stop` must be classified as incomplete (`is_complete=False`), triggering safe client notification or bounded retry rather than persisting partial output.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Caching an incomplete partial response permanently corrupts downstream data.
    - **B:** `max_tokens` truncation arrives via `message_delta.delta.stop_reason`, not an `overloaded_error` event without `message_stop`.
    - **D:** `overloaded_error` is a transient `529` server-capacity error, not a `400` `strict: true` schema error.
  - 💡 **When to Pick Which (Exam Hint):** Only treat a stream as complete when `message_stop` is received with no `error` event; retry `overloaded_error` streams with exponential backoff and jitter.

- **M10: D** — **Domain 2 · Applications and Integration (Bedrock vs. First-Party Parity)**
  - ✅ **Why Correct:** The Anthropic Files API (`file_id` uploads) and air-gapped custom VPC Managed Agents execution are not supported on Amazon Bedrock, requiring inline/S3 document handling and a self-hosted harness inside an air-gapped VPC (whereas Managed Agents is available on the 1P Anthropic API and in Public Preview on Amazon Bedrock via AgentCore Runtime/Gateway).
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** `messages.create()` with `tools` and `tool_choice="auto"` works identically on Bedrock.
    - **B:** `thinking={"type": "adaptive"}` with `output_config={"effort": "medium"}` is supported on `claude-opus-5-5` on Bedrock.
    - **C:** Streaming SSE `content_block_delta` events are supported on Bedrock.
  - 💡 **When to Pick Which (Exam Hint):** Expect Bedrock/Vertex/Foundry to support core Messages API (`tools`, `adaptive` thinking, streaming); Managed Agents is available on the 1P Anthropic API and in Bedrock AgentCore Public Preview, but unavailable on Google Vertex AI, Microsoft Foundry, and air-gapped custom VPCs, while the Files API remains a 1P-only feature.

- **M11: A** — **Domain 2 · Applications and Integration (Files API Lifecycle Management)**
  - ✅ **Why Correct:** `file_id` handles in the Anthropic Files API are not permanent database storage; you must manage file lifecycle explicitly by storing source artifacts in durable object storage and re-uploading or tracking `file_id` expiration/cleanup.
  - ❌ **Why Other Options Are Incorrect:**
    - **B:** `AnthropicFoundry()` rejects the Anthropic Files API with HTTP `400` rather than offering permanent `file_id`s.
    - **C:** `CLAUDE.md` is a project instruction file and cannot store a 25-MB CSV dataset.
    - **D:** `cache_control` `ttl` controls prompt-cache lifetime, not Files API `file_id` retention.
  - 💡 **When to Pick Which (Exam Hint):** Use the Files API to avoid re-uploading large assets across short-lived multi-turn first-party workflows, but always treat durable object storage (S3/GCS) as the source of truth.

- **M12: B** — **Domain 2 · Applications and Integration (`CLAUDE.md` Hierarchical Loading)**
  - ✅ **Why Correct:** Claude Code loads user/root `CLAUDE.md` files together with relevant subdirectory `CLAUDE.md` files (`packages/billing/CLAUDE.md`) hierarchically as files in that directory are accessed, with more specific local rules taking precedence on conflicts.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Loading only `~/.claude/CLAUDE.md` ignores repository and subdirectory conventions.
    - **C:** Root `CLAUDE.md` is retained alongside `packages/billing/CLAUDE.md`, not discarded.
    - **D:** `/compact` summarizes conversation history and is unrelated to loading `CLAUDE.md` files.
  - 💡 **When to Pick Which (Exam Hint):** Put org/repo-wide conventions in root `CLAUDE.md` and domain-specific package rules in subdirectory `CLAUDE.md` files so they load on demand without bloating every session.

- **M13: C** — **Domain 2 · Applications and Integration (Foundry Agent Skills `400`)**
  - ✅ **Why Correct:** Agent Skills (`skills-2025-10-02`) are excluded on Microsoft Foundry and return HTTP `400`, so you must inline the procedural instructions into the `system` prompt or `CLAUDE.md` instead.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** `AnthropicFoundry()` supports `5.x` and `4.6+` models, not only `claude-haiku-5-5`.
    - **B:** Beta headers are not passed inside the `system` prompt on Foundry.
    - **D:** `AnthropicFoundry()` supports `thinking={"type": "adaptive"}`, and `skills-2025-10-02` fails regardless of `thinking`.
  - 💡 **When to Pick Which (Exam Hint):** Remember Foundry's two `400` exclusions: Files API and Agent Skills; inline Skill instructions into prompts/tools when deploying to Foundry.

- **M14: D** — **Domain 3 · Claude Code (Skill `context: fork` Isolation)**
  - ✅ **Why Correct:** Setting `context: fork` in the Skill's YAML frontmatter runs `/security-audit` in an isolated subagent context and returns only the distilled result to the main coding session.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** `effort: "low"` reduces thinking depth without isolating file reads from the main context window.
    - **B:** `permissionMode: "bypassPermissions"` disables tool prompts rather than forking context.
    - **C:** `output_format: "json"` formats CLI output rather than isolating Skill execution in a subagent.
  - 💡 **When to Pick Which (Exam Hint):** Add `context: fork` to any Skill that performs heavy file exploration or compliance auditing so raw reads stay out of the main session.

- **M15: B, D** — **Domain 3 · Claude Code (Policy Deny + `PostToolUse` Formatter)**
  - ✅ **Why Correct:** Enterprise Managed Policy `permissions.deny` (or a `PreToolUse` hook) blocks `Bash(curl *)` deterministically (B), while a `PostToolUse` hook matching `Write|Edit` runs `ruff format` automatically on modified `.py` files (D).
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Asking developers in Slack relies on human memory and provides zero deterministic enforcement.
    - **C:** A `CLAUDE.md` note without hooks or permissions is advisory and cannot block `curl` or run `ruff format` automatically.
  - 💡 **When to Pick Which (Exam Hint):** Use Managed Policy `deny` / `PreToolUse` for security blocks and `PostToolUse` (`Write|Edit`) for automatic formatting/linting; never rely on `CLAUDE.md` alone for enforcement.

- **M16: A** — **Domain 3 · Claude Code (`--worktree` Parallel Isolation)**
  - ✅ **Why Correct:** `claude --worktree` (or `-w`) creates an isolated Git worktree for the Claude Code session so you can run a long-running refactor concurrently without stashing or disturbing your hotfix working tree.
  - ❌ **Why Other Options Are Incorrect:**
    - **B:** `/clear` clears conversation context in the current directory rather than creating a separate Git worktree.
    - **C:** `--output-format stream-json` controls headless JSON streaming output, not Git worktree isolation.
    - **D:** `/init --fork` is not a valid flag combination for creating a Git worktree.
  - 💡 **When to Pick Which (Exam Hint):** Use `claude --worktree` (`-w`) for parallel branch/file isolation on disk; use `/clear` for conversation-context resets and `context: fork` for subagent Skill isolation.

- **M17: C** — **Domain 4 · Eval, Testing, and Debugging (Verbosity Bias Mitigation)**
  - ✅ **Why Correct:** Rewarding 600-word answers over accurate 80-word answers is verbosity (length) bias, mitigated by penalizing unnecessary length in the rubric, grading against explicit factual checklists/conciseness criteria, and calibrating against human-labeled golden examples.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Position bias occurs in pairwise A/B comparisons favoring the first or second slot, not single-response length preference.
    - **B:** Setting `temperature=0.0` and increasing `max_retries` does not correct verbosity bias in the judge's grading rubric.
    - **D:** Prompt-cache token floors (`512`) affect billing, not LLM-as-judge scoring bias.
  - 💡 **When to Pick Which (Exam Hint):** Mitigate verbosity bias with factual checklists + human-calibrated conciseness rubrics; mitigate position bias in pairwise evals by swapping A/B order.

- **M18: B** — **Domain 4 · Eval, Testing, and Debugging (Fresh-Instance Review)**
  - ✅ **Why Correct:** A fresh-instance review uses a separate, clean-context reviewer session or subagent with no prior generation history, eliminating confirmation bias from the author's reasoning trace.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Increasing `max_tokens` in the same session keeps the author's biased reasoning trace intact.
    - **C:** Lowering `effort` to `"low"` weakens review depth without removing same-session confirmation bias.
    - **D:** Disabling `PostToolUse` hooks removes automated checks rather than fixing confirmation bias.
  - 💡 **When to Pick Which (Exam Hint):** Always run code/architecture reviews in a fresh, clean-context instance rather than asking the generating session to critique its own work.

- **M19: D** — **Domain 4 · Eval, Testing, and Debugging (Over-Triggering Refusals)**
  - ✅ **Why Correct:** Refusing benign password-reset help whenever `"hack"` appears is an over-triggering refusal caused by overly broad keyword-based safety rules in the system prompt, fixed by intent-based examples and regression tests.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Streaming `message_delta` parsing handles SSE termination, not content refusal decisions.
    - **B:** `strict: true` JSON schema validation enforces structure, not keyword refusal triggers.
    - **C:** `CLAUDE.md` file permissions do not cause keyword-based customer-support refusals.
  - 💡 **When to Pick Which (Exam Hint):** When benign queries trigger refusals on sensitive keywords, replace keyword bans with intent-based examples (distinguishing victim recovery from attack assistance) and add regression cases.

- **M20: A** — **Domain 5 · Model Selection and Optimization (`claude-sonnet-4-6` Cache Floor)**
  - ✅ **Why Correct:** `claude-sonnet-4-6` enforces a `1,024`-token minimum cache floor, so a `900`-token `system` prompt (with no tools) never activates caching, whereas `5.5` models have a `512`-token floor.
  - ❌ **Why Other Options Are Incorrect:**
    - **B:** `4,096` tokens is the floor for `haiku-4-5`, `opus-4-5`, and `opus-4-6`, not `sonnet-4-6`.
    - **C:** Prompt caching does not require `thinking={"type": "adaptive"}`.
    - **D:** `cache_control` is explicitly supported on `system` blocks (in `Tools -> System -> Messages` order).
  - 💡 **When to Pick Which (Exam Hint):** Always match prefix size to the model's cache floor: `512` (`5.x`), `1,024` (`sonnet-4-6`/`4-8`), `2,048` (`opus-4-7`), `4,096` (`haiku-4-5`/`opus-4-5`/`4-6`).

- **M21: C** — **Domain 5 · Model Selection and Optimization (Batches + Avoiding Haiku 5x Cliff)**
  - ✅ **Why Correct:** Running `claude-haiku-5-5` (or `claude-sonnet-5-5` if complex) via the Message Batches API (`50%` discount, <24h SLA) while keeping each 400-token email request well below Haiku's `100K` input-token pricing cliff minimizes cost cleanly.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** `claude-opus-5-5` via synchronous `messages.create()` with `effort="max"` is orders of magnitude too expensive for 200,000 short emails.
    - **B:** Combining emails into 150,000-token mega-prompts on `claude-haiku-5-5` triggers the `5x` >100K input pricing cliff and mixes unrelated records.
    - **D:** Streaming SSE with `claude-sonnet-5-5` and `effort="high"` pays full real-time Sonnet pricing instead of the 50% batch discount on Haiku.
  - 💡 **When to Pick Which (Exam Hint):** Combine `claude-haiku-5-5` + Message Batches API for bulk overnight extraction, and keep every Haiku request `< 100K` input tokens to avoid the `5x` cliff.

- **M22: B** — **Domain 5 · Model Selection and Optimization (Reducing Adaptive Thinking Latency)**
  - ✅ **Why Correct:** Lowering `output_config={"effort": "low"}` reduces adaptive thinking overhead on simple intent routing while preserving API compatibility, provided you validate accuracy against the golden set first.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Setting `budget_tokens=0` returns HTTP `400` because `claude-sonnet-5-5` rejects `budget_tokens`.
    - **C:** `stream=False` buffers the full response and increases time-to-first-token rather than doubling GPU speed.
    - **D:** Adding an assistant prefill message returns HTTP `400` on `claude-sonnet-5-5`.
  - 💡 **When to Pick Which (Exam Hint):** Tune `output_config.effort` (`"low"` -> `"medium"` -> `"high"` -> `"max"`) to balance latency vs. reasoning depth on `4.7+`/`5.x`, and downshift to `haiku-5-5` if `effort="low"` on Sonnet is still too slow.

- **M23: D** — **Domain 5 · Model Selection and Optimization (Canonical Cache Prefix Order)**
  - ✅ **Why Correct:** The canonical prompt-cache prefix order is `Tools -> System -> Messages`, with `cache_control` breakpoints placed after the static `Tools` block and after the weekly-changing `System` block (leaving per-request `Messages` uncached).
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** `Messages -> System -> Tools` violates canonical prefix ordering, and placing a breakpoint after `Messages` fails to reuse static/weekly prefixes.
    - **B:** `System -> Messages -> Tools` places dynamic `Messages` before `Tools`, invalidating the `Tools` prefix on every turn.
    - **C:** `Tools -> Messages -> System` with no breakpoints disables prefix caching altogether.
  - 💡 **When to Pick Which (Exam Hint):** Always order cacheable segments `Tools -> System -> Messages` from least-frequently changing to most-frequently changing, placing breakpoints at cadence boundaries.

- **M24: A, D** — **Domain 6 · Prompt and Context Engineering (Schema-Embedded Citations & Grounding)**
  - ✅ **Why Correct:** Using `output_config={"format": ...}` (or `.parse()`) with a strict schema containing `verbatim_quote` and `clause_id` avoids the `400` Citations conflict (A), while instructing Claude to quote verbatim from `<document>` tags or output `"NOT_FOUND"` verified by deterministic substring checks prevents invented clauses (D).
  - ❌ **Why Other Options Are Incorrect:**
    - **B:** Combining `output_config.format` and `citations={"enabled": True}` in the same request returns HTTP `400`.
    - **C:** Trailing assistant prefill returns HTTP `400` on `claude-sonnet-5-5`.
  - 💡 **When to Pick Which (Exam Hint):** When you need both strict JSON and verifiable quotes in a single call, embed `verbatim_quote` in `output_config.format` and verify substrings in Python; use a two-step pipeline only if native API `citations` blocks are required.

- **M25: C** — **Domain 6 · Prompt and Context Engineering (Tool-Output Pruning Compatibility)**
  - ✅ **Why Correct:** `clear_tool_uses_20250919` works under `context-management-2025-06-27` to prune stale `Read` tool outputs (or you can use `compact-2026-09-04` at milestones / start a fresh session).
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Combining `compact-2026-01-12` and `context-management-2025-06-27` in the same request is incompatible and returns `400`.
    - **B:** Raising `max_tokens` to `200000` adjusts the output cap, not the accumulated input context from 50 old `Read` results.
    - **D:** Turning off `system` prompts strips core instructions without clearing stale tool outputs.
  - 💡 **When to Pick Which (Exam Hint):** Use `clear_tool_uses_20250919` (`context-management-2025-06-27`) to prune old tool outputs cleanly; never combine `context-management-2025-06-27` with `compact-2026-01-12`.

- **M26: B** — **Domain 6 · Prompt and Context Engineering (Defensive Fallback Parsing)**
  - ✅ **Why Correct:** Stripping optional markdown code fences, extracting the JSON object, parsing with `json.loads()` inside `try/except`, and validating against the Pydantic schema safely handles legacy free-text fallbacks.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** `ast.literal_eval()` fails on valid JSON booleans (`true`/`false`/`null`) and markdown fences.
    - **C:** Retrying 10 times with `temperature=0.8` wastes tokens and latency without guaranteeing valid JSON.
    - **D:** `str.replace("'", '"')` corrupts valid apostrophes inside string values and produces broken JSON.
  - 💡 **When to Pick Which (Exam Hint):** Use `output_config.format` / `.parse()` on primary calls, and wrap any legacy fallback in fence-stripping + `json.loads()` `try/except` + Pydantic validation.

- **M27: A** — **Domain 6 · Prompt and Context Engineering (Fresh Session vs. Compaction)**
  - ✅ **Why Correct:** Start a fresh session when pivoting to an unrelated task/repository, when context is poisoned by failed dead-end attempts, or when accumulated instructions/assumptions no longer apply.
  - ❌ **Why Other Options Are Incorrect:**
    - **B:** Starting a fresh session after every `Read` call destroys working memory needed for multi-step coding.
    - **C:** Compaction summarizes prior context, which is harmful when switching to an unrelated task or recovering from poisoned dead ends regardless of `compact-2026-09-04` availability.
    - **D:** `cache_read_input_tokens > 0` means prompt caching is saving money, which is desirable rather than a reason to reset.
  - 💡 **When to Pick Which (Exam Hint):** Use `/clear` (fresh session) on task switches or poisoned context; use compaction (`compact-2026-09-04` or `/compact`) when continuing the same long-running task.

- **M28: D** — **Domain 6 · Prompt and Context Engineering (Multi-Chunk RAG Grounding)**
  - ✅ **Why Correct:** Grounding claims strictly in `<doc>` sources, citing each chunk's `id`, surfacing conflicts explicitly, and returning `"not found"` when no chunk supports the answer prevents silent synthesis hallucinations.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Guessing missing dates and silently picking the first chunk produces ungrounded hallucinations and hides conflicts.
    - **B:** Falling back to pretraining knowledge bypasses the retrieved RAG evidence completely.
    - **C:** Combining `citations={"enabled": True}` with `output_config={"format": ...}` in one call returns HTTP `400`.
  - 💡 **When to Pick Which (Exam Hint):** In multi-chunk RAG prompts, always require explicit `<doc id="...">` citations, conflict reporting, and `"not found"` fallback when evidence is absent.

- **M29: C** — **Domain 7 · Security and Safety (CI Secret Isolation for Untrusted Repos)**
  - ✅ **Why Correct:** Restricting CI credentials to minimal scoped tokens inside an isolated sandboxed container and running with `dontAsk` + strict `permissions.allow` and Enterprise/CI `permissions.deny` rules prevents untrusted PRs from exfiltrating secrets.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Running CI with `bypassPermissions` and AWS admin credentials lets a malicious `CLAUDE.md` or `.mcp.json` exfiltrate admin keys.
    - **B:** Auto-trusting `.mcp.json` in CI lets an untrusted PR connect Claude to an attacker-controlled MCP server.
    - **D:** Storing production secrets in `.claude/settings.local.json` places secrets inside the workspace where tools can read them.
  - 💡 **When to Pick Which (Exam Hint):** Never combine `bypassPermissions` or broad cloud credentials with untrusted PRs in CI; always use `dontAsk` + minimal scoped tokens + sandboxed containers.

- **M30: B, C** — **Domain 7 · Security and Safety (Proxy Isolation & Backend Tenant Auth)**
  - ✅ **Why Correct:** Routing all Anthropic API calls through a server-side proxy using workspace-scoped keys keeps credentials off clients (B), while enforcing tenant authorization and deterministic `PreToolUse` / backend validation on billing MCP calls prevents cross-tenant data leaks (C).
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Embedding `ANTHROPIC_API_KEY` in a React frontend exposes the key publicly to every browser user.
    - **D:** Giving every tenant an `sk-ant-admin-...` key grants organization-wide admin control to untrusted end users.
  - 💡 **When to Pick Which (Exam Hint):** Always enforce tenant isolation and authorization in backend/MCP code and `PreToolUse` hooks—never rely on prompt instructions to guard multi-tenant boundaries.

- **M31: A** — **Domain 7 · Security and Safety (Public Repo Key-Leak Response)**
  - ✅ **Why Correct:** Immediately revoking/rotating the leaked key in the Anthropic Console, auditing workspace usage logs for unauthorized spend, and moving secrets to a server-side secret manager with pre-commit scanning stops active abuse and prevents recurrence.
  - ❌ **Why Other Options Are Incorrect:**
    - **B:** Rewriting Git history does not invalidate a key already scraped from a public GitHub repo within seconds of push.
    - **C:** Lowering the rate limit while keeping the leaked key active still allows unauthorized callers to consume spend.
    - **D:** Renaming the environment variable does not revoke the exposed key value.
  - 💡 **When to Pick Which (Exam Hint):** Treat any public key commit as permanently compromised: revoke/rotate first, audit spend logs second, and add secret-manager + pre-commit scanning.

- **M32: D** — **Domain 8 · Tools and MCP (Date Format Disambiguation & `is_error`)**
  - ✅ **Why Correct:** Documenting the exact `YYYY-MM-DD` format and example in the parameter description, enforcing a strict schema/validation, and returning an `is_error=True` structured error showing the expected format fixes `"last week"` argument errors cleanly.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Removing `start_date` and guessing the range on the server silently returns metrics for the wrong dates.
    - **B:** Setting `tool_choice="none"` disables all tool calls instead of fixing date formatting.
    - **C:** Upgrading to `claude-opus-5-5` with `effort="high"` adds cost without fixing the missing `YYYY-MM-DD` schema format or `is_error=True` guidance.
  - 💡 **When to Pick Which (Exam Hint):** Pair concrete format examples in parameter descriptions with structured `is_error=True` recovery hints whenever Claude passes natural-language values instead of structured formats.

- **M33: B** — **Domain 8 · Tools and MCP (Enterprise Shared MCP Transport)**
  - ✅ **Why Correct:** MCP `2026-07-28` recommends Streamable HTTP (`MCPServer` / `streamable_http_client`) with OAuth 2.1 (`RFC 8707`/`9207`) and `Origin` header validation for shared remote enterprise MCP servers.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** Piping unauthenticated `stdio` over SSH tunnels does not scale cleanly or enforce OAuth 2.1 across 200 web/desktop users.
    - **C:** `FastMCP` / `streamablehttp_client` are legacy `1.x` names, and static passwords in URL query strings leak in logs.
    - **D:** Legacy SSE over unauthenticated HTTP with shared workspace keys violates MCP `2026-07-28` Streamable HTTP and OAuth 2.1 standards.
  - 💡 **When to Pick Which (Exam Hint):** Use `MCPServer` + `streamable_http_client` + OAuth 2.1 + `Origin` checks for shared remote servers; use `stdio` only for local single-user tools.

- **M34: C** — **Domain 8 · Tools and MCP (Stateful Multi-Client Capability Selection)**
  - ✅ **Why Correct:** Calling a live, stateful internal inventory database with per-user OAuth permissions across multiple client apps is the exact role of an **MCP Server** exposing read/write tools with OAuth 2.1 authentication.
  - ❌ **Why Other Options Are Incorrect:**
    - **A:** A `Rules` markdown file only provides static coding instructions and cannot execute stateful database calls.
    - **B:** A `SKILL.md` file with hardcoded SQL credentials is insecure and cannot act as a live per-user OAuth server.
    - **D:** A `PostToolUse` hook runs after a tool executes rather than serving as a shared multi-client database connector.
  - 💡 **When to Pick Which (Exam Hint):** Choose an **MCP Server** for shared, live external I/O with per-user auth; choose a **Skill** for pure procedural checklists; choose a **Hook** for deterministic harness-level gates.

- **M35: A** — **Domain 8 · Tools and MCP (Payload Shaping & Drill-Down)**
  - ✅ **Why Correct:** Shaping `list_deployments` on the server to return only summary fields (name, status, image tag, timestamp, error message) and offering an optional `get_deployment_detail(id)` tool for drill-down eliminates the 150-KB context blow-up.
  - ❌ **Why Other Options Are Incorrect:**
    - **B:** Increasing `output_config.effort` to `"max"` adds thinking tokens without shrinking the 150-KB YAML tool responses.
    - **C:** Adding `cache_control` to dynamic pod YAML lines is invalid and does not prevent context exhaustion.
    - **D:** Switching from `MCPServer` to `stdio` changes transport without reducing the 150-KB payload size.
  - 💡 **When to Pick Which (Exam Hint):** Shape list/search tool responses to minimal summary fields and provide a separate `get_*_detail(id)` tool whenever raw API objects exceed a few kilobytes.
