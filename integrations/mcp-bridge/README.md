# HyperCraft Optional Read-Only MCP Bridge

An optional, local stdio **Model Context Protocol (MCP)** server that exposes the `hypercraft-skills` repository (`skills/`, `ecosystem/`, and `agents/`) to any MCP-compatible AI client (Claude Desktop, Cursor, Windsurf, Cline, Zed, or custom agents).

> **Note for Antigravity users:** Antigravity natively discovers `SKILL.md` skills from this repository. Do not enable this MCP bridge alongside native skill discovery for the same workspace, as that can duplicate skill context.

## Exposed Read-Only MCP Tools

1. `get_hypercraft_status` — Live skill/agent inventory and YAML frontmatter audit.
2. `list_hypercraft_skills` — Browse skills by category (`core`, `languages`, `frameworks`, etc.).
3. `search_hypercraft_skills` — Keyword search returning top matching `skill_id`s and excerpts.
4. `read_hypercraft_skill` — Load a full `SKILL.md` on demand by `skill_id`.
5. `list_hypercraft_agents` — Search specialist persona files in `agents/`.
6. `read_hypercraft_agent` — Load an agent persona on demand by `agent_id`.
7. `plan_engineering_task` — Generate a lightweight skill-recommendation brief for a task.
8. `inspect_project` — Read-only directory inspection confined to `ENGINEERING_WORKSPACE`.
9. `analyze_python_file` — AST-only Python structure inspection (`ast.parse`, zero execution).

## Security & Safety Model

- **Strictly read-only:** No file writes, no shell execution, no package installs, and no outbound network requests.
- **Path confinement:** `inspect_project` and `analyze_python_file` reject path traversal and symlinks outside `ENGINEERING_WORKSPACE`.
- **Safe defaults:** When `HYPERCRAFT_ROOT` is omitted, the bridge auto-detects the parent `hypercraft-skills` repo. `ENGINEERING_WORKSPACE` defaults to `HYPERCRAFT_ROOT` (never `root.parent`) so sibling folders are not exposed accidentally.
- **Untrusted data boundary:** Skill and agent files are served as repository data and include explicit host instructions not to override system safety policies.

## Quick Start (Windows PowerShell)

Requires **Python 3.10+** and the official **MCP Python SDK (`mcp>=1.2,<2.0`)**.

```powershell
cd integrations/mcp-bridge
.\install_windows.ps1
```

Run the test suite:

```powershell
.\.venv\Scripts\python.exe -m pytest
```

Start the stdio MCP server manually:

```powershell
.\.venv\Scripts\python.exe -m hypercraft_engineering_mcp.server
```

*(A stdio MCP server waits silently for JSON-RPC messages over stdin/stdout; logs are written to `stderr`.)*

## Connecting to an MCP Client

Copy the entry from `config/mcpServers.example.json` into your client's MCP configuration file and update the absolute paths for your machine.
