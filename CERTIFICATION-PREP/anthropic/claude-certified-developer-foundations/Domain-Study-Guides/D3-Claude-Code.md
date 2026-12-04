# 💻 Domain 3: Claude Code (`8%`)

🎯 **Blueprint Target:** ~5 of 60 scored items · 🔑 **Named Skills (`v1.1`):** `Claude Code Operation`, `Claude Code Customization and Extension` · 📚 **Core Module:** [M12](../../../../12-CODING-AGENTS-AND-AI-SDLC/README.md)

---

## 1. Exam Scope & Objective Coverage Map

Domain 3 accounts for **8% of scored items** (~5 of 60 scored questions on Claude Certified Developer — Foundations (`CCDV-F v1.1`)). Although it is one of the smaller domains by weight, its questions are highly concrete: you must know the 4 persistent configuration scopes plus CLI session flags (5 runtime layers with `deny` always winning) for `settings.json` versus directory-walk concatenation for `CLAUDE.md`, all six permission modes, headless Continuous Integration (`CI`) flags, and how to choose among a Hook, Skill, Rules file, Subagent, Slash Command, and Plugin.

| `v1.1` Named Skill | Study Guide Section | Scenario Bank (`Scenarios.md`) | Artifact Diagnostics (`Diagnostics.md`) | Question Bank (`Questions.md`) |
|---|---|---|---|---|
| **1. Claude Code Operation** | [Section 3](#3-core-mental-model-five-surfaces-config-precedence--extension-layers), [Section 4.1](#41-claude-code-operation-memory-hygiene-plan-mode-and-permission-modes), [Section 6](#6-decision-frameworks--constraint-flip-scenarios) | [`S10`](../Scenario-Bank/Scenarios.md#s10--enterprise-policy-vs-developer-override-d31-precedence--permission-modes) | [`AD06`](../Artifact-Diagnostics/Diagnostics.md#ad06--claude-code-ci-job-hangs-waiting-for-approval-d31-d32-d83) | [`Q12`](../Question-Bank/Questions.md#q12--d31), [`Q13`](../Question-Bank/Questions.md#q13--d31) |
| **2. Claude Code Customization and Extension** | [Section 4.2](#42-claude-code-customization-and-extension-hooks-rules-skills-subagents-and-plugins), [Section 5](#5-progressive-worked-examples-cli-json--python-312), [Section 7](#7-failure-modes--troubleshooting) | [`S11`](../Scenario-Bank/Scenarios.md#s11--packaging-team-migration-workflow-d32-extension-mechanism-selection) | [`AD06`](../Artifact-Diagnostics/Diagnostics.md#ad06--claude-code-ci-job-hangs-waiting-for-approval-d31-d32-d83) | [`Q14`](../Question-Bank/Questions.md#q14--d32) |

---

## 2. Prerequisites & Architect-to-Developer Transfer

Before studying Domain 3, make sure you are comfortable with:

- **Local vs. Remote Configuration (`SDLC`):** Understanding how team settings travel through your Software Development Life Cycle (`SDLC`) in Git versus personal files that stay on your own machine.
- **Git branches and worktrees:** Understanding why two concurrent edits in the same working directory conflict unless isolated in separate Git worktrees.
- **JavaScript Object Notation (`JSON`) and YAML Ain't Markup Language (`YAML`) frontmatter:** Reading `settings.json`, `.mcp.json`, and Markdown files with `---` YAML headers (`SKILL.md`, `.claude/rules/*.md`).
- **Basic shell exit codes:** Knowing that exit code `0` signals success while non-zero exit codes (specifically exit code `2` in Claude Code hooks) signal a deterministic block.

### Architect Foundations Knowledge That Transfers

If you already hold or studied **Claude Certified Architect Foundations (`CCAO-F`)**, Domain 3 has **high transfer**. You already understand why teams separate shared repository standards from personal preferences, why agentic coding workflows benefit from read-only planning before editing, and why isolated subagents prevent noisy tool output from polluting the main context window.

### Developer-Specific Knowledge Gaps

Where `CCDV-F` goes deeper than architectural concepts is **exact operational precedence, CLI flags, and deterministic enforcement**:

1. **Exact 5-Layer Precedence & Deny-Wins:** Knowing the strict order—**Enterprise Managed Policy** > **CLI Session Flags** > **Local Project Overrides** (`.claude/settings.local.json`) > **Shared Project Config** (`.claude/settings.json`) > **User Global Config** (`~/.claude/settings.json`)—and that an explicit `deny` in a higher tier can never be overridden by a lower-tier `allow`.
2. **All 6 Permission Modes (`dontAsk` vs. `bypassPermissions`):** Knowing when to use `default`, `acceptEdits`, `plan`, `auto`, `dontAsk` (auto-denies anything not in `allow`, safe for unattended `CI` on shared runners), and `bypassPermissions` (skips all prompts, safe only inside ephemeral isolated containers).
3. **Exit-Code-2 Hook Blocking:** Knowing that a `PreToolUse` shell hook must exit with **code `2`** and write its reason to `stderr` to deterministically block a tool call (exit code `1` does not block).
4. **Headless `CI` (`-p`) & Streaming Flags:** Knowing that `-p` (`--print`) runs non-interactively, `--allowedTools` auto-approves tools while `--tools` restricts which tools exist, and `--output-format stream-json` requires `--verbose` when paired with `-p`.
5. **Path-Scoped Rules & Forked Skills:** Using `.claude/rules/*.md` with `paths:` YAML globs for conditional rule loading, and `SKILL.md` with `context: fork` to isolate verbose multi-step workflows.
6. **`.mcp.json` vs. `~/.claude.json`:** Using `${ENV_VAR}` placeholders in team-committed `.mcp.json`, while keeping personal auth state and user/local Model Context Protocol (`MCP`) servers in `~/.claude.json` (distinct from `~/.claude/settings.json`).

With these foundational prerequisites and exam gaps in mind, let's build the mental model for how Claude Code separates advisory memory from deterministic settings across its configuration layers.

---

## 3. Core Mental Model: Five Surfaces, Config Precedence & Extension Layers

Claude Code is Anthropic's agentic coding harness operating across **five surfaces**: **Command Line Interface (`CLI`)**, **desktop app**, **Integrated Development Environment (`IDE`) extensions** (VS Code and JetBrains), **web**, and **mobile**.

| Surface | Execution Environment & Local Access | Configuration & MCP Behavior | Best-Fit Workflow & Handoff Pattern |
|---|---|---|---|
| **`CLI` (`claude`)** | Runs locally in your terminal with full local filesystem, shell, and `Git` worktree access | Reads all 5 runtime layers (`managed-settings.json` through `~/.claude/settings.json`), `CLAUDE.md`, `.mcp.json` (`stdio` + HTTP), and hooks | Primary surface for local engineering, `CI/CD` (`-p --bare --permission-mode dontAsk`), and `--worktree` parallel branches |
| **Desktop App** | Local workstation app with visual diff/session management | Shares local repo `.claude/` rules, `CLAUDE.md`, and local/remote `MCP` servers | Interactive multi-session reviews, visual diff inspection, and local non-terminal workflows |
| **`IDE` (VS Code / JetBrains)** | Embedded inside your editor with live selection, diagnostics, and open-tab context | Inherits repo `CLAUDE.md`, `.claude/settings.json`, and project `MCP` tools | Inline refactoring, fixing editor linter/type errors, and step-by-step code walkthroughs |
| **Web (`claude.ai/code`)** | Cloud-hosted sandboxed container cloned from your connected `Git` repository | Reads committed repo `CLAUDE.md`, `.claude/settings.json`, and remote HTTP `MCP` servers; cannot reach unexposed `localhost` `stdio` tools or gitignored `.claude/settings.local.json` | Asynchronous background tasks, parallel PR creation, and starting cloud sessions you later pull locally via `claude --resume` |
| **Mobile** | Companion app connected to your cloud-hosted web sessions | Shares cloud session state and committed repo context; no local workstation filesystem or local `stdio` `MCP` access | Reviewing progress, approving plans, or kicking off cloud tasks on the go before continuing on `CLI` or `IDE` |

Because multiple developers, local preferences, and corporate security teams share the same repository, configuration conflicts are inevitable. Claude Code separates **advisory memory** (`CLAUDE.md` and `.claude/rules/*.md`, which are loaded into the model's context window) from **machine-enforced configuration** (`settings.json`, which the harness enforces deterministically in code).

For **enforced settings** (`settings.json`), Claude Code resolves conflicts across **4 persistent configuration scopes plus CLI session flags (5 runtime layers)** using strict programmatic precedence—Enterprise Managed Policy at the top, User Global Config at the bottom, and single-session `CLI` flags sitting between Managed Policy and Local Project Overrides—combined with a **deny-wins** rule where an explicit `deny` in a higher tier can never be weakened by an `allow` in a lower tier. By contrast, **advisory memory** (`CLAUDE.md`) uses **directory-walk concatenation** (from broadest scope to narrowest scope, with subdirectory `CLAUDE.md` files loaded on demand and soft recency weighting) rather than a hard programmatic override.

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    ENT["1. Enterprise Policy\n(managed-settings.json)\nHighest Precedence"] --> CLI["2. CLI Session Flags\n(--settings,\n--permission-mode)\nRuntime Override"]
    CLI --> LOCAL["3. Local Overrides\n(.claude/\nsettings.local.json)"]
    LOCAL --> PROJ["4. Shared Project\n(.claude/settings.json)"]
    PROJ --> USER["5. User Global\n(~/.claude/\nsettings.json)\nLowest (deny wins)"]
```

### Configuration Files & Paths Inventory

In total, Claude Code uses **four persistent configuration scopes** (plus single-session `CLI` flags for **five runtime layers** on `settings.json`) across **five file families**: (1) `CLAUDE.md` memory files, (2) `.claude/rules/*.md` modular rules, (3) `settings.json` / `managed-settings.json` enforced settings, (4) `MCP` configuration (`.mcp.json` / `~/.claude.json`), and (5) extension directories (`skills/`, `agents/`, `commands/`, and `.claude-plugin/plugin.json`).

| File / Directory | Scope | Exact Path(s) | Git Status | Purpose |
|---|---|---|---|---|
| **Managed `CLAUDE.md`** | Organization | **macOS:** `/Library/Application Support/ClaudeCode/CLAUDE.md`<br/>**Linux / Windows Subsystem for Linux (`WSL`):** `/etc/claude-code/CLAUDE.md`<br/>**Windows:** `C:\Program Files\ClaudeCode\CLAUDE.md` | System-managed | Org-wide engineering standards and compliance instructions. |
| **Managed Settings** | Organization | **macOS:** `/Library/Application Support/ClaudeCode/managed-settings.json`<br/>**Linux / `WSL`:** `/etc/claude-code/managed-settings.json`<br/>**Windows:** `C:\Program Files\ClaudeCode\managed-settings.json`<br/>*(Also supports `managed-settings.d/*.json` drop-ins and OS Mobile Device Management (`MDM`)/Registry)* | System-managed | Non-overridable security `deny` rules, allowed `MCP` servers, and org policies. |
| **Local Project Settings** | Repo (Personal) | `./.claude/settings.local.json` | Gitignored | Your private per-repo permissions, local paths, and experimental hooks. |
| **Local Project Memory** | Repo (Personal) | `./CLAUDE.local.md` | Gitignored | Your personal per-repo notes (local database (`DB`) URLs, personal sandbox workflows). |
| **Shared Project Settings** | Repo (Team) | `./.claude/settings.json` | Committed | Team-shared `allow`/`deny` permissions, hooks, and project environment variables. |
| **Shared Project Memory** | Repo (Team) | `./CLAUDE.md` **or** `./.claude/CLAUDE.md`<br/>*(plus subdirectory `CLAUDE.md` files loaded on demand)* | Committed | Repo-wide build/test commands, architecture invariants, and conventions. |
| **Project `MCP` Config** | Repo (Team) | `./.mcp.json` | Committed | Project-shared `MCP` server definitions for all developers and `CI` runners. |
| **User Global Settings** | User (All Repos) | `~/.claude/settings.json` *(Windows: `%USERPROFILE%\.claude\settings.json`)* | Local to user | Personal defaults across all projects (model, theme, personal hooks/permissions). |
| **User Global Memory** | User (All Repos) | `~/.claude/CLAUDE.md` *(Windows: `%USERPROFILE%\.claude\CLAUDE.md`)* | Local to user | Personal coding preferences applied across every repo you open. |
| **User State & Personal `MCP`** | User (All Repos) | `~/.claude.json` *(directly in home directory, not inside `~/.claude/`)* | Auto-managed | Account auth, trusted folder state, and user/local-scoped `MCP` servers. |
| **Modular Rules** | Repo or User | `./.claude/rules/*.md` (team) or `~/.claude/rules/*.md` (personal) | Committed (repo) | Topic- or path-scoped instructions (`paths:` YAML glob filter). |
| **Skills, Agents, Commands** | Repo or User | `./.claude/{skills,agents,commands}/` or `~/.claude/{skills,agents,commands}/` | Committed (repo) | Reusable workflows (`SKILL.md`), isolated subagents, and `/slash` shortcuts. |
| **Plugin Manifest** | Multi-Repo | `.claude-plugin/plugin.json` | Distributed package | Versioned bundle of skills, hooks, commands, agents, and `.mcp.json`. |

### When to Use What, Why, and Which to Prefer

Knowing all the paths is only half the battle; on the exam and in production, you must pick the **narrowest, cleanest file** for each job:

1. **`./CLAUDE.md` vs. `./.claude/CLAUDE.md` vs. `./CLAUDE.local.md` vs. `~/.claude/CLAUDE.md`:**
   - **Prefer `./CLAUDE.md` at the repo root** for team-shared repository invariants (build/test commands, architectural rules) because it is immediately visible to every developer and tool. Use **`./.claude/CLAUDE.md`** instead only when your team prefers keeping all Claude-specific files tucked inside `.claude/` to keep the root directory minimal.
   - **Prefer `./CLAUDE.local.md`** (gitignored) for personal, repo-specific quirks—such as your local Docker port or personal test database seed command—so you never pollute the team's shared `CLAUDE.md`.
   - **Prefer `~/.claude/CLAUDE.md`** for personal preferences that follow you across *every* repository (for example, *"Always explain trade-offs concisely before editing"*).
   - **Prefer `./.claude/rules/*.md` with `paths:`** over putting language- or directory-specific guidelines in root `CLAUDE.md`, because root `CLAUDE.md` loads unconditionally on every turn while path-scoped rules load only when matching files are touched.
2. **`.claude/settings.json` vs. `.claude/settings.local.json` vs. `~/.claude/settings.json` vs. `managed-settings.json`:**
   - **Prefer `.claude/settings.json`** (committed) for team-wide safe `allow` rules (like `Bash(python -m unittest *)`), shared `deny` rules, and mandatory repository hooks.
   - **Prefer `.claude/settings.local.json`** (gitignored) when testing a new hook locally or granting yourself a temporary per-repo tool permission without forcing it on teammates.
   - **Prefer `~/.claude/settings.json`** for your personal global defaults (preferred model, editor integration, personal fallback permissions) across all projects.
   - **Use `managed-settings.json`** only when IT/Security must enforce non-overridable organization-wide guardrails (like blocking `curl | bash` or restricting approved `MCP` servers).
3. **`.mcp.json` vs. `~/.claude.json` vs. `~/.claude/settings.json`:**
   - **Prefer `./.mcp.json`** whenever an `MCP` server is part of the repository's shared developer or `CI` workflow.
   - **Use `~/.claude.json`** (managed via `claude mcp add --scope user` or `--scope local`) for personal or machine-specific `MCP` servers. Do **not** confuse `~/.claude.json` (internal state, auth, and user/local `MCP` servers) with `~/.claude/settings.json` (your global preferences, permissions, and hooks).
4. **Project (`.claude/...`) vs. User (`~/.claude/...`) vs. Plugin (`.claude-plugin/plugin.json`):**
   - **Prefer `.claude/{skills,agents,commands,rules}/`** when the capability belongs to one repository and should be versioned alongside its code.
   - **Prefer `~/.claude/{skills,agents,commands,rules}/`** for personal productivity shortcuts you want in every repo.
   - **Prefer a Plugin (`.claude-plugin/plugin.json`)** as soon as you need to distribute and version-sync skills, hooks, commands, agents, and `.mcp.json` across multiple repositories.

---

## 4. Concepts & Technical Deep Dives

Now that you know where configuration files live and how precedence resolves conflicts, let's examine how Claude Code operates at runtime—from session commands and permission modes to its six customization and extension mechanisms.

### 4.1 Claude Code Operation: Memory Hygiene, Plan Mode, and Permission Modes

#### Memory Hygiene & Session Commands
Because `./CLAUDE.md` is loaded into **every** session's context window, keep it lean: store build/test commands, architecture invariants, and repository conventions rather than 400-line framework tutorials.

| Command / Flag | Purpose & When to Use |
|---|---|
| `/init` | Bootstraps a starter `./CLAUDE.md` by inspecting the repository's build, test, and lint setup. |
| `/clear` | Wipes conversation history when switching to an **unrelated** task so stale debugging context does not bias the next task. |
| `/compact` | Summarizes older turns in place to free context window space while continuing the **same** long task. |
| `/permissions`, `/mcp`, `/context`, `/cost`, & `/model` | Inspects or updates active tool permissions, connected `MCP` servers, context-window usage, session cost, or the active Claude model mid-session. |
| `--continue` (`-c`) / `--resume` (`-r`) | Resumes the most recent session in the current directory (`--continue`), or opens an interactive picker (`--resume` with no arg) or resumes by **session ID**, **`/rename` name**, or **`.jsonl` transcript path** (pair with `--from-pr <num\|url>` for PR-linked sessions). |
| `--worktree` (`-w`) | Spins up an isolated Git worktree so parallel Claude Code sessions can edit and test branches without file collisions. |
| `-p` (`--print`) | Runs **headless / non-interactive mode** for Continuous Integration (`CI`) scripts (for example, `claude -p "Review diff" --output-format json`). Pair with `--json-schema '{...}'` to enforce strict structured JSON output directly from the CLI. |
| `--fork-session` | Branches a resumed session (`--resume <id\|name\|path> --fork-session`) into a new session ID without mutating the original conversation history. |
| `--bare`, `--max-turns`, & `--max-budget-usd` | Hardens unattended `CI` runs: `--bare` skips local hooks, skills, plugins, and `CLAUDE.md` for reproducible execution; `--max-turns` and `--max-budget-usd` cap agent loops and spend. |
| `--allowedTools` | Auto-approves matching tool patterns for the session without prompting (e.g., `--allowedTools "Read,Bash(python -m unittest *)"`). |
| `--tools` | Restricts which built-in tools exist in the session at all (e.g., `--tools "Read,Grep,Glob"` disables `Edit` and `Bash`). |
| `--output-format stream-json --verbose` | Emits Newline-Delimited JSON (`NDJSON`) streaming events for automated dashboards and log parsers (`--verbose` is required whenever `stream-json` is paired with `-p`). |

```bash
# Headless CI command combining tool restriction, auto-approval, and strict JSON schema output
claude -p "Audit src/api/orders.py for missing input validation" \
  --model claude-sonnet-5-5 \
  --tools "Read,Grep,Glob" \
  --allowedTools "Read,Grep,Glob" \
  --permission-mode dontAsk \
  --output-format json \
  --json-schema '{"type":"object","properties":{"issues":{"type":"array","items":{"type":"string"}}},"required":["issues"]}'
```

#### Plan Mode and Just-In-Time Navigation (Safe Refactoring Workflow)
When you ask Claude Code to refactor an unfamiliar codebase, jumping straight into file edits risks breaking callers you have not seen yet. Instead, start in **`plan` mode** (read-only exploration), where Claude Code uses fast search tools such as `grep` and `glob` to retrieve relevant files just in time—without needing a heavy pre-indexed code tree—and presents a step-by-step change plan for your approval before switching to `acceptEdits`.

#### All Six Permission Modes

You can set the active permission mode at startup with `--permission-mode <mode>`, persist a team or personal default via `permissions.defaultMode` in `settings.json`, or cycle modes interactively with `Shift+Tab`. Note an important security boundary: **`permissions.defaultMode: "auto"` and `"bypassPermissions"` are ignored in project or local `.claude/settings.json` / `.claude/settings.local.json`** and must be configured at the user or managed-policy level so a cloned repository cannot silently escalate its own permissions. Notice also the distinction between `auto` and `dontAsk`: `auto` delegates approval to a background classifier that evaluates action risk, whereas `dontAsk` uses zero classifier judgment and strictly denies every tool call not already on your explicit `allow` list.

| Mode | Behavior | Safe Production / `CI` Use Case |
|---|---|---|
| `default` | Prompts the user before file edits and shell commands. | Interactive local development on sensitive repositories. |
| `acceptEdits` | Auto-approves file edits in the workspace; still prompts for shell commands. | Fast interactive refactoring where you still want to review shell commands. |
| `plan` | Read-only exploration and planning; blocks file writes and state-changing commands. | Architectural investigation, diff review, or onboarding onto an unfamiliar repo. |
| `auto` | Uses a background classifier to approve low-risk actions and block/prompt on risky ones. | Balanced autonomous local runs with classifier oversight. |
| `dontAsk` | Auto-denies any tool call not already pre-approved in `allow` rules (never prompts). | Unattended `CI` automation where only explicitly allowlisted tools may run. |
| `bypassPermissions` | Skips all permission prompts (`--dangerously-skip-permissions`). | **Only** inside ephemeral, isolated containers or sandboxed `CI` runners. |

> 🔑 **SDK & CLI Precedence Note:** In `claude-agent-sdk`, these exact modes map to `ClaudeAgentOptions(permission_mode="...")`. Deterministic `PreToolUse` hooks always run **before** `permission_mode`, so even `bypassPermissions` cannot override a `PreToolUse` `"deny"`.

```bash
# CLI startup flag for unattended CI (denies any tool not in allow rules)
claude -p "Run unit tests" --permission-mode dontAsk --allowedTools "Bash(python -m unittest)"
```

```bash
# INVALID: uses nonexistent CI flags (--batch, CLAUDE_HEADLESS) and unsafe bypassPermissions in shared CI
CLAUDE_HEADLESS=true claude \
  --batch "Audit src/api/orders.py for missing input validation" \
  --permission-mode bypassPermissions

# VALID: uses official headless -p flag, --bare for reproducible CI, dontAsk least-privilege, and JSON output
claude -p "Audit src/api/orders.py for missing input validation" \
  --bare \
  --permission-mode dontAsk \
  --allowedTools "Read,Grep,Glob" \
  --output-format json
```

**Why valid is better:** `-p` is the only valid non-interactive entrypoint (whereas `--batch` and `CLAUDE_HEADLESS=true` do not exist), `--bare` skips local hooks and `CLAUDE.md` for deterministic CI runs, and `--permission-mode dontAsk` enforces strict allowlist least privilege instead of `bypassPermissions` on shared runners.

#### Surface-Specific Behavior (CLI, Desktop, IDE, Web, Mobile)

While all five Claude Code surfaces share your repository's `CLAUDE.md`, `.claude/rules/*.md`, `.claude/settings.json`, and `.mcp.json` files, they differ in how sessions are hosted, how approvals are presented, and how background worktrees behave:

| Surface | Where Configs Live | Approval User Experience (`UX`) | Background & Worktree Behavior |
|---|---|---|---|
| **CLI (`claude`)** | Local repo (`.claude/`) + user (`~/.claude/`, `~/.claude.json`) + OS managed paths. | Terminal inline prompts, `--permission-mode` flags, or `dontAsk` in `-p` headless mode. | Supports `--worktree` (`-w`) for isolated local Git worktrees and `--continue`/`--resume`. |
| **Desktop App** | Reads the same local repo and user `~/.claude/` configs for local workspaces. | Native desktop diff-review cards and permission dialogs. | Supports running parallel local sessions in isolated Git worktrees and managing background tasks from a unified sidebar. |
| **IDE (VS Code / JetBrains)** | Reads workspace `.claude/` and user `~/.claude/` configs inside the opened project. | Inline editor diff hunks, accept/reject gutter controls, and IDE permission prompts. | Shares workspace state with open editor tabs and diagnostics; can hand off or resume terminal sessions. |
| **Web (`claude.ai/code`)** | Reads committed repo files (`CLAUDE.md`, `.claude/`, `.mcp.json`) from the connected remote repository; local gitignored files (`CLAUDE.local.md`, `settings.local.json`) are not present. | Web UI permission prompts and pull-request diff previews. | Executes in Anthropic-hosted cloud sandboxes/containers on remote branches, making background tasks independent of your laptop remaining online. |
| **Mobile (iOS / Android)** | Connects to cloud-hosted sessions backed by the remote repository's committed `.claude/` config. | Mobile push/in-app approval cards for reviewing diffs and resuming cloud tasks. | Primarily used to kick off, monitor, and approve remote background sessions on the go rather than managing local worktrees. |

*Reference: [Claude Code Official Documentation](https://code.claude.com/docs/en/).*

---

### 4.2 Claude Code Customization and Extension: Hooks, Rules, Skills, Subagents, and Plugins

Choosing the wrong extension mechanism wastes context tokens or fails to enforce rules deterministically. For example, putting a 400-line Python guide in `./CLAUDE.md` pollutes every TypeScript session, while putting a security ban in `./CLAUDE.md` only advises the model instead of enforcing it.

| Mechanism | File / Manifest Location | Trigger & Context Behavior | Best Fit |
|---|---|---|---|
| **Skill** | `SKILL.md` (`YAML` frontmatter + instructions + optional `scripts/`/`references/`) | **Lazy-loaded:** only metadata loads at startup; full instructions load when relevant or invoked. Add `context: fork` to run in an isolated subagent context. | Portable, multi-step domain workflows or team runbooks shared across repos. |
| **Plugin** | `.claude-plugin/plugin.json` bundling skills, hooks, commands, agents, and `.mcp.json` | Versioned package installed across teams or marketplaces. | One-command distribution of a complete team toolkit across many repos. |
| **Rules File** | `.claude/rules/*.md` (supports `YAML` `paths:` globs) | Automatically loaded **only** when matching file paths are touched (or always if no `paths:` filter). | Path-scoped coding conventions (e.g., `paths: ["src/api/**/*.py"]`). |
| **Hook** | `.claude/settings.json` (`PreToolUse`, `PostToolUse`, `Stop`, `StopFailure`, `UserPromptSubmit`, `SessionStart`, `SessionEnd`, `PermissionRequest`, `PermissionDenied`, `Setup`, `PreSkillShellCommand`) | Deterministic execution via shell command, Hypertext Transfer Protocol (`HTTP`) endpoint, `MCP` tool, or prompt/subagent evaluator; **exit code `2`** + `stderr` blocks the tool call. | Mandatory guardrails (block `git push --force`, auto-run formatter after edits). |
| **Subagent** | `.claude/agents/*.md` (`YAML` frontmatter: `tools`, `model`, `permissionMode`) | Runs in an isolated context window with restricted tools; returns a concise summary to parent. | Noisy codebase search, security audit, or parallel review without context bloat. |
| **Slash Command** | `.claude/commands/*.md` | Explicit `/command` invocation by the developer (supports `$ARGUMENTS`). | Repeatable user-triggered prompt shortcuts (e.g., `/release-notes`). |

Three extension nuances appear frequently on the exam:
- **Forked Skills (`context: fork`):** By default, a `SKILL.md` runs in your active conversation context. Adding `context: fork` to its YAML frontmatter executes the skill inside an isolated subagent context so noisy intermediate steps never bloat your main thread.
- **Subagent Context Isolation (`.claude/agents/*.md`):** Subagents start with a fresh context window, obey their own `tools`, `model`, and `permissionMode` frontmatter, and return only a concise final summary to the parent agent—ideal for read-only security audits or broad repository searches.
- **Slash Commands with `$ARGUMENTS` (`.claude/commands/*.md`):** Unlike Skills (which Claude can auto-trigger when relevant), Slash Commands are explicitly invoked by the developer (such as `/release-notes v2.4.0`), substituting everything typed after the command name into `$ARGUMENTS`.

```yaml
# INVALID: putting a 400-line Python guide or a security ban in ./CLAUDE.md (bloats every session & is non-deterministic)
# VALID: scope style rules by path (.claude/rules/*.md) and isolate heavy workflows with context: fork
# .claude/skills/db-audit/SKILL.md
---
name: db-audit
description: Audit SQL migrations for locking or destructive DDL before merge.
context: fork
---
```

**Why valid is better:** Keeping `./CLAUDE.md` lean and moving heavy workflows into a forked `SKILL.md` (with `PreToolUse` exit-code-`2` hooks for hard bans) avoids polluting unrelated sessions with 400 lines of context and enforces security gates deterministically.

> **Exam Perspective:** Choose **Rules (`paths:`)** for file-type conventions, **Skills** (`SKILL.md`) for reusable multi-step workflows, **Hooks (`exit 2`)** for deterministic gates that must never be skipped, **Subagents** for isolated noisy searches, **Slash Commands** for explicit `/cmd` shortcuts, and **Plugins** to distribute the whole bundle to teams.

*Reference: [Claude Code Official Documentation](https://code.claude.com/docs/en/).*

With the six extension mechanisms clear, let's put them into practice with minimal and production-ready configuration examples you can test immediately.

---

## 5. Progressive Worked Examples (CLI, JSON, & Python 3.12+)

### Example 1: Minimal Hello World (`CLAUDE.md`, Path-Scoped Rule, and Headless `CI` Command)

Keep root `./CLAUDE.md` short and move language-specific conventions into `.claude/rules/`:

```markdown
<!-- ./CLAUDE.md -->
# Repository Invariants
- Run tests with: `python -m unittest discover -s tests`
- Never commit `.env` files or API keys.
```

```markdown
<!-- ./.claude/rules/fastapi.md -->
---
paths:
  - "backend/**/*.py"
---
# FastAPI Service Rules
- Validate all request payloads with Pydantic v2 models.
- Never return raw database exceptions in HTTP 500 responses.
```

To run a non-interactive Pull Request (`PR`) review in `CI` and parse the single final JSON output:

```bash
claude -p "Review the staged git diff for security issues." \
  --permission-mode dontAsk \
  --output-format json
```

For real-time `NDJSON` streaming in a `CI` dashboard, remember `--verbose`:

```bash
claude -p "Run unit tests and summarize failures." \
  --permission-mode dontAsk \
  --output-format stream-json --verbose
```

To lock down both **which tools exist** (`--tools`) and **which commands auto-approve without prompting** (`--allowedTools`) in a `CI` run:

```bash
claude -p "Inspect failing tests and summarize root causes." \
  --tools "Read,Grep,Glob,Bash" \
  --allowedTools "Read,Grep,Glob,Bash(python -m unittest *)" \
  --permission-mode dontAsk
```

### Example 1B: Session Management Scenarios (Commands, Effects, and Response Output)

Instead of guessing which flag or slash command fits a workflow, use these concrete session-management commands and check what each one does to your conversation state and workspace:

```bash
# 1. Continue the most recent session in the current directory (preserves full context)
claude --continue
# Short form: claude -c

# 2. Resume a prior session: interactive picker (no arg), by session ID, by /rename name, or by .jsonl transcript path
claude --resume                              # Opens interactive session picker
claude --resume sess_01J9X8K2                # Resumes directly by session ID (short form: claude -r sess_01J9X8K2)
claude --resume "auth-refactor"              # Resumes a session previously named with /rename auth-refactor
claude --resume /path/to/transcript.jsonl    # Loads directly from a saved .jsonl transcript file
claude --from-pr 142                         # Opens picker filtered to sessions linked to PR #142 (or PR URL)

# 3. Fork a resumed session to test an alternative approach without mutating the original history
claude --resume sess_01J9X8K2 --fork-session -p "Try refactoring with async generators instead."

# 4. Run two parallel sessions in the same repo without file collisions (creates isolated Git worktrees)
claude --worktree feature-oauth
# In a second terminal: claude -w fix-billing-webhook

# 5. Reproducible headless CI run that ignores local CLAUDE.md, hooks, skills, and plugins
claude -p "Run schema validation and return JSON." \
  --bare \
  --permission-mode dontAsk \
  --max-turns 4 \
  --max-budget-usd 0.50 \
  --output-format json

# 6. Register MCP servers by scope (project -> ./.mcp.json; user/local -> ~/.claude.json)
claude mcp add --scope project postgres-readonly -- uvx mcp-server-postgres --readonly
claude mcp add --scope user personal-notes -- uv run notes_mcp.py
claude mcp list

# 7. Restrict tools completely (--tools "") or block dangerous subcommands (--disallowedTools)
claude -p "Explain this function" --tools "" --permission-mode dontAsk
claude -p "Run tests" --allowedTools "Read,Bash(python -m unittest *)" --disallowedTools "Bash(rm *)" --permission-mode dontAsk
```

Inside an interactive session, use `/clear` when switching to an **unrelated** task (wipes history so stale debugging context cannot bias the new task), `/compact` when continuing the **same** long task (summarizes older turns in place to free tokens), and `/context` or `/cost` to inspect remaining window space and spend. After a `git rebase` or major rewrite, **do not** resume an old session silently—start a fresh session with a concise summary so stale line numbers do not mislead edits.

#### What Headless `claude -p --output-format json` Returns & What to Check

When a `CI` script runs `claude -p ... --output-format json`, stdout emits a single JSON result object once the agent loop finishes (whereas `--output-format stream-json --verbose` emits one `NDJSON` object per event ending with `"type": "result"`):

```json
{
  "type": "result",
  "subtype": "success",
  "is_error": false,
  "duration_ms": 4820,
  "num_turns": 3,
  "result": "No SQL injection issues found in src/api/orders.py.",
  "session_id": "sess_01J9X8K2",
  "total_cost_usd": 0.0114
}
```

**What your `CI` script or Python harness should check:**
- **Check `is_error` and `subtype`:** Verify `is_error is False` and `subtype == "success"` (not `"error_max_turns"` or `"error_during_execution"`).
- **Capture `session_id` for follow-ups:** Store `session_id` if a subsequent pipeline step needs `--resume <session_id>` or `--fork-session`.
- **SDK parity (`claude-agent-sdk`):** In Python, pass `resume=session_id` (and `fork_session=True` to branch) inside `ClaudeAgentOptions(resume=session_id, fork_session=True)` to achieve the exact same session-resume and fork behavior programmatically.

### Example 2: Production `.claude/settings.json` (Permissions + Exit-Code-2 Hook), `.mcp.json`, `SKILL.md`, and Plugin Manifest

#### 1. `.claude/settings.json` (Deterministic `PreToolUse` Hook + Deny/Allow Rules)
This configuration blocks `git push --force` deterministically via a `PreToolUse` hook (exit code `2` + `stderr` message) and allows safe test execution in `dontAsk` mode:

```json
{
  "permissions": {
    "allow": [
      "Read",
      "Glob",
      "Bash(python -m unittest *)"
    ],
    "deny": [
      "Bash(rm -rf *)",
      "Bash(curl * | bash)"
    ]
  },
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "command": "python .claude/hooks/block_force_push.py"
          }
        ]
      }
    ]
  }
}
```

And the accompanying Python 3.12+ hook script (`.claude/hooks/block_force_push.py`):

```python
import json
import sys


def main() -> int:
    """Block git force-push commands deterministically via exit code 2 and stderr."""
    # Claude Code pipes the PreToolUse hook event payload as JSON on stdin
    payload = json.load(sys.stdin)
    command = str(payload.get("tool_input", {}).get("command", ""))
    if "push --force" in command or "push -f" in command:
        # Write the rejection reason to stderr so Claude sees why the call was blocked
        print("Blocked: force-push is prohibited by repository policy.", file=sys.stderr)
        return 2  # Exit code 2 (not 1) deterministically blocks the tool call in Claude Code
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

#### 2. `.mcp.json` (Project-Shared `MCP` Server Configuration)
Commit `.mcp.json` at the repository root so every developer and `CI` runner connects to the same `MCP` servers:

```json
{
  "mcpServers": {
    "postgres-readonly": {
      "command": "uvx",
      "args": ["mcp-server-postgres", "--readonly"],
      "env": {
        "DATABASE_URL": "${READONLY_DB_URL}"
      }
    },
    "internal-docs": {
      "type": "http",
      "url": "https://mcp.internal.example.com/v1"
    }
  }
}
```

#### 3. `SKILL.md` (Lazy-Loaded, Forked Team Workflow)
Place reusable runbooks in `.claude/skills/db-migration/SKILL.md` (using `context: fork` so dry-run test output stays isolated in a subagent context):

```markdown
---
name: db-migration
description: Safe schema migration workflow with dry-run validation and rollback script generation.
context: fork
---
# Database Migration Runbook
1. Generate a reversible migration script in `migrations/`.
2. Run `python -m unittest tests/test_migrations.py` before proposing completion.
3. Never run destructive `DROP TABLE` statements without an explicit human approval ticket.
```

#### 4. Subagent & Slash Command (`.claude/agents/*.md` and `.claude/commands/*.md`)
Use a Subagent for read-only, context-isolated audits, and a Slash Command for explicit developer-triggered shortcuts with `$ARGUMENTS`:

```markdown
<!-- .claude/agents/security-auditor.md -->
---
name: security-auditor
description: Read-only security reviewer for diffs and dependency manifests.
tools: Read, Grep, Glob
permissionMode: plan
---
Inspect the requested files for hardcoded secrets, unsafe shell calls, and Structured Query Language (`SQL`) injection. Return a concise bulleted report with file paths and line numbers.
```

```markdown
<!-- .claude/commands/release-notes.md -->
Summarize all commits and pull requests since tag `$ARGUMENTS` into Added, Fixed, and Breaking Changes sections.
```

#### 5. `.claude-plugin/plugin.json` (Versioned Team Distribution)
Bundle skills, hooks, commands, subagents, and `.mcp.json` into a single installable Plugin:

```json
{
  "name": "acme-platform-toolkit",
  "version": "1.2.0",
  "description": "Standard security hooks, migration skill, and read-only MCP servers for Acme services.",
  "skills": ["./skills/"],
  "hooks": "./hooks/hooks.json",
  "mcpServers": "./.mcp.json"
}
```

✅ **Why this works:** Splitting root invariants (`CLAUDE.md`), path-scoped rules (`.claude/rules/`), lazy-loaded runbooks (`SKILL.md`), deterministic enforcement (`.claude/settings.json` hooks), and shared distribution (`.claude-plugin/plugin.json`) keeps context lean while enforcing security deterministically.

> **TypeScript / Node.js Parity (`@anthropic-ai/sdk` & CI Tooling):** In polyglot or TypeScript repositories, the exact same `.claude/` configuration files, exit-code-2 hook contract (e.g., `node .claude/hooks/block_force_push.mjs` calling `process.exit(2)` after `console.error(...)`), and `claude -p ... --output-format json` flags apply unchanged; TypeScript services that also invoke the Messages API directly via `@anthropic-ai/sdk` can parse the headless JSON output alongside standard CI steps.

### Hands-On Labs: Precedence, Hooks, and Headless CI Exercises

Complete the offline-first exercises and `unittest` checks in [`D3-Claude-Code-Practice.ipynb`](../Notebooks/D3-Claude-Code-Practice.ipynb) (runs with zero API spend):

| Lab | Prerequisites | What You Will Build & Verify | Expected Outcome |
|---|---|---|---|
| **Lab 1: Precedence & Headless `CI` Validator** | Python 3.12+, basic CLI flags (`-p`, `--allowedTools`, `--tools`, `dontAsk`) | Merge 4-tier `settings.json` layers and validate `claude -p` command flags (`--output-format json` vs. `stream-json --verbose`). | `unittest` suite confirms Enterprise precedence wins and flags invalid headless commands. |
| **Lab 2: Path-Scoped Rules, `SKILL.md` Fork & `.mcp.json` Audit** | YAML frontmatter (`paths:`, `context: fork`) and `${ENV_VAR}` syntax | Match `.claude/rules/sql.md` globs, validate `SKILL.md` `context: fork`, and audit `.mcp.json` for literal secrets. | `unittest` passes after replacing literal tokens with `${GITHUB_TOKEN}` and adding `context: fork`. |
| **Lab 3: Exit-Code-2 `PreToolUse` Hook Execution** | Shell exit codes (`0` vs. `2`) and `stderr` | Execute a Python 3.12+ `PreToolUse` hook script against `git push --force` vs. `python -m unittest`. | Force-push returns exit code `2` with `stderr` block reason; safe test command returns exit code `0`. |

---

## 6. Decision Frameworks & Constraint-Flip Scenarios

When deciding which Claude Code extension mechanism to use, ask yourself two simple questions: **does this rule need to be enforced in code every single time**, and **how widely should it be shared across teams**?

### Extension Mechanism Quick Selector
1. **When an action must be blocked or executed deterministically every time:** Use a **Hook** in `.claude/settings.json` (returning exit code `2` to block), because advisory prompt instructions can be ignored under long-context drift.
2. **When conventions apply only while editing specific file paths (such as `backend/**/*.py`):** Use a **Rules File** in `.claude/rules/*.md` with a `paths:` filter so unrelated tasks never pay the token cost.
3. **When a multi-step domain runbook should load only when relevant:** Use a **Skill** (`SKILL.md`), which stays lazy-loaded until the task matches its description.
4. **When a noisy search or audit would bloat the main conversation:** Use a **Subagent** (`.claude/agents/*.md`) so raw logs stay isolated in a separate context window.
5. **When a developer wants an explicit, manual shortcut accepting `$ARGUMENTS`:** Use a **Slash Command** (`.claude/commands/*.md`).
6. **When you need to distribute any of the above across 12 repositories:** Package them as a versioned **Plugin** (`.claude-plugin/plugin.json`).

### Constraint-Flip Scenarios: How CI, Team Sharing, or Security Flips the Config

1. **Flip 1 — Unattended `CI` With Strict Allowlist:**
   *If* a `CI` job runs without a human at the keyboard *and* runs on a shared runner (not an isolated disposable container) where only allowlisted commands may execute, **flip from `bypassPermissions` to `dontAsk`** with an explicit `allow` list in `.claude/settings.json`.
2. **Flip 2 — Same-Repo Parallel Tasks:**
   *If* you need Claude Code to implement a feature on `branch-a` while simultaneously reviewing a bugfix on `branch-b` in the same repository, **launch with `--worktree` (`-w`)** so each session operates in an isolated Git working tree.
3. **Flip 3 — Task Switch vs. Long Single Task:**
   *If* you finish debugging authentication and start an unrelated database migration in the same terminal, **run `/clear`** (not `/compact`) so old authentication context does not bias migration decisions.
4. **Flip 4 — Single-Repo Rules to Multi-Repo Toolkit:**
   *If* a set of three Skills, two Hooks, and an `.mcp.json` needs to stay synchronized across 15 microservice repositories, **package them as a versioned Plugin** (`.claude-plugin/plugin.json`) instead of copy-pasting files into each repo.

---

## 7. Failure Modes & Troubleshooting

If a Claude Code session hangs in Continuous Integration or silently ignores a configuration file, the issue almost always comes down to permission modes, precedence order, or hook exit codes. Use this table to pinpoint the fix quickly.

| Symptom | Likely causes | Evidence to inspect | Correct diagnosis | Recommended fix | Exam trap |
|---|---|---|---|---|---|
| `CI` job hangs indefinitely waiting for user input | Headless `-p` run defaulted to `default` or `acceptEdits` permission mode | `CI` runner logs showing a permission prompt | Unattended `CI` cannot answer interactive prompts | Pass `--permission-mode dontAsk` with an explicit `allow` list (or `bypassPermissions` only in an isolated container) | Running `claude -p "..."` without setting a non-interactive permission mode |
| `claude -p "..." --output-format stream-json` exits with CLI error | Missing `--verbose` flag required by `stream-json` in `-p` mode | `stderr` CLI usage error | `stream-json` in headless `-p` mode requires `--verbose` | Add `--verbose` (`claude -p "..." --output-format stream-json --verbose`) or use `--output-format json` | Assuming `stream-json` works standalone with `-p` |
| Developer's `.claude/settings.local.json` `allow` rule fails to permit `curl \| bash` | Enterprise Managed Policy contains an explicit `deny` rule | `/permissions` output and Enterprise Managed Policy config | Precedence is Enterprise > CLI Flags > Local > Project > User, and **deny always wins** | Respect the organization-wide `deny` rule or request an Enterprise policy exception | Thinking local `.claude/settings.local.json` overrides Enterprise `deny` |
| Claude ignores Python style rules or wastes 5,000 tokens on React tasks | 400-line Python guide was placed in root `./CLAUDE.md` | `./CLAUDE.md` size and token usage | Root `CLAUDE.md` loads unconditionally on every session | Move Python rules to `.claude/rules/python.md` with `paths: ["**/*.py"]` | Putting language-specific guides in root `CLAUDE.md` |
| Hook script runs, prints error, yet Claude still executes the blocked command | Hook exited with code `1` (or `0`) instead of exit code `2` | Hook script return code and `stderr` | In Claude Code, **exit code `2`** is required to block a `PreToolUse` call | Return exit code `2` and write the block reason to `stderr` | Returning exit code `1` and expecting a deterministic block |

Even when you know the failure modes, exam questions often test closely paired mechanisms side by side—let's contrast the most commonly confused pairs next.

---

## 8. What Candidates Commonly Confuse

| Concept A | Concept B | Difference | How to identify in a scenario | Memory aid |
|---|---|---|---|---|
| **`/clear`** | **`/compact`** | `/clear` wipes history for an unrelated new task; `/compact` summarizes older turns to continue the *same* task. | Look for *"switching to an unrelated task"* (`/clear`) vs. *"continuing a long debugging session"* (`/compact`). | Use `/clear` when starting a new task, and `/compact` when continuing the same long task. |
| **`dontAsk`** | **`bypassPermissions`** | `dontAsk` auto-denies anything not in `allow` (safe allowlist); `bypassPermissions` approves everything with zero prompts. | Look for *"only pre-approved tools in CI"* (`dontAsk`) vs. *"ephemeral sandboxed container"* (`bypassPermissions`). | `dontAsk` enforces an explicit allowlist, whereas `bypassPermissions` is safe only inside an isolated sandbox. |
| **Skill (`SKILL.md`)** | **Rules (`.claude/rules/*.md`)** | Skills are lazy-loaded domain workflows; Rules auto-load based on `paths:` file globs. | Look for *"multi-step runbook/scripts"* (Skill) vs. *"conventions when editing `src/api/**`"* (Rules). | Skills are on-demand workflows, while Rules are path-scoped conventions that load automatically. |
| **Subagent (`.claude/agents/*.md`)** | **Skill (`SKILL.md`)** | Subagents define a dedicated isolated agent (`tools`, `model`, `permissionMode`) that returns a summary; Skills are lazy-loaded workflow instructions (which only isolate context if `context: fork` is set). | Look for *"read-only auditor with restricted `tools` and `model`"* (Subagent) vs. *"portable multi-step runbook with `scripts/`"* (Skill). | A Subagent defines an isolated persona with its own tool cap, whereas a Skill provides a portable workflow (add `context: fork` to isolate it). |
| **`CLAUDE.md`** | **Hook (`.claude/settings.json`)** | `CLAUDE.md` is advisory prompt context; Hooks are deterministic code/commands (exit code `2` blocks). | Look for *"must never execute"* or *"mandatory enforcement"* (Hook). | `CLAUDE.md` advises the model, whereas Hooks enforce rules deterministically in code. |
| **`~/.claude/settings.json`** | **`~/.claude.json`** | `~/.claude/settings.json` holds user global preferences, permissions, and hooks; `~/.claude.json` holds internal CLI state, auth, and user/local `MCP` servers. | Look for *"global permissions/hooks"* (`settings.json`) vs. *"user-scoped `MCP` server or auth state"* (`~/.claude.json`). | Store user preferences and hooks in `settings.json`, and keep internal state and user-scoped `MCP` servers in `.claude.json`. |
| **`./CLAUDE.md`** | **`./CLAUDE.local.md`** | `./CLAUDE.md` is committed and shared with the team; `./CLAUDE.local.md` is gitignored for personal repo-specific notes. | Look for *"team build/test conventions"* (`CLAUDE.md`) vs. *"personal local ports or private notes"* (`CLAUDE.local.md`). | Commit `CLAUDE.md` for the whole team, and keep personal machine-specific notes in `CLAUDE.local.md`. |
| **Slash Command** | **Plugin** | Slash Command (`.claude/commands/*.md`) is a single repo-local `/shortcut`; Plugin (`.claude-plugin/plugin.json`) packages skills, hooks, commands, and `.mcp.json` across repos. | Look for *"distribute across 12 team repos"* (Plugin). | Use a Slash Command for a single repo-local shortcut, and use a Plugin to distribute a versioned bundle across repositories. |

---

## 9. Active Recall, Flashcards & Teach-Back Prompts

🧠 **Active Recall Check:** Answer these **before** checking the answer key below.

1. **Flashcard 1:** List the 5 runtime layers of `settings.json` precedence (4 persistent scopes + CLI flags) from highest to lowest authority, and explain how `CLAUDE.md` resolution differs.
2. **Flashcard 2:** What exact exit code must a shell `PreToolUse` hook return in Claude Code to deterministically block a tool call, and where should it write the explanation?
3. **Scenario Prompt:** Your `CI` pipeline runs `claude -p "Review PR" --output-format stream-json` inside a shared corporate runner that has access to internal artifact registries. Two things are wrong with this setup—what are they, and how do you fix them?
4. **Teach-Back Prompt:** Explain in 2–3 plain sentences when to choose a `SKILL.md` Skill instead of putting instructions in root `./CLAUDE.md` or `.claude/rules/*.md`.
5. **Debug Prompt:** Two developers want to run independent Claude Code sessions simultaneously on different branches of the same local repository clone without overwriting each other's files. Which CLI flag solves this?

### Active Recall Answer Key

1. **Answer 1:** For `settings.json`, the 5 runtime layers are **1. Enterprise Managed Policy** (`managed-settings.json`, highest) > **2. CLI Session Flags** (`--settings`, `--permission-mode`) > **3. Local Project Overrides** (`.claude/settings.local.json`) > **4. Shared Project Config** (`.claude/settings.json`) > **5. User Global Config** (`~/.claude/settings.json`, lowest), with **`deny` always winning**. By contrast, `CLAUDE.md` uses **directory-walk concatenation** (broadest to narrowest, with subdirectory `CLAUDE.md` files loaded on demand and soft recency weighting) rather than hard programmatic override.
2. **Answer 2:** Return **exit code `2`** and write the rejection reason to **`stderr`**.
3. **Answer 3:** (1) `stream-json` in `-p` mode requires **`--verbose`**; (2) an unattended `CI` job on a shared runner needs an explicit non-interactive permission mode such as **`--permission-mode dontAsk`** paired with an `allow` list in `.claude/settings.json` (so it neither hangs prompting nor runs unrestricted).
4. **Answer 4:** `./CLAUDE.md` loads into every session unconditionally, and `.claude/rules/*.md` auto-loads whenever matching `paths:` files are touched. Use `SKILL.md` for multi-step, portable domain workflows (optionally with `scripts/` and `references/`, and `context: fork` when isolation is needed) so only lightweight metadata loads at startup and full instructions load on demand.
5. **Answer 5:** **`--worktree` (`-w`)**, which creates an isolated Git worktree for each parallel session.

---

## 10. Mastery Checklist & Remediation

- [ ] ✅ **Surfaces & Precedence:** I can name all 5 surfaces (`CLI`, desktop, `IDE`, web, mobile), the 5 runtime layers for `settings.json` (4 persistent scopes + CLI session flags: `Enterprise > CLI Flags > Local > Project > User`, `deny` always wins), and how `CLAUDE.md` directory-walk concatenation differs. *(If missed, review [Section 3](#3-core-mental-model-five-surfaces-config-precedence--extension-layers).)*
- [ ] ✅ **Permission Modes:** I know all 6 permission modes (`default`, `acceptEdits`, `plan`, `auto`, `dontAsk`, `bypassPermissions`) and when `dontAsk` vs. `bypassPermissions` is safe. *(If missed, review [Section 4.1](#41-claude-code-operation-memory-hygiene-plan-mode-and-permission-modes).)*
- [ ] ✅ **Headless `CI` & Sessions:** I use `-p` with `--output-format json` or `stream-json --verbose`, `--allowedTools` vs. `--tools`, `/clear` vs. `/compact`, and `--worktree` for parallel branches. *(If missed, review [Section 4.1](#41-claude-code-operation-memory-hygiene-plan-mode-and-permission-modes) and [Section 5](#5-progressive-worked-examples-cli-json--python-312).)*
- [ ] ✅ **Extension Selection & Authoring:** I can choose and author **Hook** (exit code `2`), **Skill** (`SKILL.md`, including `context: fork`), **Rules** (`.claude/rules/*.md` + `paths:`), **Subagent** (`.claude/agents/*.md`), **Slash Command** (`.claude/commands/*.md` + `$ARGUMENTS`), `.mcp.json`, and **Plugin** (`.claude-plugin/plugin.json`). *(If missed, review [Section 4.2](#42-claude-code-customization-and-extension-hooks-rules-skills-subagents-and-plugins) and [Section 5](#5-progressive-worked-examples-cli-json--python-312).)*

---

## 11. Sources & Version Notes

*Verified against `RESEARCH/SOURCE-LEDGER.md` and `Exam-Blueprint.md` (`CCDV-F v1.1`) on `2026-12-01`.*

- **Official requirement (`CCDV-F v1.1`):** Domain 3 (`8%`, ~5 scored items) covers `Claude Code Operation` and `Claude Code Customization and Extension` — [CCDV-F Exam Blueprint](../Exam-Blueprint.md).
- **Officially documented behavior:** `settings.json` precedence (4 persistent scopes + CLI session flags, `deny` wins), `CLAUDE.md` directory-walk concatenation, 6 permission modes, Hooks (exit code `2`), Skills (`SKILL.md` and `context: fork`), Rules (`.claude/rules/`), Subagents (`.claude/agents/*.md`), Slash Commands (`$ARGUMENTS`), `--worktree`, `-p` headless mode (`--allowedTools`, `--tools`), and Plugins — [Claude Code Official Documentation](https://code.claude.com/docs/en/).
- **Official training & applied workflows:** Official Anthropic courses on Claude Code and `MCP` — [Claude Academy](https://academy.claude.com).
- **Engineering best practice:** Keeping `./CLAUDE.md` lean, scoping language conventions with `paths:` globs, and packaging multi-repo workflows as versioned Plugins.
