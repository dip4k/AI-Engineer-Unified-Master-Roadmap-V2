# Domain 3: Integration (`21%`)

Domain 3 carries the **highest weight (`21%`)** on the `CCAR-P` exam. It tests how you connect Claude to enterprise tools, data stores, and other agents safely, reliably, and within latency and cost budgets.

---

## 1. Least-Privilege Tool Configuration & Auth Posture

Every tool attached to an agent expands both its **token footprint** (tool schemas consume input tokens) and its **blast radius**:
- **Least-Privilege Scoping:** Remove unused tools, split broad read/write tools into separate read-only vs. scoped-write tools, and replace raw SQL/shell tools with parameterized domain endpoints.
- **Authentication & Authorization Posture:** Never pass static admin API keys or user credentials inside prompts or tool descriptions. Use short-lived OAuth 2.1 tokens with audience binding (`RFC 8707`), per-caller authorization enforcement *inside* the tool server, and `Origin` header validation on HTTP transports.

---

## 2. Retrieval Architecture Selection

Choosing the wrong retrieval pattern is a classic exam trap. Match the architecture to corpus size, update velocity, and latency SLA:

| Architecture | Best When | Avoid When | Key Configuration Detail |
|---|---|---|---|
| **Full-Corpus Context** | Corpus fits in `<= 60%` of context window and updates infrequently | Corpus is `> 500k` tokens or changes minute-by-minute | Place corpus before cache breakpoint for up to ~90% input cost savings |
| **Pre-Built RAG Pipeline** | Large corpus (`>= 1M` tokens) or tight latency SLA (`<= 2.5 s`) | Rapidly mutating live operational state with no indexing pipeline | Use **Contextual Retrieval** (contextualized chunks + hybrid BM25/dense + reranker + abstention fallback) |
| **Agentic Search with Tools** | Dynamic data, multi-hop code/repo exploration, relaxed latency SLA | Strict sub-2s real-time SLA or high QPS where multi-turn loops blow cost | Cap search turns (`max_steps`) and return explicit partial-evidence status |

---

## 3. Connection Mechanism & Progressive Discovery

- **Model Context Protocol (`MCP`):** Standardize reusable tool/resource integrations across teams and clients. In Python `mcp>=2.0.0` (`2.3.0`), use `MCPServer` (`from mcp.server import MCPServer`) and `streamable_http_client`.
- **Direct API / CLI:** Lowest latency and simplest ops for a single-application internal integration where cross-client reuse is unnecessary.
- **Agent-to-Agent (`A2A`) Handoff:** Best when delegating to an autonomous remote agent with its own state, lifecycle, and trust boundary.

Use **Progressive Discovery** (loading lightweight tool/Skill metadata first and fetching full schemas or docs on demand) instead of monolithic upfront loading whenever an agent has dozens of tools or large reference playbooks.

---

## 4. Production Reliability Controls & Binding Constraints

When a production trace shows **duplicate side effects** (such as double expense reimbursements during a `429` rate-limit surge), identify the exact mechanism: a client timeout occurred *after* the downstream tool executed, and exponential-backoff retries replayed the request.

```mermaid
sequenceDiagram
    participant C as "Agent Client Wrapper"
    participant T as "Payments Tool (Idempotent)"
    C->>T: "POST /pay (idempotency_key=req-001)"
    T-->>C: "Timeout before response reaches client (payment executed)"
    C->>T: "Retry POST /pay (idempotency_key=req-001)"
    T-->>C: "200 OK (deduplicated cached receipt, 0 extra charges)"
```

- **Idempotency Keys:** Required for every side-effecting tool behind retry logic (see [`IdempotentToolExecutor`](../cert_diagnostics.py)).
- **Relieving the Binding Constraint:** If latency is binding, cut retrieval depth (`top_k`), switch to a faster tier, or parallelize independent tool calls. If accuracy is binding, add Contextual Retrieval, reranking, or higher reasoning effort.
- **Instrumentation Gaps:** Ensure OpenTelemetry (`OTel`) traces link orchestrator spans, subagent spans, tool latencies, and token/cache metrics (and note that `anthropic>=2.0` ships built-in OTel tracing—avoid double-instrumenting).

---

## 5. Readiness Checklist

- [ ] Can I choose between **Full-Corpus**, **Pre-Built RAG + Contextual Retrieval**, and **Agentic Search**?
- [ ] Do I know why **idempotency keys**—not longer timeouts or prompt instructions—solve duplicate side effects on retry?
- [ ] Can I select between **MCP**, **Direct API/CLI**, and **A2A** under latency, reuse, and statefulness constraints?
- [ ] Can I spot missing OTel correlation or cache-hit metrics in a scaled agentic trace?
