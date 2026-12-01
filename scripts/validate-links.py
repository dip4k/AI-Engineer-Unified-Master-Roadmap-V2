#!/usr/bin/env python3
"""Validate internal Markdown links across the curriculum repository.

Uses Python 3.12+ standard library only.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from urllib.parse import unquote

SKIP_DIRS = {".git", ".venv", "__pycache__", "node_modules"}
FENCE_OPEN_RE = re.compile(r"^\s*(`{3,}|~{3,})")
INLINE_CODE_RE = re.compile(r"(`+)([^`\n]*?)\1")
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\n]+)\)")


def strip_code_preserving_lines(text: str) -> list[str]:
    """Return lines with fenced code blocks and inline code spans blanked out."""
    cleaned_lines: list[str] = []
    in_fence = False
    fence_char = ""
    fence_len = 0

    for line in text.splitlines():
        stripped = line.lstrip()
        if not in_fence:
            open_match = FENCE_OPEN_RE.match(line)
            if open_match:
                marker = open_match.group(1)
                in_fence = True
                fence_char = marker[0]
                fence_len = len(marker)
                cleaned_lines.append("")
                continue
            cleaned_lines.append(INLINE_CODE_RE.sub("", line))
        else:
            close_match = re.match(r"^(`{3,}|~{3,})\s*$", stripped)
            if (
                close_match
                and close_match.group(1)[0] == fence_char
                and len(close_match.group(1)) >= fence_len
            ):
                in_fence = False
            cleaned_lines.append("")

    return cleaned_lines


def extract_target(raw_target: str) -> str:
    """Extract the link destination, ignoring optional Markdown link titles."""
    raw = raw_target.strip()
    if raw.startswith("<") and ">" in raw:
        return raw[1 : raw.index(">")].strip()
    return raw.split(maxsplit=1)[0] if raw else ""


def validate_repo_links(root: Path) -> tuple[int, int, list[str]]:
    """Scan all Markdown files under root and return (files, links_checked, errors)."""
    root_resolved = root.resolve()
    md_files = sorted(
        p
        for p in root_resolved.rglob("*.md")
        if not any(part in SKIP_DIRS for part in p.relative_to(root_resolved).parts)
    )

    links_checked = 0
    errors: list[str] = []

    for md_file in md_files:
        rel_file = md_file.relative_to(root_resolved).as_posix()
        text = md_file.read_text(encoding="utf-8")
        lines = strip_code_preserving_lines(text)

        for line_no, line in enumerate(lines, start=1):
            for match in LINK_RE.finditer(line):
                target = extract_target(match.group(1))
                if not target:
                    links_checked += 1
                    errors.append(f"{rel_file}:{line_no}: empty link target")
                    continue

                lower = target.lower()
                if lower.startswith(("http://", "https://", "mailto:", "#")):
                    continue

                links_checked += 1

                if lower.startswith("file://"):
                    errors.append(
                        f"{rel_file}:{line_no}: forbidden file:// URI -> {target}"
                    )
                    continue

                path_part = unquote(target.split("#", 1)[0].split("?", 1)[0]).strip()
                if not path_part:
                    continue

                resolved = (md_file.parent / path_part).resolve()
                if not resolved.exists():
                    errors.append(
                        f"{rel_file}:{line_no}: broken relative link '{target}' "
                        f"(resolved to '{resolved}')"
                    )

    return len(md_files), links_checked, errors


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate internal Markdown links across the repository."
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="Repository root directory (defaults to parent of scripts/).",
    )
    args = parser.parse_args()

    files_count, links_checked, errors = validate_repo_links(args.root)
    for err in errors:
        print(f"ERROR: {err}", file=sys.stderr)

    print(
        f"validate-links: files_scanned={files_count}, "
        f"links_checked={links_checked}, failures={len(errors)}"
    )
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
