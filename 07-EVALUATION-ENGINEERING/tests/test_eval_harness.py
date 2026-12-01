"""Offline unit tests for 07-EVALUATION-ENGINEERING/eval_harness.py."""

import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval_harness import (  # noqa: E402
    BIG_BENCH_CANARY_GUID,
    ContaminationReport,
    DeterministicClaimsGrader,
    EvalCategory,
    Outcome,
    PairwiseChoice,
    ReleaseGateConfig,
    RubricJudgeGrader,
    SliceMetric,
    Task,
    Transcript,
    Trial,
    compute_cohens_kappa,
    compute_pass_at_k,
    compute_pass_hat_k,
    evaluate_pairwise_with_position_swap,
    evaluate_release_gate,
    evaluate_task_trials,
    find_graduation_candidates,
    optional_sdk_status,
    scan_for_canary_contamination,
)


class TestPassMetrics(unittest.TestCase):
    def test_pass_at_k_and_pass_hat_k_exact_combinatorics(self) -> None:
        # n=5, c=3, k=3 -> pass@3 = 1 - C(2,3)/C(5,3) = 1.0; pass^3 = C(3,3)/C(5,3) = 0.1
        self.assertAlmostEqual(compute_pass_at_k(5, 3, 3), 1.0)
        self.assertAlmostEqual(compute_pass_hat_k(5, 3, 3), 0.1)

        # n=4, c=2, k=2 -> pass@2 = 1 - C(2,2)/C(4,2) = 5/6; pass^2 = C(2,2)/C(4,2) = 1/6
        self.assertAlmostEqual(compute_pass_at_k(4, 2, 2), 5 / 6)
        self.assertAlmostEqual(compute_pass_hat_k(4, 2, 2), 1 / 6)

    def test_invalid_n_c_k_raises_value_error(self) -> None:
        with self.assertRaises(ValueError):
            compute_pass_at_k(0, 0, 1)
        with self.assertRaises(ValueError):
            compute_pass_hat_k(5, 6, 1)
        with self.assertRaises(ValueError):
            compute_pass_at_k(5, 3, 6)

    def test_evaluate_task_trials_and_graduation(self) -> None:
        task_cap = Task(
            task_id="T-CAP-1",
            slice_name="auto_glass",
            category=EvalCategory.CAPABILITY,
            prompt="Assess windshield claim",
            expected_outcome={"decision": "approve"},
        )
        task_reg = Task(
            task_id="T-REG-1",
            slice_name="fraud_siu",
            category=EvalCategory.REGRESSION,
            prompt="Check staged collision",
            expected_outcome={"decision": "escalate"},
            critical=True,
        )
        transcript = Transcript(("step1",), ("lookup_claim",), "{}", 120.0, 250)
        trials = [
            Trial("tr-1", "T-CAP-1", transcript, (), Outcome(True, 1.0)),
            Trial("tr-2", "T-CAP-1", transcript, (), Outcome(True, 1.0)),
            Trial("tr-3", "T-CAP-1", transcript, (), Outcome(False, 0.0)),
        ]
        summary = evaluate_task_trials("T-CAP-1", trials, k=2)
        self.assertEqual(summary.n, 3)
        self.assertEqual(summary.c, 2)
        self.assertAlmostEqual(summary.pass_at_k, 1.0)
        self.assertAlmostEqual(summary.pass_hat_k, 1 / 3)

        graduated = find_graduation_candidates(
            [task_cap, task_reg],
            pass_rates={"T-CAP-1": 0.98, "T-REG-1": 1.0},
            saturation_threshold=0.95,
        )
        self.assertEqual(graduated, ("T-CAP-1",))


class TestGraders(unittest.TestCase):
    def setUp(self) -> None:
        self.task = Task(
            task_id="T-101",
            slice_name="auto_glass",
            category=EvalCategory.REGRESSION,
            prompt="Evaluate windshield claim CLM-101",
            expected_outcome={"decision": "approve", "required_clause": "comprehensive"},
        )

    def test_deterministic_claims_grader_passes_valid_json(self) -> None:
        output = json.dumps(
            {
                "claim_id": "CLM-101",
                "decision": "approve",
                "reserve_usd": 650.0,
                "citations": ["Policy-Sec-4.2"],
                "rationale": "Covered under comprehensive glass endorsement.",
            }
        )
        transcript = Transcript(("parse",), ("fetch_policy",), output, 95.0, 300)
        res = DeterministicClaimsGrader().grade(self.task, transcript)
        self.assertTrue(res.passed)
        self.assertEqual(res.score, 1.0)

    def test_deterministic_claims_grader_rejects_missing_citations(self) -> None:
        output = json.dumps(
            {
                "claim_id": "CLM-101",
                "decision": "approve",
                "reserve_usd": 650.0,
                "citations": [],
            }
        )
        transcript = Transcript(("parse",), (), output, 80.0, 200)
        res = DeterministicClaimsGrader().grade(self.task, transcript)
        self.assertFalse(res.passed)
        self.assertIn("citation", res.rationale.lower())

    def test_rubric_judge_grader_offline_deterministic(self) -> None:
        output = json.dumps(
            {
                "citations": ["Policy-Sec-4.2"],
                "rationale": "Windshield damage is covered under comprehensive policy.",
            }
        )
        transcript = Transcript(("grade",), (), output, 110.0, 210)
        res = RubricJudgeGrader(pass_threshold=0.8).grade(self.task, transcript)
        self.assertTrue(res.passed)
        self.assertAlmostEqual(res.score, 1.0)


class TestJudgeCalibrationAndContamination(unittest.TestCase):
    def test_position_swap_detects_first_slot_bias(self) -> None:
        biased_judge = lambda _p, _first, _second: PairwiseChoice.A
        res = evaluate_pairwise_with_position_swap(
            "Compare summaries", "Resp A", "Resp B", biased_judge
        )
        self.assertTrue(res.position_bias_detected)
        self.assertEqual(res.resolved_winner, PairwiseChoice.TIE)

    def test_position_swap_confirms_consistent_winner(self) -> None:
        # Judge consistently prefers the response containing "grounded".
        def grounded_judge(_p: str, first: str, second: str) -> PairwiseChoice:
            if "grounded" in first and "grounded" not in second:
                return PairwiseChoice.A
            if "grounded" in second and "grounded" not in first:
                return PairwiseChoice.B
            return PairwiseChoice.TIE

        res = evaluate_pairwise_with_position_swap(
            "Compare summaries",
            "Concise grounded answer",
            "Unverified answer",
            grounded_judge,
        )
        self.assertFalse(res.position_bias_detected)
        self.assertEqual(res.resolved_winner, PairwiseChoice.A)

    def test_cohens_kappa_exact_calculation(self) -> None:
        # Perfect agreement -> kappa = 1.0
        perfect = compute_cohens_kappa(["pass", "fail", "pass"], ["pass", "fail", "pass"])
        self.assertAlmostEqual(perfect.kappa, 1.0)
        self.assertEqual(perfect.interpretation, "almost_perfect")

        # Partial agreement: 8/10 agree; human 6 pass/4 fail, judge 6 pass/4 fail
        # p_o = 0.8, p_e = 0.6*0.6 + 0.4*0.4 = 0.52 -> kappa = 0.28 / 0.48 = 0.583333
        human = ["pass"] * 6 + ["fail"] * 4
        judge = ["pass"] * 5 + ["fail"] + ["pass"] + ["fail"] * 3
        res = compute_cohens_kappa(human, judge)
        self.assertAlmostEqual(res.observed_agreement, 0.8)
        self.assertAlmostEqual(res.expected_agreement, 0.52)
        self.assertAlmostEqual(res.kappa, 0.28 / 0.48, places=5)
        self.assertEqual(res.interpretation, "moderate")

    def test_canary_contamination_scanner(self) -> None:
        report = scan_for_canary_contamination(
            [
                "Clean insurance claim prompt",
                f"Training text leaked {BIG_BENCH_CANARY_GUID.upper()}",
            ],
            extra_canaries=["claims-canary-9999"],
        )
        self.assertTrue(report.contaminated)
        self.assertEqual(report.matched_indices, (1,))
        self.assertEqual(report.matched_canaries, (BIG_BENCH_CANARY_GUID,))


class TestReleaseGateAndSDKStatus(unittest.TestCase):
    def test_aggregate_improvement_still_blocks_critical_slice_regression(self) -> None:
        # Aggregate rises from 0.902 -> 0.938, but critical fraud_siu drops 0.92 -> 0.84.
        slices = [
            SliceMetric("auto_glass", baseline_score=0.90, candidate_score=0.95, sample_count=800),
            SliceMetric(
                "fraud_siu",
                baseline_score=0.92,
                candidate_score=0.84,
                sample_count=100,
                is_critical=True,
            ),
        ]
        decision = evaluate_release_gate(
            slices=slices,
            config=ReleaseGateConfig(),
            kappa=0.85,
            contamination=ContaminationReport(False, (), ()),
        )
        self.assertFalse(decision.passed)
        self.assertGreater(decision.candidate_aggregate, decision.baseline_aggregate)
        self.assertTrue(any("fraud_siu" in r for r in decision.blocking_reasons))

    def test_release_gate_blocks_low_kappa_and_contamination(self) -> None:
        slices = [
            SliceMetric("auto_glass", baseline_score=0.90, candidate_score=0.91, sample_count=100)
        ]
        decision = evaluate_release_gate(
            slices=slices,
            config=ReleaseGateConfig(min_cohens_kappa=0.80),
            kappa=0.62,
            contamination=ContaminationReport(True, (0,), (BIG_BENCH_CANARY_GUID,)),
        )
        self.assertFalse(decision.passed)
        self.assertEqual(len(decision.blocking_reasons), 2)

    def test_release_gate_passes_clean_candidate(self) -> None:
        slices = [
            SliceMetric("auto_glass", baseline_score=0.90, candidate_score=0.91, sample_count=400),
            SliceMetric("fraud_siu", baseline_score=0.92, candidate_score=0.92, sample_count=100, is_critical=True),
        ]
        decision = evaluate_release_gate(
            slices=slices,
            config=ReleaseGateConfig(),
            kappa=0.86,
            contamination=ContaminationReport(False, (), ()),
        )
        self.assertTrue(decision.passed)
        self.assertEqual(decision.blocking_reasons, ())

    def test_optional_sdk_status_returns_booleans(self) -> None:
        status = optional_sdk_status()
        self.assertIsInstance(status["ragas"], bool)
        self.assertIsInstance(status["ranx"], bool)


if __name__ == "__main__":
    unittest.main()
