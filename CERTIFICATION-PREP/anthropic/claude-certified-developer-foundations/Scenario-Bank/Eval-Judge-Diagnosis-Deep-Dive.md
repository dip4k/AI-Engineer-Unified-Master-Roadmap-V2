# 🧪 Deep-Dive Scenario: Evaluation, LLM-as-Judge & Failure Diagnosis (`CCDV-F v1.1`)

> 🔗 **Cross-Domain Synthesis:** Covers **Domain 4 (`D4.1`–`D4.2`, `10%`)** and **Domain 5 (`D5.2`: Release Planning)**—how to calibrate Large Language Model (`LLM`)-as-a-judge against human labels, pick `pass^k` vs. `pass@k`, isolate integration bugs from model bugs, and run model-upgrade regression gates with Python 3.12+ examples.

---

## 1. The Big Picture (In Plain English)

Deploying a prompt edit or upgrading from one Claude model to a newer release without a calibrated evaluation suite is flying blind. On `CCDV-F v1.1`, Domain 4 tests two practical engineering habits: **measuring quality without fooling yourself** (`D4.1`), and **pinpointing whether a production failure came from your Python integration code or from the model** (`D4.2`).

**Everyday Analogy — A Calibrated Kitchen Scale vs. Eyeballing Portions:**
An uncalibrated `LLM`-as-judge is like a scale you never zeroed against a known 1-kilogram weight (`human-labeled golden set`). Worse, if you only check the *average* score across 1,000 shipments (`98% overall accuracy`), you miss that every single fragile glass shipment (`rare cohort`) arrived broken—a classic trap known as **Simpson's Paradox**.

- **Domains Tested (`CCDV-F v1.1`):**
  - **Domain 4 (`10%`):** `D4.1` (Golden sets, deterministic checks vs. `LLM`-as-judge, human calibration, `pass^k` vs. `pass@k`, stratified audits), `D4.2` (Failure-mode diagnosis: integration layer vs. model layer)
  - **Domain 5 (`12%`):** `D5.2` (Model release regression planning)

### Top 3 `CCDV-F v1.1` Mistakes to Watch Out For
1. **Using `pass@k` for production reliability:** `pass@5` means *at least 1 of 5 tries succeeded* (fine for exploratory coding). Production workflows require **`pass^k`** (*all `k` tries succeeded*).
2. **Paying an `LLM`-as-judge for things Python checks deterministically:** Never use an `LLM` judge to verify `JSON` validity, arithmetic, or whether a cited `doc_id` exists in your database—run deterministic code assertions first, and reserve `LLM`-as-judge for semantic nuance.
3. **Trusting an uncalibrated judge or one overall average:** Always calibrate judges against human-labeled examples, swap A/B order in pairwise comparisons to remove position bias, and maintain **5–10% stratified audits** across cohorts.

---

## 2. Key Terms Explained Simply (Focused on Real Use Cases)

| Term | Plain-English Meaning | Why It Matters in Production |
|---|---|---|
| **Golden Set** | A curated, versioned collection of realistic inputs paired with expected outcomes and human-verified labels. | Acts as your regression safety net before any prompt edit or model upgrade ships to users. |
| **Deterministic Check (Tier 1)** | Fast, zero-cost Python assertions (`json.loads`, Pydantic schema, math tolerance, regex, ID lookup). | Catches structural and factual bugs with `100%` precision before spending tokens on an `LLM` judge. |
| **`LLM`-as-Judge (Tier 3)** | Using a strong model with an explicit scoring rubric to evaluate nuance such as tone, completeness, or policy adherence. | Scales qualitative grading across thousands of outputs, provided it is calibrated against human reviewers. |
| **Judge Calibration** | Measuring how closely your `LLM` judge agrees with human domain experts on a labeled subset (and tuning the rubric until they align). | Without calibration, a judge can silently reward polite-sounding hallucinations or penalize terse, accurate answers. |
| **Position & Verbosity Bias** | Known `LLM` judge flaws: favoring whichever answer appears first (`Option A`) or favoring longer, wordier answers. | Fix position bias by running pairwise evaluations in both orders (`A vs B` and `B vs A`) and keeping only consistent wins. |
| **`pass@k` vs. `pass^k`** | `pass@k` = probability that *at least 1* of `k` runs passes; `pass^k` = probability that *all `k`* runs pass. | Use `pass@k` for coding assistants where the user picks the best draft; use `pass^k` for automated billing or compliance pipelines. |
| **Stratified Audit** | Sampling `5–10%` of production outputs *broken down by cohort* (vendor, language, region, document type). | Prevents high-volume easy cohorts from hiding a `0%` pass rate on a smaller critical cohort (**Simpson's Paradox**). |
| **Integration vs. Model Bug** | Separating bugs in your Python/API wrapper (`HTTP 400`, broken `SSE` loop, strict schema) from model reasoning flaws. | Upgrading from Haiku to Opus will never fix a `content_block_stop` bug or a disallowed assistant prefill. |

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

### Step-by-Step Walkthrough of the Evaluation & Diagnosis Loop
1. **Isolate the layer first (`D4.2`):** Inspect `HTTP` status codes, `SSE` termination, `tool_result` pairing, and schema nullability. Fix integration defects in Python before touching prompts or upgrading models.
2. **Run Tier 1 deterministic checks (`D4.1`):** Validate `JSON` syntax, required keys, arithmetic (`abs(subtotal + tax - total) < 0.02`), and valid citation IDs in Python.
3. **Run Tier 3 calibrated `LLM`-as-judge (`D4.1`):** Score subjective criteria (empathy, policy compliance) using an explicit rubric with an `"UNKNOWN"` escape hatch, and verify agreement against human labels.
4. **Compute `pass^k` (or `pass@k`) per cohort (`D4.1`):** Aggregate across `k` trials per golden item and break out scores by category so rare cohorts cannot hide behind global averages.

---

## 4. Usage Flow 1: Layered Eval Runner (`pass^k` vs. `pass@k`) (`D4.1`)

**Use Case:** You are evaluating a support-automation agent across `k=3` trials per golden ticket. Every ticket must pass deterministic schema/citation checks and a calibrated empathy rubric on **all 3** trials (`pass^3`).

### Step-by-Step Python 3.12+ Eval Harness

```python
import json
from dataclasses import dataclass
from typing import Any
from anthropic import Anthropic


@dataclass
class TrialResult:
    """Result of a single evaluation trial."""
    deterministic_ok: bool
    judge_verdict: str  # "PASS", "FAIL", or "UNKNOWN"

    @property
    def passed(self) -> bool:
        return self.deterministic_ok and self.judge_verdict == "PASS"


def check_deterministic(output_text: str, valid_doc_ids: set[str]) -> bool:
    """Tier 1: Fast Python checks before calling any LLM judge."""
    try:
        data = json.loads(output_text)
    except json.JSONDecodeError:
        return False
    cited_id = data.get("policy_doc_id")
    return isinstance(data.get("reply"), str) and cited_id in valid_doc_ids


def run_calibrated_judge(client: Anthropic, ticket: str, reply: str) -> str:
    """Tier 3: Rubric-based LLM judge with explicit UNKNOWN escape hatch."""
    resp = client.messages.create(
        model="claude-sonnet-5-5",
        max_tokens=256,
        output_config={
            "effort": "low",
            "format": {
                "type": "json_schema",
                "schema": {
                    "type": "object",
                    "properties": {
                        "verdict": {"type": "string", "enum": ["PASS", "FAIL", "UNKNOWN"]},
                        "reason": {"type": "string"},
                    },
                    "required": ["verdict", "reason"],
                    "additionalProperties": False,
                },
            },
        },
        messages=[
            {
                "role": "user",
                "content": (
                    "Score the reply against this rubric: (1) Polite tone, "
                    "(2) Answers the refund question directly. Return UNKNOWN if ambiguous.\n"
                    f"<ticket>{ticket}</ticket>\n<reply>{reply}</reply>"
                ),
            }
        ],
    )
    text_blocks = [b.text for b in resp.content if b.type == "text"]
    return json.loads("".join(text_blocks))["verdict"]


def score_item_trials(trials: list[TrialResult]) -> dict[str, bool]:
    """Compute both pass@k (exploratory) and pass^k (production reliability)."""
    return {
        "pass_at_k": any(t.passed for t in trials),   # At least 1 of k succeeded
        "pass_hat_k": all(t.passed for t in trials),  # All k succeeded (production SLA)
    }
```

**Sample Tier 3 `LLM`-as-judge response:**
```json
{
  "stop_reason": "end_turn",
  "content": [
    {
      "type": "text",
      "text": "{\"verdict\":\"FAIL\",\"reason\":\"Missing refund policy citation.\"}"
    }
  ]
}
```

---

## 5. Usage Flow 2: Position-Bias Swapping & Integration Triage (`D4.1`, `D4.2`)

**Use Case:** You are comparing a new model release (`claude-sonnet-5-5`) against your pinned baseline (`D5.2`) using pairwise A/B judging, and triaging production failures into integration vs. model buckets.

### Pairwise Order-Swapping Helper (Removes Position Bias)

```python
def judge_pairwise_unbiased(
    client: Anthropic,
    prompt: str,
    candidate_a: str,
    candidate_b: str,
    judge_fn: Any,
) -> str:
    """Run pairwise comparison in both orders to eliminate A/B position bias."""
    first_pass = judge_fn(client, prompt, candidate_a, candidate_b)   # Returns "FIRST", "SECOND", or "TIE"
    second_pass = judge_fn(client, prompt, candidate_b, candidate_a)  # Swapped order

    if first_pass == "FIRST" and second_pass == "SECOND":
        return "A_WINS"
    if first_pass == "SECOND" and second_pass == "FIRST":
        return "B_WINS"
    return "TIE_OR_POSITION_BIASED"
```

### Quick Triage Table: Integration Bug vs. Model Bug

| Observed Symptom | True Root Cause Layer | Right Fix (Never Blame the Wrong Layer) |
|---|---|---|
| `25%` of `thinking` streams render blank in `UI` | **Integration Layer** | Remove `break` on `content_block_stop`; read until `message_stop` |
| `HTTP 400` on `{"role": "assistant", "content": "{"}` | **Integration Layer** | Remove assistant prefill (`400` on `4.6+`/`5.x`); use `output_config.format` |
| Model invents fake `tax_id` when receipt has none | **Integration / Schema Layer** | Make `tax_id` nullable (`["string", "null"]`) in the `JSON` schema |
| Model ignores refund policy rule in prompt | **Model / Prompt Layer** | Clarify system instructions, add few-shot examples, or ground with retrieved policy |

---

## 6. Decision Tree: Spotting the Exam Trap Fast

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    Q{"What eval or failure\nappears in the stem?"} -->|"Production workflow needs\nconsistent success"| S1["D4.1: Measure pass^k\n(all k trials pass),\nnot pass@k"]
    Q -->|"Judge used for JSON\nvalidity or math checks"| S2["D4.1: Use deterministic\nPython checks first;\njudge nuance only"]
    Q -->|"LLM judge never checked\nagainst human labels"| S3["D4.1: Calibrate against\nhuman golden set +\nswap A/B order"]
    Q -->|"Overall 98% hides\n0% on rare cohort"| S4["D4.1: Run 5-10%\nstratified audits\nacross cohorts"]
    Q -->|"Team upgrades model to\nfix 400 or blank SSE"| S5["D4.2: Fix integration\ncode/schema before\nchanging models"]
```

---

## 7. Practice Questions (Try Before Peeking!)

### Q1. Measuring Production Consistency vs. Judge Calibration
A support-automation team evaluates a new agent on 200 golden tickets (`k=3` trials per ticket). For compliance, every ticket must succeed on **all 3** trials, and an `LLM` judge scores empathy. Which metric and judge practice are required?

- **A)** Report `pass@3`, and trust the `LLM` judge without human labels because `claude-opus-5-5` is used as the judge.
- **B)** Report **`pass^3`**, run deterministic checks for required fields/actions, and **calibrate the `LLM` judge against a human-labeled subset** (checking agreement and mitigating position/verbosity bias).
- **C)** Replace the golden set with `temperature=0.0` on `claude-sonnet-5-5` so `k=1` is bitwise identical forever.
- **D)** Disable human spot-checks once overall accuracy hits `96%`.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D4.1` (Evaluation Design)
- **Why Correct (`B`):** `pass^3` measures whether all 3 trials succeed (production consistency). Deterministic assertions handle objective checks, and calibrating the `LLM` judge against human labels verifies it actually agrees with domain experts.
- **Why Other Options Are Incorrect:**
  - **A is wrong:** `pass@3` only requires 1 of 3 trials to pass, and even frontier judges need human calibration.
  - **C is wrong:** `temperature=0.0` returns `HTTP 400` on `4.7+`/`5.x` and is not bitwise deterministic even on `4.5`/`4.6`.
  - **D is wrong:** Overall averages hide cohort-specific failures (Simpson's Paradox); keep 5–10% stratified audits.
- **When to Pick Which (Exam Hint):** Use **`pass^k`** for production reliability, **`pass@k`** for exploratory best-of-N coding, and **always calibrate `LLM` judges against human labels**.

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
- **Why Correct (`A`):** Diagnosis requires separating integration bugs from model output bugs. Neither blank `SSE` streams (`content_block_stop` bug) nor `400` prefill rejections (`4.6+`/`5.x`) can be fixed by prompt edits or model upgrades.
- **Why Other Options Are Incorrect:**
  - **B is wrong:** Assistant prefill triggers `HTTP 400` on all `4.6+` and `5.x` models including Opus.
  - **C is wrong:** Blank responses with `thinking` enabled happen when the `SSE` handler breaks on the first `content_block_stop` (`thinking` block) before `text` arrives.
  - **D is wrong:** System prompt changes cannot fix invalid API request parameters.
- **When to Pick Which (Exam Hint):** Always check **integration code** (`SSE` loop, `tool_result` pairing, `400` parameters, schema nullability) before blaming the model.

</details>

---

### Q3. Detecting Cohort Regression During a Model Release Upgrade
When migrating from a pinned baseline to a newer Claude release (`D5.2`), overall golden-set accuracy rises from `91%` to `94%`, but Spanish-language billing tickets silently drop from `88%` to `40%`. Which practice catches this before launch?

- **A)** Track only the single global average accuracy across all 500 tickets.
- **B)** Run **stratified cohort reporting** across languages/categories in your golden-set gate and maintain 5–10% stratified human audits.
- **C)** Switch the eval metric from `pass^3` to `pass@3`.
- **D)** Remove Spanish tickets from the golden set to stabilize the average.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D4.1` & `D5.2` (Stratified Audits & Model Release Planning)
- **Why Correct (`B`):** Stratified reporting exposes cohort-level regressions that global averages mask (Simpson's Paradox) during model upgrades.
- **Why Other Options Are Incorrect:**
  - **A is wrong:** A single global average hides severe drops in smaller cohorts.
  - **C is wrong:** `pass@3` loosens the consistency bar and does not surface per-cohort regressions.
  - **D is wrong:** Deleting failing cohorts hides production risk instead of fixing it.
- **When to Pick Which (Exam Hint):** Always pair golden-set gates with **stratified per-cohort reporting** so high-volume cohorts do not mask regressions in smaller ones.

</details>

---

## 8. Self-Check & Exam-Day Memory Hook

- [ ] I know when to use `pass^k` (all `k` succeed) vs. `pass@k` (at least 1 of `k` succeeds).
- [ ] I run deterministic Python checks first, calibrate `LLM`-as-judge against human labels, and swap A/B order to remove position bias.
- [ ] I run stratified cohort audits (`5–10%`) to catch Simpson's Paradox during model upgrades.
- [ ] I isolate integration-layer bugs (`400`s, `SSE`, schemas) from model/prompt failures before changing models.

**Exam-Day Memory Hook:** *"Code checks truth, calibrated judge checks nuance, `pass^k` checks reliability, stratified audits catch Simpson's Paradox, and fix integration bugs before blaming the model."*
