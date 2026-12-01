# Study Strategy & Pacing Guide

This guide translates the `24–32` week roadmap into a repeatable weekly engineering routine. Its goal is simple: prevent passive reading ("tutorial fluency") and build durable, demonstrable production skill in **Python 3.12+**.

---

## 1. Pacing Overview (24–32 Weeks at 8–10 Hours / Week)

The canonical week-by-week schedule lives in [ROADMAP.md](../ROADMAP.md) §4. Rather than duplicating that table here, use this high-level phase breakdown to plan your calendar:

- **Pre-Week 1 (`M00`):** Run the diagnostic check in [Prerequisite-Bridge/README.md](./Prerequisite-Bridge/README.md) and bridge only genuine gaps.
- **Weeks 1–9 (`M01`–`M04`, `P0`–`P2`):** Master LLM inference physics, structured outputs, context engineering/caching, and tenant-aware hybrid RAG.
- **Weeks 10–19 (`M05`–`M08`, `P3`–`P4`):** Build streaming/MCP tool boundaries, bounded agents, CI evaluation harnesses, and security/governance controls. *(Plan extra buffer for dense **Weeks 18–19** in `M08`.)*
- **Weeks 20–29 (`M09`–`M13`, `P5`–`P6` & Multimodal Capstone):** Add OpenTelemetry SRE observability, cost/latency scaling, durable WAL/Temporal execution, coding-agent workflows, and multimodal intake. *(Plan extra buffer for dense **Weeks 24–25** in `M11`.)*
- **Weeks 30–32 (Review & Mocks) + Optional `M14` (`+2–3` weeks):** Repair weak domains, polish the Capstone, run timed `CCDV-F`/`CCDV-P`/`CCAR-P` mocks, and optionally complete `M14` model adaptation.

> **Pacing Guidance:** Extend any module by 1–2 weeks if you cannot pass its closed-book scenario questions or debug its lab failure mode. Never trade away labs or evaluation gates to stay on a calendar date.

---

## 2. Recommended Weekly Study Loop (8–10 Hours / Week)

Split your weekly hours into **building and verifying**, not just reading:

| Time Block | Allocation | Activity | Output |
|---|---|---|---|
| **Block A (2–2.5 hrs)** | Concept & Mechanism | Read study guide Sections 1–4; sketch the data/control flow on paper before running code | Handwritten or ASCII architecture diagram |
| **Block B (3–3.5 hrs)** | Python 3.12+ Implementation | Build the worked example and Core/Debugging exercises (Sections 5 & 9); write stdlib `unittest` assertions (`python scripts/verify-labs.py`; `pytest` optional) | Passing Python 3.12+ module code and tests |
| **Block C (1.5–2 hrs)** | Failure & Trade-Offs | Deliberately break the system (Section 7), capture traces/logs, and write a short ADR/trade-off note (Section 6) | Documented failure demo + decision rationale |
| **Block D (1.5–2 hrs)** | Capstone, Check & Log | Add the incremental feature to `P0`–`P6`/Capstone, answer Section 12 questions closed-book, log session & errors | Updated [Progress-Tracker.md](./Progress-Tracker.md) |

---

## 3. High-Retention Habits for Senior Engineers

1. **Explain Mechanisms Before Naming Tools:** When studying a topic like prompt caching, HNSW `iterative_scan`, or WAL replay, write down *what bytes move where and what fails on crash* before writing the library call.
2. **Test Under Failure, Not Only the Happy Path:** Every AI system looks good on a curated 3-example demo. Always test:
   - Malformed JSON or truncated tool output
   - `429` spend-cap vs. quota errors and mid-stream SSE `529` drops
   - Multi-tenant filter edge cases (overfiltering returning zero rows)
   - Prompt injection hidden inside retrieved chunks or PDFs
3. **Maintain an Active Error Notebook (Spaced Repetition):** Whenever you miss a question, hit a subtle SDK `400` error, or misdiagnose a trace, log it in the Error Notebook inside [Progress-Tracker.md](./Progress-Tracker.md). Review open entries on a **Day 1 -> Day 3 -> Day 7 -> Day 21** cadence until you can solve the scenario cold and explain why every distractor fails.
4. **Watch Cloud Parity Boundaries:** Never assume an Anthropic API feature (such as dynamic filtering, Agent Skills, programmatic tool calling, Files API, or Claude Managed Agents) works identically on Amazon Bedrock, Google Vertex AI, or Microsoft Foundry. Keep a running mental map of parity exceptions.

---

## 4. Integrating Certification Prep (`CCDV-F`, `CCDV-P`, `CCAR-P`)

Certification prep works best as a **two-phase overlay** rather than cramming dumps at the end:

### Phase 1: Continuous Module Overlay (Weeks 1–29)
- At the end of each module, complete **Section 10 (Certification Lens)** and **Section 12 (Knowledge Check & Scenario Practice)** without notes.
- Note how the same mechanism is tested differently by role:
  - **Developer (`CCDV-F` / `CCDV-P`):** Trace/log diagnosis, exact SDK/MCP config behavior, retry/idempotency bugs, security guardrails, CI eval gates, and coding-agent operations.
  - **Architect (`CCAR-P`):** Selecting between workflows vs. agents, deployment surfaces, multi-tenant data isolation, regulatory compliance, cost/latency budgets, and stakeholder trade-off communication.

### Phase 2: Dedicated Exam Readiness Sprint (Weeks 30–32)
1. **Verify Blueprint Effective Date First:** Check [BLUEPRINT-VERSION-LOG.md](../CERTIFICATION-PREP/BLUEPRINT-VERSION-LOG.md) and Anthropic Partner Academy / Pearson VUE before opening any mock exam. Do **not** mix pre-Dec-7 (`v1.0`) and Dec-7+ (`v1.1`) weights or item counts.
2. **Audit Every Official Domain:** In `CERTIFICATION-PREP/` (`Planned — Stage 5`), confirm zero official objectives remain `Missing` or `Partial`.
3. **Run Timed Mocks (`70` items, `120` minutes):** Complete at least **two timed practice exams** per target certification using original questions.
4. **Meet the 85% Personal Readiness Bar:** Aim for **>= 85%** on unseen scenario questions (an internal mastery bar—never an official pass guarantee—above the official scaled passing score of `720`), clear all Error Notebook entries on weak domains, and practice artifact diagnosis (reading traces, JSON configs, and eval tables under time pressure).

---

## 5. Common Study Traps to Avoid

- **Trap 1 — Skipping `M00` or `M07`:** Experienced engineers often skip `M00` (missing ML leakage/calibration basics) or treat `M07` (evaluation) as an afterthought. Without evals first, every prompt/RAG/agent tweak is guesswork.
- **Trap 2 — Building a Single Big-Bang Capstone:** Waiting until Week 28 to start `Enterprise-Insurance-Claims-AI` creates massive integration debt. Evolve it module by module starting in `M01`.
- **Trap 3 — Outdated API Muscle Memory:** Using legacy `FastMCP` (`mcp<2`), `budget_tokens` on Claude `4.7+`/`5.x`, or assistant prefill on `4.6+` causes real `400`/runtime failures. Always check the locked Python 3.12+ patterns in each guide.
- **Trap 4 — Memorizing Definitions Instead of Constraints:** Senior AI engineering and `CCDV-P`/`CCAR-P` scenarios almost never ask "what is X?" They give you a latency SLA, a budget cap, a compliance rule, and a broken trace—and ask which fix satisfies all constraints without introducing a new failure mode.
