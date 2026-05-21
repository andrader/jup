## What to build

Implement the full State Reconciliation loop in the `sync` command: Update -> Cleanup -> Fulfill.

Currently, `sync` does not clean up orphaned links. If a skill is removed via `jup remove`, its symlink remains in the Agent's destination folder (e.g., `~/.gemini/skills/`). 

Modify `sync_logic` to include a garbage collection pass:
1. Scan the configured Agent destination directories.
2. Identify symlinks that point to `jup` central storage but are NO LONGER in the current `skills.lock`.
3. Safely unlink them.
4. Ensure real directories (non-symlinks not created by jup) with matching names are NOT deleted, preventing data loss for manually created skills.

## Acceptance criteria

- [ ] Adding a skill, then running `jup remove`, then `jup sync` removes the symlink from the target agent folder.
- [ ] Removing an agent from the config (e.g., `jup config set agents gemini` -> removing `claude`) and syncing cleans up the `claude` destination.
- [ ] Manually created directories in the agent skills folder are never deleted by `jup sync`.

## Blocked by

- tasks/03-robust-origin-identity.md
