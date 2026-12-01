#!/usr/bin/env python3
"""Validate curriculum structure, manifest integrity, required sections, and placeholders.

Uses Python 3.12+ standard library only.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

SKIP_DIRS = {".git", ".venv", "__pycache__", "node_modules"}

VALID_STATUSES = {
    "not_started",
    "researching",
    "drafted",
    "reviewing",
    "needs_revision",
    "validated",
    "complete",
}

AUTHORED_STATUSES = {
    "drafted",
    "reviewing",
    "needs_revision",
    "validated",
    "complete",
}

REQUIRED_CORE_FILES = [
    "CURRICULUM-MANIFEST.yaml",
    "WORKLOG.md",
    "RESEARCH/SOURCE-LEDGER.md",
    "RESEARCH/CURRICULUM-GAP-AUDIT.md",
    "00-LEARNING-GUIDE/Glossary.md",
    "00-LEARNING-GUIDE/How-to-Use-This-Curriculum.md",
    "00-LEARNING-GUIDE/Lesson-Template.md",
    "00-LEARNING-GUIDE/Prerequisite-Map.md",
    "00-LEARNING-GUIDE/Progress-Tracker.md",
    "00-LEARNING-GUIDE/Resource-Curation-Policy.md",
    "00-LEARNING-GUIDE/Study-Strategy.md",
    "CERTIFICATION-PREP/BLUEPRINT-VERSION-LOG.md",
    "CERTIFICATION-PREP/anthropic/official-guides/Claude_Certified_Architect_-_Professional_Exam_Guide.pdf",
    "CERTIFICATION-PREP/anthropic/official-guides/Claude_Certified_Architect_-_Professional_Exam_Guide_Updated_Dec_7.pdf",
    "CERTIFICATION-PREP/anthropic/official-guides/Claude_Certified_Developer-Foundations_Exam_Guide_v1_0.pdf",
    "CERTIFICATION-PREP/anthropic/official-guides/Claude_Certified_Developer-Professional_Exam_Guide.pdf",
    "CERTIFICATION-PREP/anthropic/official-guides/Claude_Certified_Developer_-_Foundations_Exam_Guide_Updated_Dec_7.pdf",
]

REQUIRED_MODULE_IDS = [f"M{i:02d}" for i in range(15)]
REQUIRED_ANTHROPIC_CERTS = ["CCDV-F", "CCDV-P", "CCAR-P"]

MIN_MODULE_H2_SECTIONS = 4

CORE_PEDAGOGICAL_ANCHORS: list[tuple[str, re.Pattern[str]]] = [
    (
        "Motivation / Objectives",
        re.compile(r"(overview|motivation|why\s+this|learning\s+objectives|goals|prerequisites)", re.IGNORECASE),
    ),
    (
        "Mechanics / Patterns / Implementation",
        re.compile(r"(mental\s+model|concepts|mechanics|how\s+it\s+works|patterns|implementation|architecture|pipeline|workflow|trace)", re.IGNORECASE),
    ),
    (
        "Hands-on Practice / Exercises",
        re.compile(r"(hands-on|exercises|lab|practice|completion\s+gate)", re.IGNORECASE),
    ),
    (
        "Assessment / Knowledge Check",
        re.compile(r"(knowledge\s+check|q&a|quiz|scenario|assessment|self-check)", re.IGNORECASE),
    ),
]

PLACEHOLDER_EXCLUDED_FILES = {
    "AI_Engineer_Unified_Master_Roadmap_V2.md",
    "Antigravity_Claude_Master_Curriculum_Generation_Instructions_V2.md",
    "WORKLOG.md",
    "CHANGELOG.md",
}

PLACEHOLDER_EXCLUDED_DIRS = {
    "RESEARCH",
    ".claude",
    ".agents",
}

FENCE_OPEN_RE = re.compile(r"^\s*(`{3,}|~{3,})")
INLINE_CODE_RE = re.compile(r"(`+)([^`\n]*?)\1")
PLACEHOLDER_RE = re.compile(
    r"(?:"
    r"\b(?:TODO|TBD)\b"
    r"|\bmore to come\b"
    r"|\badd details later\b"
    r"|\bcoming soon\b"
    r"|(?<!non-)(?<!anti-)(?<!zero\s)(?<!no\s)\bplaceholder\b"
    r"(?!\s+(?:validators?|scanners?|checks?|rules?|tokens?)\b)"
    r"(?!,\s+and\s+Python\s+lab\s+validators\b)"
    r")",
    re.IGNORECASE,
)


def strip_yaml_comment(line: str) -> str:
    """Strip YAML comments outside single or double quotes."""
    in_single = False
    in_double = False
    for idx, ch in enumerate(line):
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == "#" and not in_single and not in_double:
            return line[:idx]
    return line


def unquote_yaml_scalar(value: str) -> str:
    """Trim whitespace and matching outer quotes from a YAML scalar."""
    val = value.strip()
    if len(val) >= 2 and ((val[0] == val[-1] == '"') or (val[0] == val[-1] == "'")):
        return val[1:-1]
    return val


def parse_manifest(manifest_path: Path) -> dict[str, object]:
    """Parse needed sections of CURRICULUM-MANIFEST.yaml using stdlib line/indent rules."""
    top_scalars: dict[str, str] = {}
    modules: dict[str, dict[str, str]] = {}
    anthropic_certs: dict[str, dict[str, str]] = {}
    capstone: dict[str, str] = {}

    section: str | None = None
    subsection: str | None = None
    current_module: str | None = None
    current_cert: str | None = None

    for raw_line in manifest_path.read_text(encoding="utf-8").splitlines():
        clean = strip_yaml_comment(raw_line).rstrip()
        if not clean.strip():
            continue

        indent = len(clean) - len(clean.lstrip(" "))
        stripped = clean.strip()

        if stripped.startswith("- "):
            continue

        if ":" not in stripped:
            continue

        key, raw_val = stripped.split(":", 1)
        key = key.strip()
        val = unquote_yaml_scalar(raw_val)

        if indent == 0:
            current_module = None
            current_cert = None
            subsection = None
            if val == "":
                section = key
            else:
                section = None
                top_scalars[key] = val
            continue

        if section == "modules":
            if indent == 2 and val == "":
                current_module = key
                modules.setdefault(current_module, {})
            elif indent == 4 and current_module is not None:
                modules[current_module][key] = val
        elif section == "certifications":
            if indent == 2:
                current_cert = None
                if val == "":
                    subsection = key
                else:
                    subsection = None
            elif subsection == "anthropic":
                if indent == 4 and val == "":
                    current_cert = key
                    anthropic_certs.setdefault(current_cert, {})
                elif indent == 6 and current_cert is not None:
                    anthropic_certs[current_cert][key] = val
        elif section == "capstone" and indent == 2:
            capstone[key] = val

    return {
        "top_scalars": top_scalars,
        "modules": modules,
        "anthropic_certs": anthropic_certs,
        "capstone": capstone,
    }


def strip_code_preserving_lines(text: str, strip_inline: bool) -> list[str]:
    """Blank fenced code blocks (and optionally inline code spans) keeping line numbers."""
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
            cleaned_lines.append(INLINE_CODE_RE.sub("", line) if strip_inline else line)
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


def check_required_sections(readme_path: Path) -> list[str]:
    """Verify adaptive module structure: title, >=4 H2 sections, and core pedagogical anchors."""
    lines = strip_code_preserving_lines(
        readme_path.read_text(encoding="utf-8"), strip_inline=False
    )
    h1_headings = [line.strip() for line in lines if line.lstrip().startswith("# ") and not line.lstrip().startswith("## ")]
    h2_headings = [line.strip() for line in lines if line.lstrip().startswith("## ")]

    missing: list[str] = []
    if not h1_headings:
        missing.append("top-level `# Title` heading")
    if len(h2_headings) < MIN_MODULE_H2_SECTIONS:
        missing.append(f"at least {MIN_MODULE_H2_SECTIONS} `##` sections (found {len(h2_headings)})")

    joined_headings = "\n".join(h2_headings)
    for label, pattern in CORE_PEDAGOGICAL_ANCHORS:
        if not pattern.search(joined_headings):
            missing.append(f"pedagogical anchor: {label}")
    return missing


def validate_curriculum(root: Path) -> tuple[list[str], dict[str, int]]:
    """Run all curriculum integrity checks and return (errors, stats)."""
    root_resolved = root.resolve()
    errors: list[str] = []

    # 1. Core required files
    core_checked = 0
    for rel_path in REQUIRED_CORE_FILES:
        core_checked += 1
        if not (root_resolved / rel_path).is_file():
            errors.append(f"Missing required file: {rel_path}")

    # 2. Manifest parsing and validation
    manifest_path = root_resolved / "CURRICULUM-MANIFEST.yaml"
    authored_modules_checked = 0
    if manifest_path.is_file():
        manifest = parse_manifest(manifest_path)
        top_scalars: dict[str, str] = manifest["top_scalars"]  # type: ignore[assignment]
        modules: dict[str, dict[str, str]] = manifest["modules"]  # type: ignore[assignment]
        certs: dict[str, dict[str, str]] = manifest["anthropic_certs"]  # type: ignore[assignment]
        capstone: dict[str, str] = manifest["capstone"]  # type: ignore[assignment]

        if top_scalars.get("curriculum_locked", "").lower() != "true":
            errors.append(
                "CURRICULUM-MANIFEST.yaml: curriculum_locked must be true "
                f"(found: {top_scalars.get('curriculum_locked', '<missing>')!r})"
            )

        for mod_id in REQUIRED_MODULE_IDS:
            if mod_id not in modules:
                errors.append(f"CURRICULUM-MANIFEST.yaml: missing module {mod_id}")
                continue
            mod_data = modules[mod_id]
            status = mod_data.get("status", "")
            if status not in VALID_STATUSES:
                errors.append(
                    f"CURRICULUM-MANIFEST.yaml: {mod_id} has invalid status {status!r}"
                )
                continue

            if status in AUTHORED_STATUSES:
                authored_modules_checked += 1
                proposed_path = mod_data.get("proposed_path", "").strip()
                if not proposed_path:
                    errors.append(
                        f"CURRICULUM-MANIFEST.yaml: {mod_id} (status={status}) missing proposed_path"
                    )
                    continue
                readme_path = root_resolved / proposed_path / "README.md"
                if not readme_path.is_file():
                    errors.append(
                        f"{mod_id} (status={status}): missing {readme_path.relative_to(root_resolved).as_posix()}"
                    )
                else:
                    missing_sections = check_required_sections(readme_path)
                    if missing_sections:
                        errors.append(
                            f"{mod_id} ({readme_path.relative_to(root_resolved).as_posix()}): "
                            f"missing sections: {', '.join(missing_sections)}"
                        )

        for cert_id in REQUIRED_ANTHROPIC_CERTS:
            if cert_id not in certs:
                errors.append(
                    f"CURRICULUM-MANIFEST.yaml: missing certification {cert_id} under certifications.anthropic"
                )
                continue
            cert_status = certs[cert_id].get("status", "")
            if cert_status not in VALID_STATUSES:
                errors.append(
                    f"CURRICULUM-MANIFEST.yaml: {cert_id} has invalid status {cert_status!r}"
                )

        if "status" in capstone and capstone["status"] not in VALID_STATUSES:
            errors.append(
                f"CURRICULUM-MANIFEST.yaml: capstone has invalid status {capstone['status']!r}"
            )

    # 3. Placeholder marker & GitHub-safe Mermaid scan across Markdown files
    md_scanned = 0
    mermaid_checked = 0
    for md_file in sorted(root_resolved.rglob("*.md")):
        rel_parts = md_file.relative_to(root_resolved).parts
        rel_posix = md_file.relative_to(root_resolved).as_posix()

        if any(part in SKIP_DIRS for part in rel_parts):
            continue
        if rel_posix in PLACEHOLDER_EXCLUDED_FILES:
            continue
        if any(part in PLACEHOLDER_EXCLUDED_DIRS for part in rel_parts[:-1]):
            continue

        md_scanned += 1
        raw_text = md_file.read_text(encoding="utf-8")
        lines = strip_code_preserving_lines(raw_text, strip_inline=True)
        for line_no, line in enumerate(lines, start=1):
            match = PLACEHOLDER_RE.search(line)
            if match:
                errors.append(
                    f"{rel_posix}:{line_no}: forbidden placeholder marker {match.group(0)!r}"
                )

        mermaid_re = re.compile(r"```mermaid\r?\n(.*?)```", re.DOTALL)
        for m in mermaid_re.finditer(raw_text):
            mermaid_checked += 1
            block = m.group(1)
            block_line = raw_text[: m.start()].count("\n") + 1
            if re.search(r"%%\{init:", block, re.IGNORECASE):
                errors.append(
                    f"{rel_posix}:{block_line}: Mermaid block uses deprecated %%{{init:...}}%%; use YAML frontmatter config:"
                )
            fm_match = re.match(r"\A---\r?\n(.*?)\r?\n---\r?\n(.*)$", block, re.DOTALL)
            if not fm_match:
                errors.append(
                    f"{rel_posix}:{block_line}: Mermaid block missing YAML frontmatter config (fontFamily: \"Arial, sans-serif\")"
                )
                fm_text = ""
                diagram_body = block
            else:
                fm_text = fm_match.group(1)
                diagram_body = fm_match.group(2)
                if 'fontFamily: "Arial, sans-serif"' not in fm_text:
                    errors.append(
                        f"{rel_posix}:{block_line}: Mermaid frontmatter must set fontFamily: \"Arial, sans-serif\""
                    )
                if re.search(r"^\s*theme\s*:", fm_text, re.MULTILINE):
                    errors.append(
                        f"{rel_posix}:{block_line}: Mermaid frontmatter must not hardcode theme (preserves GitHub Light/Dark mode)"
                    )

            block_lines = diagram_body.strip().splitlines()
            header = block_lines[0].strip() if block_lines else ""
            if header.startswith(("flowchart", "graph", "stateDiagram")):
                if not re.search(r"^\s{2}htmlLabels:\s*false\b", fm_text, re.MULTILINE):
                    errors.append(
                        f"{rel_posix}:{block_line}: Mermaid block must set top-level config.htmlLabels: false in frontmatter"
                    )
                if re.search(r"<br\s*/?>", diagram_body, re.IGNORECASE):
                    errors.append(
                        f"{rel_posix}:{block_line}: Mermaid block with htmlLabels: false must use \\n instead of <br/>"
                    )
            if header in ("flowchart LR", "graph LR"):
                arrows = len(re.findall(r"-->|-.->|==>", diagram_body))
                if arrows >= 4:
                    errors.append(
                        f"{rel_posix}:{block_line}: Mermaid '{header}' has {arrows} edges; use 'flowchart TD' for GitHub rendering"
                    )
            if re.search(r"<(div|span|b|i|font|p|strong|em)\b", diagram_body, re.IGNORECASE):
                errors.append(
                    f"{rel_posix}:{block_line}: Mermaid block contains forbidden HTML formatting tags"
                )
            max_seg_limit = 45 if header == "sequenceDiagram" else 36
            for qm in re.finditer(r'"([^"]+)"', diagram_body):
                max_seg = max(
                    len(seg)
                    for seg in re.split(r"<br\s*/?>|\\n", qm.group(1))
                )
                if max_seg > max_seg_limit:
                    errors.append(
                        f"{rel_posix}:{block_line}: Mermaid label line too long ({max_seg} > {max_seg_limit} chars): {qm.group(1)[:40]!r}"
                    )

    stats = {
        "core_files_checked": core_checked,
        "modules_expected": len(REQUIRED_MODULE_IDS),
        "authored_modules_checked": authored_modules_checked,
        "certs_expected": len(REQUIRED_ANTHROPIC_CERTS),
        "md_files_scanned_for_placeholders": md_scanned,
        "mermaid_diagrams_checked": mermaid_checked,
        "failures": len(errors),
    }
    return errors, stats


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate curriculum files, manifest integrity, sections, and placeholders."
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="Repository root directory (defaults to parent of scripts/).",
    )
    args = parser.parse_args()

    errors, stats = validate_curriculum(args.root)
    for err in errors:
        print(f"ERROR: {err}", file=sys.stderr)

    print(
        "validate-curriculum: "
        f"core_files={stats['core_files_checked']}, "
        f"modules_expected={stats['modules_expected']}, "
        f"authored_modules_checked={stats['authored_modules_checked']}, "
        f"certs_expected={stats['certs_expected']}, "
        f"md_scanned={stats['md_files_scanned_for_placeholders']}, "
        f"mermaid_checked={stats['mermaid_diagrams_checked']}, "
        f"failures={stats['failures']}"
    )
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
