# Cross-Domain Deep-Dive: Evaluation Engineering, Judge Calibration & Online Quality (`D5.1`–`D5.3`)

> **Exam Track:** Claude Certified Developer – Professional (`CCDV-P v1.0`) — Domain 5 (`12%`, ~7 scored items of 60)  
> **Official Named Skills Covered:** `Evaluation System Design` · `LLM-as-Judge Engineering` · `Online Quality Measurement`  
> **Related Study Guides & Code:** [D5 Study Guide](../Domain-Study-Guides/D5-Evaluation-Engineering-QA.md) · [cert_diagnostics.py](../cert_diagnostics.py) · [CCDV-P Scenario Bank (`S13`, `S14`)](./Scenarios.md)

---

## 1. Why This Matters (and an Everyday Analogy)

Imagine you are opening a national chain of restaurants and want to hire two food critics to approve every new menu item before it reaches customers. Before you trust their pass/fail verdict, you run a simple calibration test: you serve both critics the same 50 dishes in blind tasting flights. If Critic A gives 95% of dishes a passing score just to be polite, or always picks whichever plate sits on the left side of the table, you would never let that critic approve menu launches on their own. Even worse, if a restaurant location serves 970 simple sandwiches with a 99.8% satisfaction score and 30 complex allergy-safe meals with a 40% satisfaction score, the overall 98% average completely hides a dangerous failure inside a small customer cohort.

Large Language Model (`LLM`) applications behave the exact same way in production. Because model outputs are probabilistic rather than deterministic, classic unit tests cannot tell you whether a prompt tweak or model upgrade made your assistant more accurate, more grounded, or more reliable. This guide teaches you how to build a complete, trustworthy evaluation system step by step—from designing offline test suites, to calibrating automated LLM-as-judge graders against human experts, to measuring real-world reliability and catching silent production failures in live traffic.

---

## 2. Two Core Diagrams: Calibration Gate & Eval Flywheel

The first diagram shows the **Judge Calibration and CI Gating Lifecycle**. You never give an automated LLM judge release-blocking authority inside Continuous Integration and Continuous Delivery (`CI/CD`) until it passes both human-agreement and position-symmetry checks—and you must restart that loop whenever you upgrade the judge model.

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    A["Human-Labeled\nGolden Set"] --> B["Run Forward (A, B)\nand Swapped (B, A)"]
    B --> C["Compute Kappa and\nFirst-Slot Win Rate"]
    C --> D{"Kappa >= 0.70\nand Skew <= 15%?"}
    D -->|"No: Failed"| E["Withhold CI/CD Gate\nand Fix Rubric"]
    E --> F["Randomize Slots\nand Re-Evaluate"]
    F --> C
    D -->|"Yes: Passed"| G["Authorize CI/CD\nRelease Gate"]
    G --> H{"Judge Model\nUpgraded?"}
    H -->|"Yes"| A
    H -->|"No"| I["Keep Monitoring\nDrift Metrics"]
```

The second diagram shows the **Offline-to-Online Evaluation Flywheel**. Offline evaluation suites catch known regressions before deployment, while live-traffic monitoring surfaces real-world failure cohorts that feed directly back into your offline golden set.

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    O["Offline Suites\n(Reg + Capability)"] --> G["CI/CD Eval Gate\nwith Calibrated Judge"]
    G --> P["Production Deploy\nand A/B Rollout"]
    P --> S["Stratified Live\nTraffic Sampling"]
    S --> H["5-10% Stratified\nHuman Audits"]
    H --> F["Cohort Failures\nFound in Prod"]
    F --> C["Convert Failures to\nNew Golden Cases"]
    C --> O
```

Together, these two loops prevent both major failure modes in production AI engineering: shipping blind without trustworthy pre-deploy checks, and letting an offline suite grow stale while real user behavior drifts.

---

## 3. Designing Offline Evaluation Suites (`D5.1`)

Before you grade a single model output, you need a clean, well-structured offline evaluation suite. Traditional software tests check exact string equality on one deterministic run, whereas an LLM evaluation runs a structured **task** across one or more **trials**, records the full **transcript** (prompts, tool calls, and outputs), checks the final environment **outcome** (for example, whether a database row actually updated rather than whether the model claimed it updated), and applies a **grader** (deterministic code, a calibrated LLM judge, or a human reviewer).

### 3.1 Separating Suite Types in CI/CD

Teams often mix every test case into one giant score, which either blocks urgent bug fixes or hides real model improvements. Production systems separate offline evaluations into distinct roles:

| Suite Type | Primary Purpose | Expected Pass Rate | CI/CD Gating Behavior |
|---|---|---|---|
| **Golden Set** | Human-labeled benchmark tasks that represent core real-world inputs and expected outcomes. | Tracked continuously as a held-out truth anchor. | Kept strictly separate from prompt tuning so scores stay honest. |
| **Regression Suite** | Established invariants and previously fixed production bugs that must never return. | Near `100%` on every build. | **Blocks deployment** when any item regresses. |
| **Behavioral Checks** | Targeted assertions for safety refusals, schema validity, citation format, or policy compliance. | High threshold matched to policy risk. | **Blocks deployment** for hard safety or contract failures. |
| **Capability Suite** | Harder frontier tasks used to measure progress ("hill-climbing") when testing new models or prompts. | Typically `40%–80%` while actively improving. | **Informational only** so hard experiments do not stall routine hotfixes. |

### 3.2 Keeping Offline Suites Valid Over Time

Even a well-designed evaluation suite silently decays if you treat it as static. Three specific failure modes destroy offline validity:

1. **Contamination:** Engineers inspect failed golden-set examples and tune prompts or few-shot examples specifically for those items—or public benchmark items leak into a model's pretraining data. Once contaminated, the suite measures memorization instead of generalization. Prevent this by keeping a strict **held-out test split** that developers never read during prompt iteration.
2. **Saturation:** Every candidate model scores `98%–99%` because the suite has become too easy. A saturated suite gives zero signal when comparing a current model against an upgrade candidate. Prevent this by retiring trivial items into the lightweight regression gate and promoting harder edge cases into the capability suite.
3. **Coverage Gaps:** The suite only tests clean, well-formed queries while production users upload messy Portable Document Format (`PDF`) scans, send multi-turn corrections, or trigger upstream tool timeouts. Close coverage gaps by continuously sampling production failure cohorts and converting anonymized failures into new golden-set tasks.

---

## 4. LLM-as-Judge Engineering & Calibration (`D5.2`)

Human experts cannot grade thousands of responses on every pull request, so teams use an **LLM-as-judge** to score open-ended outputs automatically. However, treating an uncalibrated judge as ground truth is dangerous because LLM judges exhibit systematic biases and shift behavior across model versions.

### 4.1 Rubric Design: Binary and Anchored Criteria

Vague prompts such as *"Rate this response from 1 to 10 for helpfulness"* produce noisy, drifting scores. Replace open-ended scales with **binary (`PASS`/`FAIL`) rubrics** or **anchored 3- to 4-level rubrics** where every score level describes observable, checkable evidence. When evaluating factual accuracy or policy adherence, prefer **atomic-claim checks** or **reference-based grading** over free-form preference prompts.

### 4.2 Systematic Biases: Position Bias, Verbosity Bias, and Self-Enhancement

Three recurring biases distort automated judges:

- **Position Bias:** When comparing two candidate answers side by side, pairwise judges often favor whichever response appears in the first slot (or consistently in the second slot). You detect this by computing the **first-slot win rate** (`first_slot_win_rate`), which should stay close to `0.50` (for example, within `±15%`, meaning `0.35` to `0.65`) and the **position flip rate** (how often the judge changes its preferred winner when the two answers swap positions). To neutralize position bias, run every pairwise comparison in **both forward `(A, B)` and swapped `(B, A)` order** and require agreement across both presentations—or withhold release-gating authority when skew exceeds your tolerance.
- **Verbosity Bias:** Judges frequently reward longer, heavily formatted, confident-sounding responses even when they contain fluff or unsupported claims. Counter this with explicit rubric penalties for padding and unsupported statements.
- **Self-Enhancement Bias:** A judge model tends to prefer prose written by its own model family over outputs from a different model family. Always anchor judge calibration against **human-labeled** golden sets rather than trusting uncalibrated self-scores.

### 4.3 Cohen's Kappa (`κ >= 0.70`) — Worked Numerical Example

Why not measure a judge with simple percent agreement? Suppose your golden set contains **100 human-labeled responses**, where **90 are `PASS`** and **10 are `FAIL`**. If a broken judge blindly outputs `PASS` for every single item without even reading the answer, it matches the human label 90 out of 100 times (**90% raw agreement**).

**Cohen's kappa (`κ`)** fixes this trap by subtracting the agreement you would expect purely by chance:

$$\kappa = \frac{p_o - p_e}{1 - p_e}$$

where $p_o$ is the observed agreement fraction between human and judge, and $p_e$ is the expected agreement by chance based on each rater's marginal label frequencies.

| Scenario (100 Items) | Human Labels | Judge Labels | Observed Agreement ($p_o$) | Chance Agreement ($p_e$) | Cohen's Kappa ($\kappa$) | CI/CD Gate Decision |
|---|---|---|---|---|---|---|
| **Broken "always-PASS" judge** | 90 `PASS`, 10 `FAIL` | 100 `PASS`, 0 `FAIL` | `90 / 100 = 0.90` | `(0.90 × 1.00) + (0.10 × 0.00) = 0.90` | `(0.90 - 0.90) / (1 - 0.90) = 0.00` | **Block** (no better than chance) |
| **Calibrated judge (balanced set)** | 50 `PASS`, 50 `FAIL` | 50 `PASS`, 50 `FAIL` (45 TP, 45 TN, 5 FP, 5 FN) | `90 / 100 = 0.90` | `(0.50 × 0.50) + (0.50 × 0.50) = 0.50` | `(0.90 - 0.50) / (1 - 0.50) = 0.80` | **Authorize** (`>= 0.70`) |

Look at how clear the lesson is: **both judges show 90% raw agreement**, yet the broken judge scores `κ = 0.00` while the calibrated judge scores `κ = 0.80`. In production pipelines—and in the repository's [`cert_diagnostics.py`](../cert_diagnostics.py)—you **withhold CI/CD release-gating authority** until `κ >= 0.70` and position bias checks pass.

### 4.4 Re-Calibrating After Every Judge Model Upgrade

A judge's calibration is tied to the exact model version and judge prompt that produced it. If you upgrade your judge model (for example, moving from an older Claude 4.x model to a newer Claude 5.x model), its strictness, verbosity sensitivity, and position bias can shift even when your application prompt did not change by a single character. **Always re-run your calibration audit against the human-labeled golden set after every judge model upgrade or judge rubric edit** before allowing the upgraded judge to block releases.

### 4.5 Python 3.12+ Example: Position-Bias Swap + Cohen's Kappa Gate

The snippet below uses [`audit_judge_calibration`](../cert_diagnostics.py) and `PairwiseJudgeSample` from this directory's standard-library diagnostic module to catch both low agreement and slot-1 position bias in a single CI check. In swapped order `(B, A)`, slot 1 holds candidate `B`, so a judge picking original candidate `B` in the swapped run is actually choosing slot 1 again.

```python
from cert_diagnostics import PairwiseJudgeSample, audit_judge_calibration

# Four human-labeled pairs evaluated in BOTH forward (A, B) and swapped (B, A) order.
samples = [
    PairwiseJudgeSample("item-1", human_winner="A", judge_forward_winner="A", judge_swapped_winner="B"),
    PairwiseJudgeSample("item-2", human_winner="B", judge_forward_winner="A", judge_swapped_winner="B"),
    PairwiseJudgeSample("item-3", human_winner="A", judge_forward_winner="A", judge_swapped_winner="B"),
    PairwiseJudgeSample("item-4", human_winner="B", judge_forward_winner="A", judge_swapped_winner="B"),
]

# audit_judge_calibration enforces min_kappa=0.70, max_position_skew=0.15, and max_flip_rate=0.15.
report = audit_judge_calibration(samples)
print(f"kappa={report.cohens_kappa:.2f}, first_slot_win_rate={report.first_slot_win_rate:.0%}")
print(f"position_flip_rate={report.position_flip_rate:.0%}, gate_authorized={report.gate_authorized}")
for finding in report.findings:
    print(f"- {finding}")
```

In this example, the judge picks whichever candidate sits in **slot 1** on every single run (`first_slot_win_rate = 100%`, `position_flip_rate = 100%`), so `report.gate_authorized` evaluates to `False` and blocks CI/CD gating automatically. Notice that you can run the real test harness for this module using Python's built-in `unittest` library without installing third-party dependencies.

---

## 5. Reliability & Consistency: `pass@k` vs. `pass^k`

When an LLM agent solves a multi-step task, running it once is not enough to measure reliability. Instead, you run `k` independent trials and compute two complementary metrics:

- **`pass@k`** = $1 - (1 - p)^k$: the probability that **at least one** of `k` trials succeeds. Use `pass@k` for exploratory coding or research tasks where a test harness or human can pick the one winning attempt.
- **`pass^k`** = $p^k$: the probability that **all `k`** trials succeed. Use `pass^k` for unattended production workflows (such as customer refunds, compliance filings, or chained API actions) where every single execution must succeed.

The table below shows why even a seemingly strong **90% per-step or per-trial success rate** degrades sharply as `k` grows:

| Per-Trial Success ($p$) | `k = 1` (`pass@1` / `pass^1`) | `k = 3` (`pass@3` / `pass^3`) | `k = 5` (`pass@5` / `pass^5`) | `k = 10` (`pass@10` / `pass^10`) |
|---|---|---|---|---|
| **`0.90` (90%)** | `0.900` / `0.900` | `0.999` / `0.729` | `1.000` / `0.590` | `1.000` / `0.349` |
| **`0.80` (80%)** | `0.800` / `0.800` | `0.992` / `0.512` | `1.000` / `0.328` | `1.000` / `0.107` |
| **`0.70` (70%)** | `0.700` / `0.700` | `0.973` / `0.343` | `0.998` / `0.168` | `1.000` / `0.028` |

At `p = 0.90`, `pass@10` looks nearly perfect (`1.000` rounded to three decimal places), yet `pass^10` drops to **`0.349` (only 34.9%)**. Whenever an exam scenario asks whether a high `pass@k` agent is ready for autonomous production, check `pass^k`: if consistency across all `k` runs is low, the workflow is **not safe for unattended automation**.

---

## 6. Online Quality Measurement & `ragas>=0.4.0` (`D5.3`)

Offline evaluations cannot anticipate every phrasing, document layout, or upstream Application Programming Interface (`API`) failure that real users encounter. Online quality measurement monitors live traffic asynchronously without adding latency to user responses.

### 6.1 Sampling, A/B Testing, and Feedback Loops

- **Stratified Live-Traffic Sampling:** Pure random sampling misses rare but high-severity cohorts (for example, the `2%` of requests calling a specialized Model Context Protocol (`MCP`) tool or handling high-value enterprise tenants). Stratify your sampling by tenant tier, route or intent, tool path, and latency or error tails so asynchronous judges inspect high-risk traffic proportionally.
- **Online A/B Testing:** Randomly split live traffic between a baseline control group and a candidate treatment group until you reach sufficient sample size for statistical power. Track both quality metrics and cost/latency guardrails simultaneously, and watch for novelty effects.
- **Explicit and Implicit Feedback Loops:** Explicit signals (such as thumbs up/down buttons) suffer from low volume and selection bias. Combine them with **implicit behavioral signals** such as copy-and-paste rate, immediate re-query or abandonment, human-edit distance on generated drafts, and escalation to live support agents.

### 6.2 Simpson's Paradox and Stratified Human Audits

Aggregate averages routinely mask severe localized failures—a statistical effect known as **Simpson's Paradox**. Imagine a production assistant that logs **1,000 requests per day**:

| Live Traffic Cohort | Request Volume | Passed Requests | Cohort Pass Rate | Share of All Failures |
|---|---|---|---|---|
| **Standard English Queries** | `970` | `968` | **`99.8%`** | `2` of `20` (`10%`) |
| **Complex Edge-Case Cohort** | `30` | `12` | **`40.0%`** | `18` of `20` (`90%`) |
| **Combined Overall Traffic** | `1,000` | `980` | **`98.0%`** | `20` total failures |

An executive dashboard displaying **`98.0% overall quality`** looks healthy enough to approve a release—even though a smaller cohort is failing **60% of the time** and generating **90% of all failures**. Defend against Simpson's Paradox by slicing every online metric by cohort and running **5%–10% stratified human audits** so rare, high-impact cohorts always receive direct expert review.

### 6.3 Matching Metrics to Task Type

Never rely on one generic "helpfulness" judge across fundamentally different workloads. Match your online and offline metrics to the exact job the system performs:

| Task Type | Primary Metrics | Why Generic "Helpfulness" Fails |
|---|---|---|
| **Extraction** | Schema validity rate, field-level exact match or `F1`, null-rate drift. | A polite summary missing a required JSON field still breaks downstream pipelines. |
| **Generation** | User edit distance, acceptance rate, rubric adherence, tone and policy compliance. | Smooth, fluent prose often conceals subtle factual errors or brand-voice violations. |
| **Agentic** | End-to-end task completion rate, tool error rate, turns to resolution, human escalation rate. | An agent can write confident updates while silently looping on broken tool calls. |
| **Retrieval-Grounded (`RAG`)** | Retrieval recall and ranking (`Recall@K`, `nDCG@K`), faithfulness, unsupported-claim rate, abstention accuracy on missing docs. | Fluent answers without verifiable source grounding create hallucination liability. |

### 6.4 Modern `ragas>=0.4.0` API for Generation Grounding

When scoring Retrieval-Augmented Generation (`RAG`) pipelines for faithfulness or answer relevancy, use the modern **`ragas>=0.4.0`** asynchronous API rather than legacy v0.1/v0.2 metric singletons. Import metrics from `ragas.metrics.collections`, instantiate your judge client with `llm_factory`, and call `await scorer.ascore(...)`, reading the numeric score from the returned object's `.value` attribute:

```python
from openai import AsyncOpenAI
from ragas.llms import llm_factory
from ragas.metrics.collections import Faithfulness

# Wrap your async client with llm_factory and await scorer.ascore(...) -> .value
judge_llm = llm_factory("gpt-4o-mini", client=AsyncOpenAI())
scorer = Faithfulness(llm=judge_llm)

result = await scorer.ascore(
    user_input="What is the minimum Cohen's kappa for CI/CD gating?",
    response="The minimum Cohen's kappa is 0.70 before granting gating authority.",
    retrieved_contexts=["Production gates require Cohen's kappa >= 0.70 against human labels."],
)
print(f"faithfulness={result.value:.2f}")
```

Keep retrieval evaluation separate from generation evaluation: measure retrieval quality with ranking metrics (`Recall@K`, Mean Reciprocal Rank, or `nDCG@K`) so you immediately know whether an error came from missing context or from unfaithful generation over good context.

---

## 7. Common Exam Traps Table

| Exam Trap | Why It Sounds Tempting | Correct CCDV-P Answer & Reason |
|---|---|---|
| Trusting **90% raw agreement** between a judge and humans | A 90% match sounds accurate at first glance. | Check **Cohen's kappa (`κ >= 0.70`)** because severe class imbalance lets a broken "always-PASS" judge hit 90% raw agreement with `κ = 0.00`. |
| Keeping a pairwise judge live with **skewed `first_slot_win_rate`** | Adding more test items or tweaking formatting feels faster than dual scoring. | Run **both `(A, B)` and swapped `(B, A)` pairs**, measure position flip rate, and **withhold CI/CD gating authority** until position bias is mitigated. |
| Upgrading the judge model without **re-calibrating** | Newer models are generally smarter, so teams assume scores stay comparable. | **Always re-calibrate** against the human-labeled golden set after every judge model upgrade or rubric change because thresholds and biases drift. |
| Shipping an autonomous agent because **`pass@5 = 0.96`** | Seeing almost every task pass within 5 tries looks reliable. | Evaluate **`pass^k` (`p^k`)** for unattended workflows; a high `pass@k` with low `pass^k` means the agent is too inconsistent for autonomous execution. |
| Approving a rollout from a **98% overall** online score | High aggregate pass rates look healthy on a summary dashboard. | Check for **Simpson's Paradox** by cohort and run **5%–10% stratified human audits** to catch hidden 40% cohort failures. |
| Mixing **capability tasks** into a blocking regression gate | One combined score feels simpler to report to leadership. | Separate **regression suites** (near 100%, blocking) from **capability suites** (40%–80%, non-blocking) so frontier experiments do not halt hotfixes. |
| Using legacy `ragas` v0.1 imports (`ragas.evaluate`) | Older blog posts and model weights frequently reference v0.1 syntax. | On **`ragas>=0.4.0`**, use `ragas.metrics.collections`, `llm_factory`, and `await scorer.ascore(...)` reading `.value`. |

---

## 8. Self-Test Questions (Collapsible Practice)

Try answering each question before expanding its answer key. Every explanation lists the domain and topic, why the right answer wins, why each distractor fails, and an exam hint.

<details>
<summary><strong>Self-Test 1 (D5.2):</strong> Your team calibrates a new pairwise LLM judge on 200 human-labeled items where 90% of answers are marked <code>PASS</code>. The judge achieves 90% raw agreement with humans, yet its <code>first_slot_win_rate</code> is <code>0.82</code>. What should you do before using it as a blocking CI/CD gate?</summary>

- **Domain & Main Topic:** `D5.2` — LLM-as-Judge Engineering (Cohen's kappa and position bias).
- **Correct Answer:** **C** — Withhold CI/CD gating authority, compute Cohen's kappa (`κ`), run forward `(A, B)` and swapped `(B, A)` pairs to eliminate slot-1 bias, and re-audit until `κ >= 0.70` and skew is within tolerance.
- **Options:**
  - **A.** Approve the judge immediately because 90% raw agreement exceeds standard CI thresholds.
  - **B.** Switch the judge prompt from a binary rubric to a vague 1–10 helpfulness scale to reduce slot-1 bias.
  - **C.** Withhold CI/CD gating authority, compute Cohen's kappa (`κ`), run swapped `(A, B)` / `(B, A)` pairs, and require `κ >= 0.70` with bounded skew before enabling the gate.
  - **D.** Raise the required raw agreement threshold from 90% to 95% while keeping single-order pairwise comparisons.
- **Why Correct (`C`):** Raw agreement ignores class imbalance, and a `0.82` first-slot win rate (`32%` skew from `0.50`) proves strong position bias. Withholding gating authority, measuring chance-corrected agreement via Cohen's kappa, and evaluating both orderings directly fixes both flaws.
- **Why Other Options Are Incorrect:**
  - **A is incorrect:** Under a 90/10 class imbalance, a broken judge that blindly outputs `PASS` still achieves 90% raw agreement (`κ = 0.00`).
  - **B is incorrect:** Replacing a crisp binary rubric with a vague 1–10 scale worsens noise and scoring drift without fixing position bias.
  - **D is incorrect:** Raising a raw agreement threshold still fails to correct for chance agreement or slot-1 order bias.
- **When to Pick Which (Exam Hint):** Whenever an exam stem pairs high raw agreement with imbalanced labels or a `first_slot_win_rate` far from `0.50`, immediately pick **withhold CI/CD gating + Cohen's kappa (`κ >= 0.70`) + `(A, B)`/`(B, A)` order swapping**.

</details>

<details>
<summary><strong>Self-Test 2 (D5.1):</strong> An autonomous refund agent achieves a <code>0.90</code> per-trial success rate across a 10-step workflow. Management wants to deploy it unattended because <code>pass@10</code> is nearly <code>1.000</code>. What is the accurate reliability assessment?</summary>

- **Domain & Main Topic:** `D5.1` — Evaluation System Design (`pass@k` vs. `pass^k`).
- **Correct Answer:** **B** — The workflow is too unreliable for unattended production because `pass^10` is only `0.349` (`0.90^10`), meaning nearly two-thirds of 10-step runs experience at least one failure.
- **Options:**
  - **A.** Approve unattended deployment because `pass@10 ≈ 1.000` proves the agent can complete every step reliably.
  - **B.** Block unattended deployment because `pass^10 = 0.349` shows low consistency when every single execution must succeed.
  - **C.** Increase `k` from 10 to 20 so `pass@20` rises even closer to `1.000`.
  - **D.** Move the workflow into a capability suite and remove it from regression testing entirely.
- **Why Correct (`B`):** `pass^k` ($p^k$) measures the probability that *all* `k` trials or steps succeed. At $p = 0.90$ and $k = 10$, $0.90^{10} \approx 0.349$, which is far too low for unattended financial actions like customer refunds.
- **Why Other Options Are Incorrect:**
  - **A is incorrect:** `pass@k` ($1 - (1-p)^k$) only measures whether *at least one* attempt succeeds—appropriate for exploration, not unattended transactions.
  - **C is incorrect:** Raising `k` increases `pass@k` while driving `pass^k` even lower ($0.90^{20} \approx 0.122$).
  - **D is incorrect:** Demoting a production refund workflow out of regression testing hides failures instead of improving consistency.
- **When to Pick Which (Exam Hint):** Pick **`pass@k`** when a human or harness can select one winning attempt from several tries; pick **`pass^k`** when *every* execution or step must succeed unattended.

</details>

<details>
<summary><strong>Self-Test 3 (D5.3):</strong> Your production RAG assistant shows a <code>98.0%</code> overall pass rate on live traffic, yet enterprise escalation tickets spiked sharply after a recent release. How should you investigate and monitor online quality going forward?</summary>

- **Domain & Main Topic:** `D5.3` — Online Quality Measurement (Simpson's Paradox and stratified human audits).
- **Correct Answer:** **A** — Slice metrics by cohort to uncover Simpson's Paradox (where a 99.8% majority cohort masks a ~40% failure rate in a smaller cohort), and institute 5%–10% stratified human audits.
- **Options:**
  - **A.** Slice live metrics by cohort to check for Simpson's Paradox and add 5%–10% stratified human audits across high-risk segments.
  - **B.** Trust the 98.0% aggregate score and attribute the enterprise escalations to user error or novelty effects.
  - **C.** Increase pure random sampling volume across all traffic without stratifying by cohort or tenant tier.
  - **D.** Replace retrieval and faithfulness metrics with a single generic "helpfulness" LLM judge score.
- **Why Correct (`A`):** When a dominant easy cohort accounts for 97% of traffic at 99.8% accuracy, a small complex cohort failing at 40% still leaves overall quality at 98.0%. Stratifying metrics and human audits exposes the hidden cohort failure immediately.
- **Why Other Options Are Incorrect:**
  - **B is incorrect:** Aggregate scores routinely hide localized regressions affecting high-value or complex cohorts.
  - **C is incorrect:** Increasing pure random sampling still under-samples small cohorts (for example, `3%` of traffic).
  - **D is incorrect:** A generic helpfulness score cannot isolate retrieval failures from hallucinated generation.
- **When to Pick Which (Exam Hint):** Whenever overall quality looks great (`95%–98%`) alongside rising escalations or a failing niche segment, immediately suspect **Simpson's Paradox** and pick **cohort slicing + 5%–10% stratified human audits**.

</details>

<details>
<summary><strong>Self-Test 4 (D5.2 / D5.3):</strong> You upgrade your evaluation pipeline's LLM-as-judge model from a previous generation to a newer release while also migrating your RAG faithfulness checks to <code>ragas>=0.4.0</code>. Which pair of actions is required?</summary>

- **Domain & Main Topic:** `D5.2` & `D5.3` — Judge Re-Calibration and Modern `ragas>=0.4.0` API.
- **Correct Answer:** **D** — Re-calibrate the upgraded judge against the human-labeled golden set before granting gating authority, and use `ragas.metrics.collections` with `llm_factory` and `await scorer.ascore(...)` reading `.value`.
- **Options:**
  - **A.** Reuse the previous judge's calibration certificate without re-testing, and import legacy `ragas.evaluate` helpers.
  - **B.** Re-calibrate only if the application prompt changed, and read `.score` synchronously from `ragas.metrics.collections`.
  - **C.** Skip human labels and calibrate the new judge by checking whether it agrees with the old judge model.
  - **D.** Re-calibrate the upgraded judge against the human-labeled golden set, and score faithfulness with `ragas.metrics.collections`, `llm_factory`, and `await scorer.ascore(...)` reading `.value`.
- **Why Correct (`D`):** Judge model upgrades shift strictness and bias even when the application prompt is unchanged, requiring fresh human-anchored calibration. On `ragas>=0.4.0`, the supported async API uses `ragas.metrics.collections`, `llm_factory`, and `await scorer.ascore(...)` returning an object whose score lives in `.value`.
- **Why Other Options Are Incorrect:**
  - **A is incorrect:** Calibration does not carry over across model versions, and legacy v0.1/v0.2 APIs are not the `ragas>=0.4.0` pattern.
  - **B is incorrect:** You must re-calibrate after a *judge* model upgrade regardless of application prompt changes, and `.ascore(...)` is async and returns `.value`.
  - **C is incorrect:** Comparing a new judge only to an older judge preserves any existing bias and drift instead of anchoring to human truth.
- **When to Pick Which (Exam Hint):** Any judge model or judge rubric change triggers **mandatory re-calibration against human labels**. For `ragas>=0.4.0` code questions, look for the exact trio: **`ragas.metrics.collections` + `llm_factory` + `await scorer.ascore(...)` → `.value`**.

</details>

---

## 9. Next Steps & Cross-Links

- **Domain 5 Full Study Guide:** [D5-Evaluation-Engineering-QA.md](../Domain-Study-Guides/D5-Evaluation-Engineering-QA.md)
- **Runnable Standard-Library Diagnostic:** [cert_diagnostics.py](../cert_diagnostics.py) (`compute_cohens_kappa`, `audit_judge_calibration`, `PairwiseJudgeSample`)
- **Full Exam Case Studies:** [Scenarios.md (`S13` and `S14`)](./Scenarios.md)
