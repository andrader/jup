## What to build

Enhance the GitHub repository layout detection to support repositories where the `SKILL.md` is located at the root of the repo.

Currently, Jup expects a nested structure like `skills/<name>/SKILL.md` or `.claude/skills/<name>/SKILL.md`. If a repository is dedicated to a single skill and places `SKILL.md` in the root, `jup add` and `jup sync` fail to identify and link it properly.

## Acceptance criteria

- [ ] `jup add <repo>` successfully identifies a root-level `SKILL.md`.
- [ ] The lockfile marks this source with a `single` layout (or similar indicator).
- [ ] `jup sync` correctly symlinks the root of the cloned repository to the target Agent destination.

## Blocked by

- tasks/03-robust-origin-identity.md
