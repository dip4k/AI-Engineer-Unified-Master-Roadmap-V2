# 🛠️ Deep-Dive Scenario: Tools, MCP Servers & Capability Selection (`CCDV-F v1.1`)

> 🔗 **Cross-Domain Synthesis:** Covers **Domain 8 (`D8.1`–`D8.3`, `10%`)**—unifying `S22` in [`Scenarios.md`](./Scenarios.md) with `MCPServer` v2 (`mcp>=2.0.0`), Streamable HTTP authentication (`OAuth 2.1` + `Origin`), tool response shaping, `isError` vs. `is_error`, `tool_search`, and choosing between Built-in Tools, Custom Tools, Skills, and Model Context Protocol (`MCP`) with Python 3.12+ examples.

---

## 1. The Big Picture (In Plain English)

When multiple Claude apps (web helpdesk, Slack bot, Claude Code) share one internal backend Application Programming Interface (`API`), three mistakes dominate:
- **🔁 Duplicated wrappers:** Rebuilding custom tool code in every repository instead of sharing one server.
- **🌊 Bloated payloads:** Returning `45-KB` raw database rows that flood the context window.
- **🕰️ Legacy imports:** Using deprecated `mcp 1.x` names (`FastMCP`, `streamablehttp_client`) on `mcp>=2.0.0`.

**Everyday Analogy — A Shared Utility Socket vs. Re-Wiring Every Appliance:**
A procedural checklist (`SKILL.md`) is a paper instruction manual. A custom tool inside one app is a hard-wired power cord. An **`MCPServer`** is a standardized wall outlet with a circuit breaker (`OAuth 2.1` + `Origin` validation) that any authorized Claude application can plug into cleanly.

- **Domains Tested (`CCDV-F v1.1`):**
  - **Domain 8 (`10%`):** `D8.1` (Tool schema, `strict: true`, response shaping, recovery errors, `isError` vs. `is_error`, `tool_search`), `D8.2` (`MCPServer` v2, `stdio` vs. Streamable HTTP, `OAuth 2.1` + `Origin`), `D8.3` (Built-in vs. Custom vs. Skill vs. `MCP`)

### Top 3 `CCDV-F v1.1` Mistakes to Watch Out For
1. **Using legacy `mcp 1.x` imports on `mcp>=2.0.0`:** `FastMCP` was replaced by **`MCPServer`** (`from mcp.server import MCPServer`), and `streamablehttp_client` was replaced by **`streamable_http_client`** (with an underscore).
2. **Returning `isError: True` when a valid search finds `0` rows:** An empty search result (`{"matches": []}`) is a **normal valid result** (`isError: False` in `MCP`), not a tool crash—marking it `isError: True` triggers needless retries.
3. **Dumping `45 KB` of raw JavaScript Object Notation (`JSON`) or `45+` unsearched tools into context:** Shape responses to minimal actionable fields, and enable **`tool_search`** when catalogs reach `45+` tools so unused schemas stay out of the prompt-cache prefix.

---

## 2. Core Terminology & Study-Guide Anchor

- **Authoritative References:** See the [D8 Tools & MCP Study Guide](../Domain-Study-Guides/D8-Tools-and-MCP.md) for the complete Built-in vs. Custom vs. Skill vs. `MCP` decision matrix, `strict: true` (`additionalProperties: false`) schema rules, `isError` (`MCP`) vs. `is_error` (Messages API) details, and `OAuth 2.1` + `Origin` security requirements; and [Quick-Reference.md](../Cheat-Sheets/Quick-Reference.md) for `mcp>=2.0.0` import updates.
- **Related Scenarios:** See `S22` in [`Scenarios.md`](./Scenarios.md) for a focused single-domain drill.

---

## 3. How the System Works (Capability & Transport Flow)

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    Need["New Capability Needed"] --> Q1{"Procedural playbook\nwith no live API?"}
    Q1 -->|"Yes"| Skill["SKILL.md\n(Procedural Playbook)"]
    Q1 -->|"No (Live I/O)"| Q2{"Shared across multiple\nClaude apps / teams?"}
    Q2 -->|"No (Single local app)"| Custom["Custom Tool\n(in-process function)"]
    Q2 -->|"Yes"| MCP["MCPServer\n(mcp.server.MCPServer)"]
    MCP --> Trans{"Local CLI subprocess\nor shared remote service?"}
    Trans -->|"Local machine"| Stdio["stdio Transport"]
    Trans -->|"Shared remote HTTP"| HTTP["Streamable HTTP\n(streamable_http_client +\nOAuth 2.1 + Origin check)"]
```

1. **Pick the capability & transport (`D8.2`, `D8.3`):** Use `SKILL.md` for procedural checklists, custom in-process tools for single-app logic, and `MCPServer` over `stdio` (local) or Streamable HTTP with `OAuth 2.1` + `Origin` checks (shared remote).
2. **Fix schema confusion & shape outputs (`D8.1`):** Clarify parameter formats with examples (`'SKU-1234'`), return structured recovery errors, trim `45-KB` rows to actionable fields, return `isError: False` on valid empty sets, and enable `tool_search` for `45+` tools.

---

## 4. Usage Flow 1: `MCPServer` v2 With Response Shaping & Recovery Errors (`D8.1`, `D8.2`)

**Scenario Delta:** A web desk, Slack bot, and Claude Code share live inventory lookups. Replace legacy `FastMCP` with `MCPServer`, guide Claude away from passing product names via a structured recovery error, and shape `45-KB` warehouse records down to 3 fields (connecting remotely via `from mcp.client.streamable_http import streamable_http_client`).

```python
import re
from mcp.server import MCPServer

mcp = MCPServer("inventory")
SKU_PATTERN = re.compile(r"^SKU-\d{4,}$")


@mcp.tool()
def check_stock(sku_id: str) -> dict[str, object]:
    """Look up live stock using exact SKU format, e.g. 'SKU-1234'. Never pass a product name."""
    if not SKU_PATTERN.match(sku_id):
        return {
            "error": "invalid_sku_format",
            "received": sku_id,
            "hint": "Pass an exact SKU matching 'SKU-<digits>' (for example, 'SKU-1234').",
        }
    return {"sku_id": sku_id, "available_qty": 42, "warehouse_code": "US-EAST-2"}
```

Remember: return `isError: false` in `MCP` `CallToolResult` for valid empty search results (`{"count": 0, "matches": []}`), whereas `is_error` (snake_case) belongs in Messages API `tool_result` blocks. See the [D8 Study Guide](../Domain-Study-Guides/D8-Tools-and-MCP.md) for the full `streamable_http_client` and `tool_search` setup.

---

## 5. Practice Questions (Try Before Peeking!)

### Q1. Shared Inventory REST API Across 3 Claude Apps
A web desk, a Slack bot, and Claude Code all need live access to an internal inventory REST API. Currently Claude passes product names into `check_stock(sku_id)`, receives `"error"`, and raw calls return `45-KB` `JSON` rows. What is the right architecture on `mcp==2.3.0`?

- **A)** Deploy a local `stdio` `FastMCP` subprocess inside each app and return all `45-KB` fields.
- **B)** Build a shared **`MCPServer`** over Streamable HTTP (`streamable_http_client`, `OAuth 2.1` + `Origin` check), clarify `sku_id` with `'SKU-1234'` example + recovery error, and shape responses to `{"sku_id", "available_qty", "warehouse_code"}`.
- **C)** Write a `SKILL.md` file explaining how to curl the REST API.
- **D)** Add `check_stock_by_name` and set `isError: True` whenever stock is `0`.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D8.1`–`D8.3` (Tool Design, `MCPServer` v2, Capability Selection)
- **Why Correct (`B`):** Shared live external `I/O` across multiple apps belongs in a Streamable HTTP `MCPServer` secured with `OAuth 2.1` and `Origin` validation. Fixing the `sku_id` description + recovery error solves parameter confusion without tool bloat, and response shaping cuts `45 KB` of noise.
- **Why Other Options Are Incorrect:**
  - **A is wrong:** `FastMCP` is legacy `1.x`, `stdio` is for local subprocesses, and `45-KB` payloads bloat context.
  - **C is wrong:** Skills are procedural playbooks, not shared authenticated REST servers.
  - **D is wrong:** Adding duplicate tools causes tool-set bloat, and `0` stock (or empty search) is a valid result (`isError: False`), not a tool crash.
- **When to Pick Which (Exam Hint):** Choose **`MCPServer` (Streamable HTTP + `OAuth 2.1` + `Origin`)** for a shared live API, **`stdio`** for a local single-machine `CLI`, and **`SKILL.md`** for a procedural checklist.

</details>

---

### Q2. Scaling Beyond `45+` Tools & `ToolAnnotations` Trust
An agent connects to an `MCPServer` exposing `55` enterprise tools, causing high input token costs and slow prompt-cache warmups. Meanwhile, a developer relies on `readOnlyHint=True` in third-party `ToolAnnotations` to skip `PreToolUse` approval. What two fixes are needed?

- **A)** Enable **`tool_search`** (`_regex` or `_bm25`) to load tools on demand, and enforce real approval gates in **`PreToolUse` / server auth** rather than trusting `ToolAnnotations`.
- **B)** Inline all `55` full schemas into `CLAUDE.md` and trust `readOnlyHint=True`.
- **C)** Switch `isError` to `is_error` on the `MCPServer`.
- **D)** Disable prompt caching whenever more than 10 tools exist.

<details>
<summary>Show Answer & Explanation</summary>

- **Domain & Main Topic:** `D8.1` (Tool Discovery & `MCP` Security)
- **Why Correct (`A`):** `tool_search` keeps large `45+` tool catalogs out of the static prefix until needed, and `ToolAnnotations` are advisory hints only—never a security boundary.
- **Why Other Options Are Incorrect:**
  - **B is wrong:** Inlining `55` schemas into `CLAUDE.md` worsens token bloat, and `ToolAnnotations` can be spoofed by third-party servers.
  - **C is wrong:** `MCP` uses camelCase `isError` (snake_case `is_error` is for Messages API `tool_result`).
  - **D is wrong:** Disabling caching increases input costs unnecessarily.
- **When to Pick Which (Exam Hint):** Use **`tool_search`** when tool counts reach `20–45+`, and treat **`ToolAnnotations` as untrusted UI hints**.

</details>

---

## 6. Self-Check & Exam-Day Memory Hook

**Exam-Day Memory Hook:** *"Use `SKILL.md` for portable recipes, custom tools for single-app logic, and `MCPServer` (`mcp>=2.0.0`, `streamable_http_client`, `OAuth 2.1` + `Origin`) for shared external `I/O`; shape tool responses, return `isError: False` on valid empty sets, treat `ToolAnnotations` as untrusted hints, and enable `tool_search` once a catalog grows past `20–45+` tools."*
