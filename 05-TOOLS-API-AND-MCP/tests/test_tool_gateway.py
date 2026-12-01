"""Offline stdlib unittest suite for tool_gateway.py."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

MODULE_DIR = Path(__file__).resolve().parent.parent
if str(MODULE_DIR) not in sys.path:
    sys.path.insert(0, str(MODULE_DIR))

from tool_gateway import (  # noqa: E402
    ApprovalRequiredError,
    CatalogValidationError,
    ClaimsToolGateway,
    IdempotencyConflictError,
    MCPOriginError,
    MidStreamSSEError,
    ProviderParityError,
    SSEStreamParser,
    SchemaValidationError,
    ToolMode,
    ToolSpec,
    build_p3_claims_catalog,
    search_deferred_tools,
    validate_deferred_catalog,
    validate_ptc_and_cloud_parity,
)


class TestSchemaAndApprovalGate(unittest.TestCase):
    def setUp(self) -> None:
        self.gateway = ClaimsToolGateway()

    def test_rejects_additional_properties_and_bool_as_number(self) -> None:
        with self.assertRaises(SchemaValidationError):
            self.gateway.call_tool(
                "lookup_claim_status",
                {"claim_id": "CLM-1001", "unexpected": "bad"},
            )
        with self.assertRaises(SchemaValidationError):
            self.gateway.call_tool(
                "approve_claim_payout",
                {"claim_id": "CLM-1001", "amount_usd": True},
                idempotency_key="k1",
                approval_token="appr_valid_adjuster_token",
            )

    def test_mutating_tool_requires_valid_approval_token(self) -> None:
        with self.assertRaises(ApprovalRequiredError):
            self.gateway.call_tool(
                "approve_claim_payout",
                {"claim_id": "CLM-1001", "amount_usd": 250.0},
                idempotency_key="k-no-auth",
                approval_token=None,
            )
        with self.assertRaises(ApprovalRequiredError):
            self.gateway.call_tool(
                "approve_claim_payout",
                {"claim_id": "CLM-1001", "amount_usd": 250.0},
                idempotency_key="k-bad-auth",
                approval_token="invalid_token",
            )


class TestIdempotencyStore(unittest.TestCase):
    def setUp(self) -> None:
        self.gateway = ClaimsToolGateway()

    def test_replay_returns_cached_without_double_mutation(self) -> None:
        first = self.gateway.call_tool(
            "approve_claim_payout",
            {"claim_id": "CLM-1001", "amount_usd": 450.0},
            idempotency_key="idem-001",
            approval_token="appr_valid_adjuster_token",
        )
        second = self.gateway.call_tool(
            "approve_claim_payout",
            {"claim_id": "CLM-1001", "amount_usd": 450.0},
            idempotency_key="idem-001",
            approval_token="appr_valid_adjuster_token",
        )
        self.assertFalse(first["idempotent_replay"])
        self.assertTrue(second["idempotent_replay"])
        self.assertEqual(first["payout"]["payout_id"], second["payout"]["payout_id"])
        self.assertEqual(len(self.gateway.payout_ledger), 1)

    def test_same_key_different_payload_raises_conflict(self) -> None:
        self.gateway.call_tool(
            "approve_claim_payout",
            {"claim_id": "CLM-1001", "amount_usd": 450.0},
            idempotency_key="idem-002",
            approval_token="appr_valid_adjuster_token",
        )
        with self.assertRaises(IdempotencyConflictError):
            self.gateway.call_tool(
                "approve_claim_payout",
                {"claim_id": "CLM-1001", "amount_usd": 900.0},
                idempotency_key="idem-002",
                approval_token="appr_valid_adjuster_token",
            )


class TestAsyncJobTracker(unittest.TestCase):
    def test_202_accepted_polling_lifecycle(self) -> None:
        gateway = ClaimsToolGateway()
        submitted = gateway.submit_async_audit("CLM-1001")
        self.assertEqual(submitted["status_code"], 202)
        self.assertIn("Location", submitted["headers"])
        self.assertEqual(submitted["headers"]["Retry-After"], "2")

        job_id = submitted["body"]["job_id"]
        poll_1 = gateway.poll_async_audit(job_id)
        self.assertEqual(poll_1["status_code"], 202)
        self.assertEqual(poll_1["body"]["status"], "running")

        poll_2 = gateway.poll_async_audit(job_id)
        self.assertEqual(poll_2["status_code"], 200)
        self.assertEqual(poll_2["body"]["status"], "succeeded")
        self.assertEqual(poll_2["body"]["result"]["payload"]["claim_id"], "CLM-1001")


class TestSSEStreamParser(unittest.TestCase):
    def test_full_lifecycle_text_and_tool_use_and_unknown_event(self) -> None:
        frames = [
            'event: message_start\ndata: {"type":"message_start","message":{"id":"msg_1","model":"claude-sonnet-4-6","usage":{"input_tokens":120}}}\n\n',
            'event: content_block_start\ndata: {"type":"content_block_start","index":0,"content_block":{"type":"text","text":""}}\n\n',
            'event: content_block_delta\ndata: {"type":"content_block_delta","index":0,"delta":{"type":"text_delta","text":"Checking "}}\n\n',
            'event: content_block_delta\ndata: {"type":"content_block_delta","index":0,"delta":{"type":"text_delta","text":"claim."}}\n\n',
            'event: content_block_stop\ndata: {"type":"content_block_stop","index":0}\n\n',
            'event: content_block_start\ndata: {"type":"content_block_start","index":1,"content_block":{"type":"tool_use","id":"toolu_1","name":"lookup_claim_status","input":{}}}\n\n',
            'event: content_block_delta\ndata: {"type":"content_block_delta","index":1,"delta":{"type":"input_json_delta","partial_json":"{\\"claim_id\\": "}}\n\n',
            'event: content_block_delta\ndata: {"type":"content_block_delta","index":1,"delta":{"type":"input_json_delta","partial_json":"\\"CLM-1001\\"}"}}\n\n',
            'event: content_block_stop\ndata: {"type":"content_block_stop","index":1}\n\n',
            'event: future_telemetry_hint\ndata: {"trace":"ok"}\n\n',
            'event: message_delta\ndata: {"type":"message_delta","delta":{"stop_reason":"tool_use"},"usage":{"output_tokens":45}}\n\n',
            'event: message_stop\ndata: {"type":"message_stop"}\n\n',
        ]
        raw_stream = "".join(frames)
        parser = SSEStreamParser()
        # Feed in arbitrary chunk sizes to test boundary buffering
        for i in range(0, len(raw_stream), 37):
            parser.feed(raw_stream[i : i + 37])

        self.assertTrue(parser.state.completed)
        self.assertEqual(parser.state.full_text, "Checking claim.")
        self.assertEqual(
            parser.state.tool_calls[1]["input"], {"claim_id": "CLM-1001"}
        )
        self.assertEqual(parser.state.stop_reason, "tool_use")
        self.assertEqual(parser.state.usage["output_tokens"], 45)
        self.assertEqual(parser.state.ignored_events, ["future_telemetry_hint"])

    def test_mid_stream_error_event_handling(self) -> None:
        err_frame = (
            'event: error\n'
            'data: {"type":"error","error":{"type":"overloaded_error","message":"Overloaded"}}\n\n'
        )
        parser = SSEStreamParser(raise_on_error=True)
        with self.assertRaises(MidStreamSSEError):
            parser.feed(err_frame)
        self.assertTrue(parser.state.has_error)
        self.assertEqual(parser.state.errors[0]["type"], "overloaded_error")


class TestToolSearchAndCloudParity(unittest.TestCase):
    def test_all_deferred_tools_rejected(self) -> None:
        all_deferred = [
            ToolSpec(
                name="t1",
                description="deferred only",
                mode=ToolMode.READ_ONLY,
                input_schema={"type": "object", "additionalProperties": False},
                defer_loading=True,
            )
        ]
        with self.assertRaises(CatalogValidationError):
            validate_deferred_catalog(
                all_deferred, search_tool_type="tool_search_tool_bm25_20251119"
            )

    def test_tool_search_bm25_and_regex(self) -> None:
        catalog = build_p3_claims_catalog()
        validate_deferred_catalog(
            catalog, search_tool_type="tool_search_tool_regex_20251119"
        )
        bm25_hits = search_deferred_tools(catalog, "payout settlement", mode="bm25")
        self.assertEqual(bm25_hits[0].name, "approve_claim_payout")
        regex_hits = search_deferred_tools(catalog, r"invoices|photos", mode="regex")
        self.assertEqual(regex_hits[0].name, "list_claim_documents")

    def test_ptc_and_microsoft_foundry_parity(self) -> None:
        catalog = build_p3_claims_catalog()
        with self.assertRaises(CatalogValidationError):
            validate_ptc_and_cloud_parity(
                catalog, provider="anthropic", code_execution_enabled=False
            )
        with self.assertRaises(ProviderParityError):
            validate_ptc_and_cloud_parity(
                catalog, provider="microsoft_foundry", code_execution_enabled=True
            )
        # Valid on direct Anthropic API
        validate_ptc_and_cloud_parity(
            catalog, provider="anthropic", code_execution_enabled=True
        )


class TestMCP20260728Simulator(unittest.TestCase):
    def setUp(self) -> None:
        self.gateway = ClaimsToolGateway()

    def test_origin_validation_rejects_untrusted_origin(self) -> None:
        with self.assertRaises(MCPOriginError):
            self.gateway.handle_mcp_http(
                {"Origin": "https://evil.attacker.example", "Mcp-Method": "server/discover"},
                {},
            )

    def test_stateless_discover_and_header_routing(self) -> None:
        disc = self.gateway.handle_mcp_http(
            {"Origin": "https://claims.example.com", "Mcp-Method": "server/discover"},
            {},
        )
        self.assertEqual(disc["status_code"], 200)
        self.assertEqual(disc["body"]["protocolVersion"], "2026-07-28")
        self.assertEqual(disc["body"]["ttlMs"], 60000)

        call_resp = self.gateway.handle_mcp_http(
            {
                "Origin": "https://claims.example.com",
                "Mcp-Method": "tools/call",
                "Mcp-Name": "lookup_claim_status",
            },
            {"params": {"arguments": {"claim_id": "CLM-1001"}}},
        )
        self.assertEqual(call_resp["body"]["resultType"], "completed")
        self.assertEqual(call_resp["body"]["claim"]["status"], "under_review")

    def test_mrtr_input_required_and_resume(self) -> None:
        step1 = self.gateway.handle_mcp_http(
            {
                "Origin": "https://claims.example.com",
                "Mcp-Method": "tools/call",
                "Mcp-Name": "lookup_claim_status",
            },
            {"params": {"arguments": {"claim_id": "CLM-2002"}}},
        )["body"]
        self.assertEqual(step1["resultType"], "input_required")
        self.assertEqual(step1["inputRequests"][0]["name"], "claimant_otp")

        step2 = self.gateway.handle_mcp_http(
            {
                "Origin": "https://claims.example.com",
                "Mcp-Method": "tools/call",
                "Mcp-Name": "lookup_claim_status",
            },
            {
                "params": {
                    "arguments": {"claim_id": "CLM-2002"},
                    "requestState": step1["requestState"],
                    "inputResponses": {"claimant_otp": "994210"},
                }
            },
        )["body"]
        self.assertEqual(step2["resultType"], "completed")
        self.assertEqual(step2["claim"]["claim_id"], "CLM-2002")


if __name__ == "__main__":
    unittest.main()
