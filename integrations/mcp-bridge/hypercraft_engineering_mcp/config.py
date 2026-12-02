"""Configuration loader for the optional HyperCraft read-only MCP bridge."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import os
from dotenv import load_dotenv

load_dotenv()


def _detect_default_repo_root() -> Path | None:
    """Detect the parent hypercraft-skills repository when running from integrations/mcp-bridge."""
    candidate = Path(__file__).resolve().parents[3]
    if (candidate / "skills").is_dir() and (candidate / "agents").is_dir():
        return candidate
    return None


@dataclass(frozen=True)
class Settings:
    hypercraft_root: Path
    workspace: Path
    max_file_bytes: int = 262144
    max_results: int = 10

    @classmethod
    def from_env(cls) -> "Settings":
        root_value = os.environ.get("HYPERCRAFT_ROOT")
        if root_value:
            root = Path(root_value).expanduser().resolve()
        else:
            detected = _detect_default_repo_root()
            if detected is None:
                raise RuntimeError(
                    "HYPERCRAFT_ROOT is not set and repository root could not be auto-detected. "
                    "Set HYPERCRAFT_ROOT to your hypercraft-skills directory."
                )
            root = detected

        if not root.is_dir():
            raise RuntimeError(f"HYPERCRAFT_ROOT is not a directory: {root}")

        # Default to HYPERCRAFT_ROOT rather than root.parent to avoid exposing sibling directories.
        workspace_value = os.environ.get("ENGINEERING_WORKSPACE", str(root))
        workspace = Path(workspace_value).expanduser().resolve()
        if not workspace.is_dir():
            raise RuntimeError(f"ENGINEERING_WORKSPACE is not an existing directory: {workspace}")

        max_bytes = int(os.environ.get("HYPERCRAFT_MAX_FILE_BYTES", "262144"))
        max_results = int(os.environ.get("HYPERCRAFT_MAX_RESULTS", "10"))
        if max_bytes < 1024 or max_bytes > 2_000_000:
            raise ValueError("HYPERCRAFT_MAX_FILE_BYTES must be between 1024 and 2000000")
        if max_results < 1 or max_results > 25:
            raise ValueError("HYPERCRAFT_MAX_RESULTS must be between 1 and 25")

        return cls(root, workspace, max_bytes, max_results)
