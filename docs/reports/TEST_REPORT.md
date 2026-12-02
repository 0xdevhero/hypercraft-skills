# Test and Verification Report

Date: 2026-12-02

## Verified in this build environment

- **Strict YAML, JSON, Registry & Governance Validation:** `python scripts/validate_hypercraft.py` — **518 indexed, 518 on disk, 0 findings** (validates strict YAML frontmatter with duplicate-key detection, all core JSON manifests, registry sync, dependency targets, and mandatory governance files).
- **Core Framework Unit & Routing Evaluation Tests:** `PYTHONPATH=src python -m pytest tests/test_quality.py -v` — **10 passed, 1 skipped** (the `os.symlink()` regression test is skipped on unprivileged Windows shells and executes automatically on Ubuntu CI).
- **Optional MCP Bridge Unit Tests:** `python -m pytest integrations/mcp-bridge/tests/test_bridge.py -v` — **11 passed, 1 skipped** (same Windows symlink privilege note).
- **MCP Bridge Catalog & Server Audit:** `HyperCraftCatalog.audit()` & `create_server()` verified **518 skills, 76 agents, 0 duplicate `metadata:` blocks, 0 malformed YAML files, 0 missing/corrupted descriptions**.
- **CLI Routing Smoke Check:** `python -m hypercraft_quality.cli route "Build a secure Python REST API" --limit 3` — verified `risk: high`, `docs/governance/QUALITY_CONSTITUTION.md` & `docs/governance/QUALITY_GATES.md` surfaced, and token budget enforced.

## Not verified / known limitations

- Running pytest over every upstream `ecosystem/` directory without `pyproject.toml` `testpaths = ["tests"]` collects unrelated upstream tests that expect their original standalone repository layouts.
- Skill tier assignment is heuristic/advisory. A maintainer should curate mandatory/recommended/optional labels and semantic duplicates as the catalog evolves.
- Routing is lexical, not embedding/LLM semantic routing. Token cost is a `byte/4` estimate, not a target-model tokenizer measurement.
- Live Antigravity IDE discovery/activation and end-to-end stdio MCP client handshake were not executed inside a live IDE session in this environment.
- No bundled upstream scripts under `ecosystem/` were automatically executed. Inspect them individually before use.
