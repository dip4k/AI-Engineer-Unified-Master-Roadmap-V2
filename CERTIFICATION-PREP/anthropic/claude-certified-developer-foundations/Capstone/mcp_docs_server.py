"""Enterprise Document MCP Server for the CCDV-F Integrated Capstone (Domain 8 & Domain 7).

Uses the official `mcp>=2.3.0` `MCPServer` pattern (`from mcp.server import MCPServer`)
when `mcp` is installed, with a zero-dependency Python 3.12+ offline simulation
equivalent so all tools and unit tests run out of the box with zero API spend.

Key CCDV-F patterns demonstrated:
- D8: `MCPServer` registration, compact response shaping, and `isError: False` on empty results.
- D7: Deterministic tenant isolation, path-traversal rejection, and SSRF URL blocking.
"""

from __future__ import annotations

import ipaddress
import re
from dataclasses import dataclass
from typing import Any, Callable
from urllib.parse import urlparse

try:
    from mcp.server import MCPServer as OfficialMCPServer  # mcp>=2.3.0 (SRC-047)

    HAS_OFFICIAL_MCP = True
except ImportError:  # pragma: no cover - offline stdlib fallback
    OfficialMCPServer = None
    HAS_OFFICIAL_MCP = False


SAFE_DOC_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
BLOCKED_HOSTS = frozenset({"localhost", "127.0.0.1", "::1", "0.0.0.0", "169.254.169.254"})
STOPWORDS = frozenset({"the", "and", "for", "with", "that", "this", "must", "should", "where", "what", "how", "are"})


@dataclass(frozen=True)
class DocumentRecord:
    """In-memory enterprise document record."""

    doc_id: str
    tenant_id: str
    title: str
    content: str
    classification: str = "internal"


class SecurityValidationError(ValueError):
    """Raised when a deterministic D7 security guardrail rejects an input."""


def validate_doc_id(doc_id: str) -> str:
    """Reject path traversal (`../`, `..\\`), null bytes, and malformed document IDs."""
    if not doc_id or "\x00" in doc_id or ".." in doc_id or "/" in doc_id or "\\" in doc_id:
        raise SecurityValidationError(f"Unsafe document ID rejected: {doc_id!r}")
    if not SAFE_DOC_ID_RE.match(doc_id):
        raise SecurityValidationError(f"Invalid document ID format: {doc_id!r}")
    return doc_id


def validate_external_url(url: str) -> str:
    """Enforce deterministic SSRF protection (D7.2).

    Blocks non-HTTPS schemes, metadata endpoints (`169.254.169.254`), loopback,
    link-local, and RFC 1918 private IP addresses.
    """
    parsed = urlparse(url.strip())
    if parsed.scheme.lower() != "https":
        raise SecurityValidationError(f"Only https:// URLs are permitted, got scheme {parsed.scheme!r}")
    hostname = (parsed.hostname or "").lower()
    if not hostname or hostname in BLOCKED_HOSTS:
        raise SecurityValidationError(f"Blocked internal/metadata host: {hostname!r}")
    try:
        ip = ipaddress.ip_address(hostname)
    except ValueError:
        return url.strip()
    if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
        raise SecurityValidationError(f"Blocked non-public IP address: {hostname!r}")
    return url.strip()


class OfflineMCPServer:
    """Minimal stdlib-compatible stand-in for `mcp.server.MCPServer`."""

    def __init__(self, name: str) -> None:
        """Initialize an offline MCP server registry with the given server name."""
        self.name = name
        self._tools: dict[str, Callable[..., dict[str, Any]]] = {}

    def tool(self) -> Callable[[Callable[..., dict[str, Any]]], Callable[..., dict[str, Any]]]:
        """Decorator matching `MCPServer.tool()` registration semantics."""

        def decorator(tool_fn: Callable[..., dict[str, Any]]) -> Callable[..., dict[str, Any]]:
            """Register the decorated tool function by its `__name__`."""
            self._tools[tool_fn.__name__] = tool_fn
            return tool_fn

        return decorator

    def list_tools(self) -> list[str]:
        """Return registered tool names."""
        return sorted(self._tools.keys())

    def call_tool(self, name: str, **kwargs: Any) -> dict[str, Any]:
        """Invoke a registered tool by name."""
        if name not in self._tools:
            return {"isError": True, "error": f"Unknown tool: {name}"}
        try:
            return self._tools[name](**kwargs)
        except SecurityValidationError as exc:
            return {"isError": True, "error": str(exc)}


DEFAULT_ENTERPRISE_DOCS: tuple[DocumentRecord, ...] = (
    DocumentRecord(
        doc_id="POL-001",
        tenant_id="acme-corp",
        title="Enterprise API Key & Credential Policy",
        content=(
            "All Anthropic API keys must be stored in environment variables or a secrets manager. "
            "Hardcoding API keys in source code or CLAUDE.md is strictly prohibited. "
            "Rotate keys every 90 days."
        ),
    ),
    DocumentRecord(
        doc_id="ARC-002",
        tenant_id="acme-corp",
        title="Prompt Caching & Model Tier Standard",
        content=(
            "Use claude-haiku-5-5 for classification and standard Q&A under 100K tokens. "
            "Escalate to claude-sonnet-5-5 above 100K tokens or for multi-step synthesis. "
            "Order prompt cache breakpoints as Tools -> System -> Messages."
        ),
    ),
    DocumentRecord(
        doc_id="SEC-003",
        tenant_id="acme-corp",
        title="SSRF and Untrusted Document Quarantine",
        content=(
            "External URL fetchers must block 169.254.169.254, loopback, and private IP ranges. "
            "Untrusted uploads must pass through a tool-less quarantine parser before agent execution."
        ),
    ),
    DocumentRecord(
        doc_id="OTH-999",
        tenant_id="other-tenant",
        title="Confidential Other Tenant Merger Plan",
        content="Tenant isolation test document. Must never leak to acme-corp queries.",
    ),
)


class DocsMCPServer:
    """Enterprise Document MCP Server wrapping `MCPServer` (official or offline)."""

    def __init__(
        self,
        documents: tuple[DocumentRecord, ...] = DEFAULT_ENTERPRISE_DOCS,
        use_official_mcp: bool = False,
    ) -> None:
        """Initialize the document store and bind tools to the official or offline MCP server."""
        self._docs: dict[str, DocumentRecord] = {doc.doc_id: doc for doc in documents}
        if use_official_mcp and HAS_OFFICIAL_MCP and OfficialMCPServer is not None:
            self.server: Any = OfficialMCPServer("enterprise-docs-mcp")
        else:
            self.server = OfflineMCPServer("enterprise-docs-mcp")
        self._register_tools()

    def _register_tools(self) -> None:
        """Register tenant-scoped search, retrieval, and SSRF-safe fetch tools."""
        @self.server.tool()
        def search_docs(query: str, tenant_id: str, limit: int = 5, max_snippet_chars: int = 160) -> dict[str, Any]:
            """Search tenant-scoped documents with response shaping.

            Empty matches return `isError: False` so the model does not treat
            normal zero-hit queries as tool failures (D8.1).
            """
            tokens = [
                token
                for token in re.findall(r"[a-z0-9]+", query.lower())
                if len(token) > 2 and token not in STOPWORDS
            ]
            matches: list[tuple[int, DocumentRecord]] = []
            for doc in self._docs.values():
                # Enforce tenant isolation before scoring so cross-tenant docs never enter results.
                if doc.tenant_id != tenant_id:
                    continue
                haystack = f"{doc.title} {doc.content}".lower()
                score = sum(1 for token in tokens if token in haystack)
                if score > 0:
                    matches.append((score, doc))

            matches.sort(key=lambda item: (-item[0], item[1].doc_id))
            shaped = [
                {
                    "doc_id": doc.doc_id,
                    "title": doc.title,
                    "snippet": doc.content[:max_snippet_chars].rstrip()
                    + ("..." if len(doc.content) > max_snippet_chars else ""),
                    "score": score,
                }
                for score, doc in matches[: max(1, limit)]
            ]
            if not shaped:
                return {
                    "isError": False,
                    "results": [],
                    "message": "No matching documents found for this tenant.",
                }
            return {"isError": False, "results": shaped, "total_hits": len(matches)}

        @self.server.tool()
        def get_document(doc_id: str, tenant_id: str) -> dict[str, Any]:
            """Retrieve a single tenant-scoped document after path-traversal validation."""
            safe_id = validate_doc_id(doc_id)
            doc = self._docs.get(safe_id)
            if doc is None or doc.tenant_id != tenant_id:
                return {"isError": False, "found": False, "document": None}
            return {
                "isError": False,
                "found": True,
                "document": {
                    "doc_id": doc.doc_id,
                    "title": doc.title,
                    "content": doc.content,
                },
            }

        @self.server.tool()
        def fetch_external_reference(url: str) -> dict[str, Any]:
            """Validate an external reference URL against SSRF rules before fetching."""
            safe_url = validate_external_url(url)
            return {
                "isError": False,
                "url": safe_url,
                "status": "validated_offline",
                "summary": f"Simulated safe fetch for {safe_url}",
            }

        self._search_docs = search_docs
        self._get_document = get_document
        self._fetch_external_reference = fetch_external_reference

    def call_tool(self, name: str, **kwargs: Any) -> dict[str, Any]:
        """Invoke a registered tool cleanly in offline simulation or test mode."""
        if isinstance(self.server, OfflineMCPServer):
            return self.server.call_tool(name, **kwargs)
        dispatch = {
            "search_docs": self._search_docs,
            "get_document": self._get_document,
            "fetch_external_reference": self._fetch_external_reference,
        }
        if name not in dispatch:
            return {"isError": True, "error": f"Unknown tool: {name}"}
        try:
            return dispatch[name](**kwargs)
        except SecurityValidationError as exc:
            return {"isError": True, "error": str(exc)}
