"""Unit, security, and routing evaluation tests for hypercraft_quality."""

from __future__ import annotations

import json
import os
from pathlib import Path
import pytest

from hypercraft_quality.core import (
    MANDATORY_GOVERNANCE_FILES,
    classify_risk,
    load_registry,
    plan,
    resolve_dependencies,
    route,
    safe_skill_text,
    score,
)
from hypercraft_quality.frontmatter import parse_frontmatter

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_route_relevant() -> None:
    registry = [{"name": "python-api", "description": "secure REST APIs Python", "estimated_tokens": 10}]
    assert route("Build Python REST API", registry)[0]["name"] == "python-api"


def test_risk_classification_and_word_boundaries() -> None:
    assert classify_risk("Change authentication and encryption") == "high"
    assert classify_risk("Execute production deploy with data migration") == "critical"
    assert classify_risk("Build a REST api endpoint") == "medium"
    # Ensure substrings like 'capital' or 'rapid' do not trigger 'api'
    assert classify_risk("Format capital letters for rapid UI rendering") == "low"


def test_budget_never_drops_governance() -> None:
    result = plan("Build secure API", [], budget=0)
    for gov_file in MANDATORY_GOVERNANCE_FILES:
        assert gov_file in result["governance_files"]


def test_negative_budget() -> None:
    with pytest.raises(ValueError):
        plan("x", [], budget=-1)


def test_path_traversal_and_absolute_path(tmp_path: Path) -> None:
    root = tmp_path / "root"
    root.mkdir()
    with pytest.raises(ValueError):
        safe_skill_text(root, {"path": "../secret.md"})
    with pytest.raises(ValueError):
        safe_skill_text(root, {"path": str(root / "SKILL.md")})


def test_symlink_inside_root_is_rejected(tmp_path: Path) -> None:
    root = tmp_path / "root"
    root.mkdir()
    target = root / "real.md"
    target.write_text("hello", encoding="utf-8")
    link = root / "link.md"
    try:
        os.symlink(target, link)
    except OSError:
        pytest.skip("Symlink creation requires elevated privileges on this Windows host")
    with pytest.raises(ValueError, match="symlink"):
        safe_skill_text(root, {"path": "link.md"})


def test_empty_query() -> None:
    assert score("the and to", {"name": "python", "description": "api"}) == 0


def test_dependency_resolution_cycle_and_duplicates() -> None:
    a = {"name": "a", "description": "", "estimated_tokens": 1}
    b = {"name": "b", "description": "", "estimated_tokens": 1}
    assert [x["name"] for x in resolve_dependencies([a], [a, b], {"dependencies": {"a": ["b"]}})] == ["b", "a"]
    with pytest.raises(ValueError, match="cycle"):
        resolve_dependencies([a], [a, b], {"dependencies": {"a": ["b"], "b": ["a"]}})
    with pytest.raises(ValueError, match="Duplicate"):
        resolve_dependencies([a], [a, a], {"dependencies": {}})


def test_secure_task_is_high_risk_and_plan_resolves_dependencies() -> None:
    a = {"name": "api-security", "description": "secure REST API security", "estimated_tokens": 10}
    b = {"name": "test-basics", "description": "unit testing", "estimated_tokens": 10}
    result = plan(
        "Build a secure REST API",
        [a, b],
        budget=100,
        dependency_manifest={"dependencies": {"api-security": ["test-basics"]}},
    )
    assert result["risk"] == "high"
    assert [x["name"] for x in result["selected"]] == ["test-basics", "api-security"]


def test_multiline_yaml_frontmatter_description() -> None:
    raw = "---\nname: multi-skill\ndescription: >\n  First line of description\n  second line here.\n---\n# Body\n"
    parsed = parse_frontmatter(raw)
    assert parsed.valid_yaml
    assert "First line of description" in parsed.values["description"]
    assert "second line here." in parsed.values["description"]


def test_routing_evaluations_against_real_registry() -> None:
    registry = load_registry(REPO_ROOT / ".hypercraft" / "registry.json")
    cases = json.loads((REPO_ROOT / "evaluations" / "routing_cases.json").read_text(encoding="utf-8"))
    for case in cases:
        results = route(case["task"], registry, limit=5)
        assert results, f"No skills routed for evaluation task: {case['task']}"
        combined = " ".join(f"{r['name']} {r['description']}".lower() for r in results)
        assert any(term in combined for term in case["expected_terms"]), (
            f"Expected one of {case['expected_terms']} in top results for {case['task']}"
        )
