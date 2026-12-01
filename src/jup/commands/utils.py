import json
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Optional


def fetch_remote_skill_md(
    repo: str, skill_name: Optional[str] = None, internal_path: str = ""
) -> str:
    """Fetch SKILL.md content from GitHub."""
    # Try different common paths for SKILL.md
    paths_to_try = []
    base_path = internal_path.strip("/")

    if skill_name:
        # Standard location
        paths_to_try.append(f"skills/{skill_name}/SKILL.md")

        if base_path:
            # If internal_path points to the skill directory itself
            paths_to_try.append(f"{base_path}/SKILL.md")
            # If internal_path points to a parent directory
            p_full = f"{base_path}/{skill_name}/SKILL.md"
            if p_full not in paths_to_try:
                paths_to_try.append(p_full)

        # Root location fallback
        if "SKILL.md" not in paths_to_try:
            paths_to_try.append("SKILL.md")
    else:
        if base_path:
            paths_to_try.append(f"{base_path}/SKILL.md")
        if "SKILL.md" not in paths_to_try:
            paths_to_try.append("SKILL.md")

    for p in paths_to_try:
        url = f"https://raw.githubusercontent.com/{repo}/main/{p}"
        try:
            req = urllib.request.Request(url)
            req.add_header("User-Agent", "jup-cli")
            with urllib.request.urlopen(req) as response:
                return response.read().decode()
        except Exception:
            # Try master branch if main fails
            url = f"https://raw.githubusercontent.com/{repo}/master/{p}"
            try:
                req = urllib.request.Request(url)
                req.add_header("User-Agent", "jup-cli")
                with urllib.request.urlopen(req) as response:
                    return response.read().decode()
            except Exception:
                continue

    # Fallback: Recursive search using GitHub API
    if skill_name:
        try:
            api_url = f"https://api.github.com/repos/{repo}/git/trees/main?recursive=1"
            req = urllib.request.Request(api_url)
            req.add_header("User-Agent", "jup-cli")
            with urllib.request.urlopen(req) as response:
                tree_data = json.loads(response.read().decode())
                for item in tree_data.get("tree", []):
                    path = item["path"]
                    # Search for repo/**/skill-name/SKILL.md
                    if (
                        path.endswith(f"/{skill_name}/SKILL.md")
                        or path == f"{skill_name}/SKILL.md"
                    ):
                        if path in paths_to_try:
                            continue  # Already tried

                        # Fetch the found path
                        url = f"https://raw.githubusercontent.com/{repo}/main/{path}"
                        try:
                            req = urllib.request.Request(url)
                            req.add_header("User-Agent", "jup-cli")
                            with urllib.request.urlopen(req) as response:
                                return response.read().decode()
                        except Exception:
                            # Try master as well
                            url = f"https://raw.githubusercontent.com/{repo}/master/{path}"
                            try:
                                req = urllib.request.Request(url)
                                req.add_header("User-Agent", "jup-cli")
                                with urllib.request.urlopen(req) as response:
                                    return response.read().decode()
                            except Exception:
                                continue
        except Exception:
            # Fallback to master branch tree if main fails
            try:
                api_url = (
                    f"https://api.github.com/repos/{repo}/git/trees/master?recursive=1"
                )
                req = urllib.request.Request(api_url)
                req.add_header("User-Agent", "jup-cli")
                with urllib.request.urlopen(req) as response:
                    tree_data = json.loads(response.read().decode())
                    for item in tree_data.get("tree", []):
                        path = item["path"]
                        if (
                            path.endswith(f"/{skill_name}/SKILL.md")
                            or path == f"{skill_name}/SKILL.md"
                        ):
                            if path in paths_to_try:
                                continue
                            url = f"https://raw.githubusercontent.com/{repo}/master/{path}"
                            req = urllib.request.Request(url)
                            req.add_header("User-Agent", "jup-cli")
                            with urllib.request.urlopen(req) as response:
                                return response.read().decode()
            except Exception:
                pass

    return f"SKILL.md not found in {repo}.\nTried paths:\n- " + "\n- ".join(
        paths_to_try
    )


def extract_skill_description(skill_md_content: str) -> str:
    """Extract description from SKILL.md frontmatter."""
    if not skill_md_content.startswith("---"):
        return ""

    parts = skill_md_content.split("---", 2)
    if len(parts) < 3:
        return ""

    frontmatter = parts[1]
    for line in frontmatter.splitlines():
        if line.strip().startswith("description:"):
            return line.split(":", 1)[1].strip()
    return ""


def is_path_in_agent_dir(path: Path, config) -> str | None:
    resolved_path = path.resolve()
    from ..config import get_all_agents

    all_agents = get_all_agents(config)
    for name, agent in all_agents.items():
        for loc in [agent.global_location, agent.local_location]:
            agent_path = Path(loc).expanduser().resolve()
            if resolved_path == agent_path or agent_path in resolved_path.parents:
                return name
    return None


def apply_scope_flags(
    config,
    user: bool,
    local: bool,
    scope: Optional[str] = None,
) -> None:
    """
    Apply --user and --local flags to the config.scope.
    Handles mutual exclusivity check and precedence.
    """
    import typer
    from rich import print
    from ..models import ScopeType

    if user and local:
        print("[red]Error: --user and --local are mutually exclusive[/red]")
        raise typer.Exit(code=1)

    if user:
        config.scope = ScopeType.USER
    elif local:
        config.scope = ScopeType.LOCAL
    elif scope:
        # Map string/ScopeType to ScopeType
        config.scope = ScopeType(scope)
