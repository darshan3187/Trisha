#!/usr/bin/env python3
"""Repository scanner verifying no user-facing templates, fixtures, or code contain advice-like wording."""

import argparse
import sys
from pathlib import Path

from ipo_pipeline.compliance.wording_guard import WordingGuard


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Verify repository files do not contain forbidden investment advice terms."
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path("."),
        help="Root directory to scan (defaults to current directory)",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=None,
        help="Path to forbidden_terms.yaml configuration",
    )
    args = parser.parse_args()

    guard = WordingGuard(config_path=args.config)
    print(f"Scanning repository for forbidden advice terms from {guard.config_path}...")

    # Exclude docs/, prompts/, config/, build, cache dirs, and guard implementation/test suites
    excludes = [
        ".git",
        ".venv",
        "venv",
        "__pycache__",
        ".pytest_cache",
        ".mypy_cache",
        ".ruff_cache",
        "docs",
        "prompts",
        "config",
        "data",
        "node_modules",
        ".next",
        "package-lock.json",
        "poetry.lock",
        # Files that define or intentionally test forbidden terms
        "wording_guard.py",
        "test_wording_guard.py",
        "test_llm_review.py",
        "test_planner.py",
    ]

    violations_by_file = guard.scan_directory(args.root, exclude_patterns=excludes)

    if not violations_by_file:
        print("[PASS] No forbidden advice terms detected across repository user-facing files.")
        return 0

    total_violations = 0
    print(f"\n[FAIL] Detected forbidden wording violations in {len(violations_by_file)} file(s):")
    for file_path, violations in sorted(violations_by_file.items()):
        print(f"\nFile: {file_path}")
        for line_no, v in violations:
            total_violations += 1
            print(f"  Line {line_no:4d} | [{v.category}] Term: '{v.term}'")
            print(f"               Context: ...{v.context}...")

    print(f"\nTotal violations: {total_violations}")
    print("Action required: Remove or neutralize recommendation/advice wording.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
