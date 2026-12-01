"""Automated unittest suite for M01 benchmark_harness.py (stdlib only)."""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from benchmark_harness import (
    DEFAULT_CLAIMS_DATASET,
    MODEL_CATALOG,
    AnthropicModelRunner,
    DeterministicRuleBaseline,
    MockModelRunner,
    bytes_to_gib,
    compute_brier_score,
    estimate_kv_cache_bytes,
    estimate_request_cost_usd,
    main,
    render_selection_memo,
    run_benchmark,
    validate_thinking_config,
)


class BenchmarkHarnessTests(unittest.TestCase):
    def test_kv_cache_mha_vs_gqa_math(self) -> None:
        # 80 layers, head_dim=128, seq=32768, batch=8, fp16 (2 bytes)
        mha_bytes = estimate_kv_cache_bytes(
            layers=80, kv_heads=64, head_dim=128, seq_len=32_768, batch_size=8, dtype_bytes=2
        )
        gqa_bytes = estimate_kv_cache_bytes(
            layers=80, kv_heads=8, head_dim=128, seq_len=32_768, batch_size=8, dtype_bytes=2
        )
        self.assertEqual(mha_bytes // gqa_bytes, 8)
        self.assertAlmostEqual(bytes_to_gib(mha_bytes), 640.0, places=3)
        self.assertAlmostEqual(bytes_to_gib(gqa_bytes), 80.0, places=3)

    def test_haiku_5_5_prompt_length_price_cliff(self) -> None:
        haiku = MODEL_CATALOG["claude-haiku-5-5"]
        # At exactly 100,000 input tokens -> base tier ($0.10 / MTok in, $0.50 / MTok out)
        cost_at_100k = estimate_request_cost_usd(haiku, input_tokens=100_000, output_tokens=1_000)
        self.assertAlmostEqual(cost_at_100k, 0.010 + 0.0005, places=6)

        # At 100,001 input tokens -> long-context tier ($0.50 / MTok in, $2.50 / MTok out)
        cost_over_100k = estimate_request_cost_usd(haiku, input_tokens=100_001, output_tokens=1_000)
        self.assertGreater(cost_over_100k, cost_at_100k * 4.9)
        self.assertAlmostEqual(
            cost_over_100k, (100_001 / 1_000_000) * 0.50 + 0.0025, places=6
        )

    def test_adaptive_thinking_and_lifecycle_validation(self) -> None:
        sonnet_5_5 = MODEL_CATALOG["claude-sonnet-5-5"]
        self.assertEqual(
            validate_thinking_config(sonnet_5_5, thinking_type="adaptive", effort="medium"),
            [],
        )

        # 5.x rejects legacy budget_tokens (400 Bad Request equivalent)
        with self.assertRaises(ValueError):
            validate_thinking_config(
                sonnet_5_5, thinking_type="enabled", budget_tokens=2048
            )

        # Invalid effort string rejected
        with self.assertRaises(ValueError):
            validate_thinking_config(sonnet_5_5, thinking_type="adaptive", effort="turbo")

        # Retired model (claude-sonnet-4-5-20250929 retired 2026-11-30) blocked
        retired = MODEL_CATALOG["claude-sonnet-4-5-20250929"]
        with self.assertRaises(ValueError):
            validate_thinking_config(retired, thinking_type="enabled", budget_tokens=1024)

        # Deprecated model (claude-opus-4-5-20251101 retires 2027-01-22) warns
        deprecated = MODEL_CATALOG["claude-opus-4-5-20251101"]
        warnings = validate_thinking_config(
            deprecated, thinking_type="enabled", budget_tokens=1024
        )
        self.assertTrue(any("2027-01-22" in w for w in warnings))

    def test_deterministic_baseline_and_brier_calibration(self) -> None:
        baseline = DeterministicRuleBaseline()
        lapsed = DEFAULT_CLAIMS_DATASET[0]
        route, severity, conf = baseline.predict(lapsed)
        self.assertEqual(route, "auto_deny_rule")
        self.assertEqual(severity, "low")
        self.assertGreater(conf, 0.9)

        perfect_brier = compute_brier_score([(1.0, 1), (0.0, 0)])
        poor_brier = compute_brier_score([(0.95, 0), (0.10, 1)])
        self.assertEqual(perfect_brier, 0.0)
        self.assertGreater(poor_brier, 0.5)

    def test_offline_benchmark_reproducibility_and_ordering(self) -> None:
        r1 = run_benchmark(
            model_ids=["claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5"],
            effort="medium",
            trials=3,
            runner=MockModelRunner(seed=99),
        )
        r2 = run_benchmark(
            model_ids=["claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5"],
            effort="medium",
            trials=3,
            runner=MockModelRunner(seed=99),
        )
        self.assertEqual(r1["summaries"], r2["summaries"])

        by_id = {s["model_id"]: s for s in r1["summaries"]}
        self.assertLess(
            by_id["claude-haiku-5-5"]["cost_per_1k_requests_usd"],
            by_id["claude-opus-5-5"]["cost_per_1k_requests_usd"],
        )
        self.assertLess(
            by_id["claude-haiku-5-5"]["mean_ttft_ms"],
            by_id["claude-opus-5-5"]["mean_ttft_ms"],
        )
        self.assertGreaterEqual(
            by_id["claude-opus-5-5"]["accuracy"],
            by_id["claude-haiku-5-5"]["accuracy"],
        )

    def test_effort_increases_latency_and_cost(self) -> None:
        low_rep = run_benchmark(
            model_ids=["claude-sonnet-5-5"],
            effort="low",
            trials=3,
            runner=MockModelRunner(seed=42),
        )
        high_rep = run_benchmark(
            model_ids=["claude-sonnet-5-5"],
            effort="high",
            trials=3,
            runner=MockModelRunner(seed=42),
        )
        low_s = low_rep["summaries"][0]
        high_s = high_rep["summaries"][0]
        self.assertGreater(high_s["p50_latency_ms"], low_s["p50_latency_ms"])
        self.assertGreater(high_s["cost_per_1k_requests_usd"], low_s["cost_per_1k_requests_usd"])

    def test_live_runner_requires_api_key(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(RuntimeError) as ctx:
                AnthropicModelRunner()
            self.assertIn("ANTHROPIC_API_KEY", str(ctx.exception))

    def test_cli_outputs_json_and_markdown_memo(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            json_path = tmp_dir / "report.json"
            memo_path = tmp_dir / "memo.md"
            exit_code = main(
                [
                    "--models",
                    "claude-haiku-5-5",
                    "claude-sonnet-5-5",
                    "--trials",
                    "2",
                    "--json-out",
                    str(json_path),
                    "--memo-out",
                    str(memo_path),
                ]
            )
            self.assertEqual(exit_code, 0)
            payload = json.loads(json_path.read_text(encoding="utf-8"))
            self.assertEqual(len(payload["summaries"]), 2)
            memo_text = memo_path.read_text(encoding="utf-8")
            self.assertIn("Model Benchmark & Selection Decision Memo", memo_text)
            self.assertIn("claude-haiku-5-5", memo_text)
            self.assertIn("100K", memo_text)


if __name__ == "__main__":
    unittest.main()
