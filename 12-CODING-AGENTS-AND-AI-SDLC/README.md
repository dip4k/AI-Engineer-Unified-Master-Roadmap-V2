# M12 — Coding Agents & AI-Native SDLC

- **Module ID:** `M12`
- **Tier:** `Engineering`
- **Prerequisites:** `M05` ([Tools, API & MCP](../05-TOOLS-API-AND-MCP/README.md)), `M06` ([Agents & Orchestration](../06-AGENTS-AND-ORCHESTRATION/README.md)), `M07` ([Evaluation Engineering](../07-EVALUATION-ENGINEERING/README.md)), `M08` ([AI Security & Governance](../08-AI-SECURITY-AND-GOVERNANCE/README.md)) (see [Prerequisite Map](../00-LEARNING-GUIDE/Prerequisite-Map.md))
- **Canonical Ownership Scope:** Spec-driven AI SDLC, Claude Code settings precedence (`Managed -> CLI -> Local -> Project -> User`), 6 permission modes (`default`, `acceptEdits`, `plan`, `auto`, `dontAsk`, `bypassPermissions`), Hooks (`PreToolUse`, `PostToolUse`, `UserPromptSubmit`, `Stop`, `SubagentStop`, `PreCompact`; exit code `2` blocks and feeds `stderr`), `SKILL.md` progressive disclosure, Subagents, `--worktree` (`-w`), headless `-p`/`--print` (`--output-format json`/`stream-json`, `--allowedTools`, `--max-turns`), Experimental Agent Teams (`CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1`), and deterministic CI verification gates + quality-adjusted metrics (rework/defect rate, not LOC).
- **Default Stack:** Python 3.12+ (stdlib `unittest`, `dataclasses`, `enum`, `hashlib`, `json`, `re`, `importlib.util`; optional `anthropic>=2.14.0,<3`, `claude-agent-sdk`)
- **Source Ledger IDs:** `SRC-018`, `SRC-019`, `SRC-022`, `SRC-054`, `SRC-070`, `SRC-072`, `SRC-089`, `SRC-090`, `SRC-091`, `SRC-092`
- **Last Verified Date:** `2026-11-30`

---

## 1. Overview and motivation

### Why this matters
In our **Insurance Claims AI (`P6` Governed Coding-Agent & Spec-Driven CI Gate)**, engineering teams use coding agents across the **Software Development Life Cycle (SDLC)** to implement new claim-adjudication rules, patch **Static Application Security Testing (SAST)** vulnerabilities, and refactor payout guards. Without explicit governance boundaries around the coding agent and the **Continuous Integration / Continuous Deployment (CI/CD)** pipeline, teams hit four predictable production failures:

1. **Silent privilege escalation in shared repos:** A contributor commits `.claude/settings.json` attempting to force-start teammates into `bypassPermissions` or `auto`, or forgets that explicit `deny` rules must block destructive commands even when permissive modes are active.
2. **Broken or infinite-looping lifecycle hooks:** Teams use **lifecycle hooks**—automated scripts that run at key moments, such as `PreToolUse` (a checkpoint right before the agent runs a tool) or `Stop` (a checkpoint when the agent tries to finish its turn). Returning **exit code `2`** from a hook blocks the action and feeds the script's `stderr` error message back to the agent so it can self-correct. If a `Stop` hook returns exit `2` unconditionally without checking whether it already ran, it traps the agent in an infinite loop; conversely, returning exit code `1` fails to block a tool call unless `onFailure: "block"` is set.
3. **Context bloat and merge collisions across parallel agents:** Loading full runbooks eagerly at startup wastes context tokens instead of using `SKILL.md` progressive disclosure, and running parallel agents in a single working directory corrupts uncommitted files instead of isolating each task with `--worktree` (`-w`) and disjoint file ownership.
4. **Vanity metrics and agent-graded CI:** Measuring coding-agent success by raw Lines of Code (LOC) generated—or letting the coding agent declare its own **Pull Request (PR)** ready—hides rising rework rates, missing spec traceability, and unpatched SAST findings.

This module teaches you how to govern coding-agent fleets end to end—verified offline in [coding_fleet.py](./coding_fleet.py).

### Prerequisites
- **Completed `M05`, `M06`, `M07`, and `M08`:**
  - MCP protocol, `MCPServer`, and tool schemas -> [M05 Tools, API & MCP](../05-TOOLS-API-AND-MCP/README.md).
  - Bounded agent loops and the Claude Agent SDK -> [M06 Agents & Orchestration](../06-AGENTS-AND-ORCHESTRATION/README.md).
  - Offline/online eval harnesses and `Task`/`Trial`/`Grader` taxonomy -> [M07 Evaluation Engineering](../07-EVALUATION-ENGINEERING/README.md).
  - Threat modeling, OWASP LLM/Agentic Top 10, and Least Agency -> [M08 AI Security & Governance](../08-AI-SECURITY-AND-GOVERNANCE/README.md).
  - Multi-agent context isolation and WAL durability -> [M11 Advanced Agents & Durability](../11-ADVANCED-AGENTS-AND-DURABILITY/README.md).

With those prerequisites in place, the next section translates these governance risks into concrete engineering capabilities you will verify offline.

---

## 2. Learning objectives

By the end of this module, you can:
1. **Explain** Claude Code settings precedence (`Managed -> CLI -> Local -> Project -> User`), the 6 permission modes, `Shift+Tab` cycling, and why explicit `deny` rules override every mode.
2. **Compare** isolated `--worktree` subagents, `-p`/`--print` headless CI runs, and Experimental Agent Teams (`CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1`) under token-budget and coordination constraints.
3. **Implement** an offline-reproducible Python 3.12+ `P6` SDLC governor ([coding_fleet.py](./coding_fleet.py)) with `SettingsPrecedenceResolver`, `HookEvaluator`, `SkillRegistry`, `WorktreeFleetCoordinator`, and `DeterministicCIGate`.
4. **Evaluate** `SKILL.md` progressive-disclosure token savings at startup and quality-adjusted SDLC metrics (rework rate, escaped defect rate, review latency) rather than raw LOC.
5. **Troubleshoot** `SettingsPolicyError` escalation attempts, `Stop`/`SubagentStop` exit-2 infinite loops, `--include-partial-messages` without `--verbose`, and parallel worktree file-ownership collisions.
6. **Design & Justify** a spec-driven AI SDLC pipeline where deterministic CI gates (tests, lint, SAST, spec traceability) and tiered human sign-off sit outside the coding agent's runtime.

Before diving into configuration layers and hook exit codes, let's build an intuitive mental model for how a governed coding-agent fleet operates safely.

---

## 3. Plain-language mental model

Think of a governed coding-agent fleet like **an automated aircraft maintenance hangar with a flight-safety inspector**:

1. **Settings precedence is the hangar safety manual:** Corporate FAA/Managed rules sit at the top and cannot be overridden by a mechanic's clipboard (CLI flags) or a shared hangar binder (`.claude/settings.json`). Explicit "DO NOT TOUCH" red tags (`deny` rules) stay locked even in emergency override modes.
2. **Hooks are automated tool-crib interlocks:** Before a mechanic fires up a welding torch (`PreToolUse`), an interlock checks the area. Exit `0` unlocks the tool; exit `2` trips the breaker and prints the exact safety reason back to the mechanic (`stderr` feeds back to Claude).
3. **`SKILL.md` progressive disclosure is a labeled tool-chest index:** At shift start, the mechanic reads only a short 2-line label (`name` + `description`) for each specialized manual. The 5-page procedure is pulled off the shelf only when that specific repair is needed.
4. **`--worktree` (`-w`) is separate maintenance bays:** Two mechanics never weld on the same wing simultaneously. Each agent gets its own `.claude/worktrees/<name>/` bay and `worktree-<name>` branch with disjoint file ownership.
5. **Deterministic CI is the independent airworthiness inspector:** The mechanic who made the repair never signs off their own inspection. An isolated CI runner checks spec traceability, unit tests, lint, and SAST before a human lead signs off high-risk changes.

> **Where the analogy breaks:** Unlike physical mechanics who stop immediately when a supervisor says "wait," a `Stop` or `SubagentStop` hook returning exit `2` forces the coding agent to continue another turn—so an unconditional exit `2` without checking `stop_hook_active` creates an infinite billing loop.

Now let's examine the exact precedence rules, permission state transitions, hook contracts, and CI gates that enforce these boundaries in code.

---

## 4. Concepts and mechanics

### 4.1 Settings Precedence & the 6 Permission Modes
Claude Code merges configuration across five layers from highest to lowest authority:

```text
1. Managed / Enterprise   (highest — cannot be overridden, even by CLI flags)
2. Command-Line Interface (CLI) flags  (single-session overrides)
3. Project-local          (.claude/settings.local.json — gitignored personal overrides)
4. Shared project         (.claude/settings.json — committed; CANNOT force auto or bypassPermissions)
5. User                   (~/.claude/settings.json — lowest)
```

Here is a worked settings-precedence trace showing how conflicting layers resolve when `Managed` and `CLI` policies meet a shared repo configuration:

| Precedence Layer | Mode Requested | `allow` / `deny` Rules | Resolution Outcome |
|---|---|---|---|
| `1. Managed` | `dontAsk` | `deny: ["Bash(rm -rf*)"]` | **Wins `effective_mode` (`dontAsk`)**; `deny` locked |
| `2. CLI flags` | `--permission-mode plan` | `allow: ["Bash(rm -rf*)"]` | Overridden by `Managed`; `deny` still blocks |
| `3. Local` | `acceptEdits` | `allow: ["Edit(claims/*)"]` | Merged `allow`; mode overridden by higher layers |
| `4. Shared Project` | `bypassPermissions` (invalid) | `allow: ["Read(*)"]` | **Rejected** (`SettingsPolicyError` if forced) |
| `5. User` | `default` | `allow: ["Grep(*)"]` | Lowest authority; provides baseline defaults |

- **How `AGENTS.md` / `CLAUDE.md` interact with `.claude/settings.json`:** Repo-level instruction files (`AGENTS.md` and `CLAUDE.md`) supply **advisory behavioral guidance** (coding conventions, test commands, and module boundaries) inside the model's prompt context. By contrast, `.claude/settings.json` and higher-precedence `Managed` / `CLI` policies supply **deterministic permission enforcement** (`allow` / `deny` rules and permission modes) outside the model. Because prompt instructions can be forgotten or overridden under context pressure, never rely on `AGENTS.md`/`CLAUDE.md` for security boundaries—pair them with hard `deny` rules and `PreToolUse` hooks.
- **Explicit `deny` rule invariant:** `deny` rules accumulate across layers and **override `allow` rules and all 6 permission modes**, including `bypassPermissions`.
- **The 6 Permission Modes:**
  1. `default` — Manual confirmation for edits and commands.
  2. `acceptEdits` — Auto-accepts file edits; still prompts for shell commands outside `allow`.
  3. `plan` — Read-only analysis and planning; blocks file edits and mutating commands.
  4. `auto` — Background classifier evaluates safety of actions automatically.
  5. `dontAsk` — Auto-denies any interactive prompt not pre-authorized in `allow` rules (designed for headless CI).
  6. `bypassPermissions` — Skips interactive permission prompts (safe **only** inside isolated ephemeral sandboxes; explicit `deny` rules still block).
- **`Shift+Tab` interactive cycling:** Cycles `default -> acceptEdits -> plan -> auto` and wraps back to `default`. It intentionally **excludes** `dontAsk` and `bypassPermissions`.

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
---
stateDiagram-v2
  [*] --> default
  default --> acceptEdits: "Shift+Tab"
  acceptEdits --> plan: "Shift+Tab"
  plan --> auto: "Shift+Tab"
  auto --> default: "Shift+Tab (wraps)"
```

### 4.2 Lifecycle Hooks & Exit Code `2`
Hooks execute deterministic shell commands or scripts at six key lifecycle points:
- **`UserPromptSubmit`:** Validates or enriches the user prompt before the model sees it.
- **`PreToolUse`:** Runs before a tool executes; ideal for blocking edits to `.env` or production configs.
- **`PostToolUse`:** Runs after a tool succeeds; ideal for auto-formatting or lightweight checks.
- **`Stop` / `SubagentStop`:** Runs when the main agent or a subagent attempts to finish its turn.
- **`PreCompact`:** Runs before context compaction; can block premature compaction.

**Exit-code contract:**
- **Exit `0`:** Normal flow continues (`ALLOW`).
- **Exit `2`:** Universal blocking/feedback signal. `stderr` is fed directly back to Claude so it can self-correct (`PreToolUse` blocks the tool; `Stop`/`SubagentStop` blocks stopping; `PreCompact` blocks compaction).
- **Other non-zero exit codes (e.g., `1`):** Treated as non-blocking warnings unless `onFailure: "block"` (in Claude Code hook config) or `on_failure="block"` (in the Claude Agent SDK) is explicitly set.
- **`Stop` / `SubagentStop` loop guard:** Always inspect `stop_hook_active` (or track consecutive stop blocks) and exit `0` once the guard triggers so a failing test suite cannot trap the agent in an infinite `Stop` loop.

```mermaid
---
config:
  fontFamily: "Arial, sans-serif"
---
sequenceDiagram
  participant Agent as "Coding Agent"
  participant Pre as "PreToolUse Hook"
  participant Stop as "Stop Hook"
  Agent->>Pre: "Propose Edit(.env.prod)"
  Pre-->>Agent: "Exit 2 + stderr<br/>(Blocked: .env.prod protected)"
  Note over Agent: Self-corrects without<br/>mutating .env.prod
  Agent->>Stop: Attempt to end turn
  Stop-->>Agent: "Exit 2 + stderr<br/>(Run unittest before stopping)"
  Agent->>Stop: "Retry stop with<br/>stop_hook_active=true"
  Stop-->>Agent: "Exit 0<br/>(Loop guard releases turn)"
```

### 4.3 `SKILL.md` Progressive Disclosure
Skills package repeatable engineering workflows as `SKILL.md` files:
- **Startup phase:** Claude Code reads **only** the YAML frontmatter (`name`, `description`, and optional fields such as `allowed-tools`). This keeps startup context lean across dozens of skills.
- **On-demand phase:** Only when a task matches a skill's `description` (or is explicitly invoked) does the runtime load the full Markdown body and supporting scripts into context.

### 4.4 Subagents, `--worktree` (`-w`), Headless `-p`, and Experimental Agent Teams
- **`--worktree` (`-w`):** Creates an isolated git worktree at `.claude/worktrees/<name>/` on branch `worktree-<name>`. Parallel coding agents assigned disjoint `owned_files` never clobber each other's working tree.
- **Headless CI (`-p` / `--print`):** Runs non-interactively in CI/CD pipelines. Key flags: `--output-format json` or `stream-json` (pairing `--include-partial-messages` with `--output-format stream-json` requires `--verbose`), `--allowedTools` (least-privilege tool allowlist), and `--max-turns` (bounded cost/loop cap).
- **Experimental Agent Teams (`CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1`):** Spawns a team lead plus independent teammates with a shared task list and direct peer-to-peer messaging. Because each teammate maintains its own full session, token cost is substantially higher than a single-agent session or focused subagent—use it only when peer negotiation and a shared task list are genuinely required.
- **Execution Sandboxing for Autonomous Runs:** Whenever a coding agent runs untrusted code or uses permissive modes like `bypassPermissions` in CI, isolate the execution environment at the OS or VM boundary (see [M08 AI Security & Governance](../08-AI-SECURITY-AND-GOVERNANCE/README.md) for full threat modeling):
  - **Firecracker KVM microVMs:** Hardware-virtualized isolation with a minimal kernel surface for multi-tenant untrusted code execution.
  - **gVisor (`runsc`):** Userspace kernel intercepting container syscalls for stronger container isolation in Kubernetes.
  - **Kubernetes Agent Sandbox CRDs (`kubernetes-sigs/agent-sandbox`):** Declarative `Sandbox`, `SandboxWarmPool`, and `runtimeClassName` resources for managing warm isolated agent pods at scale.
  - **Anthropic Sandbox Runtime (`srt`):** Lightweight OS-level sandboxing using Linux namespaces, `seccomp`, and filesystem/domain allowlists for local or single-host coding agents.

### 4.5 Spec-Driven AI SDLC & Deterministic CI Gates
A production AI SDLC separates **probabilistic code generation** from **deterministic verification**:
1. **Spec traceability:** Every PR links to `specs/*.md` requirement IDs, and every spec ID maps to automated tests.
2. **Independent CI gate:** Unit/integration tests, linters, and SAST scanners run in an isolated CI container outside the coding agent's runtime.
3. **Tiered risk-based human sign-off:** Low-risk changes with green CI can fast-track; changes touching high-risk paths (`payout/`, `auth/`, `.claude/`, `ledger/`) or wide blast radii (`> 10` files) require human approval.
4. **Quality-adjusted metrics:** Track **first-pass CI pass rate**, **rework rate**, **escaped defect rate**, and **median review latency**—never raw LOC, which rewards verbose, brittle agent output.

With these governance mechanisms defined, let's see how they compose into a testable Python 3.12+ control plane.

---

## 5. Engineering patterns and implementation

### Recommended Python 3.12+ patterns
1. **Precedence & Policy Guard (`SettingsPrecedenceResolver.resolve`):** Sort layers strictly (`Managed > CLI > Local > Project > User`), reject shared `.claude/settings.json` attempts to force `auto` or `bypassPermissions`, and evaluate explicit `deny` rules before any mode-based `allow`.
2. **Loop-Safe Hook Evaluation (`HookEvaluator.evaluate`):** Treat exit `2` as `BLOCK` with `stderr` feedback, non-zero != 2 as `WARN_NON_BLOCKING` unless `on_failure="block"`, and release `Stop`/`SubagentStop` when `stop_hook_active=True` or `max_consecutive_stop_blocks` is reached.
3. **Progressive-Disclosure Registry (`SkillRegistry`):** Parse only `name`, `description`, and `allowed-tools` at startup; defer body loading until `activate_skill(name)`.
4. **Disjoint Worktree Ownership (`WorktreeFleetCoordinator.register_task`):** Fail fast with `WorktreeOwnershipError` if two parallel `--worktree` tasks claim overlapping files.
5. **External CI Gate (`DeterministicCIGate.evaluate`):** Compute a deterministic artifact digest, verify spec-to-test traceability + `0` lint/SAST findings, and enforce `requires_human_signoff` on high-risk prefixes.

### Worked example
The complete offline-reproducible `P6` engine lives in [coding_fleet.py](./coding_fleet.py) and its 12-test `unittest` suite lives in [tests/test_coding_fleet.py](./tests/test_coding_fleet.py).

Run the report and unit tests:
```powershell
python 12-CODING-AGENTS-AND-AI-SDLC/coding_fleet.py
python -m unittest discover -s 12-CODING-AGENTS-AND-AI-SDLC/tests -v
```

Exact expected output from `coding_fleet.py` (with `anthropic` installed and `claude_agent_sdk` absent):
```json
{
  "optional_sdks": {
    "anthropic": true,
    "claude_agent_sdk": false
  },
  "project_escalation_blocked": true,
  "effective_mode": "dontAsk",
  "mode_source": "cli",
  "deny_overrides_allow_permitted": false,
  "pre_tool_exit2_blocked": true,
  "stop_first_exit2_decision": "BLOCK",
  "stop_loop_guard_decision": "LOOP_GUARD_RELEASED",
  "skill_startup_savings_ratio": 0.7526,
  "worktree_conflict_caught": true,
  "ci_gate_passed": true,
  "ci_gate_requires_human_signoff": true,
  "quality_rework_rate": 0.12,
  "quality_escaped_defect_rate": 0.02
}
```

**What this output proves:** Shared `.claude/settings.json` escalation is rejected while `CLI` `dontAsk` wins over lower layers, explicit `deny` overrides `allow`, `PreToolUse` exit `2` blocks unsafe edits, `Stop` releases after the loop guard trips, `SKILL.md` frontmatter saves `75.26%` of startup context, and `DeterministicCIGate` requires human sign-off on high-risk paths.

Now that you have verified the governance primitives locally, let's compare when to choose a single session, `--worktree` subagents, headless CI, or Experimental Agent Teams.

---

## 6. Alternatives and trade-offs

### Decision guide

| Option | Best When | Avoid When | Cost & Latency | Reliability & Complexity | Security & Ops Impact |
|---|---|---|---|---|---|
| **Single Claude Code Session** | Sequential edits in one module sharing full context | Parallel independent features touching separate services | Lowest token cost; single context window | Low complexity; no merge coordination | Standard `default`/`acceptEdits` + `PreToolUse` hooks |
| **Isolated `--worktree` Subagents** | Parallel independent specs (`SPEC-CLM-001`, `SPEC-CLM-002`) with disjoint files | Tightly coupled changes to the same file | `N` subagent runs; lower per-agent context rot | Medium complexity; requires disjoint ownership + merge | Narrow `--allowedTools` per worktree |
| **Headless `-p` CI Runner (`dontAsk`)** | Automated PR triage, SAST patching, and spec checks in CI | Exploratory design requiring interactive human steering | Bounded by `--max-turns`; predictable CI billing | High determinism when paired with `--output-format json` | Auto-denies unapproved tools; runs in ephemeral CI container |
| **Experimental Agent Teams (`CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1`)** | Complex cross-layer work needing peer messaging and shared task list | Routine CRUD/bugfix tasks or tight token budgets | **Highest token cost** (multiple full sessions) | Experimental; higher coordination overhead | Enforce Managed `deny` rules and `DeterministicCIGate` |

Selecting the right agent topology only works when paired with guards against the four operational failures below.

---

## 7. Production and failure modes

### Production concerns & failure scenarios

1. **Infinite `Stop` Hook Loop Burning Token Quota**
   - **Symptom:** A coding agent never terminates after finishing edits and exhausts `--max-turns` or session budget.
   - **Evidence:** `HookEvaluator` logs repeated `HookDecision.BLOCK` on `HookEvent.STOP` with `exit_code=2` and identical `stderr` (`"Run unittest before stopping."`).
   - **Root cause:** The `Stop` hook script unconditionally returns exit `2` whenever any test fails or without checking `stop_hook_active`.
   - **Immediate remediation & permanent fix:** Check `stop_hook_active` (and cap `max_consecutive_stop_blocks`) in the hook script / `HookEvaluator`, returning exit `0` when the loop guard trips.
   - **Regression test & monitoring:** `test_stop_hook_infinite_loop_guard`; alert on `stop_hook_blocks_per_session > 2`.

2. **Shared Project Settings Privilege Escalation**
   - **Symptom:** A PR modifies `.claude/settings.json` to set `permission_mode="bypassPermissions"`, attempting to disable prompts for all developers.
   - **Evidence:** `SettingsPrecedenceResolver.resolve()` raises `SettingsPolicyError: Shared project .claude/settings.json cannot force-start into 'bypassPermissions'.`
   - **Root cause:** Repo-committed `.claude/settings.json` was trusted as an enforcement boundary instead of enforcing Managed/CLI policy guards.
   - **Immediate remediation & permanent fix:** Reject `auto` and `bypassPermissions` in shared project settings, enforce Managed `deny` rules, and gate `.claude/` edits with `requires_human_signoff=True`.
   - **Regression test & monitoring:** `test_project_cannot_force_auto_or_bypass`; alert on any PR modifying `.claude/`.

3. **Stream-JSON CI Pipeline Failure (`--include-partial-messages`)**
   - **Symptom:** Headless CI job `claude -p ... --output-format stream-json --include-partial-messages` exits immediately with CLI argument validation error.
   - **Evidence:** `HeadlessRunConfig.validate()` raises `ValueError: --include-partial-messages requires --output-format stream-json paired with --verbose.`
   - **Root cause:** CI script enabled partial streaming without passing `--verbose`.
   - **Immediate remediation & permanent fix:** Always pair `--output-format stream-json --include-partial-messages` with `--verbose`, and validate `HeadlessRunConfig` in CI wrapper tests.
   - **Regression test & monitoring:** `test_headless_stream_json_requires_verbose_for_partials`.

4. **Parallel Worktree Merge Collisions**
   - **Symptom:** Two `--worktree` agents both edit `payout/disburse.py`, causing silent overwrites or merge conflicts when branches land.
   - **Evidence:** `WorktreeFleetCoordinator.register_task()` raises `WorktreeOwnershipError: File ownership conflict between 'payout-guard' and 'fraud-overlap': ['payout/disburse.py']`.
   - **Root cause:** Parallel tasks were dispatched without disjoint `owned_files` contracts.
   - **Immediate remediation & permanent fix:** Enforce disjoint `owned_files` per `WorktreeTask` before dispatch and serialize tasks that share files.
   - **Regression test & monitoring:** `test_worktree_disjoint_ownership_and_conflict`.

### Common mistakes
- **Using exit code `1` expecting a `PreToolUse` hook to block:** Only exit `2` blocks by default; exit `1` is non-blocking unless `onFailure: "block"` / `on_failure="block"` is set (`SRC-018`, `SRC-019`).
- **Evaluating coding-agent Return on Investment (ROI) by raw LOC:** High LOC often correlates with duplicated logic and higher rework; measure `rework_rate` and `escaped_defect_rate` instead.
- **Letting the coding agent self-certify its own PR:** Always run tests, lint, and SAST in an isolated `DeterministicCIGate` outside the agent's runtime.

The next section pins the exact current capabilities and compares Claude Code CLI, the Claude Agent SDK, GitHub Actions, AWS CodeBuild, Google Cloud Build, and Microsoft Foundry / Azure DevOps.

---

## 8. Claude ecosystem and current platform specifics

- **Verification Status & Date:** Verified `2026-11-30`.
  - **Claude Code (`GA`, `SRC-019`):** Supports 5-tier settings precedence (`Managed > CLI > Local > Project > User`), 6 permission modes, `Shift+Tab` interactive cycling (`default -> acceptEdits -> plan -> auto`), lifecycle hooks with exit-code-2 blocking, `SKILL.md` progressive disclosure, `--worktree` (`-w`), and `-p` headless mode (`json`/`stream-json`, `--allowedTools`, `--max-turns`).
  - **Experimental Agent Teams (`Experimental`, `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1`, `SRC-019`):** Team lead + teammates with shared task list and direct messaging; higher token cost than single-agent sessions.
  - **Claude Agent SDK (`claude-agent-sdk` `0.2.x`, `GA`, `SRC-018`):** Supports programmatic `PreToolUse`/`PostToolUse` hooks with `on_failure="block"` and headless `query()` / `ClaudeSDKClient` loops ([M06](../06-AGENTS-AND-ORCHESTRATION/README.md)).

### Coding-Agent & Cloud/CI Parity Matrix

| Capability | Claude Code CLI (`GA`) | Claude Agent SDK (`0.2.x` `GA`) | GitHub Actions (`-p` Headless) | Amazon Bedrock / AWS CodeBuild | Google Vertex AI / Cloud Build | Microsoft Foundry / Azure DevOps |
|---|---|---|---|---|---|---|
| **Settings / Policy Authority** | `Managed > CLI > Local > Project > User` | Code-defined `ClaudeAgentOptions` + `allowed_tools` | CLI flags + org Managed policy | IAM roles + Bedrock Guardrails + CodeBuild spec | VPC Service Controls + IAM + Cloud Build triggers | Entra ID Role-Based Access Control (RBAC) + Foundry policy + pipeline YAML |
| **Permission & Blocking Hooks** | 6 modes; Hooks exit `2` blocks + `stderr` | Python hook callbacks (`on_failure="block"`) | `dontAsk` + `--allowedTools` + `--max-turns` | IAM least-privilege + pre-build script gates | Service account scopes + build step exit codes | Pipeline approval gates + service connection scopes |
| **Workspace Isolation** | `--worktree` (`-w`, `.claude/worktrees/<name>/`) | Explicit `cwd` / sandboxed container | Ephemeral runner checkout per job | Ephemeral CodeBuild container | Ephemeral Cloud Build workspace | Ephemeral Azure Pipelines agent |
| **Streaming / CI Output** | `-p --output-format json` / `stream-json` (`--verbose`) | Async `query()` / `receive_response()` | JSON artifact parsed by workflow step | CloudWatch Logs + S3 build artifacts | Cloud Logging + Artifact Registry | Azure Pipelines logs + Static Analysis Results Interchange Format (SARIF)/JUnit artifacts |
| **Multi-Agent Coordination** | Subagents + Experimental Agent Teams | Programmatic subagent orchestration | Matrix jobs per disjoint spec/worktree | Step Functions / parallel CodeBuild | Parallel Cloud Build steps | Parallel pipeline jobs |

---

## 9. Hands-on exercises

### 9.1 Beginner warm-up
- **Setup & Goal:** Run `python 12-CODING-AGENTS-AND-AI-SDLC/coding_fleet.py` and inspect the JSON output for settings precedence, hook exit-2 blocking, `SKILL.md` savings, worktree conflict detection, and CI gate metrics.
- **Acceptance criteria & expected output:** CLI prints the exact JSON structure shown in Section 5, and `python -m unittest discover -s 12-CODING-AGENTS-AND-AI-SDLC/tests -v` passes all 12 tests.

### 9.2 Core implementation exercise
- **Setup & Goal:** Extend `SettingsPrecedenceResolver` in `coding_fleet.py` to support a `merge_audit_trail()` method that records which `SettingsLayer` supplied the winning `effective_mode` and each `deny` rule, and add `ask_rules` handling in `is_tool_permitted()` for `default` mode.
- **Acceptance criteria, test instructions & solution rubric:**
  - **Pass:** All 12 existing tests + `>= 2` new tests pass via `python -m unittest discover -s 12-CODING-AGENTS-AND-AI-SDLC/tests -v`.
  - **Fail:** `deny` rules fail to override `allow` or `bypassPermissions`.

### 9.3 Debugging or failure exercise
- **Broken artifact / failure symptom:** A CI script invokes `HeadlessRunConfig(prompt="Audit PR", output_format="stream-json", include_partial_messages=True, verbose=False)` and a `Stop` hook returns `exit_code=2` unconditionally without setting `stop_hook_active=True`.
- **Diagnosis & fix rubric:** Write a `unittest` reproducing both failures (`ValueError` on `HeadlessRunConfig.validate()` and `HookEvaluator` hitting `LOOP_GUARD_RELEASED`), then fix the config (`verbose=True`) and hook guard.

### 9.4 Architecture decision exercise
- **Constraints & SLA:** Design the `P6` AI SDLC pipeline for an insurance engineering org with `40` developers shipping `120` PRs/week across `claims/`, `payout/`, and `auth/`: (1) zero unreviewed edits to `payout/` or `auth/`, (2) parallel feature work without branch/file collisions, and (3) measurable reduction in escaped defects.
- **Required ADR / trade-off rubric:** Write a 1-page ADR justifying: (a) Managed + CLI `dontAsk` settings precedence, (b) `--worktree` subagents vs. Experimental Agent Teams (`CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1`), (c) `DeterministicCIGate` outside the agent runtime, and (d) tracking `rework_rate` and `escaped_defect_rate` instead of LOC.

### 9.5 Stretch challenge
- **Extended production constraint:** Extend `WorktreeFleetCoordinator` to support glob-based `owned_globs` (e.g., `claims/*.py`) using stdlib `fnmatch` / `PurePosixPath.match` and detect overlapping glob patterns before spawning parallel `--worktree` agents.
- **Validation criteria:** Add `>= 2` unit tests proving glob overlap detection catches conflicts and `unittest` passes with 0 failures.

### Completion gate
Verify all 7 criteria before marking `M12` complete:
1. Explain Claude Code settings precedence, 6 permission modes, Hook exit `2` semantics, `SKILL.md` progressive disclosure, `--worktree`, `-p` headless flags, and Experimental Agent Teams.
2. Implement `coding_fleet.py` in Python 3.12+ with `SettingsPrecedenceResolver`, `HookEvaluator`, `SkillRegistry`, `WorktreeFleetCoordinator`, and `DeterministicCIGate`.
3. Pass all `unittest` cases (`python -m unittest discover -s 12-CODING-AGENTS-AND-AI-SDLC/tests -v`).
4. Diagnose `.claude/settings.json` privilege escalation, `Stop` exit-2 infinite loops, `stream-json` `--verbose` errors, and worktree ownership collisions.
5. Complete the Exercise 9.4 ADR with explicit cost, isolation, and quality-metric trade-offs.
6. Pass Section 12 closed-book Q&A and all 3 scenarios.
7. Integrate the `P6` Governed Coding-Agent & Spec-Driven CI Gate into your `P6` deliverable.

---

## 10. Certification lens

### Developer certification lens (`CCDV-F` / `CCDV-P`)
- **Settings & Permissions (`SRC-019`):** Know exact precedence (`Managed > CLI > Local > Project > User`), that `.claude/settings.json` cannot force `auto` or `bypassPermissions`, that `Shift+Tab` cycles `default -> acceptEdits -> plan -> auto`, and that explicit `deny` overrides all modes.
- **Hooks & Headless CI (`SRC-018`, `SRC-019`):** Exit `0` continues; exit `2` blocks and feeds `stderr` to Claude; other non-zero codes warn unless `onFailure: "block"` / `on_failure="block"` is set; guard `Stop`/`SubagentStop` with `stop_hook_active`; pair `--output-format stream-json --include-partial-messages` with `--verbose`.
- **Skills & Worktrees (`SRC-019`):** Frontmatter (`name`, `description`) loads at startup; body loads on demand; `--worktree` (`-w`) isolates `.claude/worktrees/<name>/` on `worktree-<name>`.

### Architect certification lens (`CCAR-P`)
- **Governance & Blast Radius (`SRC-019`, `SRC-054`):** Enforce Managed policies and explicit `deny` rules above repo-level settings; isolate deterministic CI verification (tests, lint, SAST, spec traceability) outside the coding agent's runtime; require human sign-off on high-risk paths (`payout/`, `auth/`, `.claude/`).
- **Topology & Economics (`SRC-019`, `SRC-022`):** Reserve Experimental Agent Teams (`CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1`) for tasks needing peer negotiation + shared task lists; measure engineering impact via rework rate, escaped defects, and review latency—never raw LOC.

---

## 11. Summary and refresher

- **Key takeaways:**
  - **Settings Precedence (`SRC-019`):** `Managed > CLI > Local > Project > User`. Managed cannot be overridden; `.claude/settings.json` cannot force `auto` or `bypassPermissions`; explicit `deny` overrides every mode.
  - **Hooks (`SRC-018`, `SRC-019`):** Exit `0` allows; exit `2` blocks and feeds `stderr` back to Claude; other non-zero codes warn unless `on_failure="block"`. Always guard `Stop`/`SubagentStop` against infinite exit-2 loops.
  - **Progressive Disclosure & Isolation (`SRC-019`):** `SKILL.md` loads only YAML frontmatter at startup. `--worktree` (`-w`) isolates parallel agents in `.claude/worktrees/<name>/`. Headless `-p` uses `dontAsk`, `--allowedTools`, `--max-turns`, and `--output-format json|stream-json`.
  - **Spec-Driven CI & Quality Metrics (`SRC-022`):** Verify spec traceability, tests, lint, and SAST outside the agent's runtime, and track rework/escaped-defect rates rather than LOC.
- **Rules of thumb & decision checklist:**
  - [ ] Are explicit `deny` rules defined at Managed/CLI layers for destructive commands and secrets?
  - [ ] Do `Stop` / `SubagentStop` hooks check `stop_hook_active` before returning exit `2`?
  - [ ] Do parallel `--worktree` agents have disjoint `owned_files` contracts?
  - [ ] Does an isolated `DeterministicCIGate` verify spec traceability, tests, lint, and SAST before human sign-off?
- **Common traps:** Assuming exit `1` blocks a `PreToolUse` hook; forgetting `--verbose` with `--output-format stream-json --include-partial-messages`; spawning Experimental Agent Teams for simple sequential tasks.

### Resources
1. **Claude Code Official Documentation** — Anthropic (`T1`, Checked `2026-11-30`): https://code.claude.com/docs/en/ — Settings precedence, 6 permission modes, Hooks exit-code-2, `SKILL.md`, `--worktree`, `-p` headless, Experimental Agent Teams (`SRC-019`).
2. **Claude Agent SDK (Python)** — Anthropic (`T1`, Checked `2026-11-30`): https://github.com/anthropics/claude-agent-sdk-python — `claude-agent-sdk` `0.2.x`, `on_failure="block"` hooks (`SRC-018`).
3. **Demystifying Evals for AI Agents** — Anthropic (`T1`, Checked `2026-11-30`): https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents — Agent evaluation taxonomy and deterministic grading (`SRC-022`).
4. **OWASP Top 10 for LLM Applications (2026 Ed.)** — OWASP GenAI Security Project (`T1`, Checked `2026-11-30`): https://genai.owasp.org/llm-top-10/ — `LLM03:2026` Excessive Agency, `LLM06:2026` Unbounded Consumption (`SRC-054`).
5. **Anthropic Engineering & OpenAI Cookbook** — Anthropic / OpenAI (`T1`, Checked `2026-11-30`): https://anthropic.com/engineering & https://developers.openai.com/cookbook — Production agentic engineering patterns (`SRC-070`, `SRC-072`).
6. **Agent Execution Sandboxing (Firecracker, gVisor, Kubernetes Agent Sandbox, `srt`)** — AWS / Google / Kubernetes SIG Apps / Anthropic (`T1`, Checked `2026-12-01`): https://firecracker-microvm.github.io/ & https://gvisor.dev/docs/architecture/ & https://github.com/kubernetes-sigs/agent-sandbox & https://github.com/anthropic-experimental/sandbox-runtime — MicroVM, userspace kernel, Kubernetes CRD, and namespace/seccomp isolation (`SRC-089`, `SRC-090`, `SRC-091`, `SRC-092`).

---

## 12. Knowledge check and Q&A

### Questions

**Q1 (Settings Precedence — Objective 1):** A team commits `.claude/settings.json` with `permission_mode="bypassPermissions"`, while a developer passes `--permission-mode plan` on the CLI and corporate IT enforces `Managed` `dontAsk`. Which mode takes effect (`SRC-019`)?
- A) `bypassPermissions` because it is in the shared repository
- B) `plan` because CLI flags override everything
- C) `dontAsk` because `Managed` is the highest precedence layer and cannot be overridden even by CLI flags
- D) `default` because conflicting layers cancel out

**Q2 (Explicit `deny` Invariant — Objective 1 & 5):** A sandboxed CI runner starts Claude Code in `bypassPermissions` mode, and `Managed` settings define `deny_rules=("Bash(rm -rf*)",)`. What happens when the agent attempts `Bash(rm -rf /)` (`SRC-019`)?
- A) It executes because `bypassPermissions` skips all checks
- B) It is blocked because explicit `deny` rules override all permission modes
- C) It prompts the user interactively
- D) It downgrades the session to `plan` mode

**Q3 (`Shift+Tab` Permission Cycling — Objective 1):** Which permission modes are included when pressing `Shift+Tab` in an interactive Claude Code session (`SRC-019`)?
- A) `default -> acceptEdits -> plan -> auto` (excluding `dontAsk` and `bypassPermissions`)
- B) `default -> dontAsk -> bypassPermissions`
- C) `plan -> bypassPermissions -> auto`
- D) All 6 modes in alphabetical order

**Q4 (Hook Exit Codes — Objective 1 & 5):** A `PreToolUse` hook script detects an edit to `.env.prod` and exits with code `1` (without `onFailure: "block"`). What happens (`SRC-019`)?
- A) The tool call is blocked and `stderr` is fed back to Claude
- B) The hook produces a non-blocking warning and the tool call proceeds; exit `2` (or `onFailure: "block"`) is required to block
- C) Claude Code terminates the entire session immediately
- D) The file is silently deleted

**Q5 (`Stop` Hook Infinite Loop — Objective 5):** Why can an unconditional `exit 2` inside a `Stop` or `SubagentStop` hook cause an infinite loop (`SRC-019`)?
- A) Exit `2` deletes the git worktree
- B) Exit `2` blocks the agent from stopping and feeds `stderr` back into another turn; without checking `stop_hook_active`, the agent keeps retrying forever
- C) Exit `2` switches the mode to `bypassPermissions`
- D) Exit `2` clears `SKILL.md` frontmatter

**Q6 (`SKILL.md` Progressive Disclosure — Objective 4):** What is loaded into Claude Code's context at session startup for registered `SKILL.md` files (`SRC-019`)?
- A) Every `SKILL.md` body and all helper scripts in full
- B) Only the YAML frontmatter (`name` and `description`), deferring the body until the skill is invoked
- C) Only the filenames without descriptions
- D) Nothing is loaded until the user types `/help`

**Q7 (Headless `-p` Streaming — Objective 2 & 5):** Which flag combination is required when running `claude -p` with `--output-format stream-json --include-partial-messages` (`SRC-019`)?
- A) `--verbose` must also be supplied
- B) `--permission-mode plan` must be supplied
- C) `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1` must be set
- D) `--worktree` must be disabled

**Q8 (`--worktree` Isolation — Objective 2 & 3):** When you launch a parallel agent with `claude --worktree payout-guard`, where does it operate (`SRC-019`)?
- A) Directly on `main` in the repository root
- B) In `.claude/worktrees/payout-guard/` on branch `worktree-payout-guard`
- C) In `~/.claude/settings.json`
- D) Inside an in-memory SQLite database

**Q9 (Experimental Agent Teams — Objective 2 & 6):** When is `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1` justified over a single session or isolated `--worktree` subagents (`SRC-019`)?
- A) For every single-file typo fix
- B) Only when teammates genuinely need direct peer messaging and a shared task list, and the team has token-budget headroom for multiple full sessions
- C) Whenever `--max-turns` is set to `1`
- D) To bypass `DeterministicCIGate` checks

**Q10 (AI SDLC Quality Metrics — Objective 4 & 6):** Which metric set best evaluates a coding-agent fleet in production (`SRC-022`)?
- A) Raw Lines of Code (LOC) generated per day
- B) First-pass CI pass rate, rework rate, escaped defect rate, and median review latency
- C) Number of `SKILL.md` files committed regardless of usage
- D) Total `bypassPermissions` invocations per week

### Scenario practice

**Scenario 1 (Easy — Shared Project Escalation & Hook Exit Code):**
A developer opens a PR adding `"permission_mode": "bypassPermissions"` to `.claude/settings.json` and adds a `PreToolUse` hook that exits with code `1` when `.env.prod` is modified. Explain both policy bugs and how `SettingsPrecedenceResolver` and `HookEvaluator` fix them.

**Scenario 2 (Medium — Parallel `--worktree` Collision & `Stop` Loop):**
Two parallel `--worktree` agents (`payout-guard` and `fraud-overlap`) both modify `payout/disburse.py`, while a `Stop` hook exits `2` on every turn because a flaky integration test fails. Diagnose both failures using `WorktreeFleetCoordinator` and `HookEvaluator`, and show the exact fixes.

**Scenario 3 (Hard — End-to-End `P6` Insurance Claims AI SDLC):**
Design the `P6` coding-agent and CI governance architecture for an insurer shipping `SPEC-CLM-001` (coverage rules) and `SPEC-CLM-002` (payout guard in `payout/disburse.py`) in parallel. Specify: (1) Managed/CLI settings & `deny` rules, (2) `SKILL.md` progressive disclosure, (3) `--worktree` vs. Agent Teams choice, (4) `-p` headless CI flags, and (5) `DeterministicCIGate` checks + human sign-off + quality metrics.

---

### Answer key & distractor rationales

- **Q1: C.**
  - *Key evidence:* Claude Code settings precedence is `Managed > CLI > Local > Project > User`, and `Managed` cannot be overridden even by CLI flags (`SRC-019`).
  - *Distractors:* A fails (project settings are 4th and cannot force `bypassPermissions`); B fails (CLI is below Managed); D fails (precedence is strict, not averaged).
  - *Principle:* Enterprise policy (`Managed`) is the non-overridable root of trust.

- **Q2: B.**
  - *Key evidence:* Explicit `deny` rules override all 6 permission modes, including `bypassPermissions` (`SRC-019`).
  - *Distractors:* A ignores the `deny` invariant; C contradicts `bypassPermissions`; D is invented behavior.
  - *Principle:* Explicit denials must remain invariant across every execution mode.

- **Q3: A.**
  - *Key evidence:* `Shift+Tab` cycles `default -> acceptEdits -> plan -> auto` and excludes `dontAsk` and `bypassPermissions` (`SRC-019`).
  - *Distractors:* B is false (both `dontAsk` and `bypassPermissions` are excluded from `Shift+Tab` cycling); C is false (`bypassPermissions` is excluded from `Shift+Tab` and `acceptEdits`/`default` are missing); D is false (`Shift+Tab` cycles `default -> acceptEdits -> plan -> auto`, not all `6` modes in alphabetical order).
  - *Principle:* High-risk headless/bypass modes require explicit opt-in, not accidental keystrokes.

- **Q4: B.**
  - *Key evidence:* Only exit code `2` blocks by default (or non-zero with `onFailure: "block"` / `on_failure="block"`); exit `1` is a non-blocking warning (`SRC-018`, `SRC-019`).
  - *Distractors:* A is false (exit `1` does not block without `onFailure: "block"`); C is false (exit `1` does not terminate the entire session); D is false (hook exit `1` does not delete the target file).
  - *Principle:* Verify exact hook exit-code contracts so security checks actually block.

- **Q5: B.**
  - *Key evidence:* Exit `2` on `Stop`/`SubagentStop` blocks stopping and feeds `stderr` back to Claude, causing an infinite loop unless `stop_hook_active` is checked (`SRC-019`).
  - *Distractors:* A is false (exit `2` on `Stop` does not delete the git worktree); C is false (exit `2` does not change permission modes to `bypassPermissions`); D is false (exit `2` does not modify or clear `SKILL.md` frontmatter).
  - *Principle:* Always bound feedback-driven `Stop` hooks with a loop guard.

- **Q6: B.**
  - *Key evidence:* Progressive disclosure loads only YAML frontmatter (`name`, `description`) at startup and loads the full body on demand (`SRC-019`).
  - *Distractors:* A defeats progressive disclosure; C omits `description` needed for routing; D prevents automatic skill discovery.
  - *Principle:* Keep startup context minimal and load procedures just-in-time.

- **Q7: A.**
  - *Key evidence:* `--output-format stream-json --include-partial-messages` requires `--verbose` (`SRC-019`).
  - *Distractors:* B is false (`--permission-mode plan` controls permissions, not `stream-json` partial-message verbosity); C is false (`CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1` enables peer agent teams, not headless `stream-json` output); D is false (`--worktree` isolation is unrelated to `stream-json` verbosity; `--verbose` is the required flag).
  - *Principle:* Validate headless CLI flag invariants before deploying CI pipelines.

- **Q8: B.**
  - *Key evidence:* `--worktree <name>` isolates the agent in `.claude/worktrees/<name>/` on branch `worktree-<name>` (`SRC-019`).
  - *Distractors:* A is false (sharing `main` in the repository root causes working-tree collisions); C is false (`~/.claude/settings.json` is the user settings file, not a git worktree directory); D is false (git worktrees are isolated filesystem directories on branch `worktree-payout-guard`, not an in-memory SQLite database).
  - *Principle:* Isolate parallel coding agents at the git worktree boundary.

- **Q9: B.**
  - *Key evidence:* Experimental Agent Teams (`CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1`) carry higher token cost and are justified only for peer messaging + shared task lists (`SRC-019`).
  - *Distractors:* A wastes tokens; C prevents multi-turn collaboration; D violates independent CI verification.
  - *Principle:* Earn multi-session coordination overhead only when peer negotiation is required.

- **Q10: B.**
  - *Key evidence:* Quality-adjusted metrics (first-pass CI pass rate, rework rate, escaped defect rate, review latency) measure real engineering quality rather than volume (`SRC-022`).
  - *Distractors:* A incentivizes bloated code; C and D measure activity/risk rather than quality.
  - *Principle:* Measure defect and rework reduction, never raw LOC.

#### Scenario Rubrics
- **Scenario 1:** (1) `.claude/settings.json` cannot force-start into `bypassPermissions` (`SettingsPrecedenceResolver` raises `SettingsPolicyError`). Keep shared project settings at `default`/`acceptEdits` and enforce `Managed` `deny` rules. (2) A `PreToolUse` hook returning exit `1` without `onFailure: "block"` only emits a warning; change it to exit `2` with a clear `stderr` message so `HookEvaluator` blocks the `.env.prod` edit and feeds the reason back to Claude.
- **Scenario 2:** (1) `WorktreeFleetCoordinator` raises `WorktreeOwnershipError` because both worktrees claim `payout/disburse.py`. Assign disjoint `owned_files` or run the two tasks sequentially on `payout/disburse.py`. (2) `HookEvaluator` stops the infinite `Stop` loop via `stop_hook_active=True` (`LOOP_GUARD_RELEASED`), and the hook script must check `stop_hook_active` and exit `0` after the first retry.
- **Scenario 3:** (1) Enforce `Managed` `deny_rules` for secrets/destructive commands and `CLI` `--permission-mode dontAsk` in CI. (2) Register `claims-triage-policy` and `sast-remediation` in `SkillRegistry` so only frontmatter loads at startup (`75%+` savings). (3) Use two `--worktree` subagents (`coverage-check` on `claims/coverage.py` and `payout-guard` on `payout/disburse.py`) rather than Experimental Agent Teams because the specs are independent. (4) Run headless `-p` with `--output-format stream-json --verbose --include-partial-messages`, `--allowedTools`, and `--max-turns`. (5) Require `DeterministicCIGate` to verify `SPEC-CLM-001`/`002` test traceability, `0` lint/SAST findings, `requires_human_signoff=True` for `payout/`, and track `rework_rate` and `escaped_defect_rate`.
