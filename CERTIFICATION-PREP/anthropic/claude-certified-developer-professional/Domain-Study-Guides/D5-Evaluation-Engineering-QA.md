# D5 — Evaluation Engineering and Quality Assurance (`12%`)

- **Exam Weight:** `12%` (~7 scored items of 60)
- **Verified Named Skills (`v1.0`):** `Evaluation System Design` · `LLM-as-Judge Engineering` · `Online Quality Measurement`
- **Canonical Core Modules:** [M07 Evaluation Engineering](../../../../07-EVALUATION-ENGINEERING/README.md) · [M09 Observability & SRE](../../../../09-OBSERVABILITY-AND-SRE/README.md)
- **Runnable Diagnostic:** [cert_diagnostics.py (`audit_judge_calibration`, `compute_cohens_kappa`)](../cert_diagnostics.py)

---

## 1. Exam Scope & Objective Coverage Map

| Objective ID | Official Named Skill (`v1.0`) | Guide Section | Scenario Bank | Artifact Diagnostics | Question Bank |
|---|---|---|---|---|---|
| `D5.1` | Evaluation System Design | [§4.1](#41-evaluation-system-design-d51), [§5.1–§5.2](#5-progressive-worked-examples-python-312) | [`S13`](../Scenario-Bank/Scenarios.md#s13--preventing-golden-set-saturation-contamination--judge-bias-d51-d52) | [`DIAG-07`](../Artifact-Diagnostics/Diagnostics.md#diag-07--position-biased-llm-as-judge-in-cicd-domain-5) | [`Q20`](../Question-Bank/Questions.md#q20-d51--evaluation-system-design), [`Q21`](../Question-Bank/Questions.md#q21-d51--evaluation-system-design) |
| `D5.2` | LLM-as-Judge Engineering | [§4.2](#42-llm-as-judge-engineering-d52), [§5.1](#51-minimal-judge-calibration--cohens-kappa-python-312) | [`S13`](../Scenario-Bank/Scenarios.md#s13--preventing-golden-set-saturation-contamination--judge-bias-d51-d52) | [`DIAG-07`](../Artifact-Diagnostics/Diagnostics.md#diag-07--position-biased-llm-as-judge-in-cicd-domain-5) | [`Q22`](../Question-Bank/Questions.md#q22-d52--llm-as-judge-engineering) |
| `D5.3` | Online Quality Measurement | [§4.3](#43-online-quality-measurement-d53), [§5.3](#53-task-matched-online-sampling--ab-gate) | [`S14`](../Scenario-Bank/Scenarios.md#s14--task-matched-online-evaluation-under-live-traffic-d53) | — | [`Q23`](../Question-Bank/Questions.md#q23-d53--online-quality-measurement) |

---

## 2. Prerequisites

Before studying Domain 5, you should understand:
1. Basic probability and classification metrics: precision, recall, `F1`, and why class imbalance breaks raw accuracy.
2. Retrieval-Augmented Generation (`RAG`) pipeline stages: chunking, embedding/lexical retrieval, reranking, and grounded generation.
3. Continuous Integration and Continuous Delivery (`CI/CD`) release gates and how non-deterministic Large Language Model (`LLM`) outputs differ from deterministic unit tests.

---

## 3. Core Mental Model

Shipping prompt, model, or tool changes based on "vibes" guarantees silent regressions. Worse, deploying an **uncalibrated** LLM-as-judge in `CI/CD` creates a false sense of security: every candidate passes while real users experience degraded quality.

Think of production quality assurance as a **three-stage ratchet** that prevents regressions before deploy and catches real-world drift after deploy:
1. **Offline Suites (`D5.1`):** Separate what *must never break* (regression suites) from what *you are trying to improve* (capability suites), and keep your held-out test set clean from prompt tuning.
2. **Calibrated Judge Gate (`D5.2`):** Never grant release-gating authority to an LLM judge until it agrees with human experts beyond chance (Cohen's kappa) and survives order-swapping without position bias.
3. **Task-Matched Online Measurement (`D5.3`):** Once shipped, measure live traffic with metrics tailored to the actual workload—because "helpful tone" does not measure whether an extraction pipeline emitted valid JSON or an agent actually solved the ticket.

```mermaid
---
config:
  fontFamily: "Arial, sans-serif"
  flowchart:
    htmlLabels: false
    padding: 16
---
flowchart TD
    G["Human-Labeled\nGolden Set"] --> J["Pairwise LLM Judge\n(Forward + Swapped)"]
    J --> M["Compute Cohen's Kappa\n& First-Slot Win Rate"]
    M --> D{"Kappa >= 0.70 and\nSkew <= 15%?"}
    D -->|"No"| W["Withhold CI/CD Gate;\nFix Rubric / Randomize"]
    D -->|"Yes"| C["Authorize CI/CD\nRelease Gate"]
    C --> L["Production Traffic\n(A/B + Stratified)"]
    L -->|"Failure Cohorts"| G
```

---

## 4. Concepts & Technical Deep Dives

### 4.1 Evaluation System Design (`D5.1`)

#### What It Is and Why It Exists
Traditional software unit tests assert exact deterministic outputs. Agentic and generative systems are stochastic and multi-step, so a single run passing tells you very little about production reliability. Evaluation engineering replaces ad-hoc manual spot-checking with structured, repeatable suites that measure both **correctness** and **consistency**.

Anthropic's agent evaluation taxonomy breaks every evaluation into five parts:
- **Task:** A single test case with defined inputs and success criteria.
- **Trial:** One execution attempt of a task (important because non-deterministic models require multiple trials).
- **Transcript:** The complete record of prompts, reasoning, tool calls, and outputs from a trial.
- **Outcome:** The final verifiable state in the environment (e.g., whether the database row was updated, not just whether the model *claimed* it updated it).
- **Grader:** The scoring logic—deterministic code checks, LLM-as-judge rubrics, or human review.

#### Regression Suites vs. Capability Suites
- **Regression Suite:** Tests established invariants and previously fixed production bugs. It should sit near a **100% pass rate**. Any drop blocks release in `CI/CD`.
- **Capability Suite:** Tests harder, frontier behaviors where the current system scores **40%–80%** ("hill-climbing" benchmarks). You use capability suites to guide engineering investment without blocking routine hotfixes.
- **Why separating them matters:** Mixing hard capability tasks into a blocking `CI/CD` gate stalls every deploy; mixing easy regression tasks into capability tracking hides whether a new model actually got smarter.

#### Maintaining Suite Validity Over Time
Three silent decay modes ruin offline evaluation suites:
1. **Contamination:** Engineers tune prompts or few-shot examples directly against golden-set items, or public benchmark items leak into model pretraining data. *Fix:* Maintain a strict **held-out test split** that prompt engineers never inspect during iteration.
2. **Saturation:** Every candidate scores 98%–99% because the suite is too easy or already memorized. A saturated suite has zero signal for comparing `claude-sonnet-5-5` against a new candidate. *Fix:* Periodically retire trivial items into the lightweight regression gate and promote harder failure cases into the capability suite.
3. **Coverage Gaps:** The offline suite tests clean textbook queries while production users submit messy PDFs, multi-turn corrections, or ambiguous tool errors. *Fix:* Continuously sample production failure cohorts (Domain 3 trace analysis / Domain 4 postmortems) and convert them into new golden-set tasks.

#### Retrieval vs. Generation Metrics in `RAG`
Never collapse a `RAG` evaluation into one end-to-end score. If an answer is wrong, you must know whether the **retriever** failed to fetch the right chunk or the **generator** ignored or hallucinated over the fetched chunk:
- **Retrieval stage:** Measure `Recall@K`, `Precision@K`, Mean Reciprocal Rank (`MRR`), and Normalized Discounted Cumulative Gain (`nDCG@K`) using libraries such as `ranx` (`Qrels`, `Run`, `evaluate`).
- **Generation stage:** Measure **faithfulness** (are all claims supported by retrieved context?) and **answer relevancy** using `ragas>=0.4.0` (`ragas.metrics.collections` + `llm_factory` + `await scorer.ascore(...)`, which returns a result object with `.value`).

#### Agentic Consistency: `pass@k` vs. `pass^k`
When an agent runs `k` independent trials on a task:
- **`pass@k`:** Probability that **at least one** of `k` trials succeeds (`1 - (1 - p)^k`). Useful for coding or research exploration where a user or test harness can pick the one working solution.
- **`pass^k`:** Probability that **all `k`** trials succeed (`p^k`). Essential for autonomous production workflows (e.g., customer refunds, compliance checks) where *every* execution must be reliable.
- **Exam rule:** If `pass@5 = 0.96` (`p ≈ 0.47`) but `pass^5 = 0.02` or `0.42`, the agent is **too inconsistent for unattended production**.

---

### 4.2 LLM-as-Judge Engineering (`D5.2`)

#### Why Raw Percent Agreement Fails
Suppose two raters (a human expert and an LLM judge) label 100 responses as `PASS` or `FAIL`, and 90% of responses in the dataset are `PASS`. Even a broken judge that blindly outputs `PASS` for every item achieves **90% raw agreement**. **Cohen's kappa ($\kappa$)** corrects for chance agreement:
$$\kappa = \frac{p_o - p_e}{1 - p_e}$$
where $p_o$ is observed agreement and $p_e$ is expected agreement by chance. A commonly used gating bar in practice (and in `cert_diagnostics.py`) is $\kappa \ge 0.70$ before granting `CI/CD` release-gating authority.

#### Systematic Judge Biases and How to Mitigate Them
1. **Position Bias:** Pairwise judges systematically prefer whichever candidate sits in Slot 1 (or Slot 2). *Mitigation:* Run every comparison in **both forward `(A, B)` and swapped `(B, A)` order** (or randomize slot order across runs). Measure **first-slot win rate** and **position flip rate** (how often the judge picks a different winner when swapped). If first-slot skew exceeds tolerance (e.g., `> 15%` from `50%`), withhold gating authority.
2. **Verbosity Bias:** Judges mistake longer, bulleted, confident-sounding answers for more accurate ones. *Mitigation:* Use explicit **rubric penalties** for padding/unsupported claims and prefer **reference-based** or **atomic-claim** grading over open-ended "which is better?" prompts.
3. **Self-Enhancement Bias:** A judge model rates outputs generated by its own model family higher than outputs from other models. *Mitigation:* Calibrate against **human-labeled** golden sets rather than trusting cross-model scores at face value.

#### Rubric Design & Judge Drift
- **Rubric design:** Replace vague `1–10` Likert scales with **binary** (`PASS`/`FAIL`) or **anchored 3–4 level** rubrics where each score has concrete observable criteria.
- **Judge drift across model versions:** Upgrading the judge model (for example, from `claude-sonnet-4-6` to `claude-sonnet-5-5`) changes calibration even when the candidate application prompt did not change. **Always re-calibrate** the judge against human labels after any judge model or judge prompt change.

---

### 4.3 Online Quality Measurement (`D5.3`)

Offline golden sets cannot predict every user phrasing, seasonal shift, or upstream tool change. Online quality measurement evaluates **live production traffic** without blocking user responses.

#### Sampling & Experimentation
- **Stratified Live-Traffic Sampling:** Pure random sampling under-samples rare failure modes (e.g., `1%` of requests hitting a specific `MCP` tool). Stratify by tenant tier, route/intent, tool path, and error/latency tails so async LLM judges inspect high-risk cohorts.
- **Online A/B Testing:** Split live traffic randomly between baseline (`Control`) and candidate (`Treatment`) with sufficient sample size for statistical power. Guard against **novelty effects** and track both quality metrics and cost/latency guardrails simultaneously.
- **Implicit & Explicit Feedback Loops:** Explicit signals (thumbs up/down, CSAT) have low volume and selection bias; combine them with **implicit signals** (user copy/paste rate, immediate re-query/abandonment, human-edit distance, escalation to live agent).

#### Task-Matched Online Metric Selection
Never use a single generic "helpfulness" judge across all workloads:

| Task Type | Primary Online Quality Metrics | Why Generic Helpfulness Fails |
|---|---|---|
| **Extraction** | Schema validity rate, field-level exact/F1 match, null-rate drift | A polite response with a missing required JSON field still breaks downstream pipelines |
| **Generation** | User edit distance/acceptance rate, rubric adherence, tone/policy compliance | Fluency hides subtle factual or brand-voice violations |
| **Agentic** | End-to-end task completion rate, `tool_error_rate`, turns-to-resolution, human escalation rate | An agent can sound confident while looping on broken tool calls |
| **Retrieval-Grounded** | Citation click/verification rate, unsupported-claim rate, abstention accuracy on missing docs | Fluent prose without verifiable citations creates hallucination liability |

---

## 5. Progressive Worked Examples (Python 3.12+)

### 5.1 Minimal: Judge Calibration & `pass^k` Consistency Check (Python 3.12+)

This self-contained example shows how to:
1. Compute `pass@k` vs. `pass^k` for an agentic workflow.
2. Audit a pairwise LLM judge using `cert_diagnostics.py` (`audit_judge_calibration` and `compute_cohens_kappa`) to detect position bias and block an uncalibrated `CI/CD` gate.

```python
from cert_diagnostics import PairwiseJudgeSample, audit_judge_calibration, compute_cohens_kappa


def pass_at_k(per_trial_success: float, k: int) -> float:
    """Probability that at least 1 of k independent trials succeeds."""
    return 1.0 - (1.0 - per_trial_success) ** k


def pass_pow_k(per_trial_success: float, k: int) -> float:
    """Probability that all k independent trials succeed."""
    return per_trial_success ** k


# 1. Consistency check: p=0.84 looks strong on pass@5, but weak on pass^5
p = 0.84
print(f"pass@5={pass_at_k(p, 5):.3f}, pass^5={pass_pow_k(p, 5):.3f}")

# 2. Pairwise judge calibration check (forward A/B and swapped B/A)
samples = [
    PairwiseJudgeSample("item-1", human_winner="B", judge_forward_winner="A", judge_swapped_winner="B"),
    PairwiseJudgeSample("item-2", human_winner="B", judge_forward_winner="A", judge_swapped_winner="B"),
    PairwiseJudgeSample("item-3", human_winner="A", judge_forward_winner="A", judge_swapped_winner="B"),
    PairwiseJudgeSample("item-4", human_winner="B", judge_forward_winner="A", judge_swapped_winner="B"),
]

report = audit_judge_calibration(samples)
print("Gate authorized:", report.gate_authorized)
print("Cohen's kappa:", round(report.cohens_kappa, 2), "Slot-1 win rate:", report.first_slot_win_rate)
for finding in report.findings:
    print("Finding:", finding)
```

**Why this works & edge cases:**
- In `samples`, the judge picked Slot 1 (`"A"` in forward order, `"B"` in swapped order) on `item-3`, revealing position sensitivity. On small samples (`n < 30`), confidence intervals on $\kappa$ are wide; in production, calibrate on at least `100–200` stratified human-labeled pairs and reject any judge with `gate_authorized=False`.
- Notice that `pass^5 = 0.84^5 = 0.418`: even an 84% single-trial agent fails **nearly 60% of 5-step workflows**.

---

### 5.2 Production: `ragas>=0.4.0` Faithfulness Scoring (`ragas.metrics.collections` + `llm_factory`)

In `ragas>=0.4.0`, legacy top-level metric singletons are replaced by `ragas.metrics.collections` classes instantiated with `llm_factory` and invoked asynchronously with `await scorer.ascore(...)`, returning a metric result with `.value`.

```python
import asyncio
import os
from anthropic import AsyncAnthropic
from ragas.llms import llm_factory
from ragas.metrics.collections import Faithfulness


async def score_rag_faithfulness(
    question: str,
    answer: str,
    retrieved_contexts: list[str],
) -> float:
    """Evaluate whether a generated answer is grounded in retrieved chunks."""
    # Requires ANTHROPIC_API_KEY in the environment (or workload identity token).
    client = AsyncAnthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    evaluator_llm = llm_factory(
        model="claude-sonnet-5-5",
        provider="anthropic",
        client=client,
    )
    scorer = Faithfulness(llm=evaluator_llm)
    result = await scorer.ascore(
        user_input=question,
        response=answer,
        retrieved_contexts=retrieved_contexts,
    )
    return float(result.value)


# Example usage inside an async CI/CD evaluation runner:
# score = asyncio.run(score_rag_faithfulness(
#     question="What is the cache read multiplier for Sonnet 5.5?",
#     answer="Sonnet 5.5 cache reads cost 0.05x the base input token price.",
#     retrieved_contexts=["Claude Sonnet 5.5 prompt cache reads are billed at 0.05x input rate."],
# ))
```

**Why this works & edge cases:**
- `Faithfulness` decomposes the response into atomic claims and checks each claim against `retrieved_contexts`. It isolates **generation hallucination** from **retriever miss**: if `Recall@5` is `0.95` but `Faithfulness` drops to `0.62`, your prompt or model is inventing unsupported facts.
- Always pin the evaluator `model` (`claude-sonnet-5-5`) in your evaluation config so a silent judge model upgrade does not shift CI/CD pass rates.

---

### 5.3 Production: Task-Matched Online Sampling & A/B Gate

```python
from dataclasses import dataclass
from typing import Literal
import hashlib

TaskType = Literal["extraction", "generation", "agentic", "retrieval_grounded"]


@dataclass(frozen=True)
class LiveTraceEvent:
    trace_id: str
    task_type: TaskType
    variant: Literal["control", "treatment"]
    schema_valid: bool | None = None
    tool_error_rate: float | None = None
    unsupported_claim_rate: float | None = None
    user_edit_ratio: float | None = None


def should_sample_for_online_judge(trace_id: str, task_type: TaskType, is_error: bool) -> bool:
    """Stratified deterministic sampler: 100% of errors, higher rate for high-risk agentic paths."""
    if is_error:
        return True
    rates = {
        "extraction": 0.05,
        "generation": 0.05,
        "retrieval_grounded": 0.15,
        "agentic": 0.25,
    }
    bucket = int(hashlib.sha256(trace_id.encode()).hexdigest()[:8], 16) / 0xFFFFFFFF
    return bucket < rates[task_type]


def evaluate_online_event(event: LiveTraceEvent) -> tuple[bool, str]:
    """Select and check the task-matched online quality metric."""
    if event.task_type == "extraction":
        ok = bool(event.schema_valid)
        return ok, f"extraction.schema_valid={ok}"
    if event.task_type == "agentic":
        err = event.tool_error_rate if event.tool_error_rate is not None else 1.0
        ok = err <= 0.05
        return ok, f"agentic.tool_error_rate={err:.3f}"
    if event.task_type == "retrieval_grounded":
        halluc = event.unsupported_claim_rate if event.unsupported_claim_rate is not None else 1.0
        ok = halluc <= 0.02
        return ok, f"rag.unsupported_claim_rate={halluc:.3f}"
    edit = event.user_edit_ratio if event.user_edit_ratio is not None else 1.0
    ok = edit <= 0.20
    return ok, f"generation.user_edit_ratio={edit:.3f}"
```

**Why this works & edge cases:**
- Hashing `trace_id` makes sampling deterministic and reproducible across retries, while `is_error=True` ensures `100%` of failed interactions enter the error-cohort audit queue.
- Each `task_type` enforces its own primary signal rather than a generic helpfulness score.

---

## 6. Decision Frameworks & Constraint-Flip Scenarios

### Constraint Flip 1: Judge Model Version Upgrade
- **Initial state:** Your `CI/CD` LLM-as-judge (`claude-sonnet-4-6`) has `kappa = 0.78` against human labels and gates all prompt deploys.
- **Flip:** Platform team upgrades the judge endpoint to `claude-sonnet-5-5` without changing your application prompt; pass rates jump from `86%` to `95%` overnight.
- **Correct decision:** **Freeze automated gating and re-calibrate** the new judge against the held-out human-labeled golden set. Judge drift across model versions changes score calibration even when application quality is flat.

### Constraint Flip 2: High `pass@5` vs. Low `pass^5`
- **Initial state:** An internal coding helper achieves `pass@5 = 0.96` on developer tasks where a human picks the best of 5 candidates.
- **Flip:** Product asks to deploy the exact same agent **unattended** to auto-approve customer billing adjustments (`k = 5` sequential steps).
- **Correct decision:** **Block unattended rollout.** Measure `pass^5`; if `pass^5` is `0.42`, more than half of unattended runs will fail. Convert deterministic steps into code workflows and add `HITL` approval gates.

### Constraint Flip 3: Saturated 99% Golden Set
- **Initial state:** Your 150-item golden set was built 9 months ago and now scores `99.3%` across every prompt revision.
- **Flip:** Customer support escalations for hallucinated policy exceptions double in production.
- **Correct decision:** Your golden set is **saturated** (and likely contaminated by prompt tuning). Keep the 150-item set as a fast **regression gate**, build a fresh **held-out capability suite** from recent production failure cohorts, and block direct prompt tuning against the held-out split.

---

## 7. Failure Modes & Troubleshooting

| Symptom | Likely causes | Evidence to inspect | Correct diagnosis | Recommended fix | Exam trap |
|---|---|---|---|---|---|
| `CI/CD` judge approves broken prompts; users complain of regressions | Position bias, uncalibrated rubric, or low $\kappa$ | Forward `(A, B)` vs. swapped `(B, A)` win rates; $\kappa$ on human set | Uncalibrated judge with high slot-1 skew or chance-level agreement | Swap pairs `(A, B)` & `(B, A)`, anchor rubric, withhold gating until $\kappa \ge 0.70$ | Increasing judge `max_tokens` or temperature instead of calibrating against human labels |
| Golden set scores `99%` while production CSAT drops | Suite saturation, prompt overfitting/contamination, or coverage gap | Age of golden items; overlap with few-shot examples; prod failure cohorts | Eval suite no longer reflects production difficulty or distribution | Separate regression vs. capability suites; ingest prod failures into held-out set | Lowering the pass threshold or removing failing production cohorts as "outliers" |
| End-to-end `RAG` score drops from `0.85` to `0.60` after chunking change | Retriever miss (`Recall@K` drop) or generator ignoring context | `ranx` `Recall@K`/`nDCG@K` vs. `ragas` `Faithfulness` | Stage-isolated failure (e.g., retriever missing key chunks vs. hallucination) | Score retrieval and generation independently before tuning prompts or embeddings | Rewriting the system prompt when `Recall@K` actually dropped |
| Agent passes `pass@5 = 0.95` in evals but fails half of live runs | High per-step variance (`pass^k` collapse) | Single-trial success rate $p$ and `pass^k = p^k` across $k$ trials | Workflow requires `all-k` consistency (`pass^k`), not `any-1` (`pass@k`) | Stabilize tool schemas, reduce stochastic steps to code, gate on `pass^k` | Reporting `pass@5` to justify an unattended autonomous rollout |
| Online `A/B` test shows `2%` higher thumbs-up, but extraction pipeline errors spike | Generic helpfulness metric masks structured-output or tool failures | Schema validation logs, `tool_error_rate`, task-stratified cohorts | Wrong online metric matched to an extraction/agentic workload | Track schema validity & field `F1` for extraction; `tool_error_rate` for agents | Using one universal "helpfulness" LLM judge for every production endpoint |

---

## 8. What Candidates Commonly Confuse

| Concept A | Concept B | Difference | How to identify in a scenario | Memory aid |
|---|---|---|---|---|
| **Regression Suite** | **Capability Suite** | Regression blocks `CI/CD` (~100% pass); capability tracks frontier progress (40%–80%) | Scenario asks whether a hard 55% benchmark should block routine hotfixes | **Regression = Guardrail; Capability = Compass** |
| **`pass@k`** | **`pass^k`** | `pass@k` = at least 1 of `k` succeeds; `pass^k` = all `k` trials succeed | Scenario contrasts exploration/coding vs. unattended production reliability | **`@` = At least one; `^` = Power (all `k`)** |
| **Raw Percent Agreement** | **Cohen's Kappa ($\kappa$)** | Raw agreement ignores chance agreement on imbalanced labels; $\kappa$ corrects for it | Scenario shows `90%` agreement on a `90% PASS` dataset | **Kappa kills the "always say PASS" cheat** |
| **Position Bias** | **Judge Drift** | Position bias = slot-order preference on one judge; drift = score shift across judge model versions | Swap `(A, B)`/`(B, A)` -> position bias; upgrade `sonnet-4-6` -> `sonnet-5-5` -> drift | **Order = Position; Version = Drift** |
| **Contamination** | **Saturation** | Contamination = tuning on or leaking test items; saturation = suite is too easy (~99%) to differentiate models | Engineers inspecting failed golden items to write few-shot fixes = contamination | **Contamination = Cheating; Saturation = Outgrown** |

---

## 9. Active Recall, Flashcards & Teach-Back Prompts

### Knowledge Check Questions
1. **Q1:** Your team's pairwise LLM judge agrees with human raters `88%` of the time on a dataset that is `88%` `PASS`. Should you grant it `CI/CD` release-gating authority? Why or why not?
2. **Q2:** A `RAG` application's user satisfaction drops after a PDF chunker update. Which two separate metrics isolate whether the chunker broke retrieval or the prompt broke generation?
3. **Q3:** You upgrade your LLM judge from `claude-sonnet-4-6` to `claude-sonnet-5-5` without touching your product code. What is your mandatory next step before trusting `CI/CD` pass rates?
4. **Q4:** An autonomous billing agent has `pass@5 = 0.94` and `pass^5 = 0.37`. Can you ship it unattended?

### Flashcards
- **Card 1:** *Front:* What is the `ragas>=0.4.0` pattern for async faithfulness scoring? *Back:* Import from `ragas.metrics.collections`, wrap the client with `llm_factory(...)`, and call `await scorer.ascore(...)` -> `.value`.
- **Card 2:** *Front:* How do you detect and neutralize pairwise position bias? *Back:* Evaluate every pair in both `(A, B)` and `(B, A)` order; compute first-slot win rate and flip rate; withhold gating authority if skew exceeds tolerance.
- **Card 3:** *Front:* Which online metrics match an **agentic** vs. **extraction** workload? *Back:* Agentic -> task completion rate, `tool_error_rate`, turns-to-resolution; Extraction -> schema validity rate, field-level `F1`.

### Teach-Back Prompt
Explain to a staff engineer in 3 sentences why a `99%` golden-set pass rate is often a warning sign rather than proof of high production quality.

---

### Active Recall Answer Key
1. **A1:** **No.** When `88%` of labels are `PASS`, a trivial judge that always outputs `PASS` gets `88%` raw agreement ($\kappa = 0.0$). Compute **Cohen's kappa** and check forward/swapped `(A, B)`/`(B, A)` position skew before granting gating authority.
2. **A2:** Measure **retrieval** with `Recall@K` / `nDCG@K` (e.g., via `ranx`) and **generation grounding** with `ragas` `Faithfulness` (unsupported-claim rate).
3. **A3:** **Re-calibrate the judge** against your human-labeled golden set. Upgrading a judge model introduces **judge drift** across versions.
4. **A4:** **No.** Unattended production workflows require `pass^k` reliability (`all k` succeed), not `pass@k` (`at least 1` succeeds).

---

## 10. Mastery Checklist & Remediation

- [ ] Can design separate **regression** and **capability** suites and prevent saturation, contamination, and coverage gaps -> *Review [§4.1](#41-evaluation-system-design-d51)*.
- [ ] Can isolate `RAG` retrieval (`Recall@K`/`nDCG@K`) from generation (`ragas>=0.4.0` `Faithfulness`) -> *Review [§4.1](#41-evaluation-system-design-d51) & [§5.2](#52-production-ragas040-faithfulness-scoring-ragasmetricscollections--llm_factory)*.
- [ ] Can compute **Cohen's kappa**, detect `(A, B)`/`(B, A)` position bias, and withhold `CI/CD` gating authority until calibrated -> *Review [§4.2](#42-llm-as-judge-engineering-d52) & [§5.1](#51-minimal-judge-calibration--cohens-kappa-python-312)*.
- [ ] Know when to gate on **`pass^k`** instead of **`pass@k`**, and why judge model upgrades require re-calibration -> *Review [§4.1](#41-evaluation-system-design-d51) & [§6](#6-decision-frameworks--constraint-flip-scenarios)*.
- [ ] Can design stratified online sampling, A/B tests, and task-matched metrics across extraction, generation, agentic, and retrieval-grounded workloads -> *Review [§4.3](#43-online-quality-measurement-d53) & [§5.3](#53-task-matched-online-sampling--ab-gate)*.

---

## 11. Sources & Version Notes

*Verified against official sources on `2026-12-01`.*

| Claim / API / Policy | Evidence Label | Source |
|---|---|---|
| `CCDV-P` Domain 5 weight (`12%`) and 3 named skills (`v1.0`) | **Official requirement** | [CCDV-P Exam Guide PDF](../../official-guides/Claude_Certified_Developer-Professional_Exam_Guide.pdf) (`SRC-024`) |
| Agent evaluation taxonomy (`Task`/`Trial`/`Transcript`/`Outcome`/`Grader`), capability vs. regression evals | **Officially documented behavior** | [Anthropic: Demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) (`SRC-022`) |
| `pass^k` vs. `pass@k` ($\tau$-bench) and LLM judge position/verbosity/self-enhancement biases (MT-Bench) | **Officially documented behavior** / **Research standard** | [MT-Bench (`arXiv:2306.05685`)](https://arxiv.org/abs/2306.05685) (`SRC-053`) |
| `ragas>=0.4.0` (`ragas.metrics.collections`, `llm_factory`, `await scorer.ascore(...)` -> `.value`) and `ranx` IR metrics | **Officially documented behavior** | [Ragas Documentation](https://docs.ragas.io/) (`SRC-045`) |
| Cohen's kappa gate (`>= 0.70`) and slot-1 skew tolerance (`<= 15%`) | **Engineering best practice** | [`cert_diagnostics.py`](../cert_diagnostics.py) |
