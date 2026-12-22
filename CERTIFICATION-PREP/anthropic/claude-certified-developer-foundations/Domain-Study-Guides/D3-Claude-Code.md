# 💻 Domain 3: Claude Code (`8%`)

🎯 **Blueprint Target:** ~5 of 60 scored items · 🔑 **Named Skills (`v1.1`):** `Claude Code Operation`, `Claude Code Customization and Extension` · 📚 **Core Module:** [M12](../../../../12-CODING-AGENTS-AND-AI-SDLC/README.md)

---

## 1. Exam Scope & Objective Coverage Map

Domain 3 accounts for **8% of scored items** (~5 of 60 scored questions on Claude Certified Developer — Foundations (`CCDV-F v1.1`)). It is compact, concrete, and high-yield—expect exact rules on these four areas:
- **⚙️ Config precedence:** Understand how the four persistent scopes and CLI session flags form five runtime layers for `settings.json`, where a `deny` rule always wins.
- **📚 Memory loading:** Know that `CLAUDE.md` files load via directory-walk concatenation from broadest to narrowest scope rather than a hard override.
- **🚦 Permission & CI controls:** Master all six permission modes and the headless Continuous Integration (`CI`) flags that keep automated runs safe and reproducible.
- **🧩 Extension choice:** Choose accurately among a Hook, Skill, Rules file, Subagent, Slash Command, and Plugin based on deterministic enforcement and sharing needs.

| `v1.1` Named Skill | Study Guide Section | Scenario Bank (`Scenarios.md`) | Artifact Diagnostics (`Diagnostics.md`) | Question Bank (`Questions.md`) |
|---|---|---|---|---|
| **1. Claude Code Operation** | [Section 3](#3-core-mental-model-five-surfaces-config-precedence--extension-layers), [Section 4.1](#41-claude-code-operation-memory-hygiene-plan-mode-and-permission-modes), [Section 6](#6-decision-frameworks--constraint-flip-scenarios) | [`S10`](../Scenario-Bank/Scenarios.md#s10--enterprise-policy-vs-developer-override-d31-precedence--permission-modes) | [`AD06`](../Artifact-Diagnostics/Diagnostics.md#ad06--claude-code-ci-job-hangs-waiting-for-approval-d31-d32-d83) | [`Q12`](../Question-Bank/Questions.md#q12--d31), [`Q13`](../Question-Bank/Questions.md#q13--d31) |
| **2. Claude Code Customization and Extension** | [Section 4.2](#42-claude-code-customization-and-extension-hooks-rules-skills-subagents-and-plugins), [Section 5](#5-progressive-worked-examples-cli-json--python-312), [Section 7](#7-failure-modes--troubleshooting) | [`S11`](../Scenario-Bank/Scenarios.md#s11--packaging-team-migration-workflow-d32-extension-mechanism-selection) | [`AD06`](../Artifact-Diagnostics/Diagnostics.md#ad06--claude-code-ci-job-hangs-waiting-for-approval-d31-d32-d83) | [`Q14`](../Question-Bank/Questions.md#q14--d32) |

---

## 2. Prerequisites & Exam Focus

Before studying Domain 3, make sure you are comfortable with Git branches and worktrees, `JSON` and `YAML` frontmatter (`SKILL.md`, `.claude/rules/*.md`), and shell exit codes. Because Claude Code runs directly in developer terminals and automated pipelines, small configuration mistakes can either silently stall a `CI` job or leave security guardrails unenforced. On `CCDV-F`, this domain tests **exact operational mechanics**: five-layer `settings.json` precedence where `deny` always wins, all six permission modes (especially `dontAsk` versus `bypassPermissions`), deterministic hook blocking via exit code `2` and `stderr`, headless `-p`, `--bare`, and `--output-format stream-json --verbose` flags, `context: fork` skills, `paths:` rules, and `.mcp.json` versus `~/.claude.json`.

---

## 3. Core Mental Model: Five Surfaces, Config Precedence & Extension Layers

Claude Code is Anthropic's agentic coding harness operating across **five surfaces**: **Command Line Interface (`CLI`)**, **desktop app**, **Integrated Development Environment (`IDE`) extensions** (VS Code and JetBrains), **web**, and **mobile**.

| Surface | Execution Environment & Local Access | Configuration & MCP Behavior | Best-Fit Workflow, Approval UX & Handoff |
|---|---|---|---|
| **`CLI` (`claude`)** | Runs locally in your terminal with full local filesystem, shell, and `Git` worktree access. | Reads all 5 runtime layers (`managed-settings.json` through `~/.claude/settings.json`), `CLAUDE.md`, `.mcp.json` (`stdio` and HTTP), and hooks. | Serves as the primary surface for local engineering, terminal inline prompts, `CI/CD` (`-p --bare --permission-mode dontAsk`), `--worktree` (`-w`) parallel branches, and `--continue` or `--resume`. |
| **Desktop App** | Runs as a local workstation app with visual diff and session management. | Shares local repository `.claude/` rules, `CLAUDE.md`, and local or remote `MCP` servers. | Supports interactive multi-session reviews with native diff-review cards, permission dialogs, and a unified sidebar for parallel worktrees and background tasks. |
| **`IDE` (VS Code / JetBrains)** | Runs embedded inside your editor with live selection, diagnostics, and open-tab context. | Inherits repository `CLAUDE.md`, `.claude/settings.json`, and project `MCP` tools. | Provides inline editor diff hunks, gutter accept or reject controls, `IDE` permission prompts, and handoff or resume with terminal sessions. |
| **Web (`claude.ai/code`)** | Runs in a cloud-hosted sandboxed container cloned from your connected `Git` repository. | Reads committed repository `CLAUDE.md`, `.claude/`, and remote HTTP `MCP` servers; it **does not read `~/.claude/`**, `localhost` `stdio` tools, or gitignored `CLAUDE.local.md` and `settings.local.json`. | Supports asynchronous background tasks on remote branches (independent of your laptop), web UI PR previews, and pulling sessions locally via `claude --resume`. |
| **Mobile (iOS / Android)** | Runs as a companion app connected to your cloud-hosted web sessions. | Shares cloud session state and committed repository context, with no local workstation filesystem or local `stdio` `MCP` access. | Provides push and in-app approval cards to review diffs, monitor progress, or kick off remote background tasks on the go before continuing on `CLI` or `IDE`. |

Because multiple developers, local preferences, and corporate security teams share the same repository, configuration conflicts are inevitable. Claude Code separates **advisory memory** (`CLAUDE.md` and `.claude/rules/*.md`, which are loaded into the model's context window) from **machine-enforced configuration** (`settings.json`, which the harness enforces deterministically in code).

| Config Type | Resolution Rule | Precedence & Key Detail |
|---|---|---|
| **⚙️ Enforced Settings (`settings.json`)** | Applies a strict **5-layer** programmatic override (**4 persistent scopes plus CLI flags**). | Enterprise Managed Policy sits at the top, and User Global Config sits at the bottom, while single-session `CLI` flags sit between Managed Policy and Local Project Overrides. **Deny always wins:** a `deny` in a higher tier can never be weakened by an `allow` in a lower tier. |
| **📚 Advisory Memory (`CLAUDE.md`)** | Uses **directory-walk concatenation** rather than a hard override. | Loads from broadest scope to narrowest scope, with subdirectory `CLAUDE.md` files loaded on demand and soft recency weighting. |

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

In total, Claude Code uses **four persistent configuration scopes** across **five file families**. Single-session `CLI` flags add a fifth layer for **five runtime layers** on `settings.json`. The five file families are `CLAUDE.md` memory files, `.claude/rules/*.md` modular rules, and `settings.json` / `managed-settings.json` enforced settings. The remaining two families are `MCP` configuration (`.mcp.json` / `~/.claude.json`) and extension directories (`skills/`, `agents/`, `commands/`, and `.claude-plugin/plugin.json`).

- **Enterprise Managed Policy (Organization, System-Managed):**
  - **Managed `CLAUDE.md`:** Located at `/Library/Application Support/ClaudeCode/CLAUDE.md` on macOS, `/etc/claude-code/CLAUDE.md` on Linux or Windows Subsystem for Linux (`WSL`), and `C:\Program Files\ClaudeCode\CLAUDE.md` on Windows, this system-managed file stores organization-wide engineering standards and compliance instructions.
  - **Managed Settings:** Located at `/Library/Application Support/ClaudeCode/managed-settings.json` on macOS, `/etc/claude-code/managed-settings.json` on Linux or `WSL`, and `C:\Program Files\ClaudeCode\managed-settings.json` on Windows (with support for `managed-settings.d/*.json` drop-ins and OS Mobile Device Management (`MDM`) or Registry policies), this system-managed file enforces non-overridable security `deny` rules, allowed `MCP` servers, and organization policies.
- **Project Scope (Repository-Level):**
  - **Local Project Settings (`./.claude/settings.local.json`, gitignored):** Stores your private per-repository permissions, local paths, and experimental hooks.
  - **Local Project Memory (`./CLAUDE.local.md`, gitignored):** Stores your personal per-repository notes, such as local database (`DB`) URLs and personal sandbox workflows.
  - **Shared Project Settings (`./.claude/settings.json`, committed):** Stores team-shared `allow` and `deny` permissions, hooks, and project environment variables.
  - **Shared Project Memory (`./CLAUDE.md` or `./.claude/CLAUDE.md`, committed):** Stores repository-wide build and test commands, architecture invariants, and conventions, alongside subdirectory `CLAUDE.md` files that load on demand.
  - **Project `MCP` Config (`./.mcp.json`, committed):** Defines project-shared `MCP` servers for all developers and `CI` runners.
  - **Modular Rules (`./.claude/rules/*.md`, committed; or `~/.claude/rules/*.md` for personal use):** Stores topic- or path-scoped instructions using `paths:` YAML glob filters.
  - **Skills, Agents, and Commands (`./.claude/{skills,agents,commands}/`, committed; or `~/.claude/{skills,agents,commands}/` for personal use):** Stores reusable workflows (`SKILL.md`), isolated subagents, and `/slash` shortcuts.
  - **Plugin Manifest (`.claude-plugin/plugin.json`, distributed package):** Packages a versioned bundle of skills, hooks, commands, agents, and `.mcp.json` for distribution across multiple repositories.
- **User Scope (All Repositories, Local to User):**
  - **User Global Settings (`~/.claude/settings.json`, or `%USERPROFILE%\.claude\settings.json` on Windows):** Stores personal defaults across all projects, including your preferred model, theme, and personal hooks or permissions.
  - **User Global Memory (`~/.claude/CLAUDE.md`, or `%USERPROFILE%\.claude\CLAUDE.md` on Windows):** Stores personal coding preferences that apply across every repository you open.
  - **User State & Personal `MCP` (`~/.claude.json`, auto-managed directly in your home directory rather than inside `~/.claude/`):** Stores account authentication, trusted folder state, and user- or local-scoped `MCP` servers.

### When to Use What, Why, and Which to Prefer

Knowing all the paths is only half the battle; on the exam and in production, pick the **narrowest, cleanest file** for each job:

1. **Memory & Rules (`CLAUDE.md` vs. `.claude/rules/*.md`):** Put shared repo invariants in `./CLAUDE.md` (or `./.claude/CLAUDE.md` for a minimal root), personal repo notes in gitignored `./CLAUDE.local.md`, cross-repo preferences in `~/.claude/CLAUDE.md`, and path-specific guidelines in `./.claude/rules/*.md` with `paths:` globs so they load only when matching files are touched.
2. **Enforced Settings (`settings.json`):** Commit team `allow`/`deny` rules and mandatory hooks in `./.claude/settings.json`, test personal per-repo overrides in gitignored `./.claude/settings.local.json`, keep personal cross-repo defaults in `~/.claude/settings.json`, and reserve `managed-settings.json` for non-overridable IT/Security guardrails.
3. **`MCP` Config (`.mcp.json` vs. `~/.claude.json`):** Commit `./.mcp.json` for shared project and `CI` `MCP` servers, and use `~/.claude.json` (`claude mcp add --scope user` or `--scope local`) for personal `MCP` servers and CLI authentication or state—never confuse `~/.claude.json` with `~/.claude/settings.json`.
4. **Extensions (Repo vs. User vs. Plugin):** Store repo-specific extensions in `./.claude/{skills,agents,commands,rules}/`, personal cross-repo shortcuts in `~/.claude/...`, and multi-repo toolkits in a versioned Plugin (`.claude-plugin/plugin.json`).

---

## 4. Concepts & Technical Deep Dives

Now that you know where configuration files live and how precedence resolves conflicts, let's examine how Claude Code operates at runtime—from session commands and permission modes to its six customization and extension mechanisms.

### 4.1 Claude Code Operation: Memory Hygiene, Plan Mode, and Permission Modes

#### Memory Hygiene & Session Commands
Because `./CLAUDE.md` is loaded into **every** session's context window, keep it lean: store build/test commands, architecture invariants, and repository conventions rather than 400-line framework tutorials.

- **`/init`:** Bootstraps a starter `./CLAUDE.md` by inspecting the repository's build, test, and lint setup so every session begins with accurate project commands without manual boilerplate.
- **`/clear`:** Wipes conversation history when switching to an **unrelated** task so stale debugging context does not bias the next task.
- **`/compact`:** Summarizes older turns in place to free context window space while continuing the **same** long task.
- **`/permissions`, `/mcp`, `/context`, `/cost`, and `/model`:** Inspects or updates active tool permissions, connected `MCP` servers, context-window usage, session cost, or the active Claude model mid-session.
- **`--continue` (`-c`) and `--resume` (`-r`):** Resumes the most recent session in the current directory (`--continue`), opens an interactive picker (`--resume` with no argument), or resumes by **session ID**, **`/rename` name**, or **`.jsonl` transcript path** (pair with `--from-pr <num|url>` for PR-linked sessions). On a shared `CI` runner where multiple jobs reuse the same checkout directory, always extract `session_id` from `--output-format json` and pass `--resume <session_id>` instead of `--continue`.
- **`--worktree` (`-w`):** Spins up an isolated Git worktree so parallel Claude Code sessions can edit and test branches without file collisions.
- **`-p` (`--print`):** Runs **headless, non-interactive mode** for Continuous Integration (`CI`) scripts (for example, `claude -p "Review diff" --output-format json`). Pair it with `--json-schema '{...}'` to enforce strict structured JSON output directly from the CLI.
- **`--fork-session`:** Branches a resumed session (`--resume <id|name|path> --fork-session`) into a new session ID without mutating the original conversation history.
- **`--bare`, `--max-turns`, and `--max-budget-usd`:** Hardens unattended `CI` runs: `--bare` skips local hooks, skills, plugins, and `CLAUDE.md` for reproducible execution, while `--max-turns` and `--max-budget-usd` cap agent loops and spend.
- **`--allowedTools`:** Auto-approves matching tool patterns for the session without prompting (for example, `--allowedTools "Read,Bash(python -m unittest *)"`).
- **`--tools`:** Restricts which built-in tools exist in the session at all (for example, `--tools "Read,Grep,Glob"` disables `Edit` and `Bash`).
- **`--output-format stream-json --verbose`:** Emits Newline-Delimited JSON (`NDJSON`) streaming events for automated dashboards and log parsers. You must include `--verbose` whenever `stream-json` is paired with `-p`.

#### Plan Mode and Just-In-Time Navigation (Safe Refactoring Workflow)
Jumping straight into edits on an unfamiliar codebase risks breaking callers you have not seen yet. Use a two-step safe workflow:
1. **🗺️ Start in `plan` mode (read-only):** Claude Code uses fast `grep` and `glob` searches just in time—no heavy pre-indexed code tree required.
2. **✅ Approve, then switch to `acceptEdits`:** Review the step-by-step change plan before allowing any file writes.

#### All Six Permission Modes

Set the active permission mode with `--permission-mode <mode>`, persist a default via `permissions.defaultMode` in `settings.json`, or cycle interactively with `Shift+Tab`.

> **🔒 Security Boundary — No Repo Self-Escalation**
> **`permissions.defaultMode: "auto"` and `"bypassPermissions"` are ignored in project or local `.claude/settings.json` / `.claude/settings.local.json`.** Configure them only at the user or managed-policy level so a cloned repository cannot silently escalate its own permissions.

> **⚖️ `auto` vs. `dontAsk`**
> - **`auto`:** Delegates approval to a background classifier that evaluates action risk.
> - **`dontAsk`:** Uses zero classifier judgment and strictly denies every tool call missing from your explicit `allow` list.

- **`default`:** Prompts the user before file edits and shell commands. Use this mode for interactive local development on sensitive repositories.
- **`acceptEdits`:** Auto-approves file edits in the workspace while still prompting for shell commands. Use this mode for fast interactive refactoring where you still want to review shell commands.
- **`plan`:** Restricts the session to read-only exploration and planning, blocking file writes and state-changing commands. Use this mode for architectural investigation, diff review, or onboarding onto an unfamiliar repository.
- **`auto`:** Uses a background classifier to approve low-risk actions and block or prompt on risky ones. Use this mode for balanced autonomous local runs with classifier oversight.
- **`dontAsk`:** Auto-denies any tool call not already pre-approved in `allow` rules and never prompts. Use this mode for unattended `CI` automation where only explicitly allowlisted tools may run; on an untrusted `CI` folder, pass allow rules via `--allowedTools` or user or managed settings because repository-level allow rules are ignored until the folder is trusted.
- **`bypassPermissions`:** Skips all permission prompts (also available via `--dangerously-skip-permissions`). Use this mode **only** inside ephemeral, isolated containers or sandboxed `CI` runners.

> 🔑 **SDK & CLI Precedence Note:** In `claude-agent-sdk`, these exact modes map to `ClaudeAgentOptions(permission_mode="...")`. Deterministic `PreToolUse` hooks always run **before** `permission_mode`, so even `bypassPermissions` cannot override a `PreToolUse` `"deny"`.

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

**Why valid is better:** `-p` is the only valid non-interactive entrypoint. Flags like `--batch` and `CLAUDE_HEADLESS=true` do not exist. Adding `--bare` skips local hooks and `CLAUDE.md` for deterministic CI runs. Finally, `--permission-mode dontAsk` enforces strict allowlist least privilege instead of `bypassPermissions` on shared runners.

For how the five surfaces (`CLI`, Desktop, `IDE`, Web, and Mobile) differ in config access, approval UX, and worktree/background behavior, see the surfaces table in [Section 3](#3-core-mental-model-five-surfaces-config-precedence--extension-layers).

*Reference: [Claude Code Official Documentation](https://code.claude.com/docs/en/).*

---

### 4.2 Claude Code Customization and Extension: Hooks, Rules, Skills, Subagents, and Plugins

Choosing the wrong extension mechanism wastes context tokens or fails to enforce rules deterministically. For example, putting a 400-line Python guide in `./CLAUDE.md` pollutes every TypeScript session, while putting a security ban in `./CLAUDE.md` only advises the model instead of enforcing it.

| Mechanism | File / Manifest Location | Trigger & Context Behavior | Best Fit |
|---|---|---|---|
| **Skill** | Stored in `SKILL.md` using `YAML` frontmatter, instructions, and optional `scripts/` or `references/` directories. | **Lazy-loaded:** only metadata loads at startup, and full instructions load when relevant or invoked. Add `context: fork` to run in an isolated subagent context. | Best suited for portable, multi-step domain workflows or team runbooks shared across repositories. |
| **Plugin** | Defined by `.claude-plugin/plugin.json`, which bundles skills, hooks, commands, agents, and `.mcp.json`. | Packaged as a versioned bundle installed across teams or marketplaces. | Best suited for one-command distribution of a complete team toolkit across many repositories. |
| **Rules File** | Stored in `.claude/rules/*.md` and supports `YAML` `paths:` globs. | Automatically loaded **only** when matching file paths are touched, or always loaded if no `paths:` filter is set. | Best suited for path-scoped coding conventions (for example, `paths: ["src/api/**/*.py"]`). |
| **Hook** | Configured in `.claude/settings.json` (supporting `PreToolUse`, `PostToolUse`, `Stop`, `StopFailure`, `UserPromptSubmit`, `SessionStart`, `SessionEnd`, `PermissionRequest`, `PermissionDenied`, `Setup`, and `PreSkillShellCommand`). | Executes deterministically via a shell command, Hypertext Transfer Protocol (`HTTP`) endpoint, `MCP` tool, or prompt/subagent evaluator; **exit code `2`** with `stderr` blocks the tool call. | Best suited for mandatory guardrails, such as blocking `git push --force` or auto-running a formatter after edits. |
| **Subagent** | Defined in `.claude/agents/*.md` with `YAML` frontmatter for `tools`, `model`, and `permissionMode`. | Runs in an isolated context window with restricted tools and returns a concise summary to the parent. | Best suited for noisy codebase searches, security audits, or parallel reviews without context bloat. |
| **Slash Command** | Defined in `.claude/commands/*.md`. | Requires explicit `/command` invocation by the developer and supports `$ARGUMENTS`. | Best suited for repeatable user-triggered prompt shortcuts (for example, `/release-notes`). |

Three extension nuances appear frequently on the exam:
- **Forked & Human-Only Skills (`context: fork`, `disable-model-invocation: true`):** By default, a `SKILL.md` runs in your active conversation context and can be auto-triggered by Claude when its description matches. Adding `context: fork` executes the skill inside an isolated subagent context. Setting `disable-model-invocation: true` prevents Claude from starting a side-effecting workflow, such as a production release, on its own initiative. Engineers must invoke it explicitly via its slash command, and its body stays out of context until invoked.
- **Path-Scoped Monorepo Rules (`.claude/rules/*.md`):** Place `paths:` glob frontmatter (such as `paths: ["**/*.test.ts"]`) in a single rules file. It loads automatically across all matching packages whenever Claude reads or edits a matching file. It stays out of context otherwise, which avoids duplicate per-package `CLAUDE.md` files.
- **Subagent Context Isolation (`.claude/agents/*.md`):** Subagents start with a fresh context window and obey their own `tools`, `model`, and `permissionMode` frontmatter. They return only a concise final summary to the parent agent. This makes them ideal for read-only security audits or broad repository searches.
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

**Why valid is better:** Keep `./CLAUDE.md` lean and move heavy workflows into a forked `SKILL.md` to avoid polluting unrelated sessions with 400 lines of context. Pair that with `PreToolUse` exit-code-`2` hooks for hard bans so security gates are enforced deterministically.

> **Exam Perspective:** Choose **Rules (`paths:`)** for file-type conventions and **Skills** (`SKILL.md`) for reusable multi-step workflows. Use **Hooks (`exit 2`)** for deterministic gates that must never be skipped. Pick **Subagents** for isolated noisy searches, **Slash Commands** for explicit `/cmd` shortcuts, and **Plugins** to distribute the whole bundle to teams.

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
# 1. Continue recent session or resume by picker, ID, /rename name, .jsonl path, or PR
claude -c                                    # Short for --continue in current directory
claude --resume                              # Interactive picker (-r <id> | "auth-refactor" | path.jsonl)
claude --from-pr 142                         # Filter picker to sessions linked to PR #142 (or URL)

# 2. Fork a session without mutating history, or isolate parallel branches in Git worktrees
claude --resume sess_01J9X8K2 --fork-session -p "Try refactoring with async generators instead."
claude -w feature-oauth                      # Short for --worktree (parallel isolated branch)

# 3. Reproducible headless CI run (ignores local CLAUDE.md, hooks, skills, plugins)
claude -p "Run schema validation." --bare --permission-mode dontAsk --max-turns 4 --max-budget-usd 0.50 --output-format json

# 4. Register MCP servers by scope (project -> ./.mcp.json; user/local -> ~/.claude.json)
claude mcp add --scope project postgres-readonly -- uvx mcp-server-postgres --readonly
claude mcp add --scope user personal-notes -- uv run notes_mcp.py
claude mcp list

# 5. Disable all tools (--tools "") or block specific subcommands (--disallowedTools)
claude -p "Explain this function" --tools "" --permission-mode dontAsk
claude -p "Run tests" --allowedTools "Read,Bash(python -m unittest *)" --disallowedTools "Bash(rm *)" --permission-mode dontAsk
```

**Interactive session hygiene commands:**
- **🧹 `/clear`:** Use when switching to an **unrelated** task so stale debugging context cannot bias the new task.
- **🗜️ `/compact`:** Use when continuing the **same** long task to summarize older turns in place and free tokens.
- **📊 `/context` / `/cost`:** Inspect remaining context window space and session spend.
- **🔄 After a `git rebase` or major rewrite:** Do **not** resume an old session silently—start a fresh session with a concise summary so stale line numbers do not mislead edits.

#### What Headless `claude -p --output-format json` Returns & What to Check

When a `CI` script runs `claude -p ... --output-format json`, stdout emits a single JSON result object once the agent loop finishes. By contrast, `--output-format stream-json --verbose` emits one `NDJSON` object per event, ending with `"type": "result"`:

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
This configuration blocks `git push --force` deterministically via a `PreToolUse` hook (using exit code `2` with a `stderr` message) and allows safe test execution in `dontAsk` mode:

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

> **TypeScript / Node.js Parity (`@anthropic-ai/sdk` & CI Tooling):** In polyglot or TypeScript repositories, the exact same `.claude/` configuration files and `claude -p ... --output-format json` flags apply unchanged. The exit-code-2 hook contract also stays identical. For example, `node .claude/hooks/block_force_push.mjs` calls `process.exit(2)` after `console.error(...)`. TypeScript services that invoke the Messages API directly via `@anthropic-ai/sdk` can parse the headless JSON output alongside standard CI steps.

### Hands-On Labs: Precedence, Hooks, and Headless CI Exercises

Complete the offline-first exercises and `unittest` checks in [`D3-Claude-Code-Practice.ipynb`](../Notebooks/D3-Claude-Code-Practice.ipynb) (runs with zero API spend):

- **Lab 1 — Precedence & Headless `CI` Validator:** Using Python 3.12+ and basic CLI flags (`-p`, `--allowedTools`, `--tools`, and `dontAsk`), you will merge 4-tier `settings.json` layers and validate `claude -p` command flags (`--output-format json` versus `stream-json --verbose`). The `unittest` suite confirms that Enterprise precedence wins and flags invalid headless commands.
- **Lab 2 — Path-Scoped Rules, `SKILL.md` Fork & `.mcp.json` Audit:** Using YAML frontmatter (`paths:` and `context: fork`) and `${ENV_VAR}` syntax, you will match `.claude/rules/sql.md` globs, validate `SKILL.md` `context: fork`, and audit `.mcp.json` for literal secrets. The `unittest` suite passes after replacing literal tokens with `${GITHUB_TOKEN}` and adding `context: fork`.
- **Lab 3 — Exit-Code-2 `PreToolUse` Hook Execution:** Using shell exit codes (`0` versus `2`) and `stderr`, you will execute a Python 3.12+ `PreToolUse` hook script against `git push --force` and `python -m unittest`. The force-push returns exit code `2` with a `stderr` block reason, while the safe test command returns exit code `0`.

---

## 6. Decision Frameworks & Constraint-Flip Scenarios

When choosing a Claude Code extension mechanism, ask yourself two simple questions. First, **does this rule need to be enforced in code every single time**? Second, **how widely should it be shared across teams**?

### Extension Mechanism Quick Selector
For the full comparison of all six extension mechanisms (**Hook**, **Rules File**, **Skill**, **Subagent**, **Slash Command**, and **Plugin**), see the selector table in [Section 4.2](#42-claude-code-customization-and-extension-hooks-rules-skills-subagents-and-plugins). Ask two questions: does the rule require deterministic code enforcement (`PreToolUse` exit `2`), and should it be scoped to one repo or packaged as a multi-repo Plugin?

### Constraint-Flip Scenarios: How CI, Team Sharing, or Security Flips the Config

1. **Flip 1 — Unattended `CI` With Strict Allowlist:**
   Suppose a `CI` job runs without a human at the keyboard on a shared runner, rather than an isolated disposable container. If only allowlisted commands may execute, **flip from `bypassPermissions` to `dontAsk`**. Pair it with an explicit `allow` list in `.claude/settings.json`.
2. **Flip 2 — Same-Repo Parallel Tasks:**
   Suppose you need Claude Code to implement a feature on `branch-a` while reviewing a bugfix on `branch-b` in the same repository. **Launch with `--worktree` (`-w`)** so each session operates in an isolated Git working tree.
3. **Flip 3 — Task Switch vs. Long Single Task:**
   *If* you finish debugging authentication and start an unrelated database migration in the same terminal, **run `/clear`** (not `/compact`) so old authentication context does not bias migration decisions.
4. **Flip 4 — Single-Repo Rules to Multi-Repo Toolkit:**
   Suppose three Skills, two Hooks, and an `.mcp.json` must stay synchronized across 15 microservice repositories. **Package them as a versioned Plugin** (`.claude-plugin/plugin.json`) instead of copy-pasting files into each repo.

---

## 7. Failure Modes & Troubleshooting

If a Claude Code session hangs in Continuous Integration or silently ignores a configuration file, the issue almost always comes down to permission modes, precedence order, or hook exit codes. Use this troubleshooting guide to pinpoint the fix quickly.

- **`CI` job hangs indefinitely waiting for user input:**
  - **Likely cause:** The headless `-p` run defaulted to `default` or `acceptEdits` permission mode, which pauses for interactive approval.
  - **Evidence to inspect:** Check the `CI` runner logs for an unanswered permission prompt.
  - **Diagnosis and fix:** Unattended `CI` cannot answer interactive prompts, so pass `--permission-mode dontAsk` with an explicit `allow` list (or use `bypassPermissions` only inside an isolated container).
  - **Exam trap:** Candidates often run `claude -p "..."` without setting a non-interactive permission mode, causing the pipeline to hang until it times out.
- **`claude -p "..." --output-format stream-json` exits with a CLI error:**
  - **Likely cause:** The command is missing the `--verbose` flag required by `stream-json` in `-p` mode.
  - **Evidence to inspect:** Check `stderr` for a CLI usage error mentioning `--verbose`.
  - **Diagnosis and fix:** Because `stream-json` in headless `-p` mode requires `--verbose`, add `--verbose` (`claude -p "..." --output-format stream-json --verbose`) or switch to `--output-format json`.
  - **Exam trap:** Candidates often assume `stream-json` works standalone with `-p`, even though the CLI rejects it unless `--verbose` is also passed.
- **Developer's `.claude/settings.local.json` `allow` rule fails to permit `curl | bash`:**
  - **Likely cause:** The Enterprise Managed Policy contains an explicit `deny` rule for that command.
  - **Evidence to inspect:** Inspect the `/permissions` output and the Enterprise Managed Policy configuration.
  - **Diagnosis and fix:** Precedence is Enterprise > CLI Flags > Local > Project > User, and **`deny` always wins**, so respect the organization-wide `deny` rule or request an Enterprise policy exception.
  - **Exam trap:** Candidates sometimes think local `.claude/settings.local.json` overrides an Enterprise `deny` rule, when in reality no lower tier can weaken a higher-tier `deny`.
- **Claude ignores Python style rules or wastes 5,000 tokens on React tasks:**
  - **Likely cause:** A 400-line Python guide was placed in the root `./CLAUDE.md` file instead of a path-scoped rules file.
  - **Evidence to inspect:** Check the size and token usage of `./CLAUDE.md` using `/context`.
  - **Diagnosis and fix:** Root `CLAUDE.md` loads unconditionally on every session, so move Python rules to `.claude/rules/python.md` with `paths: ["**/*.py"]` so they load only when Python files are touched.
  - **Exam trap:** Putting language-specific guides in root `./CLAUDE.md` bloats unrelated sessions and crowds out relevant context.
- **Hook script runs, prints an error, yet Claude still executes the blocked command:**
  - **Likely cause:** The hook exited with code `1` (or `0`) instead of exit code `2`.
  - **Evidence to inspect:** Inspect the hook script return code and `stderr` output.
  - **Diagnosis and fix:** In Claude Code, **exit code `2`** is required to block a `PreToolUse` call, so return exit code `2` and write the block reason to `stderr`.
  - **Exam trap:** Returning exit code `1` signals a non-blocking hook error rather than a deterministic block, so Claude proceeds with the tool call.

Even when you know the failure modes, exam questions often test closely paired mechanisms side by side—let's contrast the most commonly confused pairs next.

---

## 8. What Candidates Commonly Confuse

For core Domain 3 look-alikes (`/clear` vs. `/compact`, `dontAsk` vs. `bypassPermissions`, `Skill` vs. `Rules` vs. `Subagent`, and `CLAUDE.md` vs. `Hook`), see [Exam Distractors & Look-Alike Pairs (Domain 3)](../Cheat-Sheets/Exam-Distractors-and-Lookalikes.md#domain-3-claude-code-8). The table below highlights the remaining file-scope and packaging pairs specific to this guide:

| Concept A | Concept B | Difference | How to identify in a scenario | Memory aid |
|---|---|---|---|---|
| **`~/.claude/settings.json`** | **`~/.claude.json`** | `~/.claude/settings.json` holds user global preferences, permissions, and hooks; `~/.claude.json` holds internal CLI state, auth, and user or local `MCP` servers. | Look for *"global permissions/hooks"* (`settings.json`) versus *"user-scoped `MCP` server or auth state"* (`~/.claude.json`). | Store user preferences and hooks in `settings.json`, and keep internal state and user-scoped `MCP` servers in `.claude.json`. |
| **`./CLAUDE.md`** | **`./CLAUDE.local.md`** | `./CLAUDE.md` is committed and shared with the team; `./CLAUDE.local.md` is gitignored for personal repo-specific notes. | Look for *"team build/test conventions"* (`CLAUDE.md`) versus *"personal local ports or private notes"* (`CLAUDE.local.md`). | Commit `CLAUDE.md` for the whole team, and keep personal machine-specific notes in `CLAUDE.local.md`. |
| **Slash Command** | **Plugin** | Slash Command (`.claude/commands/*.md`) is a single repo-local `/shortcut`; Plugin (`.claude-plugin/plugin.json`) packages skills, hooks, commands, and `.mcp.json` across repos. | Look for *"distribute across 12 team repos"* to identify a Plugin. | Use a Slash Command for a single repo-local shortcut, and use a Plugin to distribute a versioned bundle across repositories. |

---

## 9. Active Recall, Flashcards & Teach-Back Prompts

🧠 **Active Recall Check:** Answer these **before** checking the answer key below.

1. **Flashcard 1:** List the five runtime layers of `settings.json` precedence (four persistent scopes plus CLI flags) from highest to lowest authority, and explain how `CLAUDE.md` resolution differs.
2. **Flashcard 2:** What exact exit code must a shell `PreToolUse` hook return in Claude Code to deterministically block a tool call, and where should it write the explanation?
3. **Scenario Prompt:** Your `CI` pipeline runs `claude -p "Review PR" --output-format stream-json` inside a shared corporate runner that has access to internal artifact registries. Two things are wrong with this setup—what are they, and how do you fix them?
4. **Teach-Back Prompt:** Explain in 2–3 plain sentences when to choose a `SKILL.md` Skill instead of putting instructions in root `./CLAUDE.md` or `.claude/rules/*.md`.
5. **Debug Prompt:** Two developers want to run independent Claude Code sessions simultaneously on different branches of the same local repository clone without overwriting each other's files. Which CLI flag solves this?

### Active Recall Answer Key

1. **Answer 1:** For `settings.json`, the 5 runtime layers are **1. Enterprise Managed Policy** (`managed-settings.json`, highest) > **2. CLI Session Flags** (`--settings`, `--permission-mode`) > **3. Local Project Overrides** (`.claude/settings.local.json`) > **4. Shared Project Config** (`.claude/settings.json`) > **5. User Global Config** (`~/.claude/settings.json`, lowest), with **`deny` always winning**. By contrast, `CLAUDE.md` uses **directory-walk concatenation** (broadest to narrowest, with subdirectory `CLAUDE.md` files loaded on demand and soft recency weighting) rather than hard programmatic override.
2. **Answer 2:** Return **exit code `2`** and write the rejection reason to **`stderr`**. Claude Code treats exit code `2` (unlike exit code `1`) as a deterministic block and feeds the `stderr` message back to Claude so it knows why the tool call was denied.
3. **Answer 3:** First, `stream-json` in `-p` mode requires **`--verbose`**. Second, an unattended `CI` job on a shared runner needs an explicit non-interactive permission mode. Pass **`--permission-mode dontAsk`** with an `allow` list in `.claude/settings.json` so it neither hangs prompting nor runs unrestricted.
4. **Answer 4:** `./CLAUDE.md` loads into every session unconditionally, and `.claude/rules/*.md` auto-loads whenever matching `paths:` files are touched. Use `SKILL.md` for multi-step, portable domain workflows (optionally with `scripts/` and `references/`, and `context: fork` when isolation is needed) so only lightweight metadata loads at startup and full instructions load on demand.
5. **Answer 5:** Pass **`--worktree` (`-w`)** when launching each session. This flag creates an isolated Git worktree for each parallel session so the two developers can edit and test separate branches without overwriting each other's files.

---

## 10. Mastery Checklist & Remediation

- [ ] ✅ **Surfaces & Precedence:** I can name all 5 surfaces (`CLI`, desktop, `IDE`, web, mobile). I know the 5 runtime layers for `settings.json` (4 persistent scopes plus CLI session flags: `Enterprise > CLI Flags > Local > Project > User`, where `deny` always wins). I can also explain how `CLAUDE.md` directory-walk concatenation differs. *(If missed, review [Section 3](#3-core-mental-model-five-surfaces-config-precedence--extension-layers).)*
- [ ] ✅ **Permission Modes:** I know all 6 permission modes (`default`, `acceptEdits`, `plan`, `auto`, `dontAsk`, `bypassPermissions`) and when `dontAsk` vs. `bypassPermissions` is safe. *(If missed, review [Section 4.1](#41-claude-code-operation-memory-hygiene-plan-mode-and-permission-modes).)*
- [ ] ✅ **Headless `CI` & Sessions:** I use `-p` with `--output-format json` or `stream-json --verbose`, `--allowedTools` vs. `--tools`, `/clear` vs. `/compact`, and `--worktree` for parallel branches. *(If missed, review [Section 4.1](#41-claude-code-operation-memory-hygiene-plan-mode-and-permission-modes) and [Section 5](#5-progressive-worked-examples-cli-json--python-312).)*
- [ ] ✅ **Extension Selection & Authoring:** I can choose and author a **Hook** (exit code `2`), **Skill** (`SKILL.md`, including `context: fork`), and **Rules** (`.claude/rules/*.md` with `paths:`). I can also configure a **Subagent** (`.claude/agents/*.md`), **Slash Command** (`.claude/commands/*.md` with `$ARGUMENTS`), `.mcp.json`, and **Plugin** (`.claude-plugin/plugin.json`). *(If missed, review [Section 4.2](#42-claude-code-customization-and-extension-hooks-rules-skills-subagents-and-plugins) and [Section 5](#5-progressive-worked-examples-cli-json--python-312).)*

---

## 11. Sources & Version Notes

*Verified against `RESEARCH/SOURCE-LEDGER.md` and `Exam-Blueprint.md` (`CCDV-F v1.1`) on `2026-12-01`.*

- **Official requirement (`CCDV-F v1.1`):** Domain 3 (`8%`, ~5 scored items) covers `Claude Code Operation` and `Claude Code Customization and Extension` — [CCDV-F Exam Blueprint](../Exam-Blueprint.md).
- **Officially documented behavior:** `settings.json` precedence (4 persistent scopes plus CLI session flags, `deny` wins), `CLAUDE.md` directory-walk concatenation, 6 permission modes, Hooks (exit code `2`), and Skills (`SKILL.md` and `context: fork`). It also covers Rules (`.claude/rules/`), Subagents (`.claude/agents/*.md`), Slash Commands (`$ARGUMENTS`), `--worktree`, `-p` headless mode (`--allowedTools`, `--tools`), and Plugins. See the [Claude Code Official Documentation](https://code.claude.com/docs/en/).
- **Official training & applied workflows:** Explore official Anthropic courses on Claude Code and `MCP` at [Claude Academy](https://academy.claude.com).
- **Engineering best practice:** Follow engineering best practices by keeping `./CLAUDE.md` lean, scoping language conventions with `paths:` globs, and packaging multi-repo workflows as versioned Plugins.
