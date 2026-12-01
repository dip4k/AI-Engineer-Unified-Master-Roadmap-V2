"""Unit tests for Module M14 adaptation_advisor.py (Python 3.12+ stdlib unittest)."""

from __future__ import annotations

import pathlib
import sys
import unittest

MODULE_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(MODULE_DIR) not in sys.path:
    sys.path.insert(0, str(MODULE_DIR))

from adaptation_advisor import (
    AdaptationRequirements,
    AdaptationStrategy,
    DatasetHygienePipeline,
    DatasetRecord,
    LicenseComplianceEvaluator,
    LicenseDeploymentContext,
    LicenseFamily,
    estimate_lora_vram_and_tco,
    evaluate_catastrophic_forgetting,
    recommend_adaptation_strategy,
    run_claims_adaptation_demo,
)


class TestAdaptationAdvisor(unittest.TestCase):
    def test_prompt_stays_when_target_met(self) -> None:
        rec = recommend_adaptation_strategy(
            AdaptationRequirements(
                task_name="claims-triage",
                needs_live_or_private_facts=False,
                requires_strict_format_or_domain_style=True,
                prompt_eval_pass_rate=0.93,
                target_pass_rate=0.90,
                labeled_examples_count=500,
            )
        )
        self.assertEqual(rec.strategy, AdaptationStrategy.PROMPT_AND_CACHING)

    def test_rag_selected_for_live_facts_only(self) -> None:
        rec = recommend_adaptation_strategy(
            AdaptationRequirements(
                task_name="policy-lookup",
                needs_live_or_private_facts=True,
                requires_strict_format_or_domain_style=False,
                prompt_eval_pass_rate=0.60,
                target_pass_rate=0.90,
            )
        )
        self.assertEqual(rec.strategy, AdaptationStrategy.RAG)

    def test_hybrid_rag_plus_ft_selected_when_both_needed(self) -> None:
        rec = recommend_adaptation_strategy(
            AdaptationRequirements(
                task_name="grounded-icd-coding",
                needs_live_or_private_facts=True,
                requires_strict_format_or_domain_style=True,
                labeled_examples_count=400,
                prompt_eval_pass_rate=0.70,
                target_pass_rate=0.90,
            )
        )
        self.assertEqual(rec.strategy, AdaptationStrategy.HYBRID_RAG_PLUS_FT)

    def test_dpo_vs_grpo_routing(self) -> None:
        dpo_rec = recommend_adaptation_strategy(
            AdaptationRequirements(
                task_name="claims-tone-alignment",
                needs_live_or_private_facts=False,
                requires_strict_format_or_domain_style=False,
                needs_preference_or_verifiable_reasoning=True,
                verifiable_reward_signal=False,
            )
        )
        self.assertEqual(dpo_rec.strategy, AdaptationStrategy.DPO)
        self.assertIn("DPOTrainer", dpo_rec.recommended_trainer)

        grpo_rec = recommend_adaptation_strategy(
            AdaptationRequirements(
                task_name="claims-payout-math",
                needs_live_or_private_facts=False,
                requires_strict_format_or_domain_style=False,
                needs_preference_or_verifiable_reasoning=True,
                verifiable_reward_signal=True,
            )
        )
        self.assertEqual(grpo_rec.strategy, AdaptationStrategy.GRPO)
        self.assertIn("GRPOTrainer", grpo_rec.recommended_trainer)

    def test_hygiene_exact_and_fuzzy_dedup(self) -> None:
        records = [
            DatasetRecord("1", "G1", "train", "2026-01-01T00:00:00", "Claim fracture left radius ICD S52.501A"),
            DatasetRecord("2", "G2", "train", "2026-01-02T00:00:00", "  claim fracture   left radius icd s52.501a "),  # exact norm dup
            DatasetRecord("3", "G3", "train", "2026-01-03T00:00:00", "Claim fracture left radius ICD S52.501A verified"),  # fuzzy dup
            DatasetRecord("4", "G4", "val", "2026-02-01T00:00:00", "Totally different lumbar strain record"),
        ]
        clean, report = DatasetHygienePipeline(fuzzy_ngram_n=2, fuzzy_jaccard_threshold=0.70).run(
            records, eval_benchmark_texts=[]
        )
        self.assertEqual(report.exact_duplicates_removed, 1)
        self.assertEqual(report.fuzzy_duplicates_removed, 1)
        self.assertEqual(len(clean), 2)
        self.assertTrue(report.passed)

    def test_hygiene_detects_group_temporal_and_eval_contamination(self) -> None:
        records = [
            DatasetRecord(
                "t1",
                "CLM-LEAK",
                "train",
                "2026-03-10T00:00:00",  # later than val -> temporal leakage
                "Patient has acute appendicitis with localized peritonitis ICD K35.30",
            ),
            DatasetRecord(
                "v1",
                "CLM-LEAK",  # same group in val -> group leakage
                "val",
                "2026-02-01T00:00:00",
                "Follow up note for appendicitis claim",
            ),
        ]
        bench = ["Question: Patient has acute appendicitis with localized peritonitis ICD K35.30?"]
        clean, report = DatasetHygienePipeline(decontam_ngram_n=6).run(records, eval_benchmark_texts=bench)
        self.assertFalse(report.passed)
        self.assertEqual(report.group_leakage_ids, ("CLM-LEAK",))
        self.assertTrue(report.temporal_leakage_detected)
        self.assertEqual(report.contaminated_train_ids, ("t1",))
        self.assertEqual(len(clean), 1)

    def test_license_compliance_apache_vs_gemma3_vs_llama(self) -> None:
        evaluator = LicenseComplianceEvaluator()

        gemma4 = evaluator.evaluate(
            LicenseDeploymentContext(
                model_name="Gemma-4-9B",
                license_family=LicenseFamily.APACHE_2_0,
                monthly_active_users=800_000_000,
                is_eu_domiciled_or_serving_eu=True,
                uses_multimodal_features=True,
                distributing_derivatives=True,
                derivative_model_name="ClaimsCoder-9B",
            )
        )
        self.assertTrue(gemma4.allowed)

        gemma3 = evaluator.evaluate(
            LicenseDeploymentContext(
                model_name="Gemma-3-12B",
                license_family=LicenseFamily.GEMMA_3_TERMS,
                monthly_active_users=100_000,
                is_eu_domiciled_or_serving_eu=False,
                uses_multimodal_features=False,
                distributing_derivatives=True,
            )
        )
        self.assertTrue(gemma3.allowed)
        self.assertTrue(any("Viral Model Derivatives" in o for o in gemma3.required_obligations))

        llama4_blocked = evaluator.evaluate(
            LicenseDeploymentContext(
                model_name="Llama-4-Scout",
                license_family=LicenseFamily.LLAMA_4_COMMUNITY,
                monthly_active_users=750_000_000,
                is_eu_domiciled_or_serving_eu=True,
                uses_multimodal_features=True,
                distributing_derivatives=True,
                derivative_model_name="ClaimsBot-17B",  # missing "Llama" prefix
                includes_built_with_llama_notice=False,
            )
        )
        self.assertFalse(llama4_blocked.allowed)
        self.assertEqual(len(llama4_blocked.violations), 4)

    def test_vram_and_vllm_multilora_tco_savings(self) -> None:
        est = estimate_lora_vram_and_tco(
            base_params_billions=8.0,
            lora_rank=16,
            num_adapters=10,
            total_rps=18.0,
            single_replica_rps=25.0,
            multi_lora_overhead_pct=0.10,
        )
        self.assertLess(est.qlora_4bit_vram_gb, est.fp16_lora_vram_gb)
        self.assertGreater(est.vram_savings_ratio, 0.45)
        self.assertEqual(est.gpu_hour_savings_factor, 10.0)
        self.assertIn("--enable-lora", est.vllm_flags)

    def test_catastrophic_forgetting_detection(self) -> None:
        failed = evaluate_catastrophic_forgetting(
            baseline_target_score=0.72,
            adapted_target_score=0.91,
            baseline_general_scores={"json_schema": 0.96, "safety_refusal": 0.98},
            adapted_general_scores={"json_schema": 0.89, "safety_refusal": 0.97},
            max_allowed_drop=0.03,
        )
        self.assertFalse(failed.passed)
        self.assertEqual(failed.regressed_benchmarks, ("json_schema",))
        self.assertIn("Catastrophic forgetting", failed.recommendation)

    def test_demo_end_to_end_output(self) -> None:
        summary = run_claims_adaptation_demo()
        self.assertEqual(summary["recommended_strategy"], "SFT_QLORA")
        self.assertTrue(summary["hygiene_passed"])
        self.assertFalse(summary["llama4_eu_multimodal_allowed"])
        self.assertTrue(summary["gemma4_apache2_allowed"])
        self.assertTrue(summary["forgetting_passed"])


if __name__ == "__main__":
    unittest.main()
