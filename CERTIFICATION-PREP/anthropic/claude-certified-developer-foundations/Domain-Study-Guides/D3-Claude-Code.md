# Domain 3: Claude Code (`8%`)

**Blueprint Target:** ~5 of 60 scored items · **Named Skills (`v1.1`):** `Claude Code Operation`, `Claude Code Customization and Extension` · **Core Module:** [M12](../../../../12-CODING-AGENTS-AND-AI-SDLC/README.md)

---

## 1. Why This Domain Matters

Claude Code is Anthropic's agentic coding harness operating across five surfaces: **Command Line Interface (`CLI`)**, **desktop app**, **Integrated Development Environment (`IDE`) extensions** (VS Code / JetBrains), **web**, and **mobile**. Even though Domain 3 is `8%` of the exam, its questions are highly specific: you must know the exact precedence order for `settings.json` and `CLAUDE.md`, all six permission modes, headless Continuous Integration (`CI`) flags, and when to choose a Hook, Skill, Rules file, Subagent, Slash Command, or Plugin.

---

## 2. Claude Code Operation, Precedence, & Permission Modes

### Configuration & Memory Precedence Hierarchy

Claude Code merges `settings.json` and `CLAUDE.md` files from highest to lowest authority so organization-wide security and compliance guardrails cannot be weakened by local developer settings:

```mermaid
flowchart TB
    ENT["1. Enterprise Managed Policy (Highest - Organization Enforced)"] --> LOCAL["2. Local Project Overrides (.claude/settings.local.json and CLAUDE.local.md - Gitignored)"]
    LOCAL --> PROJ["3. Shared Project Config (.claude/settings.json and ./CLAUDE.md - Committed to Git)"]
    PROJ --> USER["4. User Global Config (~/.claude/settings.json and ~/.claude/CLAUDE.md - Lowest)"]
```

- **Deny-wins safety:** Explicit `deny` rules in higher-precedence `settings.json` layers always block matching tools or commands, even if a lower layer specifies `allow`.
- **CLAUDE.md loading:** Keep `./CLAUDE.md` concise and focused on repository commands, architecture invariants, and style rules; avoid dumping entire API docs into it because it loads into every session's context.

### Session Management & Headless CI Flags

| Command / Flag | Purpose & When to Use |
|---|---|
| `/init` | Bootstraps a starter `./CLAUDE.md` by inspecting the repository's build, test, and lint setup. |
| `/clear` | Wipes conversation history when switching to an unrelated task so stale context does not pollute the next task. |
| `/compact` | Summarizes older turns in place to free context window space while preserving key decisions on a long task. |
| `/permissions` & `/mcp` | Inspects or updates active tool permissions and connected Model Context Protocol (`MCP`) servers mid-session. |
| `--continue` (`-c`) / `--resume` (`-r`) | Resumes the most recent session in the current directory (`--continue`) or lets you pick/specify a prior session ID (`--resume`). |
| `--worktree` (`-w`) | Spins up an isolated Git worktree so parallel Claude Code sessions can edit and test branches without file collisions. |
| `-p` (`--print`) | Runs **headless / non-interactive mode** for CI/CD scripts (e.g., `claude -p "Review diff" --output-format json`). |
| `--output-format stream-json --verbose` | Emits newline-delimited JSON (`NDJSON`) streaming events for automated dashboards and log parsers (`--verbose` is required with `stream-json` in `-p` mode). |

### All Six Permission Modes

| Mode | Behavior | Safe Production / CI Use Case |
|---|---|---|
| `default` | Prompts the user before file edits and shell commands. | Interactive local development on sensitive repositories. |
| `acceptEdits` | Auto-approves file edits in the workspace; still prompts for shell commands. | Fast interactive refactoring where you want to review commands. |
| `plan` | Read-only exploration and planning; blocks file writes and state-changing commands. | Architectural investigation, diff review, or onboarding onto an unfamiliar repo. |
| `auto` | Uses a background classifier to approve low-risk actions and block/prompt on risky ones. | Balanced autonomous local runs with classifier oversight. |
| `dontAsk` | Auto-denies any tool call not already pre-approved in `allow` rules (never prompts). | Unattended automation where only explicitly allowlisted tools may run. |
| `bypassPermissions` | Skips all permission prompts (`--dangerously-skip-permissions`). | **Only** inside ephemeral, isolated containers or sandboxed CI runners. |

---

## 3. Extension Authoring & Packaging Comparison

Choosing the wrong extension mechanism wastes context tokens or fails to enforce rules deterministically. Use the matrix below to match the team requirement to the exact file format:

| Mechanism | File / Manifest Location | Trigger & Context Behavior | Best Fit |
|---|---|---|---|
| **Skill** | `SKILL.md` (YAML frontmatter + instructions + optional `scripts/`/`references/`) | Lazy-loaded: only metadata loads at startup; full instructions load when relevant or invoked. | Portable, multi-step domain workflows or team runbooks shared across repos. |
| **Plugin** | `.claude-plugin/plugin.json` bundling skills, hooks, commands, agents, and `.mcp.json` | Versioned package installed across teams or marketplaces. | One-command distribution of a complete team toolkit. |
| **Rules File** | `.claude/rules/*.md` (supports YAML `paths:` globs) | Automatically loaded when matching file paths are touched (or always if no `paths:` filter). | Path-scoped coding conventions (e.g., `paths: ["src/api/**/*.py"]`). |
| **Hook** | `.claude/settings.json` (`PreToolUse`, `PostToolUse`, `Stop`, etc.) | Deterministic script execution; **exit code `2`** blocks the tool call and feeds stderr to Claude. | Mandatory guardrails (block `git push --force`, auto-run formatter after edits). |
| **Subagent** | `.claude/agents/*.md` (YAML frontmatter: `tools`, `model`, `permissionMode`) | Runs in an isolated context window with restricted tools; returns summary to parent. | Noisy codebase search, security audit, or parallel review without context bloat. |
| **Slash Command** | `.claude/commands/*.md` | Explicit `/command` invocation by the developer (supports `$ARGUMENTS`). | Repeatable user-triggered prompt shortcuts (e.g., `/release-notes`). |

---

## 4. Exam Distractor Traps & Constraint-Flip Twisters

### Exam Distractor Traps

- **Trap 1: `[Tempting Distractor]`** Put a mandatory company-wide ban on `curl | bash` inside `./CLAUDE.md` so developers cannot override it. **`-> [Why It Fails]`** `CLAUDE.md` is advisory prompt context (not deterministic enforcement) and sits below Enterprise Managed Policy. **`-> [Winning Answer]`** Enforce the ban in **Enterprise Managed Policy `settings.json`** (`deny` rule) or a deterministic **`PreToolUse` hook** returning exit code `2`.
- **Trap 2: `[Tempting Distractor]`** Enable `--dangerously-skip-permissions` (`bypassPermissions`) on a developer's daily laptop to speed up local coding. **`-> [Why It Fails]`** `bypassPermissions` removes all safety prompts on a machine with personal credentials, SSH keys, and production kubeconfigs. **`-> [Winning Answer]`** Use `acceptEdits` or `auto` locally, and reserve `bypassPermissions` strictly for **isolated CI containers/sandboxes**.
- **Trap 3: `[Tempting Distractor]`** Paste a 400-line Python FastAPI style guide directly into root `./CLAUDE.md` even though the repo is 80% React TypeScript. **`-> [Why It Fails]`** Root `CLAUDE.md` loads into every session, wasting tokens and diluting attention on React tasks. **`-> [Winning Answer]`** Move the FastAPI rules into `.claude/rules/fastapi.md` with a **`paths: ["backend/**/*.py"]`** frontmatter filter.
- **Trap 4: `[Tempting Distractor]`** Run `claude -p "Review PR" --output-format stream-json` without `--verbose` in a CI script. **`-> [Why It Fails]`** In headless `-p` mode, `stream-json` requires `--verbose` to emit full streaming JSON lines. **`-> [Winning Answer]`** Pass **`claude -p "Review PR" --output-format stream-json --verbose`** (or `--output-format json` for a single final JSON object).
- **Trap 5: `[Tempting Distractor]`** Copy-paste five `.claude/commands/*.md` files, two hooks, and an `.mcp.json` manually into 12 microservice repositories. **`-> [Why It Fails]`** Manual copying drifts across repos and is hard to version or upgrade. **`-> [Winning Answer]`** Bundle them into a **Plugin** (`.claude-plugin/plugin.json`) for versioned team distribution.

### What If the Constraint Flips?

1. **Flip 1 — Unattended CI With Strict Allowlist:** *If* a CI job runs without a human at the keyboard *and* must never touch any unapproved tool (instead of running in an isolated disposable container), **flip from `bypassPermissions` to `dontAsk`** with an explicit `allow` list in `.claude/settings.json`.
2. **Flip 2 — Same-Repo Parallel Tasks:** *If* you need Claude Code to implement a feature on `branch-a` while simultaneously reviewing a bugfix on `branch-b` in the same repo, **launch with `--worktree`** so each session has an isolated working tree.
3. **Flip 3 — Task Switch vs. Long Single Task:** *If* you finish debugging auth and start an unrelated database migration in the same terminal, **run `/clear`** (not `/compact`) so auth history does not bias migration decisions.

---

## 5. Readiness Checklist

- [ ] I can list all 5 surfaces (`CLI`, desktop, `IDE`, web, mobile) and the 4-tier precedence hierarchy (Enterprise > Local > Project > User).
- [ ] I know all 6 permission modes (`default`, `acceptEdits`, `plan`, `auto`, `dontAsk`, `bypassPermissions`) and when each is safe.
- [ ] I use `-p` with `--output-format json` (or `stream-json --verbose`) for headless CI and `--worktree` for parallel branches.
- [ ] I can choose accurately among **Hook** (exit code `2`), **Skill** (`SKILL.md`), **Rules** (`.claude/rules/*.md` + `paths:`), **Subagent** (`.claude/agents/*.md`), **Slash Command** (`.claude/commands/*.md`), and **Plugin** (`.claude-plugin/plugin.json`).
