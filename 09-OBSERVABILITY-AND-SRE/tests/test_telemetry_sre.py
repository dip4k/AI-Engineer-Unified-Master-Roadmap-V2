"""Offline stdlib unittest suite for Module M09 telemetry_sre.py."""

from __future__ import annotations

import pathlib
import random
import sys
import unittest

MODULE_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(MODULE_DIR) not in sys.path:
    sys.path.insert(0, str(MODULE_DIR))

from telemetry_sre import (  # noqa: E402
    CollectorTelemetryScrubber,
    ContentCaptureMode,
    FailureKind,
    GenAIOperation,
    GenAIProvider,
    GenAISpanBuilder,
    MultiWindowBurnRateEvaluator,
    RecoveryAction,
    RetryBudgetConfig,
    RetryBudgetManager,
    classify_api_failure,
    detect_duplicate_span_conflict,
    full_jitter_backoff,
    optional_sdk_status,
    resolve_content_capture_mode,
    run_p5_incident_drill,
)


class TestGenAISpanAndDuplicateDetector(unittest.TestCase):
    def test_optional_sdk_status_returns_booleans(self) -> None:
        status = optional_sdk_status()
        self.assertIsInstance(status, dict)
        self.assertIn("anthropic", status)
        self.assertIn("tenacity", status)
        for val in status.values():
            self.assertIsInstance(val, bool)

    def test_no_content_default_and_token_summing(self) -> None:
        builder = GenAISpanBuilder()
        span = builder.build_span(
            trace_id="t1",
            span_id="s1",
            operation=GenAIOperation.CHAT,
            provider=GenAIProvider.ANTHROPIC,
            model="claude-sonnet-4-6",
            uncached_input_tokens=100,
            cache_read_input_tokens=500,
            cache_creation_input_tokens=200,
            multimodal_input_tokens=50,
            output_tokens=75,
            duration_seconds=0.85,
            request_id="req_123",
            response_id="msg_456",
            prompt_text="Secret SSN 123-45-6789",
            completion_text="Approved",
        )
        self.assertEqual(span.capture_mode, ContentCaptureMode.NO_CONTENT)
        self.assertEqual(span.events, ())
        # v0.1.0: gen_ai.usage.input_tokens includes cached + multimodal
        self.assertEqual(span.attributes["gen_ai.usage.input_tokens"], 850)
        self.assertEqual(span.metrics["gen_ai.client.token.usage"], 925.0)
        self.assertEqual(span.attributes["gen_ai.operation.name"], "chat")
        self.assertEqual(span.attributes["gen_ai.provider.name"], "anthropic")

    def test_opt_in_content_capture_env(self) -> None:
        mode = resolve_content_capture_mode(
            {"OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT": "true"}
        )
        self.assertEqual(mode, ContentCaptureMode.SPAN_AND_EVENT)

    def test_duplicate_span_conflict_detected_on_sdk_2_14(self) -> None:
        report = detect_duplicate_span_conflict(
            anthropic_sdk_version="2.14.0",
            global_tracer_provider_registered=True,
            genai_anthropic_instrumentor_enabled=True,
        )
        self.assertTrue(report.duplicate_spans_detected)
        self.assertTrue(report.double_counted_metrics)
        self.assertEqual(report.severity, "CRITICAL")

    def test_duplicate_span_resolved_when_native_disabled(self) -> None:
        report = detect_duplicate_span_conflict(
            anthropic_sdk_version="2.14.0",
            global_tracer_provider_registered=True,
            genai_anthropic_instrumentor_enabled=True,
            anthropic_open_telemetry_env="false",
        )
        self.assertFalse(report.duplicate_spans_detected)
        self.assertEqual(report.severity, "OK")


class TestCollectorTelemetryScrubber(unittest.TestCase):
    def test_transform_and_redaction_scrub_pii_and_fail_closed(self) -> None:
        scrubber = CollectorTelemetryScrubber()
        result = scrubber.scrub(
            {
                "gen_ai.operation.name": "chat",
                "gen_ai.prompt": "SSN 123-45-6789",
                "http.request.header.x_api_key": "sk-ant-1234567890",
                "claim.id": "CLM-1001 SSN 123-45-6789 email test@corp.com",
                "unlisted.debug_field": "should be dropped",
                "gen_ai.usage.input_tokens": 500,
            }
        )
        self.assertIn("gen_ai.prompt", result.deleted_keys)
        self.assertIn("http.request.header.x_api_key", result.deleted_keys)
        self.assertIn("unlisted.debug_field", result.dropped_unallowed_keys)
        self.assertNotIn("unlisted.debug_field", result.scrubbed_attributes)
        self.assertIn("[REDACTED_SSN]", result.scrubbed_attributes["claim.id"])
        self.assertIn("[REDACTED_EMAIL]", result.scrubbed_attributes["claim.id"])
        self.assertEqual(result.scrubbed_attributes["gen_ai.usage.input_tokens"], 500)


class TestErrorClassification(unittest.TestCase):
    def test_429_spend_cap_never_retried_and_pages_ops(self) -> None:
        res = classify_api_failure(
            http_status=429,
            error_type="enforced_spend_limit_reached",
            headers={"request-id": "req_spend_cap_99"},
        )
        self.assertEqual(res.kind, FailureKind.SPEND_CAP_EXHAUSTED)
        self.assertFalse(res.retryable)
        self.assertTrue(res.page_ops)
        self.assertEqual(res.action, RecoveryAction.FAIL_FAST_PAGE_OPS)
        self.assertEqual(res.request_id, "req_spend_cap_99")

    def test_429_quota_retries_with_retry_after(self) -> None:
        res = classify_api_failure(
            http_status=429,
            error_type="rate_limit_error",
            headers={"Retry-After": "3.5", "x-request-id": "req_quota_42"},
        )
        self.assertEqual(res.kind, FailureKind.QUOTA_RATE_LIMIT)
        self.assertTrue(res.retryable)
        self.assertFalse(res.page_ops)
        self.assertEqual(res.retry_after_seconds, 3.5)
        self.assertEqual(res.action, RecoveryAction.RETRY_WITH_RETRY_AFTER)
        self.assertEqual(res.request_id, "req_quota_42")

    def test_mid_stream_sse_529_after_http_200(self) -> None:
        res = classify_api_failure(
            http_status=200,
            error_type="overloaded_error",
            headers={"request-id": "req_stream_529"},
            mid_stream_sse=True,
            sse_event_type="error",
        )
        self.assertEqual(res.kind, FailureKind.MID_STREAM_SSE_OVERLOAD)
        self.assertTrue(res.retryable)
        self.assertEqual(res.action, RecoveryAction.RETRY_WITH_FULL_JITTER_OR_FALLBACK)

    def test_400_validation_not_retryable(self) -> None:
        res = classify_api_failure(
            http_status=400,
            error_type="invalid_request_error",
            headers={"request-id": "req_bad_400"},
        )
        self.assertEqual(res.kind, FailureKind.CLIENT_VALIDATION_400)
        self.assertFalse(res.retryable)


class TestBurnRateAndRetryBudget(unittest.TestCase):
    def test_multi_window_burn_rate_fast_and_slow_page(self) -> None:
        evaluator = MultiWindowBurnRateEvaluator()
        # slo=0.999 -> error_budget=0.001. 15/1000 = 0.015 -> 15.0x (>= 14.4x)
        fast_page = evaluator.evaluate(
            slo_target=0.999,
            window_counts={"1h": (150, 10000), "5m": (15, 1000), "6h": (10, 10000), "30m": (1, 1000)},
        )
        self.assertTrue(fast_page.page_required)
        self.assertIn("fast_burn_14_4x_1h_5m", fast_page.triggered_alerts)

        # Stale-tail check: 1h high, but 5m recovered -> must NOT page
        recovered = evaluator.evaluate(
            slo_target=0.999,
            window_counts={"1h": (150, 10000), "5m": (0, 1000), "6h": (10, 10000), "30m": (0, 1000)},
        )
        self.assertFalse(recovered.page_required)
        self.assertEqual(recovered.triggered_alerts, ())

        # Slow burn 6x (6h and 30m both >= 6.0x)
        slow_page = evaluator.evaluate(
            slo_target=0.999,
            window_counts={"1h": (20, 10000), "5m": (2, 1000), "6h": (70, 10000), "30m": (7, 1000)},
        )
        self.assertTrue(slow_page.page_required)
        self.assertIn("slow_burn_6x_6h_30m", slow_page.triggered_alerts)

    def test_retry_budget_blocks_storm_and_honors_retry_after(self) -> None:
        cfg = RetryBudgetConfig(
            max_retry_ratio=0.10,
            min_concurrency_allowance=1,
            window_size=50,
            max_attempts=3,
        )
        mgr = RetryBudgetManager(config=cfg, rng=random.Random(10))
        for _ in range(20):
            mgr.record_primary_request()

        quota_err = classify_api_failure(
            http_status=429,
            error_type="rate_limit_error",
            headers={"retry-after": "2.0", "request-id": "req_q1"},
        )
        d1 = mgr.request_retry(attempt=1, classification=quota_err)
        self.assertTrue(d1.allowed)
        self.assertGreaterEqual(d1.backoff_seconds, 2.0)

        d2 = mgr.request_retry(attempt=2, classification=quota_err)
        self.assertTrue(d2.allowed)

        # 2 retries out of 20 primaries = 10% cap reached -> 3rd retry blocked
        d3 = mgr.request_retry(attempt=3, classification=quota_err)
        self.assertFalse(d3.allowed)
        self.assertIn("budget exhausted", d3.reason.lower())

    def test_full_jitter_bounded(self) -> None:
        rng = random.Random(123)
        delay = full_jitter_backoff(2, base_delay_seconds=0.5, max_delay_seconds=8.0, rng=rng)
        self.assertGreaterEqual(delay, 0.0)
        self.assertLessEqual(delay, 1.0)

    def test_p5_incident_drill_end_to_end(self) -> None:
        summary = run_p5_incident_drill()
        self.assertEqual(summary["span_capture_mode"], "NO_CONTENT")
        self.assertEqual(summary["span_input_tokens"], 2500)
        self.assertTrue(summary["duplicate_span_conflict"])
        self.assertFalse(summary["spend_cap_retryable"])
        self.assertEqual(summary["sse_529_action"], "retry_with_full_jitter_or_fallback")
        self.assertIn("fast_burn_14_4x_1h_5m", summary["burn_rate_alerts"])
        self.assertFalse(summary["retry_spend_allowed"])
        self.assertTrue(summary["retry_sse_allowed"])


if __name__ == "__main__":
    unittest.main()
