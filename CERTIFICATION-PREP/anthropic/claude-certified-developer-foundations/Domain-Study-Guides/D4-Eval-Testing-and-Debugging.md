# 🧪 Domain 4: Eval, Testing, and Debugging (`10%`)

🎯 **Blueprint Target:** ~6 of 60 scored items · 🔑 **Named Skills (`v1.1`):** `Evaluation Design`, `Failure-Mode Diagnosis` · 📚 **Core Modules:** [M07](../../../../07-EVALUATION-ENGINEERING/README.md), [M09](../../../../09-OBSERVABILITY-AND-SRE/README.md)

---

## 1. Exam Scope & Objective Coverage Map

Domain 4 accounts for **10% of scored items** (~6 of 60 scored questions on `CCDV-F v1.1`). It tests whether you can build layered evaluation harnesses with deterministic Python checks, calibrated Large Language Model (`LLM`) judges, and `pass@k` or `pass^k` reliability metrics. You must also isolate whether a trace failure starts in your **integration layer** or the **model's output** before rewriting prompts.

| `v1.1` Named Skill | Study Guide Section | Scenario Bank (`Scenarios.md`) | Artifact Diagnostics (`Diagnostics.md`) | Question Bank (`Questions.md`) |
|---|---|---|---|---|
| **1. Evaluation Design** | [Section 3](#3-core-mental-model-three-tier-eval-funnel--layer-isolation), [Section 4.1](#41-evaluation-design-tiered-checks-passk-vs-passk-and-judge-calibration), [Section 5](#5-progressive-worked-examples-python-312), [Section 6](#6-decision-frameworks--constraint-flip-scenarios) | [`S12`](../Scenario-Bank/Scenarios.md#s12--uncalibrated-llm-as-judge--passk-vs-passk-d41) | [`AD07`](../Artifact-Diagnostics/Diagnostics.md#ad07--ci-eval-gate-passes-broken-citations-d41-d42) | [`Q15`](../Question-Bank/Questions.md#q15--d41), [`Q16`](../Question-Bank/Questions.md#q16--d41-select-two) |
| **2. Failure-Mode Diagnosis** | [Section 4.2](#42-failure-mode-diagnosis-isolating-integration-defects-from-model-errors), [Section 7](#7-failure-modes--troubleshooting) | [`S13`](../Scenario-Bank/Scenarios.md#s13--isolating-integration-vs-model-failure-d42-failure-mode-diagnosis) | [`AD07`](../Artifact-Diagnostics/Diagnostics.md#ad07--ci-eval-gate-passes-broken-citations-d41-d42) | [`Q17`](../Question-Bank/Questions.md#q17--d42) |

With the exam blueprint mapped out, let us check the foundational skills you need—and where developer knowledge diverges from architecture—before diving into the evaluation pipeline.

---

## 2. Prerequisites & Exam Focus

Before studying Domain 4, make sure you are comfortable with Python `unittest`, JSON assertions, basic probability (`p^k` and `1 - (1 - p)^k`), and reading logged API traces (`retrieved_chunks`, `tool_use` and `tool_result` blocks, and `stop_reason`). These fundamentals matter because you will use probability to choose between reliability metrics and inspect raw traces to separate infrastructure bugs from prompt issues. On `CCDV-F`, this domain tests **hands-on eval engineering**: calibrating LLM judges with **Cohen's kappa (`κ >= 0.70`)**, mitigating position, verbosity, self-preference, and drift biases, distinguishing `pass@k` from `pass^k`, tracking `Precision`, `Recall`, and `F1`, and isolating **integration-layer defects** before rewriting prompts.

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

> **🏆 Two Golden Rules at the End of the Funnel**
> 1. **Verify the integration layer before rewriting prompts:** Adding `"NEVER HALLUCINATE"` to fix a broken Retrieval-Augmented Generation (`RAG`) filter only masks the real bug, because prompt wording cannot supply documents that the retriever never fetched.
> 2. **Prefer structure over prompting:** For malformed parameters or format drift, tighten the tool schema or enforce structured outputs (see [Domain 2](./D2-Applications-and-Integration.md) and [Domain 6](./D6-Prompt-and-Context-Engineering.md)) instead of adding more prose instructions, because schema enforcement constrains token generation directly at decoding time.

---

## 4. Concepts & Technical Deep Dives

### 4.1 Evaluation Design: Tiered Checks, `pass@k` vs. `pass^k`, and Judge Calibration

Good evaluations start by turning vague product expectations into concrete pass/fail checks before you ever write a judge prompt. By layering fast, zero-cost code assertions ahead of calibrated semantic grading, you catch objective bugs in milliseconds and reserve model tokens for genuine quality judgments.

#### Translating Business Requirements into Measurable Quality Criteria

Every evaluation suite should map a plain-English business requirement into three concrete artifacts: **deterministic invariants**, **isolated rubric dimensions**, and a **target release gate**. For example, take the business goal *"Our support refund assistant must resolve eligible requests accurately without inventing policy rules"*:

| Business Goal Component | Deterministic Invariant (Tier 1) | Rubric Dimension (Tier 3) | Target Release Gate |
|---|---|---|---|
| **Accurate refund decision** | The output must be valid JSON that includes the required `decision` and `citations` keys. | The judge scores policy accuracy by checking whether the eligibility outcome matches the policy document. | The release gate requires near `100%` accuracy on the regression slice and `pass^5 >= 95%`. |
| **No invented policy rules** | Every cited ID must be a subset of `retrieved_doc_ids`. | The judge scores claim-to-source groundedness and faithfulness against the retrieved text. | The release gate requires zero fabricated citations and high Precision on refusals. |
| **Safe policy boundary** | The system must refuse or escalate on out-of-policy canary inputs. | The judge scores whether the refusal tone is safe and the explanation is complete. | The release gate requires high Recall on the adversarial and canary slice. |

#### The Three Evaluation Tiers
1. **Tier 1 — Deterministic Behavioral & Regression Checks:**
   Fast Python `unittest` assertions on JSON schema validity, required tool-call arguments, citation IDs matching retrieved chunks, and expected refusals on canary inputs. Always run Tier 1 *before* paying for an LLM judge—if the JSON is malformed or a citation ID is fabricated, fail immediately in milliseconds.
   - **Citation-ID validity vs. claim-to-source groundedness:** A Tier 1 check verifies **citation-ID validity** (`cited_ids <= retrieved_doc_ids`), which catches invented document IDs at zero cost. However, a `RAG` answer can still cite a *real* document ID while making an unsupported or contradicted claim. Catching that requires **claim-to-source groundedness (faithfulness)**, which a Tier 3 calibrated judge grades against the actual chunk text.
2. **Tier 2 — Golden Sets (Regression vs. Capability Evals):**
   - **Regression evals:** Regression evals test curated production edge cases that the system *already* handles reliably. Their target pass rate must stay near **`100%`** on every Pull Request (`PR`) so that silent regressions are caught before merge.
   - **Capability evals:** Capability evals test harder stretch tasks where current pass rates are lower (for example, `60%–80%`), allowing you to measure headroom when testing a new prompt strategy or model upgrade. Never lower your regression gate to accommodate capability stretch tasks.
3. **Tier 3 — Calibrated LLM-as-Judge:**
   For open-ended quality (tone, completeness, groundedness), an LLM judge scores outputs against an explicit rubric. **Never trust an uncalibrated judge.** Follow this calibration checklist:
   - **Check human agreement first:** Verify human-vs-human inter-rater agreement on your golden set before running an automated judge. If human reviewers disagree, clarify the rubric first because a model cannot be more consistent than the ground truth.
   - **Isolate dimensions:** Score groundedness separately from tone and formatting so strong prose cannot mask a factual error.
   - **Include an `"Unknown"` escape hatch:** Let the judge abstain when source context lacks enough evidence for a confident `PASS` or `FAIL`.
   - **Measure Cohen's kappa (κ):** Target substantial judge-to-human agreement (typically `κ >= 0.7`–`0.8`). Unlike raw percent agreement, Cohen's κ corrects for agreements that occur purely by chance on imbalanced datasets.

   Guard against four classic judge failure modes:
   - **Position bias:** A pairwise judge often prefers whichever answer appears first regardless of quality. Mitigate this by swapping the A/B presentation order across two passes and requiring agreement or averaging the scores.
   - **Verbosity bias:** An uncalibrated judge tends to reward longer answers over concise, accurate ones. Mitigate this by adding explicit conciseness criteria to the grading rubric.
   - **Self-preference bias:** A judge model often rates outputs generated by its own model family higher than competing outputs. Mitigate this by using an independent judge model or blinded scoring without model identifiers.
   - **Judge drift:** Judge scores can shift silently when a moving judge model alias updates in the background. Mitigate this by **pinning the judge model snapshot** and re-checking κ periodically against your human-labeled golden set.

#### Core Agent Evaluation Taxonomy

When evaluating multi-step agents, keep these five terms distinct so you know whether a failure happened in the model's reasoning, its tool calls, or the final environment state:

- **`Task`:** A task is a single test case with defined inputs, environment setup, and success criteria.
- **`Trial`:** A trial is one independent attempt by the agent to complete a task, and running multiple trials measures variance via `pass@k` or `pass^k`.
- **`Transcript`:** A transcript is the complete step-by-step execution trace, including prompts, model responses, `tool_use` and `tool_result` turns, and `stop_reason`.
- **`Outcome`:** An outcome is the actual final state of the environment or database after the trial finishes, independent of what the agent *claims* it did.
- **`Grader`:** A grader is a deterministic check, calibrated LLM judge, or human reviewer that scores a `Transcript` and/or `Outcome` against the task's criteria.

For the full taxonomy and grading patterns, see [Demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents).

#### Consistency Metrics: `pass@k` vs. `pass^k`
Suppose a single trial succeeds with probability `p = 0.80` across `k = 5` independent runs:

| Metric | Formula | Value (`p = 0.80, k = 5`) | When to Use |
|---|---|---|---|
| **`pass@k`** | $1 - (1 - p)^k$ | $1 - 0.20^5 = \mathbf{99.97\%}$ | Use this metric when **at least 1 of `k` attempts** must succeed, which fits offline code generation or exploration where a human or test suite picks the winning candidate. |
| **`pass^k`** | $p^k$ | $0.80^5 = \mathbf{32.77\%}$ | Use this metric when **all `k` attempts** must succeed, which is critical for customer-facing, financial, or automated multi-turn workflows where *every* live user run must be reliable. |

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

#### Core Evaluation Harness Verdict Contract
When building a fresh-instance LLM-as-judge harness, standardize the judge verdict schema and calibration threshold:

- **`verdict` (Judge):** This field records the per-dimension rubric outcome, graded separately for groundedness and tone. Accepted values are `"PASS"`, `"FAIL"`, or `"Unknown"`, where `"Unknown"` is used when source context is missing.
- **`cohens_kappa` (κ):** This metric measures chance-corrected agreement between the LLM judge and human labels as a `float` in `[-1.0, 1.0]`. Target **`κ >= 0.7`** before trusting automated judge scores.

```python
# Fresh-instance judge schema: isolate dimensions and allow "Unknown" when context is missing
judge_schema = {
    "type": "object",
    "properties": {
        "groundedness": {"type": "string", "enum": ["PASS", "FAIL", "Unknown"]},
        "tone": {"type": "string", "enum": ["PASS", "FAIL", "Unknown"]},
    },
    "required": ["groundedness", "tone"],
    "additionalProperties": False,
}
# INVALID: appending "Grade your own answer" to generator_messages triggers self-review bias.
# VALID: evaluate in a fresh messages list with a pinned judge snapshot.
judge_response = client.messages.create(
    model="claude-haiku-5-5",
    max_tokens=256,
    messages=[{"role": "user", "content": f"Grade reply against policy.\n<policy>{policy_excerpt}</policy>\n<candidate>{candidate_reply}</candidate>"}],
)
production_reliability = pass_pow_k(0.80, k=5)  # 0.3277 exposes instability vs. pass@5 (0.9997)
```

Running the judge in a fresh `messages` list eliminates same-chat self-confirmation bias, and gating automated workflows on `pass^k` (`p^k`) exposes instability that `pass@k` hides.

#### Classification, Retrieval & Guardrail Metrics: Precision, Recall, and F1

When your Claude application performs binary or multi-class decisions—such as routing support tickets, triggering a content/policy guardrail, or filtering `RAG` chunks—raw accuracy can mislead on imbalanced datasets. Instead, track **True Positives (`TP`)** (correctly flagged positives), **False Positives (`FP`)** (benign items incorrectly flagged), and **False Negatives (`FN`)** (missed positive items) using **Precision**, **Recall**, and their harmonic mean **F1**:

- **Precision** $= \frac{TP}{TP + FP}$: Of all items the system flagged or predicted positive, how many were truly positive? Optimize Precision when **false positives are expensive** (e.g., blocking legitimate customer refunds or auto-escalating benign messages).
- **Recall** $= \frac{TP}{TP + FN}$: Of all truly positive items in the golden set, how many did the system catch? Optimize Recall when **false negatives are dangerous** (e.g., missing compliance violations, prompt-injection attempts, or critical safety triggers).
- **F1 Score** $= 2 \cdot \frac{\text{Precision} \cdot \text{Recall}}{\text{Precision} + \text{Recall}}$: The F1 score balances Precision and Recall into a single number when you need to penalize extreme trade-offs between false alarms and missed detections.

#### Task-Specific Quality Metrics by Workload

Avoid forcing every workload onto a single generic score; match your primary metrics to the failure modes of the task:

| Workload | Primary Quality Metrics | Recommended Grader Tier |
|---|---|---|
| **`RAG` / Knowledge Q&A** | Track citation-ID validity, claim-to-source faithfulness or groundedness, and retrieval `Recall@k`. | Combine a Tier 1 check for citation IDs with a Tier 3 calibrated judge for faithfulness. |
| **Coding / Patch Generation** | Track unit and integration test-pass rates, using `pass@k` for human-selected patches or `pass^k` for automated runs. | Use Tier 1 execution checks such as `unittest` or a compiler. |
| **Tool-Use / Agentic Workflows** | Track tool-selection accuracy, schema and argument validity, final `Outcome` database (`DB`) or environment state, and `pass^k`. | Use Tier 1 schema assertions and `Outcome` assertions. |
| **Production Efficiency** | Track cost per successful trial (`total_tokens / successful_trials`) and 95th-percentile (`p95`) latency per successful trial. | Use deterministic telemetry and Continuous Integration (`CI`) budget gates. |

#### Offline CI Evals vs. Online/Production Evals & Test Case Coverage

A mature evaluation strategy pairs **offline CI gates** with **online production monitoring**, backed by stratified test case coverage:

| Dimension | Offline CI Evals | Online / Production Evals |
|---|---|---|
| **When it runs** | Offline evaluations run on every `PR`, prompt edit, or model snapshot bump before merge. | Online evaluations run continuously on live traffic after deployment. |
| **Data & Mechanism** | They combine a versioned golden dataset, deterministic `unittest` assertions, and a calibrated LLM judge. | They use **shadow traffic** (running a candidate prompt or model silently alongside production), **production sampling** (grading a random slice of live traces), and **drift alerts** (latency, refusal rate, and format-error spikes). |
| **Primary Goal** | The primary goal is to block regressions (`~100%` regression gate) before users see them. | The primary goal is to catch distribution shift, novel user inputs, and real-world degradation that static golden sets missed. |

To avoid blind spots, stratify your golden dataset across three **test case coverage** buckets. Always validate LLM-as-judge rubrics on a **held-out labeled set** before granting gating authority. High agreement on tuning examples (such as `57/60`) followed by `71%` on fresh production items indicates rubric overfitting:
1. **Happy path:** Happy-path cases cover core representative workflows that must pass reliably at a `~100%` regression floor so routine updates never break everyday usage.
2. **Edge cases:** Edge cases test boundary inputs such as empty strings, truncated documents, multi-turn `tool_result` chains, and ambiguous user requests that often expose brittle parsing or state handling.
3. **Adversarial & canary inputs:** Adversarial and canary inputs include prompt-injection attempts, out-of-scope policy traps, and unanswerable queries where the only valid behavior is a clean refusal or `"not found"` response.

> **📊 Reporting Rule — Slices Over Averages**
> - **Always report slice-level metrics:** A `92%` overall mean across `100` prompts can hide a `40%` failure rate on a critical `10`-item adversarial or refund-edge-case slice.
> - **Beware small sample sizes (`n = 5–10`):** At `n = 5`, one failed trial swings accuracy by **20 percentage points** (`100%` to `80%`). At `n = 10`, one failure swings it by **10 percentage points**—too noisy for release gates.

---

### 4.2 Failure-Mode Diagnosis: Isolating Integration Defects from Model Errors

When an evaluation fails, inspect the full request/response trace and **isolate the layer before touching the prompt**:

- **Hallucination:**
  - *Integration-layer cause:* Retrieval returned empty or wrong chunks because of `top_k=0`, a stale index, or a broken Access Control List (`ACL`) filter.
  - *Model-output cause:* Context was present, but the model extrapolated beyond supplied facts instead of saying `"not found."`
- **Refusal:**
  - *Integration-layer cause:* Untrusted user input was concatenated raw without delimiter framing, which triggered safety filters.
  - *Model-output cause:* Overly broad negative constraints in the `system` prompt caused false-positive refusals.
- **Under-Acting (Skipped Tool):**
  - *Integration-layer cause:* The tool JSON schema or description was vague, or the harness omitted a tool from follow-up `tools` lists (making Claude say `"Next I would run..."` instead of calling it).
  - *Model-output cause:* The model answered from parametric memory instead of invoking the provided lookup tool.
- **Context Loss:**
  - *Integration-layer cause:* The application truncated message history prematurely or dropped `tool_result` turns.
  - *Model-output cause:* The model lost focus amid noisy, unpruned tool outputs and needs subagent isolation or compaction.
- **Format Drift:**
  - *Integration-layer cause:* The application used brittle regex or free-text parsing (for example, parsing `"1,250.00"` as `1.0` at the comma) instead of structured outputs ([Domain 2](./D2-Applications-and-Integration.md)).
  - *Model-output cause:* The prompt lacked clear schema examples, or `max_tokens` truncated the closing brace (`stop_reason == "max_tokens"`).
- **Inconsistent Output:**
  - *Integration-layer cause:* Non-deterministic `temperature > 0` or an unpinned moving model alias caused variance across runs.
  - *Model-output cause:* Label boundaries were underspecified on overlapping cases (for example, `"Why can't I pay by gift card?"` fitting both complaint and question), so you must define clear tie-breaking rules and examples.

```python
# VALID: isolate integration-layer defects BEFORE rewriting prompts
def diagnose_trace(trace: dict) -> str:
    """Classify a failed trace as an integration-layer or model-output defect."""
    if not trace.get("retrieved_chunks"):
        return "integration_defect: empty retrieval (check ACL filter or top_k)"
    if trace.get("stop_reason") == "max_tokens":
        return "integration_defect: output truncated (raise max_tokens)"
    return "model_defect: inspect prompt clarity, schema, or grounding rules"
```

> **Exam Perspective:** Whenever an exam trace shows `retrieved_chunks: []`, a dropped `tool_result`, or `stop_reason == "max_tokens"`, **never pick an answer that rewrites the system prompt first**—fix the integration-layer defect before evaluating model output. Once integration defects are ruled out, follow the eval-driven prompt revision workflow in [Domain 6](./D6-Prompt-and-Context-Engineering.md).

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
    case_id: str
    expected_keys: tuple[str, ...]
    valid_doc_ids: frozenset[str]
    raw_output: str


def grade_deterministic(case: EvalCase) -> tuple[bool, str]:
    """Verify JSON validity, required keys, and grounded citation IDs."""
    try:
        parsed = json.loads(case.raw_output)
    except json.JSONDecodeError as exc:
        return False, f"{case.case_id}: invalid JSON ({exc})"
    missing = [k for k in case.expected_keys if k not in parsed]
    if missing:
        return False, f"{case.case_id}: missing keys {missing}"
    invented = set(parsed.get("citations", [])) - case.valid_doc_ids
    if invented:
        return False, f"{case.case_id}: fabricated citations {sorted(invented)}"
    return True, f"{case.case_id}: PASS"
```

✅ **Why this works:** Checking JSON structure and citation membership in Python costs zero API tokens and catches `100%` of fabricated citation IDs deterministically.

### Example 2: Production LLM-as-Judge Calibration (Cohen's Kappa κ + Position-Bias Swap)

Before trusting an LLM judge in Continuous Integration and Continuous Deployment (`CI/CD`), calibrate it against a human-labeled golden set using **Cohen's kappa** ($\kappa = \frac{p_o - p_e}{1 - p_e}$), which corrects raw percent agreement (`p_o`) for chance agreement (`p_e`). For pairwise comparisons, run both `(A, B)` and `(B, A)` orders to eliminate position bias.

```python
from collections import Counter


def cohens_kappa(human: list[str], judge: list[str]) -> float:
    """Compute Cohen's kappa agreement between human and LLM-judge labels."""
    if len(human) != len(judge) or not human:
        raise ValueError("Label lists must be non-empty and equal length.")
    n = len(human)
    p_o = sum(h == j for h, j in zip(human, judge)) / n
    h_counts, j_counts = Counter(human), Counter(judge)
    p_e = sum((h_counts[c] / n) * (j_counts[c] / n) for c in set(h_counts) | set(j_counts))
    return 1.0 if p_e == 1.0 else (p_o - p_e) / (1.0 - p_e)


def debiased_pairwise_winner(forward_pick: str, swapped_pick: str) -> str:
    """Return winner only if (A, B) and (B, A) passes agree; otherwise 'TIE'."""
    return forward_pick if forward_pick == swapped_pick else "TIE"


if __name__ == "__main__":
    human = ["PASS", "PASS", "FAIL", "PASS", "FAIL", "PASS", "FAIL", "PASS", "FAIL", "PASS"]
    judge = ["PASS", "PASS", "FAIL", "PASS", "FAIL", "PASS", "PASS", "PASS", "FAIL", "PASS"]
    print(f"Cohen's kappa = {cohens_kappa(human, judge):.3f} (target >= 0.70)")
    print("Swapped pair result (A vs B):", debiased_pairwise_winner("A", "B"))
```

✅ **Why this works:**
- Here, 9 of 10 labels match ($p_o = 0.90$), and chance agreement is $p_e = (0.6 \times 0.7) + (0.4 \times 0.3) = 0.54$. This gives $\kappa = (0.90 - 0.54) / (1 - 0.54) \approx 0.783$, which is above the `0.70` calibration threshold.
- If a judge flips its preference from `"A"` to `"B"` when the presentation order is swapped, `debiased_pairwise_winner` returns `"TIE"` instead of letting position bias corrupt your benchmark.
- ⚠️ **Edge case:** Pin the exact judge model snapshot in `CI` so a silent alias update cannot shift κ over time.

**Judge response parsing rule:** Always verify `stop_reason == "end_turn"` and filter `content` for `block.type == "text"` before parsing (see [Domain 2](./D2-Applications-and-Integration.md) and [Domain 6](./D6-Prompt-and-Context-Engineering.md)). For evaluations specifically, never score truncated judge JSON (`stop_reason == "max_tokens"`) as `"FAIL"`—raise `max_tokens` and re-run—and route `"Unknown"` verdicts to human review instead of coercing them into `"PASS"` or `"FAIL"`.

### Example 3: Precision, Recall, and F1 for Guardrail & Classifier Evals

Use Python 3.12+ to evaluate a policy guardrail or classifier against human-labeled ground truth so false positives and false negatives are tracked explicitly:

```python
def classification_metrics(y_true: list[bool], y_pred: list[bool]) -> dict[str, float]:
    """Compute precision, recall, and F1 for binary classifier or guardrail evals."""
    if len(y_true) != len(y_pred) or not y_true:
        raise ValueError("Label lists must be non-empty and equal length.")
    tp = sum(t and p for t, p in zip(y_true, y_pred))
    fp = sum((not t) and p for t, p in zip(y_true, y_pred))
    fn = sum(t and (not p) for t, p in zip(y_true, y_pred))
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
    return {"precision": round(precision, 3), "recall": round(recall, 3), "f1": round(f1, 3)}


if __name__ == "__main__":
    gold = [True, True, True, False, False, False, False, True]
    pred = [True, True, False, False, True, False, False, True]
    print(classification_metrics(gold, pred))  # {'precision': 0.75, 'recall': 0.75, 'f1': 0.75}
```

### Example 4: TypeScript Parity Snippet (`@anthropic-ai/sdk`)

If your evaluation harness runs in a Node/TypeScript service, keep the exact same two-stage pattern—deterministic schema/citation checks first, then a pinned fresh-instance judge:

<details>
<summary>TypeScript parity snippet (<code>@anthropic-ai/sdk</code>)</summary>

```typescript
import Anthropic from "@anthropic-ai/sdk";

const client = new Anthropic();

async function evalResponse(rawJson: string, validDocIds: Set<string>, question: string) {
  const parsed = JSON.parse(rawJson) as { answer: string; citations: string[] };
  const fabricated = parsed.citations.filter((id) => !validDocIds.has(id));
  if (fabricated.length > 0) {
    return { ok: false, reason: `Fabricated citations: ${fabricated.join(", ")}` };
  }
  const judge = await client.messages.create({
    model: "claude-haiku-5-5",
    max_tokens: 150,
    messages: [{ role: "user", content: `Grade Q: ${question}\nA: ${parsed.answer}\nReturn PASS or FAIL.` }],
  });
  const textBlock = judge.content.find((b) => b.type === "text");
  const verdict = textBlock?.type === "text" ? textBlock.text : "FAIL";
  return { ok: verdict.includes("PASS"), reason: verdict };
}
```

</details>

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
3. **Check `stop_reason`:** `stop_reason` is `"end_turn"` (not `"max_tokens"`), so output truncation did not happen. The model also violated groundedness by inventing `"POL-99"`, yet rewriting the prompt alone cannot supply missing policy text. Fix the integration-layer retriever or `ACL` filter first. Then add a deterministic empty-context guard (`if not retrieved_chunks: return "not found"`).

### Hands-On Labs: Deterministic Gates, Judge Calibration, and Trace Debugging

Practice the Domain 4 evaluation and debugging workflows offline (with optional live API mode) in the companion notebook:

- **D4 Practice Lab: Golden Sets, Judge Calibration, Precision/Recall/F1 & `pass@k` vs. `pass^k`:** Open [D4-Eval-Testing-and-Debugging-Practice.ipynb](../Notebooks/D4-Eval-Testing-and-Debugging-Practice.ipynb). Prerequisites are Python 3.12+, `unittest`, and basic probability (`p^k`). In this lab, you will compute Cohen's κ, run a 2-pass structured LLM judge, classify integration versus model failures, calculate Precision, Recall, and F1, and verify `pass@4` versus `pass^4` divergence via `unittest`.

---

## 6. Decision Frameworks & Constraint-Flip Scenarios

With the concrete Python patterns and trace-inspection steps in place, use the decision table and constraint flips below to pick the right evaluation tier, consistency metric, and debugging fix under exam time pressure.

### Evaluation-Design Decision Framework

| Question | If YES -> Choose | If NO -> Choose |
|---|---|---|
| Can the property be verified with exact rules (JSON schema, required keys, tool args, citation IDs)? | Choose a **Tier 1 Deterministic `unittest`** check. | Proceed to semantic evaluation. |
| Is this a known-good production behavior that must never break on a `PR`? | Choose a **Regression Eval** (`~100%` gate). | Choose a **Capability Eval** for headroom tracking. |
| Does an automated workflow or customer see only **one** live run? | Choose **`pass^k`** ($p^k$). | Choose **`pass@k`** ($1 - (1 - p)^k$). |
| Are you evaluating open-ended prose or rubric quality? | Choose a **Pinned LLM-as-Judge calibrated with `κ >= 0.7`**. | Choose a Tier 1 deterministic grader. |

### Constraint-Flip Scenarios: How Stakes, Tolerance, or Workload Flips the Eval Metric

1. **Flip 1 — Coding Exploration to Production Support:**
   Suppose an internal developer tool uses `pass@5`, where an engineer picks from 5 generated patches. If you turn it into an automated self-healing bot with no human selector, **flip the release metric from `pass@k` to `pass^k`**. That gates every automated run for consistency.
2. **Flip 2 — Format Drift Under `stop_reason == "max_tokens"`:**
   *If* a trace shows `Format Drift` with `stop_reason == "max_tokens"` instead of `"end_turn"`, **do not rewrite the JSON prompt**. Instead, increase `max_tokens` and enforce structured output (see [Domain 2](./D2-Applications-and-Integration.md) and [Domain 6](./D6-Prompt-and-Context-Engineering.md)).
3. **Flip 3 — Pairwise Judge Position Bias:**
   Suppose human calibration shows your pairwise LLM judge picks Option A `78%` of the time regardless of quality. Do not trust single-order scoring. **Swap A/B order across two passes** and require agreement, or score independently against a rubric.
4. **Flip 4 — Hallucination With `retrieved_chunks == []`:**
   *If* a `RAG` trace shows fabricated answers while `retrieved_chunks == []`, **do not tweak the prompt**. Fix the broken retriever or `ACL` filter in the integration layer. Then add a deterministic empty-context guard.

---

## 7. Failure Modes & Troubleshooting

When an evaluation gate fails or live production metrics degrade, map the observed symptom to the exact trace evidence below so you fix the root cause instead of falling for a prompt-engineering distractor.

- **`RAG` bot fabricates answers while the trace shows `retrieved_chunks == []`:**
  - *Likely cause:* The pipeline has a broken `ACL` filter, `top_k=0`, or a stale vector index.
  - *Evidence to inspect:* Inspect the integration trace, specifically `retrieved_chunks` and the retriever query logs.
  - *Correct diagnosis:* This is an **integration-layer failure** because empty context was supplied to the model.
  - *Recommended fix:* Fix the retriever or `ACL` pipeline and short-circuit with `"not found"` when `retrieved_chunks` is empty.
  - *Exam trap:* Avoid adding `"NEVER HALLUCINATE"` to the `system` prompt, because prompt instructions cannot supply documents that the retriever never fetched.
- **`CI` eval gate passes even though citations point to non-existent document IDs:**
  - *Likely cause:* The eval suite only checks for non-empty `"citations"` or relies on a permissive LLM judge.
  - *Evidence to inspect:* Compare the Tier 1 test assertions against `valid_doc_ids`.
  - *Correct diagnosis:* The suite is missing a **deterministic Tier 1 citation-ID check**.
  - *Recommended fix:* Add a `unittest` assertion verifying that `cited_ids <= retrieved_doc_ids`.
  - *Exam trap:* Avoid delegating deterministic ID checks to an LLM judge, because an LLM judge costs tokens, adds latency, and can still miss subtle ID mismatches that a set comparison catches with `100%` precision.
- **Customer-facing refund bot fails 40% of live runs despite `pass@5 = 99%`:**
  - *Likely cause:* The team gated the release on `pass@5` (since `p = 0.60` gives `1 - 0.4^5 = 99%`).
  - *Evidence to inspect:* Compare the per-run pass rate (`p`) against `pass^5` ($p^5 = 7.8\%$).
  - *Correct diagnosis:* The team chose the wrong consistency metric for single-shot live users.
  - *Recommended fix:* Gate customer-facing automation on **`pass^k`** and raise per-run reliability.
  - *Exam trap:* Avoid reporting `pass@5` for a workflow without human selection, because `pass@5` only measures whether at least one of five tries works and masks the high failure rate that live single-attempt users experience.
- **LLM judge scores shift suddenly without any prompt or code change:**
  - *Likely cause:* The judge used an unpinned moving model alias such as `claude-sonnet-latest`.
  - *Evidence to inspect:* Inspect the judge configuration model string and the historical κ trend.
  - *Correct diagnosis:* This is **judge drift** caused by an unpinned model update.
  - *Recommended fix:* **Pin the judge model snapshot** and re-run human κ calibration.
  - *Exam trap:* Avoid assuming LLM judge behavior is static across unpinned aliases, because silent model updates behind a moving alias can shift scoring thresholds without any change to your code.
- **Output JSON is truncated before the closing `}`:**
  - *Likely cause:* The `max_tokens` limit is too low for the response length.
  - *Evidence to inspect:* Check whether `stop_reason == "max_tokens"` appears in the API trace.
  - *Correct diagnosis:* This is **truncation (`max_tokens`)**, not prompt ambiguity.
  - *Recommended fix:* Increase `max_tokens` and enforce structured output ([Domain 2](./D2-Applications-and-Integration.md)).
  - *Exam trap:* Avoid rewriting JSON instructions when `stop_reason == "max_tokens"`, because the model already followed the format until the output token budget cut off the response mid-object.
- **Pass rate looks `100%` in dev, then collapses in production:**
  - *Likely cause:* The team is **evaluating with too few examples** (for example, 5–10 cherry-picked prompts).
  - *Evidence to inspect:* Inspect the sample size `n` and the confidence interval width.
  - *Correct diagnosis:* The evaluation suffers from insufficient statistical power and missing edge or adversarial cases.
  - *Recommended fix:* Expand the golden set (`n >= 50`–`100+`) stratified across happy-path, edge, and adversarial cases.
  - *Exam trap:* Avoid shipping a prompt edit after testing only 5 happy-path examples, because a single failure at `n = 5` swings accuracy by 20 percentage points and hides edge-case regressions.
- **Using only average scores hides severe failures on critical cases:**
  - *Likely cause:* The team is reporting a single global mean across heterogeneous tasks.
  - *Evidence to inspect:* Inspect per-slice pass rates across happy-path, edge-case, adversarial/canary, and high-risk workflows.
  - *Correct diagnosis:* The aggregate average masks a localized slice regression.
  - *Recommended fix:* Report **slice-level metrics** and enforce minimum pass-rate gates per critical slice.
  - *Exam trap:* Avoid shipping a prompt or model upgrade solely because the overall average rose, because Simpson's Paradox can hide a severe regression in a smaller, high-stakes user cohort.
- **Eval score rises while customer escalations increase:**
  - *Likely cause:* The team is **optimizing for a metric that does not represent business quality (Goodhart's Law)**.
  - *Evidence to inspect:* Check the correlation between the proxy metric (such as length, Recall-Oriented Understudy for Gisting Evaluation (`ROUGE`), or an uncalibrated judge) and human Customer Satisfaction (`CSAT`) or resolution rates.
  - *Correct diagnosis:* This is metric gaming or a proxy-objective mismatch.
  - *Recommended fix:* Tie release gates to business-aligned rubrics, `Precision`/`Recall`, and human spot-checks.
  - *Exam trap:* Avoid tuning prompts to maximize a proxy score without validating real user outcomes, because optimizing an uncalibrated proxy such as verbosity or `ROUGE` often degrades actual task resolution.

---

## 8. What Candidates Commonly Confuse

These pairs are unique to Domain 4 evaluation engineering (for `pass@k` vs. `pass^k`, `Precision` vs. `Recall`, `Outcome` vs. `Transcript`, Simpson's Paradox, and same-chat vs. fresh-instance judge, see [Exam Distractors & Lookalikes](../Cheat-Sheets/Exam-Distractors-and-Lookalikes.md#domain-4-eval-testing--debugging-10)):

| Concept A | Concept B | Difference | How to identify in a scenario | Memory aid |
|---|---|---|---|---|
| **Regression Eval** | **Capability Eval** | Regression evals guard a known-good baseline (`~100%` gate), whereas capability evals measure headroom on harder tasks (`60%–80%`). | Look for phrases such as *"must not break existing behavior on PR"* versus *"benchmark stretch goals."* | Regression evals protect your `~100%` baseline floor, while capability evals measure headroom on harder tasks. |
| **Integration-Layer Bug** | **Model-Output Bug** | An integration bug involves wrong or empty context, a dropped `tool_result`, or a low `max_tokens` limit, whereas a model bug occurs when the model hallucinates despite valid context. | Inspect `retrieved_chunks`, `stop_reason`, and `messages` before blaming the model. | Always inspect the trace payload and retrieved context before editing the prompt. |
| **Tier 1 Deterministic Check** | **Tier 3 LLM-as-Judge** | Tier 1 verifies exact rules (JSON, keys, citation IDs) in `unittest`, whereas Tier 3 grades open-ended semantics. | Ask whether Python can assert the rule with `100%` precision, and use Tier 1 whenever it can. | Run fast deterministic checks first, and reserve LLM-as-judge grading for open-ended quality. |
| **Cohen's κ** | **Raw % Agreement** | Raw agreement ignores chance agreement (for example, on imbalanced `90% PASS` sets), whereas κ adjusts for chance. | Look for scenarios that describe calibrating a judge against a human-labeled golden set. | Cohen's κ measures judge-to-human agreement after removing agreements that happen by pure chance. |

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
2. **Answer 2:** Mitigate **position bias** by swapping A/B order across two passes. Mitigate **verbosity bias** by adding explicit conciseness rubric criteria. Mitigate **self-preference bias** with an independent judge model or blinded scoring. Finally, prevent **judge drift** by pinning the judge model snapshot and re-checking Cohen's κ.
3. **Answer 3:** Fix the **integration/retrieval layer** (for example, the broken `ACL` filter or `top_k` query) and add a deterministic empty-context guard. Rewriting the `system` prompt cannot supply missing documents when `retrieved_chunks == []`.
4. **Answer 4:** Deterministic `unittest` checks verify exact structural invariants (valid JSON, required keys, valid citation IDs) in milliseconds at zero API cost. Running them first catches objective failures immediately and avoids wasting LLM-judge tokens on broken payloads.
5. **Answer 5:** Increase **`max_tokens`** (and enforce structured output with `output_config={"format": ...}` or `.parse()`) rather than rewriting the prompt, because `stop_reason == "max_tokens"` proves the response was cut off by the output budget rather than malformed by prompt ambiguity.

---

## 10. Mastery Checklist & Remediation

- [ ] ✅ **Layered Eval Design:** I separate **regression evals** (near `100%` gate) from **capability evals** (headroom tracking) and run Tier 1 deterministic `unittest` checks before Tier 3 LLM judges. *(If missed, review [Section 4.1](#41-evaluation-design-tiered-checks-passk-vs-passk-and-judge-calibration) and [Section 5](#5-progressive-worked-examples-python-312).)*
- [ ] ✅ **Judge Calibration:** I calibrate LLM-as-judge rubrics against human labels using **Cohen's κ**, pin the judge model snapshot, and mitigate position, verbosity, and self-preference biases. *(If missed, review [Section 4.1](#41-evaluation-design-tiered-checks-passk-vs-passk-and-judge-calibration) and [Section 5](#5-progressive-worked-examples-python-312).)*
- [ ] ✅ **Consistency Metrics:** I know the exact formulas and use cases for **`pass@k`** (at least 1 of `k`) vs. **`pass^k`** (all `k` succeed). *(If missed, review [Section 4.1](#41-evaluation-design-tiered-checks-passk-vs-passk-and-judge-calibration) and [Section 6](#6-decision-frameworks--constraint-flip-scenarios).)*
- [ ] ✅ **Layer Isolation:** I isolate integration-layer bugs (empty retrieval, stream/`max_tokens` truncation, missing schema) from model-output bugs using the execution trace before editing prompts. *(If missed, review [Section 4.2](#42-failure-mode-diagnosis-isolating-integration-defects-from-model-errors) and [Section 7](#7-failure-modes--troubleshooting).)*

---

## 11. Sources & Version Notes

*Verified against `RESEARCH/SOURCE-LEDGER.md` and `Exam-Blueprint.md` (`CCDV-F v1.1`) on `2026-12-01`.*

- **Official requirement (`CCDV-F v1.1`):** Domain 4 (`10%`, ~6 scored items) covers `Evaluation Design` and `Failure-Mode Diagnosis`, as specified in the [CCDV-F Exam Blueprint](../Exam-Blueprint.md).
- **Officially documented behavior:** Structured outputs (`output_config.format` and `.parse(output_format=...)`) and `stop_reason` inspection are documented in [Structured Outputs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs).
- **Officially documented behavior:** Anthropic engineering guidance on building agentic evaluations (`pass@k` vs. `pass^k`, deterministic graders, and calibrated LLM judges) is covered in [Demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents).
- **Official learning portal:** Applied Claude workflows and developer training are available through [Claude Academy](https://academy.claude.com).
- **Engineering best practice:** Teams should compute Cohen's κ ($\ge 0.70$) on human-labeled golden sets, pin judge model snapshots, and isolate integration-layer failures before making prompt edits.
