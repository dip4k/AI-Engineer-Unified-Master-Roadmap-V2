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
    def test_multi_block_complete_stream(self) -> None:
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
        res = parse_sse_stream(events)
        self.assertEqual(res.text, "Hello world!")
        self.assertEqual(res.stop_reason, "end_turn")
        self.assertTrue(res.is_complete)
        self.assertFalse(res.is_truncated)
        self.assertEqual(res.block_count, 2)

    def test_max_tokens_truncation_detected(self) -> None:
        events = [
            {"type": "content_block_start", "index": 0},
            {"type": "content_block_delta", "delta": {"type": "text_delta", "text": "Partial..."}},
            {"type": "content_block_stop", "index": 0},
            {"type": "message_delta", "delta": {"stop_reason": "max_tokens"}},
            {"type": "message_stop"},
        ]
        res = parse_sse_stream(events)
        self.assertTrue(res.is_complete)
        self.assertTrue(res.is_truncated)
        self.assertEqual(res.stop_reason, "max_tokens")

    def test_mid_stream_error_marks_incomplete(self) -> None:
        events = [
            {"type": "content_block_start", "index": 0},
            {"type": "content_block_delta", "delta": {"type": "text_delta", "text": "Start"}},
            {"type": "error", "error": {"type": "overloaded_error"}},
        ]
        res = parse_sse_stream(events)
        self.assertFalse(res.is_complete)
        self.assertEqual(res.error_type, "overloaded_error")


class TestCacheBreakpointValidator(unittest.TestCase):
    def test_layered_breakpoints_valid(self) -> None:
        blocks = [
            CacheBlock("tools", "tool_defs", 400, "static", has_breakpoint=False),
            CacheBlock("system", "system_prompt", 300, "static", has_breakpoint=True),
            CacheBlock("messages", "tenant_policy", 600, "periodic", has_breakpoint=True),
            CacheBlock("messages", "user_query", 50, "per_request", has_breakpoint=False),
        ]
        res = validate_cache_breakpoints(blocks, "claude-sonnet-5-5")
        self.assertTrue(res.valid)
        self.assertEqual(res.warnings, [])
        self.assertEqual(res.effective_cached_tokens, 1300)

    def test_breakpoint_on_per_request_warns(self) -> None:
        blocks = [
            CacheBlock("system", "sys", 600, "static", has_breakpoint=False),
            CacheBlock("messages", "user_query", 40, "per_request", has_breakpoint=True),
        ]
        res = validate_cache_breakpoints(blocks, "claude-sonnet-5-5")
        self.assertTrue(res.valid)
        self.assertTrue(any("per-request" in w for w in res.warnings))

    def test_below_opus_47_floor_warns(self) -> None:
        blocks = [
            CacheBlock("system", "sys", 1500, "static", has_breakpoint=True),
        ]
        res = validate_cache_breakpoints(blocks, "claude-opus-4-7")
        self.assertTrue(res.valid)
        self.assertTrue(any("2048" in w for w in res.warnings))

    def test_wrong_section_order_errors(self) -> None:
        blocks = [
            CacheBlock("system", "sys", 600, "static", has_breakpoint=True),
            CacheBlock("tools", "tool_defs", 400, "static", has_breakpoint=False),
        ]
        res = validate_cache_breakpoints(blocks, "claude-haiku-5-5")
        self.assertFalse(res.valid)


class TestCapabilitySelector(unittest.TestCase):
    def test_shared_external_api_picks_mcp_server(self) -> None:
        rec = select_capability_mechanism(
            CapabilityRequirement(
                needs_external_io=True,
                reused_across_apps=True,
                is_procedural_playbook=False,
                is_vendor_hosted_standard=False,
            )
        )
        self.assertEqual(rec.mechanism, "mcp_server")

    def test_procedural_playbook_picks_skill(self) -> None:
        rec = select_capability_mechanism(
            CapabilityRequirement(
                needs_external_io=False,
                reused_across_apps=True,
                is_procedural_playbook=True,
                is_vendor_hosted_standard=False,
            )
        )
        self.assertEqual(rec.mechanism, "skill")


class TestThinkingConfigGuard(unittest.TestCase):
    def test_budget_tokens_rejected_on_5x(self) -> None:
        res = validate_thinking_config(
            "claude-sonnet-5-5",
            thinking={"type": "enabled", "budget_tokens": 4096},
        )
        self.assertFalse(res.valid)
        self.assertTrue(any("budget_tokens" in e for e in res.errors))

    def test_adaptive_thinking_with_effort_passes(self) -> None:
        res = validate_thinking_config(
            "claude-opus-5-5",
            thinking={"type": "adaptive"},
            output_config={"effort": "high"},
        )
        self.assertTrue(res.valid)

    def test_assistant_prefill_rejected_on_46_plus(self) -> None:
        res = validate_thinking_config(
            "claude-sonnet-4-6",
            has_assistant_prefill=True,
        )
        self.assertFalse(res.valid)


class TestMockExamScorer(unittest.TestCase):
    def test_scoring_pass_threshold(self) -> None:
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
