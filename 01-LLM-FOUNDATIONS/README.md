# M01 — AI/ML Literacy + LLM Foundations, Model Behavior & Inference

- **Module ID:** `M01`
- **Tier:** `Core`
- **Prerequisites:** `M00` ([Prerequisite Bridge](../00-LEARNING-GUIDE/Prerequisite-Bridge/README.md), [Prerequisite Map](../00-LEARNING-GUIDE/Prerequisite-Map.md))
- **Canonical Ownership Scope:** AI/ML vs. deterministic rules vs. LLM triage, data leakage & calibration hygiene, subword tokenization, prefill/decode inference mechanics, KV-cache physics (MHA vs. GQA), Claude 5.x/4.x model lineup/pricing/lifecycle, adaptive thinking & effort, and Python `anthropic>=2.14.0` baseline ergonomics.
- **Default Stack:** Python 3.12+ (`anthropic>=2.14.0,<3`, `scikit-learn`, `pydantic`, `pytest` / `unittest`)
- **Source Ledger IDs:** `SRC-001`, `SRC-002`, `SRC-003`, `SRC-004`, `SRC-005`, `SRC-013`, `SRC-028`, `SRC-029`, `SRC-030`, `SRC-031`, `SRC-033`, `SRC-085`
- **Last Verified Date:** `2026-11-30`

---

## 1. Overview and motivation

### Why this matters
Senior engineers often adopt Large Language Models (LLMs) as a universal hammer—sending every classification, extraction, and routing task to a frontier model—before checking whether a 10-line deterministic rule or a calibrated `scikit-learn` classifier solves the problem faster, cheaper, and with zero stochastic variance. Conversely, when a task genuinely requires an LLM (such as reading unstructured insurance adjuster notes or ambiguous policy endorsements), treating the model as a magic black box causes three predictable production failures:

1. **Cost and latency blowups:** Teams confuse input tokens with word counts, ignore the difference between compute-bound prefill and memory-bandwidth-bound decode, or cross hidden pricing cliffs (such as `claude-haiku-5-5` jumping 5x above `100K` input tokens).
2. **Timeout and retry storms:** Leaving the official Python SDK's default `timeout=600.0` seconds paired with `max_retries=2` can stall a synchronous worker thread for up to `1,800` seconds (30 minutes) on a hung upstream connection.
3. **Silent lifecycle and API breakage:** Hardcoding deprecated or retired model IDs (such as `claude-sonnet-4-5-20250929`, retired `2026-11-30`), sending legacy `budget_tokens` to Claude `4.7+`/`5.x` models (`400 Bad Request`), or assuming identical feature parity across Anthropic's direct API, Amazon Bedrock, Google Vertex AI, and Microsoft Foundry.

This module grounds you in the mechanical reality of both **applied ML literacy** and **LLM inference**, using an **Insurance Claims Triage** domain that bridges directly into your first portfolio deliverable (`P0` Model Selection Memo via [benchmark_harness.py](./benchmark_harness.py)).

### Prerequisites
- **Completed `M00`:** Working Python 3.12+ virtual environment, basic HTTP/REST/JSON fluency, and `unittest`/`pytest` familiarity ([Prerequisite Bridge](../00-LEARNING-GUIDE/Prerequisite-Bridge/README.md)).
- **Boundaries with downstream modules:** This module owns model foundations and selection. Structured output contracts and prompt design live in [M02 Prompt Engineering](../02-PROMPT-ENGINEERING/README.md); prompt caching mechanics live in [M03 Context Engineering](../03-CONTEXT-ENGINEERING/README.md); retrieval and Retrieval-Augmented Generation (RAG) live in [M04 RAG & Knowledge Systems](../04-RAG-AND-KNOWLEDGE-SYSTEMS/README.md); and vLLM cluster sizing and semantic caching live in [M10 Cost, Latency & Scale](../10-COST-LATENCY-AND-SCALE/README.md).

With the motivation and module boundaries set, the next section outlines the concrete capabilities you will build in `M01`.

---

## 2. Learning objectives

By the end of this module, you can:
1. **Explain** subword tokenization, autoregressive next-token generation, prefill vs. decode hardware bottlenecks, and KV-cache memory growth in plain engineering terms.
2. **Compare** deterministic rules, conventional supervised ML, and LLM tiers (fast, balanced, flagship, frontier-reasoning) against explicit accuracy, latency, cost, and explainability constraints.
3. **Implement** a typed Python 3.12+ model evaluation harness using `anthropic>=2.14.0` streaming (`messages.stream()`), adaptive thinking (`thinking={"type": "adaptive"}`), and calibration/cost metrics.
4. **Evaluate** candidate models against a non-LLM baseline using accuracy lift, Brier calibration score, `TTFT`, `TPOT`, `p95` latency, multi-trial consistency, and cost per 1,000 requests.
5. **Troubleshoot** production incidents caused by data leakage, retired model IDs, `budget_tokens` `400` errors, Haiku `>100K` cost spikes, and SDK timeout-retry amplification.
6. **Design & Justify** a tiered routing architecture and `P0` Model Selection Decision Memo for an enterprise Insurance Claims triage workload.

Before diving into equations and APIs, let us establish a plain-language mental model of what happens inside a GPU during an LLM call.

---

## 3. Plain-language mental model

Think of an LLM during inference as a **stateless, probabilistic autocomplete engine that reads a full dossier before writing a single word one token at a time**:

1. **Tokenization is the dictionary translator:** The model never sees raw characters or English words. A tokenizer splits input text into common subword chunks (tokens) and maps each chunk to an integer ID.
2. **Prefill is reading the entire dossier at once:** Before generating the first output token, the GPU processes all input tokens in parallel (`prefill` phase). Because matrix multiplications run across every input token simultaneously, prefill saturates GPU compute (FLOPs) and determines **Time to First Token (`TTFT`)**.
3. **Decode is typing the answer one token at a time:** To generate token $t+1$, the model must read the entire set of model weights plus the stored Key/Value (`KV`) tensors from all prior tokens, compute one step, emit one token, and append its new `K`/`V` vectors to GPU memory. Because only one token is computed per step per sequence, GPU arithmetic units sit mostly idle waiting on **High-Bandwidth Memory (HBM)** reads. Decode is memory-bandwidth-bound and determines **Time Per Output Token (`TPOT`)**.

> **Where the analogy breaks:** Unlike a human claims adjuster reading a dossier once and remembering it in their head, an LLM API is **stateless** across separate HTTP requests. Unless you reuse a server-side prefix cache (covered in [M03 Context Engineering](../03-CONTEXT-ENGINEERING/README.md)), every new API call re-prefills the entire conversation history from scratch. Furthermore, the model does not look up facts in a database or verify truth—it predicts the most plausible next token conditioned on its weights and your prompt.

With that mental model in mind, let us unpack the exact mechanics of baseline selection, tokenization, and GPU inference.

---

## 4. Concepts and mechanics

### 4.1 AI/ML Literacy: Deterministic Rules vs. Conventional ML vs. LLMs
Google's *Rules of Machine Learning* Rule #1 is unambiguous: **do not be afraid to launch a product without machine learning**. Before provisioning an LLM, classify the decision boundary:

| Approach | How It Works | Best Fit in Insurance Claims | Failure Mode if Misused |
|---|---|---|---|
| **Deterministic Rules** | Explicit `if/else`, lookup tables, regex, SQL predicates | Lapsed-policy denial (`policy_active == False`), state regulatory caps, deductible arithmetic | Brittle on free-text adjuster notes or novel phrasing |
| **Conventional Supervised ML** | Calibrated tabular/text classifiers (logistic regression, gradient-boosted trees) trained on labeled historical data | High-volume fraud scoring on structured claim features, reserve amount regression | Fails on zero-shot policy clauses without labeled examples |
| **LLM (Generative)** | Autoregressive transformer conditioned on instructions and unstructured context | Parsing conflicting driver statements, interpreting endorsement exceptions, routing ambiguous claims | Unnecessary cost, latency, and stochastic variance on deterministic checks |

#### Data Leakage & Calibration Hygiene
When building or evaluating any conventional ML baseline (or fine-tuning dataset in [M14 Model Adaptation](../14-MODEL-ADAPTATION/README.md)):
- **Never fit preprocessing on the full dataset:** Computing TF-IDF vocabularies, scalers, or imputers before splitting into train/validation/test leaks future distribution statistics into training. Always wrap transforms inside `sklearn.pipeline.Pipeline`.
- **Honor time and entity boundaries:** Insurance claims arrive sequentially and share policyholders/adjusters. Random `train_test_split` leaks future claim patterns or repeat claimants across splits; use `TimeSeriesSplit` or `GroupKFold`.
- **Calibrate predicted probabilities:** Raw model scores (and LLM self-reported confidence numbers) are often overconfident. In `scikit-learn`, wrap classifiers with `CalibratedClassifierCV` and measure probability quality with the **Brier score** (`mean((p - y)^2)`, where `0.0` is perfect calibration and `0.25` is an uninformative `0.5` coin flip on balanced binary outcomes).

*Sources: `SRC-028`, `SRC-029`.*

### 4.2 Subword Tokenization
Modern transformers use subword tokenizers—**Byte-Pair Encoding (BPE)**, **WordPiece**, or **Unigram**—to balance vocabulary size against unknown-word resilience:
- **Why tokens != words:** Common English words map to 1 token, while rare words, policy codes (`CLM-2026-B12`), JSON punctuation, and non-English scripts split into multiple tokens. In English prose, `100` words typically expand to `~130–140` tokens; dense JSON or code expands faster.
- **Engineering consequence:** Never gate cost limits or context windows on `len(text.split())` or character counts alone. Use provider token-counting endpoints or conservative safety margins before calling the API.

*Source: `SRC-030`.*

### 4.3 Transformer Inference Lifecycle: Prefill, Decode & KV Cache

To understand why input tokens and output tokens are priced and timed so differently, look at the two memory tiers inside a modern GPU:
- **High-Bandwidth Memory (HBM):** The GPU's large off-chip memory pool (for example, `80 GB` on an H100) where all model weights and the growing Key-Value (KV) cache live. It holds a lot of data, but moving bytes out of HBM is much slower than doing math on the chip.
- **Static Random-Access Memory (SRAM):** A tiny, ultra-fast on-chip cache sitting directly next to the GPU's arithmetic units. Every calculation requires loading weights and KV tensors from HBM into SRAM first.

During **prefill**, the GPU processes hundreds or thousands of input tokens in a single parallel matrix multiply, so every byte hauled from HBM fuels thousands of floating-point operations (compute-bound). During **decode**, the GPU generates only **one** new token per sequence per step, yet it must still stream the entire model's weights and the full KV cache from HBM into SRAM for that single step—leaving the math cores mostly idle waiting on memory bandwidth (memory-bandwidth-bound).

```mermaid
---
config:
  fontFamily: "Arial, sans-serif"
  flowchart:
    htmlLabels: false
    padding: 16
---
flowchart TD
    In["Input Tokens (N)"] --> Pre["Prefill: Parallel MatMul\n(Compute-Bound)"]
    Pre --> TTFT["Emit First Token\n(TTFT)"]
    Pre -->|"Write K, V tensors"| KV["KV Cache in GPU HBM"]
    KV --> Dec["Decode Loop: 1 Token/Step\n(Memory-BW-Bound)"]
    Dec --> TPOT["Emit Next Token\n(TPOT)"]
    Dec -->|"Append new K, V"| KV
```

#### Prefill vs. Decode
- **Prefill (`TTFT`):** All $N$ input tokens are projected into Query ($Q$), Key ($K$), and Value ($V$) matrices in one parallel pass. Doubling prompt length roughly doubles prefill compute (and quadratic attention cost over very long contexts).
- **Decode (`TPOT`):** Each generated token attends to all prior $N + t$ keys and values. Every decode step streams the model's weights *and* the growing KV cache from HBM into on-chip GPU SRAM. Consequently, **output tokens are 3x–5x more expensive than input tokens** in provider pricing, and long-running decode responses dominate `p95` end-to-end latency (`total_latency = TTFT + output_tokens * TPOT`).

#### Worked 3-Token Prefill & Decode Trace
Before looking at the full memory formula, trace a tiny 3-token prompt `["Claim", "ID", ":"]` generating 2 output tokens (`"CLM"`, `"-101"`):

| Step | Phase | Tokens Processed Now | K/V Vectors Written to HBM | K/V Vectors Read from HBM | Bottleneck |
|---|---|---|---|---|---|
| **0** | **Prefill** | `["Claim", "ID", ":"]` (`3` tokens in parallel) | `K_1..K_3`, `V_1..V_3` | None (computed in parallel) | **Compute-bound** (`TTFT`) |
| **1** | **Decode 1** | `["CLM"]` (`1` token) | `K_4`, `V_4` appended | Full model weights + `K_1..K_3, V_1..V_3` | **Memory-BW-bound** (`TPOT`) |
| **2** | **Decode 2** | `["-101"]` (`1` token) | `K_5`, `V_5` appended | Full model weights + `K_1..K_4, V_1..V_4` | **Memory-BW-bound** (`TPOT`) |

Notice how each decode step computes math for only **one** token yet must haul the entire model's weights plus every prior token's `K` and `V` vectors out of HBM. That is why shrinking the KV cache directly speeds up decode.

#### KV-Cache Sizing Formula & MHA vs. GQA
The GPU memory required to hold the KV cache for a batch of requests in half precision (`fp16`/`bf16`, `2` bytes per element) is:

$$\text{KV Cache Bytes} = 2 \times L \times H_{kv} \times D_{head} \times S \times B \times \text{dtype\_bytes}$$

Where:
- $2$: One tensor for Keys ($K$) and one for Values ($V$).
- $L$: Number of transformer layers.
- $H_{kv}$: Number of Key/Value attention heads per layer.
- $D_{head}$: Dimension of each attention head.
- $S$: Total sequence length (`input_tokens + output_tokens`).
- $B$: Concurrent batch size.

**Why Grouped-Query Attention (GQA) replaced Multi-Head Attention (MHA):**
In standard **MHA**, every query head has its own K/V head ($H_{kv} = H_q$, e.g., `64`). In **GQA**, groups of query heads share a smaller number of K/V heads (e.g., $H_{kv} = 8$ shared across `64` query heads). For an 80-layer model (`D_head=128`, `S=32,768`, `B=8`, `fp16`):
- **MHA (`H_kv = 64`):** `2 * 80 * 64 * 128 * 32,768 * 8 * 2 = 640.0 GiB` (impossible on an 8x80GB H100 node without extreme offloading).
- **GQA (`H_kv = 8`):** `2 * 80 * 8 * 128 * 32,768 * 8 * 2 = 80.0 GiB` (**8x memory and HBM-bandwidth reduction** per decode step).

```mermaid
---
config:
  fontFamily: "Arial, sans-serif"
  flowchart:
    htmlLabels: false
    padding: 16
---
flowchart TD
    subgraph MHA["Multi-Head Attention (MHA)"]
        Q1["64 Query Heads"] -->|"1:1 mapping"| KV1["64 K/V Heads"]
        KV1 --> M1["640 GiB KV Cache\n(Exceeds 8x80GB H100)"]
    end
    subgraph GQA["Grouped-Query Attention (GQA)"]
        Q2["64 Query Heads\n(8 Groups of 8)"] -->|"8:1 shared mapping"| KV2["8 Shared K/V Heads"]
        KV2 --> M2["80 GiB KV Cache\n(8x Memory & BW Reduction)"]
    end
```

*Sources: `SRC-003`, `SRC-030`, `SRC-031`, `SRC-033`.*

### 4.4 Embedding Models vs. Rerankers vs. Generative LLMs
Do not use an autoregressive generative LLM where a specialized model fits better:
- **Embedding models (bi-encoders):** Map text independently into dense vectors in one forward pass (`O(1)` per document) for fast approximate nearest-neighbor retrieval.
- **Rerankers (cross-encoders):** Score `(query, candidate_doc)` pairs jointly for high precision on top-$K$ candidates without generating tokens.
- **Generative LLMs:** Synthesize, reason, and produce structured or natural-language outputs conditioned on retrieved evidence ([M04 RAG & Knowledge Systems](../04-RAG-AND-KNOWLEDGE-SYSTEMS/README.md)).

Now let us put these mechanics into practice, starting with a minimal 6-line SDK call and progressing to our full lifecycle-guarded harness.

---

## 5. Engineering patterns and implementation

### 5.1 Recommended Python 3.12+ Patterns

1. **Deterministic-First Routing:** Execute zero-cost Python business rules (`policy_active`, statutory limits) before invoking any LLM.
2. **Baseline-First Calibration Check:** Measure `CalibratedClassifierCV` / `DeterministicRuleBaseline` Brier score and accuracy before declaring LLM "lift."
3. **Adaptive Thinking + Effort Control:** On Claude `4.7+` and `5.x`, always pass `thinking={"type": "adaptive"}` and `output_config={"effort": "medium"}` (never `budget_tokens`, which returns `400 Bad Request`).
4. **Bounded Timeouts + Streaming:** Override the default `timeout=600.0` (e.g., `timeout=30.0`) on `Anthropic(...)` and measure `TTFT` vs. `TPOT` directly from `client.messages.stream(...)` events plus `stream.get_final_message()`.
5. **Programmatic Lifecycle Preflight:** Query `client.models.retrieve(model_id)` in startup or CI health checks to catch `Deprecated` or `Retired` model IDs before deployment.

*Sources: `SRC-002`, `SRC-004`, `SRC-005`.*

### 5.2 Runnable Python 3.12+ SDK & Calibration Snippets

Start with the minimal 6-line "Hello World" call to see the base shape of a Messages API request before adding lifecycle checks, streaming telemetry, and bounded timeouts:

```python
import anthropic

client = anthropic.Anthropic(timeout=30.0)
msg = client.messages.create(
    model="claude-sonnet-5-5", max_tokens=256,
    messages=[{"role": "user", "content": "Summarize: water heater burst, $4,200."}],
)
print(msg.content[0].text)
```

Once the base call is clear, Snippet A adds the three production safeguards required in live services: a programmatic lifecycle check, bounded `timeout=30.0`, and streaming `TTFT` measurement with adaptive thinking.

#### Snippet A: Programmatic Model Lifecycle & Adaptive Thinking Call (`anthropic>=2.14.0`)
```python
"""Verify model lifecycle and run adaptive-thinking streaming with bounded timeout."""

from __future__ import annotations

import os
import time
import anthropic


def call_claude_with_lifecycle_guard(
    model_id: str = "claude-sonnet-5-5",
    effort: str = "medium",
    claim_text: str = "Water heater burst ($4,200) with licensed plumber invoice.",
) -> dict[str, object]:
    client = anthropic.Anthropic(
        api_key=os.environ["ANTHROPIC_API_KEY"],
        timeout=30.0,  # Override 600.0s default to prevent 1,800s retry hang
        max_retries=2,
    )

    # 1. Programmatic lifecycle check (SRC-002)
    model_info = client.models.retrieve(model_id)
    lifecycle = getattr(model_info, "lifecycle_status", "active")
    if str(lifecycle).lower() == "retired":
        raise RuntimeError(f"Blocked retired model: {model_id}")

    # 2. Streaming with adaptive thinking & effort (SRC-004, SRC-005)
    start = time.perf_counter()
    first_token_at: float | None = None

    with client.messages.stream(
        model=model_id,
        max_tokens=2048,
        thinking={"type": "adaptive"},
        output_config={"effort": effort},
        messages=[{"role": "user", "content": f"Triage claim: {claim_text}"}],
    ) as stream:
        for event in stream:
            if first_token_at is None and getattr(event, "type", "") == "content_block_delta":
                first_token_at = time.perf_counter()
        final_msg = stream.get_final_message()

    end = time.perf_counter()
    ttft_ms = ((first_token_at - start) * 1000.0) if first_token_at else (end - start) * 1000.0
    text = "".join(b.text for b in final_msg.content if getattr(b, "type", "") == "text")
    return {
        "model_id": model_id,
        "ttft_ms": round(ttft_ms, 2),
        "input_tokens": final_msg.usage.input_tokens,
        "output_tokens": final_msg.usage.output_tokens,
        "response_preview": text[:160],
    }
```

#### Snippet B: Leakage-Free Calibrated ML Baseline (`scikit-learn`)
```python
"""Leakage-free Pipeline + CalibratedClassifierCV baseline for claims escalation."""

from __future__ import annotations

from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import Pipeline


def evaluate_calibrated_baseline(
    texts: list[str],
    labels: list[int],
    claimant_groups: list[str],
) -> list[float]:
    """Run GroupKFold CV so repeat claimants never leak across train/val splits."""
    splitter = GroupKFold(n_splits=3)
    brier_scores: list[float] = []

    for train_idx, val_idx in splitter.split(texts, labels, groups=claimant_groups):
        x_train = [texts[i] for i in train_idx]
        y_train = [labels[i] for i in train_idx]
        x_val = [texts[i] for i in val_idx]
        y_val = [labels[i] for i in val_idx]

        # Pipeline ensures TfidfVectorizer is fit ONLY on train_idx
        base_pipe = Pipeline(
            [
                ("tfidf", TfidfVectorizer(max_features=500, ngram_range=(1, 2))),
                ("clf", LogisticRegression(max_iter=1000)),
            ]
        )
        # Outer GroupKFold(n_splits=3) isolates claimants between train/val;
        # if repeat claimants appear within x_train, pass cv=GroupKFold(n_splits=3) with groups.
        calibrated = CalibratedClassifierCV(estimator=base_pipe, method="sigmoid", cv=3)
        calibrated.fit(x_train, y_train)
        probs = calibrated.predict_proba(x_val)[:, 1]
        brier_scores.append(round(float(brier_score_loss(y_val, probs)), 4))

    return brier_scores
```

### 5.3 Worked Example: Offline/Live `P0` Model Evaluation Harness
The complete, runnable Python 3.12+ implementation for this module lives in [benchmark_harness.py](./benchmark_harness.py) with automated verification in [tests/test_benchmark_harness.py](./tests/test_benchmark_harness.py).

- **Offline mode (default, zero external packages):** Simulates 8 Insurance Claims triage cases (`CLM-101`..`CLM-108`) across `MockModelRunner`, compares against `DeterministicRuleBaseline`, enforces Haiku 5.5's `>100K` price cliff, validates adaptive thinking rules, and outputs both JSON telemetry and a `P0` Markdown Decision Memo.
- **Live mode (`--live`):** Lazy-imports `anthropic>=2.14.0`, streams responses, measures actual `TTFT` and `TPOT`, and computes real spend.

Run the test suite and default benchmark from the repository root:
```powershell
python -m py_compile 01-LLM-FOUNDATIONS/benchmark_harness.py 01-LLM-FOUNDATIONS/tests/test_benchmark_harness.py
python -m unittest discover -s 01-LLM-FOUNDATIONS/tests -t 01-LLM-FOUNDATIONS -v
python 01-LLM-FOUNDATIONS/benchmark_harness.py
```

**Observed output (`python 01-LLM-FOUNDATIONS/benchmark_harness.py`):**
```markdown
# Model Benchmark & Selection Decision Memo (`P0`)

- **Workload:** `insurance_claims_triage_p0` (8 cases x 3 trials)
- **Adaptive Thinking Effort:** `medium`
- **Baseline (`DeterministicRuleBaseline`):** Accuracy `87.5%`, Brier `0.1584`, Cost `$0.00 / 1k`
- **Recommended Primary Model:** `claude-sonnet-5-5`

## Benchmark Comparison Table

| Model ID | Status | Accuracy | Lift vs. Baseline | Pass-All Rate | Brier | Mean TTFT (ms) | P95 Latency (ms) | Cost / 1k Req |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `claude-haiku-5-5` | Active | 79.2% | -8.3% | 62.5% | 0.1266 | 195.7 | 1141.5 | $7.2884 |
| `claude-sonnet-5-5` | Active | 95.8% | +8.3% | 87.5% | 0.0188 | 376.5 | 2562.3 | $30.5086 |
| `claude-opus-5-5` | Active | 95.8% | +8.3% | 87.5% | 0.0116 | 552.4 | 4126.7 | $61.3130 |
```
Notice the core engineering takeaway: `claude-haiku-5-5` actually *underperforms* the `$0.00` deterministic baseline (`79.2%` vs. `87.5%`) on nuanced claims, whereas `claude-sonnet-5-5` achieves `95.8%` accuracy at half the cost of `claude-opus-5-5` (`$30.51` vs. `$61.31` per 1,000 requests).

With these benchmark numbers in hand, the next section synthesizes a decision guide for routing traffic across rules, classical ML, and LLM tiers.

---

## 6. Alternatives and trade-offs

### Decision guide: Choosing the Right Inference & Model Tier

| Option | Best When | Avoid When | Cost & Latency | Reliability & Complexity | Security & Ops Impact |
|---|---|---|---|---|---|
| **Deterministic Rules (`Python`)** | Exact policy status, statutory thresholds, arithmetic | Unstructured text, conflicting statements | `$0.00`, `< 1 ms` | `100%` deterministic; zero model drift | Zero external data egress |
| **Conventional ML (`scikit-learn`)** | High-volume tabular/short-text scoring with labeled history | Zero-shot policy clauses or reasoning explanations | Near-zero compute; `< 10 ms` | Stable if monitored for feature drift; requires label pipeline | Fully self-hosted; no third-party API |
| **`claude-haiku-5-5`** | High-volume routine extraction/triage (`<= 100K` input tokens) | `> 100K` prompts (5x price cliff) or complex multi-party disputes | `$0.10 / $0.50` per MTok (`<= 100K`), `$0.50 / $2.50` (`> 100K`); lowest LLM `TTFT`/`TPOT` | Lower consistency on ambiguous edge cases | Same API boundary; enforce `100K` token guard |
| **`claude-sonnet-5-5`** | Default production workhorse balancing accuracy, speed, and cost | Trivial deterministic checks or extreme frontier research tasks | `$2.00 / $10.00` per MTok; moderate `TTFT`/`TPOT` | High multi-trial consistency; `1M` context / `128K` output | Strong general-purpose tier |
| **`claude-opus-5-5`** | Complex multi-document synthesis, subrogation disputes, high-stakes escalations | Routine classification where Sonnet meets SLA | `$4.00 / $20.00` per MTok; higher `TTFT`/`TPOT` | Highest flagship reliability; defaults to `medium` effort | Reserve for escalated tier to control spend |
| **`claude-fable-5-2`** | Deep frontier reasoning, dense legal/actuarial analysis | Latency-sensitive interactive UX or routine triage | `$8.00 / $40.00` per MTok; highest `TTFT`/`TPOT` | Maximum reasoning depth | Use only with strict per-request budget caps |

**Concrete Routing Rule:** Never send a request to an LLM if a deterministic predicate resolves it (`CLM-101` lapsed policy). Route routine short claims (`<= 100K` tokens) to `claude-haiku-5-5` only after golden-set validation proves lift over baseline; default to `claude-sonnet-5-5` for general triage; escalate multi-party or `> 100K` binder disputes to `claude-opus-5-5` or `claude-fable-5-2` with human review.

*Sources: `SRC-001`, `SRC-003`, `SRC-028`.*

Even with a sound routing table, small SDK or model-lifecycle misconfigurations can break production traffic; the next section catalogs the four failure modes to guard against.

---

## 7. Production and failure modes

### Production concerns & failure scenarios

#### Scenario 1: SDK Timeout × Retry Amplification
- **Symptom:** Synchronous API worker threads freeze during a partial upstream network degradation, exhausting the application's thread pool and triggering `504 Gateway Timeout` at the load balancer.
- **Evidence:** Application logs show single requests hanging for `600s`–`1,800s`; `anthropic.APITimeoutError` appears only after `30` minutes (`timeout=600.0` × `1 initial + 2 retries`).
- **Root cause:** `anthropic.Anthropic()` defaults to `timeout=600.0` seconds and `max_retries=2` (and `/v1/messages` has no `Idempotency-Key` header) (`SRC-005`).
- **Immediate remediation & permanent fix:** Set explicit bounded timeouts (`timeout=30.0`, or `httpx.Timeout(30.0, connect=5.0)`) and move long-running `high`/`max` effort jobs to async queues ([M05 Tools, API & MCP](../05-TOOLS-API-AND-MCP/README.md)).
- **Regression test & monitoring:** Unit-test client factory configuration (`client.timeout <= 30.0`); alert on `p95` upstream call duration exceeding `15s`.

#### Scenario 2: Legacy `budget_tokens` `400 Bad Request` After Model Upgrade
- **Symptom:** Upgrading from Claude `4.5` to `claude-sonnet-5-5` causes `100%` of requests to fail immediately in staging or production.
- **Evidence:** HTTP `400 Bad Request` (`invalid_request_error`) referencing unsupported `thinking.budget_tokens` parameter.
- **Root cause:** Claude `4.7+` and `5.x` reject legacy `budget_tokens` and require `thinking={"type": "adaptive"}` paired with `output_config={"effort": ...}` (`SRC-004`).
- **Immediate remediation & permanent fix:** Migrate request builders to `validate_thinking_config()` (as implemented in `benchmark_harness.py`) and use `adaptive` + `effort` for all `4.7+`/`5.x` models.
- **Regression test & monitoring:** Run `validate_thinking_config` in CI against every configured model tier; alert on any `4xx` spike immediately after config/model deploys.

#### Scenario 3: Haiku 5.5 `> 100K` Prompt-Length Cost Spike
- **Symptom:** Monthly LLM spend on the "cheap fast-track" pipeline jumps 5x overnight after an engineer increases document context from 80 pages to 120 pages.
- **Evidence:** Billing telemetry shows `input_tokens > 100,000` billed at `$0.50 / MTok` (and output at `$2.50 / MTok`) instead of `$0.10 / $0.50`.
- **Root cause:** `claude-haiku-5-5` applies a 5x pricing cliff across the entire request once `input_tokens > 100,000` (`SRC-003`).
- **Immediate remediation & permanent fix:** Enforce a pre-flight token estimator guard (`<= 95,000` tokens) before routing to Haiku 5.5, or truncate/summarize oversized binders before triage.
- **Regression test & monitoring:** Unit-test `estimate_request_cost_usd` at `100,000` vs. `100,001` tokens; alert when `p95` Haiku input tokens exceed `85,000`.

#### Scenario 4: Retired Model Outage
- **Symptom:** A previously stable microservice suddenly returns `404` / `400` model-not-found errors on `2026-11-30` with zero code changes.
- **Evidence:** Error payload references retired model `claude-sonnet-4-5-20250929`.
- **Root cause:** Hardcoded model ID was never updated during the `Deprecated` window (`claude-sonnet-4-5-20250929` retired `2026-11-30`; `claude-opus-4-5-20251101` retires `2027-01-22`) (`SRC-002`).
- **Immediate remediation & permanent fix:** Repoint config to `claude-sonnet-5-5` (or `claude-opus-5-5`) and integrate `client.models.retrieve()` into deployment preflight checks.
- **Regression test & monitoring:** CI check failing on `Deprecated` or `Retired` lifecycle statuses; calendar/automated alerts 60 days before retirement dates.

### Common mistakes
- **Mistake 1: Using `len(text.split())` as a token budget.** *Why:* Developers equate words with tokens. *Prevention:* Account for subword expansion (`~1.35x` for English prose, higher for JSON/code) and use provider token counters.
- **Mistake 2: Ignoring `temperature` / sampling variance in benchmarks.** *Why:* Running 1 trial per case masks flaky tool/JSON outputs. *Prevention:* Run `>= 3` trials per case and track `pass_all_trials_rate` alongside mean accuracy.
- **Mistake 3: Fitting scalers or vectorizers before train/test split.** *Why:* Standard tutorials often call `fit_transform` on the full DataFrame. *Prevention:* Always use `sklearn.pipeline.Pipeline` and `GroupKFold`/`TimeSeriesSplit`.

---

## 8. Claude ecosystem and current platform specifics

### Model Lineup, Pricing & Lifecycle (`SRC-001`, `SRC-002`, `SRC-003` — Verified `2026-11-30`)

Anthropic's active lineup spans the **Claude `5.x` family**—`claude-fable-5-2` (frontier deep-reasoning tier for dense legal, actuarial, and multi-step analysis), `claude-opus-5-5` (flagship), `claude-sonnet-5-5` (balanced production default), and `claude-haiku-5-5` (fast, low-cost tier)—alongside the **Claude `4.6–4.8` generation** (`SRC-001`, `SRC-002`). All active `5.x` models support a `1M`-token context window and `128K` max output tokens (`SRC-001`).

| Model ID | Tier | Lifecycle Status | Context / Max Output | Input / Output ($ per MTok) | Adaptive Thinking (`SRC-004`) |
|---|---|---|---|---|---|
| `claude-fable-5-2` | Frontier Reasoning | `Active` | `1M` / `128K` | `$8.00` / `$40.00` | Adaptive only (`budget_tokens` -> `400`) |
| `claude-opus-5-5` | Flagship | `Active` | `1M` / `128K` | `$4.00` / `$20.00` | Adaptive only (default effort: `medium`) |
| `claude-sonnet-5-5` | Balanced | `Active` | `1M` / `128K` | `$2.00` / `$10.00` | Adaptive only (default effort: `medium`) |
| `claude-haiku-5-5` | Fast | `Active` | `1M` / `128K` | `<=100K`: `$0.10`/`$0.50`; `>100K`: `$0.50`/`$2.50` | Adaptive only (default effort: `medium`) |
| `claude-opus-4-5-20251101` | Legacy Flagship | `Deprecated` (retires `2027-01-22`) | `200K` / `64K` | `$5.00` / `$25.00` | Legacy `budget_tokens` only |
| `claude-sonnet-4-5-20250929` | Legacy Balanced | `Retired` (retired `2026-11-30`) | `200K` / `64K` | `$3.00` / `$15.00` | Legacy `budget_tokens` only |

*Note on `4.6` vs. `4.7+`/`5.x` (`SRC-004`):* Claude `4.6` supports both `adaptive` thinking and legacy `budget_tokens`, whereas `4.7+` (`4.7`, `4.8`) and `5.x` reject `budget_tokens` with `400 Bad Request`. Supported `output_config.effort` values are `"low"`, `"medium"`, `"high"`, `"xhigh"`, and `"max"`.

*Multi-Provider Landscape Note (`SRC-085`):* When comparing across model providers, Google's **Gemini 3 / 3.8** family (such as Gemini 3.8 Flash, `1M` context) uses an analogous reasoning-effort control via `ThinkingConfig(thinking_level=...)` alongside Thought Signatures for multi-turn reasoning continuity (`SRC-085`). Keep provider-specific thinking schemas isolated behind your `P0` routing adapter.

### Python SDK `anthropic>=2.14.0` Notes (`SRC-005`)
- **Sync & Async Clients:** Use `anthropic.Anthropic(...)` for sync and `anthropic.AsyncAnthropic(...)` for `asyncio` services.
- **Built-in OTel Tracing:** `anthropic>=2.14.0` ships built-in OpenTelemetry tracing by default; verify before stacking `opentelemetry-instrumentation-genai-anthropic` to avoid duplicate spans ([M09 Observability & SRE](../09-OBSERVABILITY-AND-SRE/README.md)).
- **No `Idempotency-Key`:** `/v1/messages` does not support `Idempotency-Key` headers; keep retries bounded and design application-level idempotency ([M05 Tools, API & MCP](../05-TOOLS-API-AND-MCP/README.md)).

### Cloud Parity Matrix (`SRC-013` — Verified `2026-11-30`)

| Dimension | Anthropic Direct API | Amazon Bedrock | Google Vertex AI | Microsoft Foundry |
|---|---|---|---|---|
| **API Surface** | `/v1/messages` (`anthropic` SDK) | `InvokeModel` / `mantle` vs. `Converse` (`AnthropicBedrock`) | Vertex AI `AnthropicVertex` | Foundry Claude endpoint (`AnthropicFoundry`) |
| **Retirement Schedules** | Anthropic `model-deprecations` (`SRC-002`) | **Independent AWS Bedrock lifecycle** (may differ from 1st-party dates) | **Independent GCP Vertex lifecycle** | **Independent Azure/Foundry lifecycle** |
| **Feature Parity Gaps** | Full GA + Beta features | `Converse` lags `InvokeModel` on some Anthropic-specific betas | `memory_20250818` & compaction lag on some regional endpoints | Explicitly rejects dynamic filtering, response inclusion, cache bypass, Agent Skills, programmatic tool calling, and Files API (`400`) |
| **Claude Managed Agents** | Public/Private Beta | **Unavailable** | **Unavailable** | **Unavailable** |

---

## 9. Hands-on exercises

### 9.1 Beginner warm-up
- **Setup & Goal:** Run `python 01-LLM-FOUNDATIONS/benchmark_harness.py --effort low` and `--effort high` and compare `p50_latency_ms`, `cost_per_1k_requests_usd`, and `accuracy`.
- **Acceptance criteria & expected output:** Both commands exit `0`, printing Markdown memos showing higher `p50_latency_ms` and higher `cost_per_1k_requests_usd` at `high` effort than `low` effort.

### 9.2 Core implementation exercise
- **Setup & Goal:** Extend `benchmark_harness.py` (in a local scratch copy or test) to add a `--max-input-tokens` guard that automatically routes any case exceeding `100,000` input tokens away from `claude-haiku-5-5` to `claude-sonnet-5-5`, and write a `unittest` verifying `CLM-108` (`115K` tokens) never triggers Haiku's `$0.50/$2.50` tier.
- **Acceptance criteria, test instructions & solution rubric:**
  - `python -m unittest` passes with your new test case.
  - Rubric (`0`–`5`): Correct `100,000` boundary check (`2 pts`), clean fallback to `claude-sonnet-5-5` (`2 pts`), and deterministic unit test (`1 pt`).

### 9.3 Debugging or failure exercise
- **Broken artifact / failure symptom:** A staging service calls `client.messages.create(model="claude-sonnet-5-5", thinking={"type": "enabled", "budget_tokens": 4096}, ...)` using default `Anthropic()` client settings and crashes with `400 Bad Request`, while another endpoint hangs for `30` minutes on a flaky proxy.
- **Diagnosis & fix rubric:**
  - Identify both root causes (`budget_tokens` rejected on `5.x` per `SRC-004`; `timeout=600.0` × `max_retries=2` amplification per `SRC-005`).
  - Provide corrected Python 3.12+ client/request code using `thinking={"type": "adaptive"}`, `output_config={"effort": "medium"}`, and `timeout=30.0`.
  - Include a regression test calling `validate_thinking_config`.

### 9.4 Architecture decision exercise
- **Constraints & SLA:** An insurance carrier processes `50,000` claims/day (`15%` lapsed policies, `55%` simple `$500–$1,500` claims `< 5K` tokens, `25%` ambiguous residential claims, `5%` commercial binders `> 110K` tokens). SLA: `p95 < 3.0s` for routine claims; monthly LLM budget cap `$1,200`.
- **Required ADR / trade-off rubric:**
  - Quantify daily/monthly cost using verified `SRC-003` pricing.
  - Justify why Tier 0 deterministic rules handle the `15%` lapsed policies, `claude-haiku-5-5` handles the `55%` routine claims, `claude-sonnet-5-5` handles the `25%` ambiguous claims, and `claude-opus-5-5` handles the `5%` `> 100K` binders.

### 9.5 Stretch challenge
- **Extended production constraint:** Combine `evaluate_calibrated_baseline()` (Snippet B) with `MockModelRunner` on a 30-case synthetic claims dataset so that `claude-haiku-5-5` is only invoked when the `CalibratedClassifierCV` probability falls in the uncertain `[0.35, 0.75]` band, and report the combined system's accuracy, Brier score, and cost reduction vs. calling `claude-sonnet-5-5` on `100%` of traffic.
- **Validation criteria:** Reproducible Python 3.12+ script using `GroupKFold` + `Pipeline`, zero data leakage, and measured cost savings `>= 40%`.

### Completion gate
Confirm all 7 completion criteria before marking `M01` complete:
1. Explain tokenization, prefill vs. decode, and KV-cache GQA savings in plain language without notes.
2. Run `benchmark_harness.py` in Python 3.12+ and inspect its JSON + Markdown outputs.
3. Pass all 8+ unit tests in `01-LLM-FOUNDATIONS/tests/test_benchmark_harness.py` (`OK`).
4. Diagnose `budget_tokens` `400`, Haiku `>100K` price cliff, retired model ID, and `600s × 2` retry failures.
5. Produce a written `P0` Model Selection Decision Memo (`--memo-out`) with explicit cost/latency/accuracy trade-offs.
6. Score `>= 80%` closed-book on Section 12 Q&A and Scenarios.
7. Archive your `P0` memo and benchmark JSON as portfolio evidence.

---

## 10. Certification lens

### Developer certification lens (`CCDV-F` / `CCDV-P`)
- **SDK & API Mechanics:** Know exact `anthropic>=2.14.0` parameters: `thinking={"type": "adaptive"}` + `output_config={"effort": ...}` on `4.7+`/`5.x`, why `budget_tokens` returns `400`, how `messages.stream()` + `get_final_message()` work, and how `timeout` × `max_retries` behaves under failure.
- **Model Selection & Cost:** Recognize Haiku 5.5's `<= 100K` vs. `> 100K` 5x pricing cliff (`SRC-003`) and when deterministic rules or smaller tiers beat flagship models.
- **Lifecycle Hygiene:** Use `client.models.retrieve()` and handle `Active` / `Legacy` / `Deprecated` / `Retired` transitions (`claude-sonnet-4-5-20250929` retired `2026-11-30`; `claude-opus-4-5-20251101` retires `2027-01-22`).

### Architect certification lens (`CCAR-P`)
- **Workload Routing & Economics:** Justify tiered routing (Rules -> Haiku -> Sonnet -> Opus/Fable) using measured baseline lift, `TTFT`/`TPOT` SLAs, and cost per `1,000` requests.
- **Cloud Portability & Governance:** Never assume 1:1 feature parity or identical model retirement dates across Anthropic API, Amazon Bedrock, Google Vertex AI, and Microsoft Foundry (`SRC-013`).

---

## 11. Summary and refresher

- **Key takeaways:**
  - Start without an LLM; benchmark every candidate model against a deterministic or calibrated `scikit-learn` baseline (`SRC-028`, `SRC-029`).
  - **Prefill** is compute-bound (`TTFT`); **decode** is memory-bandwidth-bound (`TPOT`). GQA shrinks KV-cache memory and decode bandwidth linearly with `H_kv`.
  - Claude `5.x` (`1M` context, `128K` output) requires `thinking={"type": "adaptive"}` + `output_config={"effort": ...}` and rejects `budget_tokens` (`400`).
  - Watch `claude-haiku-5-5`'s `100K` input-token price cliff (`5x`), `Anthropic()`'s `600s × 2` retry hang, and independent cloud retirement schedules.
- **Rules of thumb & decision checklist:**
  - [ ] Can a deterministic rule or `CalibratedClassifierCV` solve this with `0` LLM tokens?
  - [ ] Did we bound `timeout` (e.g., `30s`) and verify `client.models.retrieve()` lifecycle status?
  - [ ] Are Haiku 5.5 prompts guarded below `100K` input tokens?
  - [ ] Did we benchmark `>= 3` trials per case for `pass_all_trials_rate`?
- **Common traps:** Word count != token count; fitting `TfidfVectorizer` before `GroupKFold`; sending `budget_tokens` to `5.x`; assuming Microsoft Foundry supports Files API or Agent Skills.

### Resources
1. **Models Overview (`SRC-001`):** Anthropic — https://platform.claude.com/docs/en/models/overview (T1, checked `2026-11-30`, GA — Active `5.x`/`4.6–4.8`).
2. **Model Deprecations (`SRC-002`):** Anthropic — https://platform.claude.com/docs/en/about-claude/models/model-deprecations (T1, checked `2026-11-30`, Current — lifecycle dates).
3. **Pricing (`SRC-003`):** Anthropic — https://platform.claude.com/docs/en/models-and-pricing/pricing (T1, checked `2026-11-30`, Current — Haiku `100K` cliff).
4. **Thinking & Effort (`SRC-004`):** Anthropic — https://platform.claude.com/docs/en/build-with-claude/thinking (T1, checked `2026-11-30`, GA — adaptive thinking).
5. **Anthropic Python SDK `2.14.0` (`SRC-005`):** PyPI / Anthropic — https://pypi.org/project/anthropic/2.14.0/ (T1, checked `2026-11-30`, GA — `timeout=600.0`, `max_retries=2`).
6. **Cloud Parity (`SRC-013`):** Anthropic / AWS / GCP / MS — https://platform.claude.com/docs/en/build-with-claude/claude-on-amazon-bedrock (T1, checked `2026-11-30`, GA).
7. **Rules of Machine Learning (`SRC-028`):** Google — https://developers.google.com/machine-learning/guides/rules-of-machine-learning (T1, checked `2026-11-30`, Living Guide).
8. **Common Pitfalls & Calibration (`SRC-029`):** scikit-learn — https://scikit-learn.org/stable/modules/pitfalls.html (T1, checked `2026-11-30`, Stable).
9. **KV Cache & Tokenizers (`SRC-030`):** Hugging Face — https://huggingface.co/docs/transformers/kv_cache (T1, checked `2026-11-30`, Stable).
10. **Scaled Dot-Product Attention & GQA (`SRC-031`):** PyTorch — https://pytorch.org/docs/stable/generated/torch.nn.functional.scaled_dot_product_attention.html (T1, checked `2026-11-30`, Stable).
11. **vLLM / PagedAttention (`SRC-033`):** vLLM Project — https://docs.vllm.ai/en/latest/ (T1, checked `2026-11-30`, Current).
12. **Gemini 3 / 3.8 Models (`SRC-085`):** Google — https://ai.google.dev/gemini-api/docs/models/gemini-3.8-flash (T1, checked `2026-12-01`, Current — `ThinkingConfig(thinking_level=...)`, `1M` context).

*See [Resource-Curation-Policy.md](../00-LEARNING-GUIDE/Resource-Curation-Policy.md) and [SOURCE-LEDGER.md](../RESEARCH/SOURCE-LEDGER.md) for full provenance.*

---

## 12. Knowledge check and Q&A

### Questions (10 original items)

**Q1 (Objective 1 — Hardware Bottlenecks):** During autoregressive LLM inference, why is the `decode` phase typically memory-bandwidth-bound while `prefill` is compute-bound?
- A. Decode runs on CPU threads while prefill runs on GPU tensor cores.
- B. Decode processes one new token per step per sequence, streaming full model weights and the KV cache from HBM for minimal arithmetic per byte read.
- C. Prefill uses 32-bit floats while decode uses 4-bit integers.
- D. Decode disables attention heads to save power.

**Q2 (Objective 1 — KV-Cache Math):** A model has `L=80` layers, `D_head=128`, `S=32,768`, `B=8`, `fp16` (`2` bytes). Switching from MHA (`H_kv=64`) to GQA (`H_kv=8`) changes KV-cache memory from `640 GiB` to what value?
- A. `320 GiB`
- B. `160 GiB`
- C. `80 GiB`
- D. `10 GiB`

**Q3 (Objective 2 — Baseline Discipline):** An insurance carrier wants to automatically deny claims where `policy_active == False`. Which approach should you ship first?
- A. `claude-haiku-5-5` with `effort="low"`
- B. A deterministic Python rule (`if not policy_active: return "auto_deny"`)
- C. `claude-sonnet-5-5` with `thinking={"type": "adaptive"}`
- D. Fine-tuning an open-weight 8B model

**Q4 (Objective 2 — Data Leakage):** You evaluate a `LogisticRegression` claims fraud classifier by running `TfidfVectorizer().fit_transform(all_claims)` on the full dataset before calling `train_test_split`. What is wrong?
- A. `LogisticRegression` cannot consume sparse TF-IDF matrices.
- B. Vocabulary and IDF weights from test claims leaked into training, inflating validation metrics.
- C. `train_test_split` automatically drops the target column.
- D. `TfidfVectorizer` requires `CalibratedClassifierCV` to run first.

**Q5 (Objective 3 & 5 — Adaptive Thinking API):** Which request payload fails with `400 Bad Request` on `claude-sonnet-5-5`?
- A. `thinking={"type": "adaptive"}, output_config={"effort": "medium"}`
- B. `thinking={"type": "adaptive"}, output_config={"effort": "high"}`
- C. `thinking={"type": "enabled", "budget_tokens": 2048}`
- D. `thinking={"type": "adaptive"}, output_config={"effort": "low"}`

**Q6 (Objective 4 — Pricing Cliff):** A `claude-haiku-5-5` request has `100,001` input tokens and `1,000` output tokens. Which pricing tier applies?
- A. `$0.10 / MTok` input, `$0.50 / MTok` output
- B. `$0.10 / MTok` for the first `100K` tokens and `$0.50 / MTok` for the `1` extra token
- C. `$0.50 / MTok` input and `$2.50 / MTok` output across the request
- D. `$2.00 / MTok` input and `$10.00 / MTok` output

**Q7 (Objective 5 — SDK Timeout Trap):** You instantiate `anthropic.Anthropic()` with default settings in a synchronous Flask worker. What is the maximum time a single failing request can block the thread due to retries?
- A. `30` seconds
- B. `600` seconds
- C. `1,200` seconds
- D. `1,800` seconds (`30` minutes)

**Q8 (Objective 5 — Lifecycle Status):** Today is `2026-11-30`. Which statement about Claude 4.5 model IDs is accurate?
- A. `claude-sonnet-4-5-20250929` is `Retired` (`2026-11-30`), and `claude-opus-4-5-20251101` is `Deprecated` (retires `2027-01-22`).
- B. Both `claude-sonnet-4-5-20250929` and `claude-opus-4-5-20251101` remain `Active` indefinitely.
- C. `claude-opus-4-5-20251101` supports `thinking={"type": "adaptive"}`.
- D. `client.models.retrieve()` only works on Bedrock.

**Q9 (Objective 6 — Cloud Parity):** Which feature is available on Anthropic's direct API but explicitly rejected (`400`) on Microsoft Foundry?
- A. Basic `/v1/messages` text completion
- B. Files API, Agent Skills, and programmatic tool calling
- C. System prompts
- D. `claude-sonnet-5-5`

**Q10 (Objective 4 — Calibration Metric):** Model A has `90%` accuracy and Brier score `0.04`; Model B has `90%` accuracy and Brier score `0.21`. Which model has better-calibrated confidence probabilities?
- A. Model A, because a lower Brier score means predicted probabilities align closely with actual outcomes.
- B. Model B, because higher Brier scores indicate stronger confidence.
- C. Neither; Brier score only measures latency.
- D. They are identical because accuracy is `90%` for both.

### Scenario practice (3 graduated scenarios)

**Scenario 1 (Easy — Routine vs. Complex Triage):**
Your team's `benchmark_harness.py` run shows `DeterministicRuleBaseline` at `87.5%` accuracy (`$0.00 / 1k`), `claude-haiku-5-5` at `79.2%` (`$7.29 / 1k`), and `claude-sonnet-5-5` at `95.8%` (`$30.51 / 1k`). A PM asks why you are not replacing the deterministic rules with `claude-haiku-5-5` everywhere. What is your recommendation?

**Scenario 2 (Medium — Production Incident Diagnosis):**
After migrating a claims-extraction service from `claude-opus-4-5-20251101` to `claude-opus-5-5`, staging throws `400 Bad Request` on every call, and a separate batch job using `claude-haiku-5-5` on `120K`-token commercial binders is `5x` over budget. Diagnose both issues and specify the exact code/architecture fixes.

**Scenario 3 (Hard — Multi-Cloud Enterprise Architecture):**
A regulated insurer wants to deploy a claims triage platform on Microsoft Foundry using Claude Managed Agents, the Files API for 150-page PDF binders, and `claude-opus-5-5` with `effort="max"` synchronously inside a 5-second REST API gateway. Identify all four architectural blockers and propose a compliant Python 3.12+ design.

### Answer key & distractor rationales

**Q1 — Correct: B.**
1. *Key evidence:* Decode generates one token per step per sequence (`SRC-030`, `SRC-033`).
2. *Why B wins:* Streaming full weights + KV cache from HBM for a single token has low arithmetic intensity, making HBM bandwidth the bottleneck (`TPOT`).
3. *Why distractors fail:* A (decode still runs on GPU), C (precision is not switched per phase like that), D (attention heads remain active).
4. *Principle:* Prefill = compute-bound (`TTFT`); Decode = memory-bandwidth-bound (`TPOT`).

**Q2 — Correct: C.**
1. *Key evidence:* KV-cache bytes scale linearly with `H_kv`.
2. *Why C wins:* `64 / 8 = 8x` reduction; `640 GiB / 8 = 80 GiB`.
3. *Why distractors fail:* A (`2x`), B (`4x`), and D (`64x`) miscalculate the `64:8` head ratio.
4. *Principle:* GQA reduces KV-cache memory and decode HBM traffic proportionally to `H_q / H_kv` (`SRC-031`).

**Q3 — Correct: B.**
1. *Key evidence:* `policy_active == False` is a binary deterministic predicate (`SRC-028`).
2. *Why B wins:* Zero cost, `<1 ms` latency, `100%` repeatability.
3. *Why distractors fail:* A, C, and D spend tokens or training effort on a deterministic check.
4. *Principle:* Google Rules of ML #1—start without ML/LLMs when rules suffice.

**Q4 — Correct: B.**
1. *Key evidence:* `TfidfVectorizer` was fit on `all_claims` before splitting (`SRC-029`).
2. *Why B wins:* Fitting on the combined dataset leaks test vocabulary/IDF statistics into training.
3. *Why distractors fail:* A (`LogisticRegression` supports sparse matrices), C (false), D (calibration wraps the estimator, not the reverse).
4. *Principle:* Always isolate preprocessing inside `sklearn.pipeline.Pipeline`.

**Q5 — Correct: C.**
1. *Key evidence:* `claude-sonnet-5-5` is a `5.x` model (`SRC-004`).
2. *Why C wins:* `4.7+` and `5.x` reject legacy `budget_tokens` with `400 Bad Request`.
3. *Why distractors fail:* A, B, and D use valid `adaptive` + `effort` syntax.
4. *Principle:* Use `thinking={"type": "adaptive"}` + `output_config={"effort": ...}` on `4.7+`/`5.x`.

**Q6 — Correct: C.**
1. *Key evidence:* `100,001 > 100,000` (`SRC-003`).
2. *Why C wins:* Exceeding `100K` input tokens triggers Haiku 5.5's `$0.50 / $2.50` per MTok tier across the request.
3. *Why distractors fail:* A ignores the cliff; B invents marginal tiering; D uses Sonnet 5.5 pricing.
4. *Principle:* Enforce hard token guards below `100K` on Haiku 5.5.

**Q7 — Correct: D.**
1. *Key evidence:* Default `timeout=600.0`, `max_retries=2` (`SRC-005`).
2. *Why D wins:* `1` initial attempt + `2` retries = `3` attempts × `600s` = `1,800s` (`30` minutes).
3. *Why distractors fail:* A (`30s` is recommended override), B (`1` attempt), C (`2` attempts).
4. *Principle:* Always set explicit bounded `timeout` values on synchronous SDK clients.

**Q8 — Correct: A.**
1. *Key evidence:* Verified lifecycle dates in `SRC-002`.
2. *Why A wins:* `claude-sonnet-4-5-20250929` retired `2026-11-30`; `claude-opus-4-5-20251101` retires `2027-01-22`.
3. *Why distractors fail:* B ignores deprecations; C (`4.5` only supports `budget_tokens`); D (`models.retrieve()` is standard Anthropic API).
4. *Principle:* Automate lifecycle checks and never hardcode unmonitored model IDs.

**Q9 — Correct: B.**
1. *Key evidence:* Microsoft Foundry `400` exclusions in `SRC-013`.
2. *Why B wins:* Foundry explicitly rejects dynamic filtering, response inclusion, cache bypass, Agent Skills, programmatic tool calling, and the Files API.
3. *Why distractors fail:* A, C, and D are supported on Foundry.
4. *Principle:* Verify cloud parity matrices before committing to a hosting surface.

**Q10 — Correct: A.**
1. *Key evidence:* Brier score = `mean((p - y)^2)` (`SRC-029`).
2. *Why A wins:* Lower Brier score (`0.04 < 0.21`) indicates better-calibrated probabilities.
3. *Why distractors fail:* B inverts the metric; C and D confuse calibration with latency or thresholded accuracy.
4. *Principle:* Accuracy alone hides overconfident errors; measure calibration with Brier score.

**Scenario 1 Key:** Keep `DeterministicRuleBaseline` as Tier 0 (`$0.00`, `100%` accurate on lapsed policies), use `claude-haiku-5-5` only for validated routine claims `<= 100K` tokens, and use `claude-sonnet-5-5` (`95.8%` accuracy, `+8.3%` lift over baseline) as the primary balanced workhorse.

**Scenario 2 Key:** (1) `claude-opus-5-5` rejects legacy `budget_tokens` (`400`)—migrate to `thinking={"type": "adaptive"}` + `output_config={"effort": "medium"}` (`SRC-004`). (2) `120K`-token binders trigger Haiku 5.5's `>100K` 5x price cliff (`$0.50/$2.50`)—route `>100K` binders to `claude-sonnet-5-5` or `claude-opus-5-5` or chunk/summarize below `100K` (`SRC-003`).

**Scenario 3 Key:** Four blockers: (1) Claude Managed Agents are **unavailable** on Microsoft Foundry (`SRC-013`); (2) Foundry rejects the **Files API** with `400` (`SRC-013`); (3) synchronous `effort="max"` on `claude-opus-5-5` will breach a `5s` REST gateway SLA (`TTFT + output_tokens * TPOT`); (4) `150`-page PDFs exceed 200K-era assumptions and require async processing ([M05 Tools, APIs & MCP](../05-TOOLS-API-AND-MCP/README.md), [M13 Multimodal AI](../13-MULTIMODAL-AI/README.md)). **Fix:** Use Anthropic's direct API (or async worker queues with `202 Accepted`), inline/chunked document intake, bounded SDK timeouts (`30s`), and tiered routing (`Rules -> Haiku <=100K -> Sonnet -> Opus`).
