# 📓 `CCAR-P` Interactive Architecture Practice Notebooks (`v1.1`)

This folder contains **7 domain-aligned Jupyter notebooks** (`.ipynb`) covering all **7 domains** and **39 named skills** of the **Claude Certified Architect – Professional (`CCAR-P`)** exam (`v1.1 · Effective December 7, 2026`).

All notebooks use `nbformat 4.5` JSON so they **render directly on GitHub**, and every notebook (`D1`–`D7`) defaults to **Offline Simulation Mode** using Python 3.12+ stdlib (`../cert_diagnostics.py`, `../Architecture-Scenarios/architecture_sim.py`, and `../Capstone/architect_engine.py`) with zero API spend.

---

## Domain Notebook Index

| Notebook | Domain & Weight | Key Architectural Invariants Practiced |
|---|---|---|
| [D1-Solution-Design-Practice.ipynb](./D1-Solution-Design-Practice.ipynb) | **D1 (`18%`)** | Residency vs. `ZDR`, `Claude Managed Agents` vs. self-hosted `Agent SDK`, Microsoft Foundry `400` exclusions, `Orchestrator-Workers` |
| [D2-Models-Prompting-Context-Practice.ipynb](./D2-Models-Prompting-Context-Practice.ipynb) | **D2 (`13%`)** | `4.7+`/`5.x` adaptive thinking + `effort`, `output_config.format` vs. `Citations`, prompt-cache prefix order & floors (`512`/`1,024`/`2,048`/`4,096`) |
| [D3-Integration-Practice.ipynb](./D3-Integration-Practice.ipynb) | **D3 (`21%`)** | Retrieval router (`Full-Corpus` vs. `Contextual Hybrid RAG` vs. `Agentic Search`), `OAuth 2.1` `RFC 8707`, `IdempotentToolExecutor`, `MCPServer` `isError` |
| [D4-Evaluation-and-Optimization-Practice.ipynb](./D4-Evaluation-and-Optimization-Practice.ipynb) | **D4 (`17%`)** | `pass^k` vs. `pass@k`, paired multi-trial evals, trace root-cause isolation (`retrieval` vs. `tool` vs. `prompt` vs. `hallucination` vs. `model`), `mock_exam` scoring |
| [D5-Governance-and-Safety-Practice.ipynb](./D5-Governance-and-Safety-Practice.ipynb) | **D5 (`16%`)** | Pre-inference `PII` redaction, reversibility-based `HITL` gates, indirect prompt injection delimiters, `4D` fairness lens |
| [D6-Stakeholder-and-Lifecycle-Practice.ipynb](./D6-Stakeholder-and-Lifecycle-Practice.ipynb) | **D6 (`7%`)** | Unsupportable `SLA` pushback, `ADR` completeness validation (binding constraints, trade-offs, honest residual risk), `SRE` handoff gates |
| [D7-Developer-Productivity-and-Enablement-Practice.ipynb](./D7-Developer-Productivity-and-Enablement-Practice.ipynb) | **D7 (`8%`)** | Versioned plugins + `managed-settings.json`, `dontAsk` vs. `bypassPermissions` in `CI`, `SKILL.md` (`context: fork`), human `PR` ownership |
