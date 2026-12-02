from __future__ import annotations

from pathlib import Path
import ast

IGNORED_DIRS = {".git", ".venv", "venv", "__pycache__", "node_modules", "dist", "build", ".idea"}

class ReadOnlyWorkspace:
    def __init__(self, root: Path, max_file_bytes: int = 262144):
        self.root = root.resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.max_file_bytes = max_file_bytes

    def resolve(self, relative_path: str = ".") -> Path:
        candidate = (self.root / relative_path).resolve()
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
                "size_bytes": target.stat().st_size
            }
        entries = []
        for p in sorted(target.rglob("*")):
            if p.is_symlink() or any(part in IGNORED_DIRS for part in p.relative_to(self.root).parts):
                continue
            entries.append({
                "path": p.relative_to(target).as_posix(),
                "type": "directory" if p.is_dir() else "file"
            })
            if len(entries) >= max_entries:
                break
        return {"relative_path": relative_path, "entries": entries, "truncated": len(entries) >= max_entries}

    def read_text(self, relative_path: str) -> str:
        target = self.resolve(relative_path)
        if not target.is_file():
            raise ValueError("Expected an existing file inside ENGINEERING_WORKSPACE")
        if target.is_symlink():
            raise ValueError("Symlink reads are not allowed")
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
                functions.append({"name": node.name, "line": node.lineno, "async": isinstance(node, ast.AsyncFunctionDef)})
            elif isinstance(node, ast.ClassDef):
                classes.append({"name": node.name, "line": node.lineno})
        return {
            "valid": True,
            "lines": len(source.splitlines()),
            "imports": sorted(set(imports)),
            "functions": functions,
            "classes": classes,
            "analysis_scope": "AST structure only; no execution, type checking, or security proof."
        }
