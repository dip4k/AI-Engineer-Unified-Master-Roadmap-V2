# D5 — Evaluation Engineering and Quality Assurance (`12%`)

- **Exam Weight:** `12%` (~7 scored items)
- **Verified Named Skills (`v1.0`):** `Evaluation System Design` · `LLM-as-Judge Engineering` · `Online Quality Measurement`
- **Canonical Core Modules:** [M07 Evaluation Engineering](../../../../07-EVALUATION-ENGINEERING/README.md) · [M09 Observability & SRE](../../../../09-OBSERVABILITY-AND-SRE/README.md)
- **Runnable Diagnostic:** [cert_diagnostics.py (`audit_judge_calibration`, `compute_cohens_kappa`)](../cert_diagnostics.py)

---

## 1. Why This Domain Matters in Production

Shipping prompt or model changes based on "vibes" guarantees silent regressions. Worse, deploying an **uncalibrated** LLM-as-judge in Continuous Integration / Continuous Delivery (`CI/CD`) creates a false sense of security: every candidate passes while real users see worse quality. Domain 5 tests whether you can design contamination-free offline suites, mathematically calibrate LLM judges against human labels, and measure live traffic with task-matched online metrics.

---

## 2. Mental Model: The Judge-Calibration Gate

Never grant release-gating authority to an LLM-as-judge until it passes human calibration on a held-out golden set. Pairwise judges are especially vulnerable to **position bias** (picking slot 1 regardless of quality) and **verbosity bias** (picking longer answers).

```mermaid
flowchart LR
    G["Human-Labeled Golden Set"] --> J["Pairwise LLM Judge (Forward A/B + Swapped B/A)"]
    J --> M["Compute Cohen's Kappa & First-Slot Win Rate"]
    M --> D{"Kappa >= 0.70 and Skew <= 15%?"}
    D -->|"No"| W["Withhold CI/CD Gating Authority; Fix Rubric / Randomize Order"]
    D -->|"Yes"| C["Authorize CI/CD Release Gate"]
```

### Core Mechanics Across All Three Skills
1. **Evaluation System Design:**
   - Separate **regression suites** (must stay near 100% pass rate to block regressions) from **capability suites** (hill-climbing benchmarks where new models grow from 40% to 80%).
   - Guard against **saturation** (retire or harden saturated tests), **contamination** (never train/tune prompts directly on held-out eval items), and **coverage gaps** (feed production failure cohorts back into the golden set).
   - For Retrieval-Augmented Generation (`RAG`), evaluate retrieval (`Recall@K`, `nDCG@K` via `ranx`) and generation grounding separately using `ragas>=0.4.0` (`ragas.metrics.collections` + `llm_factory` + `await scorer.ascore(...)` returning `.value`).
   - Measure agentic consistency with `pass^k` (probability all `k` trials succeed) alongside `pass@k` (probability at least 1 of `k` succeeds).
2. **LLM-as-Judge Engineering:**
   - Measure inter-rater reliability with **Cohen's kappa** (`compute_cohens_kappa`), not raw percent agreement alone.
   - Mitigate **position bias** by running every pair in both `(A, B)` and `(B, A)` order (or randomizing order) and withholding gating authority if the flip rate or first-slot skew exceeds tolerance.
   - Re-calibrate whenever you upgrade the **judge model version**, because judge drift changes score distributions even when the candidate prompt is unchanged.
3. **Online Quality Measurement:**
   - Match metrics to task type: **extraction** (field-level exact/F1 match, schema validity), **generation** (user edit rate, thumbs/CSAT, rubric score), **agentic** (task completion rate, turns-to-resolution, `tool_error_rate`), and **retrieval-grounded** (citation click/verification rate, unsupported-claim rate).
   - Combine **A/B testing** (randomized traffic split with statistical power) with **stratified live-traffic sampling** and implicit user-feedback loops.

---

## 3. Python 3.12+ Calibration Check (`cert_diagnostics.py`)

```python
from cert_diagnostics import PairwiseJudgeSample, audit_judge_calibration

samples = [
    PairwiseJudgeSample("item-1", human_winner="B", judge_forward_winner="A", judge_swapped_winner="B"),
    PairwiseJudgeSample("item-2", human_winner="B", judge_forward_winner="A", judge_swapped_winner="B"),
    PairwiseJudgeSample("item-3", human_winner="A", judge_forward_winner="A", judge_swapped_winner="B"),
    PairwiseJudgeSample("item-4", human_winner="B", judge_forward_winner="A", judge_swapped_winner="B"),
]

report = audit_judge_calibration(samples)
print("Gate authorized:", report.gate_authorized)
print("Kappa:", round(report.cohens_kappa, 2), "Slot-1 win rate:", report.first_slot_win_rate)
```

---

## 4. Readiness Checklist

- [ ] Can distinguish capability vs. regression evals and prevent golden-set saturation and contamination.
- [ ] Know how to detect position bias, compute Cohen's kappa, and withhold gating authority until calibrated.
- [ ] Know `ragas>=0.4.0` (`ragas.metrics.collections`, `llm_factory`, `await scorer.ascore(...)` -> `.value`) and `pass^k` vs `pass@k`.
- [ ] Can select online quality metrics matched to extraction, generation, agentic, and retrieval-grounded workloads.
