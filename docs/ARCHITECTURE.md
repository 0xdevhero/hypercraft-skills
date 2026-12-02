# HyperCraft Engineering

A portable, quality-first Agent Skills framework. Start with `docs/governance/QUALITY_CONSTITUTION.md`, `AGENTS.md`, and `docs/ANTIGRAVITY_INTEGRATION.md`. The original upstream README and source content are retained.

## Quick start

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -e .[test]
python -m pytest
python scripts/validate_hypercraft.py
hypercraft route "Build a secure Python REST API" --budget 6000
```

The registry is generated from Skill frontmatter. The router is optional and advisory; native Antigravity discovery remains preferred. See `docs/reports/PHASE_COMPLETION.md` for verified scope and limitations.
