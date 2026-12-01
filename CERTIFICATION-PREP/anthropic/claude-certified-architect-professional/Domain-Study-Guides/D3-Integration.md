# Domain 3: Integration (`21%`)

**Exam Weight:** `21%` (~13 scored items of 60 scored / 70 total items — **highest-weighted domain**)  
**Blueprint Version:** `CCAR-P v1.1` (Effective December 7, 2026)  
**Verified Named Skills (8):**
1. **Least-Privilege Tool Configuration**
2. **Authentication and Authorization Posture**
3. **Relieving the Binding Performance Constraint**
4. **Instrumentation and Monitoring Gaps**
5. **Retrieval Architecture Selection**
6. **Connection Mechanism Selection**
7. **Progressive Discovery vs. Monolithic Context Loading**
8. **Production Reliability Controls**

**Canonical Core Modules:** [M03 Context Engineering](../../../../03-CONTEXT-ENGINEERING/README.md) · [M04 RAG and Knowledge Systems](../../../../04-RAG-AND-KNOWLEDGE-SYSTEMS/README.md) · [M05 Tools, API, and MCP](../../../../05-TOOLS-API-AND-MCP/README.md) · [M06 Agents and Orchestration](../../../../06-AGENTS-AND-ORCHESTRATION/README.md) · [M08 AI Security and Governance](../../../../08-AI-SECURITY-AND-GOVERNANCE/README.md) · [M09 Observability and SRE](../../../../09-OBSERVABILITY-AND-SRE/README.md) · [M10 Cost, Latency, and Scale](../../../../10-COST-LATENCY-AND-SCALE/README.md) · [M11 Advanced Agents and Durability](../../../../11-ADVANCED-AGENTS-AND-DURABILITY/README.md)

Domain 3 carries the **highest weight (`21%`)** on the `CCAR-P` exam. It tests whether you can connect Claude to enterprise tools, knowledge stores, and remote agents safely, observably, and reliably—without leaking credentials, blowing latency budgets, or triggering duplicate financial side effects under retry storms.

---

## 1. Exam Scope & Objective Coverage Map

| # | Official Named Skill (`CCAR-P v1.1`) | Guide Section | Scenarios | Diagnostics | Practice Questions |
|---|---|---|---|---|---|
| 3.1 | **Least-Privilege Tool Configuration** | [§4.1](#41-least-privilege-tool-configuration) | [Scenarios S7–S9](../Architecture-Scenarios/Scenarios.md) | — | [Q10](../Question-Bank/Questions.md) |
| 3.2 | **Authentication and Authorization Posture** | [§4.2](#42-authentication-and-authorization-posture) | [Scenarios S7–S9](../Architecture-Scenarios/Scenarios.md) | [Diag D4](../Decision-Tradeoffs/Diagnostics.md) | [Questions.md](../Question-Bank/Questions.md) |
| 3.3 | **Relieving the Binding Performance Constraint** | [§4.3](#43-relieving-the-binding-performance-constraint) | [Scenarios S7–S9](../Architecture-Scenarios/Scenarios.md) | — | [Questions.md](../Question-Bank/Questions.md) |
| 3.4 | **Instrumentation and Monitoring Gaps** | [§4.4](#44-instrumentation-and-monitoring-gaps) | [Scenarios S7–S9](../Architecture-Scenarios/Scenarios.md) | — | [Q11](../Question-Bank/Questions.md) |
| 3.5 | **Retrieval Architecture Selection** | [§4.5](#45-retrieval-architecture-selection) | [Scenarios S7–S9](../Architecture-Scenarios/Scenarios.md) | [cert_diagnostics.py](../cert_diagnostics.py) | [Questions.md](../Question-Bank/Questions.md) |
| 3.6 | **Connection Mechanism Selection** | [§4.6](#46-connection-mechanism-selection) | [Scenarios S7–S9](../Architecture-Scenarios/Scenarios.md) | — | [Q12–Q13](../Question-Bank/Questions.md) |
| 3.7 | **Progressive Discovery vs. Monolithic Context Loading** | [§4.7](#47-progressive-discovery-vs-monolithic-context-loading) | [Scenarios S7–S9](../Architecture-Scenarios/Scenarios.md) | [Diag D5](../Decision-Tradeoffs/Diagnostics.md) | [Questions.md](../Question-Bank/Questions.md) |
| 3.8 | **Production Reliability Controls** | [§4.8](#48-production-reliability-controls) | [Scenarios S7–S9](../Architecture-Scenarios/Scenarios.md) | [cert_diagnostics.py](../cert_diagnostics.py) | [Questions.md](../Question-Bank/Questions.md) |

---

## 2. Prerequisites

Before tackling Domain 3, make sure you understand:
- **HTTP, OAuth 2.1, and Idempotency Basics:** How transient `429`/`529` errors, gateway timeouts, and exponential-backoff retries interact with non-idempotent `POST` endpoints, and why token audience binding prevents token replay across services.
- **Information Retrieval Fundamentals:** The difference between lexical keyword matching such as Best Matching 25 (`BM25`), dense vector embeddings, hybrid fusion, and cross-encoder reranking.
- **Agent Tool Loops:** How Claude emits `tool_use` blocks, receives `tool_result` blocks, and why tool schemas consume input context tokens on every turn.

---

## 3. Core Mental Model

Every integration sits on three competing axes: **Capability & Context Cost**, **Trust & Authorization**, and **Latency & Reliability**. Expanding tool access naively hurts all three at once—more tools consume more input tokens, widen the privilege blast radius, and confuse tool selection.

```mermaid
---
config:
  fontFamily: "Arial, sans-serif"
  flowchart:
    htmlLabels: false
    padding: 16
---
flowchart TD
    Req["Integration Request"] --> Ret{"Need External\nKnowledge?"}
    Ret -- "Small Static Corpus\n<=60% Window" --> Full["Full-Corpus Context\n+ Prompt Cache"]
    Ret -- "Large Corpus or\nTight SLA" --> RAG["Pre-Built Hybrid RAG\n+ Contextual Retrieval"]
    Ret -- "Dynamic Multi-Hop" --> Ag["Agentic Search\nwith max_steps"]
    Full --> Conn{"Who Consumes\nthe Tools?"}
    RAG --> Conn
    Ag --> Conn
    Conn -- "Single Internal App" --> Direct["Direct API / CLI"]
    Conn -- "Shared Multi-Client\nTools" --> MCP["MCPServer (OAuth 2.1\n+ Progressive Disc.)"]
    Conn -- "Autonomous\nRemote Agent" --> A2A["Agent-to-Agent\n(A2A) Handoff"]
    Direct --> Rel["Enforce Least Privilege\n+ Idempotency + OTel"]
    MCP --> Rel
    A2A --> Rel
```

Notice how each decision narrows the surface area: choose the lightest retrieval that meets accuracy, the simplest connection mechanism that fits reuse and trust boundaries, and deterministic reliability controls (`idempotency_key`, `429`/`529` backoff, OpenTelemetry (`OTel`) correlation) around every external call.

---

## 4. Concepts & Technical Deep Dives

### 4.1 Least-Privilege Tool Configuration

**What it is & why it exists:** Every tool attached to an agent expands both its **token footprint** (tool JSON schemas consume input tokens on every turn) and its **blast radius** if Claude hallucinates arguments or falls victim to prompt injection.

**Core mechanisms & verified Anthropic behavior:**
- **Minimal Tool Footprint:** Remove unused tools; aim for **4–5 focused tools** per specialist subagent rather than 40 general tools.
- **Read/Write Separation & Parameterized Endpoints:** Split broad read/write tools into separate read-only vs. scoped-write tools, and replace raw Structured Query Language (`SQL`) or shell execution tools with parameterized domain endpoints (such as `get_invoice(invoice_id)`).
- **Strict Schema Validation:** Set `strict: true` (`additionalProperties: false`) on tool definitions so Claude cannot invent extra parameters.
- **Structured Error Contracts:** Return `isError: true` with an explicit error category and `isRetryable` flag when a tool fails—**while treating `0` matching records as a valid empty result (`isError: false, count: 0`)**, not an error.
- **Extended Thinking + `tool_choice` Constraint:** When extended or adaptive thinking is active, `tool_choice` **must** be `"auto"` or `"none"`. Passing `"any"` or forcing a specific tool returns **HTTP `400`**.

---

### 4.2 Authentication and Authorization Posture

**What it is & why it exists:** An agent is a *confused deputy* waiting to happen if it holds static admin credentials and processes untrusted user or retrieved text. Authentication verifies *who* is calling; authorization enforces *what that specific caller is allowed to touch*.

**Required enterprise controls:**
- **Zero Credentials in Context:** Never embed static API keys, passwords, or bearer tokens inside system prompts, tool descriptions, or `MCP` resources.
- **OAuth 2.1 + Audience Binding:** Use short-lived OAuth 2.1 tokens with explicit resource/audience binding per Request for Comments (`RFC`) `8707` (and `RFC 9207` issuer identification) so a token minted for Tool Server A cannot be replayed against Tool Server B.
- **Per-Caller Authorization Inside the Tool Server:** Enforce Role-Based or Attribute-Based Access Control (`RBAC`/`ABAC`) inside the downstream tool server for the *end caller's identity*, never trusting the LLM to filter unauthorized records after fetching them.
- **HTTP Transport Hardening:** On Streamable HTTP `MCP` servers, validate the `Origin` header to block cross-site request forgery and bind local development servers to `127.0.0.1`.

---

### 4.3 Relieving the Binding Performance Constraint

**What it is & why it exists:** In production, an integration usually hits one dominant bottleneck—either **latency** (missing a Service Level Agreement (`SLA`) target) or **accuracy** (missing groundedness/recall targets). Guessing optimizations blindly often degrades the wrong metric.

**How to relieve the binding constraint at lowest cost to the other:**
- **If Latency is Binding:**
  1. Enable **prompt caching** on static tool schemas and system instructions (reduces Time-To-First-Token (`TTFT`) and relieves cache-aware `ITPM` limits).
  2. **Parallelize** independent tool calls in a single turn rather than chaining sequential turns.
  3. Reduce Retrieval-Augmented Generation (`RAG`) `top_k` depth or switch the routing/classification node to `claude-haiku-5-5`.
- **If Accuracy is Binding:**
  1. Upgrade retrieval quality first with **Contextual Retrieval** + hybrid `BM25`/dense search + cross-encoder reranking.
  2. Split monolithic prompts into focused specialist subagents with `strict: true` tool schemas.
  3. Increase adaptive thinking `effort` (`medium` -> `high`) or upgrade the reasoning node to `claude-sonnet-5-5` / `claude-opus-5-5`.

---

### 4.4 Instrumentation and Monitoring Gaps

**What it is & why it exists:** Scaled agentic systems fail silently when logs record only final HTTP `200` responses. Without distributed tracing across orchestrators, subagents, and external tools, teams cannot tell whether a failure came from a slow retriever, a dropped `MCP` call, or a cache miss.

**What every production trace must capture:**
- **Correlated OpenTelemetry (`OTel`) Spans:** Propagate trace context (`trace_id` / `span_id`) from the top-level user request through the orchestrator, every subagent turn, and every downstream tool/database call.
- **LLM-Specific Telemetry:** Log `request-id` headers, model version, `stop_reason`, input/output tokens, `cache_creation_input_tokens`, `cache_read_input_tokens`, and `p95`/`p99` tool latency.
- **SDK Double-Instrumentation Trap:** Note that `anthropic>=2.0` (`2.14.0`) ships **built-in OTel tracing** by default. If you also attach `opentelemetry-instrumentation-genai-anthropic` without disabling one of them, you will emit duplicate spans and skew latency/cost dashboards.

---

### 4.5 Retrieval Architecture Selection

**What it is & why it exists:** Choosing the wrong retrieval pattern is a high-frequency `CCAR-P` exam trap. Match the retrieval architecture to **corpus size**, **update velocity**, and **latency SLA**:

| Architecture | Best When | Avoid When | Key Configuration Detail |
|---|---|---|---|
| **Full-Corpus Context** | Corpus fits in `<= 60%` of context window and updates infrequently | Corpus is `> 500k` tokens or changes minute-by-minute | Place corpus before cache breakpoint for up to ~90% input cost savings |
| **Pre-Built RAG Pipeline** | Large corpus (`>= 1M` tokens) or tight latency SLA (`<= 2.5 s`) | Rapidly mutating live operational state with no indexing pipeline | Use **Contextual Retrieval** (contextualized chunks + hybrid `BM25`/dense + reranker + abstention fallback) |
| **Agentic Search with Tools** | Dynamic data, multi-hop code/repo exploration, relaxed latency SLA | Strict sub-2s real-time SLA or high Queries Per Second (`QPS`) where multi-turn loops blow cost | Cap search turns (`max_steps`) and return explicit partial-evidence status |

**Why Contextual Retrieval matters:** Standard chunking strips document-level context (for example, a chunk saying `"Revenue grew 3%"` without stating which company or fiscal quarter). Prepending a short, LLM-generated contextual summary to each chunk before embedding and `BM25` indexing reduces retrieval failures by **49%** (and **67%** when paired with reranking), while prompt caching makes indexing economical.

---

### 4.6 Connection Mechanism Selection

**What it is & why it exists:** You have three primary ways to wire Claude to external capabilities. Picking the wrong one creates either unnecessary infrastructure overhead or brittle coupling:

| Connection Mechanism | Best When | Avoid When | Key Technical Detail |
|---|---|---|---|
| **Model Context Protocol (`MCP`)** | Standardizing reusable tools/resources across multiple teams, clients, or agents | Simple single-app internal helper where protocol servers add needless ops | In Python `mcp>=2.0.0` (`2.3.0`), use `MCPServer` (`from mcp.server import MCPServer`) and `streamable_http_client` |
| **Direct API / Command Line Interface (`CLI`)** | Single-application internal integration needing minimal latency and simplest operations | Shared enterprise capabilities requiring standardized auth and discovery across teams | Lowest network hop overhead; keep parameterized endpoints and strict schemas |
| **Agent-to-Agent (`A2A`) Handoff** | Delegating to an autonomous remote agent with its own state, lifecycle, and trust boundary | Simple stateless CRUD tool calls | Uses `AgentCard` discovery (`A2A v1.0`) and JSON-RPC / Server-Sent Events (`SSE`) |

---

### 4.7 Progressive Discovery vs. Monolithic Context Loading

**What it is & why it exists:** Loading 60+ tool schemas or 100KB of domain playbooks into every turn wastes thousands of input tokens and degrades Claude's tool-selection accuracy.

**Mechanism:**
- **Progressive Discovery:** Load only lightweight tool names/descriptions or Skill metadata upfront, and fetch full tool schemas (`tool_search` via `tool_search_tool_regex_20251119` or `tool_search_tool_bm25_20251119`) or full Skill instructions (`SKILL.md`) **on demand** only when needed.
- **When NOT to use Progressive Discovery:** If an agent uses only 3–5 small tools on 100% of requests under a strict sub-second `SLA`, loading those 3–5 tools once behind a prompt cache breakpoint is faster and avoids an extra discovery round-trip.

---

### 4.8 Production Reliability Controls

**What it is & why it exists:** External tools and APIs experience `429` rate-limit bursts, `529` overload errors, and mid-stream gateway timeouts. Without proper reliability controls, retries either amplify outages or cause **duplicate side effects**.

```mermaid
---
config:
  fontFamily: "Arial, sans-serif"
---
sequenceDiagram
    participant C as "Agent Client<br/>Wrapper"
    participant T as "Payments Tool<br/>(Idempotent)"
    C->>T: "POST /pay<br/>(idempotency_key=req-001)"
    T-->>C: "Timeout before response<br/>(payment executed)"
    C->>T: "Retry POST /pay<br/>(idempotency_key=req-001)"
    T-->>C: "200 OK (cached receipt,<br/>0 extra charges)"
```

**Core reliability controls:**
- **Idempotency Keys:** Required on **every** side-effecting tool behind retry logic (see [`IdempotentToolExecutor`](../cert_diagnostics.py)). Note that Anthropic's `/v1/messages` endpoint does **not** use an `Idempotency-Key` header, so idempotency for tool side effects must be enforced in your tool wrapper and downstream tool server.
- **Exponential Backoff with Full Jitter + Retry Budgets:** Respect `Retry-After` headers on `429`/`529` responses, add randomized jitter to prevent thundering herds, and cap total retries (`max_retries=2` default in `anthropic` SDK) so failing calls do not cascade.
- **Rate-Limit Diagnostics:** Distinguish a **spend-cap `429`** (`enforced_spend_limit_reached`, which retries cannot fix) from a **quota `429`** (`ITPM`/`OTPM`/Requests Per Minute (`RPM`)).
- **Fallback Routing:** When a primary surface or model tier experiences sustained `529` overload, degrade gracefully to a secondary region or fallback tier while preserving schema contracts.

---

## 5. Progressive Worked Examples (Python 3.12+)

### Example 1: Minimal Idempotent Side-Effecting Tool Guard

Using [`IdempotentToolExecutor`](../cert_diagnostics.py), this example shows why a gateway timeout followed by a retry executes the payment **exactly once**.

```python
from cert_diagnostics import IdempotentToolExecutor

charges: list[str] = []


def charge_card(order_id: str) -> dict[str, str]:
    charges.append(order_id)
    return {"status": "charged", "order_id": order_id}


executor = IdempotentToolExecutor()
first = executor.execute("req-001", lambda: charge_card("ORD-42"))
retry = executor.execute("req-001", lambda: charge_card("ORD-42"))

print("First:", first, "| Retry:", retry, "| Total charges:", len(charges))
# Output: Total charges: 1
```

**Why this works:** Even if the network drops the HTTP response after `charge_card` runs, the retry carries the same `idempotency_key` (`"req-001"`), returning the cached receipt with zero duplicate charges.

### Example 2: Production `MCPServer` (`mcp>=2.3.0`) with OAuth 2.1 Audience & Caller Authz

In Python `mcp>=2.0.0` (`2.3.0`), `FastMCP` was renamed to `MCPServer` (`from mcp.server import MCPServer`). This example demonstrates least-privilege read/write separation, `RFC 8707` audience validation, and per-caller authorization *inside* the tool handler.

```python
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class CallerClaims:
    """Validated OAuth 2.1 JWT claims for the end user."""

    subject: str
    audience: str
    scopes: frozenset[str]


EXPECTED_AUDIENCE = "https://mcp.internal.example.com/finance"


def verify_oauth_claims(claims: CallerClaims, required_scope: str) -> None:
    """Enforce RFC 8707 audience binding and per-caller scope inside the tool server."""
    if claims.audience != EXPECTED_AUDIENCE:
        raise PermissionError(f"Invalid token audience: {claims.audience}")
    if required_scope not in claims.scopes:
        raise PermissionError(f"Caller {claims.subject} lacks scope '{required_scope}'")


# Conceptual mcp>=2.3.0 MCPServer registration pattern:
# from mcp.server import MCPServer
# mcp = MCPServer("finance-readonly")
def get_expense_report(report_id: str, claims: CallerClaims) -> dict[str, Any]:
    """Read-only parameterized tool returning structured empty-set semantics."""
    verify_oauth_claims(claims, required_scope="expenses:read")
    fake_db: dict[str, dict[str, Any]] = {
        "EXP-100": {"id": "EXP-100", "owner": "alice", "amount_usd": 145.00}
    }
    record = fake_db.get(report_id)
    if record is None:
        # 0 matching records is a valid empty result, NOT isError=True.
        return {"isError": False, "count": 0, "records": []}
    if record["owner"] != claims.subject and "expenses:admin" not in claims.scopes:
        raise PermissionError("Caller is not authorized to view another user's report.")
    return {"isError": False, "count": 1, "records": [record]}


if __name__ == "__main__":
    alice = CallerClaims(
        subject="alice",
        audience=EXPECTED_AUDIENCE,
        scopes=frozenset({"expenses:read"}),
    )
    print(get_expense_report("EXP-100", alice))
    print(get_expense_report("EXP-999", alice))
```

**Edge cases:** Notice two critical exam behaviors demonstrated here: (1) an unknown `report_id` returns `isError: False, count: 0` instead of raising a tool error, and (2) `verify_oauth_claims` checks both `audience` (`RFC 8707`) and record ownership inside the server, blocking confused-deputy privilege escalation.

### Example 3: Progressive Discovery & Retrieval Router

This helper models when to choose **Full-Corpus Context**, **Pre-Built Hybrid `RAG`**, or **Agentic Search**, and when to switch from monolithic tool loading to **Progressive Discovery**.

```python
from __future__ import annotations

from cert_diagnostics import RetrievalProfile, select_retrieval_architecture


def recommend_integration_loading(
    tool_count: int,
    profile: RetrievalProfile,
) -> dict[str, str]:
    """Select retrieval architecture and tool-discovery strategy."""
    plan = select_retrieval_architecture(profile)
    discovery = (
        "progressive_discovery (tool_search / on-demand Skills)"
        if tool_count > 10
        else "upfront_cached_tools (<=5-10 focused tools)"
    )
    return {
        "retrieval": plan.architecture,
        "contextual_retrieval": str(plan.use_contextual_retrieval),
        "tool_loading": discovery,
    }


if __name__ == "__main__":
    print(
        recommend_integration_loading(
            tool_count=45,
            profile=RetrievalProfile(
                corpus_tokens=2_500_000,
                context_window_tokens=200_000,
                latency_ceiling_ms=2_000,
                frequent_updates=True,
            ),
        )
    )
```

---

## 6. Decision Frameworks & Constraint-Flip Scenarios

| Baseline Scenario | Flipped Constraint | Architectural Shift Required | Why the Naive Option Fails |
|---|---|---|---|
| **Flip 1: `40K`-token static compliance manual (`<=60%` window)** | Corpus grows to `5M` technical documents with a `2.0 s` `SLA` | Flip from **Full-Corpus Context + Prompt Caching** to **Pre-Built Hybrid `RAG` + Contextual Retrieval + Reranker + abstention** | `5M` tokens cannot fit in context; agentic multi-turn search violates the `2.0 s` `SLA` |
| **Flip 2: Single-app internal `CLI` wrapper for Jira** | Three other engineering teams and Claude Code want to share the integration | Flip from Direct `CLI` to a shared **`MCPServer`** over Streamable HTTP with OAuth 2.1 (`RFC 8707`) and `Origin` validation | Copy-pasting direct `CLI` wrappers fragments auth and schema maintenance |
| **Flip 3: 5-tool specialist subagent** | Integration expands to 60 enterprise tools across CRM, ERP, and ticketing | Switch from monolithic upfront tool loading to **Progressive Discovery** (`tool_search`) and split into focused specialists | Loading 60 schemas upfront wastes thousands of input tokens per turn and degrades tool selection |
| **Flip 4: Agentic search over live Git repos (`15 s` latency OK)** | Workload becomes a customer-facing `50 QPS` endpoint with `1.8 s` `p95` `SLA` | Replace multi-turn agentic search with a **Pre-Built Hybrid `RAG` index** refreshed via webhook/CDC | Multi-turn agentic loops at `50 QPS` blow both the `1.8 s` `SLA` and token budget |

---

## 7. Failure Modes & Troubleshooting

| Symptom | Likely causes | Evidence to inspect | Correct diagnosis | Recommended fix | Exam trap |
|---|---|---|---|---|---|
| **Duplicate expense payouts during a `429` surge** | Client timed out after downstream execution and retried without an idempotency key | Gateway timeout logs + tool server `POST` logs | Non-idempotent side-effecting tool behind retry logic | Add a deterministic **idempotency key** on every side-effecting tool (`IdempotentToolExecutor`) | Doubling the HTTP timeout from `30 s` to `120 s` (still duplicates on `429` or dropped socket) |
| **HTTP `400` on `tool_choice={"type": "any"}`** | Extended / adaptive thinking is enabled on the same request | Request payload (`thinking` + `tool_choice`) | Anthropic prohibits forced tool calls (`"any"` or named tool) when thinking is enabled | Use `tool_choice: {"type": "auto"}` or `"none"`, or disable thinking on that deterministic step | Changing the tool schema when the conflict is `thinking` + `tool_choice` |
| **`429` persists even after exponential backoff and traffic drop** | Account hit a hard spend cap (`enforced_spend_limit_reached`) rather than `RPM`/`ITPM` quota | Error `type`/message and `retry-after` headers | Spend-cap exhaustion | Alert billing/ops to raise or reset spend limit; do not retry indefinitely | Adding more jitter or increasing `max_retries` |
| **Duplicate LLM spans in Datadog / Honeycomb** | Both `anthropic>=2.0` native `OTel` and `opentelemetry-instrumentation-genai-anthropic` are active | Trace span names and library initialization config | Double-instrumentation | Use one instrumentation source consistently | Attributing duplicate spans to retry loops |

---

## 8. What Candidates Commonly Confuse

| Concept A | Concept B | Difference | How to identify in a scenario | Memory aid |
|---|---|---|---|---|
| **Full-Corpus Context** | **Pre-Built `RAG`** | Full-corpus puts the whole static doc in cached context (`<=60%` window); `RAG` indexes large/changing corpora | Look for "`40K` static manual" (Full-Corpus) vs "`5M` docs, `2s` `SLA`" (`RAG`) | "Fits & static = Full-Corpus; Huge or fast = `RAG`" |
| **`MCP`** | **`A2A` Handoff** | `MCP` connects Claude to **tools/resources**; `A2A` delegates to an **autonomous remote agent** with its own state | Look for "shared enterprise tool server" (`MCP`) vs "independent remote agent lifecycle" (`A2A`) | "`MCP` = Tools; `A2A` = Peers" |
| **Empty Search Result** | **Tool Execution Error** | `0` matching records is valid (`isError: false, count: 0`); only infra/validation failures set `isError: true` | Look for "customer has no open orders" vs "database connection refused" | "Empty set is `isError: false`" |
| **Idempotency Key** | **Longer HTTP Timeout** | Idempotency deduplicates retries safely; longer timeouts only delay failure detection | Look for "duplicate charges after retry" | "Timeouts wait; Idempotency deduplicates" |

---

## 9. Active Recall, Flashcards & Teach-Back Prompts

1. **Flashcard 1:** A `40K`-token regulatory handbook updates once a quarter. Why is **Full-Corpus Context + Prompt Caching** usually superior to building a vector + `BM25` `RAG` pipeline?
2. **Flashcard 2:** What `tool_choice` values are allowed when extended/adaptive thinking is enabled?
3. **Flashcard 3:** In `mcp>=2.3.0`, what replaced `FastMCP` and `streamablehttp_client`, and which `RFC` governs OAuth 2.1 audience binding?
4. **Teach-Back Prompt:** Explain to a payments engineer why increasing the HTTP client timeout from `30 s` to `120 s` will **not** eliminate duplicate payouts during a `429` rate-limit surge, and what control actually solves it.

### Active Recall Answer Key
1. At `40K` tokens, the entire handbook fits comfortably in `<= 60%` of the context window, avoids chunking errors across cross-references, and achieves up to `~90%` input cost savings via prompt caching with zero indexing infrastructure.
2. Only **`"auto"`** and **`"none"`** (`"any"` or forcing a specific tool returns HTTP `400`).
3. **`MCPServer`** (`from mcp.server import MCPServer`) replaced `FastMCP`, and **`streamable_http_client`** replaced `streamablehttp_client`. **`RFC 8707`** governs OAuth 2.1 resource/audience binding.
4. A longer timeout does not prevent a client from retrying after a `429`, a gateway drop, or a `121 s` stall that still executed server-side. Only an **idempotency key** persisted by the downstream payments endpoint guarantees that retried requests return the original receipt without executing a second payout.

---

## 10. Mastery Checklist & Remediation

- [ ] **Skill 3.1:** I can scope tools to 4–5 focused endpoints, enforce `strict: true`, separate read/write, and handle `0` results as `isError: false` ([§4.1](#41-least-privilege-tool-configuration)).
- [ ] **Skill 3.2:** I can spot credentials in prompts and enforce OAuth 2.1 (`RFC 8707`), `Origin` checks, and server-side caller authorization ([§4.2](#42-authentication-and-authorization-posture), [§5 Example 2](#example-2-production-mcpserver-mcp230-with-oauth-21-audience--caller-authz)).
- [ ] **Skill 3.3:** I can identify whether latency or accuracy is binding and relieve it at minimum cost to the other ([§4.3](#43-relieving-the-binding-performance-constraint)).
- [ ] **Skill 3.4:** I can spot missing `OTel` trace correlation, cache-hit telemetry, and double-instrumentation ([§4.4](#44-instrumentation-and-monitoring-gaps)).
- [ ] **Skill 3.5:** I can select among Full-Corpus Context, Pre-Built Hybrid `RAG` (+ Contextual Retrieval), and Agentic Search ([§4.5](#45-retrieval-architecture-selection)).
- [ ] **Skill 3.6:** I can choose between `MCP`, Direct API/`CLI`, and `A2A` handoff ([§4.6](#46-connection-mechanism-selection)).
- [ ] **Skill 3.7:** I know when Progressive Discovery (`tool_search` / on-demand Skills) beats monolithic upfront loading ([§4.7](#47-progressive-discovery-vs-monolithic-context-loading)).
- [ ] **Skill 3.8:** I can specify idempotency keys, jittered backoff, spend-cap `429` detection, and fallback routing ([§4.8](#48-production-reliability-controls), [§5 Example 1](#example-1-minimal-idempotent-side-effecting-tool-guard)).

---

## 11. Sources & Version Notes

*Verified against official documentation as of `2026-12-01`.*

- **Official requirement (`CCAR-P v1.1`):** [CCAR-P Exam Blueprint](../Exam-Blueprint.md) — Domain 3 weight (`21%`) and all 8 named skills effective December 7, 2026.
- **Officially documented behavior:** [Model Context Protocol Spec (`2026-07-28`)](https://modelcontextprotocol.io/specification/2026-07-28) & [MCP Python SDK (`v2.3.0`)](https://pypi.org/project/mcp/) — `MCPServer`, `streamable_http_client`, OAuth 2.1 + `RFC 8707`, and `Origin` validation (`SRC-046`, `SRC-047`).
- **Officially documented behavior:** [Contextual Retrieval](https://www.anthropic.com/news/contextual-retrieval) & [Tool Search / Engineering Agents](https://www.anthropic.com/engineering/building-effective-agents) — `tool_search`, 49%/67% retrieval failure reduction, and `tool_choice` rules with thinking (`SRC-014`, `SRC-017`).
- **Officially documented behavior:** [Anthropic Rate Limits & Errors](https://platform.claude.com/docs/en/api/rate-limits) & [OTel GenAI Conventions](https://github.com/open-telemetry/semantic-conventions-genai/tree/main/docs/gen-ai) — `429` spend-cap vs quota, `529` overload, and native SDK `OTel` tracing (`SRC-005`, `SRC-020`, `SRC-058`, `SRC-069`).
