"""Offline stdlib unittest suite for Module M06 claims_orchestrator.py."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

MODULE_DIR = Path(__file__).resolve().parent.parent
if str(MODULE_DIR) not in sys.path:
    sys.path.insert(0, str(MODULE_DIR))

from claims_orchestrator import (  # noqa: E402
    AgentStepAction,
    BoundedClaimsAgent,
    ClaimSubmission,
    ClaimsTriageWorkflow,
    Command,
    HITLInterruptManager,
    HookResult,
    IdempotentSideEffectGuard,
    PermissionDecision,
    PermissionEvaluator,
    PermissionMode,
    StopReason,
    TriageLane,
    run_evaluator_optimizer,
)


class TestClaimsTriageWorkflow(unittest.TestCase):
    def setUp(self) -> None:
        self.workflow = ClaimsTriageWorkflow(fast_track_limit_usd=1500.0)

    def test_fast_track_auto_glass_claim_passes_all_gates(self) -> None:
        claim = ClaimSubmission(
            claim_id="CLM-101",
            claim_type="auto_glass",
            estimated_amount_usd=520.0,
            policy_active=True,
            prior_claims_12m=0,
            narrative="Small windshield chip from gravel.",
        )
        res = self.workflow.run(claim)
        self.assertEqual(res.lane, TriageLane.FAST_TRACK)
        self.assertTrue(res.gate_passed)
        self.assertEqual(res.recommended_reserve_usd, 520.0)
        self.assertTrue(res.parallel_checks["coverage"]["coverage_ok"])

    def test_siu_escalation_adds_reserve_multiplier(self) -> None:
        claim = ClaimSubmission(
            claim_id="CLM-102",
            claim_type="property_storm",
            estimated_amount_usd=4000.0,
            policy_active=True,
            prior_claims_12m=1,
            narrative="Adjuster noted duplicate invoice dates.",
            documents_attached=("invoice.pdf",),
        )
        res = self.workflow.run(claim)
        self.assertEqual(res.lane, TriageLane.SIU_ESCALATION)
        self.assertTrue(res.gate_passed)
        self.assertEqual(res.recommended_reserve_usd, 4600.0)

    def test_missing_documents_halts_standard_adjuster_gate(self) -> None:
        claim = ClaimSubmission(
            claim_id="CLM-103",
            claim_type="property_storm",
            estimated_amount_usd=3000.0,
            policy_active=True,
            prior_claims_12m=0,
            narrative="Roof hail damage.",
            documents_attached=(),
        )
        res = self.workflow.run(claim)
        self.assertEqual(res.lane, TriageLane.STANDARD_ADJUSTER)
        self.assertFalse(res.gate_passed)
        self.assertEqual(res.recommended_reserve_usd, 0.0)

    def test_evaluator_optimizer_converges_within_bound(self) -> None:
        def generator(draft: str, _feedback: str) -> str:
            return draft + " [Policy #verified]"

        def evaluator(draft: str) -> tuple[bool, str]:
            if "[Policy #verified]" in draft:
                return True, "accepted"
            return False, "missing policy verification tag"

        res = run_evaluator_optimizer("Draft summary.", generator, evaluator, max_iterations=3)
        self.assertTrue(res.accepted)
        self.assertEqual(res.iterations, 2)


class TestPermissionEvaluator(unittest.TestCase):
    def test_pre_tool_use_hook_blocks_even_under_bypass_permissions(self) -> None:
        def hook(tool_name: str, tool_input: dict) -> HookResult:
            if tool_name == "approve_claim_payout" and tool_input.get("amount_usd", 0) > 1000:
                return HookResult(allow=False, reason="Exceeds auto limit", on_failure="block")
            return HookResult(allow=True)

        evaluator = PermissionEvaluator(
            permission_mode=PermissionMode.BYPASS_PERMISSIONS,
            pre_tool_use_hooks=(hook,),
        )
        decision = evaluator.evaluate("approve_claim_payout", {"amount_usd": 2500})
        self.assertEqual(decision.decision, "deny")
        self.assertEqual(decision.stage, "PreToolUseHook")

    def test_deny_rule_precedes_allow_rule_and_bypass(self) -> None:
        evaluator = PermissionEvaluator(
            permission_mode=PermissionMode.BYPASS_PERMISSIONS,
            deny_tools=frozenset({"delete_claim"}),
            allow_tools=frozenset({"delete_claim"}),
        )
        decision = evaluator.evaluate("delete_claim", {})
        self.assertEqual(decision.decision, "deny")
        self.assertEqual(decision.stage, "DenyRule")

    def test_ask_rule_precedes_allow_rule(self) -> None:
        evaluator = PermissionEvaluator(
            permission_mode=PermissionMode.DEFAULT,
            ask_tools=frozenset({"approve_claim_payout"}),
            allow_tools=frozenset({"approve_claim_payout"}),
        )
        decision = evaluator.evaluate("approve_claim_payout", {"amount_usd": 200})
        self.assertEqual(decision.decision, "ask")
        self.assertEqual(decision.stage, "AskRule")

    def test_can_use_tool_callback_runs_after_allow_rules(self) -> None:
        def callback(tool_name: str, _inp: dict) -> PermissionDecision:
            return PermissionDecision(decision="allow", stage="CanUseToolCallback", reason=f"Dynamic ok for {tool_name}")

        evaluator = PermissionEvaluator(
            permission_mode=PermissionMode.DEFAULT,
            can_use_tool=callback,
        )
        decision = evaluator.evaluate("custom_lookup", {})
        self.assertEqual(decision.decision, "allow")
        self.assertEqual(decision.stage, "CanUseToolCallback")


class TestBoundedClaimsAgent(unittest.TestCase):
    def test_adaptive_thinking_rejects_forced_tool_choice(self) -> None:
        with self.assertRaises(ValueError):
            BoundedClaimsAgent(
                permission_evaluator=PermissionEvaluator(),
                tool_registry={},
                adaptive_thinking=True,
                tool_choice="any",
            )

    def test_stops_on_repeated_action_fingerprint_loop(self) -> None:
        agent = BoundedClaimsAgent(
            permission_evaluator=PermissionEvaluator(allow_tools=frozenset({"lookup_claim"})),
            tool_registry={"lookup_claim": lambda inp: {"claim_id": inp["claim_id"], "status": "open"}},
            max_steps=6,
            max_repeated_fingerprints=2,
        )
        res = agent.run(
            "CLM-201",
            lambda _step, _obs: AgentStepAction(
                kind="tool_call",
                tool_name="lookup_claim",
                tool_input={"claim_id": "CLM-201"},
                tokens_used=100,
            ),
        )
        self.assertEqual(res.stop_reason, StopReason.LOOP_DETECTED)
        self.assertEqual(res.steps_executed, 3)

    def test_stops_when_token_budget_exceeded(self) -> None:
        agent = BoundedClaimsAgent(
            permission_evaluator=PermissionEvaluator(allow_tools=frozenset({"lookup_claim"})),
            tool_registry={"lookup_claim": lambda inp: {"claim_id": inp["claim_id"]}},
            max_steps=5,
            max_tokens=250,
        )
        res = agent.run(
            "CLM-202",
            lambda step, _obs: AgentStepAction(
                kind="tool_call",
                tool_name="lookup_claim",
                tool_input={"claim_id": f"CLM-{step}"},
                tokens_used=150,
            ),
        )
        self.assertEqual(res.stop_reason, StopReason.MAX_TOKENS)
        self.assertEqual(res.steps_executed, 2)

    def test_completes_within_budgets_and_emits_trace(self) -> None:
        agent = BoundedClaimsAgent(
            permission_evaluator=PermissionEvaluator(allow_tools=frozenset({"lookup_claim"})),
            tool_registry={"lookup_claim": lambda inp: {"claim_id": inp["claim_id"], "verified": True}},
            max_steps=4,
            max_tokens=1000,
        )

        def planner(step: int, _obs: list[dict]) -> AgentStepAction:
            if step == 1:
                return AgentStepAction(
                    kind="tool_call",
                    tool_name="lookup_claim",
                    tool_input={"claim_id": "CLM-203"},
                    tokens_used=200,
                )
            return AgentStepAction(kind="final_answer", answer="Claim CLM-203 verified.", tokens_used=150)

        res = agent.run("CLM-203", planner)
        self.assertEqual(res.stop_reason, StopReason.COMPLETED)
        self.assertEqual(res.total_tokens, 350)
        self.assertEqual(len(res.trace), 2)


class TestHITLInterruptManager(unittest.TestCase):
    def test_interrupt_and_resume_reexecutes_node_with_idempotent_guard(self) -> None:
        mgr = HITLInterruptManager()
        guard = IdempotentSideEffectGuard()
        node_executions = 0

        def approval_node(state: dict, hitl: HITLInterruptManager) -> dict:
            nonlocal node_executions
            node_executions += 1
            guard.run_once(
                f"reserve_hold:{state['claim_id']}",
                lambda: {"hold": state["amount_usd"]},
            )
            decision = hitl.interrupt(
                thread_id="thread-1",
                node_name="approval_node",
                payload={"claim_id": state["claim_id"]},
            )
            return {**state, "approved": decision["approved"]}

        first = mgr.invoke("thread-1", "approval_node", approval_node, {"claim_id": "CLM-900", "amount_usd": 950.0})
        self.assertTrue(first.interrupted)
        self.assertEqual(node_executions, 1)
        self.assertEqual(guard.execution_count, 1)

        resumed = mgr.invoke("thread-1", "approval_node", approval_node, Command(resume={"approved": True}))
        self.assertFalse(resumed.interrupted)
        self.assertTrue(resumed.state["approved"])
        # Node re-executed from the start (2 runs), but guarded side effect ran only once!
        self.assertEqual(node_executions, 2)
        self.assertEqual(guard.execution_count, 1)

    def test_resume_unknown_thread_raises_key_error(self) -> None:
        mgr = HITLInterruptManager()
        with self.assertRaises(KeyError):
            mgr.invoke("missing-thread", "approval_node", lambda s, _m: s, Command(resume={"approved": True}))


if __name__ == "__main__":
    unittest.main(verbosity=2)
