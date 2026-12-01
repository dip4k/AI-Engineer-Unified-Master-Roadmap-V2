#!/usr/bin/env python3
"""Compile-check Python examples/labs and execute unittest suites.

Uses Python 3.12+ standard library only.
"""

from __future__ import annotations

import argparse
import py_compile
import re
import subprocess
import sys
from pathlib import Path

SKIP_DIRS = {".git", ".venv", "__pycache__", ".pytest_cache", "node_modules"}
MODULE_DIR_RE = re.compile(r"^(0[1-9]|1[0-4])-")


def discover_scan_roots(repo_root: Path) -> list[Path]:
    """Return existing curriculum lab/module/capstone/cert directories."""
    roots: list[Path] = []

    bridge_dir = repo_root / "00-LEARNING-GUIDE" / "Prerequisite-Bridge"
    if bridge_dir.is_dir():
        roots.append(bridge_dir)

    for entry in sorted(repo_root.iterdir()):
        if entry.is_dir() and MODULE_DIR_RE.match(entry.name):
            roots.append(entry)

    for fixed_name in ("CAPSTONE", "CERTIFICATION-PREP"):
        candidate = repo_root / fixed_name
        if candidate.is_dir():
            roots.append(candidate)

    return roots


def find_python_files(scan_roots: list[Path]) -> list[Path]:
    """Find all .py files under scan_roots, skipping cache/venv directories."""
    py_files: list[Path] = []
    for base in scan_roots:
        for path in sorted(base.rglob("*.py")):
            if any(part in SKIP_DIRS for part in path.relative_to(base).parts):
                continue
            py_files.append(path)
    return py_files


def find_test_dirs(scan_roots: list[Path]) -> list[Path]:
    """Find all tests/ directories containing test_*.py under scan_roots."""
    test_dirs: list[Path] = []
    for base in scan_roots:
        for candidate in sorted(base.rglob("tests")):
            if not candidate.is_dir():
                continue
            if any(part in SKIP_DIRS for part in candidate.relative_to(base).parts):
                continue
            if any(candidate.glob("test_*.py")):
                test_dirs.append(candidate)
    return test_dirs


def verify_labs(repo_root: Path) -> tuple[int, int, int, int]:
    """Compile-check Python files and run unittest discovery.

    Returns (py_files_checked, compile_failures, test_cases_run, test_failures).
    """
    root_resolved = repo_root.resolve()
    scan_roots = discover_scan_roots(root_resolved)
    py_files = find_python_files(scan_roots)
    test_dirs = find_test_dirs(scan_roots)

    compile_failures = 0
    for py_file in py_files:
        rel = py_file.relative_to(root_resolved).as_posix()
        try:
            py_compile.compile(str(py_file), doraise=True)
        except py_compile.PyCompileError as exc:
            compile_failures += 1
            print(f"ERROR: py_compile failed for {rel}: {exc.msg}", file=sys.stderr)

    test_cases_run = 0
    test_failures = 0
    ran_re = re.compile(r"Ran (\d+) tests? in ")
    for test_dir in test_dirs:
        rel_dir = test_dir.relative_to(root_resolved).as_posix()
        print(f"Running unittest discovery in {rel_dir}...")
        proc = subprocess.run(
            [
                sys.executable,
                "-m",
                "unittest",
                "discover",
                "-s",
                str(test_dir),
                "-t",
                str(test_dir.parent),
                "-v",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        combined = "\n".join(part for part in (proc.stdout, proc.stderr) if part)
        if combined:
            print(combined)
        match = ran_re.search(combined)
        if match:
            test_cases_run += int(match.group(1))
        if proc.returncode != 0:
            test_failures += 1

    if not py_files and not test_dirs:
        print(
            "verify-labs: 0 Python lab/example files and 0 tests/ suites present yet; "
            "skipping gracefully."
        )

    print(
        f"verify-labs: py_files_checked={len(py_files)}, "
        f"compile_failures={compile_failures}, "
        f"test_suites={len(test_dirs)}, "
        f"test_cases_run={test_cases_run}, "
        f"test_failures={test_failures}"
    )
    return len(py_files), compile_failures, test_cases_run, test_failures


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Compile-check curriculum Python files and run unittest suites."
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="Repository root directory (defaults to parent of scripts/).",
    )
    args = parser.parse_args()

    _, compile_failures, _, test_failures = verify_labs(args.root)
    return 1 if (compile_failures or test_failures) else 0


if __name__ == "__main__":
    raise SystemExit(main())
