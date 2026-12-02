# Test and verification report

Date: 2026-11-28

## Verified in this build environment

- Framework unit tests: `PYTHONPATH=src python -m pytest -q` — 7 passed.
- Skill frontmatter presence check: `python scripts/validate_hypercraft.py` — 519 indexed, 0 findings for the validator's required frontmatter fields.
- Registry load and sample routing smoke test: 519 records loaded; authentication/security task classified high risk; governance files surfaced.
- Source archive integrity: original ZIP was read-only; the build is a separate directory/archive.

## Not verified / known limitations

- Running pytest over every upstream directory before adding scoped `testpaths` collected 23 errors. The upstream tree contains overlapping test module names and tests that expect their original parent repository layout / omitted sibling packages. These are preserved source tests, not failures in the new framework package. The framework's own isolated test suite passes.
- The frontmatter validator checks required fields and delimiters; it is not a full YAML schema validator and does not automatically repair duplicate YAML keys.
- Skill tier assignment is heuristic/advisory. A maintainer must curate mandatory/recommended/optional labels and semantic duplicates before publishing a stable policy.
- Routing is lexical, not embedding/LLM semantic routing. Token cost is an estimate, not a target-model tokenizer measurement.
- Antigravity live discovery/activation and the optional MCP bridge protocol handshake were not tested in a running IDE/client.
- No bundled upstream scripts were automatically executed. Review them individually before use.
