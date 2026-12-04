# 💻 Deep-Dive Scenario: Claude Code, SDLC Config & Team Extensions (`CCDV-F v1.1`)

> 🔗 **Cross-Domain Synthesis:** Covers **Domain 2 (`D2.3`: Configuration & Software Development Lifecycle (`SDLC`))** and **Domain 3 (`D3.1`–`D3.2`: Claude Code Operation & Customization)**—pairing `CLAUDE.md` / `settings.json` precedence with Rules, Skills, Plugins, Hooks, and headless Continuous Integration (`CI`) examples.

---

## 1. The Big Picture (In Plain English)

Teams using Claude Code across developer laptops and `CI` pipelines constantly trip over two practical questions: **which configuration file wins when settings conflict**, and **which extension mechanism (`CLAUDE.md`, `.claude/rules/`, `SKILL.md`, Hook, Subagent, or Plugin) fits the job**. On `CCDV-F v1.1`, Domain 3 (`8%`) and `D2.3` test the exact precedence order, command-line flags, and mechanism boundaries.

**Everyday Analogy — Company Legal Policy vs. A Sticky Note on Your Monitor:**
Enterprise Managed Policy (`settings.json`) is the company's legal compliance lock—no developer's local repository configuration can override it. A `.claude/rules/*.md` file with `paths:` frontmatter is a lab-door sign that only applies when you walk into the chemistry room (`src/payments/**`), whereas a `SKILL.md` is a laminated step-by-step recipe card you pull out only when you need to run that specific workflow.

- **Domains Tested (`CCDV-F v1.1`):**
  - **Domain 2 (`20%`):** `D2.3` (`SDLC` configuration: `CLAUDE.md`, `settings.json`, model pinning, prompt versioning, `CI`)
  - **Domain 3 (`8%`):** `D3.1` (Precedence, permission modes, `--allowedTools` vs. `--tools`, `/compact` vs. `/clear`, headless `-p`), `D3.2` (Skill, Plugin, Rules, Hook, Subagent, Slash Command)

### Top 3 `CCDV-F v1.1` Mistakes to Watch Out For
1. **Putting security blocks in `CLAUDE.md` instead of `settings.json` or Hooks:** `CLAUDE.md` is probabilistic prompt guidance that the model can overlook; **Enterprise Managed `settings.json`** (`deny > ask > allow`) and **`PreToolUse` hooks (exit code `2`)** are deterministic enforcement.
2. **Confusing `--allowedTools` with `--tools` in headless `CI`:** `--allowedTools` pre-approves tools without prompting (other tools still exist if permitted); `--tools` restricts the **entire set of built-in tools** exposed to the session.
3. **Loading huge playbooks into root `CLAUDE.md`:** Dumping every team checklist into `CLAUDE.md` bloats every turn's context. Move path-specific standards to `.claude/rules/*.md` (`paths:`) and on-demand workflows to `SKILL.md` (with `context: fork` when isolation is needed).

---

## 2. Key Terms Explained Simply (Focused on Real Use Cases)

| Term | Plain-English Meaning | Why It Matters in Production |
|---|---|---|
| **`settings.json` Precedence** | The strict hierarchy deciding which settings file wins: `Enterprise Managed > CLI flags > Local (.claude/settings.local.json) > Project (.claude/settings.json) > User (~/.claude/settings.json)`. | Guarantees that organization-wide security rules (`deny`) can never be weakened by a developer's personal config. |
| **`deny > ask > allow`** | The evaluation order inside permission rules: any matching `deny` rule overrides `ask` and `allow`. | Prevents an overly broad `allow` rule from accidentally permitting a dangerous command like `git push --force`. |
| **`CLAUDE.md` Hierarchy** | Always-loaded project instructions (`Enterprise > ./CLAUDE.md > ./CLAUDE.local.md > ~/.claude/CLAUDE.md`), plus subdirectory `CLAUDE.md` files loaded on demand. | Keeps shared repo conventions in Git while letting individuals keep personal preferences in gitignored `CLAUDE.local.md`. |
| **`.claude/rules/*.md` (`paths:`)** | Modular Markdown rules scoped to specific file globs using `paths:` YAML frontmatter. | Ensures payment rules only load when editing `src/payments/**`, saving tokens during unrelated frontend edits. |
| **`SKILL.md` (`context: fork`)** | An on-demand, reusable workflow recipe. Setting `context: fork` runs it in an isolated subagent context. | Keeps noisy multi-file code reviews from polluting the main coding session's context window. |
| **Plugin (`.claude-plugin/plugin.json`)** | A versioned bundle packaging Skills, Hooks, Slash Commands, Subagents, and `.mcp.json` into one installable unit. | Lets platform teams distribute and upgrade standardized workflows across 10+ repositories cleanly. |
| **Headless Mode (`claude -p`)** | Non-interactive Command-Line Interface (`CLI`) execution designed for `CI` pipelines and automation scripts. | Enables automated pull-request security audits with `--permission-mode dontAsk` and `--output-format json`. |
| **`--tools` vs. `--allowedTools`** | `--tools` limits which tools exist in the session; `--allowedTools` auto-approves listed tools without prompting. | In read-only `CI`, pass `--tools "Read,Grep,Glob"` so write/shell tools are completely removed from the model's schema. |

---

## 3. How the System Works (Extension Selection Flow)

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    Need["Team Workflow Need"] --> Q1{"Must block or run\ndeterministically?"}
    Q1 -->|"Yes (Hard Gate)"| Gate["PreToolUse Hook (exit 2)\nor Managed settings.json"]
    Q1 -->|"No (Guidance/Recipe)"| Q2{"Applies only to\ncertain file globs?"}
    Q2 -->|"Yes"| Rules[".claude/rules/*.md\n(paths: frontmatter)"]
    Q2 -->|"No"| Q3{"On-demand playbook\nfor a repeatable task?"}
    Q3 -->|"Yes"| Skill["SKILL.md\n(context: fork if noisy)"]
    Q3 -->|"No (Always-on)"| Claude["CLAUDE.md\n(Keep concise)"]
    Skill --> Share{"Share across\n10+ repos/squads?"}
    Share -->|"Yes"| Plugin["Versioned Plugin\n(.claude-plugin/plugin.json)"]
```

### Step-by-Step Walkthrough of Choosing the Right Mechanism
1. **Ask if it is a hard security or compliance gate:** If the answer is yes (for example, *"never allow `git push`"* or *"block `.env` reads"*), use **Enterprise Managed `settings.json`** (`deny`) or a **`PreToolUse` hook** returning exit code `2`.
2. **Ask if it only applies to specific directories or file types:** If yes (for example, *"API handlers in `src/api/**/*.py` must use Pydantic"*), place it in **`.claude/rules/*.md`** with `paths:`.
3. **Ask if it is an on-demand workflow:** If it is a multi-step checklist (such as a pull-request security review), put it in **`SKILL.md`**, and add `context: fork` if it reads many files.
4. **Ask if it must be shared across many teams:** Bundle Skills, Hooks, and Commands into a **Plugin** (`.claude-plugin/plugin.json`) so teams get versioned updates.

---

## 4. Usage Flow 1: Scoping Rules, Skills & Hooks in a Repository (`D3.2`)

**Use Case:** A payments engineering team wants: (1) an API coding standard that only loads for `src/api/**/*.py`, (2) an isolated PR-review Skill, and (3) a deterministic `PreToolUse` hook that blocks edits to `.env` files.

### Step 1: Path-Scoped Rule (`.claude/rules/api-handlers.md`)
```markdown
---
paths:
  - "src/api/**/*.py"
---
All API handlers must validate inputs with Pydantic v2 models and return RFC 7807 Problem Details errors.
```

### Step 2: Isolated On-Demand Skill (`.claude/skills/pr-review/SKILL.md`)
```yaml
---
name: pr-review
description: Run a structured security and test-coverage review on changed files.
context: fork
---
1. Run `git diff --name-only origin/main...HEAD` to list changed files.
2. Check for missing input validation, hardcoded secrets, and untested edge cases.
3. Return a concise bulleted report grouped by severity (Blocker, Major, Minor).
```

### Step 3: Deterministic `PreToolUse` Hook (`.claude/hooks/block_env_edits.py`)
In Claude Code hooks, **exit code `2`** blocks the tool call and sends `stderr` back to Claude as a clear explanation:

```python
import json
import sys

payload = json.load(sys.stdin)
tool_input = payload.get("tool_input", {})
file_path = str(tool_input.get("file_path", ""))

if file_path.endswith(".env") or "/.env." in file_path:
    print("Blocked: Editing .env files is forbidden by security policy.", file=sys.stderr)
    sys.exit(2)

sys.exit(0)
```

---

## 5. Usage Flow 2: Headless `CI` Audits, Model Pinning & Sessions (`D2.3`, `D3.1`)

**Use Case:** Run an automated, read-only pull-request security audit in `CI` with strict JavaScript Object Notation (`JSON`) output, pinned model version, and zero interactive prompts—plus manage local developer sessions cleanly.

### Step-by-Step `CLI` & `CI` Commands

```bash
# 1. Headless CI audit: pin exact model ID, restrict toolset, forbid prompts, enforce JSON schema
claude -p "Review the git diff for authentication regressions" \
  --model claude-sonnet-5-5 \
  --tools "Read,Grep,Glob" \
  --allowedTools "Read,Grep,Glob" \
  --permission-mode dontAsk \
  --output-format json \
  --json-schema '{"type":"object","properties":{"issues":{"type":"array"}},"required":["issues"]}'

# 2. Local developer session lifecycle commands:
claude -c                                    # Continue the most recent session in this directory
claude -r "auth-refactor"                    # Resume a named session by ID, /rename label, or .jsonl path
claude -r "auth-refactor" --fork-session     # Branch into a new session ID without mutating the original
claude -w feature-oauth                      # Launch an isolated Git worktree for parallel feature work
```

**Sample headless `JSON` output (`--output-format json`):**
Always verify `is_error` is `false` and `subtype == "success"` before letting your `CI` job pass:

```json
{
  "type": "result",
  "subtype": "success",
  "is_error": false,
  "num_turns": 2,
  "session_id": "sess_01J9...",
  "result": "{\"issues\": []}"
}
```

---

## 6. Decision Tree: Spotting the Exam Trap Fast

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    Q{"What config or SDLC\nissue appears in stem?"} -->|"Security ban placed in\nCLAUDE.md or User config"| S1["D3.1: Move to Enterprise\nManaged settings.json (deny)\nor PreToolUse hook (exit 2)"]
    Q -->|"CI passes --allowedTools\nonly, expects tool removal"| S2["D3.1: Use --tools to\nrestrict available toolset;\ndontAsk for unattended CI"]
    Q -->|"500-line playbook bloats\nroot CLAUDE.md"| S3["D3.2: Split into .claude/rules\n(paths:) and SKILL.md\n(context: fork)"]
    Q -->|"10 squads copy-pasting\nhooks, skills, commands"| S4["D3.2: Package as a versioned\nClaude Code Plugin"]
    Q -->|"CI fails after floating\nmodel alias updates"| S5["D2.3: Pin explicit model ID\nin CI and evals"]
```

---

## 7. Practice Questions (Try Before Peeking!)

### Q1. Enforcing a Repo-Wide `git push` Block Across All Developer Laptops
Security requires that `git push` be blocked on every developer's laptop regardless of what a local repository's `.claude/settings.json` or `CLAUDE.md` says. Where must the rule live?

- **A)** In each repo's root `CLAUDE.md` in bold uppercase.
- **B)** In `~/.claude/settings.json` (User settings).
- **C)** In **Enterprise Managed Policy** `settings.json` as a `deny` rule.
- **D)** Inside a `SKILL.md` file with `context: fork`.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D3.1` & `D2.3` (Claude Code Precedence & `SDLC` Config)
- **Why Correct (`C`):** Enterprise Managed Policy sits at the top of the `settings.json` precedence hierarchy and cannot be overridden by project or user settings (`deny > ask > allow`).
- **Why Other Options Are Incorrect:**
  - **A is wrong:** `CLAUDE.md` is probabilistic prompt guidance, not a hard block.
  - **B is wrong:** User settings sit at the *lowest* precedence and can be overridden by project or local settings.
  - **D is wrong:** Skills are on-demand playbooks, not global security deny policies.
- **When to Pick Which (Exam Hint):** Use **Enterprise Managed Policy `settings.json`** whenever an organization-wide rule must never be overridden.

</details>

---

### Q2. Sharing a Multi-Squad Workflow (Hook + 2 Slash Commands + Skill)
Ten engineering squads want to adopt a standardized PR review workflow consisting of one `PreToolUse` hook, two slash commands, and a `SKILL.md` checklist—with versioned upgrades. What is the right distribution mechanism?

- **A)** Copy-paste all instructions into every repo's `CLAUDE.md`.
- **B)** Package the hook, slash commands, and Skill into a versioned **Claude Code Plugin** (`.claude-plugin/plugin.json`).
- **C)** Put the checklist inside `.claude/settings.local.json`.
- **D)** Build a custom `MCPServer` just to serve Markdown text.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D3.2` (Claude Code Customization and Extension)
- **Why Correct (`B`):** Plugins bundle Skills, slash commands, hooks, subagents, and Model Context Protocol (`MCP`) configs into a single installable, versioned unit across teams.
- **Why Other Options Are Incorrect:**
  - **A is wrong:** Copy-pasting bloats `CLAUDE.md` and has no versioned upgrade path.
  - **C is wrong:** `settings.local.json` is gitignored and for personal overrides, not team distribution.
  - **D is wrong:** `MCP` servers are for live external input/output (`I/O`), not packaging Claude Code extensions.
- **When to Pick Which (Exam Hint):** Package a reusable bundle of Skills, Hooks, and Commands across teams as a **Plugin**.

</details>

---

### Q3. Restricting Tools in Unattended `CI` Audits
A `CI` pipeline runs `claude -p "..." --allowedTools "Read,Grep"` assuming `Bash` and `Write` are removed from the session. During a run, the agent still attempts to call `Bash` and hangs waiting for approval. What two flags fix this?

- **A)** Add `--tools "Read,Grep"` to restrict available tools and `--permission-mode dontAsk` for unattended `CI`.
- **B)** Remove `--allowedTools` and move the restriction into `CLAUDE.local.md`.
- **C)** Pass `--fork-session` so `Bash` runs in a different branch.
- **D)** Set `temperature=0.0` so Claude only calls `Read`.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D3.1` & `D2.3` (Headless `CI` & Tool Restriction)
- **Why Correct (`A`):** `--tools` restricts which built-in tools exist in the session, while `--permission-mode dontAsk` ensures unattended `CI` never hangs on an interactive permission prompt.
- **Why Other Options Are Incorrect:**
  - **B is wrong:** `CLAUDE.local.md` is gitignored and only prompt guidance.
  - **C is wrong:** `--fork-session` branches conversation history, not tool permissions.
  - **D is wrong:** `temperature=0.0` is invalid on `4.7+`/`5.x` and does not remove tools.
- **When to Pick Which (Exam Hint):** Pair **`--tools`** (toolset restriction) with **`--permission-mode dontAsk`** for safe, unattended headless `CI`.

</details>

---

## 8. Self-Check & Exam-Day Memory Hook

- [ ] I know `settings.json` precedence (`Managed > CLI > Local > Project > User`) and `deny > ask > allow`.
- [ ] I know when to pick `CLAUDE.md` vs. `.claude/rules/*.md` (`paths:`) vs. `SKILL.md` (`context: fork`) vs. Hook (`exit 2`) vs. Plugin.
- [ ] I know `--allowedTools` (auto-approve) vs. `--tools` (restrict available toolset) and why `CI` pins exact model IDs and uses `--permission-mode dontAsk`.

**Exam-Day Memory Hook:** *"Enterprise Managed Policy overrides Local, which overrides User, and `deny` always overrides `allow`; use Rules for `paths:` filtering, Skills (`context: fork`) for reusable recipes, Hooks (`exit 2`) for deterministic gates, `--tools` + `dontAsk` in `CI`, and Plugins to share bundles across teams."*
