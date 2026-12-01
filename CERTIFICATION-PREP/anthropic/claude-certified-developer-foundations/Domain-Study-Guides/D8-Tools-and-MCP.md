# 🛠️ Domain 8: Tools and MCP (`10%`)

🎯 **Blueprint Target:** ~6 of 60 scored items (`CCDV-F` `v1.1`) · 🔑 **Named Skills (`v1.1`):** `Tool Design and Response Shaping`, `MCP Server Development and Integration`, `Capability Mechanism Selection` · 📚 **Core Modules:** [M05](../../../../05-TOOLS-API-AND-MCP/README.md), [M12](../../../../12-CODING-AGENTS-AND-AI-SDLC/README.md)

---

## 1. Exam Scope & Objective Coverage Map

Domain 8 accounts for **10%** (~6 scored items) of the Claude Certified Developer – Foundations (`CCDV-F` `v1.1`) exam. It tests whether you design unambiguous tool schemas and shaped responses, build and secure Model Context Protocol (`MCP`) servers using the `mcp>=2.3.0` Software Development Kit (`SDK`), and choose cleanly among built-in tools, custom tools, Skills, and MCP servers.

| Official Named Skill (`v1.1`) | Guide Sections | Scenario Practice | Artifact Diagnostics | Question Bank |
|---|---|---|---|---|
| **Tool Design and Response Shaping** | [Section 4.1](#41-tool-design-and-response-shaping), [Section 5.1](#51-hello-world-custom-tool-schema-with-strict-true-and-is_error-handling) | [Scenarios.md](../Scenario-Bank/Scenarios.md) | [Diagnostics.md](../Artifact-Diagnostics/Diagnostics.md) | [Questions.md](../Question-Bank/Questions.md) |
| **MCP Server Development and Integration** | [Section 3](#3-core-mental-model), [Section 4.2](#42-mcp-server-development-and-integration-mcp230), [Section 5.2](#52-production-pattern-mcpserver-mcp230-with-shaped-responses-and-iserror-semantics) | [Scenarios.md](../Scenario-Bank/Scenarios.md) | [Diagnostics.md](../Artifact-Diagnostics/Diagnostics.md) | [Questions.md](../Question-Bank/Questions.md) |
| **Capability Mechanism Selection** | [Section 4.3](#43-capability-mechanism-selection), [Section 6](#6-decision-frameworks--constraint-flip-scenarios) | [Scenarios.md](../Scenario-Bank/Scenarios.md) | [Diagnostics.md](../Artifact-Diagnostics/Diagnostics.md) | [Questions.md](../Question-Bank/Questions.md) |

---

## 2. Prerequisites

Before studying Domain 8, you should be comfortable with:
- The Messages Application Programming Interface (`API`) `tool_use` and `tool_result` turn cycle.
- JavaScript Object Notation (`JSON`) Schema basics (`type`, `properties`, `required`, `additionalProperties`).
- Standard Input/Output (`stdio`) subprocesses versus Hypertext Transfer Protocol (`HTTP`) services in Python 3.12+.

---

## 3. Core Mental Model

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

---

## 4. Concepts & Technical Deep Dives

### 4.1 Tool Design and Response Shaping

#### Schema and Description Craft
When Claude passes a customer's name into `order_id`, the fix belongs **in the tool schema and description**, not in a duplicate `lookup_by_name` tool or a vague system-prompt rule. Include three elements in every parameter description:
1. **Exact format:** e.g., `"Alphanumeric order ID matching ORD-<digits>"`.
2. **Concrete example:** e.g., `"such as 'ORD-10492'"`.
3. **Missing-argument instruction:** e.g., `"Never guess or pass a customer name; ask the user if missing."`

#### Response Shaping & Valid Empty Sets
- **Response shaping:** Return minimal, actionable fields (`order_id`, `status`, `eta`) rather than dumping raw 50-KB database rows or verbose HTML into context.
- **Structured recovery errors (`isError` vs. `is_error`):** Return structured error payloads with an error category (`transient`, `validation`, `business`, `permission`) and an `isRetryable` flag so Claude can recover cleanly instead of retrying permanent errors. Note the casing difference: **MCP uses camelCase `isError: true`**, whereas the **Messages API `tool_result` block uses snake_case `is_error: true`**.
- **Crucial distinction—0 search hits:** A search that runs cleanly and finds **0 matching records** is a **valid empty set** (`isError: false, count: 0` / `is_error: false`), *not* an error. Marking 0 results as an error triggers pointless retry loops.

#### `tool_choice`, `strict: true`, and Tool-Set Bloat
- **`tool_choice` modes:** `"auto"` (model decides), `"any"` (must call a tool), `{"type": "tool", "name": "..."}` (forced specific tool), and `"none"` (disable tool calls). Add `disable_parallel_tool_use: true` when steps must execute strictly one per turn.
  - **Thinking Trap:** Combining `"any"` or a forced tool with extended/adaptive thinking triggers **HTTP `400`** (use `"auto"` or `"none"`), and changing `tool_choice` mid-session invalidates cached message blocks.
- **`strict: true` and naming:** Set `strict: true` (requiring `additionalProperties: false` on object schemas) for guaranteed schema-valid tool arguments. Follow tool-name regex `^[a-zA-Z0-9_-]{1,128}$` (MCP tools appear in Claude Code as `mcp__<server>__<action>`).
- **Client-side vs. Server-side & Approvals:** Client-side tools run in your app runtime; server-side tools run on Anthropic's hosted infrastructure. Keep read-only lookups automatic, but require **explicit human approval** or deterministic `PreToolUse` checks before mutating state.
- **Avoid tool-set bloat:** Give each specialist **4–5 focused tools** (or use `tool_search` such as `tool_search_tool_regex_20251119` / `_bm25_20251119` for large catalogs). Extra overlapping tools consume input tokens and degrade selection accuracy.

#### Built-In Exploration, 3-Stage Edit Fallback, and Config Files
- **Built-in exploration:** Use `Glob` for file names/paths, `Grep` for text/symbols inside files, and chunked `Read` before surgical `Edit`. Because `Edit` requires unique anchor text, never retry the exact same failed `Edit` in a loop—follow the **3-stage Edit Fallback Protocol**: (1) `Edit` -> (2) expand unique anchor lines -> (3) `Read` + `Write` the full file.
- **`.mcp.json` vs. `~/.claude.json`:** Commit team-shared MCP servers in project **`.mcp.json`** using `${ENV_VAR}` secret expansion (never hardcode keys in Git); keep personal local servers in **`~/.claude.json`**.

---

### 4.2 MCP Server Development and Integration (`mcp>=2.3.0`)

In the official MCP Python SDK (`mcp>=2.0.0` / `2.3.0`, aligning with MCP spec `2026-07-28`), `FastMCP` was **renamed to `MCPServer`** (`from mcp.server import MCPServer`), and `streamablehttp_client` was renamed to **`streamable_http_client`**.

#### Three MCP Primitives (and Who Controls Each)
Understanding who triggers each primitive is a frequent exam check:
- **Tools (Model-Controlled):** Executable functions that Claude decides to invoke during reasoning (such as `get_order_status` or `create_ticket`).
- **Resources (Application-Controlled):** Read-only data endpoints exposed by the server (such as `orders://schema` or log files) that your client application fetches and attaches to context.
- **Prompts (User-Controlled):** Reusable prompt templates saved on the server that a human user explicitly selects (for example, via a slash command).

#### Transports, Local Testing, and Remote Security
- **Local (`stdio`) and MCP Inspector:** Use `stdio` for local Command-Line Interface (`CLI`) tools, Integrated Development Environment (`IDE`) extensions, and single-machine Claude Code workflows. Before wiring a new local server into Claude Code, test its `tools/list`, schemas, and `isError` responses interactively using the **MCP Inspector** (`npx @modelcontextprotocol/inspector`).
- **Remote (Streamable HTTP):** Use Streamable HTTP (`streamable_http_client`) for shared enterprise services, secured with **Open Authorization (`OAuth`) 2.1** (Internet Engineering Task Force Request for Comments `RFC 8707` Resource Indicators and `RFC 9207` Authorization Server Issuer Identification) plus strict **`Origin` header validation** to block Domain Name System (`DNS`) rebinding and Cross-Site Request Forgery (`CSRF`).

---

### 4.3 Capability Mechanism Selection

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
    "strict": True,
    "input_schema": {
        "type": "object",
        "properties": {
            "order_id": {
                "type": "string",
                "description": "Alphanumeric order ID matching ORD-<digits>, e.g., 'ORD-10492'.",
            }
        },
        "required": ["order_id"],
        "additionalProperties": False,
    },
}


def build_tool_result(tool_use_id: str, order_id: str, db_rows: list[dict[str, str]]) -> dict[str, Any]:
    """Return a Messages API tool_result with snake_case is_error semantics."""
    if not order_id.startswith("ORD-"):
        return {
            "type": "tool_result",
            "tool_use_id": tool_use_id,
            "is_error": True,
            "content": json.dumps({
                "category": "validation",
                "isRetryable": False,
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

✅ **Why this works & edge cases:**
- `strict: true` + `additionalProperties: false` prevents Claude from inventing extra keys.
- Returning `is_error: False` with `{"count": 0, "orders": []}` prevents retry loops when an order simply does not exist.

### 5.2 Production Pattern: `MCPServer` (`mcp>=2.3.0`) with Shaped Responses and `isError` Semantics

When exposing the capability to multiple clients (Claude Code, Slack bot, internal dashboard), wrap it in `MCPServer` (`mcp>=2.3.0`) using camelCase `isError` in MCP tool results (`CallToolResult`) alongside Resources for read-only schemas.

```python
from mcp.server import MCPServer
from mcp.types import CallToolResult, TextContent
import json

mcp = MCPServer("orders-service")


@mcp.resource("orders://schema")
def get_orders_schema() -> str:
    """Expose read-only order schema as an MCP Resource."""
    return json.dumps({"order_id": "ORD-<digits>", "statuses": ["processing", "shipped", "delivered"]})


@mcp.tool()
def search_orders(customer_id: str) -> CallToolResult:
    """Search orders by customer_id (e.g., 'CUST-884'). Returns minimal shaped fields."""
    if not customer_id.startswith("CUST-"):
        return CallToolResult(
            isError=True,  # MCP uses camelCase isError
            content=[TextContent(type="text", text=json.dumps({
                "category": "validation",
                "isRetryable": False,
                "action": "Provide customer_id matching CUST-<digits>.",
            }))],
        )

    # Simulated DB lookup returning 0 hits cleanly
    matched: list[dict[str, str]] = []
    return CallToolResult(
        isError=False,  # Valid empty set is NOT an error
        content=[TextContent(type="text", text=json.dumps({"count": len(matched), "orders": matched}))],
    )
```

✅ **Why this works & edge cases:**
- Uses `from mcp.server import MCPServer` (not legacy `FastMCP`).
- Separates read-only reference metadata (`@mcp.resource`) from executable actions (`@mcp.tool`).
- When deploying this server remotely over Streamable HTTP (`streamable_http_client`), enforce **OAuth 2.1 (`RFC 8707`/`9207`)** and strict **`Origin` header validation**.

---

## 6. Decision Frameworks & Constraint-Flip Scenarios

### 6.1 Transport & Capability Quick Matrix

| Requirement | Best Choice | Why |
|---|---|---|
| Portable 6-step code-review checklist (no external I/O) | **Skill (`SKILL.md`)** | Zero process/network overhead; pure procedural guidance |
| Single-app client-side helper | **Custom App Tool** | Lives in-process; no separate server deployment needed |
| Local developer CLI / IDE tool | **`MCPServer` (`stdio`)** | Isolated local subprocess; configured in `.mcp.json` or `~/.claude.json` |
| Shared company-wide Jira / CRM service | **`MCPServer` (Streamable HTTP)** | Multi-user remote service secured with OAuth 2.1 + `Origin` check |

### 6.2 Constraint-Flip Scenarios

- **Flip 1 (Single App -> Multi-App):** A custom in-app CRM tool later needs to serve Claude Code, an internal Slack bot, and a web dashboard.
  - 🎯 *Decision:* Extract it into a **Streamable HTTP `MCPServer`** with **OAuth 2.1 (`RFC 8707`/`9207`)** and **`Origin` validation** instead of duplicating custom tool code across three repositories.
- **Flip 2 (Read-Only -> Mutating Tool):** An automatic `get_order_status` tool is paired with a new `refund_order` tool.
  - 🎯 *Decision:* Keep `get_order_status` automatic, but gate `refund_order` behind **explicit human approval** or a deterministic `PreToolUse` policy check.
- **Flip 3 (Large Tool Catalog):** A specialist agent grows from 4 tools to 45 overlapping tools and begins picking the wrong tool.
  - 🎯 *Decision:* Split into focused specialists with **4–5 tools each**, or enable **`tool_search`** (`tool_search_tool_regex_20251119` / `_bm25_20251119`) instead of stuffing all 45 schemas into every request.

---

## 7. Failure Modes & Troubleshooting

| Symptom | Likely causes | Evidence to inspect | Correct diagnosis | Recommended fix | Exam trap |
|---|---|---|---|---|---|
| **`ImportError` on `FastMCP` or `streamablehttp_client`** | Using legacy `mcp` `1.x` names on `mcp>=2.0.0`/`2.3.0` | `pip show mcp` & import traceback | `FastMCP` -> `MCPServer`; `streamablehttp_client` -> `streamable_http_client` | Update imports to `from mcp.server import MCPServer` and `streamable_http_client` | Downgrading to `mcp 1.x` instead of using `2.3.0` names |
| **HTTP `400` when using `tool_choice="any"`** | Extended/adaptive thinking enabled alongside `tool_choice="any"` or forced tool | Request payload (`thinking` + `tool_choice`) | Thinking only supports `tool_choice="auto"` or `"none"` | Set `tool_choice="auto"` (or disable thinking if forced tool is required) | Assuming `tool_choice="any"` works with thinking |
| **Claude loops infinitely retrying a search tool** | Tool returns `isError: true` / `is_error: true` when 0 records match | `tool_result` payload for empty search | Model treats `isError: true` as a failed call and retries | Return `isError: false` (`is_error: false`) with `count: 0` | Treating 0 search hits as an error |
| **Claude passes customer name into `order_id`** | Missing format, example, or missing-argument instruction in schema | Tool `input_schema` & `description` | Ambiguous parameter description | Add exact format (`ORD-<digits>`), example (`'ORD-10492'`), and `"ask user if missing"` | Adding a duplicate `get_order_by_name` tool (causes bloat) |
| **Remote MCP server vulnerable to CSRF / DNS rebinding** | Missing `Origin` header check on Streamable HTTP endpoint | HTTP middleware & server logs | Browser requests accepted without `Origin` validation | Enforce strict `Origin` header validation + OAuth 2.1 (`RFC 8707`/`9207`) | Relying on `localhost` binding alone without `Origin` checks |

---

## 8. What Candidates Commonly Confuse

| Concept A | Concept B | Difference | How to identify in a scenario | Memory aid |
|---|---|---|---|---|
| **`isError` (MCP)** | **`is_error` (Messages API)** | MCP `CallToolResult` uses camelCase `isError`; Messages API `tool_result` uses snake_case `is_error` | Scenario shows raw MCP JSON vs. Anthropic `messages.create` `tool_result` | MCP responses use camelCase `isError`, whereas Messages API `tool_result` blocks use snake_case `is_error`. |
| **`.mcp.json`** | **`~/.claude.json`** | `.mcp.json` is project/team-shared in Git (with `${ENV_VAR}`); `~/.claude.json` is personal local config | Scenario asks where to commit shared team MCP config vs. personal API servers | Commit `.mcp.json` in the team repository with `${ENV_VAR}` placeholders, and keep personal servers in `~/.claude.json`. |
| **Skill (`SKILL.md`)** | **MCP Server (`MCPServer`)** | Skill = portable procedural instructions (no external I/O); MCP = live tools/resources over `stdio`/HTTP | Scenario asks how to package a 6-step checklist vs. a shared Jira API | Use a Skill for a portable playbook without external I/O, and build an MCP server for live shared services. |
| **Valid Empty Set** | **Structured Recovery Error** | 0 matching search rows = `isError: false, count: 0`; bad input/transient outage = `isError: true` + category | Scenario shows Claude retrying a search 5 times when no records exist | Returning zero matching records is still a successful query, so always set `isError: false`. |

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

---

## 10. Mastery Checklist & Remediation

- [ ] I write tool schemas with `strict: true` + `additionalProperties: false`, include format/example/missing-arg rules, shape minimal responses, and distinguish `isError: false` (0 hits) from structured recovery errors *(if missed, review [Section 4.1](#41-tool-design-and-response-shaping))*.
- [ ] I know `tool_choice` modes (and the `"any"` + thinking `400` trap), limit specialists to 4–5 tools (or `tool_search`), and use `.mcp.json` vs. `~/.claude.json` correctly *(if missed, review [Section 4.1](#41-tool-design-and-response-shaping))*.
- [ ] I build `MCPServer` (`mcp>=2.3.0`) with Tools/Resources/Prompts, pick `stdio` vs. `streamable_http_client`, and secure remote MCP with OAuth 2.1 (`RFC 8707`/`9207`) + `Origin` checks *(if missed, review [Section 4.2](#42-mcp-server-development-and-integration-mcp230))*.
- [ ] I choose cleanly among Built-In Tools, Custom App Tools, Skills (`SKILL.md`), and MCP Servers *(if missed, review [Section 4.3](#43-capability-mechanism-selection))*.

---

## 11. Sources & Version Notes

*Verified `2026-12-01` against `CCDV-F` `v1.1` and `RESEARCH/SOURCE-LEDGER.md`.*

- **Official requirement (`CCDV-F` `v1.1`):** Exam Blueprint (`Exam-Blueprint.md`) — 10% weight, 3 named skills (`Tool Design and Response Shaping`, `MCP Server Development and Integration`, `Capability Mechanism Selection`).
- **Officially documented behavior:**
  - Model Context Protocol Specification (`2026-07-28`, OAuth 2.1 + `RFC 8707`/`9207`, `Origin` validation): [https://modelcontextprotocol.io/specification/2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28)
  - Official MCP Python SDK (`mcp` `2.3.0`, `MCPServer`, `streamable_http_client`): [https://pypi.org/project/mcp/](https://pypi.org/project/mcp/)
  - Structured outputs & `strict: true` schemas: [https://platform.claude.com/docs/en/build-with-claude/structured-outputs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs)
  - Building Effective Agents & `tool_search`: [https://www.anthropic.com/engineering/building-effective-agents](https://www.anthropic.com/engineering/building-effective-agents)
- **Engineering best practice:** 4–5 focused tools per specialist, minimal shaped tool payloads, and 3-stage `Edit` Fallback Protocol.
