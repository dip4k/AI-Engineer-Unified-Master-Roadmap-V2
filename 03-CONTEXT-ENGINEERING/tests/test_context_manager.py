"""Unit tests for M03 Context Engineering & Memory Systems (`context_manager.py`)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from context_manager import (  # noqa: E402
    BudgetOverflowError,
    CacheBreakpoint,
    CacheLayoutError,
    CoALAMemoryStore,
    CoALAMemoryType,
    CompactionBoundaryError,
    ContextBudgetAssembler,
    ContextSegment,
    ConversationTurn,
    MemoryAccessError,
    PromptCacheLayoutValidator,
    Provenance,
    SafeCompactionGuard,
)


class TestContextBudgetAssembler(unittest.TestCase):
    def test_priority_eviction_preserves_chronological_order(self) -> None:
        assembler = ContextBudgetAssembler(max_tokens=160, reserve_output_tokens=60)
        segments = [
            ContextSegment("sys", "System policy.", Provenance.SYSTEM_POLICY, priority=100, order_index=0, pinned=True, token_count=20),
            ContextSegment("old_tool", "Huge old tool output", Provenance.TOOL_OUTPUT, priority=10, order_index=1, token_count=70),
            ContextSegment("mem", "Relevant episodic memory", Provenance.COALA_MEMORY, priority=70, order_index=2, token_count=30),
            ContextSegment("user", "Current claim question", Provenance.USER_INPUT, priority=95, order_index=3, pinned=True, token_count=25),
        ]
        result = assembler.assemble(segments)
        self.assertEqual([s.segment_id for s in result.kept_segments], ["sys", "mem", "user"])
        self.assertEqual([s.segment_id for s, _ in result.dropped_segments], ["old_tool"])
        self.assertEqual(result.used_tokens, 75)
        self.assertEqual(result.available_budget, 100)

    def test_pinned_overflow_raises(self) -> None:
        assembler = ContextBudgetAssembler(max_tokens=100, reserve_output_tokens=50)
        segments = [
            ContextSegment("sys", "Too big", Provenance.SYSTEM_POLICY, priority=100, order_index=0, pinned=True, token_count=60),
        ]
        with self.assertRaises(BudgetOverflowError):
            assembler.assemble(segments)


class TestPromptCacheLayoutValidator(unittest.TestCase):
    def setUp(self) -> None:
        self.validator = PromptCacheLayoutValidator()

    def test_model_cache_floors(self) -> None:
        expected = {
            "claude-opus-5-5": 512,
            "fable-5-2": 512,
            "mythos-5-1": 512,
            "claude-sonnet-5": 1024,
            "claude-opus-4-8": 1024,
            "claude-opus-4-7": 2048,
            "claude-opus-4-6": 4096,
            "claude-haiku-4-5": 4096,
        }
        for model, floor in expected.items():
            self.assertEqual(self.validator.get_model_floor(model), floor)

    def test_silent_bypass_below_floor(self) -> None:
        report = self.validator.validate(
            "claude-opus-4-6",
            [CacheBreakpoint(section="system", block_index=0, cumulative_prefix_tokens=2048, ttl="5m")],
        )
        self.assertEqual(len(report.active_cached_breakpoints), 0)
        self.assertEqual(len(report.silent_bypass_breakpoints), 1)
        self.assertEqual(report.estimated_write_multiplier, 1.0)

    def test_max_four_breakpoints_and_auto_cache_conflict(self) -> None:
        four_bps = [
            CacheBreakpoint("tools", 0, 600, "1h"),
            CacheBreakpoint("system", 0, 1200, "1h"),
            CacheBreakpoint("messages", 0, 1800, "5m"),
            CacheBreakpoint("messages", 1, 2400, "5m"),
        ]
        report = self.validator.validate("claude-sonnet-5-5", four_bps, auto_cache=False)
        self.assertEqual(len(report.active_cached_breakpoints), 4)
        self.assertEqual(report.estimated_write_multiplier, 2.0)
        self.assertEqual(report.estimated_read_multiplier, 0.1)

        with self.assertRaises(CacheLayoutError):
            self.validator.validate("claude-sonnet-5-5", four_bps, auto_cache=True)

        five_bps = four_bps + [CacheBreakpoint("messages", 2, 3000, "5m")]
        with self.assertRaises(CacheLayoutError):
            self.validator.validate("claude-sonnet-5-5", five_bps)

    def test_prefix_order_and_ttl_ordering_enforced(self) -> None:
        # Wrong section order: system before tools
        with self.assertRaises(CacheLayoutError):
            self.validator.validate(
                "claude-sonnet-5-5",
                [
                    CacheBreakpoint("system", 0, 600, "5m"),
                    CacheBreakpoint("tools", 0, 1200, "5m"),
                ],
            )

        # Wrong TTL order: 5m before 1h
        with self.assertRaises(CacheLayoutError):
            self.validator.validate(
                "claude-sonnet-5-5",
                [
                    CacheBreakpoint("tools", 0, 600, "5m"),
                    CacheBreakpoint("system", 0, 1200, "1h"),
                ],
            )


class TestCoALAMemoryStore(unittest.TestCase):
    def test_memory_20250818_commands_and_pii_redaction(self) -> None:
        store = CoALAMemoryStore()
        store.execute_memory_command(
            "create",
            path="/memories/claims/CLM-1.md",
            file_text="Claimant SSN 123-45-6789, email user@example.com, phone 555-234-5678.",
            memory_type=CoALAMemoryType.EPISODIC,
        )
        content = store.execute_memory_command("view", path="/memories/claims/CLM-1.md")
        self.assertIn("[REDACTED_SSN]", content)
        self.assertIn("[REDACTED_EMAIL]", content)
        self.assertIn("[REDACTED_PHONE]", content)
        self.assertNotIn("123-45-6789", content)

        store.execute_memory_command(
            "str_replace",
            path="/memories/claims/CLM-1.md",
            old_str="[REDACTED_PHONE].",
            new_str="[REDACTED_PHONE]. Status: open.",
        )
        store.execute_memory_command(
            "insert",
            path="/memories/claims/CLM-1.md",
            insert_line=1,
            insert_text="Deductible: $500",
        )
        store.execute_memory_command(
            "rename",
            old_path="/memories/claims/CLM-1.md",
            new_path="/memories/claims/CLM-1-archived.md",
        )
        self.assertIn("Deductible: $500", store.execute_memory_command("view", path="/memories/claims/CLM-1-archived.md"))
        store.execute_memory_command("delete", path="/memories/claims/CLM-1-archived.md")
        with self.assertRaises(MemoryAccessError):
            store.execute_memory_command("view", path="/memories/claims/CLM-1-archived.md")

    def test_path_traversal_and_consent_enforcement(self) -> None:
        store = CoALAMemoryStore()
        with self.assertRaises(MemoryAccessError):
            store.write("/memories/../etc/passwd", "bad")
        with self.assertRaises(MemoryAccessError):
            store.write("/memories/prefs.md", "prefers SMS", memory_type=CoALAMemoryType.SEMANTIC, consent_granted=False)
        # Working memory is allowed without persistent consent
        rec = store.write("/memories/scratch.md", "current turn", memory_type=CoALAMemoryType.WORKING, consent_granted=False)
        self.assertEqual(rec.memory_type, CoALAMemoryType.WORKING)

    def test_ttl_expiration_with_clock(self) -> None:
        now = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)
        store = CoALAMemoryStore(clock=lambda: now)
        store.write("/memories/session.md", "temp note", ttl_seconds=60)
        self.assertIsNotNone(store.read("/memories/session.md"))

        now = now + timedelta(seconds=61)
        self.assertIsNone(store.read("/memories/session.md"))


class TestSafeCompactionGuard(unittest.TestCase):
    def test_snaps_cut_point_to_avoid_orphaning_tool_use(self) -> None:
        guard = SafeCompactionGuard()
        turns = [
            ConversationTurn("t1", "user", "Look up claim CLM-8841"),
            ConversationTurn("t2", "assistant", "Calling lookup_claim", tool_use_ids=("toolu_1",)),
            ConversationTurn("t3", "user", "Claim found: $1,800", tool_result_ids=("toolu_1",)),
            ConversationTurn("t4", "assistant", "Estimated damage is $1,800."),
        ]
        # Requesting cut_index=2 would split t2 (tool_use) from t3 (tool_result)
        res = guard.compact(turns, target_cut_index=2)
        self.assertEqual(res.requested_cut_index, 2)
        self.assertEqual(res.safe_cut_index, 3)
        self.assertEqual([t.turn_id for t in res.compacted_turns], ["t1", "t2", "t3"])
        self.assertEqual([t.turn_id for t in res.retained_turns], ["t4"])

    def test_threshold_compaction_and_context_editing_mutually_exclusive(self) -> None:
        with self.assertRaises(CompactionBoundaryError):
            SafeCompactionGuard.validate_feature_combination(
                use_threshold_compaction=True,
                use_context_editing=True,
            )
        SafeCompactionGuard.validate_feature_combination(
            use_threshold_compaction=True,
            use_context_editing=False,
        )


if __name__ == "__main__":
    unittest.main()
