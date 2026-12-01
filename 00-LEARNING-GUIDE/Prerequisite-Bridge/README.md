# M00 — Prerequisite Bridge & AI Engineering Setup

- **Module ID:** `M00`
- **Tier:** `Diagnostic`
- **Prerequisites:** None (entry readiness gate in [Prerequisite-Map.md](../Prerequisite-Map.md))
- **Canonical Ownership Scope:** Diagnostic readiness across Python 3.12+, REST/JSON/timeouts/SSE framing, bounded `asyncio` concurrency, SQL/JSON transactions, Git/Docker/CI/secret hygiene, and applied ML diagnostics (train/val/test leakage, baselines, probability calibration) per [ROADMAP.md](../../ROADMAP.md) §3
- **Default Stack:** Python 3.12+ (`./diagnostic_check.py` and `./tests/test_diagnostic.py` use stdlib only; repository production dependencies pinned in [pyproject.toml](./pyproject.toml))
- **Source Ledger IDs:** `SRC-005`, `SRC-020`, `SRC-028`, `SRC-029`
- **Last Verified Date:** `2026-11-30`

---

## 1. Overview and motivation

### Why this matters
Senior software engineers rarely get stuck on AI concepts because they cannot write a `for` loop. They get stuck—or ship brittle AI services—because small gaps in **plumbing and empirical discipline** compound once a Large Language Model (LLM) enters the request path:

- A missing HTTP read timeout turns a degraded upstream model endpoint into a thread/worker exhaustion outage.
- An unbounded `asyncio.gather()` call over 500 documents triggers instant `429` rate-limit storms and dropped connections.
- A leaked secret in an exception log turns a routine `401` or `429` debug trace into a security incident.
- Evaluating a classifier or router after normalizing or computing thresholds across the whole dataset ("data leakage") produces 95% offline scores and a broken production launch.
- Skipping a simple deterministic or majority-class baseline hides whether a costly Machine Learning (ML) or LLM pipeline actually adds value.

*Sources: `SRC-028`, `SRC-029`.*

`M00` is a **diagnostic filter, not a full semester**. Run the readiness harness first. If you already use a skill cleanly in production, confirm the check passes and move on to [M01 LLM Foundations](../../01-LLM-FOUNDATIONS/README.md). Study only the areas where your diagnostic reveals a gap.

### Prerequisites
- **Required entry level:** Working experience building and shipping software in any mainstream backend, full-stack, or data language.
- **Explicit non-goals (do not over-study here):** Multivariable calculus, backpropagation derivations, custom OS thread schedulers, raw TCP socket HTTP servers, or classical ML mathematical proofs. Those belong to optional research specializations, not Applied AI Engineering ([Prerequisite-Map.md](../Prerequisite-Map.md) §1).

With the scope and readiness criteria clear, the next section defines the exact diagnostic outcomes you should be able to demonstrate before moving on to `M01`.

---

## 2. Learning objectives

By the end of this module, you can:
1. **Explain** why train/validation/test leakage, missing baselines, and uncalibrated confidence scores distort offline evaluations and production routing.
2. **Compare** concurrency, storage, packaging, and modeling-baseline options under explicit reliability, latency, and complexity constraints.
3. **Implement** a reproducible Python 3.12+ environment (`pyproject.toml`), typed configuration validation, bounded `asyncio` execution, transactional SQLite/JSON queries, and secret-redacting structured logs.
4. **Evaluate** imbalanced binary classification outputs using Precision, Recall, F1, baseline comparisons, and Brier score probability calibration rather than raw accuracy alone.
5. **Troubleshoot** realistic setup and plumbing failures—rate-limit storms, missing socket timeouts, leaked secrets, SQL partial writes, and leaky preprocessing—from logs and test outputs.
6. **Design & Justify** a clean project baseline and diagnostic readiness gate before introducing LLM API calls in [M01 LLM Foundations](../../01-LLM-FOUNDATIONS/README.md).

Before diving into code and mechanics, let us build a shared mental model for how these six diagnostic checks fit together.

---

## 3. Plain-language mental model

Think of `M00` as a **pre-flight systems and instrumentation check** before taking off into LLM engineering. Before flying a new aircraft (non-deterministic model calls, token budgets, vector retrieval, autonomous tool loops), a pilot checks the altimeter, fuel lines, and circuit breakers—not because they doubt how to fly, but because an uncalibrated gauge in flight looks identical to normal airspeed until something breaks.

In AI engineering, the six diagnostic areas are your gauges and circuit breakers:
1. **Python 3.12+ & Packaging (`pyproject.toml`)** guarantees everyone—including Continuous Integration (CI)—runs the exact same runtime and dependency boundaries.
2. **HTTP Timeouts, Status Taxonomy & Server-Sent Events (SSE) Framing** ensures you distinguish a hard spend cap or bad request (`400`, `401`) from a retryable overload (`429` with `Retry-After`, `529`), and never wait forever on a hung socket.
3. **Bounded `asyncio` Concurrency** puts a physical ceiling (`Semaphore`) and fuse (`wait_for`) on outbound calls so bursty workloads queue gracefully instead of stampeding upstream quotas.
4. **Relational SQL + JSON** gives you durable, atomic state (`BEGIN`/`COMMIT`/`ROLLBACK`) and indexed filtering before you add specialized vector stores in `M04`.
5. **Secret Hygiene & Reproducible Delivery** keeps API keys out of Git history, Docker layers, and JSON logs.
6. **Baselines, Leakage Discipline & Calibration** ensures that when you measure a model, classifier, or LLM judge, the numbers actually reflect unseen production traffic.

**Where the analogy breaks:** A clean pre-flight check proves your **engineering plumbing and measurement hygiene** are sound; it does *not* teach LLM token physics (`M01`), prompt structure (`M02`), retrieval grounding (`M04`), or agent safety (`M08`). Passing `M00` simply means you are ready to learn those AI-specific layers without tripping over avoidable infrastructure bugs.

Now let us examine the concrete engineering mechanics behind each of those six circuit breakers.

---

## 4. Concepts and mechanics

### 4.1 Python 3.12+ Packaging, Typing, and Testing
- **Why `pyproject.toml` matters:** Modern Python replaces scattered `requirements.txt` files and ad-hoc `setup.py` scripts with a single declarative [pyproject.toml](./pyproject.toml) (PEP 621). It locks `requires-python = ">=3.12"`, separates runtime dependencies from optional groups (such as `[ml]` or `[dev]`), and stores `[tool.pytest.ini_options]` and `[tool.ruff]` settings in one place.
- **Virtual environments (`uv` or `venv`):** Never install project packages into your global OS Python. Isolate every project in `.venv/` so dependency upgrades in one repo cannot break another.
- **Idiomatic Python 3.12+ typing:** Use native built-in generics (`dict[str, Any]`, `list[str]`), union syntax (`float | None`), `@dataclass(frozen=True)` or Pydantic `BaseModel` for boundary contracts, and `typing.Protocol` for structural interfaces (duck typing checked statically).
- **Automated testing (`unittest` and `pytest`):** Python stdlib `unittest` via `python scripts/verify-labs.py` is the repository verification standard across all modules (`M00`–`M14`), running anywhere with zero third-party packages; `pytest` is optional for extended local workflows. Both rely on deterministic, offline unit tests (`mock`/loopback) separated from live paid API integration tests.

### 4.2 HTTP, REST Status Taxonomy, Timeouts, and SSE Framing
Every hosted AI call is an HTTP request over TLS. Three mechanics trip up experienced engineers transitioning to LLM APIs:
1. **Explicit timeouts (`connect` vs. `read` vs. total):** An LLM generation call can take 2–30+ seconds to return the first token or finish streaming. If you omit timeouts, a stalled socket leaks a worker indefinitely. Conversely, if you use a single tiny total timeout on a slow valid generation, you abort healthy work and trigger duplicate retries.
2. **Status code semantics beyond "retry all 4xx/5xx":**
   - `200 OK` / `202 Accepted` (async job started): Success.
   - `400 Bad Request` / `401 Unauthorized` / `403 Forbidden` / `422 Unprocessable Entity`: Deterministic client/auth/schema failure—**never retry** without changing the payload or credentials.
   - `429 Too Many Requests`: Can mean either **transient quota throttling** (respect `Retry-After` header with jittered backoff) **or** a hard **billing/spend cap** (for example, Anthropic's `enforced_spend_limit_reached`, which has no `Retry-After` and fails immediately on retry until billing limits change—covered deeply in [M09 Observability & SRE](../../09-OBSERVABILITY-AND-SRE/README.md)).
   - `500`–`504` and `529` (Overloaded): Transient server/capacity errors—retryable with exponential backoff and a retry budget.
3. **Server-Sent Events (SSE) framing:** Streaming LLM APIs return `text/event-stream` lines shaped as:
   ```text
   event: content_block_delta
   data: {"delta": {"text": "Hello"}}

   ```
   Frames are separated by blank lines (`\n\n`), lines starting with `:` are comments/keep-alives, and JSON payloads arrive inside `data:` lines. Parsers must buffer incomplete lines across TCP chunks rather than assuming one HTTP chunk equals one complete JSON object.

### 4.3 Bounded `asyncio` Concurrency and Cancellation
Python `asyncio` runs cooperative coroutines on a single-threaded event loop—ideal for I/O-bound workloads like parallel LLM, embedding, or database calls. The classic production mistake is launching an unbounded `asyncio.gather(*(call(x) for x in items))` over 1,000 items.

```mermaid
---
config:
  fontFamily: "Arial, sans-serif"
---
sequenceDiagram
    participant C as "Worker Batch<br/>(1,000 Tasks)"
    participant S as "asyncio.Semaphore<br/>(max=8)"
    participant W as "asyncio.wait_for<br/>(timeout)"
    participant API as "Upstream LLM API"

    C->>S: acquire() slot 1..8
    S-->>C: Slot granted (8 in-flight max)
    C->>W: await call(doc_1)
    W->>API: POST /v1/messages
    API-->>W: 200 OK (stream complete)
    W-->>C: Result returned
    C->>S: release() in finally

    C->>S: acquire() slot for doc_9
    S-->>C: Slot granted
    C->>W: await call(doc_9)
    W->>API: POST /v1/messages
    Note over W,API: Upstream socket stalls<br/>past deadline
    W--xC: Raises TimeoutError<br/>(cancels coroutine)
    C->>S: release() in finally<br/>(slot freed for doc_10)
```

- **`asyncio.Semaphore(N)`** limits concurrent in-flight requests so you stay below upstream rate limits and connection pool caps.
- **`asyncio.wait_for(coro, timeout=...)`** enforces a per-task deadline and raises `TimeoutError` (cancelling the inner coroutine) if a single call hangs. Always decrement counters or release resources in `finally:` blocks because `CancelledError` can fire at any `await`.
- **Backpressure:** When callers enqueue work faster than the semaphore drains, bound your queue (`asyncio.Queue(maxsize=...)`) and return `429` or `503` upstream instead of growing memory without bound.

### 4.4 Relational Data, Transactions, Indexes, and JSON
Before reaching for distributed graph or vector databases, verify you can model relational + semi-structured state cleanly:
- **Foreign keys & B-tree indexes:** Enable foreign keys (`PRAGMA foreign_keys = ON;` in SQLite; enforced by default in PostgreSQL) and index high-selectivity filter columns such as `tenant_id` so multi-tenant queries do not degrade into full table scans.
- **Atomic transactions:** Wrap multi-table writes (such as inserting a parent `documents` record and child `chunks` rows) inside a transaction (`with conn:` in Python `sqlite3`). If any statement raises an exception, the entire transaction rolls back cleanly with zero orphaned rows.
- **JSON inside SQL (`json_extract` / `JSONB`):** Store flexible metadata alongside typed relational columns, querying fields with `json_extract(col, '$.key')` in SQLite or `JSONB` operators/GIN indexes in PostgreSQL.

### 4.5 Software Delivery & Secret Hygiene
- **Never commit secrets:** Keep `.env` files in `.gitignore`, inject keys via environment variables or secret managers, and fail fast at startup if required configuration is missing.
- **Redact logs at the formatter boundary:** Upstream HTTP exceptions often echo request headers or API keys in debug strings. Apply a centralized redaction filter (masking `sk-ant-...`, `sk-...`, `Bearer ...`) inside your structured JSON log formatter so every logger in the process is protected automatically.
- **Reproducible CI & containers:** Pin base images, run `python -m py_compile` and `unittest`/`pytest` in CI on every commit, and inspect `git diff` for accidental secret additions or unpinned dependencies.

Concrete baseline delivery files for any Python 3.12+ AI service:

1. **`.gitignore` (exclude local environments, secrets, and caches):**
   ```gitignore
   .venv/
   .env
   .env.*
   __pycache__/
   *.pyc
   .pytest_cache/
   ```
2. **Minimal `Dockerfile` (pinned Python 3.12 slim image, non-root execution):**
   ```dockerfile
   FROM python:3.12-slim
   WORKDIR /app
   COPY pyproject.toml ./
   RUN pip install --no-cache-dir .
   COPY . .
   RUN useradd --create-home appuser
   USER appuser
   CMD ["python", "00-LEARNING-GUIDE/Prerequisite-Bridge/diagnostic_check.py"]
   ```
3. **GitHub Actions CI (`.github/workflows/ci.yml`):**
   ```yaml
   name: diagnostic-ci
   on: [push, pull_request]
   jobs:
     test:
       runs-on: ubuntu-latest
       steps:
         - uses: actions/checkout@v4
         - uses: actions/setup-python@v5
           with:
             python-version: "3.12"
         - run: python -m py_compile 00-LEARNING-GUIDE/Prerequisite-Bridge/diagnostic_check.py
         - run: python -m unittest discover -s 00-LEARNING-GUIDE/Prerequisite-Bridge/tests -t 00-LEARNING-GUIDE/Prerequisite-Bridge -v
   ```

### 4.6 Applied ML Diagnostics: Baselines, Leakage, Metrics & Calibration
Even if you primarily call foundation models, AI engineers still build triage classifiers, intent routers, thresholded guardrails, and evaluation harnesses. Three foundational rules prevent most evaluation illusions:

1. **Always beat a simple baseline first:**
   Google's *Rules of Machine Learning* Rule #1 is explicit: if a simple heuristic, regex, or majority-class rule gets you 90% of the value, ship and measure it first. Every ML classifier or LLM workflow must prove measurable lift over a trivial baseline (majority class, keyword rule, or BM25) on the exact same test split.
2. **Prevent data and preprocessing leakage:**
   - **Train / Validation / Test separation:**
     - *Train* fits model weights, scalers, encoders, and thresholds.
     - *Validation* tunes hyperparameters, prompt/threshold choices, and probability calibration.
     - *Test* runs **once** at the end for an unbiased estimate—never tune thresholds on the test set.
   - **Preprocessing leakage:** Calling `scaler.fit_transform(X_all)` before `train_test_split()` leaks test distribution statistics (mean, variance, vocabulary IDF weights) into training. Wrap all preprocessing inside `sklearn.pipeline.Pipeline` (or compute stats strictly on `train`, then apply to `val`/`test`).
   - **Group & temporal leakage:** If one customer account or support ticket appears in both train and test (for example, multiple chunks from the same document or multiple turns from one user), random splitting leaks identity. Split by **group ID** (`GroupKFold`) or **time** (`TimeSeriesSplit`) when production traffic arrives chronologically.

| Failure Vector | Before (Leaky Evaluation) | After (Leakage-Safe Pipeline) | Why Production Scores Diverge |
|---|---|---|---|
| **Feature Scaling / TF-IDF** | `StandardScaler().fit_transform(X_all)` before `train_test_split` | Split first, then `Pipeline([("scaler", StandardScaler()), ...])` | Test mean/variance or vocabulary IDF leaked into training, inflating offline F1 |
| **Repeat Entities / Threads** | Random `train_test_split` across rows from the same `account_id` | `GroupKFold` / `GroupShuffleSplit(groups=account_id)` | Model memorizes account-specific quirks instead of generalizable signal |
| **Chronological Drift** | Random shuffle on time-ordered claims or support tickets | `TimeSeriesSplit` (train on past, validate on future) | Future outcomes and seasonal spikes leak backward into training folds |
| **Threshold Tuning** | Sweeping decision cutoff `>= 0.85` directly on `X_test` | Tune cutoff and `CalibratedClassifierCV` on `val` only; run `test` once | Overfits threshold to test noise; fails when live class mix shifts |

3. **Choose metrics for imbalanced reality & calibrate probabilities:**
   - **Accuracy traps:** If only 5% of claims are fraudulent, predicting "not fraud" 100% of the time yields **95% accuracy** and **0.0 F1**. Measure **Precision** ($TP / (TP + FP)$, how often positive alerts are right), **Recall** ($TP / (TP + FN)$, how many real positives you caught), and **F1** (harmonic mean).
   - **Probability calibration (`CalibratedClassifierCV` & Brier score):** Raw classifier scores—and LLM verbalized confidence scores—are often overconfident (predicting `0.95` when actual empirical frequency is `0.65`). If downstream code routes human reviews at `confidence >= 0.85`, uncalibrated scores silently misroute traffic. Calibration adjusts predicted probabilities on held-out folds (`CalibratedClassifierCV` in `scikit-learn`) and is scored by **Brier score** ($\frac{1}{N}\sum (p_i - y_i)^2$, lower is better) and reliability curves.

*Sources: `SRC-028`, `SRC-029`.*

With these core mechanics established, let us translate them into concrete Python 3.12+ patterns and verify them against the standalone diagnostic harness.

---

## 5. Engineering patterns and implementation

### Recommended Python 3.12+ patterns

1. **Environment & dependency isolation:**
   ```bash
   # Using uv (fast, reproducible) or standard venv
   python -m venv .venv
   # Windows PowerShell: .venv\Scripts\Activate.ps1
   # Linux/macOS: source .venv/bin/activate
   python -m pip install --upgrade pip
   ```
   To install only the stdlib diagnostic, zero packages are needed. To install the full curriculum stack defined in [pyproject.toml](./pyproject.toml) (including `scikit-learn` for `Pipeline` / `CalibratedClassifierCV` exercises), run `pip install -e "00-LEARNING-GUIDE/Prerequisite-Bridge[ml,dev]"`.

2. **Leakage-safe `scikit-learn` Pipeline + Calibration pattern:**
   When you install the `[ml]` extra (`scikit-learn>=1.5,<2`), wrap every preprocessing step inside `Pipeline` and calibrate probabilities via cross-validation rather than fitting scalers on the full dataset (`SRC-029`):
   ```python
   # Requires optional extra: pip install "scikit-learn>=1.5,<2"
   from sklearn.calibration import CalibratedClassifierCV
   from sklearn.linear_model import LogisticRegression
   from sklearn.metrics import brier_score_loss, classification_report
   from sklearn.model_selection import GroupShuffleSplit, train_test_split
   from sklearn.pipeline import Pipeline
   from sklearn.preprocessing import StandardScaler

   def train_calibrated_classifier(X, y, groups=None):
       if groups is not None:
           gss = GroupShuffleSplit(n_splits=1, test_size=0.25, random_state=42)
           train_idx, test_idx = next(gss.split(X, y, groups=groups))
           X_train, X_test = X[train_idx], X[test_idx]
           y_train, y_test = y[train_idx], y[test_idx]
       else:
           X_train, X_test, y_train, y_test = train_test_split(
               X, y, test_size=0.25, stratify=y, random_state=42
           )
       base_pipeline = Pipeline([
           ("scaler", StandardScaler()),
           ("clf", LogisticRegression(max_iter=1000)),
       ])
       calibrated = CalibratedClassifierCV(base_pipeline, method="sigmoid", cv=5)
       calibrated.fit(X_train, y_train)
       probs = calibrated.predict_proba(X_test)[:, 1]
       preds = (probs >= 0.5).astype(int)
       return {
           "brier": brier_score_loss(y_test, probs),
           "report": classification_report(y_test, preds, output_dict=True),
       }
   ```

3. **Pure-Python diagnostic harness design ([diagnostic_check.py](./diagnostic_check.py)):**
   - **Typed config boundary (`ServiceConfig`):** Validates non-empty `api_key`, positive `timeout_seconds`, and `max_concurrency >= 1` in `__post_init__`.
   - **Retryable vs. fatal HTTP taxonomy (`classify_http_status`):** Separates `429` with `enforced_spend_limit_reached` (fatal until billing intervention) from `429` quota throttling (retryable after `Retry-After`) and `529` overload.
   - **Bounded async worker (`run_bounded_tasks`):** Combines `asyncio.Semaphore` + `asyncio.wait_for` + `try/finally` slot release.
   - **Atomic SQLite + JSON (`check_sqlite_and_json`):** Enforces `PRAGMA foreign_keys = ON`, B-tree index on `tenant_id`, automatic rollback on `IntegrityError`, and `json_extract` filtering.
   - **Centralized secret redaction (`JsonRedactingFormatter`):** Strips `sk-ant-...`, `sk-...`, and `Bearer ...` tokens before JSON serialization.
   - **Self-contained ML leakage & calibration probe (`compare_leakage_vs_pipeline`):** Compares a majority-class baseline (`0.0` F1 despite `85%` accuracy), a clean train-only scaler/threshold pipeline, a leaky global-fit evaluator, and raw vs. calibrated Brier scores—with zero third-party dependencies.

### Worked example
Run the standalone diagnostic harness and its `unittest` suite ([tests/test_diagnostic.py](./tests/test_diagnostic.py)) directly from the repository root:

```bash
python 00-LEARNING-GUIDE/Prerequisite-Bridge/diagnostic_check.py
python -m unittest discover -s 00-LEARNING-GUIDE/Prerequisite-Bridge/tests -t 00-LEARNING-GUIDE/Prerequisite-Bridge -v
```

**Exact expected output (verified on Python 3.14.7; compatible with Python 3.12+):**

```text
=== M00 Prerequisite Bridge — Readiness Report ===
[PASS] 1. Python 3.12+ & Typing: Python 3.14.7 (OK); typed JSON round-trip=OK
[PASS] 2. HTTP, Timeouts & SSE: status_200=True, timeout_enforced=True, 429_distinction=True, sse_frames=2
[PASS] 3. Bounded Async Concurrency: completed=5/6, timed_out=1, max_inflight=2<=2
[PASS] 4. Data, SQL & JSON: atomic_rollback=True, join_json_rows=1, docs_after_rollback=1
[PASS] 5. Software Delivery & Secret Hygiene: missing_env_rejected=True, log_redacted=True
[PASS] 6. Applied ML & Leakage Literacy: baseline_f1=0.0 (acc=0.85), clean_f1=0.4571, brier_raw=0.2484->cal=0.1215
Overall M00 Readiness: PASS
```

Notice what Area 6 proves empirically:
- Predicting all negatives (`0`) yields **85% accuracy** (`0.85`) but **0.0 F1**—demonstrating why accuracy misleads on imbalanced triage data.
- Fitting the scaler and threshold using all rows (`leaky_eval_f1=0.50`) overstates performance compared to the honest train-only pipeline (`clean_pipeline_f1=0.4571`) under test feature drift.
- Calibrating the overconfident sigmoid drops the Brier score from `0.2484` to `0.1215`.

Now that you have seen the diagnostic pass end-to-end, the next section compares the architectural alternatives and trade-offs for each plumbing layer.

---

## 6. Alternatives and trade-offs

### Decision guide

| Decision Area | Option A | Option B | Best When | Cost, Latency & Complexity | Reliability & Security Impact |
|---|---|---|---|---|---|
| **Python Env & Packaging** | `uv` + `pyproject.toml` | Standard `venv` + `pip` + `pyproject.toml` | `uv` for fast local/CI lockfiles; `venv`+`pip` when corporate runners restrict extra binaries | `uv` is 10–100x faster; `venv`+`pip` ships with Python | Both isolate dependencies cleanly when `.venv/` is excluded from Git |
| **HTTP Concurrency** | `asyncio` + `Semaphore` + `wait_for` | `ThreadPoolExecutor` + blocking `requests`/`httpx` | `asyncio` for high-fan-out I/O (dozens of LLM/tool calls); thread pool for small sync scripts | `asyncio` uses minimal memory per task; threads cost ~8 MB stack/thread in CPython | `asyncio` requires strict cancellation/timeout discipline; blocking calls stall the event loop |
| **Local / App Persistence** | SQLite + `json_extract` | PostgreSQL + `JSONB` (+ `pgvector` later) | SQLite for single-node local labs, CLI tools, and tests; Postgres for concurrent multi-worker web services | SQLite has zero ops cost; Postgres adds service ops but handles multi-writer concurrency | Both support ACID transactions and foreign keys; SQLite needs `PRAGMA foreign_keys=ON` per connection |
| **Baseline & Triage Strategy** | Deterministic rule / `Pipeline` classifier | Direct LLM API call | Rule/classical ML when labels are structured, latency < 20 ms, or cost must stay near zero; LLM for unstructured reasoning | Classical ML costs pennies per million rows; LLM calls cost orders of magnitude more and take 100s–1,000s of ms | Deterministic rules never hallucinate; ML needs `Pipeline` leakage guards |
| **Test Runner in Labs** | Stdlib `unittest` | `pytest` (optional) | `unittest` as the repository verification standard (`python scripts/verify-labs.py`) across `M00`–`M14`; `pytest` optionally for local runs | Both run in milliseconds; `pytest` gives richer fixtures and parametrization | `unittest` guarantees `scripts/verify-labs.py` passes in clean CI containers without third-party installs |

**Decision rules:**
1. **Never choose an LLM before checking if a deterministic rule or calibrated classical baseline solves the problem** within SLA.
2. **Never launch `asyncio.gather` without a `Semaphore` bound and per-task timeout** once fan-out exceeds 2–3 outbound API calls.
3. **Use stdlib `unittest` as the repository verification standard** (`python scripts/verify-labs.py`), with `pytest` as an optional local runner once `.venv` dependencies are installed.

*Sources: `SRC-028`, `SRC-029`.*

Understanding the right defaults is half the battle; the next section walks through the five most common failure modes when these boundaries are ignored in production.

---

## 7. Production and failure modes

### Production concerns & failure scenarios

#### Scenario 1: Unbounded `asyncio.gather` Quota Storm
- **Symptom:** A batch enrichment job works on 5 test documents in staging, then crashes with hundreds of `429` errors and socket resets when run against 500 production documents.
- **Evidence:** Application logs show 500 concurrent `POST /v1/messages` attempts within 120 ms, followed by bursts of `HTTP 429` and `TimeoutError` across the entire worker pool.
- **Root cause:** Calling `asyncio.gather(*(process(doc) for doc in docs))` without an `asyncio.Semaphore` fires all coroutines simultaneously, saturating rate limits and OS file descriptors.
- **Immediate remediation & permanent fix:** Pause the batch runner, then wrap outbound calls in `asyncio.Semaphore(max_concurrency)` combined with per-task `asyncio.wait_for` and jittered backoff on retryable `429`s.
- **Regression test & monitoring improvement:** Add a unit test asserting `max_observed_inflight <= max_concurrency` (as in `test_bounded_async_concurrency_and_timeout`); alert when `429` ratio exceeds 5% over a 5-minute window.

#### Scenario 2: Missing Socket Timeout Hanging Worker Threads
- **Symptom:** API latency p99 climbs to minutes, health checks fail, and worker pods hit memory limits without throwing any exceptions.
- **Evidence:** Thread/task dumps show workers parked inside `socket.read` waiting indefinitely on a stalled upstream proxy; zero error logs emitted.
- **Root cause:** HTTP client initialized with `timeout=None` (or a huge default like `600.0` seconds in synchronous/async wrappers without a tighter per-request SLA deadline).
- **Immediate remediation & permanent fix:** Recycle wedged workers, set explicit `(connect, read)` timeouts (or `asyncio.wait_for` deadlines) aligned to your product SLA, and verify timeouts against a deliberately slow loopback endpoint in tests.
- **Regression test & monitoring improvement:** Run a loopback `/slow` timeout test in CI (`check_http_and_sse`) and monitor `request_duration_seconds` p99 alongside active in-flight request count.

#### Scenario 3: Preprocessing / Group Leakage Inflating Classifier Scores
- **Symptom:** An email/ticket triage classifier reports 94% F1 in offline evaluation notebooks, then drops to 58% F1 in the first week of live traffic.
- **Evidence:** Inspection of training code shows `StandardScaler().fit_transform(X)` and `TfidfVectorizer().fit_transform(texts)` executed *before* `train_test_split`, and duplicate ticket threads split across train and test.
- **Root cause:** Test-set distribution stats and group-specific vocabulary leaked into the training transforms, giving the model artificial hints unavailable at inference time (`SRC-029`).
- **Immediate remediation & permanent fix:** Pull the leaky model from automated routing, refactor all transforms inside `sklearn.pipeline.Pipeline`, and enforce `GroupKFold` or chronological `TimeSeriesSplit` with a `detect_split_overlap()` assertion in CI.
- **Regression test & monitoring improvement:** Add an automated CI check asserting `len(detect_split_overlap(train_ids, val_ids, test_ids)) == 0`; track rolling production precision/recall on sampled human-reviewed items.

#### Scenario 4: Uncalibrated Confidence Routing Failures
- **Symptom:** A claims triage service auto-routes items with `score >= 0.85` to fast-track handling, yet ~30% of auto-routed items turn out to be wrong.
- **Evidence:** Reliability audit shows items scored `0.85–0.95` only achieve `0.68` empirical accuracy; Brier score is high (`> 0.22`).
- **Root cause:** Downstream business thresholds assumed raw model scores (or uncalibrated LLM confidence outputs) represented true empirical probabilities (`SRC-029`).
- **Immediate remediation & permanent fix:** Raise the human-review fallback threshold immediately, then fit `CalibratedClassifierCV` (isotonic or sigmoid/Platt scaling) on held-out validation folds and verify Brier score reduction before restoring automated thresholds.
- **Regression test & monitoring improvement:** Gate model promotion in CI on `brier_score <= threshold` on the validation set; alert when calibrated confidence buckets drift from observed outcome rates.

#### Scenario 5: Secret Leakage in Structured Logs on `401`/`429` Errors
- **Symptom:** Security scanner flags live `sk-ant-...` API keys and `Bearer` tokens inside centralized log storage.
- **Evidence:** JSON error log entries contain raw exception messages dumped from an HTTP client wrapper during a `401` credential rotation incident.
- **Root cause:** Logging `str(exc)` or request headers directly without a redaction filter in the logging formatter.
- **Immediate remediation & permanent fix:** Rotate the exposed API keys immediately, purge affected log indices, and install a centralized redacting `logging.Formatter` (`JsonRedactingFormatter`) across all handlers.
- **Regression test & monitoring improvement:** Include a unit test passing synthetic `sk-ant-...` and `Bearer ...` strings through the logger and asserting `[REDACTED]` appears and the raw secret is absent.

### Common mistakes
- **Checking Python syntax only in your head:** Skipping `python -m py_compile` and clean-venv installs hides missing imports and Python 3.12+ vs 3.10 syntax assumptions.
- **Retrying `400` or spend-cap `429` errors:** Retrying deterministic failures wastes quota, increases tail latency, and masks broken schemas or exhausted budgets.
- **Ignoring `PRAGMA foreign_keys = ON` in SQLite:** SQLite disables foreign-key enforcement by default per connection unless explicitly turned on.
- **Measuring accuracy on 95/5 imbalanced datasets:** Always pair class distribution with Precision, Recall, F1, and a majority-class baseline.

---

## 8. Claude ecosystem and current platform specifics

- **Verification Status & Date:** `GA` (`anthropic==2.14.0`, verified `2026-11-30` per `SRC-005`).
- **Why `M00` plumbing applies directly to the `anthropic` Python SDK (`SRC-005`):**
  1. **Default Timeout (`600.0` seconds) & Retries (`max_retries=2`):** The official `anthropic` Python SDK (`>=2.14.0,<3`) defaults to a generous `timeout=600.0` (10 minutes) to support long streaming outputs and retries transient errors twice (`max_retries=2`). In interactive web backends, leaving `600.0` unadjusted can tie up request workers far past your API gateway's 30–60 second SLA—pass explicit per-client or per-call `timeout=` values matching your service budget.
  2. **No `Idempotency-Key` on `/v1/messages` (`SRC-005`):** Unlike payment APIs, Anthropic's `/v1/messages` does not deduplicate retries via an `Idempotency-Key` header. Your application layer (taught in [M05 Tools, API & MCP](../../05-TOOLS-API-AND-MCP/README.md)) must handle timeout/retry side effects carefully.
  3. **Built-in OpenTelemetry Tracing (`SRC-005`):** `anthropic>=2.0` ships built-in OTel tracing by default—relevant in `M09` so you do not accidentally emit duplicate spans.
  4. **Environment Secret Hygiene:** The SDK reads `ANTHROPIC_API_KEY` from the environment automatically; never pass hardcoded keys in source code or print client debug dumps unfiltered.

### Cloud Parity Matrix (M00 Environment & Client Setup)

| Platform Surface | Python Package / Auth Mechanism | Default Timeout & Retry Behavior | M00 Setup Notes |
|---|---|---|---|
| **Anthropic First-Party API** (`platform.claude.com`) | `anthropic>=2.14.0,<3`; `ANTHROPIC_API_KEY` env var | `timeout=600.0`, `max_retries=2` (`SRC-005`) | Simplest local setup; verify `429` spend-cap vs. quota handling |
| **Amazon Bedrock** | `anthropic[bedrock]` or `boto3`; AWS IAM / STS credentials (`AWS_REGION`) | Controlled by `botocore.config.Config(read_timeout=..., retries=...)` or Anthropic Bedrock client | Configure explicit AWS region & IAM least-privilege role; payload limits differ from 1st-party (`M05`/`M13`) |
| **Google Vertex AI** | `anthropic[vertex]`; Google ADC (`GOOGLE_APPLICATION_CREDENTIALS`, project, region) | Client HTTP timeout + regional endpoint availability | Verify project quota and region selection before `M01` labs (`M05`/`M13`) |
| **Microsoft Foundry** | `anthropic[foundry]` / Azure Entra ID or key env config | Azure SDK / client HTTP timeout settings | Endpoint-specific feature exclusions exist (`400` on unsupported betas—covered in `M05`) |

---

## 9. Hands-on exercises

### 9.1 Beginner warm-up
- **Setup & Goal:** Verify your local Python 3.12+ environment and run the zero-dependency diagnostic harness.
  ```bash
  python --version
  python 00-LEARNING-GUIDE/Prerequisite-Bridge/diagnostic_check.py
  python 00-LEARNING-GUIDE/Prerequisite-Bridge/diagnostic_check.py --json
  ```
- **Acceptance criteria & expected output:** `python --version` reports `3.12` or higher, exit code is `0`, and all six areas report `[PASS]` with `"all_passed": true` in JSON mode.

### 9.2 Core implementation exercise
- **Setup & Goal:** Extend `diagnostic_check.py` (in a local scratch copy or new test case in your own fork) to add a **group-aware split validator** `check_group_leakage(records: list[tuple[str, float, int]])` that groups rows by `account_id` *before* splitting 80/20 into train and test, then proves `detect_split_overlap()` returns an empty set even when an account has multiple rows.
- **Acceptance criteria, test instructions & solution rubric:**
  - *Pass (4–5/5):* Multiple rows for the same `account_id` never span train and test; unit test passes under `python -m unittest`.
  - *Partial (2–3/5):* Shuffles rows randomly before slicing, allowing the same `account_id` into both splits.
  - *Fail (0–1/5):* Crashes or fails to assert zero overlap.

### 9.3 Debugging or failure exercise
- **Broken artifact / failure symptom:** A teammate wrote this snippet to normalize and evaluate a classifier:
  ```python
  from sklearn.preprocessing import StandardScaler
  from sklearn.model_selection import train_test_split
  from sklearn.linear_model import LogisticRegression

  X_scaled = StandardScaler().fit_transform(X_all)
  X_train, X_test, y_train, y_test = train_test_split(X_scaled, y_all, test_size=0.2)
  model = LogisticRegression().fit(X_train, y_train)
  print("Test accuracy:", model.score(X_test, y_test))
  ```
  Production accuracy dropped 18 points compared to `model.score(X_test, y_test)`.
- **Diagnosis & fix rubric:**
  - Identify **two** distinct defects: (1) `StandardScaler().fit_transform(X_all)` leaked `X_test` mean/variance into `X_train`, and (2) `model.score()` reports raw accuracy on potentially imbalanced classes without Precision/Recall/F1 or a majority-class baseline.
  - Fix by splitting *first*, wrapping `StandardScaler` + `LogisticRegression` inside `Pipeline`, and evaluating F1/Brier against a baseline (`SRC-028`, `SRC-029`).

### 9.4 Architecture decision exercise
- **Constraints & SLA:** Your team must process 2,000 customer support tickets overnight via an external REST classification endpoint capped at 20 concurrent requests and 500 ms per-ticket timeout, persisting results into a local single-node store with metadata filtering.
- **Required ADR / trade-off rubric:** Write a 1-page ADR justifying:
  1. Why `asyncio` + `Semaphore(20)` + `asyncio.wait_for(..., 0.5)` beats unbounded `gather` or 200 OS threads.
  2. Why a majority-class/regex baseline is benchmarked before paying for external API calls (`SRC-028`).
  3. How SQLite (`PRAGMA foreign_keys = ON`, indexed `tenant_id`, atomic transactions) vs. PostgreSQL is chosen under single-node vs. multi-worker constraints.
  4. How `429` retry-after vs. `400` vs. spend-cap errors are handled without logging API keys.

### 9.5 Stretch challenge
- **Extended production constraint:** Create a clean `.venv`, install the `[ml,dev]` optional extras from [pyproject.toml](./pyproject.toml), and write a standalone `pytest` benchmark script comparing an uncalibrated `Pipeline([StandardScaler(), LogisticRegression()])` against `CalibratedClassifierCV(..., method="sigmoid", cv=5)` on a synthetic imbalanced dataset (10% positive rate). Assert that (a) zero split overlap exists, (b) F1 beats the majority-class baseline, and (c) calibrated Brier score improves over or matches the uncalibrated model.
- **Validation criteria:** `pytest` exits `0` with deterministic seed and zero hardcoded API keys.

### Completion gate
Confirm all 7 module completion criteria before moving to [M01 LLM Foundations](../../01-LLM-FOUNDATIONS/README.md):
1. Explain train/test leakage, baselines, bounded concurrency, and HTTP `429`/`529` semantics in plain language.
2. Run Python 3.12+ typed configs and [pyproject.toml](./pyproject.toml) packaging cleanly.
3. Pass `python -m py_compile` and `python -m unittest discover` on [tests/test_diagnostic.py](./tests/test_diagnostic.py).
4. Diagnose all five production failure modes (concurrency stampede, hung socket, preprocessing leakage, uncalibrated routing, secret log leak).
5. Write the Section 9.4 ADR covering concurrency, baseline, storage, and error handling.
6. Complete Section 12 Knowledge Check and Scenarios without notes.
7. Save your Skills-Gap Report (`python diagnostic_check.py --json`) showing `all_passed: true` and list any areas needing targeted review during `M01`–`M05`.

---

## 10. Certification lens

### Developer certification lens (`CCDV-F` / `CCDV-P`)
`M00` is not an exam domain by itself, yet failing `M00` fundamentals causes avoidable misses across both `CCDV-F` and `CCDV-P` ([CERTIFICATION-PREP/README.md](../../CERTIFICATION-PREP/README.md)):
- **SDK Timeout & Retry Mechanics (`SRC-005`):** Knowing that `anthropic` defaults to `timeout=600.0` and `max_retries=2`, and recognizing when *not* to retry (`400`, `401`, `429` `enforced_spend_limit_reached`) versus when to back off (`429` quota, `529` overload).
- **Bounded Concurrency & Async Hygiene:** Diagnosing why batch scripts hit rate-limit cascades when `asyncio.gather` lacks a `Semaphore`.
- **Secret & Log Safety:** Identifying `sk-ant-...` exposure in debug traces and enforcing environment-variable injection + redaction.
- **Baseline & Leakage Rigor (`SRC-028`, `SRC-029`):** Spotting evaluation flaws in code snippets (global scaling before split, accuracy on imbalanced sets, uncalibrated routing thresholds).

### Architect certification lens (`CCAR-P`)
From an architecture perspective (`CCAR-P`), `M00` enforces three high-leverage solution-design principles:
- **Deterministic / Classical First (`SRC-028`):** Justifying why a rule engine or lightweight calibrated classifier handles structured high-volume triage cheaper and faster than an LLM—a recurring trade-off in `CCAR-P` Solution Design.
- **Data Integrity & Reproducibility (`SRC-029`):** Requiring group/temporal split policies, zero-leakage pipelines, and probability calibration before trusting confidence thresholds in human-in-the-loop workflows.
- **Blast-Radius Control:** Sizing concurrency bounds, timeouts, and transactional boundaries across distributed dependencies before scaling traffic.

---

## 11. Summary and refresher

- **Key takeaways:**
  - `M00` proves your Python 3.12+, HTTP/SSE, bounded `asyncio`, SQL/JSON, secret hygiene, and applied ML measurement foundations are solid before adding LLMs.
  - Always test a simple baseline first (`SRC-028`), fit preprocessing only on training folds (`SRC-029`), use Precision/Recall/F1 on imbalanced data, and calibrate probabilities before thresholding (`SRC-029`).
  - Never run unbounded `asyncio.gather()`, never omit socket/task timeouts, never retry `400`/spend-cap `429`s, and never log raw secrets.
- **Rules of thumb & decision checklist:**
  - [ ] Python `>=3.12` active inside isolated `.venv` defined by `pyproject.toml`.
  - [ ] Explicit timeouts on every HTTP client and `asyncio.Semaphore` + `wait_for` on every batch fan-out.
  - [ ] `PRAGMA foreign_keys = ON` (SQLite) and atomic `with conn:` transactions for multi-table writes.
  - [ ] Centralized secret redaction in JSON log formatters.
  - [ ] Train/val/test split *before* scaling/encoding, plus baseline F1 and Brier calibration checks.
- **Common traps:** Relying on accuracy for rare-event detection; scaling full datasets before CV; treating `anthropic`'s `600.0s` default timeout as an interactive web SLA; assuming all `429` responses are retryable quota limits.

*Sources: `SRC-005`, `SRC-028`, `SRC-029`.*

### Resources

| Source ID | Title & Owner | Canonical URL | Tier | Version / Status & Date Checked | Why It Matters for M00 |
|---|---|---|---|---|---|
| `SRC-005` | `anthropic-sdk-python` (`anthropic` `2.14.0`) — Anthropic | https://pypi.org/project/anthropic/2.14.0/ | T1 | `v2.14.0` GA (`2026-11-30`) | Documents Python SDK defaults (`timeout=600.0`, `max_retries=2`), built-in OTel tracing, and `/v1/messages` retry behavior |
| `SRC-028` | *Rules of Machine Learning* — Google | https://developers.google.com/machine-learning/guides/rules-of-machine-learning | T1 | Living Guide (`2026-11-30`) | Establishes baseline-first discipline ("start without ML / simple baselines first") and production ML pipeline sanity checks |
| `SRC-029` | *Common pitfalls, Cross-validation & Probability calibration* — `scikit-learn` | https://scikit-learn.org/stable/modules/pitfalls.html | T1 | Stable (`2026-11-30`) | Authoritative guide to `Pipeline` leakage prevention, temporal/group CV splitting, and `CalibratedClassifierCV` |

---

## 12. Knowledge check and Q&A

### Questions (12 mixed original items)

**Q1 (Objective 1 — Conceptual):**
Why does calling `StandardScaler().fit_transform(X)` before `train_test_split(X, y)` invalidate your test evaluation?
- A. `StandardScaler` modifies `y` labels in place, causing label noise.
- B. The scaler computes mean and standard deviation using test rows, leaking test distribution information into training.
- C. `train_test_split` refuses to accept floating-point arrays returned by `StandardScaler`.
- D. Standardizing features before splitting slows down gradient convergence during inference.

**Q2 (Objective 4 — Select Best Option):**
You are evaluating an insurance-claim fraud detector where only 2% of incoming claims are fraudulent. A baseline model that predicts `0` (not fraud) on every claim achieves **98% accuracy**. Which metric pair gives the clearest signal on whether a new model actually helps?
- A. Raw accuracy and training loss.
- B. Precision/Recall (or F1) plus Brier score calibration against the majority-class baseline.
- C. ROC-AUC on the training split only.
- D. Mean absolute error on predicted class labels `0` and `1`.

**Q3 (Objective 3 — Diagnose Artifact):**
Examine this async helper:
```python
async def fetch_all(urls: list[str]) -> list[str]:
    return await asyncio.gather(*(fetch_one(u) for u in urls))
```
When `urls` grows from 5 items in unit tests to 1,200 items in production, the job fails with `429` bursts and OS `Too many open files` errors. What is the cleanest structural fix?
- A. Replace `asyncio.gather` with sequential `for u in urls: await fetch_one(u)`.
- B. Wrap `fetch_one` inside an `asyncio.Semaphore(max_concurrency)` and `asyncio.wait_for(..., timeout=...)`, tracking failures cleanly.
- C. Increase `ulimit` to 100,000 and add `time.sleep(0.01)` inside the list comprehension.
- D. Wrap the single `asyncio.gather` call in a `try/except Exception:` block and retry the entire 1,200-item batch immediately.

**Q4 (Objective 5 — Diagnose Artifact):**
Your HTTP classifier receives `HTTP 429` with JSON body `{"error": {"type": "enforced_spend_limit_reached"}}` and no `Retry-After` header. What should your client do?
- A. Retry with exponential backoff up to 10 times because all `429` responses are transient rate limits.
- B. Fail fast without retrying, alert operations/billing, and surface a controlled error.
- C. Switch the HTTP method from `POST` to `GET` and retry once.
- D. Strip the `Authorization` header and retry anonymously.

**Q5 (Objective 4 — Conceptual):**
A support-routing classifier predicts probability `0.92` for "Route to Tier 1 Auto-Resolve," yet an audit of 500 items in the `0.90–0.95` bucket finds only 64% were actually Tier 1 resolvable. What is the root problem and standard fix (`SRC-029`)?
- A. Class imbalance; fix by lowering the batch size.
- B. Poorly calibrated probabilities; fix by fitting `CalibratedClassifierCV` on held-out folds and verifying lower Brier score.
- C. SQLite foreign key violation; fix by disabling `PRAGMA foreign_keys`.
- D. Underfitting; fix by removing the train/test split so the model sees 100% of rows.

**Q6 (Objective 1 — Select Best Option):**
A customer support dataset contains 4,000 message chunks generated from 400 support tickets (`ticket_id`). You randomly split the 4,000 chunks 80/20 into train and test. What risk does this introduce?
- A. Group leakage: chunks from the same `ticket_id` appear in both train and test, letting the model memorize ticket-specific phrasing.
- B. Temporal underflow: SQLite cannot index `ticket_id` strings longer than 8 characters.
- C. SSE framing errors when streaming chunks over HTTP.
- D. `asyncio.Semaphore` deadlock when loading chunks concurrently.

**Q7 (Objective 3 — Diagnose Artifact):**
In Python's `sqlite3`, you execute:
```python
conn = sqlite3.connect("app.db")
conn.execute("INSERT INTO chunks (chunk_id, doc_id) VALUES ('c1', 'nonexistent-doc')")
conn.commit()
```
Even though `chunks.doc_id` declares `FOREIGN KEY (doc_id) REFERENCES documents(doc_id)`, the insert succeeds without error. Why?
- A. SQLite ignores `FOREIGN KEY` clauses unless `PRAGMA foreign_keys = ON;` is executed on that connection.
- B. `conn.commit()` automatically creates missing parent rows in `documents`.
- C. `FOREIGN KEY` constraints only apply to `INTEGER` columns, not `TEXT`.
- D. `sqlite3` requires `asyncio` to validate constraints.

**Q8 (Objective 5 — Diagnose Artifact):**
Review this structured log record captured during a `401` outage:
`{"level": "ERROR", "msg": "Request failed for key sk-ant-api03-live987654"}`
Which safeguard failed, and where should the permanent fix live?
- A. `pyproject.toml` version pinning failed; pin `pydantic` to fix log output.
- B. Secret redaction at the logging formatter boundary failed; attach a centralized redacting `logging.Formatter` masking API key and `Bearer` patterns.
- C. `asyncio.wait_for` timeout was too short; raise it to `600.0`.
- D. `CalibratedClassifierCV` leaked the API key during cross-validation.

**Q9 (Objective 2 — Compare):**
Why does Google's *Rules of Machine Learning* (`SRC-028`) recommend shipping a simple heuristic or deterministic baseline before training a complex ML model or calling an LLM?
- A. Deterministic baselines always have higher recall than neural models on every task.
- B. Baselines verify your end-to-end data pipeline, labels, and metrics work while setting a quantitative bar any complex model must beat.
- C. Python `pyproject.toml` cannot install `anthropic` until a regex baseline exists.
- D. Baselines eliminate the need for a held-out test set.

**Q10 (Objective 6 — Explain Your Choice):**
You are deploying an interactive Python web API that wraps the `anthropic` `2.14.0` Python SDK (`SRC-005`) behind a load balancer with a 30-second gateway timeout. Why should you explicitly override the SDK's default `timeout=600.0`?
- A. `timeout=600.0` causes the SDK to disable TLS verification.
- B. If an upstream call stalls, a 600-second client timeout holds your web worker open for up to 10 minutes—long after the 30-second gateway already dropped the user's connection—exhausting worker capacity.
- C. Setting `timeout=600.0` converts `400` errors into `429` errors.
- D. The SDK rejects `messages.parse()` unless `timeout` is under 30 seconds.

**Q11 (Objective 3 — Conceptual):**
While reading an SSE stream from an AI API, your client calls `json.loads(chunk)` directly on every TCP read buffer and intermittently raises `JSONDecodeError`. Why?
- A. SSE streams use XML rather than JSON.
- B. Network chunks do not align with SSE `event:` / `data:` frame boundaries; a parser must accumulate lines until a blank line (`\n\n`) and strip the `data:` prefix before decoding JSON.
- C. `json.loads()` only supports Python 3.11 and earlier.
- D. SSE streams compress every second chunk with gzip automatically.

**Q12 (Objective 2 — Compare):**
Why does `M00`'s diagnostic harness ([diagnostic_check.py](./diagnostic_check.py)) use Python stdlib `unittest` instead of requiring `scikit-learn` and `anthropic` to run?
- A. `unittest` runs faster than `pytest` on GPU clusters.
- B. A diagnostic readiness gate must execute deterministically in any clean Python 3.12+ environment (including offline CI) to prove core plumbing works before installing heavy domain packages.
- C. `pytest` does not support Python 3.12+ type annotations.
- D. `scikit-learn` cannot run on Windows.

---

### Scenario practice (3 graduated scenarios: Easy -> Medium -> Hard)

#### Scenario A (Easy): Broken Diagnostic Environment & Secret Leak
A developer clones the repo on a laptop running Python 3.10, hardcodes `ANTHROPIC_API_KEY = "sk-ant-prod-..."` at the top of a test script to "save time," and runs `python diagnostic_check.py`.
- **Question:** Identify all three readiness violations and specify the exact remediation sequence before starting `M01`.

#### Scenario B (Medium): Misleading Offline Accuracy on Time-Ordered Claims
An engineer builds a binary claim-escalation classifier using data from January–June. They compute global TF-IDF + `StandardScaler` across all 6 months, run a random 80/20 `train_test_split`, report **91% accuracy** (on a 90/10 imbalanced dataset), and deploy an automated routing threshold at raw probability `>= 0.80`. In July, escalation precision collapses and manual reviewers are overwhelmed.
- **Question:** Diagnose the four compounding errors in this workflow using `SRC-028` and `SRC-029`, and describe the exact corrected pipeline and validation checks.

#### Scenario C (Hard): Overnight Enrichment Batch Outage
An async Python worker enriches 5,000 legal records overnight against a rate-limited REST API (`200 RPM`, `30s` gateway SLA). The worker uses `asyncio.gather(*(enrich(r) for r in records))` with default `timeout=600.0`, retries all non-200 status codes 5 times immediately, logs full exception payloads to JSON, and writes each record's parent row and child tags in two separate `conn.commit()` calls. Mid-run, billing hits a hard spend cap (`429` with `enforced_spend_limit_reached`), sockets hang, orphaned parent rows accumulate, and raw API keys appear in logs.
- **Question:** Trace the failure cascade across all four layers (concurrency/timeouts, HTTP error taxonomy, SQL atomicity, secret hygiene) and specify the exact architectural fixes and regression tests.

---

### Answer key & distractor rationales

#### Multiple-Choice Answer Key

1. **Correct: B**
   - *Key evidence:* `StandardScaler().fit_transform(X)` computes global $\mu$ and $\sigma$ over both train and test rows.
   - *Why B satisfies constraints:* Keeps scaling statistics strictly isolated to training data when moved inside `Pipeline` (`SRC-029`).
   - *Why distractors fail:* A is false (`StandardScaler` transforms `X`, not `y`); C is false (`train_test_split` accepts NumPy arrays); D confuses statistical leakage with optimization speed.
   - *Principle:* **Never fit any data-dependent transform before splitting.**

2. **Correct: B**
   - *Key evidence:* 2% positive class means a trivial all-zero baseline already gets 98% accuracy.
   - *Why B satisfies constraints:* Precision/Recall/F1 measure minority-class detection and Brier score checks probability reliability against the baseline (`SRC-028`, `SRC-029`).
   - *Why distractors fail:* A hides total failure on the 2% positive class; C evaluates on training data (optimistic overfitting); D treats discrete binary decisions as continuous regression without calibration.
   - *Principle:* **Evaluate imbalanced classifiers with class-sensitive metrics and beat a trivial baseline.**

3. **Correct: B**
   - *Key evidence:* Unbounded `gather` fires 1,200 concurrent requests, hitting rate limits and FD limits.
   - *Why B satisfies constraints:* `asyncio.Semaphore` bounds concurrent in-flight calls while `asyncio.wait_for` enforces per-task timeouts (`diagnostic_check.py`).
   - *Why distractors fail:* A destroys throughput unnecessarily (1,200 sequential calls); C masks the stampede and still leaks unbounded tasks; D retries the exact same stampede.
   - *Principle:* **Bound fan-out concurrency and per-task deadlines at the client boundary.**

4. **Correct: B**
   - *Key evidence:* `enforced_spend_limit_reached` indicates a billing cap, not transient throttling (`SRC-020` / `diagnostic_check.py`).
   - *Why B satisfies constraints:* Avoids useless retry storms, alerts operators, and fails cleanly.
   - *Why distractors fail:* A burns CPU/latency retrying a deterministic account block; C/D break the API contract and auth.
   - *Principle:* **Separate retryable transient errors from deterministic policy/billing errors.**

5. **Correct: B**
   - *Key evidence:* Predicted confidence (`0.92`) diverges sharply from empirical accuracy (`0.64`).
   - *Why B satisfies constraints:* `CalibratedClassifierCV` maps raw scores to empirical probabilities evaluated by Brier score (`SRC-029`).
   - *Why distractors fail:* A does not calibrate probabilities; C is unrelated SQL behavior; D creates total data leakage.
   - *Principle:* **Calibrate predicted probabilities before binding business thresholds to confidence scores.**

6. **Correct: A**
   - *Key evidence:* Multiple chunks share a `ticket_id` across random splits.
   - *Why A satisfies constraints:* Identifies group leakage and motivates `GroupKFold` (`SRC-029`).
   - *Why distractors fail:* B, C, and D invent unrelated or false mechanisms.
   - *Principle:* **Split at the entity/group boundary (`GroupKFold`), not the row/chunk boundary.**

7. **Correct: A**
   - *Key evidence:* SQLite connection opened without `PRAGMA foreign_keys = ON;`.
   - *Why A satisfies constraints:* Accurately states SQLite's per-connection foreign-key default.
   - *Why distractors fail:* B, C, and D are factually false about SQLite behavior.
   - *Principle:* **Verify database constraint enforcement explicitly in tests (`IntegrityError`).**

8. **Correct: B**
   - *Key evidence:* Raw `sk-ant-...` appeared in serialized JSON error logs.
   - *Why B satisfies constraints:* Enforces centralized redaction at the logging formatter boundary.
   - *Why distractors fail:* A, C, and D do not sanitize logged strings.
   - *Principle:* **Defense-in-depth secret redaction belongs in the shared logging formatter.**

9. **Correct: B**
   - *Key evidence:* `SRC-028` Rule #1 ("Start without ML" / simple baseline first).
   - *Why B satisfies constraints:* Captures both pipeline verification and quantitative lift measurement.
   - *Why distractors fail:* A is false (ML/LLMs often beat rules when tuned properly); C and D are false.
   - *Principle:* **Complex models must earn their operational cost against a working baseline.**

10. **Correct: B**
    - *Key evidence:* `anthropic` SDK defaults to `timeout=600.0` (`SRC-005`), vs. a 30-second gateway.
    - *Why B satisfies constraints:* Explains worker/slot exhaustion caused by mismatched client vs. gateway timeouts.
    - *Why distractors fail:* A, C, and D invent non-existent SDK behaviors.
    - *Principle:* **Align downstream client timeouts strictly inside upstream SLA budgets.**

11. **Correct: B**
    - *Key evidence:* Raw `json.loads(chunk)` fails across TCP packet splits and `event:`/`data:` lines.
    - *Why B satisfies constraints:* Describes line-buffered SSE frame parsing (`\n\n` delimiters, `data:` stripping).
    - *Why distractors fail:* A, C, and D are factually incorrect.
    - *Principle:* **Parse streaming protocols by frame delimiters, never raw socket read boundaries.**

12. **Correct: B**
    - *Key evidence:* `M00` is the pre-flight readiness gate before heavy domain installs.
    - *Why B satisfies constraints:* Explains why zero-dependency stdlib checks guarantee portable baseline verification (`scripts/verify-labs.py`).
    - *Why distractors fail:* A, C, and D are false.
    - *Principle:* **Keep bootstrap diagnostics dependency-free and deterministic.**

#### Scenario Practice Answer Key

- **Scenario A (Easy):**
  - *Three violations:* (1) Python 3.10 violates the `>=3.12` runtime requirement (`pyproject.toml`); (2) hardcoding `sk-ant-prod-...` in source risks committing production credentials to Git; (3) bypassing `.venv` isolation mixes global dependencies.
  - *Remediation:* Revoke/rotate the exposed key if saved anywhere tracked, install Python 3.12+, create `.venv`, load `ANTHROPIC_API_KEY` from `.env` (gitignored) or secret manager, and verify `python diagnostic_check.py` returns `all_passed: true`.

- **Scenario B (Medium):**
  - *Four compounding errors:* (1) Preprocessing leakage (global TF-IDF + `StandardScaler` fit on all 6 months before split, `SRC-029`); (2) random split on time-ordered data instead of chronological `TimeSeriesSplit` (`SRC-029`); (3) reporting 91% accuracy on a 90/10 imbalanced set where a dummy majority baseline already gets 90% (`SRC-028`); (4) routing at raw `0.80` without probability calibration (`CalibratedClassifierCV` + Brier score, `SRC-029`).
  - *Corrected workflow:* Benchmark a simple rule/majority baseline first; split chronologically (Jan–May train/val, June test); wrap TF-IDF + scaling + classifier inside `sklearn.pipeline.Pipeline`; calibrate on validation folds with `CalibratedClassifierCV`; gate launch on Precision/Recall/F1 and Brier score improvement over the baseline.

- **Scenario C (Hard):**
  - *Failure cascade & fixes:*
    1. **Concurrency & Timeouts:** Unbounded `asyncio.gather` + `timeout=600.0` saturated the 200 RPM limit and parked tasks for 10 minutes. *Fix:* Gate calls with `asyncio.Semaphore` sized to RPM/latency budget (e.g., 5–10) and `asyncio.wait_for(..., timeout=25.0)` inside the 30s SLA.
    2. **HTTP Error Taxonomy:** Blindly retrying all non-200 codes hammered the endpoint on `429 enforced_spend_limit_reached` and any `400`s. *Fix:* Use `classify_http_status()`—abort/alert immediately on `400`/`401`/spend-cap `429`, and apply jittered backoff only on transient `429` (`Retry-After`) or `5xx`/`529`.
    3. **SQL Atomicity:** Two separate `commit()` calls left orphaned parent rows when tag insertion failed mid-batch. *Fix:* Enable `PRAGMA foreign_keys = ON` and wrap parent + child inserts in a single `with conn:` transaction.
    4. **Secret Hygiene:** Dumping raw exception/header strings leaked `sk-ant-...` keys into JSON logs. *Fix:* Enforce `JsonRedactingFormatter` on the root logger and add a CI unit test verifying secrets are replaced with `[REDACTED]`.
