"""Read-only, path-confined workspace inspection for the HyperCraft MCP bridge."""

from __future__ import annotations

import ast
import os
from pathlib import Path

IGNORED_DIRS: frozenset[str] = frozenset(
    {".git", ".venv", "venv", "__pycache__", "node_modules", "dist", "build", ".idea", ".pytest_cache"}
)


class ReadOnlyWorkspace:
    """Strictly read-only workspace accessor with symlink and traversal protection."""

    def __init__(self, root: Path, max_file_bytes: int = 262144) -> None:
        resolved = root.resolve()
        if not resolved.is_dir():
            raise FileNotFoundError(f"ENGINEERING_WORKSPACE does not exist: {resolved}")
        self.root = resolved
        self.max_file_bytes = max_file_bytes

    def resolve(self, relative_path: str = ".") -> Path:
        """Resolve a relative path strictly inside `self.root`, rejecting symlinks."""
        rel = Path(relative_path)
        if rel.is_absolute():
            raise ValueError("Absolute paths are not allowed outside ENGINEERING_WORKSPACE")

        current = self.root
        for part in rel.parts:
            if part in ("", "."):
                continue
            if part == "..":
                raise ValueError("Path is outside ENGINEERING_WORKSPACE")
            current = current / part
            if current.is_symlink():
                raise ValueError("Symlink traversal or reads are not allowed")

        candidate = current.resolve()
        if candidate != self.root and self.root not in candidate.parents:
            raise ValueError("Path is outside ENGINEERING_WORKSPACE")
        return candidate

    def inspect(self, relative_path: str = ".", max_entries: int = 250) -> dict:
        target = self.resolve(relative_path)
        if not target.exists():
            return {"error": "Path does not exist", "relative_path": relative_path}
        if target.is_file():
            return {
                "relative_path": target.relative_to(self.root).as_posix(),
                "type": "file",
                "size_bytes": target.stat().st_size,
            }

        entries: list[dict[str, str]] = []
        truncated = False
        for dirpath, dirnames, filenames in os.walk(target, followlinks=False):
            cur = Path(dirpath)
            dirnames[:] = sorted(
                d
                for d in dirnames
                if d not in IGNORED_DIRS and not (cur / d).is_symlink()
            )
            for d in dirnames:
                entries.append(
                    {
                        "path": (cur / d).relative_to(target).as_posix(),
                        "type": "directory",
                    }
                )
                if len(entries) >= max_entries:
                    truncated = True
                    break
            if truncated:
                break
            for f in sorted(filenames):
                fp = cur / f
                if fp.is_symlink():
                    continue
                entries.append(
                    {
                        "path": fp.relative_to(target).as_posix(),
                        "type": "file",
                    }
                )
                if len(entries) >= max_entries:
                    truncated = True
                    break
            if truncated:
                break

        return {
            "relative_path": relative_path,
            "entries": entries,
            "truncated": truncated,
        }

    def read_text(self, relative_path: str) -> str:
        target = self.resolve(relative_path)
        if not target.is_file():
            raise ValueError("Expected an existing file inside ENGINEERING_WORKSPACE")
        size = target.stat().st_size
        if size > self.max_file_bytes:
            raise ValueError(f"File exceeds configured read limit ({self.max_file_bytes} bytes)")
        return target.read_text(encoding="utf-8")

    def analyze_python(self, relative_path: str) -> dict:
        target = self.resolve(relative_path)
        if target.suffix.lower() != ".py":
            raise ValueError("Only .py files can be analyzed by this tool")
        source = self.read_text(relative_path)
        try:
            tree = ast.parse(source, filename=relative_path)
        except SyntaxError as exc:
            return {"valid": False, "error": exc.msg, "line": exc.lineno, "offset": exc.offset}
        imports, functions, classes = [], [], []
        for node in ast.walk(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                imports.append(ast.unparse(node))
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                functions.append(
                    {"name": node.name, "line": node.lineno, "async": isinstance(node, ast.AsyncFunctionDef)}
                )
            elif isinstance(node, ast.ClassDef):
                classes.append({"name": node.name, "line": node.lineno})
        return {
            "valid": True,
            "lines": len(source.splitlines()),
            "imports": sorted(set(imports)),
            "functions": functions,
            "classes": classes,
            "analysis_scope": "AST structure only; no execution, type checking, or security proof.",
        }
