"""Core routing, risk classification, dependency resolution, and safe file reads."""

from __future__ import annotations

import json
from pathlib import Path
import re
from typing import Any

STOP: set[str] = set(
    "a an the and or for to of in on with by from into build create make fix "
    "update add implement design review audit test write develop using use".split()
)

SYN: dict[str, str] = {
    "secure": "security",
    "secured": "security",
    "testing": "test",
    "tests": "test",
    "verified": "verification",
    "verify": "verification",
    "apis": "api",
    "restful": "rest",
}

RISK: dict[str, set[str]] = {
    "critical": {
        "production deploy",
        "credential rotation",
        "payment processing",
        "delete database",
        "data migration",
        "production database",
    },
    "high": {
        "secure",
        "secured",
        "authentication",
        "authorization",
        "secrets",
        "encryption",
        "personal data",
        "payment",
        "security",
        "injection",
        "permission",
        "deployment",
    },
    "medium": {
        "api",
        "database",
        "concurrency",
        "performance",
        "migration",
        "external input",
    },
}

RISK_PATTERNS: dict[str, re.Pattern[str]] = {
    level: re.compile(
        r"\b(?:" + "|".join(re.escape(p) for p in sorted(phrases, key=len, reverse=True)) + r")\b",
        re.IGNORECASE,
    )
    for level, phrases in RISK.items()
}

MANDATORY_GOVERNANCE_FILES: list[str] = [
    "docs/governance/QUALITY_CONSTITUTION.md",
    "docs/governance/QUALITY_GATES.md",
]


def terms(text: str) -> list[str]:
    """Tokenize text into normalized lowercase search terms."""
    return [
        SYN.get(token, token)
        for token in re.findall(r"[a-z0-9+#.-]+", text.lower())
        if len(token) > 1 and token not in STOP
    ]


def score(query: str, record: dict[str, Any]) -> float:
    """Compute a lexical relevance score for a skill record against a query."""
    query_terms = terms(query)
    if not query_terms:
        return 0.0
    name_terms = set(terms(str(record.get("name", "")).replace("-", " ")))
    desc_terms = set(terms(str(record.get("description", ""))))
    hit = set(query_terms)
    raw = sum(3 for t in hit if t in name_terms) + sum(1 for t in hit if t in desc_terms)
    return round(raw / (len(hit) ** 0.5), 4)


def classify_risk(task: str) -> str:
    """Classify task risk level using word-boundary phrase matching."""
    for level, pattern in RISK_PATTERNS.items():
        if pattern.search(task):
            return level
    return "low"


def route(
    task: str,
    registry: list[dict[str, Any]],
    limit: int = 8,
    min_score: float = 0.25,
) -> list[dict[str, Any]]:
    """Rank and filter skills relevant to a task."""
    ranked: list[dict[str, Any]] = []
    for record in registry:
        value = score(task, record)
        if value >= min_score:
            ranked.append({**record, "score": value})
    return sorted(ranked, key=lambda x: (-x["score"], x["name"]))[: max(0, limit)]


def load_registry(path: str | Path) -> list[dict[str, Any]]:
    """Load and validate the v1 skill registry JSON."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("schema_version") != 1 or not isinstance(data.get("skills"), list):
        raise ValueError("Unsupported registry schema")
    return data["skills"]


def resolve_dependencies(
    selected: list[dict[str, Any]],
    registry: list[dict[str, Any]],
    manifest: dict[str, Any],
) -> list[dict[str, Any]]:
    """Topologically order selected skills with their declared dependencies."""
    by_name: dict[str, dict[str, Any]] = {}
    for record in registry:
        name = record["name"]
        if name in by_name:
            raise ValueError(f"Duplicate skill name in registry: {name}")
        by_name[name] = record

    deps: dict[str, list[str]] = manifest.get("dependencies", {})
    ordered: list[dict[str, Any]] = []
    seen: set[str] = set()
    visiting: set[str] = set()

    def visit(name: str) -> None:
        if name in visiting:
            raise ValueError(f"Dependency cycle detected at {name}")
        if name in seen:
            return
        if name not in by_name:
            raise ValueError(f"Unknown dependency: {name}")
        visiting.add(name)
        for dep in deps.get(name, []):
            visit(dep)
        visiting.remove(name)
        seen.add(name)
        ordered.append(by_name[name])

    for item in selected:
        visit(item["name"])
    return ordered


def safe_skill_text(root: str | Path, record: dict[str, Any]) -> str:
    """Safely read a skill file inside `root`, rejecting traversal and symlinks."""
    base = Path(root).resolve(strict=True)
    rel = Path(record["path"])
    if rel.is_absolute():
        raise ValueError("Skill path must be relative to configured root")

    current = base
    for part in rel.parts:
        if part in ("", "."):
            continue
        if part == "..":
            raise ValueError("Skill path escapes configured root")
        current = current / part
        if current.is_symlink():
            raise ValueError("Skill path must not traverse or target symlinks")

    resolved = current.resolve(strict=True)
    if resolved != base and base not in resolved.parents:
        raise ValueError("Skill path escapes configured root")
    if not resolved.is_file():
        raise ValueError("Skill path is not a regular file")
    return resolved.read_text(encoding="utf-8")


def plan(
    task: str,
    registry: list[dict[str, Any]],
    budget: int = 6000,
    limit: int = 8,
    dependency_manifest: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Create an advisory execution plan with governance files and token budgeting."""
    if budget < 0:
        raise ValueError("budget must be >= 0")
    risk = classify_risk(task)
    ranked = route(task, registry, limit)
    if dependency_manifest is not None:
        ranked = resolve_dependencies(ranked, registry, dependency_manifest)

    selected: list[dict[str, Any]] = []
    omitted: list[dict[str, str]] = []
    used = 0
    for record in ranked:
        cost = int(record.get("estimated_tokens", 1))
        if used + cost <= budget:
            selected.append(record)
            used += cost
        else:
            omitted.append({"name": record["name"], "reason": "context_budget"})

    return {
        "task": task,
        "risk": risk,
        "governance_files": list(MANDATORY_GOVERNANCE_FILES),
        "selected": selected,
        "omitted": omitted,
        "estimated_skill_tokens": used,
        "budget": budget,
        "requires_independent_review": risk in ("high", "critical"),
        "warning": (
            "Lexical routing and byte/4 estimates are advisory; "
            "host must enforce policy and actual tokenizer budgets."
        ),
    }
