# Cross-Domain Deep Dive: Agent Fleet Operations, Worktree Isolation & Enterprise Governance (`CCDV-P` `D8.1`–`D8.4`)

> **Exam Domain Alignment:** Claude Certified Developer – Professional (`CCDV-P` `v1.0`, Effective November 2026 — Domain 8: Agent Fleet Operations for Software Delivery, **`10%`** of exam weight, covering approximately `6` scored items of `60`).
>
> **Companion Resources:** [D8 Agent Fleet Operations Study Guide](../Domain-Study-Guides/D8-Agent-Fleet-Operations.md) · [`cert_diagnostics.py` (`evaluate_worktree_merge_gate`)](../cert_diagnostics.py) · [CCDV-P Production Scenario Bank (`S19`–`S20`)](./Scenarios.md)

---

## 1. Why This Matters (And an Everyday Analogy)

Working with a single coding assistant in your own terminal feels comfortable because you can watch every edit, run your tests, and stop a bad idea in seconds. Operating a **fleet** of parallel, scheduled, and event-driven coding agents across an engineering organization is a completely different problem. When twenty agents edit code at the same time, they can step on each other's files, flood human reviewers with pull requests (`PR`s), burn money in silent retry loops overnight, and connect to unapproved external tools.

Think of building software with an agent fleet like **building a house with ten carpenters at once**.

- If all ten carpenters squeeze into the same living room and grab the same saw, they bump elbows, knock down each other's walls, and argue over the blueprints. In Git, that is what happens when multiple agents share one working directory and overwrite each other's uncommitted changes.
- Instead, you give each carpenter a **separate workshop** and a clear blueprint for one room (such as the kitchen or the porch). In Git, each workshop is an isolated **`git worktree`**.
- Before any finished wall joins the main house, a **building inspector** checks that the measurements match, nothing overlaps another carpenter's wall, and the wiring passes safety codes. In software delivery, that inspector is your **deterministic pre-merge gate** (unit tests, linters, and cross-worktree file-overlap checks).
- When you hire a brand-new trainee inspector (an **artificial intelligence (`AI`) code reviewer**), you do **not** let them halt the entire construction site on day one. You have them **shadow** a senior inspector first so you can measure how often they catch real defects versus raising false alarms.
- Finally, the city's **building code** applies to every workshop on the block, even if one carpenter hangs a personal checklist on their wall. In an enterprise, that non-overridable code is **`managed-settings.json`**.

That single mental model unlocks every objective in Domain 8 (`D8.1` through `D8.4`).

---

## 2. Visual Architecture Maps

### 2.1 Parallel `git --worktree` Fan-Out & Pre-Merge Overlap Gate (`D8.1`)

Every parallel coding agent gets its own directory and branch via `git worktree`, and every branch passes through a deterministic overlap and verification gate before touching `main`.

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    Epic["Decomposed Epic\n(Disjoint Scopes)"] --> W1["Agent 1 Worktree\n(--worktree wt-auth)"]
    Epic --> W2["Agent 2 Worktree\n(--worktree wt-billing)"]
    Epic --> W3["Agent 3 Worktree\n(--worktree wt-ui)"]
    W1 --> Tests["Run Automated\nTests & Linter"]
    W2 --> Tests
    W3 --> Tests
    Tests --> Overlap["Check Cross-Worktree\nFile Overlaps"]
    Overlap -->|"Overlap or\nTest Failure"| Block["Block Merge &\nReassign Scope"]
    Overlap -->|"Clean & Passing"| Review["Fresh AI Reviewer\n(Shadow or Gate)"]
    Review -->|"Approved &\nPolicy Satisfied"| Main["Merge Safely\nInto main"]
```

### 2.2 AI Code Review Shadow-to-Gate Promotion Lifecycle (`D8.2`)

AI code review earns merge-blocking authority gradually by proving its accuracy against human reviewers—never by blocking developers on day one.

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    Start["Deploy AI Reviewer\nIn Shadow Mode"] --> Log["Log Findings Privately\n(Do Not Block PRs)"]
    Log --> Compare["Compare Against\nHuman Review Ground Truth"]
    Compare --> Cal{"Precision >= 0.85 &\nRecall >= 0.75?"}
    Cal -->|"No (Too Noisy)"| Tune["Tune Rules & Prompts\n(Stay in Shadow Mode)"]
    Tune --> Log
    Cal -->|"Yes (Calibrated)"| Narrow["Gate Narrow, High-Signal\nChecks Automatically"]
    Narrow --> Human["Keep Human Sign-Off\nFor High-Risk Diffs"]
    Human --> Monitor["Monitor False-Positive\nRate Continuously"]
    Monitor -->|"Noise Spikes"| Demote["Demote Back to\nShadow Mode"]
    Demote --> Log
```

---

## 3. Core Concepts: From Simple Happy Path to Production Fleet

### 3.1 Parallel Coding-Agent Orchestration (`D8.1`)

#### Why a Single Folder Breaks Down
When two Claude Code instances run inside the same local repository folder, both processes write to the same working tree and the same `.git/index.lock` file. One agent edits `src/config.py`, the second agent reads the stale version or overwrites the change, and Git throws lock collisions. Adding a `sleep()` delay between turns does not solve the race because uncommitted changes still collide on disk.

#### Step 1: Decompose Tasks Into Disjoint File Boundaries
Before launching a fleet, break a large engineering epic into **disjoint modules or file scopes**. For example, assign Agent 1 to `src/auth/`, Agent 2 to `src/billing/`, and Agent 3 to `src/ui/`. If a shared contract file such as `src/config.py` must change, assign it to **one owner first**, merge that small interface change, and only then fan out the dependent tasks.

#### Step 2: Isolate Each Agent With `git --worktree`
A **Git worktree** gives you a second working directory backed by the same repository history, checked out to its own branch. In Claude Code, passing `--worktree` creates an isolated directory and branch automatically for each agent:

```bash
# Launch two independent agents on isolated branches and working trees.
claude --worktree wt-auth    -p "Implement token refresh in src/auth/"
claude --worktree wt-billing -p "Add invoice retry helper in src/billing/"
```

Because each agent has its own checkout, neither agent can trigger `git index.lock` contention or silently overwrite the other's files while working.

#### Step 3: Block Cross-Worktree File Overlaps Before Merge
Even with careful planning, an agent sometimes drifts outside its assigned folder and modifies a shared file (for example, `pyproject.toml` or `src/shared_config.py`). If you merge branches blindly in sequence, the second merge causes a surprise conflict or subtle behavioral regression.

Before merging any batch of agent branches into `main`, run a **deterministic pre-merge gate** that verifies:
1. Every branch passes automated unit tests, integration tests, and linters.
2. Every branch has zero raw Git merge conflicts against `main`.
3. **Zero cross-worktree file overlaps** exist across the batch (no file appears in more than one worktree's modified-file list).
4. Review policy is satisfied (human approval is required whenever AI review is still in shadow mode or the diff touches sensitive paths).

If two worktrees touch the same file, block **both** worktrees from auto-merging, resolve the conflict or reassign ownership explicitly, and re-run tests after merging the fix.

#### Step 4: Diagnose Fleet-Level Failures From Telemetry
When you run one agent, retrying a failed command occasionally works. When you run twenty agents in parallel, **retrying blind hides systemic outages**.

Always aggregate fleet telemetry by repository, failing test name, and error signature. Suppose your dashboard shows that **`40%` of parallel agents are failing on the exact same database test fixture**. That is not eight unlucky agents; it is a single broken shared fixture or environment drift. The right operational move is to:
1. **Pause new agent dispatches** immediately so you stop burning tokens and compute.
2. **Fix the shared fixture or continuous integration (`CI`) dependency centrally.**
3. **Re-dispatch only the failed cohort** once the baseline suite is green again.

---

### 3.2 Verification and AI Code Review Operations (`D8.2`)

#### The Review Bottleneck
Parallel coding agents can multiply `PR` volume overnight. When code generation outpaces human review capacity, teams feel tempted to switch on an AI code reviewer as a **mandatory merge blocker** on day one and drop human reviews. That shortcut backfires quickly: an uncalibrated AI reviewer raises noisy false positives that block urgent production hotfixes, train engineers to ignore warnings, and push teams to bypass `CI` checks altogether.

#### Roll Out AI Review in Shadow Mode First
Instead of blocking merges immediately, introduce AI code review in **shadow mode**:
1. The AI reviewer inspects every `PR` automatically and records its findings privately (or posts non-blocking advisory comments) while human engineers review the `PR` as usual.
2. After collecting a representative sample of `PR`s, compare the AI reviewer's flags against human reviewer ground truth using two core metrics:
   - **Precision:** Out of all `PR`s the AI reviewer flagged as having a bug, what fraction did human reviewers agree were real defects? Low precision means noisy false alarms that stall delivery.
   - **Recall:** Out of all real bugs that human reviewers caught, what fraction did the AI reviewer also catch? Low recall means missed defects slipping through.
3. Promote the AI reviewer to a **merge gate** only for narrow, high-precision checks once it meets calibrated thresholds (for example, `precision >= 0.85` and `recall >= 0.75`).
4. Monitor false-positive rates continuously. If a prompt update or new repository pattern causes noise to spike again, **demote the check back to shadow mode** while you retune it.

#### Always Use a Fresh Reviewer Instance (Never Self-Review)
One of the easiest mistakes in agentic software delivery is asking the same agent chat session that wrote the code to review its own diff ("Does your code look good?"). That fails because the authoring session suffers from **anchoring bias**: its context window is already full of its own assumptions, dead-end attempts, and justifications for why it chose a shortcut.

Always launch a **fresh reviewer instance** with a clean context window that receives **only the task specification, the Git diff, and the relevant policy or rubric**. A fresh instance evaluates the code on its actual merits and catches missed edge cases that the author overlooked.

#### Keep Humans in Charge of High-Risk Diffs
Even after AI code review is calibrated and gating routine style or defect checks, **human oversight remains mandatory** for:
- **Architectural changes** that reshape module boundaries or public application programming interface (`API`) contracts.
- **Security-sensitive diffs** touching authentication, authorization, cryptography, secrets handling, or permissions.
- **Cross-service schema migrations** that could break downstream consumers or corrupt production data.

---

### 3.3 Unattended and Event-Driven Agent Operations (`D8.3`)

An **unattended agent** runs without a developer watching the terminal. Common patterns in software delivery include:
- **Goal-driven runs:** Finish a well-scoped refactor or test-coverage task and open a draft `PR`.
- **Scheduled runs:** Perform nightly dependency hygiene, stale-flag cleanup, or flaky-test triage.
- **Event-driven responders:** Trigger automatically when a continuous integration and continuous delivery (`CI/CD`) pipeline fails or a production alert fires.

#### Running Headless With Safe Boundaries
Use Claude Code's non-interactive headless mode (`claude -p`) so scripts and `CI/CD` runners can invoke the agent and parse structured JavaScript Object Notation (`JSON`) output deterministically:

```bash
# Bounded, headless CI incident first-responder invocation.
claude -p "Inspect the failing CI job logs, summarize the root cause, and propose a minimal patch without pushing to main. Return JSON with keys: summary, confidence, escalate." \
  --output-format json \
  --max-turns 8 \
  --max-budget-usd 2.00 \
  --permission-mode dontAsk
```

Notice the four safeguards built into that single command:
1. **`--max-turns` and `--max-budget-usd`:** Prevent runaway loops where a missing file or flaky test causes the agent to spin for 90 turns and burn dozens of dollars overnight.
2. **`--output-format json`:** Produces machine-parseable output so downstream automation can route summaries cleanly without fragile regex scraping.
3. **`--permission-mode dontAsk` (with an explicit tool allowlist):** Fails closed when an action is not pre-approved, rather than hanging on a prompt or running unsafely with `--dangerously-skip-permissions` (`bypassPermissions`) on a shared `CI` runner.
4. **No direct push to `main`:** The responder opens a draft `PR` or diagnostic summary for review instead of mutating protected branches automatically.

#### Durable Checkpointing, Notifications, and Escalation
Unattended workflows must survive process restarts and fail gracefully:
- **Durable checkpoints:** Persist step-level state (such as which failing test was inspected, what hypothesis was generated, and which patch hash was tested) so a restarted runner resumes work instead of repeating completed steps.
- **Structured notifications:** Post a concise summary—root-cause hypothesis, failing test signature, cost spent, and link to any draft `PR`—to the owning team's Slack channel or incident ticket.
- **Clear escalation paths:** Whenever verification tests fail, confidence is low, or the budget cap is reached, stop retrying and escalate cleanly to the on-call engineer with the collected evidence attached.

---

### 3.4 Organization-Wide Coding-Agent Configuration (`D8.4`)

When an engineering organization grows from five developers to five hundred, relying on wiki pages or hoping everyone copies the right settings file into `~/.claude/settings.json` fails immediately. One engineer installs an unverified community Model Context Protocol (`MCP`) server with broad network access, and suddenly company source code is exposed.

#### Managed Settings Precedence (`deny > ask > allow`)
Enterprise governance relies on **`managed-settings.json`**, deployed centrally by IT or platform engineering (for example, via device management). Managed settings sit at the **very top of the configuration precedence hierarchy** and **cannot be overridden** by local or user configs:

1. **Enterprise Managed Settings (`managed-settings.json`)** — *Highest precedence; non-overridable.*
2. **Command-Line Interface (`CLI`) Flags** — *Only where permitted by managed policy.*
3. **Local Project Settings (`.claude/settings.local.json`)** — *Git-ignored personal overrides for one repo.*
4. **Shared Project Settings (`.claude/settings.json`)** — *Committed team defaults for one repo.*
5. **User Settings (`~/.claude/settings.json`)** — *Lowest precedence; personal global preferences.*

Within permission evaluation rules, Claude Code enforces strict safety ordering: **`deny > ask > allow`**. A single matching `deny` rule always blocks the tool call, even if a lower-priority file or project config contains an explicit `allow` rule for the same tool.

#### Team `.mcp.json` vs. Personal `~/.claude.json`
Knowing where to store `MCP` server definitions keeps credentials safe and setups reproducible:
- **Committed team `.mcp.json`:** Checked into the repository so every engineer shares the same approved internal `MCP` servers. **Never hardcode secrets** in `.mcp.json`; reference environment variables using **`${ENV_VAR}` expansion** (for example, `"Authorization": "Bearer ${INTERNAL_MCP_TOKEN}"`) so each engineer or `CI` runner injects its own short-lived token at runtime.
- **Personal `~/.claude.json`:** Lives outside the repository on one developer's machine for personal, user-scoped `MCP` connections or local experimentation. It must **never** bypass the organization's managed `MCP` allowlist (`allowedMcpServers` / `deniedMcpServers`).

#### Keeping Main Context Clean With `SKILL.md` and `context: fork`
Noisy workflows—such as scanning thousands of lines of `CI` failure logs, running multi-file grep audits, or pulling huge diagnostic traces—rapidly bloat an agent's main conversation window and degrade reasoning quality.

When packaging reusable engineering workflows in **`SKILL.md`** files, set **`context: fork`** in the Skill's YAML frontmatter for heavy, log-intensive tasks. Setting `context: fork` runs the Skill inside an **isolated subagent context**: all verbose logs stay inside the forked child window, and only the clean, compact summary returns to the caller's main conversation.

#### Telemetry, Gateway Routing, and Shared Asset Safety Bar
A mature enterprise `managed-settings.json` ties three operational pillars together:
- **Gateway routing (`ANTHROPIC_BASE_URL`):** Point the entire fleet at an internal large language model (`LLM`) gateway to centralize Zero Data Retention (`ZDR`) compliance, share rate-limit pools, enforce per-team budgets, and eliminate static personal API keys.
- **Centralized OpenTelemetry (`OTel`) telemetry:** Enable fleet-wide trace and usage exports (`CLAUDE_CODE_ENABLE_TELEMETRY=1` and `OTEL_EXPORTER_OTLP_ENDPOINT`) so platform teams can spot cohort failures (like the `40%` shared-fixture spike) and cost anomalies early.
- **Safety bar for shared prompts, Skills, and `MCP` servers:** Before distributing any internal prompt template, `SKILL.md` Skill, plugin, or `MCP` server across teams, require: (1) peer code review, (2) pinned versions or tool-schema hashes, (3) least-privilege tool permissions, and (4) automated evaluation checks passing in `CI`.

---

## 4. Worked Example: Worktree File-Overlap & Shadow-Review Merge Gate (Python 3.12+)

The repository's [`cert_diagnostics.py`](../cert_diagnostics.py) provides `WorktreeResult` and `evaluate_worktree_merge_gate` using only the Python standard library. The concise script below shows how a fleet orchestrator checks parallel worktrees for file overlaps, test status, and shadow-mode AI review before merging anything to `main`.

```python
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class WorktreeResult:
    """Verification snapshot for one isolated coding-agent git worktree."""

    worktree_id: str
    branch: str
    touched_files: tuple[str, ...]
    tests_passed: bool
    lint_passed: bool
    ai_review_shadow_only: bool
    human_approved: bool


def evaluate_fleet_gate(results: list[WorktreeResult]) -> tuple[list[str], dict[str, list[str]]]:
    """Block overlapping files, failing checks, and unapproved shadow-mode PRs."""
    file_owners: dict[str, list[str]] = {}
    for wt in results:
        for path in wt.touched_files:
            file_owners.setdefault(path, []).append(wt.worktree_id)
    overlaps = {path for path, owners in file_owners.items() if len(owners) > 1}

    ready: list[str] = []
    blocked: dict[str, list[str]] = {}
    for wt in results:
        reasons: list[str] = []
        if not wt.tests_passed or not wt.lint_passed:
            reasons.append("tests_or_lint_failed")
        if any(path in overlaps for path in wt.touched_files):
            reasons.append("cross_worktree_file_overlap")
        if wt.ai_review_shadow_only and not wt.human_approved:
            reasons.append("shadow_ai_review_requires_human_approval")
        (blocked.setdefault(wt.worktree_id, reasons) if reasons else ready.append(wt.worktree_id))
    return ready, blocked


fleet = [
    WorktreeResult("wt-auth", "agent/auth", ("src/auth.py", "src/config.py"), True, True, False, True),
    WorktreeResult("wt-billing", "agent/billing", ("src/billing.py", "src/config.py"), True, True, False, True),
    WorktreeResult("wt-ui", "agent/ui", ("src/ui.py",), True, True, True, False),
    WorktreeResult("wt-docs", "agent/docs", ("docs/api.md",), True, True, False, True),
]

ready_ids, blocked_map = evaluate_fleet_gate(fleet)
print("Ready to merge:", ready_ids)   # ['wt-docs']
print("Blocked:", blocked_map)        # wt-auth & wt-billing (overlap), wt-ui (shadow review)
```

Notice how clean and deterministic the verdict is:
- `wt-auth` and `wt-billing` both passed tests and human review, yet **both are blocked** because they both modified `src/config.py`.
- `wt-ui` has zero overlaps and passing tests, yet it is blocked because its AI review is still in **shadow mode** and no human has approved it yet.
- `wt-docs` is the only branch allowed to merge cleanly into `main`.

---

## 5. Common Exam Traps Table (`D8.1`–`D8.4`)

| Trap / Tempting Distractor | Why It Fails in Production | Correct CCDV-P Answer |
|---|---|---|
| Running multiple parallel agents in one shared directory with a `sleep()` delay | Uncommitted edits still overwrite each other and collide on `.git/index.lock`. | Assign disjoint file scopes and run each agent in an isolated **`git --worktree`** with a pre-merge overlap gate. |
| Configuring `max_retries=5` per agent when `40%` of the fleet fails simultaneously | Retries burn budget without fixing a broken shared test fixture or environment drift. | Pause dispatch, **diagnose the shared root cause from fleet telemetry**, fix it centrally, and re-dispatch. |
| Enabling AI code review as a hard merge blocker on day one to clear a `PR` backlog | Uncalibrated reviewers create noisy false positives that stall hotfixes and erode developer trust. | Roll out in **shadow mode** first, calibrate precision and recall against human reviewers, and gate only high-signal checks. |
| Asking the same agent chat session that wrote a patch to review its own code | Same-chat self-review suffers from anchoring bias and misses overlooked assumptions. | Spawn a **fresh reviewer instance** with a clean context receiving only the spec, diff, and review rubric. |
| Running `claude -p --dangerously-skip-permissions` (`bypassPermissions`) with no turn limit on shared `CI` | Creates severe security blast radius and risks runaway overnight spend loops. | Use **`--permission-mode dontAsk`** with an explicit allowlist, `--max-turns`, `--max-budget-usd`, checkpoints, and escalation. |
| Listing approved `MCP` servers in `CLAUDE.md` or relying on wiki guidelines | `CLAUDE.md` is advisory guidance, not an enforceable security boundary; user configs can bypass it. | Enforce **`managed-settings.json`** (`deny > ask > allow`), explicit `MCP` allowlists, and gateway routing. |
| Committing raw API tokens directly inside `.mcp.json` | Leaks static credentials into Git history and breaks per-user or per-service attribution. | Commit `.mcp.json` with **`${ENV_VAR}` expansion** only, and keep personal experimental configs in `~/.claude.json`. |
| Running noisy `CI` log-parsing Skills directly in the main conversation context | Verbose log dumps crowd out task instructions and degrade reasoning quality. | Configure **`SKILL.md` with `context: fork`** so heavy log processing stays in an isolated child context. |

---

## 6. Self-Test Check (`<details>` Practice Questions)

Work through each scenario below before expanding the answer key. Every question mirrors `CCDV-P` multi-constraint framing with explicit per-option rationales.

<details>
<summary><strong>Q1 (`D8.1` — Parallel Fleet Collisions & Shared Fixture Failure)</strong></summary>

An engineering team runs 12 parallel Claude Code agents against a monorepo. Two agents repeatedly overwrite each other's changes in `src/settings.py`, and fleet telemetry shows that 5 of the 12 agents (42%) failed on the exact same PostgreSQL integration-test fixture. What combination of actions resolves both issues?

- **A.** Run all agents in the same directory with a randomized 10-second sleep before every write, and set `max_retries=5` on each agent.
- **B.** Give each agent an isolated `git --worktree` with disjoint file scopes plus a pre-merge overlap gate, and pause dispatch to fix the shared PostgreSQL fixture centrally.
- **C.** Increase `max_turns` from 15 to 40 on all 12 agents so they have enough turns to resolve Git conflicts and retry the database fixture themselves.
- **D.** Merge all 12 agent branches into `main` first and let the nightly `CI` pipeline report which files conflicted.

<details>
<summary><strong>Reveal Answer & Rationales</strong></summary>

- **Domain & Main Topic:** `D8.1` — Parallel Agent Orchestration for Engineering Work (worktree isolation, overlap gating, and fleet-cohort telemetry diagnosis).
- **Correct Answer:** **B**
- **Why Correct:** Giving each agent an isolated `git --worktree` eliminates working-tree overwrites and `.git/index.lock` collisions, a pre-merge file-overlap gate stops two agents from silently colliding on `src/settings.py`, and pausing dispatch to fix a shared fixture stops wasting budget on a systemic outage affecting 42% of the fleet.
- **Why Other Options Are Incorrect:**
  - **A:** Sleeping between writes does not prevent concurrent file overwrites in a shared checkout, and retrying individual agents blindly does not repair a broken shared fixture.
  - **C:** More turns increase token spend and latency without fixing working-tree collisions or repairing the underlying database fixture.
  - **D:** Merging unverified, conflicting branches directly into `main` breaks the shared branch for every engineer on the team.
- **When to Pick Which (Exam Hint):** Whenever parallel coding agents collide on files, pick **`--worktree` + disjoint scopes + overlap gate**. Whenever a large cohort fails on the same error signature, pick **pause dispatch and fix centrally**.

</details>
</details>

<details>
<summary><strong>Q2 (`D8.2` — Shadow Mode & Fresh Reviewer Instance)</strong></summary>

A platform team adopted parallel coding agents, causing weekly `PR` volume to triple. They plan to ask each authoring agent to review its own diff at the end of its coding session and immediately enable that review as a mandatory merge blocker across all repositories, including authentication and database-migration `PR`s. What is the strongest corrective redesign?

- **A.** Keep the same-chat self-review step, but raise the authoring agent's `output_config.effort` to `"max"` and disable human review to clear the backlog faster.
- **B.** Remove automated review completely and require three human approvals on every single typo fix.
- **C.** Run a fresh AI reviewer instance in shadow mode first, calibrate precision and recall against human reviewers before gating narrow checks, and retain human sign-off for architectural, security, and cross-service schema diffs.
- **D.** Enable the AI reviewer as a hard merge blocker on day one, but add a note in `CLAUDE.md` telling developers to bypass `CI` if a hotfix gets stuck.

<details>
<summary><strong>Reveal Answer & Rationales</strong></summary>

- **Domain & Main Topic:** `D8.2` — Verification and AI Code Review Operations (shadow-mode calibration, fresh reviewer instance, and human oversight boundaries).
- **Correct Answer:** **C**
- **Why Correct:** A fresh reviewer instance avoids authoring anchoring bias, shadow mode measures precision and recall safely before blocking developer velocity, and keeping humans on architectural, security, and migration diffs protects high-risk surfaces.
- **Why Other Options Are Incorrect:**
  - **A:** Raising effort inside the same authoring chat still leaves self-review anchoring bias intact and removes essential human oversight on high-risk diffs.
  - **B:** Dropping automated verification altogether fails to address the `PR` bottleneck and wastes senior reviewer attention on trivial checks.
  - **D:** Blocking merges on day one with an uncalibrated reviewer stalls urgent hotfixes, and encouraging developers to bypass `CI` destroys release governance.
- **When to Pick Which (Exam Hint):** Look for the triple safeguard in `D8.2` questions: **fresh instance (no self-review) + shadow mode calibration first + humans keep high-risk diffs**.

</details>
</details>

<details>
<summary><strong>Q3 (`D8.3` — Unattended CI Incident Responder Safety)</strong></summary>

An event-driven `claude -p` responder triggers automatically whenever a staging `CI/CD` build fails. Last night, a flaky test caused the responder to run for 85 turns, spend `$64`, and hang waiting for an interactive permission prompt on a shared runner. Which configuration fixes all three problems cleanly?

- **A.** Run `claude -p --dangerously-skip-permissions` with unlimited turns so the responder never hangs on prompts.
- **B.** Keep interactive mode enabled in `CI` and increase the runner timeout to 6 hours so an engineer can attach later.
- **C.** Switch the responder to a larger model with no budget cap so it solves the flaky test in fewer turns.
- **D.** Configure `--permission-mode dontAsk` with an explicit tool allowlist, `--max-turns`, `--max-budget-usd`, `--output-format json`, durable checkpoints, and automatic escalation to on-call when verification fails.

<details>
<summary><strong>Reveal Answer & Rationales</strong></summary>

- **Domain & Main Topic:** `D8.3` — Unattended and Event-Driven Agent Operations (headless execution boundaries, checkpointing, and escalation).
- **Correct Answer:** **D**
- **Why Correct:** `dontAsk` fails closed without hanging on shared runners, explicit turn and dollar caps stop runaway loops, structured `JSON` output enables reliable routing, checkpoints preserve progress across restarts, and escalation hands ambiguous failures to an on-call human.
- **Why Other Options Are Incorrect:**
  - **A:** `bypassPermissions` removes safety guardrails on a shared `CI` runner and unlimited turns worsen runaway spend.
  - **B:** Interactive prompts do not work in unattended pipelines and extending timeouts merely locks up runner capacity longer.
  - **C:** A more expensive model without a budget cap can burn money even faster when stuck on a flaky test.
- **When to Pick Which (Exam Hint):** Unattended `claude -p` pipelines always pair **`dontAsk` (never `bypassPermissions`) + turn/budget caps + structured `JSON` + human escalation**.

</details>
</details>

<details>
<summary><strong>Q4 (`D8.4` — Managed Policy Precedence, `.mcp.json` & `context: fork`)</strong></summary>

An enterprise with 300 engineers wants to block unapproved community `MCP` servers, share an approved internal log-analyzer `MCP` server without committing API keys to Git, and keep verbose `CI` log analysis from bloating developers' main chat windows. Which architecture meets every requirement?

- **A.** Commit raw API tokens inside the repo's `.mcp.json`, put an `MCP` ban list inside `CLAUDE.md`, and run all log analysis directly in the main conversation window.
- **B.** Deploy `managed-settings.json` (`deny > ask > allow`) with an `MCP` allowlist and gateway routing, commit team `.mcp.json` using `${ENV_VAR}` expansion (reserving `~/.claude.json` for personal settings), and package noisy log workflows in `SKILL.md` with `context: fork`.
- **C.** Store the team's shared `MCP` server config exclusively inside one lead engineer's `~/.claude.json` and email copies whenever tokens rotate.
- **D.** Rely on each developer's `~/.claude/settings.json` to disallow unapproved `MCP` servers and disable `OTel` telemetry to save bandwidth.

<details>
<summary><strong>Reveal Answer & Rationales</strong></summary>

- **Domain & Main Topic:** `D8.4` — Organization-Wide Coding Agent Configuration (managed settings precedence, secret-free `.mcp.json`, and forked Skills).
- **Correct Answer:** **B**
- **Why Correct:** `managed-settings.json` sits at the top of precedence and enforces `deny > ask > allow` non-overridably, `${ENV_VAR}` expansion keeps `.mcp.json` safe to commit for the whole team, `~/.claude.json` stays personal, and `context: fork` isolates noisy logs inside a child subagent window.
- **Why Other Options Are Incorrect:**
  - **A:** Hardcoding tokens in `.mcp.json` leaks credentials in Git history, `CLAUDE.md` is advisory rather than enforceable policy, and main-context log dumps degrade agent quality.
  - **C:** `~/.claude.json` is personal and unshared, and emailing tokens violates secret-management hygiene.
  - **D:** User settings sit at the lowest precedence and are easily edited by individuals, and disabling `OTel` telemetry blinds platform teams to fleet failures and cost spikes.
- **When to Pick Which (Exam Hint):** Remember the three enterprise rules: **`managed-settings.json` always wins**, **`.mcp.json` uses `${ENV_VAR}`**, and **noisy `SKILL.md` workflows use `context: fork`**.

</details>
</details>

---

## 7. Next Study Steps

- Review the concise exam blueprint and code examples in the [D8 Agent Fleet Operations Study Guide](../Domain-Study-Guides/D8-Agent-Fleet-Operations.md).
- Run and experiment with `evaluate_worktree_merge_gate` inside [`cert_diagnostics.py`](../cert_diagnostics.py) to verify how overlaps, test failures, and shadow reviews interact.
- Practice full multi-constraint case studies `S19` and `S20` inside the [CCDV-P Production Scenario Bank](./Scenarios.md).
