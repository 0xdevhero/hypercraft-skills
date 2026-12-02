from __future__ import annotations

from pathlib import Path
import pytest
from hypercraft_engineering_mcp.frontmatter import parse_frontmatter
from hypercraft_engineering_mcp.catalog import HyperCraftCatalog
from hypercraft_engineering_mcp.workspace import ReadOnlyWorkspace
from hypercraft_engineering_mcp.planner import create_engineering_brief
from hypercraft_engineering_mcp.config import Settings


def test_duplicate_metadata_is_merged_without_mutating_source():
    raw = """---
name: demo-skill
description: demo
metadata:
  origin: upstream
metadata:
  author: maintainer
---
# Demo
"""
    parsed = parse_frontmatter(raw)
    assert parsed.valid_yaml
    assert parsed.values["metadata"]["origin"] == "upstream"
    assert parsed.values["metadata"]["author"] == "maintainer"
    assert any("duplicate top-level metadata" in x for x in parsed.warnings)


def test_malformed_description_fallback_is_reported():
    raw = """---
name: demo-skill
description: Capital preservation: Kelly criterion
---
# Demo
"""
    parsed = parse_frontmatter(raw)
    assert not parsed.valid_yaml
    assert parsed.values["name"] == "demo-skill"
    assert "Capital preservation: Kelly criterion" in parsed.values["description"]


def test_catalog_loads_skills_and_agents(tmp_path):
    (tmp_path / "skills" / "hyper-plan").mkdir(parents=True)
    (tmp_path / "skills" / "hyper-plan" / "SKILL.md").write_text(
        "---\nname: hyper-plan\ndescription: Plan tasks\n---\n# Plan\n",
        encoding="utf-8",
    )
    (tmp_path / "agents").mkdir()
    (tmp_path / "agents" / "python-reviewer.md").write_text(
        "# Python Reviewer\nReview Python.", encoding="utf-8"
    )
    catalog = HyperCraftCatalog(tmp_path)
    assert catalog.skill_count == 1
    assert "python-reviewer" in catalog.agents
    assert catalog.search("plan")[0]["name"] == "hyper-plan"


def test_planner_is_assistant_mode(tmp_path):
    (tmp_path / "skills" / "hyper-plan").mkdir(parents=True)
    (tmp_path / "skills" / "hyper-plan" / "SKILL.md").write_text(
        "---\nname: hyper-plan\ndescription: Plan software tasks\n---\n# Plan\n",
        encoding="utf-8",
    )
    catalog = HyperCraftCatalog(tmp_path)
    brief = create_engineering_brief("Plan software architecture", catalog)
    assert brief["mode"] == "assistant"
    assert brief["workflow"]
    assert "does not invoke specialist agents" in brief["limitations"][1]


def test_workspace_rejects_path_traversal(tmp_path):
    root = tmp_path / "workspace"
    root.mkdir()
    ws = ReadOnlyWorkspace(root)
    with pytest.raises(ValueError):
        ws.resolve("../outside.txt")


def test_python_ast_analyzer_does_not_execute(tmp_path):
    root = tmp_path / "workspace"
    root.mkdir()
    (root / "sample.py").write_text(
        "import os\nclass A:\n def f(self): return 1\n", encoding="utf-8"
    )
    ws = ReadOnlyWorkspace(root)
    result = ws.analyze_python("sample.py")
    assert result["valid"]
    assert result["classes"][0]["name"] == "A"
    assert "no execution" in result["analysis_scope"]


def test_settings_defaults_workspace_to_hypercraft_root(tmp_path, monkeypatch):
    monkeypatch.setenv("HYPERCRAFT_ROOT", str(tmp_path))
    monkeypatch.delenv("ENGINEERING_WORKSPACE", raising=False)
    settings = Settings.from_env()
    assert settings.hypercraft_root == tmp_path.resolve()
    assert settings.workspace == tmp_path.resolve()


def test_settings_rejects_missing_workspace(tmp_path, monkeypatch):
    monkeypatch.setenv("HYPERCRAFT_ROOT", str(tmp_path))
    monkeypatch.setenv("ENGINEERING_WORKSPACE", str(tmp_path / "does-not-exist"))
    with pytest.raises(RuntimeError):
        Settings.from_env()


def test_catalog_rejects_path_escaping_root(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    outside = tmp_path / "secret.md"
    outside.write_text("top secret", encoding="utf-8")
    catalog = HyperCraftCatalog(repo)
    with pytest.raises(ValueError):
        catalog._safe_read(outside, max_chars=1000)


def test_workspace_does_not_create_missing_root(tmp_path):
    missing = tmp_path / "does-not-exist"
    with pytest.raises(FileNotFoundError):
        ReadOnlyWorkspace(missing)
    assert not missing.exists()


def test_workspace_inspect_prunes_ignored_dirs(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "app.py").write_text("x = 1\n", encoding="utf-8")
    (tmp_path / "node_modules" / "pkg").mkdir(parents=True)
    (tmp_path / "node_modules" / "pkg" / "index.js").write_text("module.exports = 1;\n", encoding="utf-8")
    ws = ReadOnlyWorkspace(tmp_path)
    result = ws.inspect(".")
    paths = [e["path"] for e in result["entries"]]
    assert "src/app.py" in paths
    assert not any("node_modules" in p for p in paths)


def test_workspace_rejects_symlink_inside_root(tmp_path):
    import os

    target = tmp_path / "real.txt"
    target.write_text("hello", encoding="utf-8")
    link = tmp_path / "link.txt"
    try:
        os.symlink(target, link)
    except OSError:
        pytest.skip("Symlink creation requires elevated privileges on this Windows host")
    ws = ReadOnlyWorkspace(tmp_path)
    with pytest.raises(ValueError, match="Symlink"):
        ws.read_text("link.txt")
