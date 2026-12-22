"""Shared setup and test-runner helpers for CCDV-F v1.1 practice notebooks."""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path
from typing import Any


def init_notebook(model_id: str = "claude-sonnet-5-5") -> tuple[str, str, bool, Any]:
    """Ensure repo root is on sys.path, load .env, and initialize Anthropic client if configured."""
    repo_root = str(Path("..").resolve())
    if repo_root not in sys.path:
        sys.path.insert(0, repo_root)

    try:
        from dotenv import find_dotenv, load_dotenv

        load_dotenv(find_dotenv(), override=True)
    except ImportError:
        pass

    resolved_model = os.getenv("ANTHROPIC_MODEL", model_id).strip() or model_id
    api_key = os.getenv("ANTHROPIC_API_KEY", "").strip()
    live_mode = bool(api_key) and not api_key.startswith("sk-ant-your")

    client = None
    if live_mode:
        try:
            from anthropic import Anthropic

            client = Anthropic()
        except ImportError:
            live_mode = False

    mode = "LIVE API" if live_mode else "OFFLINE SIMULATION (Part 1 runs free; set ANTHROPIC_API_KEY for Part 2)"
    print(f"Notebook initialized | MODEL_ID={resolved_model} | Mode: {mode}")
    return resolved_model, resolved_model, live_mode, client


def run_tests(test_case_cls: type[unittest.TestCase]) -> unittest.TestResult:
    """Run a single unittest.TestCase class cleanly inside a Jupyter notebook cell."""
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(test_case_cls)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful():
        raise AssertionError(f"{test_case_cls.__name__} failed")
    return result
