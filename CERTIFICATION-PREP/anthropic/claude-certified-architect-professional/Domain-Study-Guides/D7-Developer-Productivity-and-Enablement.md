# Domain 7: Developer Productivity and Operational Enablement (`8%`)

Domain 7 (`8%`) tests how an architect scales **Claude Code** and the **Claude Agent SDK** from a single team's local experiment to a governed, organization-wide engineering capability—without sacrificing safety or human accountability.

---

## 1. Packaging and Distributing Claude Code Workflows

When a workflow proven on one team needs to roll out across an organization, package it cleanly rather than copy-pasting ad-hoc markdown files:
- **Plugin Contents:** Bundle reusable **Skills**, **Hooks**, **Subagents**, **Slash Commands**, and **MCP configurations** into a versioned plugin distributed through an internal **marketplace**.
- **Central Managed Settings vs. Team Flexibility:**
  - **Enforce Centrally (`managed settings`):** Blocked dangerous tools/commands, approved `MCP` server allowlists, enterprise model endpoints (`Bedrock`/`Vertex`/`Foundry` or approved `Anthropic API` org), and mandatory audit/telemetry hooks.
  - **Leave to Teams:** Repo-specific `CLAUDE.md` conventions, domain Skills, and non-destructive test/lint commands.

```mermaid
flowchart TD
    Org["Central Platform Team (Managed Settings + Marketplace)"] --> Enforced["Centrally Enforced: MCP allowlist, blocked commands, audit hooks"]
    Org --> Plugin["Versioned Plugin: Skills, Subagents, Commands"]
    Plugin --> Team["Product Team Repo: Local CLAUDE.md + CI Workflow"]
    Enforced --> Team
```

---

## 2. Agent SDK and Claude Code Configuration

Understand the six **permission modes** and when each is safe—especially in **headless / CI operation**:

| Permission Mode | Behavior | Safe Use Case |
|---|---|---|
| `default` | Prompts user before file edits and tool/shell execution | Interactive local development on unfamiliar codebases |
| `acceptEdits` | Auto-approves file edits; still prompts on shell/external tools | Trusted local refactoring with human oversight on commands |
| `plan` | Read-only exploration and planning; no edits or writes | Architecture review, incident triage, pre-change analysis |
| `auto` | Classifier-assisted automated approvals within policy bounds | Guided automation where policy classifier screens actions |
| `dontAsk` | Denies any tool not explicitly pre-approved in allowlist | **Recommended for unattended CI/headless workflows** with tight allowlists |
| `bypassPermissions` | Skips all permission prompts | **Only inside isolated, ephemeral sandboxes** with zero prod secrets |

Use **hooks** (deterministic pre-tool or post-tool scripts) to enforce formatting, secret scanning, or test execution regardless of model intent, and use **subagent definitions** to isolate noisy research tasks from the main coding context.

---

## 3. Accountability for AI-Generated Code

AI-assisted development accelerates code generation, which makes **human ownership** non-negotiable:
- **Enforceable Controls:** Require named human Pull Request (`PR`) reviewers (blocking self-approval by bot accounts), `CODEOWNERS` sign-off on sensitive paths, automated static analysis (`SAST`) + unit/integration test gates in CI, and explicit attribution/review checklists so the merging engineer understands and owns every line shipped.
- **Anti-Pattern:** Allowing an autonomous coding agent to open *and* auto-merge PRs to `main` without human review, or relying on "Claude reviewed its own diff" as the sole quality gate.

---

## 4. Readiness Checklist

- [ ] Can I separate centrally enforced **managed settings** from team-level **plugin** contents?
- [ ] Do I know the difference between `dontAsk` (deny unallowed in CI) and `bypassPermissions` (sandbox-only)?
- [ ] Can I design a CI/PR review workflow that preserves human ownership of AI-generated code?
