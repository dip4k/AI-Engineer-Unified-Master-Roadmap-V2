# 📓 `CCDV-F` Interactive Code Practice Notebooks (`v1.1`)

This folder contains **8 domain-aligned Jupyter notebooks** (`.ipynb`) for hands-on code practice across every domain and all **24 named skills** of the **Claude Certified Developer – Foundations (`CCDV-F`)** exam (`v1.1`).

All notebooks are `nbformat 4.5` JSON so they **render directly on GitHub**, and every notebook (`D1`–`D8`) is cleanly split into **two parts** using Python 3.12+ stdlib, [`./_nb_common.py`](./_nb_common.py), and [`../cert_diagnostics.py`](../cert_diagnostics.py):
1. 🧪 **Part 1 — Offline Simulation Mode (Zero API Key Required):** Runs deterministically out of the box with zero API spend—no `ANTHROPIC_API_KEY` required. All simulators, wire/config JSON schemas, `unittest`-verified labs, and "Try It Yourself" exercises live in Part 1.
2. ⚡ **Part 2 — Live API Mode (`ANTHROPIC_API_KEY` Required):** Grouped cleanly after Part 1. Uses `_nb_common.init_notebook()` (`load_dotenv(find_dotenv(), override=True)` + `Anthropic()`) inside Cell 2 (ignoring `.env.example` template values). Editing `.env` and re-running Cell 2 enables every Live API cell without restarting the kernel.

> 💡 **Practice Cost Tip:** Keep `ANTHROPIC_MODEL=claude-haiku-5-5` in `.env` while practicing so Live API Mode stays fast and inexpensive.

---

## Standard 6-Part Notebook Structure

Every domain notebook follows the same active-learning arc:
1. **Blueprint Checklist & Skill-to-Cell Map** — Exact `v1.1` domain weight, named skills, and expanded Key Exam Terms table.
2. **Environment & Mode Banner** — `%pip install` + reloadable `.env` setup, plus a clear table of which cells run live API calls vs. offline simulators.
3. **Visual Mental Model** — Mermaid / ASCII flow diagram of the domain's core architecture or lifecycle.
4. **Broken vs. Fixed ("Spot the Bug") + Runnable Mechanics** — Side-by-side buggy exam patterns contrasted with production-safe Python code.
5. **Substantive "Try It Yourself" Labs (`unittest`-verified)** — Multi-step coding exercises verified by an embedded `unittest.TestCase` runner.
6. **2-Question Mini Exam Bridge** — Exam-style 4-option (`A`/`B`/`C`/`D`) items tied to the code you just ran, with `Why Correct`, `Why Other Options Are Incorrect`, and `Exam Hint` inside collapsible `<details>` blocks.

---

## Quick Setup for Live API Mode

1. Copy `.env.example` to `.env` inside this folder (or the repo root):
   ```bash
   cp .env.example .env
   ```
2. Add your key to `.env`:
   ```env
   ANTHROPIC_API_KEY=sk-ant-...
   ANTHROPIC_MODEL=claude-haiku-5-5
   ```
   *(Never commit `.env`—it is already listed in `.gitignore`.)*
3. Run Cell 1 (`%pip install -q ...`) and Cell 2 in Jupyter or VS Code to install dependencies and load your `.env` key.

---

## Domain Notebook Index

| Notebook | Domain & Weight | Key Exam Concepts Practiced |
|---|---:|---|
| [D1-Agents-and-Workflows-Practice.ipynb](./D1-Agents-and-Workflows-Practice.ipynb) | **D1 (17%)** | Workflows vs. agents, orchestrator-subagent context isolation, `PreToolUse` / `PostToolUse` hooks (`deny > defer > ask > allow`), `ClaudeSDKClient`, `stop_reason` loop |
| [D2-Applications-and-Integration-Practice.ipynb](./D2-Applications-and-Integration-Practice.ipynb) | **D2 (20%)** | Messages API, Vision & Files API (`beta.files`), SSE streaming (`message_delta` / `message_stop`), `429` retry vs. spend cap, Batch API (`50%` discount, `100k` / `256 MB`, no ZDR), SDLC config |
| [D3-Claude-Code-Practice.ipynb](./D3-Claude-Code-Practice.ipynb) | **D3 (8%)** | `CLAUDE.md` & `settings.json` precedence, `.claude/rules/*.md` (`paths:`), permission modes, built-in commands (`/compact`, `/clear`), `--allowedTools` vs. `--tools`, `SKILL.md` (`context: fork`), `.mcp.json` |
| [D4-Eval-Testing-and-Debugging-Practice.ipynb](./D4-Eval-Testing-and-Debugging-Practice.ipynb) | **D4 (10%)** | Golden-set regression vs. behavioral checks, 2-pass LLM-as-judge calibration & agreement, failure-mode diagnosis (integration vs. model layer), fresh-instance review |
| [D5-Model-Selection-and-Optimization-Practice.ipynb](./D5-Model-Selection-and-Optimization-Practice.ipynb) | **D5 (12%)** | Adaptive thinking + `effort`, assistant prefill guard, model tier routing, single/layered/rolling prompt-cache breakpoints & token floors, cost-driver math (`1.25x` write / `0.1x` read / `0.5x` batch) |
| [D6-Prompt-and-Context-Engineering-Practice.ipynb](./D6-Prompt-and-Context-Engineering-Practice.ipynb) | **D6 (15%)** | Tool-output pruning vs. compaction (`compact-2026-01-12` vs. `compact-2026-09-04`), zero- vs. few-shot, strict structured outputs (`output_config.format`), defensive parsing, grounded citations & `<= 80k` full-context vs. RAG |
| [D7-Security-and-Safety-Practice.ipynb](./D7-Security-and-Safety-Practice.ipynb) | **D7 (8%)** | Trust boundaries & indirect prompt injection, `PreToolUse` path-traversal/SSRF guardrails, least privilege, server-side API key proxying, workspace vs. admin keys |
| [D8-Tools-and-MCP-Practice.ipynb](./D8-Tools-and-MCP-Practice.ipynb) | **D8 (10%)** | Tool schema & `strict: true`, response shaping, tool-set bloat, `isError` (MCP) vs. `is_error` (API), `MCPServer` v2 (`@mcp.tool`/`@mcp.resource`/`@mcp.prompt`), `stdio` vs. Streamable HTTP |
