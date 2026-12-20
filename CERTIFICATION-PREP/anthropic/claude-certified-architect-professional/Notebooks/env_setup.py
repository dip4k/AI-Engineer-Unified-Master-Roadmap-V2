"""Shared environment loader for CCAR-P Notebooks (Part 1 Offline + Part 2 Live API)."""

from __future__ import annotations

import os
import sys
from pathlib import Path


def _parse_dotenv_file(dotenv_path: Path) -> None:
    """Load key=value pairs from a .env file into os.environ without overwriting existing vars."""
    if not dotenv_path.is_file():
        return
    for raw_line in dotenv_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and (key not in os.environ or not os.environ[key].strip()):
            os.environ[key] = value


def init_notebook_env() -> dict[str, object]:
    """Configure sys.path, load .env, and report whether Part 2 (Live API) is ready."""
    here = Path.cwd().resolve()
    if here.name == "Notebooks":
        ccar_root = here.parent
        notebooks_dir = here
    elif (here / "CERTIFICATION-PREP/anthropic/claude-certified-architect-professional").exists():
        ccar_root = here / "CERTIFICATION-PREP/anthropic/claude-certified-architect-professional"
        notebooks_dir = ccar_root / "Notebooks"
    else:
        ccar_root = Path(__file__).resolve().parent.parent
        notebooks_dir = ccar_root / "Notebooks"

    for sub in (ccar_root, ccar_root / "Architecture-Scenarios", ccar_root / "Capstone", notebooks_dir):
        if str(sub) not in sys.path:
            sys.path.insert(0, str(sub))

    # If an empty shell var is set, clear it so load_dotenv can populate it from Notebooks/.env
    if not os.environ.get("ANTHROPIC_API_KEY", "").strip():
        os.environ.pop("ANTHROPIC_API_KEY", None)

    # Try python-dotenv if installed, then fall back to stdlib parser
    try:
        from dotenv import load_dotenv  # type: ignore

        load_dotenv(notebooks_dir / ".env", override=False)
    except ImportError:
        _parse_dotenv_file(notebooks_dir / ".env")

    api_key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    has_key = bool(api_key) and api_key != "sk-ant-replace-me"

    has_sdk = False
    if has_key:
        try:
            import anthropic  # noqa: F401

            has_sdk = True
        except ImportError:
            has_sdk = False

    live_ready = has_key and has_sdk
    model = os.environ.get("ANTHROPIC_MODEL", "claude-haiku-5-5")
    haiku_model = os.environ.get("ANTHROPIC_HAIKU_MODEL", "claude-haiku-5-5")
    sonnet_model = os.environ.get("ANTHROPIC_SONNET_MODEL", "claude-sonnet-5-5")

    print(f"CCAR-P Lab Root : {ccar_root}")
    print("Part 1 (Offline): READY (zero API cost)")
    if live_ready:
        print(f"Part 2 (Live)   : READY (model={model})")
    elif has_key and not has_sdk:
        print("Part 2 (Live)   : KEY FOUND, but 'anthropic' package is missing. Run: pip install anthropic")
    else:
        print("Part 2 (Live)   : SKIPPED (add your key to Notebooks/.env to enable live API calls)")

    return {
        "ccar_root": ccar_root,
        "live_ready": live_ready,
        "api_key": api_key if live_ready else "",
        "model": model,
        "haiku_model": haiku_model,
        "sonnet_model": sonnet_model,
    }
