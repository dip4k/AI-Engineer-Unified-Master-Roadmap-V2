# 🧪 Domain 4: Eval, Testing, and Debugging (`10%`)

🎯 **Blueprint Target:** ~6 of 60 scored items · 🔑 **Named Skills (`v1.1`):** `Evaluation Design`, `Failure-Mode Diagnosis` · 📚 **Core Modules:** [M07](../../../../07-EVALUATION-ENGINEERING/README.md), [M09](../../../../09-OBSERVABILITY-AND-SRE/README.md)

---

## 1. Exam Scope & Objective Coverage Map

Domain 4 accounts for **10% of scored items** (~6 of 60 scored questions on `CCDV-F v1.1`). It tests whether you can build layered evaluation harnesses—combining deterministic Python checks, calibrated Large Language Model (`LLM`) judges, and `pass@k` / `pass^k` reliability metrics—and isolate whether a trace failure originates in your **integration layer** or in the **model's output** before rewriting prompts.

| `v1.1` Named Skill | Study Guide Section | Scenario Bank (`Scenarios.md`) | Artifact Diagnostics (`Diagnostics.md`) | Question Bank (`Questions.md`) |
|---|---|---|---|---|
| **1. Evaluation Design** | [Section 3](#3-core-mental-model-three-tier-eval-funnel--layer-isolation), [Section 4.1](#41-evaluation-design-tiered-checks-passk-vs-passk-and-judge-calibration), [Section 5](#5-progressive-worked-examples-python-312), [Section 6](#6-decision-frameworks--constraint-flip-scenarios) | [`S12`](../Scenario-Bank/Scenarios.md#s12--uncalibrated-llm-as-judge--passk-vs-passk-d41) | [`AD07`](../Artifact-Diagnostics/Diagnostics.md#ad07--ci-eval-gate-passes-broken-citations-d41-d42) | [`Q15`](../Question-Bank/Questions.md#q15--d41), [`Q16`](../Question-Bank/Questions.md#q16--d41-select-two) |
| **2. Failure-Mode Diagnosis** | [Section 4.2](#42-failure-mode-diagnosis-isolating-integration-defects-from-model-errors), [Section 7](#7-failure-modes--troubleshooting) | [`S13`](../Scenario-Bank/Scenarios.md#s13--isolating-integration-vs-model-failure-d42-failure-mode-diagnosis) | [`AD07`](../Artifact-Diagnostics/Diagnostics.md#ad07--ci-eval-gate-passes-broken-citations-d41-d42) | [`Q17`](../Question-Bank/Questions.md#q17--d42) |

With the exam blueprint mapped out, let us check the foundational skills you need—and where developer knowledge diverges from architecture—before diving into the evaluation pipeline.

---

## 2. Prerequisites & Architect-to-Developer Transfer

Before studying Domain 4, make sure you are comfortable with:

- **Python `unittest` and JavaScript Object Notation (`JSON`) parsing:** Writing fast, deterministic assertions that run in Continuous Integration / Continuous Delivery (`CI/CD`) pipelines on every Pull Request (`PR`).
- **Basic probability (`p^k` and `1 - (1 - p)^k`):** Understanding why a single-trial `80%` success rate behaves very differently across `k=5` independent runs depending on whether you need *at least one* success or *all five* to succeed.
- **Reading Application Programming Interface (`API`) traces:** Inspecting `system`, `messages`, `tool_use` / `tool_result`, retrieved documents, and `stop_reason` in a logged execution trace.

### Architect Foundations Knowledge That Transfers

If you have studied `Claude Certified Architect (CCAR)` / Architect Foundations, your **moderate-to-high** transfer gives you a head start on *what* quality looks like:

- **Defining quality criteria:** Translating business requirements (accuracy, groundedness, safe refusal, latency) into explicit grading rubrics.
- **Golden-set concepts:** Maintaining a fixed, versioned dataset of representative inputs and expected outcomes instead of ad-hoc "vibe checks."
- **Evaluation vs. traditional testing:** Recognizing that deterministic unit tests verify code invariants, whereas probabilistic model outputs require statistical evaluation over distributions.

### Developer-Specific Knowledge Gaps & Strengthening Areas

The developer exam goes deeper into **hands-on evaluation engineering and trace diagnosis**, where architects typically need extra practice:

- **LLM-as-judge calibration:** Measuring how reliably an automated judge agrees with human reviewers—using **Cohen's kappa (`κ >= 0.70`)** to account for agreement that could happen by chance—while mitigating position, verbosity, and self-preference biases and pinning judge model snapshots.
- **Statistical interpretation:** Distinguishing `pass@k` from `pass^k`, avoiding misleading average scores across heterogeneous tasks, and computing **`Precision`, `Recall`, and `F1`** for classification, retrieval, and guardrail triggers.
- **Regression testing & release gates:** Separating near-`100%` regression suites from lower-pass-rate capability evals so a model upgrade with a higher average cannot silently break critical production cases.
- **Layer isolation in traces:** Systematically separating **integration-layer defects** (empty `retrieved_chunks`, broken Access Control List (`ACL`) filters, `stop_reason == "max_tokens"`, dropped `tool_result` turns) from **model-output defects** before rewriting prompts.

Now that the prerequisites and developer-specific gaps are clear, the next section establishes the core mental model for how an automated evaluation funnel and layer-isolation workflow fit together.

---

## 3. Core Mental Model: Three-Tier Eval Funnel & Layer Isolation

Shipping a Claude application without systematic evaluations means guessing whether a prompt edit, tool-schema tweak, or model snapshot upgrade broke production. An effective Quality Assurance (`QA`) pipeline is a **three-tier funnel** that runs from fastest and cheapest to richest, followed by a **layer-isolation step** whenever a gate fails:

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    GS["Golden Dataset\n(Human-Labeled)"] --> RUN["Run Candidate\nPrompt or Model"]
    RUN --> DET["1. Deterministic Checks\n(unittest, Schema, Args)"]
    DET --> JDG["2. Calibrated LLM Judge\n(Pinned + Human Kappa)"]
    JDG --> MET["3. Compute pass@k\nor pass^k"]
    MET --> GATE{"CI Release Gate\nPassed?"}
    GATE -->|Yes| SHIP["Promote Change"]
    GATE -->|No| DIAG["Isolate Integration Layer\nvs. Model Output"]
```

Notice two golden rules at the end of the funnel. First, **never rewrite a prompt until you have verified the integration layer is healthy**—fixing a broken Retrieval-Augmented Generation (`RAG`) filter by adding `"NEVER HALLUCINATE"` to the system prompt only masks the underlying bug. Second, **prefer structure over prompting**: when an application produces malformed parameters or drifts in format, tightening the tool schema or enforcing `output_config.format` is far more reliable than adding more prose instructions.

---

## 4. Concepts & Technical Deep Dives

### 4.1 Evaluation Design: Tiered Checks, `pass@k` vs. `pass^k`, and Judge Calibration

Good evaluations start by turning vague product expectations into concrete pass/fail checks before you ever write a judge prompt. By layering fast, zero-cost code assertions ahead of calibrated semantic grading, you catch objective bugs in milliseconds and reserve model tokens for genuine quality judgments.

#### Translating Business Requirements into Measurable Quality Criteria

Every evaluation suite should map a plain-English business requirement into three concrete artifacts: **deterministic invariants**, **isolated rubric dimensions**, and a **target release gate**. For example, take the business goal *"Our support refund assistant must resolve eligible requests accurately without inventing policy rules"*:

| Business Goal Component | Deterministic Invariant (Tier 1) | Rubric Dimension (Tier 3) | Target Release Gate |
|---|---|---|---|
| **Accurate refund decision** | Valid JSON with required `decision` and `citations` keys | Policy accuracy (correct eligibility outcome vs. policy doc) | `~100%` on regression slice; `pass^5 >= 95%` |
| **No invented policy rules** | Cited IDs must be a subset of `retrieved_doc_ids` | Claim-to-source groundedness / faithfulness | `0` fabricated citations; high Precision on refusals |
| **Safe policy boundary** | Refusal or escalation on out-of-policy canary inputs | Safe refusal tone & completeness | High Recall on adversarial/canary slice |

#### The Three Evaluation Tiers
1. **Tier 1 — Deterministic Behavioral & Regression Checks:**
   Fast Python `unittest` assertions on JSON schema validity, required tool-call arguments, citation IDs matching retrieved chunks, and expected refusals on canary inputs. Always run Tier 1 *before* paying for an LLM judge—if the JSON is malformed or a citation ID is fabricated, fail immediately in milliseconds.
   - **Citation-ID validity vs. claim-to-source groundedness:** A Tier 1 check verifies **citation-ID validity** (`cited_ids <= retrieved_doc_ids`), which catches invented document IDs at zero cost. However, a `RAG` answer can still cite a *real* document ID while making an unsupported or contradicted claim—catching that requires **claim-to-source groundedness (faithfulness)** graded by a Tier 3 calibrated judge against the actual chunk text.
2. **Tier 2 — Golden Sets (Regression vs. Capability Evals):**
   - **Regression evals:** Curated production edge cases the system *already* handles; target pass rate must stay near **`100%`** on every `PR` to catch silent regressions.
   - **Capability evals:** Harder stretch tasks where current pass rates are lower (for example, `60%–80%`), used to measure headroom when testing a new prompt strategy or model upgrade. Never lower your regression gate to accommodate capability stretch tasks.
3. **Tier 3 — Calibrated LLM-as-Judge:**
   For open-ended quality (tone, completeness, groundedness), an LLM judge scores outputs against an explicit rubric. **Never trust an uncalibrated judge.** Before calibrating the judge, first check **human-vs-human inter-rater agreement** on your golden set—if human reviewers disagree, the rubric itself is ambiguous and must be clarified first. Next, **isolate evaluation dimensions** into separate focused rubrics (scoring groundedness separately from tone and formatting so strong prose cannot mask a factual error), and provide an **`"Unknown"` escape hatch** when the transcript or source context lacks enough evidence for a confident `PASS`/`FAIL`. Finally, measure judge-to-human agreement using **Cohen's kappa (κ)** (targeting substantial agreement, typically `κ >= 0.7`–`0.8`) and guard against four classic judge failure modes:
   - **Position bias:** Judge prefers whichever answer appears first (mitigate by swapping A/B order across two passes and requiring agreement or averaging).
   - **Verbosity bias:** Judge rewards longer answers over concise, accurate ones (mitigate with explicit conciseness criteria in the rubric).
   - **Self-preference bias:** Judge rates outputs from its own model family higher (mitigate by using an independent judge model or blinded scoring).
   - **Judge drift:** Judge scores shift silently when a moving judge model alias updates (mitigate by **pinning the judge model snapshot** and re-checking κ periodically).

#### Core Agent Evaluation Taxonomy

When evaluating multi-step agents, keep these five terms distinct so you know whether a failure happened in the model's reasoning, its tool calls, or the final environment state:

| Term | Definition |
|---|---|
| **`Task`** | A single test case with defined inputs, environment setup, and success criteria. |
| **`Trial`** | One independent attempt by the agent to complete a task; running multiple trials measures variance via `pass@k` or `pass^k`. |
| **`Transcript`** | The complete step-by-step execution trace (prompts, model responses, `tool_use` / `tool_result` turns, and `stop_reason`). |
| **`Outcome`** | The actual final state of the environment or database after the trial finishes, independent of what the agent *claims* it did. |
| **`Grader`** | A deterministic check, calibrated LLM judge, or human reviewer that scores a `Transcript` and/or `Outcome` against the task's criteria. |

For the full taxonomy and grading patterns, see [Demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents).

#### Consistency Metrics: `pass@k` vs. `pass^k`
Suppose a single trial succeeds with probability `p = 0.80` across `k = 5` independent runs:

| Metric | Formula | Value (`p = 0.80, k = 5`) | When to Use |
|---|---|---|---|
| **`pass@k`** | $1 - (1 - p)^k$ | $1 - 0.20^5 = \mathbf{99.97\%}$ | **At least 1 of `k` succeeds.** Good for offline code generation or exploration where a human or test suite picks the winning candidate. |
| **`pass^k`** | $p^k$ | $0.80^5 = \mathbf{32.77\%}$ | **All `k` attempts succeed.** Critical for customer-facing, financial, or automated multi-turn workflows where *every* live user run must be reliable. |

Notice the dramatic gap: an `80%` per-run success rate looks great under `pass@5` (`99.97%`) but fails two-thirds of the time under `pass^5` (`32.77%`).

```python
def pass_at_k(p: float, k: int) -> float:
    """Compute pass@k: probability that at least 1 of k independent trials succeeds."""
    # Complement of all k trials failing: 1 - (1 - p)^k
    return 1.0 - (1.0 - p) ** k


def pass_pow_k(p: float, k: int) -> float:
    """Compute pass^k: probability that all k independent trials succeed."""
    # Required for automated/customer-facing workflows where every single run must pass
    return p ** k
```

#### Stratified Audits & Simpson's Paradox
Never disable human review solely because one overall accuracy average exceeds `95%`–`98%`. Under **Simpson's Paradox**, a `98%` global average can hide a `40%` failure rate on a rare cohort (such as handwritten or foreign-currency documents). Maintain a continuous **5–10% stratified audit** sampled across document types, vendors, and edge-case cohorts.

#### Core Evaluation Harness Parameters & Verdict Contract
When building a fresh-instance LLM-as-judge or golden-set regression harness, standardize these inputs and outputs:

| Field / Metric | What It Means | Accepted Values / Target |
|---|---|---|
| `pass@k` | Probability that at least 1 of `k` independent runs succeeds. | `float` in `[0.0, 1.0]`; used for exploratory coding where a human picks the winner. |
| `pass^k` | Probability that all `k` independent runs succeed. | `float` in `[0.0, 1.0]`; required for automated production workflows. |
| `verdict` (Judge) | Per-dimension rubric outcome (graded separately for groundedness vs. tone). | `"PASS"`, `"FAIL"`, or `"Unknown"` (use `"Unknown"` when context is missing). |
| `cohens_kappa` (κ) | Chance-corrected agreement between LLM judge and human labels. | `float` in `[-1.0, 1.0]`; target **`κ >= 0.7`** before trusting automated judge scores. |

```python
# Fresh-instance judge payload: isolate dimensions and allow "Unknown" when context is missing
judge_schema = {
    "type": "object",
    "properties": {
        # Score groundedness and tone separately so fluent prose cannot mask factual errors
        "groundedness": {"type": "string", "enum": ["PASS", "FAIL", "Unknown"]},
        "tone": {"type": "string", "enum": ["PASS", "FAIL", "Unknown"]},  # "Unknown" avoids forced guesses
    },
    "required": ["groundedness", "tone"],
    "additionalProperties": False,  # Required by constrained decoding to prevent extra keys
}
```

```python
# INVALID: same-chat self-review biases the judge, and pass@k hides multi-run production failures
generator_messages = [
    {"role": "user", "content": "Draft a refund policy response."},
    {"role": "assistant", "content": candidate_reply},
    # Bug: grading inside the same conversation leaks prior reasoning and triggers self-confirmation bias
    {"role": "user", "content": "Grade your own previous answer for groundedness."},
]
trial_success_rate = 0.80
# Bug: pass@5 (99.97%) only measures whether >= 1 of 5 runs works, not every live customer turn
misleading_prod_gate = pass_at_k(trial_success_rate, k=5)

# VALID: fresh-instance judge with isolated context, and pass^k for automated production reliability
judge_messages = [
    {
        "role": "user",
        "content": (
            f"Evaluate candidate reply against source policy.\n"
            f"<policy>{policy_excerpt}</policy>\n"
            f"<candidate>{candidate_reply}</candidate>"
        ),
    }
]
judge_response = client.messages.create(
    model="claude-sonnet-5-5",
    max_tokens=256,
    messages=judge_messages,  # Clean context: zero generator scratchpad or self-review bias
)
# Automated production workflows require all k=5 runs to succeed (0.80^5 = 32.77% exposes instability)
production_reliability = pass_pow_k(trial_success_rate, k=5)
```

**Why valid is better:** Running the judge in a fresh `messages` list eliminates same-chat self-confirmation bias from the generator's own reasoning history, and gating automated workflows on `pass^k` (`p^k`) instead of `pass@k` exposes an `80%` per-run model that would fail two-thirds of five-step production sequences.

#### Classification, Retrieval & Guardrail Metrics: Precision, Recall, and F1

When your Claude application performs binary or multi-class decisions—such as routing support tickets, triggering a content/policy guardrail, or filtering `RAG` chunks—raw accuracy can mislead on imbalanced datasets. Instead, track **True Positives (`TP`)** (correctly flagged positives), **False Positives (`FP`)** (benign items incorrectly flagged), and **False Negatives (`FN`)** (missed positive items) using **Precision**, **Recall**, and their harmonic mean **F1**:

- **Precision** $= \frac{TP}{TP + FP}$: Of all items the system flagged or predicted positive, how many were truly positive? Optimize Precision when **false positives are expensive** (e.g., blocking legitimate customer refunds or auto-escalating benign messages).
- **Recall** $= \frac{TP}{TP + FN}$: Of all truly positive items in the golden set, how many did the system catch? Optimize Recall when **false negatives are dangerous** (e.g., missing compliance violations, prompt-injection attempts, or critical safety triggers).
- **F1 Score** $= 2 \cdot \frac{\text{Precision} \cdot \text{Recall}}{\text{Precision} + \text{Recall}}$: Balances Precision and Recall into a single number when you need to penalize extreme trade-offs between false alarms and missed detections.

#### Task-Specific Quality Metrics by Workload

Avoid forcing every workload onto a single generic score; match your primary metrics to the failure modes of the task:

| Workload | Primary Quality Metrics | Recommended Grader Tier |
|---|---|---|
| **`RAG` / Knowledge Q&A** | Citation-ID validity, claim-to-source faithfulness/groundedness, retrieval `Recall@k` | Tier 1 (IDs) + Tier 3 calibrated judge (faithfulness) |
| **Coding / Patch Generation** | Unit & integration test-pass rate, `pass@k` (human-selected) vs. `pass^k` (automated) | Tier 1 execution (`unittest` / compiler) |
| **Tool-Use / Agentic Workflows** | Tool-selection accuracy, schema/argument validity, final `Outcome` database (`DB`) or environment state, `pass^k` | Tier 1 schema & `Outcome` assertions |
| **Production Efficiency** | Cost per successful trial (`total_tokens / successful_trials`) and 95th-percentile (`p95`) latency per successful trial | Deterministic telemetry & CI budget gates |

#### Offline CI Evals vs. Online/Production Evals & Test Case Coverage

A mature evaluation strategy pairs **offline CI gates** with **online production monitoring**, backed by stratified test case coverage:

| Dimension | Offline CI Evals | Online / Production Evals |
|---|---|---|
| **When it runs** | On every `PR`, prompt edit, or model snapshot bump before merge. | Continuously on live traffic after deployment. |
| **Data & Mechanism** | Versioned golden dataset + deterministic `unittest` + calibrated LLM judge. | **Shadow traffic** (running a candidate prompt/model silently alongside production), **production sampling** (grading a random slice of live traces), and **drift alerts** (latency, refusal rate, format-error spikes). |
| **Primary Goal** | Block regressions (`~100%` regression gate) before users see them. | Catch distribution shift, novel user inputs, and real-world degradation that static golden sets missed. |

To avoid blind spots, stratify your golden dataset across three **test case coverage** buckets:
1. **Happy path:** Core representative workflows that must pass reliably (`~100%` regression floor).
2. **Edge cases:** Boundary inputs such as empty strings, truncated documents, multi-turn `tool_result` chains, and ambiguous user requests.
3. **Adversarial & canary inputs:** Prompt-injection attempts, out-of-scope policy traps, and unanswerable queries where the only valid behavior is a clean refusal or `"not found"` response.

Always report **slice-level metrics** rather than relying on a single **aggregate average**. A `92%` overall mean across `100` prompts can easily hide a `40%` failure rate on a critical `10`-item adversarial or refund-edge-case slice. Similarly, avoid drawing conclusions from **small sample sizes (`n = 5–10`)**: at `n = 5`, a single failed trial causes a **20 percentage-point swing** (`100%` down to `80%`), and at `n = 10` one failure swings the rate by **10 percentage points**, making small-sample benchmarks too noisy for release gates.

---

### 4.2 Failure-Mode Diagnosis: Isolating Integration Defects from Model Errors

When an evaluation fails, inspect the full request/response trace and **isolate the layer before touching the prompt**:

| Failure Mode | Integration-Layer Cause | Model-Output Cause |
|---|---|---|
| **Hallucination** | Retrieval returned empty or wrong chunks (`top_k=0`, stale index, or broken Access Control List (`ACL`) filter). | Context was present, but model extrapolated beyond supplied facts instead of saying `"not found."` |
| **Refusal** | Untrusted user input was concatenated raw without delimiter framing, triggering safety filters. | Overly broad negative constraints in the `system` prompt caused false-positive refusals. |
| **Under-Acting (Skipped Tool)** | Tool JSON schema or description was vague, or `tool_choice` / `allowed_tools` omitted the tool. | Model answered from parametric memory instead of invoking the provided lookup tool. |
| **Context Loss** | Application truncated message history prematurely or dropped `tool_result` turns. | Model lost focus amid noisy, unpruned tool outputs (needs subagent isolation or compaction). |
| **Format Drift** | App used brittle regex/free-text parsing instead of `output_config={"format": ...}` or `.parse()`. | Prompt lacked clear schema examples or `max_tokens` truncated the closing brace (`stop_reason == "max_tokens"`). |
| **Inconsistent Output** | Non-deterministic `temperature > 0` or unpinned moving model alias across runs. | Underspecified rubric/instructions leaving multiple valid interpretations (`pass^k` drops). |

```python
# INVALID: patching the system prompt ("CRITICAL: NEVER HALLUCINATE") before checking trace fields
# VALID: isolate integration-layer defects BEFORE rewriting prompts
def diagnose_trace(trace: dict) -> str:
    """Classify a failed trace as an integration-layer or model-output defect."""
    # Empty retrieval means the retriever/ACL failed; prompt edits cannot supply missing docs
    if not trace.get("retrieved_chunks"):
        return "integration_defect: empty retrieval (check ACL filter or top_k)"
    # Truncation at max_tokens causes malformed JSON; raise max_tokens instead of editing instructions
    if trace.get("stop_reason") == "max_tokens":
        return "integration_defect: output truncated (raise max_tokens)"
    return "model_defect: inspect prompt clarity, schema, or grounding rules"
```

**Why valid is better:** Adding louder prompt rules cannot fix an empty `retrieved_chunks` list or a truncated `max_tokens` response; inspecting the integration layer first fixes the actual root cause and avoids wasting cycles on prompt churn.

> **Exam Perspective:** Whenever an exam trace shows `retrieved_chunks: []`, a dropped `tool_result`, or `stop_reason == "max_tokens"`, **never pick an answer that rewrites the system prompt first**—always fix the integration-layer defect before evaluating model output.

---

## 5. Progressive Worked Examples (Python 3.12+)

Now that you have seen how the three evaluation tiers fit together, let us implement Tier 1 (fast deterministic assertions) and Tier 3 (chance-corrected human calibration for an LLM judge) in Python.

### Example 1: Minimal Hello World (Tier 1 Deterministic `unittest` Gate)

Run deterministic Python checks *before* invoking an LLM judge so malformed JSON, missing keys, or fabricated citation IDs fail in milliseconds:

```python
import json
from dataclasses import dataclass


@dataclass(frozen=True)
class EvalCase:
    """Immutable test case for Tier 1 deterministic evaluation assertions."""

    case_id: str
    expected_keys: tuple[str, ...]
    valid_doc_ids: frozenset[str]
    raw_output: str


def grade_deterministic(case: EvalCase) -> tuple[bool, str]:
    """Verify JSON validity, required keys, and grounded citation IDs."""
    # Tier 1 fails fast in milliseconds at zero token cost before invoking any LLM judge
    try:
        parsed = json.loads(case.raw_output)
    except json.JSONDecodeError as exc:
        return False, f"{case.case_id}: invalid JSON ({exc})"

    missing_keys = [key for key in case.expected_keys if key not in parsed]
    if missing_keys:
        return False, f"{case.case_id}: missing keys {missing_keys}"

    # Verify citation-ID validity (set membership); claim-to-source faithfulness still needs Tier 3
    cited_ids = set(parsed.get("citations", []))
    invented_ids = cited_ids - case.valid_doc_ids
    if invented_ids:
        return False, f"{case.case_id}: fabricated citation IDs {sorted(invented_ids)}"

    return True, f"{case.case_id}: PASS"
```

✅ **Why this works:** Checking JSON structure and citation membership in Python costs zero API tokens and catches `100%` of fabricated citation IDs deterministically.

### Example 2: Production LLM-as-Judge Calibration (Cohen's Kappa κ + Position-Bias Swap)

Before trusting an LLM judge in `CI/CD`, calibrate it against a human-labeled golden set using **Cohen's kappa** ($\kappa = \frac{p_o - p_e}{1 - p_e}$), which corrects raw percent agreement (`p_o`) for chance agreement (`p_e`). For pairwise comparisons, run both `(A, B)` and `(B, A)` orders to eliminate position bias.

```python
from collections import Counter


def cohens_kappa(human_labels: list[str], judge_labels: list[str]) -> float:
    """Compute Cohen's kappa agreement between human and LLM-judge binary/categorical labels."""
    if len(human_labels) != len(judge_labels) or not human_labels:
        raise ValueError("Label lists must be non-empty and equal length.")

    total_items = len(human_labels)
    observed_agreement = (
        sum(
            human_label == judge_label
            for human_label, judge_label in zip(human_labels, judge_labels)
        )
        / total_items
    )

    human_counts = Counter(human_labels)
    judge_counts = Counter(judge_labels)
    categories = set(human_counts) | set(judge_counts)
    # Subtract chance agreement so imbalanced datasets (e.g., 90% PASS) do not inflate scores
    expected_agreement = sum(
        (human_counts[category] / total_items) * (judge_counts[category] / total_items)
        for category in categories
    )

    # Guard against division by zero when both raters assign the exact same single category
    if expected_agreement == 1.0:
        return 1.0
    return (observed_agreement - expected_agreement) / (1.0 - expected_agreement)


def debiased_pairwise_winner(forward_pick: str, swapped_pick: str) -> str:
    """Combine (A, B) and (B, A) judge passes to neutralize position bias.

    `forward_pick` is 'A' or 'B' in original order.
    `swapped_pick` is 'A' or 'B' mapped back to original candidates after swapping presentation.
    """
    # Require agreement across both presentation orders; otherwise declare a tie
    if forward_pick == swapped_pick:
        return forward_pick
    return "TIE"


if __name__ == "__main__":
    # 10-item golden set: human vs. pinned judge ("PASS" / "FAIL")
    human = ["PASS", "PASS", "FAIL", "PASS", "FAIL", "PASS", "FAIL", "PASS", "FAIL", "PASS"]
    judge = ["PASS", "PASS", "FAIL", "PASS", "FAIL", "PASS", "PASS", "PASS", "FAIL", "PASS"]
    kappa = cohens_kappa(human, judge)
    print(f"Cohen's kappa = {kappa:.3f} (target >= 0.70)")
    print("Swapped pair result (A vs B):", debiased_pairwise_winner("A", "B"))
```

✅ **Why this works:**
- Here, 9 of 10 labels match ($p_o = 0.90$), and chance agreement is $p_e = (0.6 \times 0.7) + (0.4 \times 0.3) = 0.54$, giving $\kappa = (0.90 - 0.54) / (1 - 0.54) \approx 0.783$—above the `0.70` calibration threshold.
- If a judge flips its preference from `"A"` to `"B"` when the presentation order is swapped, `debiased_pairwise_winner` returns `"TIE"` instead of letting position bias corrupt your benchmark.
- ⚠️ **Edge case:** Pin the exact judge model snapshot in `CI` so a silent alias update cannot shift κ over time.

#### Sample Calibrated Judge Response & What to Check When Parsing

When your Tier 3 judge runs via `output_config.format` (with an `"UNKNOWN"` escape hatch for under-specified transcripts), inspect the full `Message` response before recording a verdict:

```json
{
  "id": "msg_01J4...",
  "model": "claude-haiku-4-5-20251001",
  "stop_reason": "end_turn",
  "content": [
    {
      "type": "text",
      "text": "{\"verdict\": \"FAIL\", \"dimension\": \"groundedness\", \"reason\": \"Claimed refund approved, but retrieved_chunks is empty.\"}"
    }
  ]
}
```

**What to check when parsing judge responses:**
- **Verify `stop_reason == "end_turn"`:** If `stop_reason == "max_tokens"`, the judge JSON is truncated—raise `max_tokens` rather than counting it as `"FAIL"`.
- **Filter by `block.type == "text"`:** Never index `content[0].text` blindly when thinking is enabled on the judge model.
- **Handle `"UNKNOWN"` explicitly:** Route `"UNKNOWN"` verdicts to human review or flag missing trace context instead of coercing them into `"PASS"` or `"FAIL"`.

### Example 3: Precision, Recall, and F1 for Guardrail & Classifier Evals

Use Python 3.12+ to evaluate a policy guardrail or classifier against human-labeled ground truth so false positives and false negatives are tracked explicitly:

```python
def classification_metrics(y_true: list[bool], y_pred: list[bool]) -> dict[str, float]:
    """Compute precision, recall, and F1 for binary classifier or guardrail evals."""
    if len(y_true) != len(y_pred) or not y_true:
        raise ValueError("Label lists must be non-empty and equal length.")

    true_positives = sum(truth and pred for truth, pred in zip(y_true, y_pred))
    false_positives = sum((not truth) and pred for truth, pred in zip(y_true, y_pred))
    false_negatives = sum(truth and (not pred) for truth, pred in zip(y_true, y_pred))

    # Zero-division guards return 0.0 when no positive predictions or ground-truth positives exist
    precision = (
        true_positives / (true_positives + false_positives)
        if (true_positives + false_positives)
        else 0.0
    )
    recall = (
        true_positives / (true_positives + false_negatives)
        if (true_positives + false_negatives)
        else 0.0
    )
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
    return {
        "precision": round(precision, 3),
        "recall": round(recall, 3),
        "f1": round(f1, 3),
    }


if __name__ == "__main__":
    # Guardrail eval: True = policy violation that must be blocked
    gold = [True, True, True, False, False, False, False, True]
    pred = [True, True, False, False, True, False, False, True]
    print(classification_metrics(gold, pred))
    # {'precision': 0.75, 'recall': 0.75, 'f1': 0.75}
```

### Example 4: TypeScript Parity Snippet (`@anthropic-ai/sdk`)

If your evaluation harness runs in a Node/TypeScript service, keep the exact same two-stage pattern—deterministic schema/citation checks first, then a pinned fresh-instance judge:

```typescript
import Anthropic from "@anthropic-ai/sdk";

const client = new Anthropic();

/**
 * Run Tier 1 citation checks before invoking a pinned Tier 3 LLM judge.
 */
async function evalResponse(
  rawJson: string,
  validDocIds: Set<string>,
  question: string
): Promise<{ ok: boolean; reason: string }> {
  // Tier 1: Deterministic structural & citation check (fail fast at zero token cost)
  const parsed = JSON.parse(rawJson) as { answer: string; citations: string[] };
  const fabricated = parsed.citations.filter((docId) => !validDocIds.has(docId));
  if (fabricated.length > 0) {
    return { ok: false, reason: `Fabricated citations: ${fabricated.join(", ")}` };
  }

  // Tier 3: Pinned fresh-instance LLM judge (avoid moving aliases to prevent judge drift)
  const judgeResponse = await client.messages.create({
    model: "claude-haiku-4-5", // Pin exact snapshot in production CI
    max_tokens: 150,
    messages: [
      {
        role: "user",
        content: `Grade accuracy for Q: ${question}\nA: ${parsed.answer}\nReturn PASS or FAIL.`,
      },
    ],
  });
  // Filter by block.type === "text" rather than indexing content[0]
  const textBlock = judgeResponse.content.find((block) => block.type === "text");
  const verdictText = textBlock?.type === "text" ? textBlock.text : "FAIL";
  return { ok: verdictText.includes("PASS"), reason: verdictText };
}
```

### Example 5: Worked Trace Inspection (Isolating Integration vs. Model Failures)

When a production or `CI` eval fails, resist the urge to edit the `system` prompt immediately. Inspect the logged `JSON` execution trace first to isolate whether the defect occurred in your **integration layer** or in the **model's output**:

```json
{
  "trace_id": "tr_01J9X8K2",
  "user_query": "Can I get a refund on a digital license after 14 days?",
  "retrieved_chunks": [],
  "tool_use": {
    "name": "lookup_policy",
    "input": {"topic": "digital_refund"}
  },
  "tool_result": {"status": "ok", "doc_ids": []},
  "stop_reason": "end_turn",
  "model_output": "{\"decision\": \"approved\", \"citations\": [\"POL-99\"]}"
}
```

Walk through the trace in three deterministic steps before touching any prompt text:

1. **Check `retrieved_chunks` and `tool_result`:** Here, `retrieved_chunks` is `[]` and `tool_result.doc_ids` is `[]`. The retriever or `ACL` filter failed to supply the policy document, which is an **integration-layer failure**.
2. **Check `tool_use`:** The model *did* invoke `lookup_policy` with valid arguments (`"digital_refund"`), so tool selection and schema adherence are not the root cause.
3. **Check `stop_reason`:** `stop_reason` is `"end_turn"` (not `"max_tokens"`), so output truncation did not happen. Even though the model also violated groundedness by inventing `"POL-99"`, rewriting the prompt alone cannot supply missing policy text—fix the integration-layer retriever/`ACL` filter and add a deterministic empty-context guard (`if not retrieved_chunks: return "not found"`) first.

### Hands-On Labs: Deterministic Gates, Judge Calibration, and Trace Debugging

Practice the Domain 4 evaluation and debugging workflows offline (with optional live API mode) in the companion notebook:

| Lab | Notebook | Prerequisites | Expected Outcomes |
|---|---|---|---|
| **D4 Practice Lab: Golden Sets, Judge Calibration, Precision/Recall/F1 & `pass@k` vs. `pass^k`** | [D4-Eval-Testing-and-Debugging-Practice.ipynb](../Notebooks/D4-Eval-Testing-and-Debugging-Practice.ipynb) | Python 3.12+, `unittest`, basic probability (`p^k`) | Compute Cohen's κ, run a 2-pass structured LLM judge, classify integration vs. model failures, calculate Precision/Recall/F1, and verify `pass@4` vs. `pass^4` divergence via `unittest`. |

---

## 6. Decision Frameworks & Constraint-Flip Scenarios

With the concrete Python patterns and trace-inspection steps in place, use the decision table and constraint flips below to pick the right evaluation tier, consistency metric, and debugging fix under exam time pressure.

### Evaluation-Design Decision Framework

| Question | If YES -> Choose | If NO -> Choose |
|---|---|---|
| Can the property be verified with exact rules (JSON schema, required keys, tool args, citation IDs)? | **Tier 1 Deterministic `unittest`** | Proceed to semantic evaluation |
| Is this a known-good production behavior that must never break on a `PR`? | **Regression Eval** (`~100%` gate) | **Capability Eval** (headroom tracking) |
| Does an automated workflow or customer see only **one** live run? | **`pass^k`** ($p^k$) | **`pass@k`** ($1 - (1 - p)^k$) |
| Are you evaluating open-ended prose/rubric quality? | **Pinned LLM-as-Judge calibrated with `κ >= 0.7`** | Tier 1 deterministic grader |

### Constraint-Flip Scenarios: How Stakes, Tolerance, or Workload Flips the Eval Metric

1. **Flip 1 — Coding Exploration to Production Support:**
   *If* an internal developer tool (evaluated with `pass@5`, where an engineer picks from 5 generated patches) is turned into an automated self-healing bot with no human selector, **flip the release metric from `pass@k` to `pass^k`** so every automated run is gated for consistency.
2. **Flip 2 — Format Drift Under `stop_reason == "max_tokens"`:**
   *If* a trace shows `Format Drift` accompanied by `stop_reason == "max_tokens"` instead of `"end_turn"`, **do not rewrite the JSON prompt**—increase `max_tokens` (and enforce structured output via `output_config={"format": ...}` or `.parse()`).
3. **Flip 3 — Pairwise Judge Position Bias:**
   *If* human calibration reveals your pairwise LLM judge picks Option A `78%` of the time regardless of quality, **swap A/B order across two passes** and require agreement (or score independently against a rubric) rather than trusting single-order scoring.
4. **Flip 4 — Hallucination With `retrieved_chunks == []`:**
   *If* a `RAG` trace shows fabricated answers while `retrieved_chunks == []`, **do not tweak the prompt**—fix the broken retriever/`ACL` filter in the integration layer and add a deterministic empty-context guard.

---

## 7. Failure Modes & Troubleshooting

When an evaluation gate fails or live production metrics degrade, map the observed symptom to the exact trace evidence below so you fix the root cause instead of falling for a prompt-engineering distractor.

| Symptom | Likely causes | Evidence to inspect | Correct diagnosis | Recommended fix | Exam trap |
|---|---|---|---|---|---|
| `RAG` bot fabricates answers; trace shows `retrieved_chunks == []` | Broken `ACL` filter, `top_k=0`, or stale vector index | Integration trace (`retrieved_chunks` and retriever query logs) | **Integration-layer failure** (empty context supplied to model) | Fix retriever/`ACL` pipeline and short-circuit with `"not found"` when `retrieved_chunks` is empty | Adding `"NEVER HALLUCINATE"` to `system` prompt |
| `CI` eval gate passes even though citations point to non-existent document IDs | Eval suite only checks non-empty `"citations"` or uses a permissive LLM judge | Tier 1 test assertions vs. `valid_doc_ids` | Missing **deterministic Tier 1 citation-ID check** | Add `unittest` assertion verifying `cited_ids <= retrieved_doc_ids` | Delegating deterministic ID checks to an LLM judge |
| Customer-facing refund bot fails 40% of live runs despite `pass@5 = 99%` | Team gated release on `pass@5` (`p=0.60` gives `1 - 0.4^5 = 99%`) | Per-run pass rate (`p`) vs. `pass^5` ($p^5 = 7.8\%$) | Wrong consistency metric for single-shot live users | Gate customer-facing automation on **`pass^k`** and raise per-run reliability | Reporting `pass@5` for a workflow without human selection |
| LLM judge scores shift suddenly without any prompt or code change | Judge used an unpinned moving model alias (`claude-sonnet-latest`) | Judge config model string & historical κ trend | **Judge drift** from unpinned model update | **Pin the judge model snapshot** and re-run human κ calibration | Assuming LLM judge behavior is static across unpinned aliases |
| Output JSON is truncated before closing `}` | `max_tokens` too low for response length | `stop_reason == "max_tokens"` in API trace | **Truncation (`max_tokens`)**, not prompt ambiguity | Increase `max_tokens` and use `output_config={"format": ...}` / `.parse()` | Rewriting JSON instructions when `stop_reason == "max_tokens"` |
| Pass rate looks `100%` in dev, then collapses in production | **Evaluating with too few examples** (e.g., 5–10 cherry-picked prompts) | Sample size `n` and confidence interval width | Insufficient statistical power and missing edge/adversarial cases | Expand golden set (`n >= 50`–`100+` stratified across happy path, edge, adversarial) | Shipping a prompt edit after testing only 5 happy-path examples |
| **Using only average scores** hides severe failures on critical cases | Reporting a single global mean across heterogeneous tasks | Per-slice pass rates (happy path, edge cases, adversarial/canary, high-risk workflows) | Aggregate average masks localized slice regression | Report **slice-level metrics** and enforce minimum pass-rate gates per critical slice | Shipping a prompt or model upgrade solely because the overall average rose |
| Eval score rises while customer escalations increase | **Optimizing for a metric that does not represent business quality (Goodhart's Law)** | Correlation between proxy metric (length, Recall-Oriented Understudy for Gisting Evaluation (`ROUGE`), uncalibrated judge) and human Customer Satisfaction (`CSAT`)/resolution | Metric gaming / proxy-objective mismatch | Tie release gates to business-aligned rubrics, `Precision`/`Recall`, and human spot-checks | Tuning prompts to maximize a proxy score without validating real user outcomes |

---

## 8. What Candidates Commonly Confuse

Many Domain 4 exam questions pair two closely related concepts as distractors; review these five pairs side by side so you can separate them immediately.

| Concept A | Concept B | Difference | How to identify in a scenario | Memory aid |
|---|---|---|---|---|
| **`pass@k`** | **`pass^k`** | `pass@k` = at least 1 of `k` succeeds; `pass^k` = all `k` attempts succeed. | Human picks 1 of `k` drafts (`pass@k`) vs. automated customer workflow (`pass^k`). | `pass@k` measures whether at least one attempt succeeds, whereas `pass^k` requires every single attempt to succeed. |
| **Regression Eval** | **Capability Eval** | Regression evals guard known-good baseline (`~100%` gate); Capability evals measure headroom on harder tasks (`60%–80%`). | Look for *"must not break existing behavior on PR"* vs. *"benchmark stretch goals"*. | Regression evals protect your `~100%` baseline floor, while capability evals measure headroom on harder tasks. |
| **Integration-Layer Bug** | **Model-Output Bug** | Integration bug = wrong/empty context, dropped `tool_result`, or low `max_tokens`; Model bug = hallucinated despite valid context. | Inspect `retrieved_chunks`, `stop_reason`, and `messages` before blaming the model. | Always inspect the trace payload and retrieved context before editing the prompt. |
| **Tier 1 Deterministic Check** | **Tier 3 LLM-as-Judge** | Tier 1 verifies exact rules (JSON, keys, citation IDs) in `unittest`; Tier 3 grades open-ended semantics. | Can Python assert it with `100%` precision? If yes, use Tier 1. | Run fast deterministic checks first, and reserve LLM-as-judge grading for open-ended quality. |
| **Cohen's κ** | **Raw % Agreement** | Raw agreement ignores chance agreement (e.g., on imbalanced `90% PASS` sets); κ adjusts for chance. | Look for *"calibrating judge against human-labeled golden set"*. | Cohen's κ measures judge-to-human agreement after removing agreements that happen by pure chance. |

---

## 9. Active Recall, Flashcards & Teach-Back Prompts

🧠 **Active Recall Check:** Answer these **before** checking the answer key below.

1. **Flashcard 1:** If a single agent run succeeds with probability `p = 0.80`, what are `pass@5` and `pass^5` (rounded to two decimal places)? Which one matters for a customer-facing automated refund bot?
2. **Flashcard 2:** Name the four classic LLM-as-judge biases/failure modes and one mitigation for each.
3. **Scenario Prompt:** A `RAG` question-answering service starts inventing policy numbers in production. You inspect the trace and see `retrieved_chunks == []` for all failing requests. Should you rewrite the `system` prompt or fix another layer? Explain why.
4. **Teach-Back Prompt:** Explain in 2–3 plain sentences why a `CI/CD` pipeline should run deterministic `unittest` checks (Tier 1) before calling an LLM-as-judge (Tier 3).
5. **Debug Prompt:** A trace shows `Format Drift` (truncated JSON missing its closing `}`) alongside `stop_reason == "max_tokens"`. What is the exact fix?

### Active Recall Answer Key

1. **Answer 1:** `pass@5` $= 1 - 0.20^5 = \mathbf{99.97\%}$; `pass^5` $= 0.80^5 = \mathbf{32.77\%}$. A customer-facing automated refund bot must gate on **`pass^k`** because each live customer only gets one attempt.
2. **Answer 2:** (1) **Position bias** -> swap A/B order across two passes; (2) **Verbosity bias** -> add explicit conciseness rubric criteria; (3) **Self-preference bias** -> use an independent judge model or blinded scoring; (4) **Judge drift** -> pin the judge model snapshot and re-check Cohen's κ.
3. **Answer 3:** Fix the **integration/retrieval layer** (for example, the broken `ACL` filter or `top_k` query) and add a deterministic empty-context guard. Rewriting the `system` prompt cannot supply missing documents when `retrieved_chunks == []`.
4. **Answer 4:** Deterministic `unittest` checks verify exact structural invariants (valid JSON, required keys, valid citation IDs) in milliseconds at zero API cost. Running them first catches objective failures immediately and avoids wasting LLM-judge tokens on broken payloads.
5. **Answer 5:** Increase **`max_tokens`** (and enforce structured output with `output_config={"format": ...}` or `.parse()`) rather than rewriting the prompt.

---

## 10. Mastery Checklist & Remediation

- [ ] ✅ **Layered Eval Design:** I separate **regression evals** (near `100%` gate) from **capability evals** (headroom tracking) and run Tier 1 deterministic `unittest` checks before Tier 3 LLM judges. *(If missed, review [Section 4.1](#41-evaluation-design-tiered-checks-passk-vs-passk-and-judge-calibration) and [Section 5](#5-progressive-worked-examples-python-312).)*
- [ ] ✅ **Judge Calibration:** I calibrate LLM-as-judge rubrics against human labels using **Cohen's κ**, pin the judge model snapshot, and mitigate position, verbosity, and self-preference biases. *(If missed, review [Section 4.1](#41-evaluation-design-tiered-checks-passk-vs-passk-and-judge-calibration) and [Section 5](#5-progressive-worked-examples-python-312).)*
- [ ] ✅ **Consistency Metrics:** I know the exact formulas and use cases for **`pass@k`** (at least 1 of `k`) vs. **`pass^k`** (all `k` succeed). *(If missed, review [Section 4.1](#41-evaluation-design-tiered-checks-passk-vs-passk-and-judge-calibration) and [Section 6](#6-decision-frameworks--constraint-flip-scenarios).)*
- [ ] ✅ **Layer Isolation:** I isolate integration-layer bugs (empty retrieval, stream/`max_tokens` truncation, missing schema) from model-output bugs using the execution trace before editing prompts. *(If missed, review [Section 4.2](#42-failure-mode-diagnosis-isolating-integration-defects-from-model-errors) and [Section 7](#7-failure-modes--troubleshooting).)*

---

## 11. Sources & Version Notes

*Verified against `RESEARCH/SOURCE-LEDGER.md` and `Exam-Blueprint.md` (`CCDV-F v1.1`) on `2026-12-01`.*

- **Official requirement (`CCDV-F v1.1`):** Domain 4 (`10%`, ~6 scored items) covers `Evaluation Design` and `Failure-Mode Diagnosis` — [CCDV-F Exam Blueprint](../Exam-Blueprint.md).
- **Officially documented behavior:** Structured outputs (`output_config.format` / `.parse(output_format=...)`) and `stop_reason` inspection — [Structured Outputs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs).
- **Officially documented behavior:** Anthropic engineering guidance on building agentic evaluations (`pass@k` vs. `pass^k`, deterministic graders, calibrated LLM judges) — [Demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents).
- **Official learning portal:** Applied Claude workflows and developer training — [Claude Academy](https://academy.claude.com).
- **Engineering best practice:** Computing Cohen's κ ($\ge 0.70$) on human-labeled golden sets, pinning judge model snapshots, and isolating integration-layer failures before prompt edits.
