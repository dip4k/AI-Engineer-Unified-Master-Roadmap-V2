# Domain 4: Evaluation, Testing, and Optimization (`17%`)

Domain 4 tests how you measure whether a Claude system actually works in production, isolate why it failed from traces, design statistically sound experiments, and migrate model versions safely.

---

## 1. Evaluation Coverage Gaps & Business-Derived Evals

A passing unit test suite does not mean a production agent is safe to ship. Always check all six metric dimensions: **accuracy**, **groundedness**, **latency**, **cost**, **safety**, and **security**.
- **Deriving Evals from Business Processes:** Tie the evaluation slice and success criterion directly to the business decision (model upgrade, prompt revision, or release gate). Sample from the *actual deployed distribution*, not just clean synthetic happy paths.
- **Test-Methodology Mix:** Combine deterministic assertions (schema validity, regex/policy checks, tool-call invariants) with reference-based metrics and calibrated rubric-based graders.

---

## 2. LLM-as-Judge Design and Bias Mitigation

When an LLM-as-judge disagrees with human subject-matter experts, diagnose the four classic biases:

| Bias Type | Symptom in Eval Scores | Architectural Fix |
|---|---|---|
| **Position Bias** | Judge prefers whichever response appears first in pairwise A/B comparison | Randomize A/B presentation order across paired trials and average |
| **Verbosity Bias** | Judge rewards longer, padded answers over concise accurate ones | Use explicit length-neutral rubrics penalizing fluff and unsupported claims |
| **Self-Preference Bias** | A Claude judge scores Claude outputs higher than competing models | Calibrate against a stratified human gold set; use cross-model or deterministic checks |
| **Judge Drift** | Scores shift after changing judge model version or rubric wording | Pin judge model version and re-calibrate Cohen's kappa against human labels |

---

## 3. Experimental Design & Root-Cause Isolation

Because LLM outputs are stochastic, **a single trial per test case cannot separate a real configuration improvement from run-to-run variance**. Allocate multiple trials per case (`pass@k` or paired multi-trial runs) within your sample/cost budget, and pair identical inputs across Candidate A and Candidate B.

When isolating a production failure from logs and traces, classify the root cause cleanly:

```mermaid
flowchart TD
    F["Production Failure in Trace"] --> Q1{"Did retriever return the right source chunk?"}
    Q1 -- "No" --> RF["Retrieval Failure: Tune chunking / Contextual Retrieval / top-k"]
    Q1 -- "Yes" --> Q2{"Did tool return error or bad schema?"}
    Q2 -- "Yes" --> TE["Tool / Subagent Error: Fix integration, retries, or contract"]
    Q2 -- "No" --> Q3{"Is answer ungrounded despite right context?"}
    Q3 -- "Yes" --> HAL["Hallucination or Prompt Failure: Tighten grounding instructions & schema"]
    Q3 -- "No" --> MM["Model Mismatch: Adjust effort or upgrade model tier"]
```

---

## 4. Cost, Latency Optimization & Model Version Migration

- **Cost & Latency Telemetry:** Inspect cache hit rates, input/output token ratios, and tail (`p95`/`p99`) latency per span before optimizing. Never cut cost in a way that violates your stated **quality floor**.
- **Model Version Migration:** When a deprecation timeline approaches (for example, `claude-sonnet-4-5-20250929` retiring `2026-11-30` or `claude-opus-4-5-20251101` retiring `2027-01-22`), run your golden regression suite against the candidate model:
  - **Pin** temporarily only within the supported window while investigating.
  - **Re-tune prompts** if behavioral drift stems from instruction sensitivity (e.g., removing prefill on `4.6+` or switching `budget_tokens` to adaptive thinking on `4.7+`/`5.x`).
  - **Re-baseline evaluations** when the new model legitimately improves formatting or reasoning but breaks brittle exact-match assertions.

---

## 5. Readiness Checklist

- [ ] Can I identify which missing eval dimension (groundedness, safety, latency, cost, security) let a bug reach production?
- [ ] Can I fix position, verbosity, self-preference, and drift biases in an LLM-as-judge?
- [ ] Can I isolate retrieval failure vs. prompt failure vs. tool error vs. hallucination from a trace?
- [ ] Do I know how to respond to a model deprecation timeline using regression results?
