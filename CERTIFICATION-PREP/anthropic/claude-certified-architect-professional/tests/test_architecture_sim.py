"""Unit tests for CCAR-P cross-domain architecture simulators."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

CCAR_ROOT = Path(__file__).resolve().parents[1]
SCENARIOS_DIR = CCAR_ROOT / "Architecture-Scenarios"
for p in (str(CCAR_ROOT), str(SCENARIOS_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from architecture_sim import (  # noqa: E402
    classify_trace_root_cause,
    compute_reliability_metrics,
    simulate_prompt_cache_economics,
)


class TestArchitectureSim(unittest.TestCase):
    def test_dynamic_before_breakpoint_yields_zero_cache_savings(self) -> None:
        res = simulate_prompt_cache_economics(
            model="claude-sonnet-5-5",
            static_prefix_tokens=4000,
            dynamic_suffix_tokens=1000,
            dynamic_before_breakpoint=True,
            calls_per_day=100,
        )
        self.assertFalse(res.cache_eligible)
        self.assertEqual(res.effective_daily_input_units, 500_000.0)

    def test_prefix_below_haiku_55_floor_skips_caching(self) -> None:
        res = simulate_prompt_cache_economics(
            model="claude-haiku-5-5",
            static_prefix_tokens=256,
            dynamic_suffix_tokens=500,
            dynamic_before_breakpoint=False,
            calls_per_day=100,
        )
        self.assertFalse(res.cache_eligible)
        self.assertIn("512", res.reason)

    def test_valid_sonnet_55_cache_cuts_input_units(self) -> None:
        res = simulate_prompt_cache_economics(
            model="claude-sonnet-5-5",
            static_prefix_tokens=4000,
            dynamic_suffix_tokens=1000,
            dynamic_before_breakpoint=False,
            calls_per_day=100,
        )
        self.assertTrue(res.cache_eligible)
        self.assertLess(res.effective_daily_input_units, 130_000.0)

    def test_trace_root_cause_isolation_order(self) -> None:
        self.assertEqual(
            classify_trace_root_cause(
                required_evidence_retrieved=False,
                tool_returned_valid_data=False,
                followed_prompt_and_schema=False,
                claims_grounded_in_context=False,
            ),
            "retrieval_failure",
        )
        self.assertEqual(
            classify_trace_root_cause(
                required_evidence_retrieved=True,
                tool_returned_valid_data=True,
                followed_prompt_and_schema=True,
                claims_grounded_in_context=False,
            ),
            "hallucination",
        )

    def test_pass_at_k_vs_pass_power_k(self) -> None:
        pass_at_3, pass_pow_3 = compute_reliability_metrics(0.85, 3)
        self.assertAlmostEqual(pass_at_3, 0.9966, places=4)
        self.assertAlmostEqual(pass_pow_3, 0.6141, places=4)

    def test_dated_snapshot_model_ids_resolve_exact_cache_floor(self) -> None:
        haiku_res = simulate_prompt_cache_economics(
            model="claude-haiku-4-5-20251001",
            static_prefix_tokens=2000,
            dynamic_suffix_tokens=500,
            dynamic_before_breakpoint=False,
            calls_per_day=50,
        )
        self.assertFalse(haiku_res.cache_eligible)
        self.assertIn("4096", haiku_res.reason)

        opus47_res = simulate_prompt_cache_economics(
            model="claude-opus-4-7-20260101",
            static_prefix_tokens=1600,
            dynamic_suffix_tokens=500,
            dynamic_before_breakpoint=False,
            calls_per_day=50,
        )
        self.assertFalse(opus47_res.cache_eligible)
        self.assertIn("2048", opus47_res.reason)

        sonnet5_res = simulate_prompt_cache_economics(
            model="claude-sonnet-5-20260501",
            static_prefix_tokens=1024,
            dynamic_suffix_tokens=500,
            dynamic_before_breakpoint=False,
            calls_per_day=50,
        )
        self.assertTrue(sonnet5_res.cache_eligible)


if __name__ == "__main__":
    unittest.main()
