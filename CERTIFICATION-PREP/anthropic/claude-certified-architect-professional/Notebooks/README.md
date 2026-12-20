# 📓 `CCAR-P` Interactive Architecture Practice Notebooks (`v1.1`)

This folder contains **7 self-contained, domain-aligned Jupyter notebooks** (`.ipynb`) covering all **7 domains** and **39 named skills** of the **Claude Certified Architect – Professional (`CCAR-P`)** exam (`v1.1 · Effective December 7, 2026`).

Every notebook is self-contained—with **plain-English key concepts, inline code comments, and takeaways** built right into the cells so you can understand the exam rules without switching back and forth to the domain study guides.

---

## Two-Part Structure in Every Notebook

Each notebook (`D1`–`D7`) is organized into **two clean parts**:
1. **Part 1 — Without API Key (100% Offline Mode):** Runs completely offline using Python 3.12+ standard library helpers (`../cert_diagnostics.py`, `../Architecture-Scenarios/architecture_sim.py`, and `../Capstone/architect_engine.py`) with zero API cost.
2. **Part 2 — With API Key (Live Anthropic API Practice):** Automatically loads your key from `Notebooks/.env` via [`env_setup.py`](./env_setup.py) and runs real `anthropic` SDK examples (adaptive thinking, structured JSON outputs, prompt caching, tool calling, and groundedness checks). If no API key is set, Part 2 skips gracefully without errors so **"Run All"** always succeeds.

---

## Quick Setup (Offline & Live API Modes)

1. **Launch Jupyter:** Ensure Python **3.12+** is installed, then open any `.ipynb` file in **VS Code** (with the Jupyter extension) or launch locally with:
   ```powershell
   pip install jupyterlab
   jupyter lab CERTIFICATION-PREP/anthropic/claude-certified-architect-professional/Notebooks
   ```
   Select your Python 3.12+ kernel. **Part 1 (all offline steps including `Step 1C`) runs immediately with zero installs beyond Jupyter and zero API cost.**
2. **Optional Live API Mode (Part 2):** Copy [`Notebooks/.env.example`](./.env.example) to `Notebooks/.env` (already gitignored so your key is never committed), paste your Anthropic API key into `ANTHROPIC_API_KEY=...`, and install the official SDK:
   ```powershell
   pip install anthropic
   ```
3. Open any notebook below and click **Run All**.

> **Acronym Quick-Key:** `ZDR` = Zero-Data Retention · `HITL` = Human-in-the-Loop · `ADR` = Architecture Decision Record · `SLA` = Service Level Agreement · `CI` = Continuous Integration · `PII` = Personally Identifiable Information · `MCP` = Model Context Protocol.

---

## Domain Notebook Index

| Notebook | Domain & Weight | What You Practice in Part 1 (Offline) & Part 2 (Live API) |
|---|---|---|
| [D1-Solution-Design-Practice.ipynb](./D1-Solution-Design-Practice.ipynb) | **D1 (`18%`)** | Cloud residency vs. `ZDR`, `Claude Managed Agents` vs. self-hosted `Agent SDK`, Foundry `400` exclusions, and a live `claude-sonnet-5-5` structured architecture check |
| [D2-Models-Prompting-Context-Practice.ipynb](./D2-Models-Prompting-Context-Practice.ipynb) | **D2 (`13%`)** | Prompt-cache ordering, HTTP `400` payload validation, live adaptive thinking (`effort`), `output_config.format` JSON, and `cache_control` token usage |
| [D3-Integration-Practice.ipynb](./D3-Integration-Practice.ipynb) | **D3 (`21%`)** | Search strategy selection, `idempotency_key` deduplication, `RFC 8707` audience checks, and a live strict-schema `tool_use` call |
| [D4-Evaluation-and-Optimization-Practice.ipynb](./D4-Evaluation-and-Optimization-Practice.ipynb) | **D4 (`17%`)** | `pass@k` vs. `pass^k`, trace root-cause isolation, and a live length-neutral rubric grader call |
| [D5-Governance-and-Safety-Practice.ipynb](./D5-Governance-and-Safety-Practice.ipynb) | **D5 (`16%`)** | Pre-inference `PII` redaction, reversibility-based `HITL` gates, and a live XML-delimited prompt-injection defense test |
| [D6-Stakeholder-and-Lifecycle-Practice.ipynb](./D6-Stakeholder-and-Lifecycle-Practice.ipynb) | **D6 (`7%`)** | Flawed vs. honest `ADR` validation and a live `ADR` / `SLA` redline review |
| [D7-Developer-Productivity-and-Enablement-Practice.ipynb](./D7-Developer-Productivity-and-Enablement-Practice.ipynb) | **D7 (`8%`)** | `dontAsk` vs. `bypassPermissions` `CI` policy checks and a live fresh-context code review |
