# Domain 6: Prompt and Context Engineering (`15%`)

**Blueprint Target:** ~9 of 60 scored items · **Named Skills (`v1.1`):** `Context Management for Long-Running Sessions`, `Prompt Revision`, `Structured Output and Defensive Parsing`, `Grounding and Source Citation` · **Core Modules:** [M02](../../../../02-PROMPT-ENGINEERING/README.md), [M03](../../../../03-CONTEXT-ENGINEERING/README.md), [M04](../../../../04-RAG-AND-KNOWLEDGE-SYSTEMS/README.md), [M06](../../../../06-AGENTS-AND-ORCHESTRATION/README.md)

---

## 1. Why This Domain Matters

Even with a `1M`-token context window, stuffing stale tool outputs and ungrounded instructions into every turn causes **context rot**—slower responses, higher cost, and missed rules. Domain 6 is the third-largest exam domain (`15%`) and tests how you diagnose bloat vs drift, revise failing prompts systematically, enforce strict structured outputs, and ground answers in supplied sources.

---

## 2. Context Management for Long-Running Sessions

First diagnose *which* context failure you have before picking a fix:
- **Context Bloat:** Token count balloons because old tool outputs (50-KB file reads, raw SQL dumps, stack traces) remain in history, driving up cost and latency.
- **Context Drift (Context Rot):** The conversation accumulates contradictory debugging assumptions, failed attempts, or off-topic tangents, causing Claude to forget the original goal.

```mermaid
flowchart TD
    BLOAT["Context Bloat or Drift Detected"] --> Q1{"Are old tool outputs dominating tokens?"}
    Q1 -->|Yes| PRUNE["Tool-Output Pruning (clear_tool_uses_20250919)"]
    Q1 -->|No| Q2{"Is noisy exploration polluting main goal?"}
    Q2 -->|Yes| SUB["Subagent Isolation (Separate Context Window)"]
    Q2 -->|No| Q3{"Is the task switching to an unrelated topic?"}
    Q3 -->|Yes| FRESH["Start a Fresh Session"]
    Q3 -->|No| COMP["Compaction (compact-2026-01-12 or compact-2026-09-04)"]
```

| Technique | When to Use | Critical API / Operational Constraint |
|---|---|---|
| **Tool-Output Pruning** (`clear_tool_uses_20250919`) | Raw search/file tool outputs dominate token volume | Keeps recent turns intact while clearing stale tool payloads |
| **Threshold Compaction** (`compact-2026-01-12`) | Long sessions that need automatic summarization at a token threshold | **Incompatible with `context-management-2025-06-27` / `clear_tool_uses_20250919` in the same request** |
| **On-Demand Compaction** (`compact-2026-09-04`) | You want explicit control over *when* compaction runs, or need to pair with tool-output pruning | Avoids the threshold-compaction API conflict |
| **Subagent Isolation** | Multi-file search or web research would pollute the orchestrator's context | Subagent runs in its own context window and returns only a concise summary |
| **Fresh Session** | User switches goals, debugging assumptions conflict, or a major milestone finishes | Eliminates irreconcilable drift cleanly |

---

## 3. Prompt Revision Workflow

When an evaluation fails, follow a disciplined **Prompt Revision** loop instead of adding ad-hoc "DO NOT FAIL" capital letters:

1. **Diagnose Instruction Clarity:** Replace vague adjectives ("be concise and accurate") with concrete decision criteria and edge-case rules.
2. **Fix `system`-vs-`user` Placement:** Put durable role boundaries, formatting rules, and safety constraints in `system`; place per-request inputs and retrieved documents in `user` wrapped in clear XML tags (`<instructions>`, `<document id="...">`).
3. **Calibrate Examples (Zero -> Single -> Multi-Shot):** Use zero-shot for clear tasks; add **1–3 targeted few-shot examples** when classification boundaries or edge-case formatting drift.
4. **Tighten Output Constraints & Sanitize Inputs:** Escape or isolate untrusted user strings so they cannot mimic XML delimiters, and specify exact allowed enum values or abstention strings.
5. **Regression-Lock the Fix:** Add the failing input to your golden eval suite *before* shipping so future prompt edits cannot reintroduce the bug.

---

## 4. Structured Output and Defensive Parsing

Use **`output_config={"format": ...}`** on `.create()` (Generally Available) or **`output_format=PydanticModel`** on `.parse()` / `.stream()` (`anthropic>=2.14.0`) for schema-guaranteed JSON.

- **Never Use Assistant Prefill on `4.6+` / `5.x`:** Pre-filling an assistant message (`{"role": "assistant", "content": "{"}`) returns **HTTP `400`** on Claude `4.6+` and `5.x`. Use `output_config={"format": ...}` instead.
- **Citations API Incompatibility:** `output_config.format` is **incompatible with the Citations API** in the same request. If you need both strict JSON fields and verified citations, run a two-step pipeline (generate cited answer first, extract structured JSON second) or validate cited passages in code.
- **Defensive Free-Text Parsing:** Whenever you parse free-text or fallback responses, strip markdown fences and validate with `json.loads` + Pydantic so unexpected text raises a controlled error instead of crashing downstream services.

```python
import json
from pydantic import BaseModel, ValidationError


class ClaimDecision(BaseModel):
    claim_id: str
    status: str  # "found" | "not_found"
    cited_clause: str | None = None


def parse_defensively(raw_text: str) -> ClaimDecision:
    """Validate model JSON output defensively without trusting raw strings."""
    cleaned = raw_text.strip().removeprefix("```json").removesuffix("```").strip()
    try:
        return ClaimDecision.model_validate(json.loads(cleaned))
    except (json.JSONDecodeError, ValidationError) as exc:
        raise ValueError(f"Malformed structured output: {exc}") from exc
```

---

## 5. Grounding and Source Citation

To prevent hallucinations on enterprise knowledge tasks, instruct Claude to answer **strictly from supplied `<document>` blocks**, cite exact document IDs or page numbers, and return an explicit **`"not found"`** abstention when evidence is missing.

| Grounding Architecture | Best When | Avoid When |
|---|---|---|
| **Full-Corpus Cached Context** | Corpus is small/medium, stable, fits context budget, and requires holistic cross-document reasoning | Corpus exceeds context limits or updates every few minutes |
| **Hybrid RAG (`BM25` + Vector + Rerank)** | Corpus is large (`>100K`–`100M` tokens), changes frequently, or per-query cost/latency must stay low | A small static handbook fits comfortably in a cached `System` prefix |

---

## 6. Exam Distractor Traps & Constraint-Flip Twisters

### Common Distractor Traps

1. **[Tempting Distractor]:** "Enable `compact-2026-01-12` alongside `clear_tool_uses_20250919` (`context-management-2025-06-27`) in the same API call for maximum context savings."
   -> **[Why It Fails]:** Threshold-based compaction (`compact-2026-01-12`) is **API-incompatible** with `context-management-2025-06-27` in the same request.
   -> **[Winning Answer]:** Use `compact-2026-09-04` (on-demand compaction) or separate the passes cleanly.
2. **[Tempting Distractor]:** "Prefill the assistant turn with `'{'` on `claude-sonnet-5-5` to force valid JSON."
   -> **[Why It Fails]:** Assistant prefill returns **HTTP `400`** on Claude `4.6+` and `5.x`.
   -> **[Winning Answer]:** Use `output_config={"format": ...}` on `.create()` or `output_format=PydanticModel` on `.parse()`.
3. **[Tempting Distractor]:** "Turn on both `output_config.format` and the Citations API in one request to get cited JSON."
   -> **[Why It Fails]:** `output_config.format` and Citations cannot be combined in a single request.
   -> **[Winning Answer]:** Use a two-step pipeline (cite first, extract structured JSON second) or validate cited passages in code.
4. **[Tempting Distractor]:** "Switch from a `200K` to a `1M` context window to fix an agent that keeps forgetting its original instructions."
   -> **[Why It Fails]:** Larger windows do not cure **context drift**—contradictory turns and noisy tool logs still dilute attention.
   -> **[Winning Answer]:** Isolate exploration in subagents, prune stale tool outputs, or start a fresh session.
5. **[Tempting Distractor]:** "Build a full vector + `BM25` RAG pipeline for a static 30-page (`25K`-token) compliance manual."
   -> **[Why It Fails]:** Retrieval chunking risks missing cross-section clauses when the entire manual fits easily in a cached prefix.
   -> **[Winning Answer]:** Supply the full `25K`-token manual in cached context and enforce `"not found"` abstention.

### What If the Constraint Flips?

- **Flip 1 (Corpus Freshness):** If that 30-page compliance manual becomes a live 50,000-ticket support database updated every minute, full-corpus caching breaks on size and staleness—switch to **Hybrid RAG (`BM25` + vector + rerank)**.
- **Flip 2 (Free-Text Fallback):** If a legacy upstream model or tool wrapper cannot use `output_config.format`, do **not** trust raw `json.loads`—strip fences and validate every field through Pydantic defensive parsing.
- **Flip 3 (Prompt Regression):** If adding a new few-shot example fixes an edge case but breaks 3 existing cases, **regression-lock** all cases in a golden eval set before iterating further.

---

## 7. Readiness Checklist

- [ ] I can distinguish context bloat from context drift and choose among tool pruning, compaction (`2026-01-12` vs `2026-09-04`), subagent isolation, and fresh sessions.
- [ ] I know `compact-2026-01-12` cannot be combined with `clear_tool_uses_20250919`, and `output_config.format` cannot be combined with Citations.
- [ ] I never use assistant prefill on `4.6+` / `5.x` (`400` error) and always wrap free-text parsing in defensive validation.
- [ ] I enforce `"not found"` abstention and pick full-corpus cached context vs Hybrid RAG using corpus size, cost, and freshness.
