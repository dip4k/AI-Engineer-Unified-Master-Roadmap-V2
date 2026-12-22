# 💻 Deep-Dive Scenario: Claude Code, SDLC Config & Team Extensions (`CCDV-F v1.1`)

> 🔗 **Cross-Domain Synthesis:** Covers **Domain 2 (`D2.3`: Configuration & Software Development Lifecycle (`SDLC`))** and **Domain 3 (`D3.1`–`D3.2`: Claude Code Operation & Customization)**—pairing `CLAUDE.md` / `settings.json` precedence with Rules, Skills, Plugins, Hooks, and headless Continuous Integration (`CI`) examples.

---

## 1. The Big Picture (In Plain English)

Teams using Claude Code across developer laptops and `CI` pipelines constantly trip over two practical questions: **which configuration file wins when settings conflict**, and **which extension mechanism (`CLAUDE.md`, `.claude/rules/`, `SKILL.md`, Hook, Subagent, or Plugin) fits the job**.

**Everyday Analogy — Company Legal Policy vs. A Sticky Note on Your Monitor:**
Enterprise Managed Policy (`settings.json`) is the company's legal compliance lock—no developer's local repository configuration can override it. A `.claude/rules/*.md` file with `paths:` frontmatter is a lab-door sign that only applies inside a specific directory (`src/payments/**`), whereas a `SKILL.md` is a laminated recipe card you pull out only when running a specific workflow.

- **Domains Tested (`CCDV-F v1.1`):**
  - **Domain 2 (`20%`):** `D2.3` (`SDLC` configuration: `CLAUDE.md`, `settings.json`, model pinning, prompt versioning, `CI`)
  - **Domain 3 (`8%`):** `D3.1` (Precedence, permission modes, `--allowedTools` vs. `--tools`, `/compact` vs. `/clear`, headless `-p`), `D3.2` (Skill, Plugin, Rules, Hook, Subagent, Slash Command)

### Top 3 `CCDV-F v1.1` Mistakes to Watch Out For
1. **Putting security blocks in `CLAUDE.md` instead of `settings.json` or Hooks:** `CLAUDE.md` is probabilistic prompt guidance; **Enterprise Managed `settings.json`** (`deny > ask > allow`) and **`PreToolUse` hooks (exit code `2`)** are deterministic enforcement.
2. **Confusing `--allowedTools` with `--tools` in headless `CI`:** `--allowedTools` pre-approves tools without prompting, while `--tools` restricts the **entire set of built-in tools** exposed to the session.
3. **Loading huge playbooks into root `CLAUDE.md`:** Move path-specific standards to `.claude/rules/*.md` (`paths:`) and on-demand workflows to `SKILL.md` (`context: fork` when isolation is needed).

---

## 2. Core Terminology & Study-Guide Anchor

- **Authoritative References:** See the [D3 Claude Code Study Guide](../Domain-Study-Guides/D3-Claude-Code.md) for the complete `settings.json` precedence hierarchy, hook exit codes, and session commands (`-c`, `-r`, `--fork-session`, `-w`); the [D2 Applications & Integration Guide](../Domain-Study-Guides/D2-Applications-and-Integration.md) for `SDLC` model pinning (`D2.3`); and [Quick-Reference.md](../Cheat-Sheets/Quick-Reference.md) for exam-day command flags.
- **Additional Drills:** Practice single-domain scenarios in [`Scenarios.md`](./Scenarios.md) alongside the cross-domain synthesis below.

---

## 3. How the System Works (Extension & `CI` Selection Flow)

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
    Share -->|"Yes"| Plugin["Versioned Plugin\n(.claude-plugin/\nplugin.json)"]
```

1. **Hard security or compliance gate:** Enforce via **Enterprise Managed `settings.json`** (`deny`) or a **`PreToolUse` hook** returning exit code `2`.
2. **Directory- or file-type-specific rules:** Place in **`.claude/rules/*.md`** with `paths:` frontmatter so they load only when matching files are touched.
3. **On-demand workflow or team-wide bundle:** Use **`SKILL.md`** (`context: fork` for noisy reviews), and bundle Skills, Hooks, and Commands into a **Plugin** (`.claude-plugin/plugin.json`) for multi-squad versioned distribution.

---

## 4. Usage Flow 1: Deterministic `PreToolUse` Gate + Scoped Rules (`D3.2`)

**Scenario Delta:** A payments team pairs a path-scoped rule (`.claude/rules/api-handlers.md` with `paths: ["src/api/**/*.py"]`) and an isolated `pr-review` Skill (`context: fork`) with a deterministic Python `PreToolUse` hook that blocks `.env` edits via exit code `2`.

```python
import json
import sys


def main() -> None:
    """Block edits to .env files deterministically via PreToolUse exit code 2."""
    payload = json.load(sys.stdin)
    file_path = str(payload.get("tool_input", {}).get("file_path", ""))

    if file_path.endswith(".env") or "/.env." in file_path:
        # Exit code 2 blocks the tool call and sends stderr back to Claude.
        print("Blocked: Editing .env files is forbidden by policy.", file=sys.stderr)
        sys.exit(2)

    sys.exit(0)


if __name__ == "__main__":
    main()
```

See the [D3 Claude Code Study Guide](../Domain-Study-Guides/D3-Claude-Code.md) for full `.claude/rules/*.md` and `SKILL.md` frontmatter templates.

---

## 5. Usage Flow 2: Headless `CI` Audits & Model Pinning (`D2.3`, `D3.1`)

**Scenario Delta:** An automated pull-request security audit pins an explicit model snapshot, restricts the available toolset to read-only tools, disables interactive prompts, and enforces a JavaScript Object Notation (`JSON`) schema. Always verify `"is_error": false` and `"subtype": "success"` in the `JSON` result before passing the `CI` job.

```bash
claude -p "Review the git diff for authentication regressions" \
  --model claude-sonnet-5-5 \
  --tools "Read,Grep,Glob" \
  --allowedTools "Read,Grep,Glob" \
  --permission-mode dontAsk \
  --output-format json \
  --json-schema '{"type":"object","properties":{"issues":{"type":"array"}},"required":["issues"]}'
```

See the [D3 Claude Code Study Guide](../Domain-Study-Guides/D3-Claude-Code.md) for interactive session lifecycle flags (`-c`, `-r`, `--fork-session`, `-w`).

---

## 6. Practice Questions (Try Before Peeking!)

### Q1. Sharing a Multi-Squad Workflow With a Deterministic Policy Gate
Ten engineering squads want to adopt a standardized pull-request review workflow consisting of one `PreToolUse` hook (blocking `.env` edits), two slash commands, and a `SKILL.md` checklist—with versioned upgrades. How should the team package and distribute this?

- **A)** Copy-paste all instructions into every repository's root `CLAUDE.md`.
- **B)** Package the hook, slash commands, and Skill into a versioned **Claude Code Plugin** (`.claude-plugin/plugin.json`).
- **C)** Put the checklist inside `.claude/settings.local.json`.
- **D)** Build a custom `MCPServer` solely to serve static Markdown text.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D3.2` (Claude Code Customization and Extension)
- **Why Correct (`B`):** Plugins bundle Skills, slash commands, hooks, subagents, and Model Context Protocol (`MCP`) configurations into a single installable, versioned unit across teams.
- **Why Other Options Are Incorrect:**
  - **A is wrong:** Copy-pasting bloats `CLAUDE.md`, provides no versioned upgrade path, and cannot enforce deterministic `PreToolUse` hooks.
  - **C is wrong:** `settings.local.json` is gitignored and reserved for personal overrides, not team distribution.
  - **D is wrong:** `MCP` servers are for live external input/output (`I/O`), not packaging Claude Code extensions.
- **When to Pick Which (Exam Hint):** Package a reusable bundle of Skills, Hooks, and Commands across multiple teams as a **Plugin**.

</details>

---

### Q2. Restricting Tools and Pinning Models in Unattended `CI` Audits
A `CI` pipeline runs `claude -p "..." --allowedTools "Read,Grep"` using a floating model alias, assuming `Bash` and `Write` are removed. During a run, the agent still attempts to call `Bash`, hangs waiting for approval, and changes output formatting after an upstream update. What fixes both issues?

- **A)** Add `--tools "Read,Grep"`, `--permission-mode dontAsk`, and `--model` with a **pinned explicit model ID**.
- **B)** Remove `--allowedTools` and move the tool restriction into `CLAUDE.local.md`.
- **C)** Pass `--fork-session` so `Bash` runs in a separate branch.
- **D)** Set `temperature=0.0` so Claude only calls `Read`.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D3.1` & `D2.3` (Headless `CI`, Tool Restriction & Model Pinning)
- **Why Correct (`A`):** `--tools` restricts which built-in tools exist in the session, `--permission-mode dontAsk` prevents unattended `CI` from hanging on interactive prompts, and pinning an explicit model ID prevents silent upstream drift.
- **Why Other Options Are Incorrect:**
  - **B is wrong:** `CLAUDE.local.md` is gitignored and probabilistic prompt guidance, not a toolset restriction.
  - **C is wrong:** `--fork-session` branches conversation history, not tool permissions or model versions.
  - **D is wrong:** `temperature=0.0` is invalid on `4.7+`/`5.x` models and does not remove tools.
- **When to Pick Which (Exam Hint):** Pair **`--tools`**, **`--permission-mode dontAsk`**, and a **pinned `--model` ID** for safe, reproducible headless `CI`.

</details>

---

## 7. Self-Check & Exam-Day Memory Hook

**Exam-Day Memory Hook:** *"Enterprise Managed Policy overrides Local, which overrides User, and `deny` always overrides `allow`; use `.claude/rules/*.md` (`paths:`) for scoped standards, `SKILL.md` (`context: fork`) for reusable recipes, `PreToolUse` hooks (`exit 2`) for deterministic gates, `--tools` + `dontAsk` + pinned `--model` in `CI`, and Plugins to share bundles across teams."*
