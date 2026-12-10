"""Runnable Python 3.12+ implementations of CCDV-F Autonomous & Guarded Patterns (6-10).

Covers:
6. Bounded ReAct Tool-Use Loop (stop_reason, ThinkingBlock preservation, pause_turn replay, circuit breaker)
7. Hook-Guarded Deterministic Agent (PreToolUse deny>defer>ask>allow, on_failure="block", PostToolUse, Stop)
8. Human-in-the-Loop (HITL) Out-of-Band Confirmation Token Gate
9. Quarantined Dual-LLM Reader (tools=[] + html.escape XML) + Least-Privilege Executor
10. Two-Pass Multi-File Review & Two-Step Cite-Then-Extract Pipeline
"""

from __future__ import annotations

import hashlib
import html
import json
import re
import secrets
from dataclasses import dataclass, field
from typing import Any, Callable


# ---------------------------------------------------------------------------
# 6. Bounded ReAct Tool-Use Loop (stop_reason + ThinkingBlock + Circuit Breaker)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ModelTurn:
    """Simulated Messages API response turn for deterministic offline testing."""

    stop_reason: str
    content: list[dict[str, Any]]


def run_bounded_react_loop(
    user_prompt: str,
    model_step: Callable[[list[dict[str, Any]]], ModelTurn],
    tool_executor: Callable[[str, dict[str, Any]], dict[str, Any]],
    max_turns: int = 6,
    circuit_breaker_limit: int = 2,
) -> tuple[str, list[dict[str, Any]]]:
    """Run a bounded tool-use loop enforcing CCDV-F Messages API invariants.

    Invariants enforced:
    - Preserve assistant response.content verbatim (keeps ThinkingBlock signatures intact).
    - Replay stop_reason == "pause_turn" unchanged without appending a fake user turn.
    - Match every ToolUseBlock id with a ToolResultBlock using snake_case is_error.
    - Trip a circuit breaker after repeated identical failing tool calls.
    - Never index content[0].text; filter blocks by type == "text".
    """
    messages: list[dict[str, Any]] = [{"role": "user", "content": user_prompt}]
    failure_counts: dict[str, int] = {}

    for _ in range(max_turns):
        turn = model_step(messages)
        # Preserve assistant content verbatim (including ThinkingBlock signatures)
        messages.append({"role": "assistant", "content": turn.content})

        if turn.stop_reason == "end_turn":
            text_parts = [
                block["text"] for block in turn.content if block.get("type") == "text"
            ]
            return "".join(text_parts), messages

        if turn.stop_reason == "pause_turn":
            # Server-side tool loop paused; replay assistant turn unchanged
            continue

        if turn.stop_reason == "max_tokens":
            raise RuntimeError("Response truncated at max_tokens; raise max_tokens.")

        if turn.stop_reason == "refusal":
            raise PermissionError("Request refused by model safety policy.")

        if turn.stop_reason == "tool_use":
            tool_results: list[dict[str, Any]] = []
            for block in turn.content:
                if block.get("type") != "tool_use":
                    continue
                tool_name = block["name"]
                tool_input = block["input"]
                call_sig = f"{tool_name}:{json.dumps(tool_input, sort_keys=True)}"

                if failure_counts.get(call_sig, 0) >= circuit_breaker_limit:
                    tool_results.append(
                        {
                            "type": "tool_result",
                            "tool_use_id": block["id"],
                            "content": json.dumps(
                                {
                                    "error": "circuit_open",
                                    "action": "Stop retrying identical call; inspect inputs or ask user.",
                                }
                            ),
                            "is_error": True,
                        }
                    )
                    continue

                result = tool_executor(tool_name, tool_input)
                is_err = bool(result.get("is_error", False))
                if is_err:
                    failure_counts[call_sig] = failure_counts.get(call_sig, 0) + 1
                tool_results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": block["id"],
                        "content": json.dumps(result),
                        "is_error": is_err,
                    }
                )
            messages.append({"role": "user", "content": tool_results})
            continue

        raise ValueError(f"Unhandled stop_reason: {turn.stop_reason}")

    raise RuntimeError(f"Agent exceeded max_turns={max_turns} without end_turn.")


# ---------------------------------------------------------------------------
# 7. Hook-Guarded Deterministic Agent (PreToolUse / PostToolUse / Stop)
# ---------------------------------------------------------------------------


_DECISION_PRIORITY = {"deny": 4, "defer": 3, "ask": 2, "allow": 1}
_SECRET_RE = re.compile(r"(sk-ant-[A-Za-z0-9_-]+|Bearer\s+[A-Za-z0-9._-]+)")


@dataclass(frozen=True)
class HookMatcherSpec:
    """Deterministic hook matcher mirroring claude-agent-sdk HookMatcher semantics."""

    matcher: str
    hook_fn: Callable[[dict[str, Any]], dict[str, Any]]
    on_failure: str = "allow"  # Set "block" for fail-closed security gates


def evaluate_pre_tool_use(
    tool_name: str,
    tool_input: dict[str, Any],
    matchers: list[HookMatcherSpec],
) -> tuple[str, str]:
    """Evaluate all matching PreToolUse hooks with deny > defer > ask > allow priority."""
    decisions: list[tuple[str, str]] = []
    input_data = {"tool_name": tool_name, "tool_input": tool_input}

    for spec in matchers:
        if not re.fullmatch(spec.matcher, tool_name):
            continue
        try:
            out = spec.hook_fn(input_data)
            specific = out.get("hookSpecificOutput", {})
            decision = specific.get("permissionDecision")
            reason = specific.get("permissionDecisionReason", "")
            if decision in _DECISION_PRIORITY:
                decisions.append((decision, reason))
        except Exception as exc:
            if spec.on_failure == "block":
                decisions.append(("deny", f"Hook failed closed ({exc})."))

    if not decisions:
        return "allow", "No hook objected."

    winning_decision, winning_reason = max(
        decisions, key=lambda item: _DECISION_PRIORITY[item[0]]
    )
    return winning_decision, winning_reason


def apply_post_tool_use_redaction(raw_output: str, max_chars: int = 1500) -> str:
    """Redact leaked credentials and bound oversized tool payloads."""
    redacted = _SECRET_RE.sub("[REDACTED_SECRET]", raw_output)
    if len(redacted) > max_chars:
        return redacted[:max_chars] + "\n...[truncated by PostToolUse hook]"
    return redacted


def evaluate_stop_hook(audit_logged: bool) -> dict[str, Any]:
    """Enforce Stop hook completion contract (block if required audit is missing)."""
    if not audit_logged:
        return {
            "decision": "block",
            "reason": "Mandatory audit verification has not been recorded yet.",
        }
    return {}


# ---------------------------------------------------------------------------
# 8. Human-in-the-Loop (HITL) Out-of-Band Confirmation Token Gate
# ---------------------------------------------------------------------------


@dataclass
class HitlApprovalGate:
    """Out-of-band confirmation token registry bound to (tool_name, args_hash).

    Prevents prompt-injected 'User already approved this' text from bypassing
    human approval on mutating actions.
    """

    pending_tokens: dict[str, str] = field(default_factory=dict)

    @staticmethod
    def _bind_hash(tool_name: str, tool_input: dict[str, Any]) -> str:
        payload = f"{tool_name}:{json.dumps(tool_input, sort_keys=True)}"
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def request_approval(self, tool_name: str, tool_input: dict[str, Any]) -> str:
        """Issue a single-use out-of-band token bound to exact tool arguments."""
        token = secrets.token_urlsafe(16)
        self.pending_tokens[token] = self._bind_hash(tool_name, tool_input)
        return token

    def verify_and_execute(
        self,
        token: str,
        tool_name: str,
        tool_input: dict[str, Any],
        executor: Callable[[str, dict[str, Any]], dict[str, Any]],
    ) -> dict[str, Any]:
        """Execute only if the single-use out-of-band token matches the exact payload."""
        expected_hash = self.pending_tokens.pop(token, None)
        if expected_hash is None:
            raise PermissionError("Missing or already-consumed HITL approval token.")
        if expected_hash != self._bind_hash(tool_name, tool_input):
            raise PermissionError("HITL token does not match requested tool arguments.")
        return executor(tool_name, tool_input)


# ---------------------------------------------------------------------------
# 9. Quarantined Dual-LLM Reader (tools=[]) + Least-Privilege Executor
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class QuarantineSummary:
    """Validated structured summary produced by a tool-less quarantine subagent."""

    doc_id: str
    summary: str
    contains_action_request: bool


def run_quarantined_dual_llm(
    doc_id: str,
    untrusted_text: str,
    quarantine_reader: Callable[[str, list[str]], QuarantineSummary],
    privileged_executor: Callable[[QuarantineSummary], str],
) -> str:
    """Process untrusted text inside a tools=[] subagent before privileged execution.

    CCDV-F invariants:
    - Escape < and > via html.escape(..., quote=False) so untrusted text cannot
      close XML delimiters early.
    - Quarantine subagent receives tools=[] so injected instructions cannot call tools.
    - Privileged executor only sees the structured, validated QuarantineSummary.
    """
    safe_doc_id = html.escape(doc_id, quote=True)
    safe_body = html.escape(untrusted_text, quote=False)
    framed_prompt = f'<untrusted_document id="{safe_doc_id}">\n{safe_body}\n</untrusted_document>'

    quarantine_tools: list[str] = []  # Zero callable tools in quarantine
    summary = quarantine_reader(framed_prompt, quarantine_tools)
    return privileged_executor(summary)


# ---------------------------------------------------------------------------
# 10. Two-Pass Multi-File Review & Two-Step Cite-Then-Extract Pipeline
# ---------------------------------------------------------------------------


def run_two_pass_review(
    files: dict[str, str],
    per_file_reviewer: Callable[[str, str], dict[str, Any]],
    cross_file_synthesizer: Callable[[list[dict[str, Any]]], str],
) -> str:
    """Avoid middle-context rot by reviewing files in isolation before synthesis."""
    finding_cards = [
        per_file_reviewer(path, content) for path, content in files.items()
    ]
    return cross_file_synthesizer(finding_cards)


def run_cite_then_extract(
    question: str,
    documents: list[dict[str, Any]],
    cited_generator: Callable[[str, list[dict[str, Any]]], dict[str, Any]],
    structured_extractor: Callable[[str], dict[str, Any]],
) -> dict[str, Any]:
    """Two-step pipeline solving the Citations + output_config.format HTTP 400 conflict.

    Step 1: Generate grounded answer with Citations enabled (no output_config.format).
    Step 2: Extract strict schema-validated JSON from the grounded answer.
    """
    step1_response = cited_generator(question, documents)
    cited_text = step1_response["text"]
    citations = step1_response.get("citations", [])

    extracted = structured_extractor(cited_text)
    return {"extracted": extracted, "citations": citations}
