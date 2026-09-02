#!/usr/bin/env python3
"""Validate forward-only Alembic migration policy."""

from __future__ import annotations

import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
VERSIONS_DIR = ROOT / "alembic" / "versions"


def main() -> int:
    if not VERSIONS_DIR.exists():
        print(f"ERROR: {VERSIONS_DIR} does not exist")
        return 1

    bad_files: list[str] = []
    for path in sorted(VERSIONS_DIR.glob("*.py")):
        text = path.read_text(encoding="utf-8")

        # Require explicit forward-only marker for policy clarity.
        if "FORWARD_ONLY" not in text:
            bad_files.append(f"{path}: missing FORWARD_ONLY marker")
            continue

        # Require downgrade to raise NotImplementedError.
        downgrade_block = re.search(
            r"def\s+downgrade\s*\([^)]*\)\s*->\s*None\s*:\s*(?P<body>[\s\S]+)",
            text,
        )
        if downgrade_block is None:
            bad_files.append(f"{path}: missing downgrade()")
            continue

        if "raise NotImplementedError" not in downgrade_block.group("body"):
            bad_files.append(f"{path}: downgrade() must raise NotImplementedError")

    if bad_files:
        print("Forward-only migration policy violations detected:")
        for item in bad_files:
            print(f"- {item}")
        return 1

    print("Forward-only migration policy check passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
