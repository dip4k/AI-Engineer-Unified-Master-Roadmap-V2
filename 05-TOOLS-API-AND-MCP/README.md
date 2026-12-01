# M05 — Tools, APIs & MCP

- **Module ID:** `M05`
- **Tier:** `Core`
- **Prerequisites:** `M00` ([Prerequisite Bridge](../00-LEARNING-GUIDE/Prerequisite-Bridge/README.md), [Prerequisite Map](../00-LEARNING-GUIDE/Prerequisite-Map.md)), `M02` ([Prompt Engineering](../02-PROMPT-ENGINEERING/README.md)), `M03` ([Context Engineering](../03-CONTEXT-ENGINEERING/README.md))
- **Canonical Ownership Scope:** SSE streaming lifecycle, async `202 Accepted` job patterns, LUI uncertainty UX (HAX G2/G10/G11), application-level idempotency (no `Idempotency-Key` on `/v1/messages`), MCP `2026-07-28` (`MCPServer` v2.3.0, OAuth 2.1 + RFC 8707/9207 + CIMD, `Origin` check, stateless discovery, MRTR `input_required`, SEP-2577), `tool_search`, Programmatic Tool Calling (CodeAct / `code_execution_20250825`), and cloud-provider API parity boundaries.
- **Default Stack:** Python 3.12+ (`anthropic>=2.14.0,<3`, `mcp[cli]>=2.3.0,<3`, stdlib `unittest`, `dataclasses`, `hashlib`, `json`, `re`, `uuid`)
- **Source Ledger IDs:** `SRC-005`, `SRC-006`, `SRC-007`, `SRC-012`, `SRC-013`, `SRC-017`, `SRC-046`, `SRC-047`, `SRC-052`, `SRC-055`, `SRC-079`, `SRC-080`, `SRC-082`, `SRC-083`, `SRC-084`, `SRC-086`, `SRC-087`
- **Last Verified Date:** `2026-11-30`

---

## 1. Overview and motivation

### Why this matters
In production enterprise AI—such as our **Insurance Claims AI (`P3` Claims & Customer MCP Tool Gateway)**—the model cannot just read static policy PDFs; it must look up live claim reserves, fetch adjuster documents, trigger long-running fraud/audit jobs, and invoke mutating payout APIs safely. Naive tool-calling prototypes break in production in four predictable ways:

1. **Silent mid-stream SSE failures:** Streaming responses return HTTP `200 OK` *before* tokens flow. If an `overloaded_error` arrives mid-stream as `event: error`, naive clients that only check `status_code == 200` serve truncated claim decisions.
2. **Duplicate mutations on retry:** Anthropic's `POST /v1/messages` does **not** honor a server-side `Idempotency-Key` header. Retrying a timed-out `approve_claim_payout` call without an application-level idempotency store pays the claimant twice.
3. **Catalog bloat & `400` configuration errors:** Loading 80+ tool schemas into every turn wastes context budget ([M03 Context Engineering](../03-CONTEXT-ENGINEERING/README.md)), yet marking *all* tools `"defer_loading": True` triggers a `400` error, and enabling Programmatic Tool Calling (`allowed_callers`) on Microsoft Foundry fails with `400`.
4. **Stateful MCP bottlenecks & security gaps:** Legacy MCP `2025-11-25` sticky `Mcp-Session-Id` sessions break horizontal autoscaling, while skipping `Origin` validation exposes local or internal MCP servers to DNS rebinding.

This module teaches you how to design, implement, and test a production **Claims & Customer MCP Tool Gateway (`P3`)** in Python 3.12+ via [tool_gateway.py](./tool_gateway.py). Next, we define the specific engineering outcomes you will master.

### Prerequisites
- **Completed `M00`, `M02`, and `M03`:** Python typing/async basics ([M00 Prerequisite Bridge](../00-LEARNING-GUIDE/Prerequisite-Bridge/README.md)), structured JSON outputs (`output_config.format` / `strict: True`) ([M02 Prompt Engineering](../02-PROMPT-ENGINEERING/README.md)), and context/tool token budgets ([M03 Context Engineering](../03-CONTEXT-ENGINEERING/README.md)).
- **Explicit Scope Boundaries (Deferred to Downstream Modules):**
  - Context budgeting & prompt caching -> [M03 Context Engineering](../03-CONTEXT-ENGINEERING/README.md).
  - RAG & Citations -> [M04 RAG & Knowledge Systems](../04-RAG-AND-KNOWLEDGE-SYSTEMS/README.md).
  - Agent loops, state machines & HITL `interrupt()` -> [M06 Agents & Orchestration](../06-AGENTS-AND-ORCHESTRATION/README.md).
  - Full MCP Tool Poisoning / OWASP `MCP01`–`MCP10` threat modeling -> [M08 AI Security & Governance](../08-AI-SECURITY-AND-GOVERNANCE/README.md).
  - OTel GenAI tracing & `429`/`529` SLOs -> [M09 Observability & SRE](../09-OBSERVABILITY-AND-SRE/README.md).

---

## 2. Learning objectives

By the end of this module, you can:
1. **Explain** the Anthropic SSE streaming lifecycle (`message_start` through `message_stop` plus mid-stream `event: error`), application-level idempotency, async `202 Accepted` polling, and MCP `2026-07-28` stateless discovery.
2. **Compare** direct tool calling, `tool_search` deferred loading, Programmatic Tool Calling (`code_execution_20250825`), async `202` jobs, and MCP `2026-07-28` HTTP gateways under latency, token cost, and cloud-parity constraints.
3. **Implement** a Python 3.12+ tool gateway ([tool_gateway.py](./tool_gateway.py)) with strict schema validation (`additionalProperties: False`), approval-token gating, SHA-256 idempotency replay/conflict handling, SSE frame parsing, and MCP `2026-07-28` `Origin` + MRTR `input_required` simulation.
4. **Evaluate** LUI uncertainty UX against Amershi et al. HAX Guidelines `G2`, `G10`, and `G11` and verify deferred tool catalogs and cloud-provider parity pre-flight.
5. **Troubleshoot** mid-stream SSE `overloaded_error` truncation, duplicate mutating tool execution, `400` all-deferred catalog errors, Microsoft Foundry `400` parity rejections, and `403` MCP `Origin` failures.
6. **Design & Justify** a stateless, horizontally scalable `P3` Claims & Customer MCP Tool Gateway architecture across Anthropic Direct API, Bedrock, Vertex AI, and Microsoft Foundry.

Before examining wire protocols and HTTP status codes, let us ground these ideas in a concrete mental model of how a tool gateway operates.

---

## 3. Plain-language mental model

Think of a production tool gateway as an **airport customs & bank-teller desk** sitting between the AI model and your internal databases:

1. **The Conveyor Belt (SSE Streaming):** Instead of waiting for an entire report to print before handing it over, the API sends labeled envelopes one by one (`message_start`, `content_block_delta`, `message_stop`). You must keep reading labels until `message_stop`—because an `event: error` envelope can still arrive mid-belt after the initial `200 OK` gate opened.
2. **The Teller's Receipt Book (Idempotency + Approval Gate):** Read-only lookups (`lookup_claim_status`) are like asking for a balance. Mutating actions (`approve_claim_payout`) require both a supervisor's stamp (`approval_token`) and a unique transaction receipt (`idempotency_key`). If the network hiccups and the caller sends the same receipt and amount again, the teller returns the original receipt without paying twice; if the same receipt arrives with a *different* amount, the teller rejects it (`409 Conflict`).
3. **The Pageless Directory (`tool_search` & Stateless MCP):** Instead of handing every traveler a 500-page phonebook at check-in, keep one or two core tools visible and let the traveler query the directory (`tool_search`) on demand. With MCP `2026-07-28`, any teller desk can handle any request without remembering prior check-ins (`server/discover`, `Mcp-Method`/`Mcp-Name`), pausing only to ask for a missing OTP (`input_required` + opaque `requestState`).

> **Where the analogy breaks:** Unlike a human bank teller who remembers a customer across a conversation, a stateless MCP `2026-07-28` server retains **no** session memory between HTTP calls—every multi-step pause (`input_required`) must serialize its continuation state inside an opaque `requestState` token.

With that mental model in mind, let us walk through the four core mechanics of a production tool gateway: SSE streaming, idempotency + async `202` jobs, stateless MCP `2026-07-28`, and deferred/programmatic tool calling.

---

## 4. Concepts and mechanics

### 4.1 SSE Streaming Lifecycle
Anthropic's Messages streaming API uses Server-Sent Events (SSE) over HTTP:

```mermaid
---
config:
  fontFamily: "Arial, sans-serif"
  flowchart:
    htmlLabels: false
    padding: 16
---
flowchart TD
    OK["HTTP 200 OK"] --> MS["message_start"]
    MS --> CBS["content_block_start"]
    CBS --> CBD["content_block_delta\n(text or input_json)"]
    CBD -->|"More chunks"| CBD
    CBD -->|"Normal end"| CBSTOP["content_block_stop"]
    CBSTOP --> MD["message_delta\n(stop_reason + usage)"]
    MD --> MSTOP["message_stop"]
    CBD -->|"Transient error"| ERR["event: error\n(overloaded_error)"]
```

- **Ordered lifecycle:** `message_start` establishes `message.id`, `model`, and initial `usage`. Each content block opens with `content_block_start` (carrying `index` and `type`: `text` or `tool_use`), streams increments via `content_block_delta` (`text_delta` or `input_json_delta` partial JSON fragments), and closes with `content_block_stop` (when accumulated `input_json_delta` strings can be parsed as JSON). `message_delta` delivers the final `stop_reason` and cumulative `usage`, and `message_stop` closes the stream.
- **Mid-stream errors & forward compatibility:** Because HTTP `200 OK` headers are flushed before generation finishes, transient failures arrive inside the stream as `event: error` (e.g., `overloaded_error`). Parsers **must** check every frame for `event: error` rather than assuming `200 OK` means success, and **must** ignore unknown future event types (rather than raising `KeyError` or crashing).

*(Source: `SRC-012`.)*

### 4.2 Application-Level Idempotency, Async `202 Accepted` & LUI Uncertainty UX
- **No server-side `Idempotency-Key` on `/v1/messages`:** The Anthropic Python SDK retries transient network/5xx errors automatically (`max_retries=2`, `timeout=600.0`), but `POST /v1/messages` does **not** honor an `Idempotency-Key` header. Any mutating tool execution triggered by model output must enforce idempotency in your gateway:
  1. Hash `(tool_name, canonical_sorted_payload)` with SHA-256.
  2. If `idempotency_key` is unseen, execute once and persist `(request_hash, response)`.
  3. If seen with the **same** `request_hash`, return the cached response (`idempotent_replay=True`) without re-executing.
  4. If seen with a **different** `request_hash`, reject with `409 Conflict` (`IdempotencyConflictError`).

#### Before/After Idempotency & Retry Trace (`approve_claim_payout`)

| Step / Event | Request (`idempotency_key`, `amount_usd`) | Before (No `IdempotencyStore`) | After (Gateway `IdempotencyStore`) | Ledger State |
|---|---|---|---|---|
| **1. Initial call** | `key="idem-99"`, `amount_usd=450.0` | Executes payout `$450` (`200 OK`) | Hashes payload, executes `$450`, stores `(key, hash, resp)` | `$450` paid (`1` row) |
| **2. Timeout retry** | `key="idem-99"`, `amount_usd=450.0` | **Re-executes payout (`$900` total!)** | Same `request_hash` -> returns cached response (`idempotent_replay=True`) | `$450` paid (`1` row) |
| **3. Mutated reuse** | `key="idem-99"`, `amount_usd=900.0` | **Executes `$900` (`$1,350` total!)** | Different `request_hash` -> raises `IdempotencyConflictError` (`409 Conflict`) | `$450` paid (`1` row) |

- **Async Request-Reply (`202 Accepted`):** Long-running tools (such as full claim fraud audits) should not hold an HTTP connection open for minutes. Return `202 Accepted` with a `Location: /v1/jobs/<job_id>` header and a `Retry-After` interval; clients poll `Location` until the job transitions from `pending`/`running` (`202`) to `succeeded` (`200 OK`).
- **Language User Interface (LUI) Uncertainty UX:** Amershi et al.'s Guidelines for Human-AI Interaction (HAX) govern how tool-using assistants communicate uncertainty:
  - **G2 (Make clear how well the system can do what it can do):** State tool capabilities and limits upfront (e.g., read-only vs. adjuster-approved payout).
  - **G10 (Scope services when in doubt):** Ask clarifying questions or trigger MRTR `input_required` instead of guessing ambiguous claim IDs or payout amounts.
  - **G11 (Make clear why the system did what it did):** Expose inspectable tool call arguments, sources, and approval status.

*(Sources: `SRC-005`, `SRC-052`.)*

### 4.3 MCP `2026-07-28` & Python SDK `mcp`
The **Model Context Protocol (`2026-07-28` Final)** modernizes MCP for stateless cloud gateways and replaces legacy `2025-11-25` patterns:

- **Stateless Core & Discovery:** Removes mandatory `initialize` handshakes and sticky `Mcp-Session-Id` headers. Gateways expose `server/discover`, returning `protocolVersion` (`"2026-07-28"`), `capabilities`, `ttlMs`, and `cacheScope` for CDN/gateway caching. HTTP requests carry `Mcp-Method` and `Mcp-Name` headers so API gateways can route and rate-limit per tool without parsing JSON-RPC bodies.
- **Multi-Request Tool Resolution (MRTR):** When a tool needs additional user input mid-execution (such as a claimant's 6-digit OTP), it returns `resultType: "input_required"`, `inputRequests`, and an opaque `requestState` handle. The client collects the input and re-invokes `tools/call` with `requestState` + `inputResponses`.
- **Auth & Security Baseline:**
  - **OAuth 2.1 + `RFC 8707` + `RFC 9207` + CIMD:**
    - **`RFC 8707` (Resource Indicators):** Binds each access token to an explicit `resource` audience URL (your specific MCP gateway), so a compromised or rogue server cannot replay that token against another internal API.
    - **`RFC 9207` (Issuer Identification):** Requires the authorization server to include an `iss` (issuer) parameter in its callback response so the client can verify who actually issued the authorization code—blocking **mix-up attacks** where a malicious server tricks a client into sending credentials or codes to the wrong authorization endpoint.
    - **Client ID Metadata Documents (CIMD) replacing Dynamic Client Registration (DCR):** Legacy DCR let every new client call `POST /register` at runtime, creating unverified client sprawl. CIMD replaces DCR by having the client identify itself with a verifiable HTTPS URL pointing to a JSON metadata document.
  - **`Origin` Validation:** Streamable HTTP servers **must** validate the HTTP `Origin` header against an allowlist and return `403 Forbidden` on mismatch to block DNS rebinding attacks.
  - **SEP-2577 Deprecation:** `2026-07-28` deprecates three legacy client-side capabilities to keep MCP servers stateless and decoupled from client internals: **Roots** (the client telling the server which local filesystem folders/URIs it may inspect), **Sampling** (the server asking the client to run an LLM completion on its behalf), and **Logging** (the server pushing log-level notifications back to the client).
  - *(Note: Full OWASP MCP Top 10 `MCP01`–`MCP10` tool-poisoning and rug-pull defenses are covered in [M08 AI Security & Governance](../08-AI-SECURITY-AND-GOVERNANCE/README.md).)*
- **Official Python SDK `mcp` (`2.3.0`):** SDK v2 renamed `FastMCP` -> `MCPServer` (`from mcp.server import MCPServer`), `streamablehttp_client` -> `streamable_http_client` (`from mcp.client.streamable_http import streamable_http_client`), and introduced a high-level `from mcp import Client` supporting in-process `MCPServer` testing.

```mermaid
---
config:
  fontFamily: "Arial, sans-serif"
---
sequenceDiagram
    participant Client
    participant Gateway as "Gateway<br/>(Origin + Idemp. + 202)"
    participant MCPServer as "MCPServer<br/>(OAuth 2.1 + PTC)"

    Client->>Gateway: "POST server/discover<br/>(Origin + OAuth 2.1)"
    Gateway->>MCPServer: "Forward stateless discovery"
    MCPServer-->>Gateway: "protocolVersion 2026-07-28<br/>+ tool_search catalog"
    Gateway-->>Client: "200 OK (ttlMs cacheable)"

    Client->>Gateway: "POST tools/call<br/>(Mcp-Name, Idempotency-Key)"
    Gateway->>Gateway: "Check Origin (403) +<br/>SHA-256 IdempotencyStore"
    Gateway->>MCPServer: "Execute tool (or PTC sandbox<br/>for read-only batch)"
    MCPServer-->>Gateway: "Long audit started (job_id)"
    Gateway-->>Client: "202 Accepted + Location<br/>+ Retry-After"

    Client->>Gateway: "Retry same Idempotency-Key<br/>+ payload"
    Gateway-->>Client: "200 OK cached replay<br/>(idempotent_replay=True)"
```

*(Sources: `SRC-046`, `SRC-047`, `SRC-055`.)*

### 4.4 `tool_search`, Programmatic Tool Calling (PTC) & Schema Strictness
- **`tool_search`:** When catalogs grow large, mark rarely used tools `"defer_loading": True` and include `tool_search_tool_regex_20251119` or `tool_search_tool_bm25_20251119`. **Hard constraint:** at least one tool must remain non-deferred (`defer_loading=False`); deferring every tool returns `400` (`"All tools cannot be deferred"`).
- **Programmatic Tool Calling (CodeAct / PTC):** Enable `{"type": "code_execution_20250825", "name": "code_execution"}` and add `"allowed_callers": ["code_execution_20250825"]` on read-only data tools (with beta header `advanced-tool-use-2025-11-20` where gated). The model writes Python loops inside the sandboxed execution container to filter/aggregate multiple tool results before returning only the final summary to the context window—cutting multi-call latency and token bloat. Keep high-risk mutating tools (`approve_claim_payout`) restricted to `"allowed_callers": ["direct"]` with approval tokens.
- **Strict Tool Schemas:** Set `"additionalProperties": False` on tool input objects so unexpected fields are rejected deterministically before execution.

*(Sources: `SRC-007`, `SRC-017`.)*

With the SSE, idempotency, MCP `2026-07-28`, and `tool_search`/PTC mechanics established, let us translate them into concrete Python 3.12+ patterns and run our offline `P3` gateway.

---

## 5. Engineering patterns and implementation

### Recommended Python 3.12+ patterns
1. **Separate `ToolMode.READ_ONLY` vs. `ToolMode.MUTATING`:** Every mutating tool (`approve_claim_payout`) enforces `additionalProperties: False`, a valid `approval_token`, and a mandatory `idempotency_key`.
2. **Validate `not isinstance(val, bool)` for `integer`/`number`:** In Python, `isinstance(True, int)` is `True`. Strict JSON-Schema validators must reject booleans passed as numeric amounts.
3. **Incremental SSE Frame Buffering:** Buffer raw chunks on `\n\n` boundaries so partial TCP chunks never corrupt `input_json_delta` tool arguments, and raise or record `event: error` frames explicitly.
4. **Live `mcp` `2.3.0` Server Pattern (Guarded):** When running with live `mcp>=2.3.0`, import `from mcp.server import MCPServer` (never legacy `FastMCP`) and `from mcp.client.streamable_http import streamable_http_client`.

### Worked example
The complete offline-reproducible `P3` gateway lives in [tool_gateway.py](./tool_gateway.py) with 13 unit tests in [tests/test_tool_gateway.py](./tests/test_tool_gateway.py). Key classes:
- `ClaimsToolGateway`: Enforces `Origin` checks (`403`), stateless `server/discover`, `Mcp-Method`/`Mcp-Name` routing, strict schema validation, approval tokens, `IdempotencyStore`, `AsyncJobTracker`, and MRTR `input_required` -> `requestState` resumption.
- `SSEStreamParser`: Parses `message_start` .. `message_stop`, `input_json_delta`, mid-stream `event: error`, and ignores unknown future events.
- `validate_deferred_catalog` & `validate_ptc_and_cloud_parity`: Enforces `>= 1` non-deferred tool (`400` otherwise) and flags Microsoft Foundry `400` incompatibility with PTC.

Run the demo and test suite locally:
```powershell
python -m py_compile 05-TOOLS-API-AND-MCP/tool_gateway.py 05-TOOLS-API-AND-MCP/tests/test_tool_gateway.py
python -m unittest discover -s 05-TOOLS-API-AND-MCP/tests -v
python 05-TOOLS-API-AND-MCP/tool_gateway.py
```

Observed output:
```text
Ran 13 tests in 0.001s

OK
1. MCP server/discover (stateless, Origin-checked):
   protocol=2026-07-28 ttlMs=60000
2. Mutating payout with idempotency:
   first_replay=False second_replay=True ledger_len=1
3. MRTR input_required -> resume:
   step1=input_required step2=completed
4. Async 202 Accepted polling:
   submit=202 poll1=202 poll2=200
```

**What this output proves:** Notice how `first_replay=False` transitions to `second_replay=True` while `ledger_len` stays `1`—confirming that retrying a timed-out payout returns the cached receipt without double-paying. Likewise, MRTR pauses cleanly at `step1=input_required` and resumes statelessly to `step2=completed` without a sticky session, while the long-running audit yields `202` until ready (`200`).

With a working reference gateway verified, the next section compares when to choose direct calling, `tool_search`, PTC, async `202` jobs, or stateless MCP.

---

## 6. Alternatives and trade-offs

### Decision guide

| Option | Best When | Avoid When | Cost & Latency | Reliability & Complexity | Security & Ops Impact |
|---|---|---|---|---|---|
| **Direct Tool Calling (`direct`)** | `<= 10` core tools; simple single-turn lookups or gated mutations | Catalog > 20 tools or multi-step batch aggregation | Low per-call overhead; high prompt cost if catalog is huge | Simple; deterministic schema validation | Full per-call approval & idempotency control |
| **`tool_search` (BM25 / Regex Deferred)** | `20`–`500+` tools where most are rarely needed | `<= 5` tools or Microsoft Foundry (`tool_search` parity varies; verify target) | Saves thousands of input tokens/turn; adds 1 search step | Must keep `>= 1` tool non-deferred (`400` otherwise) | Reduces accidental tool misuse by hiding irrelevant tools |
| **Programmatic Tool Calling (`code_execution_20250825`)** | Aggregating/filtering many read-only calls in a loop | Mutating payouts or deploying on Microsoft Foundry (`400`) | Cuts round-trips and intermediate context tokens | Requires sandboxed container + `allowed_callers` | Restrict `allowed_callers` to read-only tools only |
| **Async `202 Accepted` + Polling** | Jobs taking `> 10s` (audits, batch exports, OCR) | Sub-second interactive lookups | Avoids HTTP timeouts; adds polling interval latency | High reliability; needs job store + `Retry-After` | Clean separation of job submission vs. result auth |
| **MCP `2026-07-28` Stateless HTTP** | Cross-team/horizontally scaled tool servers | Legacy clients requiring sticky `Mcp-Session-Id` or Sampling | Cacheable `server/discover` (`ttlMs`); zero sticky state | High horizontal scale; MRTR `requestState` for pauses | Mandatory `Origin` check (`403`) + OAuth 2.1 / RFC 8707/9207 |
| **CLI vs. A2A vs. Direct REST** | **CLI** for local coding/ops; **A2A** for peer agent-to-agent delegation; **REST** for single-service CRUD | Using MCP when a 1-hop typed internal REST/CLI call suffices | Lowest protocol overhead for REST/CLI; A2A adds task-card hops | Simple versioning on REST; A2A suited for cross-boundary agents | Standard IAM/mTLS on REST; OS sandbox for CLI |

---

## 7. Production and failure modes

### Production concerns & failure scenarios

1. **Silent Truncation on Mid-Stream SSE `overloaded_error`**
   - **Symptom:** Users receive half-finished claim explanations marked as complete.
   - **Evidence:** HTTP status is `200 OK`, followed later by `event: error` with `{"type": "overloaded_error"}` and no `message_stop` frame.
   - **Root cause:** Client treated HTTP `200 OK` as final success and ignored `event: error` frames.
   - **Immediate remediation & permanent fix:** Parse every SSE frame; treat `event: error` as a terminal stream failure (`MidStreamSSEError`), discard partial unconfirmed output, and retry with exponential backoff.
   - **Regression test & monitoring:** `TestSSEStreamParser.test_mid_stream_error_event_handling`; alert when `sse_midstream_error_rate > 1%`.

2. **Double Payout on Retry**
   - **Symptom:** A claimant receives two identical settlement payouts after a gateway timeout.
   - **Evidence:** Two `POST /v1/messages` or tool calls with identical `claim_id` and `amount_usd` within 30 seconds; client assumed an `Idempotency-Key` header on `/v1/messages` deduplicated the turn.
   - **Root cause:** `/v1/messages` does not honor `Idempotency-Key`, and the tool gateway lacked an application-level `IdempotencyStore`.
   - **Immediate remediation & permanent fix:** Pause automated payouts, reconcile duplicate ledger entries, and require `idempotency_key` + SHA-256 `request_hash` verification in `IdempotencyStore` (`409` on payload mismatch).
   - **Regression test & monitoring:** `TestIdempotencyStore.test_replay_returns_cached_without_double_mutation` and `test_same_key_different_payload_raises_conflict`; alert on `409` conflict spikes.

3. **`400 Bad Request` from All-Deferred Catalog or Foundry PTC**
   - **Symptom:** Requests fail immediately with `400 Bad Request` after a config deploy.
   - **Evidence:** Error message `"All tools cannot be deferred"` or Microsoft Foundry `400` rejecting `allowed_callers` / `code_execution_20250825`.
   - **Root cause:** All tools were marked `defer_loading=True`, or PTC-enabled configs were deployed to Microsoft Foundry without a parity check.
   - **Immediate remediation & permanent fix:** Run `validate_deferred_catalog()` and `validate_ptc_and_cloud_parity()` in CI pre-flight; keep at least one core tool non-deferred and strip PTC on Foundry targets.
   - **Regression test & monitoring:** `TestToolSearchAndCloudParity` suite; block CI deploys on `CatalogValidationError` / `ProviderParityError`.

4. **MCP `403 Origin` Rejections or Broken Sticky Sessions**
   - **Symptom:** Browser/gateway MCP clients receive `403 Forbidden` or fail after load-balancer round-robin routing.
   - **Evidence:** Missing/mismatched `Origin` header in access logs, or `404` on in-memory `Mcp-Session-Id` lookups across pods.
   - **Root cause:** Server expected legacy `2025-11-25` sticky sessions or client omitted the allowlisted `Origin` header.
   - **Immediate remediation & permanent fix:** Adopt MCP `2026-07-28` stateless `server/discover`, `Mcp-Method`/`Mcp-Name` routing, opaque `requestState` for MRTR, and explicit `Origin` allowlists.
   - **Regression test & monitoring:** `TestMCP20260728Simulator` suite; alert on unexpected `403` `Origin` bursts.

### Common mistakes
- Passing `bool` (`True`/`False`) into integer/number fields without guarding `not isinstance(v, bool)`.
- Allowing `code_execution_20250825` in `allowed_callers` for mutating financial tools.
- Using legacy `FastMCP` or `streamablehttp_client` names from `mcp` v1.x instead of `MCPServer` and `streamable_http_client` in `mcp` `2.3.0`.

With these failure modes covered, the next section pins exact SDK versions, multi-provider SDK parity, and cloud-provider support boundaries as of `2026-11-30`.

---

## 8. Claude ecosystem and current platform specifics

- **Verification Status & Date (`2026-11-30`):**
  - `anthropic` Python SDK (`2.14.0`, `GA`, `SRC-005`): `messages.stream()`, `messages.parse(output_format=...)`, `output_config={"format": ...}` (`GA`, `SRC-007`), `max_retries=2`, `timeout=600.0`, no server-side `Idempotency-Key` on `/v1/messages`.
  - `tool_search` (`tool_search_tool_regex_20251119`, `tool_search_tool_bm25_20251119`) & Programmatic Tool Calling (`code_execution_20250825`, beta header `advanced-tool-use-2025-11-20` where gated, `SRC-017`).
  - MCP `2026-07-28` (`Final`, `SRC-046`) & `mcp` Python SDK `2.3.0` (`GA`, `SRC-047`): `MCPServer`, `streamable_http_client`, high-level `Client`, `server/discover`, `Mcp-Method`/`Mcp-Name`, MRTR `input_required`, OAuth 2.1 + RFC 8707/9207 + CIMD, `Origin` check, SEP-2577 deprecation.
  - **Brief Polyglot Comparison (`SRC-006`):** In polyglot enterprise shops, the official C#/.NET SDK (`Anthropic` `v13.12.0` via `AsIChatClient`) and TypeScript SDK expose the same `/v1/messages` tool-use primitives, but Python (`anthropic` `2.14.0` + `mcp` `2.3.0`) remains the default stack across this curriculum.

### Multi-Provider SDK Parity & Agent2Agent (A2A) `v1.0` (`SRC-079`, `SRC-080`, `SRC-082`–`SRC-084`, `SRC-086`–`SRC-087`)
- **OpenAI Responses API (`openai.responses.create`, `SRC-079`, `SRC-080`):** Replaces legacy Chat Completions for new tool-using workloads, supporting server-side stateful turns (`store=True`), built-in tools, and nested `reasoning={"effort": "..."}`.
- **Google GenAI Python SDK (`google-genai`, `genai.Client()`, `SRC-082`, `SRC-083`, `SRC-084`):** Unified `genai.Client()` (`v3.6.1` GA) separates `v1` (stable GA) from `v1beta` (preview features) via `http_options={"api_version": "v1"}`. For stateful multi-turn tool/search flows, Google's **Interactions API** (`client.interactions.create(...)` with `previous_interaction_id` and built-in `google_search`) mirrors server-managed conversation state.
- **Agent2Agent (A2A) Protocol `v1.0` (`SRC-086`, `SRC-087`):** Governed by the Linux Foundation, **A2A** complements MCP: **MCP** connects *an agent to tools and data* (vertical integration), whereas **A2A** connects *peer agents to other peer agents* across framework or org boundaries (horizontal delegation). Peer agents publish an **`AgentCard`** (JSON capability/endpoint manifest) and exchange tasks over **JSON-RPC / SSE** without exposing internal prompts or private tools.

### Cloud Parity Matrix (`SRC-013`, `SRC-017`)

| Capability | Anthropic Direct API | Amazon Bedrock | Google Vertex AI | Microsoft Foundry |
|---|---|---|---|---|
| **SSE Streaming (`message_start`..`message_stop`)** | `GA` (`SRC-012`) | `InvokeModelWithResponseStream` / `ConverseStream` (`SRC-013`) | Native `streamRawPredict` / SDK streaming (`SRC-013`) | Native Messages streaming (`SRC-013`) |
| **`tool_search` (`regex` / `bm25` `20251119`)** | `GA` (`SRC-017`) | Supported on native `InvokeModel` (`SRC-017`) | Supported on native Messages (`SRC-017`) | Supported on native Messages (`SRC-017`) |
| **Programmatic Tool Calling (`code_execution_20250825` / `allowed_callers`)** | Supported (`advanced-tool-use-2025-11-20` where gated, `SRC-017`) | Verify `InvokeModel` vs `Converse` parity (`SRC-013`) | Supported on native Messages (`SRC-013`) | **Rejected (`400`)** — Foundry rejects `allowed_callers`, dynamic filtering, Agent Skills, and Files API (`SRC-013`) |
| **Idempotency-Key on `/v1/messages`** | **Not supported** (`SRC-005`) | App-level required | App-level required | App-level required |

---

## 9. Hands-on exercises

### 9.1 Beginner warm-up
- **Setup & Goal:** Run `python 05-TOOLS-API-AND-MCP/tool_gateway.py` and inspect the four console sections (`server/discover`, idempotent payout replay, MRTR `input_required` -> `completed`, and `202 Accepted` -> `200 OK`).
- **Acceptance criteria & expected output:** Confirm `first_replay=False second_replay=True ledger_len=1`, `step1=input_required step2=completed`, and `submit=202 poll1=202 poll2=200`.

### 9.2 Core implementation exercise
- **Setup & Goal:** Add a new read-only tool `get_policy_deductible` to `build_p3_claims_catalog()` in [tool_gateway.py](./tool_gateway.py) with `additionalProperties: False`, `defer_loading=True`, and `allowed_callers=("direct", CODE_EXECUTION_TOOL_TYPE)`.
- **Acceptance criteria, test instructions & solution rubric:** Add `>= 2` tests in [tests/test_tool_gateway.py](./tests/test_tool_gateway.py) verifying `tool_search` discovers `get_policy_deductible` and strict schema validation rejects unknown fields.
  - **Pass:** All 13 existing tests + `>= 2` new tests pass via `python -m unittest discover -s 05-TOOLS-API-AND-MCP/tests -v`.
  - **Partial:** Tool works, but `additionalProperties: False` is missing or untested.
  - **Fail:** `unittest` fails or `defer_loading` breaks `validate_deferred_catalog()`.

### 9.3 Debugging or failure exercise
- **Broken artifact / failure symptom:** A staging `P3` gateway exhibits two defects: (1) an SSE parser silently returns truncated text when `event: error` (`overloaded_error`) arrives after HTTP `200 OK`; (2) deploying a PTC-enabled catalog to Microsoft Foundry fails with `400 Bad Request`.
- **Diagnosis & fix rubric:** Use `SSEStreamParser(raise_on_error=True)` and `validate_ptc_and_cloud_parity(..., provider="microsoft_foundry")` to catch both defects pre-flight, and verify with unit tests.

### 9.4 Architecture decision exercise
- **Constraints & SLA:** Design the `P3` Claims & Customer MCP Tool Gateway for 60 internal tools (55 read-only, 5 mutating payouts), horizontal autoscaling across 12 pods, `< 400ms` p95 discovery/read latency, zero double-payouts, and multi-cloud deployment (Anthropic Direct API + Microsoft Foundry fallback).
- **Required ADR / trade-off rubric:** Write a 1-page ADR justifying: (a) `tool_search` with `>= 1` non-deferred core tool, (b) why PTC must be disabled or feature-flagged off on the Microsoft Foundry fallback, (c) `IdempotencyStore` + `approval_token` for the 5 mutating tools, and (d) MCP `2026-07-28` stateless `Origin`-validated HTTP + MRTR `requestState`.

### 9.5 Stretch challenge
- **Extended production constraint:** Extend `IdempotencyStore` in [tool_gateway.py](./tool_gateway.py) with a `ttl_seconds` expiration window and add `MRTR` multi-field `inputRequests` validation (e.g., requiring both `claimant_otp` and `adjuster_pin` before returning `completed`).
- **Validation criteria:** All 13 existing tests plus `>= 3` new tests pass offline via `python -m unittest discover -s 05-TOOLS-API-AND-MCP/tests -v`.

### Completion gate
Verify all 7 criteria before marking `M05` complete:
1. Explain SSE lifecycle (`message_start`..`message_stop` + `event: error`), app-level idempotency, `202` polling, LUI HAX `G2`/`G10`/`G11`, and MCP `2026-07-28` in plain language.
2. Implement strict tool schemas, idempotency store, SSE parser, `tool_search` validator, and MCP `2026-07-28` simulator in Python 3.12+ ([tool_gateway.py](./tool_gateway.py)).
3. Pass all `unittest` cases (`python -m unittest discover -s 05-TOOLS-API-AND-MCP/tests -v`).
4. Diagnose mid-stream SSE errors, duplicate mutations, all-deferred `400` errors, and Foundry PTC `400` rejections.
5. Complete the Exercise 9.4 ADR with explicit cost, latency, and cloud-parity trade-offs.
6. Pass Section 12 closed-book Q&A and all 3 scenarios.
7. Integrate `ClaimsToolGateway` into your `P3` (*Claims & Customer MCP Tool Gateway*) deliverable.

---

## 10. Certification lens

### Developer certification lens (`CCDV-F` / `CCDV-P`)
- **SSE & SDK Mechanics (`SRC-005`, `SRC-012`):** Know the exact SSE event sequence (`message_start` -> `content_block_start` -> `content_block_delta` -> `content_block_stop` -> `message_delta` -> `message_stop`), that `event: error` can arrive after HTTP `200 OK`, and that `/v1/messages` does **not** honor `Idempotency-Key` (app-level idempotency is mandatory).
- **Tool Search, PTC & MCP `2.3.0` (`SRC-017`, `SRC-047`):** Know `tool_search_tool_regex_20251119`/`_bm25_20251119` (`>= 1` non-deferred tool rule), `code_execution_20250825` + `allowed_callers`, and `mcp` v2 renames (`MCPServer`, `streamable_http_client`, `Client`).

### Architect certification lens (`CCAR-P`)
- **Stateless MCP `2026-07-28` & Auth (`SRC-046`, `SRC-052`):** Justify stateless `server/discover` (`ttlMs`/`cacheScope`), `Mcp-Method`/`Mcp-Name` gateway routing, MRTR `input_required`/`requestState`, `Origin` `403` defense, OAuth 2.1 + RFC 8707/9207 + CIMD (over deprecated DCR), and SEP-2577 deprecations.
- **Cloud Parity & LUI Governance (`SRC-013`, `SRC-052`):** Reject architectures assuming Microsoft Foundry supports PTC (`allowed_callers`), Agent Skills, or Files API (`400`), and enforce HAX `G2`/`G10`/`G11` uncertainty UX.

---

## 11. Summary and refresher

- **Key takeaways:**
  - Never treat HTTP `200 OK` on an SSE stream as final success—handle `event: error` mid-stream and ignore unknown future event types (`SRC-012`).
  - `/v1/messages` has no `Idempotency-Key`; mutating tools require application-level `(key, request_hash)` deduplication (`409` on mismatch) and `approval_token` gating (`SRC-005`, `SRC-052`).
  - Keep `>= 1` tool with `defer_loading=False` when using `tool_search` (`400` otherwise), and never send PTC `allowed_callers` to Microsoft Foundry (`400`) (`SRC-013`, `SRC-017`).
  - MCP `2026-07-28` is stateless-first (`server/discover`, `Mcp-Method`/`Mcp-Name`, MRTR `input_required`/`requestState`, `Origin` `403`, OAuth 2.1 + RFC 8707/9207 + CIMD, SEP-2577), implemented in Python `mcp` `2.3.0` via `MCPServer` and `streamable_http_client` (`SRC-046`, `SRC-047`).
- **Rules of thumb & decision checklist:**
  - [ ] Does every mutating tool enforce `additionalProperties: False`, `approval_token`, and `IdempotencyStore`?
  - [ ] Does the SSE parser handle `event: error` after `200 OK` and ignore unknown events?
  - [ ] Is at least one tool non-deferred (`defer_loading=False`) when `tool_search` is enabled?
  - [ ] Are PTC / `allowed_callers` gated off for Microsoft Foundry targets?
  - [ ] Does the MCP HTTP endpoint enforce `Origin` validation (`403`) without relying on sticky `Mcp-Session-Id`?
- **Common traps:** Assuming `/v1/messages` honors `Idempotency-Key`; deferring 100% of tools (`400`); enabling PTC on Microsoft Foundry (`400`); using legacy `FastMCP` instead of `MCPServer`.

### Resources
1. **Official Python SDK (`anthropic` `2.14.0`)** — Anthropic (`T1`, Checked `2026-11-30`, `GA`): https://pypi.org/project/anthropic/2.14.0/ — `messages.stream()`, `messages.parse()`, no `Idempotency-Key` (`SRC-005`).
2. **Official C#/.NET SDK (`Anthropic` `v13.12.0`)** — Anthropic (`T1`, Checked `2026-11-30`): https://github.com/anthropics/anthropic-sdk-csharp — Polyglot `AsIChatClient` comparison (`SRC-006`).
3. **Structured Outputs** — Anthropic (`T1`, Checked `2026-11-30`, `GA`): https://platform.claude.com/docs/en/build-with-claude/structured-outputs — `output_config.format`, `strict: true` (`SRC-007`).
4. **Streaming Messages** — Anthropic (`T1`, Checked `2026-11-30`, `GA`): https://platform.claude.com/docs/en/build-with-claude/streaming — SSE lifecycle & mid-stream `event: error` (`SRC-012`).
5. **Cloud Parity (Bedrock / Vertex / Foundry)** — Anthropic (`T1`, Checked `2026-11-30`, `GA`): https://platform.claude.com/docs/en/build-with-claude/claude-on-amazon-bedrock — Foundry `400` rejections & Bedrock parity (`SRC-013`).
6. **Building Effective Agents & Tool Search / PTC** — Anthropic (`T1`, Checked `2026-11-30`): https://www.anthropic.com/engineering/building-effective-agents — `tool_search` & `code_execution_20250825` (`SRC-017`).
7. **MCP Specification (`2026-07-28`)** — Model Context Protocol (`T1`, Checked `2026-11-30`, `Final`): https://modelcontextprotocol.io/specification/2026-07-28 — Stateless core, `server/discover`, MRTR, OAuth 2.1/RFC 8707/9207/CIMD, `Origin`, SEP-2577 (`SRC-046`).
8. **Official MCP Python SDK (`mcp` `2.3.0`)** — Model Context Protocol (`T1`, Checked `2026-11-30`, `GA`): https://pypi.org/project/mcp/ — `MCPServer`, `streamable_http_client`, `Client` (`SRC-047`).
9. **Async Request-Reply (`202 Accepted`) & HAX G2/G10/G11** — Microsoft / ACM CHI '19 (`T1`, Checked `2026-11-30`): https://learn.microsoft.com/en-us/azure/architecture/patterns/asynchronous-request-reply — `202` + `Location` + `Retry-After` & uncertainty UX (`SRC-052`).
10. **OWASP MCP Top 10** — OWASP (`T1`, Checked `2026-11-30`, `Phase 3 Beta`): https://owasp.org/www-project-mcp-top-10/ — `MCP01:2025`–`MCP10:2025` security baseline (`SRC-055`).
11. **OpenAI Responses API Reference** — OpenAI (`T1`, Checked `2026-12-01`, `GA`): https://platform.openai.com/docs/api-reference/responses — `client.responses.create`, `store`, nested `reasoning.effort` (`SRC-079`, `SRC-080`).
12. **Google GenAI Python SDK & Interactions API** — Google (`T1`, Checked `2026-12-01`, `GA`): https://ai.google.dev/gemini-api/docs/interactions — `genai.Client()`, `v1` vs `v1beta`, `client.interactions.create` (`SRC-082`–`SRC-084`).
13. **Agent2Agent (A2A) Protocol `v1.0`** — Linux Foundation (`T1`, Checked `2026-12-01`, `v1.0 Stable`): https://a2a-protocol.org/latest/ — `AgentCard` discovery & JSON-RPC/SSE cross-agent delegation (`SRC-086`, `SRC-087`).

---

## 12. Knowledge check and Q&A

### Questions

**Q1 (SSE Streaming Lifecycle — Objective 1 & 5):** An Anthropic streaming request returns HTTP `200 OK`, streams two `text_delta` chunks, and then emits `event: error` with `overloaded_error` without `message_stop`. How should a production SSE parser behave?
- A) Treat HTTP `200 OK` as success and return the partial text to the user
- B) Treat `event: error` as a stream failure, discard/flag the incomplete response, and trigger retry/fallback
- C) Crash immediately on any unknown future SSE event name
- D) Wait indefinitely because `message_stop` is guaranteed after `200 OK`

**Q2 (Idempotency — Objective 1 & 5):** Why must `ClaimsToolGateway` implement an application-level `IdempotencyStore` for `approve_claim_payout`?
- A) Because Anthropic `POST /v1/messages` does not honor a server-side `Idempotency-Key` header (`SRC-005`)
- B) Because Python `uuid4()` generates duplicate IDs on retries
- C) Because `202 Accepted` automatically replays POST mutations
- D) Because `additionalProperties: False` disables retries

**Q3 (Idempotency Conflict — Objective 3):** A client sends `idempotency_key="idem-99"` for `approve_claim_payout` with `amount_usd=450.0`, then reuses `"idem-99"` with `amount_usd=900.0`. What must the gateway return?
- A) A cached replay of the `$450` payout
- B) A new `$900` payout
- C) `IdempotencyConflictError` (`409 Conflict`) because the request hash changed
- D) `202 Accepted`

**Q4 (`tool_search` Constraint — Objective 4 & 5):** You configure `tool_search_tool_bm25_20251119` and set `"defer_loading": True` on every single tool in your catalog. What happens?
- A) The API automatically marks the first tool non-deferred
- B) The API returns `400 Bad Request` because at least one tool must remain non-deferred (`SRC-017`)
- C) `tool_search` switches to regex mode
- D) Latency drops to zero

**Q5 (Programmatic Tool Calling & Cloud Parity — Objective 2 & 5):** Which cloud provider rejects `allowed_callers` / Programmatic Tool Calling (`code_execution_20250825`), dynamic filtering, Agent Skills, and Files API with `400` (`SRC-013`)?
- A) Anthropic Direct API
- B) Google Vertex AI
- C) Microsoft Foundry
- D) Local `unittest`

**Q6 (MCP `2026-07-28` Stateless Core — Objective 1 & 6):** Which change characterizes MCP `2026-07-28` compared to `2025-11-25` (`SRC-046`)?
- A) Mandatory `initialize` handshake and sticky `Mcp-Session-Id` on every request
- B) Stateless core with `server/discover` (`ttlMs`/`cacheScope`), `Mcp-Method`/`Mcp-Name` headers, and MRTR `input_required` + `requestState`
- C) Replacing OAuth 2.1 with unauthenticated HTTP GET
- D) Removing `Origin` validation

**Q7 (MCP `2026-07-28` Auth & Deprecations — Objective 6):** In MCP `2026-07-28`, which mechanism replaces deprecated Dynamic Client Registration (DCR), and which capabilities does SEP-2577 deprecate?
- A) CIMD replaces DCR; SEP-2577 deprecates Roots, Sampling, and Logging
- B) Basic Auth replaces DCR; SEP-2577 deprecates `tools/call`
- C) Sticky cookies replace DCR; SEP-2577 deprecates OAuth 2.1
- D) `FastMCP` replaces DCR; SEP-2577 deprecates `server/discover`

**Q8 (MCP Python SDK `2.3.0` — Objective 3):** Which imports reflect the `mcp` v2 (`2.3.0`) SDK (`SRC-047`)?
- A) `from mcp.server import FastMCP` and `streamablehttp_client`
- B) `from mcp.server import MCPServer`, `from mcp.client.streamable_http import streamable_http_client`, and `from mcp import Client`
- C) `from anthropic import MCPServer`
- D) `from mcp.legacy import SessionClient`

**Q9 (Async `202 Accepted` — Objective 1):** When a long-running claim audit returns `202 Accepted`, which HTTP headers guide the client's polling loop (`SRC-052`)?
- A) `Idempotency-Key` and `Mcp-Session-Id`
- B) `Location` and `Retry-After`
- C) `Origin` and `Cache-Control: no-store`
- D) `X-Pre-Fill` and `Budget-Tokens`

**Q10 (LUI Uncertainty UX — Objective 4):** Which HAX Guideline (`SRC-052`) directly motivates asking for a missing `claimant_otp` or clarifying an ambiguous claim ID rather than guessing?
- A) G10 (Scope services when in doubt)
- B) G19 (Hide all reasoning)
- C) G99 (Disable schema validation)
- D) G0 (Always auto-approve payouts)

### Scenario practice

**Scenario 1 (Easy — Mutating Tool Guardrails):**
A junior engineer exposes `approve_claim_payout` with `additionalProperties: True` and no `approval_token` or `idempotency_key`, arguing that "the LLM only passes valid JSON." Identify three production risks and the exact fixes in `tool_gateway.py`.

**Scenario 2 (Medium — Multi-Cloud Deployment `400` & Mid-Stream Truncation):**
Your `P3` gateway works on Anthropic Direct API, but fails in two ways when traffic shifts: (1) Microsoft Foundry rejects requests with `400`, and (2) during peak load, users see truncated claim summaries after `200 OK`. Diagnose both causes and specify the exact code/config fixes.

**Scenario 3 (Hard — Horizontally Scaled MCP `2026-07-28` Claims Gateway):**
Design `P3` across 12 stateless Kubernetes pods behind an API gateway serving 50 read-only tools and 5 mutating payout tools, with claimant OTP verification (`CLM-2002`) and 90-second fraud audits. Specify: (a) `server/discover` + `Mcp-Method`/`Mcp-Name` routing, (b) `Origin` + OAuth 2.1 (`RFC 8707`/`9207`/CIMD), (c) MRTR `input_required` + `requestState`, (d) `202 Accepted` audit polling, and (e) `tool_search` + `IdempotencyStore`.

---

### Answer key & distractor rationales

- **Q1: B.**
  - *Key evidence:* Mid-stream errors arrive as `event: error` after HTTP `200 OK`; parsers must treat them as failures (`SRC-012`).
  - *Distractors:* A serves truncated/corrupt output; C violates forward-compatibility (unknown events must be ignored); D hangs forever because `message_stop` is not sent after `error`.
  - *Principle:* Stream completion requires `message_stop` without `event: error`.

- **Q2: A.**
  - *Key evidence:* Anthropic `POST /v1/messages` does not honor `Idempotency-Key` (`SRC-005`).
  - *Distractors:* B is false (`uuid4()` generates unique 128-bit random UUIDs, not duplicates on retries—the risk is network retries re-sending the same request); C is false (`202 Accepted` is an async job status code for polling, not an automatic POST mutation replayer); D is false (`additionalProperties: False` is a JSON Schema validation constraint on unexpected input fields and does not disable HTTP retries).
  - *Principle:* Enforce mutation idempotency at the application gateway boundary.

- **Q3: C.**
  - *Key evidence:* `IdempotencyStore` hashes `(tool_name, payload)` and raises `IdempotencyConflictError` (`409`) when a key is reused with a different payload (`SRC-052`).
  - *Distractors:* A silently ignores a changed amount; B double-pays; D is for async jobs, not key conflicts.
  - *Principle:* Idempotency keys bind to an exact canonical request hash.

- **Q4: B.**
  - *Key evidence:* Deferring all tools returns `400` (`"All tools cannot be deferred"`, `SRC-017`).
  - *Distractors:* A is false (the API does not auto-un-defer a tool); C is false (it fails before model inference rather than switching to regex mode); D is false (the request is rejected with `400` rather than executing with zero latency).
  - *Principle:* Keep at least one core tool non-deferred (`defer_loading=False`).

- **Q5: C.**
  - *Key evidence:* Microsoft Foundry rejects PTC (`allowed_callers`), dynamic filtering, Agent Skills, and Files API with `400` (`SRC-013`).
  - *Distractors:* A and B support PTC on native Messages; D is local Python testing.
  - *Principle:* Validate cloud-provider feature parity in CI before routing traffic.

- **Q6: B.**
  - *Key evidence:* MCP `2026-07-28` introduces a stateless core with `server/discover` (`ttlMs`/`cacheScope`), `Mcp-Method`/`Mcp-Name` headers, and MRTR `input_required` (`SRC-046`).
  - *Distractors:* A describes legacy `2025-11-25`; C and D weaken security and contradict the spec.
  - *Principle:* Stateless discovery and explicit routing headers enable horizontal scaling.

- **Q7: A.**
  - *Key evidence:* MCP `2026-07-28` uses CIMD instead of deprecated DCR, and SEP-2577 deprecates Roots, Sampling, and Logging (`SRC-046`).
  - *Distractors:* B is false (OAuth 2.1 + CIMD replaces DCR, not Basic Auth, and SEP-2577 deprecates Roots, Sampling, and Logging rather than `tools/call`); C is false (MCP `2026-07-28` is stateless without sticky cookies, and OAuth 2.1 is required rather than deprecated); D is false (`FastMCP` is a legacy `mcp` v1.x server class renamed to `MCPServer` in v2, not an auth mechanism, and `server/discover` is newly introduced rather than deprecated).
  - *Principle:* Adopt CIMD and stateless server patterns; avoid deprecated SEP-2577 features.

- **Q8: B.**
  - *Key evidence:* `mcp` `2.3.0` uses `MCPServer`, `streamable_http_client`, and high-level `Client` (`SRC-047`).
  - *Distractors:* A uses legacy v1.x names; C and D are non-existent imports.
  - *Principle:* Use `mcp` v2.3.0+ symbol names in all new Python servers and tests.

- **Q9: B.**
  - *Key evidence:* Async Request-Reply uses `202 Accepted` with `Location` and `Retry-After` (`SRC-052`).
  - *Distractors:* A is false (`Idempotency-Key` is for mutation deduplication and `Mcp-Session-Id` is a legacy MCP v1 sticky session header, neither guides async polling); C is false (`Origin` is for DNS rebinding defense and `Cache-Control: no-store` disables caching, not polling); D is false (`X-Pre-Fill` and `Budget-Tokens` are fabricated headers unrelated to HTTP `202` async job polling).
  - *Principle:* Decouple long-running tool execution from synchronous HTTP request lifetimes.

- **Q10: A.**
  - *Key evidence:* Amershi et al. HAX `G10` ("Scope services when in doubt") motivates clarification/MRTR instead of guessing (`SRC-052`).
  - *Distractors:* B is false (`G19` does not exist in Amershi et al.'s 18 HAX guidelines, and hiding reasoning contradicts `G11` "Make clear why the system did what it did"); C is false (`G99` is fabricated, and disabling schema validation increases silent input corruption); D is false (`G0` is fabricated, and auto-approving payouts violates `G10` and mutating-tool safety).
  - *Principle:* Surface uncertainty and request missing user input before mutating state.

#### Scenario Rubrics
- **Scenario 1:** Risks: (1) unexpected fields injected via `additionalProperties: True`, (2) unauthorized payouts without `approval_token`, (3) double payouts on network retries without `idempotency_key`. Fixes: enforce `additionalProperties: False` in `validate_tool_input()`, require `valid_approval_tokens` check in `ClaimsToolGateway`, and require `idempotency_key` in `IdempotencyStore`.
- **Scenario 2:** (1) Foundry rejects `allowed_callers` / `code_execution_20250825` with `400` (`SRC-013`); fix by running `validate_ptc_and_cloud_parity()` and disabling PTC for `microsoft_foundry`. (2) `event: error` (`overloaded_error`) arrived after HTTP `200 OK` (`SRC-012`); fix by using `SSEStreamParser(raise_on_error=True)` and retrying only after discarding incomplete text.
- **Scenario 3:** (a) Stateless `server/discover` (`ttlMs`, `cacheScope`) + `Mcp-Method`/`Mcp-Name` gateway routing across 12 pods without `Mcp-Session-Id`; (b) `Origin` allowlist (`403` on mismatch) + OAuth 2.1 with `RFC 8707` `resource`, `RFC 9207` `iss`, and CIMD; (c) MRTR `resultType="input_required"` with opaque `requestState` for `CLM-2002` OTP verification; (d) `202 Accepted` + `Location` + `Retry-After` for 90s audits; (e) `tool_search` keeping `>= 1` non-deferred tool + `IdempotencyStore` & `approval_token` for the 5 mutating payout tools.
