## What to build

Implement an `OriginIdentityService` (or equivalent logic) to canonicalize origin identities and fix the destructive `rmtree` deduplication bug.

Currently, if a user adds a specific sub-skill (`jup add owner/repo --skills my-skill`) and then adds the entire collection (`jup add owner/repo`), or vice-versa, the `sync` logic or `add` logic clashes on the central storage directory, sometimes triggering an `rmtree` that wipes out the existing cache.

The new logic must correctly identify overlapping sources. If an overlap is detected during `add`, it should intelligently merge the `skills` list in the lockfile or promote the specific skill to the collection level without deleting the central storage files required by existing links.

## Acceptance criteria

- [ ] Adding `owner/repo` when `owner/repo/skills/a` is already installed does not destroy the storage directory.
- [ ] Lockfile correctly merges or promotes the entry.
- [ ] Central storage is safely preserved so existing symlinks do not break.
- [ ] Adding the exact same source twice results in a metadata update (e.g., `last_updated`), not a duplicated entry.

## Blocked by

- tasks/01-rename-harness-to-agent.md
- tasks/02-uniform-scope-flags.md
