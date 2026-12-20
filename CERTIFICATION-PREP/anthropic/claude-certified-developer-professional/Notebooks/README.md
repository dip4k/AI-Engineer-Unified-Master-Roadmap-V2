# 📓 `CCDV-P` Interactive Code Practice Notebooks (`v1.0`)

This folder contains **8 domain-aligned Jupyter notebooks** (`.ipynb`) for hands-on code practice across every domain and all **25 named skills (`D1.1`–`D8.4`)** of the **Claude Certified Developer – Professional (`CCDV-P v1.0`)** exam.

All notebooks are `nbformat 4.5` JSON so they **render directly on GitHub**, and every notebook (`D1`–`D8`) cleanly separates **Offline Simulation Flow** from **Live API Flow**:

| Flow Mode | Where It Lives | Requires `ANTHROPIC_API_KEY`? | What It Teaches You |
|---|---|---:|---|
| 🧪 **Part 1 — Offline Simulation Flow** | Cells marked `[Part 1 — Offline Simulation]` | **No** (`$0` API spend) | Deterministic Python 3.12+ simulators, `cert_diagnostics.py` production gates, wire/config schemas, Broken vs. Fixed bug hunts, and `unittest`-verified labs. |
| ⚡ **Part 2 — Live API Flow** | Cells marked `[Part 2 — Live API]` | **Yes** (gracefully skips if unset) | Real `Anthropic()` SDK requests (`messages.create` / `.parse` / streaming / caching / tool use) against `api.anthropic.com` using reloadable `.env` config. |

> 💡 **Practice Cost Tip:** Keep `ANTHROPIC_MODEL=claude-haiku-5-5` in `.env` while practicing so Live API Flow stays fast and inexpensive.

---

## Standard 6-Part Notebook Structure

Every domain notebook follows the same beginner-friendly active-learning arc:
1. **Blueprint Checklist, Skill-to-Cell Map & Key Exam Terms** — Exact `v1.0` domain weight, named skills, and plain-English definitions of every key term.
2. **Environment & Flow Comparison Banner** — `%pip install` + reloadable `.env` setup, plus a side-by-side table and flow diagram distinguishing **Offline Simulation Flow** from **Live API Flow**.
3. **Visual Mental Model** — Clear architecture or lifecycle diagram for the domain.
4. **Part 1 — Offline Simulation Flow (`unittest`-verified)** — Clear topic explanations before every code cell, Broken vs. Fixed ("Spot the Bug") comparisons, runnable `cert_diagnostics.py` checks, and "Try It Yourself" labs.
5. **Part 2 — Live API Flow (`ANTHROPIC_API_KEY` Required)** — Real `Anthropic()` SDK calls demonstrating live headers, `stop_reason` handling, prompt caching, or evaluation patterns (skipping cleanly when no key is present).
6. **2-Question Mini Exam Bridge** — `CCDV-P`-style 4-option (`A`/`B`/`C`/`D`) items with **Domain & Main Topic**, **Why Correct**, **Why Other Options Are Incorrect**, and **When to Pick Which (Exam Hint)** inside `<details>`.

---

## Quick Setup for Live API Flow

1. Copy `.env.example` to `.env` inside this folder (or the repo root):
   ```powershell
   Copy-Item .env.example .env
   ```
2. Add your key to `.env`:
   ```env
   ANTHROPIC_API_KEY=sk-ant-...
   ANTHROPIC_MODEL=claude-haiku-5-5
   ```
   *(Never commit `.env`—it is ignored by `.gitignore`.)*
3. Run Cell 1 (`%pip install -q ...`) and Cell 2 in Jupyter or VS Code. Editing `.env` and re-running Cell 2 enables every Part 2 cell without restarting the kernel.

---

## Domain Notebook Index

| Notebook | Domain & Weight | Key Exam Concepts Practiced |
|---|---:|---|
| [D1-Advanced-Agent-Architecture-Practice.ipynb](./D1-Advanced-Agent-Architecture-Practice.ipynb) | **D1 (17%)** | Hub-and-spoke worker isolation, durable checkpoints (`model_id` / `harness_version`), workflow compilation, cache-safe deltas, `compact-2026-09-04` vs. `compact-2026-01-12` |
| [D2-Production-Integration-Reliability-Practice.ipynb](./D2-Production-Integration-Reliability-Practice.ipynb) | **D2 (20%)** | Stop-condition branching (`429` rate limit vs. spend cap, SSE `529`, `max_tokens`, `refusal`), `SRC-013` cloud parity, Batch `custom_id` retries, `MCPServer` v2, Hybrid RAG vs. Agentic Search |
| [D3-Observability-Production-Monitoring-Practice.ipynb](./D3-Observability-Production-Monitoring-Practice.ipynb) | **D3 (12%)** | Single-source OTel (`anthropic>=2.14.0` duplicate-span trap), `NO_CONTENT` mode under `ZDR`, multi-window `SLO` burn-rate alerts, tail-based sampling & cohort slicing |
| [D4-Advanced-Debugging-Incident-Response-Practice.ipynb](./D4-Advanced-Debugging-Incident-Response-Practice.ipynb) | **D4 (10%)** | 4-boundary fault isolation (model, harness, tool/retriever, data), conflicting source attribution, `isError: true` + Coverage Note on timeouts, incident-to-regression loops |
| [D5-Evaluation-Engineering-QA-Practice.ipynb](./D5-Evaluation-Engineering-QA-Practice.ipynb) | **D5 (12%)** | Golden sets & CI gates, pairwise `(A, B)`/`(B, A)` position-bias swapping, Cohen's `κ >= 0.70`, `pass@k` vs. `pass^k`, Simpson's Paradox stratified audits, `ragas>=0.4.0` |
| [D6-Cost-Latency-Optimization-Practice.ipynb](./D6-Cost-Latency-Optimization-Practice.ipynb) | **D6 (8%)** | `Tools -> System -> Messages` cache prefix order, 4 cache floors (`512`/`1,024`/`2,048`/`4,096`), Haiku `5.5` `>100K` `5x` cliff, `TTFT` vs. total latency, adaptive thinking + `effort` |
| [D7-Runtime-Guardrails-Security-Practice.ipynb](./D7-Runtime-Guardrails-Security-Practice.ipynb) | **D7 (11%)** | Exfiltration triad deterministic gates, `PreToolUse` hooks, tool-less quarantine subagent, MCP schema hash pinning, `ToolAnnotations` advisory trap, workload identity federation |
| [D8-Agent-Fleet-Operations-Practice.ipynb](./D8-Agent-Fleet-Operations-Practice.ipynb) | **D8 (10%)** | Isolated `git --worktree` fan-out, pre-merge file-overlap gates, shadow-mode AI code review, fresh reviewer instance, `managed-settings.json` precedence, `.mcp.json` `${ENV_VAR}` |
