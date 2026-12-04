# 🛠️ Domain 8: Tools and MCP (`10%`)

🎯 **Blueprint Target:** ~6 of 60 scored items (`CCDV-F` `v1.1`) · 🔑 **Named Skills (`v1.1`):** `Tool Design and Response Shaping`, `MCP Server Development and Integration`, `Capability Mechanism Selection` · 📚 **Core Modules:** [M05](../../../../05-TOOLS-API-AND-MCP/README.md), [M12](../../../../12-CODING-AGENTS-AND-AI-SDLC/README.md)

---

## 1. Exam Scope & Objective Coverage Map

Domain 8 accounts for **10%** (~6 scored items) of the Claude Certified Developer – Foundations (`CCDV-F` `v1.1`) exam. It tests whether you design unambiguous tool schemas and shaped responses, build and secure Model Context Protocol (`MCP`) servers using the `mcp>=2.3.0` Software Development Kit (`SDK`), and choose cleanly among built-in tools, custom tools, Skills, and MCP servers.

| Official Named Skill (`v1.1`) | Guide Sections | Scenario Practice | Artifact Diagnostics | Question Bank |
|---|---|---|---|---|
| **Tool Design and Response Shaping** | [Section 4.1](#41-tool-design-and-response-shaping), [Section 5.1](#51-hello-world-custom-tool-schema-with-strict-true-and-is_error-handling) | [Scenarios.md](../Scenario-Bank/Scenarios.md) | [Diagnostics.md](../Artifact-Diagnostics/Diagnostics.md) | [Questions.md](../Question-Bank/Questions.md) |
| **MCP Server Development and Integration** | [Section 3](#3-core-mental-model-tool-contracts-mcp-primitives-and-capability-selection), [Section 4.2](#42-mcp-server-development-and-integration-mcp230), [Section 5.2](#52-production-pattern-mcpserver-mcp230-with-shaped-responses-and-iserror-semantics) | [Scenarios.md](../Scenario-Bank/Scenarios.md) | [Diagnostics.md](../Artifact-Diagnostics/Diagnostics.md) | [Questions.md](../Question-Bank/Questions.md) |
| **Capability Mechanism Selection** | [Section 4.3](#43-capability-mechanism-selection-choosing-between-tools-mcp-skills-hooks-and-subagents), [Section 6](#6-decision-frameworks--constraint-flip-scenarios) | [Scenarios.md](../Scenario-Bank/Scenarios.md) | [Diagnostics.md](../Artifact-Diagnostics/Diagnostics.md) | [Questions.md](../Question-Bank/Questions.md) |

With the Domain 8 blueprint weights and named skills mapped out, the next step is checking the foundational API and schema concepts you need before diving into the core architecture.

---

## 2. Prerequisites & Architect-to-Developer Transfer

Before studying Domain 8, you should be comfortable with:
- The Messages Application Programming Interface (`API`) `tool_use` and `tool_result` turn cycle.
- JavaScript Object Notation (`JSON`) Schema basics (`type`, `properties`, `required`, `additionalProperties`).
- Standard Input/Output (`stdio`) subprocesses versus Hypertext Transfer Protocol (`HTTP`) services in Python 3.12+.

### 2.1 Architect Foundations Knowledge That Transfers

If you have already studied **Claude Certified Architect (`CCAR-P`)**, three core mental models transfer directly to `CCDV-F`:
- **Tool Design Principles:** Writing unambiguous descriptions, shaping minimal actionable responses (never dumping 50-KB raw rows), and separating valid empty search sets from operational failures.
- **MCP Primitives:** Understanding the three Model Context Protocol (`MCP`) primitives and who controls each—**Tools** (model-controlled), **Resources** (application-controlled), and **Prompts** (user-controlled).
- **Capability Selection:** Deciding cleanly among Built-In Tools (vendor-hosted), Custom App Tools (single-app logic), Skills (`SKILL.md` procedural playbooks with no external input/output (`I/O`)), and MCP Servers (shared external connectors).

### 2.2 Developer-Specific Knowledge Gaps

`CCDV-F` goes beyond architecture diagrams and tests exact SDK signatures, wire formats, and security controls:
- **`MCPServer` v2 (`mcp>=2.3.0`):** `FastMCP` was renamed to `MCPServer` (`from mcp.server import MCPServer`), and `streamablehttp_client` was renamed to `streamable_http_client` alongside the high-level `Client` (`initialize()`, `list_tools()`, `call_tool()`).
- **Casing & Error Semantics:** MCP `CallToolResult` uses camelCase **`isError`**, whereas Messages API `tool_result` blocks use snake_case **`is_error`**—and `0` search hits must return `false` in both.
- **Schema & `tool_choice` Constraints:** `strict: true` requires `additionalProperties: false` on object schemas, and combining `tool_choice="any"` (or a forced tool) with extended/adaptive thinking triggers **HTTP `400`**.
- **Remote MCP Security:** Streamable HTTP endpoints require **Open Authorization (`OAuth`) 2.1** (Request for Comments `RFC 8707` Resource Indicators, `RFC 9207` Issuer Identification, and `RFC 9728` Protected Resource Metadata) plus strict **`Origin` header validation** to prevent Domain Name System (`DNS`) rebinding and Cross-Site Request Forgery (`CSRF`).
- **Catalog Scaling (`tool_search`):** Large tool catalogs (>20–30 tools) require splitting into 4–5 tool specialists or enabling `tool_search` (`tool_search_tool_regex_20251119` / `_bm25_20251119`) with `defer_loading: true`.

Once you know where the developer-specific SDK and protocol rules sit, you can anchor them to a single mental model for how local and remote tools connect to Claude.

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
1. **Exact format:** e.g., `"Alphanumeric order ID matching ORD-<digits>"`.
2. **Concrete example:** e.g., `"such as 'ORD-10492'"`.
3. **Missing-argument instruction:** e.g., `"Never guess or pass a customer name; ask the user if missing."`

```python
lookup_order_tool = {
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

Tools should return only the minimal, actionable fields Claude needs for the next step—such as `order_id`, `status`, and `eta`—rather than dumping raw 50-KB database rows or verbose Hypertext Markup Language (`HTML`) pages into the context window. When a tool genuinely fails, return a structured recovery payload with an error category (`transient`, `validation`, `business`, or `permission`) and an `isRetryable` flag so Claude knows whether to retry or ask the user for help. Pay close attention to the wire-format casing difference: **MCP `CallToolResult` uses camelCase `isError: true`**, whereas **Messages API `tool_result` blocks use snake_case `is_error: true`**.

Crucially, a search that runs cleanly and finds **zero matching records** is a **valid empty set** (`isError: false, count: 0` in MCP or `is_error: false` in the Messages API), *not* an error. Marking an empty search result as an error tells the model the call failed and traps it in pointless retry loops.

```python
# INVALID: treating 0 matching rows as an error traps Claude in retry loops
# return {"isError": True, "error": "No orders found"}

# VALID: return a shaped empty set with isError: False
return {"matches": [], "count": 0, "isError": False}
```

**Why valid is better:** Returning `isError: False` with `count: 0` tells Claude the query succeeded and no matching records exist, so the agent can answer the user or stop cleanly instead of retrying the same search repeatedly.

#### `tool_choice`, `strict: true`, and Tool-Set Bloat

During a multi-turn conversation, whenever Claude returns `stop_reason == "tool_use"`, your application executes each requested `tool_use` block, appends the assistant turn and a user turn containing matching `tool_result` blocks (`tool_use_id`, `content`, and snake_case `is_error`), and repeats until `stop_reason == "end_turn"` (see [Domain 1](./D1-Agents-and-Workflows.md) for the full raw Messages API loop).

You control how Claude selects tools with `tool_choice`: `"auto"` lets the model decide, `"any"` forces it to call at least one tool, `{"type": "tool", "name": "..."}` forces a specific tool, and `"none"` disables tool calls (add `disable_parallel_tool_use: true` when steps must run strictly one per turn). Be careful with extended or adaptive thinking: combining `"any"` or a forced tool with thinking triggers **HTTP `400`** (use `"auto"` or `"none"`), and changing `tool_choice` mid-session invalidates cached message blocks.

To guarantee schema-valid arguments, set `strict: true` (which requires `additionalProperties: false` on object schemas) and follow the tool-name regex `^[a-zA-Z0-9_-]{1,128}$` (MCP tools appear in Claude Code as `mcp__<server>__<action>`).

Understanding where a tool executes is equally important for latency and security. **Server-side tools**—such as Anthropic's hosted `web_search` or `tool_search` (`tool_search_tool_regex_20251119` / `_bm25_20251119`)—run on Anthropic's managed infrastructure within the same API turn, so your application does not write a local handler for them. By contrast, **client-side tools**—your custom `tool_use` functions and connected MCP tools—execute inside your own application runtime or connected MCP server, meaning your code is responsible for argument validation, network calls, and returning `tool_result`.

Because client-side tools execute in your environment, **approval boundaries must be enforced at the application tool-execution boundary, not by polite prompt pleas**. Asking Claude in a system prompt to "please confirm before issuing a refund" is non-deterministic and can be bypassed by prompt injection or model drift. Instead, keep read-only lookups (`get_order_status`) automatic, and gate mutating or high-impact actions (`refund_order`, `delete_record`) with deterministic code checks: either pause at your application's tool-execution handler for explicit human approval, or intercept the call with a deterministic `PreToolUse` hook (returning exit code `2` or `on_failure="block"` in the Claude Agent SDK) before any side effect runs.

Finally, resist the urge to hand a single agent dozens of overlapping tools. Extra tool schemas consume input tokens on every turn and degrade selection accuracy. Keep each specialist focused on **4–5 tools**, or—when a large catalog (>20–30 tools) is unavoidable—enable `tool_search` (`tool_search_tool_bm25_20251119` or `_regex_20251119`) with `defer_loading: true` on specialist tools while keeping at least one non-deferred tool available.

| Tool / MCP Property | What It Means | Accepted Values / Rule |
|---|---|---|
| `strict` | Enables grammar-constrained tool argument decoding. | `True` or `False` (requires `"additionalProperties": False` on every object in `input_schema`). |
| `defer_loading` | Keeps rare tool schemas out of the active prefix until discovered by `tool_search`. | `True` or `False` (leave at least one core tool non-deferred). |
| `isError` / `is_error` | Signals whether a tool execution failed (`True`) or succeeded (`False`). | MCP uses camelCase `isError`; Messages API uses snake_case `is_error` (`0` search hits = `False`). |
| `mcp.run(transport=...)` | Starts the `MCPServer` over local or remote transport. | `"stdio"` (local subprocess) or `"streamable-http"` (remote HTTP + OAuth 2.1 + `Origin` check). |

#### Built-In Exploration, 3-Stage Edit Fallback, and Config Files

In coding-agent workflows, prefer built-in exploration tools in order: use `Glob` to locate file names and paths, `Grep` to search text or symbols inside files, and chunked `Read` before making surgical `Edit` calls. Because `Edit` requires unique anchor text, never retry the exact same failed `Edit` in a loop; instead, follow the **3-stage Edit Fallback Protocol**: (1) try `Edit`, (2) expand the unique anchor lines, and (3) `Read` + `Write` the full file if anchoring still fails.

For MCP configuration in Claude Code, commit team-shared servers in the repository's **`.mcp.json`** file using `${ENV_VAR}` secret expansion so API keys are never hardcoded in Git, and keep personal or experimental local servers in **`~/.claude.json`**.

---

### 4.2 MCP Server Development and Integration (`mcp>=2.3.0`)

In the official MCP Python SDK (`mcp>=2.0.0` / `2.3.0`, aligning with MCP spec `2026-07-28`), `FastMCP` was **renamed to `MCPServer`** (`from mcp.server import MCPServer`), and `streamablehttp_client` was renamed to **`streamable_http_client`**.

#### Three MCP Primitives (and Who Controls Each)

Every MCP server exposes capabilities through three distinct primitives, each owned by a different participant in the loop. Knowing who triggers each primitive—the model, the host application, or the human user—is a frequent exam check:
- **Tools (Model-Controlled):** Executable functions that Claude decides to invoke during reasoning (such as `get_order_status` or `create_ticket`).
- **Resources (Application-Controlled):** Read-only data endpoints exposed by the server (such as `orders://schema` or log files) that your client application fetches and attaches to context.
- **Prompts (User-Controlled):** Reusable prompt templates saved on the server that a human user explicitly selects (for example, via a slash command).

#### Transports, Local Testing, and Remote Security

Choose your MCP transport based on who needs to reach the server. For local Command-Line Interface (`CLI`) tools, Integrated Development Environment (`IDE`) extensions, and single-machine Claude Code workflows, use **`stdio`**, where the host spawns the server as an isolated local subprocess. Before wiring a new local server into Claude Code, inspect its `tools/list` output, schemas, and `isError` payloads interactively with the **MCP Inspector** (`npx @modelcontextprotocol/inspector`).

For shared enterprise services, deploy over **Streamable HTTP** (`streamable_http_client`), sending the `MCP-Protocol-Version: 2026-07-28` header on requests (note that the legacy dual-endpoint `HTTP+SSE` transport—`/sse` + `/messages` from `2024-11-05`—is formally deprecated).

Remote HTTP endpoints must be secured with **OAuth 2.1**. On an unauthenticated call, the server returns `HTTP 401` with a `WWW-Authenticate` header pointing to `RFC 9728` Protected Resource Metadata (`/.well-known/oauth-protected-resource`), which pairs with `RFC 8414` Authorization Server Metadata, **Client ID Metadata Documents (`CIMD`)** (replacing Dynamic Client Registration in `2026-07-28`), `RFC 8707` Resource Indicators (binding tokens to the specific MCP server audience), and `RFC 9207` Authorization Server Issuer Identification. Always enforce strict **`Origin` header validation** on the server to block `DNS` rebinding and `CSRF` attacks.

> ⚠️ **`ToolAnnotations` Trust Rule:** MCP `ToolAnnotations` (`title`, `readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint`—mapped to snake_case `read_only_hint`, `destructive_hint`, etc. in Python) are **purely advisory UI/agent hints**. Clients must treat annotations from third-party servers as **untrusted** and never rely on `readOnlyHint=True` as a security boundary instead of deterministic `PreToolUse` hooks or sandbox enforcement.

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

**Why valid is better:** Using `from mcp.server import MCPServer` aligns with the `mcp>=2.3.0` SDK, and returning `isError=False` on zero matching rows tells Claude the search succeeded so it can answer or stop instead of retrying repeatedly.

For full transport and security baselines, see the [MCP `2026-07-28` Specification](https://modelcontextprotocol.io/specification/2026-07-28), the [Official `mcp` Python SDK (`2.3.0`)](https://pypi.org/project/mcp/), and the Open Worldwide Application Security Project ([OWASP MCP Top 10](https://owasp.org/www-project-mcp-top-10/)).

> **Exam Perspective:** Remember the three MCP ownership boundaries (**Tools** = model-controlled, **Resources** = app-controlled, **Prompts** = user-controlled), use **`MCPServer`** (`mcp>=2.3.0`, not `FastMCP`) and **`streamable_http_client`** with OAuth 2.1 + `Origin` checks for remote servers, and never trust `ToolAnnotations` as a security lock.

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
| **Built-In Tool** | Anthropic-hosted runtime | Anthropic | Enabled in API/SDK options; invoked via standard `tool_use` |
| **Custom App Tool** | Inside your application process | Your app team | Passed in request `tools` list; executed client-side by your handler |
| **Skill (`SKILL.md`)** | Local/repo markdown skill folder | App/workflow author | Loaded as procedural instructions when task matches skill description |
| **MCP Server (`MCPServer`)** | Standalone local (`stdio`) or remote (`Streamable HTTP`) server | Platform / service team | Discovered via MCP handshake (`tools/list`, `resources/list`) and called over MCP |

> **Exam Perspective:** Choose a **Skill (`SKILL.md`)** for portable procedural instructions without external I/O, a **Custom App Tool** for single-app logic, and an **`MCPServer`** whenever live external data or actions must be shared across multiple clients (e.g., Claude Code, Slack bot, and backend agents).

---

## 5. Progressive Worked Examples (Python 3.12+)

Now that you have seen how tool schemas, `MCPServer` primitives, and capability selection fit together, let us build both a single-app custom tool and a multi-client `MCPServer` in Python.

### 5.1 Hello World: Custom Tool Schema with `strict: true` and `is_error` Handling

In the Messages API, set `strict: true` and `additionalProperties: false` to guarantee schema-valid arguments, and use snake_case `is_error` in `tool_result` blocks (marking 0 search hits as `is_error: false`).

```python
import json
from typing import Any

ORDER_LOOKUP_TOOL: dict[str, Any] = {
    "name": "get_order_status",
    "description": (
        "Look up a customer order by its exact order ID. "
        "Never pass a customer name; ask the user if the order ID is missing."
    ),
    "strict": True,  # Enforces schema compliance at token-generation time
    "input_schema": {
        "type": "object",
        "properties": {
            "order_id": {
                "type": "string",
                "description": "Alphanumeric order ID matching ORD-<digits>, e.g., 'ORD-10492'.",
            }
        },
        "required": ["order_id"],
        "additionalProperties": False,  # Required by strict=True to block hallucinated keys
    },
}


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

✅ **Why this works & edge cases:**
- `strict: true` + `additionalProperties: false` prevents Claude from inventing extra keys.
- Returning `is_error: False` with `{"count": 0, "orders": []}` prevents retry loops when an order simply does not exist.

### 5.2 Production Pattern: `MCPServer` (`mcp>=2.3.0`) with Shaped Responses and `isError` Semantics

When exposing the capability to multiple clients (Claude Code, Slack bot, internal dashboard), wrap it in `MCPServer` (`mcp>=2.3.0`) using camelCase `isError` in MCP tool results (`CallToolResult`) alongside Resources for read-only schemas.

```python
from mcp.server import MCPServer
from mcp.types import CallToolResult, TextContent
import json

# MCPServer replaces legacy FastMCP in mcp>=2.3.0
mcp = MCPServer("orders-service")


@mcp.resource("orders://schema")
def get_orders_schema() -> str:
    """Expose read-only order schema as an MCP Resource."""
    return json.dumps({"order_id": "ORD-<digits>", "statuses": ["processing", "shipped", "delivered"]})


@mcp.prompt()
def investigate_order(order_id: str) -> str:
    """User-invoked prompt template for investigating a delayed order."""
    return f"Check status and Service Level Agreement (SLA) breaches for {order_id} using orders://schema."


@mcp.tool()
def search_orders(customer_id: str) -> CallToolResult:
    """Search orders by customer_id (e.g., 'CUST-884'). Returns minimal shaped fields."""
    if not customer_id.startswith("CUST-"):
        return CallToolResult(
            isError=True,  # MCP uses camelCase isError
            content=[TextContent(type="text", text=json.dumps({
                "category": "validation",
                "isRetryable": False,  # Signals that retrying without new user input will fail
                "action": "Provide customer_id matching CUST-<digits>.",
            }))],
        )

    # Simulated DB lookup returning 0 hits cleanly
    matched: list[dict[str, str]] = []
    return CallToolResult(
        isError=False,  # Valid empty set is NOT an error
        content=[TextContent(type="text", text=json.dumps({"count": len(matched), "orders": matched}))],
    )


if __name__ == "__main__":
    # Use transport="stdio" for local IDE/CLI processes, or "streamable-http" for shared remote services
    mcp.run(transport="streamable-http")
```

✅ **Why this works & edge cases:**
- Uses `from mcp.server import MCPServer` (not legacy `FastMCP`).
- Exposes all three MCP primitives: read-only metadata (`@mcp.resource`), user-invoked templates (`@mcp.prompt`), and executable actions (`@mcp.tool`).
- When deploying this server remotely over Streamable HTTP (`streamable_http_client`), enforce **OAuth 2.1 (`RFC 9728` / `RFC 8707` / `RFC 9207`)** and strict **`Origin` header validation**.

### 5.3 Python MCP Client Integration (Streamable HTTP + Bearer Auth)

To connect a Python client to a remote `MCPServer` over Streamable HTTP, pass an `httpx.AsyncClient` configured with your OAuth 2.1 Bearer token and `MCP-Protocol-Version` header into `streamable_http_client`, then drive the session with the high-level `Client(transport)` context manager:

```python
import httpx
from mcp import Client
from mcp.client.streamable_http import streamable_http_client


async def call_remote_orders_mcp(server_url: str, bearer_token: str) -> dict:
    """Initialize a remote MCP session, discover tools, and invoke search_orders."""
    async with httpx.AsyncClient(
        headers={
            # Remote Streamable HTTP endpoints require OAuth 2.1 Bearer auth and protocol version header
            "Authorization": f"Bearer {bearer_token}",
            "MCP-Protocol-Version": "2026-07-28",
        },
        timeout=30.0,
    ) as http_client:
        # streamable_http_client replaces legacy streamablehttp_client in mcp>=2.3.0
        transport = streamable_http_client(server_url, http_client=http_client)
        async with Client(transport) as client:
            tools_response = await client.list_tools()
            result = await client.call_tool("search_orders", {"customer_id": "CUST-884"})
            return {
                "available_tools": [tool.name for tool in tools_response.tools],
                "is_error": result.isError,  # MCP CallToolResult uses camelCase isError
                "content": [block.text for block in result.content if hasattr(block, "text")],
            }
```

#### Sample MCP `CallToolResult` Payloads & Parsing Checklist

When `client.call_tool(...)` returns from `MCPServer`, inspect `result.isError` (camelCase in MCP) and parse `result.content` safely:

```json
// Valid empty search result (isError: false prevents retry loops)
{
  "isError": false,
  "content": [{"type": "text", "text": "{\"count\": 0, \"orders\": []}"}]
}

// Validation failure (isError: true with structured recovery guidance)
{
  "isError": true,
  "content": [
    {
      "type": "text",
      "text": "{\"category\": \"validation\", \"isRetryable\": false, \"action\": \"Provide customer_id matching CUST-<digits>.\"}"
    }
  ]
}
```

**What to check when parsing tool & MCP responses:**
- **Casing boundary:** Check `result.isError` on MCP `CallToolResult`, and emit `is_error` (snake_case) when forwarding into a Messages API `tool_result` block.
- **Empty set vs. failure:** Verify `isError` is `False` when `count == 0` so the model does not loop retrying an empty search.
- **`tool_use_id` & `stop_reason`:** In multi-turn loops, match every `ToolUseBlock.id` to a `tool_result` before any `text` block, and continue looping until `stop_reason == "end_turn"`.

*(Note: If you use the low-level `mcp` session API instead of `Client(transport)`, unpack the transport context manager and pass `(read_stream, write_stream)` into `ClientSession(read_stream, write_stream)`.)*

### 5.4 TypeScript Parity (`@modelcontextprotocol/sdk`)

In polyglot TypeScript services, `@modelcontextprotocol/sdk` mirrors the same `isError` and `StreamableHTTPClientTransport` contract:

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

### 5.5 Scaling Large Catalogs (`tool_search`) & Team Config (`.mcp.json`)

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

For team-shared local `stdio` MCP servers in Claude Code, commit a `.mcp.json` file at the repository root using `${ENV_VAR}` secret expansion:

```json
{
  "mcpServers": {
    "orders": {
      "command": "uv",
      "args": ["run", "orders_mcp.py"],
      "env": {
        "ORDERS_API_KEY": "${ORDERS_API_KEY}"
      }
    }
  }
}
```

### 5.6 Hands-On Labs: Strict Schemas, MCPServer, and Tool-Search Exercises

Practice all Domain 8 mechanisms offline (zero API spend) with `unittest` verification in the Domain 8 notebook:

| Lab | Notebook Section | Prerequisites | Expected Outcome |
|---|---|---|---|
| **Lab 1: Capability Selection** | [D8-Tools-and-MCP-Practice.ipynb §1](../Notebooks/D8-Tools-and-MCP-Practice.ipynb) | Python 3.12+, `cert_diagnostics.py` | Classify 4 scenarios cleanly across Skill, Built-In Tool, Custom App Tool, and `MCPServer`. |
| **Lab 2: `MCPServer` v2 & `isError`** | [D8-Tools-and-MCP-Practice.ipynb §2–§4](../Notebooks/D8-Tools-and-MCP-Practice.ipynb) | `mcp>=2.3.0`, `unittest` | Register `@mcp.tool`, `@mcp.resource`, `@mcp.prompt`, fix `isError` on `0` hits vs. timeouts, and select `stdio` vs. `streamable_http`. |
| **Lab 3: `tool_use` / `tool_result` + `strict: true`** | [D8-Tools-and-MCP-Practice.ipynb §4.2](../Notebooks/D8-Tools-and-MCP-Practice.ipynb) | Python 3.12+, `unittest` | Validate `strict: true` (`additionalProperties: false`), `is_error` snake_case round-trip, and `tool_choice="any"` + thinking `400` guard. |
| **Lab 4: Streamable HTTP Client & OAuth 2.1** | [D8-Tools-and-MCP-Practice.ipynb §4.3](../Notebooks/D8-Tools-and-MCP-Practice.ipynb) | Python 3.12+, `unittest` | Simulate `streamable_http_client` + `Client` flow and enforce `Origin` allowlist + `RFC 8707` audience validation. |
| **Lab 5: `tool_search` (`defer_loading`)** | [D8-Tools-and-MCP-Practice.ipynb §4.4](../Notebooks/D8-Tools-and-MCP-Practice.ipynb) | Python 3.12+, `unittest` | Assemble a `tool_search_tool_bm25_20251119` catalog preserving `>= 1` non-deferred tool while deferring 30+ specialist tools. |

Now that you have implemented both custom tools and `MCPServer` integrations in code, the next step is sharpening your ability to choose the right mechanism when project constraints change.

---

## 6. Decision Frameworks & Constraint-Flip Scenarios

### 6.1 Transport & Capability Quick Matrix

| Requirement | Best Choice | Why |
|---|---|---|
| Portable 6-step code-review checklist (no external I/O) | **Skill (`SKILL.md`)** | Zero process/network overhead; pure procedural guidance |
| Single-app client-side helper | **Custom App Tool** | Lives in-process; no separate server deployment needed |
| Local developer CLI / IDE tool | **`MCPServer` (`stdio`)** | Isolated local subprocess; configured in `.mcp.json` or `~/.claude.json` |
| Shared company-wide Jira / Customer Relationship Management (`CRM`) service | **`MCPServer` (Streamable HTTP)** | Multi-user remote service secured with OAuth 2.1 + `Origin` check |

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

| Symptom | Likely causes | Evidence to inspect | Correct diagnosis | Recommended fix | Exam trap |
|---|---|---|---|---|---|
| **`ImportError` on `FastMCP` or `streamablehttp_client`** | Using legacy `mcp` `1.x` names on `mcp>=2.0.0`/`2.3.0` | `pip show mcp` & import traceback | `FastMCP` was renamed to `MCPServer`, and `streamablehttp_client` was renamed to `streamable_http_client`. | Update imports to `from mcp.server import MCPServer` and `streamable_http_client` | Downgrading to `mcp 1.x` instead of using `2.3.0` names |
| **HTTP `400` when using `tool_choice="any"`** | Extended/adaptive thinking enabled alongside `tool_choice="any"` or forced tool | Request payload (`thinking` + `tool_choice`) | Thinking only supports `tool_choice="auto"` or `"none"` | Set `tool_choice="auto"` (or disable thinking if forced tool is required) | Assuming `tool_choice="any"` works with thinking |
| **Claude loops infinitely retrying a search tool** | Tool returns `isError: true` / `is_error: true` when 0 records match | `tool_result` payload for empty search | Model treats `isError: true` as a failed call and retries | Return `isError: false` (`is_error: false`) with `count: 0` | Treating 0 search hits as an error |
| **Claude passes customer name into `order_id`** | Missing format, example, or missing-argument instruction in schema | Tool `input_schema` & `description` | Ambiguous parameter description | Add exact format (`ORD-<digits>`), example (`'ORD-10492'`), and `"ask user if missing"` | Adding a duplicate `get_order_by_name` tool (causes bloat) |
| **Remote MCP server vulnerable to CSRF / DNS rebinding** | Missing `Origin` header check on Streamable HTTP endpoint | HTTP middleware & server logs | Browser requests accepted without `Origin` validation | Enforce strict `Origin` header validation + OAuth 2.1 (`RFC 8707`/`9207`) | Relying on `localhost` binding alone without `Origin` checks |

Once you can spot those failure modes in logs and payloads, review the side-by-side pairs below that exam questions frequently use as distractors.

---

## 8. What Candidates Commonly Confuse

| Concept A | Concept B | Difference | How to identify in a scenario | Memory aid |
|---|---|---|---|---|
| **`isError` (MCP)** | **`is_error` (Messages API)** | MCP `CallToolResult` uses camelCase `isError`; Messages API `tool_result` uses snake_case `is_error` | Scenario shows raw MCP JSON vs. Anthropic `messages.create` `tool_result` | MCP responses use camelCase `isError`, whereas Messages API `tool_result` blocks use snake_case `is_error`. |
| **`.mcp.json`** | **`~/.claude.json`** | `.mcp.json` is project/team-shared in Git (with `${ENV_VAR}`); `~/.claude.json` is personal local config | Scenario asks where to commit shared team MCP config vs. personal API servers | Commit `.mcp.json` in the team repository with `${ENV_VAR}` placeholders, and keep personal servers in `~/.claude.json`. |
| **Skill (`SKILL.md`)** | **MCP Server (`MCPServer`)** | A Skill packages portable procedural instructions without external I/O, whereas an MCP server exposes live tools and resources over `stdio` or HTTP. | Scenario asks how to package a 6-step checklist vs. a shared Jira API | Use a Skill for a portable playbook without external I/O, and build an MCP server for live shared services. |
| **Valid Empty Set** | **Structured Recovery Error** | A query returning zero matching rows succeeds with `isError: false` and `count: 0`, whereas invalid input or a transient outage fails with `isError: true` and an error category. | Scenario shows Claude retrying a search 5 times when no records exist | Returning zero matching records is still a successful query, so always set `isError: false`. |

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

- [ ] I write tool schemas with `strict: true` + `additionalProperties: false`, include format/example/missing-arg rules, shape minimal responses, and distinguish `isError: false` (0 hits) from structured recovery errors *(if missed, review [Section 4.1](#41-tool-design-and-response-shaping))*.
- [ ] I know `tool_choice` modes (and the `"any"` + thinking `400` trap), limit specialists to 4–5 tools (or `tool_search`), and use `.mcp.json` vs. `~/.claude.json` correctly *(if missed, review [Section 4.1](#41-tool-design-and-response-shaping))*.
- [ ] I build `MCPServer` (`mcp>=2.3.0`) with Tools/Resources/Prompts, pick `stdio` vs. `streamable_http_client`, and secure remote MCP with OAuth 2.1 (`RFC 8707`/`9207`) + `Origin` checks *(if missed, review [Section 4.2](#42-mcp-server-development-and-integration-mcp230))*.
- [ ] I choose cleanly among Built-In Tools, Custom App Tools, Skills (`SKILL.md`), and MCP Servers *(if missed, review [Section 4.3](#43-capability-mechanism-selection-choosing-between-tools-mcp-skills-hooks-and-subagents))*.

---

## 11. Sources & Version Notes

*Verified `2026-12-01` against `CCDV-F` `v1.1` and `RESEARCH/SOURCE-LEDGER.md`.*

- **Official requirement (`CCDV-F` `v1.1`):** Exam Blueprint (`Exam-Blueprint.md`) — 10% weight, 3 named skills (`Tool Design and Response Shaping`, `MCP Server Development and Integration`, `Capability Mechanism Selection`) & Anthropic Academy ([https://academy.claude.com](https://academy.claude.com)).
- **Officially documented behavior:**
  - Model Context Protocol Specification (`2026-07-28`, OAuth 2.1 + `RFC 8707`/`9207`, `Origin` validation): [https://modelcontextprotocol.io/specification/2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28)
  - Official MCP Python SDK (`mcp` `2.3.0`, `MCPServer`, `streamable_http_client`, `Client`): [https://pypi.org/project/mcp/](https://pypi.org/project/mcp/)
  - OWASP MCP Top 10 Security Baseline: [https://owasp.org/www-project-mcp-top-10/](https://owasp.org/www-project-mcp-top-10/)
  - Structured outputs & `strict: true` schemas: [https://platform.claude.com/docs/en/build-with-claude/structured-outputs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs)
  - Building Effective Agents & `tool_search`: [https://www.anthropic.com/engineering/building-effective-agents](https://www.anthropic.com/engineering/building-effective-agents)
- **Engineering best practice:** 4–5 focused tools per specialist, minimal shaped tool payloads, and 3-stage `Edit` Fallback Protocol.
