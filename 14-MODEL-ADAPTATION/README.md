# M14 — Model Adaptation, Fine-Tuning & Open-Weight Serving

- **Module ID:** `M14`
- **Tier:** `Optional specialization`
- **Prerequisites:** `M01` ([LLM Foundations](../01-LLM-FOUNDATIONS/README.md)), `M04` ([RAG & Knowledge Systems](../04-RAG-AND-KNOWLEDGE-SYSTEMS/README.md)), `M07` ([Evaluation Engineering](../07-EVALUATION-ENGINEERING/README.md)), `M10` ([Cost, Latency & Scale](../10-COST-LATENCY-AND-SCALE/README.md)) (see [Prerequisite Map](../00-LEARNING-GUIDE/Prerequisite-Map.md))
- **Canonical Ownership Scope:** Prompt/RAG vs. SFT/LoRA/QLoRA/DPO/GRPO decision tree (`peft 0.22.0`, `trl 1.19.0`, `bitsandbytes 0.50.2`), dataset hygiene (quality filtering, SHA-256 + MinHash/LSH deduplication, split leakage, $n$-gram/embedding eval decontamination, catastrophic forgetting), open-weight licensing (Apache 2.0 / Gemma 4 vs. Gemma 3 Terms vs. Llama 3.x/4 700M MAU + EU multimodal restriction), and `vLLM` multi-LoRA serving TCO (`--enable-lora`, ~5x–10x GPU-hour savings at ~5%–15% throughput overhead).
- **Default Stack:** Python 3.12+ (stdlib `unittest`, `dataclasses`, `enum`, `hashlib`, `json`, `re`, `math`, `importlib.util`; optional `peft==0.22.0`, `trl==1.19.0`, `bitsandbytes==0.50.2`, `vllm`)
- **Source Ledger IDs:** `SRC-029`, `SRC-032`, `SRC-033`, `SRC-077`, `SRC-095`, `SRC-096`, `SRC-097`
- **Last Verified Date:** `2026-11-30`

---

## 1. Overview and motivation

### Why this matters
In our **Insurance Claims AI (Evaluating Prompt vs. RAG vs. Quantized Low-Rank Adaptation Supervised Fine-Tuning — QLoRA SFT — for Claims Coding & Distillation)**, teams often jump straight to fine-tuning when a prompt underperforms—or conversely refuse to fine-tune when a frontier teacher model is 15x too expensive at high volume. Both mistakes fail in production:

1. **Fine-tuning for facts instead of behavior:** A team fine-tunes an 8B model on last quarter's medical-policy PDFs, only to discover the model still hallucinates updated deductible rules and cannot enforce per-tenant Access Control Lists (ACLs). Fine-tuning teaches *how* to behave (format, niche ICD-10/CPT coding jargon, concise style); RAG supplies *what* is true right now.
2. **Data leakage and eval contamination inflating offline scores:** Duplicate claims across train/test splits, future-dated adjuster notes leaking into training, or 8–13-gram overlap with evaluation benchmarks produce 96% offline accuracy that collapses to 71% in production.
3. **Licensing blind spots blocking EU or high-MAU launches:** Deploying a Llama 4 multimodal adapter to EU policyholders without checking the Llama 4 Community License EU multimodal restriction—or missing the 700M **Monthly Active Users (MAU)** cap and `"Built with Llama"` attribution—creates immediate legal exposure.
4. **Dedicated-GPU serving cost wiping out distillation savings:** Spinning up 10 separate GPU deployments for 10 regional or line-of-business **Low-Rank Adaptation (LoRA)** adapters destroys unit economics compared to `vLLM` multi-LoRA serving (`--enable-lora`), which shares one base model in **Video RAM (VRAM)**.

This module gives you a quantitative decision framework, dataset hygiene pipeline, licensing evaluator, and multi-LoRA **Total Cost of Ownership (TCO)** model—verified offline in [adaptation_advisor.py](./adaptation_advisor.py). Before diving into the learning objectives, confirm you have the prerequisite foundations covered.

### Prerequisites
- **Completed `M01`, `M04`, `M07`, and `M10`:**
  - Transformer attention, KV-cache memory, and tokenization -> [M01 LLM Foundations](../01-LLM-FOUNDATIONS/README.md).
  - Prompting & structured outputs -> [M02 Prompt Engineering](../02-PROMPT-ENGINEERING/README.md).
  - RAG, citations, and tenant ACLs -> [M04 RAG & Knowledge Systems](../04-RAG-AND-KNOWLEDGE-SYSTEMS/README.md).
  - Eval harnesses and `pass^k` reliability -> [M07 Evaluation Engineering](../07-EVALUATION-ENGINEERING/README.md).
  - `vLLM` PagedAttention, continuous batching, and cache economics -> [M10 Cost, Latency & Scale](../10-COST-LATENCY-AND-SCALE/README.md).

---

## 2. Learning objectives

By the end of this module, you can:
1. **Explain** the Prompting -> RAG -> Fine-Tuning (SFT/QLoRA, DPO, GRPO) -> Hybrid escalation ladder and why weights teach behavior while RAG supplies live facts.
2. **Compare** `SFTTrainer`, `DPOTrainer`, and `GRPOTrainer`/`AsyncGRPOTrainer` plus FP16 LoRA vs. 4-bit NF4 QLoRA under VRAM and data constraints.
3. **Implement** an offline-reproducible Python 3.12+ adaptation advisor ([adaptation_advisor.py](./adaptation_advisor.py)) with `recommend_adaptation_strategy`, `DatasetHygienePipeline`, `LicenseComplianceEvaluator`, `estimate_lora_vram_and_tco`, and `evaluate_catastrophic_forgetting`.
4. **Evaluate** dataset hygiene (SHA-256 + fuzzy $n$-gram deduplication, group/temporal split isolation, $n$-gram eval decontamination) and catastrophic forgetting across general regression benchmarks.
5. **Troubleshoot** inflated fine-tune evals caused by split/temporal leakage, `bitsandbytes` VRAM OOMs, reward hacking in GRPO, and open-weight license violations.
6. **Design & Justify** a multi-tenant `vLLM` multi-LoRA serving topology (`--enable-lora`, `LoRARequest`, `/v1/load_lora_adapter`) balancing ~5x–10x GPU-hour savings against ~5%–15% throughput overhead.

To anchor these objectives before examining the math and trainers, let's build a plain-language mental model of how each adaptation tier works.

---

## 3. Plain-language mental model

Think of adapting a foundation model like **training a newly hired medical claims specialist**:

1. **Prompting (+ Prompt Caching) is the desk reference sheet:** You hand a generalist PhD a clear checklist and examples. Zero training time; cheap to update every hour. Stop here if the checklist already hits your accuracy SLA.
2. **RAG is the live company policy binder and claims database:** When rules change daily or differ by tenant, you do not ask the specialist to memorize every policyholder's file—you give them a search terminal with citations and access controls.
3. **SFT / LoRA / QLoRA is specialized residency training:** You do not teach new facts; you drill *muscle memory*—how to map messy adjuster notes into strict ICD-10/CPT JSON schemas in 150 ms using a smaller, cheaper 8B model distilled from a frontier teacher.
4. **DPO and GRPO are calibration coaching:** DPO shows pairs of responses ("prefer this concise denial explanation over this verbose one"); GRPO lets the specialist try multiple solutions and reinforces only the ones that pass a deterministic verifier (such as claims payout math).
5. **`vLLM` multi-LoRA is one shared specialist brain wearing swappable specialty badges:** Instead of hiring 10 separate specialists on 10 GPUs for Auto, Dental, and Property claims, one base model stays resident in GPU VRAM and swaps lightweight LoRA adapter weights per request.

> **Where the analogy breaks:** Unlike a human specialist who remembers general arithmetic after learning medical coding, gradient updates in neural networks overwrite shared representations—so aggressive fine-tuning can cause **catastrophic forgetting**, degrading JSON adherence or safety refusals on unrelated tasks unless you evaluate general regression suites and mix replay data.

With that mental model established, let's walk through the exact decision tree, trainer mechanics, hygiene gates, and serving TCO math.

---

## 4. Concepts and mechanics

### 4.1 The Escalation Decision Framework
Always climb the complexity ladder from lowest operational tax to highest:

```mermaid
---
config:
  fontFamily: "Arial, sans-serif"
  flowchart:
    htmlLabels: false
    padding: 16
---
flowchart TD
    START["Start: Task Fails\nBaseline Eval"] --> Q1{"Prompting + Caching\nMeets SLA?"}
    Q1 -->|"Yes"| P["Use Prompting +\nCaching (M02/M03)"]
    Q1 -->|"No"| Q2{"Needs Live, Private,\nor ACL Facts?"}
    Q2 -->|"Yes, format OK"| RAG["Use RAG +\nCitations (M04)"]
    Q2 -->|"Yes, format or\nlatency fails"| HYB["Hybrid: RAG +\nFine-Tuned Adapter"]
    Q2 -->|"No (Behavior,\nFormat, Distill)"| Q3{"Single-Turn or\nMulti-Turn Agent?"}
    Q3 -->|"Multi-Turn Tool\nTrajectory"| RFT["Managed Trajectory RFT\n(Bedrock / Foundry / RLVR)"]
    Q3 -->|"Single-Turn"| Q4{"Have Verifiable Reward\nor Preference Pairs?"}
    Q4 -->|"Demonstrations Only\n(>=100)"| SFT["SFT / LoRA / QLoRA\n(SFTTrainer)"]
    Q4 -->|"Chosen/Rejected\nPairs"| DPO["DPO (DPOTrainer,\nbeta KL penalty)"]
    Q4 -->|"Deterministic\nVerifier"| GRPO["GRPO / AsyncGRPO\n(Group-Normalized RL)"]
```

1. **Prompting + Prompt Caching (`M02`/`M03`):** Start with few-shot examples and structured outputs. If your eval suite (`M07`) already clears `target_pass_rate`, do **not** fine-tune.
2. **RAG (`M04`):** Add retrieval when answers depend on live, private, or tenant-scoped facts requiring source citations and ACL enforcement.
3. **Fine-Tuning (`M14`):** Fine-tune only when you need to change **behavior, format, domain jargon, latency, or cost** (for example, distilling a frontier teacher's 94% claims-coding accuracy into an 8B student).
4. **Hybrid (RAG + Fine-Tuning):** Combine RAG for grounded policy retrieval with a fine-tuned adapter for strict output formatting and domain reasoning.

*(Note: **Continued pretraining** and **training from scratch** sit at the top of the cost curve—requiring billions of tokens, multi-node GPU clusters, and dedicated ML-infra teams—and are out of scope for almost all applied AI engineering workloads.)*

*Source: `SRC-032`.*

### 4.2 LoRA, QLoRA, SFT, DPO, and GRPO
- **LoRA (`LoraConfig`):** Freezes base weights $W_0$ and trains low-rank decomposition matrices $B \cdot A$ ($r \ll d$) injected into `target_modules` (e.g., `q_proj`, `v_proj`, `k_proj`, `o_proj`), scaled by `lora_alpha / r` with `task_type="CAUSAL_LM"`. *Intuition:* Because task-specific behavior shifts live in a tiny low-rank subspace compared to general language knowledge, factoring a $4096 \times 4096$ update into two skinny $4096 \times 16$ and $16 \times 4096$ matrices shrinks trainable parameters (and optimizer/gradient VRAM) by over `100x`.
- **QLoRA (`BitsAndBytesConfig`):** Quantizes the frozen base weights to 4-bit NormalFloat (`load_in_4bit=True`, `bnb_4bit_quant_type="nf4"`, `bnb_4bit_use_double_quant=True`) while running adapter forward/backward passes in `bfloat16`. *Intuition:* `nf4` packs each frozen weight into 4 bits instead of 16 (`4x` smaller, matched to the bell-curve distribution of neural weights), and **double quantization** quantizes the quantization scaling constants themselves to save another `~0.37` bits per parameter—cutting 8B training VRAM from ~20 GB to ~8.4 GB on a single 16–24 GB GPU.
- **`DoRA` & FlashAttention-2/3:** **Weight-Decomposed Low-Rank Adaptation (`DoRA`)** splits weight updates into magnitude and direction to close the accuracy gap with full fine-tuning at low rank, while **FlashAttention-2/3** tiles attention in fast GPU SRAM to avoid materializing the huge $N \times N$ attention matrix in **High-Bandwidth Memory (HBM)** during long-context training.
- **`SFTTrainer` + `SFTConfig`:** Supervised fine-tuning on curated `(prompt, completion)` pairs for format adherence, domain style, and teacher-to-student distillation.
- **`DPOTrainer` + `DPOConfig`:** **Direct Preference Optimization (DPO)** trains directly on `(prompt, chosen, rejected)` triples using a `beta` **Kullback-Leibler (KL)**-divergence penalty against the reference policy—eliminating the separate **Reward Model (RM)** required by classic **Proximal Policy Optimization (PPO)** **Reinforcement Learning from Human Feedback (RLHF)**.
- **`GRPOTrainer` / `AsyncGRPOTrainer` + `GRPOConfig`:** **Group Relative Policy Optimization (GRPO)** samples a group of completions per prompt, scores them with programmatic/verifiable reward functions (e.g., ICD-10 regex + payout arithmetic), and normalizes advantages within the group. `AsyncGRPOTrainer` decouples generation from policy updates for higher throughput.

*Source: `SRC-032`.*

### 4.3 Dataset Hygiene, Split Leakage & Eval Decontamination
Fine-tuning amplifies data defects faster than prompting:
1. **Quality filtering:** Remove truncated, malformed, or low-confidence teacher outputs before training.
2. **Exact & fuzzy deduplication:** Hash normalized text with **SHA-256** to strip exact duplicates, then run **MinHash/LSH** (or $n$-gram Jaccard similarity) to remove near-duplicates that cause memorization.
3. **Group & temporal split isolation:** Never split rows from the same `claim_id`/`group_id` across `train`, `val`, and `test`, and enforce `max(train.created_at) <= min(val.created_at) <= min(test.created_at)`. Fit any preprocessing `Pipeline` on `train` only.
4. **Eval $n$-gram & embedding decontamination:** Check training samples against held-out eval benchmarks using 8–13-gram overlap (plus embedding similarity for paraphrased leaks) and purge contaminated training rows.
5. **Catastrophic forgetting checks:** Always evaluate the adapted model on both the target task and a general regression suite (JSON schema validity, general reasoning, safety refusal).

*Source: `SRC-029`.*

### 4.4 Open-Weight Licensing
Before training or deploying open-weight models commercially, verify the exact license family:
- **Apache 2.0 (Qwen, Mistral Small, Gemma 4):** Permissive commercial use, derivative redistribution, no MAU cap, and no EU multimodal restriction; preserve `LICENSE` and `NOTICE`.
- **Gemma 3 Terms of Use:** Custom non-Apache license with **viral Model Derivatives** obligations and prohibited-use clauses; requires legal review before redistributing fine-tuned weights.
- **Llama 3.x / Llama 4 Community License:**
  - **700M MAU cap:** Requires a separate commercial license from Meta if monthly active users reach or exceed `700,000,000`.
  - **Attribution & naming:** Must display `"Built with Llama"` prominently, start distributed derivative model names with `"Llama"`, and comply with Meta's Acceptable Use Policy (AUP).
  - **Llama 4 EU multimodal restriction:** Prohibits EU-domiciled entities or EU users from using or distributing Llama 4 multimodal capabilities.

*Source: `SRC-077`.*

### 4.5 `vLLM` Multi-LoRA Serving & Worked VRAM/TCO Trace
Instead of dedicating one GPU deployment per fine-tuned adapter, `vLLM` loads a single shared base model into GPU HBM and dynamically multiplexes LoRA adapters per request:

```mermaid
---
config:
  fontFamily: "Arial, sans-serif"
  flowchart:
    htmlLabels: false
    padding: 16
---
flowchart TD
    REQ1["Tenant A Request\n(LoRA: auto_v2)"] --> ROUTER["vLLM Router\n(--enable-lora)"]
    REQ2["Tenant B Request\n(LoRA: dental_v1)"] --> ROUTER
    CPU["CPU RAM Adapter Cache\n(--max-cpu-loras 10)"] -->|"Hot-Swap\n(/v1/load_lora_adapter)"| GPU_A["GPU HBM Active LoRA\n(--max-loras 10)"]
    ROUTER --> BASE["Shared 8B Base Model\nin GPU HBM (1x)"]
    GPU_A --> SGMV["Batched SGMV / Punica\n(~5-15% overhead)"]
    BASE --> SGMV
    SGMV --> OUT["Per-Tenant Responses\n(~5x-10x GPU savings)"]
```

- **Launch flags:** `--enable-lora --max-loras 10 --max-lora-rank 16 --max-cpu-loras 10`
- **Runtime API:** Dynamic adapter loading via `/v1/load_lora_adapter` and per-request routing via `LoRARequest`.
- **Economics:** Serving 10 tenant/domain adapters on 1 shared replica instead of 10 dedicated replicas cuts GPU-hours by **~5x–10x** at a modest **~5%–15%** throughput overhead from Punica / **Segmented Gather Matrix-Vector Multiplication (SGMV)** batched LoRA kernels.

#### Worked 8B VRAM & 10-Adapter Monthly TCO Comparison

| Phase / Topology | Configuration | Memory / Replica Count | Monthly GPU-Hours (`730 hr/mo`) | Throughput & Cost Impact |
|---|---|---|---|---|
| **Training: FP16 LoRA (`8B`)** | `bfloat16` base + `r=16` adapter + optimizer/activations | `19.99 GB` VRAM | N/A (training job) | Requires 24+ GB GPU (e.g., A10G/L4/A100) |
| **Training: 4-bit QLoRA (`8B`)** | `nf4` double-quant base + `bfloat16` adapter compute | `8.39 GB` VRAM (`~58%` reduction) | N/A (training job) | Fits comfortably on a single 16 GB GPU |
| **Serving: 10 Dedicated Replicas** | 10 separate `8B` containers (1 per regional adapter) | 10x base model footprints in HBM | `7,300` GPU-hrs/month | Baseline `1x` cost; low GPU utilization per tenant |
| **Serving: `vLLM` Multi-LoRA** | 1 shared `8B` replica (`--enable-lora --max-loras 10`) | 1x base model + 10 lightweight adapters | `730` GPU-hrs/month (`10.0x` savings) | `18` total RPS fits inside `22.5` effective RPS (`~10%` SGMV overhead) |

*Source: `SRC-033`.*

### 4.6 Managed Agent Trajectory RFT
When you need to optimize multi-turn tool-calling agents—not just single-turn completions—without managing your own RL cluster, **Reinforcement Fine-Tuning (RFT)** platforms roll out full agent trajectories and score final outcomes with programmatic verifiers or model graders:
- **AWS Bedrock RFT (`RFTConfig`):** Managed reinforcement fine-tuning for Amazon Nova and supported open-weight models (`GA`).
- **Microsoft Foundry RFT:** Managed RFT supporting configurable **model graders** (`GA`) for scoring multi-step reasoning and rubric adherence.
- **Fireworks AI Agent RL / RLVR:** Multi-turn agent trajectory **Reinforcement Learning with Verifiable Rewards (RLVR)** tailored for coding and tool-use agents.

*Sources: `SRC-095`, `SRC-096`, `SRC-097`.*

Now that you have the escalation tree, trainer mechanics, hygiene rules, licensing boundaries, and multi-LoRA economics, let's see how these gates are implemented in runnable Python.

---

## 5. Engineering patterns and implementation

### Recommended Python 3.12+ patterns
1. **Escalation Gate (`recommend_adaptation_strategy`):** Short-circuit to `PROMPT_AND_CACHING` if prompting already meets `target_pass_rate`, route live-fact tasks to `RAG` or `HYBRID_RAG_PLUS_FT`, and distinguish `GRPO` (verifiable reward) from `DPO` (preference pairs).
2. **Pre-Training Hygiene (`DatasetHygienePipeline.run`):** Run SHA-256 exact dedup -> $n$-gram Jaccard fuzzy dedup -> group/temporal split checks -> eval $n$-gram decontamination before launching any GPU job.
3. **License Gate (`LicenseComplianceEvaluator.evaluate`):** Fail CI/CD promotion if MAU >= 700M, `"Built with Llama"` is missing, derivative naming violates `"Llama*"`, or Llama 4 multimodal is served in the EU.
4. **Guarded Optional Live Training Imports:** Probe `peft`, `trl`, `bitsandbytes`, and `vllm` via `importlib.util.find_spec` so unit tests and TCO/hygiene gates run deterministically offline without GPU drivers.

### Worked example
The complete offline-reproducible engine lives in [adaptation_advisor.py](./adaptation_advisor.py) and its 10-test `unittest` suite lives in [tests/test_adaptation_advisor.py](./tests/test_adaptation_advisor.py).

Run the demo report and unit tests:
```powershell
python 14-MODEL-ADAPTATION/adaptation_advisor.py
python -m unittest discover -s 14-MODEL-ADAPTATION/tests -v
```

Exact expected output from `adaptation_advisor.py`:
```json
{
  "optional_sdks": {
    "peft": false,
    "trl": false,
    "bitsandbytes": false,
    "vllm": false,
    "anthropic": true
  },
  "recommended_strategy": "SFT_QLORA",
  "recommended_trainer": "SFTTrainer + LoraConfig + BitsAndBytesConfig(nf4, bfloat16)",
  "hygiene_passed": true,
  "exact_dups_removed": 1,
  "llama4_eu_multimodal_allowed": false,
  "gemma4_apache2_allowed": true,
  "qlora_4bit_vram_gb": 8.39,
  "fp16_lora_vram_gb": 19.99,
  "gpu_hour_savings_factor": 10.0,
  "forgetting_passed": true
}
```

**Interpreting the output:** Even with GPU libraries absent offline (`peft: false`), the advisor selects `SFT_QLORA` (`8.39 GB` vs. `19.99 GB` FP16 VRAM), strips 1 exact duplicate in hygiene, blocks Llama 4 EU multimodal while approving Apache 2.0 Gemma 4, and confirms a `10.0x` GPU-hour reduction via `vLLM` multi-LoRA without catastrophic forgetting. Next, let's compare each adaptation option side by side so you can justify the trade-offs in architecture reviews.

---

## 6. Alternatives and trade-offs

### Decision guide

| Option | Best When | Avoid When | Cost & Latency | Reliability & Complexity | Security & Ops Impact |
|---|---|---|---|---|---|
| **Prompting + Prompt Caching (`M02`/`M03`)** | Prompting clears SLA; rapid iteration; low volume | Strict domain formatting fails or frontier latency/cost is too high | Zero training cost; higher per-token inference cost | Lowest complexity; instant rollback | No weight hosting; data stays in API boundary |
| **RAG (`M04`)** | Dynamic/live facts, policy citations, per-tenant ACLs | Pure style/format shift or distilling a smaller local model | Indexing + retrieval latency; no GPU training | Medium complexity; retrieval evals (`M07`) | Enforces document-level tenant ACLs at query time |
| **QLoRA SFT (`peft`/`trl`)** | Strict schemas, niche ICD/CPT jargon, frontier-to-8B distillation | Facts change daily or `< 100` clean examples exist | Low training cost (~8.4 GB VRAM for 8B); 3x–10x lower serving cost | Medium-high; requires hygiene & forgetting gates | Weight lifecycle, versioning, and license compliance |
| **DPO (`DPOTrainer`)** | Aligning tone/preference on `(chosen, rejected)` pairs | Deterministic programmatic verifier already exists | Moderate training cost (reference policy in memory) | Sensitive to `beta` and preference pair noise | Same weight governance as SFT |
| **GRPO (`GRPOTrainer`/`AsyncGRPOTrainer`)** | Verifiable reasoning (claims math, code, SQL, schema checks) | Reward is subjective or easily reward-hacked | Higher rollout compute; no separate RM needed | High upside; requires reward-hacking audits | Sandboxed reward verifier execution |
| **`vLLM` Multi-LoRA (`--enable-lora`)** | Serving `>= 5` tenant/domain adapters on shared base weights | Single adapter saturating GPU or custom full-weight finetune | **~5x–10x GPU-hour savings**; ~5%–15% throughput overhead | Medium ops (`--max-loras`, `--max-cpu-loras`) | Tenant adapter isolation via `LoRARequest` |

Choosing the right strategy is only half the battle; in production, subtle data leaks, forgetting regressions, and license blind spots will still break your pipeline if left unchecked.

---

## 7. Production and failure modes

### Production concerns & failure scenarios

1. **Inflated Offline Eval from Split & Temporal Leakage**
   - **Symptom:** Fine-tuned claims coder scores 96% on validation but drops to 71% on live Monday claims.
   - **Evidence:** `DatasetHygienePipeline.run()` reports `group_leakage_ids=('CLM-LEAK',)` and `temporal_leakage_detected=True` (future-dated records in `train`).
   - **Root cause:** Random row-level `train_test_split` placed amended versions of the same claim in both `train` and `val`.
   - **Immediate remediation & permanent fix:** Enforce group-key + chronological splitting and run `DatasetHygienePipeline` as a mandatory pre-training CI gate.
   - **Regression test & monitoring:** `test_hygiene_detects_group_temporal_and_eval_contamination`; block training jobs when `hygiene_report.passed is False`.

2. **Catastrophic Forgetting After Over-Aggressive SFT**
   - **Symptom:** ICD-10 coding accuracy rises from 76% to 94%, but JSON schema validity drops from 96% to 84% on general claims triage.
   - **Evidence:** `evaluate_catastrophic_forgetting()` returns `passed=False`, `regressed_benchmarks=('json_schema',)`.
   - **Root cause:** Training for too many epochs on a narrow single-task dataset overwrote general instruction-following representations.
   - **Immediate remediation & permanent fix:** Mix 10%–20% general instruction/schema replay data, lower learning rate, or reduce LoRA rank/epochs.
   - **Regression test & monitoring:** `test_catastrophic_forgetting_detection`; gate adapter promotion on `max_allowed_drop <= 0.03` across all general regression suites.

3. **Llama 4 EU Multimodal License Violation**
   - **Symptom:** Legal blocks EU launch of a fine-tuned claims damage-photo classifier built on Llama 4 Scout.
   - **Evidence:** `LicenseComplianceEvaluator.evaluate()` returns `allowed=False` with `"Llama 4 Community License restricts multimodal use/distribution for EU-domiciled entities or EU users."`
   - **Root cause:** Engineering assumed Llama 4 had the same global multimodal permissions as Apache 2.0 models.
   - **Immediate remediation & permanent fix:** Switch EU multimodal workloads to an Apache 2.0 model such as **Gemma 4** or Qwen, and run `LicenseComplianceEvaluator` in model-registry CI.
   - **Regression test & monitoring:** `test_license_compliance_apache_vs_gemma3_vs_llama`; require passing `LicenseEvaluationResult.allowed` before deployment.

4. **Dedicated Adapter Sprawl Destroying Distillation ROI**
   - **Symptom:** Distilling from a frontier API to 10 regional 8B LoRA adapters increases monthly GPU spend instead of lowering it.
   - **Evidence:** `estimate_lora_vram_and_tco()` shows 10 dedicated replicas (`7,300` GPU-hours/month) vs. 1 `vLLM` `--enable-lora` replica (`730` GPU-hours/month).
   - **Root cause:** Each adapter was deployed as a separate full-weight serving container.
   - **Immediate remediation & permanent fix:** Consolidate onto `vLLM` multi-LoRA (`--enable-lora --max-loras 10 --max-lora-rank 16 --max-cpu-loras 10`) using `LoRARequest`.
   - **Regression test & monitoring:** `test_vram_and_vllm_multilora_tco_savings`; alert on adapter-to-replica ratio `< 3:1` for low-**Requests Per Second (RPS)** tenants.

### Common mistakes
- **Fine-tuning to inject live facts:** Weights go stale immediately and cannot enforce tenant ACLs; use RAG (`M04`) for facts and fine-tuning for behavior.
- **Confusing Gemma 3 Terms with Gemma 4 Apache 2.0:** Gemma 3 carries viral Model Derivatives clauses, whereas Gemma 4 is Apache 2.0.
- **Skipping eval $n$-gram decontamination:** Training on synthetic or web-scraped data that overlaps benchmark $n$-grams creates false confidence.

The next section summarizes the exact verified SDK versions, cloud fine-tuning surfaces, and serving parity matrix.

---

## 8. Claude ecosystem and current platform specifics

- **Verification Status & Date:** Verified `2026-11-30`.
  - **Anthropic API (`anthropic>=2.14.0,<3`, `GA`):** Anthropic does not expose public self-serve weight fine-tuning on the direct Anthropic API; instead, use frontier Claude models with `output_config={"format": ...}` (`M02`) and Prompt Caching (`M03`) as the high-accuracy teacher/baseline, or distill curated outputs into open-weight student models (`peft`/`trl` + `vLLM`).
  - **Open-Weight Stack (`peft 0.22.0`, `trl 1.19.0`, `bitsandbytes 0.50.2`, `vLLM V1`, `GA`, `SRC-032`, `SRC-033`):** Production-ready for QLoRA SFT, DPO, GRPO (`AsyncGRPOTrainer`), and `--enable-lora` multi-tenant serving.

### Adaptation & Serving Parity Matrix

| Capability | Anthropic API (Direct, `GA`) | Amazon Bedrock (`GA`) | Google Vertex AI (`GA`) | Microsoft Foundry (`GA`) | Self-Hosted `vLLM` V1 (`GA`, `SRC-033`) |
|---|---|---|---|---|---|
| **Frontier Teacher / Prompt Baseline** | Claude Sonnet/Opus + Prompt Caching | Claude on Bedrock + Converse API | Claude on Vertex + Context Caching | Azure-hosted frontier models | N/A (open-weight serving) |
| **Managed Fine-Tuning (SFT/DPO)** | Not exposed on direct API | Bedrock Custom Models (Nova/Llama/Titan) | Vertex AI Tuning (Gemini/OSS) | Foundry Fine-Tuning (SFT/DPO/RFT) | External (`peft 0.22.0` + `trl 1.19.0`) |
| **Multi-LoRA Multiplexing** | Managed internally | On-demand / Provisioned Throughput | Vertex Model Garden (`vLLM` containers) | Managed compute / AKS `vLLM` | Native `--enable-lora` + `LoRARequest` (~5x–10x GPU savings) |
| **Open-Weight License Control** | N/A (proprietary API) | Provider-managed EULAs | Model Garden license acceptance | Foundry model catalog terms | Full org responsibility (`LicenseComplianceEvaluator`) |

---

## 9. Hands-on exercises

### 9.1 Beginner warm-up
- **Setup & Goal:** Run `python 14-MODEL-ADAPTATION/adaptation_advisor.py` and inspect the JSON summary for strategy selection, dataset hygiene, EU Llama 4 vs. Gemma 4 licensing, QLoRA vs. FP16 VRAM, and multi-LoRA TCO savings.
- **Acceptance criteria & expected output:** CLI prints the exact JSON structure shown in Section 5, and `python -m unittest discover -s 14-MODEL-ADAPTATION/tests -v` passes all 10 tests.

### 9.2 Core implementation exercise
- **Setup & Goal:** Extend `DatasetHygienePipeline` in `adaptation_advisor.py` to record a `decontamination_overlap_ratio` metric (fraction of train $n$-grams overlapping benchmark $n$-grams) and add a `min_examples_for_sft` configurable threshold to `AdaptationRequirements`.
- **Acceptance criteria, test instructions & solution rubric:**
  - **Pass:** All 10 existing tests + `>= 2` new tests pass via `python -m unittest discover -s 14-MODEL-ADAPTATION/tests -v`.
  - **Fail:** Contaminated training records remain in `clean_records` or split leakage goes undetected.

### 9.3 Debugging or failure exercise
- **Broken artifact / failure symptom:** A training run achieves 95% validation accuracy but fails in production, while an EU multimodal deployment using Llama 4 Scout passes manual review. Inspection shows `train` and `val` share `group_id="CLM-LEAK"`, `train` has timestamps newer than `val`, and `LicenseDeploymentContext` has `is_eu_domiciled_or_serving_eu=True, uses_multimodal_features=True`.
- **Diagnosis & fix rubric:** Write a `unittest` reproducing both failures (`hygiene_report.passed is False` and `license_result.allowed is False`), then fix the split boundary and switch the EU multimodal model to `LicenseFamily.APACHE_2_0` (e.g., Gemma 4).

### 9.4 Architecture decision exercise
- **Constraints & SLA:** Design the adaptation and serving architecture for an insurance carrier with `12` regional claim-coding adapters (`8B` student distilled from a frontier teacher), `18` total RPS (`25` RPS per replica), strict EU GDPR + multimodal damage-photo requirements, and a `< $3,000/month` GPU budget.
- **Required ADR / trade-off rubric:** Write a 1-page ADR justifying: (a) QLoRA SFT vs. Prompting/RAG, (b) Apache 2.0 (Gemma 4) vs. Llama 4 Community License in the EU, (c) `DatasetHygienePipeline` + `evaluate_catastrophic_forgetting` CI gates, and (d) `vLLM` `--enable-lora` multi-LoRA serving vs. 12 dedicated replicas.

### 9.5 Stretch challenge
- **Extended production constraint:** Extend `estimate_lora_vram_and_tco()` to model **dynamic CPU-to-GPU LoRA swap latency** when `num_adapters > max_loras` (e.g., `100` tenant adapters with `max_loras=16`, `max_cpu_loras=100`), adding an explicit p95 swap-overhead penalty when cache hit rate drops below `90%`.
- **Validation criteria:** Add `>= 2` unit tests verifying swap penalty behavior and `unittest` passes with 0 failures.

### Completion gate
Verify all 7 criteria before marking `M14` complete:
1. Explain Prompt/RAG vs. SFT/QLoRA/DPO/GRPO escalation, dataset hygiene, open-weight licensing, and `vLLM` multi-LoRA serving.
2. Implement `adaptation_advisor.py` in Python 3.12+ with all 5 evaluators/estimators.
3. Pass all `unittest` cases (`python -m unittest discover -s 14-MODEL-ADAPTATION/tests -v`).
4. Diagnose split/temporal leakage, eval contamination, catastrophic forgetting, and Llama 4 EU multimodal violations.
5. Complete the Exercise 9.4 ADR with explicit VRAM, TCO, and license trade-offs.
6. Pass Section 12 closed-book Q&A and all 3 scenarios.
7. Integrate adaptation/serving cost and hygiene gates into your Capstone/project architecture.

---

## 10. Certification lens

### Developer certification lens (`CCDV-F` / `CCDV-P`)
- **Trainer & Quantization Mechanics (`SRC-032`):** Know `LoraConfig` (`r`, `lora_alpha`, `target_modules`, `task_type="CAUSAL_LM"`), QLoRA `BitsAndBytesConfig` (`load_in_4bit=True`, `bnb_4bit_quant_type="nf4"`, `bfloat16`, `bnb_4bit_use_double_quant=True`), `DPOTrainer` (`beta` KL penalty, no separate reward model), and `GRPOTrainer`/`AsyncGRPOTrainer` (`trl 1.19.0`, group-normalized verifiable rewards).
- **Hygiene & Regression Testing (`SRC-029`):** Implement SHA-256 + $n$-gram dedup, group/temporal split isolation (`Pipeline` fit on `train` only), 8–13-gram eval decontamination, and catastrophic forgetting gates.

### Architect certification lens (`CCAR-P`)
- **Build vs. Buy & Escalation (`SRC-032`, `SRC-033`):** Defend Prompting + Caching -> RAG -> FT -> Hybrid escalation with measurable evals (`M07`); never fine-tune for live facts or tenant ACLs.
- **Licensing & Serving Economics (`SRC-033`, `SRC-077`):** Enforce Apache 2.0 (Gemma 4/Qwen) vs. Gemma 3 viral derivatives vs. Llama 3.x/4 (`700M` MAU cap, `"Built with Llama"`, Llama 4 EU multimodal restriction), and justify `vLLM` `--enable-lora` multi-LoRA consolidation (~5x–10x GPU-hour savings at ~5%–15% throughput overhead).

---

## 11. Summary and refresher

- **Key takeaways:**
  - **Escalation (`SRC-032`):** Prompting (+ Caching) -> RAG (live facts, citations, ACLs) -> Fine-Tuning (behavior, format, jargon, distillation) -> Hybrid (RAG + FT).
  - **PEFT/TRL (`SRC-032`):** QLoRA (`nf4` + `bfloat16` + double quant) cuts 8B training VRAM by >50%. `DPOTrainer` aligns preference pairs without an RM; `GRPOTrainer`/`AsyncGRPOTrainer` (`trl 1.19.0`) optimizes group-normalized verifiable rewards.
  - **Hygiene (`SRC-029`):** Deduplicate (SHA-256 + MinHash/LSH), isolate splits by group and time, decontaminate against eval $n$-grams, and guard against catastrophic forgetting.
  - **Licensing & Serving (`SRC-033`, `SRC-077`):** Gemma 4 is Apache 2.0; Gemma 3 has viral derivative terms; Llama 3.x/4 has a 700M MAU cap + attribution + Llama 4 EU multimodal restriction. `vLLM` `--enable-lora` cuts multi-tenant GPU-hours ~5x–10x at ~5%–15% throughput overhead.
- **Rules of thumb & decision checklist:**
  - [ ] Does Prompting + RAG already meet the target eval SLA? If yes, do not fine-tune.
  - [ ] Are `train`/`val`/`test` splits isolated by `group_id` and timestamp, and decontaminated against eval benchmarks?
  - [ ] Did the adapted model pass general regression benchmarks (`max_allowed_drop <= 0.03`)?
  - [ ] Is the base model license cleared for target MAU, geography (EU multimodal), and derivative redistribution?
- **Common traps:** Fine-tuning for fast-changing facts; splitting amended records randomly across train/val; deploying 10 dedicated GPUs instead of `vLLM` multi-LoRA.

### Resources
1. **Hugging Face TRL & PEFT Documentation** — Hugging Face (`T1`, Checked `2026-11-30`): https://huggingface.co/docs/trl/index — `SFTTrainer`, `DPOTrainer`, `GRPOTrainer`/`AsyncGRPOTrainer` (`trl 1.19.0`), `peft 0.22.0`, `bitsandbytes 0.50.2` (`SRC-032`).
2. **vLLM Documentation & PagedAttention** — vLLM Project (`T1`, Checked `2026-11-30`): https://docs.vllm.ai/en/latest/ — `--enable-lora`, `LoRARequest`, `/v1/load_lora_adapter`, multi-LoRA serving (`SRC-033`).
3. **scikit-learn Common Pitfalls & Data Leakage** — scikit-learn (`T1`, Checked `2026-11-30`): https://scikit-learn.org/stable/modules/pitfalls.html — `Pipeline` train-only fitting, group/temporal split isolation (`SRC-029`).
4. **Meta Llama Documentation & Community License** — Meta AI (`T1`, Checked `2026-11-30`): https://www.llama.com/docs — Llama 3.x/4 700M MAU cap, attribution, EU multimodal restriction (`SRC-077`).
5. **Managed Agent Trajectory RFT (AWS Bedrock, Microsoft Foundry, Fireworks RLVR)** — AWS / Microsoft / Fireworks AI (`T1`, Checked `2026-12-01`): https://docs.aws.amazon.com/bedrock/latest/userguide/reinforcement-fine-tuning.html & https://learn.microsoft.com/en-us/azure/ai-studio/how-to/fine-tuning-reinforcement & https://docs.fireworks.ai/fine-tuning/agent/use-with-coding-agents.md — `RFTConfig`, model graders, and multi-turn RLVR (`SRC-095`, `SRC-096`, `SRC-097`).

---

## 12. Knowledge check and Q&A

### Questions

**Q1 (Escalation Decision — Objective 1):** An insurance claims team needs answers grounded in daily-updated state policy PDFs with strict per-tenant ACLs and source citations, while a prompted frontier model already meets formatting accuracy. Which strategy should they choose (`SRC-032`)?
- A) QLoRA SFT on the policy PDFs
- B) RAG with tenant ACL filtering and citations (no fine-tuning)
- C) GRPO on raw policy text
- D) Dedicated 10-GPU full-parameter pretraining

**Q2 (Trainer Selection — Objective 2):** You are training a model to solve multi-step claims payout arithmetic where a deterministic Python verifier can grade every candidate answer as exact pass/fail. Which `trl 1.19.0` trainer fits best without training a separate reward model (`SRC-032`)?
- A) `SFTTrainer` only
- B) `DPOTrainer` on random ungraded pairs
- C) `GRPOTrainer` / `AsyncGRPOTrainer` using group-normalized verifiable rewards
- D) `KMeansTrainer`

**Q3 (QLoRA Configuration — Objective 2):** Which `bitsandbytes 0.50.2` configuration minimizes base-model VRAM during QLoRA fine-tuning (`SRC-032`)?
- A) `load_in_4bit=True`, `bnb_4bit_quant_type="nf4"`, `bnb_4bit_use_double_quant=True`, `bfloat16` compute
- B) `load_in_8bit=False` with FP32 base weights
- C) Freezing adapters and updating all base FP16 weights
- D) Setting `lora_rank=4096`

**Q4 (DPO Mechanics — Objective 2):** How does `DPOTrainer` avoid training a separate reward model (`SRC-032`)?
- A) It deletes the reference model and uses random rewards
- B) It optimizes directly on `(chosen, rejected)` preference pairs using a `beta` KL-divergence penalty against the reference policy
- C) It only trains on `chosen` examples like SFT
- D) It requires `vLLM` `--enable-lora` during training

**Q5 (Split & Temporal Leakage — Objective 4 & 5):** Your claims fine-tune hits 95% on `val` but 70% in production. `DatasetHygienePipeline` reports `group_leakage_ids=('CLM-104',)` and `temporal_leakage_detected=True`. What happened (`SRC-029`)?
- A) QLoRA `nf4` quantization corrupted the weights
- B) Amendments of the same claim and future-dated records leaked across `train` and `val`
- C) `vLLM` `--max-loras` was too small
- D) The dataset used Apache 2.0 licensing

**Q6 (Eval Decontamination — Objective 4):** Why do production teams run 8–13-gram and embedding overlap checks between `train` and held-out eval benchmarks (`SRC-029`)?
- A) To increase GPU VRAM usage
- B) To detect and remove benchmark contamination so eval scores reflect generalization rather than memorization
- C) To satisfy Llama 4 `"Built with Llama"` attribution
- D) To convert DPO pairs into SFT prompts

**Q7 (Catastrophic Forgetting — Objective 4 & 5):** After QLoRA SFT, ICD-10 coding accuracy rises from 76% to 94%, but general JSON schema adherence drops from 96% to 85%. What should you do?
- A) Ship immediately because the target task improved
- B) Block promotion via `evaluate_catastrophic_forgetting()`, mix 10%–20% general replay data, and lower LR/epochs
- C) Increase learning rate 10x
- D) Disable all general regression benchmarks

**Q8 (Open-Weight Licensing — Objective 5 & 6):** An EU-domiciled insurer wants to deploy a fine-tuned multimodal claims-photo model to EU policyholders. Which license family blocks EU multimodal deployment (`SRC-077`)?
- A) Apache 2.0 (e.g., Gemma 4, Qwen)
- B) Llama 4 Community License
- C) MIT License
- D) BSD-3-Clause

**Q9 (Gemma 3 vs. Gemma 4 Licensing — Objective 6):** How do Gemma 3 and Gemma 4 differ for commercial derivative redistribution?
- A) Both are GPLv3
- B) Gemma 4 is Apache 2.0, whereas Gemma 3 uses custom Terms of Use with viral Model Derivatives clauses
- C) Gemma 3 is Apache 2.0 and Gemma 4 has a 700M MAU cap
- D) Neither allows commercial use

**Q10 (`vLLM` Multi-LoRA Economics — Objective 6):** Serving 10 low-RPS domain LoRA adapters via `vLLM` `--enable-lora` instead of 10 dedicated model replicas typically delivers what trade-off (`SRC-033`)?
- A) 10x higher GPU-hours with 0% throughput overhead
- B) ~5x–10x GPU-hour savings at ~5%–15% throughput overhead
- C) Zero VRAM usage for the base model
- D) Automatic Apache 2.0 relicensing of Llama weights

### Scenario practice

**Scenario 1 (Easy — Prompt/RAG vs. SFT Gate):**
A lead engineer proposes fine-tuning Llama 3.1 8B on 40 support tickets because "prompting feels clunky," even though prompting + caching already scores 91% against a 90% SLA and policies change weekly. Use `recommend_adaptation_strategy` principles to explain why fine-tuning is the wrong move and what to do instead.

**Scenario 2 (Medium — Dataset Hygiene & Forgetting Failure):**
A fine-tuned claims coder jumps from 75% to 95% on `val`, but `DatasetHygienePipeline` flags `exact_duplicates_removed=42`, `group_leakage_ids=('CLM-88',)`, and `contaminated_train_ids=('r99',)`, while `evaluate_catastrophic_forgetting` flags `json_schema` dropping from 0.96 to 0.88. Diagnose every failure and specify the exact remediation before re-training.

**Scenario 3 (Hard — End-to-End EU Claims Distillation & Multi-LoRA Architecture):**
An EU insurer wants to distill a frontier teacher's 94% claims-coding + damage-photo workflow into 10 regional 8B adapters serving 18 total RPS (`25` RPS per replica) on a tight GPU budget. Specify: (1) Hybrid RAG + QLoRA SFT split, (2) Apache 2.0 (Gemma 4) vs. Llama 4 EU multimodal license decision, (3) `DatasetHygienePipeline` + forgetting gates, and (4) `vLLM` `--enable-lora` TCO math.

---

### Answer key & distractor rationales

- **Q1: B.**
  - *Key evidence:* Live facts, citations, and tenant ACLs belong in RAG (`M04`), not frozen model weights (`SRC-032`).
  - *Distractors:* A cannot enforce live ACLs or daily updates; C optimizes verifiable rewards without solving live retrieval; D is massively over-engineered and still goes stale.
  - *Principle:* Weights teach behavior; RAG supplies live, access-controlled facts.

- **Q2: C.**
  - *Key evidence:* `GRPOTrainer`/`AsyncGRPOTrainer` (`trl 1.19.0`) optimizes group-normalized verifiable rewards without a separate reward model (`SRC-032`).
  - *Distractors:* A only imitates fixed demonstrations; B requires preference pairs; D is not a `trl` trainer.
  - *Principle:* Use GRPO when you have a deterministic programmatic verifier.

- **Q3: A.**
  - *Key evidence:* QLoRA uses 4-bit NF4 base weights with double quantization and `bfloat16` adapter compute (`SRC-032`).
  - *Distractors:* B keeps full FP32 weights; C is full fine-tuning; D explodes adapter parameters.
  - *Principle:* Quantize frozen base weights to 4-bit NF4 while keeping trainable adapters in `bfloat16`.

- **Q4: B.**
  - *Key evidence:* DPO optimizes directly on `(chosen, rejected)` pairs with a `beta` KL penalty against the reference policy (`SRC-032`).
  - *Distractors:* A removes the KL anchor; C describes SFT; D confuses serving with training.
  - *Principle:* DPO replaces an explicit reward model with direct preference optimization.

- **Q5: B.**
  - *Key evidence:* `group_leakage_ids` and `temporal_leakage_detected=True` prove future/grouped claim records leaked across splits (`SRC-029`).
  - *Distractors:* A is false (4-bit `nf4` quantization does not leak claim records across splits); C is false (`vLLM` `--max-loras` is a serving parameter unrelated to dataset splitting); D is false (Apache 2.0 is a license, not a data-leakage mechanism).
  - *Principle:* Always isolate splits by group ID and chronological timestamp.

- **Q6: B.**
  - *Key evidence:* 8–13-gram and embedding decontamination prevents benchmark memorization from inflating eval metrics (`SRC-029`).
  - *Distractors:* A is false (decontamination shrinks or cleans the training set rather than increasing VRAM); C is false (attribution is a Llama license requirement, unrelated to $n$-gram overlap); D is false (decontamination filters leaks rather than converting DPO pairs).
  - *Principle:* Decontaminate training corpora before trusting held-out benchmark scores.

- **Q7: B.**
  - *Key evidence:* A 11-point drop on `json_schema` is catastrophic forgetting; block promotion, add general replay data, and lower LR/epochs.
  - *Distractors:* A ships broken general capabilities; C worsens forgetting; D hides regressions.
  - *Principle:* Gate every fine-tune on both target gain and general regression stability.

- **Q8: B.**
  - *Key evidence:* The Llama 4 Community License restricts multimodal use/distribution for EU-domiciled entities or EU users (`SRC-077`).
  - *Distractors:* A, C, and D are permissive open-source licenses without EU multimodal restrictions.
  - *Principle:* Check geographic and modality clauses in open-weight licenses before training.

- **Q9: B.**
  - *Key evidence:* Gemma 4 is licensed under Apache 2.0, whereas Gemma 3 uses custom Terms of Use with viral Model Derivatives clauses.
  - *Distractors:* A, C, and D reverse or invent license terms.
  - *Principle:* Verify exact model-version licenses; do not assume license continuity across versions.

- **Q10: B.**
  - *Key evidence:* `vLLM` `--enable-lora` shares one base model across adapters, saving ~5x–10x GPU-hours at ~5%–15% throughput overhead (`SRC-033`).
  - *Distractors:* A is false (multi-LoRA cuts GPU-hours rather than increasing them 10x, and SGMV kernels add ~5%–15% overhead); C is false (the shared base model still occupies GPU VRAM); D is false (`vLLM` serving flags do not alter model weights' license terms).
  - *Principle:* Multiplex adapters over one shared base model rather than dedicating GPUs per tenant.

#### Scenario Rubrics
- **Scenario 1:** `recommend_adaptation_strategy` selects `PROMPT_AND_CACHING` (or `RAG` for weekly-changing policies) because prompting already clears the 90% SLA (91%) and `40` examples is below the `>= 100` SFT threshold. Fine-tuning on 40 examples risks overfitting and cannot track weekly policy changes.
- **Scenario 2:** (1) Purge the 42 exact duplicates, re-split strictly by `group_id` and timestamp so `CLM-88` is never in both `train` and `val`, and remove `r99` contaminated against the eval benchmark. (2) Fix `json_schema` catastrophic forgetting by mixing 10%–20% general schema-adherence replay data and lowering LR/epochs until `evaluate_catastrophic_forgetting` passes (`drop <= 0.03`).
- **Scenario 3:** (1) Use `HYBRID_RAG_PLUS_FT`: RAG for live policy citations/ACLs + QLoRA SFT (`nf4`, `bfloat16`, ~8.39 GB VRAM for 8B) to distill the 94% teacher's claims-coding format. (2) Select an Apache 2.0 model (**Gemma 4**) instead of Llama 4 because Llama 4 restricts EU multimodal use (`SRC-077`). (3) Gate training on `DatasetHygienePipeline` (SHA-256 + fuzzy dedup, group/temporal isolation, eval decontamination) and `evaluate_catastrophic_forgetting`. (4) Serve all 10 adapters on 1 `vLLM` `--enable-lora --max-loras 10 --max-lora-rank 16 --max-cpu-loras 10` replica (`18 < 25 * 0.90 = 22.5` effective RPS), cutting GPU-hours from `7,300` to `730`/month (`10x` savings, `SRC-033`).
