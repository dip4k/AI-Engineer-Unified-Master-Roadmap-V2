# Domain 7: Developer Productivity and Operational Enablement (`8%`)

- **Exam Weight:** `8%` (~5 of 60 scored items) · **Blueprint:** `CCAR-P v1.1` (Effective December 7, 2026)
- **Verified Named Skills (`v1.1`, Effective Dec 7, 2026):**
  1. **Packaging and Distributing Claude Code Workflows**
  2. **Agent SDK and Claude Code Configuration**
  3. **Accountability for AI-Generated Code**
- **Canonical Core Modules & Blueprint:** [Exam Blueprint](../Exam-Blueprint.md) · [M12: Coding Agents and AI Software Development Life Cycle (`SDLC`)](../../../../12-CODING-AGENTS-AND-AI-SDLC/README.md) · [M06: Agents and Orchestration](../../../../06-AGENTS-AND-ORCHESTRATION/README.md) · [M08: AI Security and Governance](../../../../08-AI-SECURITY-AND-GOVERNANCE/README.md)

Domain 7 (`8%`) tests how an architect scales **Claude Code** and the **Claude Agent Software Development Kit (`SDK`)** from a single team's local experiment to a governed, organization-wide engineering capability—without exposing production secrets in Continuous Integration and Continuous Deployment (`CI/CD`) pipelines or surrendering human ownership of shipped code.

---

## 1. Exam Scope & Objective Coverage Map

| Official Named Skill (`v1.1`) | Guide Section | Scenarios | Diagnostics | Question Bank |
|---|---|---|---|---|
| **1. Packaging and Distributing Claude Code Workflows** | [Section 3](#3-core-mental-model), [Section 4.1](#41-packaging-and-distributing-claude-code-workflows), [Section 5.1](#51-minimal-example-plugin-marketplace--managed-settings-json) | `S19` ([Scenarios](../Architecture-Scenarios/Scenarios.md)) | — | `Q28` ([Questions](../Question-Bank/Questions.md)) |
| **2. Agent SDK and Claude Code Configuration** | [Section 4.2](#42-agent-sdk-and-claude-code-configuration), [Section 5.2](#52-production-example-headless-claude--p-ci-workflow--python-agent-sdk-runner) | `S20` ([Scenarios](../Architecture-Scenarios/Scenarios.md)) | `Diag 10` ([Diagnostics](../Decision-Tradeoffs/Diagnostics.md)) | `Q29` ([Questions](../Question-Bank/Questions.md)) |
| **3. Accountability for AI-Generated Code** | [Section 4.3](#43-accountability-for-ai-generated-code), [Section 5.3](#53-accountability-for-ai-generated-code-ci-pr-policy-gate), [Section 6](#6-decision-frameworks--constraint-flip-scenarios) | `S21` ([Scenarios](../Architecture-Scenarios/Scenarios.md)) | — | `Q30` ([Questions](../Question-Bank/Questions.md)) |

---

## 2. Prerequisites

Before studying Domain 7, you should already understand:
- Orchestrator-subagent isolation and explicit context injection from [Domain 1](./D1-Solution-Design-and-Architecture.md).
- Least-privilege tool configuration and Model Context Protocol (`MCP`) connection security from [Domain 3](./D3-Integration.md).
- Pre-execution guardrails, supply-chain pinning for third-party Skills/`MCP` servers, and Human-in-the-Loop (`HITL`) accountability from [Domain 5](./D5-Governance-Safety-and-Risk-Management.md).

---

## 3. Core Mental Model

**In plain terms:** Scaling Claude Code across an organization works best when security rules are locked centrally, repeatable workflows are shared like versioned app plugins, and human engineers still review and own the code that gets merged.

Think of enterprise Claude Code enablement as **separating central guardrails from local productivity**. When one product squad invents a great Claude Code workflow, the worst way to scale it is copy-pasting `.claude/` markdown files into 30 repositories—because local copies drift immediately and give security teams zero central enforcement.

Instead, an architect splits the ecosystem into two cleanly bounded layers:
1. **Central Platform Governance (Non-Negotiable):** Managed settings enforce enterprise model endpoints, approved `MCP` server allowlists, blocked dangerous shell commands, and mandatory audit hooks across every developer workstation and `CI/CD` runner.
2. **Versioned Plugin Distribution + Team Customization:** Reusable Skills, hooks, subagents, slash commands, and `MCP` configurations ship as versioned **plugins** via an internal **marketplace**, while each product team keeps repo-specific `CLAUDE.md` conventions and local test commands.

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    Org["Central Platform Team\n(Managed Settings)"] --> Enforced["Centrally Enforced:\nMCP allowlist, blocked\ncommands, audit hooks"]
    Org --> Plugin["Versioned Plugin:\nSkills, Subagents, Cmds"]
    Plugin --> Team["Product Team Repo:\nLocal CLAUDE.md + CI"]
    Enforced --> Team
```

---

## 4. Concepts & Technical Deep Dives

### 4.1 Packaging and Distributing Claude Code Workflows

**What it is:** Packaging turns a proven local Claude Code setup into a versioned **plugin** distributed through an internal **marketplace**, paired with centrally enforced **managed settings** so unattended and multi-team usage remains safe.

**Why it exists:** Ad-hoc file copying creates version skew, silently leaks unvetted `MCP` configurations, and makes it impossible to roll out security patches or updated Skills across dozens of repositories.

**What Goes Where (Central vs. Team Boundary):**

| Layer | Mechanism | What Belongs Here | Why |
|---|---|---|---|
| **Centrally Enforced** | **Managed Settings** (`managed-settings.json`, highest precedence) | Approved `MCP` server allowlists, blocked destructive commands (`rm -rf`, `curl \| bash`), enterprise model endpoints (`Bedrock`/`Vertex`/`Foundry` or approved Anthropic Application Programming Interface (`API`) org), and mandatory audit/telemetry hooks | Cannot be overridden by repo or user settings; keeps unattended runs inside policy |
| **Centrally Packaged & Versioned** | **Plugin + Internal Marketplace** | Reusable Agent Skills (`SKILL.md`), shared hooks, specialized subagent definitions, slash commands, and pre-vetted `MCP` configurations | Teams opt into a tested, semver-pinned bundle with one command instead of copy-pasting |
| **Left to Product Teams** | **Repo `CLAUDE.md` & Local Settings** | Domain glossary, repository layout, non-destructive `unittest`/lint commands, and team-specific conventions | Preserves team velocity without weakening org-wide security boundaries |

**When to use / When NOT to use:** Use a versioned plugin + internal marketplace as soon as **two or more teams** share a workflow or when security requires centralized `MCP` and command controls. Do **not** put team-specific repo build instructions inside global managed settings.

**Settings-Precedence & Plugin Rollout Hierarchy:**

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    subgraph Precedence["Settings Precedence"]
        Managed["Managed Settings\n(Org-Enforced, Highest)"] -->|"Overrides"| CLI["CLI Flags / Session\n(Run Overrides)"]
        CLI -->|"Overrides"| Local["Local Repo\n(.claude/\nsettings.local.json)"]
        Local -->|"Overrides"| Shared["Shared Repo\n(.claude/settings.json)"]
        Shared -->|"Overrides"| User["User\n(~/.claude/settings.json)"]
    end

    subgraph Rollout["Plugin Distribution"]
        Marketplace["Internal Marketplace\n(Versioned Catalog)"] -->|"Distributes\nsemver pin"| Plugin["Versioned Plugin\n(Skills, Hooks, Agents,\nCmds, MCP Configs)"]
    end

    Plugin -->|"Installed into"| Shared
    Managed -.->|"Blocks unapproved\nMCP & cmds"| Plugin
```

**Settings-Precedence Conflict Drill (Skill 7.1):** Decide which layer wins in each conflict below before opening the answer.

1. **Conflict 1:** `managed-settings.json` denies `Bash(rm -rf *)`, while a developer passes a Command Line Interface (`CLI`) flag or edits `.claude/settings.local.json` to allow it.
   <details>
   <summary>Show Answer</summary>

   **`managed-settings.json` wins.** Organization-enforced managed settings hold the highest precedence and cannot be overridden by CLI flags, local repository settings, shared repository settings, or user settings.

   </details>

2. **Conflict 2:** `.claude/settings.json` (shared repository) sets one default permission mode, `.claude/settings.local.json` overrides it on a developer's laptop, and a one-off CLI flag specifies a different mode for a single run.
   <details>
   <summary>Show Answer</summary>

   **The CLI flag wins for that single session.** When no managed setting conflicts, precedence flows downward from CLI flags to `.claude/settings.local.json`, then `.claude/settings.json`, and finally `~/.claude/settings.json`.

   </details>

3. **Conflict 3:** `managed-settings.json` defines `allowedMcpServers` containing only internal enterprise servers, and a developer adds an unapproved external `MCP` server inside `.claude/settings.local.json`.
   <details>
   <summary>Show Answer</summary>

   **`managed-settings.json` wins and blocks the unapproved server.** Local repository settings cannot expand or bypass centrally enforced `MCP` allowlists, ensuring every workstation and Continuous Integration runner stays within policy.

   </details>

---

### 4.2 Agent SDK and Claude Code Configuration

**What it is:** Configuring **Claude Code** (via Command Line Interface (`CLI`) flags, settings files, hooks, and subagents) or the Python **Claude Agent `SDK`** (`claude-agent-sdk`) so automated workflows have the exact tools, isolation, and permission boundaries their environment requires.

**Why it exists:** An interactive developer laptop and a headless `CI/CD` runner have completely different risk profiles. Running an unattended `CI` job with interactive prompts hangs the build; running it with `bypassPermissions` on a shared runner with production secrets creates an immediate exfiltration vector.

**The Six Permission Modes (Verified Behavioral Matrix):**

| Permission Mode | Behavior | Safe Use Case |
|---|---|---|
| `default` | Prompts the user before performing file edits or executing shell and external tools. | Use this mode for interactive local development on unfamiliar codebases. |
| `acceptEdits` | Automatically approves file edits while still prompting the user before running shell commands or external tools. | Use this mode for trusted local refactoring where a human still supervises command execution. |
| `plan` | Restricts the agent to read-only exploration and planning without permitting any file edits or writes. | Use this mode for architecture reviews, incident triage, and pre-change impact analysis. |
| `auto` | Delegates approval decisions to a policy classifier that screens actions automatically within configured bounds. | Use this mode for guided automation where a classifier evaluates action safety. |
| `dontAsk` | Denies any tool that is not explicitly pre-approved in the `allowed_tools` list or settings allowlist. | Recommended for unattended Continuous Integration and headless workflows that use tight tool allowlists. |
| `bypassPermissions` | Skips all permission prompts and allows every tool execution without confirmation. | Use this mode only inside isolated, ephemeral sandboxes that contain zero production secrets. |

**Headless & SDK Configuration Comparison:**

| Mechanism | Use Case | Statefulness | Safety Enforcement |
|---|---|---|---|
| **`claude -p` (`dontAsk`)** | Run single-command headless automation in Continuous Integration pipelines, such as pull request pre-reviews or diff checks. | Stateless per Command Line Interface invocation unless a session identifier is explicitly resumed. | Denies any tool not listed in `--allowedTools` and inherits centrally enforced managed settings. |
| **`claude-agent-sdk` `query()`** | Execute single-shot programmatic tasks in Python through an asynchronous generator that streams messages to completion. | Stateless across calls because each `query()` call starts a fresh session without retained turn history. | Enforces `permission_mode="dontAsk"` and an explicit `allowed_tools` list on every tool call. |
| **`claude-agent-sdk` `ClaudeSDKClient`** | Orchestrate multi-turn programmatic workflows that send follow-up prompts and inspect responses within one session. | Stateful across turns because the client preserves conversation context between `await client.query(...)` calls. | Applies `ClaudeAgentOptions` allowlists and permission modes consistently across all turns in the session. |
| **`PreToolUse` Exit-Code-`2` Hooks** | Run deterministic policy checks such as secret scanning, branch protection, or command validation before any tool executes. | Stateless script execution triggered deterministically before matching tool invocations. | Blocks the tool call unconditionally when the hook exits with code `2`, regardless of model intent or permission mode. |

**Key Configuration Mechanisms:**
- **Hooks (Deterministic Enforcement):** Pre-tool and post-tool scripts run deterministically around Claude's actions. In Claude Code, a pre-tool hook returning **exit code `2`** blocks the tool call before execution—ideal for secret scanning, branch-protection checks, or enforcing formatting regardless of model intent.
- **Subagent Definitions:** Isolate noisy codebase exploration or log triage into a separate subagent context (`[]` initial memory) so raw search output does not pollute the main coding context.
- **Headless / `CI` Operation (`claude -p` & `claude-agent-sdk`):** Use `claude -p "<prompt>"` with `--permission-mode dontAsk` and an explicit `--allowedTools` list in `CI`, or `ClaudeAgentOptions(permission_mode="dontAsk", allowed_tools=[...])` in Python. Note also that in `claude-agent-sdk` (`0.2.x`), `query()` is an async generator for single-shot tasks while `ClaudeSDKClient` supports stateful multi-turn sessions (`await client.query(...)` + `client.receive_response()`).

```yaml
# VALID SKILL.md frontmatter for noisy log/test execution:
---
name: run-integration-suite
description: Run full integration tests and return a concise failure summary.
context: fork
---
```

```json
// INVALID .mcp.json (hardcoded secret committed to Git) vs. VALID .mcp.json (${ENV_VAR} expansion)
// INVALID: { "mcpServers": { "jira": { "env": { "JIRA_TOKEN": "sk-secret-12345" } } } }
// VALID:
{
  "mcpServers": {
    "jira": {
      "command": "uvx",
      "args": ["mcp-jira"],
      "env": { "JIRA_TOKEN": "${JIRA_TOKEN}" }
    }
  }
}
```

---

### 4.3 Accountability for AI-Generated Code

**What it is:** Organizational and `CI/CD` controls that guarantee a named human engineer understands, reviews, and owns every line of AI-generated code before it reaches `main` or production.

**Why it exists:** AI coding agents generate large, plausible-looking Pull Requests (`PR`s) in seconds. Without structural accountability, teams fall into the "rubber-stamp" trap—either letting the agent auto-merge its own `PR`s or trusting `"Claude reviewed its own diff and said LGTM"` (Looks Good To Me), which lets subtle architectural flaws, security bugs, and unmaintained code slip into production.

**Non-Negotiable Accountability Controls:**
1. **Named Human `PR` Reviewers + `CODEOWNERS`:** Require at least one named human reviewer (and `CODEOWNERS` sign-off on sensitive directories such as auth, billing, or infrastructure).
2. **Block Bot Self-Approval:** Configure repository branch protection so the bot or service account that opened the `PR` can *never* approve or merge it—even if an AI reviewer leaves an approving comment.
3. **Deterministic Static Analysis & Test Gates:** Gate every `PR` on automated Static Application Security Testing (`SAST`), dependency/secret scanning, and `unittest` / integration test suites in `CI`.
4. **Human Comprehension & Attribution Checklists:** Require the sponsoring engineer to verify *why* the change works, confirm edge cases, and attach test evidence in the `PR` description.

**Anti-Pattern (Guaranteed Exam Distractor):** Allowing an autonomous coding agent to open *and* auto-merge `PR`s to `main` without human review, or treating an AI self-review (`"LGTM"`) as equivalent to a human approval. Always route AI-generated diffs to a **fresh-context reviewer instance** (never same-chat self-review) plus a named human `PR` owner.

**PR Accountability & Merge-Gate Flow:**

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    Draft["AI Drafts PR\n(Bot Author)"] --> PreReview["Fresh-Context AI\nPre-Review"]
    PreReview --> Checks["Deterministic SAST\nand unittest Suite"]
    Checks --> Gate{"Named Human and\nCODEOWNERS Sign-Off?"}
    Draft -.->|"Bot Self-Approval\nBlocked"| Gate
    Gate -->|"Approved"| Merge["Merge to main"]
    Gate -->|"Missing Approval"| Block["Merge Blocked"]
```

| Control Layer | Centrally Enforced (`managed-settings.json`) | Team-Owned (`plugin.json` / `.mcp.json`) |
|---|---|---|
| **Security & Secret Boundaries** | Deny rules for `./.env*`, `rm -rf`, untrusted `curl \| bash`, and approved marketplaces | Cannot weaken or override centrally denied tools or endpoints |
| **Workflow & Domain Automation** | Baseline `CI` `dontAsk` policy and audit logging | Versioned Skills (`context: fork` for noisy logs), slash commands, subagents, `.mcp.json` (`${ENV_VAR}`) |

---

## 5. Progressive Worked Examples (`Python 3.12+` & Configs)

### 5.1 Minimal Example: Plugin, Marketplace & Managed Settings JSON

Below is the minimal three-file JavaScript Object Notation (`JSON`) blueprint for scaling a proven team workflow across an organization:
1. **`plugin.json`** packages the team's Skills, hooks, subagents, commands, and `MCP` config.
2. **`marketplace.json`** registers the versioned plugin in the internal org marketplace.
3. **`managed-settings.json`** enforces org-wide security boundaries that individual repos cannot override.

```json
// 1. plugin.json — Versioned workflow bundle
{
  "name": "sec-triage-workflow",
  "version": "1.4.0",
  "description": "Standardized security triage skills, read-only subagent, and SAST hooks.",
  "skills": ["./skills/triage-cve/SKILL.md"],
  "agents": ["./agents/read-only-investigator.md"],
  "commands": ["./commands/triage-pr.md"],
  "hooks": "./hooks/hooks.json",
  "mcpServers": "./.mcp.json"
}
```

```json
// 2. marketplace.json — Internal org distribution catalog
{
  "name": "acme-internal-marketplace",
  "owner": { "name": "Platform Engineering" },
  "plugins": [
    {
      "name": "sec-triage-workflow",
      "source": "./plugins/sec-triage-workflow",
      "version": "1.4.0"
    }
  ]
}
```

```json
// 3. managed-settings.json — Centrally enforced (cannot be overridden by repos)
{
  "permissions": {
    "deny": [
      "Bash(rm -rf *)",
      "Bash(curl * | bash)",
      "Read(./.env*)"
    ]
  },
  "allowedMcpServers": [
    { "serverName": "github-enterprise-readonly" },
    { "serverName": "jira-internal" }
  ],
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Write|Edit",
        "hooks": [{ "type": "command", "command": "/opt/acme/hooks/scan-secrets.sh" }]
      }
    ]
  }
}
```

**Why this works:** Product teams install `sec-triage-workflow@1.4.0` cleanly from `acme-internal-marketplace` to standardize Common Vulnerabilities and Exposures (`CVE`) triage and keep their own `CLAUDE.md` in each repo, while `managed-settings.json` guarantees no repo can bypass secret-scanning hooks, read `.env` files, or connect an unapproved external `MCP` server.

---

### 5.2 Production Example: Headless `claude -p` CI Workflow & Python Agent SDK Runner

Here is how to run Claude Code safely in an unattended `CI` pipeline using `dontAsk` (never `bypassPermissions` on shared runners) with a strict tool allowlist.

#### GitHub Actions `claude -p` CI Step
```yaml
name: AI PR Pre-Review (Read-Only)
on:
  pull_request:
    types: [opened, synchronize]

jobs:
  claude-pre-review:
    runs-on: ubuntu-latest
    permissions:
      contents: read
      pull-requests: write
    steps:
      - uses: actions/checkout@v4
      - name: Run headless Claude Code in dontAsk mode
        env:
          ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_API_KEY }}
        run: |
          claude -p "Review git diff origin/main...HEAD for security and test gaps. Output JSON." \
            --permission-mode dontAsk \
            --allowedTools "Read,Grep,Glob,Bash(git diff:*)" \
            --output-format json > review.json
```

#### Python 3.12+ `claude-agent-sdk` Headless Runner
```python
import asyncio
from claude_agent_sdk import ClaudeAgentOptions, query


async def run_headless_ci_audit(repo_path: str) -> list[str]:
    """Run an unattended read-only CI audit using dontAsk and a minimal allowlist."""
    options = ClaudeAgentOptions(
        cwd=repo_path,
        permission_mode="dontAsk",
        allowed_tools=["Read", "Grep", "Glob"],
        max_turns=8,
    )
    findings: list[str] = []
    async for message in query(
        prompt="Inspect changed Python files for missing unittest coverage. Do not edit files.",
        options=options,
    ):
        if hasattr(message, "result") and message.result:
            findings.append(message.result)
    return findings


if __name__ == "__main__":
    # Example invocation inside an async CI job
    print("Configured headless CI runner with permission_mode='dontAsk' and read-only tools.")
```

**Why this works:** Both the `claude -p` command and the Python `ClaudeAgentOptions` use `permission_mode="dontAsk"` (snake_case `allowed_tools` in Python `claude-agent-sdk`) with an explicit read-only allowlist. If a prompt injection inside a `PR` diff tries to invoke `Write`, `Edit`, or `Bash(curl ...)`, `dontAsk` immediately denies the unapproved tool instead of prompting (hanging `CI`) or executing it (`bypassPermissions`).

**Edge cases:** If you ever need Claude to *write* fixes in `CI`, run it inside an **isolated, ephemeral sandbox** with zero production secrets, scope `allowed_tools` to test/lint commands only, and still require a named human `PR` review before merge.

---

### 5.3 Accountability for AI-Generated Code: CI PR Policy Gate

This Python 3.12+ policy check demonstrates the deterministic merge gate that preserves human ownership over AI-generated `PR`s:

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class PullRequestContext:
    author: str
    is_bot_author: bool
    human_approvers: tuple[str, ...]
    codeowner_approved: bool
    sast_passed: bool
    unittest_passed: bool
    touched_sensitive_path: bool


def evaluate_merge_accountability(pr: PullRequestContext) -> tuple[bool, list[str]]:
    """Enforce human ownership and deterministic quality gates before merge."""
    reasons: list[str] = []

    # Exclude the PR author from counting as a valid independent human approver
    independent_humans = [h for h in pr.human_approvers if h != pr.author]
    if not independent_humans:
        reasons.append("At least one independent named human reviewer approval is required.")

    if pr.touched_sensitive_path and not pr.codeowner_approved:
        reasons.append("CODEOWNERS human sign-off is required for sensitive paths.")

    if not pr.sast_passed:
        reasons.append("Automated SAST security scan must pass.")

    if not pr.unittest_passed:
        reasons.append("Automated unittest suite must pass.")

    return (len(reasons) == 0, reasons)


if __name__ == "__main__":
    bot_self_reviewed_pr = PullRequestContext(
        author="claude-ci-bot",
        is_bot_author=True,
        human_approvers=("claude-ci-bot",),
        codeowner_approved=False,
        sast_passed=True,
        unittest_passed=True,
        touched_sensitive_path=True,
    )
    allowed, block_reasons = evaluate_merge_accountability(bot_self_reviewed_pr)
    print("Merge allowed:", allowed, "| Blockers:", block_reasons)
```

**Why this works:** Even when `sast_passed` and `unittest_passed` are `True`, the gate blocks merge if the only "approver" is the bot itself or if a sensitive path lacks `CODEOWNERS` human sign-off.

---

## 6. Decision Frameworks & Constraint-Flip Scenarios

### Decision Framework: Selecting Permission Modes & Governance Controls

| Environment | Permission Mode | Tool Allowlist | Merge / Action Gate |
|---|---|---|---|
| **Interactive Local Dev (New Repo)** | `default` | Standard interactive prompts | Local developer review |
| **Interactive Refactor (Trusted Repo)** | `acceptEdits` | Auto-approve edits; prompt on shell | Developer reviews diff + runs tests |
| **Read-Only Architecture / Incident Triage** | `plan` | Read-only tools (`Read`, `Grep`, `Glob`) | No writes permitted |
| **Unattended `CI/CD` Pipeline (Shared Runner)** | `dontAsk` | Explicit minimal allowlist (`Read`, `Grep`, `Glob`, scoped `Bash`) | Named human `PR` reviewer + `CODEOWNERS` + `SAST` + `unittest` |
| **Isolated Ephemeral Sandbox (Zero Prod Secrets)** | `bypassPermissions` (only if required) | Container or Virtual Machine (`VM`) network and secret isolation | Output artifacts reviewed by human before merge |

### Constraint-Flip Scenarios

- **Flip 1 (Team Workflow -> Org-Wide Rollout):** *If* a single squad's Claude Code workflow proves valuable across 20 teams, do **not** ask teams to copy `.claude/` folders manually. Package Skills, hooks, subagents, commands, and `MCP` configs into a **versioned Plugin** in an internal **marketplace**, while keeping security controls (`MCP` allowlists, blocked commands, audit hooks) in **centrally enforced managed settings**.
- **Flip 2 (Shared CI Runner -> Isolated Ephemeral Sandbox):** *If* an automated `CI` refactoring agent is currently failing under `dontAsk` because it needs broad test/build commands across multiple tools, do **not** flip `bypassPermissions` on the shared `CI` runner that holds deployment keys. Move the job into an **isolated, ephemeral sandbox** with zero production secrets, or expand the explicit `allowed_tools` list under `dontAsk`.
- **Flip 3 (AI Self-Review Speeds Up PRs -> Quality Regression):** *If* a team speeds up `PR` throughput by letting an AI agent open `PR`s and auto-merge whenever `"Claude reviewed its own diff and found no issues,"` halt auto-merge immediately. Restore **named human reviewers**, **block bot self-approval**, require **`CODEOWNERS`** on sensitive paths, and gate on **`SAST` + `unittest`**.

---

## 7. Failure Modes & Troubleshooting

| Symptom | Likely causes | Evidence to inspect | Correct diagnosis | Recommended fix | Exam trap |
|---|---|---|---|---|---|
| Headless `CI` job hangs indefinitely until timeout | `claude -p` launched in `default` or `acceptEdits` mode without `--permission-mode dontAsk` | `CI` job logs stuck waiting for interactive `y/n` approval | Interactive permission mode used in a non-interactive `CI` runner | Set `--permission-mode dontAsk` with explicit `--allowedTools` | Switching to `bypassPermissions` on a shared runner with prod secrets |
| Developer team connects an unvetted third-party `MCP` server | Controls were placed in a copy-pasted repo config instead of `managed-settings.json` | Repo `.mcp.json` diff vs. org security policy | Missing central `managed-settings.json` enforcement | Enforce `allowedMcpServers` and blocked commands in `managed-settings.json` | Putting `MCP` allowlists in a `CLAUDE.md` prompt instruction |
| Buggy AI-generated migration reaches `main` with `"LGTM"` | Bot account allowed to self-approve or auto-merge after AI diff review | Git `PR` audit trail showing bot author + no independent human approver | Missing human accountability & branch-protection controls | Block bot self-approval, require named human `PR` reviewers + `CODEOWNERS`, gate on `SAST` + `unittest` | Adding a second AI reviewer agent instead of a human reviewer |
| `claude-agent-sdk` denies a needed `Read` tool in `CI` | `permission_mode="dontAsk"` enabled, but `Read` omitted from `allowed_tools` | SDK tool-denial log / `allowed_tools` configuration | Expected `dontAsk` deny-by-default behavior for unlisted tools | Add `"Read"` explicitly to `allowed_tools` (and check case/parameter naming) | Switching to `bypassPermissions` instead of updating `allowed_tools` |

---

## 8. What Candidates Commonly Confuse

| Concept A | Concept B | Difference | How to identify in a scenario | Memory aid |
|---|---|---|---|---|
| **`dontAsk` Mode** | **`bypassPermissions` Mode** | `dontAsk` **denies** any unapproved tool (safe deny-by-default for `CI`); `bypassPermissions` **allows everything** without prompting | Scenario mentions unattended `CI` on shared runners versus an isolated ephemeral sandbox with zero secrets | Choose `dontAsk` with an explicit allowlist for unattended `CI`, and reserve `bypassPermissions` strictly for isolated ephemeral sandboxes. |
| **Managed Settings** | **Plugin / Marketplace** | Managed settings **enforce** central security boundaries; plugins **distribute** reusable workflows | Scenario asks what stays locked centrally versus what teams install and version | Use managed settings for non-overridable security guardrails, and use versioned plugins to distribute shared team workflows. |
| **AI Pre-Review** | **Human `PR` Accountability** | AI pre-review surfaces hints faster; human review plus `CODEOWNERS` owns the merge decision | Scenario describes auto-merging when Claude says `LGTM` | Let AI assist with pre-review in a fresh context, while named human engineers retain merge ownership over `main`. |

---

## 9. Active Recall, Flashcards & Teach-Back Prompts

Test yourself before expanding the answer key below.

### Scenario Quick-Checks
1. A platform team wants to roll out a proven security-triage Claude Code workflow to 25 product teams. Which artifacts belong in the **versioned plugin**, which belong in **managed settings**, and what stays in each team's repo?
2. Your `GitHub Actions` workflow runs `claude -p` on pull requests. A teammate suggests adding `--dangerously-skip-permissions` (`bypassPermissions`) because `dontAsk` blocked an unlisted shell command. Why is that dangerous on a standard `CI` runner, and what is the right fix?
3. An engineering manager proposes letting an autonomous coding agent open `PR`s and auto-merge them if `SAST`, `unittest`, and an AI self-review all pass. What critical control is missing?

### Flashcards (Prompt -> Target Concept)
- **Card 1:** Five items bundled inside a Claude Code **Plugin** -> *?*
- **Card 2:** Which Claude Code permission mode is read-only for exploration/planning? -> *?*
- **Card 3:** Exit code a Claude Code `PreToolUse` hook returns to deterministically block a tool call -> *?*

### Teach-Back Prompt
Explain in 3–4 plain sentences to a DevOps lead why `dontAsk` with an explicit `allowed_tools` list is the default choice for `CI/CD`, and under what strict condition `bypassPermissions` is ever acceptable.

---

### Active Recall Answer Key

1. **Plugin (via internal marketplace):** Skills, hooks, subagents, slash commands, and vetted `MCP` configs. **Managed settings:** Centrally enforced `MCP` allowlists, blocked destructive commands, enterprise model endpoints, and mandatory audit hooks. **Team repo:** `CLAUDE.md` conventions and non-destructive local test commands.
2. On a shared `CI` runner that holds repository tokens or deployment secrets, `bypassPermissions` allows *any* tool or shell command—meaning a prompt injection in a `PR` diff could exfiltrate secrets. The right fix is keeping **`dontAsk`** and explicitly adding only the safe, scoped command to `allowedTools` (or moving truly broad execution into an isolated ephemeral sandbox with zero secrets).
3. **Human accountability (`PR` ownership).** Even with `SAST` and `unittest` passing, you must block bot self-approval and require a named human `PR` reviewer (plus `CODEOWNERS` on sensitive paths) so a human engineer understands and owns every shipped change.
4. **Flashcards:**
   - **Card 1:** Skills, hooks, subagents, slash commands, and `MCP` configurations.
   - **Card 2:** `plan` mode.
   - **Card 3:** Exit code `2`.
5. **Teach-Back Key Points:** `dontAsk` is deny-by-default for unattended runs: it never hangs waiting for a keyboard prompt, and it blocks any tool not explicitly listed in `allowed_tools`. `bypassPermissions` disables all tool checks and is only safe inside an isolated, ephemeral sandbox that has zero production secrets or network access to sensitive systems.

---

## 10. Mastery Checklist & Remediation

- [ ] **Plugin & Managed Settings Separation:** I can package Skills, hooks, subagents, commands, and `MCP` configs into a versioned plugin while enforcing `MCP` allowlists, blocked commands, and audit hooks in `managed-settings.json`. *(If not, review [Section 4.1](#41-packaging-and-distributing-claude-code-workflows) & [Section 5.1](#51-minimal-example-plugin-marketplace--managed-settings-json).)*
- [ ] **Claude Code & Agent SDK Configuration:** I can choose among all 6 permission modes (`default`, `acceptEdits`, `plan`, `auto`, `dontAsk`, `bypassPermissions`) and configure headless `claude -p` or `claude-agent-sdk` `CI` jobs safely. *(If not, review [Section 4.2](#42-agent-sdk-and-claude-code-configuration) & [Section 5.2](#52-production-example-headless-claude--p-ci-workflow--python-agent-sdk-runner).)*
- [ ] **Human Accountability for AI Code:** I can design `PR` gates with named human reviewers, `CODEOWNERS`, blocked bot self-approval, `SAST`, and `unittest` checks. *(If not, review [Section 4.3](#43-accountability-for-ai-generated-code) & [Section 5.3](#53-accountability-for-ai-generated-code-ci-pr-policy-gate).)*

---

## 11. Sources & Version Notes

*Verified `2026-12-01` against `RESEARCH/SOURCE-LEDGER.md` and `CCAR-P v1.1` (Effective December 7, 2026).*

- **Official requirement (`CCAR-P v1.1` Blueprint):** Domain 7 weight (`8%`) and all 3 named skills — [Exam Blueprint](../Exam-Blueprint.md) and the [Claude Certified Architect – Professional Exam Guide (Updated Dec 7)](https://cc.sj-cdn.net/instructor/6nizmqk8tpzpfjvt6qmmav7rh/public/1794946420/Claude_Certified_Architect_-_Professional_Exam_Guide_Updated_Dec_7.pdf).
- **Officially documented behavior (Claude Code):** Settings precedence (`managed-settings`), 6 permission modes (`default`, `acceptEdits`, `plan`, `auto`, `dontAsk`, `bypassPermissions`), exit-code-`2` hooks, Skills, plugins, marketplaces, and `-p` headless mode — [Claude Code Official Documentation](https://code.claude.com/docs/en/).
- **Officially documented behavior (Claude Agent SDK):** Python `claude-agent-sdk` (`0.2.x`) `ClaudeAgentOptions`, `query()`, `ClaudeSDKClient`, and `allowed_tools` — [anthropics/claude-agent-sdk-python](https://github.com/anthropics/claude-agent-sdk-python).
