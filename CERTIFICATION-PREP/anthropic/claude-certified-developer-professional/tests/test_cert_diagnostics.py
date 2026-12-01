"""Unit tests for CCDV-P production diagnostic utilities."""

from __future__ import annotations

import unittest

from cert_diagnostics import (
    PairwiseJudgeSample,
    WorktreeResult,
    audit_judge_calibration,
    classify_stop_condition,
    compute_cohens_kappa,
    detect_duplicate_otel_spans,
    evaluate_exfiltration_guardrail,
    evaluate_worktree_merge_gate,
)


class StopConditionClassifierTests(unittest.TestCase):
    """Tests for Domain 2/4 stop-condition retry classification."""

    def test_rate_limit_retries_with_backoff(self) -> None:
        decision = classify_stop_condition(http_status=429, error_code="rate_limit_error", attempt=3)
        self.assertTrue(decision.should_retry)
        self.assertEqual(decision.action, "RETRY_WITH_BACKOFF")
        self.assertEqual(decision.recommended_backoff_seconds, 4.0)

    def test_spend_limit_trips_circuit_breaker_without_retry(self) -> None:
        decision = classify_stop_condition(http_status=429, error_code="enforced_spend_limit_reached")
        self.assertFalse(decision.should_retry)
        self.assertEqual(decision.action, "TRIP_CIRCUIT_BREAKER_ALERT")

    def test_max_tokens_does_not_retry(self) -> None:
        decision = classify_stop_condition(stop_reason="max_tokens")
        self.assertFalse(decision.should_retry)
        self.assertEqual(decision.action, "RAISE_OUTPUT_BUDGET_OR_CHUNK")

    def test_refusal_routes_to_safety_path(self) -> None:
        decision = classify_stop_condition(stop_reason="refusal")
        self.assertFalse(decision.should_retry)
        self.assertEqual(decision.action, "ROUTE_SAFETY_HANDLING")


class JudgeCalibrationTests(unittest.TestCase):
    """Tests for Domain 5 LLM-as-judge position-bias and kappa checks."""

    def test_position_biased_judge_withholds_gating_authority(self) -> None:
        # Judge always picks whichever item is in slot 1 (A in forward, B in swapped),
        # yielding 100% first-slot bias and poor agreement with human labels.
        samples = [
            PairwiseJudgeSample("1", human_winner="B", judge_forward_winner="A", judge_swapped_winner="B"),
            PairwiseJudgeSample("2", human_winner="B", judge_forward_winner="A", judge_swapped_winner="B"),
            PairwiseJudgeSample("3", human_winner="A", judge_forward_winner="A", judge_swapped_winner="B"),
            PairwiseJudgeSample("4", human_winner="B", judge_forward_winner="A", judge_swapped_winner="B"),
        ]
        report = audit_judge_calibration(samples)
        self.assertFalse(report.gate_authorized)
        self.assertEqual(report.first_slot_win_rate, 1.0)
        self.assertEqual(report.position_flip_rate, 1.0)

    def test_calibrated_symmetric_judge_authorizes_gate(self) -> None:
        samples = [
            PairwiseJudgeSample("1", human_winner="A", judge_forward_winner="A", judge_swapped_winner="A"),
            PairwiseJudgeSample("2", human_winner="B", judge_forward_winner="B", judge_swapped_winner="B"),
            PairwiseJudgeSample("3", human_winner="A", judge_forward_winner="A", judge_swapped_winner="A"),
            PairwiseJudgeSample("4", human_winner="B", judge_forward_winner="B", judge_swapped_winner="B"),
        ]
        report = audit_judge_calibration(samples)
        self.assertTrue(report.gate_authorized)
        self.assertEqual(report.cohens_kappa, 1.0)
        self.assertEqual(report.first_slot_win_rate, 0.5)
        self.assertEqual(report.position_flip_rate, 0.0)

    def test_cohens_kappa_chance_agreement_returns_zero(self) -> None:
        kappa = compute_cohens_kappa(["A", "A", "B", "B"], ["A", "B", "A", "B"])
        self.assertAlmostEqual(kappa, 0.0)


class ExfiltrationGuardrailTests(unittest.TestCase):
    """Tests for Domain 7 exfiltration triad and recipient allowlist enforcement."""

    def test_triad_with_unallowlisted_recipient_blocks_execution(self) -> None:
        verdict = evaluate_exfiltration_guardrail(
            private_data_access=True,
            untrusted_input_present=True,
            external_comm_requested=True,
            recipient="attacker@evil.example",
            allowed_domains=("company.com",),
            ticket_account_id="acct-100",
            target_account_id="acct-999",
            human_approved=False,
        )
        self.assertFalse(verdict.allowed)
        self.assertTrue(verdict.triad_active)
        self.assertTrue(verdict.requires_human_approval)
        self.assertEqual(verdict.risk_level, "CRITICAL")
        self.assertEqual(len(verdict.blocked_reasons), 3)

    def test_scoped_allowlisted_human_approved_send_succeeds(self) -> None:
        verdict = evaluate_exfiltration_guardrail(
            private_data_access=True,
            untrusted_input_present=True,
            external_comm_requested=True,
            recipient="support@company.com",
            allowed_domains=("company.com",),
            ticket_account_id="acct-100",
            target_account_id="acct-100",
            human_approved=True,
        )
        self.assertTrue(verdict.allowed)
        self.assertFalse(verdict.requires_human_approval)


class OtelDuplicateSpanTests(unittest.TestCase):
    """Tests for Domain 3 OTel duplicate-span and ZDR content detection."""

    def test_detects_stacked_anthropic_and_contrib_spans_and_zdr_leak(self) -> None:
        spans = [
            {
                "span_id": "s1",
                "trace_id": "t1",
                "instrumentation_scope": "anthropic.sdk",
                "attributes": {
                    "gen_ai.request.id": "req_123",
                    "gen_ai.input.messages": "secret customer SSN",
                },
            },
            {
                "span_id": "s2",
                "trace_id": "t1",
                "instrumentation_scope": "opentelemetry.instrumentation.genai.anthropic",
                "attributes": {"gen_ai.request.id": "req_123"},
            },
        ]
        report = detect_duplicate_otel_spans(spans, zdr_enforced=True)
        self.assertFalse(report.healthy)
        self.assertEqual(report.duplicate_clusters, (("s1", "s2"),))
        self.assertEqual(len(report.zdr_violations), 1)


class WorktreeMergeGateTests(unittest.TestCase):
    """Tests for Domain 8 parallel coding-agent worktree merge gate."""

    def test_blocks_overlapping_files_and_unapproved_shadow_review(self) -> None:
        results = [
            WorktreeResult(
                worktree_id="wt-auth",
                branch="agent/auth",
                touched_files=("src/auth.py", "src/shared.py"),
                tests_passed=True,
                lint_passed=True,
                ai_review_shadow_only=True,
                human_approved=False,
            ),
            WorktreeResult(
                worktree_id="wt-billing",
                branch="agent/billing",
                touched_files=("src/billing.py", "src/shared.py"),
                tests_passed=True,
                lint_passed=True,
                ai_review_shadow_only=False,
                human_approved=True,
            ),
        ]
        report = evaluate_worktree_merge_gate(results)
        self.assertFalse(report.gate_passed)
        self.assertEqual(report.overlapping_files, ("src/shared.py",))
        self.assertIn("wt-auth", report.blocked_worktrees)
        self.assertIn("shadow_ai_review_cannot_gate_without_human_approval", report.blocked_worktrees["wt-auth"])

    def test_disjoint_verified_worktrees_pass_merge_gate(self) -> None:
        results = [
            WorktreeResult(
                worktree_id="wt-1",
                branch="agent/1",
                touched_files=("src/a.py",),
                tests_passed=True,
                lint_passed=True,
                ai_review_shadow_only=False,
                human_approved=True,
            ),
            WorktreeResult(
                worktree_id="wt-2",
                branch="agent/2",
                touched_files=("src/b.py",),
                tests_passed=True,
                lint_passed=True,
                ai_review_shadow_only=True,
                human_approved=True,
            ),
        ]
        report = evaluate_worktree_merge_gate(results)
        self.assertTrue(report.gate_passed)
        self.assertEqual(report.merge_ready_worktrees, ("wt-1", "wt-2"))


if __name__ == "__main__":
    unittest.main()
