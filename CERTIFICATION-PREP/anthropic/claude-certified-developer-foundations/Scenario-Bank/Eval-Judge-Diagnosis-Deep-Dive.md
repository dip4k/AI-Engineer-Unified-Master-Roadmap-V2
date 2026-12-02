# 🧪 Deep-Dive Scenario: Evaluation, LLM-as-Judge & Failure Diagnosis (`CCDV-F v1.1`)

> 🔗 **Cross-Domain Synthesis:** Covers **Domain 4 (`D4.1`–`D4.2`, `10%`)** and **Domain 5 (`D5.2`: Release Planning)**—how to calibrate LLM-as-judge against human labels, pick `pass^k` vs. `pass@k`, isolate integration bugs from model bugs, and run model-upgrade regression gates.

---

## 1. The Big Picture (In Plain English)

Deploying a prompt change or upgrading from `claude-sonnet-4-5` to `claude-sonnet-5-5` without a calibrated evaluation suite is flying blind. On `CCDV-F v1.1`, Domain 4 tests two practical skills: **measuring quality without fooling yourself** (`D4.1`), and **pinpointing whether a failure came from your Python integration code or from the model** (`D4.2`).

**Everyday Analogy — A Calibrated Kitchen Scale vs. Eyeballing Portions:**
An uncalibrated LLM-as-judge is like a scale you never zeroed against a known 1-kg weight (`human-labeled golden set`). Worse, if you only check the *average* weight across 1,000 boxes (`98% overall accuracy`), you miss that every fragile glass shipment (`rare cohort`) arrived broken (**Simpson's Paradox**).

- **Domains Tested (`CCDV-F v1.1`):**
  - **Domain 4 (`10%`):** `D4.1` (Golden sets, deterministic checks vs. LLM-as-judge, human calibration, `pass^k` vs. `pass@k`, stratified audits), `D4.2` (Failure-mode diagnosis: integration layer vs. model layer)
  - **Domain 5 (`12%`):** `D5.2` (Model release regression planning)

### Top 3 `CCDV-F v1.1` Mistakes to Watch Out For
1. **Using `pass@k` for production reliability:** `pass@5` means *at least 1 of 5 tries succeeded* (fine for exploratory coding). Production workflows require **`pass^k`** (*all `k` tries succeeded*).
2. **Using an LLM-as-judge for things Python checks deterministically:** Never pay an LLM judge to check JSON validity, arithmetic, or whether a cited `doc_id` exists in the corpus—use deterministic assertions first, and reserve LLM-as-judge for semantic quality.
3. **Trusting an uncalibrated judge or one overall average:** Calibrate judges against human labels (and swap A/B order in pairwise comparisons to remove position bias), and keep **5–10% stratified audits** across cohorts.

---

## 2. Failure Isolation & Eval Architecture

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

---

## 3. Core Design Rules (`D4.1`, `D4.2`, `D5.2`)

1. **Layer deterministic checks before LLM-as-judge:**
   Run fast Python checks (`json.loads`, Pydantic schema, `abs(subtotal + tax - total) < 0.02`, citation ID existence) first. Use LLM-as-judge only for rubric-scored nuance (tone, completeness, policy compliance), and **calibrate** the judge against human-labeled golden examples.
2. **Eliminate judge bias with 2-pass / pairwise swapping:**
   LLM judges exhibit **position bias** (favoring Option A) and **verbosity bias** (favoring longer answers). Evaluate pairwise comparisons in both orders (`A vs B` and `B vs A`), and score against explicit rubrics rather than vague *"which is better?"* prompts.
3. **Know `pass^k` vs. `pass@k`:**
   - **`pass@k`:** Probability that *at least 1* of `k` independent runs passes (coding assistants, brainstormers).
   - **`pass^k`:** Probability that *all `k`* runs pass (automated billing, compliance, production workflows).
   ```python
   # Example over k=3 trials per golden item
   pass_at_k = any(trial.passed for trial in trials)   # Exploratory coding
   pass_hat_k = all(trial.passed for trial in trials)  # Production reliability
   ```
   ```json
   // Sample Tier 3 LLM-as-judge response: check stop_reason == "end_turn" & handle "UNKNOWN"
   {"stop_reason": "end_turn", "content": [{"type": "text", "text": "{\"verdict\":\"FAIL\",\"reason\":\"Missing refund policy citation.\"}"}]}
   ```
4. **Isolate integration vs. model failures before upgrading models (`D4.2`, `D5.2`):**
   If a streaming UI renders blank responses (`break` on `content_block_stop`) or a model invents `tax_id` because the schema forbids `null`, upgrading from Haiku to Opus will not fix it. Always run your pinned golden set before and after any model release upgrade to catch silent behavior drift.

---

## 4. Practice Questions (Try Before Peeking!)

### Q1. Measuring Production Consistency vs. Judge Calibration
A support-automation team evaluates a new agent on 200 golden tickets (`k=3` trials per ticket). For compliance, every ticket must succeed on **all 3** trials, and an LLM judge scores empathy. Which metric and judge practice are required?

- **A)** Report `pass@3`, and trust the LLM judge without human labels because `claude-opus-5-5` is used as the judge.
- **B)** Report **`pass^3`**, run deterministic checks for required fields/actions, and **calibrate the LLM judge against a human-labeled subset** (checking agreement and mitigating position/verbosity bias).
- **C)** Replace the golden set with `temperature=0.0` on `claude-sonnet-5-5` so `k=1` is bitwise identical forever.
- **D)** Disable human spot-checks once overall accuracy hits `96%`.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D4.1` (Evaluation Design)
- **Why Correct (`B`):** `pass^3` measures whether all 3 trials succeed (production consistency). Deterministic assertions handle objective checks, and calibrating the LLM judge against human labels verifies it actually agrees with domain experts.
- **Why Other Options Are Incorrect:**
  - **A is wrong:** `pass@3` only requires 1 of 3 trials to pass, and even frontier judges need human calibration.
  - **C is wrong:** `temperature=0.0` returns `400` on `4.7+`/`5.x` and is not bitwise deterministic even on `4.5`/`4.6`.
  - **D is wrong:** Overall averages hide cohort-specific failures (Simpson's Paradox); keep 5–10% stratified audits.
- **When to Pick Which (Exam Hint):** Use **`pass^k`** for production reliability, **`pass@k`** for exploratory best-of-N coding, and **always calibrate LLM judges against human labels**.

</details>

---

### Q2. Isolating an Integration Bug vs. a Model Failure
After a deployment, 25% of responses from a `thinking={"type": "adaptive"}` endpoint arrive empty in the browser, and another 10% fail with `HTTP 400` because `messages` ends with `{"role": "assistant", "content": "{"}`. The team proposes upgrading to `claude-opus-5-5` and rewriting the system prompt. Why is that wrong?

- **A)** Both failures are **integration-layer defects** (premature `break` on `content_block_stop` and disallowed assistant prefill on `4.6+`/`5.x`), not model-capability failures.
- **B)** `claude-opus-5-5` automatically repairs assistant prefill `400` errors.
- **C)** Empty responses only happen when `max_tokens` is below `4096`.
- **D)** Rewriting the system prompt fixes `HTTP 400` client errors.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D4.2` (Failure-Mode Diagnosis)
- **Why Correct (`A`):** Diagnosis requires separating integration bugs from model output bugs. Neither blank SSE streams (`content_block_stop` bug) nor `400` prefill rejections (`4.6+`/`5.x`) can be fixed by prompt edits or model upgrades.
- **Why Other Options Are Incorrect:**
  - **B is wrong:** Assistant prefill triggers `400` on all `4.6+` and `5.x` models including Opus.
  - **C is wrong:** Blank responses with `thinking` enabled happen when the SSE handler breaks on the first `content_block_stop` (`thinking` block) before `text` arrives.
  - **D is wrong:** System prompt changes cannot fix invalid API request parameters.
- **When to Pick Which (Exam Hint):** Always check **integration code** (SSE loop, `tool_result` pairing, `400` parameters, schema nullability) before blaming the model.

</details>

---

## 5. Self-Check & Exam-Day Memory Hook

- [ ] I know when to use `pass^k` (all `k` succeed) vs. `pass@k` (at least 1 of `k` succeeds).
- [ ] I pair deterministic Python checks with human-calibrated LLM-as-judge rubrics.
- [ ] I isolate integration-layer bugs (`400`s, SSE, schemas) from model/prompt failures before changing models.

**Exam-Day Memory Hook:** *"Code checks truth, calibrated judge checks nuance, `pass^k` checks reliability, and fix integration bugs before blaming the model."*
