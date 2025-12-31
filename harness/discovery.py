from pathlib import Path
from typing import List, Dict

def find_agents(root_dir: Path = Path(".")) -> List[Dict[str, str]]:
    """
    Discover agents in the .github/agents directory.
    Returns a list of dicts with 'id', 'name', and 'path'.
    """
    agents_dir = root_dir / ".github/agents"
    if not agents_dir.exists():
        return []

    agents = []
    for f in agents_dir.glob("*.agent.md"):
        agent_id = f.stem.replace(".agent", "")
        # For now, name is same as ID, but could parse frontmatter later
        agents.append({
            "id": agent_id,
            "name": agent_id,
            "path": str(f.absolute())
        })
    
    return sorted(agents, key=lambda x: x["id"])
