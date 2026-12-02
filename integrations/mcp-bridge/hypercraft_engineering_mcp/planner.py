from .catalog import HyperCraftCatalog, CORE_SKILLS

def create_engineering_brief(task: str, catalog: HyperCraftCatalog, max_skills: int = 6) -> dict:
    if not task or not task.strip():
        raise ValueError("Task cannot be empty")
    results = catalog.search(task, limit=max_skills)
    selected = []
    for item in results:
        selected.append({
            "skill_id": item["skill_id"],
            "name": item["name"],
            "category": item["category"],
            "reason": item["description"] or "Matched task keywords"
        })

    # Keep the universal workflow discoverable without loading all skills.
    core_available = [
        {"name": name, "skill_id": f"skills/{name}"}
        for name in sorted(CORE_SKILLS)
        if f"skills/{name}" in catalog.records
    ]
    return {
        "task": task.strip(),
        "mode": "assistant",
        "recommended_domain_skills": selected,
        "core_workflow_skills": core_available,
        "workflow": [
            "Use hyper-plan to clarify requirements, constraints, non-goals and acceptance criteria.",
            "Select only the relevant specialist/domain skills and agent personas.",
            "Inspect project context using read-only tools.",
            "Propose architecture and implementation steps with trade-offs.",
            "Define tests, security checks and verification commands.",
            "Ask for explicit user approval before any file modification, shell command, installation or deployment."
        ],
        "limitations": [
            "This planner ranks skill metadata and text; it is not an LLM reasoning engine.",
            "It does not invoke specialist agents or execute code.",
            "Search results are suggestions and must be checked against the actual task."
        ]
    }
