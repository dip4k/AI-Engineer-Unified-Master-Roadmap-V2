# 🛠️ Deep-Dive Scenario: Tools, MCP Servers & Capability Selection (`CCDV-F v1.1`)

> 🔗 **Cross-Domain Synthesis:** Covers **Domain 8 (`D8.1`–`D8.3`, `10%`)**—unifying `S22` in [`Scenarios.md`](./Scenarios.md) with `MCPServer` v2 (`mcp>=2.0.0`), Streamable HTTP authentication (`OAuth 2.1` + `Origin`), tool response shaping, `isError` vs. `is_error`, `tool_search`, and choosing between Built-in Tools, Custom Tools, Skills, and Model Context Protocol (`MCP`) with complete Python 3.12+ examples.

---

## 1. The Big Picture (In Plain English)

When multiple Claude applications (for example, a web helpdesk, a Slack bot, and Claude Code) all need live access to the same internal backend Application Programming Interface (`API`), teams commonly make three mistakes: duplicating custom tool wrappers in every codebase, returning `45-KB` raw database rows that flood the context window, or importing legacy `mcp 1.x` symbols (`FastMCP`, `streamablehttp_client`) on `mcp>=2.0.0`. `CCDV-F v1.1` tests **capability selection**, **tool craft**, and **`MCPServer` v2 standards**.

**Everyday Analogy — A Shared Utility Socket vs. Re-Wiring Every Appliance:**
A procedural checklist (`SKILL.md`) is a paper instruction manual. A custom tool inside one app is a hard-wired power cord. An **`MCPServer`** is a standardized wall outlet with a circuit breaker (`OAuth 2.1` + `Origin` validation) that any authorized Claude application can plug into cleanly.

- **Domains Tested (`CCDV-F v1.1`):**
  - **Domain 8 (`10%`):** `D8.1` (Tool schema, `strict: true`, response shaping, recovery errors, `isError` vs. `is_error`, `tool_search`), `D8.2` (`MCPServer` v2, `stdio` vs. Streamable HTTP, `OAuth 2.1` + `Origin`), `D8.3` (Built-in vs. Custom vs. Skill vs. `MCP`)

### Top 3 `CCDV-F v1.1` Mistakes to Watch Out For
1. **Using legacy `mcp 1.x` imports on `mcp>=2.0.0`:** `FastMCP` was replaced by **`MCPServer`** (`from mcp.server import MCPServer`), and `streamablehttp_client` was replaced by **`streamable_http_client`** (with an underscore).
2. **Returning `isError: True` when a valid search finds `0` rows:** An empty search result (`{"matches": []}`) is a **normal valid result** (`isError: False`), not a tool crash—marking it `isError: True` tricks the agent into retrying endlessly.
3. **Dumping `45 KB` of raw JavaScript Object Notation (`JSON`) or `45+` unsearched tools into context:** Shape responses to minimal actionable fields, and enable **`tool_search`** when the tool catalog grows large (`45+` tools) so unused schemas stay out of the prompt-cache prefix.

---

## 2. Key Terms Explained Simply (Focused on Real Use Cases)

| Term | Plain-English Meaning | Why It Matters in Production |
|---|---|---|
| **`MCPServer` (`mcp>=2.0.0`)** | The modern Python `MCP` server class (`from mcp.server import MCPServer`) replacing legacy `FastMCP`. | Lets you expose tools, resources, and prompts once so any `MCP`-compatible Claude app can connect. |
| **`stdio` vs. Streamable HTTP** | `stdio` runs a local Command-Line Interface (`CLI`) subprocess on one machine; Streamable HTTP (`streamable_http_client`) serves remote shared services over Hypertext Transfer Protocol (`HTTP`). | Pick `stdio` for local developer tools (like a local Git helper) and Streamable HTTP for shared team/cloud services. |
| **`OAuth 2.1` + `Origin` Check** | Standard authentication (`RFC 8707`/`9207`) plus `Origin` header validation on remote Streamable HTTP `MCP` servers. | Blocks unauthorized callers, DNS rebinding, and Cross-Site Request Forgery (`CSRF`) attacks. |
| **`isError` vs. `is_error`** | `MCP` tool results use camelCase `isError`; Messages API `tool_result` blocks use snake_case `is_error`. | Returning `isError: False` on `0` search hits tells Claude the search succeeded with an empty set instead of crashing. |
| **Response Shaping** | Filtering a `45-KB` raw API payload down to the 3–5 fields Claude actually needs (for example, `sku_id`, `available_qty`, `warehouse_code`). | Keeps context lean, lowers token cost, and prevents irrelevant fields from distracting the model. |
| **`tool_search` (`_regex` / `_bm25`)** | On-demand tool discovery (`tool_search_tool_regex_20251119` or `_bm25_20251119`) for catalogs with `20–45+` tools. | Avoids loading dozens of unused JSON schemas into every request's prompt-cache prefix. |
| **`ToolAnnotations` (Untrusted)** | Advisory metadata hints on `MCP` tools (`readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint`). | Useful for User Interface (`UI`) hints, **never** a security boundary—always enforce real gates in `PreToolUse` hooks or server auth. |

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
    Need["New Capability Needed"] --> Q1{"Procedural playbook\nwith no live external API?"}
    Q1 -->|"Yes"| Skill["SKILL.md\n(Procedural Playbook)"]
    Q1 -->|"No (Live I/O)"| Q2{"Shared across multiple\nClaude apps / teams?"}
    Q2 -->|"No (Single local app)"| Custom["Custom Tool\n(in-process function)"]
    Q2 -->|"Yes"| MCP["MCPServer\n(from mcp.server import MCPServer)"]
    MCP --> Trans{"Local CLI subprocess\nor shared remote service?"}
    Trans -->|"Local machine"| Stdio["stdio Transport"]
    Trans -->|"Shared remote HTTP"| HTTP["Streamable HTTP\n(streamable_http_client +\nOAuth 2.1 + Origin check)"]
```

### Step-by-Step Walkthrough of Tool & `MCP` Design
1. **Pick the right capability (`D8.3`):** Use `SKILL.md` for reusable procedural instructions, a custom in-process tool for a single app, and `MCPServer` when multiple Claude apps share live external input/output (`I/O`).
2. **Pick the right transport (`D8.2`):** Use `stdio` for local single-user subprocesses; use Streamable HTTP (`streamable_http_client`) with `OAuth 2.1` and `Origin` header validation for shared remote services.
3. **Fix parameter confusion in the schema (`D8.1`):** Instead of creating duplicate tools (`check_stock_by_name`), set `"strict": True` (requiring `additionalProperties: false`), include an explicit format example (`'SKU-1234'`), and return a structured recovery error on bad input.
4. **Shape outputs & scale with `tool_search` (`D8.1`):** Return only minimal actionable fields, set `isError: False` for valid empty results, and enable `tool_search` when catalogs reach `45+` tools.

---

## 4. Usage Flow 1: `MCPServer` v2 With Response Shaping & Recovery Errors (`D8.1`, `D8.2`)

**Use Case:** A web desk, a Slack bot, and Claude Code all need live inventory lookups. Previously, Claude passed product names (`"Blue Widget"`) into `check_stock(sku_id)`, received a vague `"error"`, and raw calls returned `45-KB` JSON rows.

### Complete Python 3.12+ `MCPServer` (`mcp>=2.0.0`) Implementation

```python
import re
from mcp.server import MCPServer

mcp = MCPServer("inventory")
SKU_PATTERN = re.compile(r"^SKU-\d{4,}$")


@mcp.tool()
def check_stock(sku_id: str) -> dict[str, object]:
    """Look up live stock using exact SKU format, e.g. 'SKU-1234'. Never pass a product name."""
    if not SKU_PATTERN.match(sku_id):
        # Structured recovery error guides Claude to ask or look up the SKU instead of guessing.
        return {
            "error": "invalid_sku_format",
            "received": sku_id,
            "hint": "Pass an exact SKU matching 'SKU-<digits>' (for example, 'SKU-1234').",
        }

    # Shape the 45-KB warehouse record down to the 3 actionable fields Claude needs.
    return {
        "sku_id": sku_id,
        "available_qty": 42,
        "warehouse_code": "US-EAST-2",
    }
```

### Connecting From a Remote Client (`streamable_http_client`)
```python
from mcp.client.streamable_http import streamable_http_client

# Connect to the remote OAuth 2.1-protected MCPServer (note the underscore in streamable_http_client):
# async with streamable_http_client("https://mcp.internal/mcp", http_client=oauth_httpx) as (read, write, _):
#     ...
```

**Sample `MCP` `CallToolResult` for a valid search returning `0` items:**
```json
{
  "isError": false,
  "content": [
    {
      "type": "text",
      "text": "{\"count\": 0, \"matches\": []}"
    }
  ]
}
```
Remember: `0` matches is a valid empty set (`isError: false` in `MCP`), whereas `is_error` (snake_case) is used inside Messages API `tool_result` blocks.

---

## 5. Decision Tree: Spotting the Exam Trap Fast

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    Q{"What tool or MCP bug\nappears in the stem?"} -->|"Code imports FastMCP or\nstreamablehttp_client"| S1["D8.2: Upgrade to MCPServer\n+ streamable_http_client\n(mcp >= 2.0.0)"]
    Q -->|"Valid search with 0 hits\nsets isError: True"| S2["D8.1: Return isError: False\non valid empty result sets"]
    Q -->|"Claude passes product name\ninstead of SKU-1234"| S3["D8.1: Clarify schema +\nexample + recovery error\n(no duplicate tool)"]
    Q -->|"50+ tool schemas bloat\nprompt-cache prefix"| S4["D8.1: Enable tool_search\n(regex or bm25)"]
    Q -->|"App trusts readOnlyHint\nin ToolAnnotations"| S5["D8.1: Treat ToolAnnotations\nas untrusted; enforce in\nPreToolUse / server auth"]
```

---

## 6. Practice Questions (Try Before Peeking!)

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

## 7. Self-Check & Exam-Day Memory Hook

- [ ] I know `MCPServer` + `streamable_http_client` (`mcp>=2.0.0`) replaced `FastMCP` + `streamablehttp_client`.
- [ ] I know `isError: False` for empty search results, `isError` (`MCP`) vs. `is_error` (Messages API), and `tool_search` for `45+` tools.
- [ ] I treat `ToolAnnotations` as untrusted hints, secure Streamable HTTP with `OAuth 2.1` + `Origin`, and choose cleanly between Built-in, Custom Tool, `SKILL.md`, and `MCPServer`.

**Exam-Day Memory Hook:** *"Use Skills for portable recipes, custom tools for single-app logic, and `MCPServer` (`OAuth 2.1` + `Origin`) for shared external `I/O`; shape tool responses, return `isError: False` on valid empty sets, and enable `tool_search` once a catalog grows past 20–45+ tools."*
