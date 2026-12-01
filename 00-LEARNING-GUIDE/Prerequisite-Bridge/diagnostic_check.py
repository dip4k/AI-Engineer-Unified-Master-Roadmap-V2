#!/usr/bin/env python3
"""M00 Prerequisite Bridge — Pure-Python 3.12+ Diagnostic Harness.

Verifies environment readiness across the six baseline areas in
00-LEARNING-GUIDE/Prerequisite-Map.md using only the Python standard library.
"""

from __future__ import annotations

import argparse
import asyncio
import dataclasses
import http.server
import json
import logging
import math
import random
import re
import sqlite3
import sys
import threading
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Protocol


class SerializableCheck(Protocol):
    """Structural contract for any diagnostic probe result."""

    area: str
    passed: bool
    summary: str


@dataclass(frozen=True)
class DiagnosticResult:
    """Outcome for a single M00 readiness area."""

    area: str
    passed: bool
    summary: str
    details: dict[str, Any]


@dataclass(frozen=True)
class ServiceConfig:
    """Typed application configuration loaded from environment mappings."""

    api_key: str
    base_url: str = "https://api.anthropic.com"
    timeout_seconds: float = 30.0
    max_concurrency: int = 4

    def __post_init__(self) -> None:
        if not self.api_key or not self.api_key.strip():
            raise ValueError("api_key must be a non-empty string")
        if self.timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be positive")
        if self.max_concurrency < 1:
            raise ValueError("max_concurrency must be >= 1")


# ---------------------------------------------------------------------------
# Area 1: Python 3.12+ Runtime & Typed Contracts
# ---------------------------------------------------------------------------


def check_python_environment(
    min_version: tuple[int, int] = (3, 12),
) -> DiagnosticResult:
    """Verify Python version >= 3.12 and typed JSON round-trip behavior."""
    current = (sys.version_info.major, sys.version_info.minor, sys.version_info.micro)
    version_ok = (sys.version_info.major, sys.version_info.minor) >= min_version

    cfg = ServiceConfig(api_key="sk-ant-test-local-only", timeout_seconds=15.0, max_concurrency=3)
    serialized = json.dumps(dataclasses.asdict(cfg))
    round_tripped = json.loads(serialized)
    round_trip_ok = (
        round_tripped["timeout_seconds"] == 15.0
        and round_tripped["max_concurrency"] == 3
    )

    passed = version_ok and round_trip_ok
    return DiagnosticResult(
        area="1. Python 3.12+ & Typing",
        passed=passed,
        summary=(
            f"Python {current[0]}.{current[1]}.{current[2]} "
            f"({'OK' if version_ok else 'TOO OLD'}); typed JSON round-trip={'OK' if round_trip_ok else 'FAIL'}"
        ),
        details={"python_version": ".".join(map(str, current)), "round_trip_ok": round_trip_ok},
    )


# ---------------------------------------------------------------------------
# Area 2: HTTP Status Handling, Timeouts & SSE Framing
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class HttpDecision:
    """Actionable classification for an HTTP API response."""

    retryable: bool
    category: str
    retry_after_seconds: float | None = None


def classify_http_status(
    status_code: int,
    headers: dict[str, str] | None = None,
    body: str = "",
) -> HttpDecision:
    """Classify REST status codes, distinguishing 429 quota vs spend caps."""
    normalized_headers = {k.lower(): v for k, v in (headers or {}).items()}
    if 200 <= status_code < 300:
        return HttpDecision(retryable=False, category="success")
    if status_code in (400, 401, 403, 404, 422):
        return HttpDecision(retryable=False, category="client_or_auth_error")
    if status_code == 429:
        if "enforced_spend_limit_reached" in body:
            return HttpDecision(retryable=False, category="spend_cap_exhausted")
        raw_retry = normalized_headers.get("retry-after")
        retry_after = float(raw_retry) if raw_retry and raw_retry.replace(".", "", 1).isdigit() else None
        return HttpDecision(
            retryable=True,
            category="rate_limited",
            retry_after_seconds=retry_after,
        )
    if status_code in (500, 502, 503, 504, 529):
        return HttpDecision(retryable=True, category="transient_server_or_overload")
    return HttpDecision(retryable=False, category="unexpected_status")


def parse_sse_events(raw_stream: str) -> list[dict[str, str]]:
    """Parse Server-Sent Events (SSE) text blocks into event/data dicts."""
    events: list[dict[str, str]] = []
    current_event = "message"
    data_lines: list[str] = []

    for line in raw_stream.splitlines():
        if not line.strip():
            if data_lines:
                events.append({"event": current_event, "data": "\n".join(data_lines)})
                current_event = "message"
                data_lines = []
            continue
        if line.startswith(":"):
            continue
        if line.startswith("event:"):
            current_event = line[len("event:") :].strip()
        elif line.startswith("data:"):
            data_lines.append(line[len("data:") :].lstrip())

    if data_lines:
        events.append({"event": current_event, "data": "\n".join(data_lines)})
    return events


class _DiagnosticHTTPHandler(http.server.BaseHTTPRequestHandler):
    """Local loopback HTTP handler for deterministic timeout and status checks."""

    def do_GET(self) -> None:  # noqa: N802 (BaseHTTPRequestHandler API)
        if self.path == "/ok":
            payload = json.dumps({"status": "ok", "area": "http"}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
        elif self.path == "/slow":
            time.sleep(0.35)
            try:
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"{}")
            except OSError:
                pass
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format: str, *args: object) -> None:
        return


def fetch_json_with_timeout(url: str, timeout_seconds: float) -> tuple[int, dict[str, Any]]:
    """Execute a GET request with an explicit socket timeout."""
    req = urllib.request.Request(url, method="GET", headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout_seconds) as resp:
        raw = resp.read().decode("utf-8")
        return resp.status, json.loads(raw)


def check_http_and_sse() -> DiagnosticResult:
    """Verify HTTP status classification, SSE parsing, and socket timeout behavior."""
    sse_sample = (
        "event: message_start\n"
        'data: {"type": "message_start"}\n\n'
        "event: content_block_delta\n"
        'data: {"delta": {"text": "Hello"}}\n\n'
    )
    parsed_sse = parse_sse_events(sse_sample)
    sse_ok = (
        len(parsed_sse) == 2
        and parsed_sse[0]["event"] == "message_start"
        and json.loads(parsed_sse[1]["data"])["delta"]["text"] == "Hello"
    )

    quota_429 = classify_http_status(429, headers={"Retry-After": "2"}, body="rate_limit_error")
    spend_429 = classify_http_status(429, body='{"error":{"type":"enforced_spend_limit_reached"}}')
    overload_529 = classify_http_status(529)
    classify_ok = (
        quota_429.retryable
        and quota_429.retry_after_seconds == 2.0
        and not spend_429.retryable
        and overload_529.retryable
    )

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _DiagnosticHTTPHandler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    ok_status = 0
    timeout_caught = False
    try:
        ok_status, ok_body = fetch_json_with_timeout(f"http://127.0.0.1:{port}/ok", timeout_seconds=1.0)
        try:
            fetch_json_with_timeout(f"http://127.0.0.1:{port}/slow", timeout_seconds=0.08)
        except (TimeoutError, urllib.error.URLError):
            timeout_caught = True
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=1.0)

    passed = sse_ok and classify_ok and ok_status == 200 and ok_body.get("status") == "ok" and timeout_caught
    return DiagnosticResult(
        area="2. HTTP, Timeouts & SSE",
        passed=passed,
        summary=(
            f"status_200={ok_status == 200}, timeout_enforced={timeout_caught}, "
            f"429_distinction={classify_ok}, sse_frames={len(parsed_sse)}"
        ),
        details={
            "ok_status": ok_status,
            "timeout_caught": timeout_caught,
            "sse_events": len(parsed_sse),
        },
    )


# ---------------------------------------------------------------------------
# Area 3: Bounded Async Concurrency & Timeout Cancellation
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class AsyncRunResult:
    """Telemetry from a bounded async batch run."""

    completed: int
    timed_out: int
    max_observed_inflight: int
    max_concurrency_limit: int


async def run_bounded_tasks(
    delays_s: list[float],
    max_concurrency: int,
    per_task_timeout_s: float,
) -> AsyncRunResult:
    """Run async tasks under a semaphore cap with per-task timeout cancellation."""
    if max_concurrency < 1:
        raise ValueError("max_concurrency must be >= 1")

    semaphore = asyncio.Semaphore(max_concurrency)
    inflight = 0
    max_observed = 0

    async def worker(delay: float) -> str:
        nonlocal inflight, max_observed
        async with semaphore:
            inflight += 1
            if inflight > max_observed:
                max_observed = inflight
            try:
                await asyncio.wait_for(asyncio.sleep(delay), timeout=per_task_timeout_s)
                return "ok"
            finally:
                inflight -= 1

    outcomes = await asyncio.gather(*(worker(d) for d in delays_s), return_exceptions=True)
    completed = sum(1 for item in outcomes if item == "ok")
    timed_out = sum(1 for item in outcomes if isinstance(item, TimeoutError))

    return AsyncRunResult(
        completed=completed,
        timed_out=timed_out,
        max_observed_inflight=max_observed,
        max_concurrency_limit=max_concurrency,
    )


def check_bounded_async() -> DiagnosticResult:
    """Verify asyncio.Semaphore bounding and asyncio.wait_for cancellation."""
    delays = [0.01, 0.01, 0.01, 0.01, 0.25, 0.01]
    result = asyncio.run(
        run_bounded_tasks(delays_s=delays, max_concurrency=2, per_task_timeout_s=0.05)
    )
    passed = (
        result.completed == 5
        and result.timed_out == 1
        and result.max_observed_inflight <= 2
    )
    return DiagnosticResult(
        area="3. Bounded Async Concurrency",
        passed=passed,
        summary=(
            f"completed={result.completed}/6, timed_out={result.timed_out}, "
            f"max_inflight={result.max_observed_inflight}<={result.max_concurrency_limit}"
        ),
        details=dataclasses.asdict(result),
    )


# ---------------------------------------------------------------------------
# Area 4: Relational SQL, Transactions & JSON Queries
# ---------------------------------------------------------------------------


def check_sqlite_and_json() -> DiagnosticResult:
    """Verify foreign keys, B-tree indexes, transaction rollback, JOIN, and JSON extraction."""
    conn = sqlite3.connect(":memory:")
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.executescript(
            """
            CREATE TABLE documents (
                doc_id TEXT PRIMARY KEY,
                tenant_id TEXT NOT NULL,
                metadata_json TEXT NOT NULL
            );
            CREATE TABLE chunks (
                chunk_id TEXT PRIMARY KEY,
                doc_id TEXT NOT NULL,
                token_count INTEGER NOT NULL,
                FOREIGN KEY (doc_id) REFERENCES documents(doc_id) ON DELETE CASCADE
            );
            CREATE INDEX idx_documents_tenant ON documents(tenant_id);
            """
        )

        with conn:
            conn.execute(
                "INSERT INTO documents (doc_id, tenant_id, metadata_json) VALUES (?, ?, ?)",
                ("doc-1", "acme", json.dumps({"tier": "enterprise", "region": "us-east"})),
            )
            conn.execute(
                "INSERT INTO chunks (chunk_id, doc_id, token_count) VALUES (?, ?, ?)",
                ("chk-1", "doc-1", 420),
            )

        rollback_verified = False
        try:
            with conn:
                conn.execute(
                    "INSERT INTO documents (doc_id, tenant_id, metadata_json) VALUES (?, ?, ?)",
                    ("doc-2", "beta", json.dumps({"tier": "free"})),
                )
                # Violate foreign key constraint on purpose to force atomic rollback
                conn.execute(
                    "INSERT INTO chunks (chunk_id, doc_id, token_count) VALUES (?, ?, ?)",
                    ("chk-bad", "missing-doc", 100),
                )
        except sqlite3.IntegrityError:
            rollback_verified = True

        doc_count = conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
        rows = conn.execute(
            """
            SELECT c.chunk_id, d.tenant_id, json_extract(d.metadata_json, '$.tier')
            FROM chunks AS c
            JOIN documents AS d ON d.doc_id = c.doc_id
            WHERE d.tenant_id = ?
            """,
            ("acme",),
        ).fetchall()

        query_ok = rows == [("chk-1", "acme", "enterprise")] and doc_count == 1
        passed = rollback_verified and query_ok
        return DiagnosticResult(
            area="4. Data, SQL & JSON",
            passed=passed,
            summary=(
                f"atomic_rollback={rollback_verified}, join_json_rows={len(rows)}, "
                f"docs_after_rollback={doc_count}"
            ),
            details={
                "rollback_verified": rollback_verified,
                "doc_count": doc_count,
                "query_rows": rows,
            },
        )
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Area 5: Configuration, Secret Hygiene & Structured JSON Logging
# ---------------------------------------------------------------------------

_SECRET_PATTERN = re.compile(
    r"(sk-ant-[A-Za-z0-9\-_]+|sk-[A-Za-z0-9\-_]{8,}|Bearer\s+[A-Za-z0-9\-_.=]+)"
)


def redact_secrets(text: str) -> str:
    """Mask API keys and Bearer tokens before writing logs or error reports."""
    return _SECRET_PATTERN.sub("[REDACTED]", text)


class JsonRedactingFormatter(logging.Formatter):
    """Structured single-line JSON log formatter with secret redaction."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "level": record.levelname,
            "logger": record.name,
            "message": redact_secrets(record.getMessage()),
        }
        if record.exc_info:
            payload["exception"] = redact_secrets(self.formatException(record.exc_info))
        return json.dumps(payload)


def load_config_from_env(env: dict[str, str]) -> ServiceConfig:
    """Load ServiceConfig from an injected environment dictionary."""
    api_key = env.get("ANTHROPIC_API_KEY", "")
    timeout_raw = env.get("AI_TIMEOUT_SECONDS", "30.0")
    concurrency_raw = env.get("AI_MAX_CONCURRENCY", "4")
    return ServiceConfig(
        api_key=api_key,
        timeout_seconds=float(timeout_raw),
        max_concurrency=int(concurrency_raw),
    )


def check_secret_hygiene() -> DiagnosticResult:
    """Verify config validation rejects missing secrets and JSON logs redact leaked keys."""
    missing_rejected = False
    try:
        load_config_from_env({})
    except ValueError:
        missing_rejected = True

    cfg = load_config_from_env({"ANTHROPIC_API_KEY": "sk-ant-api03-exampleSecret12345"})
    formatter = JsonRedactingFormatter()
    record = logging.LogRecord(
        name="m00.diagnostic",
        level=logging.ERROR,
        pathname=__file__,
        lineno=1,
        msg="Upstream 401 with key sk-ant-api03-exampleSecret12345 and Bearer tok_abc.123",
        args=(),
        exc_info=None,
    )
    rendered = formatter.format(record)
    parsed = json.loads(rendered)
    secret_redacted = (
        "exampleSecret12345" not in rendered
        and "tok_abc.123" not in rendered
        and "[REDACTED]" in parsed["message"]
    )

    passed = missing_rejected and cfg.max_concurrency == 4 and secret_redacted
    return DiagnosticResult(
        area="5. Software Delivery & Secret Hygiene",
        passed=passed,
        summary=f"missing_env_rejected={missing_rejected}, log_redacted={secret_redacted}",
        details={"missing_rejected": missing_rejected, "secret_redacted": secret_redacted},
    )


# ---------------------------------------------------------------------------
# Area 6: Applied ML Diagnostics — Baselines, Leakage & Calibration
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ClassificationMetrics:
    """Standard binary classification metrics for imbalanced workloads."""

    accuracy: float
    precision: float
    recall: float
    f1: float
    tp: int
    fp: int
    tn: int
    fn: int


def compute_classification_metrics(
    y_true: list[int],
    y_pred: list[int],
) -> ClassificationMetrics:
    """Compute accuracy, precision, recall, and F1 without external packages."""
    if len(y_true) != len(y_pred) or not y_true:
        raise ValueError("y_true and y_pred must be non-empty lists of equal length")

    tp = sum(1 for yt, yp in zip(y_true, y_pred, strict=True) if yt == 1 and yp == 1)
    fp = sum(1 for yt, yp in zip(y_true, y_pred, strict=True) if yt == 0 and yp == 1)
    tn = sum(1 for yt, yp in zip(y_true, y_pred, strict=True) if yt == 0 and yp == 0)
    fn = sum(1 for yt, yp in zip(y_true, y_pred, strict=True) if yt == 1 and yp == 0)

    total = len(y_true)
    accuracy = (tp + tn) / total
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
    return ClassificationMetrics(
        accuracy=accuracy,
        precision=precision,
        recall=recall,
        f1=f1,
        tp=tp,
        fp=fp,
        tn=tn,
        fn=fn,
    )


def brier_score(y_true: list[int], y_prob: list[float]) -> float:
    """Compute Brier score (mean squared calibration error; lower is better)."""
    if len(y_true) != len(y_prob) or not y_true:
        raise ValueError("y_true and y_prob must be non-empty lists of equal length")
    return sum((p - y) ** 2 for y, p in zip(y_true, y_prob, strict=True)) / len(y_true)


def detect_split_overlap(
    train_ids: set[str],
    val_ids: set[str],
    test_ids: set[str],
) -> set[str]:
    """Return any entity/group IDs appearing across more than one split."""
    return (train_ids & val_ids) | (train_ids & test_ids) | (val_ids & test_ids)


def _mean_std(values: list[float]) -> tuple[float, float]:
    mean = sum(values) / len(values)
    variance = sum((v - mean) ** 2 for v in values) / len(values)
    return mean, max(math.sqrt(variance), 1e-9)


def _sigmoid(z: float) -> float:
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z))
    exp_z = math.exp(z)
    return exp_z / (1.0 + exp_z)


def compare_leakage_vs_pipeline(seed: int = 42) -> dict[str, Any]:
    """Demonstrate train-only pipeline vs leaky global normalization & calibration."""
    rng = random.Random(seed)

    # Synthetic imbalanced triage dataset (~18% positive) with group IDs
    # Train and test come from distinct time windows where test has slightly higher baseline scores.
    train_rows: list[tuple[str, float, int]] = []
    for i in range(120):
        label = 1 if rng.random() < 0.18 else 0
        signal = rng.gauss(2.2, 0.6) if label == 1 else rng.gauss(0.2, 0.7)
        train_rows.append((f"acct-{i}", signal, label))

    test_rows: list[tuple[str, float, int]] = []
    for i in range(120, 180):
        label = 1 if rng.random() < 0.18 else 0
        # Subtle upward drift in test batch features (+0.4)
        signal = rng.gauss(2.6, 0.6) if label == 1 else rng.gauss(0.6, 0.7)
        test_rows.append((f"acct-{i}", signal, label))

    train_ids = {r[0] for r in train_rows}
    test_ids = {r[0] for r in test_rows}
    overlap = detect_split_overlap(train_ids, set(), test_ids)

    y_test = [r[2] for r in test_rows]
    # Majority-class baseline predicts all 0s
    baseline_pred = [0] * len(y_test)
    baseline_metrics = compute_classification_metrics(y_test, baseline_pred)

    # 1) Leak-free Pipeline: fit scaler mean/std ONLY on train
    train_x = [r[1] for r in train_rows]
    train_mean, train_std = _mean_std(train_x)
    # Threshold calibrated strictly on train z-scores
    train_pos_z = [(x - train_mean) / train_std for _, x, y in train_rows if y == 1]
    train_neg_z = [(x - train_mean) / train_std for _, x, y in train_rows if y == 0]
    z_threshold = 0.5 * ((sum(train_pos_z) / len(train_pos_z)) + (sum(train_neg_z) / len(train_neg_z)))

    test_z_clean = [(x - train_mean) / train_std for _, x, _ in test_rows]
    clean_pred = [1 if z >= z_threshold else 0 for z in test_z_clean]
    clean_metrics = compute_classification_metrics(y_test, clean_pred)

    # 2) Leaky Pipeline: fits scaler AND target threshold using ALL rows (train + test)
    all_rows = train_rows + test_rows
    all_mean, all_std = _mean_std([r[1] for r in all_rows])
    all_pos_z = [(x - all_mean) / all_std for _, x, y in all_rows if y == 1]
    all_neg_z = [(x - all_mean) / all_std for _, x, y in all_rows if y == 0]
    leaky_threshold = 0.5 * ((sum(all_pos_z) / len(all_pos_z)) + (sum(all_neg_z) / len(all_neg_z)))
    test_z_leaky = [(x - all_mean) / all_std for _, x, _ in test_rows]
    leaky_pred = [1 if z >= leaky_threshold else 0 for z in test_z_leaky]
    leaky_metrics = compute_classification_metrics(y_test, leaky_pred)

    # 3) Calibration check: overconfident raw score vs temperature-damped probability
    raw_probs = [_sigmoid(4.0 * (z - z_threshold)) for z in test_z_clean]
    calibrated_probs = [_sigmoid(1.2 * (z - z_threshold) - 0.6) for z in test_z_clean]
    raw_brier = brier_score(y_test, raw_probs)
    cal_brier = brier_score(y_test, calibrated_probs)

    return {
        "split_overlap_count": len(overlap),
        "baseline_accuracy": round(baseline_metrics.accuracy, 4),
        "baseline_f1": round(baseline_metrics.f1, 4),
        "clean_pipeline_f1": round(clean_metrics.f1, 4),
        "leaky_eval_f1": round(leaky_metrics.f1, 4),
        "raw_brier": round(raw_brier, 4),
        "calibrated_brier": round(cal_brier, 4),
    }


def check_applied_ml_diagnostics() -> DiagnosticResult:
    """Verify baseline metrics, zero split overlap, pipeline execution, and calibration."""
    summary_stats = compare_leakage_vs_pipeline()
    passed = (
        summary_stats["split_overlap_count"] == 0
        and summary_stats["baseline_f1"] == 0.0
        and summary_stats["clean_pipeline_f1"] > summary_stats["baseline_f1"]
        and summary_stats["calibrated_brier"] < summary_stats["raw_brier"]
    )
    return DiagnosticResult(
        area="6. Applied ML & Leakage Literacy",
        passed=passed,
        summary=(
            f"baseline_f1={summary_stats['baseline_f1']} (acc={summary_stats['baseline_accuracy']}), "
            f"clean_f1={summary_stats['clean_pipeline_f1']}, "
            f"brier_raw={summary_stats['raw_brier']}->cal={summary_stats['calibrated_brier']}"
        ),
        details=summary_stats,
    )


def run_all_diagnostics() -> list[DiagnosticResult]:
    """Execute all six M00 diagnostic readiness probes."""
    return [
        check_python_environment(),
        check_http_and_sse(),
        check_bounded_async(),
        check_sqlite_and_json(),
        check_secret_hygiene(),
        check_applied_ml_diagnostics(),
    ]


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run M00 Prerequisite Bridge readiness diagnostics."
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit the skills-gap report as JSON.",
    )
    args = parser.parse_args()

    results = run_all_diagnostics()
    all_passed = all(r.passed for r in results)

    if args.json:
        payload = {
            "module": "M00",
            "all_passed": all_passed,
            "results": [dataclasses.asdict(r) for r in results],
        }
        print(json.dumps(payload, indent=2))
    else:
        print("=== M00 Prerequisite Bridge — Readiness Report ===")
        for r in results:
            status = "PASS" if r.passed else "FAIL"
            print(f"[{status}] {r.area}: {r.summary}")
        print(f"Overall M00 Readiness: {'PASS' if all_passed else 'FAIL'}")

    return 0 if all_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
