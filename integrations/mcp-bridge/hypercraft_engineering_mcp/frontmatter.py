"""Defensive parser for HyperCraft SKILL.md YAML frontmatter.

Some uploaded skills contain duplicate top-level `metadata` blocks. This parser
merges those blocks in memory (first value wins on conflicts) and never edits
the source files. Other duplicate keys and malformed YAML are reported.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
import re
import yaml
from yaml.constructor import ConstructorError

@dataclass
class ParsedFrontmatter:
    values: dict[str, Any] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    valid_yaml: bool = True

class HyperCraftLoader(yaml.SafeLoader):
    def __init__(self, stream):
        super().__init__(stream)
        self.duplicate_warnings: list[str] = []

    def construct_mapping(self, node, deep=False):
        if not isinstance(node, yaml.MappingNode):
            return super().construct_mapping(node, deep=deep)

        mapping = {}
        for key_node, value_node in node.value:
            key = self.construct_object(key_node, deep=deep)
            if not isinstance(key, (str, int, float, bool, type(None))):
                raise ConstructorError(
                    "while constructing a mapping", node.start_mark,
                    "unsupported mapping key", key_node.start_mark
                )
            value = self.construct_object(value_node, deep=True)
            if key in mapping:
                if key == "metadata" and isinstance(mapping[key], dict) and isinstance(value, dict):
                    merged = dict(value)
                    merged.update(mapping[key])  # first declaration wins
                    mapping[key] = merged
                    self.duplicate_warnings.append(
                        "duplicate top-level metadata blocks merged in memory; first value wins"
                    )
                    continue
                raise ConstructorError(
                    "while constructing a mapping", node.start_mark,
                    f"duplicate key {key!r}", key_node.start_mark
                )
            mapping[key] = value
        return mapping

def _fallback_scalar(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        return value[1:-1]
    return value

def parse_frontmatter(text: str) -> ParsedFrontmatter:
    result = ParsedFrontmatter()
    if not text.startswith("---"):
        result.valid_yaml = False
        result.warnings.append("missing opening YAML frontmatter delimiter")
        return result

    parts = text.split("---", 2)
    if len(parts) < 3:
        result.valid_yaml = False
        result.warnings.append("missing closing YAML frontmatter delimiter")
        return result

    block = parts[1]
    try:
        loader = HyperCraftLoader(block)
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
        result.warnings.append(f"YAML parse issue: {type(exc).__name__}: {exc}")

    # Read-only recovery for the name/description fields only. This lets the
    # catalog remain searchable without pretending the original YAML is valid.
    for key in ("name", "description"):
        match = re.search(rf"(?m)^{re.escape(key)}:\s*(.*)$", block)
        if match:
            result.values[key] = _fallback_scalar(match.group(1))
    return result
