"""Offline-reproducible P6 Governed Coding-Agent & Spec-Driven CI Gate Engine.

Implements Module M12 core mechanisms in Python 3.12+ stdlib with optional SDK
detection for `anthropic>=2.14.0,<3` and `claude_agent_sdk`.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import re
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class PermissionMode(StrEnum):
    """Six Claude Code permission modes (SRC-019)."""

    DEFAULT = "default"
    ACCEPT_EDITS = "acceptEdits"
    PLAN = "plan"
    AUTO = "auto"
    DONT_ASK = "dontAsk"
    BYPASS_PERMISSIONS = "bypassPermissions"


INTERACTIVE_CYCLE_ORDER: tuple[PermissionMode, ...] = (
    PermissionMode.DEFAULT,
    PermissionMode.ACCEPT_EDITS,
    PermissionMode.PLAN,
    PermissionMode.AUTO,
)


class SettingsLayer(StrEnum):
    """Settings precedence from highest to lowest (SRC-019)."""

    MANAGED = "managed"
    CLI = "cli"
    LOCAL = "local"
    PROJECT = "project"
    USER = "user"


LAYER_PRECEDENCE: tuple[SettingsLayer, ...] = (
    SettingsLayer.MANAGED,
    SettingsLayer.CLI,
    SettingsLayer.LOCAL,
    SettingsLayer.PROJECT,
    SettingsLayer.USER,
)


class SettingsPolicyError(ValueError):
    """Raised when a settings layer violates security/precedence invariants."""


class HookEvent(StrEnum):
    """Core Claude Code lifecycle hook events (SRC-019)."""

    PRE_TOOL_USE = "PreToolUse"
    POST_TOOL_USE = "PostToolUse"
    USER_PROMPT_SUBMIT = "UserPromptSubmit"
    STOP = "Stop"
    SUBAGENT_STOP = "SubagentStop"
    PRE_COMPACT = "PreCompact"


class HookDecision(StrEnum):
    ALLOW = "ALLOW"
    BLOCK = "BLOCK"
    WARN_NON_BLOCKING = "WARN_NON_BLOCKING"
    LOOP_GUARD_RELEASED = "LOOP_GUARD_RELEASED"


@dataclass(frozen=True)
class LayerConfig:
    """Configuration declared at a single Claude Code settings layer."""

    layer: SettingsLayer
    permission_mode: PermissionMode | None = None
    allow_rules: tuple[str, ...] = ()
    ask_rules: tuple[str, ...] = ()
    deny_rules: tuple[str, ...] = ()
    env: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class ResolvedSettings:
    """Effective merged settings after precedence and policy enforcement."""

    effective_mode: PermissionMode
    mode_source: SettingsLayer
    deny_rules: tuple[str, ...]
    allow_rules: tuple[str, ...]
    ask_rules: tuple[str, ...]
    env: dict[str, str]
    policy_violations: tuple[str, ...]


def cycle_interactive_mode(current: PermissionMode) -> PermissionMode:
    """Simulate Shift+Tab cycling: default -> acceptEdits -> plan -> auto."""
    if current not in INTERACTIVE_CYCLE_ORDER:
        return PermissionMode.DEFAULT
    idx = INTERACTIVE_CYCLE_ORDER.index(current)
    return INTERACTIVE_CYCLE_ORDER[(idx + 1) % len(INTERACTIVE_CYCLE_ORDER)]


class SettingsPrecedenceResolver:
    """Resolves Managed > CLI > Local > Project > User settings (SRC-019)."""

    FORBIDDEN_PROJECT_MODES: frozenset[PermissionMode] = frozenset(
        {PermissionMode.AUTO, PermissionMode.BYPASS_PERMISSIONS}
    )

    def resolve(
        self,
        layers: list[LayerConfig],
        *,
        strict_project_guard: bool = True,
    ) -> ResolvedSettings:
        by_layer: dict[SettingsLayer, LayerConfig] = {}
        for cfg in layers:
            by_layer[cfg.layer] = cfg

        violations: list[str] = []
        project_cfg = by_layer.get(SettingsLayer.PROJECT)
        if project_cfg and project_cfg.permission_mode in self.FORBIDDEN_PROJECT_MODES:
            msg = (
                f"Shared project .claude/settings.json cannot force-start into "
                f"'{project_cfg.permission_mode.value}'."
            )
            if strict_project_guard:
                raise SettingsPolicyError(msg)
            violations.append(msg)

        effective_mode = PermissionMode.DEFAULT
        mode_source = SettingsLayer.USER
        for layer in LAYER_PRECEDENCE:
            cfg = by_layer.get(layer)
            if cfg is None or cfg.permission_mode is None:
                continue
            if (
                layer == SettingsLayer.PROJECT
                and cfg.permission_mode in self.FORBIDDEN_PROJECT_MODES
            ):
                continue
            effective_mode = cfg.permission_mode
            mode_source = layer
            break

        # Deny rules accumulate across all layers and override allow/ask.
        deny_set: set[str] = set()
        allow_set: set[str] = set()
        ask_set: set[str] = set()
        merged_env: dict[str, str] = {}

        for layer in reversed(LAYER_PRECEDENCE):
            cfg = by_layer.get(layer)
            if cfg is None:
                continue
            merged_env.update(cfg.env)
            deny_set.update(cfg.deny_rules)
            allow_set.update(cfg.allow_rules)
            ask_set.update(cfg.ask_rules)

        # Explicit deny always wins over allow/ask regardless of mode.
        effective_allow = tuple(sorted(allow_set - deny_set))
        effective_ask = tuple(sorted(ask_set - deny_set))
        effective_deny = tuple(sorted(deny_set))

        return ResolvedSettings(
            effective_mode=effective_mode,
            mode_source=mode_source,
            deny_rules=effective_deny,
            allow_rules=effective_allow,
            ask_rules=effective_ask,
            env=merged_env,
            policy_violations=tuple(violations),
        )

    @staticmethod
    def is_tool_permitted(resolved: ResolvedSettings, tool_pattern: str) -> tuple[bool, str]:
        """Evaluate whether a tool call is permitted under resolved rules and mode."""
        for rule in resolved.deny_rules:
            if _matches_rule(rule, tool_pattern):
                return False, f"Blocked by explicit deny rule '{rule}' (overrides {resolved.effective_mode.value})."

        if resolved.effective_mode == PermissionMode.PLAN:
            if tool_pattern.startswith(("Edit", "Write", "Bash")):
                return False, "Blocked in 'plan' mode (read-only)."
            return True, "Allowed read-only tool in 'plan' mode."

        if resolved.effective_mode == PermissionMode.BYPASS_PERMISSIONS:
            return True, "Allowed in 'bypassPermissions' (explicit deny checked first)."

        for rule in resolved.allow_rules:
            if _matches_rule(rule, tool_pattern):
                return True, f"Allowed by rule '{rule}'."

        if resolved.effective_mode == PermissionMode.DONT_ASK:
            return False, "Auto-denied in 'dontAsk' headless mode (not in allow_rules)."

        if resolved.effective_mode == PermissionMode.ACCEPT_EDITS and tool_pattern.startswith(("Edit", "Write")):
            return True, "Auto-accepted edit in 'acceptEdits' mode."

        if resolved.effective_mode == PermissionMode.AUTO:
            return True, "Approved by 'auto' background classifier."

        return False, "Requires interactive confirmation in 'default' mode."


def _matches_rule(rule: str, tool_pattern: str) -> bool:
    """Match exact tool name or prefix wildcard like 'Bash(rm -rf*)'."""
    if rule == tool_pattern:
        return True
    if rule.endswith("*)") and "(" in rule and "(" in tool_pattern:
        prefix = rule[:-2]
        return tool_pattern.startswith(prefix)
    if rule.endswith("*"):
        return tool_pattern.startswith(rule[:-1])
    return False


@dataclass(frozen=True)
class HookExecutionResult:
    """Outcome of running a lifecycle hook script."""

    event: HookEvent
    hook_name: str
    exit_code: int
    stderr: str
    on_failure: str = "ignore"
    stop_hook_active: bool = False


@dataclass(frozen=True)
class HookEvaluation:
    """Evaluated hook decision with feedback propagated to the agent."""

    decision: HookDecision
    blocked: bool
    feedback_to_claude: str
    reason: str


class HookEvaluator:
    """Evaluates Claude Code hook exit codes (0 vs 2 vs on_failure='block')."""

    def __init__(self, max_consecutive_stop_blocks: int = 2) -> None:
        self._max_stop_blocks = max_consecutive_stop_blocks
        self._consecutive_stop_blocks = 0

    def evaluate(self, result: HookExecutionResult) -> HookEvaluation:
        is_stop_event = result.event in {HookEvent.STOP, HookEvent.SUBAGENT_STOP}

        if result.exit_code == 0:
            if is_stop_event:
                self._consecutive_stop_blocks = 0
            return HookEvaluation(
                decision=HookDecision.ALLOW,
                blocked=False,
                feedback_to_claude="",
                reason="Exit code 0: normal execution continues.",
            )

        if result.exit_code == 2:
            if is_stop_event:
                if result.stop_hook_active or self._consecutive_stop_blocks >= self._max_stop_blocks:
                    return HookEvaluation(
                        decision=HookDecision.LOOP_GUARD_RELEASED,
                        blocked=False,
                        feedback_to_claude="",
                        reason=(
                            "Stop hook loop guard triggered: releasing stop to prevent "
                            "infinite Stop/SubagentStop exit-2 loop."
                        ),
                    )
                self._consecutive_stop_blocks += 1

            return HookEvaluation(
                decision=HookDecision.BLOCK,
                blocked=True,
                feedback_to_claude=result.stderr.strip(),
                reason=f"Exit code 2 on {result.event.value}: blocked and stderr fed back to Claude.",
            )

        # Other non-zero exit codes are non-blocking unless on_failure="block" is set.
        if result.on_failure == "block":
            return HookEvaluation(
                decision=HookDecision.BLOCK,
                blocked=True,
                feedback_to_claude=result.stderr.strip() or f"Hook {result.hook_name} failed (exit {result.exit_code}).",
                reason=f"Exit code {result.exit_code} with on_failure='block': blocked.",
            )

        return HookEvaluation(
            decision=HookDecision.WARN_NON_BLOCKING,
            blocked=False,
            feedback_to_claude="",
            reason=f"Exit code {result.exit_code} without on_failure='block': non-blocking warning.",
        )


@dataclass(frozen=True)
class SkillMetadata:
    """Startup frontmatter loaded into context via progressive disclosure."""

    name: str
    description: str
    allowed_tools: tuple[str, ...] = ()
    startup_tokens: int = 0
    full_tokens: int = 0


@dataclass(frozen=True)
class SkillDocument:
    """Full parsed SKILL.md including on-demand body."""

    metadata: SkillMetadata
    body: str


class SkillParseError(ValueError):
    """Raised when a SKILL.md lacks valid YAML frontmatter."""


def _approx_tokens(text: str) -> int:
    return max(1, len(text.split()))


class SkillRegistry:
    """Progressive-disclosure SKILL.md registry (SRC-019)."""

    _FRONTMATTER_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*\n(.*)\Z", re.DOTALL)

    def __init__(self) -> None:
        self._skills: dict[str, SkillDocument] = {}
        self._activated: set[str] = set()

    def register_skill_markdown(self, raw_markdown: str) -> SkillMetadata:
        match = self._FRONTMATTER_RE.match(raw_markdown.strip())
        if not match:
            raise SkillParseError("SKILL.md must start with YAML frontmatter delimited by '---'.")

        fm_block, body = match.group(1), match.group(2).strip()
        parsed: dict[str, str] = {}
        for line in fm_block.splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#") or ":" not in stripped:
                continue
            key, val = stripped.split(":", 1)
            parsed[key.strip()] = val.strip().strip('"').strip("'")

        name = parsed.get("name", "")
        description = parsed.get("description", "")
        if not name or not description:
            raise SkillParseError("SKILL.md frontmatter requires both 'name' and 'description'.")

        raw_tools = parsed.get("allowed-tools", "")
        allowed_tools = tuple(t.strip() for t in raw_tools.split(",") if t.strip()) if raw_tools else ()

        startup_text = f"{name}: {description}"
        metadata = SkillMetadata(
            name=name,
            description=description,
            allowed_tools=allowed_tools,
            startup_tokens=_approx_tokens(startup_text),
            full_tokens=_approx_tokens(raw_markdown),
        )
        self._skills[name] = SkillDocument(metadata=metadata, body=body)
        return metadata

    def startup_manifest(self) -> list[SkillMetadata]:
        """Return only frontmatter metadata loaded at session startup."""
        return [doc.metadata for doc in self._skills.values()]

    def activate_skill(self, name: str) -> SkillDocument:
        """Load the full SKILL.md body on demand when the skill is invoked."""
        if name not in self._skills:
            raise KeyError(f"Unknown skill '{name}'.")
        self._activated.add(name)
        return self._skills[name]

    def progressive_disclosure_savings(self) -> dict[str, float | int]:
        startup_total = sum(d.metadata.startup_tokens for d in self._skills.values())
        full_total = sum(d.metadata.full_tokens for d in self._skills.values())
        ratio = round(1.0 - (startup_total / full_total), 4) if full_total else 0.0
        return {
            "skill_count": len(self._skills),
            "activated_count": len(self._activated),
            "startup_tokens": startup_total,
            "full_tokens": full_total,
            "savings_ratio": ratio,
        }


@dataclass(frozen=True)
class HeadlessRunConfig:
    """Validated configuration for `claude -p` headless CI execution (SRC-019)."""

    prompt: str
    output_format: str = "json"
    verbose: bool = False
    include_partial_messages: bool = False
    allowed_tools: tuple[str, ...] = ("Read", "Grep", "Glob")
    max_turns: int = 8
    permission_mode: PermissionMode = PermissionMode.DONT_ASK

    def validate(self) -> None:
        if self.output_format not in {"text", "json", "stream-json"}:
            raise ValueError(f"Unsupported output_format: {self.output_format}")
        if self.include_partial_messages and (self.output_format != "stream-json" or not self.verbose):
            raise ValueError(
                "--include-partial-messages requires --output-format stream-json paired with --verbose."
            )
        if self.max_turns < 1:
            raise ValueError("max_turns must be >= 1.")


@dataclass(frozen=True)
class WorktreeTask:
    """Coding-agent task isolated in `.claude/worktrees/<name>/` on `worktree-<name>`."""

    worktree_name: str
    spec_id: str
    owned_files: tuple[str, ...]
    agent_role: str

    @property
    def worktree_path(self) -> str:
        return f".claude/worktrees/{self.worktree_name}/"

    @property
    def branch_name(self) -> str:
        return f"worktree-{self.worktree_name}"


class WorktreeOwnershipError(ValueError):
    """Raised when parallel --worktree agents claim overlapping files."""


class WorktreeFleetCoordinator:
    """Coordinates parallel `--worktree` coding agents with disjoint file ownership."""

    def __init__(self) -> None:
        self._tasks: dict[str, WorktreeTask] = {}

    def register_task(self, task: WorktreeTask) -> None:
        if task.worktree_name in self._tasks:
            raise WorktreeOwnershipError(f"Duplicate worktree '{task.worktree_name}'.")
        for existing in self._tasks.values():
            overlap = sorted(set(existing.owned_files) & set(task.owned_files))
            if overlap:
                raise WorktreeOwnershipError(
                    f"File ownership conflict between '{existing.worktree_name}' and "
                    f"'{task.worktree_name}': {overlap}"
                )
        self._tasks[task.worktree_name] = task

    def list_tasks(self) -> list[WorktreeTask]:
        return list(self._tasks.values())

    @staticmethod
    def should_use_agent_teams(
        *,
        requires_peer_negotiation: bool,
        shared_task_list_needed: bool,
        token_budget_headroom: bool,
    ) -> tuple[bool, str]:
        """Gate Experimental Agent Teams (CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1)."""
        if requires_peer_negotiation and shared_task_list_needed and token_budget_headroom:
            return (
                True,
                "Experimental Agent Teams justified: peers need direct messaging and shared task list.",
            )
        return (
            False,
            "Prefer isolated --worktree subagents or single session: avoids Agent Teams token overhead.",
        )


@dataclass(frozen=True)
class PullRequestArtifact:
    """Artifact submitted by a coding agent to the deterministic CI gate."""

    pr_id: str
    spec_ids: tuple[str, ...]
    changed_files: tuple[str, ...]
    tests_total: int
    tests_passed: int
    lint_errors: int
    sast_high_findings: int
    specs_with_tests: tuple[str, ...]


@dataclass(frozen=True)
class CIGateVerdict:
    """Deterministic CI gate outcome independent of the coding agent runtime."""

    pr_id: str
    passed: bool
    requires_human_signoff: bool
    reasons: tuple[str, ...]
    artifact_digest: str


@dataclass(frozen=True)
class QualityMetrics:
    """Quality-adjusted AI SDLC metrics (rework & defect rates, never raw LOC)."""

    total_prs: int
    first_pass_ci_rate: float
    rework_rate: float
    escaped_defect_rate: float
    median_review_latency_hours: float


class DeterministicCIGate:
    """Verifies spec traceability, tests/lint/SAST, and tiered human sign-off."""

    HIGH_RISK_PREFIXES: tuple[str, ...] = ("payout/", "auth/", ".claude/", "ledger/")

    def __init__(self, known_specs: set[str]) -> None:
        self._known_specs = set(known_specs)

    def evaluate(self, pr: PullRequestArtifact) -> CIGateVerdict:
        reasons: list[str] = []

        if not pr.spec_ids:
            reasons.append("Missing spec traceability: PR must reference at least one specs/*.md ID.")
        else:
            unknown = sorted(set(pr.spec_ids) - self._known_specs)
            if unknown:
                reasons.append(f"Unknown spec IDs: {unknown}.")
            untested = sorted(set(pr.spec_ids) - set(pr.specs_with_tests))
            if untested:
                reasons.append(f"Specs lacking linked tests: {untested}.")

        if pr.tests_total <= 0 or pr.tests_passed < pr.tests_total:
            reasons.append(f"Unit/integration tests failed ({pr.tests_passed}/{pr.tests_total}).")
        if pr.lint_errors > 0:
            reasons.append(f"Lint errors present: {pr.lint_errors}.")
        if pr.sast_high_findings > 0:
            reasons.append(f"SAST high/critical findings present: {pr.sast_high_findings}.")

        high_risk = any(
            path.startswith(self.HIGH_RISK_PREFIXES) for path in pr.changed_files
        )
        requires_human = high_risk or len(pr.changed_files) > 10

        digest_payload = json.dumps(
            {
                "pr_id": pr.pr_id,
                "spec_ids": pr.spec_ids,
                "changed_files": pr.changed_files,
                "tests_passed": pr.tests_passed,
                "tests_total": pr.tests_total,
            },
            sort_keys=True,
        ).encode("utf-8")
        digest = hashlib.sha256(digest_payload).hexdigest()[:16]

        return CIGateVerdict(
            pr_id=pr.pr_id,
            passed=len(reasons) == 0,
            requires_human_signoff=requires_human,
            reasons=tuple(reasons),
            artifact_digest=digest,
        )

    @staticmethod
    def compute_quality_metrics(
        *,
        total_prs: int,
        first_pass_ci_passes: int,
        reworked_prs: int,
        escaped_defects: int,
        median_review_latency_hours: float,
    ) -> QualityMetrics:
        if total_prs <= 0:
            raise ValueError("total_prs must be > 0.")
        return QualityMetrics(
            total_prs=total_prs,
            first_pass_ci_rate=round(first_pass_ci_passes / total_prs, 4),
            rework_rate=round(reworked_prs / total_prs, 4),
            escaped_defect_rate=round(escaped_defects / total_prs, 4),
            median_review_latency_hours=round(median_review_latency_hours, 2),
        )


def optional_sdk_status() -> dict[str, bool]:
    """Check whether optional live SDKs are installed without requiring them."""
    return {
        "anthropic": importlib.util.find_spec("anthropic") is not None,
        "claude_agent_sdk": importlib.util.find_spec("claude_agent_sdk") is not None,
    }


def run_p6_coding_fleet_report() -> dict[str, Any]:
    """Execute the offline P6 Insurance Claims AI SDLC governance scenario."""
    resolver = SettingsPrecedenceResolver()
    project_escalation_blocked = False
    try:
        resolver.resolve(
            [
                LayerConfig(
                    layer=SettingsLayer.PROJECT,
                    permission_mode=PermissionMode.BYPASS_PERMISSIONS,
                )
            ]
        )
    except SettingsPolicyError:
        project_escalation_blocked = True

    resolved = resolver.resolve(
        [
            LayerConfig(
                layer=SettingsLayer.USER,
                permission_mode=PermissionMode.DEFAULT,
                allow_rules=("Read",),
            ),
            LayerConfig(
                layer=SettingsLayer.PROJECT,
                permission_mode=PermissionMode.ACCEPT_EDITS,
                allow_rules=("Edit", "Bash(pytest*)"),
            ),
            LayerConfig(
                layer=SettingsLayer.CLI,
                permission_mode=PermissionMode.DONT_ASK,
                deny_rules=("Bash(rm -rf*)",),
            ),
        ]
    )
    deny_overrides_allow, _ = resolver.is_tool_permitted(resolved, "Bash(rm -rf /tmp)")

    hook_eval = HookEvaluator(max_consecutive_stop_blocks=1)
    pre_tool_block = hook_eval.evaluate(
        HookExecutionResult(
            event=HookEvent.PRE_TOOL_USE,
            hook_name="block_prod_env_edit",
            exit_code=2,
            stderr="Policy violation: .env.prod is read-only.",
        )
    )
    stop_block_1 = hook_eval.evaluate(
        HookExecutionResult(
            event=HookEvent.STOP,
            hook_name="require_tests",
            exit_code=2,
            stderr="Run unittest before stopping.",
        )
    )
    stop_loop_guard = hook_eval.evaluate(
        HookExecutionResult(
            event=HookEvent.STOP,
            hook_name="require_tests",
            exit_code=2,
            stderr="Run unittest before stopping.",
            stop_hook_active=True,
        )
    )

    registry = SkillRegistry()
    registry.register_skill_markdown(
        """---
name: claims-triage-policy
description: Verify insurance claim payout rules and spec traceability before PR creation.
allowed-tools: Read, Grep, Glob
---
# Claims Triage Policy
Always verify SPEC-CLM-001 through SPEC-CLM-005 against unit tests.
Check that payout thresholds above $10,000 require human sign-off.
Ensure no secrets or PII fixtures are committed into tests.
"""
    )
    registry.register_skill_markdown(
        """---
name: sast-remediation
description: Triage and patch SAST findings in claims microservices without relaxing rules.
allowed-tools: Read, Edit, Grep
---
# SAST Remediation Guide
Never suppress bandit or semgrep rules with inline nosec comments without a security ticket.
Replace dynamic SQL string interpolation with parameterized queries.
"""
    )
    savings = registry.progressive_disclosure_savings()

    coordinator = WorktreeFleetCoordinator()
    coordinator.register_task(
        WorktreeTask(
            worktree_name="coverage-check",
            spec_id="SPEC-CLM-001",
            owned_files=("claims/coverage.py", "tests/test_coverage.py"),
            agent_role="coverage-engineer",
        )
    )
    coordinator.register_task(
        WorktreeTask(
            worktree_name="payout-guard",
            spec_id="SPEC-CLM-002",
            owned_files=("payout/disburse.py", "tests/test_disburse.py"),
            agent_role="payout-engineer",
        )
    )
    conflict_caught = False
    try:
        coordinator.register_task(
            WorktreeTask(
                worktree_name="fraud-overlap",
                spec_id="SPEC-CLM-003",
                owned_files=("payout/disburse.py",),
                agent_role="fraud-engineer",
            )
        )
    except WorktreeOwnershipError:
        conflict_caught = True

    headless = HeadlessRunConfig(
        prompt="Implement SPEC-CLM-002 payout guard",
        output_format="stream-json",
        verbose=True,
        include_partial_messages=True,
        allowed_tools=("Read", "Edit", "Bash(python -m unittest*)"),
        max_turns=6,
    )
    headless.validate()

    ci_gate = DeterministicCIGate(known_specs={"SPEC-CLM-001", "SPEC-CLM-002"})
    verdict = ci_gate.evaluate(
        PullRequestArtifact(
            pr_id="PR-412",
            spec_ids=("SPEC-CLM-002",),
            changed_files=("payout/disburse.py", "tests/test_disburse.py"),
            tests_total=14,
            tests_passed=14,
            lint_errors=0,
            sast_high_findings=0,
            specs_with_tests=("SPEC-CLM-002",),
        )
    )
    metrics = ci_gate.compute_quality_metrics(
        total_prs=50,
        first_pass_ci_passes=42,
        reworked_prs=6,
        escaped_defects=1,
        median_review_latency_hours=3.4,
    )

    return {
        "optional_sdks": optional_sdk_status(),
        "project_escalation_blocked": project_escalation_blocked,
        "effective_mode": resolved.effective_mode.value,
        "mode_source": resolved.mode_source.value,
        "deny_overrides_allow_permitted": deny_overrides_allow,
        "pre_tool_exit2_blocked": pre_tool_block.blocked,
        "stop_first_exit2_decision": stop_block_1.decision.value,
        "stop_loop_guard_decision": stop_loop_guard.decision.value,
        "skill_startup_savings_ratio": savings["savings_ratio"],
        "worktree_conflict_caught": conflict_caught,
        "ci_gate_passed": verdict.passed,
        "ci_gate_requires_human_signoff": verdict.requires_human_signoff,
        "quality_rework_rate": metrics.rework_rate,
        "quality_escaped_defect_rate": metrics.escaped_defect_rate,
    }


if __name__ == "__main__":
    print(json.dumps(run_p6_coding_fleet_report(), indent=2))
