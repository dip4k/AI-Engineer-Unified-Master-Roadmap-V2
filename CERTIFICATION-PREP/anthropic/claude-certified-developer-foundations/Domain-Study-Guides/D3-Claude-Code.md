# 💻 Domain 3: Claude Code (`8%`)

🎯 **Blueprint Target:** ~5 of 60 scored items · 🔑 **Named Skills (`v1.1`):** `Claude Code Operation`, `Claude Code Customization and Extension` · 📚 **Core Module:** [M12](../../../../12-CODING-AGENTS-AND-AI-SDLC/README.md)

---

## 1. Exam Scope & Objective Coverage Map

Domain 3 accounts for **8% of scored items** (~5 of 60 scored questions on `CCDV-F v1.1`). Although it is one of the smaller domains by weight, its questions are highly concrete: you must know the exact four-tier precedence hierarchy for `settings.json` and `CLAUDE.md`, all six permission modes, headless Continuous Integration (`CI`) flags, and how to choose among a Hook, Skill, Rules file, Subagent, Slash Command, and Plugin.

| `v1.1` Named Skill | Study Guide Section | Scenario Bank (`Scenarios.md`) | Artifact Diagnostics (`Diagnostics.md`) | Question Bank (`Questions.md`) |
|---|---|---|---|---|
| **1. Claude Code Operation** | [Section 3](#3-core-mental-model), [Section 4.1](#41-claude-code-operation), [Section 6](#6-decision-frameworks--constraint-flip-scenarios) | [`S10`](../Scenario-Bank/Scenarios.md#s10--enterprise-policy-vs-developer-override-d31-precedence--permission-modes) | [`AD06`](../Artifact-Diagnostics/Diagnostics.md#ad06--claude-code-ci-job-hangs-waiting-for-approval-d31-d32-d83) | `Q12`, `Q13` |
| **2. Claude Code Customization and Extension** | [Section 4.2](#42-claude-code-customization-and-extension), [Section 5](#5-progressive-worked-examples-cli-json--python-312), [Section 7](#7-failure-modes--troubleshooting) | [`S11`](../Scenario-Bank/Scenarios.md#s11--packaging-team-migration-workflow-d32-extension-mechanism-selection) | [`AD06`](../Artifact-Diagnostics/Diagnostics.md#ad06--claude-code-ci-job-hangs-waiting-for-approval-d31-d32-d83) | `Q14` |

---

## 2. Prerequisites

Before studying Domain 3, make sure you are comfortable with:

- **Local vs. Remote Configuration (`SDLC`):** Understanding how team settings travel through your Software Development Life Cycle (`SDLC`) in Git versus personal files that stay on your own machine.
- **Git branches and worktrees:** Understanding why two concurrent edits in the same working directory conflict unless isolated in separate Git worktrees.
- **JavaScript Object Notation (`JSON`) and YAML Ain't Markup Language (`YAML`) frontmatter:** Reading `settings.json`, `.mcp.json`, and Markdown files with `---` YAML headers (`SKILL.md`, `.claude/rules/*.md`).
- **Basic shell exit codes:** Knowing that exit code `0` signals success while non-zero exit codes (specifically exit code `2` in Claude Code hooks) signal a deterministic block.

---

## 3. Core Mental Model

Claude Code is Anthropic's agentic coding harness operating across **five surfaces**: **Command Line Interface (`CLI`)**, **desktop app**, **Integrated Development Environment (`IDE`) extensions** (VS Code and JetBrains), **web**, and **mobile**.

Because multiple developers, local preferences, and corporate security teams share the same repository, configuration conflicts are inevitable. Claude Code separates **advisory memory** (`CLAUDE.md` and `.claude/rules/*.md`, which are loaded into the model's context window) from **machine-enforced configuration** (`settings.json`, which the harness enforces deterministically in code).

For **enforced settings**, Claude Code resolves conflicts through a **strict precedence hierarchy** (Enterprise Managed Policy at the top, User Global Config at the bottom, with single-session `CLI` flags sitting between Managed Policy and Local Project Overrides) combined with a **deny-wins** rule: an explicit `deny` in a higher tier can never be weakened by an `allow` in a lower tier. For **advisory memory**, `CLAUDE.md` files from broader scopes to narrower scopes are concatenated together into context, with more specific instructions taking practical priority when guidance conflicts.

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    ENT["1. Enterprise Policy\n(managed-settings.json &\nManaged CLAUDE.md - Highest)"] --> CLI["2. CLI Session Flags\n(--settings, --permission-mode\nSingle-Session Override)"]
    CLI --> LOCAL["3. Local Project Overrides\n(.claude/settings.local.json\n& CLAUDE.local.md - Gitignored)"]
    LOCAL --> PROJ["4. Shared Project Config\n(.claude/settings.json,\n./CLAUDE.md, .claude/CLAUDE.md)"]
    PROJ --> USER["5. User Global Config\n(~/.claude/settings.json &\n~/.claude/CLAUDE.md - Lowest)"]
```

### Configuration Files & Paths Inventory

In total, Claude Code uses **four configuration scopes** across **five file families**: (1) `CLAUDE.md` memory files, (2) `.claude/rules/*.md` modular rules, (3) `settings.json` / `managed-settings.json` enforced settings, (4) `MCP` configuration (`.mcp.json` / `~/.claude.json`), and (5) extension directories (`skills/`, `agents/`, `commands/`, and `.claude-plugin/plugin.json`).

| File / Directory | Scope | Exact Path(s) | Git Status | Purpose |
|---|---|---|---|---|
| **Managed `CLAUDE.md`** | Organization | **macOS:** `/Library/Application Support/ClaudeCode/CLAUDE.md`<br/>**Linux / WSL:** `/etc/claude-code/CLAUDE.md`<br/>**Windows:** `C:\Program Files\ClaudeCode\CLAUDE.md` | System-managed | Org-wide engineering standards and compliance instructions. |
| **Managed Settings** | Organization | **macOS:** `/Library/Application Support/ClaudeCode/managed-settings.json`<br/>**Linux / WSL:** `/etc/claude-code/managed-settings.json`<br/>**Windows:** `C:\Program Files\ClaudeCode\managed-settings.json`<br/>*(Also supports `managed-settings.d/*.json` drop-ins and OS MDM/Registry)* | System-managed | Non-overridable security `deny` rules, allowed `MCP` servers, and org policies. |
| **Local Project Settings** | Repo (Personal) | `./.claude/settings.local.json` | Gitignored | Your private per-repo permissions, local paths, and experimental hooks. |
| **Local Project Memory** | Repo (Personal) | `./CLAUDE.local.md` | Gitignored | Your personal per-repo notes (local DB URLs, personal sandbox workflows). |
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

### 4.1 Claude Code Operation

#### Memory Hygiene & Session Commands
Because `./CLAUDE.md` is loaded into **every** session's context window, keep it lean: store build/test commands, architecture invariants, and repository conventions rather than 400-line framework tutorials.

| Command / Flag | Purpose & When to Use |
|---|---|
| `/init` | Bootstraps a starter `./CLAUDE.md` by inspecting the repository's build, test, and lint setup. |
| `/clear` | Wipes conversation history when switching to an **unrelated** task so stale debugging context does not bias the next task. |
| `/compact` | Summarizes older turns in place to free context window space while continuing the **same** long task. |
| `/permissions` & `/mcp` | Inspects or updates active tool permissions and connected Model Context Protocol (`MCP`) servers mid-session. |
| `--continue` (`-c`) / `--resume` (`-r`) | Resumes the most recent session in the current directory (`--continue`) or lets you pick/specify a prior session ID (`--resume`). |
| `--worktree` (`-w`) | Spins up an isolated Git worktree so parallel Claude Code sessions can edit and test branches without file collisions. |
| `-p` (`--print`) | Runs **headless / non-interactive mode** for `CI` scripts (for example, `claude -p "Review diff" --output-format json`). |
| `--output-format stream-json --verbose` | Emits Newline-Delimited JSON (`NDJSON`) streaming events for automated dashboards and log parsers (`--verbose` is required whenever `stream-json` is paired with `-p`). |

#### Plan Mode and Just-In-Time Navigation (Safe Refactoring Workflow)
When you ask Claude Code to refactor an unfamiliar codebase, jumping straight into file edits risks breaking callers you have not seen yet. Instead, start in **`plan` mode** (read-only exploration), where Claude Code uses fast search tools such as `grep` and `glob` to retrieve relevant files just in time—without needing a heavy pre-indexed code tree—and presents a step-by-step change plan for your approval before switching to `acceptEdits`.

#### All Six Permission Modes

| Mode | Behavior | Safe Production / `CI` Use Case |
|---|---|---|
| `default` | Prompts the user before file edits and shell commands. | Interactive local development on sensitive repositories. |
| `acceptEdits` | Auto-approves file edits in the workspace; still prompts for shell commands. | Fast interactive refactoring where you still want to review shell commands. |
| `plan` | Read-only exploration and planning; blocks file writes and state-changing commands. | Architectural investigation, diff review, or onboarding onto an unfamiliar repo. |
| `auto` | Uses a background classifier to approve low-risk actions and block/prompt on risky ones. | Balanced autonomous local runs with classifier oversight. |
| `dontAsk` | Auto-denies any tool call not already pre-approved in `allow` rules (never prompts). | Unattended `CI` automation where only explicitly allowlisted tools may run. |
| `bypassPermissions` | Skips all permission prompts (`--dangerously-skip-permissions`). | **Only** inside ephemeral, isolated containers or sandboxed `CI` runners. |

---

### 4.2 Claude Code Customization and Extension

Choosing the wrong extension mechanism wastes context tokens or fails to enforce rules deterministically. For example, putting a 400-line Python guide in `./CLAUDE.md` pollutes every TypeScript session, while putting a security ban in `./CLAUDE.md` only advises the model instead of enforcing it.

| Mechanism | File / Manifest Location | Trigger & Context Behavior | Best Fit |
|---|---|---|---|
| **Skill** | `SKILL.md` (`YAML` frontmatter + instructions + optional `scripts/`/`references/`) | **Lazy-loaded:** only metadata loads at startup; full instructions load when relevant or invoked. | Portable, multi-step domain workflows or team runbooks shared across repos. |
| **Plugin** | `.claude-plugin/plugin.json` bundling skills, hooks, commands, agents, and `.mcp.json` | Versioned package installed across teams or marketplaces. | One-command distribution of a complete team toolkit across many repos. |
| **Rules File** | `.claude/rules/*.md` (supports `YAML` `paths:` globs) | Automatically loaded **only** when matching file paths are touched (or always if no `paths:` filter). | Path-scoped coding conventions (e.g., `paths: ["src/api/**/*.py"]`). |
| **Hook** | `.claude/settings.json` (`PreToolUse`, `PostToolUse`, `Stop`, `StopFailure`, `UserPromptSubmit`, `SessionStart`, `SessionEnd`, `PermissionRequest`, `PermissionDenied`, `Setup`, `PreSkillShellCommand`) | Deterministic execution via shell command, HTTP endpoint, `MCP` tool, or prompt/subagent evaluator; **exit code `2`** + `stderr` blocks the tool call. | Mandatory guardrails (block `git push --force`, auto-run formatter after edits). |
| **Subagent** | `.claude/agents/*.md` (`YAML` frontmatter: `tools`, `model`, `permissionMode`) | Runs in an isolated context window with restricted tools; returns a concise summary to parent. | Noisy codebase search, security audit, or parallel review without context bloat. |
| **Slash Command** | `.claude/commands/*.md` | Explicit `/command` invocation by the developer (supports `$ARGUMENTS`). | Repeatable user-triggered prompt shortcuts (e.g., `/release-notes`). |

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
    payload = json.load(sys.stdin)
    command = str(payload.get("tool_input", {}).get("command", ""))
    if "push --force" in command or "push -f" in command:
        print("Blocked: force-push is prohibited by repository policy.", file=sys.stderr)
        return 2  # Exit code 2 deterministically blocks the tool call in Claude Code.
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

#### 3. `SKILL.md` (Lazy-Loaded Team Workflow)
Place reusable runbooks in `.claude/skills/db-migration/SKILL.md`:

```markdown
---
name: db-migration
description: Safe schema migration workflow with dry-run validation and rollback script generation.
---
# Database Migration Runbook
1. Generate a reversible migration script in `migrations/`.
2. Run `python -m unittest tests/test_migrations.py` before proposing completion.
3. Never run destructive `DROP TABLE` statements without an explicit human approval ticket.
```

#### 4. `.claude-plugin/plugin.json` (Versioned Team Distribution)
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

### Constraint-Flip Scenarios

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
| Developer's `.claude/settings.local.json` `allow` rule fails to permit `curl \| bash` | Enterprise Managed Policy contains an explicit `deny` rule | `/permissions` output and Enterprise Managed Policy config | Precedence is Enterprise > Local > Project > User, and **deny always wins** | Respect the organization-wide `deny` rule or request an Enterprise policy exception | Thinking local `.claude/settings.local.json` overrides Enterprise `deny` |
| Claude ignores Python style rules or wastes 5,000 tokens on React tasks | 400-line Python guide was placed in root `./CLAUDE.md` | `./CLAUDE.md` size and token usage | Root `CLAUDE.md` loads unconditionally on every session | Move Python rules to `.claude/rules/python.md` with `paths: ["**/*.py"]` | Putting language-specific guides in root `CLAUDE.md` |
| Hook script runs, prints error, yet Claude still executes the blocked command | Hook exited with code `1` (or `0`) instead of exit code `2` | Hook script return code and `stderr` | In Claude Code, **exit code `2`** is required to block a `PreToolUse` call | Return exit code `2` and write the block reason to `stderr` | Returning exit code `1` and expecting a deterministic block |

---

## 8. What Candidates Commonly Confuse

| Concept A | Concept B | Difference | How to identify in a scenario | Memory aid |
|---|---|---|---|---|
| **`/clear`** | **`/compact`** | `/clear` wipes history for an unrelated new task; `/compact` summarizes older turns to continue the *same* task. | Look for *"switching to an unrelated task"* (`/clear`) vs. *"continuing a long debugging session"* (`/compact`). | Use `/clear` when starting a new task, and `/compact` when continuing the same long task. |
| **`dontAsk`** | **`bypassPermissions`** | `dontAsk` auto-denies anything not in `allow` (safe allowlist); `bypassPermissions` approves everything with zero prompts. | Look for *"only pre-approved tools in CI"* (`dontAsk`) vs. *"ephemeral sandboxed container"* (`bypassPermissions`). | `dontAsk` enforces an explicit allowlist, whereas `bypassPermissions` is safe only inside an isolated sandbox. |
| **Skill (`SKILL.md`)** | **Rules (`.claude/rules/*.md`)** | Skills are lazy-loaded domain workflows; Rules auto-load based on `paths:` file globs. | Look for *"multi-step runbook/scripts"* (Skill) vs. *"conventions when editing `src/api/**`"* (Rules). | Skills are on-demand workflows, while Rules are path-scoped conventions that load automatically. |
| **`CLAUDE.md`** | **Hook (`.claude/settings.json`)** | `CLAUDE.md` is advisory prompt context; Hooks are deterministic code/commands (exit code `2` blocks). | Look for *"must never execute"* or *"mandatory enforcement"* (Hook). | `CLAUDE.md` advises the model, whereas Hooks enforce rules deterministically in code. |
| **`~/.claude/settings.json`** | **`~/.claude.json`** | `~/.claude/settings.json` holds user global preferences, permissions, and hooks; `~/.claude.json` holds internal CLI state, auth, and user/local `MCP` servers. | Look for *"global permissions/hooks"* (`settings.json`) vs. *"user-scoped `MCP` server or auth state"* (`~/.claude.json`). | **`settings.json` = preferences; `.claude.json` = state & user `MCP`.** |
| **`./CLAUDE.md`** | **`./CLAUDE.local.md`** | `./CLAUDE.md` is committed and shared with the team; `./CLAUDE.local.md` is gitignored for personal repo-specific notes. | Look for *"team build/test conventions"* (`CLAUDE.md`) vs. *"personal local ports or private notes"* (`CLAUDE.local.md`). | **`CLAUDE.md` = team; `CLAUDE.local.md` = personal.** |
| **Slash Command** | **Plugin** | Slash Command (`.claude/commands/*.md`) is a single repo-local `/shortcut`; Plugin (`.claude-plugin/plugin.json`) packages skills, hooks, commands, and `.mcp.json` across repos. | Look for *"distribute across 12 team repos"* (Plugin). | **Command = one shortcut; Plugin = versioned bundle.** |

---

## 9. Active Recall, Flashcards & Teach-Back Prompts

🧠 **Active Recall Check:** Answer these **before** checking the answer key below.

1. **Flashcard 1:** List the four-tier `settings.json` / `CLAUDE.md` precedence hierarchy from highest to lowest authority.
2. **Flashcard 2:** What exact exit code must a shell `PreToolUse` hook return in Claude Code to deterministically block a tool call, and where should it write the explanation?
3. **Scenario Prompt:** Your `CI` pipeline runs `claude -p "Review PR" --output-format stream-json` inside a shared corporate runner that has access to internal artifact registries. Two things are wrong with this setup—what are they, and how do you fix them?
4. **Teach-Back Prompt:** Explain in 2–3 plain sentences when to choose a `SKILL.md` Skill instead of putting instructions in root `./CLAUDE.md` or `.claude/rules/*.md`.
5. **Debug Prompt:** Two developers want to run independent Claude Code sessions simultaneously on different branches of the same local repository clone without overwriting each other's files. Which CLI flag solves this?

### Active Recall Answer Key

1. **Answer 1:** **1. Enterprise Managed Policy** (highest) > **2. Local Project Overrides** (`.claude/settings.local.json`, `CLAUDE.local.md`) > **3. Shared Project Config** (`.claude/settings.json`, `./CLAUDE.md`) > **4. User Global Config** (`~/.claude/settings.json`, `~/.claude/CLAUDE.md`, lowest).
2. **Answer 2:** Return **exit code `2`** and write the rejection reason to **`stderr`**.
3. **Answer 3:** (1) `stream-json` in `-p` mode requires **`--verbose`**; (2) an unattended `CI` job on a shared runner needs an explicit non-interactive permission mode such as **`--permission-mode dontAsk`** paired with an `allow` list in `.claude/settings.json` (so it neither hangs prompting nor runs unrestricted).
4. **Answer 4:** `./CLAUDE.md` loads into every session unconditionally, and `.claude/rules/*.md` auto-loads whenever matching `paths:` files are touched. Use `SKILL.md` for multi-step, portable domain workflows (optionally with `scripts/` and `references/`) so only lightweight metadata loads at startup and full instructions load on demand.
5. **Answer 5:** **`--worktree` (`-w`)**, which creates an isolated Git worktree for each parallel session.

---

## 10. Mastery Checklist & Remediation

- [ ] ✅ **Surfaces & Precedence:** I can name all 5 surfaces (`CLI`, desktop, `IDE`, web, mobile) and the 4-tier precedence hierarchy (`Enterprise > Local > Project > User`, deny-wins). *(If missed, review [Section 3](#3-core-mental-model).)*
- [ ] ✅ **Permission Modes:** I know all 6 permission modes (`default`, `acceptEdits`, `plan`, `auto`, `dontAsk`, `bypassPermissions`) and when `dontAsk` vs. `bypassPermissions` is safe. *(If missed, review [Section 4.1](#41-claude-code-operation).)*
- [ ] ✅ **Headless `CI` & Sessions:** I use `-p` with `--output-format json` or `stream-json --verbose`, `/clear` vs. `/compact`, and `--worktree` for parallel branches. *(If missed, review [Section 4.1](#41-claude-code-operation) and [Section 5](#5-progressive-worked-examples-cli-json--python-312).)*
- [ ] ✅ **Extension Selection & Authoring:** I can choose and author **Hook** (exit code `2`), **Skill** (`SKILL.md`), **Rules** (`.claude/rules/*.md` + `paths:`), **Subagent** (`.claude/agents/*.md`), **Slash Command** (`.claude/commands/*.md`), `.mcp.json`, and **Plugin** (`.claude-plugin/plugin.json`). *(If missed, review [Section 4.2](#42-claude-code-customization-and-extension) and [Section 5](#5-progressive-worked-examples-cli-json--python-312).)*

---

## 11. Sources & Version Notes

*Verified against `RESEARCH/SOURCE-LEDGER.md` and `Exam-Blueprint.md` (`CCDV-F v1.1`) on `2026-12-01`.*

- **Official requirement (`CCDV-F v1.1`):** Domain 3 (`8%`, ~5 scored items) covers `Claude Code Operation` and `Claude Code Customization and Extension` — [CCDV-F Exam Blueprint](../Exam-Blueprint.md).
- **Officially documented behavior:** Settings precedence, 6 permission modes, Hooks (exit code `2`), Skills (`SKILL.md`), Rules (`.claude/rules/`), Subagents, `--worktree`, `-p` headless mode, and Plugins — [Claude Code Official Documentation](https://code.claude.com/docs/en/).
- **Engineering best practice:** Keeping `./CLAUDE.md` lean, scoping language conventions with `paths:` globs, and packaging multi-repo workflows as versioned Plugins.
