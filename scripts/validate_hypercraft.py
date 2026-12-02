#!/usr/bin/env python3
"""Canonical HyperCraft repository validator.

Validates:
1. All core JSON configuration & manifest files.
2. Strict YAML frontmatter across all SKILL.md files (no malformed YAML or duplicate keys).
3. .hypercraft/registry.json synchronization, uniqueness, and non-empty descriptions.
4. config/dependencies.json referential integrity.
5. Presence of mandatory governance files.
"""

from __future__ import annotations

from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from hypercraft_quality.cli import EXCLUDED_DIRS  # noqa: E402
from hypercraft_quality.core import MANDATORY_GOVERNANCE_FILES  # noqa: E402
from hypercraft_quality.frontmatter import parse_frontmatter  # noqa: E402

JSON_TARGETS = [
    "plugin.json",
    "package.json",
    "mcp_config.json",
    ".agents/plugins/marketplace.json",
    "config/dependencies.json",
    ".hypercraft/registry.json",
    "evaluations/routing_cases.json",
]


def main() -> int:
    errors: list[str] = []

    # 1. Validate JSON files
    for rel in JSON_TARGETS:
        target = ROOT / rel
        if not target.is_file():
            errors.append(f"Missing required JSON file: {rel}")
            continue
        try:
            json.loads(target.read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append(f"Invalid JSON in {rel}: {exc}")

    # 2. Validate mandatory governance files
    for gov in MANDATORY_GOVERNANCE_FILES:
        if not (ROOT / gov).is_file():
            errors.append(f"Missing mandatory governance file: {gov}")

    # 3. Validate SKILL.md YAML frontmatter strictly
    disk_paths: list[str] = []
    for path in sorted(ROOT.rglob("SKILL.md")):
        if path.is_symlink():
            errors.append(f"{path}: symlink SKILL.md files are not allowed")
            continue
        rel_parts = path.relative_to(ROOT).parts
        if any(part in EXCLUDED_DIRS for part in rel_parts):
            continue
        rel_posix = path.relative_to(ROOT).as_posix()
        disk_paths.append(rel_posix)

        raw = path.read_text(encoding="utf-8", errors="replace")
        parsed = parse_frontmatter(raw)
        if not parsed.valid_yaml or parsed.errors:
            errors.append(f"{rel_posix}: {'; '.join(parsed.errors) or 'invalid YAML frontmatter'}")
        if parsed.warnings:
            errors.append(f"{rel_posix}: {'; '.join(parsed.warnings)}")
        if not str(parsed.values.get("name", "")).strip():
            errors.append(f"{rel_posix}: missing non-empty 'name'")
        desc = str(parsed.values.get("description", "")).strip()
        if not desc or desc in (">", ">-", "|", "|-"):
            errors.append(f"{rel_posix}: missing or unparsed 'description'")

    # 4. Validate registry sync and integrity
    reg_file = ROOT / ".hypercraft/registry.json"
    if reg_file.is_file():
        reg = json.loads(reg_file.read_text(encoding="utf-8"))
        skills = reg.get("skills", [])
        reg_paths = [s["path"] for s in skills]
        reg_names = [s["name"] for s in skills]

        for name, count in Counter(reg_names).items():
            if count > 1:
                errors.append(f"Duplicate skill name in registry: {name} ({count}x)")

        missing_from_reg = set(disk_paths) - set(reg_paths)
        stale_in_reg = set(reg_paths) - set(disk_paths)
        for p in sorted(missing_from_reg):
            errors.append(f"Unindexed SKILL.md on disk (run hypercraft index): {p}")
        for p in sorted(stale_in_reg):
            errors.append(f"Stale path in registry (file missing): {p}")

        for s in skills:
            d = str(s.get("description", "")).strip()
            if not d or d in (">", ">-", "|", "|-"):
                errors.append(f"Broken description in registry for {s.get('path')}")

        # 5. Validate config/dependencies.json targets
        dep_file = ROOT / "config/dependencies.json"
        if dep_file.is_file():
            deps = json.loads(dep_file.read_text(encoding="utf-8")).get("dependencies", {})
            name_set = set(reg_names)
            for src_skill, targets in deps.items():
                if src_skill not in name_set:
                    errors.append(f"config/dependencies.json unknown skill key: {src_skill}")
                for tgt in targets:
                    if tgt not in name_set:
                        errors.append(f"config/dependencies.json unknown target '{tgt}' for '{src_skill}'")
    else:
        skills = []

    print(f"Skills indexed: {len(skills)}; disk SKILL.md: {len(disk_paths)}; validation findings: {len(errors)}")
    for err in errors[:100]:
        print("ERROR:", err)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
