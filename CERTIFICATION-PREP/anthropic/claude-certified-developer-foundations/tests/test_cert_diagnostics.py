"""Tests for cert_diagnostics.py covering core CCDV-F exam mechanics."""

from __future__ import annotations

import unittest

from cert_diagnostics import (
    CacheBlock,
    CapabilityRequirement,
    ToolInputStreamAccumulator,
    build_tool_result_message,
    estimate_cache_savings_ratio,
    fail_closed_pre_tool_hook,
    output_cost_share,
    parse_sse_stream,
    reconcile_batch_results,
    score_mock_exam,
    select_capability_mechanism,
    validate_cache_breakpoints,
    validate_order_business_rules,
    validate_thinking_config,
)
from datetime import date


class TestSSEStreamParser(unittest.TestCase):
    """Tests for SSE stream assembly, stop_reason handling, and error detection."""

    def test_multi_block_complete_stream(self) -> None:
        """Verify multi-block text assembly and message_stop completion state."""
        events = [
            {"type": "message_start"},
            {"type": "content_block_start", "index": 0},
            {"type": "content_block_delta", "delta": {"type": "text_delta", "text": "Hello "}},
            {"type": "content_block_stop", "index": 0},
            {"type": "content_block_start", "index": 1},
            {"type": "content_block_delta", "delta": {"type": "text_delta", "text": "world!"}},
            {"type": "content_block_stop", "index": 1},
            {"type": "message_delta", "delta": {"stop_reason": "end_turn"}},
            {"type": "message_stop"},
        ]
        result = parse_sse_stream(events)
        self.assertEqual(result.text, "Hello world!")
        self.assertEqual(result.stop_reason, "end_turn")
        self.assertTrue(result.is_complete)
        self.assertFalse(result.is_truncated)
        self.assertEqual(result.block_count, 2)

    def test_max_tokens_truncation_detected(self) -> None:
        """Verify stop_reason='max_tokens' flags the stream as truncated."""
        events = [
            {"type": "content_block_start", "index": 0},
            {"type": "content_block_delta", "delta": {"type": "text_delta", "text": "Partial..."}},
            {"type": "content_block_stop", "index": 0},
            {"type": "message_delta", "delta": {"stop_reason": "max_tokens"}},
            {"type": "message_stop"},
        ]
        result = parse_sse_stream(events)
        self.assertTrue(result.is_complete)
        self.assertTrue(result.is_truncated)
        self.assertEqual(result.stop_reason, "max_tokens")

    def test_mid_stream_error_marks_incomplete(self) -> None:
        """Verify mid-stream SSE error events mark the response incomplete."""
        events = [
            {"type": "content_block_start", "index": 0},
            {"type": "content_block_delta", "delta": {"type": "text_delta", "text": "Start"}},
            {"type": "error", "error": {"type": "overloaded_error"}},
        ]
        result = parse_sse_stream(events)
        self.assertFalse(result.is_complete)
        self.assertEqual(result.error_type, "overloaded_error")


class TestCacheBreakpointValidator(unittest.TestCase):
    """Tests for prompt cache prefix order, token floors, and volatility warnings."""

    def test_layered_breakpoints_valid(self) -> None:
        """Verify Tools -> System -> Messages layered breakpoints pass validation."""
        blocks = [
            CacheBlock("tools", "tool_defs", 400, "static", has_breakpoint=False),
            CacheBlock("system", "system_prompt", 300, "static", has_breakpoint=True),
            CacheBlock("messages", "tenant_policy", 600, "periodic", has_breakpoint=True),
            CacheBlock("messages", "user_query", 50, "per_request", has_breakpoint=False),
        ]
        result = validate_cache_breakpoints(blocks, "claude-sonnet-5-5")
        self.assertTrue(result.valid)
        self.assertEqual(result.warnings, [])
        self.assertEqual(result.effective_cached_tokens, 1300)

    def test_breakpoint_on_per_request_warns(self) -> None:
        """Verify placing a cache breakpoint on per-request text emits a warning."""
        blocks = [
            CacheBlock("system", "sys", 600, "static", has_breakpoint=False),
            CacheBlock("messages", "user_query", 40, "per_request", has_breakpoint=True),
        ]
        result = validate_cache_breakpoints(blocks, "claude-sonnet-5-5")
        self.assertTrue(result.valid)
        self.assertTrue(any("per-request" in warning for warning in result.warnings))

    def test_below_haiku_55_floor_warns(self) -> None:
        """Verify blocks below the 512-token claude-haiku-5-5 floor emit a warning."""
        blocks = [
            CacheBlock("system", "sys", 256, "static", has_breakpoint=True),
        ]
        result = validate_cache_breakpoints(blocks, "claude-haiku-5-5")
        self.assertTrue(result.valid)
        self.assertTrue(any("512" in warning for warning in result.warnings))

    def test_wrong_section_order_errors(self) -> None:
        """Verify out-of-order System -> Tools blocks fail validation."""
        blocks = [
            CacheBlock("system", "sys", 600, "static", has_breakpoint=True),
            CacheBlock("tools", "tool_defs", 400, "static", has_breakpoint=False),
        ]
        result = validate_cache_breakpoints(blocks, "claude-haiku-5-5")
        self.assertFalse(result.valid)


class TestCapabilitySelector(unittest.TestCase):
    """Tests for selecting MCP servers vs. Skills based on capability requirements."""

    def test_shared_external_api_picks_mcp_server(self) -> None:
        """Verify shared external I/O requirements map to an MCP server."""
        recommendation = select_capability_mechanism(
            CapabilityRequirement(
                needs_external_io=True,
                reused_across_apps=True,
                is_procedural_playbook=False,
                is_vendor_hosted_standard=False,
            )
        )
        self.assertEqual(recommendation.mechanism, "mcp_server")

    def test_procedural_playbook_picks_skill(self) -> None:
        """Verify reusable procedural playbooks map to a Skill."""
        recommendation = select_capability_mechanism(
            CapabilityRequirement(
                needs_external_io=False,
                reused_across_apps=True,
                is_procedural_playbook=True,
                is_vendor_hosted_standard=False,
            )
        )
        self.assertEqual(recommendation.mechanism, "skill")


class TestThinkingConfigGuard(unittest.TestCase):
    """Tests for model-generation thinking and prefill parameter guards."""

    def test_budget_tokens_rejected_on_5x(self) -> None:
        """Verify legacy budget_tokens is rejected on Claude 5.x models."""
        result = validate_thinking_config(
            "claude-sonnet-5-5",
            thinking={"type": "enabled", "budget_tokens": 4096},
        )
        self.assertFalse(result.valid)
        self.assertTrue(any("budget_tokens" in error for error in result.errors))

    def test_adaptive_thinking_with_effort_passes(self) -> None:
        """Verify adaptive thinking paired with output_config.effort passes."""
        result = validate_thinking_config(
            "claude-opus-5-5",
            thinking={"type": "adaptive"},
            output_config={"effort": "high"},
        )
        self.assertTrue(result.valid)

    def test_assistant_prefill_rejected_on_55(self) -> None:
        """Verify assistant prefill is rejected on Claude 5.5 (and 4.6+) models."""
        result = validate_thinking_config(
            "claude-haiku-5-5",
            has_assistant_prefill=True,
        )
        self.assertFalse(result.valid)


class TestMockExamScorer(unittest.TestCase):
    """Tests for mock exam scoring and per-domain breakdown."""

    def test_scoring_pass_threshold(self) -> None:
        """Verify scaled score calculation, pass threshold, and domain breakdown."""
        key = {f"Q{i}": "B" for i in range(1, 11)}
        domains = {f"Q{i}": f"D{(i % 2) + 1}" for i in range(1, 11)}
        answers = {f"Q{i}": ("B" if i <= 7 else "A") for i in range(1, 11)}
        report = score_mock_exam(answers, key, domains)
        self.assertEqual(report.correct_count, 7)
        self.assertEqual(report.scaled_score, 730)
        self.assertTrue(report.passed)
        self.assertIn("D1", report.domain_breakdown)
        self.assertIn("D2", report.domain_breakdown)


class TestDec2026ExamMechanics(unittest.TestCase):
    """Tests for Dec 2026 CCDV-F v1.1 streaming, batch, validation, hook, and cost helpers."""

    def test_tool_input_stream_accumulator_waits_for_block_stop(self) -> None:
        """Verify input_json_delta buffers per block index until content_block_stop."""
        acc = ToolInputStreamAccumulator()
        events = [
            {"type": "content_block_start", "index": 0, "content_block": {"type": "tool_use", "name": "price"}},
            {"type": "content_block_delta", "index": 0, "delta": {"type": "input_json_delta", "partial_json": '{"discounts": [10'}},
            {"type": "content_block_delta", "index": 0, "delta": {"type": "input_json_delta", "partial_json": ', 20]}'}},
        ]
        for ev in events:
            acc.handle_event(ev)
        self.assertEqual(acc.completed_calls, [])
        acc.handle_event({"type": "content_block_stop", "index": 0})
        self.assertEqual(len(acc.completed_calls), 1)
        self.assertEqual(acc.completed_calls[0]["input"], {"discounts": [10, 20]})

    def test_build_tool_result_message_places_results_before_text(self) -> None:
        """Verify parallel tool_result blocks precede any trailing text in one user message."""
        msg = build_tool_result_message(
            [("tu_1", "ok", False), ("tu_2", "err", True)],
            trailing_note="Here are the results.",
        )
        self.assertEqual(msg["role"], "user")
        self.assertEqual([b["type"] for b in msg["content"]], ["tool_result", "tool_result", "text"])

    def test_validate_order_business_rules_catches_negative_qty_and_past_date(self) -> None:
        """Verify post-parse business validation catches constraints schemas do not enforce."""
        errors = validate_order_business_rules(
            {"quantity": -3, "delivery_date": "2019-05-01"},
            today=date(2026, 12, 14),
        )
        self.assertEqual(len(errors), 2)

    def test_reconcile_batch_results_matches_by_custom_id(self) -> None:
        """Verify out-of-order batch outputs reconcile by custom_id and classify failures."""
        reqs = {"b": {}, "a": {}, "c": {}, "d": {}}
        results = [
            {"custom_id": "c", "result": {"type": "errored", "error": {"type": "invalid_request_error"}}},
            {"custom_id": "a", "result": {"type": "succeeded"}},
            {"custom_id": "b", "result": {"type": "expired"}},
        ]
        report = reconcile_batch_results(reqs, results)
        self.assertEqual(report["succeeded"], ["a"])
        self.assertEqual(report["fix_before_retry"], ["c"])
        self.assertEqual(report["retry_unchanged"], ["b", "d"])

    def test_fail_closed_pre_tool_hook_denies_on_timeout(self) -> None:
        """Verify exceptions in a policy check produce a deterministic deny decision."""
        def broken_policy(_name: str, _inp: dict) -> bool:
            raise TimeoutError("policy service unreachable")

        out = fail_closed_pre_tool_hook("transfer", {"amount": 500}, broken_policy)
        self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_cost_and_cache_math(self) -> None:
        """Verify ~90% cache savings at 1,000 req/hr and ~92% output cost share."""
        savings = estimate_cache_savings_ratio(1000, write_multiplier=1.25, read_multiplier=0.10)
        self.assertAlmostEqual(savings, 0.89885, places=4)
        share = output_cost_share(1200, 2800, output_to_input_price_ratio=5.0)
        self.assertAlmostEqual(share, 0.92105, places=4)


if __name__ == "__main__":
    unittest.main()
