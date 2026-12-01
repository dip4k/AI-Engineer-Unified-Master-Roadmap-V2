"""Offline-reproducible P3 Claims & Customer MCP Tool Gateway (Python 3.12+).

Implements the core Module M05 mechanics without requiring external packages:
1. Typed read-only vs. mutating tool registry with strict JSON-Schema validation
   (``additionalProperties: False``) and approval-token gating.
2. Application-level idempotency store (same key + same payload -> cached replay;
   same key + different payload -> ``IdempotencyConflictError``).
3. Async ``202 Accepted`` job tracker (``Location`` + ``Retry-After`` polling -> ``200``).
4. Anthropic SSE stream frame parser (``message_start`` .. ``message_stop``,
   mid-stream ``event: error``, and forward-compatible ignoring of unknown events).
5. ``tool_search`` deferred-catalog validator (enforces >= 1 non-deferred tool)
   and Programmatic Tool Calling (PTC) / cloud-provider parity validator.
6. MCP ``2026-07-28`` stateless HTTP simulator (``Origin`` validation -> 403,
   ``Mcp-Method`` / ``Mcp-Name`` routing, ``server/discover`` with ``ttlMs`` /
   ``cacheScope``, and Multi-Request Tool Resolution ``input_required`` +
   opaque ``requestState``).

Optional live SDK adapters (``anthropic>=2.14.0``, ``mcp>=2.3.0``) are lazily
imported inside guarded helper functions so all tests run offline on stdlib.
"""

from __future__ import annotations

import hashlib
import json
import re
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Sequence


# ---------------------------------------------------------------------------
# Exceptions
# ---------------------------------------------------------------------------


class SchemaValidationError(ValueError):
    """Raised when tool input fails strict JSON-Schema validation."""


class ApprovalRequiredError(PermissionError):
    """Raised when a mutating tool is called without a valid approval token."""


class IdempotencyConflictError(RuntimeError):
    """Raised when an idempotency key is reused with a different payload (409)."""


class CatalogValidationError(ValueError):
    """Raised when a deferred tool catalog violates platform rules (400)."""


class ProviderParityError(ValueError):
    """Raised when a requested tool feature is unsupported by a cloud provider."""


class MidStreamSSEError(RuntimeError):
    """Raised when an SSE stream emits an ``event: error`` frame after HTTP 200."""


class MCPOriginError(PermissionError):
    """Raised when an MCP HTTP request fails ``Origin`` validation (403)."""


# ---------------------------------------------------------------------------
# 1. Typed Tool Registry, Strict Schema Validation & Approval Gate
# ---------------------------------------------------------------------------


class ToolMode(str, Enum):
    READ_ONLY = "read_only"
    MUTATING = "mutating"


@dataclass(frozen=True, slots=True)
class ToolSpec:
    """Declarative specification for a gateway tool."""

    name: str
    description: str
    mode: ToolMode
    input_schema: dict[str, Any]
    defer_loading: bool = False
    allowed_callers: tuple[str, ...] = ("direct",)
    requires_approval: bool = False


_JSON_TYPE_VALIDATORS: dict[str, Callable[[Any], bool]] = {
    "string": lambda v: isinstance(v, str),
    "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
    "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "boolean": lambda v: isinstance(v, bool),
    "array": lambda v: isinstance(v, list),
    "object": lambda v: isinstance(v, dict),
}


def validate_tool_input(schema: dict[str, Any], payload: Any) -> None:
    """Validate ``payload`` against a strict JSON Schema subset.

    Enforces ``additionalProperties: False`` when set, required fields,
    primitive/container types, ``enum``, ``minLength``, ``minimum``, and ``maximum``.
    """
    if not isinstance(payload, dict):
        raise SchemaValidationError("Tool input payload must be a JSON object.")

    properties: dict[str, dict[str, Any]] = schema.get("properties", {})
    required: list[str] = schema.get("required", [])
    additional_properties = schema.get("additionalProperties", True)

    for req_field in required:
        if req_field not in payload:
            raise SchemaValidationError(f"Missing required field: '{req_field}'.")

    if additional_properties is False:
        unexpected = sorted(set(payload.keys()) - set(properties.keys()))
        if unexpected:
            raise SchemaValidationError(
                f"Unexpected additionalProperties not allowed: {unexpected}."
            )

    for key, value in payload.items():
        if key not in properties:
            continue
        prop_schema = properties[key]
        expected_type = prop_schema.get("type")
        if expected_type is not None:
            validator = _JSON_TYPE_VALIDATORS.get(expected_type)
            if validator is None or not validator(value):
                raise SchemaValidationError(
                    f"Field '{key}' expected type '{expected_type}', "
                    f"got '{type(value).__name__}'."
                )

        if "enum" in prop_schema and value not in prop_schema["enum"]:
            raise SchemaValidationError(
                f"Field '{key}' value {value!r} not in allowed enum {prop_schema['enum']}."
            )

        if isinstance(value, str) and "minLength" in prop_schema:
            if len(value) < prop_schema["minLength"]:
                raise SchemaValidationError(
                    f"Field '{key}' length {len(value)} < minLength {prop_schema['minLength']}."
                )

        if isinstance(value, (int, float)) and not isinstance(value, bool):
            if "minimum" in prop_schema and value < prop_schema["minimum"]:
                raise SchemaValidationError(
                    f"Field '{key}' value {value} < minimum {prop_schema['minimum']}."
                )
            if "maximum" in prop_schema and value > prop_schema["maximum"]:
                raise SchemaValidationError(
                    f"Field '{key}' value {value} > maximum {prop_schema['maximum']}."
                )


# ---------------------------------------------------------------------------
# 2. Application-Level Idempotency Store
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class IdempotencyRecord:
    key: str
    request_hash: str
    response: dict[str, Any]


class IdempotencyStore:
    """In-memory application-level idempotency store.

    Anthropic ``POST /v1/messages`` does not honor a server-side
    ``Idempotency-Key`` header (SRC-005). Mutating tools must enforce
    idempotency at the application gateway layer.
    """

    def __init__(self) -> None:
        self._records: dict[str, IdempotencyRecord] = {}

    @staticmethod
    def compute_request_hash(tool_name: str, payload: dict[str, Any]) -> str:
        canonical = json.dumps(
            {"tool": tool_name, "payload": payload},
            sort_keys=True,
            separators=(",", ":"),
        )
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    def execute_once(
        self,
        idempotency_key: str,
        tool_name: str,
        payload: dict[str, Any],
        executor: Callable[[], dict[str, Any]],
    ) -> dict[str, Any]:
        if not idempotency_key or not idempotency_key.strip():
            raise ValueError("idempotency_key must be a non-empty string.")

        req_hash = self.compute_request_hash(tool_name, payload)
        existing = self._records.get(idempotency_key)
        if existing is not None:
            if existing.request_hash != req_hash:
                raise IdempotencyConflictError(
                    f"Idempotency key '{idempotency_key}' already used with a "
                    "different request payload."
                )
            replayed = dict(existing.response)
            replayed["idempotent_replay"] = True
            return replayed

        result = executor()
        stored = dict(result)
        stored["idempotent_replay"] = False
        self._records[idempotency_key] = IdempotencyRecord(
            key=idempotency_key,
            request_hash=req_hash,
            response=stored,
        )
        return dict(stored)


# ---------------------------------------------------------------------------
# 3. Async 202 Accepted Job Tracker (Location + Retry-After -> 200)
# ---------------------------------------------------------------------------


class JobStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


@dataclass(slots=True)
class AsyncJobRecord:
    job_id: str
    tool_name: str
    payload: dict[str, Any]
    status: JobStatus = JobStatus.PENDING
    retry_after_seconds: int = 2
    polls_until_complete: int = 2
    poll_count: int = 0
    result: dict[str, Any] | None = None
    error: str | None = None

    @property
    def location(self) -> str:
        return f"/v1/jobs/{self.job_id}"


class AsyncJobTracker:
    """Simulates HTTP 202 Accepted -> Location + Retry-After polling -> 200 OK."""

    def __init__(self) -> None:
        self._jobs: dict[str, AsyncJobRecord] = {}

    def submit(
        self,
        tool_name: str,
        payload: dict[str, Any],
        *,
        retry_after_seconds: int = 2,
        polls_until_complete: int = 2,
        final_result: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        job_id = f"job_{uuid.uuid4().hex[:12]}"
        record = AsyncJobRecord(
            job_id=job_id,
            tool_name=tool_name,
            payload=dict(payload),
            status=JobStatus.PENDING,
            retry_after_seconds=retry_after_seconds,
            polls_until_complete=max(1, polls_until_complete),
            result=final_result
            if final_result is not None
            else {"tool": tool_name, "status": "completed", "payload": dict(payload)},
        )
        self._jobs[job_id] = record
        return {
            "status_code": 202,
            "headers": {
                "Location": record.location,
                "Retry-After": str(record.retry_after_seconds),
            },
            "body": {"job_id": job_id, "status": record.status.value},
        }

    def poll(self, job_id: str) -> dict[str, Any]:
        record = self._jobs.get(job_id)
        if record is None:
            return {"status_code": 404, "headers": {}, "body": {"error": "job_not_found"}}

        if record.status == JobStatus.FAILED:
            return {
                "status_code": 500,
                "headers": {},
                "body": {"job_id": job_id, "status": "failed", "error": record.error},
            }

        if record.status != JobStatus.SUCCEEDED:
            record.poll_count += 1
            if record.poll_count >= record.polls_until_complete:
                record.status = JobStatus.SUCCEEDED
            else:
                record.status = JobStatus.RUNNING

        if record.status == JobStatus.SUCCEEDED:
            return {
                "status_code": 200,
                "headers": {},
                "body": {
                    "job_id": job_id,
                    "status": record.status.value,
                    "result": record.result,
                },
            }

        return {
            "status_code": 202,
            "headers": {
                "Location": record.location,
                "Retry-After": str(record.retry_after_seconds),
            },
            "body": {"job_id": job_id, "status": record.status.value},
        }


# ---------------------------------------------------------------------------
# 4. SSE Stream Frame Parser (Anthropic Streaming Lifecycle)
# ---------------------------------------------------------------------------


@dataclass(slots=True)
class StreamState:
    message_id: str | None = None
    model: str | None = None
    text_blocks: dict[int, list[str]] = field(default_factory=dict)
    tool_calls: dict[int, dict[str, Any]] = field(default_factory=dict)
    tool_json_buffers: dict[int, list[str]] = field(default_factory=dict)
    stop_reason: str | None = None
    usage: dict[str, int] = field(default_factory=dict)
    errors: list[dict[str, Any]] = field(default_factory=list)
    ignored_events: list[str] = field(default_factory=list)
    completed: bool = False

    @property
    def full_text(self) -> str:
        return "".join(
            "".join(chunks)
            for _, chunks in sorted(self.text_blocks.items(), key=lambda kv: kv[0])
        )

    @property
    def has_error(self) -> bool:
        return len(self.errors) > 0


class SSEStreamParser:
    """Incremental parser for Anthropic Messages SSE frames (SRC-012).

    Handles ``message_start``, ``content_block_start``, ``content_block_delta``
    (``text_delta`` and ``input_json_delta``), ``content_block_stop``,
    ``message_delta``, ``message_stop``, ``ping``, mid-stream ``error`` frames,
    and forward-compatibly ignores unknown future event types.
    """

    def __init__(self, *, raise_on_error: bool = False) -> None:
        self.raise_on_error = raise_on_error
        self._buffer = ""
        self.state = StreamState()

    def feed(self, chunk: str) -> StreamState:
        self._buffer += chunk.replace("\r\n", "\n")
        while "\n\n" in self._buffer:
            raw_frame, self._buffer = self._buffer.split("\n\n", 1)
            if raw_frame.strip():
                self._process_frame(raw_frame)
        return self.state

    def _process_frame(self, raw_frame: str) -> None:
        event_name = "message"
        data_lines: list[str] = []
        for line in raw_frame.split("\n"):
            if line.startswith("event:"):
                event_name = line[len("event:") :].strip()
            elif line.startswith("data:"):
                data_lines.append(line[len("data:") :].strip())

        if not data_lines:
            return

        raw_data = "\n".join(data_lines)
        payload = json.loads(raw_data)

        if event_name == "message_start":
            msg = payload.get("message", {})
            self.state.message_id = msg.get("id")
            self.state.model = msg.get("model")
            self.state.usage.update(msg.get("usage", {}))
        elif event_name == "content_block_start":
            idx = int(payload["index"])
            block = payload.get("content_block", {})
            block_type = block.get("type")
            if block_type == "text":
                self.state.text_blocks[idx] = [block.get("text", "")]
            elif block_type == "tool_use":
                self.state.tool_calls[idx] = {
                    "id": block.get("id"),
                    "name": block.get("name"),
                    "input": {},
                }
                self.state.tool_json_buffers[idx] = []
        elif event_name == "content_block_delta":
            idx = int(payload["index"])
            delta = payload.get("delta", {})
            delta_type = delta.get("type")
            if delta_type == "text_delta":
                self.state.text_blocks.setdefault(idx, []).append(delta.get("text", ""))
            elif delta_type == "input_json_delta":
                self.state.tool_json_buffers.setdefault(idx, []).append(
                    delta.get("partial_json", "")
                )
        elif event_name == "content_block_stop":
            idx = int(payload["index"])
            if idx in self.state.tool_json_buffers:
                raw_json = "".join(self.state.tool_json_buffers[idx]).strip()
                if raw_json:
                    self.state.tool_calls[idx]["input"] = json.loads(raw_json)
        elif event_name == "message_delta":
            delta = payload.get("delta", {})
            if "stop_reason" in delta:
                self.state.stop_reason = delta["stop_reason"]
            if "usage" in payload:
                self.state.usage.update(payload["usage"])
        elif event_name == "message_stop":
            self.state.completed = True
        elif event_name == "ping":
            return
        elif event_name == "error":
            err = payload.get("error", payload)
            self.state.errors.append(err)
            if self.raise_on_error:
                raise MidStreamSSEError(
                    f"Mid-stream SSE error ({err.get('type', 'unknown')}): "
                    f"{err.get('message', '')}"
                )
        else:
            # Forward-compatibility rule (SRC-012): ignore unknown future event types.
            self.state.ignored_events.append(event_name)


# ---------------------------------------------------------------------------
# 5. tool_search Catalog Validator & Programmatic Tool Calling Parity
# ---------------------------------------------------------------------------

SUPPORTED_TOOL_SEARCH_TYPES = frozenset(
    {"tool_search_tool_regex_20251119", "tool_search_tool_bm25_20251119"}
)
CODE_EXECUTION_TOOL_TYPE = "code_execution_20250825"


def validate_deferred_catalog(
    tools: Sequence[ToolSpec],
    *,
    search_tool_type: str | None = None,
) -> None:
    """Enforce Anthropic ``tool_search`` catalog constraints (SRC-017).

    At least one tool must remain non-deferred (``defer_loading=False``);
    otherwise the API returns 400 ("All tools cannot be deferred").
    """
    if search_tool_type is not None and search_tool_type not in SUPPORTED_TOOL_SEARCH_TYPES:
        raise CatalogValidationError(
            f"Unsupported tool_search type '{search_tool_type}'. "
            f"Expected one of {sorted(SUPPORTED_TOOL_SEARCH_TYPES)}."
        )

    if not tools:
        raise CatalogValidationError("Tool catalog cannot be empty.")

    non_deferred = [t for t in tools if not t.defer_loading]
    if not non_deferred:
        raise CatalogValidationError(
            "400 Bad Request: All tools cannot be deferred; at least one tool "
            "must have defer_loading=False."
        )


def search_deferred_tools(
    tools: Sequence[ToolSpec],
    query: str,
    *,
    mode: str = "bm25",
    top_k: int = 5,
) -> list[ToolSpec]:
    """Offline simulator for ``tool_search`` (BM25-like token overlap or regex)."""
    if mode == "regex":
        pattern = re.compile(query, re.IGNORECASE)
        matches = [
            t
            for t in tools
            if pattern.search(t.name) or pattern.search(t.description)
        ]
        return matches[:top_k]

    if mode == "bm25":
        q_tokens = set(re.findall(r"[a-z0-9_]+", query.lower()))
        scored: list[tuple[int, ToolSpec]] = []
        for tool in tools:
            doc_tokens = set(
                re.findall(r"[a-z0-9_]+", f"{tool.name} {tool.description}".lower())
            )
            overlap = len(q_tokens & doc_tokens)
            if overlap > 0:
                scored.append((overlap, tool))
        scored.sort(key=lambda item: (-item[0], item[1].name))
        return [tool for _, tool in scored[:top_k]]

    raise ValueError(f"Unsupported search mode '{mode}'. Use 'bm25' or 'regex'.")


def validate_ptc_and_cloud_parity(
    tools: Sequence[ToolSpec],
    *,
    provider: str,
    code_execution_enabled: bool,
) -> None:
    """Validate Programmatic Tool Calling (PTC) & cloud parity (SRC-013, SRC-017).

    Microsoft Foundry rejects ``allowed_callers`` / PTC with 400 Bad Request.
    """
    uses_ptc = any(CODE_EXECUTION_TOOL_TYPE in t.allowed_callers for t in tools)
    if uses_ptc and not code_execution_enabled:
        raise CatalogValidationError(
            f"Tools declare allowed_callers=['{CODE_EXECUTION_TOOL_TYPE}'], "
            "but code_execution_20250825 is not enabled in the request."
        )

    if provider == "microsoft_foundry" and (uses_ptc or code_execution_enabled):
        raise ProviderParityError(
            "400 Bad Request on Microsoft Foundry: Programmatic Tool Calling "
            "(allowed_callers / code_execution_20250825) is not supported."
        )


# ---------------------------------------------------------------------------
# 6. Claims & Customer MCP Tool Gateway (P3) + MCP 2026-07-28 Simulator
# ---------------------------------------------------------------------------


def build_p3_claims_catalog() -> list[ToolSpec]:
    """Return the Insurance Claims AI (P3) tool catalog."""
    return [
        ToolSpec(
            name="lookup_claim_status",
            description="Read-only lookup of claim status, adjuster, and reserve amount.",
            mode=ToolMode.READ_ONLY,
            defer_loading=False,
            allowed_callers=("direct", CODE_EXECUTION_TOOL_TYPE),
            input_schema={
                "type": "object",
                "additionalProperties": False,
                "required": ["claim_id"],
                "properties": {
                    "claim_id": {"type": "string", "minLength": 4},
                },
            },
        ),
        ToolSpec(
            name="list_claim_documents",
            description="Read-only list of uploaded repair invoices and photos for a claim.",
            mode=ToolMode.READ_ONLY,
            defer_loading=True,
            allowed_callers=("direct", CODE_EXECUTION_TOOL_TYPE),
            input_schema={
                "type": "object",
                "additionalProperties": False,
                "required": ["claim_id"],
                "properties": {
                    "claim_id": {"type": "string", "minLength": 4},
                    "limit": {"type": "integer", "minimum": 1, "maximum": 100},
                },
            },
        ),
        ToolSpec(
            name="approve_claim_payout",
            description="Mutating payout approval that issues settlement funds for a claim.",
            mode=ToolMode.MUTATING,
            defer_loading=True,
            requires_approval=True,
            allowed_callers=("direct",),
            input_schema={
                "type": "object",
                "additionalProperties": False,
                "required": ["claim_id", "amount_usd"],
                "properties": {
                    "claim_id": {"type": "string", "minLength": 4},
                    "amount_usd": {"type": "number", "minimum": 1, "maximum": 50000},
                },
            },
        ),
    ]


class ClaimsToolGateway:
    """Stateless-capable P3 Claims & Customer MCP Tool Gateway (MCP 2026-07-28)."""

    def __init__(
        self,
        tools: Sequence[ToolSpec] | None = None,
        *,
        allowed_origins: Sequence[str] = ("https://claims.example.com",),
        valid_approval_tokens: Sequence[str] = ("appr_valid_adjuster_token",),
    ) -> None:
        self._tools: dict[str, ToolSpec] = {
            t.name: t for t in (tools if tools is not None else build_p3_claims_catalog())
        }
        validate_deferred_catalog(list(self._tools.values()))
        self._allowed_origins = set(allowed_origins)
        self._valid_approval_tokens = set(valid_approval_tokens)
        self._idempotency = IdempotencyStore()
        self._jobs = AsyncJobTracker()
        self._pending_mrtr_states: dict[str, dict[str, Any]] = {}
        self._claims_db: dict[str, dict[str, Any]] = {
            "CLM-1001": {
                "claim_id": "CLM-1001",
                "status": "under_review",
                "reserve_usd": 1450.0,
                "requires_claimant_otp": False,
            },
            "CLM-2002": {
                "claim_id": "CLM-2002",
                "status": "pending_verification",
                "reserve_usd": 4200.0,
                "requires_claimant_otp": True,
            },
        }
        self.payout_ledger: list[dict[str, Any]] = []

    def validate_origin(self, origin: str | None) -> None:
        if not origin or origin not in self._allowed_origins:
            raise MCPOriginError(
                f"403 Forbidden: Origin {origin!r} is not in allowed_origins."
            )

    def handle_mcp_http(
        self,
        headers: dict[str, str],
        body: dict[str, Any],
    ) -> dict[str, Any]:
        """Simulate MCP 2026-07-28 stateless HTTP transport.

        - Validates ``Origin`` header (403 on mismatch).
        - Requires no ``initialize`` handshake or ``Mcp-Session-Id``.
        - Uses ``Mcp-Method`` / ``Mcp-Name`` routing headers when present.
        """
        normalized_headers = {k.lower(): v for k, v in headers.items()}
        self.validate_origin(normalized_headers.get("origin"))

        method = normalized_headers.get("mcp-method") or body.get("method", "")
        if method == "server/discover":
            return {
                "status_code": 200,
                "body": {
                    "protocolVersion": "2026-07-28",
                    "capabilities": {"tools": {"listChanged": False}},
                    "ttlMs": 60000,
                    "cacheScope": "public",
                    "tools": [
                        {
                            "name": t.name,
                            "description": t.description,
                            "mode": t.mode.value,
                            "defer_loading": t.defer_loading,
                        }
                        for t in self._tools.values()
                    ],
                },
            }

        if method == "tools/call":
            params = body.get("params", {})
            tool_name = normalized_headers.get("mcp-name") or params.get("name", "")
            arguments = params.get("arguments", {})
            idempotency_key = params.get("idempotency_key")
            approval_token = params.get("approval_token")
            request_state = params.get("requestState")
            input_responses = params.get("inputResponses")
            result = self.call_tool(
                tool_name,
                arguments,
                idempotency_key=idempotency_key,
                approval_token=approval_token,
                request_state=request_state,
                input_responses=input_responses,
            )
            return {"status_code": 200, "body": result}

        return {"status_code": 400, "body": {"error": f"Unsupported MCP method: {method}"}}

    def call_tool(
        self,
        tool_name: str,
        arguments: dict[str, Any],
        *,
        idempotency_key: str | None = None,
        approval_token: str | None = None,
        request_state: str | None = None,
        input_responses: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        # Handle MRTR resumption if requestState is supplied (SRC-046)
        if request_state is not None:
            saved = self._pending_mrtr_states.pop(request_state, None)
            if saved is None:
                raise ValueError(f"Unknown or expired requestState: '{request_state}'.")
            if not input_responses or input_responses.get("claimant_otp") != "994210":
                raise ApprovalRequiredError("Invalid claimant_otp in MRTR inputResponses.")
            tool_name = saved["tool_name"]
            arguments = saved["arguments"]
            idempotency_key = saved["idempotency_key"]
            approval_token = saved["approval_token"]
            otp_verified = True
        else:
            otp_verified = False

        spec = self._tools.get(tool_name)
        if spec is None:
            raise KeyError(f"Unknown tool: '{tool_name}'.")

        validate_tool_input(spec.input_schema, arguments)

        if spec.mode == ToolMode.MUTATING or spec.requires_approval:
            if not approval_token or approval_token not in self._valid_approval_tokens:
                raise ApprovalRequiredError(
                    f"Mutating tool '{tool_name}' requires a valid approval_token."
                )

        if tool_name == "lookup_claim_status":
            claim_id = arguments["claim_id"]
            claim = self._claims_db.get(claim_id)
            if claim is None:
                return {"resultType": "completed", "found": False, "claim_id": claim_id}
            if claim["requires_claimant_otp"] and not otp_verified:
                state_handle = f"mrtr_{uuid.uuid4().hex[:10]}"
                self._pending_mrtr_states[state_handle] = {
                    "tool_name": tool_name,
                    "arguments": dict(arguments),
                    "idempotency_key": idempotency_key,
                    "approval_token": approval_token,
                }
                return {
                    "resultType": "input_required",
                    "requestState": state_handle,
                    "inputRequests": [
                        {
                            "name": "claimant_otp",
                            "description": "6-digit claimant verification code",
                            "required": True,
                        }
                    ],
                }
            return {"resultType": "completed", "found": True, "claim": dict(claim)}

        if tool_name == "list_claim_documents":
            return {
                "resultType": "completed",
                "claim_id": arguments["claim_id"],
                "documents": ["estimate_v1.pdf", "windshield_photo.jpg"],
            }

        if tool_name == "approve_claim_payout":
            if not idempotency_key:
                raise ValueError(
                    "Mutating tool 'approve_claim_payout' requires an idempotency_key."
                )

            def _apply_payout() -> dict[str, Any]:
                entry = {
                    "payout_id": f"pay_{uuid.uuid4().hex[:8]}",
                    "claim_id": arguments["claim_id"],
                    "amount_usd": arguments["amount_usd"],
                    "status": "approved",
                }
                self.payout_ledger.append(entry)
                return {"resultType": "completed", "payout": entry}

            return self._idempotency.execute_once(
                idempotency_key, tool_name, arguments, _apply_payout
            )

        raise KeyError(f"No handler registered for tool '{tool_name}'.")

    def submit_async_audit(self, claim_id: str) -> dict[str, Any]:
        return self._jobs.submit("audit_claim_history", {"claim_id": claim_id})

    def poll_async_audit(self, job_id: str) -> dict[str, Any]:
        return self._jobs.poll(job_id)


# ---------------------------------------------------------------------------
# Optional Live SDK Adapter (Guarded — Not Required for Offline Tests)
# ---------------------------------------------------------------------------


def build_live_mcp_server(name: str = "claims-gateway") -> Any:
    """Create a live ``MCPServer`` from ``mcp>=2.3.0`` when installed (SRC-047)."""
    try:
        from mcp.server import MCPServer  # type: ignore[import-not-found]
    except ImportError as exc:
        raise ImportError(
            "Optional package 'mcp>=2.3.0' is not installed. "
            "Install with: pip install 'mcp[cli]>=2.3.0,<3'"
        ) from exc
    return MCPServer(name)


def _demo() -> None:
    gateway = ClaimsToolGateway()
    print("1. MCP server/discover (stateless, Origin-checked):")
    disc = gateway.handle_mcp_http(
        {"Origin": "https://claims.example.com", "Mcp-Method": "server/discover"},
        {},
    )
    print(f"   protocol={disc['body']['protocolVersion']} ttlMs={disc['body']['ttlMs']}")

    print("2. Mutating payout with idempotency:")
    first = gateway.call_tool(
        "approve_claim_payout",
        {"claim_id": "CLM-1001", "amount_usd": 450.0},
        idempotency_key="idem-clm1001-01",
        approval_token="appr_valid_adjuster_token",
    )
    replay = gateway.call_tool(
        "approve_claim_payout",
        {"claim_id": "CLM-1001", "amount_usd": 450.0},
        idempotency_key="idem-clm1001-01",
        approval_token="appr_valid_adjuster_token",
    )
    print(f"   first_replay={first['idempotent_replay']} second_replay={replay['idempotent_replay']} ledger_len={len(gateway.payout_ledger)}")

    print("3. MRTR input_required -> resume:")
    step1 = gateway.call_tool("lookup_claim_status", {"claim_id": "CLM-2002"})
    step2 = gateway.call_tool(
        "lookup_claim_status",
        {"claim_id": "CLM-2002"},
        request_state=step1["requestState"],
        input_responses={"claimant_otp": "994210"},
    )
    print(f"   step1={step1['resultType']} step2={step2['resultType']}")

    print("4. Async 202 Accepted polling:")
    accepted = gateway.submit_async_audit("CLM-1001")
    job_id = accepted["body"]["job_id"]
    p1 = gateway.poll_async_audit(job_id)
    p2 = gateway.poll_async_audit(job_id)
    print(f"   submit={accepted['status_code']} poll1={p1['status_code']} poll2={p2['status_code']}")


if __name__ == "__main__":
    _demo()
