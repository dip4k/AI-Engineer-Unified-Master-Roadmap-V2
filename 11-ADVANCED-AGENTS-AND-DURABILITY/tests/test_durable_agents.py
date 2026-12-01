"""Offline stdlib unittest suite for Module M11 (durable_agents.py)."""

from __future__ import annotations

import pathlib
import sys
import unittest

MODULE_DIR = pathlib.Path(__file__).resolve().parent.parent
if str(MODULE_DIR) not in sys.path:
    sys.path.insert(0, str(MODULE_DIR))

from durable_agents import (  # noqa: E402
    DeterministicWorkflowContext,
    HistoryEventType,
    InFlightCrashDetectedError,
    IsolatedMultiAgentInvestigator,
    SagaCoordinator,
    SagaStep,
    SpecialistRole,
    UpdateValidationError,
    WalState,
    WriteAheadLog,
    optional_sdk_status,
    run_p6_claims_durability_report,
    should_use_multi_agent,
    verify_workflow_replay,
)


class TestWriteAheadLog(unittest.TestCase):
    def test_wal_before_side_effect_idempotent_replay(self) -> None:
        wal = WriteAheadLog()
        calls = 0

        def payout(payload: dict[str, object]) -> dict[str, object]:
            nonlocal calls
            calls += 1
            return {"tx": f"TX-{payload['claim_id']}"}

        res1, replayed1 = wal.execute_idempotent("k-1", "payout", {"claim_id": "CLM-1"}, payout)
        res2, replayed2 = wal.execute_idempotent("k-1", "payout", {"claim_id": "CLM-1"}, payout)

        self.assertFalse(replayed1)
        self.assertTrue(replayed2)
        self.assertEqual(calls, 1)
        self.assertEqual(res1, res2)
        self.assertEqual(wal.get("k-1").state, WalState.COMMITTED)

    def test_wal_pending_crash_detection_and_reconciliation(self) -> None:
        wal = WriteAheadLog()
        wal.begin_intent("k-crash-1", "payout", {"amount": 500})
        with self.assertRaises(InFlightCrashDetectedError):
            wal.begin_intent("k-crash-1", "payout", {"amount": 500})

        rec_committed = wal.reconcile_pending("k-crash-1", lambda _: (True, {"tx": "EXT-99"}))
        self.assertEqual(rec_committed.state, WalState.COMMITTED)
        self.assertEqual(rec_committed.result, {"tx": "EXT-99"})

        wal.begin_intent("k-crash-2", "payout", {"amount": 600})
        rec_comp = wal.reconcile_pending("k-crash-2", lambda _: (False, None))
        self.assertEqual(rec_comp.state, WalState.COMPENSATED)

    def test_wal_rejects_idempotency_key_payload_mismatch(self) -> None:
        wal = WriteAheadLog()
        wal.execute_idempotent("k-reuse", "payout", {"amount": 100}, lambda p: p)
        with self.assertRaises(ValueError):
            wal.begin_intent("k-reuse", "payout", {"amount": 999})


class TestDeterministicReplayEngine(unittest.TestCase):
    def test_deterministic_replay_passes_and_catches_drift(self) -> None:
        def good_wf(ctx: DeterministicWorkflowContext, claim_id: str) -> dict[str, object]:
            ts = ctx.now()
            uid = ctx.uuid4("step1")
            r = ctx.random_float()
            res = ctx.execute_activity("score_claim", {"claim_id": claim_id, "ts": ts, "uid": uid})
            return {"res": res, "rand": r}

        live = DeterministicWorkflowContext(
            "wf-100",
            activity_handlers={"score_claim": lambda arg: {"score": 0.2, "id": arg["claim_id"]}},
        )
        live_out = good_wf(live, "CLM-100")
        verified = verify_workflow_replay(good_wf, "wf-100", "CLM-100", live.history)
        self.assertTrue(verified.is_deterministic)
        self.assertEqual(verified.output, live_out)

        drift = 0

        def bad_wf(ctx: DeterministicWorkflowContext, claim_id: str) -> dict[str, object]:
            nonlocal drift
            drift += 1
            return ctx.execute_activity("score_claim", {"claim_id": claim_id, "wall_ts": drift})

        bad_live = DeterministicWorkflowContext(
            "wf-bad",
            activity_handlers={"score_claim": lambda arg: {"score": 0.2}},
        )
        bad_wf(bad_live, "CLM-100")
        failed_replay = verify_workflow_replay(bad_wf, "wf-bad", "CLM-100", bad_live.history)
        self.assertFalse(failed_replay.is_deterministic)
        self.assertIn("Non-deterministic replay", failed_replay.divergence_error or "")

    def test_workflow_update_validator_pre_history_rejection(self) -> None:
        ctx = DeterministicWorkflowContext("wf-upd")

        def validate_payout(payload: dict[str, object]) -> None:
            if float(payload.get("approved_usd", 0)) <= 0:
                raise UpdateValidationError("approved_usd must be positive")

        with self.assertRaises(UpdateValidationError):
            ctx.apply_update("approve_payout", {"approved_usd": -50}, validate_payout)

        # Rejected update must NOT pollute Event History or mutate state
        self.assertEqual(len(ctx.history), 0)
        self.assertEqual(ctx.query_state()["approved"], False)

        updated = ctx.apply_update(
            "approve_payout", {"approved_usd": 1200, "approved": True}, validate_payout
        )
        self.assertTrue(updated["approved"])
        self.assertEqual(len(ctx.history), 1)
        self.assertEqual(ctx.history[0].event_type, HistoryEventType.UPDATE_ACCEPTED)


class TestSagaAndMultiAgent(unittest.TestCase):
    def test_saga_reverse_compensation_and_idempotent_retry(self) -> None:
        wal = WriteAheadLog()
        saga = SagaCoordinator(wal)
        comp_log: list[str] = []

        steps = [
            SagaStep(
                step_name="step_a",
                idempotency_key="saga:a",
                forward_fn=lambda p: {"a": p["v"]},
                compensate_fn=lambda p: (comp_log.append("comp_a"), {"undone": "a"})[1],
                payload={"v": 1},
            ),
            SagaStep(
                step_name="step_b",
                idempotency_key="saga:b",
                forward_fn=lambda p: {"b": p["v"]},
                compensate_fn=lambda p: (comp_log.append("comp_b"), {"undone": "b"})[1],
                payload={"v": 2},
            ),
            SagaStep(
                step_name="step_c",
                idempotency_key="saga:c",
                forward_fn=lambda _: (_ for _ in ()).throw(RuntimeError("downstream failure")),
                compensate_fn=lambda p: {"undone": "c"},
                payload={"v": 3},
            ),
        ]
        outcome = saga.run(steps)
        self.assertEqual(outcome.status, "COMPENSATED")
        self.assertEqual(outcome.completed_steps, ("step_a", "step_b"))
        self.assertEqual(outcome.compensated_steps, ("step_b", "step_a"))
        self.assertEqual(comp_log, ["comp_b", "comp_a"])

        # Re-running compensation idempotency key does NOT re-execute comp_b
        _, replayed = wal.execute_idempotent(
            "saga:b:compensate",
            "compensate:step_b",
            {"b": 2},
            lambda p: (comp_log.append("comp_b"), {"undone": "b"})[1],
        )
        self.assertTrue(replayed)
        self.assertEqual(comp_log, ["comp_b", "comp_a"])

    def test_multi_agent_context_isolation_and_conflict_synthesis(self) -> None:
        inv = IsolatedMultiAgentInvestigator(high_value_threshold_usd=10_000.0)
        conflict = inv.investigate_claim(
            {
                "claim_id": "CLM-500",
                "policy_active": True,
                "peril": "hail",
                "fraud_score": 0.85,
                "estimate_usd": 4_000.0,
            }
        )
        self.assertTrue(conflict.has_conflict)
        self.assertEqual(conflict.final_decision, "HUMAN_ESCALATION")
        self.assertTrue(conflict.requires_human_approval)
        self.assertIn(SpecialistRole.FRAUD_SPECIALIST, conflict.conflicting_roles)
        self.assertGreater(conflict.context_savings_ratio, 0.7)

        unanimous = inv.investigate_claim(
            {
                "claim_id": "CLM-501",
                "policy_active": True,
                "peril": "wind",
                "fraud_score": 0.05,
                "estimate_usd": 2_200.0,
            }
        )
        self.assertFalse(unanimous.has_conflict)
        self.assertEqual(unanimous.final_decision, "APPROVE")
        self.assertFalse(unanimous.requires_human_approval)

    def test_when_not_to_use_multi_agent_gate(self) -> None:
        ok_seq, _ = should_use_multi_agent(
            requires_parallel_specialists=False,
            shared_mutable_context_required=False,
            is_tightly_coupled_sequential=True,
            single_prompt_sufficient=False,
        )
        self.assertFalse(ok_seq)

        ok_shared, _ = should_use_multi_agent(
            requires_parallel_specialists=True,
            shared_mutable_context_required=True,
            is_tightly_coupled_sequential=False,
            single_prompt_sufficient=False,
        )
        self.assertFalse(ok_shared)

        ok_parallel, _ = should_use_multi_agent(
            requires_parallel_specialists=True,
            shared_mutable_context_required=False,
            is_tightly_coupled_sequential=False,
            single_prompt_sufficient=False,
        )
        self.assertTrue(ok_parallel)

    def test_run_p6_claims_durability_report_end_to_end(self) -> None:
        sdks = optional_sdk_status()
        self.assertIn("temporalio", sdks)
        report = run_p6_claims_durability_report()
        self.assertTrue(report["wal_idempotent_replay_short_circuited"])
        self.assertEqual(report["wal_crash_reconciled_state"], "COMMITTED")
        self.assertTrue(report["replay_deterministic_verified"])
        self.assertTrue(report["replay_nondeterminism_caught"])
        self.assertEqual(report["saga_status"], "COMPENSATED")
        self.assertEqual(report["saga_compensated_steps"], ["reserve_funds", "update_claim_status"])
        self.assertTrue(report["saga_compensation_idempotent_on_retry"])
        self.assertTrue(report["multi_agent_conflict_detected"])
        self.assertEqual(report["multi_agent_final_decision"], "HUMAN_ESCALATION")
        self.assertTrue(report["single_agent_preferred_when_sequential"])


if __name__ == "__main__":
    unittest.main()
