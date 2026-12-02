from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
from .frontmatter import parse_frontmatter

TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9_+#.-]*", re.I)
CORE_SKILLS = {
    "hyper-plan", "hyper-diagram", "hyper-ui-intelligence", "hyper-ui-craft",
    "hyper-tdd", "hyper-build", "hyper-verify", "hyper-simplify",
    "hyper-security", "hyper-ship",
}

@dataclass
class SkillRecord:
    skill_id: str
    category: str
    path: Path
    name: str
    description: str
    body: str
    warnings: list[str]

class HyperCraftCatalog:
    def __init__(self, repo_root: Path):
        self.root = repo_root.resolve()
        self.records: dict[str, SkillRecord] = {}
        self.agents: dict[str, Path] = {}
        self._load()

    def _load(self):
        for folder in ("skills", "ecosystem"):
            start = self.root / folder
            if not start.is_dir():
                continue
            for skill_path in start.rglob("SKILL.md"):
                if skill_path.is_symlink() or any(part in {".git", ".venv", "node_modules"} for part in skill_path.parts):
                    continue
                try:
                    raw = skill_path.read_text(encoding="utf-8")
                except (OSError, UnicodeError):
                    continue
                parsed = parse_frontmatter(raw)
                fm = parsed.values
                directory_name = skill_path.parent.name
                name = str(fm.get("name") or directory_name).strip()
                description = str(fm.get("description") or "").strip()
                if not name:
                    continue
                skill_id = skill_path.parent.relative_to(self.root).as_posix()
                body = raw.split("---", 2)[2].strip() if raw.startswith("---") and raw.count("---") >= 2 else raw
                category = "core" if folder == "skills" and name in CORE_SKILLS else (
                    skill_path.parent.parent.name if folder == "ecosystem" else "core-extra"
                )
                self.records[skill_id] = SkillRecord(
                    skill_id=skill_id,
                    category=category,
                    path=skill_path,
                    name=name,
                    description=description,
                    body=body,
                    warnings=parsed.warnings + ([] if parsed.valid_yaml else ["frontmatter recovered for catalog only"])
                )

        agents_dir = self.root / "agents"
        if agents_dir.is_dir():
            for p in sorted(agents_dir.glob("*.md")):
                if p.is_symlink():
                    continue
                self.agents[p.stem] = p

    @property
    def skill_count(self) -> int:
        return len(self.records)

    def categories(self) -> list[str]:
        return sorted({r.category for r in self.records.values()})

    def ecosystem_categories(self) -> list[str]:
        return sorted({r.category for r in self.records.values() if r.category not in {"core", "core-extra"}})

    def list_skills(self, category: str | None = None, limit: int = 25) -> list[dict]:
        rows = []
        for r in sorted(self.records.values(), key=lambda x: (x.category, x.name)):
            if category and r.category.lower() != category.lower():
                continue
            rows.append({
                "skill_id": r.skill_id,
                "name": r.name,
                "category": r.category,
                "description": r.description[:500],
                "frontmatter_warnings": r.warnings[:3],
            })
            if len(rows) >= limit:
                break
        return rows

    def search(self, query: str, category: str | None = None, limit: int = 5) -> list[dict]:
        terms = [t.lower() for t in TOKEN_RE.findall(query) if len(t) > 1]
        if not terms:
            return []
        scored = []
        for r in self.records.values():
            if category and r.category.lower() != category.lower():
                continue
            name = r.name.lower()
            desc = r.description.lower()
            body = r.body.lower()
            score = 0.0
            for term in terms:
                if term == name:
                    score += 100
                elif term in name:
                    score += 40
                if term in r.category.lower():
                    score += 25
                if term in desc:
                    score += 20
                score += min(body.count(term) * 2, 20)
            if r.name in CORE_SKILLS:
                score += 4
            if score > 0:
                scored.append((score, r))
        scored.sort(key=lambda x: (-x[0], x[1].name))
        return [{
            "skill_id": r.skill_id,
            "name": r.name,
            "category": r.category,
            "score": round(score, 2),
            "description": r.description[:500],
            "excerpt": self._excerpt(r.body, terms),
            "frontmatter_warnings": r.warnings[:3],
        } for score, r in scored[:limit]]

    @staticmethod
    def _excerpt(body: str, terms: list[str], max_chars: int = 1200) -> str:
        lines = body.splitlines()
        best = 0
        best_score = -1
        for i, line in enumerate(lines):
            n = sum(t in line.lower() for t in terms)
            if n > best_score:
                best, best_score = i, n
        start = max(0, best - 2)
        excerpt = "\n".join(lines[start:start + 16]).strip()
        return excerpt[:max_chars]

    def _safe_read(self, path: Path, max_chars: int) -> str:
        if path.is_symlink():
            raise ValueError("Symlink reads are not allowed.")
        resolved = path.resolve()
        if resolved != self.root and self.root not in resolved.parents:
            raise ValueError("Path escapes configured HYPERCRAFT_ROOT.")
        text = resolved.read_text(encoding="utf-8", errors="replace")
        return text[:max_chars] + ("\n\n[TRUNCATED]" if len(text) > max_chars else "")

    def read_skill(self, skill_id: str, max_chars: int = 20000) -> str:
        record = self.records.get(skill_id)
        if not record:
            raise ValueError("Unknown skill_id. Use search_hypercraft_skills first.")
        return self._safe_read(record.path, max_chars)

    def list_agents(self, query: str = "", limit: int = 25) -> list[dict]:
        q = query.lower().strip()
        rows = []
        for name, path in self.agents.items():
            if path.is_symlink():
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
            first = next((line.lstrip("# ").strip() for line in text.splitlines() if line.startswith("#")), name)
            if q and q not in name.lower() and q not in first.lower() and q not in text[:2500].lower():
                continue
            rows.append({"agent_id": name, "title": first, "path": path.relative_to(self.root).as_posix()})
            if len(rows) >= limit:
                break
        return rows

    def read_agent(self, agent_id: str, max_chars: int = 16000) -> str:
        path = self.agents.get(agent_id)
        if not path:
            raise ValueError("Unknown agent_id. Use list_hypercraft_agents first.")
        return self._safe_read(path, max_chars)

    def audit(self) -> dict:
        duplicate_metadata = 0
        malformed = 0
        no_description = 0
        examples = []
        for r in self.records.values():
            if any("duplicate top-level metadata" in w for w in r.warnings):
                duplicate_metadata += 1
                if len(examples) < 8:
                    examples.append({"skill": r.skill_id, "issue": "duplicate metadata blocks"})
            if any("YAML parse issue" in w for w in r.warnings):
                malformed += 1
                if len(examples) < 8:
                    examples.append({"skill": r.skill_id, "issue": "malformed YAML; catalog fallback used"})
            if not r.description:
                no_description += 1
        return {
            "skill_count": self.skill_count,
            "agent_count": len(self.agents),
            "category_count": len(self.ecosystem_categories()),
            "categories": self.ecosystem_categories(),
            "catalog_groups": self.categories(),
            "duplicate_metadata_skills": duplicate_metadata,
            "malformed_frontmatter_skills": malformed,
            "missing_descriptions": no_description,
            "sample_findings": examples,
            "source_files_modified": False,
        }
