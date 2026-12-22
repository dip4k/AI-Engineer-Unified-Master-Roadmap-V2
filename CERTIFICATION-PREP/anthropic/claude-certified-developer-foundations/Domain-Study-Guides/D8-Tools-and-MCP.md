# 🛠️ Domain 8: Tools and MCP (`10%`)

🎯 **Blueprint Target:** ~6 of 60 scored items (`CCDV-F` `v1.1`) · 🔑 **Named Skills (`v1.1`):** `Tool Design and Response Shaping`, `MCP Server Development and Integration`, `Capability Mechanism Selection` · 📚 **Core Modules:** [M05](../../../../05-TOOLS-API-AND-MCP/README.md), [M12](../../../../12-CODING-AGENTS-AND-AI-SDLC/README.md)

---

## 1. Exam Scope & Objective Coverage Map

Domain 8 accounts for **10%** (~6 scored items) of the Claude Certified Developer – Foundations (`CCDV-F` `v1.1`) exam. It tests whether you can design unambiguous tool schemas and shaped responses. You also need to build and secure Model Context Protocol (`MCP`) servers with the `mcp>=2.3.0` Software Development Kit (`SDK`). Finally, it tests choosing cleanly among built-in tools, custom tools, Skills, and MCP servers.

| Official Named Skill (`v1.1`) | Guide Sections | Scenario Practice | Artifact Diagnostics | Question Bank |
|---|---|---|---|---|
| **Tool Design and Response Shaping** | [Section 4.1](#41-tool-design-and-response-shaping), [Section 5.1](#51-hello-world-custom-tool-schema-with-strict-true-and-is_error-handling) | [Scenarios.md](../Scenario-Bank/Scenarios.md) | [Diagnostics.md](../Artifact-Diagnostics/Diagnostics.md) | [Questions.md](../Question-Bank/Questions.md) |
| **MCP Server Development and Integration** | [Section 3](#3-core-mental-model-tool-contracts-mcp-primitives-and-capability-selection), [Section 4.2](#42-mcp-server-development-and-integration-mcp230), [Section 5.2](#52-production-pattern-mcpserver-mcp230-with-shaped-responses-and-iserror-semantics) | [Scenarios.md](../Scenario-Bank/Scenarios.md) | [Diagnostics.md](../Artifact-Diagnostics/Diagnostics.md) | [Questions.md](../Question-Bank/Questions.md) |
| **Capability Mechanism Selection** | [Section 4.3](#43-capability-mechanism-selection-choosing-between-tools-mcp-skills-hooks-and-subagents), [Section 6](#6-decision-frameworks--constraint-flip-scenarios) | [Scenarios.md](../Scenario-Bank/Scenarios.md) | [Diagnostics.md](../Artifact-Diagnostics/Diagnostics.md) | [Questions.md](../Question-Bank/Questions.md) |

With the Domain 8 blueprint weights and named skills mapped out, the next step is checking the foundational API and schema concepts you need before diving into the core architecture.

---

## 2. Prerequisites & Exam Focus

Before studying Domain 8, be comfortable with Messages API `tool_use` / `tool_result` turns, JSON Schema (`additionalProperties: false`), and `stdio` vs. HTTP services. On `CCDV-F`, expect **exact SDK and protocol details**:
- **🔌 SDK & transport:** Use `MCPServer` (introduced in `mcp>=2.3.0` to replace `FastMCP`) and `streamable_http_client` for remote connections. Using the current `2.3.0` symbols ensures your server and client code match the `2026-07-28` MCP specification and avoid `ImportError` failures.
- **✅ Error casing:** Distinguish camelCase `isError` in MCP `CallToolResult` payloads from snake_case `is_error` in Messages API `tool_result` blocks. In both formats, a clean search that returns `0` matching records must report `false` so Claude does not treat an empty result as a failed call and retry endlessly.
- **📐 Schema & scale:** Enable `strict: true` alongside `additionalProperties: false` to enforce grammar-constrained decoding for tool arguments. When a catalog grows beyond 20–30 tools, pair `tool_search` with `defer_loading: true` so rarely used schemas stay out of the active prompt prefix until needed.
- **🔐 Security & design:** Protect remote HTTP MCP servers with OAuth 2.1 (`RFC 8707`, `RFC 9207`, `RFC 9728`, and Client ID Metadata Documents (`CIMD`)) plus strict `Origin` header validation, while treating third-party `ToolAnnotations` as untrusted UI hints. You will also need to choose cleanly among Built-In Tools, Custom App Tools, Skills, and MCP Servers based on sharing, process isolation, and external I/O needs.

---

## 3. Core Mental Model: Tool Contracts, MCP Primitives, and Capability Selection

Tools and Model Context Protocol (`MCP`) servers turn Claude from a text generator into an actionable system. Good tool engineering follows one principle: **make the right call obvious and cheap, and make failures recoverable**. Ambiguous parameter descriptions cause wrong arguments, unshaped 40-KB database dumps bloat context, and marking an empty search as an error traps Claude in retry loops.

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    LOCAL["Claude Code /\nLocal IDE"] -->|"stdio\n(Local Subprocess)"| MCPL["MCPServer (Local)"]
    REMOTE["Shared Enterprise\nClaude App"] -->|"Streamable HTTP\n(streamable_http_client)"| AUTH["OAuth 2.1 (RFC 8707\n/ 9207) + Origin Check"]
    AUTH --> MCPR["MCPServer (Remote)"]
```

This transport split sets the stage for the three core technical areas tested on the exam: designing reliable tool schemas, building secure MCP servers, and picking the right capability mechanism.

---

## 4. Concepts & Technical Deep Dives

### 4.1 Tool Design and Response Shaping

#### Schema and Description Craft
When Claude passes a customer's name into `order_id`, the fix belongs **in the tool schema and description**, not in a duplicate `lookup_by_name` tool or a vague system-prompt rule. Include three elements in every parameter description:
1. **Exact format:** State the expected pattern explicitly, such as `"Alphanumeric order ID matching ORD-<digits>"`, so the model knows what valid input looks like.
2. **Concrete example:** Provide a realistic sample value, such as `"such as 'ORD-10492'"`, to anchor formatting and delimiter conventions.
3. **Missing-argument instruction:** Tell the model what to do when data is absent, such as `"Never guess or pass a customer name; ask the user if missing."`, so it prompts the user instead of fabricating an argument.

```python
ORDER_LOOKUP_TOOL = {
    "name": "get_order_status",
    "description": "Look up an order by its exact order ID. Never pass a customer name.",
    "strict": True,  # Enables grammar-constrained decoding for tool arguments
    "input_schema": {
        "type": "object",
        "properties": {
            "order_id": {
                "type": "string",
                # Include format, concrete example, and missing-arg rule to prevent name-in-ID errors
                "description": "Alphanumeric order ID matching ORD-<digits> (e.g., 'ORD-10492'). Ask the user if missing.",
            }
        },
        "required": ["order_id"],
        "additionalProperties": False,  # Required when strict=True to reject unschema'd keys
    },
}
```

#### Response Shaping & Valid Empty Sets

- **✂️ Minimal fields:** Return only actionable fields Claude needs next (such as `order_id`, `status`, and `eta`). Never dump raw 50-KB database rows or verbose Hypertext Markup Language (`HTML`) pages into context.
- **🧭 Structured recovery errors:** On real failures, return an error category (`transient`, `validation`, `business`, or `permission`) and `isRetryable` so Claude knows whether to retry or ask the user.
- **🔤 Wire-format casing:** **MCP `CallToolResult` uses camelCase `isError: true`**, whereas **Messages API `tool_result` blocks use snake_case `is_error: true`**.

Crucially, a search that runs cleanly and finds **zero matching records** is a **valid empty set** (`isError: false, count: 0` in MCP or `is_error: false` in the Messages API), *not* an error. Marking an empty search result as an error tells the model the call failed and traps it in pointless retry loops.

```python
# INVALID: treating 0 matching rows as an error traps Claude in retry loops
# return {"isError": True, "error": "No orders found"}

# VALID: return a shaped empty set with isError: False
return {"matches": [], "count": 0, "isError": False}
```

**Why valid is better:** Returning `isError: False` with `count: 0` tells Claude that the query succeeded and no matching records exist. The agent can then answer the user or stop cleanly instead of retrying the same search repeatedly.

#### `tool_choice`, `strict: true`, and Tool-Set Bloat

During a multi-turn conversation, Claude pauses with `stop_reason == "tool_use"` whenever it needs a tool. Your application executes each requested `tool_use` block and appends the assistant turn. Next, append a user turn with matching `tool_result` blocks (`tool_use_id`, `content`, and snake_case `is_error`). Repeat this loop until `stop_reason == "end_turn"`. See [Domain 1](./D1-Agents-and-Workflows.md) for the full raw Messages API loop.

Control tool selection with `tool_choice`:
- **`"auto"`:** Let Claude decide whether to call a tool or respond directly with text.
- **`"any"`:** Force Claude to invoke at least one tool on this turn rather than replying with plain text.
- **`{"type": "tool", "name": "..."}`:** Force Claude to call the specific named tool you specify.
- **`"none"`:** Disable all tool calls for this turn so Claude can only output text.
- **`disable_parallel_tool_use: true`:** Restrict Claude to strictly one tool call per turn when sequential execution or rate limits require it.

> **⚠️ Thinking Compatibility Trap**
> Combining `"any"` or a forced tool with extended or adaptive thinking triggers **HTTP `400`** (use `"auto"` or `"none"`). Changing `tool_choice` mid-session also invalidates cached message blocks.

To guarantee schema-valid arguments, set `strict: true` (which requires `additionalProperties: false` on object schemas) and follow the tool-name regex `^[a-zA-Z0-9_-]{1,128}$` (MCP tools appear in Claude Code as `mcp__<server>__<action>`).

| Execution Location | Examples | Where It Runs & What You Own |
|---|---|---|
| **☁️ Server-Side Tools** | Anthropic hosts built-in capabilities such as `web_search` and `tool_search` (`tool_search_tool_regex_20251119` or `_bm25_20251119`). | These tools run on Anthropic's managed infrastructure within the same API turn, so no local handler is needed. |
| **🖥️ Client-Side Tools** | You implement custom `tool_use` functions in your application or connect external MCP server tools. | These tools run in your own application runtime or MCP server, where you handle validation, network calls, and returning `tool_result`. |

> **🛡️ Enforce Approval Boundaries in Code, Not Prompts**
> Keep read-only lookups (`get_order_status`) automatic, and gate mutating actions (`refund_order`, `delete_record`) in deterministic application code or `PreToolUse` hooks rather than prompt instructions. See [Domain 1](./D1-Agents-and-Workflows.md) and [Domain 7](./D7-Security-and-Safety.md) for `PreToolUse` hook enforcement.

Resist handing one agent dozens of overlapping tools. For example, `140` tools across five `MCP` servers can add `~48,000` input tokens per request and confuse selection between near-duplicates like two `search_listings` tools.
- **🎯 Target size:** Keep each specialist focused on **4–5 tools** so the model selects the right action reliably without wasting prefix tokens.
- **🗂️ Large catalogs (`> 20–30` tools):** Merge overlapping tools, prefix names with their service, and enable `tool_search` (`tool_search_tool_bm25_20251119` or `_regex_20251119`) with `defer_loading: true` on rarely used tools.

When a client-side tool raises an input validation error (such as receiving `"next Tuesday"` instead of an ISO date), never return a bare `"failed"` string or a full Python stack traceback. Return a `tool_result` with **`is_error: true`** and an **actionable message stating the expected format** (for example, `"Invalid date; expected YYYY-MM-DD"`) so Claude can self-correct and retry cleanly.

Key tool and MCP configuration properties follow strict rules:

- **`strict`:** Enables grammar-constrained tool argument decoding. It accepts `True` or `False` and requires `"additionalProperties": False` on every object in `input_schema`.
- **`defer_loading`:** Keeps rare tool schemas out of the active prompt prefix until `tool_search` discovers them. It accepts `True` or `False`, and you must leave at least one core tool non-deferred.
- **`isError` / `is_error`:** Signals whether a tool execution failed (`True`) or succeeded (`False`). MCP uses camelCase `isError`, whereas the Messages API uses snake_case `is_error`, and zero search hits must return `False`.
- **`mcp.run(transport=...)`:** Starts the `MCPServer` over local or remote transport. Use `"stdio"` for a local subprocess, or use `"streamable-http"` for a remote HTTP service secured with OAuth 2.1 and `Origin` header validation.

#### Built-In Exploration, 3-Stage Edit Fallback, and Config Files

In coding-agent workflows, explore in order: **`Glob`** (file paths) → **`Grep`** (symbols/text) → chunked **`Read`** → surgical **`Edit`**. Never retry the exact same failed `Edit` in a loop—use the **3-stage Edit Fallback Protocol**:
1. **Stage 1:** Try a surgical `Edit` with unique anchor text.
2. **Stage 2:** Expand the anchor to include more surrounding lines.
3. **Stage 3:** `Read` and `Write` the full file if anchoring still fails.

For Claude Code MCP scoping rules (team-shared `.mcp.json` with `${ENV_VAR}` expansion versus personal `~/.claude.json`), see [Domain 3: Claude Code](./D3-Claude-Code.md).

---

### 4.2 MCP Server Development and Integration (`mcp>=2.3.0`)

In the official MCP Python SDK (`mcp>=2.0.0` / `2.3.0`, aligning with MCP spec `2026-07-28`), `FastMCP` was **renamed to `MCPServer`** (`from mcp.server import MCPServer`), and `streamablehttp_client` was renamed to **`streamable_http_client`**.

#### Three MCP Primitives (and Who Controls Each)

Every MCP server exposes capabilities through three distinct primitives, each owned by a different participant in the loop. Knowing who triggers each primitive—the model, the host application, or the human user—is a frequent exam check:
- **Tools (Model-Controlled):** Tools are executable functions (such as `get_order_status` or `create_ticket`) that Claude chooses to invoke during reasoning.
- **Resources (Application-Controlled):** Resources are read-only data endpoints (such as `orders://schema` or log files) that your client application fetches and attaches to context.
- **Prompts (User-Controlled):** Prompts are reusable prompt templates saved on the server that a human user explicitly selects, such as through a slash command.

#### Transports, Local Testing, and Remote Security

Choose your MCP transport based on who needs to reach the server. For local Command-Line Interface (`CLI`) tools, Integrated Development Environment (`IDE`) extensions, and single-machine Claude Code workflows, use **`stdio`**, where the host spawns the server as an isolated local subprocess. Before wiring a new local server into Claude Code, inspect its `tools/list` output, schemas, and `isError` payloads interactively with the **MCP Inspector** (`npx @modelcontextprotocol/inspector`).

For shared enterprise services, deploy over **Streamable HTTP** (`streamable_http_client`), sending the `MCP-Protocol-Version: 2026-07-28` header on requests (note that the legacy dual-endpoint `HTTP+SSE` transport—`/sse` + `/messages` from `2024-11-05`—is formally deprecated).

Remote HTTP endpoints must be secured with **OAuth 2.1**:
1. **Challenge:** Unauthenticated calls return `HTTP 401` with a `WWW-Authenticate` header pointing to `RFC 9728` Protected Resource Metadata (`/.well-known/oauth-protected-resource`).
2. **Discovery & client ID:** The client pairs that metadata with `RFC 8414` Authorization Server Metadata and **Client ID Metadata Documents (`CIMD`)**, which replaced Dynamic Client Registration in `2026-07-28`.
3. **Token binding & issuer check:** The authorization flow uses `RFC 8707` Resource Indicators to bind tokens to the specific MCP server audience and `RFC 9207` Authorization Server Issuer Identification to verify the issuer.
4. **Origin protection:** Always enforce strict **`Origin` header validation** on the server to block Domain Name System (`DNS`) rebinding and Cross-Site Request Forgery (`CSRF`) attacks.

> ⚠️ **`ToolAnnotations` Trust Rule:** MCP `ToolAnnotations` (`title`, `readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint`—mapped to snake_case `read_only_hint`, `destructive_hint`, etc. in Python) are **purely advisory UI/agent hints**. Clients must treat annotations from third-party servers as **untrusted** and never rely on `readOnlyHint=True` as a security boundary instead of deterministic `PreToolUse` hooks ([Domain 1](./D1-Agents-and-Workflows.md), [Domain 7](./D7-Security-and-Safety.md)) or sandbox enforcement.

```python
# INVALID: legacy FastMCP import (renamed in mcp>=2.0.0) and returning isError=True on 0 search hits
from mcp.server.fastmcp import FastMCP

legacy_server = FastMCP("CatalogServer")

@legacy_server.tool()
def search_catalog_broken(query: str) -> dict[str, object]:
    """Misuse isError=True for an empty result, trapping Claude in retry loops."""
    matching_items = []
    if not matching_items:
        # Returning isError=True signals a tool failure rather than a valid empty search
        return {"matches": [], "isError": True}
    return {"matches": matching_items, "isError": False}


# VALID: modern MCPServer (mcp>=2.3.0) with advisory ToolAnnotations and isError=False on 0 hits
from mcp.server import MCPServer
from mcp.types import ToolAnnotations

catalog_server = MCPServer("CatalogServer")

@catalog_server.tool(
    title="Search Catalog",
    # ToolAnnotations are advisory UI/agent hints only—never rely on them as a security boundary
    annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False),
)
def search_catalog(query: str) -> dict[str, object]:
    """Read-only catalog search returning isError=False when zero records match."""
    matching_items = []
    # Return isError=False on 0 matches so Claude knows the query succeeded and stops cleanly
    return {"matches": matching_items, "count": len(matching_items), "isError": False}
```

**Why valid is better:** Using `from mcp.server import MCPServer` aligns with the `mcp>=2.3.0` SDK. Returning `isError=False` on zero matching rows tells Claude that the search succeeded. The model can then answer or stop instead of retrying repeatedly.

For full transport and security baselines, see the [MCP `2026-07-28` Specification](https://modelcontextprotocol.io/specification/2026-07-28), the [Official `mcp` Python SDK (`2.3.0`)](https://pypi.org/project/mcp/), and the Open Worldwide Application Security Project ([OWASP MCP Top 10](https://owasp.org/www-project-mcp-top-10/)).

> **Exam Perspective:** Remember the three MCP ownership boundaries: **Tools** are model-controlled, **Resources** are app-controlled, and **Prompts** are user-controlled. Use **`MCPServer`** (`mcp>=2.3.0`, not `FastMCP`). For remote servers, use **`streamable_http_client`** with OAuth 2.1 and `Origin` checks, and never trust `ToolAnnotations` as a security lock.

---

### 4.3 Capability Mechanism Selection: Choosing Between Tools, MCP, Skills, Hooks, and Subagents

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    NEED["New Agent Capability\nNeeded"] --> Q1{"Portable playbook with\nno external I/O?"}
    Q1 -->|Yes| SKILL["Use a Skill\n(SKILL.md)"]
    Q1 -->|No| Q2{"Standard Anthropic-\nhosted capability?"}
    Q2 -->|Yes| BUILTIN["Use Built-In Tool"]
    Q2 -->|No| Q3{"Shared across apps or\nmaintained separately?"}
    Q3 -->|Yes| MCP["Build an MCP Server\n(MCPServer)"]
    Q3 -->|No| CUSTOM["Define a Custom\nApp Tool"]
```

| Mechanism | Where It Lives | Who Maintains It | How Claude Discovers / Invokes It |
|---|---|---|---|
| **Built-In Tool** | It runs inside Anthropic's hosted runtime. | Anthropic builds and maintains the tool. | You enable it in API or SDK options, and Claude invokes it via standard `tool_use`. |
| **Custom App Tool** | It runs directly inside your application process. | Your application team owns and updates the implementation. | You pass it in the request `tools` list, and your handler executes it client-side. |
| **Skill (`SKILL.md`)** | It lives in a local or repository Markdown skill folder. | The application or workflow author writes and updates the instructions. | Claude loads it as procedural instructions when the task matches the skill description. |
| **MCP Server (`MCPServer`)** | It runs as a standalone local (`stdio`) or remote (Streamable HTTP) server. | A platform or service team maintains the server independently. | Claude discovers it via the MCP handshake (`tools/list`, `resources/list`) and calls it over MCP. |

> **Exam Perspective:** Choose a **Skill (`SKILL.md`)** for portable procedural instructions without external I/O. Choose a **Custom App Tool** for single-app logic. Build an **`MCPServer`** whenever live external data or actions must be shared across multiple clients, such as Claude Code, a Slack bot, and backend agents.

---

## 5. Progressive Worked Examples (Python 3.12+)

Now that you have seen how tool schemas, `MCPServer` primitives, and capability selection fit together, let us build both a single-app custom tool and a multi-client `MCPServer` in Python.

### 5.1 Hello World: Custom Tool Schema with `strict: true` and `is_error` Handling

Reusing `ORDER_LOOKUP_TOOL` from [Section 4.1](#41-tool-design-and-response-shaping), `build_tool_result` formats Messages API `tool_result` blocks with snake_case `is_error` (marking `0` matching rows as `is_error: False`):

```python
import json
from typing import Any


def build_tool_result(tool_use_id: str, order_id: str, db_rows: list[dict[str, str]]) -> dict[str, Any]:
    """Return a Messages API tool_result with snake_case is_error semantics."""
    if not order_id.startswith("ORD-"):
        return {
            "type": "tool_result",
            "tool_use_id": tool_use_id,
            "is_error": True,  # Messages API tool_result uses snake_case is_error
            "content": json.dumps({
                "category": "validation",
                "isRetryable": False,  # Tells Claude not to blindly retry invalid input
                "message": "Expected ORD-<digits>. Ask the user for a valid order ID.",
            }),
        }
    # 0 matching records is a valid empty set, NOT an error
    return {
        "type": "tool_result",
        "tool_use_id": tool_use_id,
        "is_error": False,
        "content": json.dumps({"count": len(db_rows), "orders": db_rows}),
    }
```

#### Sample Messages API `tool_use` -> `tool_result` Round-Trip

In a multi-turn Messages API loop, Claude pauses with `stop_reason: "tool_use"`, and your next `user` turn must echo every `tool_use.id` in a matching `tool_result` block:

```json
// Assistant response (stop_reason == "tool_use")
{
  "stop_reason": "tool_use",
  "content": [
    {"type": "tool_use", "id": "toolu_01N8", "name": "get_order_status", "input": {"order_id": "ORD-10492"}}
  ]
}

// Next user turn returned by your harness (0 hits -> snake_case is_error: false)
{
  "role": "user",
  "content": [
    {"type": "tool_result", "tool_use_id": "toolu_01N8", "is_error": false, "content": "{\"count\": 0, \"orders\": []}"}
  ]
}
```

### 5.2 Production Pattern: `MCPServer` (`mcp>=2.3.0`) with Shaped Responses and `isError` Semantics

When exposing the capability to multiple clients (Claude Code, Slack bot, internal dashboard), wrap it in `MCPServer` (`mcp>=2.3.0`) alongside Resources for read-only schemas and Prompts for user templates:

```python
import json
from mcp.server import MCPServer
from mcp.types import CallToolResult, TextContent

mcp = MCPServer("orders-service")

@mcp.resource("orders://schema")
def get_orders_schema() -> str:
    """Expose read-only order schema as an MCP Resource."""
    return json.dumps({"order_id": "ORD-<digits>", "statuses": ["processing", "shipped"]})

@mcp.prompt()
def investigate_order(order_id: str) -> str:
    """User-invoked prompt template for investigating a delayed order."""
    return f"Check status and Service Level Agreement (SLA) breaches for {order_id} using orders://schema."

@mcp.tool()
def search_orders(customer_id: str) -> CallToolResult:
    """Search orders by customer_id (e.g., 'CUST-884'). Returns minimal shaped fields."""
    if not customer_id.startswith("CUST-"):
        return CallToolResult(isError=True, content=[TextContent(type="text", text="Expected CUST-<digits>.")])
    matched: list[dict[str, str]] = []
    return CallToolResult(isError=False, content=[TextContent(type="text", text=json.dumps({"count": 0, "orders": matched}))])

if __name__ == "__main__":
    mcp.run(transport="streamable-http")  # Or "stdio" for local CLI/IDE processes
```

✅ **Remote deployment note:** When serving over Streamable HTTP (`streamable_http_client`), enforce **OAuth 2.1 (`RFC 9728` / `RFC 8707` / `RFC 9207`)** and strict **`Origin` header validation**.

### 5.3 Python MCP Client Integration (Streamable HTTP + Bearer Auth)

To connect a Python client to a remote `MCPServer` over Streamable HTTP, configure an `httpx.AsyncClient` with your OAuth 2.1 Bearer token and `MCP-Protocol-Version` header, pass it into `streamable_http_client`, and drive the session with `Client(transport)`:

```python
import httpx
from mcp import Client
from mcp.client.streamable_http import streamable_http_client

async def call_remote_orders_mcp(server_url: str, bearer_token: str) -> dict:
    """Initialize a remote MCP session, discover tools, and invoke search_orders."""
    headers = {"Authorization": f"Bearer {bearer_token}", "MCP-Protocol-Version": "2026-07-28"}
    async with httpx.AsyncClient(headers=headers, timeout=30.0) as http_client:
        transport = streamable_http_client(server_url, http_client=http_client)
        async with Client(transport) as client:
            tools = await client.list_tools()
            result = await client.call_tool("search_orders", {"customer_id": "CUST-884"})
            return {
                "available_tools": [t.name for t in tools.tools],
                "is_error": result.isError,
                "content": [b.text for b in result.content if hasattr(b, "text")],
            }
```

When parsing `CallToolResult`, inspect `result.isError` (camelCase in MCP) and forward snake_case `is_error` into Messages API `tool_result` blocks (matching every `ToolUseBlock.id` until `stop_reason == "end_turn"`). For the full `isError: true` structured recovery payload format, see [Section 4.1](#41-tool-design-and-response-shaping).

*(Note: If you use the low-level `mcp` session API instead of `Client(transport)`, unpack the transport context manager and pass `(read_stream, write_stream)` into `ClientSession(read_stream, write_stream)`.)*

### 5.4 TypeScript Parity (`@modelcontextprotocol/sdk`)

<details><summary>TypeScript parity snippet (<code>@modelcontextprotocol/sdk</code>)</summary>

```typescript
import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StreamableHTTPClientTransport } from "@modelcontextprotocol/sdk/client/streamableHttp.js";

// StreamableHTTPClientTransport replaces deprecated dual-endpoint HTTP+SSE transport
const transport = new StreamableHTTPClientTransport(new URL("https://mcp.internal/orders"), {
  // Pass OAuth 2.1 Bearer token bound to this MCP resource server (RFC 8707)
  requestInit: { headers: { Authorization: `Bearer ${process.env.MCP_TOKEN}` } },
});
const client = new Client({ name: "orders-ts-client", version: "1.0.0" });
await client.connect(transport);
const result = await client.callTool({ name: "search_orders", arguments: { customer_id: "CUST-884" } });
// result.isError === false on valid empty search sets
```

</details>

### 5.5 Scaling Large Catalogs (`tool_search` and `defer_loading`)

When your application exposes more than 20–30 tools, enable server-side `tool_search` (`tool_search_tool_bm25_20251119`) and mark specialist tools with `defer_loading: True` while keeping at least one core tool non-deferred:

```python
tools = [
    # Server-side tool_search discovers deferred tools on demand for large (>20-30) catalogs
    {"type": "tool_search_tool_bm25_20251119", "name": "tool_search_tool_bm25"},
    ORDER_LOOKUP_TOOL,  # Keep >= 1 non-deferred core tool in the active prefix
    {
        "name": "issue_refund",
        "description": "Issue a partial or full refund for a delivered order.",
        "defer_loading": True,  # Omit schema from initial prefix until tool_search selects it
        "input_schema": {
            "type": "object",
            "properties": {"order_id": {"type": "string"}},
            "required": ["order_id"],
            "additionalProperties": False,
        },
    },
]
```

For committing team-shared `stdio` MCP servers in Claude Code (`.mcp.json` with `${ENV_VAR}` secret expansion) versus personal servers (`~/.claude.json`), see [Domain 3: Claude Code](./D3-Claude-Code.md).

### 5.6 Hands-On Labs: Strict Schemas, MCPServer, and Tool-Search Exercises

Practice all Domain 8 mechanisms offline (zero API spend) with `unittest` verification in the Domain 8 notebook:

- **Lab 1: Capability Selection** ([D8-Tools-and-MCP-Practice.ipynb §1](../Notebooks/D8-Tools-and-MCP-Practice.ipynb))
  - *Prerequisites:* You need Python 3.12+ and `cert_diagnostics.py` to run this lab.
  - *Expected outcome:* You will classify four scenarios cleanly across Skill, Built-In Tool, Custom App Tool, and `MCPServer`.
- **Lab 2: `MCPServer` v2 & `isError`** ([D8-Tools-and-MCP-Practice.ipynb §2–§4](../Notebooks/D8-Tools-and-MCP-Practice.ipynb))
  - *Prerequisites:* You need `mcp>=2.3.0` and Python's built-in `unittest` module.
  - *Expected outcome:* You will register `@mcp.tool`, `@mcp.resource`, and `@mcp.prompt`, fix `isError` on zero hits versus timeouts, and select `stdio` versus `streamable_http`.
- **Lab 3: `tool_use` / `tool_result` + `strict: true`** ([D8-Tools-and-MCP-Practice.ipynb §4.2](../Notebooks/D8-Tools-and-MCP-Practice.ipynb))
  - *Prerequisites:* You need Python 3.12+ and `unittest`.
  - *Expected outcome:* You will validate `strict: true` (`additionalProperties: false`), the `is_error` snake_case round-trip, and the `tool_choice="any"` with thinking `400` guard.
- **Lab 4: Streamable HTTP Client & OAuth 2.1** ([D8-Tools-and-MCP-Practice.ipynb §4.3](../Notebooks/D8-Tools-and-MCP-Practice.ipynb))
  - *Prerequisites:* You need Python 3.12+ and `unittest`.
  - *Expected outcome:* You will simulate the `streamable_http_client` and `Client` flow while enforcing an `Origin` allowlist and `RFC 8707` audience validation.
- **Lab 5: `tool_search` (`defer_loading`)** ([D8-Tools-and-MCP-Practice.ipynb §4.4](../Notebooks/D8-Tools-and-MCP-Practice.ipynb))
  - *Prerequisites:* You need Python 3.12+ and `unittest`.
  - *Expected outcome:* You will assemble a `tool_search_tool_bm25_20251119` catalog that preserves at least one non-deferred tool while deferring 30 or more specialist tools.

Now that you have implemented both custom tools and `MCPServer` integrations in code, the next step is sharpening your ability to choose the right mechanism when project constraints change.

---

## 6. Decision Frameworks & Constraint-Flip Scenarios

### 6.1 Transport & Capability Quick Matrix

| Requirement | Best Choice | Why |
|---|---|---|
| You need a portable 6-step code-review checklist with no external I/O. | Choose a **Skill (`SKILL.md`)**. | A Skill adds zero process or network overhead because it provides pure procedural guidance. |
| You need a client-side helper used by only one application. | Choose a **Custom App Tool**. | A custom tool lives in-process, so no separate server deployment is needed. |
| You need a local developer CLI or IDE tool on one workstation. | Choose an **`MCPServer` (`stdio`)**. | A local `stdio` server runs as an isolated subprocess configured in `.mcp.json` or `~/.claude.json`. |
| You need a shared company-wide Jira or Customer Relationship Management (`CRM`) service. | Choose an **`MCPServer` (Streamable HTTP)**. | A Streamable HTTP server provides a multi-user remote service secured with OAuth 2.1 and an `Origin` header check. |

### 6.2 Constraint-Flip Scenarios: How Multi-App Reuse, Scale, or Determinism Flips the Mechanism

- **Flip 1 (Single App -> Multi-App):** A custom in-app CRM tool later needs to serve Claude Code, an internal Slack bot, and a web dashboard.
  - 🎯 *Decision:* Extract it into a **Streamable HTTP `MCPServer`** with **OAuth 2.1 (`RFC 8707`/`9207`)** and **`Origin` validation** instead of duplicating custom tool code across three repositories.
- **Flip 2 (Read-Only -> Mutating Tool):** An automatic `get_order_status` tool is paired with a new `refund_order` tool.
  - 🎯 *Decision:* Keep `get_order_status` automatic, but gate `refund_order` behind **explicit human approval** or a deterministic `PreToolUse` policy check.
- **Flip 3 (Large Tool Catalog):** A specialist agent grows from 4 tools to 45 overlapping tools and begins picking the wrong tool.
  - 🎯 *Decision:* Split into focused specialists with **4–5 tools each**, or enable **`tool_search`** (`tool_search_tool_regex_20251119` / `_bm25_20251119`) instead of stuffing all 45 schemas into every request.

Even with the right mechanism selected, small schema or transport mistakes can cause infinite retries, HTTP `400` errors, or security gaps—let us look at how to diagnose them quickly.

---

## 7. Failure Modes & Troubleshooting

- **`ImportError` on `FastMCP` or `streamablehttp_client`**
  - *Likely cause:* The code uses legacy `mcp` `1.x` names against `mcp>=2.0.0` or `2.3.0`.
  - *Evidence to inspect:* Check `pip show mcp` and the import traceback.
  - *Correct diagnosis:* `FastMCP` was renamed to `MCPServer`, and `streamablehttp_client` was renamed to `streamable_http_client`.
  - *Recommended fix:* Update your imports to `from mcp.server import MCPServer` and `streamable_http_client`.
  - *Exam trap:* Avoid downgrading to `mcp 1.x` instead of adopting the `2.3.0` symbol names.
- **HTTP `400` when using `tool_choice="any"`**
  - *Likely cause:* Extended or adaptive thinking is enabled alongside `tool_choice="any"` or a forced tool.
  - *Evidence to inspect:* Inspect the request payload for both `thinking` and `tool_choice`.
  - *Correct diagnosis:* Thinking modes only support `tool_choice="auto"` or `"none"`.
  - *Recommended fix:* Set `tool_choice="auto"`, or disable thinking if a forced tool call is required.
  - *Exam trap:* Do not assume `tool_choice="any"` works together with extended or adaptive thinking.
- **Claude loops infinitely retrying a search tool**
  - *Likely cause:* The tool returns `isError: true` or `is_error: true` when zero records match.
  - *Evidence to inspect:* Inspect the `tool_result` payload returned for an empty search.
  - *Correct diagnosis:* The model treats `isError: true` as a failed call and keeps retrying.
  - *Recommended fix:* Return `isError: false` (`is_error: false` in the Messages API) with `count: 0`.
  - *Exam trap:* Never treat zero matching search hits as an error condition.
- **Claude passes a customer name into `order_id`**
  - *Likely cause:* The schema lacks an exact format, concrete example, or missing-argument instruction.
  - *Evidence to inspect:* Inspect the tool `input_schema` and parameter `description`.
  - *Correct diagnosis:* The parameter description is ambiguous about the expected identifier format.
  - *Recommended fix:* Add the exact format (`ORD-<digits>`), a concrete example (`'ORD-10492'`), and an instruction to ask the user if the value is missing.
  - *Exam trap:* Do not add a duplicate `get_order_by_name` tool, because doing so causes tool-set bloat.
- **Remote MCP server vulnerable to CSRF / DNS rebinding**
  - *Likely cause:* The Streamable HTTP endpoint does not validate the incoming `Origin` header.
  - *Evidence to inspect:* Inspect the HTTP middleware and server request logs.
  - *Correct diagnosis:* Browser requests are accepted without `Origin` header validation.
  - *Recommended fix:* Enforce strict `Origin` header validation alongside OAuth 2.1 (`RFC 8707` and `RFC 9207`).
  - *Exam trap:* Do not rely on `localhost` binding alone without enforcing `Origin` header checks.

Once you can spot those failure modes in logs and payloads, review the side-by-side pairs below that exam questions frequently use as distractors.

---

## 8. What Candidates Commonly Confuse

| Concept A | Concept B | Difference | How to identify in a scenario | Memory aid |
|---|---|---|---|---|
| **Valid Empty Set** | **Structured Recovery Error** | A query returning zero matching rows succeeds with `isError: false` and `count: 0`, whereas invalid input or a transient outage fails with `isError: true` and an error category. | The scenario shows Claude retrying a search five times when no matching records exist. | Returning zero matching records is still a successful query, so always set `isError: false`. |

For additional Domain 8 look-alike pairs (`isError` vs. `is_error`, `MCPServer` vs. `FastMCP`, Capability Mechanism Selection, and `ToolAnnotations` vs. `PreToolUse`), see [Exam Distractors & Look-Alikes](../Cheat-Sheets/Exam-Distractors-and-Lookalikes.md#domain-8-tools--mcp-10). For `.mcp.json` vs. `~/.claude.json` scoping, see [Domain 3: Claude Code](./D3-Claude-Code.md).

To lock these distinctions into memory, test yourself on the active recall drills and teach-back prompts below before checking the answer key.

---

## 9. Active Recall, Flashcards & Teach-Back Prompts

🧠 **Active Recall Check:** Try answering all prompts *before* checking the Answer Key below.

1. **Active Recall:** In `mcp>=2.3.0`, what replaced `FastMCP` and `streamablehttp_client`?
2. **Schema Drill:** Your `search_customers` tool returns `isError: true` whenever 0 customers match a query, causing Claude to retry the same search in a loop. Why does this happen, and what should you return instead?
3. **Config & Security Drill:** Where should a team commit shared MCP server definitions (using `${ENV_VAR}`), where do personal local servers live, and what two security controls protect a remote Streamable HTTP MCP server?
4. **Teach-Back Prompt:** Explain in 3–4 plain sentences why adding a second `get_order_by_name` tool when Claude passes a name into `order_id` is usually the wrong fix, and what you should do instead.

### Active Recall Answer Key

1. **SDK renames (`mcp>=2.0.0`/`2.3.0`):** `FastMCP` became **`MCPServer`** (`from mcp.server import MCPServer`), and `streamablehttp_client` became **`streamable_http_client`**.
2. **Empty set vs. error:** Marking 0 hits as `isError: true` signals a failed call, prompting Claude to retry. Return **`isError: false`** (`is_error: false` in Messages API) with `{"count": 0, "results": []}`.
3. **Config & remote security:** Commit team servers in **`.mcp.json`** (`${ENV_VAR}`), keep personal servers in **`~/.claude.json`**, and secure remote Streamable HTTP servers with **OAuth 2.1 (`RFC 8707`/`9207`)** and strict **`Origin` header validation**.
4. **Schema craft over tool bloat:** Adding redundant overlapping tools increases input token spend and degrades tool-selection accuracy (tool-set bloat), especially if name lookup isn't supported. Instead, sharpen `order_id`'s schema/description with exact format (`ORD-<digits>`), a concrete example (`'ORD-10492'`), a missing-argument rule (`"ask the user if missing"`), and a structured recovery error.

Use your performance on those recall prompts to check off the mastery criteria below and target any remaining weak spots.

---

## 10. Mastery Checklist & Remediation

- [ ] I write tool schemas with `strict: true` and `additionalProperties: false`, include format, example, and missing-argument rules, shape minimal responses, and distinguish `isError: false` (`0` hits) from structured recovery errors *(if missed, review [Section 4.1](#41-tool-design-and-response-shaping))*.
- [ ] I know `tool_choice` modes (and the `"any"` with thinking `400` trap), limit specialists to 4–5 tools (or `tool_search`), and use `.mcp.json` vs. `~/.claude.json` correctly *(if missed, review [Section 4.1](#41-tool-design-and-response-shaping))*.
- [ ] I build `MCPServer` (`mcp>=2.3.0`) with Tools, Resources, and Prompts, pick `stdio` vs. `streamable_http_client`, and secure remote MCP with OAuth 2.1 (`RFC 8707` and `RFC 9207`) and `Origin` header checks *(if missed, review [Section 4.2](#42-mcp-server-development-and-integration-mcp230))*.
- [ ] I choose cleanly among Built-In Tools, Custom App Tools, Skills (`SKILL.md`), and MCP Servers *(if missed, review [Section 4.3](#43-capability-mechanism-selection-choosing-between-tools-mcp-skills-hooks-and-subagents))*.

---

## 11. Sources & Version Notes

*Verified `2026-12-01` against `CCDV-F` `v1.1` and `RESEARCH/SOURCE-LEDGER.md`.*

- **Official requirement (`CCDV-F` `v1.1`):** The [Exam Blueprint](../Exam-Blueprint.md) defines the 10% domain weight and three named skills (`Tool Design and Response Shaping`, `MCP Server Development and Integration`, and `Capability Mechanism Selection`), alongside [Anthropic Academy](https://academy.claude.com).
- **Officially documented behavior:**
  - The [Model Context Protocol Specification (`2026-07-28`)](https://modelcontextprotocol.io/specification/2026-07-28) defines OAuth 2.1 with `RFC 8707`, `RFC 9207`, and `Origin` header validation.
  - The [Official MCP Python SDK (`mcp` `2.3.0`)](https://pypi.org/project/mcp/) documents `MCPServer`, `streamable_http_client`, and `Client`.
  - The [OWASP MCP Top 10](https://owasp.org/www-project-mcp-top-10/) outlines the security baseline for MCP servers and clients.
  - The [Structured Outputs Documentation](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) explains `strict: true` schema enforcement.
  - The [Building Effective Agents Guide](https://www.anthropic.com/engineering/building-effective-agents) covers agent tool design and `tool_search`.
- **Engineering best practice:** Limit each specialist to 4–5 focused tools, return minimal shaped tool payloads, and follow the 3-stage `Edit` Fallback Protocol.
