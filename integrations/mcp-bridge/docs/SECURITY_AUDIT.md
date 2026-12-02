# HyperCraft Integration Security Audit

## Scope

Static inspection of the uploaded `hypercraft-skills.zip`, excluding `.git` objects from source-file counts, plus execution of the repository's own linter, Python compile check, and skill search CLI.

## Observed inventory

- 3,298 non-Git files in the uploaded archive.
- 519 `SKILL.md` files: 15 in `skills/`, 504 in `ecosystem/`.
- 76 direct Markdown agent persona files in `agents/`.
- 14 ecosystem category directories.
- 4 root-level Python utilities in `scripts/`.
- `mcp_config.json` configures three external servers; it is not a Python MCP server implementation.

## Checks run

- `python scripts/lint-skills.py`: exit 0.
- `python -m compileall -q .`: exit 0.
- `python scripts/search-skills.py "python async api" --limit 5`: executed and returned results.
- Root JSON files (`plugin.json`, `package.json`, `mcp_config.json`) parse successfully.

## Findings

### High: Frontmatter linter is not a YAML parser

The shipped linter searches for literal `name:` and `description:` strings. It does not parse YAML or reject duplicate keys. A stricter parser found:
- 287 Skill.md files with duplicate top-level `metadata` blocks.
- 1 malformed YAML frontmatter file in the uploaded snapshot.
The bridge merges duplicate metadata blocks in memory (first key wins) and marks malformed frontmatter; it does not rewrite source files.

### High: Provenance rewriting utility

`scripts/scrub-watermarks.py` rewrites third-party author handles, `origin`, author fields, promotional URLs and suite references. This may remove or distort attribution. It is excluded from the integration workflow. Preserve original provenance and audit individual upstream licenses.

### Medium: Documentation count drift

The README describes 511 total packs / 501 ecosystem skills in places. The uploaded archive contains 519 Skill.md files, comprising 15 under `skills/` and 504 under `ecosystem/`. README category subtotals also differ from the extracted category counts. Treat runtime inventory as authoritative for this archive.

### Medium: MCP config is only a host config

The root `mcp_config.json` declares Chrome DevTools, Dart MCP and Google Developer Knowledge endpoints/commands. It does not implement a HyperCraft MCP server. The bridge supplies a separate local server.

### Informational: package.json entry point

`package.json` names `index.js` as its `main`, but no root `index.js` exists in this archive. The package is used as a skill distribution with a Python lint script, not as a functioning Node.js library entry point. This is not a blocker for the Python MCP bridge.

### Static pattern scan

A heuristic scan found subprocess, network-request, `eval`/`exec`, and shell-cleanup patterns in selected bundled scripts. These are not proof of malicious behavior; each script must be reviewed before execution. The bridge does not invoke bundled scripts.

## Residual risks

- Skills and agent prompts can contain prompt-injection text. Treat them as untrusted reference data.
- MCP stdio server runs with the user's OS privileges. Connect only a local trusted server and use least privilege.
- The bridge's workspace path boundary is not a substitute for OS-level sandboxing.
- This is a static/targeted audit, not a full manual review of every bundled script, dependency, license, or upstream source.
