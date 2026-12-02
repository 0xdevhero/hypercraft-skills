#!/usr/bin/env python3
"""Thin wrapper delegating to the canonical strict HyperCraft validator."""

from __future__ import annotations

from pathlib import Path
import sys

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from validate_hypercraft import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
