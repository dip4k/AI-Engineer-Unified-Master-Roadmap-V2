"""Module M14 Lab: Model Adaptation Decision, Dataset Hygiene, Licensing & Multi-LoRA TCO.

Offline-reproducible Python 3.12+ reference implementation for the Insurance Claims AI
running example (Evaluating Prompting vs. RAG vs. QLoRA SFT vs. DPO/GRPO, dataset hygiene
and decontamination, open-weight license compliance, vLLM multi-LoRA TCO, and catastrophic
forgetting regression checks).

Optional live SDKs (`peft`, `trl`, `bitsandbytes`, `vllm`, `anthropic`) are probed lazily
via `importlib.util.find_spec` so all core logic and unit tests run offline using stdlib.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
import hashlib
import importlib.util
import json
import math
import re
from typing import Sequence


def detect_optional_sdks() -> dict[str, bool]:
    """Return availability flags for optional fine-tuning and serving packages."""
    packages = ("peft", "trl", "bitsandbytes", "vllm", "anthropic")
    return {pkg: importlib.util.find_spec(pkg) is not None for pkg in packages}


# ---------------------------------------------------------------------------
# 1. Adaptation Escalation Decision Framework
# ---------------------------------------------------------------------------


class AdaptationStrategy(StrEnum):
    """Escalation ladder from zero-training prompting to hybrid RAG + fine-tuning."""

    PROMPT_AND_CACHING = "PROMPT_AND_CACHING"
    RAG = "RAG"
    SFT_QLORA = "SFT_QLORA"
    DPO = "DPO"
    GRPO = "GRPO"
    HYBRID_RAG_PLUS_FT = "HYBRID_RAG_PLUS_FT"


@dataclass(frozen=True)
class AdaptationRequirements:
    """Workload constraints used to decide between Prompting, RAG, and Fine-Tuning."""

    task_name: str
    needs_live_or_private_facts: bool
    requires_strict_format_or_domain_style: bool
    needs_preference_or_verifiable_reasoning: bool = False
    verifiable_reward_signal: bool = False
    distill_frontier_to_small_model: bool = False
    labeled_examples_count: int = 0
    prompt_eval_pass_rate: float = 0.0
    target_pass_rate: float = 0.90


@dataclass(frozen=True)
class AdaptationRecommendation:
    """Structured recommendation with trainer choice, rationale, and next gate."""

    strategy: AdaptationStrategy
    recommended_trainer: str
    rationale: tuple[str, ...]
    next_step_gate: str


def recommend_adaptation_strategy(req: AdaptationRequirements) -> AdaptationRecommendation:
    """Select the lowest-complexity adaptation strategy that satisfies workload SLAs."""
    reasons: list[str] = []

    if req.prompt_eval_pass_rate >= req.target_pass_rate and not req.distill_frontier_to_small_model:
        reasons.append(
            f"Prompting pass rate ({req.prompt_eval_pass_rate:.2%}) already meets "
            f"target ({req.target_pass_rate:.2%}); avoid fine-tuning maintenance overhead."
        )
        return AdaptationRecommendation(
            strategy=AdaptationStrategy.PROMPT_AND_CACHING,
            recommended_trainer="None (Prompting + Prompt Caching)",
            rationale=tuple(reasons),
            next_step_gate="Lock prompt regression suite and monitor cache hit rate.",
        )

    if req.needs_live_or_private_facts and not (
        req.requires_strict_format_or_domain_style
        or req.distill_frontier_to_small_model
        or req.needs_preference_or_verifiable_reasoning
    ):
        reasons.append(
            "Task depends on dynamic/private facts, citations, or tenant ACLs; "
            "fine-tuning weights cannot enforce live ACLs or fast-changing facts."
        )
        return AdaptationRecommendation(
            strategy=AdaptationStrategy.RAG,
            recommended_trainer="None (Hybrid RAG + Reranking + Citations)",
            rationale=tuple(reasons),
            next_step_gate="Measure groundedness and retrieval recall@k before considering FT.",
        )

    if req.needs_live_or_private_facts and (
        req.requires_strict_format_or_domain_style
        or req.distill_frontier_to_small_model
        or req.needs_preference_or_verifiable_reasoning
    ):
        reasons.append(
            "Workload requires both live/private facts (RAG) and specialized output "
            "behavior, niche coding style, or student distillation (Fine-Tuning)."
        )
        trainer = (
            "GRPOTrainer / AsyncGRPOTrainer (trl 1.19.0)"
            if req.needs_preference_or_verifiable_reasoning and req.verifiable_reward_signal
            else "SFTTrainer + LoraConfig (peft 0.22.0, QLoRA 4-bit NF4)"
        )
        return AdaptationRecommendation(
            strategy=AdaptationStrategy.HYBRID_RAG_PLUS_FT,
            recommended_trainer=trainer,
            rationale=tuple(reasons),
            next_step_gate="Validate RAG retrieval independently, then run QLoRA SFT on curated examples.",
        )

    if req.needs_preference_or_verifiable_reasoning:
        if req.verifiable_reward_signal:
            reasons.append(
                "Task has a deterministic/verifiable reward signal (e.g., claims math or "
                "schema validator); GRPO optimizes group-normalized rewards without a separate RM."
            )
            return AdaptationRecommendation(
                strategy=AdaptationStrategy.GRPO,
                recommended_trainer="GRPOTrainer / AsyncGRPOTrainer + GRPOConfig (trl 1.19.0)",
                rationale=tuple(reasons),
                next_step_gate="Verify reward function cannot be reward-hacked; run forgetting eval.",
            )
        reasons.append(
            "Task requires preference alignment over chosen/rejected pairs without a "
            "verifiable programmatic reward; DPO uses beta KL penalty with no separate RM."
        )
        return AdaptationRecommendation(
            strategy=AdaptationStrategy.DPO,
            recommended_trainer="DPOTrainer + DPOConfig (beta=0.1, trl 1.19.0)",
            rationale=tuple(reasons),
            next_step_gate="Verify chosen/rejected margin quality and check general regression set.",
        )

    if req.labeled_examples_count < 100:
        reasons.append(
            f"Only {req.labeled_examples_count} labeled examples available (< 100 minimum); "
            "curate high-signal examples via frontier teacher or few-shot prompting first."
        )
        return AdaptationRecommendation(
            strategy=AdaptationStrategy.PROMPT_AND_CACHING,
            recommended_trainer="None (Curate >= 100-500 clean examples before SFT)",
            rationale=tuple(reasons),
            next_step_gate="Collect and deduplicate >= 100 verified examples.",
        )

    reasons.append(
        f"Behavior/format/distillation target with {req.labeled_examples_count} clean examples; "
        "QLoRA SFT teaches strict domain style and shrinks serving cost."
    )
    return AdaptationRecommendation(
        strategy=AdaptationStrategy.SFT_QLORA,
        recommended_trainer="SFTTrainer + LoraConfig + BitsAndBytesConfig(nf4, bfloat16)",
        rationale=tuple(reasons),
        next_step_gate="Run DatasetHygienePipeline, train QLoRA, and check catastrophic forgetting.",
    )


# ---------------------------------------------------------------------------
# 2. Dataset Hygiene, Split Leakage & Eval Decontamination
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class DatasetRecord:
    """Single training or evaluation example with group and temporal metadata."""

    record_id: str
    group_id: str
    split: str  # "train", "val", "test"
    created_at: str  # ISO-8601 timestamp
    text: str


@dataclass(frozen=True)
class HygieneReport:
    """Audit report from DatasetHygienePipeline."""

    total_input_records: int
    exact_duplicates_removed: int
    fuzzy_duplicates_removed: int
    group_leakage_ids: tuple[str, ...]
    temporal_leakage_detected: bool
    contaminated_train_ids: tuple[str, ...]
    clean_train_count: int
    passed: bool


def _normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


def _word_ngrams(text: str, n: int) -> set[tuple[str, ...]]:
    tokens = _normalize_text(text).split(" ")
    if len(tokens) < n:
        return {tuple(tokens)} if tokens and tokens[0] else set()
    return {tuple(tokens[i : i + n]) for i in range(len(tokens) - n + 1)}


def jaccard_similarity(a: set[tuple[str, ...]], b: set[tuple[str, ...]]) -> float:
    """Compute Jaccard similarity between two n-gram sets."""
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


class DatasetHygienePipeline:
    """Offline deduplication, split-leakage, and eval-decontamination pipeline."""

    def __init__(
        self,
        fuzzy_ngram_n: int = 3,
        fuzzy_jaccard_threshold: float = 0.85,
        decontam_ngram_n: int = 8,
    ) -> None:
        if fuzzy_ngram_n < 1 or decontam_ngram_n < 1:
            raise ValueError("n-gram sizes must be >= 1")
        if not 0.0 < fuzzy_jaccard_threshold <= 1.0:
            raise ValueError("fuzzy_jaccard_threshold must be in (0.0, 1.0]")
        self.fuzzy_ngram_n = fuzzy_ngram_n
        self.fuzzy_jaccard_threshold = fuzzy_jaccard_threshold
        self.decontam_ngram_n = decontam_ngram_n

    def run(
        self,
        records: Sequence[DatasetRecord],
        eval_benchmark_texts: Sequence[str],
    ) -> tuple[list[DatasetRecord], HygieneReport]:
        """Deduplicate records, check split/temporal leakage, and decontaminate train."""
        seen_hashes: set[str] = set()
        exact_unique: list[DatasetRecord] = []
        exact_dups = 0

        for rec in records:
            digest = hashlib.sha256(_normalize_text(rec.text).encode("utf-8")).hexdigest()
            if digest in seen_hashes:
                exact_dups += 1
                continue
            seen_hashes.add(digest)
            exact_unique.append(rec)

        fuzzy_unique: list[DatasetRecord] = []
        kept_ngrams: list[set[tuple[str, ...]]] = []
        fuzzy_dups = 0

        for rec in exact_unique:
            grams = _word_ngrams(rec.text, self.fuzzy_ngram_n)
            is_fuzzy_dup = any(
                jaccard_similarity(grams, prev) >= self.fuzzy_jaccard_threshold
                for prev in kept_ngrams
            )
            if is_fuzzy_dup:
                fuzzy_dups += 1
                continue
            kept_ngrams.append(grams)
            fuzzy_unique.append(rec)

        # Group leakage check across splits
        split_groups: dict[str, set[str]] = {"train": set(), "val": set(), "test": set()}
        split_times: dict[str, list[datetime]] = {"train": [], "val": [], "test": []}
        for rec in fuzzy_unique:
            if rec.split in split_groups:
                split_groups[rec.split].add(rec.group_id)
                split_times[rec.split].append(datetime.fromisoformat(rec.created_at))

        leaked_groups = sorted(
            (split_groups["train"] & split_groups["val"])
            | (split_groups["train"] & split_groups["test"])
            | (split_groups["val"] & split_groups["test"])
        )

        # Temporal leakage check: train <= val <= test
        temporal_leak = False
        if split_times["train"] and split_times["val"]:
            if max(split_times["train"]) > min(split_times["val"]):
                temporal_leak = True
        if split_times["val"] and split_times["test"]:
            if max(split_times["val"]) > min(split_times["test"]):
                temporal_leak = True
        if split_times["train"] and split_times["test"]:
            if max(split_times["train"]) > min(split_times["test"]):
                temporal_leak = True

        # Eval n-gram decontamination against train records
        benchmark_grams: set[tuple[str, ...]] = set()
        for bench_text in eval_benchmark_texts:
            benchmark_grams |= _word_ngrams(bench_text, self.decontam_ngram_n)

        contaminated_ids: list[str] = []
        clean_records: list[DatasetRecord] = []
        clean_train_count = 0

        for rec in fuzzy_unique:
            if rec.split == "train" and benchmark_grams:
                rec_grams = _word_ngrams(rec.text, self.decontam_ngram_n)
                if rec_grams & benchmark_grams:
                    contaminated_ids.append(rec.record_id)
                    continue
            clean_records.append(rec)
            if rec.split == "train":
                clean_train_count += 1

        passed = (len(leaked_groups) == 0) and (not temporal_leak) and (len(contaminated_ids) == 0)
        report = HygieneReport(
            total_input_records=len(records),
            exact_duplicates_removed=exact_dups,
            fuzzy_duplicates_removed=fuzzy_dups,
            group_leakage_ids=tuple(leaked_groups),
            temporal_leakage_detected=temporal_leak,
            contaminated_train_ids=tuple(contaminated_ids),
            clean_train_count=clean_train_count,
            passed=passed,
        )
        return clean_records, report


# ---------------------------------------------------------------------------
# 3. Open-Weight Licensing Compliance Evaluator
# ---------------------------------------------------------------------------


class LicenseFamily(StrEnum):
    """Supported open-weight model license categories (verified 2026-11-30)."""

    APACHE_2_0 = "APACHE_2_0"  # Qwen, Mistral Small, Gemma 4
    GEMMA_3_TERMS = "GEMMA_3_TERMS"  # Viral Model Derivatives & use restrictions
    LLAMA_3_X_COMMUNITY = "LLAMA_3_X_COMMUNITY"  # 700M MAU cap, attribution, AUP
    LLAMA_4_COMMUNITY = "LLAMA_4_COMMUNITY"  # Llama 3.x + EU multimodal restriction


@dataclass(frozen=True)
class LicenseDeploymentContext:
    """Commercial deployment parameters checked against model license terms."""

    model_name: str
    license_family: LicenseFamily
    monthly_active_users: int
    is_eu_domiciled_or_serving_eu: bool
    uses_multimodal_features: bool
    distributing_derivatives: bool
    derivative_model_name: str = ""
    includes_built_with_llama_notice: bool = False
    aup_violation_flagged: bool = False


@dataclass(frozen=True)
class LicenseEvaluationResult:
    """Compliance verdict with violations and mandatory operational obligations."""

    allowed: bool
    license_family: LicenseFamily
    violations: tuple[str, ...]
    required_obligations: tuple[str, ...]


class LicenseComplianceEvaluator:
    """Evaluate open-weight model licensing constraints before training or serving."""

    LLAMA_MAU_CAP = 700_000_000

    def evaluate(self, ctx: LicenseDeploymentContext) -> LicenseEvaluationResult:
        violations: list[str] = []
        obligations: list[str] = []

        if ctx.aup_violation_flagged:
            violations.append("Acceptable Use Policy (AUP) violation flagged for workload.")

        if ctx.license_family == LicenseFamily.APACHE_2_0:
            obligations.append("Preserve Apache 2.0 LICENSE and NOTICE files in distributions.")
        elif ctx.license_family == LicenseFamily.GEMMA_3_TERMS:
            obligations.append(
                "Gemma 3 Terms of Use apply (non-Apache); verify Gemma Prohibited Use Policy."
            )
            if ctx.distributing_derivatives:
                obligations.append(
                    "Viral Model Derivatives clause triggered: derivative weights must carry "
                    "Gemma 3 Terms of Use and redistribution notice."
                )
        elif ctx.license_family in (
            LicenseFamily.LLAMA_3_X_COMMUNITY,
            LicenseFamily.LLAMA_4_COMMUNITY,
        ):
            if ctx.monthly_active_users >= self.LLAMA_MAU_CAP:
                violations.append(
                    f"MAU ({ctx.monthly_active_users:,}) meets/exceeds 700M cap; "
                    "requires a separate commercial license from Meta."
                )
            if not ctx.includes_built_with_llama_notice:
                violations.append('Missing required "Built with Llama" attribution notice.')
            if ctx.distributing_derivatives and not ctx.derivative_model_name.startswith("Llama"):
                violations.append(
                    'Distributed Llama derivative model name must begin with "Llama".'
                )
            obligations.append('Display "Built with Llama" prominently in product/docs.')

            if (
                ctx.license_family == LicenseFamily.LLAMA_4_COMMUNITY
                and ctx.is_eu_domiciled_or_serving_eu
                and ctx.uses_multimodal_features
            ):
                violations.append(
                    "Llama 4 Community License restricts multimodal use/distribution for "
                    "EU-domiciled entities or EU users."
                )

        return LicenseEvaluationResult(
            allowed=len(violations) == 0,
            license_family=ctx.license_family,
            violations=tuple(violations),
            required_obligations=tuple(obligations),
        )


# ---------------------------------------------------------------------------
# 4. LoRA / QLoRA VRAM & vLLM Multi-LoRA Serving TCO Estimator
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class VramAndTcoEstimate:
    """Training memory footprint and monthly serving TCO comparison."""

    fp16_lora_vram_gb: float
    qlora_4bit_vram_gb: float
    vram_savings_ratio: float
    dedicated_monthly_gpu_hours: float
    multilora_monthly_gpu_hours: float
    gpu_hour_savings_factor: float
    dedicated_monthly_cost_usd: float
    multilora_monthly_cost_usd: float
    vllm_flags: tuple[str, ...]


def estimate_lora_vram_and_tco(
    base_params_billions: float,
    lora_rank: int,
    num_adapters: int,
    total_rps: float,
    single_replica_rps: float,
    gpu_hourly_rate_usd: float = 2.50,
    multi_lora_overhead_pct: float = 0.10,
    hours_per_month: float = 730.0,
) -> VramAndTcoEstimate:
    """Estimate FP16 LoRA vs QLoRA VRAM and dedicated vs vLLM multi-LoRA serving TCO."""
    if base_params_billions <= 0 or lora_rank <= 0 or num_adapters <= 0:
        raise ValueError("base_params_billions, lora_rank, and num_adapters must be > 0")
    if single_replica_rps <= 0 or not 0.0 <= multi_lora_overhead_pct < 0.5:
        raise ValueError("single_replica_rps must be > 0 and overhead in [0.0, 0.5)")

    # Training VRAM breakdown (GB): weights + adapter/optimizer/grads + activations
    adapter_fraction = min(0.03, 0.001 * (lora_rank / 8.0))
    trainable_params_b = base_params_billions * adapter_fraction
    # AdamW FP32 states + grads + adapter weights ~ 18 bytes/trainable param
    adapter_overhead_gb = trainable_params_b * 18.0
    activation_gb = 2.5 + 0.15 * base_params_billions

    fp16_lora_vram_gb = round(base_params_billions * 2.0 + adapter_overhead_gb + activation_gb, 2)
    # QLoRA 4-bit NF4 + double quant ~ 0.55 bytes/param
    qlora_4bit_vram_gb = round(base_params_billions * 0.55 + adapter_overhead_gb + activation_gb, 2)
    vram_savings_ratio = round(1.0 - (qlora_4bit_vram_gb / fp16_lora_vram_gb), 4)

    # Serving TCO: dedicated 1 replica per adapter vs vLLM shared base multi-LoRA
    dedicated_replicas = max(num_adapters, math.ceil(total_rps / single_replica_rps))
    effective_multilora_rps = single_replica_rps * (1.0 - multi_lora_overhead_pct)
    multilora_replicas = max(1, math.ceil(total_rps / effective_multilora_rps))

    dedicated_hours = round(dedicated_replicas * hours_per_month, 1)
    multilora_hours = round(multilora_replicas * hours_per_month, 1)
    savings_factor = round(dedicated_hours / multilora_hours, 2)

    vllm_flags = (
        "--enable-lora",
        f"--max-loras {min(num_adapters, 16)}",
        f"--max-lora-rank {lora_rank}",
        f"--max-cpu-loras {num_adapters}",
    )

    return VramAndTcoEstimate(
        fp16_lora_vram_gb=fp16_lora_vram_gb,
        qlora_4bit_vram_gb=qlora_4bit_vram_gb,
        vram_savings_ratio=vram_savings_ratio,
        dedicated_monthly_gpu_hours=dedicated_hours,
        multilora_monthly_gpu_hours=multilora_hours,
        gpu_hour_savings_factor=savings_factor,
        dedicated_monthly_cost_usd=round(dedicated_hours * gpu_hourly_rate_usd, 2),
        multilora_monthly_cost_usd=round(multilora_hours * gpu_hourly_rate_usd, 2),
        vllm_flags=vllm_flags,
    )


# ---------------------------------------------------------------------------
# 5. Catastrophic Forgetting & General Regression Evaluator
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ForgettingReport:
    """Comparison of adapted model against base model on target + general regression sets."""

    passed: bool
    target_delta: float
    regression_deltas: dict[str, float]
    regressed_benchmarks: tuple[str, ...]
    recommendation: str


def evaluate_catastrophic_forgetting(
    baseline_target_score: float,
    adapted_target_score: float,
    baseline_general_scores: dict[str, float],
    adapted_general_scores: dict[str, float],
    max_allowed_drop: float = 0.03,
) -> ForgettingReport:
    """Detect general-capability regression even when the target task improves."""
    target_delta = round(adapted_target_score - baseline_target_score, 4)
    deltas: dict[str, float] = {}
    regressed: list[str] = []

    for bench, base_val in baseline_general_scores.items():
        if bench not in adapted_general_scores:
            raise ValueError(f"Missing adapted score for regression benchmark: {bench}")
        delta = round(adapted_general_scores[bench] - base_val, 4)
        deltas[bench] = delta
        if delta < -max_allowed_drop:
            regressed.append(bench)

    passed = target_delta > 0 and len(regressed) == 0
    if not regressed and target_delta > 0:
        rec = "PASS: Target task improved with zero general-capability regression."
    elif regressed:
        rec = (
            "FAIL: Catastrophic forgetting detected on "
            f"{', '.join(regressed)}. Mix 10%-20% general replay data, lower LR, or reduce epochs."
        )
    else:
        rec = "FAIL: Target task did not improve over baseline."

    return ForgettingReport(
        passed=passed,
        target_delta=target_delta,
        regression_deltas=deltas,
        regressed_benchmarks=tuple(regressed),
        recommendation=rec,
    )


def run_claims_adaptation_demo() -> dict[str, object]:
    """Run the Insurance Claims AI end-to-end M14 evaluation and return JSON-serializable summary."""
    sdks = detect_optional_sdks()

    req = AdaptationRequirements(
        task_name="insurance-claims-icd-cpt-coding",
        needs_live_or_private_facts=False,
        requires_strict_format_or_domain_style=True,
        distill_frontier_to_small_model=True,
        labeled_examples_count=1200,
        prompt_eval_pass_rate=0.76,
        target_pass_rate=0.92,
    )
    strategy_rec = recommend_adaptation_strategy(req)

    records = [
        DatasetRecord("r1", "CLM-100", "train", "2026-01-05T10:00:00", "Fracture ICD-10 S52.501A CPT 25600"),
        DatasetRecord("r2", "CLM-101", "train", "2026-01-06T10:00:00", "Fracture ICD-10 S52.501A CPT 25600"),  # exact dup
        DatasetRecord("r3", "CLM-102", "train", "2026-01-07T10:00:00", "Sprain ankle ICD-10 S93.401A CPT 29540"),
        DatasetRecord("r4", "CLM-200", "val", "2026-02-01T10:00:00", "Lumbar strain ICD-10 S39.012A CPT 99213"),
        DatasetRecord("r5", "CLM-300", "test", "2026-03-01T10:00:00", "Rotator cuff tear ICD-10 M75.101 CPT 29827"),
    ]
    hygiene = DatasetHygienePipeline(fuzzy_ngram_n=3, decontam_ngram_n=5)
    _, hygiene_report = hygiene.run(records, eval_benchmark_texts=["Unseen eval benchmark question"])

    llama4_eu = LicenseComplianceEvaluator().evaluate(
        LicenseDeploymentContext(
            model_name="Llama-4-Scout-17B",
            license_family=LicenseFamily.LLAMA_4_COMMUNITY,
            monthly_active_users=500_000,
            is_eu_domiciled_or_serving_eu=True,
            uses_multimodal_features=True,
            distributing_derivatives=False,
            includes_built_with_llama_notice=True,
        )
    )
    gemma4 = LicenseComplianceEvaluator().evaluate(
        LicenseDeploymentContext(
            model_name="Gemma-4-9B",
            license_family=LicenseFamily.APACHE_2_0,
            monthly_active_users=500_000,
            is_eu_domiciled_or_serving_eu=True,
            uses_multimodal_features=True,
            distributing_derivatives=True,
        )
    )

    tco = estimate_lora_vram_and_tco(
        base_params_billions=8.0,
        lora_rank=16,
        num_adapters=10,
        total_rps=18.0,
        single_replica_rps=25.0,
    )

    forgetting = evaluate_catastrophic_forgetting(
        baseline_target_score=0.76,
        adapted_target_score=0.94,
        baseline_general_scores={"json_schema": 0.96, "safety_refusal": 0.98},
        adapted_general_scores={"json_schema": 0.95, "safety_refusal": 0.97},
    )

    return {
        "optional_sdks": sdks,
        "recommended_strategy": strategy_rec.strategy.value,
        "recommended_trainer": strategy_rec.recommended_trainer,
        "hygiene_passed": hygiene_report.passed,
        "exact_dups_removed": hygiene_report.exact_duplicates_removed,
        "llama4_eu_multimodal_allowed": llama4_eu.allowed,
        "gemma4_apache2_allowed": gemma4.allowed,
        "qlora_4bit_vram_gb": tco.qlora_4bit_vram_gb,
        "fp16_lora_vram_gb": tco.fp16_lora_vram_gb,
        "gpu_hour_savings_factor": tco.gpu_hour_savings_factor,
        "forgetting_passed": forgetting.passed,
    }


if __name__ == "__main__":
    print(json.dumps(run_claims_adaptation_demo(), indent=2))
