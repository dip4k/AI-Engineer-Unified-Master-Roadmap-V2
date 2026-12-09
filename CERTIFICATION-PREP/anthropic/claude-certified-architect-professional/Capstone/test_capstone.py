"""Unit tests for the CCAR-P Enterprise Architecture Capstone."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

CAPSTONE_DIR = Path(__file__).resolve().parent
if str(CAPSTONE_DIR) not in sys.path:
    sys.path.insert(0, str(CAPSTONE_DIR))

from architect_engine import (  # noqa: E402
    redact_pii_pre_inference,
    run_capstone_workflow_demo,
    run_enterprise_audit,
    validate_claude_payload,
    verify_oauth_audience,
)
from cert_diagnostics import DeploymentConstraints  # noqa: E402


class TestCCARPCapstone(unittest.TestCase):
    def test_valid_payload_and_audit_pass(self) -> None:
        audit = run_enterprise_audit(
            constraints=DeploymentConstraints(
                require_cloud_residency=True,
                preferred_cloud="aws",
                prefer_managed_agent_runtime=False,
            ),
            payload={
                "model": "claude-sonnet-5-5",
                "thinking": {"type": "adaptive"},
                "output_config": {"effort": "medium", "format": {"type": "json_schema"}},
                "messages": [{"role": "user", "content": "Evaluate claim."}],
            },
            static_prefix_tokens=2000,
            dynamic_before_breakpoint=False,
            single_trial_prob=0.95,
            trials=3,
            adr_text="Binding constraint: AWS residency. Trade-off: feature lag. Residual risk: bounded by HITL.",
            ci_mode="dontAsk",
            ci_allowed_tools=("Read", "Grep"),
        )
        self.assertEqual(audit.surface, "amazon_bedrock")
        self.assertEqual(audit.runtime, "self_hosted_agent_sdk")
        self.assertTrue(audit.cache_eligible)
        self.assertEqual(audit.blocking_issues, ())

    def test_rejects_budget_tokens_prefill_and_citations_conflict(self) -> None:
        errors = validate_claude_payload(
            {
                "model": "claude-sonnet-5-5",
                "thinking": {"type": "enabled", "budget_tokens": 2048},
                "output_config": {"format": {"type": "json_schema"}},
                "citations": {"enabled": True},
                "tool_choice": {"type": "any"},
                "messages": [{"role": "user", "content": "hi"}, {"role": "assistant", "content": "{"}],
            }
        )
        self.assertEqual(len(errors), 4)

    def test_oauth_audience_binding_blocks_replay(self) -> None:
        self.assertTrue(verify_oauth_audience("https://mcp.internal/hr", "https://mcp.internal/hr"))
        self.assertFalse(verify_oauth_audience("https://mcp.internal/hr", "https://mcp.internal/finance"))

    def test_capstone_workflow_demo_redacts_and_deduplicates(self) -> None:
        res = run_capstone_workflow_demo()
        self.assertNotIn("123-45-6789", res["sanitized_input"])
        self.assertIn("[REDACTED-SSN]", res["sanitized_input"])
        self.assertTrue(res["gate"].requires_pre_execution_approval)
        self.assertFalse(res["receipt_1"].deduplicated)
        self.assertTrue(res["receipt_2"].deduplicated)
        self.assertEqual(res["receipt_1"].payload, res["receipt_2"].payload)


if __name__ == "__main__":
    unittest.main()
