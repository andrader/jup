## What to build

Add explicit `--user` and `--local` boolean flags to all primary management commands (`add`, `remove`, `list`, `sync`). 

Currently, commands either rely entirely on the global config's scope setting or use a verbose `--scope user` flag. `remove` is entirely missing scope awareness. This slice implements a uniform interface where passing `--local` or `--user` directly overrides the config's default scope for that specific invocation, ensuring the correct `skills.lock` and storage directories are targeted.

## Acceptance criteria

- [ ] `jup add <repo> --local` adds to the local project lockfile.
- [ ] `jup list --user` lists the global skills, regardless of project config.
- [ ] `jup remove <skill> --local` successfully removes the skill from the local `skills.lock`.
- [ ] `jup sync --user` explicitly syncs the global scope.

## Blocked by

- tasks/01-rename-harness-to-agent.md
