"""M03 Context Engineering & Memory Systems — Reference Implementation (Python 3.12+).

Implements offline-deterministic components for the P1 Insurance Claims AI:
1. Token-budgeted context assembly with priority and provenance tracking.
2. Prompt-cache layout validator (tools -> system -> messages, max 4 breakpoints,
   1h-before-5m TTL ordering, automatic-caching slot check, and model token floors).
3. CoALA memory store (working, episodic, semantic, procedural) with memory_20250818
   /memories file-system commands, TTL expiration, consent gating, and PII redaction.
4. Safe compaction boundary guard (never orphan tool_use from tool_result) and
   context-editing vs. threshold-compaction mutual-exclusivity check.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from enum import StrEnum
import os
import posixpath
import re
from typing import Any, Callable


# ---------------------------------------------------------------------------
# 1. Prompt Caching Constants & Model Floors (SRC-009, GA)
# ---------------------------------------------------------------------------

MODEL_CACHE_FLOORS: dict[str, int] = {
    # 512-token minimum tier
    "claude-opus-5-5": 512,
    "claude-sonnet-5-5": 512,
    "claude-haiku-5-5": 512,
    "fable-5-2": 512,
    "fable-5-1": 512,
    "mythos-5-2": 512,
    "mythos-5-1": 512,
    # 1,024-token minimum tier
    "claude-sonnet-5": 1024,
    "claude-opus-4-8": 1024,
    "claude-sonnet-4-6": 1024,
    "claude-opus-4-1": 1024,
    "claude-opus-4": 1024,
    "claude-sonnet-4": 1024,
    # 2,048-token minimum tier
    "claude-opus-4-7": 2048,
    # 4,096-token minimum tier
    "claude-opus-4-6": 4096,
    "claude-opus-4-5": 4096,
    "claude-haiku-4-5": 4096,
}

MAX_EXPLICIT_CACHE_BREAKPOINTS = 4
PREFIX_SECTION_ORDER: dict[str, int] = {"tools": 0, "system": 1, "messages": 2}
TTL_WRITE_MULTIPLIER: dict[str, float] = {"5m": 1.25, "1h": 2.0}
CACHE_READ_MULTIPLIER = 0.1


class ContextEngineeringError(ValueError):
    """Base error for context assembly, caching, memory, and compaction guards."""


class BudgetOverflowError(ContextEngineeringError):
    """Raised when pinned segments exceed the available token budget."""


class CacheLayoutError(ContextEngineeringError):
    """Raised when prompt cache configuration violates API 400 constraints."""


class MemoryAccessError(ContextEngineeringError):
    """Raised on invalid /memories paths, missing consent, or command errors."""


class CompactionBoundaryError(ContextEngineeringError):
    """Raised when compaction or context-editing config violates API invariants."""


def estimate_tokens(text: str) -> int:
    """Deterministic offline token estimator (~4 chars/token).

    In production, pair with `client.messages.count_tokens()` for exact billing counts.
    """
    stripped = text.strip()
    if not stripped:
        return 0
    return max(1, (len(stripped) + 3) // 4)


# ---------------------------------------------------------------------------
# 2. Token-Budgeted Context Assembly with Priority & Provenance
# ---------------------------------------------------------------------------


class Provenance(StrEnum):
    SYSTEM_POLICY = "system_policy"
    TOOL_SCHEMA = "tool_schema"
    COALA_MEMORY = "coala_memory"
    USER_INPUT = "user_input"
    ASSISTANT_TURN = "assistant_turn"
    TOOL_OUTPUT = "tool_output"
    RETRIEVED_DOC = "retrieved_doc"


@dataclass(frozen=True, slots=True)
class ContextSegment:
    """A candidate unit of context competing for the finite attention budget."""

    segment_id: str
    content: str
    provenance: Provenance
    priority: int
    order_index: int
    pinned: bool = False
    token_count: int | None = None

    @property
    def tokens(self) -> int:
        if self.token_count is not None:
            return self.token_count
        return estimate_tokens(self.content)


@dataclass(frozen=True, slots=True)
class BudgetedContext:
    """Result of assembling context within a strict token budget."""

    kept_segments: tuple[ContextSegment, ...]
    dropped_segments: tuple[tuple[ContextSegment, str], ...]
    used_tokens: int
    available_budget: int
    utilization_ratio: float


class ContextBudgetAssembler:
    """Assembles high-signal context within `max_tokens - reserve_output_tokens`."""

    def __init__(self, max_tokens: int, reserve_output_tokens: int = 1024) -> None:
        if max_tokens <= 0 or reserve_output_tokens < 0:
            raise BudgetOverflowError("max_tokens must be > 0 and reserve_output_tokens >= 0.")
        if reserve_output_tokens >= max_tokens:
            raise BudgetOverflowError("reserve_output_tokens must be less than max_tokens.")
        self.max_tokens = max_tokens
        self.reserve_output_tokens = reserve_output_tokens

    @property
    def available_budget(self) -> int:
        return self.max_tokens - self.reserve_output_tokens

    def assemble(self, segments: list[ContextSegment]) -> BudgetedContext:
        """Select pinned segments first, then greedily add by priority, preserving order."""
        budget = self.available_budget
        pinned = [s for s in segments if s.pinned]
        optional = [s for s in segments if not s.pinned]

        used = sum(s.tokens for s in pinned)
        if used > budget:
            raise BudgetOverflowError(
                f"Pinned segments require {used} tokens, exceeding budget of {budget}."
            )

        # Higher priority wins; tie-break by more recent order_index first.
        optional_ranked = sorted(
            optional,
            key=lambda s: (s.priority, s.order_index),
            reverse=True,
        )

        kept: list[ContextSegment] = list(pinned)
        dropped: list[tuple[ContextSegment, str]] = []

        for seg in optional_ranked:
            seg_tokens = seg.tokens
            if used + seg_tokens <= budget:
                kept.append(seg)
                used += seg_tokens
            else:
                dropped.append((seg, f"budget_exceeded(needed={seg_tokens}, remaining={budget - used})"))

        kept.sort(key=lambda s: s.order_index)
        dropped.sort(key=lambda item: item[0].order_index)
        utilization = round(used / budget, 4) if budget > 0 else 0.0

        return BudgetedContext(
            kept_segments=tuple(kept),
            dropped_segments=tuple(dropped),
            used_tokens=used,
            available_budget=budget,
            utilization_ratio=utilization,
        )


# ---------------------------------------------------------------------------
# 3. Prompt-Cache Layout Validator (SRC-009, GA)
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class CacheBreakpoint:
    """Represents a single explicit `cache_control` breakpoint in a request."""

    section: str  # "tools" | "system" | "messages"
    block_index: int
    cumulative_prefix_tokens: int
    ttl: str = "5m"  # "5m" | "1h"


@dataclass(frozen=True, slots=True)
class CacheValidationReport:
    """Validation outcome and cost multipliers for a prompt cache layout."""

    model: str
    model_floor_tokens: int
    explicit_breakpoints: int
    auto_cache_enabled: bool
    active_cached_breakpoints: tuple[CacheBreakpoint, ...]
    silent_bypass_breakpoints: tuple[CacheBreakpoint, ...]
    estimated_write_multiplier: float
    estimated_read_multiplier: float


class PromptCacheLayoutValidator:
    """Validates Anthropic prompt-caching rules before sending an API request."""

    @staticmethod
    def get_model_floor(model: str) -> int:
        if model not in MODEL_CACHE_FLOORS:
            raise CacheLayoutError(
                f"Unknown model '{model}' for cache floor lookup. "
                f"Known models: {', '.join(sorted(MODEL_CACHE_FLOORS))}"
            )
        return MODEL_CACHE_FLOORS[model]

    def validate(
        self,
        model: str,
        breakpoints: list[CacheBreakpoint],
        *,
        auto_cache: bool = False,
    ) -> CacheValidationReport:
        """Validate prefix order, breakpoint count, TTL ordering, and token floors.

        Raises `CacheLayoutError` for conditions that return HTTP 400.
        Reports breakpoints below the model's token floor as silent bypasses.
        """
        floor = self.get_model_floor(model)

        if len(breakpoints) > MAX_EXPLICIT_CACHE_BREAKPOINTS:
            raise CacheLayoutError(
                f"Too many explicit cache_control breakpoints ({len(breakpoints)} > "
                f"{MAX_EXPLICIT_CACHE_BREAKPOINTS}); API returns 400."
            )

        if auto_cache and len(breakpoints) >= MAX_EXPLICIT_CACHE_BREAKPOINTS:
            raise CacheLayoutError(
                "Automatic caching (top-level cache_control) cannot be enabled when all "
                "4 explicit breakpoint slots are occupied; API returns 400."
            )

        prev_rank: tuple[int, int] = (-1, -1)
        seen_5m = False
        active: list[CacheBreakpoint] = []
        silent_bypass: list[CacheBreakpoint] = []

        for bp in breakpoints:
            if bp.section not in PREFIX_SECTION_ORDER:
                raise CacheLayoutError(
                    f"Invalid section '{bp.section}'. Must follow tools -> system -> messages."
                )
            if bp.ttl not in TTL_WRITE_MULTIPLIER:
                raise CacheLayoutError(f"Unsupported cache TTL '{bp.ttl}'. Use '5m' or '1h'.")
            if bp.cumulative_prefix_tokens < 0:
                raise CacheLayoutError("cumulative_prefix_tokens must be >= 0.")

            rank = (PREFIX_SECTION_ORDER[bp.section], bp.block_index)
            if rank <= prev_rank:
                raise CacheLayoutError(
                    "Breakpoints must strictly follow tools -> system -> messages order."
                )
            prev_rank = rank

            # 1h entries must precede 5m entries if mixed; 5m before 1h triggers 400.
            if bp.ttl == "5m":
                seen_5m = True
            elif bp.ttl == "1h" and seen_5m:
                raise CacheLayoutError(
                    "Invalid TTL ordering: '1h' cache_control entries must precede '5m' "
                    "entries in the prefix; API returns 400."
                )

            if bp.cumulative_prefix_tokens < floor:
                silent_bypass.append(bp)
            else:
                active.append(bp)

        write_mult = (
            max((TTL_WRITE_MULTIPLIER[bp.ttl] for bp in active), default=1.0)
            if active
            else 1.0
        )
        read_mult = CACHE_READ_MULTIPLIER if active else 1.0

        return CacheValidationReport(
            model=model,
            model_floor_tokens=floor,
            explicit_breakpoints=len(breakpoints),
            auto_cache_enabled=auto_cache,
            active_cached_breakpoints=tuple(active),
            silent_bypass_breakpoints=tuple(silent_bypass),
            estimated_write_multiplier=write_mult,
            estimated_read_multiplier=read_mult,
        )


# ---------------------------------------------------------------------------
# 4. CoALA Memory Store + memory_20250818 Commands + PII Redaction
# ---------------------------------------------------------------------------


class CoALAMemoryType(StrEnum):
    WORKING = "working"
    EPISODIC = "episodic"
    SEMANTIC = "semantic"
    PROCEDURAL = "procedural"


_PII_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "[REDACTED_SSN]"),
    (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[REDACTED_EMAIL]"),
    (re.compile(r"\b(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b"), "[REDACTED_PHONE]"),
    (re.compile(r"\b(?:\d[ -]*?){13,16}\b"), "[REDACTED_CARD]"),
)


def redact_pii(text: str) -> str:
    """Deterministically redact common PII (SSN, email, phone, card numbers)."""
    redacted = text
    for pattern, replacement in _PII_PATTERNS:
        redacted = pattern.sub(replacement, redacted)
    return redacted


@dataclass(slots=True)
class MemoryRecord:
    """A single entry in the CoALA memory store mapped to `/memories/...`."""

    path: str
    memory_type: CoALAMemoryType
    content: str
    created_at: datetime
    updated_at: datetime
    expires_at: datetime | None = None
    consent_granted: bool = True

    def is_expired(self, now: datetime) -> bool:
        return self.expires_at is not None and now >= self.expires_at


class CoALAMemoryStore:
    """App-managed memory store supporting CoALA taxonomy & `memory_20250818` commands."""

    ROOT = "/memories"

    def __init__(self, clock: Callable[[], datetime] | None = None) -> None:
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        self._records: dict[str, MemoryRecord] = {}

    def _normalize_path(self, raw_path: str) -> str:
        if not raw_path.startswith(self.ROOT):
            raise MemoryAccessError(f"Path '{raw_path}' must reside under '{self.ROOT}'.")
        normalized = posixpath.normpath(raw_path)
        if normalized != self.ROOT and not normalized.startswith(f"{self.ROOT}/"):
            raise MemoryAccessError(f"Path traversal detected in '{raw_path}'.")
        return normalized

    def _purge_expired(self) -> None:
        now = self._clock()
        expired = [path for path, rec in self._records.items() if rec.is_expired(now)]
        for path in expired:
            del self._records[path]

    def write(
        self,
        path: str,
        content: str,
        *,
        memory_type: CoALAMemoryType = CoALAMemoryType.SEMANTIC,
        ttl_seconds: int | None = None,
        consent_granted: bool = True,
        redact: bool = True,
    ) -> MemoryRecord:
        """Create or overwrite a memory record with consent, PII redaction, and TTL."""
        self._purge_expired()
        norm_path = self._normalize_path(path)
        if norm_path == self.ROOT:
            raise MemoryAccessError("Cannot write directly to root directory '/memories'.")
        if memory_type != CoALAMemoryType.WORKING and not consent_granted:
            raise MemoryAccessError(
                f"Persistent {memory_type.value} memory write denied without user consent."
            )
        if ttl_seconds is not None and ttl_seconds <= 0:
            raise MemoryAccessError("ttl_seconds must be > 0 when specified.")

        now = self._clock()
        expires_at = now + timedelta(seconds=ttl_seconds) if ttl_seconds is not None else None
        clean_content = redact_pii(content) if redact else content

        record = MemoryRecord(
            path=norm_path,
            memory_type=memory_type,
            content=clean_content,
            created_at=now,
            updated_at=now,
            expires_at=expires_at,
            consent_granted=consent_granted,
        )
        self._records[norm_path] = record
        return record

    def read(self, path: str) -> MemoryRecord | None:
        self._purge_expired()
        norm_path = self._normalize_path(path)
        return self._records.get(norm_path)

    def list_by_type(self, memory_type: CoALAMemoryType) -> list[MemoryRecord]:
        self._purge_expired()
        return [r for r in self._records.values() if r.memory_type == memory_type]

    def execute_memory_command(self, command: str, **kwargs: Any) -> str:
        """Execute `memory_20250818` tool commands: view, create, str_replace, insert, delete, rename."""
        self._purge_expired()
        if command == "view":
            path = self._normalize_path(kwargs["path"])
            if path == self.ROOT:
                paths = sorted(self._records.keys())
                return "\n".join(paths) if paths else "(empty)"
            rec = self._records.get(path)
            if rec is None:
                # Support directory listing prefix
                prefix = f"{path}/"
                children = sorted(p for p in self._records if p.startswith(prefix))
                if children:
                    return "\n".join(children)
                raise MemoryAccessError(f"Memory path not found: {path}")
            return rec.content

        if command == "create":
            path = self._normalize_path(kwargs["path"])
            if path in self._records:
                raise MemoryAccessError(f"Memory file already exists: {path}")
            rec = self.write(
                path,
                kwargs["file_text"],
                memory_type=kwargs.get("memory_type", CoALAMemoryType.SEMANTIC),
                ttl_seconds=kwargs.get("ttl_seconds"),
                consent_granted=kwargs.get("consent_granted", True),
            )
            return f"created:{rec.path}"

        if command == "str_replace":
            path = self._normalize_path(kwargs["path"])
            rec = self._records.get(path)
            if rec is None:
                raise MemoryAccessError(f"Memory path not found: {path}")
            old_str = kwargs["old_str"]
            new_str = redact_pii(kwargs["new_str"])
            count = rec.content.count(old_str)
            if count != 1:
                raise MemoryAccessError(
                    f"str_replace requires exactly 1 match for old_str (found {count})."
                )
            rec.content = rec.content.replace(old_str, new_str, 1)
            rec.updated_at = self._clock()
            return f"updated:{rec.path}"

        if command == "insert":
            path = self._normalize_path(kwargs["path"])
            rec = self._records.get(path)
            if rec is None:
                raise MemoryAccessError(f"Memory path not found: {path}")
            insert_line = int(kwargs["insert_line"])
            insert_text = redact_pii(kwargs["insert_text"])
            lines = rec.content.splitlines()
            if insert_line < 0 or insert_line > len(lines):
                raise MemoryAccessError(f"insert_line {insert_line} out of range 0..{len(lines)}.")
            lines.insert(insert_line, insert_text)
            rec.content = "\n".join(lines)
            rec.updated_at = self._clock()
            return f"inserted:{rec.path}"

        if command == "delete":
            path = self._normalize_path(kwargs["path"])
            if path not in self._records:
                raise MemoryAccessError(f"Memory path not found: {path}")
            del self._records[path]
            return f"deleted:{path}"

        if command == "rename":
            old_path = self._normalize_path(kwargs["old_path"])
            new_path = self._normalize_path(kwargs["new_path"])
            if old_path not in self._records:
                raise MemoryAccessError(f"Memory path not found: {old_path}")
            if new_path in self._records:
                raise MemoryAccessError(f"Destination already exists: {new_path}")
            rec = self._records.pop(old_path)
            rec.path = new_path
            rec.updated_at = self._clock()
            self._records[new_path] = rec
            return f"renamed:{old_path}->{new_path}"

        raise MemoryAccessError(f"Unsupported memory_20250818 command: '{command}'.")


# ---------------------------------------------------------------------------
# 5. Safe Compaction Boundary Guard (SRC-011, Beta)
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class ConversationTurn:
    """Represents one message turn, tracking tool_use and tool_result block IDs."""

    turn_id: str
    role: str  # "user" | "assistant"
    text: str
    tool_use_ids: tuple[str, ...] = ()
    tool_result_ids: tuple[str, ...] = ()

    @property
    def tokens(self) -> int:
        return estimate_tokens(self.text) + 32 * (len(self.tool_use_ids) + len(self.tool_result_ids))


@dataclass(frozen=True, slots=True)
class CompactionResult:
    """Result of snapping a compaction cut point to a tool-pair-safe boundary."""

    requested_cut_index: int
    safe_cut_index: int
    compacted_turns: tuple[ConversationTurn, ...]
    retained_turns: tuple[ConversationTurn, ...]
    summary_block_text: str


class SafeCompactionGuard:
    """Ensures compaction never orphans a `tool_use` from its `tool_result`."""

    @staticmethod
    def validate_feature_combination(
        *,
        use_threshold_compaction: bool,
        use_context_editing: bool,
    ) -> None:
        """Enforce API constraint: `compact-2026-01-12` cannot be combined with context editing."""
        if use_threshold_compaction and use_context_editing:
            raise CompactionBoundaryError(
                "Threshold compaction (compact-2026-01-12) cannot be combined with "
                "context editing (context-management-2025-06-27) in the same request."
            )

    def find_safe_cut_index(self, turns: list[ConversationTurn], target_cut_index: int) -> int:
        """Adjust `target_cut_index` so `turns[:cut]` has no open `tool_use` without its `tool_result`."""
        if target_cut_index <= 0:
            return 0
        if target_cut_index >= len(turns):
            return len(turns)

        cut = target_cut_index
        while cut < len(turns):
            open_tool_uses: set[str] = set()
            for turn in turns[:cut]:
                open_tool_uses.update(turn.tool_use_ids)
                open_tool_uses.difference_update(turn.tool_result_ids)
            if not open_tool_uses:
                return cut
            cut += 1
        return len(turns)

    def compact(
        self,
        turns: list[ConversationTurn],
        target_cut_index: int,
        *,
        summary_prefix: str = "[SIGNED_COMPACTION_SUMMARY]",
    ) -> CompactionResult:
        """Compact `turns[:safe_cut]` into a summary block while preserving tool-call integrity."""
        safe_cut = self.find_safe_cut_index(turns, target_cut_index)
        compacted = tuple(turns[:safe_cut])
        retained = tuple(turns[safe_cut:])

        # Double-check invariant on retained tail: no orphaned tool_result without prior tool_use
        compacted_uses = {tid for t in compacted for tid in t.tool_use_ids}
        compacted_results = {tid for t in compacted for tid in t.tool_result_ids}
        if compacted_uses != compacted_results:
            raise CompactionBoundaryError(
                f"Unmatched tool_use/tool_result in compacted prefix: "
                f"uses={compacted_uses}, results={compacted_results}"
            )

        summary_lines = [f"{summary_prefix} Compacted {len(compacted)} turns:"]
        for t in compacted:
            snippet = t.text.replace("\n", " ")[:60]
            summary_lines.append(f"- ({t.role}) {t.turn_id}: {snippet}")

        return CompactionResult(
            requested_cut_index=target_cut_index,
            safe_cut_index=safe_cut,
            compacted_turns=compacted,
            retained_turns=retained,
            summary_block_text="\n".join(summary_lines),
        )


# ---------------------------------------------------------------------------
# 6. Optional Live SDK Helper (Guarded; never required for offline CI)
# ---------------------------------------------------------------------------


def build_live_client_if_configured() -> Any | None:
    """Lazy-load `anthropic.Anthropic` only if `ANTHROPIC_API_KEY` is set."""
    if not os.environ.get("ANTHROPIC_API_KEY"):
        return None
    import anthropic  # type: ignore[import-not-found]

    return anthropic.Anthropic(max_retries=2, timeout=30.0)


def main() -> None:
    """Run an offline Insurance Claims AI (P1) context-engineering walkthrough."""
    # 1. Token-budgeted assembly
    assembler = ContextBudgetAssembler(max_tokens=300, reserve_output_tokens=100)
    segments = [
        ContextSegment("sys_policy", "Claims triage policy: never invent damage estimates.", Provenance.SYSTEM_POLICY, priority=100, order_index=0, pinned=True),
        ContextSegment("mem_claimant", "Claimant prefers email updates; policy #POL-9921 active.", Provenance.COALA_MEMORY, priority=80, order_index=1),
        ContextSegment("old_tool", "Raw 1,200-char tow-truck invoice dump " + ("x" * 900), Provenance.TOOL_OUTPUT, priority=20, order_index=2),
        ContextSegment("user_turn", "Please check if windshield replacement is covered under CLM-8841.", Provenance.USER_INPUT, priority=95, order_index=3, pinned=True),
    ]
    budgeted = assembler.assemble(segments)
    print(f"Assembled {len(budgeted.kept_segments)}/{len(segments)} segments ({budgeted.used_tokens}/{budgeted.available_budget} tokens).")
    for seg, reason in budgeted.dropped_segments:
        print(f"Dropped {seg.segment_id}: {reason}")

    # 2. Prompt cache validation
    validator = PromptCacheLayoutValidator()
    report = validator.validate(
        model="claude-sonnet-5-5",
        breakpoints=[
            CacheBreakpoint(section="tools", block_index=0, cumulative_prefix_tokens=640, ttl="1h"),
            CacheBreakpoint(section="system", block_index=0, cumulative_prefix_tokens=1280, ttl="5m"),
        ],
    )
    print(
        f"Cache valid for {report.model} (floor={report.model_floor_tokens}): "
        f"{len(report.active_cached_breakpoints)} active, write_mult={report.estimated_write_multiplier}x"
    )

    # 3. CoALA memory + PII redaction
    store = CoALAMemoryStore()
    store.execute_memory_command(
        "create",
        path="/memories/claims/CLM-8841.md",
        file_text="Adjuster note: claimant SSN 123-45-6789, email alice@example.com, glass deductible $250.",
        memory_type=CoALAMemoryType.EPISODIC,
        ttl_seconds=86400,
    )
    print("Stored memory:", store.execute_memory_command("view", path="/memories/claims/CLM-8841.md"))

    # 4. Safe compaction boundary guard
    guard = SafeCompactionGuard()
    turns = [
        ConversationTurn("t1", "user", "Check policy POL-9921"),
        ConversationTurn("t2", "assistant", "Calling lookup_policy", tool_use_ids=("toolu_01",)),
        ConversationTurn("t3", "user", "Policy active, $250 glass deductible", tool_result_ids=("toolu_01",)),
        ConversationTurn("t4", "assistant", "Your glass deductible is $250."),
    ]
    compacted = guard.compact(turns, target_cut_index=2)
    print(f"Compaction requested_cut={compacted.requested_cut_index} -> safe_cut={compacted.safe_cut_index}")


if __name__ == "__main__":
    main()
