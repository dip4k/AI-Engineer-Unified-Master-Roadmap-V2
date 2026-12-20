"""Architecture decision, reliability, and exam-scoring tools for CCAR-P.

Uses Python 3.12+ standard library only so all diagnostics and tests run
offline with zero third-party dependencies.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Literal

DeploymentSurface = Literal[
    "anthropic_api",
    "amazon_bedrock",
    "google_vertex_ai",
    "microsoft_foundry",
]
AgentRuntime = Literal[
    "messages_api_loop",
    "self_hosted_agent_sdk",
    "claude_managed_agents",
]
Reversibility = Literal[
    "read_only",
    "reversible_with_audit",
    "irreversible_high_stakes",
]
RetrievalChoice = Literal[
    "full_corpus_context",
    "prebuilt_rag_pipeline",
    "agentic_search_with_tools",
]

FOUNDRY_400_EXCLUSIONS: frozenset[str] = frozenset(
    {
        "dynamic_filtering",
        "response_inclusion",
        "cache_bypass",
        "agent_skills",
        "programmatic_tool_calling",
        "files_api",
    }
)

CACHE_TOKEN_FLOORS: dict[str, int] = {
    "haiku_5_5": 512,
    "sonnet_5_5": 512,
    "opus_5_5": 512,
    "fable_5_2": 512,
    "sonnet_4_6": 1024,
    "sonnet_4_8": 1024,
    "sonnet_5": 1024,
    "opus_4_7": 2048,
    "haiku_4_5": 4096,
    "opus_4_5": 4096,
    "opus_4_6": 4096,
    "compact_floor": 512,
}

CCAR_P_DOMAINS: dict[str, tuple[str, int]] = {
    "D1": ("Solution Design and Architecture", 18),
    "D2": ("Claude Models, Prompting, and Context Engineering", 13),
    "D3": ("Integration", 21),
    "D4": ("Evaluation, Testing, and Optimization", 17),
    "D5": ("Governance, Safety, and Risk Management", 16),
    "D6": ("Stakeholder Communication and Lifecycle Management", 7),
    "D7": ("Developer Productivity and Operational Enablement", 8),
}


@dataclass(frozen=True)
class DeploymentConstraints:
    """Binding and preference constraints for surface and runtime selection."""

    require_cloud_residency: bool = False
    preferred_cloud: Literal["aws", "gcp", "azure", "none"] = "none"
    prefer_managed_agent_runtime: bool = False
    require_zero_feature_lag: bool = False
    required_features: tuple[str, ...] = ()
    multi_step_tool_agent: bool = True


@dataclass(frozen=True)
class ArchitectureRecommendation:
    """Result of solving deployment surface and agent runtime constraints."""

    surface: DeploymentSurface
    runtime: AgentRuntime
    binding_constraint: str
    accepted_tradeoffs: tuple[str, ...]
    rejected_reasons: dict[str, str]
    warnings: tuple[str, ...] = ()


def solve_deployment_architecture(
    constraints: DeploymentConstraints,
) -> ArchitectureRecommendation:
    """Select deployment surface and agent runtime under binding constraints.

    Hard cloud-residency obligations eliminate the first-party Anthropic API
    (because Zero-Data Retention governs retention duration, not processing
    location). First-party GA Managed Agents runs on the Anthropic API;
    Amazon Bedrock offers Managed Agents in public preview (with feature lag),
    whereas Google Vertex AI and Microsoft Foundry do not support it.
    """
    rejected: dict[str, str] = {}
    warnings: list[str] = []

    if constraints.require_cloud_residency:
        rejected["anthropic_api"] = (
            "Violates hard cloud-boundary residency attestation; ZDR governs "
            "retention duration, not where inputs are processed."
        )
        rejected["claude_managed_agents"] = (
            "First-party GA Claude Managed Agents is unavailable on Vertex AI "
            "and Microsoft Foundry (and is public-preview-only on Amazon Bedrock "
            "with marketplace feature lag)."
        )

        cloud_map: dict[str, DeploymentSurface] = {
            "aws": "amazon_bedrock",
            "gcp": "google_vertex_ai",
            "azure": "microsoft_foundry",
            "none": "amazon_bedrock",
        }
        surface = cloud_map[constraints.preferred_cloud]

        if surface == "microsoft_foundry":
            blocked = sorted(
                f for f in constraints.required_features if f in FOUNDRY_400_EXCLUSIONS
            )
            if blocked:
                warnings.append(
                    "Microsoft Foundry returns HTTP 400 on: "
                    + ", ".join(blocked)
                    + ". Disable these features or route via a compliant pattern."
                )

        runtime: AgentRuntime = (
            "self_hosted_agent_sdk"
            if constraints.multi_step_tool_agent
            else "messages_api_loop"
        )
        tradeoffs = [
            "Accept marketplace feature lag relative to first-party Anthropic API.",
            "Customer platform team owns agent loop, session state, and scaling.",
        ]
        if constraints.require_zero_feature_lag:
            warnings.append(
                "Conflict: zero feature lag cannot be guaranteed on cloud "
                "marketplace surfaces; residency remains the binding constraint."
            )
        if constraints.prefer_managed_agent_runtime:
            warnings.append(
                "Conflict: first-party GA Managed Agents cannot be used inside a "
                "cloud-marketplace residency boundary (Bedrock offers public "
                "preview only; Vertex AI and Foundry do not support it)."
            )

        return ArchitectureRecommendation(
            surface=surface,
            runtime=runtime,
            binding_constraint="cloud_data_residency",
            accepted_tradeoffs=tuple(tradeoffs),
            rejected_reasons=rejected,
            warnings=tuple(warnings),
        )

    # No hard cloud-boundary residency constraint -> Anthropic API is eligible.
    surface = "anthropic_api"
    if constraints.prefer_managed_agent_runtime and constraints.multi_step_tool_agent:
        runtime = "claude_managed_agents"
        binding = "managed_runtime_and_feature_velocity"
        tradeoffs = (
            "Anthropic hosts and scales the agent loop and session state.",
            "Inputs are processed on Anthropic infrastructure (pair with ZDR if "
            "retention must be minimized).",
        )
    elif constraints.multi_step_tool_agent:
        runtime = "self_hosted_agent_sdk"
        binding = "first_party_feature_availability_with_self_hosted_control"
        tradeoffs = (
            "Full first-party feature availability with zero marketplace lag.",
            "Team owns Agent SDK hosting, sandboxing, and session persistence.",
        )
    else:
        runtime = "messages_api_loop"
        binding = "minimal_stateless_loop"
        tradeoffs = (
            "Simplest deployment with direct Messages API control.",
            "Application manages any multi-turn state explicitly.",
        )

    return ArchitectureRecommendation(
        surface=surface,
        runtime=runtime,
        binding_constraint=binding,
        accepted_tradeoffs=tradeoffs,
        rejected_reasons=rejected,
        warnings=tuple(warnings),
    )


@dataclass
class IdempotentResult:
    """Outcome returned by IdempotentToolExecutor."""

    payload: dict[str, object]
    deduplicated: bool


class IdempotentToolExecutor:
    """Deduplicates side-effecting tool calls across client timeouts/retries."""

    def __init__(self) -> None:
        self._store: dict[str, dict[str, object]] = {}
        self.executions_count: int = 0
        self.deduplicated_hits: int = 0

    def execute(
        self,
        idempotency_key: str,
        action: Callable[[], dict[str, object]],
    ) -> IdempotentResult:
        """Run action once per key; return cached result on retried calls."""
        if not idempotency_key or not idempotency_key.strip():
            raise ValueError("idempotency_key must be a non-empty string")

        if idempotency_key in self._store:
            self.deduplicated_hits += 1
            return IdempotentResult(
                payload=dict(self._store[idempotency_key]),
                deduplicated=True,
            )

        result = dict(action())
        self._store[idempotency_key] = result
        self.executions_count += 1
        return IdempotentResult(payload=dict(result), deduplicated=False)


@dataclass(frozen=True)
class WorkflowStep:
    """Describes an agentic workflow step for HITL gate placement."""

    name: str
    reversibility: Reversibility
    constrainable_deterministically: bool = False


@dataclass(frozen=True)
class GateDecision:
    """Deterministic HITL placement decision for a workflow step."""

    step_name: str
    requires_pre_execution_approval: bool
    control_mechanism: str


def evaluate_hitl_gate(step: WorkflowStep) -> GateDecision:
    """Place pre-execution gates strictly by reversibility and stakes.

    Never gate read-only steps, and never rely on post-execution audit or
    model self-reported confidence for irreversible high-stakes actions.
    """
    if step.reversibility == "irreversible_high_stakes":
        return GateDecision(
            step_name=step.name,
            requires_pre_execution_approval=True,
            control_mechanism=(
                "Deterministic pre-execution human approval gate before tool "
                "invocation."
            ),
        )
    if step.constrainable_deterministically:
        return GateDecision(
            step_name=step.name,
            requires_pre_execution_approval=False,
            control_mechanism=(
                "Deterministic code-level constraint (e.g., restrict recipient "
                "to verified address on file) + audit log."
            ),
        )
    if step.reversibility == "reversible_with_audit":
        return GateDecision(
            step_name=step.name,
            requires_pre_execution_approval=False,
            control_mechanism=(
                "Execute without blocking; record full audit log for rollback."
            ),
        )
    return GateDecision(
        step_name=step.name,
        requires_pre_execution_approval=False,
        control_mechanism="Read-only step; execute without approval gate.",
    )


@dataclass(frozen=True)
class RetrievalProfile:
    """Corpus and query constraints for retrieval architecture selection."""

    corpus_tokens: int
    context_window_tokens: int = 200_000
    latency_ceiling_ms: int = 3_000
    frequent_updates: bool = False
    multi_hop_reasoning: bool = False


@dataclass(frozen=True)
class RetrievalPlan:
    """Selected retrieval architecture and configuration."""

    architecture: RetrievalChoice
    use_contextual_retrieval: bool
    fallback_policy: str
    rationale: str


def select_retrieval_architecture(profile: RetrievalProfile) -> RetrievalPlan:
    """Choose among full-corpus, pre-built RAG, or agentic search."""
    fits_in_window = profile.corpus_tokens <= int(profile.context_window_tokens * 0.6)
    if fits_in_window and not profile.frequent_updates:
        return RetrievalPlan(
            architecture="full_corpus_context",
            use_contextual_retrieval=False,
            fallback_policy="N/A (entire corpus fits in cached prompt prefix).",
            rationale=(
                "Corpus fits comfortably within 60% of the context window and "
                "updates infrequently; prompt caching minimizes repeated cost."
            ),
        )

    if profile.latency_ceiling_ms <= 2_500 or profile.corpus_tokens >= 1_000_000:
        return RetrievalPlan(
            architecture="prebuilt_rag_pipeline",
            use_contextual_retrieval=True,
            fallback_policy=(
                "Abstain or escalate to human/broader search when top-k "
                "reranked relevance falls below threshold."
            ),
            rationale=(
                "Large corpus or tight latency SLA favors pre-built hybrid RAG "
                "with Contextual Retrieval over multi-turn agentic search."
            ),
        )

    return RetrievalPlan(
        architecture="agentic_search_with_tools",
        use_contextual_retrieval=False,
        fallback_policy=(
            "Cap search turns (max_steps) and return explicit partial-evidence "
            "status if budget is exhausted."
        ),
        rationale=(
            "Dynamic or multi-hop queries with relaxed latency tolerance benefit "
            "from iterative tool-driven search without stale index lag."
        ),
    )


def validate_cache_floor(tier: str, prefix_tokens: int) -> bool:
    """Return True if prefix_tokens meets the Anthropic cache minimum floor."""
    if tier not in CACHE_TOKEN_FLOORS:
        raise ValueError(f"Unknown cache floor key: {tier}")
    return prefix_tokens >= CACHE_TOKEN_FLOORS[tier]


@dataclass(frozen=True)
class MockExamReport:
    """Scored CCAR-P practice exam summary."""

    total_items: int
    total_correct: int
    scaled_score: int
    passed: bool
    domain_percentages: dict[str, float]
    weakest_domains: tuple[str, ...]


def score_mock_exam(
    answers: dict[int, str],
    answer_key: dict[int, tuple[str, str]],
) -> MockExamReport:
    """Score a mock exam and compute domain breakdown + 100-1000 scaled score.

    answer_key maps question_number -> (correct_option, domain_code e.g. 'D1').
    Passing scaled score on CCAR-P is 720 on a 100-1,000 scale.
    """
    if not answer_key:
        raise ValueError("answer_key cannot be empty")

    domain_totals: dict[str, int] = {d: 0 for d in CCAR_P_DOMAINS}
    domain_correct: dict[str, int] = {d: 0 for d in CCAR_P_DOMAINS}

    total_correct = 0
    for q_num, (expected, domain) in answer_key.items():
        if domain not in CCAR_P_DOMAINS:
            raise ValueError(f"Invalid domain code: {domain}")
        domain_totals[domain] += 1
        user_ans = answers.get(q_num, "").strip().upper()
        if user_ans == expected.strip().upper():
            total_correct += 1
            domain_correct[domain] += 1

    total_items = len(answer_key)
    raw_ratio = total_correct / total_items
    scaled_score = round(100 + raw_ratio * 900)
    passed = scaled_score >= 720

    domain_pcts: dict[str, float] = {}
    for domain, count in domain_totals.items():
        if count > 0:
            domain_pcts[domain] = round((domain_correct[domain] / count) * 100, 1)

    weakest = tuple(
        d for d, pct in sorted(domain_pcts.items(), key=lambda kv: kv[1]) if pct < 70.0
    )

    return MockExamReport(
        total_items=total_items,
        total_correct=total_correct,
        scaled_score=scaled_score,
        passed=passed,
        domain_percentages=domain_pcts,
        weakest_domains=weakest,
    )
