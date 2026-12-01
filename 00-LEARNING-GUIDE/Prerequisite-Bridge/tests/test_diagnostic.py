"""Automated stdlib unittest suite for M00 Prerequisite Bridge diagnostics."""

from __future__ import annotations

import asyncio
import json
import logging
import unittest

import diagnostic_check as dc


class TestPythonAndConfig(unittest.TestCase):
    """Area 1 & Area 5: Python 3.12+ runtime, typed config, and secret hygiene."""

    def test_python_environment_passes(self) -> None:
        result = dc.check_python_environment()
        self.assertTrue(result.passed)
        self.assertTrue(result.details["round_trip_ok"])

    def test_service_config_validation(self) -> None:
        with self.assertRaises(ValueError):
            dc.ServiceConfig(api_key="   ")
        with self.assertRaises(ValueError):
            dc.ServiceConfig(api_key="sk-ant-valid", timeout_seconds=0)
        with self.assertRaises(ValueError):
            dc.ServiceConfig(api_key="sk-ant-valid", max_concurrency=0)

    def test_secret_redaction_and_json_logging(self) -> None:
        formatter = dc.JsonRedactingFormatter()
        record = logging.LogRecord(
            name="test.logger",
            level=logging.WARNING,
            pathname=__file__,
            lineno=10,
            msg="Auth failed for sk-ant-secret999 with header Bearer abc.def.ghi",
            args=(),
            exc_info=None,
        )
        rendered = formatter.format(record)
        parsed = json.loads(rendered)
        self.assertNotIn("secret999", rendered)
        self.assertNotIn("abc.def.ghi", rendered)
        self.assertEqual(parsed["level"], "WARNING")
        self.assertEqual(parsed["message"].count("[REDACTED]"), 2)


class TestHttpAndAsync(unittest.TestCase):
    """Area 2 & Area 3: HTTP status taxonomy, SSE framing, timeouts, bounded async."""

    def test_classify_http_status_429_and_529(self) -> None:
        quota = dc.classify_http_status(429, headers={"retry-after": "3.5"}, body="rate limit")
        self.assertTrue(quota.retryable)
        self.assertEqual(quota.category, "rate_limited")
        self.assertEqual(quota.retry_after_seconds, 3.5)

        spend_cap = dc.classify_http_status(
            429,
            headers={"retry-after": "1"},
            body='{"error": {"type": "enforced_spend_limit_reached"}}',
        )
        self.assertFalse(spend_cap.retryable)
        self.assertEqual(spend_cap.category, "spend_cap_exhausted")

        overload = dc.classify_http_status(529)
        self.assertTrue(overload.retryable)
        self.assertEqual(overload.category, "transient_server_or_overload")

        bad_req = dc.classify_http_status(400)
        self.assertFalse(bad_req.retryable)

    def test_parse_sse_events(self) -> None:
        stream = (
            ": keep-alive comment\n\n"
            "event: message_start\n"
            'data: {"id": "msg_1"}\n\n'
            "event: content_block_delta\n"
            'data: {"text": "hi"}\n\n'
        )
        events = dc.parse_sse_events(stream)
        self.assertEqual(len(events), 2)
        self.assertEqual(events[0]["event"], "message_start")
        self.assertEqual(json.loads(events[1]["data"])["text"], "hi")

    def test_http_loopback_and_timeout(self) -> None:
        result = dc.check_http_and_sse()
        self.assertTrue(result.passed)
        self.assertEqual(result.details["ok_status"], 200)
        self.assertTrue(result.details["timeout_caught"])

    def test_bounded_async_concurrency_and_timeout(self) -> None:
        run = asyncio.run(
            dc.run_bounded_tasks(
                delays_s=[0.01, 0.01, 0.01, 0.25, 0.01],
                max_concurrency=2,
                per_task_timeout_s=0.05,
            )
        )
        self.assertEqual(run.completed, 4)
        self.assertEqual(run.timed_out, 1)
        self.assertLessEqual(run.max_observed_inflight, 2)

        with self.assertRaises(ValueError):
            asyncio.run(dc.run_bounded_tasks([0.01], max_concurrency=0, per_task_timeout_s=0.1))


class TestDataAndAppliedML(unittest.TestCase):
    """Area 4 & Area 6: SQLite transactions/JSON and Applied ML leakage/calibration."""

    def test_sqlite_transaction_and_json_probe(self) -> None:
        result = dc.check_sqlite_and_json()
        self.assertTrue(result.passed)
        self.assertTrue(result.details["rollback_verified"])
        self.assertEqual(result.details["doc_count"], 1)

    def test_classification_metrics_imbalance(self) -> None:
        y_true = [0, 0, 0, 0, 0, 0, 0, 0, 1, 1]
        y_pred_majority = [0] * 10
        majority = dc.compute_classification_metrics(y_true, y_pred_majority)
        self.assertAlmostEqual(majority.accuracy, 0.8)
        self.assertEqual(majority.f1, 0.0)

        y_pred_model = [0, 0, 0, 0, 0, 0, 0, 1, 1, 1]
        model = dc.compute_classification_metrics(y_true, y_pred_model)
        self.assertAlmostEqual(model.precision, 2 / 3)
        self.assertAlmostEqual(model.recall, 1.0)
        self.assertAlmostEqual(model.f1, 0.8)

    def test_split_overlap_and_brier_calibration(self) -> None:
        overlap = dc.detect_split_overlap({"a", "b"}, {"b", "c"}, {"d"})
        self.assertEqual(overlap, {"b"})

        y_true = [0, 0, 1, 1]
        overconfident_wrong = [0.9, 0.8, 0.2, 0.9]
        well_calibrated = [0.1, 0.2, 0.8, 0.9]
        self.assertLess(
            dc.brier_score(y_true, well_calibrated),
            dc.brier_score(y_true, overconfident_wrong),
        )

    def test_leakage_vs_pipeline_diagnostic(self) -> None:
        result = dc.check_applied_ml_diagnostics()
        self.assertTrue(result.passed)
        self.assertEqual(result.details["split_overlap_count"], 0)
        self.assertLess(result.details["calibrated_brier"], result.details["raw_brier"])


class TestEndToEndHarness(unittest.TestCase):
    """Verify full diagnostic report passes across all six M00 areas."""

    def test_run_all_diagnostics(self) -> None:
        results = dc.run_all_diagnostics()
        self.assertEqual(len(results), 6)
        self.assertTrue(all(r.passed for r in results))


if __name__ == "__main__":
    unittest.main()
