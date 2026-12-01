# D8 — Agent Fleet Operations for Software Delivery (`10%`)

- **Exam Weight:** `10%` (~6 scored items of 60)
- **Verified Named Skills (`v1.0`):** `Parallel Agent Orchestration for Engineering Work` · `Verification and AI Code Review Operations` · `Unattended and Event-Driven Agent Operations` · `Organization-Wide Coding Agent Configuration`
- **Canonical Core Modules:** [M06 Agents & Orchestration](../../../../06-AGENTS-AND-ORCHESTRATION/README.md) · [M07 Evaluation Engineering](../../../../07-EVALUATION-ENGINEERING/README.md) · [M08 Security & Governance](../../../../08-AI-SECURITY-AND-GOVERNANCE/README.md) · [M11 Advanced Agents & Durability](../../../../11-ADVANCED-AGENTS-AND-DURABILITY/README.md) · [M12 Coding Agents & AI SDLC](../../../../12-CODING-AGENTS-AND-AI-SDLC/README.md)
- **Runnable Diagnostic:** [cert_diagnostics.py (`evaluate_worktree_merge_gate`)](../cert_diagnostics.py)

---

## 1. Exam Scope & Objective Coverage Map

| Objective ID | Official Named Skill (`v1.0`) | Guide Section | Scenario Bank | Artifact Diagnostics | Question Bank |
|---|---|---|---|---|---|
| `D8.1` | Parallel Agent Orchestration for Engineering Work | [§4.1](#41-parallel-agent-orchestration-for-engineering-work-d81), [§5.1](#51-minimal-worktree-merge-gate-cert_diagnosticspy) | [`S19`](../Scenario-Bank/Scenarios.md#s19--parallel-git-worktree-collisions--uncalibrated-ai-review-d81-d82) | [`DIAG-10`](../Artifact-Diagnostics/Diagnostics.md#diag-10--parallel-worktree-collision--uncalibrated-ai-gate-domain-8) | [`Q30`](../Question-Bank/Questions.md#q30-d81--parallel-agent-orchestration) |
| `D8.2` | Verification and AI Code Review Operations | [§4.2](#42-verification-and-ai-code-review-operations-d82), [§5.2](#52-production-shadow-mode-ai-review-calibration--headless-ci-runner) | [`S19`](../Scenario-Bank/Scenarios.md#s19--parallel-git-worktree-collisions--uncalibrated-ai-review-d81-d82) | [`DIAG-10`](../Artifact-Diagnostics/Diagnostics.md#diag-10--parallel-worktree-collision--uncalibrated-ai-gate-domain-8) | [`Q31`](../Question-Bank/Questions.md#q31-d82--verification-and-ai-code-review-operations) |
| `D8.3` | Unattended and Event-Driven Agent Operations | [§4.3](#43-unattended-and-event-driven-agent-operations-d83), [§5.2](#52-production-shadow-mode-ai-review-calibration--headless-ci-runner) | [`S20`](../Scenario-Bank/Scenarios.md#s20--unattended-ci-incident-responders--org-wide-governance-d83-d84) | — | [`Q32`](../Question-Bank/Questions.md#q32-d83--d84--unattended-operations--org-wide-configuration) |
| `D8.4` | Organization-Wide Coding Agent Configuration | [§4.4](#44-organization-wide-coding-agent-configuration-d84), [§5.3](#53-production-organization-wide-managed-settings--mcp-allowlist-governance) | [`S20`](../Scenario-Bank/Scenarios.md#s20--unattended-ci-incident-responders--org-wide-governance-d83-d84) | — | [`Q32`](../Question-Bank/Questions.md#q32-d83--d84--unattended-operations--org-wide-configuration) |

---

## 2. Prerequisites

Before studying Domain 8, you should understand:
1. Git branching and `git worktree` isolation for concurrent checkouts of the same repository.
2. Continuous Integration and Continuous Delivery (`CI/CD`) pipelines, automated test/lint gates, and pull-request review workflows.
3. Basic precision/recall calibration concepts from [Domain 5](./D5-Evaluation-Engineering-QA.md) and Model Context Protocol (`MCP`) allowlisting from [Domain 7](./D7-Runtime-Guardrails-Security.md).

---

## 3. Core Mental Model

Operating a single coding assistant interactively is straightforward; operating a **fleet** of parallel, headless, and event-driven coding agents across an engineering organization introduces merge conflicts, unverified code generation outpacing human review, runaway unattended loops, and shadow `MCP` servers.

Treat a coding-agent fleet like a **distributed build farm**: every agent works in an isolated `git worktree`, passes deterministic tests and file-overlap checks before touching `main`, earns automated review authority only after shadow-mode calibration against human reviewers, and obeys organization-wide managed policies that local developer configs cannot override.

```mermaid
---
config:
  fontFamily: "Arial, sans-serif"
  flowchart:
    htmlLabels: false
    padding: 16
---
flowchart TD
    Task["Decomposed\nEngineering Epic"] --> W1["Agent 1\n(--worktree wt-auth)"]
    Task --> W2["Agent 2\n(--worktree wt-billing)"]
    W1 --> Gate["Merge Gate: Tests +\nLint + File-Overlap"]
    W2 --> Gate
    Gate -->|"Conflict or\nTest Fail"| Block["Block Merge & Reassign"]
    Gate -->|"Clean & Passing"| Rev["AI Code Review\n(Shadow -> Gate)"]
    Rev -->|"Human Oversight\nApproved"| Main["Merge to Main"]
```

---

## 4. Concepts & Technical Deep Dives

### 4.1 Parallel Agent Orchestration for Engineering Work (`D8.1`)

#### Task Decomposition & `--worktree` Isolation
Running multiple coding agents in the same working directory causes `git index.lock` collisions and silent file overwrites. Instead:
- **Decompose epics into disjoint boundaries:** Assign each agent a non-overlapping module or file scope (e.g., `src/auth/` vs. `src/billing/`).
- **Isolate with `git worktree`:** Launch each Claude Code instance with `--worktree` (`claude --worktree wt-auth`) so every agent operates on its own branch and working tree.
- **Deterministic Merge Gate:** Before merging any worktree branch, verify (1) zero cross-worktree file overlaps, (2) passing unit/integration tests and linters, and (3) review status.

#### Diagnosing Fleet-Level Failure Modes from Telemetry
Individual agent retries hide systemic problems. Aggregate fleet telemetry by repository, fixture, and tool error: if **40% of parallel agents fail on the same database test fixture**, retrying those agents burns budget without fixing the root cause. Pause dispatch, fix the shared fixture or environment centrally, and then resume.

---

### 4.2 Verification and AI Code Review Operations (`D8.2`)

When coding agents accelerate pull-request (`PR`) volume, code generation outpaces human review capacity. Enabling an uncalibrated AI reviewer as a mandatory merge blocker on day one creates noisy false positives that stall hotfixes and erode developer trust.

- **Shadow Mode First:** Deploy AI code review in **shadow mode**—it posts comments or logs findings privately without blocking merges.
- **Calibrate Against Human Reviewers:** Measure **precision** (what fraction of AI-flagged issues human reviewers agree are real bugs), **recall** (what fraction of human-caught bugs the AI also caught), and **false-positive noise rate**. Grant merge-gating authority only on narrow, high-precision checks after calibration passes.
- **Human Oversight Design:** Keep humans as the final approval authority for **architectural changes**, **security-sensitive diffs** (authentication, cryptography, permissions), and **cross-service schema migrations**.

---

### 4.3 Unattended and Event-Driven Agent Operations (`D8.3`)

Unattended agents run without a developer watching the terminal—on a schedule (dependency hygiene, flaky-test triage), toward a goal, or as **event-driven responders** triggered by `CI/CD` failures or production alerts.

- **Headless Mode (`claude -p`):** Run non-interactive workflows with `claude -p "<prompt>" --output-format json --max-turns <N>` (plus `--max-budget-usd` / `--allowedTools` where applicable) so scripts can parse structured JSON output deterministically.
- **Checkpointing & Bounded Loops:** Always bound unattended agents with explicit turn limits (`max_turns`) and cost caps so a missing file or flaky test never triggers an infinite loop.
- **Notification & Escalation Design:** Emit structured summaries (root cause hypothesis, failing test logs, proposed minimal patch link) to the owning channel/on-call engineer, and **escalate cleanly** to a human whenever test verification fails or confidence is low.

---

### 4.4 Organization-Wide Coding Agent Configuration (`D8.4`)

#### Managed Settings Precedence
Enterprise security cannot rely on developers voluntarily copying a `.claude/settings.json` file. Claude Code enforces a strict configuration precedence hierarchy where **organization-wide managed policies** sit at the top and **cannot be overridden** by user (`~/.claude/settings.json`), project (`.claude/settings.json`), or local (`.claude/settings.local.json`) settings:

1. **Enterprise Managed Settings / Policies** *(highest precedence—non-overridable)*
2. **Command-Line Flags** (where permitted by policy)
3. **Local Project Settings** (`.claude/settings.local.json`)
4. **Shared Project Settings** (`.claude/settings.json`)
5. **User Settings** (`~/.claude/settings.json`, *lowest precedence*)

#### Enterprise Controls & Shared Asset Governance
- **`MCP` Allowlists & Gateway Routing:** Restrict which Model Context Protocol (`MCP`) servers agents may connect to via managed allowlists, and route all model traffic through an enterprise LLM gateway for rate-limit pooling, `ZDR` compliance, and cost attribution.
- **Centralized Telemetry:** Export OpenTelemetry (`OTel`) traces and usage metrics fleet-wide to detect failure cohorts and cost anomalies.
- **Shared Asset Quality & Safety Bar:** Before sharing prompts, `SKILL.md` Skills, plugins, or internal `MCP` servers across teams, require code review, pinned versions/hashes, least-privilege tool permissions, and automated eval checks.

---

## 5. Progressive Worked Examples (Python 3.12+)

### 5.1 Minimal: `--worktree` Merge Gate (`cert_diagnostics.py`)

```python
from cert_diagnostics import WorktreeResult, evaluate_worktree_merge_gate

fleet = [
    WorktreeResult(
        worktree_id="wt-1",
        branch="agent/auth",
        modified_files=("src/auth.py",),
        tests_passed=True,
        lint_passed=True,
        ai_review_shadow_only=True,
        human_approved=False,
    ),
    WorktreeResult(
        worktree_id="wt-2",
        branch="agent/ui",
        modified_files=("src/ui.py",),
        tests_passed=True,
        lint_passed=True,
        ai_review_shadow_only=False,
        human_approved=True,
    ),
]

report = evaluate_worktree_merge_gate(fleet)
print("Merge ready:", report.merge_ready_worktrees)
print("Blocked:", report.blocked_worktrees)
for reason in report.findings:
    print("-", reason)
```

**Why this works & edge cases:**
- `wt-1` passed tests and lint, but because its AI review is **shadow-only** and `human_approved=False`, the gate blocks it from auto-merging to `main`.
- If `wt-1` and `wt-2` both modified `src/shared_config.py`, `evaluate_worktree_merge_gate` flags the file overlap and blocks both until conflicts are resolved.

---

### 5.2 Production: Shadow-Mode AI Review Calibration & Headless `CI` Runner

```python
from dataclasses import dataclass
import json
import subprocess


@dataclass(frozen=True)
class ShadowReviewCalibration:
    precision: float
    recall: float
    promote_to_gate: bool


def calibrate_shadow_ai_review(
    ai_flagged_prs: set[str],
    human_flagged_prs: set[str],
    *,
    min_precision: float = 0.85,
    min_recall: float = 0.75,
) -> ShadowReviewCalibration:
    """Compare shadow-mode AI review flags against human reviewer ground truth."""
    true_positives = len(ai_flagged_prs & human_flagged_prs)
    precision = true_positives / len(ai_flagged_prs) if ai_flagged_prs else 0.0
    recall = true_positives / len(human_flagged_prs) if human_flagged_prs else 0.0
    return ShadowReviewCalibration(
        precision=round(precision, 3),
        recall=round(recall, 3),
        promote_to_gate=(precision >= min_precision and recall >= min_recall),
    )


def build_headless_ci_triage_command(failing_job_url: str, max_turns: int = 8) -> list[str]:
    """Construct a bounded headless Claude Code CLI command for CI incident triage."""
    prompt = (
        f"Inspect CI failure at {failing_job_url}. Summarize root cause, propose a minimal "
        "patch without pushing to main, and output JSON with keys: summary, confidence, escalate."
    )
    return [
        "claude",
        "-p",
        prompt,
        "--output-format",
        "json",
        "--max-turns",
        str(max_turns),
    ]


# Example calibration check:
cal = calibrate_shadow_ai_review(
    ai_flagged_prs={"pr-10", "pr-11", "pr-12", "pr-99"},
    human_flagged_prs={"pr-10", "pr-11", "pr-12"},
)
print("Shadow calibration:", cal)
print("Headless CI cmd:", build_headless_ci_triage_command("https://ci.example/runs/4821"))
```

**Why this works & edge cases:**
- `calibrate_shadow_ai_review` prevents premature merge-gating: if `ai_flagged_prs` includes too many false positives (`precision < 0.85`), `promote_to_gate` stays `False`.
- `build_headless_ci_triage_command` enforces `--output-format json` (machine-parseable for escalation routing) and `--max-turns 8` (preventing runaway unattended loops).

---

### 5.3 Production: Organization-Wide `managed-settings.json` & `MCP` Allowlist Governance

An enterprise `managed-settings.json` enforces non-overridable `MCP` allowlists, gateway routing, and telemetry:

```json
{
  "allowedMcpServers": [
    { "serverName": "internal-github-mcp" },
    { "serverName": "internal-jira-mcp" }
  ],
  "deniedMcpServers": [
    { "serverName": "*" }
  ],
  "env": {
    "ANTHROPIC_BASE_URL": "https://llm-gateway.internal.acme.com",
    "CLAUDE_CODE_ENABLE_TELEMETRY": "1",
    "OTEL_EXPORTER_OTLP_ENDPOINT": "https://otel-collector.internal.acme.com"
  }
}
```

```python
from typing import Any


def resolve_effective_mcp_servers(
    managed_policy: dict[str, Any],
    user_settings: dict[str, Any],
) -> list[str]:
    """Enforce managed-policy precedence: user settings cannot enable unallowlisted MCPs."""
    allowed = {
        entry["serverName"] for entry in managed_policy.get("allowedMcpServers", [])
    }
    requested = set(user_settings.get("enabledMcpjsonServers", []))
    return sorted(requested & allowed)


print(
    "Effective MCPs:",
    resolve_effective_mcp_servers(
        {"allowedMcpServers": [{"serverName": "internal-github-mcp"}]},
        {"enabledMcpjsonServers": ["internal-github-mcp", "untrusted-community-mcp"]},
    ),
)
```

**Why this works & edge cases:**
- Even if a developer adds `"untrusted-community-mcp"` to `~/.claude/settings.json`, managed policy precedence filters it out deterministically.
- Routing `ANTHROPIC_BASE_URL` through an internal gateway guarantees centralized `ZDR`, rate-limit sharing, and cost attribution across the entire fleet.

---

## 6. Decision Frameworks & Constraint-Flip Scenarios

### Constraint Flip 1: Developer Local Override vs. Organization Security
- **Initial state:** Developers configure `~/.claude/settings.json` locally for convenience.
- **Flip:** A developer installs an unreviewed community `MCP` server locally that has broad filesystem/network access.
- **Correct decision:** Enforce **organization-wide managed settings** with an explicit `MCP` allowlist and gateway routing. Managed settings sit at the top of precedence and block the unapproved `MCP` server automatically.

### Constraint Flip 2: Fleet-Wide Failure Spike on Shared Fixture
- **Initial state:** 20 parallel `--worktree` agents are dispatched across a monorepo.
- **Flip:** Fleet telemetry shows `40%` of agents failing on the exact same integration-test database fixture.
- **Correct decision:** **Do not blindly retry each agent.** Halt new dispatches, diagnose and fix the shared test fixture centrally, and then re-dispatch the failed cohort.

### Constraint Flip 3: AI Code Review Blocking Urgent Hotfixes
- **Initial state:** AI code review was enabled as a mandatory merge gate to clear a growing `PR` backlog.
- **Flip:** Developers report `35%` false-positive blocks on valid production hotfixes and start bypassing `CI`.
- **Correct decision:** **Demote AI code review back to shadow mode**, calibrate precision/recall against human reviewers on historical `PR`s, and keep human sign-off for architectural and security-sensitive diffs.

---

## 7. Failure Modes & Troubleshooting

| Symptom | Likely causes | Evidence to inspect | Correct diagnosis | Recommended fix | Exam trap |
|---|---|---|---|---|---|
| Parallel coding agents hit `git index.lock` or overwrite edits | Multiple agents running in one shared working directory | Git lock errors, overwritten uncommitted diffs | Missing `--worktree` isolation and disjoint task boundaries | Run each agent in `--worktree` with disjoint file scopes + overlap gate | Adding a `sleep()` delay between agents in the same directory |
| `40%` of parallel agents fail simultaneously | Broken shared test fixture, flaky CI dependency, or env drift | Fleet telemetry grouped by failing test / error signature | Systemic environment/fixture failure, not individual agent error | Pause dispatch and fix the shared fixture centrally | Configuring automatic `max_retries=5` per agent |
| AI code review stalls `PR` velocity with noisy comments | AI reviewer enabled as hard gate without shadow calibration | False-positive rate vs. human reviewer agreement | Uncalibrated AI reviewer promoted directly to merge-gating | Run in shadow mode first; calibrate precision/recall against humans | Increasing model temperature or removing all automated checks |
| Unattended `claude -p` responder burns `$200` overnight | Missing `--max-turns` / budget cap and missing escalation | Headless session transcript showing repeated failed test loops | Unbounded unattended loop without checkpointing or escalation | Set `--max-turns`, cost caps, checkpoints, and human escalation | Switching the headless agent to a more expensive model to "finish faster" |
| Engineers connect to unapproved external `MCP` servers | Relying on wiki guidelines instead of managed settings | Local `~/.claude/settings.json` vs. enterprise telemetry | Missing org-wide managed policy precedence & `MCP` allowlist | Deploy managed settings with `MCP` allowlists + LLM gateway routing | Asking developers to uninstall community `MCP`s manually |

---

## 8. What Candidates Commonly Confuse

| Concept A | Concept B | Difference | How to identify in a scenario | Memory aid |
|---|---|---|---|---|
| **Single-Repo Parallel Agents** | **`--worktree` Isolated Fleet** | Shared directory corrupts git state; `--worktree` gives each agent an isolated branch/tree | Scenario mentions parallel agents hitting `git` locks or overwriting files | **Parallel = `--worktree`** |
| **Shadow-Mode AI Review** | **Merge-Gating AI Review** | Shadow logs/comments without blocking; Merge-gating blocks `PR`s after calibration | Scenario asks how to deploy AI review safely when `PR`s outpace humans | **Shadow first, Gate after calibration** |
| **Individual Agent Retry** | **Fleet-Cohort Diagnosis** | Retries fix transient blips; cohort diagnosis fixes shared fixture/env failures | Telemetry shows `40%` of fleet failing on the same test | **40% failing together = Fix the shared root** |
| **User/Project `settings.json`** | **Enterprise Managed Policy** | Local settings are developer-editable; managed settings sit at top precedence and cannot be overridden | Developer installs an unapproved `MCP` locally | **Managed policy always wins** |
| **Interactive `claude`** | **Headless `claude -p`** | Interactive waits for human typing; `-p` runs unattended in `CI/CD` with `--output-format json` | Scenario describes automated `CI` incident first response | **`-p` = Programmatic / Pipeline** |

---

## 9. Active Recall, Flashcards & Teach-Back Prompts

### Knowledge Check Questions
1. **Q1:** You dispatch 6 parallel Claude Code agents on a monorepo. Two agents edit `src/config.py` and overwrite each other's changes. What two controls prevent this?
2. **Q2:** Why should AI code review be deployed in **shadow mode** before becoming a merge gate?
3. **Q3:** What three safeguards must wrap an unattended `claude -p` `CI/CD` incident responder?
4. **Q4:** A developer adds an unapproved community `MCP` server to `~/.claude/settings.json`. How does enterprise configuration stop it?

### Flashcards
- **Card 1:** *Front:* What CLI flag isolates parallel Claude Code agents on separate branches? *Back:* `--worktree`.
- **Card 2:** *Front:* Which configuration layer has highest precedence in Claude Code? *Back:* Organization-wide **managed settings/policies** (cannot be overridden by user/project settings).
- **Card 3:** *Front:* Which diffs must retain human oversight even after AI code review is calibrated? *Back:* Architectural changes, security-sensitive diffs, and cross-service migrations.

### Teach-Back Prompt
Explain to an engineering VP why deploying AI code review in shadow mode for 2 weeks is faster in the long run than enabling it as a hard merge blocker on day one.

---

### Active Recall Answer Key
1. **A1:** **(1) Disjoint task decomposition** with isolated **`--worktree`** branches per agent, and **(2) a pre-merge file-overlap + test/lint gate** that blocks overlapping edits.
2. **A2:** Shadow mode lets you measure **precision, recall, and false-positive noise** against human reviewers before risking developer trust or blocking urgent hotfixes.
3. **A3:** **(1) Bounded `--max-turns` and cost caps**, **(2) checkpointing + structured JSON summaries**, and **(3) clean escalation to an on-call human** when verification fails.
4. **A4:** **Organization-wide managed settings** sit at the top of configuration precedence and enforce an explicit **`MCP` allowlist** (plus gateway routing) that user/project configs cannot override.

---

## 10. Mastery Checklist & Remediation

- [ ] Can decompose epics across isolated `--worktree` branches, enforce overlap/test merge gates, and diagnose fleet-wide failure cohorts -> *Review [§4.1](#41-parallel-agent-orchestration-for-engineering-work-d81) & [§5.1](#51-minimal-worktree-merge-gate-cert_diagnosticspy)*.
- [ ] Know how to launch AI code review in **shadow mode**, calibrate against human reviewers, and preserve human oversight on high-risk diffs -> *Review [§4.2](#42-verification-and-ai-code-review-operations-d82) & [§5.2](#52-production-shadow-mode-ai-review-calibration--headless-ci-runner)*.
- [ ] Can design unattended/event-driven `claude -p` responders with `--max-turns`, cost caps, checkpoints, and escalation -> *Review [§4.3](#43-unattended-and-event-driven-agent-operations-d83) & [§5.2](#52-production-shadow-mode-ai-review-calibration--headless-ci-runner)*.
- [ ] Can enforce org-wide managed settings precedence, `MCP` allowlists, `OTel` telemetry, gateway routing, and shared `SKILL.md`/prompt governance -> *Review [§4.4](#44-organization-wide-coding-agent-configuration-d84) & [§5.3](#53-production-organization-wide-managed-settings--mcp-allowlist-governance)*.

---

## 11. Sources & Version Notes

*Verified against official sources on `2026-12-01`.*

| Claim / API / Policy | Evidence Label | Source |
|---|---|---|
| `CCDV-P` Domain 8 weight (`10%`) and 4 named skills (`v1.0`) | **Official requirement** | [CCDV-P Exam Guide PDF](../../official-guides/Claude_Certified_Developer-Professional_Exam_Guide.pdf) (`SRC-024`) |
| Claude Code `--worktree`, `-p` headless mode, managed settings precedence, `MCP` allowlists, `OTel` telemetry, `SKILL.md` Skills | **Officially documented behavior** | [Claude Code Official Documentation](https://code.claude.com/docs/en/) (`SRC-019`) |
| Parallel worktree merge gate diagnostic | **Engineering best practice** | [`cert_diagnostics.py`](../cert_diagnostics.py) |
