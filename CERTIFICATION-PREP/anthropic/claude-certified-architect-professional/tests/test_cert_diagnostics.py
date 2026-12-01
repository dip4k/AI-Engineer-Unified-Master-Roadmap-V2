"""Stdlib unittest suite for CCAR-P architecture diagnostics."""

from __future__ import annotations

import unittest

from cert_diagnostics import (
    CACHE_TOKEN_FLOORS,
    CCAR_P_DOMAINS,
    DeploymentConstraints,
    IdempotentToolExecutor,
    RetrievalProfile,
    WorkflowStep,
    evaluate_hitl_gate,
    score_mock_exam,
    select_retrieval_architecture,
    solve_deployment_architecture,
    validate_cache_floor,
)


class TestDeploymentSolver(unittest.TestCase):
    def test_residency_forces_cloud_marketplace_over_anthropic_api(self) -> None:
        rec = solve_deployment_architecture(
            DeploymentConstraints(
                require_cloud_residency=True,
                preferred_cloud="aws",
                prefer_managed_agent_runtime=True,
                require_zero_feature_lag=True,
            )
        )
        self.assertEqual(rec.surface, "amazon_bedrock")
        self.assertEqual(rec.runtime, "self_hosted_agent_sdk")
        self.assertEqual(rec.binding_constraint, "cloud_data_residency")
        self.assertIn("anthropic_api", rec.rejected_reasons)
        self.assertIn("claude_managed_agents", rec.rejected_reasons)
        self.assertEqual(len(rec.warnings), 2)

    def test_foundry_warns_on_400_excluded_features(self) -> None:
        rec = solve_deployment_architecture(
            DeploymentConstraints(
                require_cloud_residency=True,
                preferred_cloud="azure",
                required_features=("dynamic_filtering", "files_api"),
            )
        )
        self.assertEqual(rec.surface, "microsoft_foundry")
        self.assertTrue(any("HTTP 400" in w for w in rec.warnings))

    def test_anthropic_api_allows_managed_agents(self) -> None:
        rec = solve_deployment_architecture(
            DeploymentConstraints(
                require_cloud_residency=False,
                prefer_managed_agent_runtime=True,
                multi_step_tool_agent=True,
            )
        )
        self.assertEqual(rec.surface, "anthropic_api")
        self.assertEqual(rec.runtime, "claude_managed_agents")
        self.assertEqual(rec.warnings, ())


class TestIdempotentToolExecutor(unittest.TestCase):
    def test_timeout_retry_does_not_duplicate_side_effect(self) -> None:
        executor = IdempotentToolExecutor()
        calls = 0

        def charge_once() -> dict[str, object]:
            nonlocal calls
            calls += 1
            return {"payment_id": "pay_123", "amount": 250}

        first = executor.execute("req-abc-001", charge_once)
        retry_1 = executor.execute("req-abc-001", charge_once)
        retry_2 = executor.execute("req-abc-001", charge_once)

        self.assertFalse(first.deduplicated)
        self.assertTrue(retry_1.deduplicated)
        self.assertTrue(retry_2.deduplicated)
        self.assertEqual(calls, 1)
        self.assertEqual(executor.executions_count, 1)
        self.assertEqual(executor.deduplicated_hits, 2)
        self.assertEqual(retry_2.payload["payment_id"], "pay_123")

    def test_empty_idempotency_key_raises(self) -> None:
        executor = IdempotentToolExecutor()
        with self.assertRaises(ValueError):
            executor.execute("   ", lambda: {"ok": True})


class TestHitlGate(unittest.TestCase):
    def test_sample_3_account_change_workflow(self) -> None:
        steps = [
            WorkflowStep("read_request", "read_only"),
            WorkflowStep("lookup_account", "read_only"),
            WorkflowStep("update_contact", "reversible_with_audit"),
            WorkflowStep("change_billing_plan", "irreversible_high_stakes"),
            WorkflowStep(
                "send_confirmation_email",
                "reversible_with_audit",
                constrainable_deterministically=True,
            ),
        ]
        decisions = {s.name: evaluate_hitl_gate(s) for s in steps}
        self.assertFalse(decisions["read_request"].requires_pre_execution_approval)
        self.assertFalse(decisions["lookup_account"].requires_pre_execution_approval)
        self.assertFalse(decisions["update_contact"].requires_pre_execution_approval)
        self.assertTrue(decisions["change_billing_plan"].requires_pre_execution_approval)
        self.assertFalse(
            decisions["send_confirmation_email"].requires_pre_execution_approval
        )
        self.assertIn("Deterministic code-level", decisions["send_confirmation_email"].control_mechanism)


class TestRetrievalAndCache(unittest.TestCase):
    def test_small_static_corpus_uses_full_context(self) -> None:
        plan = select_retrieval_architecture(
            RetrievalProfile(corpus_tokens=50_000, frequent_updates=False)
        )
        self.assertEqual(plan.architecture, "full_corpus_context")
        self.assertFalse(plan.use_contextual_retrieval)

    def test_large_corpus_low_latency_uses_contextual_rag(self) -> None:
        plan = select_retrieval_architecture(
            RetrievalProfile(corpus_tokens=5_000_000, latency_ceiling_ms=1_500)
        )
        self.assertEqual(plan.architecture, "prebuilt_rag_pipeline")
        self.assertTrue(plan.use_contextual_retrieval)

    def test_dynamic_relaxed_latency_uses_agentic_search(self) -> None:
        plan = select_retrieval_architecture(
            RetrievalProfile(
                corpus_tokens=300_000,
                latency_ceiling_ms=8_000,
                frequent_updates=True,
                multi_hop_reasoning=True,
            )
        )
        self.assertEqual(plan.architecture, "agentic_search_with_tools")

    def test_cache_token_floors_match_verified_constants(self) -> None:
        self.assertEqual(CACHE_TOKEN_FLOORS["compact_floor"], 512)
        self.assertEqual(CACHE_TOKEN_FLOORS["sonnet_5_5"], 512)
        self.assertEqual(CACHE_TOKEN_FLOORS["sonnet_4_6"], 1024)
        self.assertEqual(CACHE_TOKEN_FLOORS["opus_4_7"], 2048)
        self.assertEqual(CACHE_TOKEN_FLOORS["haiku_4_5"], 4096)
        self.assertEqual(CACHE_TOKEN_FLOORS["opus_4_5"], 4096)
        self.assertEqual(CACHE_TOKEN_FLOORS["opus_4_6"], 4096)
        self.assertFalse(validate_cache_floor("haiku_4_5", 2048))
        self.assertTrue(validate_cache_floor("haiku_4_5", 4096))
        self.assertFalse(validate_cache_floor("opus_4_6", 2048))
        self.assertTrue(validate_cache_floor("opus_4_6", 4096))


class TestExamScorerAndBlueprint(unittest.TestCase):
    def test_domain_weights_sum_to_100(self) -> None:
        total_weight = sum(weight for _, weight in CCAR_P_DOMAINS.values())
        self.assertEqual(total_weight, 100)

    def test_mock_exam_scorer_passing_and_weak_domain(self) -> None:
        key = {
            1: ("A", "D1"),
            2: ("B", "D1"),
            3: ("C", "D2"),
            4: ("D", "D3"),
            5: ("A", "D4"),
            6: ("B", "D5"),
            7: ("C", "D6"),
            8: ("D", "D7"),
            9: ("A", "D3"),
            10: ("B", "D4"),
        }
        answers = {
            1: "A",
            2: "B",
            3: "A",  # wrong D2
            4: "D",
            5: "A",
            6: "B",
            7: "C",
            8: "D",
            9: "A",
            10: "A",  # wrong D4
        }
        report = score_mock_exam(answers, key)
        self.assertEqual(report.total_correct, 8)
        self.assertEqual(report.scaled_score, 820)
        self.assertTrue(report.passed)
        self.assertIn("D2", report.weakest_domains)
        self.assertIn("D4", report.weakest_domains)


if __name__ == "__main__":
    unittest.main()
