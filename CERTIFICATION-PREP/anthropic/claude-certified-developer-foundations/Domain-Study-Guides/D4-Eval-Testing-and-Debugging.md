# Domain 4: Eval, Testing, and Debugging (`10%`)

**Blueprint Target:** ~6 of 60 scored items · **Named Skills (`v1.1`):** `Evaluation Design`, `Failure-Mode Diagnosis` · **Core Modules:** [M07](../../../../07-EVALUATION-ENGINEERING/README.md), [M09](../../../../09-OBSERVABILITY-AND-SRE/README.md)

---

## 1. Why This Domain Matters

Shipping a Claude application without systematic evaluations means guessing whether a prompt edit, tool-schema tweak, or model snapshot upgrade broke production. Domain 4 (`10%`) tests your ability to build layered evaluation harnesses—combining deterministic Python checks, calibrated LLM-as-judge rubrics, and `pass@k` / `pass^k` reliability metrics—and to isolate whether a trace failure lives in your **integration layer** or in the **model's output** before touching prompts.

---

## 2. Evaluation Design, Judge Calibration, & Consistency Metrics

An effective evaluation suite runs in three tiers, ordered from fastest and cheapest to richest:

1. **Deterministic Behavioral & Regression Checks:** Fast Python `unittest` assertions on JSON schema validity, required tool-call arguments, citation IDs matching retrieved chunks, and expected refusals on canary inputs. Always run these *before* paying for an LLM judge.
2. **Golden Sets (Regression vs. Capability Evals):**
   - **Regression evals:** Curated production edge cases the system *already* handles; target pass rate must stay near **`100%`** on every Pull Request (`PR`) to catch silent regressions.
   - **Capability evals:** Harder stretch tasks where current pass rates are lower (for example, `60%–80%`), used to measure headroom when testing a new prompt strategy or model upgrade.
3. **Calibrated LLM-as-Judge:** For open-ended quality (tone, completeness, groundedness), an LLM judge scores outputs against an explicit rubric. Never trust an uncalibrated judge: measure agreement against human-labeled golden examples using **Cohen's kappa ($\kappa$)** (targeting substantial agreement, typically $\kappa \ge 0.7$–$0.8$) and guard against four classic judge failure modes:
   - **Position bias:** Judge prefers whichever answer appears first (mitigate by swapping A/B order and averaging).
   - **Verbosity bias:** Judge rewards longer answers over concise, accurate ones (mitigate with explicit conciseness rubric criteria).
   - **Self-preference bias:** Judge rates outputs from its own model family higher (mitigate by using an independent judge model or blinded pairwise scoring).
   - **Judge drift:** Judge scores shift silently when the judge model alias updates (mitigate by **pinning the judge model snapshot** and re-checking $\kappa$ periodically).

```mermaid
flowchart LR
    GS["Golden Dataset (Human-Labeled)"] --> RUN["Run Candidate Prompt or Model"]
    RUN --> DET["1. Deterministic Checks (unittest, Schema, Tool Args, Citations)"]
    DET --> JDG["2. Calibrated LLM-as-Judge (Pinned Model + Human Kappa Check)"]
    JDG --> MET["3. Compute pass@k or pass^k"]
    MET --> GATE{"CI Release Gate Passed?"}
    GATE -->|Yes| SHIP["Promote Change"]
    GATE -->|No| DIAG["Isolate Integration Layer vs. Model Output"]
```

### Consistency Metrics: `pass@k` vs. `pass^k`

Suppose a single trial succeeds with probability $p = 0.80$ across $k = 5$ independent runs:

| Metric | Formula | Value ($p=0.80, k=5$) | When to Use |
|---|---|---|---|
| **`pass@k`** | $1 - (1 - p)^k$ | $1 - 0.20^5 = \mathbf{99.97\%}$ | **At least 1 of `k` succeeds.** Good for offline code generation or exploration where a human or test suite picks the winning candidate. |
| **`pass^k`** | $p^k$ | $0.80^5 = \mathbf{32.77\%}$ | **All `k` attempts succeed.** Critical for customer-facing, financial, or automated multi-turn workflows where *every* user run must be reliable. |

Notice the dramatic gap: an `80%` per-run success rate looks great under `pass@5` (`99.97%`) but fails two-thirds of the time under `pass^5` (`32.77%`).

---

## 3. Failure-Mode Diagnosis: Integration Layer vs. Model Output

When an evaluation fails, inspect the full request/response trace and **isolate the layer before rewriting the prompt**. Fixing a broken retrieval filter by adding prompt instructions only masks the bug.

| Failure Mode | Integration-Layer Cause | Model-Output Cause |
|---|---|---|
| **Hallucination** | Retrieval returned empty or wrong chunks (`top_k=0`, stale index, or broken Access Control List (`ACL`) filter). | Context was present, but model extrapolated beyond supplied facts instead of saying "not found." |
| **Refusal** | Untrusted user input was concatenated raw without delimiter framing, triggering safety filters. | Overly broad negative constraints in the `system` prompt caused false-positive refusals. |
| **Under-Acting (Skipped Tool)** | Tool JSON schema or description was vague, or `tool_choice` / `allowed_tools` omitted the tool. | Model answered from parametric memory instead of invoking the provided lookup tool. |
| **Context Loss** | Application truncated message history prematurely or dropped `tool_result` turns. | Model lost focus amid noisy, unpruned tool outputs (needs subagent isolation or compaction). |
| **Format Drift** | App used brittle regex/free-text parsing instead of `output_config={"format": ...}` or `.parse()`. | Prompt lacked clear schema examples or `max_tokens` truncated the closing brace (`stop_reason="max_tokens"`). |
| **Inconsistent Output** | Non-deterministic `temperature > 0` or unpinned moving model alias across runs. | Underspecified rubric/instructions leaving multiple valid interpretations (`pass^k` drops). |

```python
import json
from dataclasses import dataclass


@dataclass(frozen=True)
class EvalCase:
    case_id: str
    expected_keys: tuple[str, ...]
    raw_output: str


def grade_deterministic(case: EvalCase) -> tuple[bool, str]:
    """Verify JSON validity and required keys before invoking an LLM judge."""
    try:
        parsed = json.loads(case.raw_output)
    except json.JSONDecodeError as exc:
        return False, f"{case.case_id}: invalid JSON ({exc})"
    missing = [k for k in case.expected_keys if k not in parsed]
    if missing:
        return False, f"{case.case_id}: missing keys {missing}"
    return True, f"{case.case_id}: PASS"
```

---

## 4. Exam Distractor Traps & Constraint-Flip Twisters

### Exam Distractor Traps

- **Trap 1: `[Tempting Distractor]`** Report `pass@5 = 99%` to sign off on launching a customer-facing refund agent. **`-> [Why It Fails]`** `pass@5` only measures whether *at least one* of five attempts succeeded—a customer only gets one live run, and `p=0.60` still yields `pass@5 = 99%` while failing 40% of real users. **`-> [Winning Answer]`** Gate production customer workflows on **`pass^k`** (all `k` attempts succeed).
- **Trap 2: `[Tempting Distractor]`** Use an unpinned `claude-sonnet-latest` judge without human labels because "LLM judges are objective." **`-> [Why It Fails]`** Uncalibrated judges suffer from position, verbosity, and self-preference biases, and moving aliases cause silent judge drift over time. **`-> [Winning Answer]`** **Pin the judge model snapshot** and calibrate its rubric against human-labeled golden examples using **Cohen's kappa ($\kappa$)**.
- **Trap 3: `[Tempting Distractor]`** Rewrite the system prompt with `"NEVER HALLUCINATE"` after seeing fabricated answers in a RAG trace where `retrieved_chunks == []`. **`-> [Why It Fails]`** The trace shows the integration layer supplied zero context (`retrieved_chunks == []`). Prompt edits cannot fix a broken retriever or ACL filter. **`-> [Winning Answer]`** Fix the **retrieval/integration layer** first and add a deterministic empty-context guard.
- **Trap 4: `[Tempting Distractor]`** Replace all `unittest` JSON-schema and tool-argument assertions with a single LLM-as-judge call to "simplify the eval suite." **`-> [Why It Fails]`** LLM judges are slower, costlier, and nondeterministic for checks that Python can verify with `100%` precision in milliseconds. **`-> [Winning Answer]`** Keep **deterministic checks** as Tier 1 and reserve LLM-as-judge for open-ended semantic criteria.
- **Trap 5: `[Tempting Distractor]`** Lower the regression-eval gate from `100%` to `75%` so experimental prompt edits pass CI faster. **`-> [Why It Fails]`** Regression evals represent known-good baseline behavior; lowering the gate ships silent regressions to users. **`-> [Winning Answer]`** Keep **regression evals near `100%`** and track harder stretch targets separately as **capability evals**.

### What If the Constraint Flips?

1. **Flip 1 — Coding Exploration to Production Support:** *If* an internal developer tool (evaluated with `pass@5`, where the engineer picks from 5 generated patches) is turned into an automated self-healing bot with no human selector, **flip the release metric from `pass@k` to `pass^k`**.
2. **Flip 2 — Format Drift Under `stop_reason="max_tokens"`:** *If* a trace shows `Format Drift` accompanied by `stop_reason="max_tokens"` instead of `"end_turn"`, **do not rewrite the JSON prompt**—increase `max_tokens` (and enforce structured output via `output_config`).
3. **Flip 3 — Pairwise Judge Position Bias:** *If* human calibration reveals your pairwise LLM judge picks Option A `78%` of the time regardless of quality, **swap A/B order across two passes** and require agreement (or tie-break) rather than trusting single-order scoring.

---

## 5. Readiness Checklist

- [ ] I separate **regression evals** (near `100%` gate) from **capability evals** (headroom tracking) and run deterministic `unittest` checks before LLM judges.
- [ ] I calibrate LLM-as-judge rubrics against human labels (Cohen's $\kappa$), pin the judge model, and mitigate position/verbosity/self-preference biases.
- [ ] I know when to gate on **`pass@k`** (at least 1 of `k`) vs. **`pass^k`** (all `k` succeed).
- [ ] I isolate integration-layer bugs (empty retrieval, stream truncation, missing schema) from model-output bugs using the execution trace.
