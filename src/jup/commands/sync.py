import typer
from rich import print
from prompt_toolkit.shortcuts import checkboxlist_dialog
from typing import Annotated, Optional, List

from ..context import verbose_state
from ..core.sync import sync_logic
from ..models import ScopeType
from ..config import get_config


from .utils import apply_scope_flags


def sync_skills(
    update: Annotated[
        bool,
        typer.Option("--update", "-u", help="Update GitHub sources before syncing"),
    ] = False,
    interactive: Annotated[
        bool,
        typer.Option(
            "--interactive", "-i", help="Select which skills to sync interactively"
        ),
    ] = False,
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
    verbose: bool = False,
    custom_dir: Optional[str] = None,
):
    """
    Update all links/copies in default-lib and for other agents.

    Aliases: up (sync --update)
    """
    verbose_state.verbose = verbose
    config = get_config()

    apply_scope_flags(config, user, local, scope)

    def interactive_callback(all_skills: List[str]) -> Optional[List[str]]:
        values = [(s, s) for s in all_skills]
        return checkboxlist_dialog(
            title="Interactive Sync",
            text="Select skills to sync (Space to toggle, Enter to confirm):",
            values=values,
            default_values=all_skills,
        ).run()

    sync_logic(
        update=update,
        verbose=verbose,
        interactive_callback=interactive_callback if interactive else None,
        custom_dir=custom_dir,
        config=config,
        logger=print,
    )


def up_shortcut(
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
    verbose: bool = False,
):
    """
    Shortcut for jup sync --update

    Aliases: update, up
    """
    verbose_state.verbose = verbose
    config = get_config()
    apply_scope_flags(config, user, local, scope)
    sync_logic(update=True, verbose=verbose, config=config, logger=print)
