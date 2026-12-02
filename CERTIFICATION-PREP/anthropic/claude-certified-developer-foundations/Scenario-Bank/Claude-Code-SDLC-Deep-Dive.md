# 💻 Deep-Dive Scenario: Claude Code, SDLC Config & Team Extensions (`CCDV-F v1.1`)

> 🔗 **Cross-Domain Synthesis:** Covers **Domain 2 (`D2.3`: Configuration & SDLC)** and **Domain 3 (`D3.1`–`D3.2`: Claude Code Operation & Customization)**—pairing `CLAUDE.md` / `settings.json` precedence with Skills, Rules, Plugins, Hooks, and headless CI.

---

## 1. The Big Picture (In Plain English)

Teams using Claude Code across laptops and CI pipelines constantly trip over two questions: **which config file wins when settings conflict**, and **which extension mechanism (`CLAUDE.md`, `.claude/rules/`, `SKILL.md`, Hook, Subagent, or Plugin) fits the workflow**. On `CCDV-F v1.1`, Domain 3 (`8%`) and `D2.3` test exact precedence order and mechanism fit.

**Everyday Analogy — Company Policy vs. Sticky Note on Your Monitor:**
Enterprise Managed Policy (`settings.json`) is the company's legal compliance lock—nobody's local repo config can override it. A project `.claude/rules/*.md` file with `paths:` is a lab-door sign that only applies when you walk into the chemistry room (`src/payments/**`), whereas a `SKILL.md` is a laminated step-by-step recipe card you pull out only when needed.

- **Domains Tested (`CCDV-F v1.1`):**
  - **Domain 2 (`20%`):** `D2.3` (SDLC config: `CLAUDE.md`, `settings.json`, model pinning, prompt versioning, CI)
  - **Domain 3 (`8%`):** `D3.1` (Precedence, permission modes, `--allowedTools` vs. `--tools`, `/compact` vs. `/clear`, headless `-p`), `D3.2` (Skill, Plugin, Rules, Hook, Subagent, Slash Command)

### Top 3 `CCDV-F v1.1` Mistakes to Watch Out For
1. **Putting security blocks in `CLAUDE.md` instead of `settings.json` / Hooks:** `CLAUDE.md` is prompt guidance; **Enterprise Managed `settings.json`** (`deny > ask > allow`) and **`PreToolUse` hooks (exit code `2`)** are deterministic enforcement.
2. **Confusing `--allowedTools` with `--tools` in headless CI:** `--allowedTools` pre-approves tools without prompts (other tools still exist if permitted); `--tools` restricts the **entire set of tools available** to the session.
3. **Loading huge playbooks into `CLAUDE.md`:** Bloats every single turn's context. Move path-specific rules to `.claude/rules/*.md` (`paths:`) and on-demand workflows to `SKILL.md` (with `context: fork` when isolation is needed).

---

## 2. Precedence & Extension Selection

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

---

## 3. Core Design Rules (`D2.3`, `D3.1`, `D3.2`)

1. **Know exact `settings.json` precedence (highest to lowest):**
   `Enterprise Managed Policy` → `CLI flags` → `Local project (.claude/settings.local.json)` → `Shared project (.claude/settings.json)` → `User (~/.claude/settings.json)`. Within permission rules, **`deny` always beats `ask`, which beats `allow`**.
2. **Know `CLAUDE.md` hierarchy & size discipline:**
   Enterprise/organization policy → Project root `./CLAUDE.md` (shared in Git) → `./CLAUDE.local.md` (gitignored personal overrides) → User `~/.claude/CLAUDE.md` → subdirectory `CLAUDE.md` (loaded on demand when reading files in that directory).
3. **Use `.claude/rules/*.md` with `paths:` for scoped standards:**
   ```markdown
   ---
   paths:
     - "src/api/**/*.py"
   ---
   All API handlers must validate Pydantic models and return RFC 7807 errors.
   ```
4. **Package team workflows as a Plugin (`.claude-plugin/plugin.json`):**
   When 10 squads need the same `SKILL.md` (with `context: fork` when noisy exploration should stay isolated), slash commands, hooks, and `.mcp.json`, bundle them into a versioned **Plugin** rather than copy-pasting files into every repo:
   ```yaml
   # .claude/skills/pr-review/SKILL.md frontmatter
   ---
   name: pr-review
   description: Run structured security and test review on changed files.
   context: fork
   ---
   ```
5. **Pin model versions & run headless CI & session commands safely (`D2.3`, `D3.1`):**
   In CI, pin an explicit dated model ID (never a floating alias) so silent model updates don't break regression gates, and use explicit session flags for resuming, forking, or isolating worktrees:
   ```bash
   # Headless CI audit with tool restriction and strict JSON schema
   claude -p "Review diff for auth regressions" --model claude-sonnet-5-5 \
     --tools "Read,Grep,Glob" --allowedTools "Read,Grep,Glob" --permission-mode dontAsk \
     --output-format json --json-schema '{"type":"object","properties":{"issues":{"type":"array"}}}'

   # Session management scenarios:
   claude -c                                    # Continue most recent session in current directory
   claude -r [id|name|path]                     # Resume via picker (no arg), session ID, /rename name, or .jsonl path (--from-pr for PRs)
   claude -r "auth-refactor" --fork-session     # Branch resumed session into a new ID without mutating baseline
   claude -w feature-oauth                      # Launch isolated Git worktree for parallel work
   ```
   ```json
   // Sample headless JSON output (--output-format json): check is_error & subtype before passing CI
   {"type": "result", "subtype": "success", "is_error": false, "num_turns": 2, "session_id": "sess_01J9", "result": "{\"issues\": []}"}
   ```

---

## 4. Practice Questions (Try Before Peeking!)

### Q1. Enforcing a Repo-Wide `git push` Block Across All Developer Laptops
Security requires that `git push` be blocked on every developer's laptop regardless of what a local repository's `.claude/settings.json` or `CLAUDE.md` says. Where must the rule live?

- **A)** In each repo's root `CLAUDE.md` in bold uppercase.
- **B)** In `~/.claude/settings.json` (User settings).
- **C)** In **Enterprise Managed Policy** `settings.json` as a `deny` rule.
- **D)** Inside a `SKILL.md` file with `context: fork`.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D3.1` & `D2.3` (Claude Code Precedence & SDLC Config)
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
- **D)** Build a custom `MCPServer` just to serve markdown text.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D3.2` (Claude Code Customization and Extension)
- **Why Correct (`B`):** Plugins bundle Skills, slash commands, hooks, subagents, and MCP configs into a single installable, versioned unit across teams.
- **Why Other Options Are Incorrect:**
  - **A is wrong:** Copy-pasting bloats `CLAUDE.md` and has no versioned upgrade path.
  - **C is wrong:** `settings.local.json` is gitignored and for personal overrides, not team distribution.
  - **D is wrong:** MCP servers are for live external I/O, not packaging Claude Code extensions.
- **When to Pick Which (Exam Hint):** Package a reusable bundle of Skills, Hooks, and Commands across teams as a **Plugin**.

</details>

---

## 5. Self-Check & Exam-Day Memory Hook

- [ ] I know `settings.json` precedence (`Managed > CLI > Local > Project > User`) and `deny > ask > allow`.
- [ ] I know when to pick `CLAUDE.md` vs. `.claude/rules/*.md` (`paths:`) vs. `SKILL.md` (`context: fork`) vs. Hook (`exit 2`) vs. Plugin.
- [ ] I know `--allowedTools` (auto-approve) vs. `--tools` (restrict available toolset) and why CI pins exact model IDs.

**Exam-Day Memory Hook:** *"Enterprise Managed Policy overrides Local, which overrides User, and `deny` always overrides `allow`; use Rules for `paths:` filtering, Skills for reusable recipes, Hooks (`exit 2`) for deterministic gates, and Plugins to share bundles across teams."*
