# D8 — Agent Fleet Operations for Software Delivery (`10%`)

- **Exam Weight:** `10%` (~6 scored items)
- **Verified Named Skills (`v1.0`):** `Parallel Agent Orchestration for Engineering Work` · `Verification and AI Code Review Operations` · `Unattended and Event-Driven Agent Operations` · `Organization-Wide Coding Agent Configuration`
- **Canonical Core Modules:** [M06 Agents & Orchestration](../../../../06-AGENTS-AND-ORCHESTRATION/README.md) · [M07 Evaluation Engineering](../../../../07-EVALUATION-ENGINEERING/README.md) · [M08 Security & Governance](../../../../08-AI-SECURITY-AND-GOVERNANCE/README.md) · [M11 Advanced Agents & Durability](../../../../11-ADVANCED-AGENTS-AND-DURABILITY/README.md) · [M12 Coding Agents & AI SDLC](../../../../12-CODING-AGENTS-AND-AI-SDLC/README.md)
- **Runnable Diagnostic:** [cert_diagnostics.py (`evaluate_worktree_merge_gate`)](../cert_diagnostics.py)

---

## 1. Why This Domain Matters in Production

Operating a single coding assistant interactively is straightforward; operating a **fleet** of parallel, headless, and event-driven coding agents across an engineering organization introduces merge conflicts, unverified code generation outpacing human review, runaway unattended loops, and shadow MCP servers. Domain 8 tests your operational command of Claude Code fleets, verification pipelines, and enterprise-wide agent governance.

---

## 2. Mental Model: Isolated Worktrees & Shadow-to-Gate Calibration

Treat a coding-agent fleet like a distributed build farm: every agent works in an isolated `git worktree`, passes deterministic tests and conflict checks before touching `main`, and earns automated review authority only after shadow-mode calibration against human reviewers.

```mermaid
flowchart TD
    Task["Decomposed Engineering Epic"] --> W1["Agent 1 (--worktree wt-auth)"]
    Task --> W2["Agent 2 (--worktree wt-billing)"]
    W1 --> Gate["Merge Gate: Tests + Lint + File-Overlap Check"]
    W2 --> Gate
    Gate -->|"Conflict or Test Fail"| Block["Block Merge & Reassign"]
    Gate -->|"Clean & Passing"| Rev["AI Code Review (Shadow -> Calibrated Gate)"]
    Rev -->|"Human Oversight Approved"| Main["Merge to Main"]
```

### Core Mechanics Across All Four Skills
1. **Parallel Agent Orchestration for Engineering Work:**
   - **Task Decomposition & Worktree Isolation:** Decompose epics into disjoint file/module boundaries and run each Claude Code agent in an isolated `--worktree` branch so parallel edits never corrupt a shared working tree.
   - **Merge & Fleet Telemetry:** Run deterministic pre-merge checks for cross-worktree file overlaps, test/lint status, and fleet-level failure cohorts (e.g., an agent cohort repeatedly failing on a shared fixture).
2. **Verification and AI Code Review Operations:**
   - **Shadow Mode First:** When code generation outpaces human review, deploy AI code review in **shadow mode** first. Measure precision, recall, and false-positive noise against human reviewers before enabling merge-gating authority.
   - **Human Oversight Design:** Keep humans as the final authority on architectural changes, security-sensitive diffs, and cross-service migrations.
3. **Unattended and Event-Driven Agent Operations:**
   - **Headless & Scheduled Runs:** Use Claude Code headless mode (`claude -p`) for scheduled maintenance or event-driven Continuous Integration (`CI`) incident first response (triage logs, propose a minimal patch, run tests).
   - **Checkpointing, Notification & Escalation:** Bound unattended runs with `max_turns` and cost caps, checkpoint progress, notify owners with structured summaries, and escalate cleanly when confidence or test verification fails.
4. **Organization-Wide Coding Agent Configuration:**
   - **Managed Settings & Policies:** Enforce organization-wide Claude Code managed settings (higher precedence than user/project settings), **MCP server allowlists**, centralized OpenTelemetry export, and LLM gateway routing.
   - **Shared Asset Governance:** Gate shared prompts, `SKILL.md` Skills, plugins, and internal MCP servers behind a quality and security bar (code review, pinned versions, least-privilege permissions) before publishing across teams.

---

## 3. Python 3.12+ Merge Gate Example (`cert_diagnostics.py`)

```python
from cert_diagnostics import WorktreeResult, evaluate_worktree_merge_gate

fleet = [
    WorktreeResult("wt-1", "agent/auth", ("src/auth.py",), True, True, ai_review_shadow_only=True, human_approved=False),
    WorktreeResult("wt-2", "agent/ui", ("src/ui.py",), True, True, ai_review_shadow_only=False, human_approved=True),
]

report = evaluate_worktree_merge_gate(fleet)
print("Merge ready:", report.merge_ready_worktrees)
print("Blocked:", report.blocked_worktrees)
```

---

## 4. Readiness Checklist

- [ ] Can decompose engineering work across isolated `--worktree` branches and block overlapping or unverified merges.
- [ ] Know why AI code review must start in **shadow mode** and calibrate against human review before merge gating.
- [ ] Can design unattended/headless (`-p`) and CI/CD event-driven agents with checkpoints, budgets, and escalation rules.
- [ ] Know how to enforce org-wide managed settings, MCP allowlists, gateway routing, telemetry, and shared Skills governance.
