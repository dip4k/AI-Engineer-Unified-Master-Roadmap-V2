"""Runnable Python 3.12+ implementations of CCDV-F Workflow & Multi-Agent Patterns (1-5).

Covers:
1. Prompt Chaining (fixed sequential pipeline with deterministic Python gates)
2. Routing (triage classifier -> tiered specialist dispatch, Haiku <= 100K awareness)
3. Parallelization (sectioning and consensus voting)
4. Orchestrator-Workers (dynamic decomposition in flat hub-and-spoke topology with empty worker memory)
5. Evaluator-Optimizer (generator + fresh-context critic loop with hard max_iterations cap)
"""

from __future__ import annotations

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Any, Callable


# ---------------------------------------------------------------------------
# 1. Prompt Chaining (Sequential Workflow + Deterministic Gate)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class InvoiceDraft:
    """Structured extraction output before deterministic validation."""

    invoice_id: str
    subtotal_usd: float
    tax_usd: float
    total_usd: float


def run_prompt_chaining(
    raw_document: str,
    extractor: Callable[[str], InvoiceDraft],
    formatter: Callable[[InvoiceDraft], dict[str, Any]],
) -> dict[str, Any]:
    """Execute a fixed 3-stage pipeline with a programmatic gate between steps.

    CCDV-F rule: When steps are known at design time (extract -> validate -> format),
    use code-driven Prompt Chaining with deterministic assertions rather than an
    autonomous agent loop.
    """
    draft = extractor(raw_document)

    # Deterministic gate: catch arithmetic drift in Python instead of asking the model
    expected_total = round(draft.subtotal_usd + draft.tax_usd, 2)
    if round(draft.total_usd, 2) != expected_total:
        raise ValueError(
            f"Invoice {draft.invoice_id} failed arithmetic gate: "
            f"{draft.total_usd} != {expected_total}"
        )

    return formatter(draft)


# ---------------------------------------------------------------------------
# 2. Routing (Triage Classifier -> Tiered Specialist Dispatch)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class RouteDecision:
    """Routing outcome pairing category with the selected Claude model tier."""

    category: str
    selected_model: str
    reason: str


def route_request(
    prompt_tokens: int,
    complexity: str,
    classifier: Callable[[str], str],
    user_text: str,
) -> RouteDecision:
    """Route incoming requests to the lowest-cost tier that satisfies constraints.

    CCDV-F rule: claude-haiku-5-5 is ideal for high-volume classification/routing
    only when total prompt tokens <= 100,000; above 100K it hits a 5x input price cliff,
    so route >100K prompts to claude-sonnet-5-5.
    """
    category = classifier(user_text)
    if complexity == "high" or category == "architecture_synthesis":
        return RouteDecision(
            category=category,
            selected_model="claude-opus-5-5",
            reason="Complex multi-step synthesis requires Opus tier.",
        )
    if prompt_tokens > 100_000:
        return RouteDecision(
            category=category,
            selected_model="claude-sonnet-5-5",
            reason="Prompt exceeds 100K tokens; avoid Haiku 5x long-context price cliff.",
        )
    if complexity == "low":
        return RouteDecision(
            category=category,
            selected_model="claude-haiku-5-5",
            reason="Simple, <=100K-token task fits Haiku for lowest latency and cost.",
        )
    return RouteDecision(
        category=category,
        selected_model="claude-sonnet-5-5",
        reason="Balanced default tier for standard production workflows.",
    )


# ---------------------------------------------------------------------------
# 3. Parallelization (Sectioning & Consensus Voting)
# ---------------------------------------------------------------------------


def run_parallel_sectioning(
    sections: list[str],
    analyzer: Callable[[str], dict[str, Any]],
    max_workers: int = 4,
) -> list[dict[str, Any]]:
    """Fan out independent document sections concurrently and aggregate results.

    Use sectioning when subtasks are independent and latency matters; do not use
    when Step B depends on the output of Step A.
    """
    if not sections:
        return []
    with ThreadPoolExecutor(max_workers=min(max_workers, len(sections))) as pool:
        return list(pool.map(analyzer, sections))


def run_parallel_voting(
    item: str,
    voters: list[Callable[[str], str]],
) -> tuple[str, dict[str, int]]:
    """Run N independent evaluations concurrently and return the majority verdict."""
    if not voters:
        raise ValueError("At least one voter is required.")
    with ThreadPoolExecutor(max_workers=len(voters)) as pool:
        votes = list(pool.map(lambda fn: fn(item), voters))
    counts = Counter(votes)
    winner, _ = counts.most_common(1)[0]
    return winner, dict(counts)


# ---------------------------------------------------------------------------
# 4. Orchestrator-Workers (Flat Hub-and-Spoke Subagents)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class WorkerTask:
    """Explicit task packet passed to a stateless worker subagent."""

    task_id: str
    target_path: str
    goal: str
    # Subagents start with empty memory []; all context must be passed explicitly
    memory: tuple[dict[str, Any], ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class WorkerResult:
    """Concise summary returned from an isolated worker to the coordinator."""

    task_id: str
    summary: str
    findings: tuple[str, ...]


def run_orchestrator_workers(
    user_goal: str,
    planner: Callable[[str], list[WorkerTask]],
    worker_fn: Callable[[WorkerTask], WorkerResult],
    synthesizer: Callable[[str, list[WorkerResult]], str],
) -> str:
    """Execute dynamic Orchestrator-Workers in a flat hub-and-spoke topology.

    CCDV-F invariants:
    - Coordinator dynamically determines subtasks at runtime.
    - Every worker starts with empty conversation memory ([]) so noisy reads do not
      pollute the coordinator or sibling workers.
    - Topology stays flat (coordinator -> workers -> coordinator; no mesh chatter).
    """
    planned_tasks = planner(user_goal)
    for task in planned_tasks:
        if task.memory:
            raise ValueError(
                f"Worker {task.task_id} must start with empty memory [], got {len(task.memory)} items."
            )

    with ThreadPoolExecutor(max_workers=max(1, len(planned_tasks))) as pool:
        worker_results = list(pool.map(worker_fn, planned_tasks))

    return synthesizer(user_goal, worker_results)


# ---------------------------------------------------------------------------
# 5. Evaluator-Optimizer (Generator + Fresh-Context Critic Loop)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Critique:
    """Structured rubric verdict from a fresh-context evaluator."""

    passed: bool
    feedback: str


@dataclass(frozen=True)
class OptimizationOutcome:
    """Final draft and iteration telemetry from Evaluator-Optimizer."""

    draft: str
    iterations: int
    passed: bool


def run_evaluator_optimizer(
    task_prompt: str,
    generator: Callable[[str, str | None], str],
    evaluator: Callable[[str, str], Critique],
    max_iterations: int = 3,
) -> OptimizationOutcome:
    """Iteratively refine a draft until the fresh-context critic passes or cap hits.

    CCDV-F invariants:
    - Always enforce a hard max_iterations cap to prevent runaway token loops.
    - Evaluator grades only (task_prompt, current_draft) in a fresh context—never
      in the generator's own conversation history (avoids self-confirmation bias).
    """
    if max_iterations < 1:
        raise ValueError("max_iterations must be >= 1.")

    feedback: str | None = None
    draft = ""
    for attempt in range(1, max_iterations + 1):
        draft = generator(task_prompt, feedback)
        critique = evaluator(task_prompt, draft)
        if critique.passed:
            return OptimizationOutcome(draft=draft, iterations=attempt, passed=True)
        feedback = critique.feedback

    return OptimizationOutcome(draft=draft, iterations=max_iterations, passed=False)
