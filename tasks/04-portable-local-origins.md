## What to build

Update the lockfile generation logic so that when operating in the `local` scope, local skill sources are stored as relative paths instead of absolute paths.

Currently, `jup add ./my-skill` in local mode writes an absolute path (e.g., `/Users/name/projects/my-project/my-skill`) as the dictionary key in `skills.lock`. This makes the lockfile non-portable across machines if committed to Git. The new logic should calculate the path relative to the local configuration directory (or project root) and store that.

## Acceptance criteria

- [ ] Running `jup add ./my-skill --local` stores a relative path (e.g., `./my-skill` or `my-skill`) in the local `skills.lock`.
- [ ] Running `jup sync --local` correctly resolves that relative path back to an absolute path for the symlink target.
- [ ] The lockfile is fully portable when cloned to a different machine with a different absolute project path.

## Blocked by

- tasks/03-robust-origin-identity.md
