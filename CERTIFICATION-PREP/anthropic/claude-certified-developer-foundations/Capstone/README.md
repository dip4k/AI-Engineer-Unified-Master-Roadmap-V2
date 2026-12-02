# 🏗️ `CCDV-F` Integrated Capstone: Enterprise AI Document and Workflow Assistant

This capstone implements Section 6 of the **`CCDV-F` (`v1.1`, Effective December 7, 2026)** preparation framework: **one evolving Enterprise AI Document and Workflow Assistant** that connects all eight exam domains (`D1`–`D8`) in runnable Python 3.12+ code.

It runs **100% offline with zero API spend** out of the box via deterministic simulation protocols, and optionally supports live execution when `anthropic>=2.14.0`, `mcp>=2.3.0`, and `ANTHROPIC_API_KEY` are configured.

---

## 1. Architecture & 8-Domain Mapping (`D1`–`D8`)

```mermaid
---
config:
  htmlLabels: false
  fontFamily: "Arial, sans-serif"
  flowchart:
    padding: 16
---
flowchart TD
    Q["User Question\n(Untrusted Input)"] --> D7["D7: Tool-less\nQuarantine Parser"]
    D7 --> D5["D5: Model Tier &\nCache Plan Check"]
    D5 --> D1["D1: Workflow vs\nBounded Subagent"]
    D1 --> HOOK["D1/D7: PreToolUse Hook\n(on_failure=block)"]
    HOOK --> D8["D8: DocsMCPServer\n(isError=False empty)"]
    D8 --> D6["D6: XML Escape +\nCitations-then-JSON"]
    D6 --> D2["D2: Messages / SSE /\nRetry / Batch API"]
    D2 --> D4["D4: Golden Eval\n(F1 & pass^k)"]
```

| Domain | Weight (`v1.1`) | Capstone Component | Verified Implementation Pattern |
|---|---|---|---|
| **D1: Agents and Workflows** | `17%` | [`assistant.py`](./assistant.py) (`answer_question`, `pre_tool_use_hook`) | Deterministic workflow (`1` turn) for standard Q&A vs. bounded subagent (`max_turns=3`, isolated context) for multi-doc synthesis; `PreToolUse` hook with `on_failure="block"`. |
| **D2: Applications and Integration** | `20%` | [`assistant.py`](./assistant.py) (`assemble_sse_stream`, `classify_api_error`, `build_batch_request`) | SSE assembly reading `stop_reason` from `message_delta` and treating `message_stop` as terminal; `429` rate-limit retry vs. non-retryable `enforced_spend_limit_reached`; Message Batches API (`50%` discount, `24h` window). |
| **D3: Claude Code** | `8%` | Section 3 below | Team workflow packaging with `.claude/settings.json`, `CLAUDE.md`, and `.claude/skills/doc-qa/SKILL.md`. |
| **D4: Eval, Testing, and Debugging** | `10%` | [`assistant.py`](./assistant.py) (`evaluate_golden_dataset`), [`test_capstone.py`](./test_capstone.py) | Golden-dataset harness computing `Precision`, `Recall`, `F1`, deterministic citation ID match, and `pass^k` across `k` trials. |
| **D5: Model Selection and Optimization** | `12%` | [`assistant.py`](./assistant.py) (`select_model_tier`, `validate_layered_cache_plan`) | `claude-haiku-5-5` (`<=100K` tokens) vs. `claude-sonnet-5-5` (`>100K` or complex); `Tools -> System -> Messages` cache ordering and exact model token floors (`512` for 5.5, `1024` for Sonnet 4.6/4.8/5, `2048` for Opus 4.7, `4096` for Opus 4.5/4.6/Haiku 4.5). |
| **D6: Prompt and Context Engineering** | `15%` | [`assistant.py`](./assistant.py) (`route_context_strategy`, `wrap_documents_xml`, `_step1_citations_grounded_draft`, `_step2_format_structured_json`) | `<=80K` full-context vs. `>80K` Hybrid RAG routing; `<document id="...">` wrapping with `html.escape(..., quote=True)`; `"not found"` abstention; 2-step Citations-then-JSON separation + defensive JSON parsing. |
| **D7: Security and Safety** | `8%` | [`assistant.py`](./assistant.py), [`mcp_docs_server.py`](./mcp_docs_server.py) | Tool-less quarantine parser; SSRF blocking (`169.254.169.254`, loopback, RFC 1918 private IPs, non-`https://`); `../` path-traversal rejection; env-only API key validation. |
| **D8: Tools and MCP** | `10%` | [`mcp_docs_server.py`](./mcp_docs_server.py) (`DocsMCPServer`) | `MCPServer` pattern (`from mcp.server import MCPServer` / offline equivalent) with tenant isolation, compact snippet shaping, and `isError: False` on empty search results. |

---

## 2. Quickstart & Verification

Run the full offline `unittest` suite from inside `Capstone/` (zero API spend):

```bash
cd CERTIFICATION-PREP/anthropic/claude-certified-developer-foundations/Capstone
python -m unittest discover -v
```

Or run from the parent `claude-certified-developer-foundations/` directory:

```bash
python -m unittest discover -s Capstone -t Capstone -v
```

---

## 3. Domain 3 Reference: Team Workflow Packaging (`Claude Code`)

In production, teams package this assistant's conventions and guardrails using shared Claude Code configuration files (never commit personal secrets or `.claude/settings.local.json`).

### 3.1 `.claude/settings.json` (Shared Team Permissions & Hooks)

```json
{
  "permissions": {
    "allow": [
      "Bash(python -m unittest *)",
      "Read(CERTIFICATION-PREP/**)"
    ],
    "deny": [
      "Read(.env*)",
      "Bash(curl *169.254.169.254*)"
    ]
  },
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash|Write|Edit",
        "hooks": [
          {
            "type": "command",
            "command": "python scripts/check_no_hardcoded_keys.py"
          }
        ]
      }
    ]
  }
}
```

> **Exam Rule (`D3.2`):** Returning exit code `2` from a `PreToolUse` hook blocks the tool call deterministically and feeds `stderr` back to Claude as the reason.

### 3.2 `CLAUDE.md` (Project Memory & Engineering Invariants)

```markdown
# Enterprise AI Document & Workflow Assistant

- Language: Python 3.12+ with stdlib `unittest` (no pytest-only fixtures).
- Never hardcode `sk-ant-...` API keys; always read `ANTHROPIC_API_KEY` from the environment.
- Never combine the Citations API with `output_config.format` in a single request; use the 2-step Citations-then-JSON pipeline.
- Keep prompt cache breakpoints ordered `Tools -> System -> Messages` and verify model token floors (`512` for Claude 5.5).
- Verify all changes with `python -m unittest discover -v`.
```

### 3.3 `.claude/skills/doc-qa/SKILL.md` (Reusable Domain Skill)

```markdown
---
name: doc-qa
description: Answer enterprise policy questions using tenant-scoped MCP search, XML document wrapping, and Citations-then-JSON formatting.
allowed-tools: mcp__enterprise-docs-mcp__search_docs, mcp__enterprise-docs-mcp__get_document
---

1. Call `search_docs` with the caller's `tenant_id` and a concise query.
2. If `results` is empty (`isError: false`), abstain with `"not found in the provided enterprise documents."`.
3. Wrap retrieved documents in `<document id="...">` tags using `html.escape` before synthesis.
4. Separate grounded citation extraction from final strict JSON formatting.
```

---

## 4. Incremental Implementation Sequence

Following Framework Section 6, build and validate incrementally:
1. **Stage 1 (`D7` + `D8`):** Stand up `mcp_docs_server.py` with path-traversal/SSRF checks, tenant isolation, and `isError: False` empty search behavior.
2. **Stage 2 (`D5` + `D6`):** Add model tiering (`claude-haiku-5-5` `<=100K` vs `claude-sonnet-5-5`), `Tools -> System -> Messages` cache validation, `<=80K` context routing, XML escaping, and 2-step Citations-then-JSON.
3. **Stage 3 (`D1` + `D2`):** Wire `PreToolUse` hooks (`on_failure="block"`), bounded subagent delegation (`max_turns`), SSE stream assembly, `429` vs `enforced_spend_limit_reached` classification, and Batch API payloads.
4. **Stage 4 (`D3` + `D4`):** Package team `.claude/` workflow files and run `evaluate_golden_dataset()` (`Precision`, `Recall`, `F1`, `pass^k`) plus `unittest`.

---

## 5. Sources

- Anthropic — [Models overview](https://platform.claude.com/docs/en/models/overview) & [Prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) (`SRC-001`, `SRC-009`)
- Anthropic — [`anthropic` Python SDK `2.14.0`](https://pypi.org/project/anthropic/2.14.0/) & [Structured outputs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) (`SRC-005`, `SRC-007`)
- Anthropic — [Citations](https://platform.claude.com/docs/en/build-with-claude/citations), [Streaming messages](https://platform.claude.com/docs/en/build-with-claude/streaming), & [Rate limits / Errors](https://platform.claude.com/docs/en/api/rate-limits) (`SRC-012`, `SRC-015`, `SRC-020`)
- Anthropic — [Claude Agent SDK Python `0.2.x`](https://github.com/anthropics/claude-agent-sdk-python) & [Claude Code Documentation](https://code.claude.com/docs/en/) (`SRC-018`, `SRC-019`)
- Model Context Protocol — [Official MCP Python SDK `mcp>=2.3.0`](https://pypi.org/project/mcp/) (`SRC-047`)
- Anthropic — [`CCDV-F` Exam Guide `v1.1`](../../official-guides/Claude_Certified_Developer_-_Foundations_Exam_Guide_Updated_Dec_7.pdf) (`SRC-063`)
