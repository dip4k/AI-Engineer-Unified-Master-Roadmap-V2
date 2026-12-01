"""Offline stdlib unittest suite for Module M12 (coding_fleet.py)."""

from __future__ import annotations

import pathlib
import sys
import unittest

MODULE_DIR = pathlib.Path(__file__).resolve().parent.parent
if str(MODULE_DIR) not in sys.path:
    sys.path.insert(0, str(MODULE_DIR))

from coding_fleet import (  # noqa: E402
    DeterministicCIGate,
    HeadlessRunConfig,
    HookDecision,
    HookEvaluator,
    HookEvent,
    HookExecutionResult,
    LayerConfig,
    PermissionMode,
    PullRequestArtifact,
    SettingsLayer,
    SettingsPolicyError,
    SettingsPrecedenceResolver,
    SkillParseError,
    SkillRegistry,
    WorktreeFleetCoordinator,
    WorktreeOwnershipError,
    WorktreeTask,
    cycle_interactive_mode,
    run_p6_coding_fleet_report,
)


class TestSettingsPrecedenceResolver(unittest.TestCase):
    def test_managed_overrides_cli_and_lower_layers(self) -> None:
        resolver = SettingsPrecedenceResolver()
        resolved = resolver.resolve(
            [
                LayerConfig(layer=SettingsLayer.USER, permission_mode=PermissionMode.DEFAULT),
                LayerConfig(layer=SettingsLayer.PROJECT, permission_mode=PermissionMode.ACCEPT_EDITS),
                LayerConfig(layer=SettingsLayer.LOCAL, permission_mode=PermissionMode.PLAN),
                LayerConfig(layer=SettingsLayer.CLI, permission_mode=PermissionMode.BYPASS_PERMISSIONS),
                LayerConfig(layer=SettingsLayer.MANAGED, permission_mode=PermissionMode.DONT_ASK),
            ]
        )
        self.assertEqual(resolved.effective_mode, PermissionMode.DONT_ASK)
        self.assertEqual(resolved.mode_source, SettingsLayer.MANAGED)

    def test_project_cannot_force_auto_or_bypass(self) -> None:
        resolver = SettingsPrecedenceResolver()
        for bad_mode in (PermissionMode.AUTO, PermissionMode.BYPASS_PERMISSIONS):
            with self.subTest(mode=bad_mode):
                with self.assertRaises(SettingsPolicyError):
                    resolver.resolve(
                        [LayerConfig(layer=SettingsLayer.PROJECT, permission_mode=bad_mode)]
                    )

    def test_explicit_deny_overrides_bypass_and_allow(self) -> None:
        resolver = SettingsPrecedenceResolver()
        resolved = resolver.resolve(
            [
                LayerConfig(
                    layer=SettingsLayer.CLI,
                    permission_mode=PermissionMode.BYPASS_PERMISSIONS,
                    allow_rules=("Bash(rm -rf*)",),
                ),
                LayerConfig(
                    layer=SettingsLayer.MANAGED,
                    deny_rules=("Bash(rm -rf*)",),
                ),
            ]
        )
        permitted, reason = resolver.is_tool_permitted(resolved, "Bash(rm -rf /)")
        self.assertFalse(permitted)
        self.assertIn("deny", reason.lower())

    def test_shift_tab_cycle_excludes_dont_ask_and_bypass(self) -> None:
        seq = [PermissionMode.DEFAULT]
        for _ in range(4):
            seq.append(cycle_interactive_mode(seq[-1]))
        self.assertEqual(
            seq,
            [
                PermissionMode.DEFAULT,
                PermissionMode.ACCEPT_EDITS,
                PermissionMode.PLAN,
                PermissionMode.AUTO,
                PermissionMode.DEFAULT,
            ],
        )


class TestHookEvaluator(unittest.TestCase):
    def test_exit_0_vs_exit_2_vs_on_failure_block(self) -> None:
        ev = HookEvaluator()
        ok = ev.evaluate(HookExecutionResult(HookEvent.PRE_TOOL_USE, "lint", 0, ""))
        self.assertEqual(ok.decision, HookDecision.ALLOW)
        self.assertFalse(ok.blocked)

        blk = ev.evaluate(HookExecutionResult(HookEvent.PRE_TOOL_USE, "guard", 2, "Blocked .env"))
        self.assertEqual(blk.decision, HookDecision.BLOCK)
        self.assertTrue(blk.blocked)
        self.assertEqual(blk.feedback_to_claude, "Blocked .env")

        warn = ev.evaluate(HookExecutionResult(HookEvent.POST_TOOL_USE, "fmt", 1, "minor"))
        self.assertEqual(warn.decision, HookDecision.WARN_NON_BLOCKING)
        self.assertFalse(warn.blocked)

        fail_block = ev.evaluate(
            HookExecutionResult(HookEvent.POST_TOOL_USE, "fmt", 1, "strict fail", on_failure="block")
        )
        self.assertEqual(fail_block.decision, HookDecision.BLOCK)
        self.assertTrue(fail_block.blocked)

    def test_stop_hook_infinite_loop_guard(self) -> None:
        ev = HookEvaluator(max_consecutive_stop_blocks=1)
        first = ev.evaluate(HookExecutionResult(HookEvent.STOP, "tests", 2, "Run tests"))
        self.assertEqual(first.decision, HookDecision.BLOCK)
        self.assertTrue(first.blocked)

        second = ev.evaluate(
            HookExecutionResult(HookEvent.STOP, "tests", 2, "Run tests", stop_hook_active=True)
        )
        self.assertEqual(second.decision, HookDecision.LOOP_GUARD_RELEASED)
        self.assertFalse(second.blocked)


class TestSkillRegistry(unittest.TestCase):
    def test_progressive_disclosure_and_missing_frontmatter(self) -> None:
        reg = SkillRegistry()
        meta = reg.register_skill_markdown(
            """---
name: claim-audit
description: Audit claim payout diffs against spec rules.
allowed-tools: Read, Grep
---
# Full Instructions
Step 1: Inspect payout/disburse.py.
Step 2: Verify human approval thresholds above $10,000.
Step 3: Check unit tests in tests/test_disburse.py.
"""
        )
        self.assertEqual(meta.name, "claim-audit")
        self.assertEqual(meta.allowed_tools, ("Read", "Grep"))
        self.assertLess(meta.startup_tokens, meta.full_tokens)

        savings = reg.progressive_disclosure_savings()
        self.assertEqual(savings["activated_count"], 0)
        self.assertGreater(savings["savings_ratio"], 0.0)

        doc = reg.activate_skill("claim-audit")
        self.assertIn("payout/disburse.py", doc.body)
        self.assertEqual(reg.progressive_disclosure_savings()["activated_count"], 1)

        with self.assertRaises(SkillParseError):
            reg.register_skill_markdown("# Missing frontmatter")


class TestWorktreeAndHeadless(unittest.TestCase):
    def test_worktree_disjoint_ownership_and_conflict(self) -> None:
        coord = WorktreeFleetCoordinator()
        t1 = WorktreeTask("cov", "SPEC-1", ("claims/cov.py",), "coverage")
        self.assertEqual(t1.worktree_path, ".claude/worktrees/cov/")
        self.assertEqual(t1.branch_name, "worktree-cov")
        coord.register_task(t1)

        with self.assertRaises(WorktreeOwnershipError):
            coord.register_task(WorktreeTask("dup", "SPEC-2", ("claims/cov.py",), "fraud"))

    def test_headless_stream_json_requires_verbose_for_partials(self) -> None:
        bad = HeadlessRunConfig(
            prompt="Run audit",
            output_format="stream-json",
            verbose=False,
            include_partial_messages=True,
        )
        with self.assertRaises(ValueError):
            bad.validate()

        good = HeadlessRunConfig(
            prompt="Run audit",
            output_format="stream-json",
            verbose=True,
            include_partial_messages=True,
        )
        good.validate()

    def test_agent_teams_gate(self) -> None:
        ok, _ = WorktreeFleetCoordinator.should_use_agent_teams(
            requires_peer_negotiation=True,
            shared_task_list_needed=True,
            token_budget_headroom=True,
        )
        self.assertTrue(ok)
        no, _ = WorktreeFleetCoordinator.should_use_agent_teams(
            requires_peer_negotiation=False,
            shared_task_list_needed=True,
            token_budget_headroom=True,
        )
        self.assertFalse(no)


class TestDeterministicCIGate(unittest.TestCase):
    def test_ci_gate_traceability_sast_and_human_signoff(self) -> None:
        gate = DeterministicCIGate(known_specs={"SPEC-CLM-001", "SPEC-CLM-002"})
        passed = gate.evaluate(
            PullRequestArtifact(
                pr_id="PR-10",
                spec_ids=("SPEC-CLM-001",),
                changed_files=("payout/ledger.py", "tests/test_ledger.py"),
                tests_total=10,
                tests_passed=10,
                lint_errors=0,
                sast_high_findings=0,
                specs_with_tests=("SPEC-CLM-001",),
            )
        )
        self.assertTrue(passed.passed)
        self.assertTrue(passed.requires_human_signoff)

        failed = gate.evaluate(
            PullRequestArtifact(
                pr_id="PR-11",
                spec_ids=("SPEC-CLM-002",),
                changed_files=("claims/rules.py",),
                tests_total=5,
                tests_passed=4,
                lint_errors=2,
                sast_high_findings=1,
                specs_with_tests=(),
            )
        )
        self.assertFalse(failed.passed)
        self.assertGreaterEqual(len(failed.reasons), 3)

    def test_p6_report_end_to_end(self) -> None:
        report = run_p6_coding_fleet_report()
        self.assertTrue(report["project_escalation_blocked"])
        self.assertEqual(report["effective_mode"], "dontAsk")
        self.assertFalse(report["deny_overrides_allow_permitted"])
        self.assertTrue(report["pre_tool_exit2_blocked"])
        self.assertEqual(report["stop_loop_guard_decision"], "LOOP_GUARD_RELEASED")
        self.assertTrue(report["worktree_conflict_caught"])
        self.assertTrue(report["ci_gate_passed"])


if __name__ == "__main__":
    unittest.main()
