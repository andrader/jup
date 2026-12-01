import shutil
import subprocess
import tempfile
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import typer
from rich import print

from ..config import (
    get_config,
    get_skills_storage_dir,
    get_skills_lock,
    skills_lock_session,
    relativize_path,
    resolve_path,
)
from ..context import verbose_state
from ..models import SkillSource, ScopeType
from ..core.filesystem import rel_home, validate_path
from ..core.constants import GH_PREFIX, LOCAL_SOURCE_TYPE, GITHUB_SOURCE_TYPE
from ..core.identity import OriginIdentityService, OriginIdentity
from ..core.git import run_git_clone
from .utils import (
    is_path_in_agent_dir,
    apply_scope_flags,
)

def inject_metadata(skill_md_path: Path, repo_url: str, version: Optional[str]):
    if not skill_md_path.exists():
        return
    content = skill_md_path.read_text()
    lines = content.splitlines()

    has_frontmatter = False
    end_idx = -1

    if lines and lines[0] == "---":
        for i in range(1, len(lines)):
            if lines[i] == "---":
                end_idx = i
                has_frontmatter = True
                break

    if has_frontmatter:
        new_lines = []
        for i in range(1, end_idx):
            if lines[i].startswith("source:") or lines[i].startswith("version:"):
                continue
            new_lines.append(lines[i])

        new_lines.append(f"source: {repo_url}")
        if version and version != "None":
            new_lines.append(f"version: {version}")

        final_lines = ["---"] + new_lines + ["---"] + lines[end_idx + 1 :]
        skill_md_path.write_text("\n".join(final_lines) + "\n")
    else:
        frontmatter = ["---", f"source: {repo_url}"]
        if version:
            frontmatter.append(f"version: {version}")
        frontmatter.extend(["---", ""])

        # If the file had content, make sure we have a blank line between frontmatter and content
        if content:
            if not content.startswith("\n"):
                frontmatter.append("")
            skill_md_path.write_text("\n".join(frontmatter) + content)
        else:
            skill_md_path.write_text("\n".join(frontmatter))


def add_skill(
    repo: str = typer.Argument(
        ...,
        help="GitHub repository (owner/repo), URL, or local directory. Can include @version.",
    ),
    category: str = typer.Option(
        "misc", "--category", help="Category for the skill (e.g., productivity/custom)"
    ),
    path: str = typer.Option(
        None,
        "--path",
        help="[GitHub only] Path to skills directory in the repo.",
    ),
    skills: str = typer.Option(
        None,
        "--skills",
        help="[GitHub only] Comma-separated list of skill names to add (default: all)",
    ),
    agent: str = typer.Option(
        None,
        "--agent",
        "-a",
        help="Comma-separated agents to install to (overrides config.agents)",
    ),
    scope: ScopeType = typer.Option(
        None,
        "--scope",
        help="Target scope (user or local)",
    ),
    user: bool = typer.Option(
        False,
        "--user",
        help="Force user (global) scope",
    ),
    local: bool = typer.Option(
        False,
        "--local",
        help="Force local project scope",
    ),
    custom_dir: str = typer.Option(
        None,
        "--dir",
        help="Install to a custom directory (overrides --agent and --scope)",
    ),
    verbose: bool = False,
):
    """
    Install skills from a GitHub repository or a local directory.

    Aliases: install
    """
    verbose_state.verbose = verbose
    source_type = GITHUB_SOURCE_TYPE
    source_layout = None
    source_key = repo
    source_display = repo
    found_skills: list[Path] = []
    target_dir: Path | None = None
    config = get_config()

    apply_scope_flags(config, user, local, scope)

    if agent:
        config.agents = [a.strip() for a in agent.split(",")]

    try:
        identity = OriginIdentityService.canonicalize(repo)
    except ValueError as e:
        print(f"[red]{e}[/red]")
        raise typer.Exit(code=1)

    if path:
        identity.subpath = path

    source_key = identity.key
    source_type = identity.source_type

    if source_type == LOCAL_SOURCE_TYPE:
        identity.identifier = relativize_path(config, identity.identifier)
        source_key = identity.key

    # Handle Category Hijacking: Move physical files if category changed
    lock = get_skills_lock(config)
    if source_key in lock.sources:
        old_source = lock.sources[source_key]
        if old_source.category != category:
            storage_base = get_skills_storage_dir()
            old_path = None
            if old_source.source_type == GITHUB_SOURCE_TYPE and old_source.repo:
                o, r = old_source.repo.split("/", 1)
                old_path = storage_base / old_source.category / GH_PREFIX / o / r
                if old_source.version:
                    old_path = old_path.with_name(f"{r}-{old_source.version}")
            elif old_source.source_type == LOCAL_SOURCE_TYPE and old_source.source_path:
                if str(storage_base) in old_source.source_path:
                    old_path = Path(old_source.source_path)

            if old_path and old_path.exists():
                new_path = None
                if old_source.source_type == GITHUB_SOURCE_TYPE and old_source.repo:
                    o, r = old_source.repo.split("/", 1)
                    new_path = storage_base / category / GH_PREFIX / o / r
                    if old_source.version:
                        new_path = new_path.with_name(f"{r}-{old_source.version}")
                elif old_source.source_type == LOCAL_SOURCE_TYPE:
                    new_path = storage_base / category / old_path.name

                if new_path and old_path != new_path:
                    print(f"Moving category: [yellow]{old_source.category}[/yellow] -> [green]{category}[/green]")
                    new_path.parent.mkdir(parents=True, exist_ok=True)
                    if new_path.exists():
                        shutil.rmtree(new_path)
                    shutil.move(str(old_path), str(new_path))
                    if old_source.source_type == LOCAL_SOURCE_TYPE:
                        identity.identifier = str(new_path)
                        source_key = identity.key

    if source_type == LOCAL_SOURCE_TYPE:
        resolved_local = Path(resolve_path(config, identity.identifier))
        agent_name = is_path_in_agent_dir(resolved_local, config)
        if agent_name:
            print(
                f"[yellow]Source is inside an agent directory ({agent_name}).[/yellow]"
            )
            if typer.confirm(
                "Move to central storage? (Recommended for management)", default=True
            ):
                storage_base = get_skills_storage_dir()
                new_path = storage_base / category / resolved_local.name
                if new_path.exists():
                    print(
                        f"[red]Destination {rel_home(new_path)} already exists. Aborting move.[/red]"
                    )
                else:
                    print(f"Moving to [cyan]{rel_home(new_path)}[/cyan]...")
                    new_path.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(resolved_local), str(new_path))
                    resolved_local = new_path
                    identity.identifier = str(resolved_local)
                    source_key = identity.key

        if (resolved_local / "SKILL.md").exists():
            source_layout = "single"
            found_skills = [resolved_local]
        else:
            source_layout = "collection"
            for item in resolved_local.iterdir():
                if item.is_dir() and (item / "SKILL.md").exists():
                    found_skills.append(item)

        if verbose_state.verbose:
            print(f"Found {len(found_skills)} local skills.")
        if not found_skills:
            print("[red]No skills found.[/red]")
            raise typer.Exit(code=1)
        version_resolved = None
        repo_url = None
        owner, repo_name = None, None
    else:
        owner, repo_name = identity.identifier.split("/", 1)
        repo_url = f"https://github.com/{owner}/{repo_name}.git"
        version_resolved = identity.version
        path = identity.subpath

        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            print(f"Cloning {repo_url}...")
            try:
                if version_resolved:
                    run_git_clone(repo_url, temp_path, branch=version_resolved, depth=1)
                else:
                    run_git_clone(repo_url, temp_path, depth=1)
            except subprocess.CalledProcessError as e:
                err_msg = e.stderr.decode() if e.stderr else str(e)
                print(f"[red]Failed to clone repository: {err_msg}[/red]")
                raise typer.Exit(code=1)

            skills_dir = temp_path / path if path else temp_path / "skills"
            fallback_skills_dir = temp_path / ".claude" / "skills"

            if not skills_dir.exists() or not skills_dir.is_dir():
                if (
                    (not path or path == "skills/")
                    and fallback_skills_dir.exists()
                    and fallback_skills_dir.is_dir()
                ):
                    skills_dir = fallback_skills_dir
                elif (temp_path / "SKILL.md").exists() and not path:
                    # The root of the repo is the skill
                    skills_dir = temp_path
                else:
                    print(
                        f"[red]Skills directory not found at {path or 'skills/'}[/red]"
                    )
                    raise typer.Exit(code=1)

            storage_base = get_skills_storage_dir()
            target_dir = storage_base / category / GH_PREFIX / owner / repo_name
            if version_resolved:
                target_dir = target_dir.with_name(f"{repo_name}-{version_resolved}")

            # CRITICAL: Validate path AFTER all modifications (including @version)
            validate_path(target_dir, storage_base)

            if (skills_dir / "SKILL.md").exists():
                all_skills = [skills_dir]
                source_layout = "single"
            else:
                source_layout = "collection"
                # Support skills/*/SKILL.md discovery
                all_skills = [item for item in skills_dir.glob("*/SKILL.md")]
                all_skills = [item.parent for item in all_skills]

            if skills:
                selected = set(s.strip() for s in skills.split(",") if s.strip())
                found_skills = [item for item in all_skills if item.name in selected]
            else:
                found_skills = all_skills

            if not found_skills:
                print("[red]No skills found matching selection.[/red]")
                raise typer.Exit(code=1)

            # NON-DESTRUCTIVE: Ensure target_dir exists instead of rmtree
            target_dir.mkdir(parents=True, exist_ok=True)

            for skill in found_skills:
                dest_skill_dir = (
                    target_dir / skill.name
                    if source_layout == "collection"
                    else target_dir
                )
                # Use dirs_exist_ok=True to allow merging into existing directories
                shutil.copytree(skill, dest_skill_dir, dirs_exist_ok=True)
                inject_metadata(dest_skill_dir / "SKILL.md", repo_url, version_resolved)

            if source_layout == "single":
                # Ensure found_skills points to the destination target_dir so lockfile stores correct name
                found_skills = [target_dir]

    with skills_lock_session(config) as lock:
        # Check for related sources to handle promotion/merging
        new_skills = [skill.name for skill in found_skills]
        
        # If we have an exact match, merge
        if source_key in lock.sources:
            existing = lock.sources[source_key]
            merged_skills = sorted(list(set(existing.skills + new_skills)))
            existing.skills = merged_skills
            existing.last_updated = datetime.now(timezone.utc).isoformat(timespec="seconds")
            existing.category = category
        else:
            # Check for overlapping sources (e.g. subpath of existing or parent path of existing)
            to_remove = []
            for k, s in lock.sources.items():
                if s.source_type != source_type:
                    continue
                
                # For GitHub, check identifier (owner/repo) and version
                if source_type == GITHUB_SOURCE_TYPE:
                    if s.repo == identity.identifier and s.version == identity.version:
                        # They are related. Check if one is a subset of another.
                        # Actually, if they share the same repo and version, we might want to merge them
                        # if they share the same category (and thus target_dir).
                        if s.category == category:
                            new_skills.extend(s.skills)
                            to_remove.append(k)
                elif source_type == LOCAL_SOURCE_TYPE:
                    # For local, check if paths overlap
                    if s.source_path == identity.identifier:
                        if s.category == category:
                            new_skills.extend(s.skills)
                            to_remove.append(k)

            for k in to_remove:
                del lock.sources[k]

            lock.sources[source_key] = SkillSource(
                repo=identity.identifier if source_type == GITHUB_SOURCE_TYPE else None,
                source_type=source_type,
                source_path=identity.identifier if source_type == LOCAL_SOURCE_TYPE else None,
                source_layout=source_layout,
                category=category,
                skills=sorted(list(set(new_skills))),
                version=version_resolved,
                source=repo_url if source_type == GITHUB_SOURCE_TYPE else source_key,
                last_updated=datetime.now(timezone.utc).isoformat(timespec="seconds"),
            )

    if source_type == LOCAL_SOURCE_TYPE:
        print(
            f"✅ Successfully added {len(found_skills)} local skills from {source_display}"
        )
    else:
        assert target_dir is not None
        print(
            f"✅ Successfully added {len(found_skills)} skills from {owner}/{repo_name} to [green]{rel_home(target_dir)}[/green]"
        )

    # Trigger sync with potential custom_dir
    from ..core.sync import sync_logic

    sync_logic(
        verbose=verbose_state.verbose,
        custom_dir=custom_dir,
        config=config,
        logger=print,
    )
