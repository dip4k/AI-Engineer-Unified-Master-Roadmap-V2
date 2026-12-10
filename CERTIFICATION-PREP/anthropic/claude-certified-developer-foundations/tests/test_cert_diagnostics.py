"""Tests for cert_diagnostics.py covering core CCDV-F exam mechanics."""

from __future__ import annotations

import unittest

from cert_diagnostics import (
    CacheBlock,
    CapabilityRequirement,
    parse_sse_stream,
    score_mock_exam,
    select_capability_mechanism,
    validate_cache_breakpoints,
    validate_thinking_config,
)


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


if __name__ == "__main__":
    unittest.main()
