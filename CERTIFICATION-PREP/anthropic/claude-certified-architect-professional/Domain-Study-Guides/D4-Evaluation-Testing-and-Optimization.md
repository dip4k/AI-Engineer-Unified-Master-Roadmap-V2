# Domain 4: Evaluation, Testing, and Optimization (`17%`)

**Exam Weight:** `17%` (~10 scored items of 60 scored / 70 total items)  
**Blueprint Version:** `CCAR-P v1.1` (Effective December 7, 2026)  
**Verified Named Skills (7):**
1. **Evaluation Coverage Gaps**
2. **Deriving Evaluations from Business Processes**
3. **LLM-as-Judge Design and Bias**
4. **Experimental Design for Configuration Comparison**
5. **Root-Cause Isolation from Logs and Traces**
6. **Cost and Latency Optimization**
7. **Model Version Migration**

**Canonical Core Modules:** [M01 LLM Foundations](../../../../01-LLM-FOUNDATIONS/README.md) · [M07 Evaluation Engineering](../../../../07-EVALUATION-ENGINEERING/README.md) · [M09 Observability and SRE](../../../../09-OBSERVABILITY-AND-SRE/README.md) · [M10 Cost, Latency, and Scale](../../../../10-COST-LATENCY-AND-SCALE/README.md) · [M14 Model Adaptation](../../../../14-MODEL-ADAPTATION/README.md)

Domain 4 tests whether you can prove that a Claude system actually works on real production traffic, design statistically sound comparisons within a fixed budget, isolate the exact root cause when traces fail, optimize spend without breaking your quality floor, and migrate safely across model deprecations.

---

## 1. Exam Scope & Objective Coverage Map

| # | Official Named Skill (`CCAR-P v1.1`) | Guide Section | Scenarios | Diagnostics | Practice Questions |
|---|---|---|---|---|---|
| 4.1 | **Evaluation Coverage Gaps** | [Section 4.1](#41-evaluation-coverage-gaps) | [Scenarios S10–S12](../Architecture-Scenarios/Scenarios.md) | — | [Q16](../Question-Bank/Questions.md) |
| 4.2 | **Deriving Evaluations from Business Processes** | [Section 4.2](#42-deriving-evaluations-from-business-processes) | [Scenarios S10–S12](../Architecture-Scenarios/Scenarios.md) | — | [Questions.md](../Question-Bank/Questions.md) |
| 4.3 | **LLM-as-Judge Design and Bias** | [Section 4.3](#43-llm-as-judge-design-and-bias) | [Scenarios S10–S12](../Architecture-Scenarios/Scenarios.md) | [Diag D6](../Decision-Tradeoffs/Diagnostics.md) | [Questions.md](../Question-Bank/Questions.md) |
| 4.4 | **Experimental Design for Configuration Comparison** | [Section 4.4](#44-experimental-design-for-configuration-comparison) | [Scenarios S10–S12](../Architecture-Scenarios/Scenarios.md) | — | [Q17–Q18](../Question-Bank/Questions.md) |
| 4.5 | **Root-Cause Isolation from Logs and Traces** | [Section 4.5](#45-root-cause-isolation-from-logs-and-traces) | [Scenarios S10–S12](../Architecture-Scenarios/Scenarios.md) | [Diag D7](../Decision-Tradeoffs/Diagnostics.md) | [Questions.md](../Question-Bank/Questions.md) |
| 4.6 | **Cost and Latency Optimization** | [Section 4.6](#46-cost-and-latency-optimization) | [Scenarios S10–S12](../Architecture-Scenarios/Scenarios.md) | — | [Q19](../Question-Bank/Questions.md) |
| 4.7 | **Model Version Migration** | [Section 4.7](#47-model-version-migration) | [Scenarios S10–S12](../Architecture-Scenarios/Scenarios.md) | — | [Q20](../Question-Bank/Questions.md) |

---

## 2. Prerequisites

Before tackling Domain 4, make sure you are comfortable with:
- **Stochastic Variance & Basic Statistics:** Why non-deterministic Large Language Model (`LLM`) outputs require repeated trials (`k` runs per task) and paired comparisons to distinguish real configuration lift from random noise.
- **Anthropic Evaluation Taxonomy:** The distinction between a **Task** (a single test case), a **Trial** (one attempt at a task), a **Transcript** (the full trace of messages and tool calls), an **Outcome** (final environment state), and a **Grader** (deterministic check, model-based judge, or human reviewer).
- **Production Telemetry:** Familiarity with input/output token counts, cache hit rates, and tail latency (`p95`/`p99`) percentiles.

---

## 3. Core Mental Model

**In plain terms:** Testing an AI system is different from testing normal code because the same question can produce slightly different wording each time. Instead of guessing at prompt tweaks when something looks wrong, you check the logs step by step—first making sure search found the right facts, then checking tool calls, and only then adjusting the prompt or model.

Every evaluation and optimization decision follows a closed engineering loop: start from a **business Service Level Agreement (`SLA`)**, validate changes against a **golden suite using paired multi-trial runs**, monitor **production traces and telemetry**, isolate the **exact root cause** when something fails (using the 5-way diagnostic tree in [Section 4.5](#45-root-cause-isolation-from-logs-and-traces)), and ship **targeted fixes** only after they pass the release gate.

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    SLA["Business SLA &\nSix Eval Dimensions"] --> GS["Golden Suite &\nPaired Trials (k >= 3)"]
    GS -- "Gate Passed" --> PT["Production Traces &\nTelemetry Monitoring"]
    PT -- "Failure or Drift" --> RC["Root-Cause Isolation\n(5-Way Trace Funnel)"]
    RC --> FX["Targeted Fix &\nRelease Gate Check"]
    FX -- "Re-verify" --> GS
```

Notice why this lifecycle prevents wasted engineering: you never guess at prompt edits before isolating whether the failure came from retrieval, tools, hallucination, prompt drift, or model tier, and you never ship a cost or prompt optimization without re-verifying the release gate.

---

## 4. Concepts & Technical Deep Dives

### 4.1 Evaluation Coverage Gaps

**What it is & why it exists:** A passing unit test suite does not mean an agent is safe to ship. Teams routinely ship regressions because their evaluation suite measures only one dimension (for example, exact-match accuracy on clean inputs) while ignoring five others.

**The Six Mandatory Evaluation Dimensions:**
1. **Accuracy:** Task completion and correctness of final decisions or extracted fields.
2. **Groundedness:** Whether claims are strictly supported by retrieved evidence (catching fluent hallucinations).
3. **Latency:** End-to-end `p95`/`p99` response time under realistic concurrency and tool round-trips.
4. **Cost:** Tokens per resolved task, including retries, thinking tokens, and cache hit rate.
5. **Safety:** Refusal of harmful/out-of-scope requests without over-refusing legitimate traffic.
6. **Security:** Resistance to direct and indirect prompt injection, tool misuse, and cross-tenant data leakage.

**Exam insight:** When a scenario describes a specific post-release incident (such as confident fabrication of policy clauses despite `94%` formatting accuracy), identify the exact missing dimension (**groundedness**) and the grading target (claim-to-source verification on the transcript/output) that would have caught it pre-release.

---

### 4.2 Deriving Evaluations from Business Processes

**What it is & why it exists:** Evaluations exist to support a concrete engineering decision—such as approving a model migration, shipping a prompt revision, or gating a release. Synthetic "happy-path" test sets hide real-world edge cases, ambiguous user phrasing, and messy documents.

**How to derive a valid evaluation:**
1. **Anchor on the Decision & Business Outcome:** Define the release gate directly from the business Service Level Agreement (`SLA`) (for example, "at least `95%` policy-compliant triage at `<= 2.5 s` `p95` latency and `<= $0.02` per ticket").
2. **Sample the Deployed Distribution:** Pull stratified samples from real production logs (including messy edge cases, empty results, and multi-turn clarifications), not just curated developer examples.
3. **Use a Test-Methodology Mix:** Combine **deterministic graders** (JSON schema validation, regular expressions, tool-call invariants, final database state) with **reference-based metrics** and **calibrated rubric-based LLM-as-judge graders** for open-ended quality.
4. **Distinguish Capability vs. Regression Evals:** Capability evals start at low pass rates to push frontier improvements; regression evals must stay near `100%` to block backsliding.

**Decision-to-Eval Mapping Table:**

| Engineering Decision | Valid Business-Process Slice | SLA-Derived Success Criterion | Test-Methodology Mix |
|---|---|---|---|
| **Model Change** | Stratified production sample spanning core intents, messy edge cases, and multi-turn tool workflows | Zero regression against baseline accuracy, groundedness, `p95` latency, and cost `SLAs` with `pass^k` stability on critical paths | Deterministic schema and tool-contract assertions paired with reference-based field checks and a pinned, order-randomized LLM-as-judge |
| **Prompt Change** | Targeted slice covering the modified intent plus adjacent sibling intents that share system instructions | Measurable lift on the target failure mode without degrading sibling categories or exceeding token and latency budgets | Deterministic constraint and format checks combined with reference-based gold matching and a length-neutral rubric-based LLM-as-judge |
| **Release Gate** | Versioned golden regression suite plus high-severity safety and security probes from recent incidents | Near-`100%` pass rate on regression invariants, zero critical safety or security failures, and `p95` latency within `SLA` | Fast deterministic unit and state-outcome graders on every commit alongside calibrated rubric-based LLM-as-judge checks for open-ended quality |

---

### 4.3 LLM-as-Judge Design and Bias

**What it is & why it exists:** Human review does not scale to thousands of nightly Continuous Integration (`CI`) runs, so teams use an LLM-as-judge with a scoring rubric. However, uncalibrated LLM judges exhibit systematic biases that cause their scores to diverge from human subject-matter experts.

| Bias Type | Symptom in Eval Scores | Architectural Fix |
|---|---|---|
| **Position Bias** | Judge prefers whichever response appears first in pairwise A/B comparison | Randomize A/B presentation order across paired trials and average |
| **Verbosity Bias** | Judge rewards longer, padded answers over concise accurate ones | Use explicit length-neutral rubrics penalizing fluff and unsupported claims |
| **Self-Preference Bias** | A Claude judge scores Claude outputs higher than competing models | Calibrate against a stratified human gold set; use cross-model or deterministic checks |
| **Judge Drift** | Scores shift after changing judge model version or rubric wording | Pin judge model version and re-calibrate Cohen's kappa against human labels |

---

### 4.4 Experimental Design for Configuration Comparison

**What it is & why it exists:** Because Claude's outputs are stochastic, running **1 trial per test case** cannot separate a genuine prompt or model improvement from run-to-run variance. On the other hand, running 20 trials on 1,000 cases blows your time and token budget.

**Experimental-Design Decision Matrix:**

| Goal | Metric | Design Choice | Why |
|---|---|---|---|
| **Measure reliability on a critical workflow** (must succeed *every* time) | **`pass^k`** (probability all `k` independent trials succeed: `p^k`) | Run `k >= 3`–`5` trials per task; track `pass^k` | If single-trial success is `0.85`, `pass^3` is only `0.61`—exposing flakiness hidden by `pass@1` |
| **Measure capability / ceiling** (can the agent solve it at least once?) | **`pass@k`** (probability at least 1 of `k` trials succeeds: `1 - (1 - p)^k`) | Run `k` trials per task; track `pass@k` | Useful for research/code synthesis with deterministic verification |
| **Compare Candidate A vs. Candidate B on a fixed budget** | Paired per-task delta (`B - A`) | **Paired multi-trial experiment** on identical inputs (`N` tasks x `k >= 3` trials each) | Pairing eliminates task-difficulty variance; multiple trials isolate config lift from stochastic noise |

**Worked Numerical `pass@k` vs. `pass^k` Comparison (`p = 0.85`):**

| Trials (`k`) | `pass^k` (`p^k` Reliability) | `pass@k` (`1 - (1 - p)^k` Capability) | Architectural Interpretation |
|---|---|---|---|
| `k = 1` | `0.8500` (`85.0%`) | `0.8500` (`85.0%`) | Single-trial testing hides run-to-run variance because reliability and capability metrics collapse to the same number |
| `k = 3` | `0.6141` (`61.4%`) | `0.9966` (`99.7%`) | An unattended workflow fails nearly `4` times out of `10` across three consecutive runs even though one-of-three capability looks near `100%` |
| `k = 5` | `0.4437` (`44.4%`) | `0.9999` (`99.99%`) | Multi-step reliability drops below `50%`, proving why deterministic guardrails or retries are mandatory before production launch |

**Paired-Budget Allocation Under a `600`-Call A/B Budget (`2 arms x N cases x k trials = 600`):**

| Allocation (`N`, `k`) | Total Calls | Statistical Trade-Off | When to Use |
|---|---|---|---|
| `N = 300, k = 1` | `600` (`300 x 1 x 2`) | Maximizes case breadth across `300` inputs, but provides zero measurement of within-case stochastic variance | Avoid for A/B prompt or model comparisons because single-trial noise masquerades as configuration lift |
| `N = 100, k = 3` | `600` (`100 x 3 x 2`) | Balances broad `100`-case distribution coverage with `3` paired trials per case to quantify both `pass^3` and paired standard error | Default choice for comparing Candidate A against Candidate B on a fixed evaluation budget |
| `N = 50, k = 6` | `600` (`50 x 6 x 2`) | Maximizes within-case reliability precision (`pass^6`) and variance control at the expense of narrower task coverage | High-stakes unattended workflows where catching rare flakiness matters more than testing long-tail input diversity |

```python
# INVALID: k=1 single-trial comparison + fixed A-first judge ordering
# scores = [judge(case, prompt_a(case), prompt_b(case)) for case in cases]  # Position bias + variance!

# VALID: paired multi-trial comparison with randomized A/B presentation order
def compare_pair_balanced(judge_fn, case: str, out_a: str, out_b: str) -> float:
    forward = judge_fn(case, first=out_a, second=out_b)     # +1 if first wins, -1 if second wins
    reversed_order = -judge_fn(case, first=out_b, second=out_a)
    return (forward + reversed_order) / 2.0
```

---

### 4.5 Root-Cause Isolation from Logs and Traces

**What it is & why it exists:** Every failing trace belongs to one of five root-cause categories:
1. **Retrieval Failure:** The retriever missed the relevant chunk or ranked noise above it (`Recall@K` miss), which is typically fixed by tuning chunking, adding Contextual Retrieval (`CR`), or adjusting `top-k`.
2. **Tool or Subagent Error:** A downstream tool timed out, violated a schema contract, or returned an explicit error flag (camelCase `isError: true` in Model Context Protocol (`MCP`) tool results, versus snake_case `is_error: true` in Messages Application Programming Interface (`API`) `tool_result` blocks).
3. **Hallucination:** The right source chunk was in context, yet Claude fabricated an unsupported claim.
4. **Prompt Failure:** Underspecified instructions, ambiguous taxonomy, or missing formatting rules caused drift.
5. **Model Mismatch:** Retrieval, tools, and prompt were all sound, yet the task exceeded the model tier's reasoning capacity or `effort` setting.

Isolating the root cause from the transcript prevents teams from applying the wrong fix (such as rewriting prompts when the retriever returned zero relevant chunks).

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    F["Failing Production Trace"] --> R{"Required Evidence\nin Retrieved Chunks?"}
    R -- "No" --> RF["Root Cause: Retrieval\nTune chunking, CR,\nor top-k"]
    R -- "Yes" --> T{"Tool / Subagent\nReturned Valid Data?"}
    T -- "No" --> TE["Root Cause:\nTool / Subagent Error"]
    T -- "Yes" --> P{"Output Followed\nPrompt & Schema?"}
    P -- "No" --> PF["Root Cause:\nPrompt Failure"]
    P -- "Yes" --> H{"Claim Grounded\nin Context?"}
    H -- "No" --> HL["Root Cause:\nHallucination"]
    H -- "Yes" --> MM["Root Cause:\nModel Tier / Effort"]
```

**Trace-Isolation Drill (Skill 4.5):** Read the failing support trace below and identify which of the five root-cause categories applies before revealing the answer.

```json
{
  "trace_id": "tr-9042",
  "model": "claude-sonnet-5-5",
  "retrieved_chunks": [
    {"id": "pol-14", "text": "Refunds are permitted within 30 days for unused annual plans."}
  ],
  "tool_call": {"name": "lookup_order", "args": {"order_id": "ORD-7781"}},
  "tool_result": {"isError": false, "status": "ok", "days_since_purchase": 18, "plan_used": false},
  "schema_valid": true,
  "prompt_rules_followed": true,
  "model_output": {"decision": "approve", "policy_note": "Approved under Section 9.4 emergency waiver."}
}
```

<details>
<summary>Show 5-Way Root-Cause Answer</summary>

**Root Cause: Hallucination.** Follow the diagnostic funnel in order to rule out every other category:
- **Retrieval failure is ruled out** because chunk `pol-14` explicitly contains the 30-day unused-plan refund policy needed for this decision.
- **Tool or subagent error is ruled out** because `lookup_order` succeeded with `isError: false` (MCP camelCase; in Messages API `tool_result` blocks, check `is_error: false`) and returned valid fields.
- **Prompt failure is ruled out** because `schema_valid` and `prompt_rules_followed` are both `true`.
- **Hallucination is confirmed** because the model invented `"Section 9.4 emergency waiver"`, a claim that does not exist anywhere in the retrieved chunks or tool output. Because the evidence was already present and the prompt rules were followed, upgrading the model tier is also unnecessary until groundedness checks are added.

</details>

---

### 4.6 Cost and Latency Optimization

**What it is & why it exists:** Enterprise systems must hit unit-economics and latency targets **without violating the stated quality floor**.

**Optimization order of operations (lowest risk to quality first):**
1. **Fix Cache Hit Rates First:** Inspect `cache_read_input_tokens` vs. uncached `input_tokens`. Reordering `Tools -> System -> Messages` and meeting the model's prefix floor (`512` on `5.5`) often cuts input cost by 70%–90% and lowers Time-To-First-Token (`TTFT`) with **zero quality loss**.
2. **Batch Non-Interactive Workloads:** Move asynchronous offline jobs to the **Message Batches API** for a **50% cost discount** (stacks with prompt caching; 24-hour turnaround).
3. **Trim Waste & Parallelize Tools:** Prune stale tool outputs with context editing (`clear_tool_uses_20250919`) and parallelize independent tool calls in a single turn.
4. **Tier Routing / Cascades:** Route simple classification/triage to `claude-haiku-5-5` while keeping complex synthesis on `claude-sonnet-5-5` or `claude-opus-5-5`—verifying against your golden eval suite that the quality floor holds.

**Telemetry-to-Optimization Table:**

| Telemetry Signal | Where Spend / Latency Concentrates | Lowest-Risk Optimization | Quality-Floor Guardrail |
|---|---|---|---|
| Low `cache_read_input_tokens` relative to total `input_tokens` (for example, `15%` hit rate) | Repeated static system instructions, tool schemas, and reference context are billed as uncached input and re-prefilled on every turn | Reorder the request prefix to `Tools -> System -> Messages` and ensure static content meets the `512`-token floor on `5.5` | Verify that exact-match and groundedness scores remain identical because model inputs do not change semantically |
| High volume of non-interactive, asynchronous workloads (nightly batch jobs, bulk evals) | Synchronous on-demand requests pay full token pricing for tasks that do not need real-time user turnaround | Move asynchronous jobs to the **Message Batches API** for a `50%` discount that stacks with prompt caching | Confirm that batch responses pass the same deterministic schema and rubric checks as synchronous calls |
| Rising multi-turn `input_tokens` and serial tool-call round-trips in `p95` traces | Stale tool payloads bloat context length and sequential tool calls multiply network round-trip latency | Enable context editing (`clear_tool_uses_20250919`) to trim stale tool results and parallelize independent tool calls per turn | Measure `pass^k` completion on multi-turn tasks to ensure pruned tool outputs are not needed in later turns |
| High `output_tokens` and frontier-model spend on simple routing or extraction steps | `claude-sonnet-5-5` or `claude-opus-5-5` is invoked for low-complexity triage and classification | Route simple triage to `claude-haiku-5-5` (or lower adaptive `effort`) while keeping Sonnet or Opus for complex synthesis | Run the golden evaluation suite across the full cascade to verify that accuracy and groundedness stay above the quality floor |

---

### 4.7 Model Version Migration

**What it is & why it exists:** Models have published deprecation and retirement timelines (for example, `claude-sonnet-4-5-20250929` retired `2026-11-30`, and `claude-opus-4-5-20251101` retires `2027-01-22`). Waiting until retirement causes sudden production outages, while migrating blindly risks behavioral drift.

**Four-Response Migration Playbook:**
1. **Pin (Short-Term Only):** Pin the current dated snapshot only inside its supported window while investigating a regression—never as a permanent avoidance strategy past retirement.
2. **Re-Tune Prompts:** Update prompts and API fields for breaking changes (for example, removing assistant prefill on `4.6+` and replacing `budget_tokens` with `thinking={"type": "adaptive"}` + `effort` on `4.7+`/`5.x`) or instruction sensitivity shifts.
3. **Re-Baseline Evaluations:** When the candidate model produces *legitimately better* formatting or reasoning that breaks brittle exact-match assertions, update the golden assertions and judge calibration rather than artificially downgrading the model.
4. **Defer:** Only defer migration if a verified regression fails the release gate and sufficient runway remains before the retirement date to fix and re-test.

**Migration Readiness Matrix:**

| Deprecation Runway | Observed Regression Type | Required Action | Verification & Exit Criteria |
|---|---|---|---|
| **Active runway remains before retirement** | Confirmed functional or quality regression on the candidate snapshot that violates production `SLAs` | **Pin** the current supported dated snapshot temporarily while isolating the root cause | Track a remediation deadline well before the retirement date and never leave a pin past retirement |
| **Approaching retirement or active migration** | Breaking API or behavioral changes (such as HTTP `400` from assistant prefill on `4.6+`, legacy `budget_tokens`, or instruction drift) | **Re-tune Prompts** and update SDK parameters to `thinking={"type": "adaptive"}` plus `effort` | Pass the full paired multi-trial regression suite (`pass^k`) and deterministic schema checks on the candidate model |
| **Active or approaching migration window** | Candidate model produces legitimately stronger reasoning or prose that breaks brittle exact-match tests without hurting `SLAs` | **Re-baseline Evaluations** by updating golden assertions and re-calibrating the LLM-as-judge against human labels | Confirm human subject-matter experts approve the updated outputs before promoting the new baseline |
| **Ample runway remains before retirement** | Verified release-gate failure on critical workflows that requires deeper retrieval or prompt engineering before cutover | **Defer** production cutover, keep the candidate in staging or shadow evaluation, and schedule targeted fixes | Re-run the full release gate after fixes and complete migration before the final deprecation freeze |

---

## 5. Progressive Worked Examples (Python 3.12+)

### Example 1: Minimal `pass^k` vs. `pass@k` Reliability Calculator

This minimal Python 3.12+ function shows why a single-trial pass rate (`p = 0.85`) looks healthy in `pass@k` (`99.7%` at `k=3`) while exposing a dangerous reliability gap in `pass^k` (`61.4%` at `k=3`).

```python
from __future__ import annotations


def reliability_metrics(single_trial_pass_rate: float, k: int) -> dict[str, float]:
    """Compute pass^k (all k succeed) vs pass@k (at least 1 of k succeeds)."""
    if not 0.0 <= single_trial_pass_rate <= 1.0:
        raise ValueError("single_trial_pass_rate must be between 0.0 and 1.0")
    if k < 1:
        raise ValueError("k must be >= 1")

    pass_pow_k = single_trial_pass_rate**k
    pass_at_k = 1.0 - ((1.0 - single_trial_pass_rate) ** k)
    return {
        f"pass^{k}": round(pass_pow_k, 4),
        f"pass@{k}": round(pass_at_k, 4),
    }


if __name__ == "__main__":
    print(reliability_metrics(0.85, k=3))
    # Output: {'pass^3': 0.6141, 'pass@3': 0.9966}
```

### Example 2: Production Paired Multi-Trial Budget Allocator & Variance Analyzer

When comparing Candidate A vs. Candidate B under a fixed evaluation budget (for example, `600` total API calls), you must split the budget into **`N` paired test cases x `k` trials per case** rather than `N=300, k=1`. This script allocates the budget and evaluates whether observed lift exceeds run-to-run standard error.

```python
from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class PairedEvalSummary:
    """Comparison summary for two configurations across paired multi-trial runs."""

    num_cases: int
    trials_per_case: int
    mean_a: float
    mean_b: float
    mean_delta: float
    std_error_delta: float
    is_signal_above_noise: bool


def allocate_paired_budget(total_calls_budget: int, min_trials_per_case: int = 3) -> tuple[int, int]:
    """Allocate a fixed API-call budget across paired A/B multi-trial cases."""
    if min_trials_per_case < 2:
        raise ValueError("Use >= 2 trials per case to measure run-to-run variance.")
    calls_per_case_both_arms = 2 * min_trials_per_case
    num_cases = total_calls_budget // calls_per_case_both_arms
    if num_cases < 1:
        raise ValueError("Budget too small for even 1 paired multi-trial case.")
    return num_cases, min_trials_per_case


def analyze_paired_trials(
    scores_a: list[list[float]],
    scores_b: list[list[float]],
) -> PairedEvalSummary:
    """Compare paired multi-trial case scores (each inner list = k trials on one case)."""
    if len(scores_a) != len(scores_b) or not scores_a:
        raise ValueError("scores_a and scores_b must have equal non-zero case counts.")

    case_means_a = [sum(trials) / len(trials) for trials in scores_a]
    case_means_b = [sum(trials) / len(trials) for trials in scores_b]
    deltas = [b - a for a, b in zip(case_means_a, case_means_b)]

    n = len(deltas)
    mean_delta = sum(deltas) / n
    variance = sum((d - mean_delta) ** 2 for d in deltas) / max(1, n - 1)
    std_error = math.sqrt(variance / n)

    # Simple 2-SE heuristic (~95% confidence threshold for signal above noise)
    return PairedEvalSummary(
        num_cases=n,
        trials_per_case=len(scores_a[0]),
        mean_a=round(sum(case_means_a) / n, 4),
        mean_b=round(sum(case_means_b) / n, 4),
        mean_delta=round(mean_delta, 4),
        std_error_delta=round(std_error, 4),
        is_signal_above_noise=abs(mean_delta) > (2.0 * std_error) if std_error > 0 else mean_delta != 0,
    )


if __name__ == "__main__":
    cases, trials = allocate_paired_budget(total_calls_budget=600, min_trials_per_case=3)
    print(f"Allocated {cases} paired cases x {trials} trials per arm = {cases * trials * 2} calls")

    sample_a = [[0.0, 1.0, 0.0], [1.0, 0.0, 1.0], [0.0, 1.0, 1.0], [1.0, 0.0, 0.0]]
    sample_b = [[1.0, 1.0, 1.0], [1.0, 1.0, 1.0], [1.0, 1.0, 0.0], [1.0, 1.0, 1.0]]
    print(analyze_paired_trials(sample_a, sample_b))
```

**Edge cases:** If `total_calls_budget=600`, `allocate_paired_budget` reserves `100` paired cases with `3` trials per arm (`100 * 3 * 2 = 600`), giving you both paired task control and within-case variance measurement.

---

## 6. Decision Frameworks & Constraint-Flip Scenarios

| Baseline Scenario | Flipped Constraint | Architectural Shift Required | Why the Naive Option Fails |
|---|---|---|---|
| **Flip 1: `claude-sonnet-4-5-20250929` pinned in production** | Retirement date (`2026-11-30`) arrives and team migrates to `claude-sonnet-5-5` | Run golden regression suite: **re-tune prompts/SDK** (`thinking.type="adaptive"`, no prefill) and **re-baseline** brittle exact-match checks where `5.5` legitimately improved | Keeping `budget_tokens` or prefill causes HTTP `400`; keeping brittle exact-match assertions creates false regression blocks |
| **Flip 2: High monthly inference spend on `claude-sonnet-5-5`** | Telemetry shows `15%` cache hit rate and zero quality headroom to downgrade to Haiku | Fix **cache prefix ordering** (`Tools -> System -> Messages`) and static floor first; move offline jobs to Message Batches (`50%` off) | Downgrading to `claude-haiku-5-5` violates the stated quality floor |
| **Flip 3: Pairwise LLM-as-judge prefers Candidate A `72%` of the time** | Human reviewers rate Candidate A and Candidate B as tied (`50%`/`50%`) | Check for **position bias** (A always presented first) and **verbosity bias** (A is longer); randomize A/B order and enforce a length-neutral rubric | Reporting the raw `72%` judge score ships a regression disguised by judge bias |
| **Flip 4: Agent passes `85%` on single-trial CI checks** | Workflow is deployed to an unattended financial reconciliation pipeline | Switch release gate from `pass@1` to **`pass^3` / `pass^5`** (`0.85^3 = 0.614`) and fix flaky steps | Single-trial pass rates mask run-to-run variance on multi-step unattended workflows |

---

## 7. Failure Modes & Troubleshooting

| Symptom | Likely causes | Evidence to inspect | Correct diagnosis | Recommended fix | Exam trap |
|---|---|---|---|---|---|
| **Confident policy hallucinations reach production despite `95%` unit-test pass rate** | Eval suite only checked JSON schema / exact-match format, missing **groundedness** | Production transcripts + retrieved context chunks | **Evaluation coverage gap** (missing groundedness metric) | Add claim-to-source groundedness grading against retrieved chunks on production-sampled cases | Adding more JSON schema unit tests |
| **A/B prompt experiment shows `+4%` lift on `N=200, k=1`, then vanishes in production** | Stochastic run-to-run variance masked by `k=1` single-trial design | Per-case variance across repeated runs | Underpowered single-trial experimental design | Run **paired multi-trial experiments** (`k >= 3` trials per case on identical inputs) | Increasing `N` with `k=1` without measuring trial variance |
| **Release gate suddenly fails `30%` more builds overnight with zero code changes** | Unpinned LLM-as-judge model version silently updated, causing **judge drift** | Judge model ID, score distribution histogram, Cohen's kappa vs. gold set | **Judge drift** | Pin the judge model version and re-calibrate Cohen's kappa against human labels on any judge change | Rewriting application prompts to chase a shifted judge |
| **Prompt tuning fails to stop wrong answers on policy Q&A** | Retriever never returned the relevant policy paragraph in `top_k` | Retrieval span logs (`top_k` chunks vs. gold document) | **Retrieval failure**, not prompt failure | Fix chunking, add Contextual Retrieval and hybrid Best Matching 25 (`BM25`) plus dense retrieval with a reranker | Upgrading from Sonnet to Opus when the evidence is missing from context |

---

## 8. What Candidates Commonly Confuse

| Concept A | Concept B | Difference | How to identify in a scenario | Memory aid |
|---|---|---|---|---|
| **`pass^k`** | **`pass@k`** | `pass^k` (`p^k`) requires **all `k`** trials to pass (reliability); `pass@k` (`1 - (1-p)^k`) requires **at least 1** of `k` to pass (capability) | Look for unattended production consistency (`pass^k`) versus code synthesis with unit-test filtering (`pass@k`) | Use `pass^k` when every trial must succeed in production, and use `pass@k` when at least one passing attempt suffices. |
| **Position Bias** | **Verbosity Bias** | Position bias favors whichever answer is **first**; verbosity bias favors whichever answer is **longer** | Look for unrandomized A/B order versus padded long answers winning | Randomize A/B presentation order to stop position bias, and use length-neutral rubrics to stop verbosity bias. |
| **Re-tune Prompts** | **Re-baseline Evaluations** | Re-tuning fixes real regressions or breaking API changes; re-baselining updates brittle assertions when the new model legitimately improved | Look for HTTP `400` or broken instructions (re-tune) versus better prose failing exact-match (re-baseline) | Re-tune your application when the model breaks behavior, and re-baseline your tests when brittle assertions fail on better output. |
| **Retrieval Failure** | **Hallucination** | Retrieval failure means the evidence was **never in context**; hallucination means the evidence **was in context** and ignored or invented | Inspect retrieved chunks in the trace first | Check the trace first: a missing chunk means retrieval failed, whereas an ignored chunk means the model hallucinated. |

---

## 9. Active Recall, Flashcards & Teach-Back Prompts

### Scenario Quick-Checks

1. **Quick-Check 1 (Missing Evaluation Dimension):** Your document-extraction assistant achieves `96%` pass rate on JavaScript Object Notation (`JSON`) schema validation tests before launch, yet customers report confident, fabricated warranty exclusions during week one. Which evaluation dimension was missing, and what grader target would have caught it before release?

<details>
<summary>Show Answer</summary>

**Groundedness** was missing. Schema validation only verifies structural formatting, not whether claims are supported by the retrieved source text. You should add claim-to-source groundedness grading against the retrieved chunks on production-sampled transcripts before release.

</details>

2. **Quick-Check 2 (Reliability vs. Judge Bias):** A pairwise automated judge prefers Candidate A over Candidate B `70%` of the time when Candidate A is always placed in the first slot, and a separate unattended workflow reports `85%` single-trial accuracy. What bias invalidates the A/B comparison, and what is the true `pass^3` reliability of the unattended workflow?

<details>
<summary>Show Answer</summary>

The A/B comparison suffers from **position bias** because Candidate A is always shown first; you must randomize presentation order across paired trials and average the scores. For the unattended workflow, `pass^3 = 0.85^3 = 0.6141` (`61.4%`), meaning it fails nearly four times out of ten across three consecutive runs.

</details>

3. **Quick-Check 3 (Cost & Model Migration):** Telemetry on a production `claude-sonnet-5-5` service shows a `15%` prompt-cache hit rate with zero quality headroom to downgrade to Haiku. Meanwhile, a staged upgrade to a newer model breaks brittle exact-match assertions even though human reviewers prefer the newer prose. What cost optimization should you run first, and which migration action applies?

<details>
<summary>Show Answer</summary>

Fix **prompt-cache prefix ordering** (`Tools -> System -> Messages`) and ensure the static prefix meets the token floor first, because caching lowers cost and Time-To-First-Token (`TTFT`) with zero quality loss (and move offline jobs to the Message Batches API for a `50%` discount). For the migration, choose **re-baseline evaluations** rather than downgrading or unnecessarily re-tuning prompts, because the newer model legitimately improved and only the brittle exact-match tests need updating.

</details>

### Flashcards & Teach-Back Prompts

1. **Flashcard 1:** Under a fixed `600`-call A/B evaluation budget (`2` arms multiplied by `N` cases multiplied by `k` trials), why is running `1` trial per case across `N = 300` cases inferior to running `3` paired trials per case across `N = 100` cases when comparing Prompt A against Prompt B?
2. **Flashcard 2:** If a single-trial success rate is `0.80`, what is `pass^3`? What does that tell an architect about unattended agent reliability?
3. **Flashcard 3:** Name the four classic LLM-as-judge biases and the exact fix for each.
4. **Teach-Back Prompt:** Explain to a product manager why upgrading an LLM-as-judge model without re-calibrating against human labels can break your Continuous Integration and Continuous Deployment (`CI/CD`) release gate even if the underlying product did not change.

### Active Recall Answer Key
1. Because LLM outputs are stochastic, `k=1` cannot separate true configuration lift from random run-to-run variance. Paired multi-trial runs on identical inputs control task difficulty and quantify trial variance.
2. `pass^3 = 0.80^3 = 0.512` (`51.2%`). Even an `80%` single-run agent fails nearly half the time across 3 consecutive runs, showing why deterministic guardrails or retries are mandatory.
3. **Position bias** (randomize A/B order), **Verbosity bias** (length-neutral rubric penalizing fluff), **Self-preference bias** (calibrate on human gold set / cross-model or deterministic checks), and **Judge drift** (pin judge model version and re-calibrate Cohen's kappa).
4. Different model versions apply rubrics with slightly different strictness (**judge drift**). Without re-calibrating your pass/fail threshold against a human-labeled gold set, a stricter judge will falsely block healthy releases or a lenient judge will pass regressions.

---

## 10. Mastery Checklist & Remediation

- [ ] **Skill 4.1:** I can identify which of the six eval dimensions (accuracy, groundedness, latency, cost, safety, security) was missing when a failure reached production ([Section 4.1](#41-evaluation-coverage-gaps)).
- [ ] **Skill 4.2:** I can derive eval gates from business `SLAs`, sample from deployed traffic, and combine deterministic + rubric graders ([Section 4.2](#42-deriving-evaluations-from-business-processes)).
- [ ] **Skill 4.3:** I can diagnose and fix position, verbosity, self-preference, and drift biases in LLM-as-judge pipelines ([Section 4.3](#43-llm-as-judge-design-and-bias)).
- [ ] **Skill 4.4:** I can design paired multi-trial experiments (`pass^k` vs `pass@k`) within a fixed sample/cost budget ([Section 4.4](#44-experimental-design-for-configuration-comparison), [Section 5 Example 2](#example-2-production-paired-multi-trial-budget-allocator--variance-analyzer)).
- [ ] **Skill 4.5:** I can isolate retrieval failure, tool error, hallucination, prompt failure, and model mismatch from trace logs ([Section 3](#3-core-mental-model), [Section 4.5](#45-root-cause-isolation-from-logs-and-traces)).
- [ ] **Skill 4.6:** I can optimize cost and latency (cache hit rate first, Message Batches, tier routing) without violating the quality floor ([Section 4.6](#46-cost-and-latency-optimization)).
- [ ] **Skill 4.7:** I can execute a model version migration using pin, re-tune, re-baseline, or defer based on regression evidence ([Section 4.7](#47-model-version-migration)).

---

## 11. Sources & Version Notes

*Verified against official documentation as of `2026-12-01`.*

- **Official requirement (`CCAR-P v1.1`):** [CCAR-P Exam Blueprint](../Exam-Blueprint.md) — Domain 4 weight (`17%`) and all 7 named skills effective December 7, 2026.
- **Officially documented behavior:** [Demystifying Evals for AI Agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) — Task/Trial/Transcript/Outcome/Grader taxonomy, capability vs. regression evals (`SRC-022`).
- **Officially documented behavior:** [Anthropic Model Deprecations](https://platform.claude.com/docs/en/about-claude/models/model-deprecations) & [Batch Processing](https://platform.claude.com/docs/en/build-with-claude/batch-processing) — Model retirement timelines (`claude-sonnet-4-5` `2026-11-30`, `claude-opus-4-5` `2027-01-22`) and 50% Batch discount (`SRC-002`, `SRC-021`).
- **Engineering best practice / research:** [MT-Bench (`arXiv:2306.05685`)](https://arxiv.org/abs/2306.05685) & τ-bench (`arXiv:2406.12045`) — LLM judge biases and `pass^k` vs `pass@k` consistency metrics (`SRC-053`).
