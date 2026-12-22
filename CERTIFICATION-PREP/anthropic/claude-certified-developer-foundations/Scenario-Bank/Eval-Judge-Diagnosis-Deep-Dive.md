# 🧪 Deep-Dive Scenario: Evaluation, LLM-as-Judge & Failure Diagnosis (`CCDV-F v1.1`)

> 🔗 **Cross-Domain Synthesis:** Connects **Domain 4 (`D4.1`–`D4.2`, `10%`)** and **Domain 5 (`D5.2`: Release Planning)**—combining `pass^k` reliability gates, human-calibrated Large Language Model (`LLM`)-as-a-judge checks, pairwise order swapping, and model-upgrade regression detection.

---

## 1. The Big Picture (In Plain English)

Deploying a prompt edit or upgrading Claude models without a calibrated evaluation suite is flying blind. On `CCDV-F v1.1`, Domain 4 tests two engineering habits: **measuring quality without fooling yourself** (`D4.1`), and **pinpointing whether a production failure came from your Python integration code or from the model** (`D4.2`).

**Everyday Analogy — A Calibrated Kitchen Scale vs. Eyeballing Portions:**
An uncalibrated `LLM`-as-judge is like a scale you never zeroed against a known 1-kilogram weight (`human-labeled golden set`). Worse, if you only check the *average* score across 1,000 shipments (`98% overall accuracy`), you miss that every fragile glass shipment (`rare cohort`) arrived broken—a classic trap known as **Simpson's Paradox**.

- **Domains Tested (`CCDV-F v1.1`):**
  - **Domain 4 (`10%`):** `D4.1` (Golden sets, deterministic checks vs. `LLM`-as-judge, human calibration, `pass^k` vs. `pass@k`, stratified audits), `D4.2` (Failure-mode diagnosis: integration layer vs. model layer)
  - **Domain 5 (`12%`):** `D5.2` (Model release regression planning)

---

## 2. Core Terminology & Study-Guide Anchor

Before diving into the synthesis flow, review the foundational definitions, deterministic-check tiers, and integration triage tables in:
- [D4 Study Guide](../Domain-Study-Guides/D4-Eval-Testing-and-Debugging.md) — `pass^k` vs. `pass@k`, human calibration, stratified audits, and integration-vs-model triage.
- [D5 Study Guide](../Domain-Study-Guides/D5-Model-Selection-and-Optimization.md) — Model release regression gates (`D5.2`).
- [Quick-Reference.md](../Cheat-Sheets/Quick-Reference.md) — Fast exam-day thresholds and parameter rules.
- [Scenarios.md](./Scenarios.md) — Core single-domain scenarios `S12` (`D4.1`), `S13` (`D4.2`), and `S14` (`D5.1`).

---

## 3. How the System Works (Failure Isolation & Eval Pipeline)

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    Fail["Observed Production Failure"] --> Layer{"Where did it fail?"}
    Layer -->|"400 error, blank SSE,\nmissing tool_result,\nschema forbids null"| Integ["Integration Layer Bug\n(Fix Python code / schema;\nnever blame model tier)"]
    Layer -->|"Refusal, hallucination,\nformat drift, under-acting"| Model["Model / Prompt Layer\n(Revise prompt, add examples,\nor add grounding)"]
    Model --> Gate["Run Golden-Set Eval\n(Deterministic Checks\n+ Calibrated LLM Judge)"]
    Gate --> Rel{"Production SLA?"}
    Rel -->|"Must succeed every run"| PassHat["Measure pass^k\n+ Stratified Audit"]
    Rel -->|"Exploratory best-of-k"| PassAt["Measure pass@k"]
```

1. **Isolate the layer first (`D4.2`):** Inspect Hypertext Transfer Protocol (`HTTP`) status codes, Server-Sent Events (`SSE`) termination, `tool_result` pairing, and schema nullability. Fix integration defects in Python before touching prompts or upgrading models.
2. **Run deterministic assertions before any judge (`D4.1`):** Verify JavaScript Object Notation (`JSON`) syntax, arithmetic, and database citation IDs in Python; reserve `LLM`-as-judge for semantic nuance with an `"UNKNOWN"` escape hatch.
3. **Calibrate and debias the judge (`D4.1`):** Measure agreement against human-labeled golden examples and swap A/B candidate order in pairwise comparisons to cancel position bias.
4. **Gate releases with `pass^k` and stratified audits (`D4.1`, `D5.2`):** Require all `k` trials to pass (`pass^k`) for production workflows, and break out results by cohort (`5–10%` stratified human audits) so high-volume categories cannot mask regressions.

---

## 4. Scenario-Specific Code Delta: Pairwise Debiasing & `pass^k` Scoring (`D4.1`, `D5.2`)

For the full deterministic-check harness and `output_config.format` judge schema, see [D4 Study Guide](../Domain-Study-Guides/D4-Eval-Testing-and-Debugging.md). The scenario-specific delta below shows how to combine **pairwise A/B order swapping** (for model-upgrade comparisons) with **`pass^k` vs. `pass@k` aggregation**:

```python
from typing import Any, Callable


def judge_pairwise_unbiased(
    prompt: str,
    candidate_a: str,
    candidate_b: str,
    judge_fn: Callable[[str, str, str], str],
) -> str:
    """Compare (A, B) and (B, A) so position bias cannot decide a model upgrade."""
    first_pass = judge_fn(prompt, candidate_a, candidate_b)   # "FIRST", "SECOND", or "TIE"
    second_pass = judge_fn(prompt, candidate_b, candidate_a)  # Swapped presentation order
    if first_pass == "FIRST" and second_pass == "SECOND":
        return "A_WINS"
    if first_pass == "SECOND" and second_pass == "FIRST":
        return "B_WINS"
    return "TIE_OR_POSITION_BIASED"


def score_item_trials(trial_passed: list[bool]) -> dict[str, bool]:
    """Compute exploratory pass@k alongside production-SLA pass^k."""
    return {"pass_at_k": any(trial_passed), "pass_hat_k": all(trial_passed)}
```

When triaging integration bugs (`D4.2`) such as blank `thinking` streams (`break` on `content_block_stop`), `HTTP 400` prefill rejections on `4.6+`/`5.x`, or fabricated values for non-nullable schema fields, see [D2 Study Guide](../Domain-Study-Guides/D2-Applications-and-Integration.md) and [D4 Study Guide](../Domain-Study-Guides/D4-Eval-Testing-and-Debugging.md).

---

## 5. Cross-Domain Synthesis Practice Questions

For single-domain scenarios on `pass^k` vs. `pass@k` and integration-vs-model triage, see `S12` and `S13` in [Scenarios.md](./Scenarios.md). Try these cross-domain synthesis questions before peeking:

### Q1. Detecting Cohort Regression During a Model Release Upgrade
When migrating from a pinned baseline to a newer Claude release (`D5.2`), overall golden-set accuracy rises from `91%` to `94%`, but Spanish-language billing tickets silently drop from `88%` to `40%`. Which practice catches this before launch?

- **A)** Track only the single global average accuracy across all 500 tickets.
- **B)** Run **stratified cohort reporting** across languages and categories in your golden-set gate and maintain 5–10% stratified human audits.
- **C)** Switch the evaluation metric from `pass^3` to `pass@3`.
- **D)** Remove Spanish tickets from the golden set to stabilize the average.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D4.1` & `D5.2` (Stratified Audits & Model Release Planning)
- **Why Correct (`B`):** Stratified reporting exposes cohort-level regressions that global averages mask (Simpson's Paradox) during model upgrades.
- **Why Other Options Are Incorrect:**
  - **A is wrong:** A single global average hides severe drops in smaller cohorts.
  - **C is wrong:** `pass@3` loosens the consistency bar and does not surface per-cohort regressions.
  - **D is wrong:** Deleting failing cohorts hides production risk instead of fixing it.
- **When to Pick Which (Exam Hint):** Always pair golden-set release gates with **stratified per-cohort reporting** so high-volume cohorts do not mask regressions in smaller ones.

</details>

---

### Q2. Pairwise Model Upgrade Eval With Non-Nullable Schema Hallucinations
During a `D5.2` upgrade test from `claude-haiku-5-5` to `claude-sonnet-5-5`, a receipt extractor invents a fake `tax_id` whenever a receipt lacks one, and a pairwise judge always prefers whichever candidate is shown first. Which two fixes address both issues? (Select TWO)

- **A)** Make `tax_id` nullable (`["string", "null"]`) in `output_config.format` so the model can abstain instead of fabricating a value.
- **B)** Upgrade the extractor to `claude-opus-5-5` so it ignores the required non-null schema constraint.
- **C)** Run each pairwise comparison in both `(A, B)` and `(B, A)` order and discard inconsistent wins caused by position bias.
- **D)** Replace `output_config.format` with an assistant prefill `"{"`.
- **E)** Set `temperature=0.0` so the pairwise judge never exhibits position bias.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D4.1`, `D4.2`, & `D5.2` (Schema Nullability Diagnosis & Pairwise Judge Debiasing)
- **Why Correct (`A`, `C`):** Fabricating values for absent fields when a schema forbids `null` is a schema-design defect fixed by allowing `null` (`A`). Swapping `(A, B)` and `(B, A)` presentation order eliminates position bias in pairwise judges (`C`).
- **Why Other Options Are Incorrect:**
  - **B is wrong:** Strict `JSON` schema enforcement constrains every model tier equally; upgrading models does not fix a non-nullable schema.
  - **D is wrong:** Assistant prefill returns `HTTP 400` on `4.6+`/`5.x` models.
  - **E is wrong:** `temperature=0.0` returns `HTTP 400` on `4.7+`/`5.x` and does not remove position bias.
- **When to Pick Which (Exam Hint):** Fix **schema nullability** before blaming the model for fabricated fields, and **swap A/B order** whenever using pairwise `LLM` judges.

</details>

---

## 6. Self-Check & Exam-Day Memory Hook

- **Reliability & Calibration (`D4.1`):** Run deterministic Python checks before `LLM` judges, calibrate judges against human labels, swap A/B order for pairwise evals, and require `pass^k` (all `k` pass) for production SLAs.
- **Triage & Release Gates (`D4.2`, `D5.2`):** Isolate integration defects (`400`s, `SSE` breaks, non-nullable schemas) before changing models, and use `5–10%` stratified cohort audits to catch Simpson's Paradox during model upgrades.
