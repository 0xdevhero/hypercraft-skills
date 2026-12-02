"""Command-line interface for HyperCraft skill indexing and routing."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .core import load_registry, plan
from .frontmatter import parse_frontmatter

EXCLUDED_DIRS: frozenset[str] = frozenset(
    {".git", ".venv", "venv", "node_modules", "__pycache__", ".pytest_cache", "integrations"}
)


def build_index(root: Path) -> list[dict[str, Any]]:
    """Discover and index all SKILL.md files under `root`."""
    resolved_root = root.resolve()
    skills: list[dict[str, Any]] = []
    for skill_file in sorted(resolved_root.rglob("SKILL.md")):
        if skill_file.is_symlink():
            continue
        rel_parts = skill_file.relative_to(resolved_root).parts
        if any(part in EXCLUDED_DIRS for part in rel_parts):
            continue
        raw = skill_file.read_text(encoding="utf-8", errors="replace")
        parsed = parse_frontmatter(raw)
        name = str(parsed.values.get("name") or skill_file.parent.name).strip()
        description = str(parsed.values.get("description") or "").strip()
        skills.append(
            {
                "name": name,
                "description": description,
                "path": skill_file.relative_to(resolved_root).as_posix(),
                "estimated_tokens": max(1, (len(raw) + 3) // 4),
                "tier": "recommended",
            }
        )
    return skills


def main() -> None:
    parser = argparse.ArgumentParser(prog="hypercraft")
    sub = parser.add_subparsers(dest="cmd", required=True)

    idx_cmd = sub.add_parser("index", help="Build .hypercraft/registry.json from SKILL.md files")
    idx_cmd.add_argument("--root", default=".")
    idx_cmd.add_argument("--out", default=".hypercraft/registry.json")

    route_cmd = sub.add_parser("route", help="Route a task to relevant skills")
    route_cmd.add_argument("task")
    route_cmd.add_argument("--registry", default=".hypercraft/registry.json")
    route_cmd.add_argument("--dependencies", default=None)
    route_cmd.add_argument("--budget", type=int, default=6000)
    route_cmd.add_argument("--limit", type=int, default=8)

    args = parser.parse_args()
    if args.cmd == "index":
        skills = build_index(Path(args.root))
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(
            json.dumps({"schema_version": 1, "skill_count": len(skills), "skills": skills}, indent=2),
            encoding="utf-8",
        )
        print(f"Indexed {len(skills)} skills -> {out}")
        return

    registry_path = Path(args.registry).resolve()
    if args.dependencies:
        dep_path = Path(args.dependencies)
    else:
        # Resolve config/dependencies.json relative to the registry's repo root
        dep_path = registry_path.parent.parent / "config" / "dependencies.json"
        if not dep_path.exists():
            dep_path = Path("config/dependencies.json")
    manifest = json.loads(dep_path.read_text(encoding="utf-8")) if dep_path.exists() else None
    result = plan(args.task, load_registry(registry_path), args.budget, args.limit, manifest)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
