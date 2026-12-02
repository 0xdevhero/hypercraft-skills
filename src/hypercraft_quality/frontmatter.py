"""Strict YAML frontmatter parser with multiline-aware fallback."""

from __future__ import annotations

from dataclasses import dataclass, field
import re
from typing import Any

try:
    import yaml
    from yaml.constructor import ConstructorError
except ImportError:  # pragma: no cover - fallback when PyYAML is not installed
    yaml = None  # type: ignore[assignment]
    ConstructorError = ValueError  # type: ignore[misc, assignment]


@dataclass
class ParsedFrontmatter:
    """Result of parsing a SKILL.md YAML frontmatter header."""

    values: dict[str, Any] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    valid_yaml: bool = True


if yaml is not None:

    class StrictFrontmatterLoader(yaml.SafeLoader):
        """YAML SafeLoader that flags duplicate mapping keys explicitly."""

        def __init__(self, stream: Any) -> None:
            super().__init__(stream)
            self.duplicate_warnings: list[str] = []

        def construct_mapping(self, node: yaml.Node, deep: bool = False) -> dict[Any, Any]:
            if not isinstance(node, yaml.MappingNode):
                return super().construct_mapping(node, deep=deep)
            mapping: dict[Any, Any] = {}
            for key_node, value_node in node.value:
                key = self.construct_object(key_node, deep=deep)
                if not isinstance(key, (str, int, float, bool, type(None))):
                    raise ConstructorError(
                        "while constructing a mapping",
                        node.start_mark,
                        "unsupported mapping key",
                        key_node.start_mark,
                    )
                value = self.construct_object(value_node, deep=True)
                if key in mapping:
                    if key == "metadata" and isinstance(mapping[key], dict) and isinstance(value, dict):
                        merged = dict(value)
                        merged.update(mapping[key])
                        mapping[key] = merged
                        self.duplicate_warnings.append(
                            "duplicate top-level metadata blocks"
                        )
                        continue
                    raise ConstructorError(
                        "while constructing a mapping",
                        node.start_mark,
                        f"duplicate key {key!r}",
                        key_node.start_mark,
                    )
                mapping[key] = value
            return mapping


def _extract_multiline_scalar(block: str, key: str) -> str:
    """Extract a single-line or YAML block-scalar (`>`, `|`) field without PyYAML."""
    lines = block.splitlines()
    pattern = re.compile(rf"^{re.escape(key)}:\s*(.*)$")
    for idx, line in enumerate(lines):
        match = pattern.match(line)
        if not match:
            continue
        raw_val = match.group(1).strip()
        if raw_val in (">", ">-", ">+", "|", "|-", "|+"):
            collected: list[str] = []
            for cont in lines[idx + 1 :]:
                if cont.strip() == "":
                    collected.append("")
                    continue
                if cont.startswith((" ", "\t")):
                    collected.append(cont.strip())
                else:
                    break
            joiner = "\n" if raw_val.startswith("|") else " "
            return joiner.join(part for part in collected if part).strip()
        if len(raw_val) >= 2 and raw_val[0] == raw_val[-1] and raw_val[0] in ("'", '"'):
            return raw_val[1:-1].strip()
        return raw_val
    return ""


def split_frontmatter(text: str) -> tuple[str | None, str]:
    """Return `(frontmatter_block, body)` or `(None, text)` if missing/unterminated."""
    if not text.startswith("---\n") and not text.startswith("---\r\n"):
        return None, text
    lines = text.splitlines(keepends=True)
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            fm = "".join(lines[1:idx])
            body = "".join(lines[idx + 1 :])
            return fm, body
    return None, text


def parse_frontmatter(text: str) -> ParsedFrontmatter:
    """Parse SKILL.md YAML frontmatter strictly, with graceful fallback."""
    result = ParsedFrontmatter()
    block, _ = split_frontmatter(text)
    if block is None:
        result.valid_yaml = False
        result.errors.append("missing or unterminated YAML frontmatter")
        return result

    if yaml is not None:
        try:
            loader = StrictFrontmatterLoader(block)
            try:
                values = loader.get_single_data()
                result.warnings.extend(loader.duplicate_warnings)
            finally:
                loader.dispose()
            if not isinstance(values, dict):
                raise ValueError("frontmatter root must be a YAML mapping")
            result.values = values
            return result
        except Exception as exc:
            result.valid_yaml = False
            result.errors.append(f"YAML parse error: {type(exc).__name__}: {exc}")

    # Multiline-aware fallback when PyYAML is unavailable or YAML is malformed
    for key in ("name", "description"):
        val = _extract_multiline_scalar(block, key)
        if val:
            result.values[key] = val
    return result
