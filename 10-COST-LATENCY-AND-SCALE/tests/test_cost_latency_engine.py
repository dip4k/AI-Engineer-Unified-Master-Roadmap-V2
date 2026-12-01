"""Offline stdlib unittest suite for Module M10 (cost_latency_engine.py)."""

from __future__ import annotations

import pathlib
import sys
import unittest

MODULE_DIR = pathlib.Path(__file__).resolve().parent.parent
if str(MODULE_DIR) not in sys.path:
    sys.path.insert(0, str(MODULE_DIR))

from cost_latency_engine import (  # noqa: E402
    CacheTTL,
    CascadeModelRouter,
    ModelId,
    RouteTier,
    TenantSafeSemanticCache,
    TokenBucketRateLimiter,
    TokenUsage,
    calculate_claude_cost,
    compute_latency_summary,
    estimate_cold_start_itpm_spike,
    optional_sdk_status,
    run_p5_cost_latency_report,
    validate_batch_submission,
)


class TestCostAndBatchStacking(unittest.TestCase):
    def test_haiku_5_5_under_and_over_100k_cliff(self) -> None:
        under = calculate_claude_cost(
            ModelId.HAIKU_5_5,
            TokenUsage(input_tokens=10_000, output_tokens=1_000, cache_read_input_tokens=90_000),
        )
        self.assertFalse(under.haiku_cliff_triggered)
        # 10K * $0.10/M + 90K * $0.01/M + 1K * $0.50/M = 0.001 + 0.0009 + 0.0005 = 0.0024
        self.assertAlmostEqual(under.total_cost_usd, 0.0024, places=6)

        over = calculate_claude_cost(
            ModelId.HAIKU_5_5,
            TokenUsage(input_tokens=10_001, output_tokens=1_000, cache_read_input_tokens=90_000),
        )
        self.assertTrue(over.haiku_cliff_triggered)
        # Entire request billed at 5x: $0.50 in / $0.05 cache read / $2.50 out
        expected_over = (10_001 / 1e6) * 0.50 + (90_000 / 1e6) * 0.05 + (1_000 / 1e6) * 2.50
        self.assertAlmostEqual(over.total_cost_usd, expected_over, places=6)

    def test_batch_plus_cache_multiplicative_stacking(self) -> None:
        # Sonnet 5.5: $2.00 base in, $0.10 (0.05x) cache read -> with 0.5x batch = $0.05/M (0.025x)
        sonnet_batch = calculate_claude_cost(
            ModelId.SONNET_5_5,
            TokenUsage(
                input_tokens=0,
                output_tokens=0,
                cache_read_input_tokens=1_000_000,
            ),
            is_batch=True,
        )
        self.assertAlmostEqual(sonnet_batch.cache_read_cost_usd, 0.05, places=6)

        # Haiku 5.5 <=100K: $0.01 cache read * 0.5x batch = $0.005/M (0.05x of $0.10)
        haiku_batch = calculate_claude_cost(
            ModelId.HAIKU_5_5,
            TokenUsage(input_tokens=0, output_tokens=0, cache_read_input_tokens=100_000),
            is_batch=True,
        )
        self.assertAlmostEqual(haiku_batch.cache_read_cost_usd, 0.0005, places=6)

        # 1h cache write + batch = 2.0x * 0.5x = 1.0x base input ($4.00/M on Opus 5.5)
        opus_write_batch = calculate_claude_cost(
            ModelId.OPUS_5_5,
            TokenUsage(
                input_tokens=0,
                output_tokens=0,
                cache_creation_input_tokens=1_000_000,
                cache_ttl=CacheTTL.ONE_HOUR,
            ),
            is_batch=True,
        )
        self.assertAlmostEqual(opus_write_batch.cache_write_cost_usd, 4.00, places=6)

    def test_opus_fast_mode_and_us_only_multipliers(self) -> None:
        res = calculate_claude_cost(
            ModelId.OPUS_5_5,
            TokenUsage(input_tokens=1_000_000, output_tokens=0),
            fast_mode=True,
            us_only=True,
        )
        # $4.00 * 2.0 * 1.1 = $8.80
        self.assertAlmostEqual(res.input_cost_usd, 8.80, places=6)

    def test_batch_validation_limits_and_zdr(self) -> None:
        ok = validate_batch_submission(50_000, 100 * 1024 * 1024, expected_queue_wait_minutes=12.0)
        self.assertTrue(ok.valid)
        self.assertEqual(ok.recommended_cache_ttl, CacheTTL.ONE_HOUR)

        bad_zdr = validate_batch_submission(10, 1024, expected_queue_wait_minutes=2.0, is_zdr_required=True)
        self.assertFalse(bad_zdr.valid)
        self.assertTrue(any("ZDR-ineligible" in e for e in bad_zdr.errors))


class TestCacheAwareITPMAndTokenBucket(unittest.TestCase):
    def test_cache_aware_itpm_excludes_cache_reads(self) -> None:
        usage = TokenUsage(
            input_tokens=400,
            output_tokens=200,
            cache_creation_input_tokens=600,
            cache_read_input_tokens=50_000,
        )
        self.assertEqual(usage.cache_aware_itpm_tokens, 1_000)

        spike = estimate_cold_start_itpm_spike(
            requests_per_min=100,
            uncached_tokens_per_req=500,
            cached_prefix_tokens=10_000,
            warm_cache_hit_rate=0.90,
        )
        self.assertEqual(spike["warm_itpm"], 150_000.0)
        self.assertEqual(spike["cold_itpm"], 1_050_000.0)
        self.assertEqual(spike["spike_multiplier"], 7.0)

    def test_token_bucket_reserve_settle_refund_and_429(self) -> None:
        limiter = TokenBucketRateLimiter(tokens_per_minute=10_000, start_time=0.0)
        r1 = limiter.reserve(estimated_input_tokens=6_000, max_tokens=2_000, now=0.0)
        self.assertTrue(r1.allowed)
        self.assertEqual(r1.available_tokens_after, 2_000.0)

        # Second request exceeds remaining 2,000 -> 429
        r2 = limiter.reserve(estimated_input_tokens=3_000, max_tokens=500, now=0.0)
        self.assertFalse(r2.allowed)
        self.assertEqual(r2.http_status, 429)
        self.assertGreater(r2.retry_after_seconds, 0.0)

        # Settle r1 with actual 1,500 uncached + 4,500 cache_read + 500 output -> 2,000 charged, 6,000 refunded
        s1 = limiter.settle(
            r1.reservation_id or "",
            ModelId.SONNET_5_5,
            TokenUsage(input_tokens=1_500, output_tokens=500, cache_read_input_tokens=4_500),
            now=0.0,
        )
        self.assertEqual(s1.actual_tokens_charged, 2_000)
        self.assertEqual(s1.refunded_tokens, 6_000)
        self.assertEqual(s1.available_tokens_after, 8_000.0)
        self.assertGreater(s1.total_usd_spend, 0.0)


class TestSemanticCacheRouterAndLatency(unittest.TestCase):
    def test_tenant_safe_semantic_cache_isolation_entity_and_ttl(self) -> None:
        cache = TenantSafeSemanticCache()
        cache.put(
            "tenant_a",
            "status of CLM-100",
            [1.0, 0.0],
            "Approved",
            entities=["CLM-100"],
            ttl_seconds=60.0,
            now=100.0,
        )

        # Cross-tenant blocked even with identical embedding & entities
        self.assertIsNone(
            cache.lookup("tenant_b", [1.0, 0.0], required_entities=["CLM-100"], now=110.0)
        )
        # Wrong entity blocked (prevents false positive)
        self.assertIsNone(
            cache.lookup("tenant_a", [1.0, 0.0], required_entities=["CLM-999"], now=110.0)
        )
        # Stale TTL blocked
        self.assertIsNone(
            cache.lookup("tenant_a", [1.0, 0.0], required_entities=["CLM-100"], now=161.0)
        )
        # Valid hit
        hit = cache.lookup("tenant_a", [0.99, 0.05], required_entities=["CLM-100"], now=110.0)
        self.assertIsNotNone(hit)
        self.assertEqual(hit.response, "Approved")

    def test_cascade_model_router_tiers(self) -> None:
        router = CascadeModelRouter()
        d0 = router.route(is_deterministic=True, complexity_score=0.1, prompt_tokens=500)
        self.assertEqual(d0.selected_tier, RouteTier.DETERMINISTIC)

        d1 = router.route(
            is_deterministic=False,
            complexity_score=0.1,
            prompt_tokens=2_000,
            confidence_scores={"claude-haiku-5-5": 0.92},
        )
        self.assertEqual(d1.selected_tier, RouteTier.HAIKU_5_5)

        d3 = router.route(
            is_deterministic=False,
            complexity_score=0.95,
            prompt_tokens=120_000,
            confidence_scores={"claude-sonnet-5-5": 0.60},
        )
        # >100K tokens + high complexity skips Haiku cliff -> Sonnet -> Opus
        self.assertEqual(d3.cascade_path, (RouteTier.SONNET_5_5, RouteTier.OPUS_5_5))

    def test_latency_percentile_summary_and_p5_report(self) -> None:
        lat = compute_latency_summary([100.0, 200.0, 300.0], [10.0, 20.0, 30.0], output_tokens_per_req=100)
        self.assertEqual(lat.ttft_p50_ms, 200.0)
        self.assertEqual(lat.decode_tokens_per_sec_p50, 50.0)
        self.assertIn("anthropic", optional_sdk_status())

        report = run_p5_cost_latency_report()
        self.assertTrue(report["haiku_over_100k_cliff_triggered"])
        self.assertTrue(report["token_bucket_429_blocked"])
        self.assertTrue(report["semantic_cache_cross_tenant_blocked"])


if __name__ == "__main__":
    unittest.main()
