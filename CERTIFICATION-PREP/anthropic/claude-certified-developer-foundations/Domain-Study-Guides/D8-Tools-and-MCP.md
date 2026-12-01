# Domain 8: Tools and MCP (`10%`)

**Blueprint Target:** ~6 of 60 scored items · **Named Skills (`v1.1`):** `Tool Design and Response Shaping`, `MCP Server Development and Integration`, `Capability Mechanism Selection` · **Core Modules:** [M05](../../../../05-TOOLS-API-AND-MCP/README.md), [M12](../../../../12-CODING-AGENTS-AND-AI-SDLC/README.md)

---

## 1. Why This Domain Matters

Tools and Model Context Protocol (`MCP`) servers turn Claude from a text generator into a system that reads live data and triggers workflows. Domain 8 tests whether you write unambiguous tool schemas, shape responses so they do not flood context, build compliant `MCPServer` integrations, and select the right capability mechanism for each job.

---

## 2. Tool Design and Response Shaping

- **Schema and Description Craft:** When Claude passes a customer's name into `order_id`, the fix belongs **in the tool schema and description**, not in a duplicate `lookup_by_name` tool or a vague system-prompt rule. Include three elements in every parameter description:
  1. **Exact format** (e.g., `"Alphanumeric order ID matching ORD-<digits>"`).
  2. **Concrete example** (e.g., `"such as 'ORD-10492'"`).
  3. **Missing-argument instruction** (e.g., `"Never guess or pass a customer name; ask the user if missing."`).
- **Response Shaping:** Return minimal, actionable fields (`order_id`, `status`, `eta`) rather than dumping raw 50-KB database rows or verbose HTML into context.
- **Structured Recovery Errors:** Return structured error payloads naming the invalid field, expected format, and next step so Claude can recover cleanly instead of retrying the same bad call.
- **Execution Side, Approvals, and Tool-Set Bloat:**
  - **Client-side tools** execute in your application runtime (e.g., internal SQL, CRM APIs); **server-side tools** execute on Anthropic's hosted infrastructure (e.g., web search, code execution).
  - Keep read-only lookups automatic, but require **explicit human approval** or deterministic `PreToolUse` checks before mutating state.
  - **Avoid tool-set bloat:** Too many overlapping tools degrade tool-selection accuracy and waste input tokens on every turn.

---

## 3. MCP Server Development and Integration (`mcp>=2.3.0`)

In the official MCP Python SDK (`mcp>=2.0.0` / `2.3.0`, aligning with MCP spec `2026-07-28`), `FastMCP` was **renamed to `MCPServer`** (`from mcp.server import MCPServer`), and `streamablehttp_client` was renamed to `streamable_http_client`.

- **Three MCP Primitives:**
  - **Tools:** Model-controlled executable functions (e.g., `get_order_status`).
  - **Resources:** Application- or context-readable data endpoints (e.g., `orders://schema`).
  - **Prompts:** User-invoked reusable prompt templates.
- **Transports and Remote Security:**

```mermaid
flowchart LR
    LOCAL["Claude Code / Local IDE"] -->|"stdio (Local Subprocess)"| MCPL["MCPServer (Local)"]
    REMOTE["Shared Enterprise Claude App"] -->|"Streamable HTTP (streamable_http_client)"| AUTH["OAuth 2.1 (RFC 8707 / 9207) + Origin Check"]
    AUTH --> MCPR["MCPServer (Remote Service)"]
```

- Use **`stdio`** for local CLI tools, IDE extensions, and single-machine Claude Code workflows.
- Use **Streamable HTTP (`streamable_http_client`)** for remote shared services, secured with **OAuth 2.1** (**RFC 8707** Resource Indicators and **RFC 9207** Authorization Server Issuer Identification) plus strict **`Origin` header validation** to block DNS rebinding and Cross-Site Request Forgery (CSRF).

```python
# PSEUDOCODE: Minimal MCPServer (mcp>=2.0.0 API) exposing a shaped order lookup tool
from mcp.server import MCPServer

mcp = MCPServer("orders-service")


@mcp.tool()
def get_order_status(order_id: str) -> dict[str, str]:
    """Look up order status by alphanumeric order_id (e.g., 'ORD-10492'). Never pass a customer name; ask the user if missing."""
    if not order_id.startswith("ORD-"):
        return {"error": "invalid_format", "expected": "ORD-<digits>", "action": "Ask user for order ID."}
    return {"order_id": order_id, "status": "shipped", "eta": "2026-12-03"}
```

---

## 4. Capability Mechanism Selection

```mermaid
flowchart TD
    NEED["New Agent Capability Needed"] --> Q1{"Portable procedural playbook with no external I/O?"}
    Q1 -->|Yes| SKILL["Use a Skill (SKILL.md)"]
    Q1 -->|No| Q2{"Standard Anthropic-hosted capability?"}
    Q2 -->|Yes| BUILTIN["Use Built-In Tool"]
    Q2 -->|No| Q3{"Shared across multiple apps or maintained independently?"}
    Q3 -->|Yes| MCP["Build an MCP Server (MCPServer)"]
    Q3 -->|No| CUSTOM["Define a Custom App Tool"]
```

| Mechanism | Where It Lives | Who Maintains It | How Claude Discovers / Invokes It |
|---|---|---|---|
| **Built-In Tool** | Anthropic-hosted runtime | Anthropic | Enabled in API/SDK options; invoked via standard `tool_use` |
| **Custom App Tool** | Inside your application process | Your app team | Passed in request `tools` list; executed client-side by your handler |
| **Skill (`SKILL.md`)** | Local/repo markdown skill folder | App/workflow author | Loaded as procedural instructions when task matches skill description |
| **MCP Server (`MCPServer`)** | Standalone local (`stdio`) or remote (`Streamable HTTP`) server | Platform / service team | Discovered via MCP handshake (`tools/list`, `resources/list`) and called over MCP |

---

## 5. Exam Distractor Traps & Constraint-Flip Twisters

### Common Distractor Traps

1. **[Tempting Distractor]:** "Import `FastMCP` from `mcp.server.fastmcp` and connect using `streamablehttp_client` on `mcp>=2.3.0`."
   -> **[Why It Fails]:** Both names are legacy; `mcp>=2.0.0`/`2.3.0` renamed them to `MCPServer` and `streamable_http_client`.
   -> **[Winning Answer]:** Use `from mcp.server import MCPServer` and `streamable_http_client`.
2. **[Tempting Distractor]:** "When Claude passes a customer name into `get_order(order_id)`, add a second `get_order_by_name` tool to accommodate it."
   -> **[Why It Fails]:** Adding redundant tools causes **tool-set bloat** and worsens argument confusion when no name lookup is supported.
   -> **[Winning Answer]:** Sharpen `order_id`'s schema/description with format, example (`'ORD-10492'`), missing-arg instruction, and a structured recovery error.
3. **[Tempting Distractor]:** "Return the entire 40-KB database row from a tool so Claude has maximum context."
   -> **[Why It Fails]:** Unshaped payloads trigger context bloat, higher cost, and attention dilution.
   -> **[Winning Answer]:** Shape the tool response to return only minimal, actionable fields.
4. **[Tempting Distractor]:** "Deploy a shared company-wide Jira integration as a `stdio` MCP server inside each developer's app."
   -> **[Why It Fails]:** `stdio` is strictly for local single-machine subprocesses, not shared remote multi-user services.
   -> **[Winning Answer]:** Host it over **Streamable HTTP** with **OAuth 2.1 (RFC 8707/9207)** and **`Origin` header validation**.
5. **[Tempting Distractor]:** "Build a new MCP server to teach Claude your team's 6-step code-review checklist (with no external API calls)."
   -> **[Why It Fails]:** An MCP server adds unnecessary process/network overhead for a pure procedural playbook.
   -> **[Winning Answer]:** Package the checklist as a **Skill (`SKILL.md`)**.

### What If the Constraint Flips?

- **Flip 1 (Single App -> Multi-App):** If a custom in-app CRM tool later needs to serve Claude Code, an internal Slack bot, and a web dashboard, extract it into a **Streamable HTTP `MCPServer`** with OAuth 2.1 instead of duplicating custom tool code in three repos.
- **Flip 2 (Read-Only -> Mutating Tool):** If an automatic `get_order_status` tool is paired with a new `refund_order` tool, keep `get_order_status` automatic but gate `refund_order` behind **human approval** or a deterministic `PreToolUse` policy check.
- **Flip 3 (Remote MCP Security):** If a remote `MCPServer` is exposed on localhost or behind a reverse proxy without `Origin` checks, browsers can exploit DNS rebinding—enforce strict **`Origin` header validation** alongside OAuth 2.1.

---

## 6. Readiness Checklist

- [ ] I write tool descriptions with exact format, concrete example, missing-argument instructions, minimal shaped responses, and structured recovery errors.
- [ ] I distinguish client-side vs server-side tools, require approvals for mutations, and avoid tool-set bloat.
- [ ] I use `from mcp.server import MCPServer` and `streamable_http_client`, know Tools vs Resources vs Prompts, and secure remote MCP with OAuth 2.1 (RFC 8707/9207) + `Origin` checks.
- [ ] I can choose among **Built-In Tools**, **Custom Tools**, **Skills**, and **MCP Servers** based on where it lives, who maintains it, and how Claude invokes it.
