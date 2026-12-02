# 🛠️ Deep-Dive Scenario: Tools, MCP Servers & Capability Selection (`CCDV-F v1.1`)

> 🔗 **Cross-Domain Synthesis:** Covers **Domain 8 (`D8.1`–`D8.3`, `10%`)**—unifying `S22` with `MCPServer` v2 (`mcp>=2.0.0`), Streamable HTTP auth (`OAuth 2.1` + `Origin`), tool response shaping, `isError` vs. `is_error`, `tool_search`, and choosing between Built-in Tools, Custom Tools, Skills, and MCP.

---

## 1. The Big Picture (In Plain English)

When multiple Claude apps (a web desk, a Slack bot, and Claude Code) need live access to the same backend API, teams often make three mistakes: duplicating custom tool wrappers everywhere, returning `45-KB` raw database rows that flood context, or importing legacy `mcp 1.x` symbols (`FastMCP`, `streamablehttp_client`) on `mcp>=2.0.0`. `CCDV-F v1.1` tests **capability selection**, **tool craft**, and **`MCPServer` v2 standards**.

**Everyday Analogy — A Shared Utility Socket vs. Re-Wiring Every Appliance:**
A procedural checklist (`SKILL.md`) is an instruction manual. A custom tool inside one app is a hard-wired cord. An **`MCPServer`** is a standardized wall outlet with a circuit breaker (`OAuth 2.1` + `Origin` check) that any authorized Claude app can plug into.

- **Domains Tested (`CCDV-F v1.1`):**
  - **Domain 8 (`10%`):** `D8.1` (Tool schema, `strict: true`, response shaping, recovery errors, `isError` vs. `is_error`, `tool_search`), `D8.2` (`MCPServer` v2, `stdio` vs. Streamable HTTP, OAuth 2.1 + `Origin`), `D8.3` (Built-in vs. Custom vs. Skill vs. MCP)

### Top 3 `CCDV-F v1.1` Mistakes to Watch Out For
1. **Using legacy `mcp 1.x` imports on `mcp>=2.0.0`:** `FastMCP` was replaced by **`MCPServer`** (`from mcp.server import MCPServer`), and `streamablehttp_client` was replaced by **`streamable_http_client`** (with an underscore).
2. **Returning `isError: True` when a valid search finds 0 rows:** An empty search result (`{"matches": []}`) is a **normal result** (`isError: False`), not a tool crash—marking it `isError: True` tricks the agent into retrying endlessly.
3. **Dumping 45 KB of raw JSON or 45+ unsearched tools into context:** Shape responses to minimal actionable fields, and enable **`tool_search`** when the tool catalog grows large (`45+` tools) so unused schemas stay out of the prompt-cache prefix.

---

## 2. Capability & Transport Selection

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    Need["New Capability Needed"] --> Q1{"Procedural playbook\nwith no live external API?"}
    Q1 -->|"Yes"| Skill["SKILL.md\n(Procedural Playbook)"]
    Q1 -->|"No (Live I/O)"| Q2{"Shared across multiple\nClaude apps / teams?"}
    Q2 -->|"No (Single local app)"| Custom["Custom Tool\n(in-process function)"]
    Q2 -->|"Yes"| MCP["MCPServer\n(from mcp.server import MCPServer)"]
    MCP --> Trans{"Local CLI subprocess\nor shared remote service?"}
    Trans -->|"Local machine"| Stdio["stdio Transport"]
    Trans -->|"Shared remote HTTP"| HTTP["Streamable HTTP\n(streamable_http_client +\nOAuth 2.1 + Origin check)"]
```

---

## 3. Core Design Rules (`D8.1`, `D8.2`, `D8.3`)

1. **Fix parameter confusion in the schema & description (`D8.1`):**
   If Claude passes `"Blue Widget"` into `check_stock(sku_id: str)`, do not add a duplicate `check_stock_by_name` tool (causes tool-set bloat). Instead, set `"strict": True` where supported, give a concrete example (`"Exact SKU matching SKU-<digits>, e.g. 'SKU-1234'. Never pass a product name."`), and return a **structured recovery error** (`{"error": "invalid_sku_format", "hint": "Ask user for SKU-XXXX"}`) instead of `"error"`.
2. **Know `isError` (MCP) vs. `is_error` (Messages API):**
   - MCP tool responses use camelCase **`isError`** (set `False` on valid empty search results!).
   - Messages API `tool_result` blocks use snake_case **`is_error`**.
3. **Secure remote Streamable HTTP MCP servers (`D8.2`):**
   Remote HTTP `MCPServer` deployments require **OAuth 2.1 (`RFC 8707`/`9207`)** plus **`Origin` header validation** to block DNS rebinding and Cross-Site Request Forgery (`CSRF`):
   ```python
   # mcp>=2.0.0 (2.3.0) server & Streamable HTTP client pattern
   from mcp.server import MCPServer
   from mcp.client.streamable_http import streamable_http_client

   mcp = MCPServer("inventory")

   @mcp.tool()
   def check_stock(sku_id: str) -> dict[str, object]:
       """Look up live stock using exact SKU format, e.g. 'SKU-1234'."""
       return {"sku_id": sku_id, "available_qty": 42, "warehouse_code": "US-EAST-2"}

   # Client connects via streamable_http_client("https://mcp.internal/mcp", http_client=oauth_httpx)
   ```
   ```json
   // Sample MCP CallToolResult: 0 hits = isError: false (camelCase in MCP; snake_case is_error in Messages API)
   {"isError": false, "content": [{"type": "text", "text": "{\"count\": 0, \"matches\": []}"}]}
   ```
4. **Gate mutating tools, treat `ToolAnnotations` as untrusted, & use `tool_search` at scale (`D8.1`):**
   Keep read-only tools (`check_stock`) automatic, gate mutating tools (`reserve_inventory`, `delete_record`) behind human approval or a `PreToolUse` policy hook, and enable **`tool_search`** when exposing `45+` tools. Note that MCP **`ToolAnnotations`** (`readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint`) are **advisory UI/agent hints only**—never trust third-party annotations as a security boundary.

---

## 4. Practice Questions (Try Before Peeking!)

### Q1. Shared Inventory REST API Across 3 Claude Apps
A web desk, a Slack bot, and Claude Code all need live access to an internal inventory REST API. Currently Claude passes product names into `check_stock(sku_id)`, receives `"error"`, and raw calls return `45-KB` JSON rows. What is the right architecture on `mcp==2.3.0`?

- **A)** Deploy a local `stdio` `FastMCP` subprocess inside each app and return all `45-KB` fields.
- **B)** Build a shared **`MCPServer`** over Streamable HTTP (`streamable_http_client`, OAuth 2.1 + `Origin` check), clarify `sku_id` with `'SKU-1234'` example + recovery error, and shape responses to `{"sku_id", "available_qty", "warehouse_code"}`.
- **C)** Write a `SKILL.md` file explaining how to curl the REST API.
- **D)** Add `check_stock_by_name` and set `isError: True` whenever stock is `0`.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D8.1`–`D8.3` (Tool Design, MCPServer v2, Capability Selection)
- **Why Correct (`B`):** Shared live external I/O across multiple apps belongs in a Streamable HTTP `MCPServer` secured with OAuth 2.1 and `Origin` validation. Fixing the `sku_id` description + recovery error solves parameter confusion without tool bloat, and response shaping cuts 45 KB of noise.
- **Why Other Options Are Incorrect:**
  - **A is wrong:** `FastMCP` is legacy `1.x`, `stdio` is for local subprocesses, and 45-KB payloads bloat context.
  - **C is wrong:** Skills are procedural playbooks, not shared authenticated REST servers.
  - **D is wrong:** Adding duplicate tools causes tool-set bloat, and `0` stock (or empty search) is a valid result (`isError: False`), not a tool crash.
- **When to Pick Which (Exam Hint):** Choose **`MCPServer` (Streamable HTTP + OAuth 2.1 + `Origin`)** for a shared live API, **`stdio`** for a local single-machine CLI, and **`SKILL.md`** for a procedural checklist.

</details>

---

## 5. Self-Check & Exam-Day Memory Hook

- [ ] I know `MCPServer` + `streamable_http_client` (`mcp>=2.0.0`) replaced `FastMCP` + `streamablehttp_client`.
- [ ] I know `isError: False` for empty search results, `isError` (MCP) vs. `is_error` (API), and `tool_search` for `45+` tools.
- [ ] I know when to pick Built-in vs. Custom Tool vs. `SKILL.md` vs. `MCPServer`.

**Exam-Day Memory Hook:** *"Use Skills for portable recipes, custom tools for single-app logic, and `MCPServer` for shared external I/O; shape tool responses, return `isError: False` on valid empty sets, and enable `tool_search` once a catalog grows past 20–45+ tools."*
