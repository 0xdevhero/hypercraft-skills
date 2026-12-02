# Skill Contract

Each Skill must have a focused purpose, valid `SKILL.md` frontmatter (`name`, `description`), clear activation scope, actionable steps, explicit inputs/outputs, safety boundaries, and references loaded only when needed. Skills must not imply permissions the host has not granted. Avoid duplicating global policy. Scripts are untrusted code: inspect before execution. Keep source attribution and license notices.

Recommended metadata additions: `tier` (mandatory/recommended/optional), `risk`, `dependencies`, `platforms`, `version`. These are advisory until validated by the framework; do not rewrite upstream files automatically.
